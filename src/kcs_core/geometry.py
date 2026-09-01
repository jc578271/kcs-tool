"""Section discovery within a user-selected CAD region (D-01, D-02, D-03). One
discovery is bounded by the region; entities outside it are never attached. A
slice with geometry but no unique parseable label is a low-confidence
suggestion (D-02). An entity in two section local regions blocks both until
explicitly assigned (D-03)."""

import hashlib
import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from kcs_core.result import write_summary
from kcs_core.station import Station, parse_station


class GeometryError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class Region:
    xmin: Decimal
    ymin: Decimal
    xmax: Decimal
    ymax: Decimal


@dataclass
class SectionProposal:
    section_id: str
    station: Station | None
    confidence: str
    entities: list
    blocked: bool = False
    block_reason: str = ""
    evidence: dict = field(default_factory=dict)


def _point_in_region(x: Decimal, y: Decimal, region: Region) -> bool:
    return region.xmin <= x <= region.xmax and region.ymin <= y <= region.ymax


def _entity_in_region(e, region: Region) -> bool:
    if e.insert is not None and _point_in_region(e.insert[0], e.insert[1], region):
        return True
    return any(_point_in_region(p.x, p.y, region) for p in e.points)


def _entity_in_slice(e, x_lo: Decimal, x_hi: Decimal, region: Region) -> bool:
    if e.insert is not None:
        x, y = e.insert[0], e.insert[1]
        if x_lo <= x <= x_hi and region.ymin <= y <= region.ymax:
            return True
    return any(
        x_lo <= p.x <= x_hi and region.ymin <= p.y <= region.ymax for p in e.points
    )


def _nearest_text(slice_entities, texts):
    """Return (text_entity, distance) of the TEXT nearest to the slice geometry."""
    best = None
    best_dist = None
    for t in texts:
        tx, ty = t.insert[0], t.insert[1]
        dists = [
            ((p.x - tx) ** 2 + (p.y - ty) ** 2).sqrt()
            for e in slice_entities
            for p in e.points
        ]
        if not dists:
            continue
        d = min(dists)
        if best_dist is None or d < best_dist:
            best, best_dist = t, d
    return best, best_dist


