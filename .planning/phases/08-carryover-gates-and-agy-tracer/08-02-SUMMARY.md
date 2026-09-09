---
phase: 08-carryover-gates-and-agy-tracer
plan: 02
subsystem: pdf-geometry-compute
tags: [pdf, pymupdf, approvals, token-gates, path-traversal, polygonize, audit-provenance]

# Dependency graph
requires:
  - phase: 08-01
    provides: BASE-01 baseline evidence (340 passed) and fail-closed derive_calibration — the green floor this plan regresses against
  - phase: 07-confirmed-pdf-image-ingest
    provides: the PDF/image ingest core (pdfimg.py), two-step approval tokens, op layer, and the 07-REVIEW findings WR-01..WR-07 this plan fixes
provides:
  - Gate-aware _token lookup in kcs_core.area (a pdf_calibration ledger row can no longer shadow a standing geometry/confirm token)
  - Lobe-id-preserving _compute_k_region (components keep their centroid-hash ids; region_id is a separate field)
  - require_recorded_source guard on every PDF/image document opener, with resolved-path artifact source fields
  - Row-level official_provenance on PDF calibration/geometry tokens (classify_decisions reads them as current)
  - Section-named edit overlay plus lobe_candidates recompute + stale-lobes drop in edit_line_points
  - Bare-canonical --section resolve (resolve_pdf_section_id) across geometry propose/approve/draft/edit
  - Traversal guard (_valid_section_name + require_run_artifact) inside op_pdf_geometry_approve before any summaries/ read or write
  - Live-preview-first --lobes validation in op_pdf_geometry_approve (stale stored lobe ids refused)
  - Nine named RED-first regression tests; full suite 352 passed with tests/golden/ byte-identical
affects: [08-04, 08-05, uat, audit, mcp-tools]

# Actuals (#2632)
actuals:
  tokens: 9718        # chars/4 over the realized diff (38874 chars, 439+/59- across 7 files)
  tasks: 3
  commits: 3          # measured: git rev-list --count 4941d41..HEAD
plan_head_before: 4941d41a917c7c91f55797d47a734b3c7b5910ce

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Gate-aware ledger lookup: last-wins within a gate family, skipping foreign-gate rows (area._token)"
    - "Identity-preserving enrichment: attach extra fields beside an id instead of rewriting it (_compute_k_region)"
    - "Shared document-opener guard: one require_recorded_source every PDF opener routes through"
    - "Row-level provenance splat on approval tokens (lift/dossier shape) — classifier unchanged"
    - "Resolve-then-guard op pattern: resolve_pdf_section_id + _valid_section_name + require_run_artifact before any path load/write"

key-files:
  created: []
  modified:
    - src/kcs_core/area.py
    - src/kcs_core/pdfimg.py
    - src/kcs_core/ops.py
    - tests/test_area.py
    - tests/test_pdf_ingest.py
    - tests/test_audit.py
    - tests/test_pdf_geometry.py

key-decisions:
  - "WR-04 fix is a gate filter inside _token (skip gate == pdf_calibration rows), not a second ledger — CAD confirm rows without a gate keep working and the calibration gate never licenses compute"
  - "WR-05 keeps the centroid-hash component_id and attaches region_id as a separate field; the two single-polygon k-region CAD test assertions were updated to the preserved id plus region_id (goldens do not reference k-region component ids — verified before editing)"
  - "require_recorded_source reuses the require_run_artifact active-run wording and the attach_external_measure normcase/resolve comparison; normalize_to_engineering inherits the guard through its propose_paths document open rather than a duplicate top-of-function call"
  - "WR-01 flattens _pdf_token to the lift.py splat shape; PROVENANCE_FIELDS and classify_decisions are untouched — classification flips to current purely from the row shape"
  - "edit_line_points recomputes lobe_candidates through the same preview_lobe_candidates polygonize path, drops the stale lobes list, and reports the refreshed overlay as summary overlay_png (returned payload only; disk content unchanged by it)"
  - "op_pdf_geometry_approve refuses a traversal-shaped --section before ANY summaries/ read (not just before write); approve/draft/edit resolve a bare canonical id through the calibration proposals via resolve_pdf_section_id"

patterns-established:
  - "Fail-closed gate hygiene: an approval token may only license compute for the gate/content it hashes (WR-04)"
  - "Live-preview-first validation: a cached candidate list is a fallback of last resort, only when the live computation cannot run at all (WR-07)"

