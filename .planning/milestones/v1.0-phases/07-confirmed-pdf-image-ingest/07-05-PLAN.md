---
phase: 07-confirmed-pdf-image-ingest
plan: 05
type: execute
wave: 5
depends_on:
  - "07-04"
files_modified:
  - src/kcs_core/pdfimg.py
  - src/kcs_core/ops.py
  - tests/test_pdf_geometry.py
autonomous: true
gap_closure: true
requirements:
  - ING-05
estimate:
  tokens: 40000
  raw_tokens: 40000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines"
    - "User can register Antigravity-proposed raster point sequences as untrusted drafts; those drafts never authorize compute until geometry approval on the overlay"
    - "A PNG with registered draft line_ids becomes engineering entities through normalize_to_engineering / op_pdf_geometry_propose after geometry_token with a named reviewer, then compute_section_areas yields kinds (ING-05, D-10, D-13, D-14, D-15)"
    - "Two confirmed regions on one PDF page own disjoint path handles and both compute_section_areas (ING-05, D-07, D-09)"
    - statement: "ING-05 edge-probe row was unclassified; acceptance is CONTEXT D-01..D-16 plus ROADMAP criteria rather than a guessed extra classifier (ING-05)"
      verification: backstop
  artifacts:
    - path: src/kcs_core/pdfimg.py
      provides: "draft line_ids resolve as pick candidates; propose_paths ids namespaced by source and region"
    - path: src/kcs_core/ops.py
      provides: "op_pdf_geometry_propose calls render_overlay and lists the overlay PNG on the envelope"
    - path: tests/test_pdf_geometry.py
      provides: "test_raster_draft_geometry_approve_computes, test_same_page_regions_distinct_handles_compute"
  key_links:
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/pdfimg.py
      via: "register_raster_draft JSON is read by normalize_to_engineering as pick candidates, still units_confirmed false until geometry_token (D-10)"
      pattern: "_load_raster_draft"
    - from: src/kcs_core/ops.py
      to: src/kcs_core/pdfimg.py
      via: "op_pdf_geometry_propose calls render_overlay on the written summary picks (D-13)"
      pattern: "render_overlay"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/area.py
      via: "namespaced path ids so compute_section_areas does not see one handle on two confirmed summaries (D-09, D-07)"
      pattern: "propose_paths"
  prohibitions:
    - statement: "Unconfirmed or untrusted drafts MUST NOT produce paid m²"
      status: resolved
      verification: test
    - statement: "Source PDF or PNG bytes MUST NOT be rewritten"
      status: resolved
      verification: test
    - statement: "Pixels or PDF points MUST NOT be treated as metres"
      status: resolved
      verification: test
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- Private pick-candidate lookup in `src/kcs_core/pdfimg.py` used by `normalize_to_engineering` and `render_overlay`: vector `propose_paths` rows union registered raster-draft rows for the derived `section_id`
- Namespaced `propose_paths` id `{source_sha256[:8]}-p{page}-x{xmin}y{ymin}x{xmax}y{ymax}-d{idx}` with each rect coord `str(Decimal(str(v)))` (D-09, D-07)
- Draft entity handles `{section_id}:{line_id}` so two sections cannot share a host line_id in `compute_section_areas`
- `op_pdf_geometry_propose` calls `render_overlay` and returns the overlay PNG under `pdf/overlays/` via `require_run_artifact` (D-13)
- `tests/test_pdf_geometry.py::test_raster_draft_geometry_approve_computes`
- `tests/test_pdf_geometry.py::test_same_page_regions_distinct_handles_compute`
- `test_vector_ids_no_stroke_role` asserts unique, stable, and disjoint-across-rects ids (no dense per-clip index)

## assumption_delta_decision

`gsd_run query assumption-delta scan "7"` returned `detected: false`. Treat raster drafts as a **promote**, not a second confirm API: one pick row (`path_id` plus optional `points`) already used by vector ids, fragment lists, and D-11 edits. Draft `line_id` values enter that same map. Do not add `op_pdf_raster_approve` or a parallel MCP tool.

<objective>
Close the two ING-05 verification holes: feed registered raster-draft points into `normalize_to_engineering` / `op_pdf_geometry_propose` as confirmable picks gated on `geometry_token` (D-10, D-13, D-14), and namespace path ids by source and region so two regions on one page both compute (D-07, D-09).