def _load_assignment(run_dir: Path, assign) -> dict:
    """Resolve the run-local assignment: the explicit kwarg wins, else the
    persisted run_dir/assignments.json. A non-empty mapping is persisted so the
    ownership decision survives the process (D-03)."""
    if assign is not None:
        assignment = dict(assign)
    else:
        path = run_dir / "assignments.json"
        if path.exists():
            assignment = json.loads(path.read_text(encoding="utf-8"))
        else:
            assignment = {}
    if assignment:
        (run_dir / "assignments.json").write_text(
            json.dumps(assignment, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return assignment


def discover(run_dir: Path, model, region: Region, profile, assign=None) -> list[SectionProposal]:
    """Propose one section per unique parseable station label inside the region,
    ordered by metres. Attach only in-region entities (D-01). A slice with
    geometry but no unique parseable label is a low-confidence suggestion with
    evidence (D-02). An entity in two section local regions blocks both until
    assigned (D-03)."""
    # A degenerate (zero-area) region has no interior; it is empty (MAP-02).
    if region.xmin == region.xmax or region.ymin == region.ymax:
        return []
    in_region = [e for e in model.entities if _entity_in_region(e, region)]

    # Parseable Station labels, sorted by x (D-02 ordering).
    labels: list[tuple[Decimal, Station, object]] = []
    for e in in_region:
        if e.dxftype == "TEXT" and e.text:
            res = parse_station(e.text)
            if isinstance(res, Station):
                labels.append((e.insert[0], res, e))
    labels.sort(key=lambda t: t[0])

    # Split the region into section local regions at midpoints between labels.
    if labels:
        boundaries = [region.xmin]
        for i in range(len(labels) - 1):
            boundaries.append((labels[i][0] + labels[i + 1][0]) / 2)
        boundaries.append(region.xmax)
        slices = [(boundaries[i], boundaries[i + 1], labels[i]) for i in range(len(labels))]
    else:
        slices = [(region.xmin, region.xmax, None)]

    proposals: list[SectionProposal] = []
    for x_lo, x_hi, label in slices:
        slice_entities = [e for e in in_region if _entity_in_slice(e, x_lo, x_hi, region)]
        if not slice_entities:
            continue
        if label is not None:
            _x, st, _e = label
            proposals.append(
                SectionProposal(
                    section_id=f"sec-{st.canonical_id}",
                    station=st,
                    confidence="unique",
                    entities=slice_entities,
                )
            )
        else:
            # Low-confidence suggestion: geometry but no unique parseable label.
            texts = [e for e in in_region if e.dxftype == "TEXT" and e.text]
            nearest, dist = _nearest_text(slice_entities, texts)
            station = None
            if nearest is not None:
                res = parse_station(nearest.text)
                if isinstance(res, Station):
                    station = res
            section_id = (
                f"sec-{station.canonical_id}" if station else f"sec-{x_lo}-{x_hi}"
            )
            proposals.append(
                SectionProposal(
                    section_id=section_id,
                    station=station,
                    confidence="low",
                    entities=slice_entities,
                    evidence={
                        "nearest_text": nearest.text if nearest else None,
                        "distance": str(dist) if dist is not None else None,
                        "handle": nearest.handle if nearest else None,
                    },
                )
            )

    # D-03: an entity in two section local regions blocks both until assigned.
    handle_sections: dict[str, list[str]] = {}
    for p in proposals:
        for e in p.entities:
            handle_sections.setdefault(e.handle, []).append(p.section_id)

    assignment = _load_assignment(run_dir, assign)

    for p in proposals:
        blocked_handles: list[str] = []
        kept = []
        for e in p.entities:
            sids = handle_sections.get(e.handle, [])
            if len(sids) > 1:
                owner = assignment.get(e.handle)
                if owner == p.section_id:
                    kept.append(e)
                elif owner is not None:
                    continue  # assigned to another section; omit here
                else:
                    blocked_handles.append(e.handle)
                    continue  # unassigned contested handle; omit until assigned
            else:
                kept.append(e)
        p.entities = kept
        if blocked_handles:
            p.blocked = True
            p.block_reason = "; ".join(
                f"handle {h} in sections {', '.join(handle_sections[h])}"
                for h in blocked_handles
            )
        else:
            p.blocked = False
            p.block_reason = ""

    proposals.sort(
        key=lambda p: (p.station.metres if p.station else Decimal("inf"), p.section_id)
    )

    # D-09/WR-04: persist CAD units provenance so compute_areas can copy it onto
    # areas.json. The empty-region early return above skips this write. Confirm
    # remains the units checkpoint; units_confirmed is never set here.
    (run_dir / "cad_meta.json").write_text(
        json.dumps(
            {"insunits": model.insunits, "measurement": model.measurement},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return proposals


@dataclass
class RepairProposal:
    """A minimal local repair proposal (D-08, D-09, D-14). proposal_id is a
    stable hash of kind + sorted handles + before/after strings so the same
    inputs always yield the same id (MAP-03 idempotency)."""

    proposal_id: str
    kind: str  # bridge | trim-extend | closure
    handles: list
    before: list
    after: list
    tolerance: Decimal
    units: str
    role: str = "design"  # affected role for a repick rejection (D-10)


def _fmt(d: Decimal) -> str:
    """Fixed-point Decimal string with trailing zeros stripped (3.0 -> 3)."""
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def _point_str(p) -> dict:
    return {"x": _fmt(p[0]), "y": _fmt(p[1])}


def _distance(p1, p2) -> Decimal:
    """Euclidean distance in Decimal arithmetic (D-08; never binary float)."""
    dx = Decimal(p1[0]) - Decimal(p2[0])
    dy = Decimal(p1[1]) - Decimal(p2[1])
    return (dx * dx + dy * dy).sqrt()


def _proposal_id(kind: str, handles: list, before: list, after: list) -> str:
    payload = json.dumps(
        {"kind": kind, "handles": sorted(handles), "before": before, "after": after},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _line_intersection(p1, p2, p3, p4):
    """Intersection of the infinite lines through (p1,p2) and (p3,p4). Returns
    (x, y) floats, or None when the lines are parallel or coincident."""
    x1, y1 = float(p1[0]), float(p1[1])
    x2, y2 = float(p2[0]), float(p2[1])
    x3, y3 = float(p3[0]), float(p3[1])
    x4, y4 = float(p4[0]), float(p4[1])
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if denom == 0:
        return None
    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom
    return (px, py)


def _endpoint_tuples(entity):
    """First and last vertex of a role line as (x, y) Decimal tuples, or None."""
    pts = entity.points
    if len(pts) < 2:
        return None
    return [(pts[0].x, pts[0].y), (pts[-1].x, pts[-1].y)]


def _repair_to_dict(p: RepairProposal) -> dict:
    return {
        "proposal_id": p.proposal_id,
        "kind": p.kind,
        "handles": p.handles,
        "before": p.before,
        "after": p.after,
        "tolerance": str(p.tolerance),
        "units": p.units,
        "role": p.role,
    }


def propose_repairs(run_dir: Path, model, section, profile, effective_tolerance: Decimal) -> list[RepairProposal]:
    """Propose minimal local repairs (D-08, D-09, D-14): bridge a small
    endpoint gap, trim/extend to one unambiguous intersection, or propose an
    end closure. Never reshapes interior vertices and never auto-closes against
    the region edge. Proposals are persisted under the run as repairs.json."""
    from kcs_core.profile import propose_candidates

    candidates = propose_candidates(profile, section.entities)
    existing = candidates.get("existing", [])
    design = candidates.get("design", [])
    all_lines = [
        e for role in ("existing", "design", "closure") for e in candidates.get(role, [])
    ]
    handle_role = {
        e.handle: role
        for role in ("existing", "design", "closure")
        for e in candidates.get(role, [])
    }

    proposals: list[RepairProposal] = []

    # Bridge / closure between the role-pair endpoints (D-08, D-14).
    if existing and design:
        ex_ends = _endpoint_tuples(existing[0])
        de_ends = _endpoint_tuples(design[0])
        if ex_ends and de_ends:
            ex_left, ex_right = sorted(ex_ends, key=lambda p: (p[0], p[1]))
            de_left, de_right = sorted(de_ends, key=lambda p: (p[0], p[1]))
            handles = [existing[0].handle, design[0].handle]
            for left_pair, right_pair in ((ex_left, de_left), (ex_right, de_right)):
                dist = _distance(left_pair, right_pair)
                before = [_point_str(left_pair), _point_str(right_pair)]
                after = [_point_str(left_pair), _point_str(right_pair)]
                kind = "bridge" if dist <= effective_tolerance else "closure"
                proposals.append(
                    RepairProposal(
                        proposal_id=_proposal_id(kind, handles, before, after),
                        kind=kind,
                        handles=handles,
                        before=before,
                        after=after,
                        tolerance=effective_tolerance,
                        units=profile.units,
                    )
                )

    # Trim-extend: a role line with exactly one intersection with all other
    # confirmed lines, and an endpoint within tolerance of it (D-08).
    for line in all_lines:
        ends = _endpoint_tuples(line)
        if not ends:
            continue
        intersections: set = set()
        for other in all_lines:
            if other.handle == line.handle:
                continue
            o_ends = _endpoint_tuples(other)
            if not o_ends:
                continue
            inter = _line_intersection(ends[0], ends[1], o_ends[0], o_ends[1])
            if inter is not None:
                # Round away float noise (2.9999999999999996 -> 3.0) and
                # normalize -0.0 to 0.0 before Decimal conversion.
                x = round(inter[0], 6)
                y = round(inter[1], 6)
                if x == 0:
                    x = 0.0
                if y == 0:
                    y = 0.0
                intersections.add((Decimal(str(x)), Decimal(str(y))))
        if len(intersections) != 1:
            continue
        (ix, iy) = next(iter(intersections))
        for end in ends:
            if _distance(end, (ix, iy)) <= effective_tolerance:
                before = [_point_str(end)]
                after = [_point_str((ix, iy))]
                proposals.append(
                    RepairProposal(
                        proposal_id=_proposal_id("trim-extend", [line.handle], before, after),
                        kind="trim-extend",
                        handles=[line.handle],
                        before=before,
                        after=after,
                        tolerance=effective_tolerance,
                        units=profile.units,
                        role=handle_role.get(line.handle, "design"),
                    )
                )
                break

    (run_dir / "repairs.json").write_text(
        json.dumps([_repair_to_dict(p) for p in proposals], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return proposals


def _load_repairs(run_dir: Path) -> list[dict]:
    path = run_dir / "repairs.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def apply_repair(run_dir: Path, proposal_id: str) -> dict:
    """Apply one proposal's after coordinates to the section summary and record
    it. Does not call confirm_section (D-05): the user must confirm the new
    complete summary, and the changed content invalidates any prior token."""
    proposals = _load_repairs(run_dir)
    proposal = next((p for p in proposals if p["proposal_id"] == proposal_id), None)
    if proposal is None:
        raise GeometryError([f"no repair proposal {proposal_id}"])
    summaries_dir = run_dir / "summaries"
    target = None
    for f in summaries_dir.glob("*.json"):
        s = json.loads(f.read_text(encoding="utf-8"))
        if any(h in s.get("entities", {}) for h in proposal["handles"]):
            target = s
            break
    if target is None:
        raise GeometryError([f"no confirmed summary owns repair {proposal_id}"])
    kind = proposal["kind"]
    if kind in ("bridge", "closure"):
        # Insert a confirmed closure segment whose points are the proposal's
        # after points; the handle becomes part of the working closures so
        # polygonize can close the open pair (D-08, D-14, CR-02).
        handle = f"repair:{proposal_id[:8]}"
        target.setdefault("entities", {})[handle] = {
            "dxftype": "LWPOLYLINE",
            "layer": "repair",
            "aci": 0,
            "linetype": "",
            "closed": False,
            "points": [
                {"x": p["x"], "y": p["y"], "bulge": "0"} for p in proposal["after"]
            ],
            "text": None,
            "insert": None,
        }
        target.setdefault("closures", []).append(handle)
    elif kind == "trim-extend":
        # Move the single matching endpoint to the proposed intersection point.
        # after is already Decimal strings from propose_repairs; never round.
        handle = proposal["handles"][0]
        ent = target.get("entities", {}).get(handle)
        if ent is None:
            raise GeometryError([f"no entity for trim-extend handle {handle}"])
        before = proposal["before"][0]
        bx, by = Decimal(before["x"]), Decimal(before["y"])
        x, y = proposal["after"][0]["x"], proposal["after"][0]["y"]
        replaced = False
        for pt in ent["points"]:
            # compare numerically: the summary may store 3.0 while the proposal
            # formats it as 3; never round the stored strings
            if Decimal(pt["x"]) == bx and Decimal(pt["y"]) == by:
                pt["x"], pt["y"] = x, y
                replaced = True
                break
        if not replaced:
            raise GeometryError(
                [f"no vertex matching trim-extend before {before} on handle {handle}"]
            )
    target.setdefault("repairs", []).append(
        {
            "proposal_id": proposal["proposal_id"],
            "kind": kind,
            "after": proposal["after"],
        }
    )
    write_summary(run_dir, target["section_id"], target)
    return target


def _summary_owning_handles(run_dir: Path, handles: list) -> str | None:
    """Section_id of the confirmed summary that owns any of the given handles,
    or None. Mirrors the apply_repair ownership lookup."""
    summaries_dir = run_dir / "summaries"
    if not summaries_dir.exists():
        return None
    for f in summaries_dir.glob("*.json"):
        s = json.loads(f.read_text(encoding="utf-8"))
        if any(h in s.get("entities", {}) for h in handles):
            return s["section_id"]
    return None


def _excluded_kind(proposal: dict) -> str | None:
    """Area kind an excluded repair removes from approved totals. A bridge or
    closure proposal always pairs the existing+design roles, as does a
    trim-extend on the design or existing role, so the affected kind is the
    existing-design pair (D-10, CR-03)."""
    role = proposal.get("role", "design")
    if proposal.get("kind") in ("bridge", "closure") or role in ("existing", "design"):
        return "existing-design"
    return None


def reject_repair(run_dir: Path, proposal_id: str, path: str, reason: str) -> dict:
    """Reject a repair. path is exclude or repick. Never invents fallback
    geometry (D-10). exclude appends a named exception; repick drops the
    affected role's candidate handles so the next confirm must re-pick."""
    if not reason:
        raise GeometryError(["reject_repair requires a reason"])
    proposals = _load_repairs(run_dir)
    proposal = next((p for p in proposals if p["proposal_id"] == proposal_id), None)
    if proposal is None:
        raise GeometryError([f"no repair proposal {proposal_id}"])
    if path == "exclude":
        exceptions_path = run_dir / "exceptions.json"
        exceptions = (
            json.loads(exceptions_path.read_text(encoding="utf-8"))
            if exceptions_path.exists()
            else []
        )
        # D-10/CR-03: resolve the section that owns the proposal handles and the
        # area kind a rejection excludes, so compute can honour the exclusion.
        section_id = _summary_owning_handles(run_dir, proposal["handles"])
        kind = _excluded_kind(proposal)
        exceptions.append(
            {
                "id": f"ex-{proposal_id[:8]}",
                "reason": reason,
                "proposal_id": proposal_id,
                "kind": kind,
                "section_id": section_id,
            }
        )
        exceptions_path.write_text(
            json.dumps(exceptions, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    elif path == "repick":
        repick_path = run_dir / "repick.json"
        repick = (
            json.loads(repick_path.read_text(encoding="utf-8"))
            if repick_path.exists()
            else {}
        )
        role = proposal.get("role", "design")
        dropped = repick.setdefault(role, [])
        for h in proposal["handles"]:
            if h not in dropped:
                dropped.append(h)
        repick_path.write_text(
            json.dumps(repick, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    else:
        raise GeometryError([f"unknown reject path: {path}"])
    return proposal
