"""Wave 0 golden-gate tests (AUD-02, D-05..D-08, GP-1, GP-3).

The modules under test (kcs_core.golden_gate) are created in 06-02; imports
therefore live inside the test functions so collection succeeds and the tests
fail at runtime until that plan lands. No production code is implemented here.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.calc import compute_aea
from kcs_core.result import write_tabular
from kcs_core.station import Station
from kcs_core.tabular import SeriesMapping, TabularMapping, TableRow, TabularTable

GOLDEN = Path(__file__).parent / "golden"
K95_FIXTURE = GOLDEN / "k95_km30620_km30800.json"
K98_FIXTURE = GOLDEN / "k98_km30087_km30220.json"


def _load(name):
    return json.loads((GOLDEN / name).read_text(encoding="utf-8"))


def _write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _table_from_fixture(fixture):
    """Same in-memory builder as tests/test_golden.py (never opens Excel)."""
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


def _combined_table(tamper: str | None = None):
    """One TabularTable covering both fixture ranges so verify_golden can
    compute_aea both committed fixtures from one run's tabular.json. When
    tamper names a metres value, that station's design area is doubled so the
    K95 golden comparison fails."""
    rows = []
    seen = set()
    for name in (K95_FIXTURE.name, K98_FIXTURE.name):
        for entry in _load(name)["stations"]:
            metres = entry["metres"]
            if metres in seen:
                continue
            seen.add(metres)
            area = Decimal(entry["area"])
            if tamper == metres:
                area = area * 2
            rows.append(
                TableRow(
                    Station(metres, Decimal(metres), metres),
                    {"design": area},
                    {},
                )
            )
    mapping = TabularMapping(
        sheet=None, station_col="station", areas=[SeriesMapping("design", "design")]
    )
    return TabularTable(mapping=mapping, rows=rows)


def _run_dir(tmp_path, table):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    # empty discovered-sections list so area.assert_writable passes and the
    # golden gate is the only thing that can block the official write
    _write_json(run_dir / "sections.json", {"sections": []})
    _write_json(run_dir / "run.json", {"status": "active"})
    write_tabular(run_dir, table)
    return run_dir


def test_collect_k98_without_displayed_intervals(tmp_path):
    """The committed K98 fixture has lengths + displayed_total but no
    per-interval displayed list; the collecting comparator must not KeyError."""
    from kcs_core.golden_gate import collect_fixture_mismatches

    fixture = _load(K98_FIXTURE.name)
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    mismatches = collect_fixture_mismatches(result, fixture, source=K98_FIXTURE.name)
    assert isinstance(mismatches, list)


def test_collect_all_mismatches(tmp_path):
    """Two interval mismatches plus the total mismatch all appear in one
    collected report — the walker never stops at the first divergence (D-06)."""
    from kcs_core.golden_gate import collect_fixture_mismatches

    fixture = _load(K95_FIXTURE.name)
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    bad = dict(fixture)
    bad["displayed_intervals"] = list(fixture["displayed_intervals"])
    bad["displayed_intervals"][1] = "99999.99"
    bad["displayed_intervals"][5] = "88888.88"
    bad["displayed_total"] = "77777.77"
    mismatches = collect_fixture_mismatches(result, bad, source=K95_FIXTURE.name)
    assert len(mismatches) == 3
    locations = " | ".join(str(m["location"]) for m in mismatches)
    assert "interval 2" in locations
    assert "interval 6" in locations
    assert "total" in locations


def test_golden_report_persisted(tmp_path):
    """verify_golden persists golden_report.json with identities, mismatches,
    count and pass flag; count always equals len(mismatches) (D-06)."""
    from kcs_core.golden_gate import verify_golden

    run_dir = _run_dir(tmp_path, _combined_table())
    report = verify_golden(run_dir)
    path = run_dir / "golden_report.json"
    assert path.is_file()
    persisted = json.loads(path.read_text(encoding="utf-8"))
    for key in ("generated_at", "profile_version", "mismatches", "mismatch_count", "passed"):
        assert key in persisted
    # fixture identities are sha256 digests of both committed fixtures
    text = json.dumps(persisted)
    assert "sha256" in text
    assert "k95_km30620_km30800.json" in text
    assert "k98_km30087_km30220.json" in text
    assert persisted["mismatch_count"] == len(persisted["mismatches"])
    # the committed table reproduces both committed fixtures exactly
    assert report["passed"] is True


def test_typed_locators_aea(tmp_path):
    """Each AEA mismatch row carries domain aea with series/from_m/to_m/
    interval_index, and the lift and workbook locator schemas are complete on
    the row (schema-complete now, exercised on AEA data — D-07, A5)."""
    from kcs_core.golden_gate import collect_fixture_mismatches

    fixture = _load(K95_FIXTURE.name)
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    bad = dict(fixture)
    bad["displayed_intervals"] = list(fixture["displayed_intervals"])
    bad["displayed_intervals"][1] = "99999.99"
    mismatches = collect_fixture_mismatches(result, bad, source=K95_FIXTURE.name)
    assert len(mismatches) == 1
    row = mismatches[0]
    assert row["domain"] == "aea"
    by_domain = {loc["domain"]: loc for loc in row["locators"]}
    for key in ("series", "from_m", "to_m", "interval_index"):
        assert key in by_domain["aea"]
    for key in ("section_id", "lift_index", "side", "component_id"):
        assert key in by_domain["lift"]
    for key in ("sheet", "ref"):
        assert key in by_domain["workbook"]


def test_recoverable_golden_state(tmp_path):
    """A golden fail stays recoverable: run.json status is never rewritten to
    the source-tamper lock and golden_state.json appends a fail row (D-08,
    GP-3)."""
    from kcs_core.golden_gate import verify_golden

    run_dir = _run_dir(tmp_path, _combined_table(tamper="30700"))
    report = verify_golden(run_dir)
    assert report["passed"] is False
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert run["status"] == "active"
    state = json.loads((run_dir / "golden_state.json").read_text(encoding="utf-8"))
    state_rows = state["rows"] if isinstance(state, dict) else state
    assert state_rows[-1]["result"] == "fail"


def test_official_write_blocked_on_mismatch(tmp_path):
    """assert_official_writable raises when verify_golden has mismatches, and
    the error names the report (D-05)."""
    from kcs_core.golden_gate import GoldenGateError, assert_official_writable

    run_dir = _run_dir(tmp_path, _combined_table(tamper="30700"))
    with pytest.raises(GoldenGateError) as ei:
        assert_official_writable(run_dir)
    assert "golden_report.json" in " ".join(ei.value.errors)


def test_fresh_pass_reopens_run(tmp_path):
    """A later pass row with the current fingerprint reopens official writes;
    the prior fail row remains in the history (D-08)."""
    from kcs_core.golden_gate import GoldenGateError, assert_official_writable, verify_golden

    run_dir = _run_dir(tmp_path, _combined_table(tamper="30700"))
    with pytest.raises(GoldenGateError):
        assert_official_writable(run_dir)
    # repair the tampered area: the fresh pass licenses the official write again
    write_tabular(run_dir, _combined_table())
    verify_golden(run_dir)
    assert_official_writable(run_dir)
    state = json.loads((run_dir / "golden_state.json").read_text(encoding="utf-8"))
    state_rows = state["rows"] if isinstance(state, dict) else state
    assert [row["result"] for row in state_rows] == ["fail", "pass"]


def test_both_fixtures_always_run(tmp_path):
    """One verify_golden call evaluates BOTH AEA fixtures regardless of the
    run's K class (D-05)."""
    from kcs_core.golden_gate import verify_golden

    run_dir = _run_dir(tmp_path, _combined_table())
    verify_golden(run_dir)
    persisted = json.loads(
        (run_dir / "golden_report.json").read_text(encoding="utf-8")
    )
    text = json.dumps(persisted)
    assert "k95_km30620_km30800.json" in text
    assert "k98_km30087_km30220.json" in text

