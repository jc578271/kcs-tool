"""AEA volume tests over actual station differences (QTY-01, QTY-02, D-08, D-14)."""

from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.calc import VolumeError, compute_aea
from kcs_core.golden import GoldenProfile
from kcs_core.run import start_run
from kcs_core.tabular import SeriesMapping, TabularMapping, ingest_tabular

FIXTURE = Path(__file__).parent / "fixtures" / "k95_design.csv"


def _table(tmp_path):
    src = tmp_path / "k95_design.csv"
    src.write_bytes(FIXTURE.read_bytes())
    run_dir = start_run(tmp_path, [src])
    mapping = TabularMapping(
        sheet=None, station_col="station", areas=[SeriesMapping("design", "design")]
    )
    return ingest_tabular(run_dir, src, mapping)


def test_aea_g27(tmp_path):
    table = _table(tmp_path)
    result = compute_aea(table, "Km30+620", "Km30+800")
    first = result.intervals["design"][0]
    assert first.from_m == Decimal("30620")
    assert first.to_m == Decimal("30640")
    assert first.length == Decimal("20")
    assert first.volume == Decimal("14170.5")


def test_extra_peg_splits(tmp_path):
    table = _table(tmp_path)
    result = compute_aea(table, "Km30+620", "Km30+800")
    lengths = [i.length for i in result.intervals["design"]]
    assert Decimal("3.93") in lengths
    assert Decimal("16.07") in lengths
    # no 40 m merged span (QTY-01, D-08)
    assert Decimal("40") not in lengths
    # the 3.93 and 16.07 are adjacent around the extra peg 30763.93
    idx = lengths.index(Decimal("3.93"))
    assert lengths[idx + 1] == Decimal("16.07")


def test_first_station_volume_zero(tmp_path):
    table = _table(tmp_path)
    result = compute_aea(table, "Km30+620", "Km30+800")
    # the 30620 station row exists
    assert result.stations[0].metres == Decimal("30620")
    # no interval ends at 30620 with nonzero volume
    assert all(i.to_m != Decimal("30620") for i in result.intervals["design"])


def test_full_precision_sum(tmp_path):
    table = _table(tmp_path)
    result = compute_aea(table, "Km30+620", "Km30+800")
    total = sum((i.volume for i in result.intervals["design"]), Decimal(0))
    assert total == Decimal("73484.23815")
    assert result.totals_full["design"] == Decimal("73484.23815")


def test_k95_displayed_total(tmp_path):
    table = _table(tmp_path)
    result = compute_aea(table, "Km30+620", "Km30+800")
    profile = GoldenProfile()
    assert profile.round_report(result.totals_full["design"]) == Decimal("73484.24")
    assert str(result.totals_displayed["design"]) == "73484.24"


def test_start_equals_end_fails(tmp_path):
    table = _table(tmp_path)
    with pytest.raises(VolumeError):
        compute_aea(table, "Km30+620", "Km30+620")


def test_reversed_bounds_not_swapped(tmp_path):
    table = _table(tmp_path)
    with pytest.raises(VolumeError):
        compute_aea(table, "Km30+800", "Km30+620")
