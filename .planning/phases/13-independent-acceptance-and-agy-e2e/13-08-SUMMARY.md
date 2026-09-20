---
phase: 13-independent-acceptance-and-agy-e2e
plan: 08
subsystem: testing
tags: [eval, scorer, hold-out, matching, decimal, cr-01, cr-02, eval-02]

# Dependency graph
requires:
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-03 scorer (score/_match_gold/_mismatch_class, THRESHOLDS, Decimal ratios) and the synthetic score fixture"
  - phase: 09-vector-pdf-and-xlsx-evidence
    provides: "MATCHING-RULES.md one-to-one/abstain/extra-duplicate contract, culvert extractor_original snapshots"
provides:
  - "score() matches a real {sha[:8]}-p{page}-{n} extractor id to designate-style f-N gold by source+page (region breaks a tie)"
  - "score() judges extractor_original.raw for non-numeric labels; snapshot value only when both sides are numbers"
  - "score() reads only designated hold-out paths (development-role paths excluded) and scores only groups the gold covers"
  - "tests/test_eval.py _real_id_score_run fixture plus four named 13-08 tests"
affects: [13-09-lock-and-score, EVAL-02, verify-work]

# Actuals (#2632) — chars/4 over the realized diff, same scale as the plan estimate.
actuals:
  tokens: 4000
  tasks: 3
  commits: 7
  plan_head_before: 0a47a49157bbd45b20d4acbb1148961aa84e385d

tech-stack:
  added: []
  patterns:
    - "Scorer identity ladder: field_id -> structured rect -> source+page -> region tie-break -> no match (never a guess)"
    - "Snapshot-first judging: matching and the number leg read extractor_original, the live view stays audit-only"
    - "Population filter: only designated hold-out readings are scored; a reading with no recorded path is unattributable and kept"

key-files:
  created: []
  modified:
    - src/kcs_core/eval.py
    - tests/test_eval.py

key-decisions:
  - "Matched by source+page instead of seeding gold field_id from the extractor evidence id: gold stays the engineer's, production matching never depends on the test fixture's identity"
  - "An unresolved source+page tie is no match: the reading stays an extra and the gold field stays uncovered rather than being paired by guess"
  - "A reading whose locator records no source at all (a persisted grid cell) is kept by the hold-out filter — it cannot be attributed to the KM122 development set, and dropping it would silently unscore every table"
  - "scored_groups = the groups the locked gold covers, so a gold-empty extras pile is reported but never votes cannot_score"

patterns-established:
  - "_reading_locator/_reading_source_key: one place that answers 'what document and page did this reading come from', snapshot first"
  - "_holdout_sources/_reading_is_holdout: the score population is a set-membership decision on the locked catalogue, not a per-caller check"

requirements-completed: [EVAL-02]

coverage:
  - id: D1
    description: "score() matches a real extractor evidence_id (14bcd090-p1-1) to designate-style gold f-1 on the same hold-out source+page"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_score_matches_real_extractor_id"
        status: pass
    human_judgment: false
  - id: D2
    description: "A correct non-numeric gold label (C30) scores exact when extractor_original.raw matches, with an empty snapshot value"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_score_label_raw_exact_for_non_numeric"
        status: pass
    human_judgment: false
  - id: D3
    description: "A proposal from a non-designated path is omitted from score() — not extra_proposal, not a group record"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_score_ignores_non_holdout_sources"
        status: pass
    human_judgment: false
  - id: D4
    description: "A gold-empty extras group does not vote overall cannot_score; a group with gold and no reading is still scored"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_score_groups_without_gold_do_not_vote"
        status: pass
    human_judgment: false
  - id: D5
    description: "The 13-03 synthetic scorer suite and the whole project suite still pass on the patched score()"
    requirement: EVAL-02
    verification:
      - kind: integration
        ref: "PYTHONUTF8=1 uv run python -m pytest -q (574 passed)"
        status: pass
    human_judgment: false

duration: 6min
completed: 2026-09-20
status: complete
---

