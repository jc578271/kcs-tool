---
phase: 07-confirmed-pdf-image-ingest
plan: 08
subsystem: pdfimg
tags: [pdf-ingest, geometry-kinds, fragment-join, fail-closed, k95-k98]
requires:
  - phase: 07-01..07-07 (confirmed PDF ingest)
    provides: normalize_to_engineering pick loop, propose_paths candidate ids, compute_section_areas k_regions walk, op_pdf_join inspection envelope
provides:
  - normalize_to_engineering writes not_applicable only for roles with no picks (G-07-5)
  - picked k-boundary emits k_regions (k95 + k98 sharing the picked handles) so compute_section_areas builds existing-asbuilt, design-asbuilt, k95, k98
  - join_path_fragments returns no polyline when fragments do not meet; meeting fragments still concatenate in user order (G-07-6)
  - normalize_to_engineering raises PdfImgError and writes no summary for a gapped joined pick
  - op_pdf_join returns status error with the gap strings (no checkpoint, no DXF write)
affects: [audit-pack, reconcile, verifier-07]
tech-stack:
  added: []
  patterns:
    - "Conditional not_applicable + k_regions emission: kind availability is derived from picked roles, the kernel already owns the walk"
    - "Fail-closed inspection ops: an inspection op returns status error when its data cannot be a licensed line"
key-files:
  created: []
  modified:
    - src/kcs_core/pdfimg.py
    - src/kcs_core/ops.py
    - src/kcs_mcp/server.py
    - tests/test_pdf_volume.py
    - tests/test_pdf_geometry.py
key-decisions:
  - "A gapped join returns points [] (no polyline at all), not per-fragment point lists — the joined dict must never hand Shapely an edge across the gap (D-12, T-07-19)"
  - "op_pdf_join keeps the joined dict in data on status error so the gaps stay inspectable; the checkpoint-to-repair-flow branch was removed"
  - "The single k-boundary role maps onto both kernel classes: k95 and k98 region dicts share the picked handles (no second pick role, per assumption-delta scan)"
  - "test_fragments_one_line_no_bridge reversed-order assertion corrected (Rule 1): that id order is genuinely gapped and must fail closed"
patterns-established:
  - "Role-conditional summary keys: a picked role is never claimed not-applicable; empty roles keep the existing unavailable strings"
requirements-completed: [ING-05]
coverage:
  - id: D1
    description: "Picked as-built and k-boundary on a confirmed PDF section compute existing-asbuilt (10), design-asbuilt (10), k95 (4), k98 (4) as approved kinds with positive Decimal totals; unpicked roles stay unavailable (G-07-5, D-09)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_volume.py#test_pdf_asbuilt_and_k_kinds_compute"
        status: pass
      - kind: unit
        ref: "tests/test_pdf_volume.py#test_kinds_via_compute_section_areas"
        status: pass
      - kind: unit
        ref: "uv run python -m pytest tests/ (338 passed, exit 0)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Gapped fragment joins fail closed: join_path_fragments reports gaps with no concatenated polyline, normalize raises PdfImgError and writes no summary, op_pdf_join returns status error with the gap strings; meeting fragments still join in user order (G-07-6, D-12)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_gapped_fragments_no_billed_edge"
        status: pass
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_fragments_one_line_no_bridge"
        status: pass
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_raster_draft_not_compute"
        status: pass
    human_judgment: false
duration: 17 min
completed: 2026-09-07
status: complete
actuals:
  tokens: 3300
  tasks: 2
  commits: 5
---

# Phase 07 Plan 08: G-07-5/G-07-6 Gap Closure Summary

**Picked as-built and k-boundary PDF roles now compute through the unchanged kernel, and gapped fragment joins fail closed instead of inventing a billed edge.**

## Performance
- **Duration:** 17 min
- **Started:** 2026-09-07T01:58Z
- **Completed:** 2026-09-07T02:15Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- G-07-5 closed: `normalize_to_engineering` writes `not_applicable` only when the as-built/k-boundary role has no picks, and a picked k-boundary emits `k_regions` (k95 + k98 sharing the picked handles). `compute_section_areas` (untouched) now returns existing-asbuilt, design-asbuilt, k95, and k98 as approved kinds with positive Decimal totals for confirmed PDF sections; unpicked roles keep the exact prior unavailable strings.
- G-07-6 closed: `join_path_fragments` no longer returns a concatenated polyline when adjacent fragments do not meet (empty `points`, gaps listed); `normalize_to_engineering` raises `PdfImgError` with the gap strings before any summary write; `op_pdf_join` returns a five-key status-error envelope with the gap strings — no checkpoint pointing at a CAD repair flow, no DXF write.

