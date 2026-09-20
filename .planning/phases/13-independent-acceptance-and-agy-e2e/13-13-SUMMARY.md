---
phase: 13-independent-acceptance-and-agy-e2e
plan: 13
subsystem: evaluation
tags: [eval, eval-02, cr-01, d01, d02, d13, designate-gold, blank-page, grid-locator, holdout-attribution, tdd, tracer, gap-closure]
status: complete

# Dependency graph
requires:
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-08: the source+page matcher that made a real {sha[:8]}-p{page}-{n} proposal match designate gold f-1 — but only while both sides carried a page"
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-12: the CR-03 fix in the SAME _parity_row/eval.py file, and the read-only-task-makes-no-commit precedent this plan's Task 3 follows"
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-VERIFICATION.md remaining CR-01 (Truth 21 coincidental reliance): designate gold page blank and grid cell locators with no source"
provides:
  - "src/kcs_core/eval.py: _match_by_source_page returns None only for a source-less READING; a BLANK gold page is this-source and matches any page of it"
  - "src/kcs_core/eval.py: _inherited_locator copies the grid record's source/page onto the live cell locator AND its extractor_original snapshot"
  - "src/kcs_core/eval.py: _reading_is_holdout omits a reading that still records no source after the inherit"
  - "tests/test_eval.py: test_score_matches_designate_blank_gold_page, test_score_grid_cell_without_source_is_not_holdout"
  - "This session's honest negative: EVAL-02 stays not_measured — the instrument is fixed, no locked independent hold-out exists to measure on"
affects: [EVAL-02, EVAL-01, gsd-verify-work, milestone acceptance]

actuals:
  tokens: 3126
  tasks: 3
  commits: 4
  plan_head_before: 99409ecc3cd0e73c204225af86ce0d1cb1fa6d15

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "A blank gold page is THIS source, not a missing key: _seed_region never opened the document, so the source alone attributes the reading (CR-01)"
    - "A cell locator inherits its grid's source/page at READ time — the persisted grid JSON is never rewritten, so no cell is ever re-pointed at another document"
    - "An unattributable reading is OMITTED rather than kept: 'no path' is not a licence to enter the hold-out population (D-01, CR-01)"
    - "A synthetic fixture that only passed because of the hole under test is corrected to the real producer shape, never left as the reason a test is green (WR-06)"

# File tracking
key-files:
  created:
    - .planning/phases/13-independent-acceptance-and-agy-e2e/13-13-SUMMARY.md
  modified:
    - src/kcs_core/eval.py
    - tests/test_eval.py
    - .planning/ROADMAP.md
    - .planning/STATE.md

decisions:
  - "A blank gold page means THIS source and matches a reading from any page of it; a gold page that IS set still requires page equality, so the 13-08 source+page path is unchanged where it applies"
  - "The reading having no source is now the ONLY None case of _match_by_source_page — an empty reading page no longer short-circuits the matcher"
  - "Grid source/page are inherited onto the live cell locator AND onto extractor_original.locator, because _reading_locator prefers the snapshot and a half-inherited reading would still be unattributable"
  - "_reading_is_holdout returns bool(source) and source in holdout: an unattributable reading is dropped from the score population instead of becoming a hold-out extra"
  - "test_group_split_vector_vs_raster's grid gained the grid-level `source` a real culvert.propose_grid always writes — that cell previously scored only via the very hole this plan closes"
  - "EVAL-02 stays not_measured and requirements mark-complete was not run: fixing the matcher makes the instrument honest, it does not lock a hold-out or produce a measurement (13-06/13-11/13-12 precedent)"

metrics:
  duration: "6 min"
  completed: "2026-09-20"
---

# Phase 13 Plan 13: Close the remaining CR-01 — designate blank-page gold now matches, and a sourceless grid cell no longer pollutes the hold-out

`_match_by_source_page` matches on the source alone when the locked gold page is blank, grid cell locators inherit their grid's source/page at read time, and a reading that still records no path is omitted instead of being kept as a hold-out extra.

## Performance

- **Duration:** 6 min
- **Started:** 2026-09-20T11:20:30Z
- **Completed:** 2026-09-20T11:26:32Z
- **Tasks:** 3 (Task 3 was read-only regression; no file change, so no third-pair commit)
- **Files modified:** 2

