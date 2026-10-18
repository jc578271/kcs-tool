---
phase: 261018-kmf
plan: 01
type: summary
status: complete
files_modified:
  - autolisp/hoang_566.lsp
source_commit: e97b7e0e18def11a1873c4f9c2d8348bb43d10cc
commits: 2
plan_head_before: ab109503acdf83f37e1a612c028bdbb81645d26c
plan_head_after: e97b7e0e18def11a1873c4f9c2d8348bb43d10cc
---

# Quick Task 261018-kmf: require at least three U segments

Source implementation and offline checks complete. AutoCAD/geometry acceptance remains manual and unperformed.

## Source commits

- `2103763` — add the native vertex-count gate in the shared U scan and four pure regression probes.
- `e97b7e0` — correct the rejection-probe polarity inside the existing demo's failure OR.

Only `autolisp/hoang_566.lsp` changed. No push.

## Root cause and behavior

Previously, `cp-role-items` checked layer, open-polyline type, nonflat box and window membership, but not the number of segments. A diagonal two-vertex polyline could therefore be treated as U.

- New pure `cp-u-span (vs)` requires at least four native vertex records: at least three segments on an open polyline.
- `cp-role-items` reads `tb-lwverts` for LWPOLYLINE or `tb-heavyverts` for POLYLINE and applies that predicate before `cp-u-pt`, cell grouping, walls and seeds.
- A single LINE remains excluded by the existing type guard. Open polylines with one or two segments are now excluded too. The same gate covers LDXKC/TC and GUI/standalone.
- Native vertices are counted, not approximated curve chords. Existing bulge handling, type/open/layer/window/nonflat guards and layer registration remain unchanged.
- PLD, DCL, output layer names, ground trim, boundary, undo and cleanup functions are unchanged.
- The helper is defined before `cp-gui-demo` and its immediate load-time call. The demo tests 2/3 vertex records rejected and 4/5 accepted.

## Offline verification actually run

- Executor plan probe printed `ok`; string/comment-aware parentheses, BOM/CRLF and `git diff --check` passed.
- Independent orchestrator parser confirmed balanced Lisp and exactly one BOM/CRLF throughout. Comparison against `ab10950` confirmed exactly one new helper and only `cp-role-items`/`cp-gui-demo` changed; all other functions are identical.
- Source-routing checks confirmed native readers after the existing type/open guards, predicate before the U center, definition before demo invocation, and no sampled-segment counting.
- A bounded Python evaluator read the actual pure predicate and the four new demo expressions from source. It confirmed rejection/acceptance at the threshold and that the failure expressions stay false for correct behavior. Mutating the threshold to 2, 3, 5 or 6 vertex records made at least one probe fail as intended.
- This bounded pure-expression check is not a full AutoLISP interpreter or an AutoCAD runtime test. No host or drawing was accessed.
- Final output: `PASS: syntax, BOM/CRLF, unchanged PLD/core; native 3-segment gate; bounded evaluation of pure threshold and all four demo failure expressions; demo detects incorrect thresholds.`

## Verification correction

Independent inspection found that the first two demo probes used `null` directly inside a failure OR: correctly rejecting a short polyline would print a false failure warning on load. Commit `e97b7e0` wraps those two probes with `not`. The production count gate itself did not need another change. Structural/presence checks alone had not caught this polarity error; the bounded expression check above verifies the corrected probes.

## Manual host checks pending

- Reload the updated LSP manually on a work-copy drawing. The load-time demo has not run in AutoCAD during this task.
- On registered U layers, compare LINE and open polylines with 1, 2, 3 and 4 native segments: only the latter two should enter the U pools for either role.
- Verify normal CPDG output, PLD and undo on the work copy. No APPLOAD, GUI/MCP/DWG action, deployment to `C:/h566`, package install, permission change or checkpoint auto-approval was performed.

The generated isolation sentinel and the unrelated pre-existing `261018-hws` quick directory are not included in task commits; no cleanup was attempted.
