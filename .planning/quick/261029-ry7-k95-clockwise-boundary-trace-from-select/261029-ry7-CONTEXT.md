# Quick 261029-ry7 — User decisions

## Requested behavior

New ordered multi-layer `Bo K95` input, for the real K95 perimeter source layers (Taluy, bottom, K98, shoulder, etc.). Replace the live K95/DAP BO/seed algorithm with tracing actual source geometry, beginning on the first input layer and following clockwise until a closed perimeter is formed.

## Confirmed interaction

On 2026-10-29 the user answered:

> Giữ chạy hàng loạt (Recommended)

The question distinguished keeping the existing window/batch processing from tracing just the exact first-picked entity. The selected option means:

- Keep the existing captured-window multi-station operation.
- The FIRST layer selected in `Bo K95` is the start layer.
- In each registered section, use its corresponding source line on that first layer as the start edge, then trace clockwise.
- Do not change this into a single-entity/single-station operation or ask for a new inside-point/BO seed.

## Implementation constraints

- Use ordered layer names as the primary DAP perimeter input; do not persist entity handles as the per-drawing anchor.
- Reuse GUI multi-layer settings and preserve their accepted order, deduplication and cancellation semantics.
- Keep registration, captured-window and same-space scope. Never pull another station or an arbitrary print frame into a trace.
- Preserve CPDG/K98 behavior and all source entities. New output only after a valid simple closed clockwise cycle; no fabricated edges, snapping or enlarged tolerances.
- Source-only/offline implementation and tests. No AutoCAD/DWG/GUI manipulation, deployment to C:/h566, or host checkpoint auto-approval.
- Read `docs/autolisp.md` before AutoLISP changes. Preserve its existing helper-specific safety checks where those helpers remain.
