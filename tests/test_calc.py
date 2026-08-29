"""AEA volume tests over actual station differences (QTY-01, QTY-02, D-08, D-14)."""

import json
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


def _table_series(tmp_path, rows, aliases):
    """Build a table from (station_text, area_tuple) rows over the given aliases."""
    src = tmp_path / "t.csv"
    header = "station," + ",".join(aliases)
    lines = [header] + [
        f"{st},{','.join(str(a) for a in areas)}" for st, areas in rows
    ]
    src.write_text("\n".join(lines), encoding="utf-8")
    run_dir = start_run(tmp_path, [src])
    mapping = TabularMapping(
        sheet=None,
        station_col="station",
        areas=[SeriesMapping(a, a) for a in aliases],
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


# --- Task 1: off-coc bound interpolation (D-05, D-07, D-08) ---


def test_interpolate_km30635(tmp_path):
    table = _table(tmp_path)
    result = compute_aea(table, "Km30+635", "Km30+640")
    assert len(result.interpolated) == 1
    row = result.interpolated[0]
    assert row.metres == Decimal("30635")
    assert row.kind == "interpolated"
    assert row.left_station == Decimal("30620")
    assert row.right_station == Decimal("30640")
    assert row.ratio == Decimal("0.75")
    assert row.areas["design"] == Decimal("695.5125")


def test_interpolate_both_ends_keeps_extra_peg(tmp_path):
    table = _table(tmp_path)
    result = compute_aea(table, "Km30+635", "Km30+775")
    metres = [r.metres for r in result.interpolated]
    assert Decimal("30635") in metres
    assert Decimal("30775") in metres
    # extra peg 30763.93 still splits intervals (D-08)
    lengths = [i.length for i in result.intervals["design"]]
    assert Decimal("3.93") in lengths


def test_exact_on_coc_not_interpolated(tmp_path):
    table = _table(tmp_path)
    result = compute_aea(table, "Km30+620", "Km30+800")
    assert result.interpolated == []
    first = result.intervals["design"][0]
    assert first.a1 == Decimal("734.55")


def test_interpolate_all_selected_series(tmp_path):
    table = _table_series(
        tmp_path,
        [("Km30+620", (734.55, 700.0)), ("Km30+640", (682.5, 650.0))],
        ["design", "asbuilt"],
    )
    result = compute_aea(table, "Km30+635", "Km30+640", series=["design", "asbuilt"])
    assert len(result.interpolated) == 1
    row = result.interpolated[0]
    assert row.areas["design"] == Decimal("695.5125")
    assert row.areas["asbuilt"] == Decimal("662.5")


def test_volume_json_interpolated(tmp_path):
    from kcs_core.result import write_volume

    table = _table(tmp_path)
    result = compute_aea(table, "Km30+635", "Km30+640")
    path = write_volume(tmp_path, result)
    data = json.loads(path.read_text(encoding="utf-8"))
    interp = data["interpolated"]
    assert isinstance(interp, list) and len(interp) == 1
    entry = interp[0]
    assert entry["kind"] == "interpolated"
    assert entry["left_station"] == "30620"
    assert entry["right_station"] == "30640"
    assert entry["ratio"] == "0.75"
    assert entry["areas"]["design"] == "695.5125"


# --- Task 2: refuse extrapolation/reversed bounds; K98 lengths (D-06, D-08, D-09, D-11) ---


def test_no_extrapolation_below_domain(tmp_path):
    table = _table(tmp_path)
    with pytest.raises(VolumeError) as ei:
        compute_aea(table, "Km30+600", "Km30+620")
    msg = str(ei.value)
    assert "30620" in msg  # available min
    assert "30800" in msg  # available max


def test_no_extrapolation_above_domain(tmp_path):
    table = _table(tmp_path)
    with pytest.raises(VolumeError) as ei:
        compute_aea(table, "Km30+620", "Km30+900")
    msg = str(ei.value)
    assert "30800" in msg  # available max


def test_reversed_bounds_rejected(tmp_path):
    table = _table(tmp_path)
    with pytest.raises(VolumeError):
        compute_aea(table, "Km30+800", "Km30+620")


def test_start_equals_end_rejected(tmp_path):
    table = _table(tmp_path)
    with pytest.raises(VolumeError):
        compute_aea(table, "Km30+620", "Km30+620")


def test_k98_unequal_lengths(tmp_path):
    table = _table_series(
        tmp_path,
        [("30087", (0,)), ("30100", (0,)), ("30103.11", (0,)), ("30120", (0,))],
        ["design"],
    )
    result = compute_aea(table, "30087", "30120")
    lengths = [i.length for i in result.intervals["design"]]
    assert lengths == [Decimal("13"), Decimal("3.11"), Decimal("16.89")]


def test_multi_series_same_partition(tmp_path):
    table = _table_series(
        tmp_path,
        [("Km30+620", (734.55, 700.0)), ("Km30+640", (682.5, 650.0))],
        ["design", "asbuilt"],
    )
    result = compute_aea(table, "Km30+620", "Km30+640", series=["design", "asbuilt"])
    d = result.intervals["design"]
    a = result.intervals["asbuilt"]
    assert len(d) == len(a) == 1
    assert d[0].from_m == a[0].from_m
    assert d[0].to_m == a[0].to_m
    assert d[0].length == a[0].length


def test_missing_series_area_fails_all(tmp_path):
    from kcs_core.station import Station
    from kcs_core.tabular import TableRow, TabularTable

    rows = [
        TableRow(
            Station("Km30+620", Decimal("30620"), "30620"),
            {"design": Decimal("734.55")},
            {},
        ),
        TableRow(
            Station("Km30+640", Decimal("30640"), "30640"),
            {"design": Decimal("682.5")},
            {},
        ),
    ]
    mapping = TabularMapping(
        sheet=None,
        station_col="station",
        areas=[
            SeriesMapping("design", "design"),
            SeriesMapping("asbuilt", "asbuilt"),
        ],
    )
    table = TabularTable(mapping=mapping, rows=rows)
    with pytest.raises(VolumeError) as ei:
        compute_aea(table, "Km30+620", "Km30+640", series=["design", "asbuilt"])
    msg = str(ei.value)
    assert "asbuilt" in msg
    assert "30620" in msg
    assert "30640" in msg
