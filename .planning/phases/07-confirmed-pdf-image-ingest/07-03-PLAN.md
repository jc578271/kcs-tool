---
phase: 07-confirmed-pdf-image-ingest
plan: 03
type: execute
wave: 3
depends_on:
  - "07-02"
files_modified:
  - src/kcs_core/pdfimg.py
  - src/kcs_core/ops.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
autonomous: true
requirements:
  - ING-05
estimate:
  tokens: 70000
  raw_tokens: 70000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - "User can register Antigravity-proposed raster point sequences as untrusted drafts; those drafts never authorize compute until geometry approval on the overlay (ING-05, D-10)"
    - "User can add, delete, or change points on one line, keep the other lines, regenerate the overlay, and must re-approve geometry while an unchanged calibration token stays valid (ING-05, D-11, D-14)"
    - "User can select several vector path ids as one logical line in explicit order; missing gaps still go through the existing repair propose/approve flow and are not filled with invented vertices (ING-05, D-12)"
    - "When two pages or images share a canonical station, the user picks one primary; the other remains an excluded reference and does not contribute area or volume (ING-05, D-04)"
    - "Two regions on the same page each carry their own anchors, s_h, s_v, tim, and datum (ING-05, D-07)"
    - "An unreadable dimension number may come from another hashed source with a page/cell locator, but the anchor still has to be marked on the image (ING-05, D-08)"
  artifacts:
    - path: src/kcs_core/pdfimg.py
      provides: "register_raster_draft (summary key raster_draft), edit_line_points, join_path_fragments, select_primary_station, attach_external_measure"
      exports: ["register_raster_draft", "edit_line_points", "join_path_fragments", "select_primary_station", "attach_external_measure"]
    - path: src/kcs_core/ops.py
      provides: "op_pdf_raster_draft plus flags on existing op_pdf_* for edits, fragments, primary, external measure"
    - path: src/kcs_cli/main.py
      provides: "kcs pdf --draft --edit --join --primary --external"
    - path: src/kcs_mcp/server.py
      provides: "pdf_raster_draft and matching typed tools/params"
  key_links:
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/ops.py
      via: "op_pdf_raster_draft calls register_raster_draft; compute still requires geometry_token"
      pattern: "op_pdf_raster_draft"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/result.py
      via: "register_raster_draft copies summary key raster_draft with proposer, trusted false, draft ids"
      pattern: "raster_draft"
    - from: src/kcs_cli/main.py
      to: src/kcs_core/ops.py
      via: "kcs pdf --edit forwards the edit payload to op_pdf_geometry_propose (D-11)"
      pattern: "--edit"
    - from: src/kcs_mcp/server.py
      to: src/kcs_core/ops.py
      via: "pdf_geometry_propose optional edit param calls op_pdf_geometry_propose (D-11)"
      pattern: "pdf_geometry_propose"
    - from: src/kcs_core/ops.py
      to: src/kcs_core/pdfimg.py
      via: "op_pdf_geometry_propose edit payload calls edit_line_points then render_overlay; no geometry_token append (D-11)"
      pattern: "edit_line_points"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/area.py
      via: "excluded flag on non-primary sections.json rows so _discovered_sections skips them (D-04)"
      pattern: "excluded"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/geometry.py
      via: "fragment gaps are not auto-bridged; existing propose_repairs remains the repair path (D-12)"
      pattern: "join_path_fragments"
  prohibitions:
    - statement: "Do not auto-vectorize raster scans inside kcs_core"
      status: resolved
      verification: test
    - statement: "Do not invent connecting geometry when joining path fragments"
      status: resolved
      verification: test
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
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- `register_raster_draft(run_dir, section_id, drafts, proposer)` — persists untrusted drafts with proposer provenance on `pdf/drafts/{section_id}.json` and on summary key `raster_draft`
- `edit_line_points` — per-line point add/delete/change; invalidates geometry hash only; reached from `kcs pdf --edit` and MCP `pdf_geometry_propose` edit payload via `op_pdf_geometry_propose`
- `join_path_fragments` — ordered concatenation, no inserted vertices
- `select_primary_station` — D-04 primary vs excluded reference
- `attach_external_measure` — D-08 number-from-document plus on-image anchors
- `op_pdf_raster_draft` and CLI/MCP `pdf_raster_draft`
- Extensions on geometry propose for --picks fragment lists and --edit payloads

<objective>
Expand the 07-02 tracer with raster drafts (D-10), line edits (D-11), fragment joins (D-12), competing-station primary (D-04), section-local calibration already enforced plus a two-region test (D-07), and external measure evidence (D-08).

Purpose: Cover the remaining ING-05 confirmation gates without a second kernel or an in-core vision engine.

Scope: estimate.tokens 70000 is uncalibrated (sample_count 0, ADR-2629). 3 tasks and 4 files stay inside plan limits; this plan stays unsplit.

