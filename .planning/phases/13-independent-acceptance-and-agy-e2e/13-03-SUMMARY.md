---
phase: 13-independent-acceptance-and-agy-e2e
plan: 03
subsystem: testing
tags: [eval, scoring, extractor-original, cannot-score, decimal, append-only, parity, cli, mcp]

requires:
  - phase: 13-01
    provides: the scoring catalogue (prepare/designate/label contract) and the Wave-0 test names
  - phase: 13-02
    provides: designate_sources, write_gold_sheet, ingest_gold_sheet, lock_catalog and the locked gold answers
  - phase: 09
    provides: extractor_original snapshots on culvert proposals/grids and the MATCHING-RULES contract
provides:
  - "score(): EVAL-02 scorer over extractor_original with cannot_score, one-to-one matching, group split, simultaneous thresholds, label/table series, gt_correct and sample limits"
  - "THRESHOLDS, run/eval/scores.json, append_score_history -> run/eval/score_history.json, append_gold_dispute -> run/eval/gold_disputes.json"
  - "op_eval_score, CLI kcs eval --score, MCP eval_score with three-driver parity on cannot_score"
affects: [13-04, 13-06, 13-07]

actuals:
  tokens: 12547
  tasks: 3
  commits: 6
  plan_head_before: 0cd6e0d

tech-stack:
  added: []
  patterns:
    - "One scorer function, three readers: op, CLI and MCP call kcs_core.eval.score and add no rule of their own"
    - "Snapshot-only scoring: the live raw/value feeds the manual fact, never the score"
    - "Zero denominator is cannot_score with JSON-null ratios, never a hundred and never ok"
    - "Append-only history in the golden_gate._append_state shape; a re-score is a new row"

key-files:
  created: []
  modified:
    - src/kcs_core/eval.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_eval.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "manual_rate is the COUNT of readings whose live raw differs from extractor_original.raw (Decimal string); the share is reported beside it as manual_share because the Wave-0 contract compares manual_rate to a count"
  - "manual_share is 0 when there is no reading at all; the count stays honest at 0"
  - "denominator is the mẫu số as a Decimal string and coverage_denominator the same count as an integer — the locked tests compare one with the string 0 and the other with a number"
  - "Only the coverage (mẫu số) and exactness denominators being zero yields cannot_score; an abstain reading leaves the exactness denominator only and its gold field keeps its place in coverage"
  - "An unmatched reading is extra_proposal and a second reading on the same gold field is duplicate_proposal; neither can raise coverage"
  - "The locator error class is emitted only when BOTH sides carry a structured locator — an engineer's locator text is report content, never a mismatch"

patterns-established:
  - "Score payload: status/exactness/coverage/gt_correct/manual_rate/manual_share/denominator/coverage_denominator/exactness_denominator/n_gold/n_records/records plus the label and table series per group"
  - "Error rows carry the report's nine D-11/D-12 columns (file, page, region, error_class, gold, extractor_original, locator_gold, locator_extractor, image)"
  - "op shape for a measurement: source check, domain call, history append, ok only on a measured_pass"

requirements-completed: [EVAL-02]

coverage:
  - id: D1
    description: "score() judges the extractor_original snapshot only, matches one-to-one and returns cannot_score with null ratios on a zero denominator"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_cannot_score_zero_denominator"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_extractor_original_only_ignores_edits"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_one_to_one_extra_is_error"
        status: pass
    human_judgment: false
  - id: D2
    description: "Vector/scan groups and label/table series score separately with simultaneous thresholds; sample limits, gt_correct and the manual share are reported beside them"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_group_split_vector_vs_raster"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_thresholds_simultaneous_and"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_score_accompanying_metrics_and_history"
        status: pass
    human_judgment: false
  - id: D3
    description: "Score history is append-only (a later pass never erases a failed row) and a D-16 gold dispute is a ticket beside the locked gold, never an edit of it"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_score_accompanying_metrics_and_history"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_manual_rate_from_raw_diff"
        status: pass
    human_judgment: false
  - id: D4
    description: "eval_score is on op, CLI and MCP and all three agree after normalize_payload; unlocked and cannot_score stay paused"
    requirement: EVAL-02
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_eval_score_cannot_score"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D5
    description: "The measured EVAL-02 hold-out numbers themselves (exactness >= 0.98 vector / 0.95 scan and coverage >= 0.80 / 0.70 on the independent samples)"
    requirement: EVAL-02
    verification: []
    human_judgment: true
    rationale: "No independent hold-out has been designated or answered yet (D-01); the scorer is proven on synthetic gold, the numbers can only come from a real locked run and are 13-06's measurement."

