---
phase: 12-reconciliation-and-controlled-outputs
plan: 08
subsystem: outputs
tags: [culvert, draft-gate, official-release, purchase, openpyxl, pytest]

# Dependency graph
requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "12-07 draft_blockers / official_blockers / promote_set / the driver-path release ops this plan repairs"
provides:
  - "_purchase_unsettled: one shared purchase-unsettled reason set (file-level status + rows + pending)"
  - "draft_blockers and official_blockers read purchase.json pending and status, not rows alone"
  - "test_doc07_driver_path_pending_purchase_sentinel: compute_purchase sentinel then settle-without-recompute stays DRAFT and cannot promote"
affects: [12-09, gsd-verify-work, DOC-07]

actuals:
  tokens: 2542
  tasks: 3
  commits: 3
plan_head_before: cc41823617ae06ba9f140908456115358272d1b5

tech-stack:
  added: []
  patterns:
    - "One private reason helper shared by the DRAFT predicate and the OFFICIAL predicate so the two gates cannot drift"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert_output.py
    - tests/test_culvert_output.py

key-decisions:
  - "One `_purchase_unsettled` helper beside `draft_blockers`, called by BOTH predicates — a second in-place loop would let the DRAFT and OFFICIAL gates drift apart (D-08, D-16)"
  - "Unsettled means the file-level `status` (missing/empty counts) AND every row OR pending entry whose status is not ok — the compute_purchase no-rule sentinel lives in `pending` only, so rows alone was the hole"
  - "The existing `purchase group … is pending:` sentence was kept verbatim so the 12-07 regression (test_doc07_release_pending_purchase_group) still matches; extras are appended, never substituted"
  - "ops.py was left untouched: op_culvert_output_build already takes its draft flag from draft_blockers, so fixing the predicate is the whole fix (D-16)"

patterns-established:
  - "Sentinel path: a reason that a table is unsettled is read from the persisted artifact (status + pending), never re-derived by recomputing"

requirements-completed: [DOC-07]

coverage:
  - id: D1
    description: "An unsettled purchase.json (pending-set sentinel and/or file-level status other than ok) keeps the whole culvert output set DRAFT and blocks OFFICIAL through the shared op path"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_driver_path_pending_purchase_sentinel"
        status: pass
    human_judgment: false
  - id: D2
    description: "The settled 12-07 driver path still reaches OFFICIAL — no deadlock reintroduced"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_driver_path_release"
        status: pass
    human_judgment: false
  - id: D3
    description: "A pending group inside purchase.json rows still pauses release and writes no culvert_release row"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_release_pending_purchase_group"
        status: pass
    human_judgment: false

duration: 3 min
completed: 2026-09-18
status: complete
---

# Phase 12 Plan 08: Pending-Blind Purchase Gate Summary

**An unsettled `purchase.json` — the `compute_purchase` no-rule sentinel that lives only in `pending`, or a file-level `status` other than `ok` — now keeps the culvert workbook set DRAFT and refuses the whole-set OFFICIAL release, on the same shared op path the settled 12-07 driver still walks successfully.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-09-18T11:51:55Z
- **Completed:** 2026-09-18T11:54:52Z
- **Tasks:** 3 (2 committed; task 3 is verification-only and produced no diff)
- **Files modified:** 2 (+160 / −23)

## Accomplishments

- Closed the 12-VERIFICATION SC5 / DOC-07 gap: `draft_blockers` and `official_blockers` no longer walk `purchase.json["rows"]` alone. They now share one `_purchase_unsettled` reason set covering the file-level `status` (missing/empty counts as unsettled) and every `rows` **or** `pending` entry whose status is not `ok` (D-08, D-16).
- Added `test_doc07_driver_path_pending_purchase_sentinel` — the live 12-VERIFICATION probe as a permanent regression: `compute_purchase` with no ok demand and no approved rule leaves `rows: []` and the sentinel in `pending`; the quantity side, the closed+current reference set and every rule table are then settled **without recomputing purchase**; the build stays `paused` with `draft: True` and a `purchase-DRAFT.xlsx` stem, and the release op stays `paused` with no accepted `export.json` and no `culvert_release` row.
- Kept the 12-07 contract intact: the settled `_purchase_ok` driver path (`test_doc07_driver_path_release`) still reaches OFFICIAL, and a pending group appended to `rows` (`test_doc07_release_pending_purchase_group`) still pauses release on the original `p2 is pending` wording. `promote_set` still calls `official_blockers(run_dir, export_id)` with the default token requirement; `ops.py` still takes the build-op draft flag from `draft_blockers`.

