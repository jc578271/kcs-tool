---
phase: quick-261021-vj5
plan: "01"
subsystem: autolisp-gui
tags: [autolisp, dcl, gui, layer-clear, offline-check]
requires: []
provides:
  - "Per-field Xóa for Lý trình and Dóng TK"
  - "Hidden natural-ground GUI row with saved-state compatibility"
  - "Selected-item removal in the shared layer popup"
  - "Inline Tính button beside the KL input"
affects:
  - autolisp/hoang_566.dcl
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
tech-stack:
  added: []
  patterns: ["existing gui-request dispatch", "existing snapshot rollback", "existing bounded host evaluator"]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.dcl
    - autolisp/hoang_566.lsp
    - scripts/check_kl_export.py
decisions:
  - "Remove by selected list index, not by layer name, so duplicate legacy names lose exactly one entry."
  - "Reuse gui-clear-field for an emptied popup list so explicit-nil persistence and rollback stay single-sourced."
  - "Keep Đường tự nhiên in gui-common-keys and snapshot validation; only its DCL row, fill and action are retired."
metrics:
  duration: "~4.5 min execution (planning excluded)"
  completed: 2026-10-21
status: complete
---

# Quick 261021-vj5: AutoLISP GUI layer-clear buttons and inline Tính Summary

Removed the natural-ground GUI input, added field-only Xóa buttons, selected-item popup removal, and moved Tính into the KL row. Required KL and low-line offline checks pass; the pre-existing CPDG checker failure is recorded below. No host tooling ran and nothing was committed.

## Tasks

1. **Clear Lý trình end to end** — added `c_lytrinh` (DCL row after `f_lytrinh`), a literal `field-clear` request, a `c:H566` branch whitelisted to Lý trình/Dóng TK, and repaired `gui-clear-field` to snapshot/restore `*GUI-LAY*`, `*GUI-ROWS*` and `*CPDG-OFF*` on a failed save.
2. **Complete single-layer controls, hide natural ground, align Tính** — added `c_dong`; removed the `kcs_gui` natural-ground row, its `gui-actions` callback and `gui-fill` tile write; moved `run` into the `f_kl` row and removed it from the footer. Saved-key support is unchanged.
3. **Selected-item popup removal** — `layers_gui` rows are now `remove`–`add` then `clear`–`close`; `gui-lay-show` initializes the list unselected, captures `get_tile "layers"` in a declared local before `done_dialog 3`, and returns `(code selection)`. `gui-lay-loop` validates a canonical non-negative index, removes one position in order, persists via the existing helpers, restores on failure, and falls back to `gui-clear-field` when the list empties.

## Changes

- `autolisp/hoang_566.dcl`: new `c_lytrinh`, `c_dong`, popup `remove`; natural-ground row deleted; `run` moved into the KL row; popup split into two rows.
- `autolisp/hoang_566.lsp`: `gui-fill`, `gui-actions`, `station-gui-actions`, `gui-clear-field`, `gui-lay-show`, `gui-lay-loop`, `c:H566` dispatch. No calculation, geometry, CSV, calibration or approval-gate defun was touched.
- `scripts/check_kl_export.py`: focused GUI-edit regression block reusing `drawing_host`, real callbacks, real state/snapshot defuns; script steps may now set a list tile before a callback; `gui-lay-show` registered through the existing in-place `global_defun`; structural row-membership assertions; updated `gui-fill` expectations.

## Verification

Executed from `D:/cty566/kcs-tool`:

```
uv run --no-sync python -X utf8 scripts/check_kl_export.py
PASS: ... (exit 0)
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run and no drawing or live entity was read

uv run --no-sync python -X utf8 scripts/check_low_line.py
PASS: real low-line defuns: ... (exit 0)

git diff --check HEAD   (exit 0)
```

RED before source edits: the new checker failed with
`FAIL: {'v_tunhien': 'HT', 'f_noinet': '', 'f_k98': ''}` (old `gui-fill` still wrote the hidden tile).

UTF-8 BOM and CRLF-only bytes preserved in both AutoLISP artifacts (LSP 7175 LF / 7175 CRLF, DCL 306/306); the checker asserts this on every run.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Single-form callback for the remove tile**
- **Found during:** Task 3
- **Issue:** The bounded host reader accepts one form per action string; the first draft used two forms and failed with `more than one form`.
- **Fix:** Wrapped the capture and `done_dialog` in one literal `progn`, which also matches a single native expression.
- **Files modified:** `autolisp/hoang_566.lsp`
- **Commit:** none (edits intentionally uncommitted)

**2. [Rule 3 - Blocking] `dcl_rows` placed at module scope**
- **Found during:** Task 2
- **Issue:** `main()` already binds a local named `re`, so a row helper defined inside `main` could not use the module's `re`.
- **Fix:** Moved `dcl_rows` next to `dcl_controls` at module scope.
- **Files modified:** `scripts/check_kl_export.py`
- **Commit:** none (edits intentionally uncommitted)

## Limitations

- Existing unrelated baseline: `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` exits 1 with `FAIL: missing defuns: cp-gui-seed, cp-gui-rows`. Not repaired, as planned.
- Manual native UI smoke testing is pending: all three pages, both Xóa buttons, popup row layout and selected-item removal, inline Tính placement, and ordinary keyboard/cancel behavior. Any host-touching step needs fresh user permission.
- No AutoCAD launch, APPLOAD, GUI automation, DWG access, package install, staging, commit or push was performed.
