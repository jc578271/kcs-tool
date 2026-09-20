---
phase: 13-independent-acceptance-and-agy-e2e
plan: 06
subsystem: testing
tags: [eval, acceptance, d01, d10, hold-out, none, accuracy-not-demonstrated, not-measured, evidence, cli, checkpoint-human-action]

# Dependency graph
requires:
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-01: prepare_catalog/op_eval_catalog and the D-10 closed label set; 13-02: designate/gold-sheet/lock; 13-03: score + scores.json; 13-04: write_report + the derived D-10 Status cells"
  - phase: 09-vector-pdf-and-xlsx-evidence
    provides: "eval/HOLD-OUT-PLAN.md and eval/DEV-SET.md — the authority that no independent hold-out exists and that KM122 is development-only"
provides:
  - "evidence/D-01-sources.md: the engineer's verbatim `done none`, the standalone none decision, and the KM122-not-offered confirmation"
  - "evidence/EVAL-01-catalog.md: the paused catalogue — status accuracy_not_demonstrated, version accuracy_not_demonstrated-1bab25f2ba37, empty sources[] and the verbatim blocker"
  - "evidence/EVAL-02-report.md: EVAL-02 not_measured with the D-10 per-requirement table quoted from run/eval/report.md"
  - "a dedicated gitignored eval run (runs/20260920-090227-eval-13-06-no-holdout) whose catalog.json/report pair are the artefacts the D-10 cells derive from"
affects: [13-07, gsd-verify-work, milestone acceptance]

actuals:
  tokens: 3502
  tasks: 3
  commits: 6
plan_head_before: 79b0c3a45d18fe6591bf09b364060d120639ed13

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "`none` is a first-class D-01 outcome: the catalogue is written and read back, and every later step (designate, gold sheet, lock, score) is skipped by the plan's own instruction — not worked around"
    - "The run's provenance source carries role development, so a development file can never be promoted into catalog.sources by accident"
    - "Evidence files quote sha256 and status; the run tree stays gitignored, so no PDF, gold workbook or run byte enters git"

key-files:
  created:
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md
  modified: []

key-decisions:
  - "`done none` is recorded verbatim and stands alone as the D-01 decision; nothing was paraphrased into a different answer and no path was invented to make the plan look bigger"
  - "The dedicated eval run was started with the KM122+000 BVTC PDF as `--role development` because start_run requires at least one source; catalog.sources stays `[]`, so the run source is provenance only and is never a designated sample (DEV-SET.md, D-01)"
  - "With D-01 = none, `--designate`, `--gold-sheet`, `--lock` and `--score` were all skipped: no blank workbook was written, no answer was filled, no reviewer identity was invented and no empty catalogue was locked"
  - "EVAL-01 and EVAL-02 were deliberately left Pending in REQUIREMENTS.md even though requirements.ready-ids reported 2/2: the shared-ID gate would have flipped them Complete, which would claim a measured pass that does not exist (D-10, and the 13-04 precedent)"
  - "EVAL-02 stays not_measured rather than cannot_score: no scores.json exists at all, so no measurement was attempted — both labels stay honest and neither is a number"

patterns-established:
  - "Checkpoint-evidence shape: one file per D-01 outcome stating the verbatim resume signal, then the artefacts the decision produced, then what was deliberately NOT done"
  - "A waiting acceptance label is written as the RESULT of the plan (accuracy_not_demonstrated / not_measured), never as a blocker to be cleared before finishing"

requirements-completed: [EVAL-01, EVAL-02]

