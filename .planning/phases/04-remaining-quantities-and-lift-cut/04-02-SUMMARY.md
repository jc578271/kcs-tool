---
phase: 04-remaining-quantities-and-lift-cut
plan: 02
subsystem: quantities
tags: [nền, k95, k98, lift, reconcile, shapely, decimal, cli]

# Dependency graph
requires:
  - phase: 04-remaining-quantities-and-lift-cut (04-01)
    provides: Wave 0 test contracts (test_reconcile.py, test_lift.py, golden fixtures) and the summary_hash / token_valid / assert_writable / run primitives they reference
provides:
  - reconcile_station / ReconcileRow with nền-only remaining_before/current/after (QTY-04)
  - generate_lifts / LiftProfile / preview_canonical / assert_lift_writable (LAY-01/LAY-02)
  - write_remaining, write_preview (previews/{sid}.json + last-written preview.json), write_lift_profile
  - CLI kcs remaining and kcs lift --preview
affects: [04-03 (mismatch/overrun gates), 04-04 (K95 partial/clip + DWG commit), Phase 5 dossier fill]

# Actuals (#2632) — pairs with the plan's estimate (~78k) to calibrate the next lookahead.
actuals:
  tokens: 4800            # ~19000 diff bytes / 4 over the realized diff
  tasks: 2                # executor tasks 2 and 3 (task 1 was the operator's decision gate)
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Aggregated-errors exception with .errors list, one raise at the end (VolumeError analog)"
    - "Lazy imports inside result._to_dict to break result <-> module cycles"
    - "shapely-only-at-the-boundary: Decimal(str(poly.area)) quantized+normalized to a 1e-12 floor"
    - "verify_sources status guard before every run read path"

key-files:
  created:
    - src/kcs_core/reconcile.py
    - src/kcs_core/lift.py
  modified:
    - src/kcs_core/result.py
    - src/kcs_cli/main.py
    - tests/test_reconcile.py
    - tests/test_lift.py
    - .planning/phases/04-remaining-quantities-and-lift-cut/04-02-PLAN.md

key-decisions:
  - "A1-A5 locked as option-a (count x thickness): k98_lift_count 2, k98_lift_thickness 0.15, k95_lift_thickness 0.25, left_extent/right_extent independent 8.5; derived K98 total depth 0.30 shown in preview (D-07, D-10)"
  - "QTY-04 workbook roles per RESEARCH A4: D=BVTC nền, E/F=prior nền lots, G=current-lot corroboration, H=lề excluded, K mixes lề, P=nền-only Còn lại (T-04-04)"
  - "K95 width follows the envelope (clipped by the envelope), K98 clipped to the independent left/right extents (D-11)"
  - "area summed to a 1e-12 quantize + normalize so the shapely float artifact never breaks Decimal equality or leaks trailing zeros"

patterns-established:
  - "reconcile_station rejects any le alias used as a nền operand and never invents zeros: missing bvtc / prior / selected k_region -> ReconcileError, never Decimal 0"
  - "remaining_after stays signed (never clamped); a con_lai disagreement pauses at a workbook_con_lai_mismatch checkpoint; negative -> overrun precedence (D-01, D-04)"
  - "preview_canonical serializes every Decimal as a string and binds a lift approval via summary_hash / token_valid (D-08, D-13)"
  - "assert_lift_writable requires an approved lift range gate, per-section persisted previews, an output under run_dir ending .dwg and never equal to a recorded source, then Phase 3 confirm tokens (T-04-01..T-04-03)"
  - "write_preview writes previews/{sid}.json (per-section canonical) plus a last-written preview.json copy with the same payload (D-13, D-16)"

requirements-completed: [QTY-04, LAY-01, LAY-02]

coverage:
  - id: D1
    description: "nền-only remaining reconstruction as three Decimal-string fields without lề operands"
    requirement: QTY-04
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_nen_only_remaining"
        status: pass
    human_judgment: false
  - id: D2
    description: "current_lot summed only from selected k_region areas, never every k_region key"
    requirement: QTY-04
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_nen_only_remaining"
        status: pass
    human_judgment: false
  - id: D3
    description: "K98 two lifts at 0.15 m to independent 8.5 m extents, per-side area exactly 1.275"
    requirement: LAY-01
    verification:
      - kind: unit
        ref: "tests/test_lift.py#test_k98_lift_geometry"
        status: pass
    human_judgment: false
  - id: D4
    description: "write gate refuses a missing/unapproved range token and any output path equal to a recorded source"
    requirement: LAY-02
    verification:
      - kind: unit
        ref: "tests/test_lift.py#test_write_gate"
        status: pass
    human_judgment: false
  - id: D5
    description: "kcs remaining writes remaining.json and kcs lift --preview writes previews/{sid}.json with Decimal-as-string JSON (plus last-written preview.json)"
    requirement: LAY-02
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_cli_remaining"
        status: pass
      - kind: unit
        ref: "tests/test_lift.py#test_cli_lift_preview"
        status: pass
    human_judgment: false