duration: 14 min
completed: 2026-09-19
status: complete
---

# Phase 13 Plan 03: EVAL-02 scorer Summary

**One scorer over `extractor_original` that cannot report a hundred on an empty denominator, cannot credit an engineer's edit as extractor success, and keeps a failed slice failed in append-only history while the other locked slices still score.**

## Performance

- **Duration:** 14 min
- **Started:** 2026-09-19T16:38:16Z (approximate: measured from the previous plan's close-out commit)
- **Completed:** 2026-09-19T16:52:45Z
- **Tasks:** 3 (each RED → GREEN, 6 commits)
- **Files modified:** 6

## Accomplishments

- `score(run_dir)` refuses anything but a `locked` catalogue and scores every reading on its `extractor_original` snapshot: `reading` IS the recorded machine reading, the live `raw`/`value` only feeds the manual fact, so an edit after the snapshot changes the manual rate and never the score (T-13-03).
- Matching is one-to-one with the closed D-11 vocabulary: an unmatched reading is `extra_proposal`, a second reading on the same gold field is `duplicate_proposal`, and neither can raise coverage. `number`/`unit`/`component`/`row_col`/`locator` cover a matched-but-wrong reading, and a locator mismatch needs a structured locator on both sides.
- Coverage denominator is the **locked eligible critical field set**, not the list of fields the extractor happened to read, so a rejected or hard region stays in the denominator; an abstain reading leaves the exactness denominator only (`cannot_score` is decided before any division, and returns JSON-null ratios).
- Vector and scan score in separate groups and label vs table are separate series inside each group (an embedded image table is a `table` reading even when the file also carries vector text), with `sample_limits`, `gt_correct` (correct over ALL gold critical fields) and the manual count/share reported beside the ratios — and the group pass is still an exactness AND coverage gate.
- `run/eval/score_history.json` is append-only in the `golden_gate._append_state` shape: a re-score is a new row and a `below_threshold` row survives a later `measured_pass`, while `run/eval/gold_disputes.json` collects D-16 tickets without ever touching `gold.json`.
- `eval_score` is on all three drivers (`op_eval_score`, `kcs eval --score`, MCP `eval_score`) over the one core function; `ok` only for an overall `measured_pass`, `cannot_score`/`below_threshold`/unlocked all pause with the named group as their checkpoint.

## Task Commits

Each task was one RED commit followed by one GREEN commit:

1. **Task 1: cannot_score, extractor_original-only, one-to-one**
   - `2f17d0e` (test) — failing fixtures/contracts for the three behaviours
   - `3ff5431` (feat) — `score()` core over `extractor_original`
2. **Task 2: Group split, manual rate, simultaneous thresholds, history**
   - `5443e7b` (test) — failing series/sample-limit/history contracts
   - `449d13d` (feat) — series, sample limits, gt_correct, append-only history, gold disputes
3. **Task 3: op_eval_score, CLI, MCP**
   - `932d917` (test) — failing tool surface + three-driver parity
   - `5657679` (feat) — `op_eval_score`, CLI `--score`, MCP `eval_score`

**Plan metadata:** this SUMMARY + STATE.md + ROADMAP.md (docs commit)

## Files Created/Modified

- `src/kcs_core/eval.py` — the EVAL-02 scorer: `THRESHOLDS`, `score_path`/`score_history_path`/`gold_disputes_path`, `_scored_reading`, `_field_readings`/`_grid_readings` (via `culvert.load_proposal`/`load_grid`), `_critical_fields`, `_group_maps`, `_match_gold`, `_mismatch_class`, `_record_of`, `_error_row`, `_measure`/`_series`/`_group_payload`, `_sample_limits`, `score`, `append_score_history`, `append_gold_dispute`, `load_gold_disputes`
- `src/kcs_core/ops.py` — `op_eval_score` + `_score_blockers`
- `src/kcs_cli/main.py` — `--score` action and its `_cmd_eval` arm
- `src/kcs_mcp/server.py` — `eval_score` typed tool
- `tests/test_eval.py` — `_locked_score_run` fixture; scorer contracts (group split now scores an embedded OCR grid cell)
- `tests/test_kcs_mcp.py` — `INTEGRATE_TOOLS` + `test_parity_eval_score_cannot_score` (op/CLI/MCP parity, unlocked stays paused)

## Decisions Made

- `manual_rate` is the **count** of readings whose live `raw` differs from `extractor_original.raw`, as a Decimal string; the share is reported beside it as `manual_share` (`0` when there is no reading). The Wave-0 contract compares `manual_rate` to `len(derived)`, so the count is the operative reading of the two phrasings in the plan.
- `denominator` is the mẫu số as a Decimal string (`"0"` ⇒ `cannot_score`) and `coverage_denominator` the same count as an integer; the locked tests compare one with `"0"` and the other with a number, so both forms are emitted from one quantity.
- The `locator` error class fires only when both the gold answer and the reading carry a structured locator: an engineer's locator text is report content, not a mismatch, otherwise every matched row would be an error.
- Abstain / rejected readings are excluded from exactness but their gold field keeps its place in the coverage denominator and the numerator skips them — a rejected region lowers coverage rather than hiding in it.
- A table grid with no `extractor_original` (the vector grid path) is its own recorded reading; nothing rewrites a persisted grid, and the OCR path is scored on its snapshot.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Wave-0 scorer fixtures had no records to score**
- **Found during:** Task 1 (RED phase)
- **Issue:** `test_extractor_original_only_ignores_edits` asserts `manual_rate == "1"` and reads `groups["vector"]["records"][0]`, and `test_one_to_one_extra_is_error` asserts an `extra_proposal`/`duplicate_proposal` error row, but the shared helper `_locked_catalog_run` builds a run with **no** designated source, region, gold answer or persisted proposal. No honest implementation can produce a record (let alone an edited one) from an empty run, and inventing records from `run.json` sources would inflate real denominators — exactly what EVAL-02 forbids.
- **Fix:** Added `_locked_score_run`, which writes the fixture those assertions describe: one designated hold-out source, two answered critical fields, and three persisted proposals — one exact, one whose live `raw` was typed over while its `extractor_original` snapshot holds the machine reading, and one with no source field at all. `test_extractor_original_only_ignores_edits`, `test_one_to_one_extra_is_error`, `test_manual_rate_from_raw_diff` and `test_thresholds_simultaneous_and` now use it. **No assertion was changed or weakened** — the additions make assertions that were previously unsatisfiable (or vacuous) actually exercise the D-02/D-13 behaviour.
- **Files modified:** tests/test_eval.py
- **Verification:** the four tests were RED before the scorer existed and pass after; `test_manual_rate_from_raw_diff` now derives the manual set from a non-empty record list instead of comparing two empty lists.
- **Committed in:** `2f17d0e` (RED commit, before the scorer existed)

**2. [Rule 2 - Missing Critical] `_field_readings` loaded every proposal twice**
- **Found during:** Task 1 (GREEN phase, self-review)
- **Issue:** the first draft called `culvert.load_proposal` once for the record and again for its `evidence_id`, re-reading and re-parsing every JSON file.
- **Fix:** one call per file into a local, then `_reading(...)`.
- **Files modified:** src/kcs_core/eval.py
- **Verification:** the three Task 1 tests still pass; `ruff check` clean.
- **Committed in:** `3ff5431`

**3. [Rule 1 - Bug] Dead row/column comparison in `_mismatch_class`**
- **Found during:** Task 1 (GREEN phase, self-review)
- **Issue:** the first draft's `row_col` branch compared a cell's row index with itself (always true), so it could never fire and the class was unreachable.
- **Fix:** compare the gold field's `row`/`col` against the reading's when both are present, and carry `row`/`col` on the critical fields.
- **Files modified:** src/kcs_core/eval.py
- **Verification:** `_mismatch_class` is reachable for a table reading with a recorded row/col; tests pass.
- **Committed in:** `3ff5431`

---

**Total deviations:** 3 auto-fixed (1 blocking fixture gap, 1 missing critical, 1 bug)
**Impact on plan:** No scope creep. Deviation 1 is the only change to a Wave-0 test file and is recorded in `key-decisions`; it added fixture state, never assertion text. Deviations 2 and 3 are internal clean-ups inside the new scorer.

## Issues Encountered

- `requirements.ready-ids` reports `0/1` for EVAL-02: five plans in this phase declare it (13-01, 13-02, 13-03, 13-04, 13-06), so the shared-ID gate (#2388) keeps REQUIREMENTS.md from flipping EVAL-02 to Complete until the last declaring plan (13-06, the real hold-out measurement) has its SUMMARY. This plan deliberately did **not** force the checkbox.
- The full suite runs 544 passed / 4 failed; all four failures are the 13-04 Wave-0 names (`unresolved_critical`, `extract_host_log`, `evidence_links`, `parity_table`), which that plan owns. No regression from this plan.
- The realized diff is ~12.5K tokens against a 60K estimate (confidence `low`). The scorer came out much smaller than estimated because the group/series/threshold logic reuses one `_measure` helper instead of three parallel scorers.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None. No placeholder values, no empty-initialized data flowing to a report, no skipped tests, no unrun `<verify>`: all three task verifies and both plan-level verifications were executed and passed.

## Threat Flags

None - no new network endpoint, auth path, file-access pattern or schema at a trust boundary. The scorer reads only persisted artefacts inside the run and writes only `run/eval/*.json` through the existing `require_run_artifact` guard.

## Next Phase Readiness

- 13-04 can render the D-10 `Điểm` sheet and the EVAL-02 Status cell straight from `run/eval/scores.json`: the overall `status` uses the same `cannot_score` / `below_threshold` / `measured_pass` labels, and `gt_correct`, `sample_limits`, the label/table series and the Decimal-string ratios are all present. `run/eval/gold_disputes.json` rows are ready for the D-16 report section.
- EVAL-02 itself stays **Pending** in REQUIREMENTS.md: this plan proves the scorer on synthetic gold, and the measured numbers need the independent hold-out samples that D-01/13-06 still has to designate, answer and lock.
- No blockers introduced by this plan; `kcs_core.eval.score` is the single scoring path for CLI, MCP and any later report writer.

---
*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-19*

## Self-Check: PASSED

- `13-03-SUMMARY.md` exists on disk
- All six task commits exist (`2f17d0e`, `3ff5431`, `5443e7b`, `449d13d`, `932d917`, `5657679`)
- All four task acceptance criteria re-run: `test_typed_tools_not_dispatcher`, `test_parity_eval_score_cannot_score`, the Task 1 `-k` selection and the Task 2 selection all PASS
- Plan `<verification>` re-run: the EVAL-02 Wave-0 `-k` union + `catalog_unlocked` → 8 passed; typed-tools includes `eval_score`
- `commits: 6` measured from the persisted ledger base `0cd6e0d` (`git rev-list --count 0cd6e0d..HEAD`), not narrated
