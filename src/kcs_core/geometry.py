"""Section discovery within a user-selected CAD region (D-01, D-02, D-03). One
discovery is bounded by the region; entities outside it are never attached. A
slice with geometry but no unique parseable label is a low-confidence
suggestion (D-02). An entity in two section local regions blocks both until
explicitly assigned (D-03)."""

import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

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
    return proposals
