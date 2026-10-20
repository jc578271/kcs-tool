---
phase: 261020-o8f
plan: 01
status: complete
verification: offline-only
commit: uncommitted
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
---

# 261020-o8f Summary

**Status:** complete (implementation + offline checks)
**No commit.** Changes remain in the working tree. HEAD unchanged: `15d5335b5c7d93ac32ad5eab090799fdcecb16c3`.

## What changed

### `autolisp/hoang_566.lsp`
- **PLD Bán kính row (task 1):** `gui-seed` adds `Bán kính` after `Lý trình` (fresh order: Đường tự nhiên, Nối nét thấp, K98, Dóng TK, Khoảng cách X, Lý trình, Bán kính). `gui-stat` shows `rtos *CPDG-RAD* 2 3` or blank. `gui-bind` uses `initget 6` + one `getreal`, stores only a positive result; Enter, zero, negative, and cancel keep the previous value. `*LT-RAD*` is never read or written here, and `gui-seed` never clears `*CPDG-RAD*`.
- **Projection gap / ranking (task 2):** `cp-tim-gap` is now the distance from the tim X to the object's X interval (0 when the interval crosses the tim). `cp-k98-class` is rebuilt: one/mixed follows gap 0 → TC, positive → LDXKC; exactly two follows both-zero → TC and both-positive → LDXKC; more than two ranks by gap descending, ties by |center X − tim| then input index, and takes exactly two LDXKC. Records carry input indices so native `vl-sort` cannot discard distinct equal-gap objects. `cp-k98-demo` and its load-time guard are deleted.
- **Station circles (task 3):** new `cp-st-cens` scans TEXT/MTEXT on the Lý trình layer, keeps `cpg-station-m` texts, matches each with `cpg-dong` using the PLD sample-pair offset, and emits one centre (matched dóng X, text mid Y), deduping only identical XY. `cp-cens-box` unions the selected circle boxes with `bc-union`/`bc-grow` for the boundary-wall gather only. `cp-k98-buckets` now assigns each U to the nearest station circle its bbox touches via `cpg-disk`/`cpg-tim-near`; a non-positive or missing radius returns nil before any `cpg-disk` call, with no cell or nearest-X fallback.
- **Commands:** `c:CPDG` and `c:BIENK98` stop before prompts/geometry when the radius is missing, either sample ename is missing, the Lý trình/Dóng TK layer is missing, or the sample offset is not a number. `c:CPDG` gathers walls in the union-of-circles rectangle and passes `(cp-role-items nil lays ...)` so circle membership, not the window or a centre-in-box test, decides candidates. `c:BIENK98` uses the same buckets and no longer needs wall cells. `kb-out-sides` now picks the minimum-center-X LDXKC for side −1.0 and the maximum-center-X LDXKC for side +1.0, keeping the tim-side guard that refuses inward ends.

### `scripts/check_kl_export.py`
- Added HELPERS for `cp-st-cens`, `cp-cens-box`, and the circle path; added the `*CPDG-RAD*` host default.
- Tests: seven-row fresh/stale PLD seeds; PLD radius stores only `*CPDG-RAD*` (12.5, then Enter/zero/negative/cancel keep it; every `initget` is 6; `*LT-RAD*` untouched); interval-gap cases; non-monotonic gap ranking; two-zero/two-positive/mixed/one-object rules; equal-gap survival; >2 zero-gap still yields exactly two LDXKC; outward ends by min/max center X including reversed vertices; same-side farthest only; vertically separate stations sharing a tim X and a second station X; a long bbox whose center is outside both the anchor window and the circle-union rectangle still being a candidate; adjacent circles assigning an object once to the nearest centre; two texts on one dóng X with different Y as two stations; missing labels and non-measurable offset yielding no groups; missing/non-positive radius not calling `cpg-disk`.
- Preserved the pre-existing `lt-gui-bind` typed radius tests and the prior one-K98/style-copy/lay-local work.

## Verification

Command (repo root):

```
uv run --no-sync python -X utf8 scripts/check_kl_export.py && \
uv run --no-sync ruff check scripts/check_kl_export.py && \
git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py
```

Result: exit 0

```
PASS: real LT/CPDGX defuns with host stubs: ... one K98 multi-layer row feeds CPDG and BIENK98, the PLD radius owns per-station circles, gap ranking picks LDXKC, and only an outward end is extended
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run and no drawing or live entity was read
All checks passed!
```

Byte integrity: `autolisp/hoang_566.lsp` has one UTF-8 BOM and CRLF, with 0 bare LF. The coordinator reran the checker, Ruff, byte integrity, and full `git diff --check` after the final corrections; all passed.

Final verification corrections within task 3: BIENK98's old crossing-window `ssget "C"` still excluded source bottoms before the station-circle filter. It now uses the layer-filtered `ssget "X"`; the window selects station anchors only. Also declared the classifier's `rec` loop variable local. Added source-contract regressions for both; the new contract check failed before these corrections and passes after them. No full command or host emulation was added.

## Deviations

- None from the plan. The coordinator's boundary case (bbox touching a circle while its center is outside the window and union rectangle) is covered by the long-`LONG` bucket test, and >2 equal zero-gap objects follow the exactly-two-LDXKC rule.
- `c:BIENK98` no longer gathers wall cells because station circles replaced cell/TIM grouping; the union-of-circles gather remains in `c:CPDG` where BOUNDARY needs wall geometry.

## Not done / limitations

- **Live AutoCAD UAT NOT RUN.** No drawing opened, no PLD GUI, no APPLOAD; all geometry is synthetic and the evaluator is bounded.
- No staging, commit, push, branch, reset, restore, or stash.
- `scripts/check_cpdg_boundary.py` main was not run (stale); its evaluator import only.
- Host UAT remains manual.
