---
phase: 261021-s6y
plan: 01
subsystem: autolisp-k98
tags: [autolisp, k98, cpdg, boundary, undo, offline-check]
status: complete
requires: []
provides:
  - shared horizontal-gap K98 role classifier for CPDG and BIENK98
  - bounded local -BOUNDARY set and complete EXTEND streams
  - retired Lề GC / Mặt đường surface inputs removed from GUI, DCL and saved state
affects: []
tech-stack:
  added: []
  patterns:
    - real-defun offline evaluation through the existing bounded checker
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_kl_export.py
    - scripts/check_cpdg_boundary.py
key-decisions:
  - "Horizontal gap from each source object's X extent to the calibrated station TK X replaces the retired surface rule."
  - "More than two objects: two farthest LDXKC, rest TC. Two objects: both positive LDXKC, both zero TC, mixed refuses."
  - "Source entities stay one object each; tc halves are never merged and off-station geometry is filtered by station circles before detailed reads."
  - "Boundary and extend use one complete synchronous native call inside an owned undo group; no queued SendCommand."
  - "A complete total order (gap, full box, source handle) preserves every distinct object; native vl-sort duplicate-dropping is emulated offline."
  - "One bucket refusal refuses the whole request; later stations never clear *CP-K98-WHY* or emit partial work."
  - "EXTEND receives one (ename pick-point) token per object in UCS; error handlers do no host work while CMDACTIVE is nonzero."
metrics:
  duration: 1 session
  completed: 2026-10-21
actuals:
  tasks: 3
  commits: 2
plan_head_before: 310dca79402aff52027945126b92a278c9d987bc
plan_head_after: 9a891f4
---

# Phase 261021-s6y Plan 01: fix K98 drawing hangs and detect TC/LDXKC

Replace surface-based K98 role inference with the measured horizontal gap to
the calibrated station TK X, remove the retired road/shoulder inputs, and put
both K98 drawing commands on bounded synchronous native/undo lifecycles. All
evidence is offline; native host UAT remains pending.

## Root cause and fixes

The reported stalls had several shared source-level contributors, now removed:

- `kb-clusters` performed an all-drawing pairwise segment merge in `c:BIENK98`,
  and merging touching sources destroyed the object count the new role rule
  needs. The command now uses per-entity `bc-records` plus a station-circle
  prefilter, and `kb-clusters` is deleted (no production caller remains).
- Both role consumers read entire road/shoulder layer segment sets and probed
  them per object through `cp-lay-segs` / `cp-under-p`. Those inputs and helpers
  are gone; both consumers call the same `cp-k98-class (items tx)` contract
  where `tx` is the station TK X from `cp-st-cens`.
- `cp-k98-gap` (hoang_566.lsp:5277) measures the horizontal distance from the
  validated source extent to `tx` using the existing 1e-6 zero tolerance.
  `cp-k98-class` (5364) validates every bucket member, refuses mixed/insufficient
  cases by name, and returns `(role . item)` in a complete geometry order.
- `cp-k98-buckets` (5542) resolves station ownership locally with the existing
  circle/nearest test and refuses a tie within tolerance instead of using
  enumeration order.
- `cp-bo-try` (4863) now sends the already computed wall selection set through
  one complete `_.-BOUNDARY _A _B _N <ss> "" "" <point> ""` call; an empty set,
  busy host or missing COMMAND-S refuses without retrying the whole drawing.
- `cp-esc` (4849) cancels synchronously at most once (`command` with no tokens)
  and never queues `vla-SendCommand`; it is not called from error handlers.
- `c:BIENK98` (1725) and `c:GIUAK98` (2802) use `cp-undo-ready` /
  `cp-undo-close` and one precomputed complete EXTEND stream of
  `(ename pick-point)` tokens, with the existing TRIMEXTENDMODE save/restore
  preserved for idle exits.
- `tb-pick` (14) ends on an ordinary Enter (ERRNO 0) and re-prompts only after
  a genuine missed pick (ERRNO 7).
- The retired `Lề GC` and `Mặt đường` DCL rows, callbacks, fill/count entries,
  active common keys, command guards and prompts are removed. A narrow import
  branch validates well-formed legacy values and then discards them on load;
  new saves emit only active keys.

## Verification

Run:

```
uv run --no-sync python -X utf8 scripts/check_kl_export.py
git diff --check -- autolisp/hoang_566.lsp autolisp/hoang_566.dcl \
  scripts/check_kl_export.py scripts/check_cpdg_boundary.py
```

Result (offline only):

```
PASS: real LT/CPDGX defuns with host stubs: ... one K98 multi-layer row feeds
CPDG and BIENK98, the horizontal gap to the calibrated station TK X ranks the
two farthest objects LDXKC and the rest TC, both real bodies turn that into two
boundary sets and two outward EXTEND ends, touching halves stay separate source
objects, and off-station geometry adds no detailed reads; tb-pick ends on Enter,
retries only ERRNO 7 and leaves Esc with its caller; ...
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run and
no drawing or live entity was read
```

