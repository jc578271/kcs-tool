"""Mapping profile and section confirmation. A profile proposes candidate
entities only (D-04); confirm_section persists one complete summary and an
approval token bound to its content hash (D-05, D-07)."""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from kcs_core.result import write_approvals, write_summary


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


def confirm_section(run_dir: Path, summary: dict) -> Path:
    """Persist one complete confirmed summary and its approval token. Refuses a
    blocked section whose contested handles are not all assigned (D-03)."""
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
    return run_dir / "summaries" / f"{section_id}.json"
