---
phase: 261019-eir
plan: 01
status: complete
subsystem: autolisp
tags: [h566, cpdg, ly-trinh, csv, offline-checker]
commits: 2
plan_head_before: b327880
plan_head_after: 0f5f2d4
key-files:
  created: []
  modified:
    - autolisp/hoang_566.dcl
    - autolisp/hoang_566.lsp
    - scripts/check_cpdg_boundary.py
metrics:
  tasks: 2
  files: 3
  commits: 2
---

# Quick Task 261019-eir: Ly Trinh tab in H566

Adds a third H566 tab, Ly Trinh, that picks one station-text layer, one dóng
layer, and a list of KL layers, then writes the same read-only CSV CPDGX
already writes. The tab never scans and never draws. `c:CPDG` and its two
source rows are unchanged.

## What changed

- `autolisp/hoang_566.dcl`: `kcs_gui` and `cpdg_gui` gain an enabled `tab_lt`
  button; new `lt_gui` dialog with the three tab buttons (only `tab_lt`
  disabled), Mục/Status columns, stat width 36, Đóng, and `run` labelled
  Tính.
- `autolisp/hoang_566.lsp`:
  - new page token `lt`, `*LT-TEXT*`, `*LT-DONG*`, `*LT-KL*`, `*LT-PICK*`;
  - `lt-gui-seed`, `lt-gui-rows`, `lt-gui-stat`, `lt-gui-fill`,
    `lt-gui-arm`, `lt-gui-actions`, `lt-gui-bind`, `lt-gui-run`;
  - every tab tile now stores `*GUI-PAGE*` from a literal; the rc 4 pld/cpdg
    flip is gone;
  - `gui-show` opens `kcs_gui`, `cpdg_gui`, or `lt_gui`;
  - the CPDGX CSV body moved into `cpg-export tlay dlay klays`; the new
    `c:CPDGX` keeps its two prompts, their nil stops, and one call passing
    the two default result layers;
  - `cpg-safe-lay` refuses a KL name containing the separator, a quote, or a
    newline, or starting with `=`, `+`, `-`, or `@`, before `getfiled`;
  - one `cpg-intervals` call per KL layer with `(metres area nil)`; a missing
    area stays blank and the unused volume stays nil.
- `scripts/check_cpdg_boundary.py`: locks the page token, the dialog split,
  the three disabled-tab flags, the lt row labels, the bind loop, the
  read-only export tokens, `cpg-safe-lay` behaviour, and the single-KL pair
  interval.

## Verification

- Task 1 red run: checker failed with `member page lt` before the sources
  changed (`red ok`).
- Task 2 green run:
  `PYTHONUTF8=1 uv run python scripts/check_cpdg_boundary.py` exits 0 with
  the PASS line including the Ly Trinh clause.
- `uv run ruff check scripts/check_cpdg_boundary.py` and
  `uv run ruff format --check scripts/check_cpdg_boundary.py` both pass.
- Both autolisp files keep exactly one UTF-8 BOM and CRLF line endings.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Checker literal assumed a literal `(setq` in the action string**
- **Found during:** Task 2, first checker run
- **Issue:** the tab actions are built as `lp "setq *GUI-PAGE* \"pld\"" rp`, so
  the raw source does not contain `(setq *GUI-PAGE*`; the checker red-lined
  with `each tab stores its page`.
- **Fix:** the checker now requires `setq *GUI-PAGE*` (the parenthesis is
  supplied by `lp`), as Task 2 explicitly permits when a checker literal does
  not match the wiring.
- **Files modified:** `scripts/check_cpdg_boundary.py`
- **Commit:** 0f5f2d4

## Pending

- Manual host check: APPLOAD `autolisp/hoang_566.lsp` on a disposable copy,
  run H566, open Ly Trinh, pick one station layer, one dóng layer, and at
  least two KL layers, press Tính, and open the CSV. Also run command-line
  CPDGX. AutoCAD was not started; no DWG was opened or saved. Host APPLOAD is
  **not claimed**.

## Self-Check: PASSED
