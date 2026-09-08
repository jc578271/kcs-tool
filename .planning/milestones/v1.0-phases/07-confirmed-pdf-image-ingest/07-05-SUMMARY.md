---
phase: 07-confirmed-pdf-image-ingest
plan: 05
subsystem: pdf-ingest
tags: [pymupdf, raster-drafts, pdf-geometry, namespaced-ids, approval-tokens, shapely]

# Dependency graph
requires:
  - phase: 07-03 (confirmed geometry + two-step tokens)
    provides: normalize_to_engineering, calibration_token/geometry_token, register_raster_draft, render_overlay, op_pdf_geometry_propose/approve
  - phase: 07-04 (audit pack + one core)
    provides: audit projection of calibration/transform/raster_draft keys (unchanged consumer)
provides:
  - registered raster drafts resolve as pick candidates in normalize_to_engineering (entity keys {sid}:{line_id}), gated on geometry_token
  - propose_paths ids namespaced {sha256[:8]}-p{page}-x..y..x..y..-d{idx} so two regions on one page never share a handle
  - op_pdf_geometry_propose renders a section-scoped overlay PNG on every propose and lists it in envelope artifacts (D-13)
  - named tests test_raster_draft_geometry_approve_computes and test_same_page_regions_distinct_handles_compute
affects: [07-VERIFICATION gap re-run, pdf volume/AEA consumers, audit pdf projection]

# Actuals (#2632) — same estimateTokens scale (chars/4 over the realized diff).
actuals:
  tokens: 4000   # 15911 chars diff / 4
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []   # pymupdf 1.28.2 already pinned (Level 0 discovery)
  patterns:
    - "draft->candidate promote: one pick row (path_id plus optional points) carries both vector ids and raster-draft line ids"
    - "namespaced stable ids: source-sha256 prefix + page + Decimal rect slug + dense per-clip index"

key-files:
  created: []
  modified:
    - src/kcs_core/pdfimg.py
    - src/kcs_core/ops.py
    - tests/test_pdf_geometry.py

key-decisions:
  - "Raster drafts PROMOTE into the single pick-row confirm path (one candidate map keyed by host line_id); no op_pdf_raster_approve, no second confirm API (assumption_delta promote)"
  - "Draft entity keys are {sid}:{line_id} so two sections can never share a host line_id in compute_section_areas (D-03, D-09)"
  - "render_overlay names the file {sid}-overlay.png when section_id is known; the section-less edit path keeps the page-{page}-overlay.png name so the D-11 edit artifact path stays valid"

patterns-established:
  - "Namespaced stable candidate ids: same source+rect+index is stable across propose_paths, normalize_to_engineering and render_overlay"
  - "Draft points outside the region fail closed like D-11 edits; a draft line_id colliding with a vector id raises PdfImgError"

requirements-completed: [ING-05]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "PNG raster drafts become paid existing-design kinds only after calibration token + named-reviewer geometry token (20 m2, source PNG sha256 unchanged)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_raster_draft_geometry_approve_computes"
        status: pass
    human_judgment: false
  - id: D2
    description: "Two confirmed regions on one PDF page keep disjoint entity handles and both compute 20 m2 existing-design (area.py untouched)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_same_page_regions_distinct_handles_compute"
        status: pass
    human_judgment: false
  - id: D3
    description: "op_pdf_geometry_propose renders the overlay PNG (pdf/overlays/{sid}-overlay.png) on every propose and lists it in envelope artifacts (D-13, T-07-13)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_raster_draft_geometry_approve_computes"
        status: pass
    human_judgment: false
  - id: D4
    description: "Candidate path ids are namespaced (sha256 prefix + page + Decimal rect slug + dense per-clip index), stable across calls and disjoint across rects; stroke style stays evidence-only (D-09)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_vector_ids_no_stroke_role"
        status: pass
    human_judgment: false
  - id: D5
    description: "Untrusted drafts never authorize compute: trusted False, no pdf_ gate token, compute_areas paused, compute_section_areas raises AreaError (test unchanged)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_raster_draft_not_compute"
        status: pass
    human_judgment: false
  - id: D6
    description: "Existing vector tracer, fragment join, competing primary, overlay hash guard, unconfirmed pause and golden suites stay green; area.py and test_golden.py unmodified"
    verification:
      - kind: other
        ref: "uv run pytest tests/test_pdf_geometry.py tests/test_pdf_volume.py tests/test_golden.py (30 passed); full suite 327 passed"
        status: pass
    human_judgment: false
  - id: D7
    description: "D-16 paired AutoCAD work-copy plot UAT on real PDF/PNG twins stays a human item (no invented sample-DWG measurements)"
    verification: []
    human_judgment: true
    rationale: "Needs AutoCAD + the sample DWG (07-USER-SETUP.md, status Incomplete); unit tests are synthetic by design (D-16), so no automated assertion can cover real plotted sheets."

