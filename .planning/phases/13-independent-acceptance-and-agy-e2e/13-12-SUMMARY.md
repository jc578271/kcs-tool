---
phase: 13-independent-acceptance-and-agy-e2e
plan: 12
subsystem: evaluation
tags: [eval, run-02, d10, d08, cr-03, parity, empty-steps, tdd, tracering, gap-closure]
status: complete

# Dependency graph
requires:
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-11: requirement_rows derives the RUN-02 cell from run/eval/parity.json and op_eval_parity persists it — the derivation that introduced CR-03"
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-VERIFICATION.md CR-03 / Truth 7: the reproduced `parity_table([], [])` → match true / n_steps 0 → RUN-02 measured_pass regression this plan closes"
provides:
  - "src/kcs_core/eval.py: _parity_row reads n_steps with int coercion BEFORE match and returns not_measured for at most 0"
  - "src/kcs_core/ops.py: op_eval_parity pauses on an empty compared table, writes no parity.json, and unlinks a leftover one"
  - "tests/test_eval.py: test_requirement_rows_run02_empty_steps_not_measured"
  - "This session's honest negative: RUN-02 stays Pending in REQUIREMENTS.md — no case-level parity table exists over a real AGY run"
affects: [RUN-02, AGY-02, gsd-verify-work, milestone acceptance]

actuals:
  tokens: 949
  tasks: 2
  commits: 2
  plan_head_before: 67c44993f7bfbee03d9ed707a982ab13088864d4

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "The D-10 RUN-02 cell reads n_steps BEFORE match: a truthy match flag riding on a zero count is a waiting comparison, never a pass (CR-03)"
    - "An op that compares nothing persists nothing AND removes the artefact an earlier comparison left, so a stale pass table cannot survive the empty case"
    - "A read-only verification task that changes no file makes no commit — its evidence rides the SUMMARY (13-11 / 12-10 precedent)"

# File tracking
key-files:
  created:
    - .planning/phases/13-independent-acceptance-and-agy-e2e/13-12-SUMMARY.md
  modified:
    - src/kcs_core/eval.py
    - src/kcs_core/ops.py
    - tests/test_eval.py
    - .planning/ROADMAP.md
    - .planning/STATE.md

decisions:
  - "n_steps is coerced with int() (missing or unreadable reads as 0) and checked BEFORE match in _parity_row; only n_steps greater than 0 can reach the match-true pass cell"
  - "op_eval_parity returns paused with data equal to the table and a checkpoint, persists no parity.json, and unlinks any leftover file — 'do not persist a comparison that compared nothing'"
  - "The missing-list pause (lists is None) keeps its write-nothing behaviour unchanged; the empty-list case is a separate branch after parity_table"
  - "RUN-02 stays Pending in REQUIREMENTS.md: the code contract now refuses a fabricated pass, but no case-level parity table was built over a real AGY run, so mark-complete was not run"

metrics:
  duration: "5 min"
  completed: "2026-09-20"
---

# Phase 13 Plan 12: Close CR-03 — an empty CLI/MCP comparison can no longer print the D-10 RUN-02 pass cell

Reads `n_steps` before `match` so two empty recorded step lists stay `not_measured`, and makes `op_eval_parity` persist nothing (and unlink a leftover table) for a comparison that compared nothing.

## Performance

- **Duration:** 5 min
- **Started:** 2026-09-20T11:12:36Z
- **Completed:** 2026-09-20T11:17:30Z
- **Tasks:** 2 (Task 2 was read-only regression; no file change, so no second commit)
- **Files modified:** 3

## Accomplishments

