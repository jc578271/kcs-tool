---
phase: 261020-krl
plan: 01
status: complete
verification: offline-only
commit: uncommitted
---

# 261020-krl Summary

**Status:** complete (implementation + offline checks)
**Files changed:** `autolisp/hoang_566.lsp`, `scripts/check_kl_export.py`
**No commit.** All changes left in the working tree. HEAD unchanged: `15d5335b5c7d93ac32ad5eab090799fdcecb16c3`.

## What changed

### `autolisp/hoang_566.lsp`
- `gui-seed`: one `K98` row replaces `K98 TC` / `K98 LDXKC`. A loaded session folds both old `*GUI-LAY*` strings onto `K98` (LDXKC first, then TC) and drops the old rows without entgetting a stale ename. Fresh order: Đường tự nhiên, Nối nét thấp, K98, Dóng TK, Khoảng cách X, Lý trình.
- `gui-bind`: the `K98` row uses the multi-layer branch (`tb-pick-lays` until Enter, `gui-lay-put` of `cp-gui-join`, row stored nil). Repeats still dropped by `tb-lay-share`.
- `kb-k98-lays`: reads only the `K98` key. Removed the redundant load-time demo: the offline checker covers it without temporarily replacing `*GUI-LAY*` before `gui-lay-get` is defined.
- `c:CPDG`: removed the `roles` list, `one` flag, and both-role stamping branch; one list from `kb-k98-lays` (GUI) or one `tb-pick-lays` prompt. Dóng TK is always required and checked before geometry. Always `cp-k98-jobs` via `cp-k98-class`; output layers unchanged (`566_CPDG_LDXKC`, `566_CPDG_TC`).
- `cp-k98-buckets`: bucket grouping extracted verbatim from `cp-k98-jobs`; both CPDG and BIENK98 share it, keeping vertically separate cells with one tim X apart.
- `kb-out-sides`: new guard using the unchanged classifier. Only `566_CPDG_LDXKC` ends are eligible: first pair center < tim−1e-4 for side −1.0, last pair center > tim+1e-4 for side +1.0. Same-side duplicates emit only the farthest outward one; TC and no-tim emit none.
- `c:BIENK98`: one K98 list, Dóng TK required early, WCS `box` from `trans` copies while `ssget "C"` keeps the picked UCS points; same `bc-gather` / `cp-wall-drop` / `bc-cells` path as CPDG; one `kb-bottom` call per eligible pair; one single-end spec and one EXTEND pick via `kb-inpt(outer, inner)` per copied pline; inner ends never extended. Source geometry only read; entmake on a new pline, retaining the existing source-property copy path.

### `scripts/check_kl_export.py`
- Existing evaluator/`HELPERS` extended with the added helpers and their pure dependencies (`kb-out-sides`, `cp-k98-buckets`, `bc-gather`, `cp-wall-drop`, layer helpers, `vl-remove`, `eq`, `cddr`, `sqrt`, `guilay` global-setq shim).
- Tests: fresh/stale PLD seed order and migration, multi-layer K98 bind, unchanged `cp-k98-class` roles, and geometry assertions for `kb-out-sides` (four-box, reversed vertices, TC/centered/no-tim, single side, same-side farthest, stacked cells sharing a tim X) plus `kb-inpt` offsets.
- BIENK98/CPDG entrypoints verified by a small source wiring contract (one `kb-out-sides` call, one `kb-bottom`, `kb-inpt` pick, one EXTEND loop, new pline via entlast) instead of host-command emulation.
- Pre-existing dirty `lt-gui-bind` typed-radius regressions preserved untouched.

## Verification

Command (repo root):

```
uv run --no-sync python -X utf8 scripts/check_kl_export.py
```

Result: exit 0

```
PASS: real LT/CPDGX defuns with host stubs: ... one K98 multi-layer row feeds CPDG and BIENK98, and only an outward LDXKC end is extended
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run and no drawing or live entity was read
```

`git diff --check` exit 0. `uv run --no-sync ruff check scripts/check_kl_export.py`: All checks passed. The final checker and byte-integrity check were rerun after keeping `lay` local in BIENK98 and removing the redundant load-time demo / unused crossing-window test stub; both passed. LSP still has its single UTF-8 BOM and CRLF, with no bare LF.

## Not done / limitations

- **Live AutoCAD UAT NOT RUN.** No drawing opened, PLD GUI not driven, APPLOAD not run. Geometry is synthetic only.
- No commit, no staging, no branch, no host action.
- `scripts/check_cpdg_boundary.py` main not run (stale); only its evaluator import is used.
