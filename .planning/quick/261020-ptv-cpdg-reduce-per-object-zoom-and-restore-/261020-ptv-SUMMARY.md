---
phase: 261020-ptv
plan: 01
status: complete
verification: offline-only
commit: this commit
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
---

# 261020-ptv Summary

**Status:** complete (implementation + offline checks)
Committed on branch `v1.4` (parent `9c03a5f`).

Optimization item 1 only: CPDG no longer returns to the previous view after every U. Each BOUNDARY keeps its exact per-U window; the opening view is captured once and restored once. No geometry cache or BOUNDARY/bset rewrite.

## What changed

### `autolisp/hoang_566.lsp`

- **`cp-view-get` (new):** validates an idle command state, a positive numeric `VIEWSIZE`, non-perspective `VIEWMODE`, numeric `TILEMODE`/`CVPORT`, and a numeric 2D `VIEWCTR`. It converts `VIEWCTR` from DCS (2) to WCS (0) immediately, padding a 2D centre with Z=0, and returns `(WCS-centre height tilemode cvport)`. A failed read or transform returns nil for the legacy path. Nothing is stored outside the return value.
- **`cp-view-put` (new):** validates the snapshot shape and numeric values, refuses a nonzero `CMDACTIVE` and a changed `TILEMODE`/`CVPORT`, converts the stored WCS centre 0→1, and sends one `cp-cmd` `("_.ZOOM" "_C" point height)` with the original absolute height. No `_P`, no X-suffix height, no COM `Magnify`. Read/transform/native failures are caught and return nil; the caller reports once.
- **`c:CPDG` loop:** `cp-zoom-pt` target math, `cp-zoom-box` `_W`, and the native `-BOUNDARY` call are unchanged. A new `vtry` flag lazily attempts `cp-view-get` exactly once, immediately before the first eligible bo zoom (after all prompts and gathers). With a valid snapshot, `vneed` is marked before the `cp-zoom-pt` call, so a partial zoom followed by Esc/error still triggers restoration. In legacy fallback it is armed only after a confirmed successful zoom, avoiding an unrelated `_P` pop after a failed/no-op zoom. With a valid snapshot the loop moves directly between bo windows and never calls `cp-zoom-back`. Without a snapshot the legacy order is kept: zoom → bo → `cp-zoom-back` after `cp-bo-one`, still under the `zoomed` guard; the pending flag is cleared on that attempt so a failed return is not retried as a second `_P` pop.
- **Normal exit:** after the loop and the existing `CMDACTIVE` cleanup, one restore runs before `cp-undo-close` ends the owned UNDO group. No standalone post-group view undo was added; one `U` still rolls back CPDG.
- **`*error*`:** after cancellation (`cp-esc`) and HPGAPTOL restore, one restore runs while the owned group is still open. It uses `cp-view-put` when a snapshot exists, otherwise the legacy `cp-zoom-back`. `CMDACTIVE` is never bypassed; a refused/failed restore prints one warning line. If no window zoom was attempted, `vneed` stays nil and nothing is sent.

### `scripts/check_kl_export.py`

- HELPERS extended with the real `cp-xy`, `cp-flat`, `cp-clip`, `cp-item-box`, `cp-union-flat`, `cp-zoom-box`, `cp-zoom-pt`, `cp-zoom-back`, `cp-cmd`, `cp-view-get`, `cp-view-put`.
- Minimal host stubs added: mutable system variables, a `trans` closure whose DCS origin shifts on every `_W`, `command`/`command-s` recording into `out.commands`, `atoms-family`, `cp-esc`, and a `CatchError` sentinel so `vl-catch-all-error-p` can model a failed native call.
- Tests: non-origin snapshot proves capture-time DCS→WCS (`VIEWCTR [1000,500]` with DCS offset `[10,-20]` becomes `[1010,480,0]`); 0/1/3 windows produce `[]`, one `_W` plus one `_C`, and three `_W` plus one `_C`; the restore point stays `[1010,480,0]` with height `100.0` even after the DCS frame has moved on each zoom. Refusal/failure cases: nil or zero `VIEWSIZE`, one-element and non-numeric `VIEWCTR`, perspective `VIEWMODE`, busy `CMDACTIVE`, failed capture transform, changed `CVPORT`, busy restore, failed `command-s`, failed restore transform, nil and malformed snapshots.
- Source/AST contracts: one `(setq vget (cp-view-get))`, `(if (not vtry))`, pending marked after `cp-stage "zoom"` and before `cp-zoom-pt`, no `(if zoomed` per-U return, fallback guarded by `(and (null vget) zoomed)` after `cp-bo-one`, normal restore before the final `cp-undo-close`, error restore after `cp-esc` and before `vla-EndUndoMark`, exactly two restore call sites, and `_C`/no `_P` in `cp-view-put`.
- All prior KL/radius/classification/outward-extension tests retained.

## Verification

Command (repo root):

```
uv run --no-sync python -X utf8 scripts/check_kl_export.py && \
uv run --no-sync ruff check scripts/check_kl_export.py && \
git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py
```

Result: exit 0

```
PASS: real LT/CPDGX defuns with host stubs: ... one WCS view snapshot replaces the per-U
previous-view zoom and restores once with ZOOM Center
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run and no drawing or live entity was read
All checks passed!
```

Byte integrity: `autolisp/hoang_566.lsp` has one UTF-8 BOM and CRLF line endings, with 0 bare LF. `scripts/check_kl_export.py` stays LF as before (pre-existing under `core.autocrlf=true`).

Coordinator verification extended the real-helper regressions to actually execute zero windows, count three `_W`/`_P` legacy pairs, exercise nonzero UCS translation, and inject failed system-variable reads and malformed 3D centers. The malformed-center regression initially failed; capture validation was tightened and all `getvar` values are now numeric-checked before native comparisons. Legacy restoration is pending only after a confirmed zoom, preventing an unrelated previous-view pop after a failed/no-op zoom. The checker, Ruff, BOM/CRLF assertion, and full `git diff --check` then all passed.

An additional text comparison against HEAD verified that `cp-zoom-box`, `cp-zoom-pt`, `cp-bo-try`, `cp-bo-one`, `cp-pocket`, `cp-k98-class`, `cp-k98-buckets`, `c:BIENK98`, `cpg-export`, and `lt-gui-bind` are unchanged. This verifies source preservation, not host timing or live AutoCAD behavior.

## Deviations

- The bounded evaluator's `and` returns Python `False` for a falsy last value rather than nil, so refusal assertions use falsiness instead of `is None`. No production behavior depends on this.
- In legacy fallback, the per-U return clears `vneed` even when `cp-zoom-back` reports failure, so the exit never sends a second `_P` for the same U; the failure is reported immediately. This matches the plan's one-attempt rule and avoids popping an extra view.
- The error path restores with `cp-zoom-back` when no snapshot exists (zoom → bo → `_P` legacy order); this is the only restore available without a valid snapshot.

## Not done / limitations

- **Live AutoCAD UAT and real timing NOT RUN.** No drawing opened, no GUI, no APPLOAD; all geometry is synthetic. No wall-clock speed-factor claim is made.
- Items 2 (geometry cache) and 3 (BOUNDARY/bset rewrite) were out of scope and are untouched.
- No DCL, `check_cpdg_boundary.py`, `STATE.md`, or sentinel edits. The stale `check_cpdg_boundary.py` main was not run.
- No staging, commit, push, branch, reset, restore, or stash.