requirements-completed: [PDF-01]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "WR-04: gate-aware _token — a legal pdf_calibration re-approve cannot shadow the standing geometry/confirm token"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_calibration_row_does_not_shadow_geometry_token"
        status: pass
    human_judgment: false
  - id: D2
    description: "WR-05: k-region components keep their centroid-hash lobe ids; region_id rides as a separate field"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_k_region_keeps_lobe_component_id"
        status: pass
    human_judgment: false
  - id: D3
    description: "WR-02/T-08-02: require_recorded_source on every PDF/image document opener; unrecorded paths refused with path + next action"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_pdf_ingest.py#test_unrecorded_source_refused"
        status: pass
    human_judgment: false
  - id: D4
    description: "WR-01: PDF approval tokens carry row-level provenance and classify current"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_audit.py#test_pdf_token_provenance_current"
        status: pass
    human_judgment: false
  - id: D5
    description: "WR-06: D-11 edits render the section-named overlay and the returned payload names it"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_edit_overlay_named_by_section"
        status: pass
    human_judgment: false
  - id: D6
    description: "WR-07b: edits recompute lobe_candidates through the shared polygonize path and drop the stale lobes list"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_edit_recomputes_lobe_candidates"
        status: pass
    human_judgment: false
  - id: D7
    description: "WR-03: a bare canonical --section resolves the derived artifacts on geometry propose/draft (station recovered from the calibration proposal)"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_geometry_propose_resolves_bare_section"
        status: pass
    human_judgment: false
  - id: D8
    description: "T-08-03: traversal-shaped --section refused by op_pdf_geometry_approve before any summaries/ read or write"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_geometry_approve_refuses_traversal_section"
        status: pass
    human_judgment: false
  - id: D9
    description: "WR-07a: approve validates --lobes against the live preview; a stale stored lobe id is an error envelope and the single polygon is a plain component"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_geometry_approve_prefers_live_lobe_preview"
        status: pass
    human_judgment: false
  - id: D10
    description: "BASE-01 regression contract: full suite green after all WR fixes, tests/golden/ byte-identical, audit.py/run.py unmodified, no AEA or rounding change"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "uv run pytest -q (352 passed) + git diff --stat tests/golden/ empty"
        status: pass
    human_judgment: false

# Metrics
duration: 11min
completed: 2026-09-09
status: complete
---

# Phase 08 Plan 02: Carryover WR Gates Summary

**All seven re-verified 07-REVIEW findings (WR-01..WR-07) fixed RED-first at the shared core — fail-closed compute token lookup, recorded-source enforcement, row-level PDF provenance, section-scoped edits and approves — with the full suite at 352 passed and goldens byte-identical.**

## Performance

- **Duration:** 11 min
- **Started:** 2026-09-09T08:07:56Z
- **Completed:** 2026-09-09T08:19:08Z
- **Tasks:** 3 completed
- **Files modified:** 7 (3 core modules, 4 test files)

## Accomplishments
- WR-04: `area._token` skips `pdf_calibration` rows, so the D-16 UAT scenario "re-approve an unchanged calibration right after geometry approve" no longer pauses the section (RED-first `test_calibration_row_does_not_shadow_geometry_token` reproduced the exact `summary hash mismatch`).
- WR-05: `_compute_k_region` stops overwriting centroid-hash lobe ids — audit component identity keeps the confirmed lobe id with `region_id`/`provenance_text`/`suggested_order` as separate fields; goldens verified free of k-region component ids before the two single-polygon CAD assertions were adjusted.
- WR-02: new `require_recorded_source` (verify_sources active + normcase/resolve vs run.json `sources[].path`) called from 7 document openers; artifacts store `str(src.resolve())`; the unrecorded-path error names the path and the next action (`kcs start`).
- WR-01: `_pdf_token` splats `official_provenance` at row level (lift/dossier shape) — fresh PDF tokens classify `provenance: "current"` with no missing fields; `audit.py` untouched.
- WR-06/WR-07b: `edit_line_points` renders `{section_id}-overlay.png` (no page-level clobber file) and recomputes `lobe_candidates` through the same `preview_lobe_candidates` polygonize path, dropping the stale `lobes` list.
- WR-03/T-08-03: `resolve_pdf_section_id` resolves a bare canonical `--section` (30620 → pdf-p0-30620) across geometry propose/approve/draft/edit; `op_pdf_geometry_approve` applies `_valid_section_name` + `require_run_artifact` before any summaries/ read or write.
- WR-07a: approve validates `--lobes` against the LIVE `preview_lobe_candidates` — the stored list is a fallback only when the summary has no entities, so a stale lobe id can never be approved against edited geometry.

## Task Commits

Each task was committed atomically:

1. **Task 1: area.py — gate-aware token lookup (WR-04) + lobe-id-preserving k-regions (WR-05)** - `85238d5` (feat)
2. **Task 2: pdfimg.py — recorded-source guard (WR-02), row-level provenance (WR-01), section overlay + lobe recompute on edit (WR-06, WR-07b)** - `296ee91` (feat)
3. **Task 3: ops.py — bare-section resolve + traversal guard (WR-03), live-preview-first lobe validation (WR-07a), section-named edit envelope (WR-06b)** - `0b97c80` (feat)

