---
phase: 04-remaining-quantities-and-lift-cut
plan: 01
subsystem: testing
tags: [pytest, nyquist, wave0, qty-04, lay-01, lay-02, fixtures, dxf, json]

requires:
  - phase: 03-confirmed-dwg-geometry
    provides: parse_dxf, summary_hash/token_valid, start_run, component retention patterns
provides:
  - Wave 0 pytest contract for kcs_core.reconcile (QTY-04) and kcs_core.lift (LAY-01/LAY-02)
  - Golden fixtures: reconcile_nen_row.json, tonghop_k98_excerpt.json, tonghop_k95_excerpt.json, lift_envelope.dxf, lift_envelope_asymmetric.dxf
affects: [04-02, 04-03, 04-04, 04-05]

actuals:
  tokens: 12000
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "Nyquist Wave 0: tests written before implementation; collection errors until 04-02 creates the modules"
    - "Golden fixtures store Decimal quantities as JSON strings, never floats"
    - "Synthetic lift envelope DXFs via ezdxf new R2013 doc with dollar-INSUNITS 6"

key-files:
  created:
    - tests/test_reconcile.py
    - tests/fixtures/reconcile_nen_row.json
    - tests/test_lift.py
    - tests/fixtures/tonghop_k98_excerpt.json
    - tests/fixtures/tonghop_k95_excerpt.json
    - tests/fixtures/lift_envelope.dxf
    - tests/fixtures/lift_envelope_asymmetric.dxf
  modified: []

key-decisions:
  - "K98 1.275 is per-side AREA (8.5 x 0.15), never a depth/thickness; stored as per_side_area in the fixture"
  - "reconcile_nen_row.json names lề as an excluded alias (le), never a nền operand"
  - "Lift envelope DXFs are synthetic ezdxf drawings, not copies of the sample DWG"

patterns-established:
  - "Wave 0 test modules import kcs_core.reconcile / kcs_core.lift before those modules exist; collection errors are the intended RED state"
  - "Golden JSON uses Decimal-as-string equality over UTF-8; station originals preserved"

requirements-completed: [QTY-04, LAY-01, LAY-02]

coverage:
  - id: D1
    description: "QTY-04 Wave 0 tests: nền-only remaining reconstruction, workbook mismatch checkpoint, signed negative overrun"
    requirement: QTY-04
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_nen_only_remaining"
        status: unknown
      - kind: unit
        ref: "tests/test_reconcile.py#test_mismatch_checkpoint"
        status: unknown
      - kind: unit
        ref: "tests/test_reconcile.py#test_overrun_negative"
        status: unknown
    human_judgment: false
  - id: D2
    description: "LAY-01/LAY-02 Wave 0 tests: K98/K95 lift geometry, partial bottom lift, clip shortfall/components, override invalidation, write gate"
    requirement: LAY-01
    verification:
      - kind: unit
        ref: "tests/test_lift.py#test_k98_lift_geometry"
        status: unknown
      - kind: unit
        ref: "tests/test_lift.py#test_partial_bottom_lift"
        status: unknown
      - kind: unit
        ref: "tests/test_lift.py#test_clip_shortfall_and_components"
        status: unknown
      - kind: unit
        ref: "tests/test_lift.py#test_override_invalidates_approval"
        status: unknown
      - kind: unit
        ref: "tests/test_lift.py#test_write_gate"
        status: unknown
    human_judgment: false

duration: 12min
completed: 2026-09-02
status: complete
---

# Phase 04 Plan 01: Wave 0 Tests and Golden Fixtures Summary

**Wave 0 pytest contract and golden fixtures for QTY-04 nền reconciliation and LAY-01/LAY-02 lift-cut geometry, written before kcs_core.reconcile and kcs_core.lift exist (Nyquist RED).**

## Performance

- **Duration:** 12 min
- **Started:** 2026-09-01T20:58:09Z
- **Completed:** 2026-09-02
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments

- `tests/test_reconcile.py` defines the three VALIDATION.md QTY-04 test functions (`test_nen_only_remaining`, `test_mismatch_checkpoint`, `test_overrun_negative`) against the planned `kcs_core.reconcile` interface.
- `tests/test_lift.py` defines the five VALIDATION.md LAY test functions (`test_k98_lift_geometry`, `test_write_gate`, `test_partial_bottom_lift`, `test_clip_shortfall_and_components`, `test_override_invalidates_approval`) against the planned `kcs_core.lift` interface.
- Golden fixtures: `reconcile_nen_row.json` (70/15/55 algebra, lề excluded, real sample_row from `Chi tiet KL DAP NEN theo MC.xlsx`), `tonghop_k98_excerpt.json` (count 2, thickness 0.15, half-width 8.5, per-side area 1.275), `tonghop_k95_excerpt.json` (thickness 0.25), and two synthetic lift envelope DXFs (symmetric K98 tracer + asymmetric 30700 shortfall 5.45/5.26).
- Source templates and the sample DWG are unmodified; the xlsx was read read-only via openpyxl and never saved.

## Task Commits

Each task was committed atomically:

1. **Task 1: Write QTY-04 Wave 0 tests and reconcile_nen_row.json** - `0100930` (test)
2. **Task 2: Write LAY Wave 0 tests, Tong hop excerpts, and lift envelope DXFs** - `41e93d0` (test)

**Plan metadata:** pending final docs commit

## Files Created/Modified

- `tests/test_reconcile.py` - QTY-04 Wave 0 tests (nền-only reconstruction, mismatch checkpoint, negative overrun)
- `tests/fixtures/reconcile_nen_row.json` - golden nền row algebra (70/15/55) + real sample_row from the workbook
- `tests/test_lift.py` - LAY-01/LAY-02 Wave 0 tests (K98/K95 geometry, partial lift, clip shortfall, override, write gate)
- `tests/fixtures/tonghop_k98_excerpt.json` - K98 2 x 0.15 @ 8.5 half-width, per-side area 1.275
- `tests/fixtures/tonghop_k95_excerpt.json` - K95 0.25 m excerpt, width follows envelope
- `tests/fixtures/lift_envelope.dxf` - synthetic symmetric fill envelope for K98 tracer
- `tests/fixtures/lift_envelope_asymmetric.dxf` - station 30700 shortfall envelope W 5.45/5.26

## Decisions Made

- K98 `1.275` is the per-side AREA (`8.5 x 0.15`), not a depth/thickness; the fixture stores it as `per_side_area` (RESEARCH Pitfall 2).
- `reconcile_nen_row.json` names lề as an excluded alias (`le`), and `test_nen_only_remaining` asserts it is not an operand (D-01, T-04-04).
- Lift envelope DXFs are synthetic ezdxf R2013 drawings with `$INSUNITS` 6, never copies of the sample DWG (T-04-01).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- The two new test modules error at collection (`ModuleNotFoundError: No module named 'kcs_core.lift'` / `'kcs_core.reconcile'`) because those modules are created in 04-02. This is the intended Nyquist RED state and is documented in the plan's `<verification>` ("Do not require pytest green"). The remaining 172 tests collect and pass.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 04-02 must create `kcs_core.reconcile` and `kcs_core.lift` to satisfy the Wave 0 test contracts and turn the 2 collection errors green.
- 04-03/04-04/04-05 implement the reconcile/lift branches the tests assert against.

## Self-Check: PASSED

All 7 created files exist; both task commits (0100930, 41e93d0) verified in git log.

---
*Phase: 04-remaining-quantities-and-lift-cut*
*Completed: 2026-09-02*
