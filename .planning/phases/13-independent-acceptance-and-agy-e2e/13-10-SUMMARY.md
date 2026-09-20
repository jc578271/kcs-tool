---
phase: 13-independent-acceptance-and-agy-e2e
plan: 10
subsystem: testing
tags: [eval, acceptance, eval-03, d10, d15, carry-04, culvert, not-measured, still-blocked, evidence, checkpoint-human-action]

# Dependency graph
requires:
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-04: unresolved_critical(run_dir, export_id) — the three-leg EVAL-03 predicate at src/kcs_core/eval.py:1528, plus the culvert_release token check"
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "the two-step close-then-release surface: kcs culvert --reference-verify / --output-build / --output-export / --output-release, and culvert_reconcile.verify_reference"
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-07 evidence/AGY-vector.md section 6 — the prior not_measured EVAL-03 cell, kept as history and NOT inherited as this run's measurement"
provides:
  - "evidence/EVAL-03-official.md: the engineer's verbatim still-blocked answer, the re-verified direct facts, the D-10 EVAL-03 row as not_measured, and the unresolved_critical no-export-id payload"
  - "a recorded, honest negative for EVAL-03 that keeps the requirement Pending rather than manufacturing a closed reference"
affects: [EVAL-03, gsd-verify-work, milestone acceptance]

actuals:
  tokens: 1471
  tasks: 3
  commits: 3
  plan_head_before: a53f8a221f4eb0b0b0e60a37db39d2345a777516

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "A blocking-human checkpoint's negative answer is written as the RESULT of the plan, on the engineer's explicit instruction, and is labelled not_measured rather than worked around"
    - "The prior plan's identical cell (13-07 section 6) is cited as history and explicitly disclaimed as this run's measurement, so an unchanged label cannot masquerade as a fresh one"
    - "An absent line-level verify_reference quote is stated as absent-by-fact (no closed set exists) rather than skipped-by-convenience, and no totals-only substitute is offered"
    - "The still-blocked facts are re-derived at resume rather than inherited from the prior run's read-only reconnaissance"

key-files:
  created:
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-03-official.md
  modified: []

key-decisions:
  - "EVAL-03 stays `not_measured`, never `preparing`: `preparing` would require a named run with an unclosed reference set, and no run was named, so there is no partially-closed set to call preparing either"
  - "`still-blocked` was written on the engineer's explicit instruction. The closed OFFICIAL set is a user/CARRY-04 fact the plan cannot invent (its own flagged assumption), so on the executor's own initiative this label would not have been legitimate"
  - "No KM122 conflict digits were invented (C30 1043.150/886.076/346.055, đá dăm 83.190/83.20, C25 one/both ends), no partial reference was closed, `--output-release` was never called and no release token was minted (T-13-10-02, T-13-10-03)"
  - "`kcs culvert --reference-verify` was NOT called: there is no closed set to verify against, so calling it would have had nothing to verify and the plan prohibits it — the line-level authority is absent by fact, not skipped"
  - "`requirements mark-complete` was NOT run. REQUIREMENTS.md line 86 stays `- [ ] **EVAL-03**` and the traceability row at line 188 stays `Pending`. ROADMAP SC3 has no honest-negative escape clause, so this label is required and is explicitly NOT a pass"
  - "The three Task 3 mechanism tests were re-run unchanged and needed no edit; the evidence file is the EVAL-03 measurement, and the pytest names are never cited as Complete"

patterns-established:
  - "Honest-negative evidence shape: the verbatim resume signal first, then who owns the label and why writing it was legitimate here, then a re-derived fact table, then the D-10 row and predicate payload, then the explicit non-pass statement"
  - "An executor forbidden from minting a token records that the token was not minted as a positive claim, so the absence is auditable rather than assumed"

requirements-completed: [EVAL-03]

