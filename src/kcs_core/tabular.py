"""Tidy tabular ingest (CSV + XLSX) with user-mapped station/area columns,
normalized onto the Phase 1 canonical station identity (D-01..D-04, D-09..D-12).

The source is read-only and hash-guarded by verify_sources before any open
(Phase 1 contract). Every validation problem is aggregated and raised once;
a partial table is never produced (D-04). XLSX formula cells are read from
their cached numeric result (data_only=True) with the formula text preserved
from a second data_only=False open (D-03); the workbook is never saved.
"""

import csv
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import openpyxl
from openpyxl.utils import column_index_from_string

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
    sheet: str | None = None  # must equal the mapping sheet; cross-sheet rejected (D-12)


@dataclass(frozen=True)
class TabularMapping:
    sheet: str | None
    station_col: str
    areas: list[SeriesMapping]


@dataclass
class TableRow:
    station: Station
    areas: dict[str, Decimal]  # alias -> area
    provenance: dict[str, list[dict]]  # alias -> [{ref[, formula, cached]}] (D-03, D-10)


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


def _field(row: list[str], idx: int) -> str:
    """Return the stripped field at idx, or '' when the row is too short so a
    ragged CSV row reuses the blank/unparseable IngestError paths (D-04, CR-01)."""
    return row[idx].strip() if idx < len(row) else ""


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
            if sm.sheet is not None and sm.sheet != mapping.sheet:
                errors.append(f"cross-sheet series not allowed: {sm.alias}")
                continue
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
            station_text = _field(row, station_idx)
            res = parse_station(station_text)
            if not isinstance(res, Station):
                errors.append(f"row {row_num}: unparseable station {station_text!r}")
                continue

            areas: dict[str, Decimal] = {}
            provenance: dict[str, list[dict]] = {}
            ok = True
            for sm in mapping.areas:
                cell = _field(row, area_idx[sm.alias])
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
                provenance[sm.alias] = [{"ref": _cell_ref(area_idx[sm.alias], row_num)}]
            if ok:
                rows.append(TableRow(station=res, areas=areas, provenance=provenance))
    return rows


def _resolve_col(ws, header_row, spec: str, errors: list[str], what: str) -> int | None:
    """Resolve a column spec as an Excel column letter or a header text match."""
    try:
        return column_index_from_string(spec)
    except ValueError:
        pass
    for i, cell in enumerate(header_row, start=1):
        if cell.value is not None and str(cell.value).strip() == spec:
            return i
    errors.append(f"missing {what} column: {spec}")
    return None


