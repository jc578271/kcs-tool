---
phase: quick-261115-mcb
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified:
  - src/kcs_core/pipe_pdf.py
  - tests/test_pipe_pdf.py
  - docs/cong-tron.md
autonomous: true
requirements: [QUICK-261115-mcb]
estimate:
  tokens: 32000
  raw_tokens: 32000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - An explicit local command extracts useful culvert fields from selected PDF pages through installed local OCR and creates a new audited DRAFT XLSX without reading a reference workbook.
    - The actual pilot covers one culvert using PDF pages 4 and 5; station, explicit metre diameter, opening count, type and material are populated only from matching OCR evidence.
    - Every populated field links to source SHA256, one-based page, raw tokens, bbox, coordinate transform, runtime/configuration and pending engineering approval.
    - Ambiguous or absent fields remain blank/pending; wall, length, design segments, K1/K2, quantities and approved totals are not invented.
    - Inputs and earlier drafts/evidence remain unchanged; all real-job outputs stay inside the exact selected nested workspace and cannot overwrite an existing path.
    - Actual pilot output is independently checked against the PDF renders, in addition to offline regression tests; neither check constitutes engineering approval.
  artifacts:
    - path: src/kcs_core/pipe_pdf.py
      provides: Bounded local PDF-to-field-to-XLSX command, parser and evidence publication
    - path: tests/test_pipe_pdf.py
      provides: Offline end-to-end, parsing, ambiguity, locality and immutability regressions
    - path: docs/cong-tron.md
      provides: Repeatable direct-PDF command and honest bounded extraction/approval contract
    - path: workspaces/4. tra_linh/cong_tron/out/cong_tron_pdf.draft-261115-mcb.xlsx
      provides: Actual PDF-derived one-culvert pilot workbook
    - path: workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-run/report.json
      provides: Raw evidence, normalized fields, pending reasons, source/runtime hashes and publication record
    - path: workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-independent-acceptance.json
      provides: Independent PDF-to-output comparison, provenance and source immutability checks
  key_links:
    - from: src/kcs_core/pipe_pdf.py
      to: src/kcs_core/workspace.py
      via: Explicit resolve_workspace plus workspace_target containment for all inputs and outputs
    - from: src/kcs_core/pipe_pdf.py
      to: src/kcs_core/ocrimg.py
      via: ocr_status and unchanged ocr_region_words on an upright in-memory page copy
    - from: src/kcs_core/pipe_pdf.py
      to: src/kcs_core/pipe_ordering.py
      via: Reuse literal-safe _write_cell and _format_sheet without invoking reference import or copying quantity formulas
    - from: tests/test_pipe_pdf.py
      to: src/kcs_core/pipe_pdf.py
      via: Public main/build_pdf_draft end-to-end checks with synthetic PDF and OCR tokens
---

<objective>
Deliver the user's direct-PDF extraction request, not the previous reference-XLSX import: a reusable Python entry point under src, selected-page local OCR, useful culvert field association, and a NEW audited DRAFT Excel file. Prove the complete pipeline on ONE actual culvert before any expansion to the drawing set.

The selected schedule/title regions support identity, diameter and openings, not complete quantities. Missing dimensions/counts stay pending as explicitly allowed by current CONTEXT. This is a complete extraction-to-workbook pilot, not an approved quantity takeoff or full-document extraction.

Execution is sequential in the existing checkout. Planner override sonnet; executor override haiku. Do not change model configuration. Preserve all existing dirty/untracked work. No staging, commit, push, worktree, clone, dependency/model download, runtime-group change, network OCR, or CAD/Office/AGY startup. Commit-related workflow steps are skipped under the user's existing boundary.
</objective>

<execution_context>
Use the already-active GSD quick execution workflow. Do not start another quick task or phase, mutate ROADMAP, or automatically run any task-commit instruction.
</execution_context>

<context>
@.planning/quick/261115-mcb-extract-round-culvert-pdf-directly-to-au/261115-mcb-CONTEXT.md
@CLAUDE.md
@.claude/CLAUDE.md
@docs/cong-tron.md
@src/kcs_core/ocrimg.py
@src/kcs_core/workspace.py
@src/kcs_core/pipe_ordering.py
@tests/test_pipe_ordering.py
@tests/test_ocr_runtime.py
@workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-evidence.json
@workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-layout.json

Current CONTEXT supersedes the old no-OCR scope in quick 261115-gik. STATE describes project history, not scope authority. Do not reopen the reference XLSX to obtain extraction inputs.

