---
phase: 07-confirmed-pdf-image-ingest
plan: 02
type: execute
wave: 2
depends_on:
  - "07-01"
files_modified:
  - src/kcs_core/pdfimg.py
  - src/kcs_core/run.py
  - src/kcs_core/ops.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
autonomous: true
requirements:
  - ING-05
estimate:
  tokens: 80000
  raw_tokens: 80000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "User can start a run whose source PDF or PNG/JPEG/TIFF stays byte-identical while thumbnails, region previews, overlays, and JSON land under the run directory (ING-05, D-01, ING-01)"
    - "User sees a page list plus thumbnail PNGs and must pick pages before any get_drawings extraction (ING-05, D-01)"
    - "User marks an explicit section rectangle, sees it drawn back on a preview, and confirms or corrects a parse_station proposal that keeps the original display string (ING-05, D-02, D-03)"
    - "User confirms independent horizontal and vertical scales from marked anchors plus tim and datum; pixels/PDF points/DPI are not metres (ING-05, D-05, D-06)"
    - "User approves calibration then geometry as two tokens; a line-only edit stale-dates only geometry; a calibration edit stale-dates both; missing reviewer or the confirm_section hardcoded identity is refused (ING-05, D-14, D-15)"
    - "User obtains existing-design (and other available kinds) from compute_section_areas on the confirmed PDF summary and AEA volumes from compute_aea via a TabularTable bridge; unconfirmed sections stay paused with no approved totals (ING-05 criteria 2 and 3, D-09)"
    - "CLI kcs pdf and MCP pdf_* tools call the same op_pdf_* functions and return the five-key envelope; propose and approve stay separate tools (ING-05, D-11 from phase 6, D-14)"
  artifacts:
    - path: src/kcs_core/pdfimg.py
      provides: "PdfImgError, HOST_SEQUENCE, BEZIER_STEPS, list_pages, mark_region, propose_station, derive_calibration, propose_paths, normalize_to_engineering, render_overlay, require_run_artifact, pdf_areas_table, calibration_token, geometry_token"
      exports: ["PdfImgError", "HOST_SEQUENCE", "BEZIER_STEPS", "list_pages", "mark_region", "propose_station", "derive_calibration", "propose_paths", "normalize_to_engineering", "render_overlay", "require_run_artifact", "pdf_areas_table", "calibration_token", "geometry_token"]
    - path: src/kcs_core/run.py
      provides: "image suffixes on _SUPPORTED_SUFFIXES"
    - path: src/kcs_core/ops.py
      provides: "op_pdf_pages, op_pdf_regions, op_pdf_calibration_propose, op_pdf_calibration_approve, op_pdf_paths, op_pdf_geometry_propose, op_pdf_geometry_approve, op_pdf_volume"
      exports: ["op_pdf_pages", "op_pdf_regions", "op_pdf_calibration_propose", "op_pdf_calibration_approve", "op_pdf_paths", "op_pdf_geometry_propose", "op_pdf_geometry_approve", "op_pdf_volume"]
    - path: src/kcs_cli/main.py
      provides: "kcs pdf subcommand rendering the same envelopes"
    - path: src/kcs_mcp/server.py
      provides: "typed FastMCP tools wrapping each op_pdf_*"
  key_links:
    - from: src/kcs_cli/main.py
      to: src/kcs_core/ops.py
      via: "_cmd_pdf calls op_pdf_* and render_envelope"
      pattern: "op_pdf_pages"
    - from: src/kcs_mcp/server.py
      to: src/kcs_core/ops.py
      via: "one @mcp.tool per op_pdf_*; driver mcp on approve tools"
      pattern: "op_pdf_calibration_approve"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/area.py
      via: "confirmed summaries use write_summary plus geometry token so compute_section_areas is unchanged"
      pattern: "write_summary"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/result.py
      via: "normalize_to_engineering writes summary key transform with page_space, y_flip, s_h, s_v, tim, datum"
      pattern: "transform"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/calc.py
      via: "pdf_areas_table copies reconcile._remaining_table then compute_aea"
      pattern: "compute_aea"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/run.py
      via: "require_run_artifact calls verify_sources and rejects paths outside the run dir"
      pattern: "verify_sources"
  prohibitions:
    - statement: "Do not send unconfirmed OCR or vision output into paid quantities"
      status: resolved
      verification: test
    - statement: "Do not treat pixels, PDF points, page size, or DPI as engineering metres"
      status: resolved
      verification: test
    - statement: "Do not overwrite source DWG, PDF, or image bytes"
      status: resolved
      verification: test
    - statement: "Do not nest AutoCAD or Excel MCP inside the KCS server"
      status: unresolved
    - statement: "Do not auto-vectorize raster scans inside kcs_core"
      status: unresolved
    - statement: "Do not invent connecting geometry when joining path fragments"
      status: unresolved
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- `PdfImgError(errors: list[str])` same shape as CadError
- `HOST_SEQUENCE` tuple documenting AutoCAD MCP plot_pdf of a work copy (never a live client)
- `BEZIER_STEPS` named int for flattening `c` items; recorded on the summary
- `list_pages`, `mark_region`, `propose_station`, `derive_calibration`, `propose_paths`, `normalize_to_engineering` (summary keys include `transform` with `page_space`, `y_flip`, `s_h`, `s_v`, `tim`, `datum`), `render_overlay`, `require_run_artifact`, `pdf_areas_table`
- `calibration_token` / `geometry_token` dicts with official_provenance
- `op_pdf_pages` / `op_pdf_regions` / `op_pdf_calibration_propose` / `op_pdf_calibration_approve` / `op_pdf_paths` / `op_pdf_geometry_propose` / `op_pdf_geometry_approve` / `op_pdf_volume`
- CLI `kcs pdf` and MCP tools `pdf_pages`, `pdf_regions`, `pdf_calibration_propose`, `pdf_calibration_approve`, `pdf_paths`, `pdf_geometry_propose`, `pdf_geometry_approve`, `pdf_volume`
- Run artifacts: `pdf/thumbs/page-N.png`, `pdf/regions/*.json`, overlay PNGs, `summaries/pdf-p{page}-{canonical_id}.json`, gate-tagged rows in `approvals.json`, `volume.json` from the bridge

