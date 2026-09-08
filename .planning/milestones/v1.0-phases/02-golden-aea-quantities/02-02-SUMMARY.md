---
phase: 02-golden-aea-quantities
plan: 02
subsystem: core
tags: [openpyxl, xlsx, csv, decimal, ingest, provenance]

# Dependency graph
requires:
  - phase: 01-immutable-kcs-run
    provides: "verify_sources hash guard, run.json manifest, Station canonical identity (parse_station)"
  - phase: 02-golden-aea-quantities
    plan: 01
    provides: "CSV ingest branch, IngestError, TabularMapping/SeriesMapping, write_tabular"
provides:
  - "Headless XLSX/XLSM ingest from cached formula values with formula-text provenance (D-03)"
  - "Multi-series alias mapping with original header/sheet/column address (D-09, D-10)"
  - "Duplicate coalesce on canonical_id when areas agree; conflicts fail the whole import (D-04)"
  - "Numeric zero valid, blank/non-numeric an error naming station and alias (D-11)"
  - "Cross-sheet/cross-file series rejection (D-12); hash-guard locked runs refuse ingest (ING-04)"
affects: [02-golden-aea-quantities, 04-lift-cutting, 05-dossier-fill]

# Actuals (#2632) — pairs with the plan's `estimate` (42000) to calibrate future estimates.
actuals:
  tokens: 3400
  tasks: 3
  commits: 6

# Tech tracking
tech-stack:
  added: ["openpyxl>=3.1.5,<4 (runtime dep, uv.lock)"]
  patterns:
    - "Dual-open XLSX: data_only=True for cached Decimal, data_only=False for formula text (D-03)"
    - "Column resolution as Excel column letter or header-text match on first non-blank row"
    - "Provenance as alias -> list of {ref, formula, cached} dicts, merged across coalesced rows"

key-files:
  created: []
  modified:
    - pyproject.toml
    - uv.lock
    - src/kcs_core/tabular.py
    - src/kcs_core/result.py
    - tests/test_tabular.py

key-decisions:
  - "SeriesMapping gains an optional sheet field; a series naming a different sheet than the mapping sheet is rejected (D-12)"
  - "Row provenance is alias -> list of dicts {ref, formula, cached}; coalesced duplicates merge the lists (D-04, D-03)"
  - "Blank/non-numeric area errors name both the station text and the alias so every affected station/series is reported (D-11)"

patterns-established:
  - "XLSX formula cells keep formula text + sheet!address + cached Decimal on provenance; a missing or non-numeric cache is an IngestError, never a coerced zero (D-03, D-11)"
  - "Coalescing runs even when read errors exist so conflict errors aggregate with them; a partial table is never emitted (D-04)"

requirements-completed: [ING-04]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "Headless XLSX ingest reads cached numeric values without Excel, keeps formula text + address + cached Decimal on successful formula cells, and fails closed on missing cache or missing sheet"
    requirement: ING-04
    verification:
      - kind: unit
        ref: "tests/test_tabular.py#test_xlsx_numeric_cells"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_xlsx_formula_provenance_kept"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_xlsx_missing_cached_formula_is_error"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_missing_sheet_is_error"
        status: pass
    human_judgment: false
  - id: D2
    description: "Blank rows ignored, valid rows sorted by canonical metres, agreeing duplicates coalesce with full provenance, conflicting duplicates fail the whole import"
    requirement: ING-04
    verification:
      - kind: unit
        ref: "tests/test_tabular.py#test_blank_rows_ignored_and_sorted"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_duplicate_agreeing_coalesced"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_conflicting_duplicate_fails_whole"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_unparseable_and_conflict_aggregated"
        status: pass
    human_judgment: false
  - id: D3
    description: "Multiple series aliases ingest side by side from one table with original headers; zero is valid, blanks fail closed, locked runs cannot ingest, and an offset/elev stub cannot be used as an area table"
    requirement: ING-04
    verification:
      - kind: unit
        ref: "tests/test_tabular.py#test_multi_series_aliases"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_same_table_station_axis"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_numeric_zero_valid"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_blank_area_not_zero"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_hash_guard_blocks_ingest"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_source_unchanged_after_xlsx_ingest"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_offset_elev_csv_is_not_an_area_table"
        status: pass
    human_judgment: false

