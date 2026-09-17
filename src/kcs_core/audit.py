"""Audit pack builder (AUD-01, D-01..D-04, D-13..D-16): reconstruct the m3
story from persisted run artifacts only. Never opens a DWG/XLSM/PDF, never
recomputes geometry or AEA, never embeds source bytes — source identity is
path, size and sha256 (D-01, T-06-04, T-06-06). The pack embeds the effective
geometry chain (D-02), an AEA step trace per interval (D-04), lift/workbook
locators when their sidecars exist, the classified approval history (D-13) and
writes audit-DRAFT.json (overwriteable) while the D-03 accepted conditions
fail; the immutable audit.json is written only when they all hold and is never
overwritten (T-06-07)."""

import json
from decimal import Decimal
from pathlib import Path

from kcs_core.golden import GoldenProfile

SCHEMA_VERSION = 1
POLICY = "2 decimal places, ROUND_HALF_UP"
FORMULA = "V = L * (A1 + A2) / 2"
LEDGERS = ("approvals", "remaining_approvals", "lift_approvals", "dossier_approvals")
PROVENANCE_FIELDS = (
    "timestamp",
    "driver",
    "core_version",
    "gate",
    "action",
    "summary_text",
    "canonical_payload",
    "reviewer",
)


class AuditError(Exception):
    """Domain error with an errors: list[str] (same shape as StartRunError)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _load(path: Path):
    """Load a UTF-8 JSON artifact; None when absent (tolerate missing files)."""
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _aea_steps(run_dir: Path) -> list[dict]:
    """AEA steps reconstructed from volume.json / remaining_volume.json
    intervals (L/A1/A2/full-precision V/formula/profile_version/displayed) —
    never recomputed (D-04)."""
    profile = GoldenProfile()
    steps: list[dict] = []
    for source, name in (("volume", "volume.json"), ("remaining", "remaining_volume.json")):
        volume = _load(run_dir / name)
        if not volume:
            continue
        for alias, intervals in (volume.get("intervals") or {}).items():
            for i, iv in enumerate(intervals or []):
                v = Decimal(str(iv["volume"]))
                steps.append(
                    {
                        "source": source,
                        "series": alias,
                        "interval_index": i,
                        "L": str(iv["length"]),
                        "A1": str(iv["a1"]),
                        "A2": str(iv["a2"]),
                        "V": str(v),
                        "formula": volume.get("formula") or FORMULA,
                        "profile_version": volume.get("profile_version"),
                        "displayed": str(profile.round_report(v)),
                        "policy": POLICY,
                    }
                )
    return steps


def _remaining_rows(run_dir: Path) -> list[dict]:
    """remaining.json rows as persisted (D-04)."""
    remaining = _load(run_dir / "remaining.json")
    return list((remaining or {}).get("rows") or [])


def _workbook_steps(run_dir: Path) -> list[dict]:
    """Workbook sheet/cell identities from dossier/cell_diff.json when that
    sidecar exists: the first diff, then every remaining diffs[] entry with
    sheet/ref and core/excel values. A missing sidecar invents no cells (D-04)."""
    diff = _load(run_dir / "dossier" / "cell_diff.json")
    if not diff:
        return []
    steps: list[dict] = []
    first = diff.get("first")
    if first:
        steps.append({k: first.get(k) for k in ("sheet", "ref", "core", "excel")})
        diffs = diff.get("diffs") or []
        if diffs and (diffs[0].get("sheet"), diffs[0].get("ref")) == (
            first.get("sheet"),
            first.get("ref"),
        ):
            diffs = diffs[1:]  # the sidecar's first is diffs[0]; copy it once
    else:
        diffs = []
    for d in diffs:
        steps.append({k: d.get(k) for k in ("sheet", "ref", "core", "excel")})
    return steps


def _lift_steps(run_dir: Path) -> list[dict]:
    """Lift locators from previews/*.json components: section_id, lift_index,
    side and component_id so the first divergent lift step is locatable (D-04).
    Real previews group components under each lift band; the band-less shape
    lists them directly."""
    steps: list[dict] = []
    previews = run_dir / "previews"
    if not previews.is_dir():
        return steps
    for f in sorted(previews.glob("*.json")):
        preview = _load(f) or {}
        sid = preview.get("section_id") or f.stem
        lifts = preview.get("lifts")
        if lifts is None:
            lifts = [{"components": preview.get("components") or []}]
        for band in lifts:
            comps = band["components"] if "components" in band else [band]
            for comp in comps:
                steps.append(
                    {
                        "section_id": sid,
                        "lift_index": comp.get("lift_index"),
                        "side": comp.get("side"),
                        "component_id": comp.get("component_id"),
                    }
                )
    return steps


def _mapping(run_dir: Path) -> dict:
    """Effective mapping profile version and rules from the persisted snapshot
    (or profile.json when no snapshot exists)."""
    snapshot = _load(run_dir / "profile_snapshot.json") or _load(run_dir / "profile.json")
    if not snapshot:
        return {"version": None}
    mapping = {
        "version": snapshot.get("mapping_version")
        or snapshot.get("version")
        or snapshot.get("profile_version"),
    }
    for key in ("profile_version", "gap_tolerance", "units", "units_confirmed", "rules"):
        if key in snapshot:
            mapping[key] = snapshot[key]
    return mapping


def _geometry(run_dir: Path) -> list[dict]:
    """Effective geometry chain per confirmed summary (D-02): roles order plus
    closures, ordered x/y coordinate strings, accepted repairs/lobes/closures,
    and the persisted area kinds (components, exceptions, exclusions) from
    areas.json when computed. Entities not selected into roles/closures are
    omitted — never the whole discovered CAD region. PDF/image sections keep
    their calibration evidence: source/page/region, the calibration block
    (anchors, s_h/s_v, tim/datum), its hash, the transform and the raster-draft
    provenance are projected from the summary, never recomputed or invented
    (ING-05, D-05, D-06, D-10, D-13)."""
    areas = _load(run_dir / "areas.json") or {}
    sections: list[dict] = []
    summaries = run_dir / "summaries"
    if not summaries.is_dir():
        return sections
    for f in sorted(summaries.glob("*.json")):
        summary = _load(f) or {}
        sid = summary.get("section_id") or f.stem
        selected: list[str] = []
        for handles in (summary.get("roles") or {}).values():
            selected.extend(handles)
        selected.extend(summary.get("closures") or [])
        entities = summary.get("entities") or {}
        chain: list[dict] = []
        for h in selected:
            if any(e["handle"] == h for e in chain):
                continue
            ent = entities.get(h)
            if ent is None:
                continue
            chain.append(
                {
                    "handle": h,
                    "dxftype": ent.get("dxftype"),
                    "points": [{"x": p.get("x"), "y": p.get("y")} for p in ent.get("points") or []],
                }
            )
        section_areas = (areas.get("sections") or {}).get(sid) or {}
        entry = {
            "section_id": sid,
            "station": summary.get("station"),
            "roles": summary.get("roles") or {},
            "closures": summary.get("closures") or [],
            "lobes": summary.get("lobes") or [],
            "repairs": summary.get("repairs") or [],
            "entities": chain,
            "kinds": section_areas.get("kinds") or {},
        }
        # Projection only: copy the summary's PDF evidence when present; a CAD
        # summary carries none of these keys (T-07-02, T-07-06).
        for key in (
            "source",
            "page",
            "region",
            "calibration",
            "calibration_hash",
            "transform",
            "raster_draft",
        ):
            if key in summary:
                entry[key] = summary[key]
        sections.append(entry)
    return sections


def _culvert_rule_ids(run_dir: Path, kind: str) -> tuple[list[str], str | None]:
    """The rule ids an approved-and-current table of one kind offers, or the
    pending field naming why it offers none (D-13, AUD-03).

    A row trace has to say which conversion/rounding rule grounds it, and when no
    approved table does, that is an explicit named pending — never a silently
    absent key and never a default rule."""
    from kcs_core.culvert_output import approved_rule

    table = approved_rule(run_dir, kind)
    if not table:
        return [], f"{kind} rule table has no approved-and-current token (D-13)"
    ids = sorted(
        str(rule.get("rule_id") or "") for rule in table.get("rules") or [] if rule.get("rule_id")
    )
    return ids, None if ids else f"{kind} rule table names no rule id (D-13)"


def _culvert_rows(run_dir: Path) -> list[dict]:
    """One trace per reconcile row (AUD-03): the identity, the locator and source
    sha256 the value was read from, the formula and the operands it names, the
    conversion and rounding rule ids that ground it, the adjustment decision id
    and the group decision id — each absent one as an explicit pending field.

    Read from rows.json and the approval ledger only: the path is joined directly
    because `culvert_reconcile.rows_path` re-hashes the recorded sources and the
    builder must never mutate run.json (D-01, D-03)."""
    from kcs_core.culvert_reconcile import _effective_tokens

    payload = _load(run_dir / "culvert" / "reconcile" / "rows.json")
    if not isinstance(payload, dict):
        return []
    tokens = _effective_tokens(run_dir)
    converted, conversion_pending = _culvert_rule_ids(run_dir, "conversion")
    rounded, rounding_pending = _culvert_rule_ids(run_dir, "rounding")
    traces: list[dict] = []
    for row in payload.get("rows") or []:
        source = (row.get("bvtc") or {}).get("source") or {}
        takeoff = row.get("takeoff") or {}
        refs = takeoff.get("rule_refs") if isinstance(takeoff.get("rule_refs"), dict) else {}
        group_id = str(row.get("group_id") or "")
        trace = {
            "row_id": str(row.get("row_id") or ""),
            "group_id": group_id,
            "material": row.get("material"),
            "component": row.get("component"),
            "unit": row.get("unit"),
            "status": str(row.get("status") or ""),
            "locator": source,
            "takeoff_scope_id": takeoff.get("scope_id"),
            "source_sha256": source.get("source_sha256"),
            "formula": takeoff.get("formula"),
            "operands": sorted(
                {
                    str(value)
                    for key in ("member_formulas", "roles", "rules")
                    for value in (refs.get(key) or [])
                }
            ),
            "rule_refs": refs,
            "conversion_rule_ids": converted,
            "rounding_rule_ids": rounded,
            "decision_id": (tokens.get(group_id) or {}).get("summary_hash"),
            "adjustment_decision_id": (row.get("adjustment") or {}).get("decision_id"),
            "pending": list(row.get("unresolved") or []),
        }
        trace["pending"].extend(
            field
            for field, value in (
                ("formula", trace["formula"]),
                ("operands", trace["operands"]),
                ("locator", source.get("address") or source.get("sheet")),
                ("source_sha256", trace["source_sha256"]),
                ("decision_id", trace["decision_id"]),
                ("conversion_rule_ids", converted),
                ("rounding_rule_ids", rounded),
            )
            if not value
        )
        for pending in (conversion_pending, rounding_pending):
            if pending:
                trace["pending"].append(pending)
        traces.append(trace)
    return traces


def _culvert_export(run_dir: Path) -> dict | None:
    """The accepted whole-set export of the released export id (AUD-03, D-14):
    every member of the accepted directory with its LIVE sha256, the id it was
    released under and the set directory that holds it — the six files, which is
    what makes the set auditable rather than merely present.

    Located by the release decision's own export id, never by newest-file mtime
    (Pitfall 8)."""
    from kcs_core.culvert_output import accepted_set, released_export_id
    from kcs_core.run import sha256_file

    export_id = released_export_id(run_dir)
    if not export_id:
        return None
    accepted = accepted_set(run_dir, export_id)
    if accepted is None:
        return None
    manifest = _load(accepted / "export.json") or {}
    kinds = {
        str(entry.get("name") or ""): str(entry.get("kind") or "output")
        for entry in manifest.get("files") or []
    }
    return {
        "export_id": export_id,
        "set": accepted.name,
        "files": [
            {
                "path": path.name,
                "sha256": sha256_file(path),
                "kind": kinds.get(path.name, "manifest"),
            }
            for path in sorted(accepted.iterdir())
            if path.is_file()
        ],
    }


def _outputs(run_dir: Path) -> dict:
    """Official output identities: the committed DWG output path and the
    promoted dossier pair hashes when present (never file bytes, D-01)."""
    from kcs_core.run import sha256_file

    out: dict = {}
    commit = _load(run_dir / "commit.json") or {}
    if commit.get("output_path"):
        out["dwg_output_path"] = commit["output_path"]
    dossier = run_dir / "dossier"
    promoted: list[dict] = []
    if dossier.is_dir():
        for xlsm in sorted(dossier.glob("*.xlsm")):
            pdf = xlsm.with_suffix(".pdf")
            promoted.append(
                {
                    "xlsm": xlsm.name,
                    "xlsm_sha256": sha256_file(xlsm),
                    "pdf": pdf.name if pdf.exists() else None,
                    "pdf_sha256": sha256_file(pdf) if pdf.exists() else None,
                }
            )
    if promoted:
        out["promoted"] = promoted
    export = _culvert_export(run_dir)
    if export:
        out["culvert_export"] = export
    return out


def _golden_rows(run_dir: Path) -> list[dict]:
    """golden_state.json history as persisted (D-08: rows are never erased)."""
    state = _load(run_dir / "golden_state.json")
    rows = state.get("rows") if isinstance(state, dict) else state
    return list(rows or [])


def _current_fingerprint() -> str:
    """Recompute the golden gate fingerprint over the committed fixtures so a
    stale passing golden_state row cannot license acceptance (D-08)."""
    from kcs_core.golden_gate import FIXTURE_NAMES, fingerprint, fixtures_dir
    from kcs_core.run import sha256_file

    return fingerprint(
        [{"name": n, "sha256": sha256_file(fixtures_dir() / n)} for n in FIXTURE_NAMES]
    )


def _lift_range_blockers(run_dir: Path) -> list[str]:
    """A commit.json needs an approved lift range token still valid against the
    current preview hashes (D-16)."""
    from kcs_core.lift import LiftError, _target_section_ids, range_canonical
    from kcs_core.profile import token_valid

    try:
        canonical = range_canonical(run_dir, _target_section_ids(run_dir))
    except LiftError as e:
        return list(e.errors)
    tokens = _load(run_dir / "lift_approvals.json") or []
    if not any(
        t.get("approved") is True and t.get("gate") == "range" and token_valid(t, canonical)
        for t in tokens
    ):
        return ["lift: commit.json exists without a valid approved range token (D-16)"]
    return []


def _dossier_blockers(run_dir: Path) -> list[str]:
    """A promoted dossier pair needs an approved promote record matching both
    file hashes (D-03)."""
    from kcs_core.run import sha256_file

    dossier = run_dir / "dossier"
    if not dossier.is_dir():
        return []
    rows = [
        t for t in (_load(run_dir / "dossier_approvals.json") or []) if t.get("gate") == "promote"
    ]
    recorded = {
        (r.get("xlsm_sha256"), r.get("pdf_sha256")) for r in rows if r.get("approved") is True
    }
    reasons: list[str] = []
    for xlsm in sorted(dossier.glob("*.xlsm")):
        pdf = xlsm.with_suffix(".pdf")
        if not pdf.exists():
            reasons.append(f"dossier: promoted pair incomplete (no pdf beside {xlsm.name}) (D-03)")
            continue
        pair = (sha256_file(xlsm), sha256_file(pdf))
        if pair not in recorded:
            reasons.append(
                f"dossier: promoted pair {xlsm.name} lacks an approved promote record (D-03)"
            )
    return reasons


def _run_domain(run_dir: Path) -> str:
    """Which accepted-conditions set applies, from OBSERVABLE ARTEFACTS only
    (AUD-03, RESEARCH open question 1): a `culvert/` tree means the culvert
    domain, a `tabular.json` means the earthwork domain, both means both.

    The discriminator is never a new `run.json` field — recording a domain in
    the manifest would be a schema change, and a run that carries only PDF
    evidence belongs to neither and keeps the earthwork conditions it has always
    had (`none`)."""
    run_dir = Path(run_dir)
    has_culvert = (run_dir / "culvert").is_dir()
    has_earthwork = (run_dir / "tabular.json").exists()
    if has_culvert and has_earthwork:
        return "both"
    if has_culvert:
        return "culvert"
    return "earthwork" if has_earthwork else "none"


def _reference_token_current(run_dir: Path, reference: dict) -> bool:
    """True when the latest approved culvert_reference row still hashes the closed
    set now on disk (D-15 step 1). A re-close or any edit re-hashes the payload, so
    a token over content the run no longer holds licenses nothing."""
    from kcs_core.profile import summary_hash

    for row in reversed(_load(run_dir / "approvals.json") or []):
        if (
            isinstance(row, dict)
            and row.get("gate") == "culvert_reference"
            and row.get("approved") is True
        ):
            return row.get("summary_hash") == summary_hash(reference)
    return False


def _culvert_blockers(run_dir: Path) -> list[str]:
    """The culvert-domain accepted conditions (AUD-03, REC-03/D-13, D-15, D-14).

    The step-1 reference condition stays until the set is closed AND its
    culvert_reference token still matches the closed payload — a closed-but-stale
    token is not a closed reference. Step 2 is the whole-set release: the staged
    set's own D-14 conditions (both workbooks, both PDFs, both content checks, the
    purchase rules and every settled purchase group, the release token over the
    actual file hashes) and the accepted set that release wrote.

    Both halves come from `culvert_output` so the pack and the release op can never
    disagree about what OFFICIAL means; nothing here touches the recorded sources,
    so the builder still never mutates run.json (D-03)."""
    from kcs_core.culvert_output import (
        accepted_set,
        official_blockers,
        reference_blockers,
        released_export_id,
    )

    run_dir = Path(run_dir)
    reasons = reference_blockers(run_dir)
    export_id = released_export_id(run_dir)
    if not export_id:
        reasons.append(
            "culvert: no culvert_release decision covers a whole staged set: a "
            "closed reference set is step 1 only (D-15 step 2)"
        )
        return reasons
    reasons.extend(official_blockers(run_dir, export_id))
    if accepted_set(run_dir, export_id) is None:
        reasons.append(
            f"culvert: released set {export_id} has no accepted output under "
            "run/culvert/output (D-14)"
        )
    return reasons


def _accepted_blockers(run_dir: Path, domain: str | None = None) -> list[str]:
    """Unresolved D-03 conditions that keep the pack a draft. Every gate reads
    persisted JSON only: the recorded run status (never re-hashing sources —
    the builder must not mutate run.json), areas run_status when areas.json
    exists, a fresh both-fixture golden pass with the current fingerprint, the
    lift range token when a commit.json exists, and the dossier promote record
    when a promoted pair exists (D-03, T-06-04).

    AUD-03: the both-fixture golden row is an EARTHWORK condition. It is
    appended unless the run is culvert-only, so a culvert run created from a PDF
    and an XLSX is never blocked by fixtures it does not have while every run
    that carries tabular data still demands them (add-alongside, never a check
    deletion). The culvert domain adds its own conditions instead."""
    run_dir = Path(run_dir)
    domain = domain or _run_domain(run_dir)
    reasons: list[str] = []
    run = _load(run_dir / "run.json") or {}
    if run.get("status") != "active":
        reasons.append(f"sources: run status {run.get('status')}")
    areas = _load(run_dir / "areas.json")
    if areas is not None and areas.get("run_status") != "complete":
        reasons.append(f"areas: run_status {areas.get('run_status')}")

    if domain != "culvert":
        state = _load(run_dir / "golden_state.json")
        rows = state.get("rows") if isinstance(state, dict) else state
        if not rows:
            reasons.append("golden: no passing both-fixture verify (run kcs verify)")
        else:
            last = rows[-1]
            if last.get("result") != "pass":
                reasons.append("golden: latest verify failed (run kcs verify)")
            elif last.get("fingerprint") != _current_fingerprint():
                reasons.append("golden: passing fingerprint is stale (re-run kcs verify)")

    if (run_dir / "commit.json").exists():
        reasons.extend(_lift_range_blockers(run_dir))
    reasons.extend(_dossier_blockers(run_dir))
    if domain in ("culvert", "both"):
        reasons.extend(_culvert_blockers(run_dir))
    return reasons


def _decision_key(ledger: str, row: dict) -> str:
    """Content key a row must match against _current_hashes (D-15).

    Derived from the ledger's vocabulary, not from the row's own gate/action
    fields: real D-14 tokens name the approving action verbatim (a lift range
    token carries gate/action range/range, a manifest token
    print_manifest/print_manifest, an overrun token gate=overrun), so keying on
    those fields never matched the current-content lookup and every production
    token classified stale. Matching only — gate/action are never written back
    or invented (D-14)."""
    sid = row.get("section_id") or row.get("section")
    if ledger == "approvals":
        # ING-05: PDF/image approvals are their own gates — a calibration token
        # and a geometry token must never share the areas:confirm lookup (D-14,
        # D-15); a CAD confirm row carries neither gate and keys as before.
        gate = row.get("gate")
        if gate == "pdf_calibration":
            return f"pdf:calibration:{sid}" if sid else "pdf:calibration"
        if gate == "pdf_geometry":
            return f"pdf:geometry:{sid}" if sid else "pdf:geometry"
        # Phase 09 (D-16 two content keys): culvert evidence gates are their
        # own namespace — a culvert token must never fall through to the
        # areas:confirm lookup, which would license the wrong domain (T-09-07).
        if gate == "culvert_extract":
            eid = row.get("evidence_id") or sid
            return f"culvert:extract:{eid}" if eid else "culvert:extract"
        if gate == "culvert_operand":
            oid = row.get("evidence_id") or row.get("operand_id") or sid
            return f"culvert:operand:{oid}" if oid else "culvert:operand"
        if gate == "culvert_scope":
            comp = row.get("component") or sid
            return f"culvert:scope:{comp}" if comp else "culvert:scope"
        if gate == "culvert_convention":
            region = row.get("region_id") or sid
            return f"culvert:convention:{region}" if region else "culvert:convention"
        # Phase 11 (D-13/D-16): rule tables and line groups are their own content
        # keys, registered BEFORE the areas:confirm fall-through so a takeoff
        # token is never looked up in the earthwork namespace (Pitfall 9).
        if gate == "culvert_rule":
            kind = row.get("kind") or sid
            return f"culvert:rule:{kind}" if kind else "culvert:rule"
        if gate == "culvert_takeoff":
            scope = row.get("scope_id") or sid
            return f"culvert:takeoff:{scope}" if scope else "culvert:takeoff"
        # Phase 12 (D-04/D-16): a reconciliation group is its own content key,
        # registered BEFORE the areas:confirm fall-through so a reconcile token
        # is never looked up in the earthwork namespace (Pitfall 6).
        if gate == "culvert_reconcile":
            group = row.get("group_id") or sid
            return f"culvert:reconcile:{group}" if group else "culvert:reconcile"
        # Phase 12 (D-13/D-15 step 1): the closed reference set is ONE content key
        # of its own, registered BEFORE the areas:confirm fall-through so the
        # step-1 token can never be read as an earthwork areas confirm and never
        # inherits another gate's content (Pitfall 6).
        if gate == "culvert_reference":
            return "culvert:reference"
        # Phase 12 (D-14/D-15 step 2): the whole-set release is ONE content key per
        # export id, registered BEFORE the areas:confirm fall-through so a release
        # token is never looked up in the earthwork namespace and the step-1
        # reference token can never satisfy it (Pitfall 6).
        if gate == "culvert_release":
            eid = row.get("export_id") or (row.get("canonical_payload") or {}).get("export_id")
            return f"culvert:release:{eid}" if eid else "culvert:release"
        return f"areas:confirm:{sid}" if sid else "areas:confirm"
    if ledger == "remaining_approvals":
        return "remaining:approve"
    if ledger == "lift_approvals":
        if row.get("gate") == "range" or row.get("range") or row.get("action") == "range":
            return "lift:range"
        return f"lift:approve:{sid}" if sid else "lift:approve"
    return f"dossier:{row.get('gate') or 'approve'}"


def _current_hashes(run_dir: Path) -> dict[str, str]:
    """Hash of the content each approval gate must match now (D-15), from
    persisted artifacts only."""
    from kcs_core.profile import summary_hash

    current: dict[str, str] = {}
    summaries = run_dir / "summaries"
    if summaries.is_dir():
        for f in sorted(summaries.glob("*.json")):
            data = _load(f)
            sid = (data or {}).get("section_id") or f.stem
            current[f"areas:confirm:{sid}"] = summary_hash(data)
            # ING-05: the PDF calibration gate matches the calibration block
            # and the geometry gate the full summary (D-14/D-15 content-hash
            # contract); a CAD summary has no calibration block and adds none.
            cal = (data or {}).get("calibration")
            if isinstance(cal, dict):
                current[f"pdf:calibration:{sid}"] = summary_hash(cal)
                current[f"pdf:geometry:{sid}"] = summary_hash(data)
    # Phase 09 (D-16): a culvert extract token matches its proposal JSON now on
    # disk; operand hashes land with plan 09-06.
    culvert_proposals = run_dir / "culvert" / "proposals"
    if culvert_proposals.is_dir():
        for f in sorted(culvert_proposals.glob("*.json")):
            data = _load(f)
            eid = (data or {}).get("evidence_id") or f.stem
            current[f"culvert:extract:{eid}"] = summary_hash(data)
    # PDF-05/D-06: a grid approved through the same culvert_extract gate
    # matches its grid JSON now on disk; edit_grid rewrites it so a stale row
    # classifies as edited, never effective.
    culvert_grids = run_dir / "culvert" / "grids"
    if culvert_grids.is_dir():
        for f in sorted(culvert_grids.glob("*.json")):
            data = _load(f)
            gid = (data or {}).get("grid_id") or f.stem
            current[f"culvert:extract:{gid}"] = summary_hash(data)
    # D-16: an xlsx cell record approved through the same culvert_extract gate
    # matches its own cell dict now on disk (the id space is shared with the
    # pdf proposals and the grid cells).
    culvert_xlsx = run_dir / "culvert" / "xlsx"
    if culvert_xlsx.is_dir():
        for f in sorted(culvert_xlsx.glob("*.json")):
            payload = _load(f)
            for cell in (payload or {}).get("cells") or []:
                cid = str(cell.get("id") or "")
                if cid:
                    current[f"culvert:extract:{cid}"] = summary_hash(cell)
    # PDF-06/D-13: a convention token matches its stored convention table; a
    # re-proposal rewrites it so the token classifies as edited (D-14).
    conventions_dir = run_dir / "culvert" / "conventions"
    if conventions_dir.is_dir():
        for f in sorted(conventions_dir.glob("*.json")):
            data = _load(f)
            rid = (data or {}).get("region_id") or f.stem
            current[f"culvert:convention:{rid}"] = summary_hash(data)
    # D-14/D-16: a culvert_operand token matches the operand-eligible view
    # recomputed over the CURRENT evidence and convention content with the
    # stored field list — any later edit or re-proposal stale-dates it (T-09-07).
    operands_dir = run_dir / "culvert" / "operands"
    if operands_dir.is_dir():
        from kcs_core.culvert import operand_view

        for f in sorted(operands_dir.glob("*.json")):
            stored = _load(f)
            if not isinstance(stored, dict):
                continue
            eid = str(stored.get("evidence_id") or f.stem)
            try:
                view = operand_view(
                    run_dir, eid, field_ids=list(stored.get("field_ids") or [])
                )
            except Exception:
                continue  # evidence or convention gone: no current hash, stale
            current[f"culvert:operand:{eid}"] = summary_hash(view)
    # PDF-03/D-04: a culvert_scope token matches its component's slice of
    # scope.json, so approving one component never stale-dates another's token.
    from kcs_core.culvert import SCOPE_COMPONENTS

    scope = _load(run_dir / "culvert" / "scope.json")
    if isinstance(scope, dict):
        for comp in SCOPE_COMPONENTS:
            block = scope.get(comp)
            if isinstance(block, dict) and "confirmed" in block:
                current[f"culvert:scope:{comp}"] = summary_hash(block)
    # Phase 11 (D-13/D-16): a culvert_rule token matches its stored rule table and
    # a culvert_takeoff token its persisted line group — one hash per kind and per
    # scope_id, so editing a rule or a group's roles stale-dates only that key.
    rules_dir = run_dir / "culvert" / "rules"
    if rules_dir.is_dir():
        for f in sorted(rules_dir.glob("*.json")):
            data = _load(f)
            kind = (data or {}).get("kind") or f.stem
            current[f"culvert:rule:{kind}"] = summary_hash(data)
    takeoff_lines = _load(run_dir / "culvert" / "takeoff" / "lines.json")
    if isinstance(takeoff_lines, dict):
        for group in takeoff_lines.get("groups") or []:
            scope = str(group.get("scope_id") or "")
            if scope:
                current[f"culvert:takeoff:{scope}"] = summary_hash(group)
    # Phase 12 (D-04): a culvert_reconcile token matches its group's slice of
    # rows.json, so editing one group's rows stale-dates only that group.
    reconcile = _load(run_dir / "culvert" / "reconcile" / "rows.json")
    if isinstance(reconcile, dict):
        from kcs_core.culvert_reconcile import group_payload, group_slices

        for group_id, members in group_slices(reconcile.get("rows") or []).items():
            current[f"culvert:reconcile:{group_id}"] = summary_hash(
                group_payload(group_id, members)
            )
    # Phase 12 (D-13/D-15 step 1): a culvert_reference token matches the reference
    # set now on disk, so a re-close or any edit re-hashes it and the step-1 token
    # stale-dates itself instead of licensing content it never saw.
    reference = _load(run_dir / "culvert" / "reference.json")
    if isinstance(reference, dict):
        current["culvert:reference"] = summary_hash(reference)
    # Phase 12 (D-15 step 2): a culvert_release token matches the sha256 the export
    # recorded for the whole staged set of its export id — re-exporting any member
    # rewrites the manifest, so the release stale-dates itself instead of licensing
    # bytes it never saw.
    from kcs_core.culvert_output import OutputError, release_payload, staged_entries

    for manifest_path in sorted((run_dir / "culvert" / "output" / "staging").glob("*/export.json")):
        eid = manifest_path.parent.name
        try:
            entries = staged_entries(run_dir, eid)  # re-hashes; reads no source
        except OutputError:
            continue  # a member moved: no current hash, so the decision is stale
        current[f"culvert:release:{eid}"] = summary_hash(
            release_payload(eid, {"files": entries})
        )
    remaining = _load(run_dir / "remaining.json")
    if remaining and remaining.get("remaining_payload_hash"):
        current["remaining:approve"] = remaining["remaining_payload_hash"]
    previews = run_dir / "previews"
    if previews.is_dir():
        for f in sorted(previews.glob("*.json")):
            data = _load(f)
            sid = (data or {}).get("section_id") or f.stem
            current[f"lift:approve:{sid}"] = summary_hash(data)
    if (run_dir / "sections.json").exists():
        try:
            from kcs_core.lift import LiftError, _target_section_ids, range_canonical

            current["lift:range"] = summary_hash(
                range_canonical(run_dir, _target_section_ids(run_dir))
            )
        except LiftError:
            pass
    manifest = _load(run_dir / "dossier" / "print_manifest.json")
    if manifest:
        current["dossier:print_manifest"] = summary_hash(manifest)
    return current


