---
phase: 09-vector-pdf-and-xlsx-evidence
plan: 04
subsystem: evidence
tags: [culvert, pdf, pymupdf, find-tables, grid, cells, edits, approvals, mcp, cli]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence (plans 01-03)
    provides: culvert.py tracer + region machine (propose_region, decide_region,
      load_region, kept-gate, derotate_user_rect), ops culvert ops +
      op_culvert_extract_approve (culvert_extract gate, evidence_id),
      _culvert_token/official_provenance, require_recorded_source/
      require_run_artifact guards, audit culvert:extract keys, CLI `kcs
      culvert` + culvert_region_* MCP tools, pdf05 Wave 0 pinned tests
provides:
  - culvert.propose_grid(run_dir, region_id) -> run/culvert/grids/{grid_id}.json:
    find_tables(clip=kept region rect_unrotated, strategy=lines) +
    Table.extract() as a PROPOSAL only; cells[{id, row, col, raw, value,
    bbox[str x4], locator{space,page,bbox}, status ok|empty, component}];
    title_row (pymupdf header names, raw or null), unit_row (unit-like first
    extract row, else []); extract holes stay empty cells (PDF-05, D-05)
  - unclear structure stays pending and cannot be extract-approved: no table,
    or a table bbox >=90 percent of the page mediabox (page frame / title
    block), writes status pending with a basis and op_culvert_extract_approve
    refuses naming pending (PDF-05, T-09-01)
  - culvert.edit_grid(run_dir, grid_id, edits) with op split|merge|reassign:
    split inserts an EMPTY row/col (locator inherited, no value invented);
    merge collapses adjacent rows/cols keeping each survivor's own raw/locator
    and refusing positions where both hold text; reassign sets/clears the
    component on cell ids (scope vocabulary); unknown ids error naming
    candidates; pending grids refuse edits; the JSON is rewritten so prior
    extract tokens go stale — no ledger row, source PDF never touched (D-06,
    MAP-06, T-09-02)
  - ops.op_culvert_grid_propose / op_culvert_grid_edit; the one MAP-05 approve
    path accepts a grid_id (grid_id == region_id) with cell ids as field_ids;
    op_pending lists unconfirmed grids; audit._current_hashes matches approved
    grid JSONs so edits classify edited
  - CLI `kcs culvert --propose-grid/--edit-grid` + --grid-id/--edits and MCP
    culvert_grid_propose / culvert_grid_edit (INTEGRATE_TOOLS +
    PROPOSAL_APPROVE_NAMES updated)
affects: [09-05-xlsx, 09-06-conventions, 11-culvert-takeoff]

# Actuals (#2632)
actuals:
  tokens: 7700
  tasks: 3
  commits: 4
  plan_head_before: 37dc64415f4ffd922b02a5bb394395666aab9f3d

# Tech tracking
tech-stack:
  added: []  # no new packages; pymupdf already human-approved (T-09-SC)
  patterns:
    - "Grid proposal is a status-gated artifact, not a ledger row: propose_grid
       writes run/culvert/grids/{region_id}.json and the MAP-05 approve path
       falls back from culvert/proposals to culvert/grids, so one gate
       (culvert_extract) licenses both word proposals and grids"
    - "Empty extract holes are honest cells: raw '', value None, status empty —
       split inserts EMPTY duplicates (locator inherited, no value) and merge
       refuses a position where both rows/cols hold text (never guessed)"
    - "pymupdf 1.28.2 API facts probed live: Table.extract() holes are '' (not
       None), table.bbox is a plain tuple, table.header.names carries the
       title-row words above the ruled area, table.rows[].cells gives row-major
       per-cell bboxes"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert.py
    - src/kcs_core/ops.py
    - src/kcs_core/audit.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_evidence.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "grid_id == region_id (one grid per kept region): the MAP-05 extract-approve
     path accepts the grid through the same evidence_id the region produced,
     and approve field_ids are the cell ids (c0, c1, ...)"
  - "title_row is pymupdf's detected header row stored verbatim (raw or null
     per name); unit_row is an all-unit-like first extract row, else [] — both
     are proposals the engineer confirms, never defaults (PDF-05, D-05)"
  - "A pending grid refuses edits as well as approve: its only fix is editing
     the region rect and re-proposing — edits never clear a pending status"
  - "audit._current_hashes gained a grids glob (Rule 2): an approved grid token
     must match the grid JSON now on disk, so edit_grid classifies edited
     instead of effective"