Live discovery is complete: 47,602,773-byte primary PDF, 233 pages, zero pages with embedded text, unchanged SHA256 recorded in workspace evidence. Windows .venv Python 3.12.10; PyMuPDF 1.28.2 bundled Tesseract; installed vie+eng files; smoke and actual crop OCR succeeded with no downloads. See pilot-evidence.json for exact results and failure boundaries. Do not OCR the whole document or repeat navigation discovery.

Page 4 is a multirow schedule; page 5 is the first clean culvert title. Only the configured first schedule row and matching title constitute this pilot. Page 6 was inspected but its dense pipe annotation did not yield trustworthy OCR; its thickness/length/count must not be populated from a visual transcription, historical note or reference workbook.

Graph identity: kcs-tool, existing checkout, HEAD bf93d40; index 2026-11-15T07:43:01.313Z. IMPORTANT HIGH impact: ocr_region_words has direct callers propose_fields_ocr/propose_grid_ocr and upstream CLI/MCP culvert processes. Reuse it unchanged. Documentation impact LOW, incoming README.md/GEMINI.md. _write_cell and _calculate impact LOW through _export/build_ordering_draft/op_pipe_ordering. New pipe_pdf.py impact attempt returned UNKNOWN/absent; literal Python search confirmed no pipe_pdf, parse_schedule or build_pdf_draft. Live pipe_ordering has changed since some indexed line ranges: trust its live body, not stale graph line numbers.

Known interfaces: ocr_region_words(page, clip_unrot, dpi=300, language='vie+eng', tessdata_dir=None, light=False) returns (words, chain), each word containing text and Decimal-string bbox. _write_cell(cell, value) safely writes literal strings and Decimal displays; _format_sheet(ws, widths=None) styles an ordinary fresh XLSX. Neither requires reading XLSX input. workspace_target(root, value) enforces containment for absolute as well as relative paths; workspace_input alone permits absolute external inputs and is insufficient for this task.
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Extract the selected actual culvert through local OCR into an audited DRAFT workbook</name>
  <files>src/kcs_core/pipe_pdf.py, tests/test_pipe_pdf.py, workspaces/4. tra_linh/cong_tron/out/cong_tron_pdf.draft-261115-mcb.xlsx, workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-run/report.json</files>
  <precondition>The selected PDF and pilot-layout.json exist and match the layout's recorded source SHA256; installed ocrimg.ocr_status reports vie+eng present and smoke.ok true without setup/download.</precondition>
  <behavior>
    - An end-to-end synthetic PDF plus deterministic OCR words reaches the public command and produces a readable NEW XLSX and evidence JSON with status paused, no XLSX input and no approvals.
    - A title containing an explicit D-number-M and chainage yields station/diameter/material; spaced schedule chainage and explicit openings x diameter corroborate only the same configured record.
    - A bare title diameter does not imply one opening, and schedule dimensions with no unit obtain metre basis only from the matching title's explicit M token.
    - A 270-degree source page is normalized on an in-memory copy; original PDF bytes stay unchanged and both source/view coordinate spaces are retained.
  </behavior>
  <action>
Create the new module and its end-to-end test first. Before writing, follow the repo graph skill: repeat the file-level upstream impact attempt for the new module and confirm UNKNOWN with literal references; inspect existing-file impact if scope changes. Do not modify shared OCR, quantities, workspace helpers or dirty adapters.

Expose build_pdf_draft(*, workspace, pdf, pages, layout, xlsx, evidence) returning a JSON-serializable result, and argparse main(argv=None) with required --workspace, --pdf, --pages, --layout, --xlsx and --evidence. CLI file arguments are checkout-root-relative, resolved explicitly before shared workspace containment; pages are an explicit comma-separated list of one-based integers. Return JSON status paused and exit 2 on successful DRAFT publication; return a named error and exit 1 for operational failure. Emit console JSON safely on Windows using ASCII escaping. No reference-workbook option or hidden lookup is permitted.

Read the external layout JSON as data. Its regions supply record_id/page/kind/view bbox, never extracted values. Support the four observed kinds title, station, openings_diameter and culvert_type. Bind evidence using explicit record_id; require matching station/title identities, not arbitrary token order or nearest numbers. Preserve the original OCR tokens; normalize whitespace, case and safe boundary punctuation only for parsing. Parse finite positive Decimal text for dimensions, integer explicit openings and a strict chainage; accept decimal comma when unambiguous. A title can supply BTCT and Tròn. Do not derive route from a filename or turn a diameter token into an opening count.

