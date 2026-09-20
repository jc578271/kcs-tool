---
phase: 13-independent-acceptance-and-agy-e2e
plan: 09
subsystem: testing
tags: [eval, acceptance, d01, d10, hold-out, none, accuracy-not-demonstrated, not-measured, evidence, cli, checkpoint-human-action]

# Dependency graph
requires:
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-01: prepare_catalog/op_eval_catalog and the D-10 closed label set; 13-02: designate/gold-sheet/lock; 13-03: score + scores.json; 13-04: write_report + the derived D-10 Status cells; 13-08: score() matches real extractor ids and reads only designated hold-out paths"
  - phase: 09-vector-pdf-and-xlsx-evidence
    provides: "eval/HOLD-OUT-PLAN.md and eval/DEV-SET.md — the authority that no independent hold-out exists and that KM122 is development-only"
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-06: the prior D-01 none, kept as history only and not inherited"
provides:
  - "evidence/D-01-sources.md: this plan's verbatim `done none`, the standalone none decision, and the 13-06 none as a prior-answer history line"
  - "evidence/EVAL-01-catalog.md: the paused catalogue — status accuracy_not_demonstrated, version accuracy_not_demonstrated-1bab25f2ba37, empty sources[] and the verbatim blocker"
  - "evidence/EVAL-02-report.md: EVAL-02 not_measured on the skipped-none branch with the D-10 per-requirement table quoted from run/eval/report.md"
  - "a dedicated gitignored eval run (runs/20260920-153650-eval-13-09-no-holdout) whose catalog.json/report pair are the artefacts the D-10 cells derive from"
affects: [EVAL-01, EVAL-02, gsd-verify-work, milestone acceptance]

actuals:
  tokens: 3859
  tasks: 3
  commits: 4
  plan_head_before: 81c2e4a8cdefca0322c3ee0c506f1872217d329c

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "A repeat checkpoint is asked fresh: the 13-06 `none` is recorded as a prior-answer history line, never inherited as this run's decision"
    - "`none` stays a first-class D-01 outcome: the catalogue is written and read back, and designate / gold-sheet / lock / score are skipped by the plan's own instruction — not worked around"
    - "The run's provenance source carries role development, so a development file can never be promoted into catalog.sources by accident"
    - "A content-derived catalogue version repeated across runs is evidence that nothing was quietly designated in between, not a stale artefact"

key-files:
  created: []
  modified:
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md

key-decisions:
  - "`done none` is recorded verbatim as THIS plan's D-01 answer; the 13-06 none sits beside it only as history, because a repeat checkpoint that inherits its predecessor's answer has not actually been asked"
  - "The dedicated eval run was started with the KM122+000 BVTC PDF as `--role development` because `kcs start` requires at least one source; catalog.sources stays `[]`, so the run source is provenance only and is never a designated sample (DEV-SET.md, D-01)"
  - "With D-01 = none, `--designate`, `--gold-sheet`, `--lock` and `--score` were all skipped: no blank workbook was written, no answer was filled, no reviewer identity was invented and no empty catalogue was locked"
  - "EVAL-01 and EVAL-02 were deliberately left Pending in REQUIREMENTS.md: a waiting `accuracy_not_demonstrated` catalogue and a `not_measured` report are not a measured pass (D-10, the 13-04 and 13-06 precedent)"
  - "EVAL-02 stays not_measured rather than cannot_score: no scores.json exists at all, so no measurement was attempted — both labels stay honest and neither is a number"
  - "The catalogue version/sha256 being byte-identical to 13-06 is reported as corroboration that nothing was designated, rather than hidden as an apparent duplicate"

patterns-established:
  - "Repeat-checkpoint evidence shape: the verbatim resume signal first, then a short prior-answer history line that explicitly disclaims inheritance, then the artefacts the decision produced, then what was deliberately NOT done"
  - "A waiting acceptance label is written as the RESULT of the plan (accuracy_not_demonstrated / not_measured), never as a blocker to be cleared before finishing"

requirements-completed: [EVAL-01, EVAL-02]

