---
phase: 12-reconciliation-and-controlled-outputs
plan: 09
subsystem: outputs
tags: [culvert, draft-gate, official-release, purchase, rule-table, pytest]

# Dependency graph
requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "12-08 _purchase_unsettled (pending/status reasons) and the draft_blockers / official_blockers pair this plan extends"
provides:
  - "_purchase_unsettled(purchase, current_table): persisted ok purchase rows are cross-checked against the currently-approved PURCHASE_DECISION_FIELDS"
  - "draft_blockers and official_blockers both thread the approved_rule(run_dir, 'purchase') payload into the shared helper"
  - "test_doc07_driver_path_stale_purchase_rule: compute under a full p1, re-approve one decision field, never recompute, stay DRAFT and cannot promote"
affects: [gsd-verify-work, DOC-07]

actuals:
  tokens: 2972
  tasks: 3
  commits: 3
  plan_head_before: 2bd3350474adf71de7d0bf5abccf9c166441bcb2

tech-stack:
  added: []
  patterns:
    - "A persisted artefact is settled only against the CURRENT approval it claims to rest on — not against its own internal flags"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert_output.py
    - tests/test_culvert_output.py

key-decisions:
  - "The helper takes the currently-approved table as an argument instead of re-deriving it: the caller already fetches it through the read-only `approved_rule`, so a read-only predicate never goes through the takeoff writer that would lock run.json (D-08)"
  - "`PURCHASE_DECISION_FIELDS` is imported function-locally from culvert_reconcile rather than copied as a second tuple in culvert_output — one list, so a proposal row shape and the reader that checks it cannot drift (D-08)"
  - "When `current_table` is None the field loop is skipped entirely: `official_blockers` already emits its own is-None sentence, and the 12-08 pending/status reasons must not be duplicated or reworded (D-14)"
  - "The two planted p1 dicts in `_driver_run` / `_releasable_run` were widened to the decision fields `_purchase_ok` writes, so the settled 12-07 driver path still string-compares equal and no 12-07 contract was inverted (D-14, D-15)"
  - "`ops.py` untouched: op_culvert_output_build already takes its draft flag from draft_blockers, and promote_set already calls official_blockers(run_dir, export_id) with the default token requirement — fixing the predicate is the whole fix (D-15, D-16)"

patterns-established:
  - "Superseded-rule gate: a table computed under a rule that has since been re-approved reads as unsettled, because the artefact itself carries no binding to the rule version it used"

requirements-completed: [DOC-07]

coverage:
  - id: D1
    description: "A purchase table computed under a purchase rule that has since been re-approved with a different decision field keeps the whole culvert output set DRAFT and blocks OFFICIAL through the shared op path"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_driver_path_stale_purchase_rule"
        status: pass
    human_judgment: false
  - id: D2
    description: "The settled 12-07 driver path still reaches OFFICIAL — the stricter compare introduced no deadlock"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_driver_path_release"
        status: pass
    human_judgment: false
  - id: D3
    description: "The 12-08 pending/status sentinel still pauses the release (no-rule table and a pending group inside rows)"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_driver_path_pending_purchase_sentinel"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_release_pending_purchase_group"
        status: pass
    human_judgment: false

duration: 4 min
completed: 2026-09-18
status: complete
---

# Phase 12 Plan 09: Stale Purchase-Rule DRAFT Gate Summary

**A purchase table computed under a purchase rule that has since been re-approved with a different decision field is now read as unsettled: `draft_blockers` and `official_blockers` cross-check every persisted `ok` row against the table approved NOW via the shared `_purchase_unsettled` helper, so the workbook stays DRAFT and the whole set cannot be promoted OFFICIAL.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-09-18T15:52:20Z
- **Completed:** 2026-09-18T15:57:00Z
- **Tasks:** 3 (2 committed; task 3 is verification-only and produced no diff)
- **Files modified:** 2 (+238 / −17)

## Accomplishments