coverage:
  - id: D1
    description: "D-01 is recorded as the engineer's standalone `none`: their verbatim resume signal is quoted, no sample was invented, and KM122 is recorded only as role development"
    requirement: EVAL-01
    verification:
      - kind: automated_ui
        ref: "PLAN 13-06 Task 1 `<verify><automated>` (UTF-8 read + none/path/group/KM122 guard) — exit 0"
        status: pass
      - kind: other
        ref: "human-check: the engineer confirmed none and that no KM122 file was offered as hold-out"
        status: pass
    human_judgment: false
  - id: D2
    description: "The catalogue is paused `accuracy_not_demonstrated` with empty sources[] and the named blocker, and no source bytes are in git"
    requirement: EVAL-01
    verification:
      - kind: integration
        ref: "kcs eval --run runs/20260920-090227-eval-13-06-no-holdout --catalog — paused, exit 2"
        status: pass
      - kind: automated_ui
        ref: "PLAN 13-06 Task 2 `<verify><automated>` — exit 0"
        status: pass
      - kind: other
        ref: "git status shows no .pdf/.xlsx staged or untracked; runs/ is gitignored (.gitignore:2)"
        status: pass
    human_judgment: false
  - id: D3
    description: "EVAL-02 is recorded as not_measured with the D-10 per-requirement table quoted verbatim and no lock performed"
    requirement: EVAL-02
    verification:
      - kind: integration
        ref: "kcs eval --run runs/20260920-090227-eval-13-06-no-holdout --report — paused, exit 2, report pair written"
        status: pass
      - kind: automated_ui
        ref: "PLAN 13-06 Task 3 `<verify><automated>` — exit 0"
        status: pass
      - kind: other
        ref: "gold.json absent, scores.json absent, catalog.reviewer null — the lock never ran"
        status: pass
    human_judgment: false
  - id: D4
    description: "The honesty contract itself: `none` was treated as a successful outcome, no hold-out path was invented, no gold answer was pre-filled from extractor output, and no waiting label was presented as an acceptance pass"
    verification: []
    human_judgment: true
    rationale: "This is the judgment-tier content of the plan's five prohibitions. The tool side is proven by D1-D3 (no designate, no gold sheet, no lock, empty sources, null reviewer, no scores.json), but that the engineer's `none` was honoured as the real answer rather than worked around, and that a milestone reader will not read `accuracy_not_demonstrated` as EVAL-01 met, is a human reading of the evidence files."

duration: 3 min
completed: 2026-09-20
status: complete
---

# Phase 13 Plan 06: Independent Acceptance and AGY E2E Summary

**D-01 answered `none` and honoured: no hold-out was invented, the catalogue stays a paused `accuracy_not_demonstrated`, and EVAL-02 is recorded as `not_measured` with the D-10 table quoted rather than a pass claimed**

## Performance

- **Duration:** 3 min (continuation session — the D-01 human pause and the 13-06 dispatch are excluded)
- **Started:** 2026-09-20T02:01:26Z
- **Completed:** 2026-09-20T02:03:57Z
- **Tasks:** 3
- **Files modified:** 3 created (evidence Markdown), 0 production files — `git diff --stat <base>..HEAD -- src tests` is empty

## Accomplishments