coverage:
  - id: D1
    description: "D-01 is recorded as this plan's standalone `none`: the verbatim resume signal is quoted, the 13-06 answer is kept as history without being inherited, and KM122 is recorded only as role development"
    requirement: EVAL-01
    verification:
      - kind: automated_ui
        ref: "PLAN 13-09 Task 1 `<verify><automated>` (UTF-8 read + none/path/group/KM122 guard) — exit 0"
        status: pass
      - kind: other
        ref: "human-check: the engineer confirmed none and that no KM122 file was offered as hold-out"
        status: pass
    human_judgment: false
  - id: D2
    description: "The catalogue is paused `accuracy_not_demonstrated` with empty sources[] and the named blocker, lock was not run, and no source bytes are in git"
    requirement: EVAL-01
    verification:
      - kind: integration
        ref: "kcs eval --run runs/20260920-153650-eval-13-09-no-holdout --catalog — paused, exit 2"
        status: pass
      - kind: automated_ui
        ref: "PLAN 13-09 Task 2 `<verify><automated>` — exit 0"
        status: pass
      - kind: other
        ref: "git status shows no .pdf/.xlsx staged or untracked; runs/ is gitignored (.gitignore:2)"
        status: pass
    human_judgment: false
  - id: D3
    description: "EVAL-02 is recorded as not_measured on the skipped-none branch with the D-10 per-requirement table quoted verbatim and no lock performed"
    requirement: EVAL-02
    verification:
      - kind: integration
        ref: "kcs eval --run runs/20260920-153650-eval-13-09-no-holdout --report — paused, exit 2, report pair written"
        status: pass
      - kind: automated_ui
        ref: "PLAN 13-09 Task 3 `<verify><automated>` — exit 0"
        status: pass
      - kind: other
        ref: "gold.json absent, scores.json absent, catalog.reviewer null, catalog.recheck null — the lock never ran"
        status: pass
    human_judgment: false
  - id: D4
    description: "The honesty contract itself: `none` was treated as a successful outcome, no hold-out path was invented, no gold answer was pre-filled from extractor output, no reviewer was invented, and no waiting label was presented as an acceptance pass"
    verification: []
    human_judgment: true
    rationale: "This is the judgment-tier content of the plan's six prohibitions. The tool side is proven by D1-D3 (no designate, no gold sheet, no lock, empty sources, null reviewer/recheck, no scores.json), but that the engineer's `none` was honoured as the real answer rather than worked around, and that a milestone reader will not read `accuracy_not_demonstrated` as EVAL-01 met, is a human reading of the evidence files."

duration: 2 min
completed: 2026-09-20
status: complete
---

# Phase 13 Plan 09: Repeat D-01 and Honest Non-Measurement Summary

**D-01 was asked again and answered `none` again, and the answer was honoured: no hold-out was invented, the catalogue stays a paused `accuracy_not_demonstrated`, and EVAL-02 is recorded as `not_measured` with the D-10 table quoted rather than a pass claimed**

## Performance

- **Duration:** 2 min (continuation session — the D-01 human pause and the 13-09 dispatch are excluded)
- **Started:** 2026-09-20T08:36:23Z
- **Completed:** 2026-09-20T08:38:00Z
- **Tasks:** 3
- **Files modified:** 3 modified (evidence Markdown), 0 production files — `git diff --stat 81c2e4a..HEAD -- src tests` is empty

## Accomplishments

