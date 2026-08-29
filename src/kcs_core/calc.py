"""Average-end-area volumes over actual station differences (QTY-01, QTY-02,
D-08, D-14). Interval length is always the canonical-metre difference; never a
20 m grid. Intervals and sums stay at full Decimal precision; only the report
cell is quantized by GoldenProfile (D-14, D-15)."""

from dataclasses import dataclass
from decimal import Decimal

from kcs_core.golden import GoldenProfile
from kcs_core.station import Station, parse_station
from kcs_core.tabular import TabularTable


class VolumeError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class IntervalResult:
    from_m: Decimal
    to_m: Decimal
    length: Decimal
    a1: Decimal
    a2: Decimal
    volume: Decimal


@dataclass
class VolumeResult:
    range_start: str
    range_end: str
    mapping: object
    profile_version: str
    formula: str
    stations: list[Station]
    interpolated: list  # empty this plan; filled by 02-03 without a schema change
    intervals: dict[str, list[IntervalResult]]  # alias -> intervals
    totals_full: dict[str, Decimal]
    totals_displayed: dict[str, Decimal]


def compute_aea(
    table: TabularTable, start: str, end: str, series: list[str] | None = None
) -> VolumeResult:
    """Compute AEA volumes for the closed range [start, end]. Bounds must land
    on existing table stations this plan (strictly-between interpolation is
    plan 02-03). Requires start < end; never auto-swaps (D-08)."""
    errors: list[str] = []

    start_st = parse_station(start)
    end_st = parse_station(end)
    if not isinstance(start_st, Station):
        errors.append(f"unparseable start: {start}")
    if not isinstance(end_st, Station):
        errors.append(f"unparseable end: {end}")
    if errors:
        raise VolumeError(errors)
    if start_st.metres >= end_st.metres:
        raise VolumeError(
            [
                f"start must be < end: {start} ({start_st.metres}) "
                f">= {end} ({end_st.metres})"
            ]
        )

    known = {sm.alias for sm in table.mapping.areas}
    aliases = series if series else list(known)
    for a in aliases:
        if a not in known:
            errors.append(f"unknown series: {a}")
    if errors:
        raise VolumeError(errors)

    in_range = [
        r for r in table.rows if start_st.metres <= r.station.metres <= end_st.metres
    ]

    intervals: dict[str, list[IntervalResult]] = {}
    totals_full: dict[str, Decimal] = {}
    for alias in aliases:
        pairs = [(r.station.metres, r.areas[alias]) for r in in_range]
        vols: list[IntervalResult] = []
        for i in range(1, len(pairs)):
            m1, a1 = pairs[i - 1]
            m2, a2 = pairs[i]
            length = m2 - m1  # actual station difference (D-08)
            volume = length * (a1 + a2) / Decimal(2)  # full precision (D-14)
            vols.append(IntervalResult(m1, m2, length, a1, a2, volume))
        intervals[alias] = vols
        totals_full[alias] = sum((v.volume for v in vols), Decimal(0))

    profile = GoldenProfile()
    totals_displayed = {a: profile.round_report(v) for a, v in totals_full.items()}

    return VolumeResult(
        range_start=start,
        range_end=end,
        mapping=table.mapping,
        profile_version=profile.version,
        formula="V = L * (A1 + A2) / 2",
        stations=[r.station for r in in_range],
        interpolated=[],
        intervals=intervals,
        totals_full=totals_full,
        totals_displayed=totals_displayed,
    )