# Phase 13 Plan 08: Scorer as a Measurement Instrument Summary

**score() now matches real `{sha[:8]}-p{page}-{n}` extractor ids to designate-style `f-N` gold by source+page, judges `extractor_original.raw` so a correct C30 label is exact, and reads only designated hold-out paths — closing CR-01 and CR-02 from 13-VERIFICATION gap 2**

## Performance

- **Duration:** 6 min
- **Started:** 2026-09-20T04:52:00Z
- **Completed:** 2026-09-20T04:58:00Z
- **Tasks:** 3 (2 TDD, 1 regression gate)
- **Files modified:** 2

## Accomplishments

- `_match_gold` gained a third rung: after field-id equality and a structured-rect match, a reading matches the gold field sharing its **source and page**; when several gold fields sit on that page the reading's region decides, and a tie that is still unresolved is **no match** (the reading stays an extra, the gold stays uncovered) — never a pairing by guess.
- `_mismatch_class` judges `_judged_text`: the snapshot **value** only when the locked answer and the snapshot value are both numbers, else the snapshot **raw**. `culvert._decimal_str` fills `value` only for numeric tokens, so an empty `value` is no longer compared as a number and a correct `C30` label is `exact`.
- Matching and the number leg now read the `extractor_original` **snapshot** through a new `_reading_locator` — a later edit can no longer re-point the score at another document or page (D-02).
- `score()` reads **only designated hold-out readings**: `_holdout_sources` drops every development-role path (KM122 is never the independent sample) and `_reading_is_holdout` drops a reading whose locator names another document. An unmatched reading that remains is still `extra_proposal`.
- `scored_groups` is the set of groups the **locked gold covers**, so a gold-empty extras pile cannot force overall `cannot_score` while a measured group would pass; a group with gold and no reading is still scored as coverage 0 / n_gold rather than skipped.
- Four new named tests reproduce the two defects on the previous HEAD and pin the fixes; the 13-03 synthetic names keep passing untouched.

## Task Commits

Each task was committed atomically (TDD tasks carry a RED then a GREEN commit, per the canonical TDD cycle):

1. **Task 1: End-to-end one real extractor id plus a C30 label through score()**
   - `52f1c77` (test) — RED: `test_score_matches_real_extractor_id`, `test_score_label_raw_exact_for_non_numeric`, and the `_real_id_score_run` fixture (no `evidence_id == f-N` identity)
   - `a74d7e5` (feat) — GREEN: source+page matching, region tie-break, snapshot-first `_judged_text`
2. **Task 2: Restrict score() to designated hold-out sources**
   - `f165ea0` (test) — RED: `test_score_ignores_non_holdout_sources`, `test_score_groups_without_gold_do_not_vote`
   - `d4d8d69` (feat) — GREEN: `_holdout_sources`/`_reading_is_holdout` filter, gold-covered `scored_groups`
3. **Task 3: Keep the existing synthetic scorer suite green** — verification only, no source change required (see "Issues Encountered")

**Plan metadata:** `5a2ef38` (docs: this SUMMARY) and `845b7da` (docs: STATE.md, ROADMAP.md, state.json)

`actuals.commits: 7` is the count this plan lands after those metadata commits — `git rev-list --count 0a47a49157bbd45b20d4acbb1148961aa84e385d..HEAD`, the base read from the persisted ledger at `$(git rev-parse --git-dir)/gsd-plan-head-before-13-08` rather than narrated (same convention as 13-07). The six commits above are the task + metadata commits; the seventh is this correction to the measured count itself.

## Files Created/Modified

- `src/kcs_core/eval.py` — `_reading_locator`, `_reading_source_key`, `_is_decimal`, `_judged_text`, `_holdout_sources`, `_reading_is_holdout`, `_match_by_source_page` added; `_match_gold` and `_mismatch_class` extended; `score()` filters its readings and derives `scored_groups` from the gold
- `tests/test_eval.py` — `REAL_EXTRACTOR_ID`/`LABEL_C30` constants, the `_real_id_score_run` fixture, and the four 13-08 tests, appended as their own section