def test_uncovered_domain_fails_closed(tmp_path):
    """A K95-only ingest cannot evaluate the K98 fixture: verify_golden raises
    GoldenGateError naming the fixture — never a raw VolumeError, so lift and
    dossier callers map it to an error envelope (WR: fail-closed D-05)."""
    from kcs_core.golden_gate import GoldenGateError, verify_golden

    run_dir = _run_dir(tmp_path, _table_from_fixture(_load(K95_FIXTURE.name)))
    with pytest.raises(GoldenGateError) as ei:
        verify_golden(run_dir)
    assert "k98_km30087_km30220.json" in " ".join(ei.value.errors)


def test_interval_count_mismatch_is_its_own_row(tmp_path):
    """A fixture whose displayed-interval count differs from the computed
    interval count gets an explicit count-mismatch row — zip() must not
    silently truncate the walk (WR-03, D-06)."""
    from kcs_core.golden_gate import collect_fixture_mismatches

    fixture = _load(K95_FIXTURE.name)
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    bad = dict(fixture)
    bad["displayed_intervals"] = fixture["displayed_intervals"][:-1]  # one short
    mismatches = collect_fixture_mismatches(result, bad, source=K95_FIXTURE.name)
    locations = " | ".join(str(m["location"]) for m in mismatches)
    assert "interval count" in locations
