---
phase: 07-confirmed-pdf-image-ingest
plan: 04
type: execute
wave: 4
depends_on:
  - "07-03"
files_modified:
  - src/kcs_core/audit.py
  - tests/test_audit.py
autonomous: true
requirements:
  - ING-05
user_setup:
  - service: AutoCAD
    why: "D-16 work-copy plot of BVHC dao dap dot 13.dwg; unit tests do not need it"
estimate:
  tokens: 45000
  raw_tokens: 45000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "User can inspect audit-DRAFT.json (and audit.json when other gates pass) that includes PDF page, region, calibration anchors, H/V scales, tim/datum, effective transform, path/point ids, and raster-draft provenance instead of dropping those fields at projection time (ING-05, D-05, D-06, D-10, D-13, AUD-01)"
    - "PDF calibration and geometry ledger rows classify as effective, superseded, rejected, or stale using gate-specific current hashes (ING-05, D-14, D-15)"
    - "A PDF/image-only run does not become accepted audit.json just because PDF sections computed; verify_golden still requires tabular.json and both K95/K98 fixtures (ING-05, RESEARCH open question 2)"
    - "HOST_SEQUENCE documents AutoCAD plot_pdf of a work copy and forbids in-place save of the sample DWG; the D-16 paired exercise is a human UAT item that does not invent fixture measurements (ING-05, D-16)"
  artifacts:
    - path: src/kcs_core/audit.py
      provides: "_geometry PDF keys, _decision_key pdf_calibration/pdf_geometry, _current_hashes for those keys"
    - path: tests/test_audit.py
      provides: "test_pdf_calibration_in_geometry_chain, test_pdf_decision_keys, test_pdf_only_run_stays_draft, test_pdf_host_sequence_documents_work_copy"
  key_links:
    - from: src/kcs_core/audit.py
      to: src/kcs_core/pdfimg.py
      via: "_geometry reads summary keys source, page, region, calibration, calibration_hash, transform, raster_draft"
      pattern: "calibration_hash"
    - from: src/kcs_core/audit.py
      to: src/kcs_core/profile.py
      via: "_current_hashes uses summary_hash on the calibration block and on the full summary"
      pattern: "pdf:calibration"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/cad.py
      via: "HOST_SEQUENCE is a documented tuple like cad.HOST_SEQUENCE, not a live client"
      pattern: "HOST_SEQUENCE"
  prohibitions:
    - statement: "Do not nest AutoCAD or Excel MCP inside the KCS server"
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
    - statement: "Do not auto-vectorize raster scans inside kcs_core"
      status: resolved
      verification: test
    - statement: "Do not invent connecting geometry when joining path fragments"
      status: resolved
      verification: test
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- audit._geometry keys: source, page, region, calibration (anchors, s_h, s_v, tim, datum), calibration_hash, transform, raster_draft
- audit._decision_key values pdf:calibration:{sid} and pdf:geometry:{sid}
- audit._current_hashes entries for those keys
- tests/test_audit.py::test_pdf_calibration_in_geometry_chain, test_pdf_decision_keys, test_pdf_only_run_stays_draft, test_pdf_host_sequence_documents_work_copy
- Assertions that HOST_SEQUENCE names plot/PDF into run/work and does not instruct a save of the recorded source (D-16; constant authored in 07-02)

<objective>
Project PDF/image calibration and draft evidence into the existing audit pack, classify the two new gates, keep the golden gate untouched, and record the D-16 work-copy host sequence for UAT (ING-05, D-13, D-14, D-16, AUD-01).

Purpose: New summary fields do not flow automatically (Pitfall 8). Without this plan they vanish from audit.json.

Output: the new test_audit.py names plus existing tests/test_audit.py exit 0; D-16 listed as human-check.
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md
@.planning/phases/06-audit-pack-and-one-core/06-CONTEXT.md
@src/kcs_core/audit.py
@src/kcs_core/pdfimg.py
@src/kcs_core/cad.py
@src/kcs_core/golden_gate.py
@tests/test_audit.py
@tests/test_golden.py