- **D-01 was asked fresh and answered `none`, verbatim.** `evidence/D-01-sources.md` quotes this plan's complete reply (`done none`), carries the standalone `none` token as the decision, and keeps the 13-06 answer beside it in a **prior-answer history line** that states outright it is not inherited. It cross-checks against `HOLD-OUT-PLAN.md` ("No independent sample exists in this repository and nothing is locked as the independent set") and `DEV-SET.md` (KM122 is development-only; PNG renders are not scans), and states that the 2 vector + 2 real-scan milestone is a recommendation this plan does **not** claim to have met (D-01).
- **A dedicated eval run exists and its catalogue is honestly paused.** `runs/20260920-153650-eval-13-09-no-holdout` was started with `kcs start`, and `kcs eval --catalog` reports **`paused`, exit 2** with `status: accuracy_not_demonstrated`, `version: accuracy_not_demonstrated-1bab25f2ba37`, `sources: []`, `regions: []`, `reviewer: null`, `recheck: null`, `gold_sheet: null`, `gold: []` and the verbatim blocker about no designated hold-out. `evidence/EVAL-01-catalog.md` records all of it plus the sha256 of `catalog.json` (T-13-09-03: hashes, never source bytes).
- **EVAL-02 is `not_measured`, with the D-10 table quoted rather than summarised.** `kcs eval --report` ran (paused, exit 2) and wrote `report.md` + `report.xlsx`; `evidence/EVAL-02-report.md` quotes the five-row per-requirement table verbatim (EVAL-01 `accuracy_not_demonstrated`; EVAL-02/03, AGY-02, RUN-02 `not_measured`), quotes the report's own closing notes, and hashes the three artefacts the claim rests on (D-09, D-10).
- **Nothing in the plan's forbidden set happened.** No `--designate`, no `--gold-sheet`, no `--lock`, no `--score`; no blank workbook; no filled answer cell; no recheck; no reviewer string; no locked empty catalogue; no KM122 value treated as gold; no synthetic or development data substituted to manufacture an EVAL-02 number (T-13-09-01, T-13-09-02).
- **The run's provenance source is labelled `role development`.** `start_run` requires at least one source, so the KM122+000 BVTC PDF is recorded in `run.json` with role `development` (sha256 `93b1ab86…`, matching the prefix DEV-SET.md published). It is provenance only: `catalog.sources` is `[]`, because the hold-out list is the engineer's decision recorded by `--designate` and is never copied from `run.json`.
- **The repeat is corroborated, not suspicious.** The catalogue `version` and the `catalog.json` sha256 are byte-identical to plan 13-06's. That is the expected content-derived result for an equally-empty designated set, and it is positive evidence that nothing was quietly designated between the two runs — recorded as such rather than hidden as an apparent duplicate.

## Task Commits

Each task was committed atomically (this plan produces evidence documents, not code — one commit per task, no RED/GREEN cycle):

1. **Task 1: Repeat D-01 — name independent hold-out paths or none** — `ac81f5a` (docs)
2. **Task 2: Designate and blank gold — or keep `accuracy_not_demonstrated`** — `ef0be84` (docs)
3. **Task 3: D-04 fill, recheck, lock, and score with the 13-08 instrument** — `41329c7` (docs)

**Plan metadata:** recorded with this SUMMARY (docs commit)

_Note: no code task existed in this plan, so there is no TDD cycle to report and `ruff` was never invoked — `src/` and `tests/` are untouched._

## Files Created/Modified

- `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md` (rewritten) — this plan's verbatim `done none`, the standalone `none` decision, the 13-06 prior-answer history line, the KM122-not-offered confirmation, the cross-check table against HOLD-OUT-PLAN/DEV-SET/13-CONTEXT, and the "what this does NOT mean" list
- `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md` (rewritten) — the run identity and role-development source hash, the full `catalog.json` field table, the version-repeat note, the verbatim blocker, the deliberate non-actions (including that lock was not run), and the requirements status after Task 2
- `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md` (rewritten) — the `skipped-none` branch record, why EVAL-02 is `not_measured`, the quoted D-10 table and report notes, the artefact hashes, and the D-10 label-discipline table
- `runs/20260920-153650-eval-13-09-no-holdout/` (gitignored) — `run.json`, `eval/catalog.json`, `eval/report.md`, `eval/report.xlsx`

## Decisions Made

- **A repeat checkpoint is asked fresh; the prior answer is history, not inheritance.** The 13-06 `none` is quoted in its own dated history line that says explicitly it is not this run's decision. The two answers agree, but agreement is not inheritance: each plan asked and recorded the answer it actually received.
- **The dedicated eval run needed a source, so it got the development one — with the right role.** `kcs start` declares `--source` as required, and with `none` there is no hold-out to give it. The KM122+000 BVTC PDF is recorded with `--role development`, and the catalogue design makes this safe: `_catalog_body` reads `catalog.json` alone, never `run.json`, so a run source can never silently become a designated sample. `catalog.sources` is `[]`, which is what the evidence reports.
- **The `none` branch skips every downstream step, and that is the correct execution — not a workaround.** `--gold-sheet` would have produced a form with no source behind it, `--lock` would have manufactured a version nobody answered, and `--score` would have been a zero denominator. The plan names `accuracy_not_demonstrated` as the outcome and the run reports exactly that.
- **`not_measured`, not `cannot_score`, for EVAL-02.** No `scores.json` was ever written, so no measurement was attempted. `cannot_score` describes a zero denominator after an attempt; neither is a number, and the report's own artefact-derived cell prints `not_measured`.
- **EVAL-01/EVAL-02 stay Pending in REQUIREMENTS.md.** A waiting catalogue and an unmeasured report are not an acceptance pass, and `requirements mark-complete` was therefore **not run** — the plan's hard prohibition. `.planning/REQUIREMENTS.md` is untouched by all three commits (both rows still read `Pending`).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The dedicated eval run had no source to start with**

