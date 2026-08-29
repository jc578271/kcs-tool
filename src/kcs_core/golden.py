"""Versioned golden profile for report-cell quantization (D-13, D-15, D-16).

The golden workbooks cache IEEE float artifacts (e.g. 73484.23815000006) while
the core computes clean Decimal (73484.23815). The profile quantizes the core's
full-precision Decimal to the report-cell places and compares to the golden
*displayed* value (73484.24) — the tolerance is absorbed into the profile's
quantization, never into a float isclose (D-16).
"""

from decimal import ROUND_HALF_UP, Decimal


class GoldenProfile:
    """v1 derived from K95/K98 golden: 2 dp, Excel ROUND (half-away-from-zero).

    This is the ONLY quantization call in the phase. Intervals and sums stay at
    full Decimal precision until a report cell (D-14).
    """

    version = "v1"
    places = Decimal("0.01")

    def round_report(self, value: Decimal) -> Decimal:
        return value.quantize(self.places, rounding=ROUND_HALF_UP)


class GoldenMismatch(Exception):
    """First divergent step between a computed VolumeResult and a committed
    golden fixture (D-16). Fields name the source, the interval or total, the
    expected/actual displayed values, the full-precision operands, the formula,
    and the profile policy so the first divergent step is visible."""

    def __init__(
        self,
        *,
        source: str,
        location: str,
        expected_display: str,
        actual_display: str,
        operands: dict[str, str],
        formula: str,
        profile_version: str,
        policy: str,
    ):
        super().__init__(
            f"{source}: {location} expected {expected_display!r} got "
            f"{actual_display!r} ({formula}; {policy})"
        )
        self.source = source
        self.location = location
        self.expected_display = expected_display
        self.actual_display = actual_display
        self.operands = operands
        self.formula = formula
        self.profile_version = profile_version
        self.policy = policy


def compare_to_fixture(result, fixture, source: str = "fixture") -> None:
    """Compare a computed VolumeResult against a committed golden fixture dict.

    Walks the series' intervals in order, comparing round_report(volume) to the
    fixture's displayed strings, and raises GoldenMismatch at the first
    difference. If every interval matches, compares the displayed total. Exact
    string equality after the profile; no float closeness helper (D-16)."""
    profile = GoldenProfile()
    series = fixture["series"]
    intervals = result.intervals[series]
    displayed = fixture["displayed_intervals"]
    for i, (interval, expected) in enumerate(zip(intervals, displayed)):
        actual = str(profile.round_report(interval.volume))
        if actual != expected:
            raise GoldenMismatch(
                source=source,
                location=f"interval {i + 1} ({interval.from_m}-{interval.to_m})",
                expected_display=expected,
                actual_display=actual,
                operands={
                    "L": str(interval.length),
                    "A1": str(interval.a1),
                    "A2": str(interval.a2),
                    "V": str(interval.volume),
                },
                formula=result.formula,
                profile_version=result.profile_version,
                policy="2 decimal places, ROUND_HALF_UP",
            )
    expected_total = fixture["displayed_total"]
    actual_total = str(result.totals_displayed[series])
    if actual_total != expected_total:
        raise GoldenMismatch(
            source=source,
            location="report total",
            expected_display=expected_total,
            actual_display=actual_total,
            operands={},
            formula=result.formula,
            profile_version=result.profile_version,
            policy="2 decimal places, ROUND_HALF_UP",
        )