<objective>
Ship the production tracer: one synthetic vector PDF through pages, region, station, calibration approval, path picks, geometry approval, compute_section_areas, and compute_aea, exposed by CLI and MCP over the same op_pdf_* functions (ING-05, D-01, D-02, D-03, D-05, D-06, D-09, D-13, D-14, D-15).

Purpose: Prove the adapter plus two-step tokens plus unchanged area/AEA kernel end-to-end before raster drafts, fragment joins, competing stations, and audit projection.

Scope: estimate.tokens 80000 is uncalibrated (sample_count 0, ADR-2629). 2 tasks and 5 files stay inside plan limits; this plan stays unsplit.

Output: the pytest names listed in verification exit 0; tests/test_golden.py still passes.
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/STATE.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-01-PLAN.md
@src/kcs_core/cad.py
@src/kcs_core/ops.py
@src/kcs_core/run.py
@src/kcs_core/profile.py
@src/kcs_core/area.py
@src/kcs_core/calc.py
@src/kcs_core/reconcile.py
@src/kcs_core/result.py
@src/kcs_core/geometry.py
@src/kcs_cli/main.py
@src/kcs_mcp/server.py
@tests/conftest.py
@tests/test_pdf_ingest.py
@tests/test_pdf_calibration.py
@tests/test_pdf_volume.py
@tests/test_pdf_geometry.py
@tests/test_kcs_mcp.py

<interfaces>
From src/kcs_core/cad.py (copy shape, do not import CadError for PDF):
- HOST_SEQUENCE is a documented tuple, never a live MCP client
- CadError(errors: list[str])
- ARC_SAGITTA named Decimal — PDF uses BEZIER_STEPS named int analog
- Decimal(str(page_float)) for every get_drawings / words / anchor coordinate
- require_working_dxf: verify_sources must be active; resolved path is_relative_to run_dir

From src/kcs_core/run.py:
- _SUPPORTED_SUFFIXES currently dwg, xlsm, pdf, xlsx, csv — add png, jpg, jpeg, tif, tiff
- sha256_file, start_run, verify_sources, StartRunError
- file_type stored as suffix.upper() so PNG/JPG/JPEG/TIF/TIFF

From src/kcs_core/profile.py:
- summary_hash(summary: dict) -> str
- official_provenance(gate, action, summary_text, canonical_payload, reviewer, driver="cli") -> dict
- token_valid(token, summary) -> bool
- confirm_section still hardcodes its reviewer identity — new PDF tokens must not copy that; ops calls _official_reviewer_error first