coverage:
  - id: D1
    description: "The engineer's still-blocked answer is quoted verbatim and the blocking-human branch is executed as written, with the label owned by the engineer rather than by the executor"
    requirement: EVAL-03
    verification:
      - kind: automated_ui
        ref: "PLAN 13-10 Task 1 `<verify><automated>` (UTF-8 read + still-blocked-or-run-path guard) — exit 0"
        status: pass
      - kind: other
        ref: "human-check: the engineer typed still-blocked and confirmed no new release token was minted during the pause"
        status: pass
    human_judgment: false
  - id: D2
    description: "The D-10 EVAL-03 row is recorded as not_measured with the unresolved_critical payload quoted on its no-export-id branch, and the three legs are tabulated with leg 3 failing and legs 1-2 unreached"
    requirement: EVAL-03
    verification:
      - kind: automated_ui
        ref: "PLAN 13-10 Task 2 `<verify><automated>` (EVAL-03 present + a closed-set label) — exit 0"
        status: pass
      - kind: integration
        ref: "PYTHONUTF8=1 uv run python -c \"from kcs_core.eval import unresolved_critical; ...\" -> {ok: false, status: not_measured, export_id: null}"
        status: pass
      - kind: other
        ref: "the D-10 row quoted verbatim from runs/20260920-153650-eval-13-09-no-holdout/eval/report.md line 12"
        status: pass
    human_judgment: false
  - id: D3
    description: "The existing 13-04 and Phase 12 mechanism tests still pass with no test edits, no second predicate, no xfail and an untouched tests/golden/"
    requirement: EVAL-03
    verification:
      - kind: integration
        ref: "pytest -q tests/test_eval.py -k unresolved_predicate — 2 passed, 24 deselected, exit 0"
        status: pass
      - kind: integration
        ref: "pytest -q tests/test_culvert_reconcile.py -k 'reference or not_filename_authority' -x — 5 passed, 10 deselected, exit 0"
        status: pass
      - kind: integration
        ref: "git diff --stat -- tests/golden/ — empty, exit 0"
        status: pass
    human_judgment: false
  - id: D4
    description: "The honesty contract itself: no KM122 conflict digit was invented, no partial reference was closed, no release token was minted, no totals-only agreement was offered as line-level authority, and not_measured was not presented as an acceptance pass"
    verification: []
    human_judgment: true
    rationale: "This is the judgment-tier content of the plan's five prohibitions. The tool side is proven by D1-D3 (no --output-release, no --reference-verify, no reference.json, unresolved_critical ok=false, REQUIREMENTS.md untouched), but that a milestone reader will correctly read not_measured as EVAL-03 still OPEN, and that the same label carried over from 13-07 is history rather than a second measurement, is a human reading of the evidence file."

duration: 6 min
completed: 2026-09-20
status: complete
---

# Phase 13 Plan 10: EVAL-03 Official Set or Honest still-blocked Summary

**The engineer answered `still-blocked`, and that answer is the result: EVAL-03 is recorded `not_measured` with the D-10 row and the three-leg predicate payload quoted, REQUIREMENTS.md stays Pending, and nothing was invented to turn a waiting label into a pass**

## Performance

- **Duration:** 6 min (continuation session — the blocking-human pause and the 13-10 dispatch are excluded)
- **Started:** 2026-09-20
- **Completed:** 2026-09-20
- **Tasks:** 3 (Task 1 the resumed checkpoint, Tasks 2-3 auto)
- **Files modified:** 1 created (evidence Markdown), 0 production files — `git diff --name-only a53f8a2..HEAD -- src tests` is empty

## Accomplishments

