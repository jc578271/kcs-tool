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
class InterpolatedRow:
    """A derived off-coc bound inserted into the station partition (D-05, D-07).

    metres is the derived chainage; left/right_station are the bracketing
    source stations; ratio is the full-precision interpolation t; areas holds
    every selected series' derived area at full precision (D-14)."""

    metres: Decimal
    kind: str  # literal "interpolated"
    left_station: Decimal
    right_station: Decimal
    ratio: Decimal
    areas: dict[str, Decimal]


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
    """Compute AEA volumes for the closed range [start, end].

    A bound strictly between two known stations is linearly interpolated at
    full Decimal precision and emitted as a tagged InterpolatedRow (D-05, D-07);
    a bound exactly on a station uses that station's own areas (D-05 adjacency).
    Interpolation is refused outside the covered station domain (D-06) and
    reversed/equal bounds are rejected without auto-swap (D-08). Every selected
    series computes independently over the same partition (D-09)."""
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

    if not table.rows:
        raise VolumeError(["empty table: no stations"])
    first_m = table.rows[0].station.metres
    last_m = table.rows[-1].station.metres

    # Domain check: never extrapolate past the first/last known station (D-06).
    if start_st.metres < first_m:
        errors.append(
            f"start {start} ({start_st.metres}) is below the covered domain; "
            f"available domain {first_m}..{last_m}"
        )
    if end_st.metres > last_m:
        errors.append(
            f"end {end} ({end_st.metres}) is above the covered domain; "
            f"available domain {first_m}..{last_m}"
        )
    if errors:
        raise VolumeError(errors)

    # Build the metre partition: start bound, original stations strictly inside,
    # end bound. Off-coc bounds are interpolated and tagged (D-05, D-07, D-08).
    partition: list[tuple[Decimal, dict[str, Decimal], InterpolatedRow | None]] = []
    interpolated_rows: list[InterpolatedRow] = []

    def add_bound(bound_m: Decimal) -> None:
        for r in table.rows:
            if r.station.metres == bound_m:
                partition.append((bound_m, dict(r.areas), None))
                return
        left = right = None
        for r in table.rows:
            if r.station.metres < bound_m:
                if left is None or r.station.metres > left.station.metres:
                    left = r
            elif r.station.metres > bound_m:
                if right is None or r.station.metres < right.station.metres:
                    right = r
        if left is None or right is None:
            errors.append(
                f"bound {bound_m} outside covered domain {first_m}..{last_m}"
            )
            return
        t = (bound_m - left.station.metres) / (
            right.station.metres - left.station.metres
        )
        areas: dict[str, Decimal] = {}
        for a in aliases:
            if a in left.areas and a in right.areas:
                areas[a] = left.areas[a] + t * (right.areas[a] - left.areas[a])
        row = InterpolatedRow(
            metres=bound_m,
            kind="interpolated",
            left_station=left.station.metres,
            right_station=right.station.metres,
            ratio=t,
            areas=areas,
        )
        interpolated_rows.append(row)
        partition.append((bound_m, areas, row))

    add_bound(start_st.metres)
    for r in table.rows:
        if start_st.metres < r.station.metres < end_st.metres:
            partition.append((r.station.metres, dict(r.areas), None))
    add_bound(end_st.metres)

    # Missing-area check: any selected alias lacking an area at an original or
    # derived station fails the whole calculation (D-11).
    for m, areas, _row in partition:
        for a in aliases:
            if a not in areas:
                errors.append(f"station {m} {a}: missing area")
    if errors:
        raise VolumeError(errors)

    intervals: dict[str, list[IntervalResult]] = {}
    totals_full: dict[str, Decimal] = {}
    for alias in aliases:
        pts = [(m, areas[alias]) for m, areas, _ in partition]
        vols: list[IntervalResult] = []
        for i in range(1, len(pts)):
            m1, a1 = pts[i - 1]
            m2, a2 = pts[i]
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
        stations=[
            r.station
            for r in table.rows
            if start_st.metres <= r.station.metres <= end_st.metres
        ],
        interpolated=interpolated_rows,
        intervals=intervals,
        totals_full=totals_full,
        totals_displayed=totals_displayed,
    )
