"""Per-section per-kind areas from confirmed summaries (GEO-01, D-07, D-12,
D-16). Only simple valid polygons from confirmed entities and closures enter
approved totals; invalid components stay named exceptions. A source handle on
two confirmed summaries is refused (D-03)."""

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from shapely import is_valid, is_valid_reason
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

from kcs_core.profile import token_valid
from kcs_core.station import Station


class AreaError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class StationArea:
    station: Station
    kind: str
    status: str
    components: list
    total: Decimal | None
    exceptions: list
    unavailable_reason: str | None = None


def _all_handles(summary) -> list[str]:
    handles: list[str] = []
    for hs in summary.get("roles", {}).values():
        handles.extend(hs)
    handles.extend(summary.get("closures", []))
    return handles


def _owned_handles(summary) -> list[str]:
    """Handles this section owns after applying the assignment (D-03)."""
    sid = summary["section_id"]
    assignment = summary.get("assignment", {})
    return [h for h in _all_handles(summary) if assignment.get(h, sid) == sid]


def _line_from_entity(ent) -> LineString:
    pts = [(float(p["x"]), float(p["y"])) for p in ent["points"]]
    return LineString(pts)


def _build_lines(summary) -> list[LineString]:
    sid = summary["section_id"]
    assignment = summary.get("assignment", {})
    entities = summary.get("entities", {})
    lines: list[LineString] = []
    for role in ("existing", "design"):
        for h in summary.get("roles", {}).get(role, []):
            if assignment.get(h, sid) == sid and h in entities:
                lines.append(_line_from_entity(entities[h]))
    for h in summary.get("closures", []):
        if assignment.get(h, sid) == sid and h in entities:
            lines.append(_line_from_entity(entities[h]))
    return lines


def _station(summary) -> Station:
    return Station(
        summary["station"]["original"],
        Decimal(summary["station"]["metres"]),
        summary["station"]["canonical_id"],
    )


def _compute_existing_design(summary) -> StationArea:
    station = _station(summary)
    lines = _build_lines(summary)
    if not lines:
        return StationArea(station, "existing-design", "approved", [], Decimal(0), [])
    noded = unary_union(lines)
    segments = list(noded.geoms) if noded.geom_type == "MultiLineString" else [noded]
    polys = list(polygonize(segments))
    components: list[dict] = []
    exceptions: list[dict] = []
    total = Decimal(0)
    for idx, poly in enumerate(polys):
        cid = f"existing-design-{summary['section_id']}-{idx}"
        if not is_valid(poly):
            exceptions.append(
                {"component_id": cid, "is_valid_reason": is_valid_reason(poly)}
            )
            continue
        a = Decimal(str(poly.area))
        components.append({"component_id": cid, "area": a})
        total += a
    return StationArea(station, "existing-design", "approved", components, total, exceptions)


def _token(run_dir: Path, section_id: str) -> dict | None:
    approvals_path = run_dir / "approvals.json"
    if not approvals_path.exists():
        return None
    approvals = json.loads(approvals_path.read_text(encoding="utf-8"))
    for token in approvals:
        if token.get("section") == section_id:
            return token
    return None


def compute_section_areas(run_dir: Path, section_id: str) -> list[StationArea]:
    summaries_dir = run_dir / "summaries"
    summaries: dict[str, dict] = {}
    for f in summaries_dir.glob("*.json"):
        summaries[f.stem] = json.loads(f.read_text(encoding="utf-8"))

    # D-03: a source handle must not be owned by two confirmed summaries.
    handle_owners: dict[str, list[str]] = {}
    for sid, s in summaries.items():
        for h in _owned_handles(s):
            handle_owners.setdefault(h, []).append(sid)
    dupes = {h: owners for h, owners in handle_owners.items() if len(owners) > 1}
    if dupes:
        h = next(iter(dupes))
        raise AreaError(
            [f"source handle {h} appears in multiple confirmed summaries: {', '.join(dupes[h])}"]
        )

    if section_id not in summaries:
        raise AreaError([f"no confirmed summary for section {section_id}"])
    target = summaries[section_id]

    # D-05: the token must match the persisted summary's content hash.
    token = _token(run_dir, section_id)
    if token is None or not token_valid(token, target):
        raise AreaError([f"summary hash mismatch for section {section_id}"])

    ed = _compute_existing_design(target)
    na = target.get("not_applicable", {})
    kinds = [ed]
    for kind, reason_key in (
        ("existing-asbuilt", "as-built"),
        ("design-asbuilt", "as-built"),
        ("k95", "k-boundary"),
        ("k98", "k-boundary"),
    ):
        kinds.append(
            StationArea(
                station=ed.station,
                kind=kind,
                status="unavailable",
                components=[],
                total=None,
                exceptions=[],
                unavailable_reason=na.get(reason_key),
            )
        )
    return kinds


def assert_writable(run_dir: Path) -> None:
    """Refuse writes unless every discovered section has a valid token and no
    source handle appears on two confirmed summaries (MAP-04, D-03)."""
    errors: list[str] = []
    sections_path = run_dir / "sections.json"
    if not sections_path.exists():
        errors.append("no sections.json; run discover first")
    else:
        sections = json.loads(sections_path.read_text(encoding="utf-8"))
        for sec in sections.get("sections", []):
            sid = sec["section_id"]
            summary_path = run_dir / "summaries" / f"{sid}.json"
            if not summary_path.exists():
                errors.append(f"section {sid} has no confirmed summary")
                continue
            data = json.loads(summary_path.read_text(encoding="utf-8"))
            token = _token(run_dir, sid)
            if token is None or not token_valid(token, data):
                errors.append(f"section {sid} summary hash mismatch")
    # duplicate handle check across confirmed summaries
    summaries_dir = run_dir / "summaries"
    handle_owners: dict[str, list[str]] = {}
    if summaries_dir.exists():
        for f in summaries_dir.glob("*.json"):
            s = json.loads(f.read_text(encoding="utf-8"))
            for h in _owned_handles(s):
                handle_owners.setdefault(h, []).append(s["section_id"])
    dupes = {h: owners for h, owners in handle_owners.items() if len(owners) > 1}
    if dupes:
        h = next(iter(dupes))
        errors.append(
            f"source handle {h} appears in multiple confirmed summaries: {', '.join(dupes[h])}"
        )
    if errors:
        raise AreaError(errors)
    return None
