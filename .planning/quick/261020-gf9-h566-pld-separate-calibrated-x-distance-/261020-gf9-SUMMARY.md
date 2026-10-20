---
phase: 261020-gf9
plan: 01
type: execute
status: complete
commits: user-requested commit-all
completed: 2026-10-20
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
---

# Phase 261020-gf9 Plan 01: PLD separate Khoảng cách X row Summary

The PLD tab now shows the signed calibrated X distance as its own read-only status row
immediately after Dóng TK, and Dóng TK / Lý trình carry only their layer text.

## Changes

### `autolisp/hoang_566.lsp` (one BOM, CRLF only preserved; three hunks)

- `gui-seed`: after the seed append loop, rebuilds `*GUI-ROWS*` once. It drops any
  existing `Khoảng cách X` row, keeps every other row and its payload, and inserts a
  fresh `(cons "Khoảng cách X" nil)` immediately after the `Dóng TK` row. If `Dóng TK`
  is absent the fresh row is appended. A second call leaves exactly one such row in
  that position. It does not call `gui-lay-put`, `gui-src`, or `gui-dong-dx`.
- `gui-stat`: a first `cond` clause handles `Khoảng cách X` before the kept-layer
  branch and before `entget` / `gui-lay-get` / `gui-lay-put`. It calls the existing
  `gui-dong-dx` through `vl-catch-all-apply` and returns `(rtos dx 2 3)` for a number
  (zero included), `""` otherwise. The `kc=` suffix clause was removed, so Dóng TK and
  Lý trình return their layer text only.
- `gui-bind`: a `Khoảng cách X` clause before the `entsel` fallback only `princ`s the
  same read-only sentence the Ly Trinh tab uses. It does not pick or `setq` anything.
- Unchanged after Git line-ending normalization: everything outside `gui-seed`,
  `gui-stat`, and `gui-bind`, including `gui-dong-dx`, `gui-src`, `gui-fill`,
  `gui-stat-demo`, `c:GIUAK98`, and all LT/KL/area/radius defuns.
  `autolisp/hoang_566.dcl` is untouched.

### `scripts/check_kl_export.py`

- HELPERS now include `gui-seed gui-stat gui-bind gui-dong-dx gui-src gui-fill
  tb-noi-lab gui-lay-get gui-lay-put`; the geometry helpers they call were already
  loaded.
- Host stubs added: `wcmatch` (fnmatch, enough for `Quét*`), `subst`, `entsel` through
  the existing pick queue, and `start_list` / `add_list` / `end_list` / `set_tile`
  recording the two list columns. `vl-catch-all-apply` now treats a nil argument list
  as no arguments, matching AutoLISP, so the real `gui-dong-dx` can be called with no
  args. `rtos`, `vl-catch-all-error-p`, and evaluator scoping are unchanged.
- New checks cover: seed idempotence (seven labels, one status row, immediately after
  Dóng TK); an already-loaded session keeps both sample entities and loses a stale
  trailing status payload; registration through the real `gui-bind` / `entsel` path
  for signed 20 / -20 / 0 across left TEXT, justified TEXT (group 11), and MTEXT
  (group 10) with alignment X different from the bbox; `gui-stat` equals
  `gui-dong-dx` and `rtos` 2 3; Dóng TK and Lý trình are their layer text with no
  `kc=`; an open polyline dóng uses the endpoint-average X; a shown 20.000 changes
  after moving the alignment with no stored distance; `gui-fill` label order and
  status column; a status double-click prompts nothing and changes no `*GUI-*` /
  `*LT-*` global; another role (K98 TC) still binds and only that row changes; blank
  for missing, deleted, circle-dóng, and non-text station samples; the status call
  works with `gui-lay-get` / `gui-lay-put` removed from the helper map.
- The PASS line names the PLD Khoảng cách X row. All pre-existing LT/KL/CPDGX
  assertions are preserved and pass.

## Verification (offline only)

| Command | Result |
|---|---|
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py` | PASS, exit 0 |
| `uv run --no-sync ruff check scripts/check_kl_export.py scripts/check_cpdg_boundary.py` | All checks passed |
| `uv run --no-sync ruff format --check scripts/check_kl_export.py` | already formatted |
| `git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py` | clean, exit 0 |

The parent independently reran the four verification commands above; all passed.
The checkout LSP has exactly one UTF-8 BOM and 6440 CRLF against 6440 LF line
feeds (CRLF only).

An additional raw-byte comparison against `git show HEAD` initially failed because
Git stores this LSP as LF while the Windows checkout uses CRLF (`git ls-files
--eol`: `i/lf w/crlf`). With only those line endings normalized, comparing the
whole source after removing the three edited defuns passed. The same comparison
confirmed the DCL and legacy checker are unchanged. This was a comparison-method
correction, not a source change or a failed behavioral regression.

## Limitations

- Bounded offline evaluator with stubbed host and synthetic entity pairs. AutoCAD was
  not run; no DWG/DXF was read; no native `entsel`, dialog, or APPLOAD behavior was
  exercised. No native UAT is claimed.
- `scripts/check_cpdg_boundary.py` was not run for behavioral proof. Its known
  pre-existing failure (`missing defuns: cp-gui-seed, cp-gui-rows`) is unrelated and
  was left untouched.
- Nested helper calls still copy the environment, so a `gui-lay-put` inside `gui-stat`
  does not persist. The checks assert the returned status string and the
  `*GUI-ROWS*` update made through `run_body`.
- Blank cases use a circle dóng and a non-text (LINE) station sample; native geometry
  rules were not expanded merely to satisfy a test.

## Commits

Implementation initially remained uncommitted on
`e91147fc2de7ed0c654ab46471962c3a2e5172be`. The user subsequently requested
`commit all`; all pending source, checker, planning, and isolation-sentinel
changes are included in this follow-up local commit. No push.

The executor left STATE and the isolation sentinel alone. The orchestrator
refreshed the sequential-dispatch sentinel and recorded completion in STATE
through the schema-backed quick-task append. Its commit cell was initially
`uncommitted` and now reads `this commit` for the user-requested commit-all.
The offline regression, lint, format, and whitespace checks were rerun before
staging and passed. Native AutoCAD UAT remains unperformed. ROADMAP, the DCL,
and `scripts/check_cpdg_boundary.py` were not edited.
