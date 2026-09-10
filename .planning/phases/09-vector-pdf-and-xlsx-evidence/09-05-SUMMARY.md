---
phase: 09-vector-pdf-and-xlsx-evidence
plan: 05
subsystem: evidence
tags: [culvert, xlsx, openpyxl, tokenizer, supplements, issues, roles, mcp, cli]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence (plans 01-04)
    provides: start_run recorded sources + sha256 tamper lock (ING-07),
      require_recorded_source/require_run_artifact guards, culvert.py
      CulvertError/_decimal_str/load_proposal/edit_fields (MAP-06), op
      envelopes + op_pending walk, CLI `kcs culvert` + culvert_* MCP tools,
      the four ing08 Wave 0 pinned tests (b452ba9) and the
      _issue_xlsx/_culvert_cells test fixtures from 09-01
provides:
  - culvert.cell_record + culvert.read_xlsx_evidence(run_dir, source,
    sheet=None) -> run/culvert/xlsx/{sha256[:8]}-{sheet}.json: dual-open
    data_only=True/False with keep_vba, NEVER saving, per-cell records
    {id {sha8}-x-{sheet}-{address}, sheet, address, locator, raw, value,
    formula, cached, operands, spill_ref, issue} with issue enum null |
    no_numeric_cache | formula_unclear | external_ref_unverified |
    array_formula (ING-08, D-08, D-09, D-10)
  - Tokenizer RANGE operands incl. sheet-qualified refs (quotes stripped,
    $ markers verbatim); unresolvable sheets and [n] workbook refs stay
    external_ref_unverified (never opened/updated); ArrayFormula .text/.ref;
    no recalc, no Excel COM (D-10, T-09-05, T-09-08)
  - human_supplement survives re-read: prior supplements merge into fresh
    cell records (D-09)
  - culvert.propose_roles(run_dir, xlsx_artifact): per-column roles from
    row-1 header text only (bvtc / takeoff / order, else unclear) written
    onto the artifact; the workbook FILENAME is never read (D-11, T-09-03)
  - culvert.group_issues(run_dir, cells=None) -> run/culvert/issues.json:
    one work item per cause (external refs group per missing sheet) listing
    every affected cell {id, sheet, address, locator, issue}, status
    waiting; recomputed after every supplement so sibling cells stay open
    (D-12)
  - culvert.edit_fields cell branch: per-cell ids resolve by scanning the
    run artifacts; the D-09 human_supplement patch requires origin +
    numeric value + source_locator + a recorded run.json sha256 OR a
    same-run evidence_id; sets issue None, cache_missing_original True,
    cached stays None (never relabelled); unrecorded citation is
    CulvertError (D-09, ING-07)
  - ops.op_culvert_xlsx_read (verify_sources first; locked run refuses) +
    cell branch in op_culvert_edit (refreshes issues.json) + issue groups
    in op_pending (gate culvert_extract, action approve or reject)
  - CLI `kcs culvert --xlsx` (+ --sheet) and MCP culvert_xlsx_read
affects: [09-06-conventions, 09-07-approve-close, 11-culvert-takeoff]

# Actuals (#2632)
actuals:
  tokens: 8218
  tasks: 3
  commits: 4
  plan_head_before: c76aa9b20f56022c0859dc486bf2fe8f2d119dd4

# Tech tracking
tech-stack:
  added: []  # no new packages; openpyxl already human-approved (T-09-SC)
  patterns:
    - "Dual-open shape copied from tabular.py (data_only True+False,
       keep_vba) with the tabular fail-all contract deliberately NOT
       copied — a missing cache is a per-cell issue, never a workbook
       failure (ING-08, D-09)"
    - "Cell ids resolve by scanning the run artifacts
       ({sha8}-x-{sheet}-{address}), never by parsing the id or a
       filename — filename-based authority is structurally impossible
       (D-09, D-11, T-09-03)"
    - "Issue groups recompute from persisted cell records on every read and
       every supplement edit, so resolving one cell re-derives the queue
       instead of mutating stored group state (D-12)"
    - "openpyxl facts probed live before implementation: ArrayFormula reads
       back with .text/.ref, an empty <v/> cache reads None, cached ints
       read as int, Tokenizer RANGE tokens keep quotes ('$Data'!A1) and $
       markers"