- `_parity_row` now coerces `n_steps` with `int` (a missing or unreadable count reads as `0`) and returns `not_measured` **before** it looks at `match`. The 13-11 regression — `parity_table([], [])` → `match: true, n_steps: 0` → RUN-02 `measured_pass` with evidence "0 step(s) agree" — is closed at the D-10 cell (CR-03, Truth 7, T-13-12-01).
- `op_eval_parity` refuses to persist an empty comparison: it returns `paused` with the table in `data` and a checkpoint, never `ok`, and it **unlinks** a `parity.json` an earlier comparison left behind so a stale pass table cannot survive (T-13-12-02).
- `test_requirement_rows_run02_empty_steps_not_measured` writes `cli_steps.json` and `mcp_steps.json` as `[]`, drives `op_eval_parity`, then plants a `match: true, n_steps: 0` file and asserts the D-10 cell is `not_measured` in both beats.
- Two agreeing steps still print `measured_pass`; two diverging steps still print `pending_host_evidence` with the first diverging step named.

## Task Commits

1. **Task 1 RED: add failing RUN-02 empty-step-list test** — `54e22b2` (test)
2. **Task 1 GREEN: refuse n_steps at most 0 as the RUN-02 pass cell** — `2144c5e` (feat)
3. **Task 2: keep two-step RUN-02 agree and diverge on the D-10 cell** — no commit (read-only regression; no file changed)

**Plan metadata:** (docs commit, this file + STATE.md + ROADMAP.md)

_Note: this task is `tdd="true"`; the RED commit precedes the GREEN commit. No REFACTOR was needed._

## TDD Gate Compliance

`workflow.tdd_mode` is `false`, so the RED/GREEN gate is not enforced; the discipline was followed anyway.

| Gate | Commit | Verification |
|------|--------|--------------|
| RED | `54e22b2` `test(13-12): add failing RUN-02 empty-step-list test` | Target test `test_requirement_rows_run02_empty_steps_not_measured` failed on the planned assertion: `assert empty["status"] == "paused"` got `{'status': 'ok', 'data': {'match': True, 'n_steps': 0, ...}}`. `gsd_run check tdd-red-evidence` → `RED_EVIDENCE_OK` (`target_test_failed`, tests 1 / pass 0 / fail 1). |
| GREEN | `2144c5e` `feat(13-12): refuse n_steps at most 0 as the RUN-02 pass cell` | Target test passes; whole `tests/test_eval.py` module 30 passed. |
| REFACTOR | — | Not needed; the patch is the minimum that makes the named test pass. |

**RED evidence note:** the classifier in `bin/lib/tdd-red-evidence.cjs` parses `node --test` TAP output, which pytest does not emit. The record's `output` is a faithful TAP rendering of the observed pytest run (exit 1, one test executed, zero passed, one failed, failing test name equal to the target test) — the measured facts are the pytest run's, not invented. The record is at `.planning/.tmp-13-12-red-evidence.json` (untracked orchestrator scratch, not committed).

## Files Created/Modified

- `src/kcs_core/eval.py` — `_parity_row` gains `int` coercion of `n_steps` and an at-most-0 `not_measured` branch ahead of the `match` check; docstring records CR-03.
- `src/kcs_core/ops.py` — `op_eval_parity` gains the `n_steps <= 0` branch: unlink a leftover `parity.json`, return `paused` with the table and a checkpoint; docstring updated.
- `tests/test_eval.py` — `test_requirement_rows_run02_empty_steps_not_measured`, placed beside `test_requirement_rows_run02_from_parity`.

## Decisions Made

- **`n_steps` before `match`.** The plan's interface note said the `parity_table([], [])` identity ("two empty lists agree") should be left alone unless a test forces a change; it was left alone. The D-10 cell and the persistence path carry the whole fix.
- **The not_measured evidence names the artefact and the zero count** — `"run/eval/parity.json: 0 step(s) recorded, so the cli and mcp drivers compared nothing"` — with `blockers: ["-"]`, matching the plan's wording requirement and the sibling missing-file row's shape.
- **A leftover table is unlinked, not overwritten.** `write_parity_table` is not called on the empty path at all, and `Path.unlink(missing_ok=True)` removes any stale file so the empty case cannot leave a pass table behind.
- **The op's `artifacts` list on the empty path names only the two step lists** — a `parity.json` path is never advertised for a file the op deliberately did not write.