- Closed the remaining 12-VERIFICATION SC5 / DOC-07 **CR-02** gap. `_purchase_unsettled` no longer settles from the purchase artefact alone: when the caller supplies the approved purchase rule table, every persisted `ok` row is looked up by `rule_id` in `current_table["rules"]` and each `PURCHASE_DECISION_FIELDS` value is compared as a string. A rule that is absent from the current table, or a single disagreeing field, appends a named recompute reason (DOC-05, D-07, D-08).
- Both public predicates thread that payload: `draft_blockers` binds `approved_rule(run_dir, "purchase")` (the read-only fetch that joins the stored table directly and never locks `run.json`) and passes it in; `official_blockers` binds the same payload once, keeps its existing is-None sentence, and passes it to the helper. `require_token` stays `True` by default and the `require_token` tail is unchanged (D-14, D-15).
- Added `test_doc07_driver_path_stale_purchase_rule` — the live 12-VERIFICATION CR-02 probe as a permanent regression: `compute_purchase` under a FULL p1 (all six decision fields grounded, so the row is `ok` with `waste_pct 10` and `purchase_qty 2`), then re-propose + re-approve the *same* `rule_id` with `waste_pct 0` and **no recompute**; `purchase.json` still holds `10`; the build is `paused` with `draft: True` and a `purchase-DRAFT.xlsx` stem; after host-faked PDFs are recorded with the build envelope's own draft flag, the release op stays `paused`, writes no accepted `export.json` and no `culvert_release` row.
- Kept the neighbouring contracts intact: the settled `_purchase_ok` driver path (`test_doc07_driver_path_release`) still reaches OFFICIAL, the 12-08 sentinel (`test_doc07_driver_path_pending_purchase_sentinel`) still pauses on the no-rule pending set, and a pending group inside `rows` (`test_doc07_release_pending_purchase_group`) still pauses on the original wording.

## Task Commits

Each task was committed atomically:

1. **Task 1: End-to-end stale purchase rule — failing driver-path test** — `5f2d465` (test)
2. **Task 2: Helper cross-checks ok rows against the current purchase rule table** — `eac6e19` (feat)
3. **Task 3: Keep 12-07/12-08 regression and golden empty** — no commit (verification-only; no file changed)

**Plan metadata:** (this commit) — docs: complete 12-09 plan

_Note: TDD tasks produce a `test(...)` RED commit then a `feat(...)` GREEN commit — both present and in that order._

## TDD Gate Compliance

| Gate | Commit | Evidence |
|------|--------|----------|
| RED | `5f2d465` `test(12-09):` | Target test collected (1 test, exit 0). The plan's own wrapper (`raise SystemExit(0 if r.returncode == 1 else 1)`) exited 0, i.e. pytest returncode 1 with the NAMED target test failing on its own assertion — not a fixture/load crash. Failure was at the build step: `AssertionError: {'status': 'ok', 'data': {'draft': False, 'blockers': []}, ...} / assert 'ok' == 'paused'` — the exact CR-02 hole (the helper settled from the artefact alone and saw `status: ok`, `pending: []`). |
| GREEN | `eac6e19` `feat(12-09):` | Same test passes; the seven tests in the task-2 `<verify>` pass 7/7. |
| REFACTOR | — | Not needed; no commit. |

`gsd_run check tdd-red-evidence` was **not** used: its classifier (`bin/lib/tdd-red-evidence.cjs`) parses only `node --test` TAP (`# tests/# fail`, `not ok N - <name>`), so a pytest record classifies `zero_tests_discovered` → `INVALID_RED` from a tool mismatch, not from a real RED failure. `workflow.tdd_mode` is `false` in `.planning/config.json` and the orchestrator did not pass `TDD_MODE`, so the gate is inactive; the plan's `<verify>` block is the authoritative evidence and was run verbatim.

## Tracer Feedback Gate

Task 1 is `type="tracer"`. Evaluated before expansion, per the precedence chain: the task carries no `gate="blocking-human"`; auto mode is inactive (`auto_advance` and `_auto_chain_active` both `false`); `human_verify_mode: end-of-phase` and the tracer `<verify>` carries only `<automated>` → re-run the verify; pass → continue, no checkpoint. The verify passed (RED confirmed, wrapper exit 0), so Task 2 was allowed to expand. The RED-expecting verify is a one-shot precondition by construction — it correctly flips after GREEN — so it is not re-run post-fix.

## Files Created/Modified

- `src/kcs_core/culvert_output.py` — `_purchase_unsettled` gained a second parameter (`current_table: dict | None`) and the ok-row cross-check block; `draft_blockers` passes `approved_rule(run_dir, "purchase")`; `official_blockers` binds `purchase_table = approved_rule(run_dir, "purchase")` and passes it after keeping its is-None reason. `reference_blockers`, `approved_rule`, `release_token_current`, `promote_set` (still `official_blockers(run_dir, export_id)` with the default token requirement), the 12-08 pending/status wording, `require_token` and its tail are unchanged.
- `tests/test_culvert_output.py` — added `test_doc07_driver_path_stale_purchase_rule` (+170 lines); widened the two planted purchase `p1` dicts in `_driver_run` and `_releasable_run` to carry the same `PURCHASE_DECISION_FIELDS` values `_purchase_ok` writes. All `kcs_core` imports stay inside the test body; `_purchase_ok` and the Excel export op are never called by the new test; `_rows_run`, `_staging_set`, `_token`, `_releasable_run` (other than the planted rule), `_driver_run` (other than the planted rule) and the sentinel body were not rewritten.

## Decisions Made

