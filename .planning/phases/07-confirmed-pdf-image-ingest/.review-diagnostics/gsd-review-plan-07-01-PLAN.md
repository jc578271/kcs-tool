---
phase: 07-confirmed-pdf-image-ingest
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - pyproject.toml
  - uv.lock
  - tests/test_pdf_ingest.py
  - tests/test_pdf_calibration.py
  - tests/test_pdf_geometry.py
  - tests/test_pdf_volume.py
  - tests/test_kcs_mcp.py
autonomous: false
requirements:
  - ING-05
estimate:
  tokens: 40000
  raw_tokens: 40000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - "pyproject.toml [project] dependencies pins pymupdf>=1.28.2,<2 and the installed distribution version starts with 1.28 (ING-05, T-07-SC)"
    - "tests/test_pdf_ingest.py defines test_png_source_registers_with_hash, test_jpeg_source_registers, test_tiff_source_registers, test_unsupported_suffix_refused, test_pdf_pages_list_and_thumbnails, test_pages_skips_path_extraction, test_region_preview_png_under_run, test_station_proposal_from_words, test_scan_without_words_user_station, test_source_bytes_unchanged_after_pages, and test_pymupdf_runtime_import (ING-05, D-01, D-02, D-03)"
    - "tests/test_pdf_calibration.py defines test_hv_scales_independent_decimal, test_transform_y_flip, test_fail_closed_zero_distance, test_fail_closed_anchor_outside_region, test_fail_closed_coincident_anchors, test_section_local_calibration, test_pixels_not_metres, test_tim_mark_required, and test_external_value_needs_image_anchor (ING-05, D-05, D-06, D-07, D-08)"
    - "tests/test_pdf_geometry.py defines test_vector_ids_no_stroke_role, test_geometry_stale_after_line_edit, test_calibration_change_invalidates_geometry, test_unconfirmed_section_uncomputed, test_low_confidence_uncomputed, test_raster_draft_not_compute, test_fragments_one_line_no_bridge, test_competing_station_primary, test_reviewer_required_non_generic, and test_overlay_keeps_original (ING-05, D-04, D-09, D-10, D-11, D-12, D-13, D-14, D-15)"
    - "tests/test_pdf_volume.py defines test_kinds_via_compute_section_areas, test_bridge_compute_aea, test_unconfirmed_volume_refused, and test_two_station_aea_interval (ING-05 criterion 3)"
    - "tests/test_kcs_mcp.py defines test_mcp_pdf_pages_envelope, test_parity_pdf_volume, and test_pdf_proposal_approve_not_combined (ING-05, RUN-01 parity)"
    - statement: "ING-05 edge-probe row was unclassified; acceptance is the CONTEXT D-01..D-16 plus ROADMAP criteria (confirm scale/tim/datum/picks before compute; unconfirmed stays uncomputed; same area/volume kinds as DWG) rather than a guessed extra classifier (ING-05)"
      verification: backstop
  artifacts:
    - path: pyproject.toml
      provides: "pymupdf runtime pin"
    - path: tests/test_pdf_ingest.py
      provides: "ING-05 Wave 0 ingest tests"
    - path: tests/test_pdf_calibration.py
      provides: "ING-05 Wave 0 calibration tests"
    - path: tests/test_pdf_geometry.py
      provides: "ING-05 Wave 0 geometry/token tests"
    - path: tests/test_pdf_volume.py
      provides: "ING-05 Wave 0 area/AEA tests"
    - path: tests/test_kcs_mcp.py
      provides: "PDF MCP/parity Wave 0 names"
  key_links:
    - from: pyproject.toml
      to: tests/test_pdf_ingest.py
      via: "test_pymupdf_runtime_import imports pymupdf after the runtime pin"
      pattern: "test_pymupdf_runtime_import"
    - from: tests/test_pdf_volume.py
      to: src/kcs_core/calc.py
      via: "bridge test will call compute_aea (implemented 07-02)"
      pattern: "compute_aea"
    - from: tests/test_pdf_geometry.py
      to: src/kcs_core/profile.py
      via: "two-step tokens bind via summary_hash / token_valid (implemented 07-02)"
      pattern: "token_valid"
  prohibitions:
    - statement: "Do not send unconfirmed OCR or vision output into paid quantities"
      status: unresolved
    - statement: "Do not treat pixels, PDF points, page size, or DPI as engineering metres"
      status: unresolved
    - statement: "Do not auto-vectorize raster scans inside kcs_core"
      status: unresolved
    - statement: "Do not overwrite source DWG, PDF, or image bytes"
      status: unresolved
    - statement: "Do not nest AutoCAD or Excel MCP inside the KCS server"
      status: unresolved
    - statement: "Do not invent connecting geometry when joining path fragments"
      status: unresolved
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- Wave 0 tests named above
- `pymupdf>=1.28.2,<2` in `[project] dependencies` (this plan)
- Later plans: `PdfImgError`, `HOST_SEQUENCE`, `BEZIER_STEPS`, `list_pages`, `mark_region`, `propose_station`, `derive_calibration`, `propose_paths`, `register_raster_draft`, `normalize_to_engineering`, `render_overlay`, `require_run_artifact`, `pdf_areas_table`, `calibration_token`, `geometry_token`, `op_pdf_pages`, `op_pdf_regions`, `op_pdf_calibration_propose`, `op_pdf_calibration_approve`, `op_pdf_paths`, `op_pdf_raster_draft`, `op_pdf_geometry_propose`, `op_pdf_geometry_approve`, `op_pdf_volume`, CLI `kcs pdf`, matching FastMCP tools, audit projection keys for page/region/calibration/transform/raster-draft