- **D-01 is recorded as `none`, verbatim.** `evidence/D-01-sources.md` quotes the engineer's complete reply (`done none`), carries the standalone `none` token as the decision, and records that no KM122 file was offered as a hold-out. It cross-checks the decision against `HOLD-OUT-PLAN.md` ("No independent hold-out sample exists in this repository and nothing is locked as hold-out") and `DEV-SET.md` (KM122 is development-only; PNG renders are not scans), and states outright that the 2 vector + 2 real-scan milestone is a recommendation that this plan does **not** claim to have met (D-01).
- **A dedicated eval run exists and its catalogue is honestly paused.** `runs/20260920-090227-eval-13-06-no-holdout` was started with `kcs start`, and `kcs eval --catalog` reports **`paused`, exit 2** with `status: accuracy_not_demonstrated`, `version: accuracy_not_demonstrated-1bab25f2ba37`, `sources: []`, `regions: []`, `reviewer: null`, `gold_sheet: null`, `gold: []` and the verbatim blocker about no designated hold-out. `evidence/EVAL-01-catalog.md` records all of it plus the sha256 of `catalog.json` — no PDF, gold workbook or run byte is copied into git.
- **EVAL-02 is `not_measured`, with the D-10 table quoted rather than summarised.** `kcs eval --report` ran (paused, exit 2) and wrote `report.md` + `report.xlsx`; `evidence/EVAL-02-report.md` quotes the five-row per-requirement table verbatim (EVAL-01 `accuracy_not_demonstrated`; EVAL-02/03, AGY-02, RUN-02 `not_measured`), quotes the report's own closing notes, and hashes the three artefacts the claim rests on (D-09, D-10).
- **Nothing in the plan's forbidden set happened.** No `--designate`, no `--gold-sheet`, no `--lock`, no `--score`; no blank workbook; no filled answer cell; no recheck; no reviewer string; no locked empty catalogue; no KM122 value treated as gold; no synthetic or development data substituted to manufacture an EVAL-02 number.
- **The run's provenance source is labelled `role development`.** `start_run` requires at least one source, so the KM122+000 BVTC PDF is recorded in `run.json` with role `development` (sha256 `93b1ab86…`, matching the prefix DEV-SET.md published). It is provenance only: `catalog.sources` is `[]`, because the hold-out list is the engineer's decision recorded by `--designate` and is never copied from `run.json` (D-01, T-13-02).

## Task Commits

Each task was committed atomically (this plan produces evidence documents, not code — one commit per task, no RED/GREEN cycle):

1. **Task 1: D-01 designate independent hold-out paths or none** — `c0ad979` (docs)
2. **Task 2: Designate, catalog, blank gold — or keep accuracy_not_demonstrated** — `e1e6c80` (docs)
3. **Task 3: D-04 fill gold from source, recheck, then lock and score** — `7ba6946` (docs)

**Plan metadata:** recorded with this SUMMARY (docs commit)

_Note: no code task existed in this plan, so there is no TDD cycle to report and `ruff` was never invoked — `src/` and `tests/` are untouched._

## Files Created/Modified

- `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md` — the engineer's verbatim `done none`, the standalone `none` decision, the KM122-not-offered confirmation, the cross-check table against HOLD-OUT-PLAN/DEV-SET/13-CONTEXT, and the "what this does NOT mean" list
- `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md` — the run identity and role-development source hash, the full `catalog.json` field table, the verbatim blocker, the deliberate non-actions, and the requirements status after Task 2
- `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md` — the `skipped-none` branch record, why EVAL-02 is `not_measured`, the quoted D-10 table and report notes, the artefact hashes, and the D-10 label-discipline table
- `runs/20260920-090227-eval-13-06-no-holdout/` (gitignored) — `run.json`, `eval/catalog.json`, `eval/report.md`, `eval/report.xlsx`

## Decisions Made

- **`done none` is recorded verbatim and stands alone.** The engineer's reply is quoted as typed and the standalone `none` token is the D-01 decision. Nothing was paraphrased into a different answer, and no path was added to make the plan look more complete than it is.
- **The dedicated eval run needed a source, so it got the development one — with the right role.** `kcs start` requires `--source`, and with `none` there is no hold-out to give it. The KM122+000 BVTC PDF is recorded with `--role development`, and the design of the catalogue makes this safe: `_catalog_body` reads `catalog.json` alone, never `run.json`, so a run source can never silently become a designated sample. `catalog.sources` is `[]`, which is what the evidence reports.
- **The `none` branch skips every downstream step, and that is the correct execution — not a workaround.** `--gold-sheet` would have produced a form with no source behind it, `--lock` would have manufactured a version nobody answered, and `--score` would have been a zero denominator. The plan names `accuracy_not_demonstrated` as the outcome and the run reports exactly that.
- **`not_measured`, not `cannot_score`, for EVAL-02.** No `scores.json` was ever written, so no measurement was attempted. `cannot_score` describes a zero denominator after an attempt; neither is a number, and the report's own artefact-derived cell prints `not_measured`.
- **EVAL-01/EVAL-02 stay Pending in REQUIREMENTS.md.** `requirements.ready-ids` reported **2/2 ready** (13-06 is the last declarer of both, and every sibling now has a SUMMARY), so the generic close-out step would have flipped both to Complete. That would state that EVAL-01 is measured and EVAL-02's 98/95 % and 80/70 % thresholds were met — which this plan explicitly forbids and the run's artefacts contradict. `requirements mark-complete` was therefore **not run**, matching the 13-04 precedent where the same step was reverted by hand.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The dedicated eval run had no source to start with**

