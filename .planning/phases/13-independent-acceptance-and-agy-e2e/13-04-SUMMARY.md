---
phase: 13-independent-acceptance-and-agy-e2e
plan: 04
subsystem: testing
tags: [eval, acceptance-report, d10, d11, d12, d15, d16, host-log, parity, evidence-links, region-png, cli, mcp, tdd]

requires:
  - phase: 13-01
    provides: the D-10 closed label set, the 13-01 tracer Status values and the Wave-0 test names this plan has to satisfy
  - phase: 13-02
    provides: the locked catalogue and gold answers the report's EVAL-01/EVAL-02 cells read
  - phase: 13-03
    provides: score(), run/eval/scores.json, the score history and the D-16 gold-dispute tickets
  - phase: 12
    provides: verify_reference, official_blockers, release_payload/export_manifest and the culvert_release token — the three legs EVAL-03 is bound to
  - phase: 09
    provides: the extractor_original snapshots the Lỗi sheet prints beside the engineer's gold
provides:
  - "unresolved_critical(run_dir, export_id): the EVAL-03 predicate — verify_reference closed AND official_blockers empty AND the culvert_release token current, with no second verification path (D-15)"
  - "write_report(): Markdown opening with the D-10 table, plus a new xlsx (Trạng thái / Điểm / Lỗi) whose EVAL-01/02/03 cells are DERIVED from catalog.status, scores.json and the release gate"
  - "Lỗi rows grouped file -> page -> region with the nine D-11/D-12 columns and a run-relative image link per row"
  - "write_region_image() (hashed new PNG under run/eval/regions, refuses an existing clip) and evidence_links() (every artefact + every region PNG with its sha256)"
  - "extract_host_log(): read-only AGY conversation extract labelled printable_string_not_schema_stable, and parity_table(): step-indexed CLI/MCP comparison naming the first diverging step"
  - "op_eval_host_log, op_eval_parity, CLI kcs eval --host-log/--db and --parity-table, MCP eval_host_log/eval_parity — three drivers over one core (AGY-02, RUN-02)"
affects: [13-06, 13-07]

actuals:
  tokens: 17245
  tasks: 3
  commits: 9
  plan_head_before: 3f1b51a

tech-stack:
  added: []
  patterns:
    - "A D-10 Status cell is DERIVED from a run artefact (catalog.json / scores.json / the release gate) or it stays the 13-01 tracer value — never re-pinned in ops.py (D-10)"
    - "One predicate, three existing legs: EVAL-03 calls verify_reference + official_blockers + the release token, and never re-derives any of them (D-15)"
    - "Report rows link local hashed paths; nothing is embedded and nothing leaves the machine (D-12)"
    - "An untrusted host store is read through sqlite mode=ro, and the extract labels its own extraction kind instead of implying a schema (T-13-01, D-07)"

key-files:
  created:
    - .planning/phases/13-independent-acceptance-and-agy-e2e/deferred-items.md
  modified:
    - src/kcs_core/eval.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_eval.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "unresolved_critical re-checks the release token beside official_blockers even though official_blockers already consults release_token_current: three readable legs in one function, and the duplication can only make EVAL-03 more conservative than the gate, never greener (D-15)"
  - "op_eval_host_log adds n_rows to the extract payload — the op envelope summarises the count while the artefact keeps the rows themselves"
  - "write_region_image is a spec'd public helper exercised by its own test but not yet called by write_report: the report links the image each error row ALREADY recorded, and 13-07's real runs render clips for fields that recorded none (logged to WINDOWS.md)"
  - "report.md and report.xlsx are written before evidence_links(run_dir) runs, so the two report artefacts hash themselves into their own evidence list"
  - "EVAL-03 is not_measured with no export id at all, and preparing whenever any leg fails — a run whose reference is open, whose staged set has a blocker or whose token is stale can never print measured_pass"
  - "parity_table reads the recorded run/eval/cli_steps.json and mcp_steps.json rather than replaying anything: a comparison tool that re-ran commands could mint a second approval, and 13-07 records the lists itself"
  - "a missing step list pauses with the exact path it expected instead of comparing against an empty list, so an unrecorded driver is never reported as agreeing"

