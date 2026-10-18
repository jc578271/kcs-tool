---
phase: 261018-r1b
plan: 01
subsystem: autolisp
tags: [cpdg, boundary, autolisp, offlines-check]
dependency-graph:
  requires: [cp-circle-cen, cp-shift, cp-bo-one, cp-bo-try, cp-undo-close, bc-gather, bc-cells, bc-cover, bc-in, bc-meet]
  provides: [cp-bo-off, cp-bo-at, cp-cen-keep, cp-wall-drop, cp-out-recs, cp-out-here, cp-circle-wcs, cp-tim-pick, cp-bo-pick]
  affects: [c:CPDG, cp-gui-seed, cp-gui-rows, cp-gui-stat, cp-gui-bind, cp-gui-demo, cp-fix-demo]
tech-stack:
  added: []
  patterns: [sample-circle anchor, signed dx/dy offset replay, exact layer filter, pre-run output snapshot]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_cpdg_boundary.py
decisions:
  - "Station anchor is one user-picked CIRCLE; the other stations are CIRCLEs on that same layer inside the window."
  - "A bo pick is stored as signed dx/dy plus a display-only distance; placement replays dx/dy through cp-shift, never the distance, angle or a scale."
  - "CIRCLE group 10 is OCS, so cp-circle-wcs converts through the entity name; cp-circle-cen keeps its raw contract for legacy callers."
  - "Existing outputs are snapshotted once before the run, so the first new outline cannot hide later points of the same role."
  - "Walls come from one bc-gather pass filtered by cp-wall-drop; the tim layer and the four CPDG output layers never act as walls."
metrics:
  duration: "offline implementation session"
  completed: "2026-10-18"
status: complete
host_uat: pending
commit: 0f77093e0d6bb582916472dfcc2aa72affab434f
commits:
  - 265715251cb223241d0d45bd82d86bd24ee7667b
  - 0f77093e0d6bb582916472dfcc2aa72affab434f
---

# Quick 261018-r1b: CPDG anchored on a tim CIRCLE with signed bo offsets

Replaces the CPDG U-object scan with one sample tim CIRCLE plus exact bo picks whose signed dx/dy offsets are replayed onto every station circle, keeping the existing result layers and owned undo group.

## What changed

| File | Change |
|------|--------|
| `autolisp/hoang_566.lsp` | New `cp-bo-off`, `cp-bo-at`, `cp-cen-keep`, `cp-wall-drop`, `cp-out-recs`, `cp-out-here`, `cp-circle-wcs`, `cp-tim-pick`, `cp-bo-pick`; rewritten `c:CPDG`; updated `cp-gui-trips`/`cp-gui-seed`/`cp-gui-rows`/`cp-gui-stat`/`cp-gui-bind`; extended `cp-gui-demo` and `cp-fix-demo`. |
| `autolisp/hoang_566.dcl` | One label in the `cpdg_gui` block: `Line` -> `Mục`. `kcs_gui` untouched. |
| `scripts/check_cpdg_boundary.py` | Offline checker extended with offset, OCS/WCS, window, wall-exclusion and undo assertions. |

Key entry points in `autolisp/hoang_566.lsp`:

- GUI state: `cp-gui-trips`, `cp-gui-seed`, `cp-gui-rows`, `cp-gui-stat`, `cp-gui-bind`
- Pickers: `cp-tim-pick`, `cp-bo-pick`
- Geometry: `cp-circle-wcs`, `cp-bo-off`, `cp-bo-at`, `cp-cen-keep`
- Source/output filtering: `cp-wall-drop`, `cp-out-recs`, `cp-out-here`
- Load-time checks: `cp-gui-demo`, `cp-fix-demo`; main command: `c:CPDG`

Active CPDG flow no longer calls `cp-seeds`, `cp-role-items`, `cp-ask-lays`, `bc-records`, `cp-wall-items`, `cp-cell-pts`, `cp-u-span` or `cp-u-pt`. Those helpers stay defined for BOCAT and the load-time demos.

## Actual verification output

RED before the Lisp change (checker against the pre-edit source):

```
FAIL: missing defuns: cp-circle-wcs, cp-bo-off, cp-bo-at, cp-cen-keep, cp-wall-drop, cp-out-here, cp-out-recs, cp-gui-trips
exit=1
```

