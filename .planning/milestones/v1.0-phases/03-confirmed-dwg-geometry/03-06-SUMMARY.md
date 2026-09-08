---
phase: 03-confirmed-dwg-geometry
plan: 06
subsystem: geometry
tags: [kcs_core, approval-token, closures, repairs, area, polygonize, gcd]

# Dependency graph
requires:
  - phase: 03-confirmed-dwg-geometry
    provides: "03-04/03-05 repairs.json proposals and confirm_section (D-08, D-14)"
provides:
  - Last-approved-row token resolution restores compute_section_areas after apply + re-confirm (D-05, CR-01)
  - apply_repair mutates working linework: bridge/closure insert a repair: closure entity; trim-extend replaces the matching endpoint (D-08, D-14, CR-02)
  - token_valid requires approved True and a matching summary_hash on dict and ApprovalToken forms (T-03-07)
affects: [04-*-volume, 05-*, execute-phase verification]

# Actuals (#2632) — pairs with the plan's estimate (42000 token estimate).
actuals:
  tokens: 2400    # chars/4 over the realized diff (210 lines)
  tasks: 2        # tasks completed
  commits: 5      # commits made

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "append-only approvals.json ledger resolved last-approved-row for compute (last-wins)"
    - "apply_repair mutates summaries/<section>.json working entities/closures, never a sidecar-only apply"

key-files:
  created: []
  modified:
    - src/kcs_core/area.py
    - src/kcs_core/geometry.py
    - src/kcs_core/profile.py
    - tests/test_geometry.py

key-decisions:
  - "Ledger is append-only audit; compute resolves the last approved row so a stale first token cannot license new geometry (CR-01 fix, matches review's recommended _token)."
  - "trim-extend endpoint matching compares Decimals numerically, not stored strings (summary stores 3.0 vs proposal 3), avoiding a spurious 'no vertex' failure; no builtin round on stored strings."
  - "propose_repairs after for bridge/closure already equals the two insertable gap endpoints; no change required there to satisfy the insertable-segment contract."

patterns-established:
  - "Accepted closures always enter working linework as repair:<id> entities under closures before a re-confirm; compute reads only entities/closures (no second reader of repairs sidecar)."

requirements-completed: [MAP-02, MAP-03, GEO-01]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "Confirm -> apply approved closures -> re-confirm restores compute_section_areas to existing-design area 20 via an append-only, last-wins approval ledger with token_valid requiring approved True"
    requirement: MAP-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_cr01_reconfirm_after_apply_compute_succeeds"
        status: pass
      - kind: unit
        ref: "tests/test_profile.py#test_change_invalidates_token"
        status: pass
    human_judgment: false
  - id: D2
    description: "apply_repair mutates working linework: bridge/closure insert a repair: closure segment from the proposal after; trim-extend replaces the matching working endpoint"
    requirement: GEO-01
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_cr02_trim_extend_replaces_endpoint"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_apply_repair_updates_summary"
        status: pass
    human_judgment: false

# Metrics
duration: 35min
completed: 2026-09-01
status: complete
---

# Phase 3 Plan 6: Applied Closure / Trim-Extend Repair with Re-confirm Summary

**Confirmed closures and trim-extend reps are applied to working linework, and compute_section_areas recovers after re-confirm via an append-only last-approved-row ledger (D-05, D-08, D-14, CR-01, CR-02)**

## Objective

Close the verification gap CR-01 (ledger first-token win blocked re-confirm from restoring compute) and CR-02 (apply_repair only appended a sidecar, so accepted closures never closed an open pair). Proof: confirm → apply approved closures → confirm again → compute existing-design Decimal 20; trim-extend apply moves the working endpoint.

## Performance

- **Duration:** 35 min
- **Started:** 2026-09-01T06:35:00Z
- **Completed:** 2026-09-01T07:09:53Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- `_token` in `src/kcs_core/area.py` now returns the **last** approvals.json row whose `approved` is True for the section (append-only, last-wins). `compute_section_areas` and `assert_writable` keep using `_token` then `token_valid`, so a re-confirm of a mutated summary licenses compute.
- `token_valid` in `src/kcs_core/profile.py` requires `approved is True` and a matching `summary_hash` on both dict and `ApprovalToken` forms. An unapproved row never licenses area (T-03-07).
- `apply_repair` in `src/kcs_core/geometry.py` now mutates the confirmed summary's working linework:
  - bridge/closure: inserts a `repair:<id>` entity with the proposal `after` points (bulge 0, not closed) and appends that handle to `closures`, so `polygonize` closes the open pair.
  - trim-extend: replaces the vertex whose x/y Decimals equal the proposal `before` point with the `after` point (other vertices intact, no closure inserted).
  - For all kinds the existing `repairs` sidecar is still appended; `write_approvals` stays append-only; `apply_repair` never calls `confirm_section`.