# Metrics
duration: 18min
completed: 2026-08-29
status: complete
---

# Phase 02 Plan 02: Cached XLSX Ingest Summary

**Headless XLSX/XLSM ingest from cached formula values with formula-text provenance, multi-series aliases, duplicate coalesce, and fail-closed zero-vs-blank handling (ING-04, D-01..D-04, D-09..D-12)**

## Performance

- **Duration:** 18 min
- **Started:** 2026-08-29T05:10:00Z
- **Completed:** 2026-08-29T05:28:00Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments
- Added `openpyxl>=3.1.5,<4` as the only new runtime dependency (uv.lock), the approved project standard.
- XLSX/XLSM ingest dual-opens the workbook: `data_only=True` for cached Decimal numbers and `data_only=False` for formula text; a successful formula cell keeps formula + `sheet!address` + cached Decimal on provenance (D-03).
- Column resolution accepts an Excel column letter or a header-text match on the first non-blank row; missing sheet or missing column fails closed.
- Blank rows drop out, valid rows sort by canonical metres, agreeing duplicates coalesce with merged provenance, and conflicting duplicates fail the whole import with all detected errors (D-04).
- Multi-series aliases persist with original header, sheet, and column address; a series naming a different sheet is rejected (D-09, D-10, D-12).
- Numeric zero is a valid area; blank/non-numeric is an error naming the station and alias (D-11). Locked runs refuse ingest; source files stay byte-identical (ING-04).

## Task Commits

Each task was committed atomically (TDD: test → feat):

1. **Task 1: Add openpyxl and cached XLSX ingest** - `e0e97ca` (test), `4aba02f` (feat)
2. **Task 2: Ignore blanks, sort, coalesce agreeing duplicates, fail conflicts** - `3e4e582` (test), `a590f1c` (feat)
3. **Task 3: Multi-series aliases, zero versus blank, hash-guard** - `a47aba4` (test), `92a22ac` (feat)

**Plan metadata:** pending final docs commit

## Files Created/Modified
- `pyproject.toml` - Added `openpyxl>=3.1.5,<4` runtime dependency.
- `uv.lock` - Locked openpyxl 3.1.5 + et-xmlfile 2.0.0.
- `src/kcs_core/tabular.py` - Added `_read_xlsx` (dual-open cached/formula read), `_resolve_col` (letter/header resolution), `_coalesce` (duplicate grouping); SeriesMapping gains `sheet`; provenance becomes alias -> list of dicts.
- `src/kcs_core/result.py` - Serializes/reconstructs the series `sheet` field.
- `tests/test_tabular.py` - 17 new tests covering XLSX cached read, formula provenance, missing cache, missing sheet, blank/sort/coalesce/conflict, multi-series, zero-vs-blank, hash-guard, source immutability, offset/elev stub rejection.

## Decisions Made
- **SeriesMapping.sheet field (D-12):** added an optional per-series sheet; a series naming a different sheet than the mapping sheet is rejected. This is the minimal surface to express the cross-sheet/cross-file join prohibition.
- **Provenance shape (D-03, D-04):** row provenance is `alias -> list[dict]` with `{ref, formula, cached}`; coalesced duplicates merge the lists so every source row is retained.
- **Blank-area error wording (D-11):** errors name both the station text and the alias so every affected station/series is reported.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- The formula-provenance test initially indexed provenance as a dict (`prov["formula"]`) but the coalescing change made provenance a list; updated the test to `prov[0]["formula"]`. This was part of the planned Task 2/3 design, not a plan deviation.
- Coalescing initially ran only after the read-error check, so an unparseable station short-circuited before conflict detection. Restructured so coalescing runs even when read errors exist, aggregating conflict errors with read errors (D-04).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- XLSX ingest is now a first-class headless path alongside CSV, feeding the same normalized `TabularTable` consumed by `compute_aea` (plan 02-03).
- The offset/elev CSV stub is confirmed non-ingestible as an area table, matching the plan's prohibition.
- Ready for plan 02-03 (AEA over actual station differences) and 02-04 (golden profile parity).

## Self-Check: PASSED

All 5 modified files and all 6 task commits verified present on disk / in git log.

---
*Phase: 02-golden-aea-quantities*
*Completed: 2026-08-29*
