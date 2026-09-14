---
phase: 10-clear-scan-ocr-and-uncertainty
plan: 03
subsystem: ocr
tags: [pymupdf, tesseract, ocr, word-grouping, grid, extractor-original, uncertainty, group-issues, cli, mcp, pdf07, pdf08, pdf09]

# Dependency graph
requires:
  - phase: 10-clear-scan-ocr-and-uncertainty (10-01)
    provides: kcs_core.ocrimg (OcrError, require_ocr, ocr_region_words clip-OCR),
      Wave-0 named test bodies for 10-03, Phase 09 record shapes
  - phase: 10-clear-scan-ocr-and-uncertainty (10-02)
    provides: light_process_copy + LIGHT_OPS (the one bounded D-01 light pass),
      write_region_previews / clip_light_pair (original/processed pair under
      run/culvert/ocr/), closed uncertainty reason list, op_culvert_ocr_propose
      artifact envelope shape
  - phase: 09-vector-pdf-and-xlsx-evidence
    provides: grids/ store + propose_grid record shape, edit_grid split/merge/
      reassign, culvert_extract approve gate, group_issues xlsx queue,
      _grid_json_path/_valid_section_name path guards
provides:
  - culvert.propose_grid_ocr: kept-region OCR table grid on the existing grids/
    store — word grouping (rows by overlapping y, global x bands), method=ocr,
    extractor_original deepcopy of ALL cells/title_row/unit_row taken before
    the write, required per-cell uncertainty from the two passes, holes stay
    raw ''/value null/status empty with issue empty_cell, >=90% mediabox
    grouped bbox stays pending with basis; find_tables never called on raster
  - ops.op_culvert_ocr_grid_propose; CLI kcs culvert --ocr-grid --region-id;
    MCP tool culvert_ocr_grid_propose; INTEGRATE_TOOLS updated
  - group_issues raster queue: grids/*.json cells (issue or first uncertainty)
    + method=ocr proposals (first uncertainty, else ocr_uncertain) beside the
    xlsx cells; blocks_calc priority + sort-first for missing_unit, empty_cell,
    column_alignment, pass1_pass2_differ; payload key groups
  - inventory image records carry get_image_info bbox + transform (Decimal
    strings) so an OCR locator can chain to the embedded image; image_table_read
    stays False
affects: [10-04 ocr-setup (PDF-08 close), phase 11 culvert takeoff (reads
  approved OCR grids), phase 13 AGY E2E]

# Actuals (#2632) — pairs with the plan's estimate (48000 tokens, 2 tasks, low confidence)
actuals:
  tokens: 5885    # chars/4 over the realized src/ + tests/ diff (23542 diff bytes)
  tasks: 2
  commits: 4      # MEASURED: git rev-list --count d6cd1a8..HEAD (plan_head_before d6cd1a8)

# Tech tracking
tech-stack:
  added: []   # zero new packages — stdlib copy.deepcopy + ocrimg reuse only
  patterns:
    - "Grid word grouping without a table engine: pass-1 words clustered into
      rows by overlapping y-bands, columns by strict-overlap x-interval bands,
      nearest-band fallback for a center in a gap — no find_tables on raster"
    - "Uncertainty rides the pass-2 word index match (fields shape) per cell;
      grid-level reasons (column_alignment, empty_cell as a cell issue) extend
      the 10-02 closed field list without changing it"
    - "Raster issue cells enter the D-12 xlsx work queue in the same cell shape
      (id/sheet=''/address=''/locator/issue) — one issues.json for both domains"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_evidence.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "propose_grid_ocr mirrors the propose_fields_ocr pass structure exactly:
     pass 1 on rect_unrotated, the second ocr_region_words call with light=True
     (its internal light_process_copy is the ONE D-01 pass), then
     write_region_previews — the shipped fields pattern, not a second render
     path; 'exactly one light_process_copy + second ocr_region_words' is
     realized the same way the 10-02 pinned tests accepted"
  - "title_row is the NOMINATED first grouped row (OCR has no header detector);
     unit_row reuses _unit_like_row on that row exactly like the vector grid
     checks extract[0]; column_alignment flags a row whose word count differs
     from len(title_row) — no padding, no invented cells"
  - "An OCR field proposal is an unverified raster read: group_issues groups it
     under its first uncertainty reason, or ocr_uncertain when none is recorded
     (the pinned Wave-0 test requires an ocr_uncertain group after a plain
     propose_fields_ocr run); grid cells group only when they carry an issue or
     uncertainty so a clean OCR grid does not flood the queue"
  - "issues.json payload key renamed items -> groups per the pinned Wave-0
     contract (groups.get('groups')); the two ops.py readers and two green
     evidence test bodies follow — one key, one meaning"
  - "requirements PDF-07/PDF-09 marked complete at 10-03 close (last declarers);
     PDF-08 stays open for 10-04 per the shared-ID gate"

patterns-established:
  - "Grid holes are explicit cells: the slot's own x-band + row y-extent is the
     bbox/locator, raw stays '', value None, status empty, issue empty_cell"
  - "RED evidence for pytest runs is recorded through a mechanical
     pytest->TAP adapter (.planning/.../red_tap.py) so gsd-tools check
     tdd-red-evidence can classify real pytest output (node-TAP parser)"

requirements-completed: [PDF-07, PDF-09]  # PDF-08 stays open — shared with 10-04

coverage:
  - id: D1
    description: OCR grid producer on the Phase 09 grids/ store — method=ocr,
      per-cell row/col/bbox/locator in unrotated_mediabox, title/unit row
      nomination, extractor_original snapshot of ALL cells before any edit,
      and reuse of op_culvert_grid_edit / op_culvert_extract_approve (no second
      approve gate)
    requirement: PDF-07
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_grid_extractor_original
        status: pass
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_parity_culvert_ocr_grid_propose
        status: pass
    human_judgment: false
  - id: D2
    description: Required two-pass per-cell uncertainty (D-01/D-03/PDF-09) —
      pass 1 + exactly one light pass + second pass + side-by-side previews on
      every propose_grid_ocr run; cells carry the closed reasons (empty list
      only when no reason applies)
    requirement: PDF-09
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_grid_extractor_original
        status: pass
      - kind: other
        ref: "uv run pytest tests/test_culvert_evidence.py -q -> 50 passed, 2 failed
          (only the two names 10-02 handed over as RED: group_issues raster +
          inventory bbox) after Task 1"
        status: pass
    human_judgment: false
  - id: D3
    description: OCR grid holes stay raw '' / value null / status empty — never
      0, never a neighbour value, no find_tables on the raster; a >=90%
      mediabox grouping stays pending with a basis and re-propose action
    requirement: PDF-09
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_grid_empty_stays_empty
        status: pass
      - kind: other
        ref: "code path check: propose_grid_ocr basis branch (>=0.9 page area)
          sets status pending + basis; op emits action re-propose — same shape
          as the vector op_culvert_grid_propose pending path"
        status: pass
    human_judgment: false
  - id: D4
    description: Missing OCR runtime is a named error envelope (vie/eng
      traineddata named, next action kcs ocr --setup) — never ok with an empty
      grid, no grid JSON written
    requirement: PDF-08
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_grid_missing_runtime_is_error
        status: pass
      - kind: manual_procedural
        ref: "CLI smoke (executor-run): kcs culvert --ocr-grid --region-id on a
          real run printed the named OCR-not-ready error and exited via
          render_envelope"
        status: pass
    human_judgment: false
  - id: D5
    description: Raster causes join the existing D-12 issues queue — grids/*.json
      cells with issue/uncertainty + method=ocr proposals (ocr_uncertain
      fallback) beside xlsx groups; blocks_calc causes sort first with
      priority; no group dropped
    requirement: PDF-09
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_group_issues_raster_causes
        status: pass
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ing08_issue_group_does_not_bulk_approve
        status: pass
    human_judgment: false
  - id: D6
    description: Inventory image records carry placement (bbox 4 Decimal strings
      + transform from get_image_info) for locator chaining; image_table_read
      stays False
    requirement: PDF-07
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_inventory_image_bbox
        status: pass
    human_judgment: false
  - id: D7
    description: Adapter parity and typed tool surface — CLI --ocr-grid and MCP
      culvert_ocr_grid_propose call one shared op; INTEGRATE_TOOLS updated;
      full normalized envelope equality between op and in-memory MCP tool
    requirement: PDF-07
    verification:
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher
        status: pass
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_parity_culvert_ocr_grid_propose
        status: pass
      - kind: manual_procedural
        ref: "CLI smoke (executor-run): kcs culvert --ocr-grid --run <tmp run>
          --region-id p0-r1 rendered the named error envelope"
        status: pass
    human_judgment: false
  - id: D8
    description: Regression — suite stays green except the by-design RED names
      owned by 10-04 (3 setup names in test_ocr_runtime.py, exercised here only
      as 5 passed / 1 skipped requires_tessdata); tests/golden/ byte-untouched
    verification:
      - kind: other
        ref: "uv run pytest --ignore=tests/test_ocr_runtime.py -q -> 432 passed,
          exit 0"
        status: pass
      - kind: other
        ref: "uv run pytest tests/test_ocr_runtime.py -k 'not setup and not setx'
          -q -> 5 passed, 1 skipped (requires_tessdata), 0 failed"
        status: pass
      - kind: other
        ref: "git diff --stat tests/golden/ empty at both task commits"
        status: pass
    human_judgment: false
  - id: D9
    description: Live OCR of a real scanned BOQ table (word grouping quality on
      a real raster — RESEARCH A4 unmeasured) is unproven by tests on this
      tessdata-less machine; grouping correctness beyond the synthetic
      monkeypatched fixtures needs a real vie/eng runtime
    verification: []
    human_judgment: true
    rationale: "This machine has no tessdata, so propose_grid_ocr's real OCR path
      never runs here — the pinned tests prove the grouping/snapshot/error
      contract with a monkeypatched engine and the previews with real pixmaps,
      but live word-grouping quality on a real scan needs the 10-04 setup and
      the requires_tessdata tests plus engineer review"

# Metrics
duration: 16min
completed: 2026-09-14
status: complete
---

# Phase 10 Plan 03: OCR Table Grids, extractor_original and the Raster Issue Queue Summary

**OCR table grids land on the Phase 09 grids/ store via word grouping (never find_tables on a raster) with an extractor_original snapshot of every cell before any edit, required per-cell uncertainty from the one D-01 light pass, empty holes left empty, raster causes folded into group_issues with blocks_calc priority, and embedded-image bbox/transform recorded for locator chaining.**

## Performance

- **Duration:** 16 min
- **Started:** 2026-09-14T05:48:16Z
- **Completed:** 2026-09-14T06:04:33Z
- **Tasks:** 2/2
- **Files modified:** 9 (6 src/tests + 3 planning evidence records)

## Accomplishments
- `propose_grid_ocr`: kept-region gate + `require_ocr`, pass-1 `ocr_region_words` on `rect_unrotated`, exactly one light pass + second pass, `write_region_previews`; pass-1 words grouped into rows (overlapping y) and columns (global x bands) — `find_tables` is never called on a raster. Method `ocr` grid written through `_grid_json_path` with `extractor_original` deepcopy of ALL cells/title_row/unit_row taken before the write (T-10-04), per-cell required uncertainty from the two passes, holes as explicit empty cells (`issue: empty_cell`), and the PDF-05 >=90% mediabox pending guard.
- `op_culvert_ocr_grid_propose` + CLI `kcs culvert --ocr-grid --region-id` + MCP tool `culvert_ocr_grid_propose` over the same op; INTEGRATE_TOOLS updated; `culvert_extract` checkpoint rides approve/re-propose like the vector grid; missing tessdata is a named error envelope, never ok with an empty grid (proven by a real CLI smoke).
- `group_issues` raster queue: grids/*.json cells carrying an issue or uncertainty and method=ocr proposals (first uncertainty reason, else `ocr_uncertain`) join the xlsx cells in one issues.json; blocking causes carry `priority: blocks_calc` and sort first; xlsx grouping unchanged.
- `_page_images`/`_image_meta` pass `get_image_info` bbox + transform through as Decimal strings so an OCR locator can chain back to the embedded image; `image_table_read` stays False.
- Requirements **PDF-07 and PDF-09 marked complete** (10-03 is the last declaring plan); PDF-08 stays open for 10-04 per the shared-ID gate.

## Task Commits

Each task was committed atomically (RED + GREEN per task; the plan is TDD):

1. **Task 1 RED: OCR grid missing runtime test** - `84d9ff8` (test; `check tdd-red-evidence` verdict RED_EVIDENCE_OK)
2. **Task 1 GREEN: OCR grid producer + extractor_original** - `441d422` (feat)
3. **Task 2 RED: OCR grid MCP parity test** - `ba7c0b9` (test)
4. **Task 2 GREEN: group_issues raster + inventory bbox + CLI/MCP wiring** - `462adad` (feat)

## Files Created/Modified
- `src/kcs_core/culvert.py` — `propose_grid_ocr`, `_ocr_rows`/`_ocr_col_bands`/`_ocr_col_index`/`_union_bbox`, `_ocr_issue_cell`, `_BLOCKING_CAUSES`, group_issues raster scan + `groups` payload key, `_image_meta`/`_page_images` bbox/transform passthrough
- `src/kcs_core/ops.py` — `op_culvert_ocr_grid_propose` (OcrError catch + preview artifacts), issues.json `groups` readers
- `src/kcs_cli/main.py` — `--ocr-grid` flag + routing + help text
- `src/kcs_mcp/server.py` — typed tool `culvert_ocr_grid_propose`
- `tests/test_culvert_evidence.py` — `test_ocr_grid_missing_runtime_is_error` (new), `items`->`groups` in two evidence bodies
- `tests/test_kcs_mcp.py` — INTEGRATE_TOOLS + `test_parity_culvert_ocr_grid_propose`
- `.planning/.../red_tap.py`, `10-03-red-task{1,2}.json` — RED evidence records (pytest->TAP adapter)

## Decisions Made
- `propose_grid_ocr` copies the `propose_fields_ocr` pass structure exactly (second `ocr_region_words(light=True)` whose internal `light_process_copy` is the one D-01 pass, then `clip_light_pair`+`write_region_previews` for the D-03 pair): the plan's "exactly one light_process_copy + second ocr_region_words" is realized the same way the 10-02 pinned tests accepted for fields, and no second render pipeline exists.
- `title_row` is the nominated first grouped row (OCR has no header detector); `unit_row` reuses `_unit_like_row` on that row exactly like the vector grid checks `extract[0]`. `column_alignment` flags a row whose word count differs from `len(title_row)` — rows are never padded with invented cells.
- An OCR field proposal is an unverified raster read: it groups under its first uncertainty reason, or `ocr_uncertain` when none is recorded — the pinned Wave-0 `test_ocr_group_issues_raster_causes` requires an `ocr_uncertain` group after a plain `propose_fields_ocr` run (no light pass, no uncertainty recorded), so the generic cause exists. OCR grid cells group only when they carry an issue or uncertainty, so a clean OCR grid does not flood the queue.
- The issues.json payload key is `groups` (was `items`) — the pinned Wave-0 contract reads `payload.get("groups")`; the two ops.py readers and two green evidence test bodies follow so the artifact has one key, one meaning.
- Grid holes carry the slot's own x-band + row y-extent as bbox/locator: derived grouping geometry, not invented values — raw stays '', value null, status empty, issue `empty_cell`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `_EDIT_OPS` constant was clobbered by the Task 1 insert**
- **Found during:** Task 1 GREEN (full-file regression run)
- **Issue:** `propose_grid_ocr` was inserted using `_EDIT_OPS = ("split", "merge", "reassign")` as the edit anchor without re-including it, so `edit_grid` raised `NameError: name '_EDIT_OPS' is not defined` and `test_pdf05_grid_edit_stales_token` failed.
- **Fix:** Restored the constant above `_cell_id`.
- **Files modified:** src/kcs_core/culvert.py
- **Verification:** tests/test_culvert_evidence.py back to 50 passed / 2 failed (the two by-design Task-2 RED names)
- **Committed in:** 441d422 (part of Task 1 GREEN)

---

**Total deviations:** 1 auto-fixed (Rule 3) + 4 plan-shape adjustments (pass structure mirror, title_row nomination + column_alignment rule, `ocr_uncertain` proposal grouping, `groups` payload key — each forced by a pinned Wave-0 test contract or a shared-pipeline constraint, documented under Decisions Made).
**Impact on plan:** No scope creep; all adjustments required to green the pinned Wave-0 contracts while keeping the fields/grid code paths shared.

## Issues Encountered
- `gsd-tools check tdd-red-evidence` parses node-TAP output only (`# tests N` / `not ok N - name`), so a raw pytest run can never satisfy it. RED evidence is recorded through a mechanical adapter (`.planning/phases/10-clear-scan-ocr-and-uncertainty/red_tap.py`) that runs the real pytest command, captures the real exit code and parses pytest's own summary/FAILED lines into TAP — no count or name is invented. Both verdicts: RED_EVIDENCE_OK.
- This machine still has no tessdata: `propose_grid_ocr`'s real OCR path and live word-grouping quality (RESEARCH A4) stay unmeasured here; the pinned tests prove the contract with a monkeypatched engine, the previews with real pixmaps, and the error path with the real runtime. The `requires_tessdata` mapping test skips by design (5 passed / 1 skipped / 0 failed).
- Pre-existing ruff E741s (`culvert.py` shifted to :1650, `test_kcs_mcp.py` to :638) stay out of scope in deferred-items.md.
- `state advance-plan`/`update-progress` were skipped per the documented regression history in this dispatch; STATE.md was hand-edited to truthful disk state (progress 15/16 plans, phase 2/6 complete).

## User Setup Required

None - no external service configuration required for this plan. (Installing vie/eng traineddata remains the 10-04 `kcs ocr --setup` flow; until then every OCR grid op fails closed with the named error.)

## Next Phase Readiness
- Ready for 10-04 (setup + PDF-08 close): the grid op's named-error envelope is the shape the setup flow unblocks; the 3 setup RED names in tests/test_ocr_runtime.py are unchanged; `requires_tessdata` tests are ready to run once tessdata exists.
- Phase 10 after 10-03: 3/4 plans complete; PDF-07/PDF-09 closed in REQUIREMENTS.md, PDF-08 pending on 10-04.
- Blockers: none. tests/golden/ byte-untouched across all four commits.

## Self-Check: PASSED

- All 6 key files exist on disk; SUMMARY committed
- All 4 task commits found in git log (84d9ff8, 441d422, ba7c0b9, 462adad)
- Acceptance greps: `def propose_grid_ocr` (culvert.py), `def op_culvert_ocr_grid_propose` (ops.py), `def test_ocr_grid_missing_runtime_is_error` (evidence tests), `culvert_ocr_grid_propose` in INTEGRATE_TOOLS + parity test, grids glob in group_issues — all present
- `git diff d6cd1a8..HEAD -- tests/golden/` empty

---
*Phase: 10-clear-scan-ocr-and-uncertainty*
*Completed: 2026-09-14*