def _read_xlsx(source: Path, mapping: TabularMapping, errors: list[str]) -> list[TableRow]:
    """Dual-open the workbook: data_only=True for cached numbers, data_only=False
    for formula text (D-03). Never save. Formula cells keep formula + address +
    cached Decimal on provenance; a missing or non-numeric cache is an error."""
    if mapping.sheet is None:
        errors.append("workbook source requires mapping.sheet")
        return []
    wb_cached = openpyxl.load_workbook(source, data_only=True, keep_vba=True)
    wb_formula = openpyxl.load_workbook(source, data_only=False, keep_vba=True)
    if mapping.sheet not in wb_cached.sheetnames:
        errors.append(f"missing sheet: {mapping.sheet}")
        return []
    ws_cached = wb_cached[mapping.sheet]
    ws_formula = wb_formula[mapping.sheet]

    header_row = None
    header_row_num = None
    for row in ws_cached.iter_rows():
        if any(c.value is not None for c in row):
            header_row = row
            header_row_num = row[0].row
            break
    if header_row is None:
        errors.append("empty table: no header row")
        return []

    station_idx = _resolve_col(ws_cached, header_row, mapping.station_col, errors, "station")
    area_idx: dict[str, int] = {}
    for sm in mapping.areas:
        if sm.sheet is not None and sm.sheet != mapping.sheet:
            errors.append(f"cross-sheet series not allowed: {sm.alias}")
            continue
        idx = _resolve_col(ws_cached, header_row, sm.column, errors, "area")
        if idx is not None:
            area_idx[sm.alias] = idx
    if errors:
        return []

    for sm in mapping.areas:
        idx = area_idx[sm.alias]
        sm.header = str(header_row[idx - 1].value).strip()
        sm.address = _cell_ref(idx - 1, header_row_num)

    rows: list[TableRow] = []
    for row in ws_cached.iter_rows(min_row=header_row_num + 1):
        station_cell = row[station_idx - 1]
        station_empty = station_cell.value is None or str(station_cell.value).strip() == ""
        area_cells = {sm.alias: row[area_idx[sm.alias] - 1] for sm in mapping.areas}
        areas_empty = all(
            c.value is None or str(c.value).strip() == "" for c in area_cells.values()
        )
        if station_empty and areas_empty:
            continue  # fully empty mapped row (D-04)
        if station_empty:
            # a missing station on a row that carries any selected area value is
            # an ingest error, never a silent drop (D-04, CR-02, T-02-07)
            errors.append(
                f"row {station_cell.row}: station is missing but area cells are filled"
            )
            continue
        station_text = str(station_cell.value).strip()
        res = parse_station(station_text)
        if not isinstance(res, Station):
            errors.append(f"row {station_cell.row}: unparseable station {station_text!r}")
            continue

        areas: dict[str, Decimal] = {}
        provenance: dict[str, list[dict]] = {}
        ok = True
        for sm in mapping.areas:
            idx = area_idx[sm.alias]
            cell = row[idx - 1]
            ref = f"{mapping.sheet}!{_cell_ref(idx - 1, cell.row)}"
            value = cell.value
            if value is None or not isinstance(value, (int, float)):
                errors.append(
                    f"row {cell.row} {sm.alias}: non-numeric area at {ref} (station {station_text!r})"
                )
                ok = False
                continue
            areas[sm.alias] = Decimal(str(value))
            prov: dict = {"ref": ref, "cached": str(value)}
            fcell = ws_formula.cell(row=cell.row, column=idx)
            if fcell.data_type == "f":
                prov["formula"] = fcell.value
            provenance[sm.alias] = [prov]
        if ok:
            rows.append(TableRow(station=res, areas=areas, provenance=provenance))
    return rows


def _coalesce(rows: list[TableRow], errors: list[str]) -> list[TableRow]:
    """Group by Station.metres (Decimal equality) so trailing-zero spellings of
    the same chainage collide; agreeing duplicates coalesce with merged
    provenance, conflicts append an error and emit no partial row (D-04, CR-03)."""
    groups: dict[Decimal, list[TableRow]] = {}
    for r in rows:
        groups.setdefault(r.station.metres, []).append(r)
    out: list[TableRow] = []
    for metres, group in groups.items():
        if len(group) == 1:
            out.append(group[0])
            continue
        first = group[0]
        conflict = False
        for alias in first.areas:
            vals = {r.areas[alias] for r in group}
            if len(vals) > 1:
                errors.append(
                    f"conflicting duplicate station {metres}: {alias} values "
                    + ", ".join(sorted(str(v) for v in vals))
                )
                conflict = True
        if conflict:
            continue
        out.append(
            TableRow(
                station=first.station,
                areas=first.areas,
                provenance={
                    alias: [p for r in group for p in r.provenance[alias]]
                    for alias in first.areas
                },
            )
        )
    return out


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
        rows = _read_xlsx(source, mapping, errors)
    elif suffix == "csv":
        rows = _read_csv(source, mapping, errors)
    else:
        errors.append(f"unsupported tabular source: {suffix}")
        rows = []

    if not rows:
        errors.append("empty table: no data rows")

    # Coalesce even when read errors exist so conflict errors aggregate with
    # them (D-04); a partial table is never emitted.
    rows.sort(key=lambda r: r.station.metres)
    rows = _coalesce(rows, errors)
    if errors:
        raise IngestError(errors)

    table = TabularTable(mapping=mapping, rows=rows)

    from kcs_core.result import write_tabular

    write_tabular(run_dir, table)
    return table