Purpose: Image ingest and same-page multi-section sheets are named by the phase goal and failed truths 1 and 13. The vector-PDF one-region tracer already works; do not rebuild it.

Output: PNG draft → propose/approve with a named reviewer → overlay PNG → `compute_section_areas` kinds; two same-page regions with disjoint handles both compute. `test_raster_draft_not_compute` still refuses compute before the geometry token.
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
@.planning/phases/07-confirmed-pdf-image-ingest/07-VERIFICATION.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-03-SUMMARY.md
@src/kcs_core/pdfimg.py
@src/kcs_core/ops.py
@src/kcs_core/area.py
@tests/test_pdf_geometry.py
@tests/test_pdf_volume.py
@tests/test_pdf_calibration.py

<interfaces>
From src/kcs_core/pdfimg.py:
- propose_paths(run_dir, source_path, page, rect) -> list[dict] with id, points, closed, color/fill/width/type evidence. Today id is only page plus drawing index, reset per clip.
- normalize_to_engineering(run_dir, source_path, page, rect, calibration, picks, station) looks up pick path_id (or path_id list for D-12) only in propose_paths. Sid is pdf-p{page}-{canonical_id}, assigned after the pick loop. Move sid derivation before the pick loop so drafts for that sid can join the candidate map.
- register_raster_draft(run_dir, section_id, drafts, proposer) writes pdf/drafts/{section_id}.json with trusted false and copies raster_draft provenance. It must stay a proposal: no token, no units_confirmed.
- _load_raster_draft(run_dir, section_id) already exists; reuse it.
- render_overlay(run_dir, source_path, page=0, region=None, calibration=None, picks=None) writes pdf/overlays/page-{page}-overlay.png. Prefer pick["points"] then candidate lookup. Add section_id so the file is pdf/overlays/{section_id}-overlay.png when known; otherwise page plus rect slug. require_run_artifact on the path.
- pick rows already carry path_id, role, confidence, points after normalize.

From src/kcs_core/ops.py:
- op_pdf_geometry_propose(run, source, page, rect, picks, section=None, station=None, edit=None) calls normalize_to_engineering then returns the proposal triple. It does not call render_overlay (edit path does). After normalize, call render_overlay with summary page, region, calibration, summary["picks"], section_id=sid. Put the overlay path on artifacts. Do not append a geometry token here (D-14).
- op_pdf_geometry_approve still requires a named reviewer (not the generic confirm_section identity), a matching pdf_calibration token, and blocked false (D-15, D-14).
- op_pdf_raster_draft and op_pdf_calibration_propose already persist drafts and calibration JSON. Reuse them in the tracer test. No new op or MCP tool.

From src/kcs_core/area.py:
- compute_section_areas refuses a source handle owned by two confirmed summaries. Do not change area.py. Fix the ids.

From tests/test_pdf_geometry.py:
- RECT, H_ANCHORS, V_ANCHORS, TIM, DATUM, DATUM_ELEV, RV, _png_bytes, _synthetic_pdf, _picks, _confirm_pdf_section, test_raster_draft_not_compute.
- _png_bytes is an 800x600 pixmap. Opened as an image document, page height is 450 pt. RECT ymax 520 does not fit. Use a region inside the PNG page (same band as test_pixels_not_metres: (60, 280, 260, 420)) with matching anchors and draft points so s_h and s_v are Decimal 0.1 and existing-design is 20 m².
- test_vector_ids_no_stroke_role currently expects dense page-plus-index ids. Update it in task 2, not by weakening uniqueness/stability/no-role assertions.
- Do not pytest.skip or delete test_raster_draft_not_compute.

From tests/test_pdf_calibration.py:
- RECT_B = (300, 380, 500, 520) for the second same-page region (D-07). The two-region compute test must draw a second existing/design/closure cluster inside RECT_B with a different station word (Km30+640), not the same canonical as region A (D-04 primary is a different gate).

Decimal: every scale and coordinate is Decimal(str(...)). Do not call the builtin round function. Do not treat page points as metres (D-05).
</interfaces>
</context>

<tasks>