Use ocrimg.ocr_status and ocr_region_words unchanged. This PDF's view is upright but its unrotated image is sideways: insert ONLY a selected source page into an in-memory document and call remove_rotation() on that COPY before OCR. Its rotation-zero page uses the original view-point coordinates, so configured bboxes can pass directly to the existing helper. Preserve original rotation, mediabox, view rect, rotation/derotation matrices, normalized-page transform and OCR chain. Map all four returned bbox corners through the ORIGINAL page.derotation_matrix, taking their min/max, for source unrotated_mediabox locators. Never call set_rotation or remove_rotation on the original document or save it. Use the already-proven 600-DPI small crops, language vie+eng and light=false from pilot-layout.json; do not switch engines or tune across the whole PDF.

Write a fresh ordinary XLSX with sheets Chi_Tiet_Cong, Bang_Chung and Chua_Xac_Nhan, each visibly marked DRAFT / CHƯA XÁC NHẬN in banner and print header. Detail fields include station, culvert type, material, openings, inner diameter m, wall m, length m, design segments, K1/K2, quantity status and engineering approval. Link each populated cell to evidence IDs; evidence rows preserve source/hash/page/space/bbox/raw tokens/runtime/config/normalization/uncertainty. Preserve exact Decimal strings in JSON; use existing pipe_ordering._write_cell and _format_sheet for workbook output and safe string handling. Do not call build_ordering_draft, _read_reference or _export: their reference-XLSX semantics are wrong for this entry point.

All values remain pending engineering approval, including clearly readable ones. Missing wall, length, design counts, K1/K2 and material quantities are blank with named reasons. Set included empty, approved_totals null, confirmed false and quantity_status pending_missing_operands; do not send unapproved rows through pipe_scan.volume or call approval APIs. This pilot adds no quantity arithmetic. Existing Decimal quantity/profile code remains the only engine and the existing conditional material profile remains explicitly opt-in, never selected by this extractor. For populated normalized fields record the parsing/unit-conversion rule, source operands and rounding none. There is no basis for profile/material/procurement calculations from these selected regions.

From the first working slice, validate explicit nested workspace/source/layout/output containment through existing helpers, check PDF hash before/after, refuse existing output/evidence paths and create new files exclusively. Publish raw tokens, regions, fields, runtime/configuration and blockers under the requested evidence directory with report.json. Produce the actual pilot once through the command in verification below after the synthetic end-to-end test passes; never use the planning probe's observed/expected fields as extraction inputs.
  </action>
  <verify>
    <automated>.venv/Scripts/python.exe -I -m pytest tests/test_pipe_pdf.py -k end_to_end -q --tb=short -p no:cacheprovider</automated>
    <automated>.venv/Scripts/python.exe -I -c "import runpy,sys; from pathlib import Path; sys.path.insert(0,str(Path('src').resolve())); runpy.run_module('kcs_core.pipe_pdf',run_name='__main__')" --workspace "workspaces/4. tra_linh/cong_tron" --pdf "workspaces/4. tra_linh/cong_tron/II.5 Cống thoát nước khẩu độ nhỏ và công trình trên tuyến (thẩm định).pdf" --pages 4,5 --layout "workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-layout.json" --xlsx "workspaces/4. tra_linh/cong_tron/out/cong_tron_pdf.draft-261115-mcb.xlsx" --evidence "workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-run"; rc=$?; test "$rc" -eq 2 && test -f "workspaces/4. tra_linh/cong_tron/out/cong_tron_pdf.draft-261115-mcb.xlsx" && test -f "workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-run/report.json"</automated>
  </verify>
  <done>The real selected PDF has yielded one workbook row with station/diameter/openings/type/material and linked actual OCR evidence; missing dimensions/counts are pending, source hash is unchanged, and DRAFT publication returns paused/2. If runtime has become unavailable, stop with the named component blocker rather than creating a purported extracted pilot.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Close ambiguity, evidence and publication safety regressions and document the public command</name>
  <files>src/kcs_core/pipe_pdf.py, tests/test_pipe_pdf.py, docs/cong-tron.md</files>
  <behavior>
    - Conflicting stations or diameters within one record preserve alternatives and leave the conflicting normalized field blank; no selection by first/last/highest score.
    - Missing OCR, missing unit, missing opening count, ambiguous decimal text and empty regions never become zero or successful authoritative values.
    - A second schedule row cannot leak dimensions into the first; missing raw text remains pending even if a probe/reference file contains a known answer.
    - Extraction succeeds with openpyxl.load_workbook patched to raise and reference-import functions patched to raise: input XLSX has no role.
    - Existing target, evidence collision, traversal, sibling/parent workspace access, linked escape, invalid pages/layout/hash and source mutation are refused without touching pre-existing artifacts.
    - Formula-like OCR strings remain literal strings, not spreadsheet formulas; each populated field has valid source-space bbox and runtime evidence.
  </behavior>
  <action>