def classify_decisions(ledgers: dict, current_hashes: dict) -> list[dict]:
    """Flatten the four approval ledgers in stable order (approvals,
    remaining_approvals, lift_approvals, dossier_approvals) and annotate every
    row with decision + reason (D-15). Legacy rows missing D-14/D-16 provenance
    fields get provenance legacy and a missing list; no field is ever invented
    (D-14). Output rows keep the flattened order."""
    flat: list[tuple[str, dict]] = []
    for ledger in LEDGERS:
        for raw in ledgers.get(ledger) or []:
            flat.append((ledger, dict(raw)))

    keyed = [(row, _decision_key(ledger, row)) for ledger, row in flat]
    groups: dict[str, list[int]] = {}
    for i, (_, key) in enumerate(keyed):
        groups.setdefault(key, []).append(i)

    rows: list[dict] = []
    for i, (row, key) in enumerate(keyed):
        out = dict(row)
        idxs = groups[key]
        later_approved = [j for j in idxs if j > i and keyed[j][0].get("approved") is True]
        if row.get("approved") is not True:
            decision, reason = "rejected", "approved is false"
        elif later_approved and keyed[later_approved[0]][0].get("summary_hash") != row.get(
            "summary_hash"
        ):
            decision = "superseded"
            reason = "replaced by a later approved row for the same gate"
            out["replacing_hash"] = keyed[later_approved[0]][0].get("summary_hash")
        else:
            # Last approved row for the gate, or a later row re-approved the
            # identical content: the row still stands if it matches the
            # current content hash (D-15).
            cur = current_hashes.get(key)
            if cur is not None and row.get("summary_hash") == cur:
                decision, reason = "effective", "summary hash matches current content"
            elif cur is None:
                decision, reason = "stale", "no current content hash available for this gate"
            else:
                decision, reason = "stale", "summary hash differs from current content"
                out["current_hash"] = cur
        out["decision"] = decision
        out["reason"] = reason
        missing = [f for f in PROVENANCE_FIELDS if f not in row]
        out["provenance"] = "legacy" if missing else "current"
        if missing:
            out["missing"] = missing
        rows.append(out)
    return rows


