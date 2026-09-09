"""Per-section per-kind areas from confirmed summaries (GEO-01, D-07, D-12,
D-16). Only simple valid polygons from confirmed entities and closures enter
approved totals; invalid components stay named exceptions. A source handle on
two confirmed summaries is refused (D-03)."""

import hashlib
import json
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from shapely import is_valid, is_valid_reason
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union

from kcs_core.profile import summary_hash, token_valid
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


def _area_dict(a: StationArea) -> dict:
    return {
        "station": _station_dict(a.station),
        "kind": a.kind,
        "status": a.status,
        "components": [{**c, "area": str(c["area"])} for c in a.components],
        "total": str(a.total) if a.total is not None else None,
        "exceptions": a.exceptions,
        "unavailable_reason": a.unavailable_reason,
    }


def _discovered_sections(run_dir: Path) -> list[dict]:
    path = run_dir / "sections.json"
    if not path.exists():
        raise AreaError(["no sections.json; run discover first"])
    data = json.loads(path.read_text(encoding="utf-8"))
    return [sec for sec in data.get("sections", []) if not sec.get("excluded")]


def _polygonize_lines(lines: list[LineString]) -> list[Polygon]:
    """Node open lines and polygonize — the ONE polygonize path shared by
    compute and the lobe preview so both see the same polygons (D-13)."""
    noded = unary_union(lines)
    segments = list(noded.geoms) if noded.geom_type == "MultiLineString" else [noded]
    return list(polygonize(segments))


