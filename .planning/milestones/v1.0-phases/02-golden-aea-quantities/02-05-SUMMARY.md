---
phase: 02-golden-aea-quantities
plan: 05
subsystem: ingest
tags: [csv, xlsx, decimal, fail-closed, coalesce]

# Dependency graph
requires:
  - phase: 02-02
    provides: tidy CSV/XLSX ingest with verify_sources, blank-row skip, canonical_id coalesce
provides:
  - Ragged CSV missing fields fail closed as IngestError with no tabular.json
  - XLSX empty station on a non-empty row fails closed; fully empty mapped rows still drop
  - Duplicate stations coalesce/conflict on Station.metres (Decimal equality), not canonical_id spelling
affects: [03-dwg-ingest, 06-audit-golden-mismatch]

# Actuals (#2632)
actuals:
  tokens: 1801
  tasks: 3
  commits: 6

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Out-of-range CSV field read via a _field() guard that returns '' so ragged rows reuse blank/unparseable IngestError paths"
    - "XLSX row skip predicate: skip only when station cell and every selected area cell are all empty"
    - "Coalesce grouping key is Station.metres (Decimal equality), not the canonical_id string"

key-files:
  created: []
  modified:
    - src/kcs_core/tabular.py
    - tests/test_tabular.py

key-decisions:
  - "A missing CSV mapped field is treated as blank and routed through the existing blank-area / unparseable-station IngestError paths, never a numeric zero and never a crash out of IngestError"
  - "An XLSX data row is skipped only when the station cell and every selected area cell are all empty; a missing station on a row carrying any area value is an aggregated IngestError"
  - "_coalesce groups on Station.metres (Decimal equality) so Km30+087 and Km30+087.00 collide; conflicts name the disagreeing area values and emit no partial row"

patterns-established:
  - "Fail-closed ingest: every invalid required value aggregates into one IngestError and write_tabular is never called"

requirements-completed: [ING-04, QTY-01]

coverage:
  - id: D1
    description: "Ragged CSV with a missing mapped field raises IngestError and writes no tabular.json"
    requirement: ING-04
    verification:
      - kind: unit
        ref: "tests/test_tabular.py#test_cr01_ragged_csv_missing_field_is_ingest_error"
        status: pass
    human_judgment: false
  - id: D2
    description: "XLSX empty station on a non-empty row fails closed; fully empty mapped rows still drop"
    requirement: ING-04
    verification:
      - kind: unit
        ref: "tests/test_tabular.py#test_cr02_xlsx_empty_station_nonempty_row_fails"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_xlsx_fully_empty_row_still_skipped"
        status: pass
    human_judgment: false
  - id: D3
    description: "Decimal-equal stations coalesce or conflict on Station.metres regardless of canonical_id spelling"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_tabular.py#test_cr03_conflicting_equal_metres_fails"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_cr03_agreeing_equal_metres_coalesce"
        status: pass
    human_judgment: false

# Metrics
duration: 2min
completed: 2026-08-29
status: complete
---

# Phase 02 Plan 05: Close D-04 fail-closed holes in ingest_tabular Summary

Ragged CSV, partial XLSX, and Decimal-equal conflicting stations now fail closed with IngestError and no tabular.json; agreeing equal-metre rows coalesce on Station.metres with merged provenance.

## Performance
- **Duration:** 2 min
- **Started:** 2026-08-29T10:24:38Z
- **Completed:** 2026-08-29T10:26:33Z
- **Tasks:** 3
- **Files modified:** 2

## Accomplishments
- **CR-01 (ragged CSV):** `_read_csv` now reads station and area fields through a `_field()` guard that returns `''` for an out-of-range index, so a short row reuses the existing blank-area and unparseable-station IngestError paths instead of crashing with `IndexError`. No numeric zero is invented for a missing area.
- **CR-02 (partial XLSX):** `_read_xlsx` skips a data row only when the station cell and every selected area cell are all empty. A missing station on a row carrying any selected area value appends an IngestError naming the worksheet row and keeps scanning so errors aggregate; `write_tabular` is never called.
- **CR-03 (metre identity):** `_coalesce` groups on `Station.metres` (Decimal equality) so `Km30+087` and `Km30+087.00` collide. Agreeing rows coalesce with provenance merged from every source row; conflicting areas append an error naming the disagreeing values and emit no partial row.
- Tidy golden path stays exact: displayed design 73484.24 and K98 0.00 remain green across the full phase suite (62 passed).

## Task Commits
Each task was committed atomically (TDD RED then GREEN):
1. **Task 1: Ragged CSV missing field becomes IngestError** - `ad56861` (test), `db1e0fb` (feat)
2. **Task 2: XLSX missing station on a non-empty row fails closed** - `03a86fe` (test), `efa8ad6` (feat)
3. **Task 3: Coalesce duplicates by Station.metres** - `e792db8` (test), `11136aa` (feat)
**Plan metadata:** `(docs: complete plan)` - committed after this summary

## Files Created/Modified
- `src/kcs_core/tabular.py` - Added `_field()` guard for ragged CSV rows; XLSX row-skip predicate requiring all mapped cells empty; `_coalesce` grouping key changed from `canonical_id` to `Station.metres`.
- `tests/test_tabular.py` - Added `test_cr01_ragged_csv_missing_field_is_ingest_error`, `test_cr02_xlsx_empty_station_nonempty_row_fails`, `test_xlsx_fully_empty_row_still_skipped`, `test_cr03_conflicting_equal_metres_fails`, `test_cr03_agreeing_equal_metres_coalesce`.

## Decisions Made
- A missing CSV mapped field is treated as blank and routed through the existing blank-area / unparseable-station IngestError paths, never a numeric zero and never a crash out of IngestError.
- An XLSX data row is skipped only when the station cell and every selected area cell are all empty; a missing station on a row carrying any area value is an aggregated IngestError.
- `_coalesce` groups on `Station.metres` (Decimal equality) so trailing-zero spellings of the same chainage collide; conflicts name the disagreeing area values and emit no partial row.

## Deviations from Plan
None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
The D-04 fail-closed must-haves (CR-01, CR-02, CR-03) now hold: ragged CSV, partial XLSX, and Decimal-equal conflicting stations fail the whole import with IngestError and no tabular.json; agreeing equal-metre rows coalesce with merged provenance. Tidy golden displayed totals stay 73484.24 and 0.00. Phase 02 fail-closed ingest is ready for the verifier to re-check; later phases (3 DWG, 6 audit golden-mismatch) no longer inherit an ingest D-04 hole.

---
*Phase: 02-golden-aea-quantities*
*Completed: 2026-08-29*