## Task Commits
1. **Task 1: Compute as-built and K kinds from picked PDF roles**
   - `000ad58` (test) — failing `test_pdf_asbuilt_and_k_kinds_compute`
   - `988cd15` (feat) — conditional not_applicable + `_k_regions_from_boundary`
2. **Task 2: Fail closed on gapped fragment joins**
   - `83841b4` (test) — failing `test_gapped_fragments_no_billed_edge`
   - `79a766c` (feat) — gapped joins return no polyline, normalize refuses, op_pdf_join errors

**Plan metadata:** committed with the SUMMARY (docs).

## Files Created/Modified
- `src/kcs_core/pdfimg.py` - conditional `not_applicable`, `_k_regions_from_boundary`, `k_regions` on the summary and lobe preview input, gapped-join refusal in the pick loop, `join_path_fragments` returns no points across gaps
- `src/kcs_core/ops.py` - `op_pdf_join` fails closed on gaps (status error, errors = gap strings, data kept for inspection)
- `src/kcs_mcp/server.py` - `pdf_join` tool docstring updated to the fail-closed contract (no tool-set change)
- `tests/test_pdf_volume.py` - `test_pdf_asbuilt_and_k_kinds_compute` (dedicated PDF: as-built line, k-boundary square ring, all five kinds asserted)
- `tests/test_pdf_geometry.py` - `test_gapped_fragments_no_billed_edge`; corrected reversed-order assertion in `test_fragments_one_line_no_bridge`

## Decisions Made
- Gapped joins return `points: []` rather than per-fragment point lists — a joined dict with gaps must never carry a polyline whose adjacent endpoints Shapely would treat as a paid edge.
- `op_pdf_join` keeps the joined dict in `data` on status error so the gaps remain inspectable; the old checkpoint routing to a CAD repair flow was removed (PDF ingest never writes the DXF `op_repair_propose` requires).
- The single D-09 `k-boundary` role maps onto both kernel classes: k95 and k98 region dicts share the picked handles, `region_id` `{class}-{canonical_id}` — no second pick role (assumption-delta scan detected nothing).
- `provenance_text` is `k-boundary` (the role), matching the plan; `suggested_order` stays `[]`.

## Deviations from Plan

**1. [Rule 1 - Bug] Corrected `test_fragments_one_line_no_bridge` reversed-order assertion**
- **Found during:** Task 2 GREEN
- **Issue:** The pre-existing test asserted that joining the two meeting fragments in REVERSED id order still concatenates points. Reversed order is genuinely gapped ((200,500) does not meet (100,500)) — that assertion encoded exactly the bug G-07-6 fixes and contradicted the plan's own must-have truth ("a gapped pair does not become one polyline").
- **Fix:** The reversed-order half now asserts a non-empty `gaps` list and `points == []`; the forward meeting-order assertions are unchanged and still verify concatenation with vertex count equal to the sum.
- **Files modified:** tests/test_pdf_geometry.py
- **Verification:** full suite 338 passed, exit 0
- **Committed in:** 79a766c

**2. [Rule 1 - Doc] `pdf_join` MCP tool docstring updated**
- **Found during:** Task 2 GREEN
- **Issue:** Docstring still said gaps "route through the repair flow", which the new fail-closed envelope no longer does.
- **Fix:** One-line docstring update; tool name and envelope unchanged.
- **Files modified:** src/kcs_mcp/server.py
- **Verification:** full suite passed (INTEGRATE_TOOLS tool set unchanged)
- **Committed in:** 79a766c

**Total deviations:** 2 auto-fixed (2 Rule 1). **Impact on plan:** none — both are corrections inside the task's declared files; `src/kcs_core/area.py` and `tests/test_golden.py` remain unmodified and no FastMCP tool was added.

## Issues Encountered
None beyond the two documented deviations.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
Both verification gaps G-07-5 and G-07-6 are closed with named regression tests; the full suite (338 tests) passes with no regressions. The PDF path now produces the same area kinds as the DWG path once the user confirms calibration and geometry. STATE.md / ROADMAP.md / REQUIREMENTS.md updates are owned by the orchestrator after this wave.