---
phase: 09-vector-pdf-and-xlsx-evidence
plan: 07
subsystem: eval-prep
tags: [eval, dev-set, matching-rules, hold-out, accuracy_not_demonstrated, golden-regression, pytest]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence (plans 01-06)
    provides: the culvert evidence surface this eval prep packages — recorded
      runs, scope/region/grid/xlsx/convention gates, extract vs operand
      confirm, conflict groups (PDF-02..06, ING-07/08, D-01..D-16)
  - phase: 09-vector-pdf-and-xlsx-evidence (09-RESEARCH.md)
    provides: KM122 source sha256 prefixes and live-observed file shapes
  - phase: 08-carryover-gates-and-agy-tracer (BASE-01)
    provides: the green golden baseline and untouched tests/golden/ contract
provides:
  - eval/DEV-SET.md — KM122 PDF + 3 XLSX listed as development-only sources
    (RESEARCH sha256 prefixes) with critical-field types, no approved answers
  - eval/MATCHING-RULES.md — exactness / coverage / locator / cannot_score
    definitions quoted verbatim from REQUIREMENTS.md, nothing newly invented
  - eval/HOLD-OUT-PLAN.md — independent hold-out NOT delivered, PNG renders
    are not scans, KM122 pages cannot be hold-out, milestone status
    accuracy_not_demonstrated
  - Full-suite regression evidence: 37 + 414 passed, tests/golden/
    byte-identical to HEAD (BASE-01 backstop)
affects: [phase-10-clear-scan-ocr, phase-11-culvert-takeoff, phase-13-independent-acceptance]

# Actuals (#2632)
# estimateTokens scale (chars/4 over the realized diff), never a harness count.
actuals:
  tokens: 4500        # ~11.6k chars eval artifacts + ~6.5k chars summary
  tasks: 2
  commits: 1          # measured at SUMMARY write from ledger
  plan_head_before: b1bfe348015f87dae4d720dba0813f900694b7c3
  # docs(09-07) metadata commit (SUMMARY/STATE/ROADMAP/REQUIREMENTS) rides the
  # same ledger after this count was taken.

# Tech tracking
tech-stack:
  added: []  # no new packages (T-09-SC accepted: no new packages)
  patterns:
    - "Eval prep is documentation, not measurement: KM122 stays
       development-only, thresholds stay unmeasured targets, and the honest
       milestone status accuracy_not_demonstrated is written into the
       artifacts themselves (T-09-09 mitigation)"

key-files:
  created:
    - .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/DEV-SET.md
    - .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/MATCHING-RULES.md
    - .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md
  modified: []

key-decisions:
  - "KM122 (PDF + 3 XLSX) is recorded as development-only with RESEARCH sha256
     prefixes; no C30/crushed-stone digits are copied into any eval file as
     expected values (T-09-09)"
  - "HOLD-OUT-PLAN.md states the 2-vector + 2-scan collection milestone is a
     recommendation, not delivered data, so EVAL-01/02 stay
     accuracy_not_demonstrated"

patterns-established:
  - "Eval-prep triad: DEV-SET (sources as non-answers) + MATCHING-RULES
     (verbatim contract quotes) + HOLD-OUT-PLAN (accuracy_not_demonstrated)
     prepared in Phase 09 so Phase 13 locks samples/answers/version rather
     than inventing them late"

requirements-completed: [MAP-05, MAP-06]

