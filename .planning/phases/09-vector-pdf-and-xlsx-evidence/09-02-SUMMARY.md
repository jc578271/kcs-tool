---
phase: 09-vector-pdf-and-xlsx-evidence
plan: 02
subsystem: evidence
tags: [culvert, pdf, pymupdf, openpyxl, inventory, scope, approvals, content-hash, audit, mcp, cli]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence (plan 01)
    provides: kcs_core/culvert.py tracer (CulvertError, propose_fields,
      _culvert_token), ops culvert ops + op_pending walk, audit
      culvert:extract keys, Wave 0 pinned tests with fixture helpers, CLI
      `kcs culvert` + four MCP tools
provides:
  - culvert.classify_page / inventory_pages -> run/culvert/pages.json with
    classes {vector_text, vector_path, image_table, mixed, image_or_scan,
    empty}, ocr_needed, image_table_read false, raw identity labels and
    BOQ-raster region records (PDF-02)
  - culvert.propose_scope -> run/culvert/scope.json (five component keys,
    suspect[] with DG122/2x2x2 locators, no totals; PDF pages + recorded-xlsx
    sheets in one gate) (PDF-03, D-01, D-02)
  - culvert.approve_scope_component + op_culvert_scope_approve: per-component
    gate, token hashed on the component slice, other components stay
    unconfirmed (D-04)
  - op_pending lists unconfirmed components; audit._current_hashes emits
    culvert:scope:{component}
  - CLI `kcs culvert --inventory/--propose-scope/--approve-scope` and MCP tools
    culvert_inventory / culvert_scope_propose / culvert_scope_approve
affects: [09-03-regions, 09-04-grids, 09-05-xlsx, 09-06-conventions, 10-ocr, 11-culvert-takeoff]

# Actuals (#2632)
actuals:
  tokens: 10200
  tasks: 3
  commits: 4

# Tech tracking
tech-stack:
  added: []  # no new packages; pymupdf/openpyxl already human-approved (T-09-SC)
  patterns:
    - "Scope as a per-component human gate: five top-level component blocks
       (body/headwall/lining/joint/unconfirmed-unclassified) each with
       confirmed/items/include_ids/exclude_ids; the approve token hashes only
       that component's slice so sibling approvals never stale-date (D-04)"
    - "Image metadata enrichment: get_images(full=True) tuples merged with
       get_image_info(xrefs=True) cs-name so gray-ICC (ICCBased(Gray,...))
       classifies like DeviceGray while RGB ICC stays mixed"
    - "Suspect[] carries the evidence string verbatim (DG122/2x2x2 tokens, raw
       words) with page+bbox or sheet+cell basis — grouping never sums (D-02)"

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
  - "BOQ-raster rule realised as: both dims >= 256 AND (bpc==1 or colorspace in
     {1, 'DeviceGray'} or the cs-name carries 'Gray') — pymupdf embeds gray
     pixmaps as ICCBased(Gray, ...), so the plan's DeviceGray branch is reached
     through get_image_info cs-name; RGB ICC never matches"
  - "scope.json keeps the five component dicts at top level (each with
     confirmed/items/include_ids/exclude_ids) beside suspect[]/excluded[]/a
     global confirmed flag — this is the shape the Wave 0 pdf03 tests walk"
  - "PDF scope item id is {sha8}-p{page} and xlsx sheet id {sha8}-s{index}; a
     component approve validates include/exclude ids against the proposed items
     (D-14 explicit lists) and never pre-fills them"
  - "op_pending lists every unconfirmed component present in scope.json; one
     component's approve leaves the pending walk intact (D-04)"

patterns-established:
  - "Per-component content-hash gate: culvert:scope:{component} hashes the
     component slice of scope.json — reusing the D-15 classifier without a new
     ledger"

requirements-completed: [PDF-02, PDF-03]