The scoped `git diff --check` printed nothing. The checker includes real
`c:BIENK98` and `c:CPDG` body runs on one four-object station: two LDXKC jobs and
two TC jobs, the exact `-BOUNDARY` selection set per job, two outward EXTEND
picks, unchanged synthetic source entities, and equal detailed-read counts with
0, 200 and 400 off-station K98 entities.

## Verification follow-up (commit `9a891f4`)

Verification found four semantic blockers in the first implementation. They
are fixed and covered by the same offline checker (re-run after the fix; PASS):

1. **Duplicate gaps / unstable presentation order.** `vl-sort` drops an element
   its comparator calls equal. `cp-k98-class` now sorts `(gap . record)` rows
   with a complete order: gap, full box (`minx maxx miny maxy`) and a printable
   source handle. The presentation pass sorts records with the same complete
   order. `it` is now local to `cp-k98-class`, so the enclosing job loops are
   never overwritten. The offline evaluator now mirrors native `vl-sort`
   dedup semantics instead of preserving duplicates, so an incomplete order
   cannot pass. New cases: two exact 6-gaps with a third 0-gap object, two
   exact zero gaps, equal-X extents with different Y, identical boxes with
   distinct names, and three input permutations.
2. **Sticky refusal.** Once any bucket sets `*CP-K98-WHY*`, `cp-k98-jobs` and
   `kb-out-sides` skip later buckets instead of letting `cp-k98-class` clear
   the reason. New multi-station cases cover invalid-then-valid and
   valid-then-invalid ordering for both consumers, plus an ambiguous station
   owner: result nil, reason preserved, no entities, edits or commands.
3. **Native EXTEND selection.** Each copied object is now one
   `(ename pick-point)` token from `(trans <WCS-pick> 0 1)` inside the single
   complete `_.EXTEND "" <tokens> ""` stream, in both `c:BIENK98` and
   `c:GIUAK98`. The offline native stub records the exact stream. Cases use a
   nonidentity UCS; `c:GIUAK98` is also run end-to-end on two dóngs and asserts
   two independent pair tokens, lower-end picks only, both owned undo groups
   closed, and unchanged source entities.
4. **Error-handler host safety.** The three `*error*` handlers no longer call
   `cp-esc` or directly close undo marks. While the host is busy, they issue no
   command, zoom or undo action; recovery (view, mode restore, owned group close)
   is attempted only on idle exits. Busy exits report that manual recovery is
   needed; they do not schedule deferred recovery. CPDG
   startup no longer closes a pre-existing undo group; `cp-undo-ready` refuses
   it. Offline tests run each handler body with `CMDACTIVE=1` and stubs that
   raise on any command/undo/zoom/entity call, and assert the CPDG refusal path
   touches no geometry.

Only the four declared files were changed; `scripts/check_cpdg_boundary.py`
received the `vl-sort` dedup emulation as its third narrow evaluator addition.
The standalone run of that historical checker still fails on names that are
absent at `HEAD` (`cp-gui-seed`, `cp-gui-rows`); it is out of scope and was not
modified.

## Deviations from Plan

- The three plan tasks were implemented as one interlocking change and
  committed as one atomic implementation commit (`9e1114d`) instead of three
  task commits. Role classification, lifecycle and retention hunks share the
  same rewritten functions (`cp-k98-class`, `cp-k98-buckets`, `c:BIENK98`,
  `c:CPDG`); a retroactive hunk split would create intermediate trees that
  were never built or verified. The single commit contains only the four
  declared files.
- The verification follow-up is a second code-only commit (`9a891f4`) with the
  same four-file scope. Fixes across the classifier, both job loops, both
  EXTEND producers and all three error handlers share the same test harness,
  so splitting it further would again produce unverified intermediate trees.
- `scripts/check_cpdg_boundary.py` received three narrow evaluator additions
  only: `function` quoted-lambda data, dynamically scoped `vl-sort`
  comparators (needed by the real `bc-proj` / `cp-k98-class` forms), and
  native `vl-sort` duplicate-dropping semantics. The historical standalone
  checks were not touched.

## Known Stubs

None in production code. Test host stubs deliberately model only native edges
(selection sets, entity creation/modification, undo marks, zoom, command).

## Pending: native host UAT

Not performed and not auto-approved. A later user-controlled session on a
disposable drawing copy must:

1. Reproduce the formerly stalled CPDG and "mở rộng đáy k98" actions on dense
   geometry and confirm a responsive return.
2. Confirm native acceptance of the complete `-BOUNDARY` Advanced/Boundary
   set/New stream and the single complete EXTEND stream, where each copied
   object is one `(ename pick-point)` pair token under the current UCS.
3. Inspect every role case and outward endpoint, cancel at native prompts, and
   compare original entities, view, modes and undo ownership.

Native command syntax/performance, native ERRNO behaviour and actual DWG
results remain unverified offline. No AutoCAD/MCP/COM session, DWG read or
export, GUI driving, or source-drawing modification was performed.
