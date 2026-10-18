---
phase: 261018-nj5
plan: 01
status: complete
scope: source-and-offline-only
source_commit: 8a4af28
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_cpdg_boundary.py
native_acceptance: unperformed
prior_invalid_point_uat: pending
---

# Quick 261018-nj5: CPDG boundary-only without natural ground

Make CPDG boundary each U role from its own wall curves. The user turns the
natural ground off manually; CPDG never reads, trims, breaks, stashes or
isolates it.

## Changes

### `autolisp/hoang_566.lsp`

- `cp-gui-rows` returns only `U LDXKC` and `U TC`. The ground row, its status
  branch (`cp-gui-lay`) and its object prompt are gone.
- `cp-gui-seed` clears `*CPDG-PICK*`, so a leftover dialog index cannot select a
  removed row. `cp-gui-bind` writes a list only for exactly `U LDXKC` or `U TC`;
  any other label or out-of-range `nth` keeps both lists and prints the existing
  not-selected message. No index arithmetic is applied to a stale value.
- `c:CPDG` starts directly at the two U roles (saved lists from the dialog, the
  two existing sample prompts otherwise). The ground object/type/layer prompts
  and the ground-overlaps-role check are removed.
- Kept stops: no U layer, one layer on both roles, a role layer equal to a
  result layer or the old `566_CPDG_OFF` name, a missing/frozen/locked role
  layer, and a frozen/locked result layer. The off layer is never created.
- Boundary: window, 2000-job cap, `cp-role-items`, `cp-cell-pts`,
  `cp-wall-items`, `cp-pocket`, `cp-bo-seeds`, exact U center, zero gap setting
  and its restore are unchanged. `cp-bo-set` now takes only the wall list and no
  longer gathers a layer. Jobs still write `566_CPDG_LDXKC` and `566_CPDG_TC`.
- Removed from the active command and its error handler: ground cutting,
  `_.BREAK`/`_.TRIM`, stash/unstash, `bc-lay-only` isolation, `_.LAYERP`, the
  TRIMEXTENDMODE read/write, and the temporary off layer. No other layer is
  turned on or off.
- Deleted proven-unused ground helpers after tracing callers: `cp-cut-grounds`,
  `cp-trim-near`, `cp-trim-limits`, `cp-near-ground`, `cp-holder`, `cp-stash`,
  `cp-unstash`, `cp-off-lay`, `cp-gui-src`, `cp-gui-lay`, plus the ground-only
  span scanners `cp-spans` and `cp-ix-span`. `bc-lay-only`, `cp-in-grp`,
  `cp-hit-lays`, the pocket helpers, the undo helpers and the demos remain.
- Undo: `cp-undo-ready`, `cp-undo-close` and all three exits are unchanged.
  Change is tracked from the two new result layers and from a positive made
  count, including the error exit before it discards. Trim counters, the
  isolation flag and their assignments are gone. Messages keep the sent-U vs
  unverified-restoration distinction and no longer print trim totals.

### `scripts/check_cpdg_boundary.py`

Still one bounded offline evaluator with host stubs and one runnable main.

- Startup walker now uses the progn whose first assignment sets
  `nmiss`/`nleft`/`nmade` and evaluates only the prefix through the new-layer
  change scan.
- Created-layer cases cover only the two result layers: first create fails (no
  write, no change), second fails (one write, a change), both present (no
  write), begin refused (no create), UNDOCTL 61 and 3 (no create).
- Kept the three closer calls, the `nmade = 0` discard, absence of unguarded
  undo, U-span/wall/empty-role checks, and the ready/close matrices.
- Added assertions that the active `c:CPDG` contains no ground cutter, stash,
  unstash, layer isolation, off-layer creator, ground source helper, `_.BREAK`,
  layer command, layer-previous, TRIMEXTENDMODE, ground variable or ground
  prompt.
- Added assertions for the two-row list, the seed clearing the pick, the bind
  label guard, `cp-bo-set` taking only walls with no `bc-gather`, and PLD
  `gui-seed` keeping both `Đường tự nhiên` and the short-label rename.
- Temporary off layer dropped from the host stub. Printed lines state the check
  is offline and AutoCAD was not run.

## Verification (actual)

Run from the repo root, all clean:

```
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
  PASS: BO-only CPDG; syntax/BOM/CRLF; native U gate; exact role walls; owned, changed, closed group required for U
  OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run, no drawing or geometry was read, and no restoration was verified

uv run --no-sync ruff check scripts/check_cpdg_boundary.py
  All checks passed!

uv run --no-sync ruff format --check scripts/check_cpdg_boundary.py
  1 file already formatted

git diff --check -- autolisp/hoang_566.lsp scripts/check_cpdg_boundary.py
  (clean)
```

The Lisp keeps exactly one UTF-8 BOM and CRLF-only newlines (asserted by the
checker).

### Orchestrator verification

- Independently reran the checker, Ruff check, Ruff format check, and
  `git diff --check 3cdb7ed HEAD` for the two source files; all passed.
- Read the current GUI binding, wall-only boundary set, and full CPDG command,
  including error cleanup and normal exits. No native host calls were executed.
- Compared function bodies against `3cdb7ed`, normalizing Git LF versus working
  tree CRLF: only the six intended CPDG functions changed, and the twelve
  removed helpers have no remaining source references. PLD, H566 routing,
  U scanning, wall/undo/geometry helpers, and DCL are unchanged.
- The first ad-hoc comparison omitted newline normalization and falsely flagged
  unchanged functions; the corrected comparison passed. The committed checker
  independently verifies the working file's BOM and CRLF.

## Deviations

- [Rule 2 - completeness] Also deleted `cp-spans` and `cp-ix-span`: tracing
  showed they existed only for the removed ground cutter. Generic geometry
  helpers that remain shared (for example `cp-at-dist`, `cp-bracket`,
  `cp-circle-nearest`, `cp-clip`) were kept.
- [Rule 2 - ordering] The `nmiss`/`nleft`/`nmade` initialization moved to the
  first form of the startup progn so the bounded checker can evaluate that
  prefix exactly as planned. The display-variable setvars moved just after the
  new-layer scan. Result-layer creation still requires a confirmed owned Begin;
  normal and error exits retain OSMODE, CMDECHO, and CLAYER restoration.

## Unperformed / limitations

- Native AutoCAD acceptance and DWG read/open/export were **not performed**.
  No drawing was opened, no LISP was loaded, and no BOUNDARY/UNDO result was
  observed. The offline pass proves source routing and the bounded helper
  decisions only.
- The earlier CPDG "Invalid point" issue has no confirmed native root and no
  successful UAT from this change. It is not asserted as fixed, and its debug
  session is not marked passed or resolved.
- `566_CPDG_OFF` is still refused as a role-layer name because a copy of the
  drawing may already contain that layer; CPDG no longer creates or uses it.
