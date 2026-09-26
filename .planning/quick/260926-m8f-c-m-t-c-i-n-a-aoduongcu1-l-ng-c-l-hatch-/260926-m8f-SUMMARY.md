---
phase: 260926-m8f
plan: 01
subsystem: cad-autolisp
tags: [autolisp, autocad, trimbun, htcu, hatch, entmake, even-odd]

# Dependency graph
requires:
  - phase: 260925-v9h
    provides: "c:TRIMBUN and the tb- helper set in scratch/trim_bun_danh_cap.lsp"
provides:
  - "c:HTCU appended to scratch/trim_bun_danh_cap.lsp"
  - "hc-loops, an entget HATCH boundary-ring reader (chord for bulges, chords for arcs)"
  - "hc-cover-p, an XY on-or-inside ring test with a 0.05 edge floor"
affects: [old-road-hatch-fillet, future lisp commands on the hien-trang layer]

actuals:
  tokens: 4408
  tasks: 1
  commits: 1
plan_head_before: 3eb9e98f3f045370ef8c5c439c6e975c62fc39f4

tech-stack:
  added: []
  patterns:
    - "entget HATCH walk: the first 91 is the loop count, then strictly forward, one 92 per loop"
    - "The ring is closed by the cover test, not at read time: the first point is appended so the last edge closes back"
    - "Whole selection is split into an entmake spec list before any undo; one UNDO group around entmake only"

key-files:
  created: []
  modified:
    - scratch/trim_bun_danh_cap.lsp

key-decisions:
  - "Only four new top-level names: hc-take, hc-codes, hc-loops, hc-mid, hc-cover-p, c:HTCU. Every tb- helper, c:TRIMBUN and c:K98BIEN stay byte-identical"
  - "hc-take and hc-codes make 'a required code is not the next pair' a single expression, so the HATCH walk fails closed at any offset without nesting the whole parser"
  - "The two picks are the only source of the layers; no layer name is written in the file"
  - "The cover test checks distance before the ray, so a ground piece lying along a hatch edge is kept even when the ray test is ambiguous"
  - "UNDO opens only when the spec list is non-empty, so a window with nothing to keep leaves no undo group behind"
  - "A locked hatch layer is readable and is not refused; only a frozen hatch layer and a frozen or locked ground layer stop the command"

patterns-established:
  - "New geometry is built from the source entity entget via tb-line-data / tb-poly-data; the source curves are never deleted"
  - "A hatch is a cover test only: no boundary is ever entmade from it"

requirements-completed: []

duration: 18min
completed: 2026-09-26
status: complete
---

# Quick Task 260926-m8f: c:HTCU on the old-road hatch Summary

**Appended c:HTCU to scratch/trim_bun_danh_cap.lsp: the straight pieces of the picked ground line whose midpoint lies inside the picked old-road hatch (or within 0.05 of a loop edge) are copied as LINEs and open LWPOLYLINEs, with every source curve left in place**

## Performance

- **Duration:** ~18 min
- **Started:** 2026-09-26T08:57Z (approximate)
- **Completed:** 2026-09-26T09:15Z
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments

- `c:HTCU` appended at byte offset 36609. The first 36609 bytes stay byte-identical
  (sha256 `55cd291c2775f56812e9740104c2f22566407e67914c613f136fdcc137376c20`), so `c:TRIMBUN`,
  `c:K98BIEN` and every `tb-` / `kb-` helper are unchanged, no second BOM was written and no CR
  byte was introduced.
- Two `entsel` picks name the two layers. `INSERT` on either pick, a ground pick that is not
  `LINE`/`LWPOLYLINE`/`POLYLINE`, a second pick that is not `HATCH`, one shared layer, a wildcard
  in either layer name, a missing layer, a frozen hatch layer and a frozen or locked ground layer
  are each refused with an alert before `ssget`. No `initget`, no keyword prompt, no drawing name
  read.
- `hc-loops` parses a `HATCH` with `entget`: the first `91` gives the loop count and everything
  before it is skipped, so the elevation point is never read as a vertex and the seed points after
  the loops are never read. A polyline loop (`logand 92 2`) reads `72`/`73`/`93` and keeps its chord
  when the bulge flag is `1`. An edge loop reads `93` edges, one `72` type each: type `1` keeps the
  start, type `2` keeps the arc start point computed from centre, radius and the start angle
  converted with `pi` over 180, so the ring uses the chord to the next start. Type `3`, type `4` or
  any other type makes the whole hatch unreadable. Every loop then consumes `97` and that many
  `330` pairs, including a zero count. A ring under 3 points is dropped; running out of pairs
  anywhere returns nil.
- `hc-cover-p` is true when the midpoint is within 0.05 of a finite ring edge, or when the even-odd
  ray toward +X is odd. A ring is closed by appending its first point, a horizontal edge never
  counts, and an edge counts only when one end is strictly above and the other at or below. Odd
  across every edge of every ring means covered, so a hole is not covered and the filled region is.