- **Found during:** Task 2 (starting the run)
- **Issue:** Task 2 instructs "Start a dedicated eval run with `kcs start`", but `kcs start` declares `--source` as `required=True` and `_collect_sources` errors on an empty list. With D-01 = `none` there is no engineer-named sample to hand it, so the task's own instruction could not be executed as literally written — the run cannot exist with zero sources.
- **Fix:** the run was started with the documented development source, explicitly labelled so it can never be mistaken for a designated sample: `kcs start --source "templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf" --role development --label eval-13-09-no-holdout`. Its role is `development` in `run.json`, its sha256 `93b1ab86…` matches the prefix DEV-SET.md published, and `catalog.sources` remains `[]` because the catalogue list comes from `--designate` only. No hold-out was designated and no sample was invented.
- **Files modified:** none in git (`runs/` is gitignored); recorded in `evidence/EVAL-01-catalog.md` and this SUMMARY.
- **Verification:** `kcs eval --catalog` returns `paused`/exit 2 with `status: accuracy_not_demonstrated` and `sources: []`; `git status` shows no `.pdf` tracked or untracked.
- **Committed in:** `ef0be84` (Task 2 commit)

**2. [Rule 2 - Missing Critical] The generic close-out step would have claimed an unmeasured pass**

- **Found during:** close-out (before writing this SUMMARY)
- **Issue:** the standard `update_requirements` step would mark EVAL-01 and EVAL-02 Complete in REQUIREMENTS.md for this plan's `requirements:` frontmatter. That directly contradicts the plan's explicit HARD PROHIBITION ("do not run `requirements mark-complete` for EVAL-01 or EVAL-02 — both stay Pending") and would report a threshold result that no run produced, because the catalogue is `accuracy_not_demonstrated` and nothing was scored.
- **Fix:** `requirements mark-complete` was not run; EVAL-01 and EVAL-02 stay **Pending**. The plan's `requirements` frontmatter is still copied verbatim into `requirements-completed` above, because that field records which requirements this plan *declares*, not which are satisfied — the same distinction 13-03, 13-04 and 13-06 drew.
- **Files modified:** none — the absence of a change is the fix.
- **Verification:** `.planning/REQUIREMENTS.md` is untouched by this plan's commits (`git status --short -- .planning/REQUIREMENTS.md` is empty; rows 84, 85 still read `- [ ]` and the traceability rows 186/187 still read `Pending`).
- **Committed in:** n/a (deliberate non-action, recorded here and in `key-decisions`)

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 missing-critical). **Impact on plan:** No scope creep and no production code. Deviation 1 is the minimum needed to make the task's own instruction executable without inventing a sample; Deviation 2 honours the plan's hard prohibition against the generic workflow step that would have broken its honesty contract.

## Issues Encountered

