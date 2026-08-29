---
phase: 02-golden-aea-quantities
plan: 01
subsystem: quantity-kernel
tags: [aea, decimal, csv-ingest, golden-profile, rounding, cli]

# Dependency graph
requires:
  - phase: 01-immutable-kcs-run
    provides: start_run, verify_sources, parse_station, Station, run.json manifest
provides:
  - ingest_tabular (CSV) with verify_sources guard and parse_station reuse
  - compute_aea over actual station differences with full-precision Decimal
  - GoldenProfile v1 (2 dp, ROUND_HALF_UP) report-cell quantization
  - write_tabular / write_volume / load_tabular JSON writers (Decimal as strings)
  - kcs ingest and kcs volume thin CLI subcommands
  - tests/fixtures/k95_design.csv tidy K95 design area table
affects: [02-02 XLSX ingest, 02-03 interpolation, 02-04 golden fixtures, Phase 6 audit]

# Actuals (#2632) — pairs with the plan's `estimate` (52000) to calibrate future estimates.
actuals:
  tokens: 7365   # chars/4 over the files actually changed (29460 chars)
  tasks: 2
  commits: 4

# Tech tracking
tech-stack:
  added: []  # no runtime dependency added; stdlib csv only
  patterns:
    - "Validate-everything, aggregate errors, fail-closed, never partial (D-04)"
    - "Decimal, never float; quantize only at report cell via GoldenProfile (D-14)"
    - "Source immutability + verify_sources hash guard before any read (Phase 1 contract)"
    - "UTF-8 / Vietnamese preservation with ensure_ascii=False (ING-06)"

key-files:
  created:
    - src/kcs_core/tabular.py
    - src/kcs_core/calc.py
    - src/kcs_core/golden.py
    - src/kcs_core/result.py
    - tests/test_tabular.py
    - tests/test_calc.py
    - tests/test_golden.py
    - tests/fixtures/k95_design.csv
  modified:
    - src/kcs_cli/main.py

key-decisions:
  - "GoldenProfile v1 locks 2 dp + ROUND_HALF_UP (Excel ROUND half-away-from-zero) as the only report-cell quantization; intervals and sums stay full precision (D-14, D-15)"
  - "Interval length is always the canonical-metre difference; extra peg 30763.93 is a first-class station splitting 3.93/16.07, never a 20 m grid (QTY-01, D-08)"
  - "First station in range contributes volume 0 as a station row, not an IntervalResult (QTY-02)"
  - "volume.json records mapping (alias + original header), profile_version v1, formula V = L * (A1 + A2) / 2, full-precision totals and displayed totals as strings (D-02, D-10, D-15)"
  - "Empty table, missing mapped columns, unparseable stations, and start >= end fail closed with aggregated errors and write no result JSON (D-04, D-08)"

patterns-established:
  - "AEA over actual station differences: L = metres[i] - metres[i-1], V = L*(A1+A2)/2, first row volume 0"
  - "Versioned golden profile: round_report(Decimal) is the ONLY quantization call"
  - "Aggregated-error exception shape (IngestError/VolumeError) mirroring StartRunError"

requirements-completed: [ING-04, QTY-01, QTY-02, QTY-03]

coverage:
  - id: D1
    description: "Tidy CSV ingest of K95 design areas with user-mapped station/area columns, verify_sources guard, parse_station reuse, and unchanged source bytes"
    requirement: ING-04
    verification:
      - kind: unit
        ref: "tests/test_tabular.py#test_ingest_csv_k95_design"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_ingest_calls_verify_sources_active"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_source_bytes_unchanged_after_ingest"
        status: pass
    human_judgment: false
  - id: D2
    description: "AEA volumes over actual station differences including extra peg 30763.93 splitting 3.93/16.07, first-station volume 0, full-precision sum 73484.23815"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_calc.py#test_extra_peg_splits"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_first_station_volume_zero"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_full_precision_sum"
        status: pass
    human_judgment: false
  - id: D3
    description: "Average-end-area V = L * (A1 + A2) / 2 matching golden interval 30620-30640 = 14170.5"
    requirement: QTY-02
    verification:
      - kind: unit
        ref: "tests/test_calc.py#test_aea_g27"
        status: pass
    human_judgment: false
  - id: D4
    description: "Displayed design total 73484.24 after GoldenProfile v1 quantization, recorded in volume.json as a string with profile_version v1"
    requirement: QTY-03
    verification:
      - kind: unit
        ref: "tests/test_golden.py#test_round_report_73484_23815"
        status: pass
      - kind: unit
        ref: "tests/test_golden.py#test_cli_ingest_volume"
        status: pass
    human_judgment: false
  - id: D5
    description: "Fail-closed empty table, missing columns, unparseable stations, and reversed/equal bounds with aggregated errors and no result JSON"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_tabular.py#test_empty_table_fails"
        status: pass
      - kind: unit
        ref: "tests/test_tabular.py#test_aggregated_errors"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_reversed_bounds_not_swapped"
        status: pass
    human_judgment: false

# Metrics
duration: 12min
completed: 2026-08-29
status: complete
---

# Phase 02 Plan 01: CSV Ingest to AEA Displayed Total 73484.24 Summary