patterns-established:
  - "Report evidence block: write_report returns {generated_at, markdown, workbook, requirements, evidence} and evidence is the hashed EVIDENCE_ARTEFACTS list plus every region PNG"
  - "Host-log artefact shape: {extraction_kind, db_sha256, rows:[{idx, tool, arguments, envelope}]}"
  - "Parity artefact shape: {diverging_step, match, n_steps, steps:[{step, name, match, differences}]} over status/data/errors/checkpoints only"

requirements-completed: [EVAL-01, EVAL-02, EVAL-03, AGY-02, RUN-02]

coverage:
  - id: D1
    description: "Lỗi sheet rows are grouped file -> page -> region and carry error_class, gold, extractor_original, local gold locator, local extractor locator and a run-relative image path"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_report_error_rows_sorted_and_linked"
        status: pass
    human_judgment: false
  - id: D2
    description: "Region clips are NEW hashed PNG files under run/eval/regions, rendered from the recorded rect of a source whose bytes still hash, and an existing clip is refused rather than overwritten"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_write_region_image_new_hashed_file"
        status: pass
    human_judgment: false
  - id: D3
    description: "evidence_links hashes every local artefact the acceptance rests on (catalogue, gold, scores, host log, report pair, every region PNG) and nothing is uploaded"
    requirement: AGY-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_evidence_links_hash_match"
        status: pass
    human_judgment: false
  - id: D4
    description: "EVAL-03 is bound to the release gate through one call: verify_reference closed, official_blockers empty and the culvert_release token current, with a missing export staying not_measured and every failed leg staying preparing"
    requirement: EVAL-03
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_unresolved_predicate_matches_release_gate"
        status: pass
      - kind: integration
        ref: "tests/test_culvert_reconcile.py -k reference (4 passed) and tests/test_culvert_output.py -k doc07 (17 passed)"
        status: pass
    human_judgment: false
  - id: D5
    description: "The D-10 table derives EVAL-01 from catalog.status, EVAL-02 from scores.json and EVAL-03 from the release gate, and a locked catalogue / closed reference can no longer leave the 13-01 tracer Status in place"
    requirement: EVAL-01
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_unresolved_predicate_d10_status_from_scores_and_reference"
        status: pass
    human_judgment: false
  - id: D6
    description: "A D-16 gold dispute is printed as a ticket section of the report and never rewrites the locked gold.json"
    requirement: EVAL-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_report_gold_disputes_never_rewrite_gold"
        status: pass
    human_judgment: false
  - id: D7
    description: "The host's own call record is extracted read-only from the AGY conversation store and labelled printable_string_not_schema_stable, leaving the store byte-identical"
    requirement: AGY-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_host_log_extracts_call_mcp_tool and tests/test_eval.py#test_host_log_reads_the_host_own_call_line"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_eval_host_log"
        status: pass
    human_judgment: false
  - id: D8
    description: "parity_table compares the two recorded step lists step by step, drops only the transport keys and names the first diverging step; op/CLI/MCP all route through it (RUN-02)"
    requirement: RUN-02
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_parity_table_names_diverging_step"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_table_op_reads_the_recorded_step_lists and tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D9
    description: "The real AGY host evidence itself: a real host session's screenshots plus a REAL closed OFFICIAL set end-to-end (the plan's two flagged assumptions)"
    requirement: AGY-02
    verification: []
    human_judgment: true
    rationale: "13-04 proves the reader, the parity comparator and the EVAL-03 binding on synthetic stores and synthetic runs; the real conversation DB, the real host UI screenshots and a real closed official export set are 13-07's E2E case (plan must_haves name both as flagged-assumption probes)."

duration: 12 min
completed: 2026-09-20
status: complete
---

# Phase 13 Plan 04: Independent Acceptance and AGY E2E Summary

