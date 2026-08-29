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