<objective>
Seed Wave 0 tests for ING-05 and promote the already-pinned pymupdf 1.28.2 from the uv dev group to runtime dependencies after a blocking package-legitimacy check (D-01..D-16 names locked in tests; T-07-SC).

Purpose: Nyquist — named tests exist before pdfimg/ops implementation. Do not implement src/kcs_core/pdfimg.py or op_pdf_* in this plan.

Output: pymupdf importable from a runtime install; four new test modules plus three new names in tests/test_kcs_mcp.py.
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
@.planning/phases/07-confirmed-pdf-image-ingest/07-VALIDATION.md
@pyproject.toml
@tests/conftest.py
@tests/test_kcs_mcp.py
@tests/test_confirm.py
@tests/test_calc.py

<interfaces>
From pyproject.toml:
- [project] dependencies currently ezdxf, mcp[cli], openpyxl, pywin32, shapely (mcp listed twice; do not "fix" that in this plan)
- [dependency-groups] dev currently holds only pymupdf>=1.28.2,<2
- [project.optional-dependencies] dev holds pytest and ruff — leave it

From tests/conftest.py:
- write_json(path, obj)
- build_tracer_summary(model, section_id) — canonical confirmed-summary shape PDF summaries must extend

From tests/test_kcs_mcp.py:
- _fixture_run, _combined_table, TRANSPORT_KEYS
- imports of kcs_mcp.server live inside test functions
- existing test_typed_tools_not_dispatcher / test_proposal_approve_not_combined stay; add three new names, do not rename old ones

From tests/test_confirm.py:
- 20 m² existing-design tracer is the area target later plans reuse; this plan only names the tests

From 07-RESEARCH.md Package Legitimacy Audit:
- pymupdf [SUS] (too-new / unknown-downloads) — already in uv.lock at 1.28.2; Artifex github.com/pymupdf/pymupdf
</interfaces>
</context>

## Flagged assumptions (EDGE_ABSENT / PROHIB_ABSENT — not dropped)

- ING-05 probe row was unclassified: do not invent extra edge classes. Verifiable truths are D-01..D-16 plus the three ROADMAP success criteria.
- RESEARCH A3: two PDF gates are gate-tagged rows in approvals.json (not a new ledger file) so area._token last-wins plus token_valid keep working (ponytail: no pdf_approvals.json).
- RESEARCH A4: raster page.rect is px times 72/96 on pymupdf 1.28.2; record the factor in calibration evidence.
- RESEARCH open question 2: do not loosen verify_golden; PDF-only runs stay audit-DRAFT.json.
- D-16 paired DWG-derived PDF/raster is UAT in 07-04; Wave 0 tests synthesize PDFs in-process with PyMuPDF and must not invent sample-DWG measurements.
- Path traversal of run artifacts is canon security (cad.require_working_dxf precedent) — breadcrumb only, not a minted prohibition.

<tasks>