patterns-established:
  - "Grid edit loop: propose (proposed) -> extract-approve (cell ids) -> edit
     rewrites the JSON (new hash, old token stale, op_pending advertises
     approve again) -> re-approve — the same append-only token machinery as the
     word proposals (D-06, MAP-06)"

requirements-completed: [PDF-05]

# Coverage metadata (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "Clipped grid proposal keeps structure: find_tables(clip=kept
      region rect_unrotated, strategy=lines) + Table.extract() stores integer
      row/col, raw string, 4-value bbox and per-cell locator per cell, plus
      title_row and unit_row keys; every extract hole stays an empty cell
      (PDF-05, D-05, T-09-05)"
    requirement: PDF-05
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf05_grid_keeps_row_col_title_unit"
        status: pass
      - kind: e2e
        ref: "CLI: kcs culvert --region 90,380,410,470 -> --keep-region -> --propose-grid wrote grids/p0-r1.json (proposed, 4 cells, title_row ['A1 mm', None], unit_row []; smoke in tmp, removed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Unclear structure waits: a kept region with no inner rulings
      yields status pending (basis 'no table detected') and a page-frame table
      (>=90 percent of the page mediabox) stays pending; op_culvert_extract_approve
      refuses a pending grid naming pending (PDF-05, T-09-01)"
    requirement: PDF-05
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf05_unclear_grid_stays_pending"
        status: pass
    human_judgment: false
  - id: D3
    description: "Grid structure edits mutate the stored grid only: reassign
      sets the component, split inserts an EMPTY row (raw '', value None, no
      value invented), surviving cells keep raw/locator/title_row/unit_row,
      unknown ids error naming candidates, no ledger row is appended and
      token_valid of the prior approve row goes False (D-06, MAP-06)"
    requirement: PDF-05
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf05_grid_edit_stales_token"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_map06_edit_stales_token"
        status: pass
      - kind: e2e
        ref: "op_pending probe: proposed grid action approve -> after approve absent -> after edit_grid split action approve again -> pending-status grid action re-propose"
        status: pass
    human_judgment: false
  - id: D4
    description: "MCP culvert_grid_propose(run, region_id) and
      culvert_grid_edit(run, grid_id, edits) wrap the same ops; the exact
      INTEGRATE_TOOLS set carries both names and the envelope has the five
      D-10 keys with the grid JSON under run/culvert/grids (D-09, D-10)"
    requirement: PDF-05
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_culvert_grid_propose_envelope"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D5
    description: "CLI routing: kcs culvert --propose-grid (kept --region-id)
      and --edit-grid (--grid-id, --edits JSON list) return exit 0 on success
      and exit 1 on an unknown cell id, writing only run/culvert/grids artifacts"
    requirement: PDF-05
    verification:
      - kind: e2e
        ref: "CLI smoke via build_parser(): --region(0) -> --keep-region(0) -> --propose-grid(0, 4 cells) -> --edit-grid reassign(0, c0 component body) -> unknown c99(1)"
        status: pass
    human_judgment: false

# Metrics
duration: 17min
completed: 2026-09-10
status: complete
---

# Phase 9 Plan 04: Vector Table Grid Proposals + Structure Edits Summary

**Clipped `find_tables` grid proposals keep row-col-title-unit links and
per-cell locators beside the kept region, and split/merge/reassign edits
rewrite only the stored grid — stale-dating prior extract tokens without
touching the PDF (PDF-05, D-05, D-06).**

## Performance

- **Duration:** 17 min
- **Started:** 2026-09-10T05:33:45Z
- **Completed:** 2026-09-10T05:50:31Z
- **Tasks:** 3 of 3
- **Files modified:** 7 (all pre-existing; none created)