GREEN after the change:

```
PASS: CIRCLE-anchored CPDG; signed dx/dy offsets copied to every station; exact layer filter, one source gather, pre-run output snapshot; wall exclusions; owned, changed, closed group required for U; source curves untouched; WCS pick/zoom conversion
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run, no drawing or geometry was read, and no native BOUNDARY/UNDO result was verified
exit=0
```

```
uv run --no-sync ruff check scripts/check_cpdg_boundary.py   -> All checks passed!
uv run --no-sync ruff format --check scripts/check_cpdg_boundary.py -> 1 file already formatted
git diff --check -- <three files> -> clean
```

Source encoding verified: one UTF-8 BOM, CRLF only, no bare LF in both `hoang_566.lsp` (5403 lines) and `hoang_566.dcl`.

## Behavior

- Direct `CPDG` prompts: tim CIRCLE, LDXKC bo points, TC bo points, then window. The GUI page picks the same three slots and passes `*CPDG-TIM*`, `*CPDG-LDX*`, `*CPDG-TC*` with `*CPDG-FROM*`.
- Changing the sample tim in the GUI clears both point sets and says to pick again.
- Stations: one `ssget "X"` of `CIRCLE`, exact case-insensitive layer match, WCS centers, inside the window, coincident centers collapsed at 1e-6, capped at 2000.
- Walls: one `(bc-gather box nil)` per run, filtered to visible LINE/ARC/SPLINE/LWPOLYLINE/POLYLINE excluding the tim layer and `566_CPDG`, `566_CPDG_LDXKC`, `566_CPDG_TC`, `566_CPDG_OFF`.
- Each role point is translated with `cp-bo-at` onto each station center, matched to a curve cell with `bc-cover` on the translated seed, and sent to the single existing `cp-bo-one` call inside the zoom/HPGAPTOL wrapper.
- Outputs stay on `566_CPDG_LDXKC` and `566_CPDG_TC` inside the existing owned undo group; source curves are never edited or deleted.

## Deviations from Plan

- The checker's missing-defun loader was changed to collect every missing name before failing, so the RED run names all new helpers instead of stopping at the first one. No assertion was removed.
- The output-layer frozen/locked pre-check was retained inside the rewritten `c:CPDG` (locals `ltab`/`f70`), preserving existing refusal behavior.
- `cp-gui-pick-layer` remains defined though the CPDG page no longer uses it; it is shared/legacy surface, not part of the removed scan.
- Follow-up commit `0f77093` replaces the nonexistent AutoLISP `stringp` check with native `type`/`'STR`, rejects malformed offset lists, and snapshots all gathered outlines so a frame-sized prior outline still suppresses a rerun.

No architectural deviation. No package added. No host command run.

## Native UAT (pending, user-run)

Not performed here: no AutoCAD MCP, no COM, no GUI automation, no APPLOAD, no DWG read/write. The offline checker evaluates helper logic with host stubs and cannot verify native BOUNDARY, UNDO grouping, zoom, or dialog rendering.

Manual copy-run on a disposable drawing copy:

1. Open a copy of the drawing, `APPLOAD` `autolisp/hoang_566.lsp`; confirm load-time demos stay silent.
2. Run `CPDG`. Pick a station CIRCLE as the tim sample, then pick one or more LDXKC bo points (observe printed `dx=`, `dy=`, `d=`), then TC points, then the window.
3. Confirm results land on `566_CPDG_LDXKC` / `566_CPDG_TC`, that multiple points in the same role each produce a result, and that U removes the whole group once.
4. Repeat with two points of one role where the first succeeds; the second must still run.
5. Repeat from the `H566` CPDG page: set Tim, then Bo LDXKC / Bo TC; changing Tim must clear both and ask to re-pick.
6. Check a window whose circle marker sits outside the section but whose bo point is inside: the station must still match via the translated seed.
7. Confirm source curves are unchanged and no layer besides the two result layers gained objects.

## Self-Check: PASSED

- `autolisp/hoang_566.lsp`, `autolisp/hoang_566.dcl`, `scripts/check_cpdg_boundary.py` exist and are committed in `265715251cb223241d0d45bd82d86bd24ee7667b`.
- Checker exit 0; ruff check and ruff format check exit 0; scoped `git diff --check` clean.