<task type="checkpoint:human-verify" gate="blocking-human">
  <name>Confirm pymupdf 1.28.x package legitimacy before moving it to runtime</name>
  <read_first>.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md, pyproject.toml</read_first>
  <action>
    RESEARCH Package Legitimacy Audit verdict for pymupdf is SUS (too-new / unknown-downloads). This phase does not add a new package; it promotes the already-pinned pymupdf greater than or equal to 1.28.2 and less than 2 from [dependency-groups] dev into [project] dependencies. Before any pyproject edit or uv lock, open https://pypi.org/project/pymupdf/ and confirm: the project is Artifex / github.com/pymupdf/pymupdf; 1.28.2 is a published 1.28.x release; uv.lock already records that version. Resume only when that pin is accepted. Do not uv add a different name or a 2.x line.
  </action>
  <what-built>No code yet. Package-legitimacy gate for promoting pymupdf 1.28.x to runtime (T-07-SC, ING-05).</what-built>
  <how-to-verify>
    1. Open https://pypi.org/project/pymupdf/
    2. Confirm the project links to github.com/pymupdf/pymupdf (Artifex)
    3. Confirm 1.28.2 exists on the 1.28 line (local ground truth: uv.lock)
    4. Confirm the plan pin is pymupdf greater than or equal to 1.28.2 and less than 2, not an unpinned install
  </how-to-verify>
  <resume-signal>Type approved if the 1.28.x runtime pin is accepted, or describe why it is not</resume-signal>
  <verify>
    <human-check>PyPI project pymupdf is the official Artifex distribution and the 1.28.x pin is accepted</human-check>
  </verify>
  <done>Human accepted pymupdf greater than or equal to 1.28.2 and less than 2 as a runtime dependency (T-07-SC).</done>
  <acceptance_criteria>
    - Resume signal is approved
    - No pyproject.toml dependency-group move and no uv lock has run before this checkpoint
  </acceptance_criteria>
</task>