- **Found during:** Task 2 (starting the run)
- **Issue:** Task 2 instructs "Start a dedicated eval run with `kcs start`", but `kcs start` declares `--source` as `required=True` and `_collect_sources` errors on an empty list. With D-01 = `none` there is no engineer-named sample to hand it, so the task's own instruction could not be executed as literally written — the run cannot exist with zero sources.
- **Fix:** the run was started with the documented development source, explicitly labelled so it can never be mistaken for a designated sample: `kcs start --source templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf --role development --label eval-13-06-no-holdout`. Its role is `development` in `run.json`, its sha256 prefix `93b1ab86` matches the prefix DEV-SET.md published, and `catalog.sources` remains `[]` because the catalogue list comes from `--designate` only. No hold-out was designated and no sample was invented.
- **Files modified:** none in git (`runs/` is gitignored); recorded in `evidence/EVAL-01-catalog.md` and this SUMMARY.
- **Verification:** `kcs eval --catalog` returns `paused`/exit 2 with `status: accuracy_not_demonstrated` and `sources: []`; `git status` shows no `.pdf` tracked or untracked.
- **Committed in:** `e1e6c80` (Task 2 commit)

**2. [Rule 2 - Missing Critical] The generic close-out step would have claimed an unmeasured pass**

- **Found during:** close-out (before writing this SUMMARY)
- **Issue:** `gsd_run query requirements.ready-ids` reports `2/2 requirement(s) ready to mark complete`, so the standard `update_requirements` step would have marked EVAL-01 and EVAL-02 Complete in REQUIREMENTS.md. That directly contradicts the plan's prohibitions ("MUST NOT treat a waiting-status or `accuracy_not_demonstrated` report as EVAL-01 pass or as milestone close") and would report a threshold result that no run produced.
- **Fix:** `requirements mark-complete` was not run; EVAL-01 and EVAL-02 stay **Pending**. The plan's `requirements` frontmatter is still copied verbatim into `requirements-completed` above, because that field records which requirements this plan *declares*, not which are satisfied — the same distinction 13-03 and 13-04 drew.
- **Files modified:** none — the absence of a change is the fix.
- **Verification:** `.planning/REQUIREMENTS.md` is untouched by this plan's commits (`git diff --stat` lists only the three evidence files).
- **Committed in:** n/a (deliberate non-action, recorded here and in `key-decisions`)

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 missing-critical). **Impact on plan:** No scope creep and no production code. Deviation 1 is the minimum needed to make the task's own instruction executable without inventing a sample; Deviation 2 keeps the plan's honesty contract intact against the generic workflow step that would have broken it.

## Issues Encountered

- **`requirements.ready-ids` output is a human string, not JSON, under `--raw`** (`2/2 requirement(s) ready to mark complete`), so a `jq -r '.ready[]'` wrapper as written in the workflow would have produced an empty id list and silently skipped the step anyway. The decision was taken deliberately on the evidence rather than on that parse — see Deviation 2.
- **The three checkpoint tasks produced no code and therefore no test run.** The plan's `<verification>` block asks only that the evidence files exist, that EVAL-02 quotes D-10, and that `src/` is unchanged; all three were re-run and pass. The full suite was not re-run because `git diff --stat <base>..HEAD -- src tests` is empty — there is nothing this plan could have regressed.
- **Pre-existing untracked planning scratch files** (`.planning/.tmp-*.txt|json`, `.planning/milestone.lock`, `logs.txt`) and a modified `.gsd/dispatch-isolation-sentinel.json` were present before this plan and were left alone — out of scope, not created by these tasks, and not staged in any of the three commits.
- **The D-04 checkpoint's `resume-signal` expected `skipped-none` or `locked …`.** The orchestrator's resume text was `done none`, which is the D-01 signal; it maps to the `skipped-none` branch unambiguously, and the branch was executed as written (no Excel, no lock, no score).