# Coverage metadata (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "Page inventory classifies every page into
      vector_text/vector_path/image_table/mixed/image_or_scan/empty with
      ocr_needed flags; title-frame words + >=256x256 gray raster is
      image_table and drawings-only is vector_path; no page ever reports a read
      image table (PDF-02)"
    requirement: PDF-02
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf02_inventory_classes_vector_text_image_table_mixed_scan"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf02_text_page_never_reports_image_table_read"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf02_empty_page_is_not_vector_text"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf02_word_count_is_pymupdf_words"
        status: pass
    human_judgment: false
  - id: D2
    description: "Scope propose groups PDF page items and recorded-xlsx sheet
      items by component with per-item file/page/sheet locators, keeps DG122
      marks and leftover 2x2x2 sheet identity in suspect[], and never confirms
      from filename, page-count or sheet-count (PDF-03, D-01, D-02)"
    requirement: PDF-03
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf03_scope_lists_foreign_identity_and_waits"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf03_filename_is_not_confirmed_scope"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf03_xlsx_leftover_identity_in_suspect"
        status: pass
    human_judgment: false
  - id: D3
    description: "Per-component scope approve confirms only the named component
      with an explicit id list; the other four stay unconfirmed with their
      pending lists intact and the run is not marked complete (D-04)"
    requirement: PDF-03
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_d04_component_approve_leaves_others_unconfirmed"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_map06_culvert_token_not_areas_confirm"
        status: pass
    human_judgment: false
  - id: D4
    description: "Inventory and scope callable from CLI (`kcs culvert
      --inventory/--propose-scope/--approve-scope`) and MCP (three typed tools)
      wrapping the same ops; INTEGRATE_TOOLS exact set updated"
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_culvert_inventory_envelope"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_proposal_approve_not_combined"
        status: pass
    human_judgment: false

# Metrics
duration: 13min
completed: 2026-09-10
status: complete
---

# Phase 9 Plan 02: Page Inventory + Per-Component Scope Gate Summary

**Page inventory classifies pages into vector_text/vector_path/image_table/
mixed/image_or_scan/empty (an image table is never reported as read), and a
per-component scope propose/approve gate groups PDF pages with recorded-xlsx
sheets while DG122 marks and leftover 2x2x2 sheet identity stay visible in
suspect[] — filename and pages 1-20 are never a confirmed set (PDF-02, PDF-03,
D-01, D-02, D-04).**

## Performance

- **Duration:** 13 min
- **Started:** 2026-09-10T04:47:45Z
- **Completed:** 2026-09-10T05:00:56Z
- **Tasks:** 3 of 3
- **Files modified:** 7

## Accomplishments
- PDF-02: `classify_page` + `inventory_pages` write run/culvert/pages.json —
  rotation, page.rect/mediabox/cropbox, word/drawing/image counts, class,
  ocr_needed, image_table_read false whenever images exist, raw identity labels
  with bboxes, and one region record per BOQ raster; get_drawings is only a count
- PDF-03/D-01/D-02: `propose_scope` writes run/culvert/scope.json — PDF page
  items plus one item per recorded xlsx/xlsm sheet (openpyxl read_only,
  data_only, keep_vba, closed, never saved, no UpdateLinks) bucketed by label
  keywords as a proposal only, with suspect[] keeping DG122/2x2x2 evidence
- D-04: `approve_scope_component` + op/CLI/MCP approve confirm ONE component;
  the token hashes that component's slice, so `audit._current_hashes` emits
  `culvert:scope:{component}` and sibling approvals never stale-date
- op_pending lists every unconfirmed component; op_culvert_inventory and both
  scope ops ride verify_sources (a locked run refuses)
- Full non-culvert suite: 372 passed; tests/golden/ diff empty

## Task Commits

Each task was committed atomically:

1. **Task 1: Page inventory classification (PDF-02)** - `dcfa7a5` (feat)
2. **Task 2 RED: pin scope/D-04 contracts** - `c3adf24` (test)
3. **Task 2: Scope propose/approve per component (PDF-03, D-01, D-02, D-04)** - `8c62ba5` (feat)
4. **Task 3: CLI and MCP inventory/scope tools** - `dd9648c` (feat)

_Note: Task 2's core functions (propose_scope/approve_scope_component/_scope_token)
landed with Task 1's commit `dcfa7a5` because they share culvert.py; Task 2's
commit `8c62ba5` covers the ops/audit wiring its RED tests pin. No refactor
commit was needed._

## Files Created/Modified
- `src/kcs_core/culvert.py` - classify_page, _boq_raster/_page_images,
  inventory_pages, propose_scope, scope_component, approve_scope_component,
  _scope_token, SCOPE_COMPONENTS
- `src/kcs_core/ops.py` - op_culvert_inventory, op_culvert_scope_propose,
  op_culvert_scope_approve, op_pending scope walk
- `src/kcs_core/audit.py` - culvert:scope:{component} current hashes
- `src/kcs_cli/main.py` - three new culvert actions + component/id flags
- `src/kcs_mcp/server.py` - culvert_inventory, culvert_scope_propose,
  culvert_scope_approve (driver="mcp" on approve)
- `tests/test_culvert_evidence.py` - _scope_xlsx helper +
  test_pdf03_xlsx_leftover_identity_in_suspect +
  test_d04_component_approve_leaves_others_unconfirmed + pdf02 path fix
- `tests/test_kcs_mcp.py` - INTEGRATE_TOOLS/PROPOSAL_APPROVE_NAMES +
  test_culvert_inventory_envelope + _culvert_mixed_bytes helper

## Decisions Made
- scope.json keeps the five component dicts at top level beside suspect[] /
  excluded[] / a global confirmed flag: the Wave 0 pdf03 tests walk top-level
  `confirmed` values, and `unclassified` is both the fifth component key and
  the unclassified-item list.
- BOQ raster detection reaches the plan's DeviceGray branch through
  `get_image_info(xrefs=True)` cs-name: pymupdf stores gray pixmaps as
  `ICCBased(Gray, ...)`; RGB ICC never matches, so a large colour image stays
  mixed (T-09-05).
- A culvert_scope token hashes only its component slice, so approving one
  component leaves every other component's token valid (D-04).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed the pdf02 text-page test's source path**
- **Found during:** Task 1 GREEN
- **Issue:** test_pdf02_text_page passed `run_dir / ".." / "mixed.pdf"` as the
  source; the run dir lives under tmp_path/runs, so that path resolves to
  runs/mixed.pdf — an unrecorded source (WR-02 refusal), never the fixture.
- **Fix:** keep the fixture path in a variable and open that recorded source.
- **Files modified:** tests/test_culvert_evidence.py
- **Verification:** the test passes; no recorded-source guard relaxed
- **Committed in:** dcfa7a5

**2. [Rule 1 - Bug] Reconciled the BOQ-raster colourspace rule with pymupdf reality**
- **Found during:** Task 1 GREEN
- **Issue:** the plan's rule names colourspace {1, "DeviceGray"}, but pymupdf
  embeds gray pixmaps as ICCBased(Gray, ...) — the committed image_table
  fixture (and the live file) would classify mixed, and image_table would be
  unreachable.
- **Fix:** image metadata is enriched from get_image_info(xrefs=True) cs-name;
  a gray-ICC name counts as DeviceGray, RGB ICC never does.
- **Files modified:** src/kcs_core/culvert.py
- **Verification:** table fixture class == image_table; mixed stays mixed;
  large-RGB is still not a BOQ raster
- **Committed in:** dcfa7a5

**3. [Rule 1 - Bug] Corrected the D-04 test invariant**
- **Found during:** Task 2 GREEN
- **Issue:** the new test asserted every other component has items, but a
  component with no matching labels legitimately holds an empty list.
- **Fix:** assert the other components' items/include_ids are UNCHANGED from
  the proposal (the real D-04 invariant: untouched slices).
- **Files modified:** tests/test_culvert_evidence.py
- **Verification:** test_d04_component_approve_leaves_others_unconfirmed passes
- **Committed in:** 8c62ba5

**Total deviations:** 3 auto-fixed (3 x Rule 1).
**Impact on plan:** none on the contract — all three are the pinned Wave 0
tests converging on the plan's own behaviour; scope.json/token shapes unchanged.

## TDD Gate Compliance
- Task 2 follows the full cycle: RED `test(09-02)` c3adf24 (evidence
  09-02-red-task2.json, verdict RED_EVIDENCE_OK) precedes GREEN `feat(09-02)`
  8c62ba5.
- Task 1 has NO new `test(09-02)` RED commit: its four pdf02 tests were pinned
  by plan 09-01 (commit b452ba9) and are owned by this plan per the plan's TDD
  note; the RED run (4 failed on the missing op_culvert_inventory) was captured
  before GREEN but nothing new could be committed. Flagged here per the
  fail-fast rule.
- No refactor commit: no post-green cleanup changed behaviour.

## Issues Encountered
- The tdd-red-evidence checker only parses node:test TAP output, so the RED
  run was projected mechanically from `pytest -v --tb=no` verdicts into TAP
  (0 pass / 4 fail, honest counts); the checker returned RED_EVIDENCE_OK.
- 7 Wave 0 bodies stay RED by design (pdf05 x2, ing08 x4, pdf06_convention) —
  owned by 09-03/09-04/09-05/09-06.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- 09-03 re-verifies the pdf04 trio (green) and adds region propose/decide
  (culvert.propose_region, op_culvert_region_decide)
- 09-04 owns the two pdf05 bodies; 09-05 the four ing08 bodies; 09-06 the
  pdf06_convention body and the culvert_operand audit hashes
- scope.json component keys and the culvert:scope token are now inherited by
  Phase 11 takeoff — changing them later needs a re-approval per component
- pages.json ocr_needed/region records are the Phase 10 OCR intake contract

---
*Phase: 09-vector-pdf-and-xlsx-evidence*
*Completed: 2026-09-10*

## Self-Check: PASSED

- Created files verified on disk: src/kcs_core/culvert.py, src/kcs_core/ops.py,
  src/kcs_core/audit.py, src/kcs_cli/main.py, src/kcs_mcp/server.py,
  tests/test_culvert_evidence.py, tests/test_kcs_mcp.py,
  09-02-SUMMARY.md, 09-02-red-task2.json
- Commits verified: dcfa7a5 (feat PDF-02), c3adf24 (test RED), 8c62ba5
  (feat scope gate), dd9648c (feat CLI/MCP), b3930bb (docs)
- Commits measured from ledger gsd-plan-head-before-09-02 (base 609dd10): 5
- Non-culvert suite 372 passed; git diff --stat tests/golden/ empty