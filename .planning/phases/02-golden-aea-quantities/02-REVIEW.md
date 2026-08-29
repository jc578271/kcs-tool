---
phase: 02-golden-aea-quantities
reviewed: 2026-08-29T05:08:41Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/calc.py
  - src/kcs_core/golden.py
  - src/kcs_core/result.py
  - src/kcs_core/tabular.py
  - tests/fixtures/k95_design.csv
  - tests/golden/k95_km30620_km30800.json
  - tests/golden/k98_km30087_km30220.json
  - tests/test_calc.py
  - tests/test_golden.py
  - tests/test_tabular.py
findings:
  critical: 3
  warning: 6
  info: 4
  total: 13
status: issues_found
---

# Phase 2: Code Review Report

**Reviewed:** 2026-08-29T05:08:41Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** issues_found

## Summary

Golden-path AEA is exact on the committed K95/K98 fixtures: extra pegs split real lengths, first-station volume is not an interval, `GoldenProfile` v1 quantizes only the report cell, and `volume.json` keeps Decimals as strings. Tests never leave that path.

Off that path the fail-closed contract does not hold. Ragged CSV raises `IndexError` instead of `IngestError`. XLSX treats a missing station cell as a blank row even when areas are filled, so a real station disappears from AEA. `_coalesce` groups on `canonical_id` (`str(metres)`), so `Km30+087` and `Km30+087.00` are not duplicates: conflicting areas ingest, and `compute_aea` keeps the first Decimal-equal bound. Reproduced total `2600` from areas 100 and 300, dropping 200.

`uv.lock` was in the workflow file list but excluded as a lockfile (no review).

## Critical Issues

### CR-01: Ragged CSV rows crash ingest instead of aggregating a blank-area error (D-04)

**File:** `src/kcs_core/tabular.py:108-118`
**Issue:** `_read_csv` indexes `row[station_idx]` / `row[area_idx[alias]]` with no length check. `csv.reader` does not pad short rows. Excel/CSV exports commonly omit trailing empty fields, so a row `Km30+620` with header `station,design` raises `IndexError: list index out of range` and never becomes `IngestError`. D-04 requires aggregated errors and no partial/crash path. Reproduced against `ingest_tabular`.

**Fix:** Treat a missing field as blank, then reuse the existing blank/unparseable errors:

```python
def _cell(row: list[str], idx: int) -> str:
    return row[idx].strip() if idx < len(row) else ""

station_text = _cell(row, station_idx)
# ...
cell = _cell(row, area_idx[sm.alias])
```

### CR-02: XLSX skips non-blank rows when the station cell is empty (data loss → wrong AEA)

**File:** `src/kcs_core/tabular.py:193-195`
**Issue:** D-04 says ignore **blank** rows. CSV does that with `any(cell.strip() for cell in row)` and then errors on an empty station. XLSX only checks `station_cell.value is None` and `continue`s. A row with a filled area and an empty station is dropped with no error. Reproduced: workbook row `(empty), 734.55` then `Km30+640, 682.5` ingested as one row; 734.55 never entered the table. AEA then spans the wrong pair of ends.

**Fix:** Skip only fully empty rows; a missing station on a non-empty row is an ingest error:

```python
if all(c.value is None for c in row):
    continue
if station_cell.value is None or str(station_cell.value).strip() == "":
    errors.append(f"row {station_cell.row}: blank station")
    continue
```

### CR-03: Coalesce keys on `canonical_id` string, so equal metres with different `str(Decimal)` skip D-04 conflict detection

**File:** `src/kcs_core/tabular.py:227-232` (effect: `src/kcs_core/calc.py:121-125`)
**Issue:** `_coalesce` groups on `r.station.canonical_id` (`str(metres)`). `Decimal("30087") == Decimal("30087.00")` is true, but the ids `"30087"` and `"30087.00"` are not. Phase 1 already noted this on `station.py`; this phase is the first consumer that turns it into quantities.

Reproduced CSV:

```
Km30+087,100
Km30+087.00,200
Km30+100,300
```

Ingest succeeds with three rows (conflict not reported). `compute_aea("Km30+087", "Km30+100")` hits the first Decimal-equal bound in `add_bound` (area 100), the `.00` row is not strictly inside the open interval, and the volume is `13 * (100+300)/2 = 2600`. Area 200 is dropped. D-04 required this import to fail.

**Fix:** Group by numeric metres (Decimal equality/hash already collapse trailing zeros). Still fix `Station.canonical_id` so audit JSON does not split the same chainage:

```python
for r in rows:
    groups.setdefault(r.station.metres, []).append(r)
```

## Warnings

### WR-01: UTF-8 BOM makes the station header unmatchable

**File:** `src/kcs_core/tabular.py:71`
**Issue:** `open(..., encoding="utf-8")` leaves a leading U+FEFF on the first header. Excel's "CSV UTF-8" writes a BOM. Reproduced: `missing station column: station` plus a spurious `empty table: no data rows`.

**Fix:** `open(source, encoding="utf-8-sig", newline="")`.

### WR-02: Non-UTF-8 CSV raises `UnicodeDecodeError`, not `IngestError`

**File:** `src/kcs_core/tabular.py:71`
**Issue:** Vietnamese Excel on Windows often saves CSV as ANSI/cp1258. `open(..., encoding="utf-8")` raises `UnicodeDecodeError` out of `ingest_tabular` / the CLI. Fail-closed is correct; the CLI contract is still aggregated `IngestError` on stderr with exit 1.