## Task Commits

Each task was committed atomically:

1. **Task 1: End-to-end pending-purchase sentinel — failing driver-path test** — `9fd93e0` (test)
2. **Task 2: Predicates see purchase pending and file-level status** — `5bc5209` (feat)
3. **Task 3: Keep 12-07 regression and golden empty** — no commit (verification-only; no file changed)

**Plan metadata:** (this commit) — docs: complete 12-08 plan

_Note: TDD tasks produce a `test(...)` RED commit then a `feat(...)` GREEN commit — both present and in that order._

## TDD Gate Compliance

| Gate | Commit | Evidence |
|------|--------|----------|
| RED | `9fd93e0` `test(12-08):` | Target test collected (1 test, exit 0) and failed on its own assertion — `AssertionError: {'status': 'ok', 'data': {'draft': False, 'blockers': []}} / assert 'ok' == 'paused'` at the build step. The plan's own wrapper (`raise SystemExit(0 if r.returncode == 1 else 1)`) exited 0, i.e. pytest returncode 1 with the NAMED target test failing, not a fixture/load crash. |
| GREEN | `5bc5209` `feat(12-08):` | Same test passes; the six D-07 tests in the task-2 `<verify>` pass 6/6. |
| REFACTOR | — | Not needed; no commit. |

`gsd_run check tdd-red-evidence` was **not** used: its classifier (`bin/lib/tdd-red-evidence.cjs`) parses only `node --test` TAP (`# tests/# fail`, `not ok N - <name>`), so a pytest record classifies `zero_tests_discovered` → `INVALID_RED` from a tool mismatch, not from a real RED failure. `workflow.tdd_mode` is `false` in `.planning/config.json` and the orchestrator did not pass `TDD_MODE`, so the gate is inactive; the plan's `<verify>` block is the authoritative evidence and was run verbatim.

## Tracer Feedback Gate

Task 1 is `type="tracer"`. Evaluated before expansion, per the precedence chain: interactive run (`auto_advance` and `_auto_chain_active` both `false`), `human_verify_mode: end-of-phase`, and the tracer `<verify>` carries only `<automated>` → re-run the verify; pass → continue, no checkpoint. The verify passed (RED confirmed, wrapper exit 0), so Task 2 was allowed to expand. The RED-expecting verify is a one-shot precondition by construction — it correctly flips after GREEN — so it is not re-run post-fix.

## Files Created/Modified

- `src/kcs_core/culvert_output.py` — added `_purchase_unsettled` (file-level status + `rows` + `pending`); `draft_blockers` and `official_blockers` now extend their reasons from it instead of duplicating a rows-only loop; `official_blockers` docstring updated to name the unsettled table. `reference_blockers`, `_unresolved(rows.json)`, the missing-`purchase.json` reason, `approved_rule`, `require_token` and `promote_set` are unchanged.
- `tests/test_culvert_output.py` — added `test_doc07_driver_path_pending_purchase_sentinel` (+121 lines). Reuses `_rows_run`, `_row`, `_token`, `_write_json`, `_pdf`, `record_export`, `staging_dir`; all `kcs_core` imports stay inside the test body; `_purchase_ok` and the Excel export op are never called.

## Decisions Made

