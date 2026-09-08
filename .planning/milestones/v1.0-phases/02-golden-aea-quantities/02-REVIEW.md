---
phase: 02-golden-aea-quantities
reviewed: 2026-08-29T10:43:04Z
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
  critical: 1
  warning: 7
  info: 4
  total: 12
status: issues_found
---

# Phase 2: Code Review Report

**Reviewed:** 2026-08-29T10:43:04Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** issues_found

## Summary

02-05 closed the previous D-04 criticals. Ragged CSV missing fields now become `IngestError` via `_field()` (CR-01). XLSX skips only when the mapped station and every selected area cell are empty (CR-02). `_coalesce` groups on `Station.metres` so `Km30+087` / `Km30+087.00` collide (CR-03). Golden displayed totals `73484.24` and `0.00` still hold; AEA still uses actual metre differences and `GoldenProfile` v1.

The remaining fail-closed hole is the XLSX analogue of old CR-01: `_resolve_col` treats any 1–3 letter spec as an Excel column, then `_read_xlsx` indexes the row tuple with no bounds check. Mapping the real template header `STT` raises `IndexError` instead of matching the header or raising `IngestError`. Reproduced.

Off the tidy path, several previous warnings still stand: Excel UTF-8 BOM, decode crashes, `compare_to_fixture` truncating via `zip`, `compute_aea` trusting ingest sort/uniqueness, CLI tracebacks on missing JSON, and a numeric gate that accepts `bool` / `NaN` / `Inf`.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: XLSX 1–3 letter specs are column letters; out-of-range index crashes ingest