- **The engineer's `still-blocked` answer is recorded verbatim and the blocking-human branch was executed as written.** `evidence/EVAL-03-official.md` quotes the full resume signal, including the second half of the `resume-signal` contract: **no new release token was minted during the pause**. The file names who owns the label and why writing it here was legitimate: the closed OFFICIAL set is a user/CARRY-04 fact, and the plan's own flagged assumptions say the executor cannot invent it.
- **The still-blocked facts were re-derived at resume, not inherited.** Five read-only checks were re-run and all five confirm the prior reconnaissance: no `run/culvert/` directory in any of the 12 run dirs; no `reference.json` under `runs/` (it exists only under `tests/`); no `staging/` anywhere; no `culvert_release` row in any `runs/*/approvals.json` (the only textual matches are D-10 report lines in two `eval/` report files); `unresolved_critical` still present at `src/kcs_core/eval.py:1528`.
- **The D-10 EVAL-03 row is `not_measured`, quoted rather than summarised.** The row is taken verbatim from `runs/20260920-153650-eval-13-09-no-holdout/eval/report.md` line 12. `preparing` was deliberately **not** chosen: it would require a named-but-unclosed run, and no run was named.
- **The `unresolved_critical` payload is quoted from a real call on the branch that applies.** With no `export_id`, the predicate returns `{ok: false, status: "not_measured", export_id: null, blockers: ["no released export set: …"], evidence: "no culvert_release decision names an export id"}`. The three legs are tabulated: leg 1 (`verify_reference` closed) and leg 2 (`official_blockers` empty) are **unreached** because no set exists; leg 3 (the `culvert_release` token hashing the staged set) **fails** because no ledger carries the row. `ok` is false for the correct reason.
- **No line-level `verify_reference` quote appears, and that absence is stated as absence-by-fact.** The file says explicitly that a matching total is *not* offered in its place, and that no total is claimed anywhere in the file (T-13-10-01).
- **`not_measured` is labelled as `not_measured`, not as a pass.** The file states that REQUIREMENTS.md line 86 keeps `- [ ] **EVAL-03**` unchecked and the traceability row at line 188 keeps `Pending`; that `requirements mark-complete` was not run; and that **ROADMAP SC3 has no honest-negative escape clause, so this label is required and is explicitly not a pass** (T-13-10-03).
- **The 13-07 cell is cited as history, not reused as this run's measurement.** The file says so outright, as the plan requires.
- **The Task 3 mechanism tests still pass with zero test edits.** `tests/test_eval.py -k unresolved_predicate` → 2 passed, 24 deselected; `tests/test_culvert_reconcile.py -k "reference or not_filename_authority" -x` → 5 passed, 10 deselected; `git diff --stat -- tests/golden/` empty. No second predicate was added and nothing was xfailed.

## Task Commits

Each task was committed atomically (this plan produces an evidence document, not code — one commit per writing task, no RED/GREEN cycle):

1. **Task 1: Name a closed OFFICIAL run or `still-blocked`** — `61540e3` (docs)
2. **Task 2: Quote line-level `verify_reference` and `unresolved_critical`** — `e9c650c` (docs)
3. **Task 3: Keep the 13-04 EVAL-03 predicate tests green** — no commit; verification-only task, see below

**Plan metadata:** recorded with this SUMMARY (docs commit)

_Note: no code task existed in this plan, so there is no TDD cycle to report and `ruff` was never invoked — `src/` and `tests/` are untouched._

## Files Created/Modified

- `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-03-official.md` (created) — the engineer's verbatim `still-blocked` answer, the label-ownership note, the five re-verified direct facts, the D-10 EVAL-03 `not_measured` row, the quoted `unresolved_critical` no-export-id payload, the three-leg state table, the absence-of-`verify_reference` note, the D-10 label-discipline table, and the consequence section
- No other file. `runs/` is gitignored and no run artefact was written by this plan.

## Decisions Made

