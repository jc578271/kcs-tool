"""Tidy CSV ingest tests (ING-04, D-01, D-02, D-04, D-10, D-11)."""

import hashlib
from decimal import Decimal
from pathlib import Path

import pytest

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