## Accomplishments
- Task 1 (PDF-05, D-05): `culvert.propose_grid` — find_tables clipped to the
  KEPT region's unrotated rect with strategy lines; cells carry id/row/col/
  raw/value/bbox/locator/status/component, pymupdf's detected header row is
  stored verbatim as title_row, a unit-like first extract row is nominated as
  unit_row, every extract hole stays an empty cell, and no-table /
  >=90-percent-page-mediabox tables stay status pending with a basis;
  `ops.op_culvert_grid_propose` wraps it and extract-approve now accepts a
  grid_id on the same culvert_extract gate (pending grids refuse)
- Task 2 (D-06, MAP-06): `culvert.edit_grid` — split inserts an EMPTY row/col,
  merge collapses adjacent rows/cols keeping each survivor's own raw/locator
  (a position where both hold text is refused, never guessed), reassign
  sets/clears the component on cell ids; unknown ids error naming candidates,
  pending grids refuse edits, the JSON is rewritten (new hash → prior tokens
  stale) and no ledger row is appended; op_pending lists grids and
  audit._current_hashes matches approved grid JSONs
- Task 3: `kcs culvert --propose-grid/--edit-grid` + `--grid-id/--edits`, MCP
  culvert_grid_propose / culvert_grid_edit, INTEGRATE_TOOLS +
  PROPOSAL_APPROVE_NAMES updated, test_culvert_grid_propose_envelope added
- Full non-culvert suite: 375 passed (374 baseline + 1 new envelope test);
  `git diff --stat tests/golden/` empty

## Task Commits

Each task was committed atomically:

1. **Task 1: Clipped grid proposal with row-col-title-unit links (PDF-05, D-05)** - `e87abaa` (feat GREEN)
2. **Task 2: Grid structure edit that stales tokens (D-06)** - `7b31e8b` (test RED) + `1e6c282` (feat GREEN)
3. **Task 3: CLI/MCP grid tools (D-05, D-06)** - `1b7ea3e` (feat)

**Plan metadata:** `docs(09-04)` — committed together with STATE/ROADMAP/
REQUIREMENTS below.

_Note: Task 1 followed the RED gate on the two 09-01-pinned pdf05 bodies
(evidence 09-04-red-task1.json, verdict RED_EVIDENCE_OK) with no new test
commit; Task 2 followed the full cycle (RED evidence 09-04-red-task2.json,
verdict RED_EVIDENCE_OK). No refactor commit: no post-green cleanup changed
behaviour._

## Files Created/Modified
- `src/kcs_core/culvert.py` - propose_grid, load_grid, _grid_json_path,
  edit_grid with _insert_empty/_merge_pair/_require_cell_ids helpers
- `src/kcs_core/ops.py` - op_culvert_grid_propose, op_culvert_grid_edit,
  grid branch in op_culvert_extract_approve, op_pending grids glob
- `src/kcs_core/audit.py` - _current_hashes matches approved grid JSONs
- `src/kcs_cli/main.py` - --propose-grid/--edit-grid actions + --grid-id/--edits
- `src/kcs_mcp/server.py` - culvert_grid_propose, culvert_grid_edit (driver=mcp)
- `tests/test_culvert_evidence.py` - test_pdf05_grid_edit_stales_token
- `tests/test_kcs_mcp.py` - INTEGRATE_TOOLS/PROPOSAL_APPROVE_NAMES +
  _culvert_grid_bytes fixture + test_culvert_grid_propose_envelope

## Decisions Made
- grid_id == region_id (one grid per kept region): the plan's own unclear test
  calls extract-approve with the REGION id as evidence_id, so keying the grid
  by the region id keeps MAP-05 as one approve path with no second lookup.
- title_row comes from pymupdf's detected header row (verbatim, empty → null)
  and unit_row from an all-unit-like first extract row, else [] — detection is
  a proposal; the engineer confirms or reassigns (D-05, PDF-05).
- Empty extract holes become cells with raw '', value None, status empty: this
  pymupdf version returns '' (not None) for holes and table.bbox is a plain
  tuple — both handled and probed live before implementation.
