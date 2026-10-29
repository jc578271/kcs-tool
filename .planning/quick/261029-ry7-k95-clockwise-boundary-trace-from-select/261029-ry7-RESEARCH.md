# Quick 261029-ry7 — K95 clockwise source tracing

**Research date:** 2026-10-29
**Scope:** Offline source inspection. No AutoCAD/GUI/DWG operation or C:/h566 deployment.
**Origin:** Research agent returned inline findings; orchestrator recorded them here without claiming native verification.

## User intent

Replace K95/DAP's BO/inside-point workflow with a new multi-layer `Bo K95` input (Taluy, bottom, K98, shoulder and other actual perimeter layers). Trace from the first input line clockwise until one closed perimeter is formed. Do not change source geometry.

## Existing integration points

- `autolisp/actions/boundary.lsp`: `h566-op-bolopdap` calls `(cp-bo-run "DAP")`; DAP shares the outer operation lifecycle with CPDG/K98.
- `autolisp/functions/dap-jobs.lsp`: `cp-dap-jobs` currently derives a seed halfway between a Taluy hit and its actual bottom hit, per registered station/space. `cp-dap-pt` gathers pocket plus mandatory Taluy/bottom and one fixed peer extent.
- `autolisp/functions/geometry-boundary.lsp`: `cp-bo-try` invokes native `-BOUNDARY` using a boundary set and seed. `cp-ring` can invent closure and is NOT suitable for the new path.
- `autolisp/functions/boundary-records.lsp`: source gathering/filtering and station-local scope must remain authoritative.
- `autolisp/screens/pld.lsp`, `autolisp/hoang_566.dcl`: PLD layer inputs, operation buttons, captured-window operation routing.
- `autolisp/inputs/keys.lsp`, `autolisp/inputs/layers.lsp`, `autolisp/screens/snapshot.lsp`: existing multi-layer input, ordered append/deduplication, transactional cancellation, settings persistence. Reuse these, do not create a parallel config system.
- `scripts/check_kl_export.py`: existing offline evaluator/regressions for AutoLISP. `scripts/check_low_line.py` guards neighboring tools.

## Recommended implementation

A DAP-only read-only graph of exact straight segments; keep CPDG/K98's native-boundary paths intact. Reuse existing segment extraction, registration, same-space, captured-zone and output-retag helpers after inspecting their exact contracts.

1. Add `Bo K95` as an ordered multi-layer field. Layer names persist, entity names must not be persisted across drawings. Preserve pick order and cancellation semantics.
2. Establish the intended starting edge within the owning registered section and drawing space. Collect ONLY explicitly allowed source layers from the current captured zone and station bucket. Exclude outputs and invalid geometry. Do not expand scope recursively via peers/frames.
3. Node actual intersections and endpoint-on-segment contacts without extending, welding or snapping. Track edge-to-source provenance. Trace a simple closed cycle containing the start edge, and emit clockwise vertex order anchored on that edge. Reject missing closure, ambiguous topology, degenerate/self-crossing cycles, unsupported geometry and unbounded traversal.
4. Create a new output on `566_LOPDAP` only after validation. Preserve source entities and prior outputs. Adapt seed-based DAP acceptance checks; do not claim point containment proves a source-following perimeter.

No new dependency is needed. Bounding-box adjacency (`bc-proj`) and editable endpoint welding (`tb-weld`) are not topology solvers. Generic approximate curve sampling must not become quantity geometry. Existing strict segment readers appear appropriate for straight planar LINE/LWPOLYLINE/POLYLINE; unsupported arcs/bulges/fitted/3D sources require explicit rejection, not chord approximation. Exact supported types must be verified during implementation.

## Open interaction decision

The current PLD operation scans a window and processes multiple registered stations. The request's "first input line" could mean:

- Preserve batch/window execution, with the first layer in `Bo K95` selecting a start edge in each station; or
- Trace one perimeter anchored to the exact entity first picked, changing the operation into a single-section invocation.

Do not silently remove the existing batch capability. Clarify this with the user before finalizing the plan. Also preserve explicitly configured perimeter layers as the primary DAP input rather than keeping old Taluy/bottom role requirements as hidden mandatory inputs if that contradicts the new generalized field.

## Focused validation

Extend the existing offline harness, not a new test framework. Check clockwise/simple/closed output from a start edge, shuffled enumeration, reversed source directions, actual intersection contacts, gaps/branch ambiguity, unchanged inputs, and exclusion of neighboring sections/frames/other spaces. Prove the live DAP route does not call `_.-BOUNDARY`, while CPDG/K98 remain unchanged.

Old seed/pocket tests (`case_dap_complete_cell`, `case_dap_source_extent`, `case_dap_source_walls`, `case_dap_source_contact`, `case_dap_acceptance_run`, `case_dap_local_first_pass`) need classification: update live-route assertions, retain useful source-scope and geometry fixtures. In particular retain `case_dap_source_extent` as required by `docs/autolisp.md`; do not delete historical safeguards merely to make the new path pass.

Run:

```bash
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 scripts/check_low_line.py
```

Update `autolisp/README.md` and relevant `docs/autolisp.md` guidance for the new input and trace limits; preserve historical helper rules where those helpers remain. Update module manifest only if adding a module. Native acceptance remains manual, not implied by offline checks.

## Integrity constraints

Read-only source geometry; matched registration/source space; actual source-edge provenance; no generated caps, tolerance inflation or implicit gap closure; create only validated new output. Unknown ownership/space must fail closed. No deployment, host manipulation or source DWG save is authorized.