Expand tests before production changes. Keep tests synthetic and deterministic: create small in-memory PDF inputs and OCR word lists, including rotated pages; do not commit actual job text, images, bboxes or expected quantities as reusable fixtures. Patch the OCR boundary for offline tests and prove unsupported runtime fails closed without invoking setup/network/host tools. Test both the callable and main argument contract.

Validate layout schema and allowed keys/kinds, unique region IDs, explicit record binding, integer page membership, finite ordered bboxes inside the current view rect, matching source hash and matching page size. Reject supplied field-value/expected-value keys rather than allowing a manifest to supply extraction answers. Limit processing to at most four selected pages, two record groups, 32 regions and 600 DPI; enforce a bounded raster pixel count before rendering. This bounds the intentionally selected pilot, not an all-page loop. Regions with no parseable words produce explicit missing/ambiguous issues, not a clean empty result.

Strengthen publication: source and layout must both be contained in the exact explicit workspace; xlsx must be a .xlsx under that workspace's out directory and evidence a NEW child under scratch. Reject source-root/sibling/parent destinations, existing or dangling target links and unsafe ancestors using shared path checks. Preflight every artifact path before writes. Use exclusive creation for the workbook and a newly reserved evidence directory, not exists-then-save-to-target alone. Construct workbook bytes in memory so openpyxl cannot replace a target. Track which artifacts this invocation created; on a publication/source-hash failure, clean up only its own newly created output, leaving earlier sources/drafts/evidence untouched. Hash the layout and relevant installed language data and record versions/config; never copy models. Preserve PDF hash checks before extraction and immediately before/after publication. Add failure-injection tests for post-read source mutation and output collisions.

On disagreements, retain all candidate evidence/values and clear only affected normalized fields; do not silently reconcile reference claims. Quantity fields remain pending and approvals stay false. Reuse existing literal-safe writer so text starting with formula-control characters is not executed. Keep JSON evidence exact and distinguish OCR extraction correctness from engineering confirmation.

Before editing the already-dirty guide, run its upstream file impact (LOW: README/GEMINI) and preserve all existing sections/profile rules. Amend the absolute statement that KCS cannot extract PDF fields to distinguish the existing manually confirmed quantity path from this selected-region DRAFT extractor. Add a concise direct-PDF section using the public command with generic workspace/layout/output names, supported layout kinds, evidence/rotation convention, expected paused/2, pending-field semantics and prohibition on whole-file/approved-quantity claims. Keep this job's numbers and page layout in its workspace, not shared docs. No CLI/MCP adapter, shared helper, quantity-engine or dependency edits are necessary.

If Task 2 requires a correctness change affecting the live workbook, preserve the Task 1 artifacts and generate a NEW suffixed output/evidence pair. Record the new pair for Task 3 instead of overwriting. Security hardening and offline checks must not cause an unnecessary second OCR run.
  </action>
  <verify>
    <automated>.venv/Scripts/python.exe -I -m pytest tests/test_pipe_pdf.py tests/test_pipe_ordering.py tests/test_workspaces.py tests/test_ocr_runtime.py -m 'not requires_tessdata and not requires_excel' -q --tb=short -p no:cacheprovider</automated>
    <automated>.venv/Scripts/python.exe -I -m ruff check src/kcs_core/pipe_pdf.py tests/test_pipe_pdf.py && git diff --check</automated>
  </verify>
  <done>Offline parser/ambiguity/no-reference/locality/exclusive-publication/immutability regressions pass; no shared OCR or numeric behavior changes; guide documents a repeatable direct-PDF path without weakening approval gates or replacing prior work.</done>
</task>

<task type="auto">
  <name>Task 3: Independently accept the actual PDF-derived pilot and record remaining engineering gates</name>
  <files>workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/verify_pilot.py, workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/pilot-independent-acceptance.json</files>
  <action>