- **The three checkpoint tasks produced no code and therefore no test run.** The plan's `<verification>` block asks only that the evidence files exist, that EVAL-02 quotes D-10, that `src/` is unchanged, and that `none` does not flip EVAL-01 Complete; all four were re-run and pass. The full suite was not re-run because `git diff --stat 81c2e4a..HEAD -- src tests` is empty — there is nothing this plan could have regressed.
- **The catalogue `version` and `catalog.json` sha256 repeat 13-06's exactly.** Initially looked like a stale artefact; it is not. The version is derived from catalogue content, and an equally-empty designated set yields an identical object. It is reported in `EVAL-01-catalog.md` as positive evidence that nothing was designated between the two runs.
- **The evidence files were reported by git as `M` rather than new.** They already existed from plan 13-06, so this plan rewrites them in place (as the plan's `files_modified` frontmatter specifies) rather than creating new ones.
- **Pre-existing untracked planning scratch files** (`.planning/.tmp-*.txt|json`, `.planning/milestone.lock`, `logs.txt`) and a modified `.gsd/dispatch-isolation-sentinel.json` were present before this plan and were left alone — out of scope, not created by these tasks, and not staged in any of the three commits.
- **The Task 3 `resume-signal` expected `skipped-none` or `locked …`.** The orchestrator's resume text carried the D-01 `none`, which maps to the `skipped-none` branch unambiguously, and the branch was executed as written (no Excel, no lock, no score).

## User Setup Required

None - no external service configuration required by this plan. No new package, no Excel session, no host configuration. The one human step (naming samples or `none`) was answered at the D-01 checkpoint.

## Known Stubs

None. No placeholder values, no empty-initialised data flowing to a report, no skipped tests and no unrun `<verify>`: all three task verifies and all four plan-level verifications were executed and passed. The empty `catalog.sources`, `catalog.gold`, `catalog.reviewer` and `catalog.recheck` are not stubs — they are the recorded facts of a `none` decision, and the report's `not_measured` cells are derived from those facts rather than from an unwired data source.

## Threat Flags

None - no new network endpoint, auth path, file-access pattern or schema at a trust boundary. This plan rewrote three Markdown evidence files under `.planning/` and, in a gitignored run directory, one `catalog.json` and one report pair. It designated nothing, locked nothing, read no document content, uploaded nothing and wrote no production code. All three named mitigations hold: T-13-09-01 (no development PDF substituted for an independent sample — `catalog.sources` is `[]`), T-13-09-02 (no lock ran, so no reviewer string could be invented — `catalog.reviewer` is `null`), T-13-09-03 (hashes quoted, no source bytes in git).

## Next Phase Readiness

- **EVAL-01 and EVAL-02 remain open by design.** They need an engineer-named independent hold-out (2 vector + 2 real scan recommended), a filled answer sheet, a separate D-04 recheck and a lock — after which `kcs eval --score` and `--report` produce the real numbers. No code needs to be written for that: 13-02/13-03/13-04 already own every step, and 13-08 makes the scorer match real extractor ids.
- **The re-run recipe is one line per step:** `kcs start` → `kcs eval --catalog` → `kcs eval --designate --source P --group vector|scan` → `kcs eval --gold-sheet --output …` → `kcs eval --lock --reviewer NAME` → `--score` → `--report`.
- **Blocker carried forward, unchanged:** no independent hold-out ⇒ `accuracy_not_demonstrated`; EVAL-01/02/03 and milestone acceptance stay open. Missing samples still block closure, and this plan does not pretend otherwise (ROADMAP SC1).
- **EVAL-03, AGY-02 and RUN-02 are unaffected** — still `not_measured`, and nothing here touches the host-log, parity or EVAL-03 paths.

---

*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-20*

## Self-Check: PASSED

- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md`
- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md`
- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md`
- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/13-09-SUMMARY.md`
- FOUND: `ac81f5a` (Task 1), `ef0be84` (Task 2), `41329c7` (Task 3)
- Task verifies re-run: Task 1 guard exit 0; Task 2 guard exit 0; Task 3 guard exit 0
- Acceptance criteria re-run: standalone `none` token present and the 13-06 answer kept as a separate history line; the one KM122 path line carries `development` and no independent-sample wording; EVAL-01-catalog.md heading contains `Plan:** 13-09` and quotes `accuracy_not_demonstrated` with lock not run; EVAL-02-report.md heading contains `Plan:** 13-09` and quotes the D-10 table; no `.pdf`/`.xlsx` staged or untracked
- Plan `<verification>` re-run: D-01-sources.md and EVAL-01-catalog.md exist; EVAL-02-report.md quotes D-10; `git diff --name-only 81c2e4a..HEAD -- src tests` empty; `REQUIREMENTS.md` rows still `- [ ] **EVAL-01**` / `- [ ] **EVAL-02**` with traceability `Pending`
- Lock guard re-run: `runs/20260920-153650-eval-13-09-no-holdout/eval/gold.json` absent and `scores.json` absent — neither `--lock` nor `--score` ran
- `actuals.commits: 4` measured from the persisted ledger base `81c2e4a8cdefca0322c3ee0c506f1872217d329c` (`git rev-list --count 81c2e4a..HEAD` = 3 task commits `ac81f5a`/`ef0be84`/`41329c7` + the SUMMARY/STATE/ROADMAP metadata commit), not narrated
- `actuals.tokens: 3859` = chars/4 over the realized diff (`git diff 81c2e4a..HEAD -- .planning` = 15437 chars)
