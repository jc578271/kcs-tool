"""Golden profile quantization and CLI end-to-end (QTY-03, D-13, D-15, D-16)."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.calc import compute_aea
from kcs_core.golden import GoldenMismatch, GoldenProfile, compare_to_fixture
from kcs_core.station import Station
from kcs_core.tabular import SeriesMapping, TabularMapping, TableRow, TabularTable

FIXTURE = Path(__file__).parent / "fixtures" / "k95_design.csv"
GOLDEN = Path(__file__).parent / "golden"
K95_FIXTURE = GOLDEN / "k95_km30620_km30800.json"
K98_FIXTURE = GOLDEN / "k98_km30087_km30220.json"


def _table_from_fixture(fixture):
    """Build a TabularTable in-memory from a committed golden fixture's station
    areas so pytest never opens Excel or the binary workbooks (QTY-03)."""
    series = fixture["series"]
    rows = [
        TableRow(
            Station(entry["metres"], Decimal(entry["metres"]), entry["metres"]),
            {series: Decimal(entry["area"])},
            {},
        )
        for entry in fixture["stations"]
    ]
    mapping = TabularMapping(
        sheet=None, station_col="station", areas=[SeriesMapping(series, series)]
    )
    return TabularTable(mapping=mapping, rows=rows)


def test_profile_v1_locked():
    assert GoldenProfile.version == "v1"
    assert GoldenProfile.places == Decimal("0.01")


def test_round_report_73484_23815():
    assert GoldenProfile().round_report(Decimal("73484.23815")) == Decimal("73484.24")


def test_round_half_up_tie():
    # synthetic .xx5 tie rounds up, matching Excel ROUND half-away-from-zero (A2)
    assert GoldenProfile().round_report(Decimal("1.005")) == Decimal("1.01")
    assert GoldenProfile().round_report(Decimal("1.015")) == Decimal("1.02")
    # no golden .xx5 cell exists; ROUND_HALF_UP is inferred from Excel ROUND (A2)
    assert GoldenProfile().round_report(Decimal("1.225")) == Decimal("1.23")


def test_k95_total():
    fixture = json.loads(K95_FIXTURE.read_text(encoding="utf-8"))
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    profile = GoldenProfile()
    total = sum((i.volume for i in result.intervals["design"]), Decimal(0))
    assert str(profile.round_report(total)) == fixture["displayed_total"]
    assert str(result.totals_displayed["design"]) == fixture["displayed_total"]


def test_k95_per_interval_displayed():
    fixture = json.loads(K95_FIXTURE.read_text(encoding="utf-8"))
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    profile = GoldenProfile()
    intervals = result.intervals["design"]
    assert len(intervals) == len(fixture["interval_volumes"]) == 10
    displayed = [str(profile.round_report(i.volume)) for i in intervals]
    assert displayed == fixture["displayed_intervals"]
    # full precision preserved on the interval object (D-14)
    assert intervals[7].volume == Decimal("2254.89645")
    # first-station volume 0 is a station row, not an IntervalResult (QTY-02)
    assert all(i.to_m != Decimal("30620") for i in intervals)


def test_k95_not_cached_float():
    fixture = json.loads(K95_FIXTURE.read_text(encoding="utf-8"))
    assert fixture["displayed_total"] == "73484.24"
    # the dtich G77 cached IEEE artifact must not be the expected total (D-13)
    assert "73484.23815000006" not in json.dumps(fixture)
    assert "authority" in fixture


def test_profile_locked():
    import inspect

    assert GoldenProfile.version == "v1"
    # round_report has no caller-selectable precision/places argument (D-15)
    sig = inspect.signature(GoldenProfile.round_report)
    assert "places" not in sig.parameters
    assert "precision" not in sig.parameters


def test_k98_lengths_and_zero_design():
    fixture = json.loads(K98_FIXTURE.read_text(encoding="utf-8"))
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    lengths = [str(i.length) for i in result.intervals["design"]]
    assert lengths == fixture["lengths"]
    # extra peg 30103.11 is a first-class interval endpoint (QTY-01, D-08)
    assert Decimal("30103.11") in [i.to_m for i in result.intervals["design"]]
    # design areas are 0, so the displayed total is a valid numeric zero (D-11)
    assert str(result.totals_displayed["design"]) == fixture["displayed_total"]


def test_k98_excludes_later_pegs():
    fixture = json.loads(K98_FIXTURE.read_text(encoding="utf-8"))
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    endpoints = {i.to_m for i in result.intervals["design"]}
    for peg in fixture["excluded_pegs"]:
        assert Decimal(peg) not in endpoints


def test_mismatch_names_first_interval():
    fixture = json.loads(K95_FIXTURE.read_text(encoding="utf-8"))
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    bad = dict(fixture)
    bad["displayed_intervals"] = list(fixture["displayed_intervals"])
    bad["displayed_intervals"][1] = "99999.99"  # second interval wrong
    with pytest.raises(GoldenMismatch) as ei:
        compare_to_fixture(result, bad, source="k95_km30620_km30800.json")
    err = ei.value
    assert "interval 2" in err.location
    assert err.expected_display == "99999.99"
    assert err.actual_display == "12907.60"
    assert err.operands["L"] == "20"
    assert err.operands["A1"] == "682.5"
    assert err.operands["A2"] == "608.26"
    assert err.operands["V"] == "12907.60"
    assert err.formula == "V = L * (A1 + A2) / 2"
    assert err.profile_version == "v1"
    assert "ROUND_HALF_UP" in err.policy


def test_mismatch_total():
    fixture = json.loads(K95_FIXTURE.read_text(encoding="utf-8"))
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    bad = dict(fixture)
    bad["displayed_total"] = "99999.99"
    with pytest.raises(GoldenMismatch) as ei:
        compare_to_fixture(result, bad)
    assert ei.value.location == "report total"


def test_cli_ingest_volume(tmp_path, monkeypatch):
    from kcs_cli.main import main

    src = tmp_path / "k95_design.csv"
    src.write_bytes(FIXTURE.read_bytes())
    monkeypatch.chdir(tmp_path)

    assert main(["--workspace", str(tmp_path), "start", "--source", str(src)]) == 0
    run_dir = next((tmp_path / "runs").iterdir())
    run_id = run_dir.name

    assert (
        main(
            [
                "--workspace",
                str(tmp_path),
                "ingest",
                "--run",
                run_id,
                "--source",
                str(src),
                "--station-col",
                "station",
                "--area",
                "design=design",
            ]
        )
        == 0
    )
    assert (
        main(
            ["--workspace", str(tmp_path), "volume", "--run", run_id, "--start", "Km30+620", "--end", "Km30+800"]
        )
        == 0
    )

    vol = json.loads((run_dir / "volume.json").read_text(encoding="utf-8"))
    assert vol["totals_displayed"]["design"] == "73484.24"
    assert vol["profile_version"] == "v1"
    assert "(A1 + A2) / 2" in vol["formula"]