- The window is split before any undo. A closed curve is counted and never passed to `tb-segs`, a
  non-straight curve is counted, an unreadable hatch is counted and skipped while its siblings still
  count. A kept `LINE` becomes one `LINE`. Consecutive kept segments of one open polyline become one
  open `LWPOLYLINE` in source order, flushed whenever the next kept start is farther than `1e-6`
  from the current end. No segment is shortened to the hatch.
- One `UNDO` group covers the `entmake` calls only, and it is opened only when the spec list is
  non-empty. Every exit ends with `princ`, the final form restores the previous `*error*` on the
  early exits too, and the `*error*` handler mirrors `c:TRIMBUN`: it closes the group and runs one
  `U` only when the group is open and `CMDACTIVE` is 0.

## Task Commits

Each task was committed atomically:

1. **Task 1: Append c:HTCU** - `833ebfd` (feat)

**Plan metadata:** not committed here — the orchestrator owns the docs commit.

## Files Created/Modified

- `scratch/trim_bun_danh_cap.lsp` - appended `hc-take`, `hc-codes`, `hc-loops`, `hc-mid`,
  `hc-cover-p` and `c:HTCU` (36609 -> 54241 bytes). `c:TRIMBUN`, `c:K98BIEN` and the `tb-` / `kb-`
  helpers untouched.

## Decisions Made

- The plan's name budget is honored literally: `hc-loops`, `hc-cover-p` and `c:HTCU` are the named
  file-level additions, and the three extra helpers all take the `hc-` prefix. `hc-mid` exists only
  because the midpoint is needed by two call sites.
- `hc-take` returns `value . rest` and `hc-codes` folds a run of required pairs into one expression,
  so the parser checks "is the next pair the code I need" in one place instead of duplicating a
  lookahead at every read.
- The 0.05 tolerance lives inline in `hc-cover-p` rather than in a caller variable, matching the
  plan's two-argument signature for that helper.
- A `HATCH` with a zero loop count reads as unreadable (nothing readable came back), so it is
  reported in the "hatch không đọc được" count rather than silently ignored.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- **The plan's own 3-point ring floor drops a two-edge ring.** An edge loop keeps only each edge's
  start point, so a boundary of one line plus one arc yields 2 points and is discarded, i.e. that
  hatch counts as unreadable. This follows the plan's two rules as written (`Keep the start point`
  and `A loop with fewer than 3 points is dropped`), so it was not changed. Real hatches with a line
  plus an arc boundary are rare and would need at least a third edge to be read here.
- A vertex whose Y exactly equals a tested midpoint's Y is counted by both edges that meet there,
  because the plan's rule is "one endpoint strictly above and the other at or below". The plan
  states that rule explicitly, so it was followed as written rather than swapped for the half-open
  form. It only bites on an exact float coincidence, and the 0.05 edge distance is checked first, so
  a midpoint near such a vertex is still kept.
- The verify gate was run as written and printed `ok`. The appended parser and cover test were also
  ported line for line to a throwaway script and exercised against synthetic `entget` data
  (polyline loop with and without bulge, open and closed flags, a stray leading `10`, a line-line-arc
  edge ring, a spline edge, a truncated loop list, a missing `91`, a 2-point ring, a square with a
  hole, and a run/gap split). Every case behaved as the plan describes. That script was not kept.
- The lisp was not loaded, no drawing was opened, and no CAD or Excel host was called.

## Known Limitations

- `hc-cover-p` is a pairwise scan over every ring edge for every ground segment, and there is no
  spatial index. That is what the plan specifies, and it is fine for one window.
- A curved hatch edge is read as its chord (bulges ignored, arcs reduced to their start point). The
  plan sanctions this, and it means a ground piece that cuts a curve can be judged slightly inside or
  outside. The 0.05 edge distance covers the common case.
- A hatch whose boundary uses a spline or an ellipse edge is unreadable, reported in the
  "hatch không đọc được" count. Other hatches in the same window still count.
- Not verified against a real drawing — this session cannot read or open a DWG. The command still
  needs a live AutoCAD run to confirm the hatch flag bits and the ring extraction on the user's
  actual old-road hatch.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The user can `APPLOAD scratch/trim_bun_danh_cap.lsp` in a drawing they already opened and run
  `HTCU`: pick one ground line and one old-road hatch, then window the sections or press Enter for
  the whole drawing. The straight pieces of the ground line that lie on that hatch are drawn as new
  curves and can then be filleted by hand. One `U` reverts the whole group.
- `TRIMBUN` and `K98BIEN` behave exactly as they did before, since their bytes were not touched.

---

*Task: 260926-m8f*
*Completed: 2026-09-26*

## Self-Check: PASSED

- `scratch/trim_bun_danh_cap.lsp` exists, 54241 bytes, contains `c:HTCU`, `hc-loops`, `hc-cover-p`.
- Commit `833ebfd` exists in history; it changes only `scratch/trim_bun_danh_cap.lsp`.
- The committed blob's first 36609 bytes hash to `55cd291c...` and it contains no CR byte.
- Verify gate from the plan printed `ok`.
