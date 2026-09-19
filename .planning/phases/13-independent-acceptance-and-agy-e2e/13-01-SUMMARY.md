---
phase: 13-independent-acceptance-and-agy-e2e
plan: 01
subsystem: testing
tags: [eval, acceptance, mcp, cli, pytest, openpyxl, decimal, wave-0]

# Dependency graph
requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: ops.envelope/exit_code/resolve_run/_error_envelope, pdfimg.require_run_artifact, profile.summary_hash, run.start_run/verify_sources, golden_gate.CORE_VERSION, dossier._write_json_atomic, tests/test_kcs_mcp normalize_payload
provides:
  - "src/kcs_core/eval.py: EvalError, MATCHING_RULES_VERSION, catalog_path, prepare_catalog, requirement_rows, catalog_label, write_report, _refuse_eval_xlsx"
  - "run/eval/catalog.json with status accuracy_not_demonstrated | preparing | locked and a content-derived version"
  - "run/eval/report.md + run/eval/report.xlsx opening with the D-10 per-requirement table (no report PDF)"
  - "ops.op_eval_catalog / op_eval_report; CLI kcs eval --catalog|--report; MCP eval_catalog / eval_report"
  - "tests/test_eval.py Wave 0 contract for EVAL-01/02/03, AGY-02, RUN-02"
  - ".planning/phases/13-.../evidence/ tracked without any run artifact"
affects: [13-02, 13-03, 13-04, 13-05, 13-06, 13-07]

actuals:
  tokens: 11460
  tasks: 3
  commits: 4
plan_head_before: df57b4c3712059db9852c60b2df090615aeeb784

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Content-derived artefact version: version = '{status}-{summary_hash(body)[:12]}' over the identity body only (the culvert_reconcile._stamp shape); a stored lock survives only while the body still hashes to it"
    - "Eval-local new-file ladder (_refuse_eval_xlsx): require_run_artifact + refuse .xlsm + refuse an existing path, applied to both the Markdown and the workbook target"
    - "D-10 label mapping: catalog status -> label via CATALOG_LABELS (locked -> measured_pass), so no adapter re-derives a label"

key-files:
  created:
    - src/kcs_core/eval.py
    - tests/test_eval.py
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/.gitkeep
  modified:
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "A catalogue with no designated hold-out is accuracy_not_demonstrated and the op is paused (exit 2); ok is reachable only when the content still hashes to a locked version, so a missing sample can never be a green zero"
  - "op_eval_catalog exposes data.label (the D-10 label) alongside the raw catalog status, so the CLI and MCP print the contract label without re-deriving it"
  - "write_report derives the EVAL-01 cell from run/eval/catalog.json and treats a MISSING catalogue as the empty-hold-out case; EVAL-02/EVAL-03/AGY-02/RUN-02 stay not_measured until their owning plans (D-10 forbids a pytest name as evidence)"
  - "op_eval_report is paused unless EVAL-01 is measured: writing the report measures nothing, so ok never means the acceptance passed, and no PDF is produced for this report (D-09)"
  - "One _refuse_eval_xlsx helper guards both report targets (new file only), so a corrected report is a new versioned artefact rather than an overwrite (D-16)"

patterns-established:
  - "D-10 per-requirement head: conclusion + evidence + blockers per requirement, rendered once by requirement_rows() into both the Markdown table and the Trạng thái sheet"
  - "Wave 0 import-inside-body: every kcs_core.eval import lives in a test body so collection succeeds while later plans are unwritten, and no body is xfail"

requirements-completed: [EVAL-01, RUN-02]