**Tidy CSV ingest through verify_sources and parse_station, AEA over actual station differences including extra peg 30763.93, GoldenProfile v1 report-cell quantization, and thin kcs ingest/volume CLI, matching the displayed K95 design total 73484.24**

## Performance

- **Duration:** 12 min
- **Started:** 2026-08-29T04:38:25Z
- **Completed:** 2026-08-29T04:50:00Z
- **Tasks:** 2
- **Files modified:** 9

## Accomplishments
- `ingest_tabular` reads a tidy CSV with user-mapped station/area columns, calls `verify_sources` before any open, reuses `parse_station` for the canonical station identity, and leaves source bytes unchanged (ING-04, D-01, D-02, D-10, D-11).
- `compute_aea` computes `V = L * (A1 + A2) / 2` over actual canonical-metre differences; the extra peg 30763.93 is a first-class station splitting lengths 3.93 and 16.07, and the first station contributes volume 0 as a station row (QTY-01, QTY-02, D-08, D-14).
- `GoldenProfile` v1 (2 dp, ROUND_HALF_UP) is the only report-cell quantization; the full-precision interval sum 73484.23815 displays as 73484.24 (QTY-03, D-13, D-15, D-16).
- `kcs ingest` and `kcs volume` thin CLI subcommands write `tabular.json` and `volume.json` under the run directory with every Decimal as a JSON string and `ensure_ascii=False`.
- Fail-closed validation: empty tables, missing mapped columns, unparseable stations, and reversed/equal bounds raise aggregated errors and write no result JSON (D-04, D-08).

## Task Commits

Each task was committed atomically:

1. **Task 1: End-to-end CSV ingest to AEA displayed total 73484.24** (tracer, TDD)
   - `7ce0101` (test: failing tests + k95_design.csv fixture)
   - `edc325c` (feat: tabular/calc/golden/result modules + CLI)
2. **Task 2: Fail-closed empty table, missing columns, and reversed range** (auto, TDD)
   - `b33ce12` (feat: empty-table check + fail-closed tests)

**Plan metadata:** (final docs commit)

## Files Created/Modified
- `src/kcs_core/tabular.py` - IngestError, TabularMapping/SeriesMapping, TableRow/TabularTable, ingest_tabular (CSV, verify_sources guard, parse_station reuse, aggregated errors)
- `src/kcs_core/calc.py` - VolumeError, IntervalResult/VolumeResult, compute_aea (AEA over actual station differences, full-precision Decimal, first-station volume 0)
- `src/kcs_core/golden.py` - GoldenProfile v1 (2 dp, ROUND_HALF_UP) as the only report-cell quantization
- `src/kcs_core/result.py` - write_tabular/write_volume/load_tabular, Decimal-as-string JSON, ensure_ascii=False
- `src/kcs_cli/main.py` - added thin `ingest` and `volume` subcommands following build_parser/args.func
- `tests/test_tabular.py` - CSV ingest, verify_sources, source immutability, parse_station reuse, fail-closed cases
- `tests/test_calc.py` - AEA method, extra peg splits, first-station zero, full-precision sum, reversed/equal bounds
- `tests/test_golden.py` - profile v1 quantization, ROUND_HALF_UP tie, CLI ingest+volume end-to-end
- `tests/fixtures/k95_design.csv` - tidy 11-row K95 design area table (extra peg 30763.93, Km30+800 area 0)

## Decisions Made
- GoldenProfile v1 locks 2 dp + ROUND_HALF_UP (Excel ROUND half-away-from-zero) as the only report-cell quantization; intervals and sums stay full precision (D-14, D-15).
- Interval length is always the canonical-metre difference; extra peg 30763.93 is a first-class station splitting 3.93/16.07, never a 20 m grid (QTY-01, D-08).
- First station in range contributes volume 0 as a station row, not an IntervalResult (QTY-02).
- volume.json records mapping (alias + original header), profile_version v1, formula V = L * (A1 + A2) / 2, full-precision totals and displayed totals as strings (D-02, D-10, D-15).
- Empty table, missing mapped columns, unparseable stations, and start >= end fail closed with aggregated errors and write no result JSON (D-04, D-08).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- None. The only RED failure during TDD was the expected `ModuleNotFoundError` (task 1) and the expected empty-table failure (task 2), both resolved by the GREEN implementation.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- The `ingest_tabular` signature is ready for XLSX ingest (plan 02-02 fills the same signature; xlsx/xlsm currently raises IngestError listing the suffix).
- `VolumeResult.interpolated` is an empty list, fillable by plan 02-03 (off-coc interpolation) without a schema change.
- `GoldenProfile` v1 and the displayed-total comparison contract are ready for plan 02-04 golden fixture packs.
- No runtime dependency was added; pyproject.toml `dependencies` remains empty.

## Self-Check: PASSED

- All 9 created/modified files exist on disk.
- All 3 task commits present in git history: `7ce0101`, `edc325c`, `b33ce12`.
- Full suite green: `uv run pytest` = 55 passed; plan verification = 19 passed; ruff clean.

---
*Phase: 02-golden-aea-quantities*
*Completed: 2026-08-29*