- TDD RED→GREEN per task (test commit then feat commit), with numeric endpoint matching immune to `3.0` vs `3` string formatting.

## Task Commits

Each task was committed atomically:

1. **Task 1: End-to-end apply closure then re-confirm then compute** (TDD)
   - `5bf7422` (test): add failing re-confirm after apply closure test
   - `62a24cb` (feat): close D-05 last-token recovery and MAP-03 apply-to-linework
2. **Task 2: Trim-extend apply replaces the working endpoint** (TDD)
   - `d383f48` (test): add failing trim-extend apply test
   - `0be3e02` (feat): trim-extend apply replaces the working endpoint
   - `141618e` (style): convert test endpoint lambda to def (ruff E731)

**Plan metadata:** pending (docs: complete plan — final commit)

## Files Created/Modified

- `src/kcs_core/area.py` - `_token` resolves the last approved ledger row (last-wins).
- `src/kcs_core/profile.py` - `token_valid` requires `approved True` + matching hash (both forms).
- `src/kcs_core/geometry.py` - `apply_repair` inserts closure/bridge repair entities and replaces trim-extend endpoints.
- `tests/test_geometry.py` - `test_cr01_reconfirm_after_apply_compute_succeeds`, `test_cr02_trim_extend_replaces_endpoint`; extended `test_apply_repair_updates_summary`; shared `_summary_entities`/`_confirmed_summary` helpers.

## Acceptance Criteria Verification (Task 1)

- test_cr01_reconfirm_after_apply_compute_succeeds exists and exits 0 - PASS
- After closure apply, closures non-empty and a `repair:` entity has points equal to the proposal after - PASS
- approvals.json length 2 after second confirm; last row approved True and hash matches mutated summary; compute succeeds with total Decimal 20 - PASS
- Mutating a confirmed handle without a second confirm still raises AreaError - PASS (`test_change_invalidates_token`)
- write_approvals still appends (unchanged) - PASS
- apply_repair does not call confirm_section (unchanged) - PASS

## Acceptance Criteria Verification (Task 2)

- test_cr02_trim_extend_replaces_endpoint and extended test_apply_repair_updates_summary exit 0 - PASS
- Trim-extend apply replaces the matching vertex with after; other handles unchanged - PASS
- test_apply_repair_updates_summary asserts working linework changed (repair closure handle), not only sidecar - PASS

## Verification Results

```
uv run --extra dev pytest tests/test_geometry.py tests/test_area.py tests/test_confirm.py tests/test_profile.py -q
64 passed
uv run --extra dev pytest
166 passed (6 pre-existing ezdxf resource warnings, unrelated)
uv run --extra dev ruff check src/kcs_core/profile.py src/kcs_core/area.py src/kcs_core/geometry.py tests/test_geometry.py
All checks passed!
```

## Decisions Made

- **Ledger is append-only; compute resolves last-approved row.** Matches the code-review recommendation for `_token`; a stale first token can never license new geometry after a later re-confirm (D-05, T-03-07, T-03-08).
- **trim-extend endpoint match is numeric (Decimal), not string.** The summary stores raw parse coordinates (`3.0`) while proposals are trailing-zero-stripped (`3`); comparing Decimals avoids a spurious `no vertex` failure without any rounding of stored strings.
- **`propose_repairs` needed no change.** For bridge/closure `after` already equals the two insertable gap endpoints (locked by `test_bridge_within_tolerance`); inserting those points in `apply_repair` closes the pair.

## Deviations from Plan

None - plan executed as written. The two flagged `prohibitions` (stale first token licensing compute; sidecar-only apply) are both resolved by the implemented last-wins token and apply-to-linework behavior.

## Issues Encountered

- The first version of `test_cr02` asserted exact point strings (`{"x": "3", ...}`) which failed on parse_dxf formatting (`3.0`/`0.0`), unrelated to the trim logic. Rewrote assertions to compare Decimals and assert unchanged first vertex / moved endpoint. Resolved.

## User Setup Required

None - no external services or manual configuration.

## Next Phase Readiness

- Approved closures now contribute to existing-design totals when confirmed after apply; the repair/re-confirm loop is fully testable.
- `test_apply_repair_updates_summary` now also guards that apply changes working linework, so CR-02 cannot silently regress to sidecar-only.
- Out of scope for this plan (unchanged): `reject_repair` (03-08), CAD/dwg parsing (core still begins at a working DXF), and `compute_areas` still refuses `assert_writable` on stale/duplicate tokens.

---
*Phase: 03-confirmed-dwg-geometry*
*Completed: 2026-09-01*

## Self-Check

PASSED - all 4 modified source/test files exist on disk; all 5 plan commits (5bf7422, 62a24cb, d383f48, 0be3e02, 141618e) present in git log; full test suite 166 passed; ruff clean on changed files.