coverage:
  - id: D1
    description: "A run with no designated hold-out reports accuracy_not_demonstrated through the catalogue, the op envelope (paused, D-01 checkpoint) and the CLI"
    requirement: EVAL-01
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_catalog_unlocked_accuracy_not_demonstrated"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_eval_catalog"
        status: pass
    human_judgment: false
  - id: D2
    description: "The acceptance report opens with the D-10 per-requirement status table, ships as a new Markdown + new xlsx (Trạng thái / Điểm / Lỗi), writes no PDF and refuses to overwrite itself"
    requirement: EVAL-01
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_catalog_unlocked_accuracy_not_demonstrated"
        status: pass
    human_judgment: false
  - id: D3
    description: "CLI kcs eval --catalog and MCP eval_catalog agree with op_eval_catalog after normalize_payload on status, data.label, checkpoints and errors"
    requirement: RUN-02
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_eval_catalog"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D4
    description: "Wave 0 contract names for the lock (13-02), scorer (13-03) and host-log/report/parity (13-04) work exist and collect, still RED by design"
    verification:
      - kind: unit
        ref: "PYTHONUTF8=1 uv run python -m pytest --collect-only tests/test_eval.py"
        status: pass
    human_judgment: true
    rationale: "The 12 remaining bodies are intentionally RED Wave-0 contracts; whether they fail for the RIGHT reason is only checkable once 13-02..13-04 implement the APIs they call."

duration: 9min
completed: 2026-09-19
status: complete
---

# Phase 13 Plan 01: Independent Acceptance and AGY E2E Summary

**No-hold-out scoring catalogue that is honest by construction: `accuracy_not_demonstrated` + paused envelope, a D-10 per-requirement acceptance report as new Markdown + new xlsx (never a PDF), and CLI/MCP parity through one op**

## Performance

- **Duration:** 9 min
- **Started:** 2026-09-19T16:10:45Z
- **Completed:** 2026-09-19T16:19:15Z
- **Tasks:** 3
- **Files modified:** 7 (1,038 insertions)

## Accomplishments

- `src/kcs_core/eval.py` lands `EvalError`, `MATCHING_RULES_VERSION`, `catalog_path`, `prepare_catalog`, `requirement_rows`, `catalog_label` and `write_report`. An empty hold-out list is `accuracy_not_demonstrated` with a blocker naming D-01; the version is `{status}-{summary_hash(body)[:12]}` over the identity body only, and a stored `locked` survives only while the body still hashes to it.
- `write_report` writes a NEW `run/eval/report.md` (utf-8) opening with the D-10 table `| ID | Status | Evidence | Blockers |` for EVAL-01/02/03, AGY-02, RUN-02, plus a NEW `run/eval/report.xlsx` with `Trạng thái` (same five rows), `Điểm` (headers only, ready for 13-03) and `Lỗi` (headers only: file, page, region, error_class, gold, extractor_original, locator_gold, locator_extractor, image). No PDF is written for this report (D-09) and an existing target is refused.
- `op_eval_catalog` / `op_eval_report` follow the reference-verify skeleton (verify_sources → domain call → `EvalError`/`PdfImgError` then `OSError`/`RuntimeError`/`ValueError`/`TypeError` tiers). Catalog is `paused` unless locked; report is `paused` unless EVAL-01 is measured — `ok` is never a claim of acceptance.
- CLI `kcs eval --run DIR --catalog|--report` and MCP `eval_catalog` / `eval_report` sit immediately before `host_probe` and each wrap exactly one op; `INTEGRATE_TOOLS` gained exactly those two names, so `test_typed_tools_not_dispatcher` still asserts the exact typed tool set.
- `tests/test_eval.py` pins all 13 Wave-0 names with import-inside-body discipline (collection green while later plans are unwritten, no `xfail`); `tests/test_kcs_mcp.py` adds `test_parity_eval_catalog` and four elicitation bodies against `profile.official_provenance`.
- `.planning/phases/13-.../evidence/.gitkeep` tracks the evidence directory; `runs/` stays gitignored and no run artifact entered git.

## Task Commits

Each task was committed atomically:

1. **Task 1: Wave 0 named tests** - `c3d770e` (test) — RED
2. **Task 2: End-to-end no hold-out → paused catalog → D-10 report, CLI + MCP** - `453fd83` (feat) — GREEN (tracer)
3. **Task 3: CLI/MCP parity for eval_catalog and INTEGRATE_TOOLS** - `e0327e6` (test)

**Plan metadata:** `7405fdf` (docs: complete plan)

_Note: no REFACTOR commit was needed — the GREEN implementation needed no cleanup pass._

## Files Created/Modified

- `src/kcs_core/eval.py` (new) - catalogue preparation, D-10 requirement head, report writers, eval-local new-file ladder
- `tests/test_eval.py` (new) - 13 Wave-0 EVAL-01/02/03, AGY-02, RUN-02 contract tests
- `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/.gitkeep` (new) - tracks the evidence dir without committing run artifacts
- `src/kcs_core/ops.py` - `op_eval_catalog`, `op_eval_report`, `kcs_core.eval` and `EvalError` imports
- `src/kcs_cli/main.py` - `_cmd_eval`, the `p_eval` group (`--catalog` / `--report`), two new op imports
- `src/kcs_mcp/server.py` - `eval_catalog` and `eval_report` tools immediately before `host_probe`
- `tests/test_kcs_mcp.py` - `test_parity_eval_catalog`, the elicitation accept/decline/cancel/refusal bodies, `INTEGRATE_TOOLS` entries

## Decisions Made

- **The empty hold-out is a contract label, not a score.** No sample means `accuracy_not_demonstrated` and a paused envelope with the blocker as its checkpoint; `ok` requires a catalogue whose content still hashes to a locked version, so there is no path from "no hold-out" to a green zero or a hundred.
- **A stored lock is content-addressed, not sticky.** `prepare_catalog` keeps `locked` only when `version == "locked-" + summary_hash(body)[:12]`; change the sources, regions, reviewer or rules version and the catalogue drops back to `preparing`/`accuracy_not_demonstrated`. This is what 13-02's `lock_catalog` will write against.
- **`data.label` rides the catalog payload** so both adapters print the D-10 label without re-deriving the mapping; `catalog_label()` is the single mapping (`locked` → `measured_pass`, unknown → `accuracy_not_demonstrated`).
- **`requirement_rows()` is the only D-10 head producer**, consumed by both the Markdown table and the `Trạng thái` sheet, so the two can never disagree.
- **One `_refuse_eval_xlsx` ladder for both report targets** — `require_run_artifact`, refuse `.xlsm`, refuse an existing path. `culvert_output._refuse_target` was deliberately not reused: its `kind` vocabulary and DRAFT-stem rule belong to the culvert workbooks.
- **`EvalError` mirrors `GoldenGateError`** (`.errors` list) so `ops._error_envelope` reads it unchanged.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] `INTEGRATE_TOOLS` updated in Task 2, not deferred to Task 3**
- **Found during:** Task 2 (MCP tool surface)
- **Issue:** Task 2 creates `eval_catalog` / `eval_report` but Task 3 owns the `INTEGRATE_TOOLS` edit. `test_typed_tools_not_dispatcher` asserts the EXACT tool set, so between the two commits the suite carried a red test on an unmodified surface — a broken-window state.
- **Fix:** Added exactly the two names to `INTEGRATE_TOOLS` in Task 2's commit; Task 3's acceptance criterion (`INTEGRATE_TOOLS` contains `eval_catalog` and `eval_report`) is satisfied and re-verified.
- **Files modified:** tests/test_kcs_mcp.py
- **Verification:** `PYTHONUTF8=1 uv run python -m pytest tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher -q` passes.
- **Committed in:** `453fd83` (Task 2 commit)

