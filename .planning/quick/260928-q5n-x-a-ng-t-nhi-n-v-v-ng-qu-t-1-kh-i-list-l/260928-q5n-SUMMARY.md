---
phase: 260928-q5n
plan: 01
subsystem: cad-gui
tags: [autolisp, gui, applload]

requires:
  - phase: 260928-mio
    provides: GUI line registry, ticks, and dialog in scratch/hoang_566.lsp
provides:
  - GUI seed drops Tự nhiên and Quét rows, keeps registered entities, and appends AoDuongCu
  - HTCU hatch lookup uses the AoDuongCu row, else the first HATCH on layer AoDuongCu in the window
  - Dialog path is findfile of the lisp sibling, findfile of the dcl name, or this product APPLOAD history
affects: [hoang_566.lsp GUI]

actuals:
  tokens: 3819
  tasks: 1
  commits: 1

tech-stack:
  added: []
  patterns:
    - "Dialog load walks findfile, then one product profile APPLOAD History, and load_dialog only the sibling dcl"

key-files:
  created: []
  modified:
    - scratch/hoang_566.lsp

key-decisions:
  - "gui-seed runs on every dialog open and filters rows in place instead of seeding only when the global is nil"
  - "The lowest FileN whose base is HOANG_566 and extension is .LSP wins; a missing sibling dcl returns nil and does not try a higher FileN"

patterns-established:
  - "No drive-letter path in the lisp; registry read is limited to vlax-product-key and CPROFILE"

requirements-completed: []

coverage:
  - id: D1
    description: "GUI list drops natural and scan rows, seeds AoDuongCu, points HTCU at that hatch, and finds hoang_566.dcl without a drive-letter path"
    verification:
      - kind: other
        ref: "PYTHONUTF8=1 uv run python -c (plan verify) on scratch/hoang_566.lsp"
        status: pass
    human_judgment: true
    rationale: "The byte check passed. The lisp was not APPLOADed and no drawing was opened, so the on-screen list was not seen."

duration: 6min
completed: 2026-09-28
status: complete
plan_head_before: 2b44b7e3a63a1d8c4ee9ef200f810b215565c1b3
---

# Phase 260928-q5n Plan 01: Drop natural and scan rows, add AoDuongCu, find the lisp Summary

**GUI seed drops Tự nhiên and Quét rows, appends AoDuongCu, and the dialog is found without a hardcoded path.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-09-28T12:06:36Z
- **Completed:** 2026-09-28T12:12:16Z
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments

- On every dialog open, rows named Tự nhiên, labels matching Quét*, and two-point zone values are dropped. Kept entities stay. Missing AoDuongCu is appended. No new Quét row is created.
- gui-hatch uses the registered AoDuongCu entity when it is a HATCH, otherwise the first HATCH on layer AoDuongCu inside *GUI-WIN*.
- gui-path tries the lisp sibling, then findfile of hoang_566.dcl, then this product profile APPLOAD history. The lisp has no drive-letter path.

## Task Commits

1. **Task 1: Drop natural and scan rows, add AoDuongCu, find the lisp** - `66d6357` (feat)

**Plan metadata:** skipped (summary not committed)

## Files Created/Modified

- `scratch/hoang_566.lsp` - GUI seed, hatch lookup, and dialog path. Bytes before the GUI banner were not rewritten.

## Decisions Made

None - followed plan as specified.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

APPLOAD of scratch/hoang_566.lsp in a drawing the user opened, then GUI, is still a manual check. This run did not load the lisp and did not open a drawing.

## Self-Check: PASSED

- FOUND: scratch/hoang_566.lsp
- FOUND: 66d6357
- Verify printed ok. Prefix SHA256 913d83e5a0f93c3997383b7ea65979af4573a412ebd76f22c442f1948d2a7645. No CR bytes.