Create a small independent workspace-local verification script, run with Python -I from checkout root. It must not import pipe_pdf or call its parser/normalizers. Read the delivered XLSX read-only, the pilot report, immutable planning evidence and the selected-page renders; compare the populated fields against the independently recorded visual PDF expectations in pilot-evidence.json. Those expectations are verification input only, never extraction input. Bind this comparison to the source hash and pages. The reference XLSX is unnecessary; if later compared, only do so after this acceptance and label it a separate read-only comparison, never PDF extraction authority.

Check exactly one logical culvert, matching PDF-derived station, diameter, explicit opening count, Tròn and BTCT; no extra culverts or unselected-page data. Assert every populated detail field has raw-token evidence IDs present in report, source hash, one-based page 4 or 5, finite bbox contained in that page's source mediabox, explicit coordinate spaces/transforms, runtime/language/DPI/config and pending engineering approval. Check that diameter's metre basis comes from the title and openings from the explicit schedule cell, not implicit D syntax. Independently inspect the rendered first row/title, including the possibility of OCR row mixing.

Verify missing wall/length/design segment/K1/K2 fields are blank/pending, no material/gasket/procurement numbers were inferred, every workbook sheet carries DRAFT, included is empty, approved_totals is null and the workbook contains no active formula or external link. Rehash the source PDF against the probe and record delivered workbook/report hashes. Record engineering decisions still required: geometry/units/scope, missing dimensions/counts, profile applicability and quantities. Passing here validates only the selected extraction fields, not the drawing or engineering use.

Re-invoke the public command against its EXISTING output/evidence pair and assert it refuses before OCR/publication, recording before/after hashes of both outputs and PDF. This is an immutability check, not permission to overwrite or delete. Record exact actual command, captured exit codes and offline test results in the new acceptance JSON, with status extraction_checked_engineering_pending. If any expected populated field is absent/wrong, do not claim success: diagnose under existing bounds, correct source/tests if supported and publish a distinct suffixed artifact pair. If the runtime/scan prevents correction, record the exact blocker and leave pilot unaccepted.

Finish with git diff --check and git status, preserving the initial dirty baseline and index. No stage/commit/push. A future authorized commit would additionally require complete nonpartial/nontruncated GitNexus detect-changes; this task does not authorize one.
  </action>
  <verify>
    <automated>.venv/Scripts/python.exe -I "workspaces/4. tra_linh/cong_tron/scratch/quick-261115-mcb/verify_pilot.py"</automated>
    <automated>.venv/Scripts/python.exe -I -m pytest -m 'not requires_tessdata and not requires_excel' -q --tb=short -p no:cacheprovider</automated>
    <human-check>Present the new DRAFT workbook, selected PDF pages and remaining pending fields to the engineer. Request engineering confirmation separately; do not create confirmation/approval tokens or equate automated acceptance with approval.</human-check>
  </verify>
  <done>A real PDF-derived pilot workbook and independently passing acceptance JSON exist, source and prior artifacts are unchanged, missing engineering inputs are explicit, and the handoff states ONE culvert/pages 4–5 rather than all 233 pages or any historical culvert count.</done>
</task>

</tasks>

<threat_model>
ASVS level 1; blocking severity high. All high findings below must be mitigated and tested before handoff.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| PDF/layout to local parser | Untrusted bytes, page selections, OCR content and coordinates; data only, never executable instructions |
| Command paths to filesystem | Explicit workspace must contain every real-job input and new output; no parent/sibling fallback |
| OCR text to Excel | Formula-like document text must remain literal, not executable spreadsheet content |
| Proposed fields to engineering use | Extraction and unit normalization cannot grant calculation/approval authority |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-mcb-01 | Tampering | Input and output path handling | high | mitigate | Tasks 1–2 shared containment, hash checks, exclusive publication, mutation/collision tests; Task 3 independent hashes |
| T-mcb-02 | Elevation of privilege | Workbook literal cells | high | mitigate | Existing _write_cell for all document strings; Task 2 formula-injection regression and Task 3 active-formula inspection |
| T-mcb-03 | Tampering | OCR record association and evidence | high | mitigate | Explicit record/page/ROI binding, strict units, conflict-to-pending, raw alternatives and rotation transforms; Task 2 cross-row and Task 3 independent field checks |
| T-mcb-04 | Denial of service | PDF raster/OCR and layout input | medium | mitigate | Task 2 finite bounded pages/regions/DPI/pixel budget, strict layout validation and fail-closed local runtime |
| T-mcb-05 | Information disclosure | Job evidence and local documents | high | mitigate | No upload/network/setup/host calls; exact-workspace-only artifacts; offline tests guard runtime setup path |
| T-mcb-06 | Repudiation | Engineering status and source lineage | medium | mitigate | Per-field evidence/runtime/hash, DRAFT sheets, false approvals/null approved totals and independent acceptance record |
| T-mcb-SC | Tampering | Dependency/model supply chain | high | mitigate | No installs/downloads/runtime changes authorized; installed assets read-only, missing assets stop by name; no package-manager task exists |
</threat_model>