## Accomplishments

- **Designate blank-page gold matches.** `_match_by_source_page` now returns `None` only when the READING has no source key. A gold field whose page text is blank is this-source and matches a reading taken from any page of that source — the designate → extract identity `f-1` ↔ `{sha[:8]}-p{page}-{n}` that EVAL-02 actually has. A gold page that is set still requires the reading page to equal it, and the existing region tie-break (an unresolved tie is no match) is untouched.
- **Sourceless grid cells are attributed at read time.** `_inherited_locator` copies the grid record's `source` and `page` onto a cell locator that records neither — on the live locator **and** on `extractor_original.locator`, because `_reading_locator` prefers the snapshot. This is a read-time view only: `culvert.propose_grid`'s own shape (`{space, page, bbox}` on the cell, source on the grid) is never rewritten on disk, and `culvert.py` was not retuned.
- **Unattributable readings are omitted, not kept.** `_reading_is_holdout` is now `bool(source) and source in holdout`. A reading that still records no path after the inherit — a grid cell with no grid source, or a field proposal with no locator at all — leaves the score population entirely: no group record, no error row, no vote on the status.
- Two named tests pin both holes (`test_score_matches_designate_blank_gold_page`, `test_score_grid_cell_without_source_is_not_holdout`), each written RED first against the reproduced failure and GREEN after the patch.
- The 13-08 real-id names, the 13-12 empty-parity name and the whole suite stay green: `tests/test_eval.py` 32 passed, **full suite 580 passed** (578 at 13-12 + 2 new), `tests/golden/` byte-identical.

## Task Commits

Each task was committed atomically; both TDD tasks carry a RED commit before their GREEN commit:

1. **Task 1 RED: add failing designate blank-gold-page scorer test** — `815cb85` (test)
2. **Task 1 GREEN: match designate gold by source when its page is blank** — `11e9cd1` (feat)
3. **Task 2 RED: add failing sourceless grid cell and field test** — `2a5199e` (test)
4. **Task 2 GREEN: inherit grid source/page and omit unattributable readings** — `7874ef9` (feat)
5. **Task 3: keep the 13-08 real-id names and the 13-12 empty-parity name green** — no commit (read-only regression; no file changed)

**Plan metadata:** (docs commit, this file + STATE.md + ROADMAP.md)

_Note: Tasks 1 and 2 are `tdd="true"`. No REFACTOR commit was needed — each patch is the minimum that makes its named test pass._

## TDD Gate Compliance

`workflow.tdd_mode` is `false`, so the RED/GREEN gate is not enforced; the discipline was followed anyway.

| Gate | Commit | Verification |
|------|--------|--------------|
| RED (Task 1) | `815cb85` `test(13-13): add failing designate blank-gold-page scorer test` | Target test `test_score_matches_designate_blank_gold_page` failed on the planned assertion: `assert [record["field_id"] for record in records] == ["f-1"]` got `[None]` (the reading was an unmatched `extra_proposal`). `gsd_run check tdd-red-evidence` → `RED_EVIDENCE_OK` (`target_test_failed`, tests 1 / pass 0 / fail 1). |
| GREEN (Task 1) | `11e9cd1` `feat(13-13): match designate gold by source when its page is blank` | Target test passes; whole `tests/test_eval.py` module 31 passed. |
| RED (Task 2) | `2a5199e` `test(13-13): add failing sourceless grid cell and field test` | Target test `test_score_grid_cell_without_source_is_not_holdout` failed on the planned assertion: `assert [record["evidence_id"] for record in vector["records"]] == [REAL_EXTRACTOR_ID]` got `['14bcd090-p1-1', 'beefcafe-p1-1']` — the source-less field proposal was still kept as a hold-out extra. `gsd_run check tdd-red-evidence` → `RED_EVIDENCE_OK` (`target_test_failed`, tests 1 / pass 0 / fail 1). |
| GREEN (Task 2) | `7874ef9` `feat(13-13): inherit grid source/page and omit unattributable readings` | Both new tests pass; whole `tests/test_eval.py` module 32 passed. |
| REFACTOR | — | Not needed; each patch is the minimum that makes its named test pass. |