key-files:
  created:
    - .planning/phases/09-vector-pdf-and-xlsx-evidence/deferred-items.md
  modified:
    - src/kcs_core/culvert.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_evidence.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "Issue precedence: formula_unclear > external_ref_unverified (early
     return, covers [n] workbook refs and unresolved sheets) >
     no_numeric_cache > array_formula — one issue per cell, no fail-all"
  - "A human_supplement patch is accepted ONLY on a cell whose issue is
     no_numeric_cache: cache_missing_original stays truthful for every
     other cell and a healthy cell cannot be silently relabelled"
  - "Supplement citation is validated against run.json recorded source
     hashes or an existing same-run proposal's locator.sha256 (never the
     caller's claim); the cited sha256/evidence_id is persisted on the cell"
  - "op_pending lists open issue groups as gate culvert_extract action
     'approve or reject' per the plan wording; the real next step for a
     missing cache is the supplement edit via culvert_edit (cause + cell
     ids ride the item)"
  - "op_culvert_xlsx_read checkpoints carry one entry per issue cause with
     sheet!address lists, so the agent sees the whole queue in one envelope"

patterns-established:
  - "XLSX evidence read loop: op_culvert_xlsx_read -> dual-open never-save
     -> per-cell records -> propose_roles (headers only) -> group_issues ->
     issues.json + checkpoints; the supplement edit closes one cell and
     re-groups the cause so siblings stay waiting (D-09, D-12)"

requirements-completed: [ING-08]

# Coverage metadata (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "Per-cell dual-open XLSX reader: cell_record +
      read_xlsx_evidence emit {id, sheet, address, locator, raw, value,
      formula, cached, operands, spill_ref, issue} distinguishing value /
      formula / cached, with Tokenizer RANGE operands (sheet-qualified,
      quotes stripped) and the issue enum null | no_numeric_cache |
      formula_unclear | external_ref_unverified | array_formula; nothing is
      saved, recalculated or opened through Excel COM (ING-08, D-08, D-10,
      T-09-05, T-09-08)"
    requirement: ING-08
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing08_per_cell_formula_cached_value"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing08_arrayformula_and_sheet_qualified_operands"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing08_locked_run_refuses_xlsx_read"
        status: pass
    human_judgment: false
  - id: D2
    description: "Missing cache is a per-cell issue, never fail-all: a formula
      with cached None stays issue no_numeric_cache (showing formula and
      address) while the neighbouring numeric cell keeps reading; prior
      human_supplement facts survive a re-read of the unchanged source
      (ING-08, D-09)"
    requirement: ING-08
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing08_missing_cache_is_issue_not_fail_all"
        status: pass
    human_judgment: false
  - id: D3
    description: "Column roles are proposed from row-1 header text only
      (bvtc / takeoff / order proposed, else unclear and waiting); a
      Chuan-style filename carrying BVTC cannot force any column's role —
      the filename is never read (D-11, T-09-03)"
    requirement: ING-08
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing08_roles_not_from_filename"
        status: pass
    human_judgment: false
  - id: D4
    description: "Cause-grouped issue queue: group_issues writes
      run/culvert/issues.json with one work item per cause (external refs
      group per missing sheet), every affected cell listed with
      id/sheet/address/locator, status waiting; supplementing ONE cell
      re-groups and leaves its siblings in the same cause open (D-12)"
    requirement: ING-08
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing08_issue_group_does_not_bulk_approve"
        status: pass
    human_judgment: false
  - id: D5
    description: "Recorded-source supplements: a human_supplement cell patch
      via edit_fields requires origin human_supplement + numeric value +
      source_locator + a recorded run.json sha256 OR a same-run evidence_id;
      unrecorded hash, ghost evidence_id or missing citation is
      CulvertError; accepted patches store the cited sha256/evidence_id with
      cache_missing_original True and cached stays None (D-09, ING-07)"
    requirement: ING-08
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing08_supplement_requires_recorded_hash"
        status: pass
    human_judgment: false
  - id: D6
    description: "CLI and MCP surface: kcs culvert --xlsx (--source, optional
      --sheet) and MCP culvert_xlsx_read(run, source, sheet=None) wrap
      op_culvert_xlsx_read (read + roles + issues + checkpoints);
      INTEGRATE_TOOLS carries culvert_xlsx_read; the five-key envelope holds
      and issues.json sits among the artifacts"
    requirement: ING-08
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_culvert_xlsx_read_envelope"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: e2e
        ref: "CLI smoke via build_parser(): kcs start + kcs culvert --run ... --xlsx --source ... --sheet 'Ket qua' exit 0 writing culvert/xlsx/{sha8}-Ket qua.json and culvert/issues.json"
        status: pass
    human_judgment: false

# Metrics
duration: 23min
completed: 2026-09-10
status: complete
---

# Phase 9 Plan 05: Per-Cell XLSX Evidence + Supplement Queue Summary

**Culvert XLSX reads as per-cell evidence — value/formula/cached distinguished
by dual-open, Tokenizer RANGE operands, header-only role proposals, and a
cause-grouped issue queue where a recorded-source supplement closes one cell
without approving its group (ING-08, D-08..D-12).**

## Performance