- **One shared helper, not two loops.** `_purchase_unsettled(purchase)` sits beside `draft_blockers` and is called by both public predicates, so the DRAFT flag and the OFFICIAL gate cannot drift apart — the exact class of bug this plan closes (D-08, D-16).
- **`status` and `pending` are both authority.** `compute_purchase` writes the no-approved-rule sentinel into `pending` only, leaving `rows: []` when there is no ok demand; a rows-only walk therefore saw nothing. The file-level `status` is now read too, with missing/empty treated as unsettled (fail-closed).
- **Existing wording preserved.** The rows-branch sentence `purchase group … is pending: … — one settled group never licenses the whole table (D-08)` is byte-identical to the 12-07 text; new reasons are appended, never substituted, so no 12-07 assertion had to be inverted.
- **`ops.py` deliberately untouched.** `op_culvert_output_build` already sets its draft flag from `draft_blockers`, so once the predicate sees pending/status the override is correct; the build op was not retargeted onto the audit accepted-conditions helper (D-16).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- **Task 3 produced no commit.** Its `<action>` is "Run the full output suite. Do not edit src/ in this task." — the suite was green after task 2, so no file changed and there is nothing to commit. Committing an empty change was rejected; the plan's `<verify>` and `<acceptance_criteria>` evidence is recorded here instead.
- **Pre-existing Excel COM faulthandler dump (out of scope).** `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -q` intermittently prints `Windows fatal exception: code 0x80010108` from `test_host_probe_oddheader_a3_print_area` (line 425, the real `office.export_pdf` COM call) via faulthandler. The suite still reports `24 passed` and exits 0. This is the pre-existing `requires_excel` host probe against this machine's Excel instance, untouched by this plan (no `office.py` / probe change), and is not a plan deviation.
- **No stub was introduced.** No placeholder, no empty-value-to-UI path, no skipped test, and no `<verify>` went unrun.

## User Setup Required

None - no external service configuration required. No new package was added (threat register `T-12-SC`: no installs this plan).

## Threat Flags

None — no new network endpoint, auth path, file-access pattern, or schema change at a trust boundary. The change is confined to two read-only predicates over an already-persisted JSON artefact.

## Verification

Plan-level `<verification>` results, all on the final tree:

| Check | Command | Result |
|-------|---------|--------|
| Sentinel driver path passes | `pytest …::test_doc07_driver_path_pending_purchase_sentinel -q` | pass |
| 12-07 regressions pass | `pytest …::test_doc07_driver_path_release …::test_doc07_release_pending_purchase_group -q` | pass |
| Full output suite | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -q` | `24 passed`, exit 0 |
| Goldens untouched | `git diff --stat -- tests/golden/` | empty |
| ops/audit/CLI/MCP untouched | `git diff --stat -- src/kcs_core/ops.py src/kcs_core/audit.py src/kcs_cli src/kcs_mcp` | empty |
| Build op still uses the predicate | `grep -n draft_blockers src/kcs_core/ops.py` | `3600: blockers = list(culvert_output.draft_blockers(run_dir))` |
| promote_set still demands the token | `grep -n "official_blockers(run_dir, export_id" src/kcs_core/culvert_output.py` | `1306: reasons = official_blockers(run_dir, export_id)` (default `require_token=True`) |

## Next Phase Readiness

- The SC5 / DOC-07 gap from `12-VERIFICATION.md` is closed; re-verification of phase 12 can re-run its own probe against this tree.
- Out of this plan and still open as previously recorded: WR-01..WR-04 from `12-REVIEW`, `op_pending`, EVAL-03, Phase 13.

---

## Self-Check: PASSED

- `12-08-SUMMARY.md` exists on disk
- `src/kcs_core/culvert_output.py` and `tests/test_culvert_output.py` exist on disk
- Commit `9fd93e0` (RED) and `5bc5209` (GREEN) both reachable from HEAD
- `commits:` measured from the plan ledger: `git rev-list --count cc41823..HEAD` = 3 (the two task commits plus this plan-metadata commit; task 3 changed no file and so has no commit of its own)

---

*Phase: 12-reconciliation-and-controlled-outputs*
*Completed: 2026-09-18*
