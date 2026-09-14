---
phase: 10-clear-scan-ocr-and-uncertainty
plan: 01
subsystem: ocr
tags: [pymupdf, tesseract, tessdata, ocr, culvert-evidence, cli, mcp, pdf08, pdf07]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence
    provides: kept culvert regions (rect_unrotated + preview), proposals store + loader,
      culvert_extract approve/edit gates, verify_sources/require_recorded_source guards,
      unrotated_mediabox locator contract
provides:
  - kcs_core.ocrimg: OcrError, require_ocr (tessdata resolve order, never setx),
    ocr_status live diagnostic, ocr_region_words clip-OCR pipeline with derotation mapping
  - culvert.propose_fields_ocr writing method=ocr proposals into the Phase 09 store
  - ops op_ocr_status (run-independent) + op_culvert_ocr_propose (kept-region scan op)
  - CLI `kcs ocr --status` and `kcs culvert --ocr-propose`; MCP tools ocr_status,
    culvert_ocr_propose; INTEGRATE_TOOLS typed set updated
  - pytest marker requires_tessdata; tests/test_ocr_runtime.py Wave-0 names
affects: [10-02 uncertainty/light-pass, 10-03 grids/inventory/side-by-side, 10-04 ocr-setup,
  phase 11 culvert takeoff (reads method=ocr proposals), phase 13 AGY E2E]

# Actuals (#2632) — pairs with the plan's estimate (55000 tokens, 3 tasks, low confidence)
actuals:
  tokens: 12525    # chars/4 over the realized diff (50099 diff bytes, 1078+/3- lines)
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []   # zero new pip packages — bundled pymupdf Tesseract engine + per-user tessdata files
  patterns:
    - "Clip-OCR pipeline: render kept-region clip in unrotated space, pdfocr_tobytes in-process,
       map OCR page-points back via per-axis ratio + page.derotation_matrix (never get_textpage_ocr)"
    - "Named-component failure: every OCR runtime failure becomes OcrError naming the missing
       traineddata file + next action kcs ocr --setup (D-09); vector-only ops stay unblocked"
    - "OCR evidence ids namespaced {sha8}-p{page}-ocr{n} beside vector {sha8}-p{page}-{n}"

key-files:
  created:
    - src/kcs_core/ocrimg.py
    - tests/test_ocr_runtime.py
  modified:
    - src/kcs_core/culvert.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_evidence.py
    - tests/test_kcs_mcp.py
    - pyproject.toml

key-decisions:
  - "OCR proposals reuse the Phase 09 record shape with method=ocr, readings (observed pass 1
     only) and locator.ocr chain; evidence ids namespaced -ocr{n} so vector and OCR proposals on
     one region never collide"
  - "propose_fields_ocr does not rewrite the D-07 cluster.json (vector view stays); OCR words ride
     the proposals store that load_evidence already reads, so edit/approve gates need no changes"
  - "Rotation != 0 OCRs upright from a single-page in-memory work copy (insert_pdf + remove_rotation,
     the pymupdf partial-ocr formula) and maps back with page.derotation_matrix; Page.get_textpage_ocr
     is never called (view-space mismatch, RESEARCH Pitfall 1)"
  - "op_ocr_status reports missing components as data.missing with status ok (the diagnostic
     succeeds); scan ops refuse with a named error envelope — never ok with an empty evidence list"
  - "CLI kcs ocr --status prints the full five-key envelope JSON (kcs pending contract) because the
     diagnostic payload is the deliverable; render_envelope alone would print nothing on ok"

patterns-established:
  - "Wave 0 RED bodies owned by later plans: 9 runtime names (setup in 10-04, mapping needs
     tessdata) + 9 evidence names (uncertainty in 10-02, grids in 10-03) collect green and stay RED
     until their plan lands"
  - "ocrimg module attribute calls (culvert imports ocrimg and calls ocrimg.ocr_region_words) so
     tests monkeypatch one seam without fixture tessdata"

requirements-completed: []  # PDF-08, PDF-07 remain open — shared with 10-02/10-03/10-04 (shared-ID gate returned 0/2 ready)

