---
phase: quick-261029-ry7
plan: "01"
status: complete
started: 2026-10-29
completed: 2026-10-30
subsystem: autolisp
tags: [k95, dap, clockwise, source-topology, batch]
requires: []
provides:
  - Ordered Bo K95 layer input with independent per-station anchoring
  - Read-only straight-source noding and clockwise face tracing
  - Captured-window batch processing without DAP seed or native BOUNDARY
  - Actual-Lisp offline GUI, topology and output-integrity regressions
affects: [autolisp]
tech-stack:
  added: []
  patterns: [station-local source graph, bounded half-edge traversal]
key-files:
  created:
    - autolisp/functions/dap-trace.lsp
  modified:
    - autolisp/actions/boundary.lsp
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - autolisp/inputs/keys.lsp
    - autolisp/screens/pld.lsp
    - scripts/check_kl_export.py
    - autolisp/README.md
    - docs/autolisp.md
key-decisions:
  - User confirmed retaining captured-window batch processing; the first configured layer supplies each station's start geometry, not one globally persisted picked entity.
  - Bo K95 is the primary live DAP input, with no hidden Taluy/bottom role-list dependency and no automatic migration of legacy role lists.
  - Use one DAP-only exact straight-segment graph; keep CPDG/K98 native paths unchanged.
  - Refuse real gaps, unsupported/ambiguous geometry and unknown cleanup ownership rather than invent or repair source edges.
requirements-completed: [QUICK-261029-ry7]
native_acceptance: pending
host_access_performed: false
deployed: false
---

# Quick 261029-ry7: Bo K95 clockwise source tracing

**Implemented and verified offline. Native AutoCAD acceptance remains pending; no deployment or host/DWG access was performed.**

## Delivered

- Added `Bo K95` to the PLD page using the existing multi-layer list and settings persistence. Pick order, case-insensitive deduplication, cancellation, remove/clear rollback and restart persistence are retained.
- Kept the existing captured-window batch operation. Each registered station uses its own first-layer source geometry and known drawing space; no globally persisted entity anchor or additional inside-point prompt is used.
- Routed live DAP around the old seed, pocket, zoom and `BOUNDARY` path. Taluy/Đáy đắp settings remain available to their existing consumers but are not required by live DAP.
- Added one `dap-trace.lsp` module (393 lines), with real intersection/T-contact/collinear-overlap noding, merged source provenance, graph-only dangling-tail removal, bounded clockwise face walking and explicit ambiguity/hole/gap refusal.
- Create only new closed clockwise `566_LOPDAP` polylines in ACI 3. Readback must preserve the validated vertex order, plane, layer, colour and space. Equivalent prior rings are retained without duplication. Failed or extra-entity creation is not treated as proof of cleanup ownership.
- No sources or previous results are modified. CPDG/K98 behavior and the required historical `case_dap_source_extent` helper fixture remain covered.

## Task commits

| Task | RED | GREEN |
|---|---|---|
| 1 — real DAP source-ring entry and output lifecycle | `c779c56` | `0698a96` |
| 2 — ordered Bo K95 settings and captured-window batch | `b514edd` | `70020fc` |
| 3 — exact topology, refusal/integrity and final regression | `70e63d6` | `ecd36c4` |

All commits are local on `v1.4`; nothing was pushed.

## Verification actually run

All final commands exited **0**:

```text
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 scripts/check_low_line.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only
git diff --check
```

Observed PASS evidence:

- Actual parsed Lisp public DAP entry emitted a clockwise source-supported ring, first-layer anchored, without native BOUNDARY or a seed prompt; an equivalent rerun emitted no duplicate.
- Actual GUI callbacks/settings round-tripped ordered layer names and ran independent registered station graphs in one captured selection, including enumeration reversal, gap continuation and foreign-space/frame exclusion.
- T contacts, transverse intersections, near-end intersections, overlaps/duplicates, repeated/disconnected anchors, dangling tails and survey translation passed the actual-Lisp topology checks. A real `5e-7` gap was not snapped closed; a separate `5e-7` elevation was not flattened onto the anchor plane.
- Missing first-layer geometry, bulged sources, competing faces, holes and protected result/marker layers refused. Provenance remained tied to original straight source intervals.
- Output creation failure, missing readback flags, incorrect colour, unacknowledged creation and failed owned cleanup preserved source/prior snapshots and returned safe failure statuses.
- CPDG/K98, source-extent, low-line and loader/layout regression checks passed: **45 modules, 528 depth-zero defuns, 14 startup forms**. The new module is within the existing 400-line gate.

These are bounded offline AutoLISP evaluations with synthetic native-shaped host primitives, not native CAD verification.

## Execution deviations and resolved failures

1. Research returned findings inline rather than creating its artifact; the orchestrator recorded the findings and then captured the user's batch decision before planning.
2. Worktree base-check returned `fork-ref-unknown` because `origin/HEAD` is unresolved; execution degraded through the GSD isolation gate to sequential work on `v1.4`, without changing global settings.
3. Executor stopped before task 3 GREEN. At handoff, the full suite failed in its historical GUI fixture with `TypeError: unsupported operand type(s) for &: 'NoneType' and 'int'`, and the new module exceeded the 400-line gate by three lines. The orchestrator completed the task.
4. The GUI fixture still registered a Python endpoint stub while the newly loaded real Lisp endpoint took precedence. Removing only that endpoint from the helper dispatch table restored the intended routing-only fixture; production UNDO validation was not weakened.
5. Reused atomic-edge insertion for raw-edge insertion rather than keeping duplicate graph code. Added missing local bindings, exact plane/source checks and owned-output/readback guards, with focused regressions. Final module size is 393 lines; all final checks passed.
6. Obsolete live-DAP assertions about generated seeds/native requests/views were adapted to the new actual tracing route. Direct legacy helper/source-extent/coverage/cleanup checks and non-DAP regressions remain.

No plan-checker, cross-AI review or separate verifier was requested by `--research`; none was claimed. No new dependencies were installed.

## Limitations and manual follow-up

- Only supported straight planar LINE/LWPOLYLINE/POLYLINE source paths are accepted; arcs, bulges, fitted/3D/nonplanar or numerically indeterminate inputs are refused, not approximated.
- Face graphs with holes or competing bounded faces for one connected first-layer anchor component are refused. Dense-section pairwise noding is quadratic; no spatial-index dependency was added.
- The existing operation still needs registered stations, the shared radius and a valid captured window. Legacy settings do not silently configure Bo K95.
- No files were copied to `C:/h566`; no AutoCAD/GUI/DWG/Excel/MCP action or source save occurred. The user must later run native UAT on a disposable drawing copy and explicitly report acceptance. Offline PASS does not approve that checkpoint.