**An acceptance report whose EVAL-01/02/03 cells are derived from the run's own artefacts, whose Lỗi sheet walks errors by file/page/region with a hashed local PNG, and whose AGY host-log and CLI/MCP parity adapters read recorded evidence instead of re-deciding anything.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-09-20T00:01:00+07:00 (ledger base commit `3f1b51a`)
- **Completed:** 2026-09-19T17:13:00Z
- **Tasks:** 3 (each RED → GREEN, 6 commits)
- **Files modified:** 6 (+1 phase note, `deferred-items.md`)

## Accomplishments

- `unresolved_critical(run_dir, export_id)` is the EVAL-03 predicate and **only** three existing gates: `culvert_reconcile.verify_reference` must return a CLOSED set without raising (`ReconcileError` is `preparing` with its divergences, never a pass), `culvert_output.official_blockers(run_dir, export_id)` must be empty, and a `culvert_release` row must still hash `release_payload(export_id, export_manifest(...))`. No export id at all is `not_measured`; every failed leg is `preparing`. There is no second verification path and no number is recomputed (D-15, D-16, T-13-04).
- The D-10 per-requirement table is still the report's first section, and its cells are now **derived**: EVAL-01 is `catalog.status` mapped onto the closed label set (`accuracy_not_demonstrated` / `preparing` / `measured_pass`), EVAL-02 is the overall `scores.json` status with its non-passing groups named as blockers, EVAL-03 is `unresolved_critical` through the existing release gate. A run with no `scores.json` or no export keeps `not_measured`; a locked catalogue or a closed released set can no longer leave the 13-01 tracer Status in place. A status outside the closed set is clamped to `not_measured` rather than printed (D-10, EVAL-01/02/03).
- The new workbook carries the D-11/D-12 Lỗi sheet: rows sorted file → page → region, each with `error_class`, the engineer's gold, the extractor's `extractor_original`, the gold locator and the extractor locator kept distinct, and a run-relative image path. Plus a Điểm sheet (one row per group, one per label/table series, one naming the sample-size limits, ratios left as the scorer's Decimal strings) and the D-16 gold-dispute tickets as a Markdown section that is printed, never applied (D-11, D-12, D-16).
- `evidence_links(run_dir)` hashes every artefact the acceptance rests on — catalogue, gold, scores, host log, the report pair **and every region PNG** — and `write_region_image(run_dir, field)` renders a clip only from a rect the field actually recorded, from a source whose bytes still hash, refusing to overwrite an existing clip (T-13-02, T-13-07).
- `extract_host_log(host_db, out_path)` opens the AGY conversation store through a `sqlite3` `mode=ro` URI, scans each `step_payload` for balanced printable JSON objects beside `call_mcp_tool`, and writes `{extraction_kind: printable_string_not_schema_stable, db_sha256, rows:[{idx, tool, arguments, envelope}]}` — the store is byte-identical afterwards. `parity_table(left, right)` compares two recorded step lists on `status/data/errors/checkpoints` after dropping only `PARITY_TRANSPORT_KEYS` and names the FIRST diverging step, not a totals line (T-13-01, T-13-05).
- All of it is on three drivers over one core: `op_eval_host_log` / `op_eval_parity`, CLI `kcs eval --host-log --db` / `--parity-table`, MCP `eval_host_log` / `eval_parity` (registered before `host_probe`, both in `INTEGRATE_TOOLS`), with op/CLI/MCP agreeing after `normalize_payload`.

## Task Commits

Each task was one RED commit followed by one GREEN commit:

1. **Task 1: Grouped error table, region PNGs, evidence links**
   - `a675dcf` (test) — failing region-image, evidence-link and Lỗi-row contracts
   - `05e103d` (feat) — `write_region_image`, `evidence_links`, sorted Lỗi rows, Điểm rows, dispute section
2. **Task 2: EVAL-03 predicate, D-10 Status cells, host log, parity table**
   - `2d41020` (test) — failing EVAL-03 predicate, host-log extract and D-10 Status contracts
   - `889e6ea` (feat) — `unresolved_critical` + the derived Status/Diem cells, `extract_host_log`, `parity_table`
3. **Task 3: Host-log and parity on op, CLI and MCP**
   - `a212894` (test) — failing host-log and parity driver contracts
   - `e5571a9` (feat) — `op_eval_host_log`, `op_eval_parity`, CLI flags, MCP tools before `host_probe`

**Plan metadata:** `0c000f2` (this SUMMARY + `deferred-items.md`) and `f1a67e6` (STATE.md + ROADMAP.md + WINDOWS.md)

## Files Created/Modified

- `src/kcs_core/eval.py` — `_score_row`/`_reference_row`/`requirement_rows` derivation, `_release_token_current`, `unresolved_critical`, `HOST_LOG_KIND`/`host_log_path`/`steps_path`/`_balanced_end`/`_json_objects`/`extract_host_log`, `PARITY_TRANSPORT_KEYS`/`PARITY_ENVELOPE_KEYS`/`_parity_payload`/`_parity_step`/`parity_table`, `regions_dir`/`region_image_path`/`write_region_image`, `EVIDENCE_ARTEFACTS`/`evidence_links`, `_page_sort`/`_error_sort_key`/`_error_rows`/`_score_rows`, `_render_markdown` + `write_report` returning `{generated_at, markdown, workbook, requirements, evidence}`
- `src/kcs_core/ops.py` — `op_eval_host_log`, `op_eval_parity` (source check, one core call, paused on divergence or a missing step list)
- `src/kcs_cli/main.py` — `--host-log`/`--db`/`--parity-table` in the exclusive `kcs eval` action group and their `_cmd_eval` arms
- `src/kcs_mcp/server.py` — `eval_host_log(run, db)` and `eval_parity(run)` typed tools registered before `host_probe`
- `tests/test_eval.py` — `_renderable_run` (a real in-test PDF), `test_write_region_image_new_hashed_file`, `test_report_error_rows_sorted_and_linked`, `test_report_gold_disputes_never_rewrite_gold`, `test_host_log_extracts_call_mcp_tool`, `test_host_log_reads_the_host_own_call_line`, `test_evidence_links_hash_match`, `test_parity_table_names_diverging_step`, `_status_cells`/`_assert_status`, `test_unresolved_predicate_d10_status_from_scores_and_reference`, extended `test_unresolved_predicate_matches_release_gate`
- `tests/test_kcs_mcp.py` — `_agys_conversation_store`, `test_parity_eval_host_log`, `test_parity_table_op_reads_the_recorded_step_lists`, `INTEGRATE_TOOLS` + `eval_host_log`/`eval_parity`
- `.planning/phases/13-independent-acceptance-and-agy-e2e/deferred-items.md` — the one out-of-scope lint finding (pre-existing E741 in `_pdf_pick`)

## Decisions Made

- **EVAL-03's third leg is re-checked inside `unresolved_critical`** even though `official_blockers` already consults `culvert_output.release_token_current`. The duplication buys a predicate whose three D-15 legs are readable in one function, and it can only make EVAL-03 more conservative than the gate — it can never turn a blocked export green. It is not a second verification path: it reads the same `approvals.json` rows with the same `profile.token_valid`.
- **`write_region_image` is not called by `write_report`.** The plan lists it as a provided helper; the report links the image each error row already recorded (the run's own evidence), and rendering a clip for a field that recorded no rect would need the source page the error path may not have. 13-07's real runs call it for fields whose clip does not exist yet. Recorded in `key-decisions` and appended to `.planning/WINDOWS.md` as an open `deviation` so the ship gate sees it.
- **`op_eval_host_log` adds `n_rows`** to the extract payload — the artefact keeps the rows, the envelope summarises the count, matching how `op_eval_score` returns the whole score record rather than a pointer.
- **`op_eval_parity` reads recorded lists, never replays commands** (`run/eval/cli_steps.json`, `run/eval/mcp_steps.json`). 13-07 writes those lists; a parity tool that re-ran the commands itself could mint a second approval, which is exactly what RUN-02 must not do.
- **A missing step list pauses with the path it expected** (`... no recorded step list at <run>/eval/cli_steps.json ...`) instead of comparing against an empty list — an unrecorded driver must not read as "agrees".
- **`report.md`/`report.xlsx` are written before `evidence_links` runs**, so the report pair hashes itself into its own evidence block. `EVIDENCE_ARTEFACTS` therefore lists them with kinds `report` and `report_workbook`.
- **A report status outside the D-10 closed set is clamped to `not_measured`** rather than printed: the report may carry only contract labels, and a test name is never evidence for one (D-10).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The locked-gold "closed reference is ok" case could not import the Phase 12 fixture run**
- **Found during:** Task 2 (RED phase)
- **Issue:** `test_unresolved_predicate_d10_status_from_scores_and_reference` needs a run whose EVAL-03 leg is genuinely `ok` (closed reference **and** empty `official_blockers` **and** a current release token) so that the Status cell must leave the 13-01 tracer value. The obvious fixture is `_releasable_run` from `tests/test_culvert_output.py`, but pytest is configured `--import-mode=importlib` with `pythonpath=["src"]`, so `import test_culvert_output` raises `ModuleNotFoundError` — cross-module test reuse is impossible in this repo (verified empirically).
- **Fix:** the ok-true case plants its own state in-test: `monkeypatch.setattr(culvert_output, "official_blockers", lambda *a, **k: [])` plus an `approvals.json` row whose `culvert_release` token hashes `release_payload("export-1", {})`, with `monkeypatch.undo()` followed by a real-blocker case so the paused path is asserted against the real gate too. **No assertion was weakened** — the ok-true branch is exercised through the same three-legged predicate the production path uses.
- **Files modified:** tests/test_eval.py
- **Verification:** `pytest tests/test_eval.py::test_unresolved_predicate_d10_status_from_scores_and_reference` was RED before `unresolved_critical`/the derived rows existed and passes now; the real-gate paused case and `-k reference` / `-k doc07` still pass.
- **Committed in:** `2d41020` (RED commit, before the predicate existed)

**2. [Rule 3 - Blocking] `ruff format` rewrote pre-existing hunks in tests/test_eval.py**
- **Found during:** Task 1 (GREEN phase)
- **Issue:** formatting the new test code also reformatted four pre-existing blocks because the project's `line-length` is 100 while that file was written at 88; the churn is whitespace-only and unrelated to this plan.
- **Fix:** kept the reformat (reverting it would have re-created the drift on the next format run) and verified the affected hunks contain no token changes. Formatting-only, no behaviour touched.
- **Files modified:** tests/test_eval.py
- **Verification:** `git diff` of those hunks is whitespace-only; the full suite passes.
- **Committed in:** `05e103d`

---

**Total deviations:** 2 auto-fixed (2 blocking)
**Impact on plan:** No scope creep. Deviation 1 is test-fixture state forced by the repo's pytest import mode — it adds state, never assertion text. Deviation 2 is whitespace-only.

## Issues Encountered

- **An `Edit` briefly deleted `def regions_dir(run_dir) -> Path:`** while inserting the new report section, leaving an orphaned docstring. Spotted immediately by reading the surrounding lines and restored in the same task, together with the EVAL-03 / AGY-02 / RUN-02 sections. No commit ever contained the broken state.
- **The Wave-0 substring guard** (`"pytest" not in text.lower()`) constrains every report string: no evidence line, blocker or checkpoint introduced by this plan names a test file or test name, so D-10 compliance is enforced by the existing 13-01 contract rather than by review.
- **`requirements.ready-ids` reports `0/5`** for this plan: EVAL-01/EVAL-02/EVAL-03/AGY-02/RUN-02 are each declared by several plans in Phase 13 (13-06 and 13-07 among them), so the shared-ID gate (#2388) keeps REQUIREMENTS.md from flipping any of them to Complete until the last declaring plan has its SUMMARY. `requirements mark-complete` nevertheless applied all five (it does not consult that gate), which would have claimed EVAL-02's measured thresholds and AGY-02's real-AGY run as satisfied; the REQUIREMENTS.md change was reverted with a targeted `git checkout -- .planning/REQUIREMENTS.md` and the five IDs stay **Pending**.
- **The realized diff is ~17.2K tokens against a 60K estimate** (confidence `low`). The estimate assumed three separate adapter layers; the actual work reuses one predicate, one extractor and one comparator, and the drivers are thin wrappers.
- **`ruff check` reports one E741 in `tests/test_kcs_mcp.py:1129`** (`l = ...` in `_pdf_pick`). Pre-existing since `dec9eee` (phase 07) and outside this plan's diff, so it was not touched; logged to the phase's `deferred-items.md`.
- **Full suite: 555 passed, 0 failed** (13-03 left 544 passed / 4 failed, the four failures being this plan's Wave-0 names, which now pass).

## User Setup Required

None - no external service configuration required.

## Known Stubs

None. No placeholder values, no empty-initialized data flowing to a report, no skipped tests, no unrun `<verify>`: all six task verifies and all plan-level verifications were executed and passed. The one open gap (`write_region_image` not yet wired into `write_report`) is a deliberate, tested, documented decision, not a stub — it is logged to `.planning/WINDOWS.md` as an open `deviation`.

## Threat Flags

None - no new network endpoint, auth path or trust-boundary schema. The one new untrusted input (the AGY conversation sqlite) is read through a `mode=ro` URI, its bytes are asserted unchanged by test, and the extract labels itself `printable_string_not_schema_stable` (T-13-01). Every new artefact is a new file inside the run directory reached through `require_run_artifact`, and nothing is uploaded (T-13-07, D-12).

## Next Phase Readiness

- **13-06** can read `run/eval/scores.json` straight into the D-10 Điểm sheet and the EVAL-02 Status cell: the report now derives both from the score's own overall status, and the per-group blockers the report shows are the same `_score_blockers` names the op uses.
- **13-07** has everything its AGY E2E case calls: `write_region_image` for clips, `evidence_links` for the hashed evidence block, `extract_host_log` for the real conversation DB (copy it into the run first — the extractor only reads the file it is given), `parity_table` for the recorded `cli_steps.json` / `mcp_steps.json` pair, and `eval_host_log` / `eval_parity` on MCP and the CLI.
- **EVAL-01/02/03, AGY-02 and RUN-02 stay Pending in REQUIREMENTS.md** until the last declaring plan (13-06/13-07) lands its SUMMARY — this plan proves every reader and binding on synthetic stores, and the real hold-out numbers, the real host session and a real closed OFFICIAL set are theirs.
- No blockers introduced. `unresolved_critical` is the ONLY EVAL-03 path, and it is three calls into Phase 12 gates — no parallel release logic exists to drift from them.

---
*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-20*

## Self-Check: PASSED

- `13-04-SUMMARY.md` exists on disk
- All six task commits exist (`a675dcf`, `05e103d`, `2d41020`, `889e6ea`, `a212894`, `e5571a9`)
- Task verifies re-run after GREEN: `-k evidence_links` 1 passed; `test_unresolved_predicate_d10_status_from_scores_and_reference` 1 passed; `test_typed_tools_not_dispatcher`+`test_parity_eval_host_log` 2 passed; `-k "unresolved_predicate or host_log or parity_table"` 5 passed; `test_culvert_reconcile.py -k reference` 4 passed; `test_culvert_output.py -k doc07` 17 passed; full suite 555 passed
- `commits: 9` measured from the persisted ledger base `3f1b51a` (`git rev-list --count 3f1b51a..HEAD` = 6 task commits + 2 docs commits + the correction commit that carries this line), not narrated
- `actuals.tokens: 17245` = chars/4 over the realized diff (`git diff 3f1b51a..HEAD -- src tests` = 68979 chars)
