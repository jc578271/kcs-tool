---
phase: 02-golden-aea-quantities
plan: 03
subsystem: quantities
tags: [aea, interpolation, decimal, shapeless, golden]

# Dependency graph
requires:
  - phase: 02-golden-aea-quantities
    provides: "compute_aea over actual station differences, VolumeResult, write_volume, parse_station"
provides:
  - "Off-coc bound interpolation as tagged InterpolatedRow (D-05, D-07)"
  - "Domain check refusing extrapolation with available min/max (D-06)"
  - "Reversed/equal bound rejection without auto-swap (D-08)"
  - "Multi-series AEA over one shared partition (D-09)"
  - "Missing-area aggregation failing the whole calculation (D-11)"
  - "K98-like lengths 13 / 3.11 / 16.89 from actual metre differences (QTY-01)"
affects: [02-golden-aea-quantities, 03, 04, 05]

# Actuals (#2632) — pairs with the plan's `estimate` (38000 tokens) to calibrate.
actuals:
  tokens: 3064    # chars/4 over the realized diff (calc.py, result.py, test_calc.py)
  tasks: 2
  commits: 3

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "InterpolatedRow dataclass carrying full-precision ratio and derived areas"
    - "Partition built as (metres, areas, interpolated_row) tuples; series compute independently over it"
    - "Domain check before partition building; missing-area aggregation before interval pairing"

key-files:
  created: []
  modified:
    - src/kcs_core/calc.py
    - src/kcs_core/result.py
    - tests/test_calc.py

key-decisions:
  - "InterpolatedRow stores left/right_station as Decimal metres (not Station objects) so it serializes cleanly and stays distinct from original stations"
  - "VolumeResult.stations keeps original stations in range; derived bounds live in VolumeResult.interpolated (the partition that feeds intervals includes them)"
  - "Task 2 behavior (domain check, missing-area aggregation, K98 lengths) was already satisfied by the Task 1 compute_aea rewrite, so Task 2 tests are regression locks, not a second implementation"

patterns-established:
  - "Interpolation: t = (bound - left) / (right - left) at full Decimal precision; area = left + t * (right - left); never quantized (D-14)"
  - "Exact-on-coc bounds use the station's own areas and emit no interpolated row (D-05 adjacency)"

requirements-completed: [QTY-01]

coverage:
  - id: D1
    description: "Off-coc start/end bounds are linearly interpolated at full precision and emitted as tagged InterpolatedRow with left/right source stations, ratio, and derived areas"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_calc.py#test_interpolate_km30635"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_interpolate_both_ends_keeps_extra_peg"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_interpolate_all_selected_series"
        status: pass
    human_judgment: false
  - id: D2
    description: "Exact-on-coc bounds stay original stations with no interpolated row; extra pegs inside the range still split intervals"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_calc.py#test_exact_on_coc_not_interpolated"
        status: pass
    human_judgment: false
  - id: D3
    description: "write_volume serializes interpolated entries under volume.json with left_station, right_station, ratio, and areas as Decimal strings"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_calc.py#test_volume_json_interpolated"
        status: pass
    human_judgment: false
  - id: D4
    description: "Extrapolation outside the covered station domain is refused with the missing bound and available min/max metres"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_calc.py#test_no_extrapolation_below_domain"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_no_extrapolation_above_domain"
        status: pass
    human_judgment: false
  - id: D5
    description: "Reversed and equal bounds are rejected without auto-swap; K98-like lengths 13 / 3.11 / 16.89 come from actual metre differences"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_calc.py#test_reversed_bounds_rejected"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_start_equals_end_rejected"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_k98_unequal_lengths"
        status: pass
    human_judgment: false
  - id: D6
    description: "Multiple selected series compute independently over one shared interval partition; a missing area at any station/alias fails the whole calculation"
    requirement: QTY-01
    verification:
      - kind: unit
        ref: "tests/test_calc.py#test_multi_series_same_partition"
        status: pass
      - kind: unit
        ref: "tests/test_calc.py#test_missing_series_area_fails_all"
        status: pass
    human_judgment: false

# Metrics
duration: 12min
completed: 2026-08-29
status: complete
---

# Phase 2 Plan 3: Off-coc Interpolation and Domain Guard Summary

**compute_aea now interpolates off-coc start/end bounds as tagged InterpolatedRow at full Decimal precision, refuses extrapolation and reversed/equal bounds, and computes each selected series independently over one shared partition**

## Performance

- **Duration:** 12 min
- **Started:** 2026-08-29T05:10:00Z
- **Completed:** 2026-08-29T05:22:00Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Off-coc bounds (e.g. Km30+635) become visible interpolated rows with left/right source stations, full-precision ratio, and derived areas (D-05, D-07)
- Exact-on-coc bounds use the station's own areas and emit no interpolated row (D-05 adjacency)
- Extrapolation outside the covered domain fails closed, naming the missing bound and available min/max metres (D-06)
- Reversed and equal bounds are rejected without auto-swap (D-08)
- K98-like lengths 13 / 3.11 / 16.89 come from actual metre differences (QTY-01)
- Multiple series compute independently over one shared partition; a missing area at any station/alias fails the whole calculation (D-09, D-11)
- write_volume serializes interpolated entries under volume.json with Decimal values as strings (D-07)

## Task Commits

Each task was committed atomically:

1. **Task 1: Interpolate off-coc bounds as tagged rows** - `19a2bae` (test) + `d1890d4` (feat)
2. **Task 2: Refuse extrapolation and reversed bounds; keep K98 lengths** - `9474745` (test)

**Plan metadata:** pending final docs commit

_Note: Task 2's behavior was already implemented in the Task 1 compute_aea rewrite, so Task 2 shipped as a regression-lock test commit with no separate implementation commit._

## Files Created/Modified
- `src/kcs_core/calc.py` - Added `InterpolatedRow` dataclass; rewrote `compute_aea` to build a partition with interpolated bounds, domain check, and missing-area aggregation
- `src/kcs_core/result.py` - Serializes `InterpolatedRow` (metres, kind, left/right_station, ratio, areas as strings) under volume.json `interpolated`
- `tests/test_calc.py` - Added `_table_series` helper and 12 tests covering interpolation, exact-on-coc, domain refusal, K98 lengths, multi-series, and missing-area failure

## Decisions Made
- InterpolatedRow stores left/right_station as Decimal metres (not Station objects) so it serializes cleanly and stays distinct from original stations
- VolumeResult.stations keeps original stations in range; derived bounds live in VolumeResult.interpolated (the partition that feeds intervals includes them)
- Task 2 behavior was already satisfied by the Task 1 rewrite, so Task 2 tests are regression locks rather than a second implementation

## Deviations from Plan

None - plan executed as written. Task 2's TDD RED phase had no failing tests because the Task 1 compute_aea rewrite already implemented the domain check, missing-area aggregation, and K98 length behavior; the Task 2 tests were committed as regression locks.

## Issues Encountered
- None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- compute_aea handles arbitrary closed chainage ranges including off-coc bounds and extra pegs, with interpolation visible and extrapolation refused
- Ready for Phase 2 Plan 4 (golden workbook parity) and downstream Phase 3/4 geometry and dossier work

## Self-Check: PASSED

- Files present: src/kcs_core/calc.py, src/kcs_core/result.py, tests/test_calc.py, 02-03-SUMMARY.md
- Commits present: 19a2bae, d1890d4, 9474745

---
*Phase: 02-golden-aea-quantities*
*Completed: 2026-08-29*