- split inserts an EMPTY duplicate row/col (locator inherited from the
  detected cell region, no value invented); merge refuses a position where
  both merged rows/cols hold text and asks for a reassign first (D-06).
- A pending grid refuses edits as well as approve: edits never clear a pending
  status, so the only fix is editing the region rect and re-proposing.
- audit._current_hashes gained a grids glob (Rule 2): without it an approved
  grid row would classify stale even while its content was untouched.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] audit._current_hashes now matches approved grid JSONs**
- **Found during:** Task 2
- **Issue:** the plan extends approve/op_pending to grids but audit._current_hashes
  globbed only culvert/proposals, so an approved grid row would have classified
  stale even when its content was current (and edited instead of effective
  after an edit).
- **Fix:** a grids glob adds `culvert:extract:{grid_id}` = summary_hash(grid)
  beside the existing proposals glob.
- **Files modified:** src/kcs_core/audit.py
- **Verification:** test_pdf05_grid_edit_stales_token (token_valid False after
  edit) and the full non-culvert suite (375 passed)
- **Committed in:** 1e6c282 (part of task commit)

**Total deviations:** 1 auto-fixed (1 x Rule 2).
**Impact on plan:** none on the contract — the artifact list matches the plan;
the audit addition keeps MAP-06 truthful for grid tokens.

## TDD Gate Compliance
- Task 1 has NO `test(09-04)` RED commit: its two pdf05 tests were pinned by
  plan 09-01 Wave 0 (commit b452ba9) and are owned by this plan per the 09-03
  summary; the genuine RED (0 pass / 2 fail on the missing op_culvert_grid_propose)
  was verified and validated by `gsd_run check tdd-red-evidence` (verdict
  RED_EVIDENCE_OK) before GREEN `feat(09-04)` e87abaa. Flagged here per the
  fail-fast rule.
- Task 2 follows the full cycle: RED `test(09-04)` 7b31e8b (evidence
  09-04-red-task2.json, verdict RED_EVIDENCE_OK, 0 pass / 1 fail) precedes
  GREEN `feat(09-04)` 1e6c282.
- No refactor commit: no post-green cleanup changed behaviour.

## Issues Encountered
- The tdd-red-evidence checker only parses node:test TAP output, so both RED
  runs were projected mechanically from the real pytest verdicts (honest
  counts); the checker returned RED_EVIDENCE_OK for both.
- pymupdf 1.28.2 prints a "Consider using pymupdf_layout" suggestion on
  find_tables — informational only, no behaviour impact.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- 09-05 owns the four ing08 bodies; 09-06 the pdf06_convention body and the
  culvert_operand audit hashes; 09-07 closes MAP-05/MAP-06
- run/culvert/grids/{region_id}.json (grid_id == region_id, cells carry
  id/row/col/raw/value/bbox/locator/status/component) and the
  pending-refuses-approve gate are the Phase 11 takeoff intake contract for
  grids — changing the cell id scheme later needs re-approving every grid
- Remaining Wave 0 REDs (4 ing08 + 1 pdf06) are untouched and owned by their
  plans

---
*Phase: 09-vector-pdf-and-xlsx-evidence*
*Completed: 2026-09-10*

## Self-Check: PASSED

- Files verified on disk: src/kcs_core/culvert.py, src/kcs_core/ops.py,
  src/kcs_core/audit.py, src/kcs_cli/main.py, src/kcs_mcp/server.py,
  tests/test_culvert_evidence.py, tests/test_kcs_mcp.py, 09-04-SUMMARY.md
- Commits verified: e87abaa (feat grid propose), 7b31e8b (test RED),
  1e6c282 (feat grid edit + pending/audit), 1b7ea3e (feat CLI/MCP)
- Commits measured from ledger gsd-plan-head-before-09-04 (base 37dc644): 4
  production commits (3 task commits incl. the Task 2 RED test + 0 docs) —
  actuals.commits records exactly those 4 measured at SUMMARY write; docs
  commits (7c1e0e5 plan metadata, e0241eb RED evidence, this self-check
  record) ride the same ledger afterwards
- Full non-culvert suite 375 passed; git diff --stat tests/golden/ empty