"""Mapping profile and section confirmation. A profile proposes candidate
entities only (D-04); confirm_section persists one complete summary and an
approval token bound to its content hash (D-05, D-07)."""

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from kcs_core.result import write_approvals, write_profile, write_summary


class ProfileError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class RoleRule:
    role: str
    layers: list[str]
    colors: list[int]
    linetypes: list[str]


@dataclass
class MappingProfile:
    schema_version: int
    version: str
    units: str
    gap_tolerance: Decimal
    rules: list[RoleRule]


@dataclass
class ApprovalToken:
    section: str
    summary_hash: str
    approved: bool
    reviewer: str


def load_profile(path_or_run_dir) -> MappingProfile:
    """Rebuild a MappingProfile from profile.json. Accepts a run directory or
    the profile.json path directly; gap_tolerance is restored as Decimal (MAP-01)."""
    p = Path(path_or_run_dir)
    if p.is_dir():
        p = p / "profile.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    return MappingProfile(
        schema_version=data["schema_version"],
        version=data["version"],
        units=data["units"],
        gap_tolerance=Decimal(data["gap_tolerance"]),
        rules=[
            RoleRule(
                role=r["role"],
                layers=r.get("layers", []),
                colors=r.get("colors", []),
                linetypes=r.get("linetypes", []),
            )
            for r in data["rules"]
        ],
    )


def propose_candidates(profile: MappingProfile, entities) -> dict[str, list]:
    """Map entities to role candidates by layer/color/linetype. Never sets an
    approved flag (D-04)."""
    candidates: dict[str, list] = {}
    for e in entities:
        for rule in profile.rules:
            if (
                e.layer in rule.layers
                or e.aci in rule.colors
                or e.linetype in rule.linetypes
            ):
                candidates.setdefault(rule.role, []).append(e)
                break
    return candidates


def summary_hash(summary: dict) -> str:
    """sha256 of the canonical summary JSON (D-05)."""
    return hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def validate_human_evidence(evidence: dict) -> dict:
    """The D-01/D-02 guard, ONE implementation: human_confirmed=True is accepted
    ONLY with mechanism "elicitation" AND an elicitation sub-block carrying
    action "accept" plus the message hash and time of the host-rendered
    round-trip; anything else raises ValueError — the core refuses to certify a
    human action it did not observe. `official_provenance` and every other
    recorder of a human decision (the EVAL-01 catalogue lock) call this, so no
    second, weaker copy of the rule can drift from it."""
    if evidence.get("human_confirmed") is True:
        elic = evidence.get("elicitation") or {}
        if (
            evidence.get("mechanism") != "elicitation"
            or elic.get("action") != "accept"
            or not str(elic.get("message_hash") or "").strip()
            or not str(elic.get("at") or "").strip()
        ):
            raise ValueError(
                "human_confirmed=true requires mechanism 'elicitation' with an "
                "elicitation block recording action 'accept' plus the message "
                "hash and time of the host round-trip; the core refuses to "
                "certify a human action it did not observe (D-01, D-02)"
            )
    return evidence


