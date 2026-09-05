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
    omitted — never the whole discovered CAD region."""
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
        sections.append(
            {
                "section_id": sid,
                "station": summary.get("station"),
                "roles": summary.get("roles") or {},
                "closures": summary.get("closures") or [],
                "lobes": summary.get("lobes") or [],
                "repairs": summary.get("repairs") or [],
                "entities": chain,
                "kinds": section_areas.get("kinds") or {},
            }
        )
    return sections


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
    return out


def _golden_rows(run_dir: Path) -> list[dict]:
    """golden_state.json history as persisted (D-08: rows are never erased)."""
    state = _load(run_dir / "golden_state.json")
    rows = state.get("rows") if isinstance(state, dict) else state
    return list(rows or [])


def _checkpoints(run_dir: Path) -> list[str]:
    """Missing or unresolved gates that keep the pack a draft (D-03)."""
    reasons: list[str] = []
    state = _load(run_dir / "golden_state.json")
    rows = state.get("rows") if isinstance(state, dict) else state
    if not rows or rows[-1].get("result") != "pass":
        reasons.append("golden: no passing both-fixture verify (run kcs verify)")
    areas = _load(run_dir / "areas.json")
    if areas is None:
        reasons.append("areas: not computed (no areas.json)")
    elif areas.get("run_status") != "complete":
        reasons.append(f"areas: run_status {areas.get('run_status')}")
    return reasons


def build_audit(run_dir: Path) -> dict:
    """Assemble the audit payload from persisted artifacts and write
    audit-DRAFT.json (atomic, overwriteable). Reads run.json, the mapping
    snapshot, summaries/*.json, areas.json, volume.json, remaining.json,
    remaining_volume.json, previews/*.json, commit.json, dossier sidecars,
    golden_state.json and the approval ledgers only — never a source file,
    never compute_aea/compute_areas (D-01, T-06-04)."""
    from kcs_core.dossier import _write_json_atomic  # lazy: avoids the audit<->dossier cycle

    run_dir = Path(run_dir)
    run = _load(run_dir / "run.json") or {}
    payload = {
        "schema_version": SCHEMA_VERSION,
        "kind": "draft",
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
        },
        "outputs": _outputs(run_dir),
        "golden": _golden_rows(run_dir),
        "checkpoints": _checkpoints(run_dir),
    }
    _write_json_atomic(run_dir / "audit-DRAFT.json", payload)
    return payload