def lobe_id(canonical_id: str, poly) -> str:
    """A stable geometry-derived lobe id (G-07-2, T-07-16): sha256 over the
    centroid quantized to 0.000001 with ROUND_HALF_UP — Decimal arithmetic
    only, never builtin round or float formatting. Polygonize order cannot
    rename a lobe: the same open-line geometry yields the same id."""
    qx = Decimal(str(poly.centroid.x)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    qy = Decimal(str(poly.centroid.y)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    digest = hashlib.sha256(f"{qx},{qy}".encode("utf-8")).hexdigest()[:8]
    return f"lob-{canonical_id}-{digest}"


def _lobe_ids(canonical_id: str, polys: list) -> list[str]:
    """Lobe ids for one kind's polygonize list; a quantized-centroid collision
    inside one kind is suffixed -2, -3 (G-07-2)."""
    ids: list[str] = []
    seen: dict[str, int] = {}
    for poly in polys:
        base = lobe_id(canonical_id, poly)
        n = seen.get(base, 0) + 1
        seen[base] = n
        ids.append(base if n == 1 else f"{base}-{n}")
    return ids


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
        polys = _polygonize_lines(open_lines)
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
        lobe_ids = _lobe_ids(canonical, polys) if len(polys) > 1 else []
        for idx, poly in enumerate(polys):
            # G-07-2: multi-polygon ids are the centroid-hash lobe ids shared
            # with preview_lobe_candidates — never enumerate idx (T-07-16).
            cid = lobe_ids[idx] if len(polys) > 1 else f"{kind}-{canonical}-{comp_idx}"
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


def _kind_lobe_rows(summary, kind: str, handles) -> list[dict]:
    """Preview rows for one kind: only when its confirmed open lines
    polygonize to MORE than one polygon (a single polygon is a plain
    component that never requires --lobes, D-12). The same assignment /
    ownership and open-line walk as _build_kind_geometry, so preview ids
    equal compute ids (D-13)."""
    sid = summary["section_id"]
    assignment = summary.get("assignment", {})
    entities = summary.get("entities", {})
    lines: list[LineString] = []
    for h in handles:
        if assignment.get(h, sid) != sid or h not in entities:
            continue
        ent = entities[h]
        if not ent.get("closed"):
            lines.append(_line_from_entity(ent))
    if not lines:
        return []
    polys = _polygonize_lines(lines)
    if len(polys) <= 1:
        return []
    ids = _lobe_ids(_station(summary).canonical_id, polys)
    return [
        {
            "id": cid,
            "kind": kind,
            "area": str(Decimal(str(poly.area))),
            "centroid": [
                str(Decimal(str(poly.centroid.x))),
                str(Decimal(str(poly.centroid.y))),
            ],
        }
        for cid, poly in zip(ids, polys)
    ]


def preview_lobe_candidates(summary) -> list[dict]:
    """The lobe proposals a reviewer can name (D-13, G-07-2): one row per
    multi-polygon kind — id (centroid-hash, stable across polygonize order),
    kind, area and centroid as Decimal strings — walking the SAME role pairs
    compute_section_areas uses (existing-design always; the as-built pairs
    when not_applicable as-built is absent; k_regions when present).
    Candidates are never auto-confirmed: only the summary's lobes list enters
    totals, the rest stay unconfirmed-lobe exceptions (GEO-02, T-07-01)."""
    rows: list[dict] = []
    na = summary.get("not_applicable", {}) or {}

    def pair_handles(roles: tuple) -> list[str]:
        handles: list[str] = []
        for role in roles:
            handles.extend(summary.get("roles", {}).get(role, []))
        handles.extend(summary.get("closures", []))
        return handles

    rows.extend(
        _kind_lobe_rows(summary, "existing-design", pair_handles(("existing", "design")))
    )
    if not na.get("as-built"):
        rows.extend(
            _kind_lobe_rows(summary, "existing-asbuilt", pair_handles(("existing", "as-built")))
        )
        rows.extend(
            _kind_lobe_rows(summary, "design-asbuilt", pair_handles(("design", "as-built")))
        )
    for region in summary.get("k_regions", []) or []:
        rows.extend(_kind_lobe_rows(summary, region["class"], region.get("handles", [])))
    return rows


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
    # WR-05: keep the centroid-hash component_id _build_kind_geometry gave each
    # component (the confirmed lobe id for multi-polygon regions) so preview
    # names and the areas.json audit identity never diverge; region_id rides as
    # a separate field. The unconfirmed-lobe exclusion already ran above.
    for c in components:
        c["region_id"] = region_id
        c["provenance_text"] = region.get("provenance_text")
        c["suggested_order"] = region.get("suggested_order")
    return StationArea(station, kind, "approved", components, total, exceptions)


def _unavailable(station: Station, kind: str, reason: str) -> StationArea:
    return StationArea(
        station, kind, "unavailable", [], None, [], unavailable_reason=reason
    )


def _token(run_dir: Path, section_id: str) -> dict | None:
    """Last approved ledger row for the section that can license compute, or
    None (D-05, CR-01, WR-04). The ledger is append-only; a stale first token
    can never license compute after a later re-confirm, so compute resolves to
    the most recent approved row — but a pdf_calibration row hashes the
    calibration block alone, never the full summary, so the gate filter skips
    it: a legal calibration re-approve cannot shadow a standing pdf_geometry
    or CAD confirm token and pause the section (WR-04)."""
    approvals_path = run_dir / "approvals.json"
    if not approvals_path.exists():
        return None
    approvals = json.loads(approvals_path.read_text(encoding="utf-8"))
    match = None
    for token in approvals:
        if token.get("section") == section_id and token.get("approved") is True:
            if token.get("gate") == "pdf_calibration":
                continue  # WR-04: the calibration gate never licenses compute
            match = token
    return match


def _calibration_licensed(run_dir: Path, section_id: str, summary: dict) -> bool:
    """CR-01/D-04: a PDF section computes only while a currently valid
    calibration token covers its summary's calibration block (the D-14
    two-step gate). A refusal row (approved False) on the live calibration
    un-licenses compute even though a standing geometry token still matches
    the full summary — a refusal never becomes agreement on a silent re-run.
    CAD-confirm sections carry no calibration gate."""
    if not re.match(r"pdf-p\d+-", str(section_id)):
        return True
    approvals_path = run_dir / "approvals.json"
    if not approvals_path.exists():
        return False
    rows = json.loads(approvals_path.read_text(encoding="utf-8"))
    cal = summary.get("calibration") or {}
    return any(
        r.get("gate") == "pdf_calibration"
        and r.get("section") == section_id
        and token_valid(r, cal)
        for r in rows
    )


def _load_excluded_kinds(run_dir: Path) -> dict[tuple[str, str], str]:
    """Mapping of (section_id, kind) -> reason from exceptions.json, so a
    rejected-repair exclusion can omit that kind from approved totals (D-10,
    CR-03). Rows without a resolvable kind are ignored."""
    path = run_dir / "exceptions.json"
    if not path.exists():
        return {}
    excluded: dict[tuple[str, str], str] = {}
    for row in json.loads(path.read_text(encoding="utf-8")):
        sid, kind = row.get("section_id"), row.get("kind")
        if sid and kind:
            excluded[(sid, kind)] = row.get("reason", "")
    return excluded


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

    # D-09/WR-04: compute is gated on the units checkpoint; without confirmation
    # the numbers cannot claim any INSUNITS basis.
    if target.get("units_confirmed") is not True:
        raise AreaError(
            [f"section {section_id} units not confirmed (units_confirmed must be True)"]
        )

    # D-05: the token must match the persisted summary's content hash.
    token = _token(run_dir, section_id)
    if token is None or not token_valid(token, target):
        raise AreaError([f"summary hash mismatch for section {section_id}"])

    # CR-01/D-04: the calibration gate is the other half of the two-step D-14
    # license — a rejected or unapproved calibration never computes, even with
    # a standing geometry token on the full summary.
    if not _calibration_licensed(run_dir, section_id, target):
        raise AreaError(
            [
                f"no valid pdf_calibration token for section {section_id}; "
                "approve (or re-propose) the calibration first (D-04, D-14)"
            ]
        )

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

    # D-10/CR-03: an excluded kind is omitted from approved totals, not recorded
    # as an approved numeric zero. Emit status excluded with total None and the
    # named reason; independently complete kinds still compute (D-07).
    excluded = _load_excluded_kinds(run_dir)
    return [
        StationArea(
            a.station, a.kind, "excluded", [], None, [],
            unavailable_reason=excluded[(section_id, a.kind)],
        )
        if (section_id, a.kind) in excluded
        else a
        for a in kinds
    ]


def compute_areas(run_dir: Path) -> dict:
    """Per-run areas payload. Confirmed sections compute even while others are
    unanswered; run_status is complete only when every discovered (non-excluded)
    section has a matching token. Paused payloads omit totals (D-11)."""
    discovered = _discovered_sections(run_dir)
    sections: dict[str, dict] = {}
    kind_totals: dict[str, Decimal] = {}
    complete = True
    for sec in discovered:
        sid = sec["section_id"]
        summary_path = run_dir / "summaries" / f"{sid}.json"
        if not summary_path.exists():
            complete = False
            continue
        data = json.loads(summary_path.read_text(encoding="utf-8"))
        token = _token(run_dir, sid)
        if token is None or not token_valid(token, data):
            complete = False
            continue
        if not _calibration_licensed(run_dir, sid, data):  # CR-01: rejected calibration pauses
            complete = False
            continue
        kinds = compute_section_areas(run_dir, sid)
        sections[sid] = {
            "station": _station_dict(kinds[0].station),
            "kinds": {a.kind: _area_dict(a) for a in kinds},
        }
        for a in kinds:
            if a.status == "approved" and a.total is not None:
                kind_totals[a.kind] = kind_totals.get(a.kind, Decimal(0)) + a.total
    run_status = "complete" if complete else "paused"
    for obj in sections.values():
        obj["provisional"] = run_status != "complete"
    payload = {"run_status": run_status, "sections": sections}
    if run_status == "complete":
        payload["totals"] = {k: format(v.normalize(), "f") for k, v in kind_totals.items()}
    # D-09/WR-04: copy quantity provenance (CAD units + effective profile) so a
    # later consumer never mistakes areas.json for unitless coordinates.
    cad_meta = run_dir / "cad_meta.json"
    if cad_meta.exists():
        meta = json.loads(cad_meta.read_text(encoding="utf-8"))
        payload["insunits"] = meta.get("insunits")
        payload["measurement"] = meta.get("measurement")
    snapshot = run_dir / "profile_snapshot.json"
    if snapshot.exists():
        snap = json.loads(snapshot.read_text(encoding="utf-8"))
        payload["profile_version"] = snap.get("profile_version")
        payload["gap_tolerance"] = snap.get("gap_tolerance")
        payload["units"] = snap.get("units")
    return payload


def _check_lift_range_gate(run_dir: Path, range_id: str, section_ids) -> list[str]:
    """Require an approved lift range token in lift_approvals.json whose
    summary_hash matches the canonical {section_id: preview hash} for every
    caller-listed or discovered target section (D-16, T-04-05)."""
    errors: list[str] = []
    tokens = []
    approvals_path = run_dir / "lift_approvals.json"
    if approvals_path.exists():
        tokens = json.loads(approvals_path.read_text(encoding="utf-8"))
    canonical: dict[str, str] = {}
    for sid in section_ids:
        preview_file = run_dir / "previews" / f"{sid}.json"
        if not preview_file.exists():
            errors.append(f"section {sid} has no persisted lift preview (D-16)")
            continue
        canonical[sid] = summary_hash(json.loads(preview_file.read_text(encoding="utf-8")))
    if errors:
        return errors
    if not canonical:
        return [f"no target sections for lift range gate {range_id} (D-16)"]
    if not any(
        t.get("approved") is True
        and (t.get("gate") == "range" or t.get("range") == range_id)
        and token_valid(t, canonical)
        for t in tokens
    ):
        errors.append(f"missing or unapproved lift range gate: {range_id} (D-13, D-16, T-04-01)")
    return errors


def assert_writable(run_dir: Path, range_id: str | None = None) -> None:
    """Refuse CAD/Excel writes unless every discovered section has a valid token
    and no source handle appears on two confirmed summaries (MAP-04, D-03).
    Provisional rows from a paused compute_areas are not a write license. When a
    range_id is supplied (a lift DWG commit), an approved lift range gate bound
    to the preview hashes is also required (LAY-02, D-16)."""
    errors: list[str] = []
    try:
        discovered = _discovered_sections(run_dir)
    except AreaError as e:
        errors.extend(e.errors)
        discovered = []
    for sec in discovered:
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
    if range_id is not None:
        section_ids = None
        try:
            section_ids = [sec["section_id"] for sec in _discovered_sections(run_dir)]
        except AreaError as e:
            errors.extend(e.errors)
        if section_ids is not None:
            errors.extend(_check_lift_range_gate(run_dir, range_id, section_ids))
    if errors:
        raise AreaError(errors)
    return None