## User Setup Required

None - no external service configuration required by this plan. No new package, no Excel session, no host configuration. The one human step (naming samples or `none`) was answered at the D-01 checkpoint.

## Known Stubs

None. No placeholder values, no empty-initialised data flowing to a report, no skipped tests and no unrun `<verify>`: all three task verifies and all three plan-level verifications were executed and passed. The empty `catalog.sources`, `catalog.gold` and `catalog.reviewer` are not stubs — they are the recorded facts of a `none` decision, and the report's `not_measured` cells are derived from those facts rather than from an unwired data source.

## Threat Flags

None - no new network endpoint, auth path, file-access pattern or schema at a trust boundary. This plan wrote three Markdown evidence files under `.planning/` and, in a gitignored run directory, one `catalog.json` and one report pair. It designated nothing, locked nothing, read no document content, uploaded nothing and wrote no production code (T-13-02, T-13-03, T-13-04 all hold: no substitution of development PDFs, no invented reviewer, no source bytes in git).

## Next Phase Readiness

- **13-07 is unaffected and unblocked by this plan.** AGY-02, RUN-02 and EVAL-03 are all still `not_measured` and 13-07 is their last declarer; nothing here touches the host-log, parity or EVAL-03 paths.
- **EVAL-01 and EVAL-02 remain open by design.** They need an engineer-named independent hold-out (2 vector + 2 real scan recommended), a filled answer sheet, a separate D-04 recheck and a lock — after which `kcs eval --score` and `--report` produce the real numbers. No code needs to be written for that: 13-02/13-03/13-04 already own every step.
- **The re-run recipe is one line per step:** `kcs start` → `kcs eval --catalog` → `kcs eval --designate --source P --group vector|scan` → `kcs eval --gold-sheet --output …` → `kcs eval --lock --reviewer NAME` → `--score` → `--report`.
- **Blocker carried forward, unchanged:** no independent hold-out ⇒ `accuracy_not_demonstrated`; EVAL-01/02/03 and milestone acceptance stay open. Missing samples still block closure, and this plan does not pretend otherwise.

---

*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-20*

## Self-Check: PASSED

- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md`
- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md`
- FOUND: `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md`
- FOUND: `c0ad979` (Task 1), `e1e6c80` (Task 2), `7ba6946` (Task 3)
- Task verifies re-run: Task 1 guard exit 0; Task 2 guard exit 0; Task 3 guard exit 0
- Acceptance criteria re-run: standalone `none` token present; KM122 line carries `development` and no hold-out claim; no `.pdf`/`.xlsx` staged or untracked; D-10 header row quoted; `gold.json` and `scores.json` both absent
- Plan `<verification>` re-run: D-01-sources.md and EVAL-01-catalog.md exist; EVAL-02-report.md quotes D-10; `git diff --stat 79b0c3a..HEAD -- src tests` empty
- `commits: 6` measured from the persisted ledger base `79b0c3a45d18fe6591bf09b364060d120639ed13` (`git rev-list --count 79b0c3a..HEAD` = 3 task commits `c0ad979`/`e1e6c80`/`7ba6946` + the SUMMARY commit `79acb7f` + the STATE/ROADMAP commit `b414b91` + the one commit that carries this corrected line), not narrated — read back after the close-out, not merely at SUMMARY write time
- `actuals.tokens: 3502` = chars/4 over the realized diff (`git diff 79b0c3a..HEAD` = 14011 chars)