def write_audit(run_dir: Path) -> Path:
    """Build the audit pack and return the written path: audit-DRAFT.json
    (overwriteable) while any D-03 condition fails, else the immutable
    audit.json."""
    payload = build_audit(run_dir)
    name = "audit-DRAFT.json" if payload["kind"] == "draft" else "audit.json"
    return Path(run_dir) / name


def audit_payload(run_dir: Path) -> dict:
    """Assemble the audit payload WITHOUT writing anything (D-01, T-06-04).

    The whole-set promotion needs the same accepted/draft verdict the pack
    carries, but it must not leave an accepted `audit.json` behind for a set that
    then fails to promote — so the verdict is readable on its own and
    `build_audit` is the only writer (D-14)."""
    run_dir = Path(run_dir)
    run = _load(run_dir / "run.json") or {}
    domain = _run_domain(run_dir)
    checkpoints = _accepted_blockers(run_dir, domain)
    ledgers = {name: _load(run_dir / f"{name}.json") or [] for name in LEDGERS}
    history = classify_decisions(ledgers, _current_hashes(run_dir))
    effective: dict[str, dict] = {}
    i = 0
    for ledger in LEDGERS:
        for raw in ledgers[ledger]:
            row = history[i]
            i += 1
            if row["decision"] == "effective":
                effective[_decision_key(ledger, raw)] = row
    payload = {
        "schema_version": SCHEMA_VERSION,
        "kind": "draft" if checkpoints else "accepted",
        # AUD-03: the domain the conditions above were applied for, recorded so a
        # reader can see WHICH condition set produced this pack.
        "domain": domain,
        "run_id": run.get("run_id"),
        "sources": [
            {
                "path": s.get("path"),
                "size": s.get("size"),
                "sha256": s.get("sha256"),
                "file_type": s.get("file_type"),
                "role": s.get("role"),
            }
            for s in run.get("sources", [])
        ],
        "mapping": _mapping(run_dir),
        "geometry": _geometry(run_dir),
        "quantities": {
            "aea": _aea_steps(run_dir),
            "remaining": _remaining_rows(run_dir),
            "lift": _lift_steps(run_dir),
            "workbook": _workbook_steps(run_dir),
            # AUD-03: the culvert domain traces its own numbers — one row per
            # reconcile row, each operand/rule/pending named.
            "culvert": _culvert_rows(run_dir),
        },
        "outputs": _outputs(run_dir),
        "golden": _golden_rows(run_dir),
        "approvals": {"history": history, "effective": effective},
        "checkpoints": checkpoints,
    }
    return payload


def build_audit(run_dir: Path) -> dict:
    """Build the audit pack from persisted artifacts and write it: the
    overwriteable audit-DRAFT.json while any D-03 condition fails, otherwise
    the immutable audit.json (an existing accepted audit.json is never
    overwritten — AuditError). Reads run.json, the mapping snapshot,
    summaries/*.json, areas.json, volume.json, remaining.json,
    remaining_volume.json, previews/*.json, commit.json, dossier sidecars,
    golden_state.json and the approval ledgers only — never a source file,
    never compute_aea/compute_areas (D-01, T-06-04)."""
    from kcs_core.dossier import _write_json_atomic  # lazy: avoids the audit<->dossier cycle

    run_dir = Path(run_dir)
    payload = audit_payload(run_dir)
    if payload["kind"] != "accepted":
        _write_json_atomic(run_dir / "audit-DRAFT.json", payload)
    else:
        accepted = run_dir / "audit.json"
        if accepted.exists():
            raise AuditError(
                [f"audit.json already exists: {accepted}; an accepted audit is immutable (D-03)"]
            )
        _write_json_atomic(accepted, payload)
    return payload
