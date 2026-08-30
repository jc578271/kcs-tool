"""Section discovery within a user-selected CAD region (D-01, D-02). One
discovery is bounded by the region; entities outside it are never attached."""

from dataclasses import dataclass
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
    station: Station
    confidence: str
    entities: list
    blocked: bool = False
    block_reason: str = ""


def _point_in_region(x: Decimal, y: Decimal, region: Region) -> bool:
    return region.xmin <= x <= region.xmax and region.ymin <= y <= region.ymax


def _entity_in_region(e, region: Region) -> bool:
    if e.insert is not None and _point_in_region(e.insert[0], e.insert[1], region):
        return True
    return any(_point_in_region(p.x, p.y, region) for p in e.points)


def discover(run_dir: Path, model, region: Region, profile) -> list[SectionProposal]:
    """Propose one section per unique parseable station label inside the region,
    ordered by metres. Attach only in-region entities (D-01)."""
    in_region = [e for e in model.entities if _entity_in_region(e, region)]
    stations: list[tuple[Station, object]] = []
    for e in in_region:
        if e.dxftype == "TEXT" and e.text:
            res = parse_station(e.text)
            if isinstance(res, Station):
                stations.append((res, e))
    proposals: list[SectionProposal] = []
    seen: set[str] = set()
    for st, _e in stations:
        if st.canonical_id in seen:
            continue
        seen.add(st.canonical_id)
        proposals.append(
            SectionProposal(
                section_id=f"sec-{st.canonical_id}",
                station=st,
                confidence="unique",
                entities=in_region,
            )
        )
    proposals.sort(key=lambda p: p.station.metres)
    return proposals