Output: the remaining tests/test_pdf_geometry.py names plus D-07/D-08 calibration tests exit 0.
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-02-PLAN.md
@src/kcs_core/pdfimg.py
@src/kcs_core/ops.py
@src/kcs_core/area.py
@src/kcs_core/geometry.py
@src/kcs_core/run.py
@src/kcs_cli/main.py
@src/kcs_mcp/server.py
@tests/test_pdf_geometry.py
@tests/test_pdf_calibration.py

<interfaces>
From 07-02 pdfimg.py (read the file; names below are the tracer contract):
- PdfImgError, derive_calibration (already section-local), propose_paths, normalize_to_engineering, render_overlay, geometry_token, calibration_token
- Raster images open via pymupdf.open(stream=..., filetype="png") or filename; get_drawings and words are empty

From src/kcs_core/area.py:
- _discovered_sections filters sec.get("excluded")
- compute_section_areas duplicate-handle guard — PDF path ids must stay unique across summaries

From src/kcs_core/geometry.py:
- propose_repairs / apply_repair already exist; D-12 must call that flow rather than inserting bridge vertices

From src/kcs_core/ops.py:
- _proposal_triple, _official_reviewer_error, envelope
- Add op_pdf_raster_draft; extend op_pdf_geometry_propose to accept picks as a list of ids (fragments) and an optional edit payload
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Register raster drafts and line-point edits</name>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, tests/test_pdf_geometry.py, .planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md</read_first>
  <behavior>
    - test_raster_draft_not_compute: register_raster_draft writes a draft artifact with proposer provenance and copies raster_draft onto the section summary; compute_section_areas still raises or compute_areas stays paused until geometry_token matches the confirmed overlay coordinates (D-10)
    - test_geometry_stale_after_line_edit: edit_line_points changes one role's points, regenerates overlay, leaves calibration_hash unchanged, and token_valid(old_geometry_token, new_summary) is False (D-11, D-14)
    - test_low_confidence_uncomputed: a draft or pick marked confidence low / blocked True is not computed (ING-05 criterion 2)
  </behavior>
  <action>
    Add register_raster_draft(run_dir, section_id, drafts, proposer): persist pdf/drafts/{section_id}.json with the raw point sequences in declared page space, proposer string, and trusted False. Also copy that provenance onto the section summary under key raster_draft with fields proposer, trusted false, and draft ids — not only the sidecar JSON. Later summary rewrites in this plan (normalize_to_engineering, edit_line_points) copy raster_draft onto the written summary so 07-04 can project it. Do not call normalize_to_engineering until the user confirms those points through op_pdf_geometry_propose/approve. Do not run get_drawings on a raster and invent polylines. Do not import an OCR or vision library.

    Add edit_line_points(run_dir, section_id, role, points): replace that role's page-space points, keep other roles, rewrite the summary (new full hash), render_overlay again. Do not rewrite calibration. Do not append a geometry token. The previous geometry token remains in approvals.json but token_valid against the rewritten summary is False, so compute stays paused until a fresh geometry approval (D-11).

    Add op_pdf_raster_draft returning a proposal triple (not an approval). CLI kcs pdf --draft and MCP tool pdf_raster_draft wrap it. Geometry approve still uses _official_reviewer_error.

    Extend op_pdf_geometry_propose with an optional edit payload: named line/role plus points to add, delete, or change. When the payload is present, call edit_line_points, regenerate the overlay, and return _proposal_triple with checkpoint gate pdf_geometry so the user must re-approve geometry. This path must not call write_approvals or geometry_token (D-11). CLI: add kcs pdf --edit taking that JSON payload (role plus add/delete/change points) as a mutually exclusive pdf action next to --geometry/--draft; _cmd_pdf forwards the payload to op_pdf_geometry_propose then render_envelope. MCP: add the same optional edit parameter on the existing pdf_geometry_propose tool. Do not add a new MCP tool, a new op, or a generic dispatcher.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py::test_raster_draft_not_compute tests/test_pdf_geometry.py::test_geometry_stale_after_line_edit tests/test_pdf_geometry.py::test_low_confidence_uncomputed -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>Raster drafts are untrusted until geometry approval; line edits stale-date only the geometry token (D-10, D-11, D-14).</done>
  <acceptance_criteria>
    - pdfimg.py defines register_raster_draft and edit_line_points
    - ops.py defines op_pdf_raster_draft
    - register_raster_draft copies provenance onto the section summary under key raster_draft with fields proposer, trusted false, and draft ids
    - op_pdf_geometry_propose accepts an optional edit payload, calls edit_line_points, regenerates the overlay, and returns a proposal that requires fresh geometry approval (D-11)
    - kcs pdf --edit forwards that payload to op_pdf_geometry_propose (D-11)
    - kcs_mcp.server pdf_geometry_propose accepts the matching optional edit param (D-11)
    - the edit path does not append a geometry token; the old geometry token does not authorize the corrected coordinates (D-11)
    - The automated pytest command exits 0
    - No new third-party import appears in pdfimg.py besides pymupdf
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Join fragments, pick primary station, keep calibration section-local</name>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/geometry.py, src/kcs_core/area.py, tests/test_pdf_geometry.py, tests/test_pdf_calibration.py</read_first>
  <behavior>
    - test_fragments_one_line_no_bridge: join_path_fragments concatenates points in the user-specified id order; len(points) equals the sum of fragment vertex counts; no vertex is inserted between fragments (D-12)
    - test_competing_station_primary: two regions proposing the same canonical_id stay uncomputed until select_primary_station marks one primary and the other excluded True; only the primary appears in compute_areas (D-04)
    - test_section_local_calibration: two regions on one synthetic page with different anchors keep different s_h (D-07)
  </behavior>
  <action>
    Add join_path_fragments(path_dicts, ordered_ids): concatenate items in that order. If endpoints do not meet, leave them open and surface a checkpoint that the existing kcs repair propose/accept path must handle — do not insert a bridge vertex here (D-12).

    Add select_primary_station(run_dir, canonical_id, section_id): require an explicit choice when two non-excluded sections share canonical_id; set the others' sections.json excluded True so area._discovered_sections skips them; keep their JSON as traceable references (D-04). Never average coordinates.

    Confirm derive_calibration is called per region with no page-level cache (D-07). If 07-02 shared a calibration dict across regions, stop doing that.

    Wire --join / --primary on kcs pdf and MCP params on pdf_geometry_propose / a small pdf_select_primary tool if a separate op is cleaner. Prefer extending op_pdf_geometry_propose with a primary_section argument over adding a dispatcher.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py::test_fragments_one_line_no_bridge tests/test_pdf_geometry.py::test_competing_station_primary tests/test_pdf_calibration.py::test_section_local_calibration -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>Fragments join without invented vertices; competing stations need an explicit primary; calibrations stay section-local (D-04, D-07, D-12).</done>
  <acceptance_criteria>
    - join_path_fragments inserts no extra vertices
    - non-primary sections.json rows have excluded true
    - The automated pytest command exits 0
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Attach external measure evidence without guessing anchors</name>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/run.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_pdf_calibration.py</read_first>
  <behavior>
    - test_external_value_needs_image_anchor: attach_external_measure stores document path, recorded sha256 via sha256_file, and page/cell locator next to the real_distance or real_delta; omitting page-space anchors still raises PdfImgError (D-08)
  </behavior>
  <action>
    Add attach_external_measure(run_dir, calibration, source_path, locator, kind): kind is horizontal_distance or vertical_delta. Copy the numeric value into the calibration block and set evidence.external = {path, sha256, locator, kind}. The source_path must already be a recorded run.json source (hash-guarded, read-only). Anchors in page space remain mandatory; do not infer a blurred point from the external number (D-08). Call verify_sources before hashing. Wire locator fields through op_pdf_calibration_propose optional extra fields. CLI kcs pdf --calibrate accepts --external (source path), --locator (page or cell string), and --kind (horizontal_distance or vertical_delta) and forwards them to that op. MCP tool pdf_calibration_propose takes the same optional parameters. Keep a single pdf_calibration_propose tool.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_calibration.py::test_external_value_needs_image_anchor tests/test_pdf_geometry.py tests/test_pdf_ingest.py tests/test_pdf_volume.py tests/test_golden.py -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>External numbers are evidence beside marked anchors; they never replace the image mark (D-08).</done>
  <acceptance_criteria>
    - attach_external_measure is defined
    - PdfImgError still fires when anchors are missing even if locator and number are present
    - kcs_cli.main pdf --calibrate exposes --external, --locator, and --kind and forwards them to op_pdf_calibration_propose (D-08)
    - kcs_mcp.server pdf_calibration_propose accepts those locator params (D-08)
    - The automated pytest command exits 0
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Antigravity raster drafts → register_raster_draft | Host-proposed points are untrusted input |
| user fragment order → join_path_fragments | Ordering is user intent; connecting is not |
| external document → calibration number | Identity/hash must match run.json sources |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-01 | Tampering | register_raster_draft | high | mitigate | trusted False until geometry token; D-10 tests |
| T-07-06 | Repudiation | join_path_fragments | high | mitigate | no inserted vertices; repair stays MAP-03 |
| T-07-02 | Tampering | attach_external_measure | high | mitigate | number without image anchors fails closed (D-08) |
| T-07-03 | Tampering | select_primary_station | high | mitigate | no silent merge/average of competing geometry (D-04) |
</threat_model>

<verification>
All tests/test_pdf_geometry.py tests plus tests/test_pdf_calibration.py::test_section_local_calibration and test_external_value_needs_image_anchor pass. tests/test_golden.py still passes.
</verification>

<success_criteria>
- Raster drafts cannot compute without geometry approval
- Line edits stale-date geometry only
- Fragments do not grow vertex counts beyond the parts
- Competing canonical stations require a primary
- External measure evidence cannot skip anchors
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-03-SUMMARY.md` when done
</output>