**RED evidence note:** the classifier in `bin/lib/tdd-red-evidence.cjs` parses `node --test` TAP output, which pytest does not emit. Each record's `output` is a faithful TAP rendering of the observed pytest run (exit 1, one test executed, zero passed, one failed, failing test name equal to the target test) — the measured facts are the pytest run's, not invented. The record is at `.planning/.tmp-13-13-red-evidence.json` (untracked orchestrator scratch, not committed), rewritten for the Task 2 run after the Task 1 run was consumed.

## Files Created/Modified

- `src/kcs_core/eval.py` — `_match_by_source_page` now returns `None` only for a source-less reading and matches a blank gold page to this source; new `_inherited_locator`; `_grid_readings` applies it to the live cell locator and to the `extractor_original` snapshot locator; `_reading_is_holdout` omits a reading that still has no source. `culvert.py` untouched, `_seed_region` untouched.
- `tests/test_eval.py` — `_designate_blank_page_run` (a dedicated helper beside `_real_id_score_run` that never plants gold page `1`), `test_score_matches_designate_blank_gold_page`, `test_score_grid_cell_without_source_is_not_holdout`; plus the grid-level `source` added to the `test_group_split_vector_vs_raster` fixture (see Deviations).

## Decisions Made

- **Blank gold page = this source.** `_seed_region` leaves `page: None` precisely because the tool never opened the document; treating that as "unmatchable" made the designate path extras-and-zero. The fix is in the matcher, not in `_seed_region`, so the blank page stays an honest record of what the tool did not look at.
- **The reading's missing source is now the only `None` case.** The old `if not source or not page` also refused a reading with no page; with blank-page gold in play, a page-less reading on the right source is legitimate and is admitted.
- **Inherit on both locators.** `_reading_locator` prefers `reading["reading"]["locator"]`, so inheriting only the live locator would leave the scored snapshot unattributable and the cell would be omitted for the wrong reason.
- **Omit, never keep.** The plan's must-have is explicit: a reading with no source after the inherit is not a hold-out extra. `bool(source) and source in holdout` is the whole change.
- **The `_real_id_score_run` helper was left planting page `1`.** Task 3 required it: the 13-08 names must keep exercising the page-equality path, so the blank-page case is a separate helper rather than an edit that would hide the old path.
- **EVAL-02 stays `not_measured`.** This plan builds the instrument; no hold-out was locked, no threshold was measured, and no report label was flipped.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The `test_group_split_vector_vs_raster` grid carried no grid-level `source`**