<task type="auto">
  <name>Move pymupdf from the uv dev group to runtime dependencies</name>
  <files>pyproject.toml, uv.lock</files>
  <read_first>pyproject.toml, .planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md</read_first>
  <reversibility rating="costly">Runtime installs after this pin require pymupdf; rolling it back means a lockfile and wheel change for every environment that already synced.</reversibility>
  <action>
    After the legitimacy checkpoint, cut the pymupdf greater than or equal to 1.28.2 and less than 2 specifier out of [dependency-groups] dev and append the same specifier to [project] dependencies. If [dependency-groups] would then be empty, delete the whole [dependency-groups] table. Do not add Pillow, pytesseract, OpenCV, pypdf, or pymupdf 2.x. Do not edit the ezdxf, mcp, openpyxl, pywin32, or shapely pins and do not "clean up" the duplicate mcp line. Then run uv lock and uv sync so uv.lock still resolves pymupdf 1.28.2.
  </action>
  <verify>
    <automated>uv run python -c "from importlib.metadata import version; from pathlib import Path; v=version('pymupdf'); assert v.startswith('1.28'), v; t=Path('pyproject.toml').read_text(encoding='utf-8'); start=t.index('dependencies'); end=t.index('[project.scripts]'); block=t[start:end]; assert 'pymupdf>=1.28.2' in block, block; dg=t.split('[dependency-groups]')[1] if '[dependency-groups]' in t else ''; assert 'pymupdf' not in dg; import pymupdf"</automated>
    <fails_when>non-zero exit, pymupdf version does not start with 1.28, specifier missing from the [project] dependencies slice, or pymupdf still listed under [dependency-groups]</fails_when>
  </verify>
  <done>pymupdf 1.28.x is a runtime dependency and import pymupdf succeeds (ING-05, T-07-SC).</done>
  <acceptance_criteria>
    - importlib.metadata.version('pymupdf') starts with 1.28
    - pyproject.toml [project] dependencies slice contains pymupdf>=1.28.2,<2
    - [dependency-groups] no longer names pymupdf
    - import pymupdf succeeds under uv run
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Write ING-05 Wave 0 tests</name>
  <files>tests/test_pdf_ingest.py, tests/test_pdf_calibration.py, tests/test_pdf_geometry.py, tests/test_pdf_volume.py, tests/test_kcs_mcp.py</files>
  <read_first>tests/conftest.py, tests/test_kcs_mcp.py, tests/test_confirm.py, tests/test_calc.py, .planning/phases/07-confirmed-pdf-image-ingest/07-VALIDATION.md, .planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md, .planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md</read_first>
  <behavior>
    - test_png_source_registers_with_hash: start_run accepts a .png source; run.json sources[] has file_type PNG, size, sha256 matching kcs_core.run.sha256_file (D-16 inherited hash contract)
    - test_jpeg_source_registers / test_tiff_source_registers: same for .jpg/.jpeg and .tif/.tiff
    - test_unsupported_suffix_refused: a .exe (or other non-allowlisted) path still raises StartRunError mentioning unsupported file type
    - test_pdf_pages_list_and_thumbnails: list_pages writes one thumbnail PNG per page under the run dir and returns page index plus page.rect; user has not yet picked geometry (D-01)
    - test_pages_skips_path_extraction: the pages artifact has no candidate path list (D-01 — no full-document extraction)
    - test_region_preview_png_under_run: mark_region stores the user rectangle and a preview PNG resolved under the run directory (D-02)
    - test_station_proposal_from_words: get_text words near the region yield a proposed Station via parse_station; original display string preserved; proposal is not an approval (D-03)
    - test_scan_without_words_user_station: a PNG opened as a document with zero words does not invent a station; the user-supplied original is parsed (D-03)
    - test_source_bytes_unchanged_after_pages: source PDF/PNG sha256 after list_pages equals the run.json recorded hash
    - test_pymupdf_runtime_import: import pymupdf succeeds
    - test_hv_scales_independent_decimal: two H anchors plus real distance and two V anchors plus real delta yield s_h and s_v as Decimal strings, not equal when H and V page distances differ (D-05)
    - test_transform_y_flip: engineering elevation increases when page y decreases (D-05, D-06)
    - test_fail_closed_zero_distance / test_fail_closed_anchor_outside_region / test_fail_closed_coincident_anchors: PdfImgError.errors aggregates; no default scale (D-05)
    - test_section_local_calibration: two regions on one page keep distinct s_h/s_v/tim/datum (D-07)
    - test_pixels_not_metres: a raster page.rect matching px times 72/96 is recorded as evidence, never used as metres (D-05)
    - test_tim_mark_required: omitting the tim mark fails closed; crop midpoint is not substituted (D-06)
    - test_external_value_needs_image_anchor: a real distance taken from another source still requires identifiable page-space anchors plus document/page/cell locator (D-08)
    - test_vector_ids_no_stroke_role: candidate paths have stable ids; color/style fields are evidence only and do not set roles (D-09)
    - test_geometry_stale_after_line_edit: after a point edit, token_valid on the old geometry token is False while the calibration token still matches the calibration block (D-11, D-14)
    - test_calibration_change_invalidates_geometry: changing an anchor invalidates both tokens (D-14)
    - test_unconfirmed_section_uncomputed / test_low_confidence_uncomputed: compute_section_areas / compute_areas leave the section paused with no approved totals and no numeric zero (ING-05 criterion 2)
    - test_raster_draft_not_compute: register_raster_draft without geometry approval does not license compute (D-10)
    - test_fragments_one_line_no_bridge: multiple path ids concatenate in user order; vertex count equals the sum of fragment vertices (D-12)
    - test_competing_station_primary: two regions with the same canonical_id require an explicit primary; the other is excluded/reference and does not enter compute (D-04)
    - test_reviewer_required_non_generic: approve ops with missing reviewer or the confirm_section hardcoded identity return envelope status error (D-15)
    - test_overlay_keeps_original: overlay PNG is drawn on a copy; source hash unchanged (D-13)
    - test_kinds_via_compute_section_areas: confirmed PDF summary produces existing-design (and other available kinds) through unchanged area.compute_section_areas
    - test_bridge_compute_aea / test_two_station_aea_interval: pdf_areas_table plus calc.compute_aea owns interval math; formula remains V = L * (A1 + A2) / 2
    - test_unconfirmed_volume_refused: op_pdf_volume (or core bridge) errors/pauses when geometry tokens are missing
    - test_mcp_pdf_pages_envelope: in-process FastMCP tool pdf_pages returns JSON with keys status, data, artifacts, checkpoints, errors
    - test_parity_pdf_volume: ops vs CLI vs MCP match after dropping TRANSPORT_KEYS
    - test_pdf_proposal_approve_not_combined: pdf_calibration_propose and pdf_calibration_approve are distinct tools; same for geometry
  </behavior>
  <action>
    Create the four new test modules. Import kcs_core.pdfimg, new op_pdf_* names, and kcs_mcp.server only inside test functions so collection succeeds while 07-02..07-03 are still unwritten. Follow tests/test_kcs_mcp.py for lazy imports and in-process MCP. Follow tests/conftest.py write_json and tmp_path runs. Synthesize vector PDFs and PNG bytes with pymupdf in the test body (RESEARCH Code Examples: pymupdf.open, new_page, new_shape, insert_text, save). Do not commit binary fixtures. Do not implement src/kcs_core/pdfimg.py. Do not pytest.skip except the existing requires_excel pattern (not used here). Do not mark these tests requires_acad. Assertions must be real so the tests fail at runtime until later plans. Append the three new function names to tests/test_kcs_mcp.py without renaming existing tests.
  </action>
  <verify>
    <automated>uv run python -c "from pathlib import Path; d={'tests/test_pdf_ingest.py':'test_png_source_registers_with_hash test_jpeg_source_registers test_tiff_source_registers test_unsupported_suffix_refused test_pdf_pages_list_and_thumbnails test_pages_skips_path_extraction test_region_preview_png_under_run test_station_proposal_from_words test_scan_without_words_user_station test_source_bytes_unchanged_after_pages test_pymupdf_runtime_import','tests/test_pdf_calibration.py':'test_hv_scales_independent_decimal test_transform_y_flip test_fail_closed_zero_distance test_fail_closed_anchor_outside_region test_fail_closed_coincident_anchors test_section_local_calibration test_pixels_not_metres test_tim_mark_required test_external_value_needs_image_anchor','tests/test_pdf_geometry.py':'test_vector_ids_no_stroke_role test_geometry_stale_after_line_edit test_calibration_change_invalidates_geometry test_unconfirmed_section_uncomputed test_low_confidence_uncomputed test_raster_draft_not_compute test_fragments_one_line_no_bridge test_competing_station_primary test_reviewer_required_non_generic test_overlay_keeps_original','tests/test_pdf_volume.py':'test_kinds_via_compute_section_areas test_bridge_compute_aea test_unconfirmed_volume_refused test_two_station_aea_interval','tests/test_kcs_mcp.py':'test_mcp_pdf_pages_envelope test_parity_pdf_volume test_pdf_proposal_approve_not_combined'}; missing=[f+' '+n for f,s in d.items() for n in s.split() if n not in Path(f).read_text(encoding='utf-8')]; assert not missing, missing"</automated>
    <fails_when>non-zero exit or a listed test function name absent from its file</fails_when>
  </verify>
  <done>All Wave 0 function names exist on disk (ING-05, D-01..D-15). pytest green is not required except test_pymupdf_runtime_import may already pass.</done>
  <acceptance_criteria>
    - Each named test function string is present in its file
    - src/kcs_core/pdfimg.py does not exist yet
    - tests/test_golden.py is unmodified
    - No binary PDF/PNG fixture is added under tests/fixtures
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| PyPI → uv.lock | Untrusted package metadata; human legitimacy gate before the dependency-group move |
| executor → tests/ and pyproject.toml | New tracked files only |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-SC | Tampering | uv dependency-group move of pymupdf | high | mitigate | blocking-human legitimacy checkpoint; pin pymupdf greater than or equal to 1.28.2 and less than 2; assert installed version starts with 1.28 |
| T-07-01 | Tampering | untrusted raster drafts (Wave 0 names only) | high | mitigate | test_raster_draft_not_compute exists so 07-03 cannot skip the gate |
| T-07-02 | Tampering | guessed scale | high | mitigate | test_pixels_not_metres and fail-closed calibration names exist |
| T-07-03 | Tampering | source overwrite | high | mitigate | test_source_bytes_unchanged_after_pages names the hash-guard |
</threat_model>

<verification>
Wave 0 files named by 07-VALIDATION.md exist. pymupdf 1.28.x is a runtime dependency. Do not require the new pytest modules green — kcs_core.pdfimg and op_pdf_* are created in 07-02..07-03. uv run pytest tests/test_golden.py -x must still pass.
</verification>

<success_criteria>
- Human accepted the pymupdf 1.28.x runtime pin
- version('pymupdf') starts with 1.28
- All Wave 0 test function names exist
- tests/test_golden.py still passes
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-01-SUMMARY.md` when done
</output>