- **Duration:** 23 min
- **Started:** 2026-09-10T05:57:55Z
- **Completed:** 2026-09-10T06:20:55Z
- **Tasks:** 3 of 3
- **Files modified:** 6 source/test files + 1 planning file created

## Accomplishments
- Task 1 (ING-08, D-08..D-10): `culvert.cell_record` + `culvert.read_xlsx_evidence`
  — dual-open data_only=True/False with keep_vba (never saving, never updating
  links, never Excel COM), per-cell records with id
  {sha8}-x-{sheet}-{address}, Decimal value strings, formula text, cached
  string, Tokenizer RANGE operands (quotes stripped, $ verbatim), ArrayFormula
  .text/.ref, and the per-cell issue enum with precedence formula_unclear >
  external_ref_unverified ([n] refs and unresolved sheets, early return) >
  no_numeric_cache > array_formula; `op_culvert_xlsx_read` (verify_sources
  first, locked run refuses) so the four Wave 0 ing08 tests could run
- Task 2 (D-11, D-12, D-09): `culvert.propose_roles` (row-1 header text only —
  bvtc/takeoff/order, unclear waits, filename never read),
  `culvert.group_issues` (run/culvert/issues.json, one work item per cause,
  external refs grouped per missing sheet, every affected cell listed,
  recomputed on each edit so siblings stay open), `culvert.edit_fields` cell
  branch + `_find_cell`/`_apply_cell_patch` (D-09 validation: origin +
  numeric value + source_locator + recorded run.json sha256 OR same-run
  evidence_id; cache_missing_original True, cached stays None),
  op_culvert_edit refresh + artifacts, op_pending issue groups, op_culvert_xlsx_read
  full shape with checkpoints
- Task 3: `kcs culvert --xlsx` + `--sheet`, MCP `culvert_xlsx_read`,
  INTEGRATE_TOOLS updated, `test_culvert_xlsx_read_envelope` added; CLI smoke
  exit 0 writing culvert/xlsx + issues.json
- Verification: all 7 ing08 tests pass; full non-culvert suite 376 passed
  (375 baseline + 1 new envelope test); `git diff --stat tests/golden/` empty

## Task Commits

Each task was committed atomically:

1. **Task 1: Per-cell dual-open XLSX reader (ING-08, D-08..D-10)** - `20684b2` (feat GREEN)
2. **Task 2: Roles, cause-grouped issues, recorded-source supplements (D-11, D-12, D-09)** - `94aaa3e` (test RED) + `dfbec63` (feat GREEN)
3. **Task 3: CLI/MCP xlsx read** - `809e0ca` (feat)

**Plan metadata:** `docs(09-05)` — committed together with STATE/ROADMAP/
REQUIREMENTS below.

## Files Created/Modified
- `src/kcs_core/culvert.py` - cell_record, read_xlsx_evidence,
  propose_roles, group_issues, _find_cell, _apply_cell_patch, edit_fields
  cell branch, _operand_sheet/_unquote_operand, _xlsx_json_path, _prior_cells
- `src/kcs_core/ops.py` - op_culvert_xlsx_read (full shape), cell branch in
  op_culvert_edit, issue-group items in op_pending
- `src/kcs_cli/main.py` - --xlsx/--sheet actions + routing + import
- `src/kcs_mcp/server.py` - culvert_xlsx_read tool
- `tests/test_culvert_evidence.py` - _roles_xlsx fixture +
  test_ing08_roles_not_from_filename, test_ing08_issue_group_does_not_bulk_approve,
  test_ing08_supplement_requires_recorded_hash
