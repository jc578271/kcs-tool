---
phase: 261020-jwp
plan: 01
type: execute
status: complete
commits: none
completed: 2026-10-20
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
---

# Phase 261020-jwp Plan 01: Manual numeric KL radius Summary

Double-clicking Bán kính now asks for one positive number and stores it in the existing
`*LT-RAD*`. The station-text scan, dóng scan, centre derivation, point pick, and distance
path are deleted, so the typed value is the only radius. Enter and cancel keep the previous
value, and Tính still refuses on its existing calibration guards.

## Changes

### `autolisp/hoang_566.lsp` (one BOM, CRLF only preserved)

- `lt-gui-bind` signature is now `(/ lab got lay sel)`; the point/scan locals `pt xs it dx
  dxs pts best i off` are gone.
- The whole `Bán kính` branch is replaced by: `(initget 6)`, one `getreal` with the prompt
  `Nhập bán kính dương. Enter giữ nguyên:`, then `(if (and (numberp got) (> got 0)) (setq
  *LT-RAD* got))`. Bits 6 are 2+4 (no zero, no negative); bit 1 stays off, so Enter may
  return nil. Nothing is printed, stored, or converted when the result is nil, zero, or
  negative.
- No layer, sample pair, calibration, scan, pick, `trans`, `cpg-cens`, or `cpg-tim-near`
  call exists on the radius path. There is no automatic option or fallback.
- `lt-gui-stat`, `lt-gui-run`, `cpg-export`, the KL branch, and the nil-radius export
  fallback are unchanged. Tính still checks `*LT-TEXT*`, `*LT-DONG*`, `*LT-KL*`, and the
  sample offset before its window/file prompts, then passes `*LT-RAD*` in the same fifth
  argument position.
- The comment above the defun is unchanged. Everything outside `lt-gui-bind` matches HEAD
  after dropping the BOM and normalizing CRLF to LF (checked once in this session; the
  comparison was not added to the checker).

### `scripts/check_kl_export.py`

- `drawing_host` gains `reals` and `initgets` queues plus `getreal` / `initget` stubs.
  `getreal` uses the same pop helper as the point queue and raises a queued exception
  instance; it returns `None`, zero, and negatives unchanged. `initget` records its bits
  and ignores keywords.
- The old 204.0 radius assert on the labels drawing is replaced by a queued 1700. For that
  call only, `ssget`, `getpoint`, `trans`, and `distance` are traced and `cpg-cens`,
  `bc-records`, and `cpg-offset` are removed from the helper map. None run, and the status
  row shows `1700.000` even though the drawing has two station texts at nearly the same X.
- Added coverage: 12.5 replaces 1700 and shows `12.500`; `None`, `0`, `-7.5`, and a
  synthetic `RuntimeError("cancel")` all keep 12.5; every captured `initget` is 6, and the
  cancel propagates out of `run_body` rather than being caught inside it.
- A `lt-gui-run` spy (reduced helper map + recorded `cpg-export` arguments) proves Tính
  forwards `12.5` as argument five.
- The signed-offset loop queues `4.0` in `reals` instead of the old point; export rows,
  Khoảng cách X asserts, window points, and the CPDGX picks are untouched.
- The missing-sample loop is split: Tính still makes no prompt and writes no file, while
  Bán kính on the same broken pair still accepts a queued `31.25` and emits only a `reals`
  prompt. A fresh host with nil `*LT-*` stores also enters `1700`, while Tính still stops
  with no getpoint and no file.
- PASS text now names the typed positive radius and its Enter/cancel/zero/negative guards.

## Checks

All from the repo root, all passed:

- `uv run --no-sync python -X utf8 scripts/check_kl_export.py` (exit 0)
- `uv run --no-sync ruff check scripts/check_kl_export.py scripts/check_cpdg_boundary.py`
- `uv run --no-sync ruff format --check scripts/check_kl_export.py`
- `git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py`

The parent reran all four checks after the final checker comment/PASS-text edits.
A separate one-off comparison against HEAD, dropping the BOM and normalizing CRLF to LF,
confirmed that the entire LSP outside `lt-gui-bind` is unchanged. The working tree still
has exactly one BOM and CRLF-only line endings. SHA-256 checks also confirmed the prior
diagnosis artifact, DCL, and legacy checker are unchanged. No Git-history dependency was
added to the reusable checker.

## Limits and caveats

- Offline only. The checker runs the real LSP defuns through host stubs; AutoCAD, COM, and
  any DWG/DXF were not opened, and no native UAT was performed.
- The `getreal` stub does not simulate native prompt retry. Native `initget 6` would
  re-prompt on zero or negative; the stub returns them so the `greater-than-zero` guard can
  be tested. A queued exception stands in for ESC; no real ESC sequence was sent.
- No layers, sample pair, or calibration is required before entering a radius. The
  `1700` case is stored only because it was explicitly queued as a typed value.
- `scripts/check_cpdg_boundary.py` was linted only. It was not run or repaired; it has a
  known stale `missing defuns: cp-gui-seed, cp-gui-rows` result.
- Uncommitted by instruction: no staging, commit, push, branch, or ref changes. HEAD stayed
  at `15d5335b5c7d93ac32ad5eab090799fdcecb16c3`. The executor did not modify the
  pre-existing `.gsd/dispatch-isolation-sentinel.json`; the parent refreshed it for
  dispatch. The untracked `.planning/debug/h566-radius-1700-km3745998.md` was preserved.
  The parent recorded completion in STATE with an `uncommitted` commit cell.

## Deviations from Plan

None.
