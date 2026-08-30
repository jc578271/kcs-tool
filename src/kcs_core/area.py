"""Per-section per-kind areas from confirmed summaries (GEO-01, D-07, D-12,
D-16). Only simple valid polygons from confirmed entities and closures enter
approved totals; invalid components stay named exceptions. A source handle on
two confirmed summaries is refused (D-03)."""

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from shapely import is_valid, is_valid_reason
from shapely.geometry import LineString, Polygon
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


def _lines_from_handles(summary, handles) -> list[LineString]:
    sid = summary["section_id"]
    assignment = summary.get("assignment", {})
    entities = summary.get("entities", {})
    lines: list[LineString] = []
    for h in handles:
        if assignment.get(h, sid) == sid and h in entities:
            lines.append(_line_from_entity(entities[h]))
    return lines


def _station(summary) -> Station:
    return Station(
        summary["station"]["original"],
        Decimal(summary["station"]["metres"]),
        summary["station"]["canonical_id"],
    )


def _station_dict(station: Station) -> dict:
    return {
        "original": station.original,
        "metres": str(station.metres),
        "canonical_id": station.canonical_id,
    }


def _build_kind_geometry(summary, kind: str, handles) -> tuple[list, list, Decimal]:
    """Build the components, exceptions, and total for one area kind from its
    confirmed handles. Closed rings become Polygons gated on is_valid (D-16);
    open lines are noded + polygonized. A single polygon is a plain component
    (D-12); multiple polygons are lobes that must each be confirmed via the
    summary's lobes list (D-13). Invalid or unconfirmed polygons stay named
    exceptions, never in totals (D-16)."""
    station = _station(summary)
    canonical = station.canonical_id
    sid = summary["section_id"]
    assignment = summary.get("assignment", {})
    entities = summary.get("entities", {})
    confirmed_lobes = set(summary.get("lobes", []))
    components: list[dict] = []
    exceptions: list[dict] = []
    total = Decimal(0)
    open_lines: list[LineString] = []
    comp_idx = 0

    for h in handles:
        if assignment.get(h, sid) != sid or h not in entities:
            continue
        ent = entities[h]
        if ent.get("closed"):
            pts = [(float(p["x"]), float(p["y"])) for p in ent["points"]]
            poly = Polygon(pts)
            cid = f"{kind}-{canonical}-{comp_idx}"
            comp_idx += 1
            if not is_valid(poly):
                exceptions.append(
                    {
                        "id": cid,
                        "station": _station_dict(station),
                        "kind": kind,
                        "reason": is_valid_reason(poly),
                    }
                )
                continue
            a = Decimal(str(poly.area))
            components.append({"component_id": cid, "area": a})
            total += a
        else:
            open_lines.append(_line_from_entity(ent))

    if open_lines:
        noded = unary_union(open_lines)
        segments = list(noded.geoms) if noded.geom_type == "MultiLineString" else [noded]
        polys = list(polygonize(segments))
        if not polys:
            # Open pair: confirmed lines do not close into any region (D-14, D-16).
            exceptions.append(
                {
                    "id": f"{kind}-{canonical}-open",
                    "station": _station_dict(station),
                    "kind": kind,
                    "reason": "unclosed pair: no closed region from confirmed lines",
                }
            )
        for idx, poly in enumerate(polys):
            cid = (
                f"lob-{canonical}-{idx}"
                if len(polys) > 1
                else f"{kind}-{canonical}-{comp_idx}"
            )
            comp_idx += 1
            if not is_valid(poly):
                exceptions.append(
                    {
                        "id": cid,
                        "station": _station_dict(station),
                        "kind": kind,
                        "reason": is_valid_reason(poly),
                    }
                )
                continue
            if len(polys) > 1 and cid not in confirmed_lobes:
                exceptions.append(
                    {
                        "id": cid,
                        "station": _station_dict(station),
                        "kind": kind,
                        "reason": "unconfirmed lobe",
                    }
                )
                continue
            a = Decimal(str(poly.area))
            components.append({"component_id": cid, "area": a})
            total += a

    exceptions.sort(key=lambda e: (Decimal(e["station"]["metres"]), e["id"]))
    return components, exceptions, total


def _compute_pair(summary, kind: str, roles: tuple) -> StationArea:
    handles: list[str] = []
    for role in roles:
        handles.extend(summary.get("roles", {}).get(role, []))
    handles.extend(summary.get("closures", []))
    components, exceptions, total = _build_kind_geometry(summary, kind, handles)
    return StationArea(_station(summary), kind, "approved", components, total, exceptions)


def _compute_k_region(summary, region: dict) -> StationArea:
    station = _station(summary)
    kind = region["class"]
    region_id = region["region_id"]
    components, exceptions, total = _build_kind_geometry(
        summary, kind, region.get("handles", [])
    )
    for i, c in enumerate(components):
        c["component_id"] = region_id if i == 0 else f"{region_id}-{i}"
        c["provenance_text"] = region.get("provenance_text")
        c["suggested_order"] = region.get("suggested_order")
    return StationArea(station, kind, "approved", components, total, exceptions)


def _unavailable(station: Station, kind: str, reason: str) -> StationArea:
    return StationArea(
        station, kind, "unavailable", [], None, [], unavailable_reason=reason
    )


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

    ed = _compute_pair(target, "existing-design", ("existing", "design"))
    na = target.get("not_applicable", {})
    kinds = [ed]
    if na.get("as-built"):
        kinds.append(_unavailable(ed.station, "existing-asbuilt", na["as-built"]))
        kinds.append(_unavailable(ed.station, "design-asbuilt", na["as-built"]))
    else:
        kinds.append(_compute_pair(target, "existing-asbuilt", ("existing", "as-built")))
        kinds.append(_compute_pair(target, "design-asbuilt", ("design", "as-built")))
    if na.get("k-boundary"):
        kinds.append(_unavailable(ed.station, "k95", na["k-boundary"]))
        kinds.append(_unavailable(ed.station, "k98", na["k-boundary"]))
    else:
        for region in target.get("k_regions", []):
            kinds.append(_compute_k_region(target, region))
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