- `tests/test_kcs_mcp.py` - INTEGRATE_TOOLS + _culvert_xlsx_bytes +
  test_culvert_xlsx_read_envelope
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/deferred-items.md` - created

## Decisions Made
- Issue precedence chain: a Tokenizer failure wins (the formula is unreadable,
  so operands cannot be trusted), then external_ref_unverified (never open or
  update the link — the check runs before the cache check so the cause names
  the missing sheet), then no_numeric_cache, then array_formula (cached array
  still needs spill review).
- `_unquote_operand` strips sheet-quote pairs ('Data'!A1 -> Data!A1) because
  the Tokenizer keeps quotes, and the test compares against the form the
  engineer reads; $ markers and spill ranges stay verbatim.
- Supplements are accepted only on no_numeric_cache cells: cache_missing_original
  must stay truthful, so a healthy cached cell cannot be patched into a
  pretend supplement.
- Cell ids resolve by scanning run/culvert/xlsx/*.json artifacts (require_run_artifact
  guarded), never by parsing the id string or trusting a filename.
- op_culvert_edit's cell branch returns the cell record plus the refreshed
  issues.json path among artifacts, and the triple summary states the cause
  group stays waiting (D-12).
- op_culvert_xlsx_read wraps read + roles + issues in ONE op so an agent sees
  cells, roles, the whole issue queue and the checkpoints in a single envelope.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] op_culvert_xlsx_read added in Task 1, not Task 2**
- **Found during:** Task 1
- **Issue:** the plan lists ops.py only in Task 2's files, but Task 1's four
  ing08 Wave 0 tests call `ops.op_culvert_xlsx_read` — without it they fail on
  AttributeError before exercising any culvert.py behaviour.
- **Fix:** Task 1 added the minimal op (verify_sources + read_xlsx_evidence +
  ok envelope); Task 2 extended the same function to its full shape (roles +
  issues + checkpoints). Both land in the commits the plan intended for
  culvert.py + ops.py.
- **Files modified:** src/kcs_core/ops.py (Task 1 part in 20684b2)
- **Verification:** the four Wave 0 ing08 tests pass from Task 1 onward
- **Committed in:** 20684b2

**Total deviations:** 1 auto-fixed (1 x Rule 3).
**Impact on plan:** none on the contract — every artifact the plan names exists
with the planned behaviour; only the task boundary of the ops.py slice moved
one task earlier.

## TDD Gate Compliance
- Task 1 has NO `test(09-05)` RED commit: its four ing08 tests were pinned by
  plan 09-01 Wave 0 (commit b452ba9) and are owned by this plan per the
  09-02/09-03/09-04 summaries; the genuine RED (0 pass / 4 fail on the missing
  op_culvert_xlsx_read) was verified and validated by `gsd_run check
  tdd-red-evidence` (verdict RED_EVIDENCE_OK) before GREEN `feat(09-05)` 20684b2.
  Flagged here per the fail-fast rule.
- Task 2 follows the full cycle: RED `test(09-05)` 94aaa3e (evidence
  09-05-red-task2.json, verdict RED_EVIDENCE_OK, 0 pass / 3 fail on KeyError
  roles / missing issues.json / rejected D-09 supplement) precedes GREEN
  `feat(09-05)` dfbec63.
- Task 3 is `type="auto"` (no tdd flag): the envelope test is added in the same
  feat commit per the plan's action, no separate RED gate.
- No refactor commit: no post-green cleanup changed behaviour.

## Issues Encountered
- The tdd-red-evidence checker only parses node:test TAP output, so both RED
  runs were projected mechanically from the real pytest verdicts (honest
  counts); the checker returned RED_EVIDENCE_OK for both.
- Pre-existing ruff E741 at culvert.py:1103 (09-02 `propose_scope` code) — out
  of scope, logged to `deferred-items.md`, not fixed (no pre-commit hooks run
  ruff, so nothing blocked).
- The only remaining red in tests/test_culvert_evidence.py is
  test_pdf06_convention_required_before_operand_approve (AttributeError on
  missing op_culvert_operand_approve) — the Wave 0 pdf06 red owned by plan
  09-06, untouched by this plan.

## Known Stubs

None - no placeholder values, empty data sources or TODO markers were left.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- 09-06 owns the pdf06_convention body and op_culvert_operand_approve (the one
  remaining Wave 0 red in test_culvert_evidence.py); 09-07 closes MAP-05/MAP-06
- run/culvert/xlsx/{sha8}-{sheet}.json cell ids
  ({sha8}-x-{sheet}-{address}) and run/culvert/issues.json ({cause, cells,
  status waiting}) are the Phase 11 takeoff intake contract for xlsx — changing
  either later needs re-reading and re-supplementing every run
- The supplement flow now visible to agents: op_pending lists each open cause
  (gate culvert_extract, action approve or reject); the engineer supplies the
  number via `kcs culvert --edit` with origin human_supplement + source_locator
  + recorded sha256 or evidence_id

---
*Phase: 09-vector-pdf-and-xlsx-evidence*
*Completed: 2026-09-10*

## Self-Check: PASSED

- Files verified on disk: src/kcs_core/culvert.py, src/kcs_core/ops.py,
  src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_culvert_evidence.py,
  tests/test_kcs_mcp.py, deferred-items.md, 09-05-SUMMARY.md
- Commits verified: 20684b2 (feat per-cell reader), 94aaa3e (test RED),
  dfbec63 (feat roles/issues/supplements), 809e0ca (feat CLI/MCP)
- Commits measured from ledger gsd-plan-head-before-09-05 (base c76aa9b): 4
  production commits (3 task commits incl. the Task 2 RED test + 0 docs) —
  actuals.commits records exactly those 4 measured at SUMMARY write; docs
  commits (RED evidence records, plan metadata, this self-check record) ride
  the same ledger afterwards
- All 7 ing08 tests pass; full non-culvert suite 376 passed; git diff --stat
  tests/golden/ empty; zero `.save(` calls in culvert.py