<task type="tracer">
  <name>End-to-end raster-draft confirm and same-page two-region compute</name>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, tests/test_pdf_geometry.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, src/kcs_core/area.py, tests/test_pdf_geometry.py, tests/test_pdf_volume.py, .planning/phases/07-confirmed-pdf-image-ingest/07-VERIFICATION.md, .planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md</read_first>
  <action>
    Add two named tests in tests/test_pdf_geometry.py that fail on current code, then implement until they pass. Do not add a new MCP tool, CLI flag, or confirm API. Promote the existing pick row (path_id plus optional points) so raster drafts and vector ids share one lookup (D-10, assumption_delta promote).

    test_raster_draft_geometry_approve_computes (probe A / D-10 / D-13 / D-14 / D-15): start_run a PNG from _png_bytes; mark_region with a rectangle that fits the image page; derive_calibration with independent H/V anchors, tim, and datum_elev so s_h and s_v are Decimal 0.1 (D-05, D-06); persist that calibration through op_pdf_calibration_propose for section pdf-p0-30620 and approve it with reviewer RV via op_pdf_calibration_approve; register_raster_draft (or op_pdf_raster_draft) with proposer antigravity and four page-space polylines (existing, design, two closures) that normalize to the same 10 m by 2 m existing-design rectangle as tests/test_pdf_volume.py; assert raster_draft.trusted is False and compute_section_areas still raises AreaError; call op_pdf_geometry_propose with picks whose path_id values are those draft line_ids, role existing/design/closure, confidence high, and station Km30+620; assert envelope artifacts include an overlay PNG under the run that exists on disk (D-13); assert the summary units_confirmed is False and raster_draft.trusted stays False; op_pdf_geometry_approve with reviewer RV; compute_section_areas for pdf-p0-30620 returns existing-design total Decimal 20. Source PNG sha256 is unchanged. Do not import an OCR or vision library.

    test_same_page_regions_distinct_handles_compute (probe C / D-07 / D-09): one-page synthetic PDF with two non-overlapping clusters (RECT around Km30+620 and RECT_B around Km30+640), each with existing, design, and two closures analog to _synthetic_pdf. Mark both regions, derive_calibration per region (D-07), propose_paths per rect, confirm each through normalize_to_engineering plus calibration_token and geometry_token with RV (reuse _confirm_pdf_section shape with per-region rect/anchors/station). Assert the two summaries' entity handle sets are disjoint. compute_section_areas succeeds for both section ids and each existing-design total is Decimal 20. Do not change src/kcs_core/area.py.

    In pdfimg.py, derive section_id from the parsed station before resolving picks. Build one candidate map: propose_paths rows plus, when pdf/drafts/{sid}.json exists, each draft as points in declared page space keyed by the host line_id. Entity key written into roles/entities/closures for a draft is {sid}:{line_id}. Vector ids from propose_paths become {sha256_file(source)[:8]}-p{page}-x{xmin}y{ymin}x{xmax}y{ymax}-d{idx} with each rect number str(Decimal(str(v))) and idx dense over that clip only. Same source plus rect plus index is stable across propose_paths, normalize_to_engineering, and render_overlay. If a draft line_id equals a vector id, raise PdfImgError. Missing pick id still raises PdfImgError naming the id and page. Draft points outside the region fail closed like D-11 edits. Decimal(str) for every coordinate; no builtin rounding.

    register_raster_draft stays untrusted: trusted false, no approvals.json row, units_confirmed not set true.

    In op_pdf_geometry_propose (non-edit path), after normalize_to_engineering succeeds, call render_overlay with the summary's source, page, region rect, calibration, picks, and section_id. Include that overlay path in envelope artifacts. Keep propose/approve split. Reviewer checks stay in the approve ops.

    Discovery is Level 0: existing pymupdf, no new dependency.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py::test_raster_draft_geometry_approve_computes tests/test_pdf_geometry.py::test_same_page_regions_distinct_handles_compute tests/test_pdf_geometry.py::test_raster_draft_not_compute -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line, or "0 passed" in the summary line</fails_when>
  </verify>
  <done>PNG drafts become paid kinds only after geometry_token; two same-page regions both compute with disjoint handles (ING-05, D-10, D-09, D-13, D-07).</done>
  <acceptance_criteria>
    - tests/test_pdf_geometry.py defines test_raster_draft_geometry_approve_computes and test_same_page_regions_distinct_handles_compute
    - The automated pytest command exits 0 with those three node-ids passed
    - test_raster_draft_not_compute still asserts trusted is False, no pdf_ gate token, paused compute_areas, and AreaError from compute_section_areas
    - After geometry approve, compute_section_areas existing-design for the PNG section is Decimal 20
    - op_pdf_geometry_propose artifacts include a PNG under the run directory
    - Two confirmed same-page summaries have disjoint entity keys and both return existing-design Decimal 20
    - src/kcs_core/area.py is unmodified
    - No new FastMCP tool name and no new kcs pdf flag
  </acceptance_criteria>