From src/kcs_core/area.py:
- compute_section_areas(run_dir, section_id) requires units_confirmed is True and last approvals.json row for that section passing token_valid against the full summary
- _token last-wins approved rows with matching section key
- compute_areas skips sections without a matching token (paused, no totals)
- entities[handle].points are {x, y, bulge} strings in engineering metres
- section_id must not collide with CAD sec-{canonical_id}; use pdf-p{page}-{canonical_id}

From src/kcs_core/ops.py:
- envelope / _error_envelope / resolve_run / _proposal_triple / _official_reviewer_error / _load_json
- op_discover, op_repair_propose, op_lift_approve_section shapes to copy
- op_volume loads tabular.json only — do not extend it; add op_pdf_volume

From src/kcs_core/reconcile.py:
- _remaining_table(rows) builds TabularMapping(sheet=None, station_col="station", areas=[SeriesMapping(kind, kind)...]) then TableRow(station, {kind: Decimal}, {})
- pdf_areas_table copies that shape from areas.json confirmed kind totals

From src/kcs_core/result.py:
- write_summary, write_approvals, write_sections, write_areas, write_volume
- write_approvals appends dicts via _to_dict (passthrough for dict)

From src/kcs_core/geometry.py:
- _distance(p1, p2) Decimal Euclidean — import or duplicate the four lines with a docstring saying so
- parse_station stays in kcs_core.station

From src/kcs_cli/main.py:
- render_envelope is the only printer; add kcs pdf with mutually exclusive actions like kcs lift
- import new op_pdf_* next to the existing op_* import block

From src/kcs_mcp/server.py:
- One @mcp.tool per op; _dumps(envelope); approve tools take reviewer: str and pass driver="mcp"
- Add a PDF section before main(); no generic dispatcher

Calibration math (D-05, D-06) — all Decimal:
- s_h = real_distance / _distance(h1, h2)
- s_v = real_delta_elev / abs(v1.y - v2.y)
- offset = s_h * (x - x_tim)
- elevation = elev_datum + s_v * (y_datum - y)
- Euclidean pair distance (RESEARCH Q3 RESOLVED)
- fail closed: non-positive scales, coincident anchors, anchors outside region, non-Decimal numerics

Two hashes (D-14):
- calibration token summary_hash = summary_hash(calibration_block); gate pdf_calibration; section = section_id; approved True; plus official_provenance
- geometry token summary_hash = summary_hash(full_summary including calibration and calibration_hash); gate pdf_geometry
- Append both to approvals.json (ponytail: no new ledger). Last-wins _token plus token_valid on the full summary means a calibration-only last row cannot license compute.