<interfaces>
From src/kcs_core/audit.py:
- LEDGERS = ("approvals", "remaining_approvals", "lift_approvals", "dossier_approvals") — keep this tuple; PDF tokens live on approvals.json with gate pdf_calibration / pdf_geometry (07-02 discretion)
- _geometry currently copies section_id, station, roles, closures, lobes, repairs, entities, kinds — add named keys deliberately
- _decision_key(ledger, row): approvals currently always areas:confirm:{sid} — branch on row.get("gate") for pdf_calibration and pdf_geometry
- _current_hashes: add pdf:calibration:{sid} = summary_hash(summary["calibration"]) and pdf:geometry:{sid} = summary_hash(summary) when those keys exist
- _aea_steps already reads volume.json — pdf_areas_table writes that file; do not add a third volume filename
- build_audit still never opens a PDF/DWG and never calls compute_aea

From src/kcs_core/golden_gate.py:
- verify_golden raises GoldenGateError when tabular.json is missing — do not change that (Pitfall 11)

From src/kcs_core/cad.py:
- HOST_SEQUENCE tuple style to match in pdfimg.py

From tests/test_audit.py:
- lazy or direct imports already work; add three functions without renaming existing tests
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Project PDF calibration into audit and classify two gates</name>
  <files>src/kcs_core/audit.py, tests/test_audit.py</files>
  <read_first>src/kcs_core/audit.py, src/kcs_core/pdfimg.py, tests/test_audit.py, tests/test_pdf_volume.py</read_first>
  <behavior>
    - test_pdf_calibration_in_geometry_chain: after a 07-02-style confirmed PDF summary exists, build_audit geometry section for that section_id includes source, page, region, calibration anchors, s_h, s_v, tim, datum, calibration_hash, transform, and raster_draft when present; it still omits unused discovered paths (D-02, D-05, D-06, D-10, D-13)
    - test_pdf_decision_keys: a pdf_calibration row keys as pdf:calibration:{sid} and a pdf_geometry row as pdf:geometry:{sid}; CAD confirm rows without those gates still key as areas:confirm:{sid}; stale geometry after a line edit keeps the approved hash and the replacing hash (D-14, D-15)
    - test_pdf_only_run_stays_draft: a run with confirmed PDF areas but no tabular.json writes audit-DRAFT.json and not audit.json; verify_golden still errors on missing tabular.json (RESEARCH open question 2)
  </behavior>
  <action>
    Extend _geometry in src/kcs_core/audit.py with named keys source, page, region, calibration, calibration_hash, transform, raster_draft taken from the summary when present. 07-04 is projection-only: copy transform and raster_draft from the summary; do not write those keys and do not edit pdfimg.py (07-02 writes transform; 07-03 writes raster_draft). Prefer a summary produced by normalize_to_engineering (and register_raster_draft when asserting raster_draft) over a hand-built dict that omits those keys. Do not dump the entire summary. Do not recompute scales.

    Extend _decision_key: if ledger is approvals and gate is pdf_calibration return pdf:calibration:{sid}; if gate is pdf_geometry return pdf:geometry:{sid}; otherwise keep areas:confirm:{sid}.

    Extend _current_hashes: when a summary has a calibration mapping, set pdf:calibration:{sid} to summary_hash of that mapping and pdf:geometry:{sid} to summary_hash of the full summary.

    Leave LEDGERS unchanged. Leave golden_gate.py unchanged. Do not embed source PDF bytes.

    Add the three test functions to tests/test_audit.py using tmp_path plus the same synthetic PDF helpers the Wave 0 tests use (import from test_pdf_ingest if they extracted a helper; otherwise duplicate the tiny pymupdf.new_page fixture). Do not invent D-16 sample-DWG measurements.
  </action>
  <verify>
    <automated>uv run pytest tests/test_audit.py::test_pdf_calibration_in_geometry_chain tests/test_audit.py::test_pdf_decision_keys tests/test_audit.py::test_pdf_only_run_stays_draft tests/test_audit.py tests/test_golden.py tests/test_golden_gate.py::test_official_write_blocked_on_mismatch -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>Audit JSON shows PDF calibration/transform/draft evidence; PDF-only runs stay draft; golden gate still requires tabular.json (D-13, D-14, AUD-01).</done>
  <acceptance_criteria>
    - audit.py _geometry copies the named PDF keys including transform and raster_draft from the summary
    - _decision_key distinguishes pdf_calibration and pdf_geometry from areas:confirm
    - golden_gate.py is unmodified
    - this plan does not modify src/kcs_core/pdfimg.py
    - The automated pytest command exits 0
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Lock D-16 host sequence and record the paired UAT check</name>
  <files>tests/test_audit.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/cad.py, tests/test_audit.py, .planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md</read_first>
  <behavior>
    - test_pdf_host_sequence_documents_work_copy: kcs_core.pdfimg.HOST_SEQUENCE is a non-empty tuple; joined lowercase text contains pdf or plot and contains work or run; it does not contain drawing/save of the recorded source path (D-16)
  </behavior>
  <action>
    Add tests/test_audit.py::test_pdf_host_sequence_documents_work_copy that imports HOST_SEQUENCE from kcs_core.pdfimg (created in 07-02, cad.py style; raster-draft keys land in 07-03). Assert it is a tuple of strings, mentions a plot or PDF export into a run/work path, and does not instruct the host to save over the recorded source DWG (D-16). Do not edit pdfimg.py in this plan (depends_on 07-03; this plan only reads HOST_SEQUENCE). Do not add requires_acad unit tests and do not commit plotted binaries. Do not invent section chainages, anchor distances, or expected square metres for BVHC dao dap dot 13.dwg — those are marked during UAT.
  </action>
  <verify>
    <automated>uv run pytest tests/test_audit.py::test_pdf_host_sequence_documents_work_copy -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
    <human-check>
      D-16 paired exercise (end-of-phase UAT, not a unit fixture):
      1. Copy BVHC dao dap dot 13.dwg to a work path; open that copy via AutoCAD MCP; do not save the templates/ source in-place.
      2. Plot or export one or two confirmed cross-section pages to a new PDF under a KCS run directory.
      3. Render a PNG raster twin from that PDF with pymupdf (new file).
      4. Run kcs pdf pages, then region, then station, then calibration using real anchors on the plot, then path picks or raster drafts, then geometry approve with an explicit reviewer name.
      5. Compare existing-design (and other available kinds) to the already-confirmed DWG geometry for the same stations. Record honest coverage limits: this is not proof for arbitrary scans.
      6. Confirm the templates/ source DWG hash is unchanged.
    </human-check>
  </verify>
  <done>HOST_SEQUENCE documents the work-copy plot path; D-16 remains a named UAT checkpoint without invented measurements (D-16).</done>
  <acceptance_criteria>
    - test_pdf_host_sequence_documents_work_copy exists and the automated pytest command exits 0
    - This plan does not modify src/kcs_core/pdfimg.py
    - No new binary under tests/fixtures for the sample DWG plot
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| summaries/*.json → audit._geometry | Projection must not drop calibration evidence or invent it |
| PDF-only run → accepted audit.json | Golden/tabular gate must remain the acceptance condition |
| AutoCAD host → source DWG | D-16 must not QSAVE templates/ |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-02 | Tampering | audit._geometry omitting scales | high | mitigate | Explicit projection of anchors/s_h/s_v/tim/datum |
| T-07-03 | Tampering | D-16 source DWG | high | mitigate | HOST_SEQUENCE work-copy only; UAT checks templates/ hash |
| T-07-07 | Elevation of privilege | nested MCP | medium | mitigate | HOST_SEQUENCE is comments/constant; kcs_mcp still does not import AutoCAD MCP |
| T-07-06 | Repudiation | audit dropping raster_draft | high | mitigate | Named raster_draft key when present |
</threat_model>

<verification>
New audit tests plus tests/test_audit.py and tests/test_golden.py pass. D-16 is harvested as a human-check at end of phase. Full suite uv run pytest -q is the wave merge command.
</verification>

<success_criteria>
- PDF calibration evidence is visible in the audit geometry chain
- Two PDF gates classify with distinct keys
- PDF-only runs remain audit-DRAFT.json
- HOST_SEQUENCE is plot-to-work-copy, not source QSAVE
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-04-SUMMARY.md` when done
</output>