- **Found during:** Task 2 (inherit grid source/page and omit unattributable readings)
- **Issue:** That fixture wrote a grid named `g-1` with `page: 1` but **no** `source` key at all, and a cell locator `{page, bbox}` with none either. It only counted (`scan["table"]["n_records"] == 1`) because the old `_reading_is_holdout` kept sourceless readings — i.e. the test was green through the exact hole this plan closes. `culvert.propose_grid` always records `source` on the grid record, so the fixture was not the real producer shape (the WR-06 "planted/underspecified fixture hides the behaviour" class named in 13-VERIFICATION.md).
- **Fix:** added `"source": str(_recorded_source(run_dir))` to that grid fixture, with a comment naming the producer. The cell is now attributed through the inherited grid source and the test's assertions (`scan["table"]["n_records"] == 1`) hold for the real reason.
- **Files modified:** `tests/test_eval.py`
- **Verification:** `PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py -q` → 32 passed; full suite → 580 passed.
- **Committed in:** `7874ef9` (Task 2 GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Necessary for correctness of the suite, and squarely inside the plan's own premise (real grid cells carry their source on the grid record). No scope creep: no source file outside `eval.py` was touched, `culvert.py` was not retuned, and no dependency was added.

### Out-of-scope observations (not fixed)

- `13-VERIFICATION.md` still carries **WR-08** (`EVIDENCE_ARTEFACTS` in `eval.py` omits `parity.json`) and the EVAL-02 threshold row. Both are outside this plan's file/behaviour scope; not touched.
- `.gsd/dispatch-isolation-sentinel.json` is modified and `.planning/.tmp-*` plus `logs.txt` are untracked — orchestrator scratch, left untouched and unstaged.

## Issues Encountered

None. Both patches landed on the first GREEN attempt. The only iteration was the fixture correction above, found by running the module after the Task 2 patch rather than by a targeted test.

## Verification

| Check | Command | Result |
|-------|---------|--------|
| Task 1 target test | `PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py::test_score_matches_designate_blank_gold_page -q` | exit 0, 1 passed (RED before the patch: 1 failed) |
| Task 2 combined verify | `PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py -k "designate_blank_gold_page or grid_cell_without_source" -q` | exit 0, **2 passed** |
| Task 3 combined regression | `PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py -k "real_extractor_id or label_raw_exact or ignores_non_holdout or groups_without_gold or designate_blank_gold_page or grid_cell_without_source or requirement_rows_run02_empty_steps_not_measured" -q` | exit 0, **7 passed** |
| Whole eval module | `PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py -q` | 32 passed |
| Full suite regression | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` | **580 passed**, 0 failed (578 at 13-12 + 2 new) |
| `tests/golden/` untouched | `git diff --stat -- tests/golden/` | empty (both in Task 1 and Task 3) |

Tracer feedback gate (Task 1 is `type="tracer"`): auto mode is inactive (`_auto_chain_active` false, `auto_advance` false) and `human_verify_mode` is `end-of-phase` with an automated-only `<verify>`, so the verify block was re-run after the GREEN commit — both commands clean, no failing end-to-end verification — and execution continued into the expansion task with no checkpoint.

## Authentication gates

None. No host session, no elicitation, no approval token was involved: this plan changes only in-process matching and attribution over recorded JSON.

## Known Stubs

None. No hardcoded empty values, placeholder text, or unwired data source was introduced. The omission branch is a real verdict derived from the recorded source, not an empty stand-in, and no test was `xfail`ed or skipped.

## Threat Flags

None. No new trust boundary was introduced. T-13-13-01 (blank gold page matches this source) is mitigated by the named designate-blank-page test; T-13-13-02 (sourceless grid cells) by the inherit plus the omit, with the named grid-cell test; T-13-13-03 (gold.json) held — `_seed_region` still leaves the page blank and nothing pre-fills gold; T-13-SC held — no package was installed or added.

## Requirement status

| Requirement | Label | Basis |
|-------------|-------|-------|
| EVAL-02 | `not_measured` (REQUIREMENTS.md stays **Pending**) | The designate → extract matching instrument now works on the real artefact shapes, but no locked independent hold-out exists (D-01 = `none` at 13-06/13-09), so nothing has been measured against the locked thresholds |

`requirements mark-complete` was **not** run, following the 13-06, 13-11 and 13-12 precedent: a plan declaring a requirement ID records which requirement it *addresses*, not that the acceptance criterion is satisfied. Fixing the matcher makes the EVAL-02 cell readable; it does not produce a score. `requirements-completed` is therefore omitted from this SUMMARY's frontmatter rather than copied from the plan, because there is no honest reading on which it is true (13-VERIFICATION.md reached the same conclusion about 13-08's copy).

## Next Phase Readiness

- Both remaining reproduced CR-01 beats (designate-blank-page gold, sourceless grid cell) are closed at the D-10 instrument layer; the next EVAL-02 work needs a **locked independent hold-out**, which is the engineer's D-01 decision and remains open.
- Phase 13's acceptance blockers are unchanged by design: EVAL-01 `accuracy_not_demonstrated`, EVAL-02 `not_measured`, EVAL-03 `not_measured`, AGY-02 `pending_host_evidence`, RUN-02 `pending_host_evidence`.
- Still open and not touched here: WR-08 in `13-VERIFICATION.md` (`EVIDENCE_ARTEFACTS` does not cover `parity.json`), and the stale kcs MCP cache AGY must reload before either E2E case can be driven.

---

## Self-Check: PASSED

- `src/kcs_core/eval.py` defines `_match_by_source_page`, `_inherited_locator`, `_grid_readings`, `_reading_is_holdout`
- `tests/test_eval.py` defines `test_score_matches_designate_blank_gold_page` and `test_score_grid_cell_without_source_is_not_holdout`
- Commits `815cb85` (RED), `11e9cd1` (GREEN), `2a5199e` (RED), `7874ef9` (GREEN) exist on `docs/phase-07-context`
- Target tests exit 0; Task 3 combined selection 7 passed; full suite 580 passed
- `git diff --stat -- tests/golden/` is empty

---

*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-20*