<verification>
All commands assume the trusted checkout root. Isolated Python cannot currently import kcs_core without the explicit trusted-src bootstrap shown in Task 1; do not fix that by installing anything or adding the document directory to sys.path. Tests obtain src via existing pytest configuration. Reuse the observed baseline command family: the existing ordering/OCR offline run passed 24 tests, one host test deselected, in 3.95 seconds.

Task 1 is the single real OCR pilot run; Task 3 independently checks its artifact, not merely a unit-test substitute. Repeated invocations must choose new names except the deliberate no-overwrite refusal check. Hashes and actual OCR tokens, not the planning fixture's answers, ground extraction.

Capability gates: assumption-delta scan for this quick ID returned skipped/phase_unresolved; do not invent a phase decision. No ORM/schema paths or database work occur. No external service integration or dependency installation is requested. The API coverage detector ran against the saved plan and returned detected:false with no signals, so its checkpoint does not fire. Security contribution requires the threat model above. The git diff --check commands deliberately inspect the uncommitted working tree because staging/committing is forbidden for this continuation.
</verification>

<success_criteria>
- Three focused tasks complete the actual extraction path, safety regressions and independent acceptance.
- Only new pipe_pdf source/test and a scoped guide edit are required; prior untracked pipe_ordering and all adapters remain intact and unstaged.
- Useful fields are extracted from the actual PDF/OCR, not imported from XLSX or transcribed into extractor configuration.
- All populated and blank/pending fields are auditable; no unsupported quantity, engineering approval or whole-document claim is emitted.
- No source overwrite, cloud/host activity, installation, model/runtime change, worktree, staging, commit or push occurs.
</success_criteria>

## Multi-Source Coverage Audit

| Source | ID / scope | Coverage | Tasks |
|--------|------------|----------|-------|
| GOAL | Current quick request: Python direct PDF to Excel, complete 1–2 culvert pipeline pilot | COVERED: one actual culvert through OCR, fields, Excel and independent check | 1–3 |
| REQ | QUICK-261115-mcb, current quick scope; no ROADMAP phase requirement assigned | COVERED: repeatable command and actual audited output | 1–3 |
| RESEARCH | No RESEARCH.md commissioned; live PDF/runtime/layout probe evidence is the discovery source | COVERED: selected pages/cells, local installed engine, rotated-copy transform, noisy fields pending | 1–3 |
| CONTEXT | Scope bullets 1–4: actual PDF, exact nested workspace, pilot and no reference numeric inputs | COVERED | 1–3 |
| CONTEXT | Scope bullets 5–6: provenance, uncertainty, reuse, one numeric engine, real public command | COVERED: existing OCR/writer/path helpers; no numeric engine added and unsupported quantities pending | 1–2 |
| CONTEXT | Scope bullets 7–8: no installs/download/cloud/host changes; immutable sources/old drafts; pending approval | COVERED | 1–3 |
| CONTEXT | Workflow: existing checkout, overrides, dirty baseline, no staging/commit/push, graph-first | COVERED | Objective, 1–3 |
| CONTEXT | Active contributions: conditional API/assumption/schema gates and ASVS-1 security | COVERED | Verification and threat model |

No current D-NN decisions are defined in this quick CONTEXT; historical STATE D-NN identifiers do not create new quick scope. No deferred idea is included. Full-document extraction and unestablished dimensions are explicitly outside this selected pilot, not silently omitted promises.

<output>
Return changed source/test/doc paths, actual command and exit code, new workbook/evidence/independent-acceptance paths, offline results and remaining engineering gates to the quick orchestrator. Report any blocked/mismatching pilot honestly. The orchestrator owns existing quick/state bookkeeping. Do not stage, commit or push.
</output>