# Metrics
duration: 22min
completed: 2026-09-02
status: complete
---

# Phase 04 Plan 02: Nền remaining + K98 lift preview and write gate Summary

**End-to-end option-a reconcile/lift tracer: three nền values (70/15/55) without lề operands, two K98 lifts at 0.15 m to independent 8.5 m extents (per-side area 1.275), a write gate that refuses an unapproved range and any source-path output, and run-local remaining.json / previews/{sid}.json persistence wired into `kcs remaining` and `kcs lift --preview`.**

## Performance

- **Duration:** 22 min
- **Started:** 2026-09-02 (continuation; Task 1 gate resolved by operator's option-a)
- **Completed:** 2026-09-02
- **Tasks:** 2 (Tasks 2-3; Task 1 was the operator's locking decision)
- **Files modified:** 6 (incl. 2 new modules)

## Accomplishments

- `reconcile_station` reconstructs `remaining_before_current`, `current_lot` (selected k_region only), and `remaining_after_current` at full Decimal precision, rejects every le (lề) alias as any nền operand, and pauses at a `workbook_con_lai_mismatch` checkpoint on disagreement — never fabricates a zero, never clamps a signed negative (QTY-04, D-01..D-04, T-04-04).
- `generate_lifts` cuts two K98 lifts of thickness 0.15 m to the independently-settable 8.5 m left/right extents (per-side area exactly 1.275), then K95 bands down to the envelope base with width following the envelope; both `reference_confirmed` and `centerline_confirmed` plus a shapely `is_valid` gate are enforced (LAY-01, D-05, D-09, D-11, D-12).
- `preview_canonical` produces a hashable, Decimal-as-string payload and `assert_lift_writable` refuses a missing/unapproved lift range gate, any output path that is a recorded source, any path escaping run_dir or not ending in `.dwg`, and gates on Phase 3 confirm tokens (LAY-02, D-13, D-16, T-04-01..T-04-03).
- `result.write_remaining`, `write_preview` (per-section canonical plus a last-written `preview.json` copy), and `write_lift_profile` keep every Decimal a JSON string with `ensure_ascii=False` (ING-06, D-13).
- CLI `kcs remaining` and `kcs lift --preview` persist run-local `remaining.json` and `previews/{section_id}.json`; remaining exits 0 on ok, 2 on mismatch/overrun (MAP-04 pause pattern).

## Task Commits

1. **Task 2: End-to-end nền remaining + K98 lift preview and write gate** - `944c7b2` (feat)
2. **Task 3: Persist remaining.json and per-section preview JSON and wire CLI** - `2723bf0` (feat)

**Plan metadata:** (final docs commit)

## Files Created/Modified

- `src/kcs_core/reconcile.py` - ReconcileError/ReconcileMapping/ReconcileRow and `reconcile_station`
- `src/kcs_core/lift.py` - LiftError/LiftProfile/LiftComponent/LiftSection, `generate_lifts`, `preview_canonical`, `assert_lift_writable`
- `src/kcs_core/result.py` - `write_remaining`, `write_preview`, `write_lift_profile` + ReconcileRow/LiftProfile branches in `_to_dict`
- `src/kcs_cli/main.py` - `_cmd_remaining`, `_cmd_lift`, and the `remaining`/`lift` parsers
- `tests/test_reconcile.py` - added `test_cli_remaining`
- `tests/test_lift.py` - `_k98_profile` updated to locked `left_extent`/`right_extent` fields; added `test_cli_lift_preview`

## Decisions Made

- **A1-A5 locked as option-a (count x thickness).** K98 = 2 lifts x 0.15 m with independent left/right extents defaulting to 8.5 m; K95 thickness 0.25 m with width following the envelope; derived K98 total depth 0.30 shown in preview. Defaults remain overridable per D-08/D-10.
- **Workbook roles frozen per RESEARCH A4** (D=BVTC nền, E/F=prior nền, G=current-lot corroboration, H=lề excluded, K mixes lề, P=nền-only Còn lại) and enforced by rejecting lề aliases as nền operands (T-04-04).
- **Area at the shapely boundary** is `Decimal(str(poly.area))` quantized to 1e-12 then normalized, so the float artifact (`1.2750000000000001`) can neither break Decimal equality nor leak trailing zeros into the JSON preview.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Shapely float artifact broke exact Decimal area / JSON string**
- **Found during:** Task 2 (test_k98_lift_geometry) and Task 3 (test_cli_lift_preview)
- **Issue:** `Decimal(str(poly.area))` for the 8.5 x 0.15 K98 slab yielded `1.2750000000000001`, so `area == Decimal("1.275")` failed; after a 1e-12 quantize the CLI JSON showed `"1.275000000000"` (trailing zeros) so the string comparison failed.
- **Fix:** `_area_sum` quantizes to a 1e-12 floor and normalizes, giving exact `1.275` both as a Decimal comparison and as the `"1.275"` JSON string. Far finer than the 2 dp report cell, so it is not rounding.
- **Files modified:** src/kcs_core/lift.py
- **Verification:** all tests in tests/test_reconcile.py, tests/test_lift.py pass (10 passed).
- **Committed in:** `944c7b2` (quantize) and `2723bf0` (normalize)

**2. [Rule 3 - Blocking] CLI passed a Station object where the fixture path passed a dict**
- **Found during:** Task 3 (test_cli_remaining)
- **Issue:** `write_remaining` serialized `row.station` as-is; the direct-tests path fed a dict, the CLI path fed a `Station`, so `json.dumps` raised `TypeError: Object of type Station is not JSON serializable`.
- **Fix:** ReconcileRow branch in `_to_dict` routes `obj.station` through `_to_dict` (handles both `Station` and dict).
- **Files modified:** src/kcs_core/result.py
- **Verification:** test_cli_remaining passes.
- **Committed in:** `2723bf0`

**3. [Plan-diff] Wave 0 `_k98_profile` used the pre-lock `k98_half_width` field**
- **Found during:** Task 2 (test_k98_lift_geometry)
- **Issue:** The committed Wave 0 profile helper built `LiftProfile(k98_half_width=...)`, which contradicts the operator-locked option-a independent `left_extent`/`right_extent` model.
- **Fix:** Updated the helper (and the override-test profile dict) to the locked independent extents; the plan lists test_lift.py among files modified by this tracer.
- **Files modified:** tests/test_lift.py
- **Verification:** test_k98_lift_geometry / test_override_invalidates_approval pass.
- **Committed in:** `944c7b2`

---

**Total deviations:** 3 auto-fixed (1 bug on area serialization, 1 blocking on Station serialization, 1 plan-diff alignment to the locked decision). All necessary for correctness, none scope creep.
**Impact on plan:** All fixes were required for the tracer's exact-Decimal equality contract and the locked field model.

## Issues Encountered

- None beyond the auto-fixed deviations above.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None - no placeholder values reach the preview/remaining output; the full mismatch/overrun gates and K95 partial/clip/DWG commit land in 04-03/04-04 and are already covered by the Wave 0 tests left green in this plan.

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: range-gate output | src/kcs_core/lift.py | `assert_lift_writable` introduces a new run-local write gate (lift_approvals.json range + preview canonical hash) and refuses output equal to any recorded source (T-04-01..T-04-05). Consistent with the Phase 3 MAP-04 approve-before-write contract; no new trust boundary opened. |

## Next Phase Readiness

- Tracer proves the nền reconstruction and K98 lift-band geometry end-to-end; 04-03 can expand mismatch/overrun gates on top of the `workbook_con_lai_mismatch` checkpoint and signed-negative `remaining_after`.
- 04-04 can add K95 partial bottom lift (already working in test_partial_bottom_lift), envelope shortfall/clip components (test_clip passes), and the DWG commit path that reuses `assert_lift_writable`.
- Phase 5 dossier fill will read `remaining.json` / `previews/{sid}.json` whose key names are now the frozen contract.

---
*Phase: 04-remaining-quantities-and-lift-cut*
*Completed: 2026-09-02*

## Self-Check: PASSED

- Commits 944c7b2 and 2723bf0 verified present.
- 04-02-SUMMARY.md exists on disk.
- Full suite: 184 passed, exit 0.
