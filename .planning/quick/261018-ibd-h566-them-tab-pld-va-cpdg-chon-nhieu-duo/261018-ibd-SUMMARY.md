---
phase: 261018-ibd
plan: 01
type: summary
status: complete
subsystem: autolisp
tags: [h566, cpdg, pld, dcl, autolisp]
files_modified:
  - autolisp/hoang_566.dcl
  - autolisp/hoang_566.lsp
requirements: []
metrics:
  tasks: 1
  files: 2
  lines_added: 257
  lines_removed: 32
commits: 2
plan_head_before: df3a719760fbc9cf3e81bb9443ce3bd9faf86d2e
plan_head_after: 7b8966500a081968320e0bcd9105e530cf2f1579
---

# Quick task 261018-ibd: PLD/CPDG pages for H566

Source implementation and offline verification complete. Real AutoCAD GUI/geometry acceptance remains unperformed and manual.

## Source commits

- `5299c7e` — add PLD/CPDG navigation, registration and shared U validation.
- `7b89665` — reuse the original dialog loader and preserve the CPDG error/undo cleanup path.

Only `autolisp/hoang_566.dcl` and `autolisp/hoang_566.lsp` changed in these source commits. No push.

## Behavior

- H566 opens PLD first. The old line registry, four toggles, layer memory, Close and scan action remain. PLD saves its toggles before switching tabs.
- PLD / CPDG buttons switch two native DCL definitions through the same `gui-show` loader and H566 loop. The active page button is disabled; no GUI dependency was added.
- CPDG keeps separate `*CPDG-TIM*`, `*CPDG-GND*` and `*CPDG-ULIST*` registrations, without writing PLD's `*GUI-ROWS*` or `*GUI-LAY*`.
- Tim tuyến and Đường tự nhiên are single representative objects, preserving CPDG's existing layer-based input contract. Their Status is the selected layer.
- Nét chữ U accepts repeated picks until Enter. Multiple distinct open polylines appear as comma-separated handles, such as `1A2F,1A30`. Picking a registered object again removes it, even if it has since become invalid, with a removal message.
- `cp-u-test` shares the existing block/type/closed/degenerate-box validation and `cp-u-pt` center between standalone `cp-ask-pts` and GUI registration/run.
- Run feeds registrations to the existing `c:CPDG` and then asks for the existing window. Missing registrations stop instead of falling back to interactive registration prompts. Deleted objects are not used as live inputs.
- Standalone CPDG still asks for tim, natural ground, U objects and window. Geometry/trim/boundary routines and PLD drawing commands were not changed.
- `cp-gui-run` calls `c:CPDG` directly: a catch-all around the command would suppress its own error handler and risk skipping undo/layer/system-variable restoration. GUI execution state is cleared on normal completion and in the existing error handler.
- `cp-gui-demo` is the small persistent, load-time comma-format self-check for empty, single and multiple identifiers. It was not evaluated in this session.

## Offline verification actually run

Final command used `PYTHONUTF8=1 uv run python` with a standard-library, comment/string-aware tokenizer:

- Lisp parentheses and DCL braces balance; Lisp definitions are top-level.
- Each source has exactly one UTF-8 BOM and CRLF, with no bare LF.
- Both dialog definitions and navigation/registration/action keys exist; PLD still has exactly four toggles.
- Both pages share one `load_dialog` path.
- GUI calls existing CPDG directly and does not swallow its cleanup errors.
- Standalone and GUI U inputs link to the shared validator.
- Comparing parsed definitions against `df3a719` confirms every pre-existing function except `gui-actions`, `gui-show`, `c:H566`, `cp-ask-pts` and `c:CPDG` remains unchanged. Thus geometry functions and PLD drawing commands are preserved.
- `git diff --check` passed.

Final result: `PASS: Lisp/DCL structure, shared dialog loading and CPDG cleanup routing, shared U validation, unchanged geometry/PLD commands, UTF-8 BOM and CRLF.`

The first two ad-hoc validation scripts failed in the check harness, not in drawing code: a regex compile error (`missing ), unterminated subpattern`) and a DCL-semicolon tokenizer error (`invalid token`). The corrected character tokenizer above passed. No host acceptance is inferred from structural checks.

## Manual host checks still pending

Not performed: APPLOAD, GUI inspection, DWG access, trim/bo execution, undo testing or deployment to `C:/h566`.

On a work-copy drawing, the user can verify:

1. PLD opens first and registrations/toggles survive switching pages.
2. CPDG registers tim, ground and several U objects; comma display and repeat-pick removal work.
3. Missing/invalid inputs stop safely; Run asks only for the window.
4. Standalone CPDG keeps the original prompts; one U undoes the resulting operation.

The loader prioritizes `C:/h566/hoang_566.dcl`. If that install directory is used, update both the LSP and DCL together before reloading. Do not save the source drawing.

## Deviations

The orchestrator simplified the initial generated plan: removed brittle hash/string contracts, reused U validation instead of duplicating it, and restored the quick workflow's source-commit policy. The implementation follow-up removed a duplicate dialog loader and the error-swallowing wrapper. No drawing host, package installation, permissions change, ROADMAP update or unrelated source edit occurred.
