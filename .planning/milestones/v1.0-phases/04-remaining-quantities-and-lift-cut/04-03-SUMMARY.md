---
phase: 04-remaining-quantities-and-lift-cut
plan: 03
subsystem: quantities (QTY-04 reconciliation)
tags: [reconcile, remaining, overrun, k_region, decimal, compute_aea, checkpoint]

requires:
  - phase: 04-02
    provides: reconcile_station, ReconcileMapping, ReconcileRow, compute_aea, write_remaining, write_approvals pattern
provides:
  - reconcile_run (per-station nền-only remaining reconstruction, mismatch/overrun gates)
  - load_k_region_areas (approved k_region components from areas.json)
  - remaining.json with remaining_payload_hash; remaining_volume.json from compute_aea; remaining_approvals.json overrun ledger
  - kcs remaining --finalize/--start/--end/--k-areas, exit 2 while mismatch/overrun unanswered
affects: [04-04, 04-05, Phase 5 fill, Phase 6 audit/MCP pack]

actuals:
  tokens: 4920   # 19680 diff chars / 4 over reconcile, result, main, test_reconcile
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Workbook columns are corroboration: named checkpoints (workbook_con_lai_mismatch, workbook_tong_nt_mismatch), never copied into computed fields (D-01)"
    - "Approval tokens bind to a summary_hash of the canonical payload; overrun ledger kept separate from confirm tokens (D-04, T-04-05)"
    - "Computed series feed existing compute_aea as a TabularTable so interval math and report rounding stay in one place (QTY-02 reuse)"

key-files:
  created: []
  modified:
    - src/kcs_core/reconcile.py
    - src/kcs_core/result.py
    - src/kcs_cli/main.py
    - tests/test_reconcile.py

key-decisions:
  - "remaining.json is a canonical payload {remaining_payload_hash, rows:[...]}; the hash pins the exact rows an overrun token may approve (D-04)"
  - "remaining_approvals.json is a separate ledger (gate=overrun) so confirm approvals.json tokens stay valid (T-04-05)"
  - "A le alias, an empty BVTC role, or an alias reused across two roles fails closed into one ReconcileError (A4, T-04-04)"

patterns-established:
  - "reconcile_station validates roles via _validate_roles (le overlap, empty BVTC, duplicate aliases) before any arithmetic"
  - "reconcile_run is the orchestrator: verify_sources -> load_tabular -> load_k_region_areas -> per row reconcile_station -> persist -> overrun gate -> compute_aea"

requirements-completed:
  - QTY-04

coverage:
  - id: D1
    description: "Fail-closed role mapping: a le alias as any nền operand, an empty BVTC role, or a duplicate alias across roles raises ReconcileError naming the role"
    requirement: QTY-04
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_mapping_rejects_le_as_operand"
        status: pass
      - kind: unit
        ref: "tests/test_reconcile.py#test_mapping_missing_bvtc"
        status: pass
      - kind: unit
        ref: "tests/test_reconcile.py#test_mapping_empty_bvtc_fails_closed"
        status: pass
      - kind: unit
        ref: "tests/test_reconcile.py#test_mapping_duplicate_alias_across_roles"
        status: pass
    human_judgment: false
  - id: D2
    description: "Mismatch checkpoint: mapped Còn lại / Tổng NT disagreement pauses at workbook_con_lai_mismatch / workbook_tong_nt_mismatch without copying the workbook cell into a computed field, and remaining_after_current stays reconstructed"
    requirement: QTY-04
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_mismatch_checkpoint"
        status: pass
    human_judgment: false
  - id: D3
    description: "current_lot sums only the user-selected approved k_region IDs from areas.json; an unselected confirmed region is omitted"
    requirement: QTY-04
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_selected_k_regions_only"
        status: pass
    human_judgment: false
  - id: D4
    description: "Negative remaining_after_current stays signed with overrun_magnitude; finalize without a matching approval token raises ReconcileError, never clamps to 0"
    requirement: QTY-04
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_overrun_refuses_finalize"
        status: pass
      - kind: unit
        ref: "tests/test_reconcile.py#test_overrun_negative_reconcile_run"
        status: pass
    human_judgment: false
  - id: D5
    description: "The three nền series (remaining_before_current, current_lot, remaining_after_current) feed compute_aea over actual station differences; remaining_volume.json reports rounded totals only"
    requirement: QTY-04
    verification:
      - kind: unit
        ref: "tests/test_reconcile.py#test_remaining_aea"
        status: pass
    human_judgment: false