- **The callers fetch, the helper compares.** `_purchase_unsettled(purchase, current_table)` takes the table as an argument rather than calling `approved_rule` itself, so the helper stays a pure reason function and both predicates can share one read-only fetch (D-08, D-16).
- **One field list, imported where it is used.** `PURCHASE_DECISION_FIELDS` is imported function-locally from `kcs_core.culvert_reconcile` instead of restated as a second tuple in `culvert_output`; a restated list is exactly how the proposal shape and its reader drift apart.
- **`None` means "no current table", not "no reason".** When `approved_rule` returns `None` the field loop is skipped and the pre-existing sentences stand: `official_blockers`' own is-None reason, and the 12-08 file-status / pending-group reasons. Nothing was duplicated or reworded, so no 12-07 or 12-08 assertion had to be inverted.
- **The settled fixture moved with the compare.** Widening the two planted `p1` dicts was mandatory, not cosmetic: a strict `PURCHASE_DECISION_FIELDS` compare against a three-key rule would have marked the settled 12-07 driver path unsettled and deadlocked it (D-14, D-15).
- **The comparison is on strings, not digits.** `str(row.get(field) or "")` vs `str(rule.get(field) or "")` — so `waste_pct 10` vs `0` disagrees even though both round to the same `purchase_qty 2`. The hole was the field disagreement, not a changed number (D-08).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- **Task 3 produced no commit.** Its `<action>` is "Run the full output suite. Do not edit src/ in this task." — the suite was green after task 2, so no file changed and there is nothing to commit. The plan's `<verify>` and `<acceptance_criteria>` evidence is recorded here instead.
- **Pre-existing Excel COM faulthandler dump (out of scope).** `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -q` prints a `Windows fatal exception: code 0x80010108` faulthandler traceback from `test_host_probe_oddheader_a3_print_area` (the real `office.export_pdf` COM call). The suite still reports `25 passed` and exits 0. This is the pre-existing `requires_excel` host probe against this machine's Excel instance, untouched by this plan (no `office.py` / probe change), and is not a plan deviation.
- **No stub was introduced.** No placeholder, no empty-value-to-UI path, no skipped test, and no `<verify>` went unrun.

## User Setup Required

None - no external service configuration required. No new package was added (threat register `T-12-SC`: no installs this plan).

## Verification

Plan-level `<verification>` results, all on the final tree:

| Check | Command | Result |
|-------|---------|--------|
| Stale-rule driver path passes | `pytest …::test_doc07_driver_path_stale_purchase_rule -q` | pass |
| 12-07 / 12-08 regressions pass | `pytest …::test_doc07_driver_path_release …::test_doc07_driver_path_pending_purchase_sentinel …::test_doc07_release_pending_purchase_group -q` | pass |
| Full output suite | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -q` | `25 passed`, exit 0 |
| Whole project suite (blast-radius check on the shared module) | `PYTHONUTF8=1 uv run python -m pytest tests/ -q` | `520 passed`, exit 0 |
| Goldens untouched | `git diff --stat -- tests/golden/` | empty |
| ops/audit/CLI/MCP/reconcile/takeoff untouched | `git diff --stat -- src/kcs_core/ops.py src/kcs_core/audit.py src/kcs_cli src/kcs_mcp src/kcs_core/culvert_reconcile.py src/kcs_core/takeoff.py` | empty |
| Build op still uses the predicate | `grep -n draft_blockers src/kcs_core/ops.py` | `3600: blockers = list(culvert_output.draft_blockers(run_dir))` |
| promote_set still demands the token | `grep -n "official_blockers(run_dir, export_id)" src/kcs_core/culvert_output.py` | `1339: reasons = official_blockers(run_dir, export_id)` (default `require_token=True`) |
| Helper signature carries the current table | `grep -n "def _purchase_unsettled" src/kcs_core/culvert_output.py` | `1097: def _purchase_unsettled(purchase: dict, current_table: dict \| None) -> list[str]:` |

## Next Phase Readiness

- The SC5 / DOC-07 **CR-02** gap from `12-VERIFICATION.md` is closed; re-verification of phase 12 can re-run its own probe against this tree.
- Out of this plan and still open as previously recorded: WR-01..WR-05 and IN-01..IN-04 from `12-REVIEW`, `op_pending`, EVAL-03, Phase 13.

---

## Self-Check: PASSED

- `12-09-SUMMARY.md` exists on disk
- `src/kcs_core/culvert_output.py` and `tests/test_culvert_output.py` exist on disk
- Commit `5f2d465` (RED) and `eac6e19` (GREEN) both reachable from HEAD
- `commits:` measured from the plan ledger: `git rev-list --count 2bd3350..HEAD` = 3 (the RED and GREEN task commits plus this plan-metadata commit; task 3 changed no file and so has no commit of its own)

---

*Phase: 12-reconciliation-and-controlled-outputs*
*Completed: 2026-09-18*
