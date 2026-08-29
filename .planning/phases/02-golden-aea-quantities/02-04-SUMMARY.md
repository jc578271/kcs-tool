---
phase: 02-golden-aea-quantities
plan: 04
subsystem: testing
tags: [golden, decimal, rounding, aea, fixture, pytest]

# Dependency graph
requires:
  - phase: 02-golden-aea-quantities
    provides: "compute_aea, GoldenProfile v1, VolumeResult with full-precision intervals and totals"
provides:
  - "Committed golden fixtures k95_km30620_km30800.json and k98_km30087_km30220.json"
  - "GoldenMismatch exception naming the first divergent interval or total"
  - "compare_to_fixture exact string comparison after GoldenProfile quantization"
affects: [03-dwg-geometry, 04-fill-volumes, 05-dossier-fill]

# Actuals (#2632) — pairs with the plan's `estimate` (40000 tokens) to calibrate.
actuals:
  tokens: 2200    # chars/4 over the realized diff (~8700 chars)
  tasks: 3
  commits: 6

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Committed JSON fixtures as the golden contract; pytest loads only JSON, never Excel/AutoCAD/binary workbooks"
    - "Exact string equality after GoldenProfile.round_report; no float isclose"

key-files:
  created:
    - tests/golden/k95_km30620_km30800.json
    - tests/golden/k98_km30087_km30220.json
  modified:
    - src/kcs_core/golden.py
    - tests/test_golden.py

key-decisions:
  - "Golden fixtures store displayed authority (73484.24) and full-precision interval volumes as JSON strings; the dtich G77 cached IEEE artifact is never the expected total (D-13)"
  - "compare_to_fixture walks intervals in order then the total, raising GoldenMismatch at the first divergent step with operands/formula/policy (D-16)"
  - "GoldenMismatch policy text names 2 decimal places and ROUND_HALF_UP; synthetic 1.225 -> 1.23 tie documented as inferred from Excel ROUND, no golden .xx5 cell (A2, D-15)"

patterns-established:
  - "Golden parity: compute -> round_report -> exact string compare against committed JSON"
  - "In-memory TabularTable built from fixture station areas so pytest never opens the binary workbooks"

requirements-completed: [QTY-02, QTY-03]

coverage:
  - id: D1
    description: "K95 golden fixture stores design areas, ten full-precision interval volumes, and displayed total 73484.24; first-station volume 0 is a station row, not an IntervalResult"
    requirement: QTY-03
    verification:
      - kind: unit
        ref: "tests/test_golden.py#test_k95_total"
        status: pass
      - kind: unit
        ref: "tests/test_golden.py#test_k95_per_interval_displayed"
        status: pass
      - kind: unit
        ref: "tests/test_golden.py#test_k95_not_cached_float"
        status: pass
    human_judgment: false
  - id: D2
    description: "K98 golden fixture stores unequal lengths 13/3.11/16.89 plus extra peg 30103.11 and displayed design total 0.00; later pegs excluded"
    requirement: QTY-02
    verification:
      - kind: unit
        ref: "tests/test_golden.py#test_k98_lengths_and_zero_design"
        status: pass
      - kind: unit
        ref: "tests/test_golden.py#test_k98_excludes_later_pegs"
        status: pass
    human_judgment: false
  - id: D3
    description: "GoldenMismatch names the first divergent interval or total with expected/actual display, operands, formula, and profile policy; synthetic half-up tie rounds away from zero"
    requirement: QTY-03
    verification:
      - kind: unit
        ref: "tests/test_golden.py#test_mismatch_names_first_interval"
        status: pass
      - kind: unit
        ref: "tests/test_golden.py#test_mismatch_total"
        status: pass
      - kind: unit
        ref: "tests/test_golden.py#test_round_half_up_tie"
        status: pass
    human_judgment: false

# Metrics
duration: 18min
completed: 2026-08-29
status: complete
---

# Phase 02 Plan 04: Golden Displayed-Value Parity Summary