**2. [Rule 2 - Missing Critical] Tracer test covers its own D-10 report behavior**
- **Found during:** Task 2 (tracer `<behavior>` bullet 2)
- **Issue:** The tracer's `<behavior>` requires the D-10 report head, the report xlsx and the no-PDF rule, but every `<verify>` in Tasks 2 and 3 selects only `-k catalog_unlocked`, so nothing automated asserted the report at all — the plan's second tracer behavior would have shipped unverified.
- **Fix:** Extended `test_catalog_unlocked_accuracy_not_demonstrated` (the tracer test) to assert the first table is `| ID | Status | Evidence | Blockers |`, EVAL-01 is `accuracy_not_demonstrated`, the other four are `not_measured`, the workbook sheets/headers are exact, no `*.pdf` exists under `run/eval/`, and a second report call is refused.
- **Files modified:** tests/test_eval.py
- **Verification:** `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k catalog_unlocked` → 1 passed.
- **Committed in:** `453fd83` (Task 2 commit)

---

**Total deviations:** 2 auto-fixed (2 missing-critical coverage gaps; no scope creep, no new dependencies)
**Impact on plan:** Both fixes keep existing guarantees honest (exact typed tool set, tracer behavior actually verified) without widening scope. No architectural change was needed.

## Issues Encountered

- The appended `tests/test_kcs_mcp.py` block initially referenced a reviewer constant `RV` that does not exist in that module; the file defines `PDF_RV = "Nguyen Van A"` (line 1089). Renamed in place — the four elicitation bodies then passed.
- The tracer test's first draft called `kcs_core.eval.write_report` directly and then `kcs eval --report`, so the CLI hit the new-file-only refusal (exit 1 instead of the expected paused exit 2). Reordered to drive the report through the CLI exactly once and assert the refusal afterwards via `op_eval_report`.
- `git rev-list --count` confirms 3 commits from `plan_head_before` `df57b4c` → `e0327e6` (measured, not narrated).

## User Setup Required

None - no external service configuration required by this plan.

## Next Phase Readiness

- **Tracer verified end-to-end** (interactive, `human_verify_mode: end-of-phase`, tracer `<verify>` automated-only): `-k catalog_unlocked` re-run green after the commit; expansion proceeded with no checkpoint.
- **Wave 0 contract is live for the rest of Phase 13.** `tests/test_eval.py` collects 13 tests: 1 green, 12 intentionally RED (`catalog_lock`, `catalog_source_moved`, `cannot_score`, `extractor_original_only`, `one_to_one`, `group_split`, `manual_rate`, `thresholds`, `unresolved_predicate`, `host_log`, `evidence_links`, `parity_table`). They fail on the not-yet-written APIs (`lock_catalog`, `score`, `THRESHOLDS`, `unresolved_critical`, `extract_host_log`, `evidence_links`, `parity_table`) — not on fixtures or syntax. 13-02..13-04 own turning them green; they are planned work, not defects, so nothing was appended to `WINDOWS.md`.
- **Seams the next plans must honour:** `catalog.json` body keys are `sources, regions, matching_rules_version, extractor_version, config_version, reviewer, recheck, gold_sheet` — `lock_catalog` extends this body with the gold content and must keep the `{status}-{summary_hash(body)[:12]}` version form or the stored-lock check in `_catalog_state` stops recognising it. `write_report` is already the D-09/D-10 writer 13-04 expands (Điểm and Lỗi sheets), so no second report writer should be added.
- **Full suite:** 528 passed, 12 failed (the intentional Wave-0 RED set), 0 regressions against the 522-test Phase 12 baseline. `ruff check` clean on every file this plan touched (one pre-existing `E741` in `tests/test_kcs_mcp.py:1123` left alone — out of scope). `git diff -- tests/golden/` empty.
- **No new packages**, `templates/` never read as answers, no run artifact committed.

## Self-Check: PASSED

- FOUND: src/kcs_core/eval.py
- FOUND: tests/test_eval.py
- FOUND: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/.gitkeep
- FOUND: c3d770e (Task 1)
- FOUND: 453fd83 (Task 2)
- FOUND: e0327e6 (Task 3)

---
*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-19*