**File:** `src/kcs_core/tabular.py:141-151` (index: `:199`, `:201`)
**Issue:** `_resolve_col` tries `column_index_from_string(spec)` first. openpyxl accepts `A`–`ZZZ`, so `STT` → 13384, `KL` → 298, `NT` → 384, `Z` → 26. `_read_xlsx` then does `row[station_idx - 1]` with no length check. A 2-column tidy sheet whose header is `STT` (present in this repo's workbooks) raises `IndexError: tuple index out of range` and never becomes `IngestError`; `tabular.json` is not the failure mode, a traceback is. `--station-col Z` on the same sheet crashes the same way. D-04 requires aggregated ingest errors. This is the XLSX form of the ragged-CSV crash 02-05 just closed. Letter-first also makes a header named `STT` / `KL` / `NT` unreachable on a wide sheet.

Reproduced: header `STT`/`design` plus `--station-col STT` → `IndexError`. Column letter `Z` on a 2-column book → `IndexError`.

**Fix:** Use a column letter only when that index is inside the header row; otherwise match header text; never index past the row:

```python
def _resolve_col(ws, header_row, spec: str, errors: list[str], what: str) -> int | None:
    try:
        idx = column_index_from_string(spec)
    except ValueError:
        idx = None
    if idx is not None and 1 <= idx <= len(header_row):
        return idx
    for i, cell in enumerate(header_row, start=1):
        if cell.value is not None and str(cell.value).strip() == spec:
            return i
    errors.append(f"missing {what} column: {spec}")
    return None
```

`--station-col A` / `--area design=B` still resolve as letters on a 2-column sheet. `STT` falls through to the header named `STT`. `Z` becomes `missing station column: Z`.

## Warnings

### WR-01: UTF-8 BOM makes the station header unmatchable

**File:** `src/kcs_core/tabular.py:77`
**Issue:** `open(..., encoding="utf-8")` leaves U+FEFF on the first header. Excel "CSV UTF-8" writes a BOM. Reproduced: `missing station column: station` plus `empty table: no data rows`. Fail-closed, but the common Windows export cannot be ingested.

**Fix:** `open(source, encoding="utf-8-sig", newline="")`.

### WR-02: Non-UTF-8 CSV raises `UnicodeDecodeError`, not `IngestError`

**File:** `src/kcs_core/tabular.py:77`
**Issue:** A single invalid byte (`0xff`) raised `UnicodeDecodeError` out of `ingest_tabular`. CLI `_cmd_ingest` only catches `IngestError`, so the operator gets a traceback instead of aggregated stderr and exit 1. Vietnamese Excel CSV is often ANSI/cp1258.

**Fix:** Catch `UnicodeDecodeError` and `OSError` in `_read_csv` / `ingest_tabular` and append to `errors`.

### WR-03: `compare_to_fixture` silently ignores interval-count mismatch (D-16)

**File:** `src/kcs_core/golden.py:67-70`
**Issue:** `zip(intervals, displayed)` stops at the shorter list. Reproduced: 2 computed zero-volume intervals vs `displayed_intervals: ["0.00"]` and `displayed_total: "0.00"` → no `GoldenMismatch`. The committed K98 fixture has no `displayed_intervals` key, so the helper raises `KeyError` rather than a named mismatch. Happy-path tests do not call this helper on K98, so the hole is in the D-16 API.

**Fix:** Require `series` and `displayed_intervals`; if `len(intervals) != len(displayed)`, raise `GoldenMismatch` at `location="interval count"` before zipping.

### WR-04: `compute_aea` treats row order as metre order and does not re-coalesce

**File:** `src/kcs_core/calc.py:99-100` and `:157-160`
**Issue:** Domain min/max are `rows[0]` / `rows[-1]`. Interior stations are appended in table order. `ingest_tabular` sorts and coalesces; `load_tabular` does neither. Reproduced:

- First=min, last=max, middle unsorted, areas 10/100/20/40 → intervals include `20→10` length `-10`, total `1100` vs sorted `1450`.
- Duplicate metres in `tabular.json` (areas 999 then 1 at 30087): `add_bound` keeps the first, volume `6506.5` instead of `19.5`.

Negative lengths and dropped duplicate areas are wrong quantities, not a domain error.

**Fix:** Sort by `station.metres` (or reject unsorted input) before the domain check. Refuse or coalesce Decimal-equal metres the way `_coalesce` does. Use the sorted unique rows for `add_bound` and the interior loop.

### WR-05: `kcs volume` / `ingest_tabular` crash on missing run artifacts

**File:** `src/kcs_cli/main.py:95-104` (call: `src/kcs_core/result.py:100`); `src/kcs_core/tabular.py:288-294`
**Issue:** `_cmd_volume` only catches `IngestError` and `VolumeError`. `load_tabular` does a bare `Path.read_text`. Reproduced: missing `tabular.json` → `FileNotFoundError` traceback, no exit 1. Same class: `ingest_tabular` calls `verify_sources(run_dir)` before the `FileNotFoundError` → `IngestError("no run.json")` handler, so a missing run also tracebacks. Corrupt JSON / missing keys (`JSONDecodeError`, `KeyError`) take the same path.

**Fix:** Wrap `load_tabular` failures in `VolumeError` (e.g. `no tabular.json; run ingest first`). Catch `FileNotFoundError` from `verify_sources` in `ingest_tabular` and raise `IngestError`. Catch those types in the CLI as a backstop.

### WR-06: Area parse accepts bool / NaN / Inf, then crashes or writes NaN volumes

**File:** `src/kcs_core/tabular.py:228-234` and `:129-131`; `src/kcs_core/golden.py:23-24`
**Issue:** D-11 says blank/missing/non-numeric is not a valid area. Reproduced:

- XLSX checkbox `True`: `isinstance(True, (int, float))` is true, then `Decimal(str(True))` raises `InvalidOperation` out of `IngestError`.
- CSV `NaN`: `Decimal("NaN")` succeeds, `tabular.json` is written, `compute_aea` totals are `NaN` (displayed `NaN`).
- CSV `Inf`: ingest writes `Infinity`; `GoldenProfile.round_report` `quantize` raises `InvalidOperation`.

**Fix:** Reject `bool` before the `int`/`float` check. After `Decimal(...)`, require `value.is_finite()`. Wrap XLSX `Decimal(str(value))` in `InvalidOperation` and append an ingest error.

### WR-07: `load_tabular` feeds JSON numbers through `Decimal(float)`

**File:** `src/kcs_core/result.py:113-120`
**Issue:** Writer emits Decimal strings, but the loader does `Decimal(v)` on metres and areas. Reproduced: JSON number `1.1` loaded as `Decimal('1.100000000000000088817841970012523233890533447265625')`. That violates the project rule that quantities never pass through binary float, and `kcs volume` trusts this snapshot.

**Fix:** Require `str` (and reject `bool`/`float`/`int`) before `Decimal(...)`; otherwise raise `VolumeError` / `IngestError`.

## Info

### IN-01: Ambiguous / NamedPeg bounds are reported as "unparseable"

**File:** `src/kcs_core/calc.py:75-76` (same pattern: `src/kcs_core/tabular.py:116-117`)
**Issue:** `30.087` is `Ambiguous`, not `Unparseable`. Reproduced volume error: `unparseable start: 30.087`. Fail-closed is correct; callers cannot tell a grammar miss from an unresolved peg. The volume command still has no `--resolve-station`.

**Fix:** Branch on `Ambiguous` / `NamedPeg` / `Unparseable` the way `_cmd_parse_station` already does.

### IN-02: CSV error row numbers and header addresses ignore leading blank rows

**File:** `src/kcs_core/tabular.py:111` and `:109`
**Issue:** Header discovery skips blank lines, then data rows are numbered `enumerate(..., start=2)` and series `address` is always row `1`. Reproduced: two leading blank lines + `BAD,1` reports `row 2`; a valid file with the same padding stores header address `B1` and provenance `B2` for a header that is not on row 1. XLSX uses `cell.row` and is correct.

**Fix:** Track the real 1-based line number while scanning for the header; pass that into `_cell_ref`.

### IN-03: `compute_aea(..., series=[])` computes every alias

**File:** `src/kcs_core/calc.py:90`
**Issue:** `aliases = series if series else list(known)` treats `[]` as falsy, same as `None`. Reproduced: two-series table with `series=[]` computed both `design` and `asbuilt`. The CLI cannot pass an empty `--series` today; a core caller can.

**Fix:** `aliases = list(known) if series is None else series`.

### IN-04: K95 fixture `interval_volumes` spelling does not match Decimal `str()`

**File:** `tests/golden/k95_km30620_km30800.json:21`
**Issue:** `"12907.6"` is informational; tests assert `displayed_intervals` (`"12907.60"`) and one full-precision interval. `str` of the computed interval is `"12907.60"`. Harmless until something compares that list.

**Fix:** Store `"12907.60"` or drop the unused field.

---

_Reviewed: 2026-08-29T10:43:04Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