# Metrics
duration: 8 min
completed: 2026-09-06
status: complete
---

# Phase 07 Plan 05: Confirm Raster Drafts and Same-Page PDF Regions Summary

**Registered raster drafts now confirm into paid kinds through the ordinary pick row gated on the geometry token, and two same-page PDF regions compute with source-scoped disjoint handles (`{sha256[:8]}-p{page}-x..y..x..y..-d{idx}`).**

## Performance

- **Duration:** 8 min
- **Started:** 2026-09-06T02:59:41Z
- **Completed:** 2026-09-06T03:08:13Z
- **Tasks:** 2 (1 tracer + 1 auto)
- **Files modified:** 3

## Accomplishments
- Closed verification gap 1 (D-10 positive path): `pdf/drafts/{sid}.json` rows join the same candidate map as vector ids in `normalize_to_engineering`, so a PNG scan's Antigravity-proposed polylines are confirmable picks — propose (overlay PNG listed in the envelope) → named-reviewer approve → `compute_section_areas` yields existing-design Decimal 20 with the source PNG sha256 unchanged.
- Closed verification gap 2 (CR-01): `propose_paths` ids are namespaced by the source sha256 prefix, page, and Decimal rect slug with a dense per-clip index, so two confirmed regions on one page own disjoint handles and both compute 20 m² without touching `area.py`.
- `op_pdf_geometry_propose` now calls `render_overlay` on every propose (section-scoped name) so the reviewer sees the picked points on the original image before approving (D-13, T-07-13).
- `test_vector_ids_no_stroke_role` now locks the namespaced id shape (stable, unique, disjoint across rects) instead of the dense page-plus-index ids.

## Task Commits

Each task was committed atomically:

1. **Task 1: End-to-end raster-draft confirm and same-page two-region compute** - `96aa983` (feat)
2. **Task 2: Lock namespaced path ids and keep the existing geometry suite green** - `6bfb2a3` (test)

**Plan metadata:** committed with STATE/ROADMAP/REQUIREMENTS in the docs(07-05) commit.

## Files Created/Modified
- `src/kcs_core/pdfimg.py` - `_rect_slug` + namespaced `propose_paths` ids; `_draft_candidates` (draft rows as candidates, region fail-closed, collision + duplicate-id errors); `sid` derived before pick resolution; `render_overlay(section_id=...)`
- `src/kcs_core/ops.py` - `op_pdf_geometry_propose` renders the overlay after normalize and appends it to artifacts
- `tests/test_pdf_geometry.py` - two named tracer tests; `test_vector_ids_no_stroke_role` updated; `_synthetic_pdf` gains the second same-page cluster

## Decisions Made
- Raster drafts promote into the single pick-row confirm path (one candidate map) — no new MCP tool, CLI flag, or confirm API (assumption_delta scan returned `detected: false`).
- Draft entity keys are `{sid}:{line_id}`; the host line_id only keys the candidate map, so duplicate handles across sections stay impossible.
- Overlay naming: `{sid}-overlay.png` when the section is known (propose path); the section-less edit path keeps `page-{page}-overlay.png` so `_pdf_geometry_edit`'s recorded artifact path remains correct.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing validation] Duplicate draft line_id inside one draft record now fails closed**
- **Found during:** Task 1 (implementation of the candidate map)
- **Issue:** Two drafts sharing one `line_id` would silently overwrite each other in the candidate map, so one proposed line could be confirmed twice under one entity key.
- **Fix:** `_draft_candidates` raises `PdfImgError` naming the duplicated line_id and section.
- **Files modified:** `src/kcs_core/pdfimg.py`
- **Verification:** covered by the region/collision fail-closed path exercised in `test_raster_draft_geometry_approve_computes`
- **Committed in:** `96aa983` (part of task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 2).
**Impact on plan:** Validation-only addition at a trust boundary; no scope creep.

## Issues Encountered
None — both named tests failed on current code for the expected reasons (probe A: `picked path 'draft-existing' is not a candidate`; probe C: duplicate `p0-d0` handles), then passed after implementation. The 8 pytest warnings in the full-suite run are pre-existing and live in modules this plan does not touch (out of scope).

## User Setup Required
None - no external service configuration required. The D-16 paired AutoCAD plot UAT from 07-USER-SETUP.md remains the phase's human item (status Incomplete).

## Next Phase Readiness
- Phase 07 is now plan-complete (5 of 5): both verification gaps this plan targets are closed and the phase's failed truths 1 and 13 have observable evidence.
- Ready for the verifier to re-run the gap report (probes A and C) and for `gsd-verify-work`; D-16 human UAT is the outstanding phase item.

---
*Phase: 07-confirmed-pdf-image-ingest*
*Completed: 2026-09-06*