def official_provenance(
    gate: str,
    action: str,
    summary_text: str,
    canonical_payload: dict,
    reviewer: str,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """D-14 provenance block every official approval token carries. The
    reviewer and driver come from the caller — never the OS account (T-06-11);
    core_version imports lazily (golden_gate -> area -> profile cycle).

    human_evidence (MAP-07, D-01, D-02): how the approval decision was actually
    made. Default is the honest {"mechanism": "agent_param", "human_confirmed":
    False} — a caller-typed reviewer is an agent parameter, never proof of a
    human. A claim of human_confirmed=True goes through validate_human_evidence,
    which raises unless a real host round-trip backs it."""
    from kcs_core.golden_gate import CORE_VERSION

    evidence = validate_human_evidence(
        human_evidence
        if human_evidence is not None
        else {"mechanism": "agent_param", "human_confirmed": False}
    )
    return {
        "timestamp": datetime.now().astimezone().isoformat(),
        "driver": driver,
        "core_version": CORE_VERSION,
        "gate": gate,
        "action": action,
        "summary_text": summary_text,
        "canonical_payload": canonical_payload,
        "reviewer": reviewer,
        "human_evidence": evidence,
    }


def token_valid(token, summary: dict) -> bool:
    """True when the approval token is approved and its hash still matches the
    summary content (D-05, CR-01). Accepts an ApprovalToken or the persisted
    ledger dict. An unapproved row never licenses compute.

    A dict row with no stored hash field fails CLOSED: it matches nothing and
    never raises — a row that carries no hash licenses nothing (D-15)."""
    if isinstance(token, ApprovalToken):
        return token.approved is True and summary_hash(summary) == token.summary_hash
    return token.get("approved") is True and summary_hash(summary) == token.get(
        "summary_hash"
    )


def _load_overrides(run_dir: Path) -> dict:
    path = run_dir / "overrides.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _write_overrides(run_dir: Path, overrides: dict) -> Path:
    path = run_dir / "overrides.json"
    path.write_text(
        json.dumps(overrides, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


def apply_run_override(run_dir: Path, role: str, handles: list[str]) -> Path:
    """Record a run-local role correction. Does not change MappingProfile.version
    or the reusable profile.json rules (D-06)."""
    overrides = _load_overrides(run_dir)
    overrides.setdefault("roles", {})[role] = list(handles)
    return _write_overrides(run_dir, overrides)


def set_run_gap_tolerance(run_dir: Path, value: Decimal) -> Path:
    """Record a run-level gap_tolerance override with explicit units (D-09).
    The reusable profile.json is unchanged."""
    overrides = _load_overrides(run_dir)
    overrides["gap_tolerance"] = str(value)
    overrides["units"] = "metres"
    return _write_overrides(run_dir, overrides)


def effective_gap_tolerance(run_dir: Path) -> tuple[Decimal, str]:
    """Effective gap_tolerance and units for a run: the run override wins over
    the reusable profile default (D-09). Never calls discover."""
    overrides = _load_overrides(run_dir)
    if "gap_tolerance" in overrides:
        return Decimal(overrides["gap_tolerance"]), overrides.get("units", "metres")
    profile = load_profile(run_dir)
    return profile.gap_tolerance, profile.units


def promote_profile(run_dir: Path) -> MappingProfile:
    """Bake run-local overrides into a new reusable profile version (D-06).
    Reads overrides.json, ensures each overridden role is represented, bumps the
    integer version (1 -> 2), writes profile.json, and returns the new profile."""
    profile = load_profile(run_dir)
    overrides = _load_overrides(run_dir)
    rules = list(profile.rules)
    existing_roles = {r.role for r in rules}
    for role in overrides.get("roles", {}):
        if role not in existing_roles:
            rules.append(RoleRule(role, [], [], []))
    new_profile = MappingProfile(
        schema_version=profile.schema_version,
        version=str(int(profile.version) + 1),
        units=profile.units,
        gap_tolerance=profile.gap_tolerance,
        rules=rules,
    )
    write_profile(run_dir, new_profile)
    return new_profile


def _write_profile_snapshot(run_dir: Path) -> None:
    """Persist the effective profile actually used at confirm time so a later
    promote cannot rewrite history (D-06). No-op when no profile.json exists."""
    if not (run_dir / "profile.json").exists():
        return
    profile = load_profile(run_dir)
    gap, units = effective_gap_tolerance(run_dir)
    snapshot = {
        "profile_version": profile.version,
        "gap_tolerance": str(gap),
        "units": units,
        "units_confirmed": True,  # confirm is the units checkpoint (D-09)
        "rules": [
            {
                "role": r.role,
                "layers": r.layers,
                "colors": r.colors,
                "linetypes": r.linetypes,
            }
            for r in profile.rules
        ],
    }
    (run_dir / "profile_snapshot.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _repicked_handles(run_dir: Path) -> list[str]:
    """Handles listed for dropping across every role in repick.json (D-10)."""
    path = run_dir / "repick.json"
    if not path.exists():
        return []
    dropped: list[str] = []
    for role, handles in json.loads(path.read_text(encoding="utf-8")).items():
        if isinstance(handles, list):
            dropped.extend(h for h in handles if isinstance(h, str))
    return dropped


def confirm_section(run_dir: Path, summary: dict) -> Path:
    """Persist one complete confirmed summary and its approval token. Refuses a
    blocked section whose contested handles are not all assigned (D-03), and a
    summary that still lists a handle dropped by a repick rejection (D-10)."""
    errors: list[str] = []
    if summary.get("blocked"):
        contested = set()
        for handles in summary.get("roles", {}).values():
            contested.update(handles)
        contested.update(summary.get("closures", []))
        assignment = summary.get("assignment", {})
        missing = [h for h in contested if h not in assignment]
        if missing:
            errors.append(
                f"blocked section {summary['section_id']} has unassigned contested "
                f"handles: {', '.join(missing)}"
            )
    # D-10/CR-03: a repick rejection dropped candidate handles; the next confirm
    # must supply replacement handles rather than re-confirm the dropped ones.
    repicked = set(_repicked_handles(run_dir))
    if repicked:
        still_listed: list[str] = []
        for hs in summary.get("roles", {}).values():
            still_listed.extend(h for h in hs if h in repicked)
        still_listed.extend(h for h in summary.get("closures", []) if h in repicked)
        if still_listed:
            errors.append(
                f"section {summary.get('section_id')} still lists repicked "
                f"handles: {', '.join(sorted(still_listed))}"
            )
    if errors:
        raise ProfileError(errors)
    section_id = summary["section_id"]
    write_summary(run_dir, section_id, summary)
    token = ApprovalToken(
        section=section_id,
        summary_hash=summary_hash(summary),
        approved=True,
        reviewer="human",
    )
    write_approvals(run_dir, token)
    _write_profile_snapshot(run_dir)
    return run_dir / "summaries" / f"{section_id}.json"