- **`not_measured`, not `preparing`.** `preparing` is the label for a *named* run whose reference set is not yet closed. No run was named, so no partially-closed set exists and `not_measured` is the only honest value. The file records this distinction explicitly so a later reader cannot mistake the branch taken.
- **`still-blocked` was written on the engineer's instruction, and the file says so.** The plan's flagged assumption is that CARRY-04 KM122 conflicts remain a user fact. Writing the negative label on the executor's own initiative would have been an unowned decision; writing it on an explicit instruction is the correct execution of this plan's blocking-human branch.
- **The predicate was quoted on its no-export-id branch rather than skipped.** Task 2 conditions the `verify_reference` envelope on a named run, but the `unresolved_critical` payload is quotable either way — and it is the exact branch the D-10 report derives its cell from. Quoting it turns "we did not measure" into an auditable artefact.
- **`REQUIREMENTS.md` was left untouched.** The `requirements:` frontmatter still lists EVAL-03 and is copied verbatim into `requirements-completed` above, because that field records what the plan *declares*, not what is satisfied — the same distinction 13-03, 13-04, 13-06 and 13-09 drew. EVAL-03 stays **Pending**.

## Deviations from Plan

### Auto-fixed Issues

None. No Rule 1, 2 or 3 deviation occurred: the plan's still-blocked branch was fully executable as written, no bug surfaced, no blocking issue appeared, and no critical functionality was missing.

### Deliberate non-action recorded as a deviation-shaped decision

**1. [Rule-4-shaped — not taken] The generic close-out step would have claimed an unmeasured pass**

- **Found during:** close-out (before writing this SUMMARY)
- **Issue:** the standard `update_requirements` step would mark EVAL-03 Complete in REQUIREMENTS.md for this plan's `requirements:` frontmatter. That contradicts the plan's explicit prohibition ("MUST NOT treat `not_measured` or `preparing` as EVAL-03 Complete in REQUIREMENTS.md") and would report a threshold result no run produced.
- **Fix:** `requirements mark-complete` was **not** run. This is the plan's own instruction rather than a judgment call this executor made, so it is recorded here for auditability, not counted as a deviation. No architectural decision was needed and none was requested.
- **Files modified:** none — the absence of a change is the fix.
- **Verification:** `git status --short -- .planning/REQUIREMENTS.md` is empty; line 86 still reads `- [ ] **EVAL-03**` and line 188 still reads `Pending`.
- **Committed in:** n/a (deliberate non-action, recorded in `key-decisions` and in the evidence file)

---

**Total deviations:** 0 auto-fixed. **Impact on plan:** none. The plan was executable exactly as written; the only unusual step is the plan's own prohibition against the generic close-out, which was honoured.

## Issues Encountered

- **Task 3 produced no commit, because it produces no diff.** Task 3's instruction is to *re-run* existing tests with "do not add a second predicate. Do not xfail." All three of its `<verify><automated>` checks exit 0, `tests/golden/` is untouched, and `tests/test_eval.py` / `tests/test_culvert_reconcile.py` are byte-identical to their pre-plan state. An empty commit for a verification-only task would add noise without adding a fact, so the results are recorded here and in `coverage.D3` instead. This is a deliberate departure from one-commit-per-task, not a skipped task: every acceptance criterion of Task 3 was executed and passed.
- **The evidence file needed a two-part split across Task 1 and Task 2.** Task 1's action names the file it creates and its verify only requires `still-blocked` to be present; Task 2's action is to "read EVAL-03-official.md" and append the D-10 row. The file was therefore written in two stages so each task's verify is meaningful on its own, rather than writing the whole document under Task 1 and leaving Task 2 with nothing to append.
- **`unresolved_critical` was called with `('runs', None)`, not with a real run directory.** That is intentional and safe: the function returns its `not_measured` payload *before* touching the filesystem when `export_id` is falsy, so this is a pure read-only call on the branch that applies. No run-scoped artefact was read or written.
- **Pre-existing untracked planning scratch files** (`.planning/.tmp-*.txt|json`, `.planning/milestone.lock`, `logs.txt`) and a modified `.gsd/dispatch-isolation-sentinel.json` were present before this plan and were left alone — out of scope, not created by these tasks, and not staged in either commit.

## User Setup Required