**Committed K95/K98 golden JSON fixtures with exact string comparison after GoldenProfile quantization, a GoldenMismatch report naming the first divergent interval or total, and a synthetic half-up tie locked to Excel ROUND**

## Performance

- **Duration:** 18 min
- **Started:** 2026-08-29T05:10:00Z
- **Completed:** 2026-08-29T05:28:00Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments
- Committed `tests/golden/k95_km30620_km30800.json` storing design areas, ten full-precision interval volumes (14170.5 through 373.9), and displayed total `73484.24`; the dtich G77 cached IEEE artifact is never the expected total (D-13)
- Committed `tests/golden/k98_km30087_km30220.json` storing stations 30087..30220, unequal lengths 13/3.11/16.89 then 20s, extra peg 30103.11, and displayed design total `0.00`; later pegs 30278.11/30346.21/30433.52 excluded
- Added `GoldenMismatch` and `compare_to_fixture` in `src/kcs_core/golden.py` — exact string compare after `round_report`, raising at the first divergent interval or total with operands/formula/policy (D-16)
- Full-precision `Decimal("2254.89645")` preserved on the 30760-30763.93 interval while its displayed value is `2254.90` (D-14)
- Tests build a `TabularTable` in-memory from fixture station areas; pytest never opens Excel, AutoCAD, or the binary K95/K98 workbooks (QTY-03)

## Task Commits

Each task was committed atomically (TDD: test then feat):

1. **Task 1: Commit K95 golden JSON and assert displayed total plus intervals**
   - `93c277c` (test) — failing K95 golden total/interval/not-cached-float/profile-locked tests
   - `085a99e` (feat) — K95 golden fixture
2. **Task 2: Commit K98 golden JSON for unequal lengths and extra peg**
   - `b7ac1e9` (test) — failing K98 unequal-length and extra-peg tests
   - `67cc6cb` (feat) — K98 golden fixture
3. **Task 3: Mismatch names the first divergent step; synthetic half-up tie**
   - `d5a9fed` (test) — failing mismatch and half-up tie tests
   - `06e8480` (feat) — GoldenMismatch and compare_to_fixture

**Plan metadata:** pending final docs commit

## Files Created/Modified
- `tests/golden/k95_km30620_km30800.json` - K95 design areas, interval volumes, displayed total 73484.24
- `tests/golden/k98_km30087_km30220.json` - K98 station axis, unequal lengths, extra peg 30103.11
- `src/kcs_core/golden.py` - Added GoldenMismatch and compare_to_fixture
- `tests/test_golden.py` - Added K95/K98 golden tests, mismatch tests, half-up tie extension, in-memory table helper

## Decisions Made
- Golden fixtures store displayed authority and full-precision volumes as JSON strings; the cached IEEE artifact is never the expected total (D-13)
- `compare_to_fixture` walks intervals in order then the total, raising at the first divergent step (D-16)
- `GoldenMismatch` policy text names 2 decimal places and ROUND_HALF_UP; synthetic 1.225 -> 1.23 documented as inferred from Excel ROUND, no golden .xx5 cell (A2, D-15)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- One test assertion initially expected the full-precision interval-2 volume string `"12907.6"`, but Decimal arithmetic yields `"12907.60"` (trailing zero). Corrected the assertion to `"12907.60"` to match the actual computed value. The fixture's informational `interval_volumes` list keeps the plan's `"12907.6"` spelling; tests compare `displayed_intervals` and `displayed_total`, not the informational list.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Golden displayed-value parity locked for K95 and K98; `compare_to_fixture` ready to validate any future computed volume against committed fixtures
- Phase 3 (DWG geometry) can reuse the golden fixtures and `compare_to_fixture` to verify geometry-derived areas against the same displayed authority

## Self-Check: PASSED

- All 4 created/modified files exist on disk
- All 6 task commits present in git history (93c277c, 085a99e, b7ac1e9, 67cc6cb, d5a9fed, 06e8480)
- `uv run pytest tests/test_golden.py -x` -> 12 passed
- `uv run pytest` -> 93 passed

---
*Phase: 02-golden-aea-quantities*
*Completed: 2026-08-29*
