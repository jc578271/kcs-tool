---
phase: 261018-jm4
plan: 01
type: summary
status: complete
subsystem: autolisp
tags: [h566, cpdg, dcl, autolisp, layers]
files_modified:
  - autolisp/hoang_566.dcl
  - autolisp/hoang_566.lsp
requirements: []
decisions:
  - "CPDG registers natural ground plus separate U LDXKC and U TC source-layer lists, displayed comma-separated"
  - "Scan actual open U polylines per role and use their own box centers; no tim input or tim-based translation"
  - "Pass the role target through the existing boundary path: 566_CPDG_LDXKC or 566_CPDG_TC"
  - "Empty roles never reach bc-gather; no eligible jobs means no output layers, undo group or trim"
  - "Validate source/output/stash layers first; create layers inside undo and restore system variables on every normal exit"
metrics:
  tasks: 1
  files: 2
  lines_added: 358
  lines_removed: 306
commits: 2
plan_head_before: 9ffaad0d5e86c1fb37baa6d442c1d01b1bdbb569
plan_head_after: f28bb6a2d0706c0d264ccbf14f7850d6d67e893f
---

# Quick task 261018-jm4: CPDG scans U layers without a centerline

Source implementation and offline verification complete. AutoCAD GUI/geometry acceptance remains manual and unperformed.

## Source commits

- `3243e20` — register and scan U source layers per role; remove the tim dependency; split output layers.
- `f28bb6a` — restore system variables in the shared normal-exit path, including failed output-layer creation and rollback.

Only `autolisp/hoang_566.lsp` and `autolisp/hoang_566.dcl` changed in these source commits. No push.

## Behavior

- CPDG rows are `Đường tự nhiên`, `U LDXKC`, `U TC`. Ground remains one representative entity. The U lists contain layer-name strings in `*CPDG-LDX*` and `*CPDG-TC*`, not handles. Status joins them with commas.
- Double-click a U row and pick a sample object to register its group-8 layer. Selecting a stored layer removes it; comparison is case-insensitive. INSERT, missing-layer and frozen/locked samples are refused. Old tim/U-object state and the four obsolete U-object helpers are removed.
- Standalone CPDG asks for ground and separate layer-sample loops for LDXKC and TC. GUI Run uses its registered inputs, then asks for the window. Neither path asks for a tim. One role may be empty; both empty stop.
- `cp-role-items` guards an empty list before `bc-gather` (where nil otherwise means all layers), takes its full `cadr` collection, then postfilters exact source-layer membership, open LWPOLYLINE/POLYLINE, nonflat `cp-u-pt` and center inside the window.
- Each role runs `bc-cells` separately. Jobs carry `(output-layer source-layers cell)`, with the existing 2000-cell ceiling shared across both roles. `cp-cell-pts` uses `cp-role-pts` on the actual cell records: no sample-center propagation or tim translation.
- The existing pocket, ground trim, boundary, stash/restore and undo mechanisms remain. Walls come from that role's scanned curves; ground is added by `cp-bo-set`. `cp-bo-one` and `cp-bo-try` receive the target name explicitly.
- New outlines go to `566_CPDG_LDXKC` or `566_CPDG_TC`. Only a hit on the same target skips its cell; one role does not suppress the other. Legacy `566_CPDG` is neither a new output nor a whole-cell skip condition.
- Preflight rejects ground/U overlap, overlap between the two U role lists, reserved output/stash source names, missing/frozen/locked sources and existing frozen/locked targets/stash. No eligible jobs means no layer creation, undo group or trim. Target/stash creation happens inside undo, is checked, and failure rolls back before trimming.
- `cp-gui-run` still calls `c:CPDG` directly. The existing error handler is unchanged. Normal exits now all restore OSMODE, CMDECHO, TRIMEXTENDMODE when available, and CLAYER, including layer-creation failure.
- PLD functions and `kcs_gui` are unchanged relative to `9ffaad0`. The only DCL change is CPDG Status width 22 -> 36.
- The pure load-time `cp-gui-demo` retains comma-format checks and tests actual LDX/TC centers in separated sections, case-insensitive selection, and exclusion of TIM, flat and unrelated records. It was not executed in a Lisp host.
- Legacy `cp-shift`, `cp-tim-in` and `cp-hit-lays` definitions remain; active `c:CPDG` does not call them. `cp-fix-demo` still uses `cp-shift`.

## Offline verification actually run

Executor checks and independent orchestrator checks used Windows Python via uv, without AutoCAD:

- String/comment-aware Lisp-parenthesis and DCL-brace checks passed; no early/mismatched closers or unterminated strings.
- Exactly one UTF-8 BOM per source, CRLF throughout, no bare LF; no reserved T parameters/locals.
- Parsed top-level function comparison against `9ffaad0`: exactly 10 changed, 7 added and 4 removed functions. All other functions, including PLD and shared geometry not explicitly parameterized for role outputs, are unchanged. `kcs_gui` is identical; the DCL diff is exactly the one width change.
- Source-routing checks passed for layer-name display, empty-role guard, full/exact eligible-U filtering, per-cell centers, separate targets, absence of active tim calls, no-job/undo/layer-creation ordering and common normal-exit restoration.
- Direct GUI-to-command routing and the original error-handler body are unchanged.
- The executor's plan acceptance probe printed `ok`. `git diff --check` passed for the final source diff.
- Independent final outputs began `PASS: string/comment-aware Lisp/DCL structure` and `PASS: layer names instead of handles`.

Some ad-hoc check-harness attempts failed before the corrected checks passed: shell `unexpected EOF while looking for matching` quote errors, Python `SyntaxError: unterminated string literal` from escaped-backslash transport, and `AssertionError: error handler changed` because the check accidentally included the removed filter assignment after the handler. The corrected comparison isolated the handler and passed. These were verification-harness failures, not AutoCAD execution results.

## Manual host checks still pending

No APPLOAD, GUI automation, CAD MCP, DWG open/save, trim/boundary runtime test, undo runtime test, or deployment to `C:/h566` was performed. No checkpoint was auto-approved.

On a new work-copy drawing, manually verify:

1. Register ground, one or more U LDXKC layers and U TC layers; Status shows names separated by commas and repeat-pick removal works.
2. Run without a tim prompt; verify each section uses its own U and results are split onto the two role layers.
3. Leave one role empty, then try a region with no eligible U; ensure there is no all-layer scan or unwanted geometry/layer change.
4. Existing output for one role does not block the other; invalid or locked inputs stop safely.
5. One U undoes the operation; PLD registration/toggles/scanning still work.

The DCL loader prioritizes `C:/h566/hoang_566.dcl`. Update matching installed LSP and DCL together before manually reloading. Do not save changes over the source DWG.

## Deviations

Independent verification found that the new layer-creation-failure branch rolled back geometry but bypassed normal system-variable restoration. The small follow-up commit moved restoration to the shared normal-exit footer. No second geometry algorithm, dependency, host operation, permission change, ROADMAP edit or unrelated source change was added. The pre-existing untracked `261018-hws` quick directory was left untouched.

## Workspace notes

The generated `.gsd/dispatch-isolation-sentinel.json` timestamp remains modified and uncommitted. Permission denied an attempted restore; no alternate cleanup was attempted. The unrelated pre-existing `261018-hws` planning directory remains untracked and untouched. Neither is included in this task's commits.

## Known Stubs

None.