Synthetic tracer geometry (in tests, not invented sample-DWG numbers):
- Page 842 x 595; two pages
- H anchors (100,500) and (200,500) real 10 m; V anchors (80,400) and (80,500) real 10 m; tim (100,500); datum (100,500) elev 100
- Existing (100,500)-(200,500); design (100,480)-(200,480); closures at x=100 and x=200 between y=500 and y=480 so engineering 10 m by 2 m = 20 m² existing-design
- Page 0 station text Km30+620; page 1 station text Km30+640
- Overlay zoom Matrix(1,1) or 0.5; draw on a freshly opened copy; never doc.save of the source path
</interfaces>
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>End-to-end confirmed vector PDF — pages through AEA</name>
  <precondition>07-01 completed: pymupdf 1.28.x is importable and the Wave 0 test function names exist</precondition>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/run.py</files>
  <read_first>src/kcs_core/cad.py, src/kcs_core/run.py, src/kcs_core/profile.py, src/kcs_core/area.py, src/kcs_core/reconcile.py, src/kcs_core/result.py, src/kcs_core/geometry.py, tests/test_pdf_ingest.py, tests/test_pdf_calibration.py, tests/test_pdf_volume.py, tests/test_pdf_geometry.py, .planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md, .planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md</read_first>
  <behavior>
    - Tracer node-ids fail until this module exists, then pass without AutoCAD: all tests/test_pdf_ingest.py names; tests/test_pdf_calibration.py::test_hv_scales_independent_decimal, test_transform_y_flip, test_fail_closed_zero_distance, test_fail_closed_anchor_outside_region, test_fail_closed_coincident_anchors, test_pixels_not_metres, test_tim_mark_required; tests/test_pdf_volume.py::test_kinds_via_compute_section_areas, test_bridge_compute_aea, test_two_station_aea_interval; tests/test_pdf_geometry.py::test_vector_ids_no_stroke_role, test_calibration_change_invalidates_geometry, test_unconfirmed_section_uncomputed, test_overlay_keeps_original
    - Two confirmed PDF sections at Km30+620 and Km30+640 each yield existing-design total Decimal 20 through compute_section_areas; pdf_areas_table plus compute_aea over that range yields interval length 20 and V = 20 * (20+20)/2 (D-05, D-09, criterion 3)
  </behavior>
  <reversibility rating="costly">Calibration JSON keys and pdf-p{page}-{canonical_id} become the content hashed by tokens and later audit projection; renaming them later churns fixtures and Antigravity payloads.</reversibility>
  <action>
    Create src/kcs_core/pdfimg.py copying cad.py module shape: docstring that sources are read-only and artifacts live under the run; HOST_SEQUENCE names AutoCAD drawing/open read-only, drawing/plot_pdf to a new run/work file, and a pymupdf raster twin as a new file — never a live MCP client and never QSAVE of the source DWG (D-16 host contract). PdfImgError(errors: list[str]). BEZIER_STEPS named int; flatten get_drawings `c` items with that count and record it on the summary; never smooth user-picked points.

    Extend _SUPPORTED_SUFFIXES in src/kcs_core/run.py with png, jpg, jpeg, tif, tiff only. Leave sha256_file and the unsupported-type error text unchanged.

    require_run_artifact(run_dir, path): verify_sources must return active; Path.resolve().is_relative_to(run_dir.resolve()) or raise PdfImgError. Overlay/thumbnail/JSON writers use it.

    list_pages(run_dir, source_path): pymupdf.open the source (import pymupdf, not fitz); write thumbs under run/pdf/thumbs/page-{n}.png via get_pixmap(matrix=Matrix(0.5,0.5), alpha=False).tobytes("png"); persist pdf/pages.json with page index, width/height from page.rect, word_count; do not call get_drawings (D-01).

    mark_region(run_dir, source_path, page, rect): store pdf/regions/{region_id}.json with the rectangle in declared page space; write a preview PNG showing the rectangle on a copy (D-02). propose_station uses page.get_text("words") tuples (x0,y0,x1,y1,word,...) near the region as a proposal through parse_station; scans with zero words leave station None for the user to supply (D-03). Do not add an OCR engine.

    derive_calibration: Decimal(str(...)) on every page coordinate; s_h and s_v independent (D-05); tim and datum required marks, never crop/envelope/design midpoint (D-06); section-local (D-07 — this tracer uses one calibration per section even on a shared page). Record page.rect and, for raster, pixel dimensions plus the px/pt factor. Fail closed into PdfImgError.errors.

    propose_paths: get_drawings only after page plus region exist; clip by region rect; stable id p{page}-d{index}; stroke color is evidence not a role (D-09).

    normalize_to_engineering writes a summary compatible with tests/conftest.py build_tracer_summary plus keys source, page, region, calibration, calibration_hash, and transform. The transform object on the section summary includes page_space (declared page space: page.rect and, for raster, pixel dimensions plus the px/pt factor), y_flip, s_h, s_v, tim, and datum (numeric fields as Decimal strings). 07-04 copies transform from this summary; write it here, not in audit.py. entities points are engineering metres as strings with bulge 0. section_id pdf-p{page}-{canonical_id}. units metres; set units_confirmed True only when writing the geometry-approved summary. write_summary for the file; write_sections so compute_areas can discover the section (excluded false).

    calibration_token / geometry_token: dicts with section, summary_hash, approved True, gate pdf_calibration or pdf_geometry, plus official_provenance. Reviewer comes from the caller. Append via write_approvals.

    render_overlay: fresh pymupdf.open of the source; Shape draw of the region rectangle, H/V calibration anchors, tim, datum/elevation-datum mark, offset axis, elevation axis, left/right direction mark, and picked paths; commit(overlay=True); pixmap PNG under the run (D-13, D-06). Never save the source path.

    D-13 parameter/status table is JSON on the calibration/geometry proposal payload and on the written summary (CLI/MCP envelopes in task 2 carry the same fields; Antigravity displays them — not a browser page). Required keys: source, page, region, original station display, horizontal anchors plus real_distance, vertical anchors plus real_delta, s_h, s_v as Decimal strings, tim, datum elevation, selected line ids and roles, unresolved items (missing marks, low-confidence, competing station).

    pdf_areas_table(run_dir): verify_sources active; read areas.json confirmed approved kind totals; build TabularTable like reconcile._remaining_table; caller runs compute_aea then write_volume (reuse volume.json so audit._aea_steps already sees it). Do not add a second volume formula. Do not change area.py or calc.py.

    Raster drafts, fragment concatenation, D-04 primary selection, and D-08 external locators stay unimplemented here (07-03).
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_ingest.py tests/test_pdf_calibration.py::test_hv_scales_independent_decimal tests/test_pdf_calibration.py::test_transform_y_flip tests/test_pdf_calibration.py::test_fail_closed_zero_distance tests/test_pdf_calibration.py::test_fail_closed_anchor_outside_region tests/test_pdf_calibration.py::test_fail_closed_coincident_anchors tests/test_pdf_calibration.py::test_pixels_not_metres tests/test_pdf_calibration.py::test_tim_mark_required tests/test_pdf_volume.py::test_kinds_via_compute_section_areas tests/test_pdf_volume.py::test_bridge_compute_aea tests/test_pdf_volume.py::test_two_station_aea_interval tests/test_pdf_geometry.py::test_vector_ids_no_stroke_role tests/test_pdf_geometry.py::test_calibration_change_invalidates_geometry tests/test_pdf_geometry.py::test_unconfirmed_section_uncomputed tests/test_pdf_geometry.py::test_overlay_keeps_original -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>One vector PDF path produces 20 m² existing-design and AEA over two stations through the existing kernel; source bytes unchanged (ING-05, D-01, D-02, D-03, D-05, D-06, D-09, D-13, D-14).</done>
  <acceptance_criteria>
    - src/kcs_core/pdfimg.py exists and defines PdfImgError, HOST_SEQUENCE, BEZIER_STEPS, list_pages, mark_region, propose_station, derive_calibration, propose_paths, normalize_to_engineering, render_overlay, require_run_artifact, pdf_areas_table, calibration_token, geometry_token
    - run.py _SUPPORTED_SUFFIXES includes png, jpg, jpeg, tif, tiff
    - area.py and calc.py are unmodified
    - Overlay PNG marks region, H/V anchors, tim, datum, offset/elevation axes, and left/right direction (D-13, D-06)
    - Proposal/summary JSON includes the D-13 status-table keys named in the action (source, page, region, station display, H/V anchors and reals, s_h, s_v, tim, datum elevation, selected line ids/roles, unresolved items)
    - normalize_to_engineering writes an explicit transform object on the section summary with keys page_space, y_flip, s_h, s_v, tim, datum
    - The automated pytest command exits 0
    - Source sha256 after overlay equals the run.json hash
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Wire op_pdf_*, kcs pdf, and typed MCP tools</name>
  <files>src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py</files>
  <read_first>src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, src/kcs_core/pdfimg.py, tests/test_kcs_mcp.py, tests/test_pdf_geometry.py</read_first>
  <behavior>
    - test_reviewer_required_non_generic: approve ops with empty reviewer or the confirm_section hardcoded identity return status error and write no ledger row (D-15)
    - test_mcp_pdf_pages_envelope: tool pdf_pages JSON has exactly keys status, data, artifacts, checkpoints, errors
    - test_pdf_proposal_approve_not_combined: pdf_calibration_propose and pdf_calibration_approve are distinct tools; same for geometry; propose envelopes include summary, canonical_payload, payload_hash
    - test_parity_pdf_volume: op_pdf_volume vs kcs pdf --volume vs MCP pdf_volume match after dropping TRANSPORT_KEYS
    - test_unconfirmed_volume_refused: op_pdf_volume is not status ok when geometry tokens are missing
  </behavior>
  <reversibility rating="costly">Typed MCP tool names become an Antigravity contract; renaming them later needs a client migration (phase 6 D-09).</reversibility>
  <action>
    Add op_pdf_pages, op_pdf_regions, op_pdf_calibration_propose, op_pdf_calibration_approve, op_pdf_paths, op_pdf_geometry_propose, op_pdf_geometry_approve, op_pdf_volume to src/kcs_core/ops.py. Each returns envelope(...). Extraction ops: resolve_run, require_run_artifact / verify_sources, call pdfimg, persist JSON, put artifact paths on the envelope; PdfImgError via _error_envelope; OSError/ValueError separately. Propose ops return _proposal_triple plus checkpoints gate pdf_calibration or pdf_geometry and do not append a ledger row (D-14 propose/approve split). Approve ops: required section and reviewer first, then _official_reviewer_error, then write_approvals of calibration_token or geometry_token with driver from the caller (default cli). op_pdf_volume builds the table via pdf_areas_table, compute_aea, write_volume; paused/error when any requested section lacks a valid geometry token.

    CLI: one pdf subcommand with mutually exclusive flags --pages --region --calibrate --approve-calibration --paths --geometry --approve-geometry --volume, plus --run, --source, --page, --rect, --section, --anchors, --picks, --start, --end, --series, --reviewer. _cmd_pdf only parses and calls the matching op, then render_envelope. No new printers.

    MCP: one @mcp.tool per op named pdf_pages, pdf_regions, pdf_calibration_propose, pdf_calibration_approve, pdf_paths, pdf_geometry_propose, pdf_geometry_approve, pdf_volume. Approve tools require reviewer: str and pass driver="mcp". Return _dumps of the op envelope. Do not add a generic operation dispatcher. Do not import AutoCAD or Excel MCP.

    Raster-draft tools wait for 07-03.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py::test_reviewer_required_non_generic tests/test_pdf_volume.py::test_unconfirmed_volume_refused tests/test_kcs_mcp.py::test_mcp_pdf_pages_envelope tests/test_kcs_mcp.py::test_parity_pdf_volume tests/test_kcs_mcp.py::test_pdf_proposal_approve_not_combined tests/test_golden.py -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>CLI and MCP drive the same op_pdf_* tracer path with explicit reviewer provenance (ING-05, D-14, D-15).</done>
  <acceptance_criteria>
    - src/kcs_core/ops.py defines each op_pdf_* listed in artifacts.exports
    - kcs_cli.main imports those ops and registers parser pdf
    - kcs_mcp.server defines the eight tools and none of them both propose and approve
    - The automated pytest command exits 0
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| untrusted PDF/image bytes → pdfimg | Page operators and raster pixels cross into calibration/picks |
| Antigravity/CLI args → op_pdf_* | Paths, rectangles, anchors, reviewer strings |
| op_pdf_* → area/calc kernel | Only token-gated engineering coordinates may enter quantities |
| pdfimg writers → run directory | Artifacts must stay under the run; sources stay read-only |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-02 | Tampering | derive_calibration | high | mitigate | Independent H/V anchors, fail-closed PdfImgError, no DPI/page-size default metres (D-05, D-06) |
| T-07-03 | Tampering | list_pages / render_overlay | high | mitigate | Fresh open, never save source; sha256_file compared in tests; outputs under run/pdf |
| T-07-04 | Tampering | require_run_artifact | medium | mitigate | verify_sources plus is_relative_to(run_dir) like cad.require_working_dxf |
| T-07-05 | Tampering | start_run suffixes + pymupdf.open | medium | mitigate | Allowlist png/jpg/jpeg/tif/tiff/pdf; parse errors fail closed |
| T-07-06 | Repudiation | propose_paths | high | mitigate | Color/style not roles; compute only after geometry token (D-09, D-14) |
| T-07-08 | Tampering | propose_station | high | mitigate | Words are proposals; parse_station; no in-core OCR (D-03) |
| T-07-SC | Tampering | pymupdf runtime | high | mitigate | Already gated in 07-01; this plan only imports the pinned module |
</threat_model>

<verification>
Task 1 tracer node-ids plus task 2 pytest names exit 0. tests/test_golden.py still passes. test_section_local_calibration, test_external_value_needs_image_anchor, test_geometry_stale_after_line_edit, test_raster_draft_not_compute, test_low_confidence_uncomputed, test_fragments_one_line_no_bridge, and test_competing_station_primary stay for 07-03 — leave those tests failing rather than pytest.skip.
</verification>

<success_criteria>
- Confirmed synthetic PDF sections compute 20 m² existing-design through compute_section_areas
- Two-station AEA uses compute_aea via pdf_areas_table
- Unconfirmed sections stay paused
- CLI and MCP envelopes match on pdf_volume after dropping transport keys
- Source files remain hash-identical
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-02-SUMMARY.md` when done
</output>