coverage:
  - id: D1
    description: Live OCR capability diagnostic through all three drivers — kcs ocr --status
      prints engine, pymupdf version, tessdata dir, vie/eng presence, missing files with next
      action; MCP ocr_status parity; every call observes the machine now
    requirement: PDF-08
    verification:
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_missing_names_component
        status: pass
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_status_observes_runtime
        status: pass
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_parity_ocr_status
        status: pass
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher
        status: pass
    human_judgment: false
  - id: D2
    description: Missing tessdata can never look like a successful scan — op_culvert_ocr_propose
      returns a named error envelope (file named + next action), vector propose stays ok, and
      scan ops never download/install/setx
    requirement: PDF-08
    verification:
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_guard_blocks_scan_ops
        status: pass
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_guard_leaves_vector_unblocked
        status: pass
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_scan_op_no_install
        status: pass
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_empty_runtime_is_error_not_ok
        status: pass
    human_judgment: false
  - id: D3
    description: Kept-region OCR label proposals — propose_fields_ocr writes method=ocr records
      with extractor_original, pass-1 readings and the locator.ocr chain into the Phase 09
      proposals store; edit keeps extractor_original; approve rides the existing culvert_extract
      gate (reviewer + explicit field_ids)
    requirement: PDF-07
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_proposal_method_extractor_original
        status: pass
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_manual_edit_not_extractor_success
        status: pass
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_extract_approve_existing_gate
        status: pass
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_no_confidence_key
        status: pass
      - kind: manual_procedural
        ref: "CLI end-to-end smoke on this machine: region -> keep -> culvert --ocr-propose with
          empty tessdata returned the named error envelope, exit 1 (executor-run)"
        status: pass
    human_judgment: false
  - id: D4
    description: OCR actually reads Vietnamese words on a rotation-270 page and maps bboxes into
      unrotated_mediabox space (test_ocr_mapping_unrotated_rotation270, requires_tessdata)
    requirement: PDF-07
    verification:
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_mapping_unrotated_rotation270
        status: unknown   # skipped on this machine — no vie/eng traineddata installed
    human_judgment: true
    rationale: "This machine has no tessdata (the plan's own primary automated case): the mapping
      test skips and any real-scan reading needs the D-09..D-11 per-user install (10-04) plus an
      engineer looking at the proposals; real-scan OCR quality is a manual-only UAT item per
      10-VALIDATION.md"
  - id: D5
    description: Wave-0 test names for the later plans collected (9 runtime names incl. setup RED
      until 10-04; 13 evidence names with uncertainty/grid bodies RED until 10-02/10-03)
    verification:
      - kind: other
        ref: "uv run pytest --collect-only tests/test_ocr_runtime.py tests/test_culvert_evidence.py -q (60 collected, exit 0)"
        status: pass
    human_judgment: false

# Metrics
duration: 10min
completed: 2026-09-14
status: complete
---

# Phase 10 Plan 01: Clear-Scan OCR Runtime + Kept-Region Label Proposals Summary

**Local OCR diagnostic (`kcs ocr --status`) and kept-region clip-OCR label proposals (`kcs culvert --ocr-propose`) via the pymupdf-bundled Tesseract engine — missing tessdata is a named error, vector-only stays unblocked, and OCR words land in the Phase 09 proposal store with method=ocr so the existing edit/approve gates apply unchanged.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-09-14T04:58:09Z
- **Completed:** 2026-09-14T05:08:22Z
- **Tasks:** 3/3
- **Files modified:** 9 (2 created, 7 modified)

## Accomplishments
- `kcs_core.ocrimg` — the OCR runtime module: `OcrError` (PdfImgError shape for `_error_envelope`), `require_ocr` guard over the documented resolve order (explicit arg -> process-local TESSDATA_PREFIX -> %LOCALAPPDATA%/kcs-tool/tessdata -> pymupdf.get_tessdata), live `ocr_status` observation with a smoke OCR only when both language files exist, and `ocr_region_words` implementing the probe-verified clip pipeline with the recorded locator.ocr transform chain.
- `culvert.propose_fields_ocr` — one `method=ocr` proposal per recognised word from a KEPT region, with `extractor_original`, pass-1 `readings` and the `locator.ocr` chain; ids namespaced `{sha8}-p{page}-ocr{n}`; no cluster.json rewrite, no approve, no zero-fill.
- `ops.op_ocr_status` (run-independent) + `ops.op_culvert_ocr_propose` (verify_sources first, missing runtime = named error, existing `culvert_extract` checkpoint gate) wired into CLI (`kcs ocr --status`, `kcs culvert --ocr-propose [--tessdata-dir] [--dpi]`) and MCP (`ocr_status`, `culvert_ocr_propose`); INTEGRATE_TOOLS typed set updated with parity test.
- Wave 0: `tests/test_ocr_runtime.py` (9 named tests) + 13 OCR names in `tests/test_culvert_evidence.py`; `requires_tessdata` marker; collection green at 60 tests; no new pip packages.

## Task Commits

Each task was committed atomically:

1. **Task 1: Wave 0 — named OCR tests (collection green, later bodies RED)** - `3be7563` (test)
2. **Task 2: End-to-end ocr-status + kept-region OCR label proposals** - `8153960` (feat)
3. **Task 3: CLI and MCP wiring for ocr-status and --ocr-propose** - `7db360a` (feat)