# Coverage metadata (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "HOLD-OUT-PLAN.md states independent hold-out samples are not
      delivered, PNG renders are not scans, KM122 development pages cannot be
      the independent hold-out, and the milestone status is
      accuracy_not_demonstrated"
    requirement: MAP-05
    verification:
      - kind: other
        ref: "grep -c accuracy_not_demonstrated eval/HOLD-OUT-PLAN.md -> 4"
        status: pass
    human_judgment: false
  - id: D2
    description: "DEV-SET.md lists the KM122 PDF and the three XLSX workbooks
      as development sources (RESEARCH sha256 prefixes 93b1ab86 / fc3404cb /
      7fac5b93 / df8acaf1), states they are not approved answers, and lists
      the critical-field types (number, unit, component, role, mark, diameter,
      quantity/scope)"
    requirement: MAP-05
    verification:
      - kind: other
        ref: "grep for the four sha256 prefixes + 'not approved' in eval/DEV-SET.md -> all present"
        status: pass
    human_judgment: false
  - id: D3
    description: "MATCHING-RULES.md quotes exactness, coverage, separate
      locator scoring and the cannot_score zero-denominator rule verbatim from
      REQUIREMENTS.md (one-to-one matching; extras count as errors)"
    requirement: MAP-06
    verification:
      - kind: other
        ref: "grep -c cannot_score eval/MATCHING-RULES.md -> 2"
        status: pass
    human_judgment: false
  - id: D4
    description: "Full-suite golden regression after 09-06 convention/operand
      ops: tests/test_culvert_evidence.py green, full suite green,
      tests/golden/ byte-identical to HEAD, HOLD-OUT-PLAN.md still carries
      accuracy_not_demonstrated (BASE-01 backstop)"
    requirement: MAP-06
    verification:
      - kind: unit
        ref: "uv run pytest tests/test_culvert_evidence.py -q -> 37 passed"
        status: pass
      - kind: unit
        ref: "uv run pytest -q -> 414 passed"
        status: pass
      - kind: other
        ref: "git diff --stat -- tests/golden/ -> empty"
        status: pass
    human_judgment: false
  - id: D5
    description: "Human-check (Task 2, harvested at end-of-phase): eval
      artifacts name KM122 as development-only and accuracy_not_demonstrated;
      no file treats the KM122 workbooks as golden; operand vs extract remains
      two decisions when PDF and XLSX disagree (D-16)"
    verification: []
    human_judgment: true
    rationale: "Whether the framing of the eval artifacts and the two-decision
      stance are business-correct requires human review of the three eval
      documents against the REQUIREMENTS.md contract — automation only proves
      keyword presence."

# Metrics
duration: 8min
completed: 2026-09-10
status: complete
---

# Phase 9 Plan 07: Eval-Prep Artifacts + Full-Suite Golden Regression Summary

**Eval prep shipped without assigned answers — KM122 recorded as
development-only with milestone status `accuracy_not_demonstrated` (DEV-SET,
MATCHING-RULES, HOLD-OUT-PLAN) — and the full suite is green (37 + 414
passed) with tests/golden/ byte-identical (MAP-05, MAP-06).**

## Performance

- **Duration:** ~8 min
- **Started:** 2026-09-10T07:02:30Z
- **Completed:** 2026-09-10T07:09Z (metadata close-out)
- **Tasks:** 2 of 2
- **Files modified:** 3 created (eval artifacts)

## Accomplishments

- **Task 1:** wrote the three eval-prep artifacts under
  `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/`:
  - `DEV-SET.md` — KM122 PDF + 3 XLSX as development-only sources with the
    09-RESEARCH sha256 prefixes (`93b1ab86`, `fc3404cb`, `7fac5b93`,
    `df8acaf1`), explicit "not approved answers" statement, and the seven
    critical-field types (number, unit, component, role, mark, diameter,
    quantity/scope) per the REQUIREMENTS.md definition.
  - `MATCHING-RULES.md` — exactness, coverage, separate locator scoring and
    the zero-denominator `cannot_score` rule quoted verbatim from
    REQUIREMENTS.md § Acceptance contract; one-to-one matching, extras count
    as errors, and the explicit "Phase 09 locks nothing" boundary.
  - `HOLD-OUT-PLAN.md` — independent hold-out samples NOT delivered (the
    2-vector + 2-scan milestone is a recommendation, not delivered data), PNG
    renders are not scans, KM122 pages used for development cannot be the
    independent hold-out, milestone status `accuracy_not_demonstrated`.
- **Task 2:** ran the read-only full-suite golden regression —
  `uv run pytest tests/test_culvert_evidence.py -q` → **37 passed** (exit 0);
  `uv run pytest -q` → **414 passed** (exit 0, 186.69s); every Wave 0 culvert
  name green; `git diff --stat -- tests/golden/` empty and
  `git status --short tests/golden/` empty — the K95/K98 goldens are
  byte-identical to HEAD; no golden fixture edited, no test skipped.
- No unresolved C30 or crushed-stone totals were copied into any eval file as
  expected values (verified by digit grep — absent).

## Task Commits

1. **Task 1: Eval-prep artifacts (DEV-SET, MATCHING-RULES, HOLD-OUT-PLAN)** -
   `2fa59d3` (docs)
2. **Task 2: Full-suite golden regression** - no commit (read-only
   regression; the task produced zero file changes and an empty commit was
   avoided — see Deviations). Evidence above and in the coverage block.

