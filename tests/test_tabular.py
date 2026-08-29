"""Tidy CSV + XLSX ingest tests (ING-04, D-01..D-04, D-09..D-12)."""

import hashlib
import re
import zipfile
from decimal import Decimal
from pathlib import Path

import openpyxl
import pytest

from kcs_cli.main import main
from kcs_core.run import start_run
from kcs_core.station import Station
from kcs_core.tabular import IngestError, SeriesMapping, TabularMapping, ingest_tabular

FIXTURE = Path(__file__).parent / "fixtures" / "k95_design.csv"


def _copy_fixture(tmp_path) -> Path:
    p = tmp_path / "k95_design.csv"
    p.write_bytes(FIXTURE.read_bytes())
    return p


def _mapping() -> TabularMapping:
    return TabularMapping(
        sheet=None, station_col="station", areas=[SeriesMapping("design", "design")]
    )


def test_ingest_csv_k95_design(tmp_path):
    src = _copy_fixture(tmp_path)
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _mapping())
    assert len(table.rows) == 11
    metres = [r.station.metres for r in table.rows]
    assert metres == sorted(metres)
    # alias design keeps the original header text (D-10)
    assert table.mapping.areas[0].header == "design"
    # Km30+800 area is a valid numeric zero (D-11)
    last = table.rows[-1]
    assert last.station.metres == Decimal("30800")
    assert last.areas["design"] == Decimal("0")


def test_ingest_calls_verify_sources_active(tmp_path):
    src = _copy_fixture(tmp_path)
    run_dir = start_run(tmp_path, [src])
    # active run proceeds
    table = ingest_tabular(run_dir, src, _mapping())
    assert len(table.rows) == 11
    # a locked run refuses to ingest (Phase 1 contract)
    src.write_bytes(b"changed\n")
    with pytest.raises(IngestError):
        ingest_tabular(run_dir, src, _mapping())


def test_source_bytes_unchanged_after_ingest(tmp_path):
    src = _copy_fixture(tmp_path)
    before_hash = hashlib.sha256(src.read_bytes()).hexdigest()
    before_size = src.stat().st_size
    run_dir = start_run(tmp_path, [src])
    ingest_tabular(run_dir, src, _mapping())
    assert hashlib.sha256(src.read_bytes()).hexdigest() == before_hash
    assert src.stat().st_size == before_size


def test_parse_station_reused(tmp_path):
    src = _copy_fixture(tmp_path)
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _mapping())
    peg = next(r for r in table.rows if r.station.metres == Decimal("30763.93"))
    assert isinstance(peg.station, Station)
    assert peg.station.metres == Decimal("30763.93")


def _write_csv(tmp_path, text: str) -> Path:
    p = tmp_path / "t.csv"
    p.write_text(text, encoding="utf-8")
    return p


def test_empty_table_fails(tmp_path):
    # header only, no data rows
    src = _write_csv(tmp_path, "station,design\n")
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError):
        ingest_tabular(run_dir, src, _mapping())
    assert not (run_dir / "tabular.json").exists()


def test_missing_station_or_area_column_fails(tmp_path):
    src = _write_csv(tmp_path, "station,design\nKm30+620,734.55\n")
    run_dir = start_run(tmp_path, [src])
    # missing station column
    bad = TabularMapping(sheet=None, station_col="nope", areas=[SeriesMapping("design", "design")])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, bad)
    assert "nope" in str(ei.value)
    # missing area column
    bad2 = TabularMapping(sheet=None, station_col="station", areas=[SeriesMapping("design", "nope")])
    with pytest.raises(IngestError) as ei2:
        ingest_tabular(run_dir, src, bad2)
    assert "nope" in str(ei2.value)
    assert not (run_dir / "tabular.json").exists()


def test_unparseable_station_row_fails_whole(tmp_path):
    src = _write_csv(
        tmp_path, "station,design\nKm30+620,734.55\nBADSTATION,1\nKm30+640,682.5\n"
    )
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _mapping())
    assert "BADSTATION" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()


def test_aggregated_errors(tmp_path):
    src = _write_csv(
        tmp_path, "station,design\nBAD1,1\nKm30+620,734.55\nBAD2,2\n"
    )
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _mapping())
    assert len(ei.value.errors) >= 2
    assert not (run_dir / "tabular.json").exists()


# --- XLSX ingest (D-01, D-03) ---


