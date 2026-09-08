# Phase 7: Confirmed PDF/Image Ingest - Context

**Gathered:** 2026-09-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 7 adds vector PDF and raster-image cross-sections as geometry sources for the existing K95/K98 calculation core. The user selects pages and section regions, confirms station identity and an explicit page/image-to-engineering-coordinate calibration, then confirms the selected or traced lines. A section remains uncomputed while scale, tim, elevation datum, line picks, or their confidence remain unresolved.

Confirmed geometry must yield the same area and volume kinds as the DWG path through the existing Shapely/Decimal area and AEA functions, not a second calculation kernel. Source identity, calibration evidence, transformations, chosen geometry, corrections, and approvals must remain reconstructable in the existing audit path. CLI and MCP expose the same shared business operations for Antigravity.

This phase does not add a web application, cloud OCR service, in-core AI/automatic raster-vectorization engine, Civil 3D object ingestion, other earthwork categories, or batch processing of an entire đợt. Antigravity may supply proposed raster points, but those are untrusted drafts until the user reviews and confirms them. Source DWG/PDF/images and reference documents remain read-only; generated previews, fixtures, and outputs are new run-local/work-copy artifacts.

**Dependency status at discussion:** ROADMAP.md still lists Phase 6 as In Progress, with 5/5 plans executed. Capturing this context does not mark Phase 6 complete or replace its normal verification/transition step.

</domain>

<decisions>
## Implementation Decisions

### Pages, section regions, and station identity
- **D-01:** Begin PDF selection with a page list and thumbnails. The user chooses the relevant pages before geometry extraction; do not extract geometry from the entire document by default or introduce automatic page classification as the primary flow.
- **D-02:** The user explicitly identifies a rectangular region for each section on the selected page/preview. Show the region back for confirmation and retain enough of the drawing to identify its lines, tim, and reference marks. Do not automatically partition pages into sections based on guessed layout.
- **D-03:** Use existing PDF text labels only as proposed station identity. The user confirms or corrects the label-to-region association; when a scan has no extractable text, the user supplies the station. Reuse station normalization while retaining the original display string. Do not add OCR merely to manufacture a station label.
- **D-04:** When several pages/images contain the same canonical station, present the candidates and require the user to choose one primary geometry source for the current calculation. Other candidates remain traceable references, not additional contributions. Never silently merge or average geometry from competing versions.

### Calibration, tim, and elevation evidence
- **D-05:** Capture calibration through marked dimensions: two image/page points with a known real horizontal distance, and two points with a known real elevation difference. Derive and show horizontal and vertical scales separately for review; neither pixels, PDF points, page size, nor DPI are engineering metres by default.
- **D-06:** The user directly marks the tim and an elevation-datum line/point on the image, and enters its real elevation. The preview shows the resulting axes, left/right direction, and elevation reference. Do not infer tim from the crop midpoint, envelope midpoint, or design endpoints.
- **D-07:** Calibrate every section region independently with its own horizontal/vertical anchors. Similar appearance or placement on the same page does not authorize sharing a scale. Tim and datum are also section-local.
- **D-08:** A dimension/elevation value that is unreadable on the image may be supplied from another identified document, with the document and page/cell locator retained as evidence alongside the marked anchor. The anchor's position on the actual image must still be identifiable; external numbers do not license guessing a blurred point. Referenced source files follow the inherited identity/hash and read-only contracts.

### Vector picks and raster proposals
- **D-09:** For vector PDFs, render extracted candidate paths with IDs. The user selects IDs and assigns existing/design/as-built/K-boundary roles. Do not rely on PDF stroke color or style to assign authoritative CAD semantics, and do not build an automatic role classifier for the selected flow.
- **D-10:** For raster images, **Antigravity supplies the initial proposed point sequences**. The user reviews, corrects, and confirms them against the original-image overlay. KCS accepts and validates these drafts through its shared operations; it does not embed an OCR/vision provider or automatically vectorize scans. A host-generated proposal is not a human approval and cannot itself authorize computation.
- **D-11:** Allow correction of individual points or segments by adding, deleting, or changing points on the affected line, while retaining other lines. Regenerate the overlay and require a fresh geometry approval for the affected section. An unchanged calibration need not be repeated, but the old geometry token must not authorize corrected coordinates.
- **D-12:** When a logical vector line is split into several paths, let the user select multiple IDs and inspect their ordering and joins as one logical line. Any missing bridge or other topology repair still follows the existing per-location proposal/approval flow. Selecting fragments is not permission to invent connecting geometry.