**Plan metadata:** pending (docs commit follows this SUMMARY)

## Files Created/Modified
- `src/kcs_core/area.py` - gate-aware `_token` (WR-04); identity-preserving `_compute_k_region` (WR-05)
- `src/kcs_core/pdfimg.py` - `require_recorded_source` + 7 guarded openers; resolved-path artifact sources; splatted `_pdf_token`; section-named edit overlay + lobe recompute + `overlay_png` on the edit payload
- `src/kcs_core/ops.py` - `resolve_pdf_section_id` helper; resolver use in propose/approve/draft/edit; traversal guard before load/write; live-preview-first lobe validation; section-named edit envelope artifact
- `tests/test_area.py` - 2 new named tests + 2 single-polygon k-region assertions updated to the preserved id + `region_id` field
- `tests/test_pdf_ingest.py` - `test_unrecorded_source_refused`
- `tests/test_audit.py` - `test_pdf_token_provenance_current`
- `tests/test_pdf_geometry.py` - `test_edit_overlay_named_by_section`, `test_edit_recomputes_lobe_candidates`, `test_geometry_propose_resolves_bare_section`, `test_geometry_approve_refuses_traversal_section` (2 parametrized cases), `test_geometry_approve_prefers_live_lobe_preview`

## Decisions Made
- The WR-04 test rides the existing CAD confirm scaffold (a gateless confirm row is exactly the standing token a calibration row must not shadow), with the calibration row appended as an explicit `gate: pdf_calibration` ledger dict.
- The WR-05 golden-safety check ran BEFORE editing any assertion: `grep tests/golden` for `k95-30620|region_id|component_id` returned no matches, so goldens could not be affected.
- `render_overlay` was added to the `require_recorded_source` call sites beyond the four the plan names — it opens the source document itself, so leaving it unguarded would leave the exact hole WR-02 closes (Rule 2).
- The WR-07a test builds its stale state by rewriting one entity directly on disk after a real two-lobe propose — the honest way to keep the stale-stored-candidates scenario reachable now that the edit path recomputes (any future writer that skips the recompute is covered).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] render_overlay added to the recorded-source guard call sites**
- **Found during:** Task 2
- **Issue:** The plan names list_pages, mark_region, propose_station, propose_paths and the derive_calibration/normalize openers; `render_overlay` also opens the source document (`_work_page`) and would have remained an unrecorded-path hole.
- **Fix:** `require_recorded_source` at the top of render_overlay (7 call sites total including attach_external_measure's deduplicated use).
- **Files modified:** src/kcs_core/pdfimg.py
- **Verification:** test_unrecorded_source_refused + full pdfimg test set green
- **Committed in:** 296ee91

**2. [Rule 1 - Test bug] traversal test compared sorted keys to unsorted tuple order**
- **Found during:** Task 3 (RED authoring)
- **Issue:** `sorted(env) == list(ENVELOPE_KEYS)` compares sorted keys against the declaration-order tuple — the test failed for the wrong reason before the implementation fix.
- **Fix:** compare against `sorted(ENVELOPE_KEYS)` (same pattern as the existing gapped-join test).
- **Files modified:** tests/test_pdf_geometry.py
- **Verification:** RED re-run then green after the ops guard landed
- **Committed in:** 0b97c80

---

**Total deviations:** 2 auto-fixed (1 Rule 2, 1 test-side Rule 1).
**Impact on plan:** none on behavior — both were within the task's own files and covered by the named tests.

## Issues Encountered
None. Every re-verified 07-REVIEW finding reproduced RED-first on current code exactly as diagnosed (the four Task-2 and three Task-3 tests failed with the precise predicted symptoms before each fix); nothing was fixed blind and no finding was recorded as non-reproducing.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- The D-16 UAT blockers this plan targeted are closed at the shared core: a calibration re-approve cannot pause compute (WR-04), and a collapsing edit can no longer leave stale lobe candidates approvable (WR-07a/07b).
- All nine named regression tests, the full suite (352 passed), and the byte-identical goldens are in place for 08-03+ (human_evidence, op_pdf_reject, op_pending, op_host_probe, MCP tools, CLI flags) to build on unchanged fail-closed behavior.
- CLI and MCP inherit everything through the shared ops/pdfimg/area core — zero driver-specific code was added.

---
*Phase: 08-carryover-gates-and-agy-tracer*
*Completed: 2026-09-09*

## Self-Check: PASSED

All 7 modified files and the SUMMARY verified on disk; all 3 task commits (85238d5, 296ee91, 0b97c80) found in history; commit count 3 measured from plan_head_before 4941d41.