**Plan metadata:** `docs(09-07)` (SUMMARY + STATE + ROADMAP + REQUIREMENTS).

## Files Created/Modified

- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/DEV-SET.md` -
  development-set listing (KM122 sources as non-answers + critical fields)
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/MATCHING-RULES.md` -
  verbatim exactness/coverage/locator/cannot_score contract
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md` -
  hold-out status `accuracy_not_demonstrated`

## Decisions Made

- Eval artifacts document the KM122 set with RESEARCH sha256 prefixes and an
  explicit not-golden / not-hold-out / not-approved-answers statement, so a
  later EVAL phase cannot mistake development sources for authority
  (T-09-09 mitigation).
- MATCHING-RULES quotes the REQUIREMENTS.md contract verbatim instead of
  paraphrasing it — one source of truth, no Phase 09-invented scoring rule.
- HOLD-OUT-PLAN records the collection milestone honestly as a
  recommendation (STATE.md blocker wording), never as delivered data.
- Task 2 stays read-only: its evidence lives in this SUMMARY and the coverage
  block rather than an empty commit.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical documentation] Task 2 has no file change to
commit**
- **Found during:** Task 2
- **Issue:** the task is a read-only regression (plan reversibility:
  "Read-only regression; no source or golden rewrite") and produced zero file
  changes, so the per-task commit protocol had nothing to commit.
- **Fix:** no empty commit was made; the regression evidence (both pytest
  summaries, golden-diff status, accuracy_not_demonstrated grep) is recorded
  in this SUMMARY's Accomplishments and coverage block so the gate's pass is
  auditable.
- **Files modified:** none (this SUMMARY only)
- **Verification:** acceptance criteria all pass (above)
- **Committed in:** n/a

**Total deviations:** 1 auto-handled (1 x Rule 2 documentation choice).
**Impact on plan:** none — every plan deliverable exists; only the empty
second task commit was replaced by documented evidence.

## Issues Encountered

- Pre-existing pytest `PytestUnraisableExceptionWarning` resource warnings (11
  warnings in the full suite) — not caused by this plan, no test failed;
  out-of-scope per the deviation rules and left untouched.
- None otherwise.

## Known Stubs

None - the eval artifacts are complete documents; no placeholder values,
TODO markers or unwired data sources were left.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 09 is now fully executed (7/7 plans): the eval-prep intake contract
  for later phases is on disk — `eval/DEV-SET.md` (development sources),
  `eval/MATCHING-RULES.md` (scoring vocabulary) and `eval/HOLD-OUT-PLAN.md`
  (hold-out status).
- Phase 10 may benchmark its OCR backend on the development set only; it must
  not tune on or claim results from a future final hold-out.
- Phase 13 owns the EVAL-01/02 measurement on a locked independent hold-out;
  until then the honest status remains `accuracy_not_demonstrated` and the
  milestone stays blocked on the ROADMAP release gates.
- MAP-05 and MAP-06 are marked complete at the phase level (all declaring
  plans executed); the underlying engineer decisions (C30/stone totals,
  hold-out collection) remain open STATE.md blockers — completion of the
  Phase 09 evidence surface is not a claim of measured accuracy.

## Self-Check: PASSED

- Files verified on disk: eval/DEV-SET.md, eval/MATCHING-RULES.md,
  eval/HOLD-OUT-PLAN.md, 09-07-SUMMARY.md
- Commits verified: `2fa59d3` (docs 09-07 eval-prep artifacts),
  `3602221` (docs 09-07 metadata: SUMMARY + STATE + ROADMAP + REQUIREMENTS)
- Commits measured from ledger gsd-plan-head-before-09-07 (base `b1bfe34`):
  1 production commit at SUMMARY write (actuals.commits), 2 total on the
  ledger after the metadata commit — both counts honest, plan_head_before
  recorded for /gsd-verify-work
- Task 2 acceptance re-verified: test_culvert_evidence.py 37 passed, full
  suite 414 passed, `git diff --stat -- tests/golden/` empty,
  accuracy_not_demonstrated present (4 occurrences)
- STATE.md status advanced to `verifying` (last-plan edge case), ROADMAP
  phase 09 row shows 7/7, REQUIREMENTS.md MAP-05/MAP-06 marked Complete

---
*Phase: 09-vector-pdf-and-xlsx-evidence*
*Completed: 2026-09-10*