### Preview, confirmation sequence, and first reference case
- **D-13:** The required review view is an overlay on the original image, accompanied by a parameter/status table. Show selected lines and IDs, tim, marked calibration anchors, H/V scales, elevation reference, role assignments, and unresolved items. Preserve the original drawing beneath the overlay so the user can see tracing errors rather than inspecting only a clean redraw.
- **D-14:** Use two explicit approval steps per section: first station identity plus calibration/tim/datum, then the selected/traced geometry on the calibrated overlay. A line-only edit invalidates the section's geometry approval while leaving unchanged calibration valid. Changing calibration requires renewed calibration and geometry approval for that section, and invalidates dependent quantities/output approvals under the inherited content-hash rules. Proposing content and approving it remain separate operations.
- **D-15:** In Antigravity, the user may enter the reviewer identity once for a run. Display that identity at each approval, allow it to be changed, and pass it explicitly with every approval operation. This is a host interaction convenience, not removal of the shared-core reviewer requirement, Windows-account inference, a generic `human` approval, or permission to approve subsequent steps automatically.
- **D-16:** The first visual/reference exercise uses vector PDF and raster-image versions of selected sections from a **working copy of the existing sample DWG**, compared with the same confirmed reference geometry. Never alter or QSAVE the source DWG. Establish the actual sections and usable anchors during research; do not invent fixture measurements or treat generated imagery as already approved. This controlled paired-source exercise is not proof of accuracy on every real-world scan or distorted photograph.

### Inherited safety and calculation contracts
- Source files remain immutable and hash-guarded; source changes are not resolved by silently accepting a new baseline.
- Missing, low-confidence, unconfirmed, or invalid required geometry never becomes an accepted zero or an approved total. Existing named exceptions and paused/provisional behavior continue; unresolved PDF/image sections themselves remain uncomputed.
- Use the existing area and full-precision Decimal AEA/rounding paths. Preserve explicit source/page/region, transform, line/point, station/component, and approval provenance rather than dropping it at normalization.
- Official approvals retain the Phase 6 summary, canonical payload/hash, reviewer, timestamp, driver, version, and effective/stale history. Existing golden and official-write gates remain applicable.

### Claude's Discretion
- No additional product choices were explicitly delegated. Research/planning may choose the smallest implementation details consistent with the decisions above: module/helper names, CLI/MCP operation names, JSON shapes, stable path/point IDs, artifact filenames, and thumbnail/overlay layout.
- Use existing local dependencies and shared operation/approval patterns. The page/point selection contract must be usable from CLI/MCP and Antigravity without introducing a separate interactive web application or in-core AI service.
- Choose coordinate-frame representation and transformation bookkeeping, provided original page/image coordinates, crop/render orientation, real anchors, and the effective transform are explicit and auditable. Derive validation/approximation policy from evidence; do not invent trusted scale defaults, silently smooth traces, or certify unsupported distorted inputs.
- Choose the minimal approved-section-area-to-AEA adapter and calibration-aware audit extensions. Reuse current calculation functions rather than taking a new numeric path or assuming missing adapters already exist.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and inherited contracts
- `.planning/ROADMAP.md` § "Phase 7: Confirmed PDF/Image Ingest" — Fixed ING-05 scope, Phase 6 dependency, and the three success criteria, including area/volume-kind parity.
- `.planning/REQUIREMENTS.md` § `ING-05`, `ING-01`, `MAP-02`, `MAP-04`, `AUD-01`, `RUN-01`, and "Out of Scope" — Human-confirmed inputs, immutable sources, shared drivers, auditability, and prohibition of silent OCR-to-quantities.
- `.planning/PROJECT.md` § "Constraints" and "Key Decisions" — Existing source, station, Decimal/AEA, geometry, and approval contracts.
- `.claude/CLAUDE.md` — Authoritative Python/Windows stack and host/core split; PyMuPDF for PDF extraction/rendering, human confirmation of raster proposals, no nested MCP, no in-core OCR/vectorization engine, and AutoCAD work-copy handling.
- `.planning/phases/03-confirmed-dwg-geometry/03-CONTEXT.md` — Existing role picks, per-section confirmation, explicit topology repairs, invalid-geometry exceptions, and content-bound approvals.
- `.planning/phases/04-remaining-quantities-and-lift-cut/04-CONTEXT.md` — Confirmed tim/reference/envelope semantics, components, downstream preview hashes, and official-write gating.
- `.planning/phases/06-audit-pack-and-one-core/06-CONTEXT.md` — Shared operation envelope, proposal/approval separation, explicit reviewer provenance, self-contained audit, and driver parity.

### PDF/image-specific research and caveats
- `.planning/research/FEATURES.md` § `CP-02` and `CP-03` — Scale/tim/datum/section identity and audited transformation, followed by confirmation of line roles.
- `.planning/research/PITFALLS.md` — PDF/image horizontal/vertical scale and confirmation pitfalls; unconfirmed raster input is not quantity evidence.
- `.planning/research/ARCHITECTURE.md` — Historical PDF adapter/transform concepts only. Its proposed module layout is not evidence of implemented code; current source and project instructions take precedence.