def _write_xlsx(tmp_path, rows, sheet="Data") -> Path:
    """rows = list of lists; first row is the header."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row, start=1):
            ws.cell(row=r, column=c, value=val)
    p = tmp_path / "t.xlsx"
    wb.save(p)
    return p


def _add_cached_value(path: Path, cell_ref: str, cached: str) -> None:
    """Fill the empty <v/> of a formula cell so data_only=True returns a number."""
    with zipfile.ZipFile(path) as zin:
        items = {i.filename: zin.read(i.filename) for i in zin.infolist()}
    sheet_name = [n for n in items if n.startswith("xl/worksheets/")][0]
    xml = items[sheet_name].decode("utf-8")
    cell_pat = re.compile(r'(<c r="%s"[^>]*>.*?</c>)' % cell_ref, re.S)

    def repl(m):
        return re.sub(r"<v\s*/>", f"<v>{cached}</v>", m.group(1))

    items[sheet_name] = cell_pat.sub(repl, xml).encode("utf-8")
    with zipfile.ZipFile(path, "w") as zout:
        for name, data in items.items():
            zout.writestr(name, data)


def _xlsx_mapping(sheet="Data", station_col="A", area="design=B") -> TabularMapping:
    alias, _, col = area.partition("=")
    return TabularMapping(sheet=sheet, station_col=station_col, areas=[SeriesMapping(alias, col)])


def test_xlsx_numeric_cells(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", 734.55]])
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _xlsx_mapping())
    assert len(table.rows) == 1
    assert table.rows[0].station.metres == Decimal("30620")
    assert table.rows[0].areas["design"] == Decimal("734.55")


def test_xlsx_header_text_mapping(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", 734.55]])
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _xlsx_mapping(station_col="station", area="design=design"))
    assert table.rows[0].areas["design"] == Decimal("734.55")


def test_xlsx_formula_provenance_kept(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", "=ROUND(734.55,2)"]])
    _add_cached_value(src, "B2", "734.55")
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _xlsx_mapping())
    row = table.rows[0]
    assert row.areas["design"] == Decimal("734.55")
    prov = row.provenance["design"][0]
    assert prov["formula"] == "=ROUND(734.55,2)"
    assert "Data!B2" in prov["ref"]
    assert prov["cached"] == "734.55"


def test_xlsx_missing_cached_formula_is_error(tmp_path):
    # formula cell with no cached numeric value (empty <v/>)
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", "=ROUND(734.55,2)"]])
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _xlsx_mapping())
    assert "Data!B2" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()


def test_xlsx_non_numeric_cached_is_error(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", "not-a-number"]])
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _xlsx_mapping())
    assert "Data!B2" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()


def test_missing_sheet_is_error(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", 734.55]])
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _xlsx_mapping(sheet="Nope"))
    assert "Nope" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()


def test_cli_sheet_flag(tmp_path, monkeypatch):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", 734.55]])
    run_dir = start_run(tmp_path, [src])
    monkeypatch.chdir(tmp_path)
    rc = main(
        [
            "ingest",
            "--run",
            run_dir.name,
            "--source",
            str(src),
            "--sheet",
            "Data",
            "--station-col",
            "A",
            "--area",
            "design=B",
        ]
    )
    assert rc == 0


# --- blank rows, sort, duplicate coalesce, conflicts (D-04) ---


def test_blank_rows_ignored_and_sorted(tmp_path):
    src = _write_csv(
        tmp_path, "station,design\nKm30+640,682.5\n\nKm30+620,734.55\n"
    )
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _mapping())
    metres = [r.station.metres for r in table.rows]
    assert metres == [Decimal("30620"), Decimal("30640")]
    assert metres == sorted(metres)


def test_duplicate_agreeing_coalesced(tmp_path):
    src = _write_csv(tmp_path, "station,design\nKm30+087,12.5\nKm30087,12.5\n")
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _mapping())
    assert len(table.rows) == 1
    row = table.rows[0]
    assert row.station.canonical_id == "30087"
    assert row.areas["design"] == Decimal("12.5")
    assert len(row.provenance["design"]) == 2  # both source rows retained (D-04)


def test_conflicting_duplicate_fails_whole(tmp_path):
    src = _write_csv(tmp_path, "station,design\nKm30+087,734.55\nKm30087,700\n")
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _mapping())
    assert len(ei.value.errors) >= 1
    assert "30087" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()


def test_unparseable_and_conflict_aggregated(tmp_path):
    src = _write_csv(
        tmp_path, "station,design\nBADSTATION,1\nKm30+087,734.55\nKm30087,700\n"
    )
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _mapping())
    joined = str(ei.value)
    assert "BADSTATION" in joined
    assert "30087" in joined
    assert not (run_dir / "tabular.json").exists()


# --- multi-series aliases, zero vs blank, hash-guard (D-09..D-12, ING-04) ---


def test_multi_series_aliases(tmp_path):
    src = _write_xlsx(
        tmp_path, [["station", "design", "Nghiệm thu"], ["Km30+620", 734.55, 700.0]]
    )
    run_dir = start_run(tmp_path, [src])
    mapping = TabularMapping(
        sheet="Data",
        station_col="station",
        areas=[SeriesMapping("design", "design"), SeriesMapping("accepted", "Nghiệm thu")],
    )
    table = ingest_tabular(run_dir, src, mapping)
    row = table.rows[0]
    assert set(row.areas) == {"design", "accepted"}
    assert row.areas["design"] == Decimal("734.55")
    assert row.areas["accepted"] == Decimal("700")
    # original header retained on the accepted alias (D-10)
    accepted = next(sm for sm in table.mapping.areas if sm.alias == "accepted")
    assert accepted.header == "Nghiệm thu"


def test_same_table_station_axis(tmp_path):
    src = _write_xlsx(
        tmp_path, [["station", "design", "accepted"], ["Km30+620", 734.55, 700.0]]
    )
    run_dir = start_run(tmp_path, [src])
    mapping = TabularMapping(
        sheet="Data",
        station_col="A",
        areas=[SeriesMapping("design", "B"), SeriesMapping("accepted", "C")],
    )
    table = ingest_tabular(run_dir, src, mapping)
    assert len(table.rows) == 1
    assert table.rows[0].areas["design"] == Decimal("734.55")
    assert table.rows[0].areas["accepted"] == Decimal("700")
    # a series naming a second sheet is rejected (D-12)
    bad = TabularMapping(
        sheet="Data",
        station_col="A",
        areas=[SeriesMapping("design", "B"), SeriesMapping("accepted", "C", sheet="Other")],
    )
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, bad)
    assert "accepted" in str(ei.value)


def test_numeric_zero_valid(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+800", 0]])
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _xlsx_mapping())
    assert table.rows[0].areas["design"] == Decimal("0")


def test_blank_area_not_zero(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", None]])
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _xlsx_mapping())
    assert "Km30+620" in str(ei.value)
    assert "design" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()


def test_hash_guard_blocks_ingest(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", 734.55]])
    run_dir = start_run(tmp_path, [src])
    src.write_bytes(b"changed\n")
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _xlsx_mapping())
    assert "locked" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()


def test_source_unchanged_after_xlsx_ingest(tmp_path):
    src = _write_xlsx(tmp_path, [["station", "design"], ["Km30+620", 734.55]])
    before = hashlib.sha256(src.read_bytes()).hexdigest()
    run_dir = start_run(tmp_path, [src])
    ingest_tabular(run_dir, src, _xlsx_mapping())
    assert hashlib.sha256(src.read_bytes()).hexdigest() == before


# --- CR-01 ragged CSV missing field (D-04) ---


def test_cr01_ragged_csv_missing_field_is_ingest_error(tmp_path):
    # header station,design but the data line has no delimiter and no area field
    src = _write_csv(tmp_path, "station,design\nKm30+620\n")
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError):
        ingest_tabular(run_dir, src, _mapping())
    assert not (run_dir / "tabular.json").exists()


# --- CR-02 XLSX empty station on a non-empty row (D-04) ---


def test_cr02_xlsx_empty_station_nonempty_row_fails(tmp_path):
    # station cell empty but the mapped area cell holds 734.55 -> must fail closed
    src = _write_xlsx(
        tmp_path, [["station", "design"], [None, 734.55], ["Km30+640", 682.5]]
    )
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError):
        ingest_tabular(run_dir, src, _xlsx_mapping())
    assert not (run_dir / "tabular.json").exists()


def test_xlsx_fully_empty_row_still_skipped(tmp_path):
    # a fully empty mapped row drops out; the valid row still ingests
    src = _write_xlsx(
        tmp_path, [["station", "design"], [None, None], ["Km30+640", 682.5]]
    )
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _xlsx_mapping())
    assert len(table.rows) == 1
    assert table.rows[0].station.metres == Decimal("30640")
    assert table.rows[0].areas["design"] == Decimal("682.5")


# --- CR-03 coalesce by Station.metres (D-04, QTY-01) ---


def test_cr03_conflicting_equal_metres_fails(tmp_path):
    # Km30+087 and Km30+087.00 are Decimal-equal but different canonical_id
    # spellings; disagreeing areas must fail the whole import
    src = _write_csv(
        tmp_path, "station,design\nKm30+087,100\nKm30+087.00,200\nKm30+100,300\n"
    )
    run_dir = start_run(tmp_path, [src])
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, _mapping())
    assert "100" in str(ei.value)
    assert "200" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()


def test_cr03_agreeing_equal_metres_coalesce(tmp_path):
    # agreeing areas at Decimal-equal metres coalesce into one row with merged
    # provenance, sorted by metres
    src = _write_csv(
        tmp_path, "station,design\nKm30+087,100\nKm30+087.00,100\nKm30+100,300\n"
    )
    run_dir = start_run(tmp_path, [src])
    table = ingest_tabular(run_dir, src, _mapping())
    assert len(table.rows) == 2
    metres = [r.station.metres for r in table.rows]
    assert metres == sorted(metres)
    group = next(r for r in table.rows if r.station.metres == Decimal("30087"))
    assert group.areas["design"] == Decimal("100")
    assert len(group.provenance["design"]) == 2


def test_offset_elev_csv_is_not_an_area_table(tmp_path):
    src = _write_csv(tmp_path, "STT,K.cach toi tim,Cao do\n1,0,311.58\n")
    run_dir = start_run(tmp_path, [src])
    mapping = TabularMapping(
        sheet=None, station_col="STT", areas=[SeriesMapping("design", "design")]
    )
    with pytest.raises(IngestError) as ei:
        ingest_tabular(run_dir, src, mapping)
    assert "design" in str(ei.value)
    assert not (run_dir / "tabular.json").exists()
