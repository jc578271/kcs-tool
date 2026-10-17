---
phase: 261017-nlx
plan: 01
subsystem: autolisp
tags: [autolisp, cpdg, trim, boundary]

requires: []
provides:
  - "c:CPDG appended to autolisp/hoang_566.lsp"
affects: []

actuals:
  tokens: 7194
  tasks: 1
  commits: 1

tech-stack:
  added: []
  patterns:
    - "even-odd interior test, trim in place, then command-line boundary"

key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp

key-decisions:
  - "Trim the picked natural-ground curves in place so the boundary command does not still see the original crossing the region"
  - "Skip any cell that already contains a curve on layer 566_CPDG"

patterns-established: []

requirements-completed: []

coverage:
  - id: D1
    description: "c:CPDG is appended, the first 119121 bytes are unchanged, and the static check prints ok"
    verification:
      - kind: other
        ref: "uv run python -c plan <automated> check"
        status: pass
    human_judgment: false

duration: 20min
completed: 2026-10-17
status: complete
---

# Phase 261017-nlx Plan 01: CPDG Summary

**c:CPDG trims natural ground inside each TC and LDXKC cell, then draws two outlines on layer 566_CPDG, without changing the existing lisp bytes.**

## What changed

- Appended `cp-inside`, `cp-inside-demo`, `cp-curve-segs`, `cp-seed`, `cp-lay`, and `c:CPDG` to `autolisp/hoang_566.lsp`.
- The command learns the ground layer from one pick and the TC and LDXKC layers from two selection sets, windows the sections, trims open ground curves whose span midpoint is inside the current set, then runs `_.-BOUNDARY` once per set.
- Cells that already contain layer `566_CPDG` are left alone. One undo group wraps the trims and the new outlines. The command does not save or open a drawing.

## Verification

The plan python check printed `ok`. The lisp was not loaded and no drawing was opened.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Close a hung command before ending the undo group**
- **Found during:** Task 1
- **Issue:** `_.UNDO` `_End` cannot run while `CMDACTIVE` is still set, so one later `U` would not cover the group.
- **Fix:** After the cell walk, if a command is still active, send one nil, then `_.LAYERP` if isolate is still set, then `_.UNDO` `_End`. Do not send `_.U` on that path. The walk itself still does not send nil.
- **Files modified:** `autolisp/hoang_566.lsp`
- **Commit:** bb04fce

## Self-Check: PASSED

- FOUND: autolisp/hoang_566.lsp
- FOUND: bb04fce