**Fix:** Catch `UnicodeDecodeError` (and `OSError`) in `_read_csv` / `ingest_tabular` and append a row to `errors`.

### WR-03: `compare_to_fixture` silently ignores interval-count mismatch (D-16)

**File:** `src/kcs_core/golden.py:67-70`
**Issue:** `zip(intervals, displayed)` stops at the shorter list. Extra computed intervals are never compared; extra fixture intervals are never seen. Reproduced: two zero-volume intervals vs `displayed_intervals: ["0.00"]` and `displayed_total: "0.00"` → no `GoldenMismatch`. K98's committed fixture also has no `displayed_intervals` key, so calling the helper on that pack is a `KeyError` rather than a named mismatch. Current happy-path tests do not use this helper, so the hole is in the D-16 API future AUD-02 is supposed to call.

**Fix:** Compare lengths first, then zip:

```python
if series not in result.intervals:
    raise GoldenMismatch(..., location="series", expected_display=series, actual_display="missing", ...)
if "displayed_intervals" not in fixture:
    raise GoldenMismatch(..., location="fixture", expected_display="displayed_intervals", ...)
if len(intervals) != len(displayed):
    raise GoldenMismatch(
        source=source,
        location="interval count",
        expected_display=str(len(displayed)),
        actual_display=str(len(intervals)),
        operands={},
        formula=result.formula,
        profile_version=result.profile_version,
        policy="2 decimal places, ROUND_HALF_UP",
    )
```

### WR-04: `compute_aea` treats first/last row as domain min/max and preserves table order

**File:** `src/kcs_core/calc.py:99-114` and `157-160`
**Issue:** Domain and partition assume `table.rows` is sorted by metres. `ingest_tabular` sorts; `load_tabular` does not re-sort. Unsorted rows reverse the domain (`30640..30620`) and reject a valid `[Km30+620, Km30+640]` range. Reproduced with a two-row reversed table.

**Fix:** Sort (or reject) before the domain check:

```python
rows = sorted(table.rows, key=lambda r: r.station.metres)
first_m = rows[0].station.metres
last_m = rows[-1].station.metres
```

Use `rows` for `add_bound` and the inner partition loop.

### WR-05: `kcs volume` crashes on a missing `tabular.json`

**File:** `src/kcs_cli/main.py:95-104` (call: `src/kcs_core/result.py:100`)
**Issue:** `_cmd_volume` only catches `IngestError` and `VolumeError`. `load_tabular` does a bare `Path.read_text`. Reproduced: `FileNotFoundError` traceback, exit not 1. Same path for invalid JSON / missing keys (`JSONDecodeError`, `KeyError`).

**Fix:** Catch `OSError`, `json.JSONDecodeError`, and `KeyError` in the CLI (or wrap them in `VolumeError` inside `load_tabular`) and print a single "no tabular.json; run ingest first" line.

### WR-06: Excel boolean area cells crash with `InvalidOperation`

**File:** `src/kcs_core/tabular.py:210-216`
**Issue:** `isinstance(True, (int, float))` is true, so a checkbox/boolean cell passes the numeric gate, then `Decimal(str(True))` raises `decimal.InvalidOperation` (`ConversionSyntax`). Reproduced; not converted to `IngestError`.

**Fix:** Reject `bool` before the `int`/`float` check, and wrap `Decimal(str(value))` in `InvalidOperation`:

```python
if isinstance(value, bool) or not isinstance(value, (int, float)):
    errors.append(...)
    ok = False
    continue
try:
    areas[sm.alias] = Decimal(str(value))
except Exception:
    errors.append(...)
    ok = False
    continue
```

## Info

### IN-01: Ambiguous / NamedPeg bounds are reported as "unparseable"

**File:** `src/kcs_core/calc.py:75-76`
**Issue:** `30.087` is `Ambiguous`, not `Unparseable`. The volume command has no `--resolve-station`. Fail-closed is correct; the message is not. Callers cannot tell a grammar miss from an unresolved peg.

**Fix:** Branch on `Ambiguous` / `NamedPeg` / `Unparseable` the way `_cmd_parse_station` already does.

### IN-02: CSV error row numbers and header addresses ignore leading blank rows

**File:** `src/kcs_core/tabular.py:105` and `103`
**Issue:** Header discovery skips blank lines, then data rows are numbered `enumerate(..., start=2)` and series `address` is always row `1`. A file with three blank lines before the header reports the wrong row and writes `B1` for a header that is not on row 1. XLSX uses `cell.row` and is correct.

**Fix:** Track the real 1-based line number while scanning for the header; pass that into `_cell_ref`.

### IN-03: `compute_aea(..., series=[])` computes every alias

**File:** `src/kcs_core/calc.py:90`
**Issue:** `aliases = series if series else list(known)` treats `[]` as falsy, same as `None`. The CLI cannot pass an empty `--series` today; a core caller can.

**Fix:** `aliases = list(known) if series is None else series`.

### IN-04: K95 fixture `interval_volumes` spelling does not match Decimal `str()`

**File:** `tests/golden/k95_km30620_km30800.json:21`
**Issue:** `"12907.6"` is informational; tests assert `displayed_intervals` (`"12907.60"`) and one full-precision interval. `str(Decimal("12907.60"))` is `"12907.60"`. Harmless until something compares that list.

**Fix:** Store `"12907.60"` or stop carrying an unused field.

---

_Reviewed: 2026-08-29T05:08:41Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