# Metrics
duration: 25min
completed: 2026-09-02
status: complete
---

# Phase 04 Plan 03: Fail-Closed Reconciliation, Overrun Gate, and AEA Remaining Summary

**Nền-only remaining reconciliation now fails closed on ambiguous/le rôle mappings, corroborates the workbook Còn lại / Tổng NT at named checkpoints without copying its cells, keeps a negative overrun signed behind a hash-bound approval token, and feeds the three remaining series through compute_aea (QTY-04, D-01, D-03, D-04, A4).**

## Performance

- **Duration:** 25 min
- **Started:** 2026-09-02
- **Completed:** 2026-09-02
- **Tasks:** 2
- **Commits:** 3

## Accomplishments
- Added `load_k_region_areas(run_dir)` reading only approved k_region components from areas.json (component_id and `<sid>-<kind>` aggregate), so current_lot can never include an unselected confirmed region (D-03).
- Added `reconcile_run(run_dir, mapping, selected_k_region_ids, k_region_areas=None, start=None, end=None, finalize=False)` that reconstructs each row, persists remaining.json with a `remaining_payload_hash`, and raises on mismatch/overrun gates.
- Moved rôle validation into `_validate_roles`: a lề alias as any operand, an empty BVTC role, or an alias shared by two rôles is aggregated into one `ReconcileError` (fail-closed A4).

## Task Commits

Each task was committed atomically:

1. **Task 1: Fail-closed mapping, k_region current-lot, and mismatch checkpoint** - `11b1b71` (feat)
2. **Task 2: Signed overrun approval and feed the three series into compute_aea** - `34d5d64` (feat)
3. **Backstop:** empty prior_nen → zero total / remaining_before == BVTC - `044a387` (test)

**Plan metadata:** pending final docs commit

## Files Created/Modified
- `src/kcs_core/reconcile.py` - `_validate_roles`, `load_k_region_areas`, `reconcile_run`, `remaining_hash`, `_overrun_gate`, `_remaining_table`; enhanced `reconcile_station` (tong_nt corroboration).
- `src/kcs_core/result.py` - `write_remaining` (now `{remaining_payload_hash, rows}`), `write_remaining_volume`, `write_remaining_approvals`.
- `src/kcs_cli/main.py` - `_cmd_remaining` drives `reconcile_run`; adds `--finalize`, `--start`, `--end`, optional `--k-areas`; exits 2 while any row is mismatch/overrun.
- `tests/test_reconcile.py` - new and updated QTY-04 tests (13 collected).

## Decisions Made
- **remaining.json canonical shape** is `{remaining_payload_hash, rows:[...]}`; the hash binds any overrun approval token to the exact rows (D-04, T-04-05).
- **Overrun ledger is separate** (`remaining_approvals.json`, `gate=overrun`) so `approvals.json` confirm tokens remain valid (T-04-05).
- **Tổng NT corroborates remaining_before_current** per the plan; `test_cli_remaining`'s synthetic `workbook_p` was updated to `70` so its clean row stays clean under the new corroboration.
- **AEA reuses compute_aea** via a synthesized three-series TabularTable; no second volume formula (QTY-02).

## Deviations from Plan

None - plan executed as written.

### Auto-fixed Issues

**1. [Rule 1 - Bug] test_cli_remaining clean-row no longer clean under tong_nt corroboration**
- **Found during:** Task 1 (implementing the Tổng NT mismatch checkpoint)
- **Issue:** The new tong_nt corroboration compares remaining_before_current (70) against the mapped tong_nt column. The existing Wave 0 CLI test used `workbook_p=55`, which the new check correctly flags as a disagreement, so the clean-row test expected rc 0 but would now get rc 2.
- **Fix:** Updated the synthetic CSV `workbook_p` to `70` so the clean CLI row has matching corroboration (con_lai 55 == remaining_after 55, tong_nt 70 == remaining_before 70).
- **Files modified:** tests/test_reconcile.py
- **Commit:** 11b1b71

## Self-Check: PASSED
