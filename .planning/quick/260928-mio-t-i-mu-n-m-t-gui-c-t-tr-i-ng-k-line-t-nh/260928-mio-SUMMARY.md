---
phase: 260928-mio-gui
plan: 01
subsystem: cad-autolisp
tags: [autolisp, dcl, gui, line-registry]

requires:
  - phase: 260928-mio
    provides: "scratch/hoang_566.lsp ending at c:K98GIUA, prefix sha256 f602a529efad17a3d5dc31f486778d6ff9ec2d0c6b607b474a75ba16cf3c3726"
provides:
  - "c:GUI appended to scratch/hoang_566.lsp"
  - "scratch/hoang_566.dcl dialog kcs_gui"
affects: [later command that binds *GUI-ROWS* and *GUI-TICK* to geometry]

actuals:
  tokens: 1265
  tasks: 1
  commits: 1

plan_head_before: b1aacd3319bab099c767a0eb4a81cc4df70b2fef

tech-stack:
  added: []
  patterns:
    - "DCL path is findfile of hoang_566.lsp plus /hoang_566.dcl"
    - "Dialog state stays in *GUI-ROWS* and *GUI-TICK*"

key-files:
  created:
    - scratch/hoang_566.dcl
  modified:
    - scratch/hoang_566.lsp

key-decisions:
  - "Action strings are constants built with chr 40 and chr 41. The picked ename is stored on the row and is never concatenated into an action."
  - "Đóng and Thêm quét call gui-save before done_dialog. Esc uses is_cancel and does not read the tiles."

patterns-established:
  - "Pattern: one dialog, list_box lines, five toggles, spacer, Đóng, Thêm quét. No default button and no action attribute in the DCL."

requirements-completed: []

coverage:
  - id: D1
    description: "c:GUI and hoang_566.dcl match the byte contract: prefix unchanged, seed labels, five off ticks, Đóng and Thêm quét, no drawing commands."
    verification:
      - kind: other
        ref: "uv run python -c plan verify one-liner (scratch/hoang_566.lsp prefix sha256 and dialog shape)"
        status: pass
    human_judgment: false
  - id: D2
    description: "APPLOAD scratch/hoang_566.lsp and run GUI in a drawing the user opened. Left list is the four seeds. Right ticks start off. Đóng draws nothing. Thêm quét appends Quét 1."
    verification: []
    human_judgment: true
    rationale: "The plan forbids APPLOAD and forbids opening a drawing. On-screen dialog behavior is for the user."

duration: 18min
completed: 2026-09-28
status: complete
---

# Phase 260928-mio Plan 01: GUI dialog for line registry and ticks Summary

**`c:GUI` opens one dialog: four seed lines on the left, five off ticks on the right, Đóng keeps that state and draws nothing, Thêm quét appends one picked entity.**

## Performance

- **Duration:** 18 min
- **Started:** 2026-09-28T09:30:00Z
- **Completed:** 2026-09-28T09:48:22Z
- **Tasks:** 1
- **Files modified:** 2

## Accomplishments

- Appended `c:GUI` after `c:K98GIUA`. The first 82394 bytes are unchanged (sha256 `f602a529efad17a3d5dc31f486778d6ff9ec2d0c6b607b474a75ba16cf3c3726`). Both files are UTF-8 with BOM and LF only.
- Added `scratch/hoang_566.dcl` (`kcs_gui`): list `lines`, toggles TRIMBUN, K98BIEN, HTCU, BOCAT, K98GIUA, then spacer, Đóng (`is_cancel`), Thêm quét. No default button and no action attribute.
- Seed rows are Tự nhiên, Vết bùn, Đánh cấp, K98. Ticks start as `"0"`. Both live in `*GUI-ROWS*` and `*GUI-TICK*`. The first extra row is Quét 1.

## Task Commits

1. **Task 1: Add the GUI dialog and c:GUI** - `3291e16` (feat)

**Plan metadata:** skipped (docs not committed, per task constraint)

## Files Created/Modified

- `scratch/hoang_566.dcl` - One dialog, two columns, Đóng and Thêm quét
- `scratch/hoang_566.lsp` - `c:GUI` and the gui-* helpers appended after the existing commands

## Decisions Made

- Followed the plan's action-string shape: `(gui-save)` on a tick, `(gui-save)(done_dialog 0)` on Đóng, `(gui-save)(done_dialog 2)` on Thêm quét. Parentheses come from `chr`, so no source string contains a parenthesis.
- The picked entity is the car of one `entsel`, stored as an ename on the new row. Nothing is drawn, opened, or saved.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None. Git warned that a later checkout may turn LF into CRLF (`core.autocrlf`). The committed blobs and the working tree are still BOM + LF, with no CR byte.

## User Setup Required

None - no external service configuration required.

APPLOAD `scratch/hoang_566.lsp` in a drawing you opened yourself, then run `GUI`. This task did not load the lisp and did not open a drawing.

## Next Phase Readiness

- The registry and the ticks are visible and stay in memory across Đóng.
- A later command still has to bind `*GUI-ROWS*` and `*GUI-TICK*` to geometry. This command does not call TRIMBUN, K98BIEN, HTCU, BOCAT, or K98GIUA.

## Known Stubs

None. Unbound globals are the specified behavior, not a placeholder.

---
*Phase: 260928-mio-gui*
*Completed: 2026-09-28*

## Self-Check: PASSED

- FOUND: scratch/hoang_566.lsp
- FOUND: scratch/hoang_566.dcl
- FOUND: 3291e16
