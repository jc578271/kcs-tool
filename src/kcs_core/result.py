"""Result dataclasses and JSON writers. Every Decimal serializes as a string
(D-14); ensure_ascii=False preserves Vietnamese headers/sheets (ING-06). Files
land only under the run directory."""

import json
from decimal import Decimal
from pathlib import Path

from kcs_core.calc import InterpolatedRow, IntervalResult, VolumeResult
from kcs_core.station import Station
from kcs_core.tabular import SeriesMapping, TabularMapping, TabularTable, TableRow


def _to_dict(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    # Phase 3 geometry/confirmation types. Lazy imports avoid the
    # result <-> profile/area import cycle (profile/area import result writers).
    from kcs_core.area import StationArea
    from kcs_core.cad import CadEntity, DxfModel
    from kcs_core.geometry import SectionProposal
    from kcs_core.lift import LiftProfile
    from kcs_core.profile import ApprovalToken, MappingProfile
    from kcs_core.reconcile import ReconcileRow

    if isinstance(obj, DxfModel):
        return {
            "path": str(obj.path),
            "insunits": obj.insunits,
            "measurement": obj.measurement,
            "entities": [_to_dict(e) for e in obj.entities],
        }
    if isinstance(obj, CadEntity):
        return {
            "handle": obj.handle,
            "dxftype": obj.dxftype,
            "layer": obj.layer,
            "aci": obj.aci,
            "linetype": obj.linetype,
            "closed": obj.closed,
            "points": [
                {"x": str(p.x), "y": str(p.y), "bulge": str(p.bulge)} for p in obj.points
            ],
            "text": obj.text,
            "insert": [str(obj.insert[0]), str(obj.insert[1])] if obj.insert else None,
        }
    if isinstance(obj, SectionProposal):
        return {
            "section_id": obj.section_id,
            "station": _to_dict(obj.station),
            "confidence": obj.confidence,
            "blocked": obj.blocked,
            "block_reason": obj.block_reason,
            "entities": [_to_dict(e) for e in obj.entities],
        }
    if isinstance(obj, MappingProfile):
        return {
            "schema_version": obj.schema_version,
            "version": obj.version,
            "units": obj.units,
            "gap_tolerance": str(obj.gap_tolerance),
            "rules": [
                {
                    "role": r.role,
                    "layers": r.layers,
                    "colors": r.colors,
                    "linetypes": r.linetypes,
                }
                for r in obj.rules
            ],
        }
    if isinstance(obj, ApprovalToken):
        return {
            "section": obj.section,
            "summary_hash": obj.summary_hash,
            "approved": obj.approved,
            "reviewer": obj.reviewer,
        }
    if isinstance(obj, ReconcileRow):
        return {
            "station": _to_dict(obj.station),
            "bvtc_nen": str(obj.bvtc_nen),
            "prior_nen_total": str(obj.prior_nen_total),
            "remaining_before_current": str(obj.remaining_before_current),
            "selected_k_region_ids": list(obj.selected_k_region_ids),
            "current_lot": str(obj.current_lot),
            "remaining_after_current": str(obj.remaining_after_current),
            "workbook_con_lai": (
                str(obj.workbook_con_lai) if obj.workbook_con_lai is not None else None
            ),
            "workbook_tong_nt": (
                str(obj.workbook_tong_nt) if obj.workbook_tong_nt is not None else None
            ),
            "status": obj.status,
            "overrun_magnitude": (
                str(obj.overrun_magnitude) if obj.overrun_magnitude is not None else None
            ),
            "checkpoints": list(obj.checkpoints),
            "operands": list(obj.operands),
        }
    if isinstance(obj, LiftProfile):
        return {
            "k98_lift_count": obj.k98_lift_count,
            "k98_lift_thickness": str(obj.k98_lift_thickness),
            "k95_lift_thickness": str(obj.k95_lift_thickness),
            "left_extent": str(obj.left_extent),
            "right_extent": str(obj.right_extent),
        }
    if isinstance(obj, StationArea):
        return {
            "station": _to_dict(obj.station),
            "kind": obj.kind,
            "status": obj.status,
            "components": [{**c, "area": str(c["area"])} for c in obj.components],
            "total": str(obj.total) if obj.total is not None else None,
            "exceptions": obj.exceptions,
            "unavailable_reason": obj.unavailable_reason,
        }
    if isinstance(obj, Station):
        return {
            "original": obj.original,
            "metres": str(obj.metres),
            "canonical_id": obj.canonical_id,
        }
    if isinstance(obj, SeriesMapping):
        return {
            "alias": obj.alias,
            "column": obj.column,
            "header": obj.header,
            "address": obj.address,
            "sheet": obj.sheet,
        }
    if isinstance(obj, TabularMapping):
        return {
            "sheet": obj.sheet,
            "station_col": obj.station_col,
            "areas": [_to_dict(a) for a in obj.areas],
        }
    if isinstance(obj, TableRow):
        return {
            "station": _to_dict(obj.station),
            "areas": {k: str(v) for k, v in obj.areas.items()},
            "provenance": obj.provenance,
        }
    if isinstance(obj, TabularTable):
        return {"mapping": _to_dict(obj.mapping), "rows": [_to_dict(r) for r in obj.rows]}
    if isinstance(obj, IntervalResult):
        return {
            "from_m": str(obj.from_m),
            "to_m": str(obj.to_m),
            "length": str(obj.length),
            "a1": str(obj.a1),
            "a2": str(obj.a2),
            "volume": str(obj.volume),
        }
    if isinstance(obj, InterpolatedRow):
        return {
            "metres": str(obj.metres),
            "kind": obj.kind,
            "left_station": str(obj.left_station),
            "right_station": str(obj.right_station),
            "ratio": str(obj.ratio),
            "areas": {k: str(v) for k, v in obj.areas.items()},
        }
    if isinstance(obj, VolumeResult):
        return {
            "range_start": obj.range_start,
            "range_end": obj.range_end,
            "mapping": _to_dict(obj.mapping),
            "profile_version": obj.profile_version,
            "formula": obj.formula,
            "stations": [_to_dict(s) for s in obj.stations],
            "interpolated": [_to_dict(i) for i in obj.interpolated],
            "intervals": {k: [_to_dict(i) for i in v] for k, v in obj.intervals.items()},
            "totals_full": {k: str(v) for k, v in obj.totals_full.items()},
            "totals_displayed": {k: str(v) for k, v in obj.totals_displayed.items()},
        }
    return obj


def _dump(path: Path, obj) -> None:
    path.write_text(
        json.dumps(_to_dict(obj), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def write_tabular(run_dir: Path, table: TabularTable) -> Path:
    path = run_dir / "tabular.json"
    _dump(path, table)
    return path


def write_volume(run_dir: Path, result: VolumeResult) -> Path:
    path = run_dir / "volume.json"
    _dump(path, result)
    return path


def write_sections(run_dir: Path, proposals: list) -> Path:
    path = run_dir / "sections.json"
    _dump(path, {"sections": [_to_dict(p) for p in proposals]})
    return path


def write_profile(run_dir: Path, profile) -> Path:
    path = run_dir / "profile.json"
    _dump(path, profile)
    return path


def write_approvals(run_dir: Path, token) -> Path:
    """Append one approval token to the ledger (create the file if absent)."""
    path = run_dir / "approvals.json"
    if path.exists():
        ledger = json.loads(path.read_text(encoding="utf-8"))
    else:
        ledger = []
    ledger.append(_to_dict(token))
    path.write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


def write_areas(run_dir: Path, payload: dict) -> Path:
    """Persist compute_areas payload (run_status / sections / optional totals)."""
    path = run_dir / "areas.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_remaining(run_dir: Path, rows) -> Path:
    """Persist the reconstructed nền remaining rows and bind an overrun-approval
    hash to their canonical payload (D-04). Each row serializes Decimal as a
    string; remaining_payload_hash pins the exact rows so an overrun token can
    only approve the payload it matched."""
    path = run_dir / "remaining.json"
    payload = {"rows": [_to_dict(r) for r in rows]}
    from kcs_core.profile import summary_hash

    payload["remaining_payload_hash"] = summary_hash({"rows": payload["rows"]})
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


def write_remaining_volume(run_dir: Path, result: VolumeResult) -> Path:
    """Persist the three-series AEA result without clobbering volume.json."""
    path = run_dir / "remaining_volume.json"
    _dump(path, result)
    return path


def write_remaining_approvals(run_dir: Path, token: dict) -> Path:
    """Append one overrun approval token to the remaining_approvals.json ledger
    (analog write_approvals but a separate file so confirm tokens stay valid)."""
    path = run_dir / "remaining_approvals.json"
    if path.exists():
        ledger = json.loads(path.read_text(encoding="utf-8"))
    else:
        ledger = []
    ledger.append(_to_dict(token))
    path.write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


def write_preview(run_dir: Path, section_id: str, canonical: dict) -> Path:
    """Persist a per-section canonical lift preview under previews/{section_id}.json
    (analog write_summary) plus a last-written preview.json copy; both carry the
    same payload. Returns the per-section path."""
    payload = json.dumps(canonical, ensure_ascii=False, indent=2)
    per_section = run_dir / "previews" / f"{section_id}.json"
    per_section.parent.mkdir(parents=True, exist_ok=True)
    per_section.write_text(payload, encoding="utf-8")
    (run_dir / "preview.json").write_text(payload, encoding="utf-8")
    return per_section


def write_lift_profile(run_dir: Path, profile) -> Path:
    path = run_dir / "lift_profile.json"
    _dump(path, profile)
    return path


def write_lift_approvals(run_dir: Path, token: dict) -> Path:
    """Append one lift approval token (section or range) to the lift_approvals.json
    ledger (analog write_approvals but a separate file so confirm tokens stay
    valid; D-13, D-16)."""
    path = run_dir / "lift_approvals.json"
    if path.exists():
        ledger = json.loads(path.read_text(encoding="utf-8"))
    else:
        ledger = []
    ledger.append(_to_dict(token))
    path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_commit(run_dir: Path, payload: dict) -> Path:
    """Write the single atomic commit.json instruction payload for one new DWG
    copy under the run (LAY-02, D-16). Core never writes a .dwg itself."""
    path = run_dir / "commit.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_summary(run_dir: Path, section_id: str, summary: dict) -> Path:
    path = run_dir / "summaries" / f"{section_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


def load_tabular(run_dir: Path) -> TabularTable:
    """Reconstruct a TabularTable from the persisted tabular.json so the volume
    command can compute without re-reading the source."""
    data = json.loads((run_dir / "tabular.json").read_text(encoding="utf-8"))
    m = data["mapping"]
    mapping = TabularMapping(
        sheet=m["sheet"],
        station_col=m["station_col"],
        areas=[
            SeriesMapping(a["alias"], a["column"], a["header"], a["address"], a.get("sheet"))
            for a in m["areas"]
        ],
    )
    rows = []
    for r in data["rows"]:
        st = Station(
            r["station"]["original"],
            Decimal(r["station"]["metres"]),
            r["station"]["canonical_id"],
        )
        rows.append(
            TableRow(
                station=st,
                areas={k: Decimal(v) for k, v in r["areas"].items()},
                provenance=r["provenance"],
            )
        )
    return TabularTable(mapping=mapping, rows=rows)
