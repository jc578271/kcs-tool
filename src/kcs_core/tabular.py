"""Tidy tabular ingest (CSV this plan) with user-mapped station/area columns,
normalized onto the Phase 1 canonical station identity (D-01..D-04, D-10, D-11).

The source is read-only and hash-guarded by verify_sources before any open
(Phase 1 contract). Every validation problem is aggregated and raised once;
a partial table is never produced (D-04).
"""

import csv
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from kcs_core.run import verify_sources
from kcs_core.station import Station, parse_station


class IngestError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class SeriesMapping:
    alias: str
    column: str
    header: str | None = None  # original header text, resolved after ingest (D-10)
    address: str | None = None  # column cell ref, resolved after ingest (D-02)


@dataclass(frozen=True)
class TabularMapping:
    sheet: str | None
    station_col: str
    areas: list[SeriesMapping]


@dataclass
class TableRow:
    station: Station
    areas: dict[str, Decimal]  # alias -> area
    provenance: dict[str, str]  # alias -> cell ref


@dataclass
class TabularTable:
    mapping: TabularMapping
    rows: list[TableRow]


def _cell_ref(col_idx: int, row_num: int) -> str:
    """0-based column index + 1-based row number -> A1-style ref."""
    letters = ""
    n = col_idx + 1
    while n:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return f"{letters}{row_num}"


def _read_csv(source: Path, mapping: TabularMapping, errors: list[str]) -> list[TableRow]:
    rows: list[TableRow] = []
    with open(source, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = None
        for row in reader:
            if any(cell.strip() for cell in row):
                header = [c.strip() for c in row]
                break
        if header is None:
            errors.append("empty table: no header row")
            return rows

        try:
            station_idx = header.index(mapping.station_col)
        except ValueError:
            errors.append(f"missing station column: {mapping.station_col}")
            return rows

        area_idx: dict[str, int] = {}
        for sm in mapping.areas:
            try:
                area_idx[sm.alias] = header.index(sm.column)
            except ValueError:
                errors.append(f"missing area column: {sm.column}")
        if errors:
            return rows

        # resolve original header text + column address for each series (D-10)
        for sm in mapping.areas:
            sm.header = header[area_idx[sm.alias]]
            sm.address = _cell_ref(area_idx[sm.alias], 1)

        for row_num, row in enumerate(reader, start=2):
            if not any(cell.strip() for cell in row):
                continue  # skip fully blank data rows (D-04)
            station_text = row[station_idx].strip()
            res = parse_station(station_text)
            if not isinstance(res, Station):
                errors.append(f"row {row_num}: unparseable station {station_text!r}")
                continue

            areas: dict[str, Decimal] = {}
            provenance: dict[str, str] = {}
            ok = True
            for sm in mapping.areas:
                cell = row[area_idx[sm.alias]].strip()
                if cell == "":
                    errors.append(f"row {row_num} {sm.alias}: blank area")
                    ok = False
                    continue
                try:
                    areas[sm.alias] = Decimal(cell.replace(",", "."))
                except Exception:
                    errors.append(f"row {row_num} {sm.alias}: non-numeric area {cell!r}")
                    ok = False
                    continue
                provenance[sm.alias] = _cell_ref(area_idx[sm.alias], row_num)
            if ok:
                rows.append(TableRow(station=res, areas=areas, provenance=provenance))
    return rows


def ingest_tabular(run_dir: Path, source: Path, mapping: TabularMapping) -> TabularTable:
    """Verify the run is active, confirm the source is recorded, then read the
    tidy CSV into a normalized table. Raises IngestError on any problem and
    never writes tabular.json on failure."""
    errors: list[str] = []

    status = verify_sources(run_dir)
    if status != "active":
        raise IngestError([f"run is {status}; refusing to ingest"])

    try:
        manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise IngestError([f"no run.json in {run_dir}"])
    recorded = [Path(rec["path"]) for rec in manifest["sources"]]
    if source.resolve() not in recorded:
        errors.append(f"source not recorded in run: {source}")

    suffix = source.suffix.lstrip(".").lower()
    if suffix in ("xlsx", "xlsm"):
        errors.append(f"XLSX ingest not implemented in this plan: {suffix}")
    elif suffix != "csv":
        errors.append(f"unsupported tabular source: {suffix}")

    if errors:
        raise IngestError(errors)

    rows = _read_csv(source, mapping, errors)
    if not rows:
        errors.append("empty table: no data rows")
    if errors:
        raise IngestError(errors)

    rows.sort(key=lambda r: r.station.metres)
    table = TabularTable(mapping=mapping, rows=rows)

    from kcs_core.result import write_tabular

    write_tabular(run_dir, table)
    return table