One human step was required and was completed at the Task 1 checkpoint: naming a closed-and-released run, or typing `still-blocked`. The engineer typed `still-blocked` and confirmed no new release token was minted during the pause. No package, no Excel session and no host configuration was needed.

## Known Stubs

None. No placeholder value, no hardcoded empty value flowing to a rendered result, no skipped test and no unrun `<verify>`: both writing tasks and all three Task 3 checks were executed and passed. The `not_measured` status is not a stub — it is the recorded fact of an unblocked human dependency, derived from the predicate's own output rather than from an unwired data source.

## Threat Flags

None - no new network endpoint, auth path, file-access pattern or schema at a trust boundary. This plan created one Markdown evidence file under `.planning/` and wrote no run artefact, no production code and no test change. All three named mitigations hold: T-13-10-01 (a totals-only agreement was never offered and no number is claimed in the file — line-level authority is absent by fact and stated as such), T-13-10-02 (no `--output-release`, so no release token or reviewer identity was minted or invented), T-13-10-03 (the blocking-human checkpoint was honoured and the waiting label was not turned into Complete). T-13-SC holds trivially: no package was installed and no production `src/` was edited.

## Next Phase Readiness

- **EVAL-03 remains open by design, and exactly one thing unblocks it:** a closed `run/culvert/reference.json` plus a current `culvert_release` decision naming a staged `export_id`. Nothing in this plan can produce either — the first needs CARRY-04's KM122 conflicts resolved by the engineer, the second needs a reviewer identity pressing the Phase 12 two-step.
- **Once such a run exists, this plan's Task 2 text is the recipe:** `kcs culvert --run RUN --reference-verify` for the line-level envelope, then `unresolved_critical(run_dir, export_id)` and `kcs eval --run RUN --report` for the D-10 table. No new code is required — 13-04 and Phase 12 already own every step.
- **Blocker carried forward, unchanged:** CARRY-04 KM122 conflicts stay unresolved; EVAL-03 stays `not_measured`; milestone acceptance stays open. ROADMAP SC3 has no honest-negative escape clause, and this plan does not pretend otherwise.
- **EVAL-01, EVAL-02, AGY-02 and RUN-02 are unaffected** — still `accuracy_not_demonstrated` / `not_measured`, and nothing here touches the hold-out, host-log or parity paths.

---

*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-20*

## Self-Check: PASSED

- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-03-official.md`
- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/13-10-SUMMARY.md`
- FOUND: `61540e3` (Task 1), `e9c650c` (Task 2)
- Task verifies re-run: Task 1 guard exit 0; Task 2 guard exit 0; Task 3 check 1 exit 0 (2 passed), check 2 exit 0 (5 passed), check 3 empty diff exit 0
- Acceptance criteria re-run: EVAL-03-official.md is UTF-8 and contains the standalone `still-blocked` token plus the verbatim reply; it contains `EVAL-03` and the `not_measured` label; `git diff --name-only a53f8a2..HEAD -- src tests` is empty; `git diff --stat -- tests/golden/` is empty
- Plan `<verification>` re-run: the evidence file exists with a D-10 label; both pytest filters pass; `src/` and `EVAL-02-report.md` unchanged; `REQUIREMENTS.md` line 86 still `- [ ] **EVAL-03**` and line 188 still `Pending` — `still-blocked` did not flip EVAL-03 Complete
- Token guard re-run: no `runs/*/approvals.json` carries a `culvert_release` row, and no `culvert/reference.json` exists — no release was minted and no reference was closed by this plan
- `actuals.commits: 3` measured from the persisted ledger base `a53f8a221f4eb0b0b0e60a37db39d2345a777516` (`git rev-list --count a53f8a2..HEAD` = 2 task commits `61540e3`/`e9c650c` + the SUMMARY/STATE/ROADMAP metadata commit); Task 3 is verification-only and contributes none
- `actuals.tokens: 1471` = chars/4 over the realized diff (`git diff a53f8a2..HEAD -- .planning` = 5885 chars)