**Plan metadata:** see the docs commit recorded alongside this SUMMARY.

## Files Created/Modified
- `src/kcs_core/ocrimg.py` (new) — OcrError, require_ocr, ocr_status, ocr_region_words; never installs, never setx, never saves the source
- `src/kcs_core/culvert.py` — `propose_fields_ocr` (kept-region gate, method=ocr records through `_proposal_path`)
- `src/kcs_core/ops.py` — `op_ocr_status`, `op_culvert_ocr_propose`; OcrError added to the except clauses
- `src/kcs_cli/main.py` — `kcs ocr` subcommand (`--status`, `--tessdata-dir`), culvert `--ocr-propose`/`--tessdata-dir`/`--dpi`
- `src/kcs_mcp/server.py` — `ocr_status`, `culvert_ocr_propose` typed tools (driver="mcp"; host_probe untouched)
- `tests/test_ocr_runtime.py` (new) — PDF-08 diagnostic/guard/no-install contracts + tessdata-gated mapping test + setup names RED until 10-04
- `tests/test_culvert_evidence.py` — 13 Phase 10 OCR names (4 tracer bodies green now; uncertainty/grid names RED for 10-02/10-03)
- `tests/test_kcs_mcp.py` — INTEGRATE_TOOLS + `test_parity_ocr_status`
- `pyproject.toml` — `requires_tessdata` marker only; dependencies unchanged

## Decisions Made
- OCR proposal evidence ids namespaced `{sha8}-p{page}-ocr{n}` so OCR and vector proposals for the same region never collide in the shared proposals store.
- `propose_fields_ocr` deliberately does not rewrite `{region_id}.cluster.json` — that file stays the D-07 vector cluster view; OCR words ride the proposals the existing gates already read.
- Rotation handling copies pymupdf's own partial-ocr formula (single-page `insert_pdf` + `remove_rotation`) then maps back with `page.derotation_matrix`; `Page.get_textpage_ocr` is never called (probe-verified view-space mismatch).
- `op_ocr_status` keeps status `ok` with `data.missing` + `next_action` (the diagnostic itself succeeds); scan ops fail closed with the named component error.
- CLI `kcs ocr --status` prints the full envelope JSON (same contract as `kcs pending`) — `render_envelope` would print nothing for a dict payload with no artifacts, and the diagnostic payload is the deliverable.
- Requirements PDF-07/PDF-08 intentionally NOT marked complete: the shared-ID gate returned 0/2 ready (both are declared by 10-02/10-03/10-04 too).

## Deviations from Plan

None - plan executed exactly as written.

(Two pre-existing ruff E741 warnings in untouched code (`culvert.py:1212`, `test_kcs_mcp.py:556`) are out of scope and logged to `deferred-items.md`.)

## Issues Encountered
- This machine is the plan's primary automated case: no vie/eng traineddata anywhere (probe confirmed), so the `requires_tessdata` mapping test SKIPS (by design, never fails) and the OCR happy path is proven with monkeypatched words. The end-to-end CLI happy path on a real scan waits for the 10-04 per-user install (D-09..D-11).
- The gsd-tools `state update-progress` call regressed the hand-maintained STATE.md progress bar (17% -> 0%) mid-close-out; corrected back to the truthful counts in the same close-out (see STATE.md note).

## User Setup Required

None - no external service configuration required for this plan. (Installing vie/eng traineddata is the 10-04 `kcs ocr --setup` flow with its own permission checkpoint, not a setup step of this plan.)

## Next Phase Readiness
- Ready for 10-02 (uncertainty + light pass): `propose_fields_ocr`, the `ocrimg` seam and the Wave-0 RED names (`test_ocr_uncertainty_no_zero_no_neighbor`, `test_ocr_light_pass_once`, `test_ocr_d04_switch_asks_first`) are in place and collect green.
- Ready for 10-03 (grids): grid Wave-0 names (`test_ocr_grid_extractor_original`, `test_ocr_grid_empty_stays_empty`, `test_ocr_group_issues_raster_causes`, `test_ocr_inventory_image_bbox`, `test_ocr_side_by_side_artifacts`) collect green.
- Ready for 10-04 (setup): `require_ocr`/`ocr_status` are the contract the setup flow must satisfy; `DEFAULT_TESSDATA_DIR` is the per-user target; `test_ocr_setup_*` names collect and stay RED until then.
- Blockers: none. Full suite green excluding by-design RED OCR bodies (378 + 38 + 9 passed in the three verify commands); tests/golden/ byte-untouched; baseline 415 passed before the plan.

---
*Phase: 10-clear-scan-ocr-and-uncertainty*
*Completed: 2026-09-14*