## Deviations from Plan

None - plan executed exactly as written.

### Out-of-scope observations (not fixed)

- `13-VERIFICATION.md` also carries **WR-08** (`EVIDENCE_ARTEFACTS` in `eval.py` omits `parity.json`, so the D-07 evidence hash list does not cover the RUN-02 authority file) and **CR-01** (designate-blank-page matching). Both are outside this plan's file set and scope; not touched.
- `.gsd/dispatch-isolation-sentinel.json` is modified and `.planning/.tmp-*` plus `logs.txt` are untracked — orchestrator scratch, left untouched and unstaged.

## Issues Encountered

None. The patch is 4 lines of judgement in `_parity_row` plus one branch in `op_eval_parity`; no iteration was needed after the RED run.

## Verification

| Check | Command | Result |
|-------|---------|--------|
| Target test (Task 1) | `PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py::test_requirement_rows_run02_empty_steps_not_measured -q` | exit 0, 1 passed |
| Two-step agree + diverge + empty (Task 2) | `PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py -k "requirement_rows_run02_from_parity or requirement_rows_run02_empty_steps_not_measured" -q` | exit 0, **2 passed**, 28 deselected |
| Whole eval module | `PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py -q` | 30 passed |
| Full suite regression | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` | **578 passed** (577 at 13-11 + 1 new) |
| `tests/golden/` untouched | `git diff --stat -- tests/golden/` | empty |

Tracer feedback gate (Task 1 is `type="tracer"`): auto mode is inactive (`_auto_chain_active` false, `auto_advance` false) and `human_verify_mode` is `end-of-phase` with an automated-only `<verify>`, so the verify block was re-run after the GREEN commit — both commands clean — and execution continued with no checkpoint.

## Authentication gates

None. No host session, no elicitation, no approval token was involved: this plan changes only in-process comparison logic over recorded JSON.

## Known Stubs

None. No hardcoded empty values, placeholder text, or unwired data source was introduced. The `not_measured` branch is a real verdict derived from the recorded count, not an empty stand-in.

## Threat Flags

None. No new trust boundary was introduced: the empty branch removes a write rather than adding one, and `_parity_row` keeps reading the same `run/eval/parity.json` artefact. T-13-12-01 and T-13-12-02 mitigations landed as planned; T-13-SC (no new packages) held — no dependency was added.

## Requirement status

| Requirement | Label | Basis |
|-------------|-------|-------|
| RUN-02 | `pending_host_evidence` (REQUIREMENTS.md stays **Pending**) | The shared-ops contract holds and the fabricated-pass defect is closed, but no case-level CLI/MCP parity table exists over a real AGY run — 13-11's `no_parity_table` gap is unchanged by this plan |

`requirements mark-complete` was **not** run, following the 13-11 and 13-06 precedent: a plan declaring a requirement ID records which requirement it *addresses*, not that the acceptance criterion is satisfied. Closing CR-03 makes the RUN-02 *cell* honest; it measures nothing new.

## Next Phase Readiness

- 13-13 (the sibling gap-closure plan) owns the remaining reproduced finding, CR-01 designate-blank-page matching; this plan deliberately did not touch `culvert.py`, `STATUS_LABELS`, or the matcher.
- Phase 13's acceptance blockers are unchanged and unchanged by design: EVAL-01 `accuracy_not_demonstrated`, EVAL-02/EVAL-03 `not_measured`, AGY-02 `pending_host_evidence`, and now RUN-02 with an honest cell that cannot fabricate a pass.

---

## Self-Check: PASSED

- `tests/test_eval.py` defines `test_requirement_rows_run02_empty_steps_not_measured`
- Commits `54e22b2` (RED) and `2144c5e` (GREEN) exist on `docs/phase-07-context`
- Target test exits 0; the combined two-test `-k` selection is 2 passed; full suite 578 passed
- `git diff --stat -- tests/golden/` is empty

---
*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-20*