## Decisions Made

- **Match by source+page, not by seeding gold `field_id` from the extractor id.** The plan allowed either; source+page keeps the gold sheet the engineer's (D-02/D-03) and the production matcher never depends on an identity that only exists in a fixture.
- **An unresolved tie matches nothing.** Ambiguity resolves to "extra + uncovered", which is the conservative direction: it can only lower a score, never raise one.
- **Keep readings that record no path at all.** A persisted grid cell carries its document on the grid, not in the cell locator. Treating an empty source as "not a hold-out path" would silently drop every table reading and break `test_group_split_vector_vs_raster`; a reading with no path cannot be attributed to the KM122 development set either, which is what the filter exists to keep out. The filter therefore drops only a reading that **names** a non-hold-out document.
- **`scored_groups` from `gold_by_group` truthiness** (not `records` truthiness): a group with gold and zero readings stays in the verdict as `cannot_score`, so an unmeasured group can never pass by omission.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- **Task 2 GREEN took one iteration.** The first version of `test_score_groups_without_gold_do_not_vote` asserted `coverage is None` for the group-with-gold-and-no-reading case. `_measure` computes coverage as `0 / n_gold` → `"0"` (only `exactness` is null, because its denominator is 0). The **test assertion** was corrected to `coverage == "0"` and `exactness is None`; the source was already right. Fixed inside the task-2 GREEN commit's file set.
- **Task 3 required no code change.** All of `cannot_score`, `extractor_original_only`, `one_to_one`, `group_split`, `catalog_unlocked` and the combined `-k` filter were already green after the Task 1 + Task 2 patches, so Task 3 produced no commit. `_locked_score_run` still plants `evidence_id` equal to `f-1`/`f-2` and was deliberately **not** rewritten — field-id equality is what keeps those synthetic names passing, and the new tests use the real id shape instead.

## TDD Gate Compliance

This plan is `type: execute` with two `tdd="true"` tasks, and `workflow.tdd_mode` is **false**, so the orchestrator-level RED-commit gate was not enforced. The discipline was still followed and is visible in history:

| Task | RED | GREEN | REFACTOR | Status |
|------|-----|-------|----------|--------|
| Task 1 (real id + C30 label) | `52f1c77` | `a74d7e5` | not needed | Pass |
| Task 2 (hold-out filter) | `f165ea0` | `d4d8d69` | not needed | Pass |

Both RED commits were verified **before** the implementation: each target test failed on an assertion for the planned behaviour (`assert [None] == ['f-1']`; the outsider id in the records list; `'cannot_score' == 'measured_pass'`), not on a collection, import or fixture error. No `xfail`, no skipped test.

## Known Stubs

None - no placeholder, hardcoded-empty or unwired value was introduced.

## Threat Flags

None - no new network endpoint, auth path, file-access pattern or schema change. The change is confined to the in-process scorer (`T-13-08-01`/`-02`/`-03` mitigations implemented as planned; `T-13-SC` holds — no package added).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **13-09 can now lock and score a real hold-out.** The `designate → extract → match` path works on real extractor artefacts: `14bcd090-p1-1` matches gold `f-1` on the same source and page.
- **Still missing for a measured EVAL-02**: the engineer-named independent hold-out itself. This plan makes the instrument correct; it does not produce a sample, and `score()` still refuses an unlocked catalogue.
- **Out of scope here, still open from 13-VERIFICATION**: WR-01 (AGY-02/RUN-02 D-10 cells hardcoded `not_measured`), WR-02 (`write_region_image` cannot clip a hold-out source), WR-03 (`_text` `repr(float)`), the envelope-null host-log scan (13-11), and EVAL-03/AGY-02 host evidence.
- **Regression evidence:** `PYTHONUTF8=1 uv run python -m pytest -q` → **574 passed** (570 before this plan + 4 new). `git diff --stat -- tests/golden/` is empty: the golden K95/K98 fixtures were not touched.

---
*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-20*

## Self-Check: PASSED