### Reference source and executable reuse evidence
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` — User-selected source for the first paired vector-PDF/raster-image exercise; use a work copy and confirmed reference sections only.
- `tests/conftest.py` — Existing confirmed-section tracer/helper and canonical geometry summary shape.
- `tests/test_confirm.py` — Existing CLI discovery/confirmation/area tracer with a 20 m² reference, paused totals, and units-confirmation checks; a controlled reuse/test anchor, not a substitute for the selected DWG exercise.
- `tests/test_area.py` — Existing area kinds, components, and invalid-geometry behavior.
- `tests/test_calc.py` — Existing Decimal AEA, interpolation, and invalid-range behavior.
- `tests/test_kcs_mcp.py` — Existing CLI/MCP canonical-payload parity patterns.

No separate Phase 7 `SPEC.md`, external specification, or ADR was supplied. The roadmap/requirements, inherited contracts, decisions above, and verified source evidence govern this phase.

</canonical_refs>

<code_context>
## Existing Code Insights

These are read-only scout findings, not executed validation or claims that Phase 7 is already implemented.

### Reusable Assets
- `src/kcs_core/run.py`: source path/type/role/size/SHA-256 and the changed/missing-source lock. PDF registration already exists, but the current extension allowlist does not accept images.
- `src/kcs_core/geometry.py`: `SectionProposal` carries identity, station, confidence, entities, blocking reason, and evidence. Existing discovery groups CAD text/geometry; it is not a PDF page or crop detector.
- `src/kcs_core/profile.py` and `src/kcs_core/area.py`: complete-summary hashes, matching approval tokens, `units_confirmed`, selected-point polygon calculation, exceptions, and provisional results without run totals. Current confirmation does **not** establish complete H/V/tim/datum confirmation; adding fields to a hash alone does not implement CP-02.
- `src/kcs_core/calc.py`: existing full-precision AEA, actual station differences, interpolation, and report rounding. `src/kcs_core/reconcile.py` provides approved K-region loading and `_remaining_table()` as adapter precedents.
- `src/kcs_core/ops.py`, `src/kcs_cli/main.py`, and `src/kcs_mcp/server.py`: the shared-operation seam already exists, with the `status/data/artifacts/checkpoints/errors` envelope and human-summary/canonical-payload/hash proposal pattern.
- `src/kcs_core/audit.py`: existing effective geometry and decision aggregation can be extended with source-page/region, calibration, transform, and raster-proposal evidence.
- `pyproject.toml` and `uv.lock`: PyMuPDF is currently in the **development** dependency group, with the lockfile recording 1.28.2. A shipped ingest path cannot assume a runtime-only installation includes it. No PDF/image extraction or calibration implementation surfaced in the targeted source scout.

### Established Patterns
- Keep adapters thin and quantities in one core. Both CLI and MCP must enforce the same calibration and geometry gates, not merely document them in the Antigravity conversation.
- Keep numeric serialization as Decimal strings and preserve human-readable station labels alongside canonical identity.
- Bind approvals to the exact displayed summary and current canonical content. Retain append-only history and distinguish effective, superseded, rejected, and stale decisions.
- Never turn uncertain input into plausible geometry through implicit repair, automatic smoothing, inferred tim, or a source/metadata fallback.

### Integration Points and Gaps to Address in Planning
- Add source-aware PDF/image proposals and validated calibration at the confirmed-summary boundary, carrying original coordinates and transformation evidence into normalized engineering geometry.
- The current `op_volume()` consumes tabular artifacts, not calculated section areas. Area calculation and AEA both exist, but a general confirmed-section-area-to-AEA bridge is **not already wired**. Reuse the engines and adapter precedents to meet the Phase 7 volume-kind criterion.
- Existing audit geometry uses an explicit field projection. New calibration/page metadata added to a summary will **not automatically reach audit.json**; extend that projection deliberately.
- Existing section confirmation still has legacy reviewer behavior. New PDF/image approvals must use the explicit reviewer/provenance contract rather than copying a hardcoded `human` default.
- The lift convenience helper in `src/kcs_core/lift.py` derives an envelope midpoint/top reference. Those values are not evidence of user-confirmed PDF/image tim or elevation datum and must not substitute for D-06.
- No PDF/image test fixtures or established real cross-section PDF/image source surfaced in the scout. D-16 defines the first paired reference exercise; research must determine the actual working-copy extraction and confirmed anchors before locking fixtures.

</code_context>

<specifics>
## Specific Ideas

- Preferred flow: `page thumbnails → selected page → explicit section rectangle → confirmed station → calibration preview/approval → vector ID picks or Antigravity raster points → corrected overlay/geometry approval → shared areas and AEA`.
- A useful review row contains source/page/region, original station label, horizontal anchors and distance, vertical anchors and elevation difference, H/V scales, marked tim, datum/elevation, selected line IDs/roles, and outstanding issues.
- Raster assistance belongs to the externally orchestrating Antigravity host. The user chose host-proposed points rather than requiring every initial trace to be typed manually; this must not be reinterpreted as permission for an automatic OCR/AI subsystem inside KCS.
- Separate calibration and geometry approval keeps line corrections local without making users repeat unchanged measurements. A changed scale or datum must not leave old geometry/quantity approvals apparently valid.
- Controlled PDF/raster images derived from the sample DWG give a known source for comparison. Report their coverage honestly; do not claim arbitrary scan/photo reliability from those cases.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope. No new feature or backlog item was requested. Broader real-world PDF/image hardening remains distinct from the controlled first reference exercise and is already identified as `PDF-01` in `.planning/REQUIREMENTS.md`.

</deferred>

---

*Phase: 7-Confirmed PDF/Image Ingest*
*Context gathered: 2026-09-05*