</task>

<task type="auto">
  <name>Lock namespaced path ids and keep the existing geometry suite green</name>
  <files>tests/test_pdf_geometry.py</files>
  <read_first>tests/test_pdf_geometry.py, src/kcs_core/pdfimg.py, tests/test_pdf_volume.py</read_first>
  <action>
    Update test_vector_ids_no_stroke_role (D-09): keep assertions that ids are unique, stable across two propose_paths calls on the same rect, color/style survive as evidence, and no role is inferred from stroke. Stop expecting dense page-plus-index-only ids. Assert two different rects on page 0 produce disjoint id sets, and every id contains sha256_file(src)[:8] plus the page and the Decimal rect slug used by propose_paths.

    Re-run the existing geometry, volume, and golden tests so the vector tracer, fragment join (D-12), competing primary (D-04), overlay source-hash guard (D-13), unconfirmed pause, and 20 m² existing-design kinds still pass. Do not skip or delete tests. Do not change tests/test_golden.py.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py tests/test_pdf_volume.py tests/test_golden.py -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line, or "0 passed" in the summary line</fails_when>
  </verify>
  <done>Path ids are unique per source and region; existing ING-05 geometry and golden tests stay green (D-09, D-07).</done>
  <acceptance_criteria>
    - test_vector_ids_no_stroke_role passes without requiring page-plus-index-only ids
    - Two rects on one page yield disjoint propose_paths id sets
    - The automated pytest command exits 0
    - tests/test_golden.py is unmodified
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| host raster points → pdfimg | Antigravity-proposed vertices cross into candidate lookup; they are untrusted until geometry_token |
| untrusted PDF/image bytes → pdfimg | Page operators and pixels still cannot be metres |
| op_pdf_geometry_propose → overlay file | Run-dir write; source bytes stay read-only |
| confirmed summaries → compute_section_areas | Duplicate handles would mix two stations' paid m² |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-01 | Tampering | register_raster_draft → normalize_to_engineering | high | mitigate | Drafts stay trusted false; units_confirmed stays false until geometry_token with a named reviewer; test_raster_draft_not_compute must remain green (D-10, D-14, D-15) |
| T-07-11 | Tampering | propose_paths ids / compute_section_areas | high | mitigate | Namespace ids by source sha256 prefix, page, and rect slug so two regions cannot share one handle and pay the wrong m² (D-09, D-07) |
| T-07-03 | Tampering | render_overlay | high | mitigate | Fresh open, never save the source; overlay path under the run via require_run_artifact; sha256 of the PNG/PDF source unchanged |
| T-07-04 | Tampering | overlay path | medium | mitigate | require_run_artifact is_relative_to(run_dir) on the overlay PNG (primary run-dir boundary) |
| T-07-13 | Tampering | op_pdf_geometry_propose overlay skip | high | mitigate | Propose calls render_overlay so the reviewer sees picked draft or vector points on the original image before approve (D-13) |
</threat_model>

<verification>
Task 1 node-ids plus test_raster_draft_not_compute exit 0. Task 2 full test_pdf_geometry.py, test_pdf_volume.py, and test_golden.py exit 0. Do not invent sample-DWG measurements. D-16 paired AutoCAD UAT stays human (07-USER-SETUP.md).
</verification>

<success_criteria>
- Failed truth 1 is observable: image sections confirm picked draft lines after scale/tim/datum tokens, and same-page vector regions both compute
- Failed truth 13 is observable: drafts remain untrusted until overlay geometry approval, then kinds exist
- Unconfirmed drafts still produce no paid m²
- Source PNG/PDF bytes unchanged
- area.py and golden fixtures unchanged
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-05-SUMMARY.md` when done
</output>
