---
phase: 260926-k8y
plan: 01
subsystem: cad-autolisp
tags: [autolisp, autocad, trimbun, k98bien, lwpolyline, entmake]

# Dependency graph
requires:
  - phase: 260925-v9h
    provides: "c:TRIMBUN and the tb- helper set in scratch/trim_bun_danh_cap.lsp"
provides:
  - "c:K98BIEN appended to scratch/trim_bun_danh_cap.lsp"
  - "kb-clusters, a pairwise XY cluster join with a 0.05 floor"
  - "kb-endseg, the outermost straight end segment of one cluster side"
affects: [k98-road-cross-section-marking, future lisp commands on the K98 bottom layer]

actuals:
  tokens: 3956
  tasks: 1
  commits: 1
plan_head_before: 12587fbc0374fc18cad214a5b46b5198f501c54c

tech-stack:
  added: []
  patterns:
    - "Append-only AutoLISP command file: new command after c:TRIMBUN, no helper redefined"
    - "entmake from tb-poly-data on the picked entity entget, so group 8 carries the picked layer"
    - "One UNDO Begin/End group around the entmake loop only, opened after the pair list is known non-empty"

key-files:
  created: []
  modified:
    - scratch/trim_bun_danh_cap.lsp

key-decisions:
  - "Only three new top-level names: kb-clusters, kb-endseg, c:K98BIEN. Helper defuns tb-* untouched so c:TRIMBUN keeps its behavior byte for byte"
  - "Point-to-segment distance is inlined inside kb-clusters instead of a fourth defun, keeping the new-name budget the plan set"
  - "Cluster merge is transitive closure (a merge pass repeats until no pair joins), matching the plan's connected-component wording"
  - "UNDO opens only after the pair list is non-empty, so a window with nothing to draw leaves no undo group behind"

patterns-established:
  - "New geometry is built from the source entity entget via tb-poly-data; the source curve is never deleted"

requirements-completed: []

duration: 4min
completed: 2026-09-26
status: complete
---

# Quick Task 260926-k8y: c:K98BIEN on the K98 bottom Summary

**Appended c:K98BIEN to scratch/trim_bun_danh_cap.lsp: each picked K98-bottom cluster gets two new open LWPOLYLINEs, one on each outermost straight end segment, each lengthened outward past its outer end by one getdist value with the source curve left alone**

## Performance

- **Duration:** ~4 min
- **Started:** 2026-09-26T07:48Z (approximate)
- **Completed:** 2026-09-26T07:52Z
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments

- `c:K98BIEN` appended at byte offset 24084. The first 24084 bytes stay byte-identical
  (sha256 `d418aacf9e0c4d1d5f6550604fd3df6dc2c2619d6af5c0a196362e02c8706008`), so `c:TRIMBUN`
  and every `tb-` helper are unchanged and no second BOM was written.
- One `entsel` names the only layer used. `INSERT`, wildcard layer names (`|` `,` `*` `?` backtick),
  and a missing/frozen/locked layer are all refused with an alert before `ssget`.
- Filter is `LINE,LWPOLYLINE,POLYLINE` on that one layer (no arcs, no splines). Closed curves and
  non-straight curves are counted and left alone.
- `kb-clusters` joins bottom pieces whose endpoint lies within 0.05 of the other piece's finite
  segment, both ways, transitive. Separate cross sections stay separate clusters.
- `kb-endseg` picks the straight segment with an endpoint on the cluster side's extreme point;
  ties break on the far end's X then on the shorter segment.
- Two `entmake` calls per kept cluster, one per side, on the picked layer, with the vertices being
  that side's inner endpoint then the outer endpoint pushed out by the `getdist` value. `initget 4`
  keeps Enter allowed and refuses a negative; Enter means 1.0.
- One `UNDO` group covers the draws only, opened after the pair list is known non-empty. The source
  curve is never deleted. No document open, no document save, no COM call, no drawing touched.

## Task Commits

Each task was committed atomically:

1. **Task 1: Append c:K98BIEN** - `0b55575` (feat)

**Plan metadata:** not committed here — the orchestrator owns the docs commit.

## Files Created/Modified

- `scratch/trim_bun_danh_cap.lsp` - appended `kb-clusters`, `kb-endseg`, and `c:K98BIEN`
  (24084 -> 35110 bytes). `c:TRIMBUN` and the `tb-` helpers untouched.

## Decisions Made

- The plan's name budget (`kb-clusters`, `kb-endseg`, `c:K98BIEN`) is honored literally, so the
  point-to-segment distance is inlined inside `kb-clusters` rather than becoming a fourth defun.
- `kb-clusters` re-runs a merge pass until no pair joins, giving true connected components rather
  than a single greedy pass.
- Every exit path ends with `princ`, and the `*error*` handler mirrors `c:TRIMBUN`: it closes the
  undo group and runs one `U` only when the group is open and `CMDACTIVE` is 0.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- **The commit necessarily carries a pre-existing uncommitted rewrite of the same file.**
  `git show HEAD:scratch/trim_bun_danh_cap.lsp` is a 12962-byte English-language revision with a
  `DWGNAME` / Yes-No prompt; the working tree already held the 24084-byte Vietnamese revision the
  plan pins by hash. That earlier revision was never committed by quick task 260925-v9h. Because
  the instruction was to stage and commit only this one file, commit `0b55575` contains both that
  carried-over revision and the new `c:K98BIEN` (833 insertions, 153 deletions against `HEAD~1`).
  Nothing outside this file was staged.
- The verify gate was run as written and printed `ok`. `c:TRIMBUN` behaves as the working-tree
  revision does, which is the baseline the plan's prefix hash pins.
- The lisp was not loaded, no drawing was opened, and no CAD or Excel host was called.

## Known Limitations

- A cluster side whose end segment is exactly vertical fails the "left" and "right" tests by the
  same XY point, so the cluster is counted in the skipped total and gets no marks. The plan
  specifies this tie-break ("smallest X, then smaller Y" for both sides), so it is followed as
  written rather than changed. Real K98 bottom side edges have horizontal extent and resolve fine.
- `kb-clusters` is a pairwise scan. Fine for one window, and the plan asks for it explicitly.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The user can `APPLOAD scratch/trim_bun_danh_cap.lsp` in a drawing they already opened and run
  `K98BIEN`: pick one K98-bottom entity, window the sections or press Enter for the whole drawing,
  then accept or type the outward length. One `U` reverts the new polylines.
- Not verified against a real drawing — this session cannot open a DWG. The command still needs a
  live AutoCAD run to confirm the cluster splits and the marked edges land where the user expects.

---

*Task: 260926-k8y*
*Completed: 2026-09-26*

## Self-Check: PASSED

- `scratch/trim_bun_danh_cap.lsp` exists, 35110 bytes, contains `c:K98BIEN`.
- Commit `0b55575` exists in history.
- Verify gate from the plan printed `ok`.
