---
phase: 261020-fjs
plan: 01
status: complete
type: execute
duration: ~15 min
files_changed:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
commits: user-requested commit-all
---

# Quick task 261020-fjs: Ly Trinh calibrated horizontal distance

Added a read-only "Khoảng cách X" status row to the Ly Trinh tab. It shows the
signed `cpg-offset` result of the registered text and dóng samples with
`rtos` mode 2, 3 decimals, and a blank string when either sample is missing,
deleted, or not numeric.

## Changes

- `autolisp/hoang_566.lsp` — only `lt-gui-rows`, `lt-gui-stat`, `lt-gui-bind`:
  - rows are now Lý trình, Dóng TK, Khoảng cách X, KL, Bán kính.
  - `lt-gui-stat` calls `cpg-offset` on `*LT-TEXT-SAMPLE*` / `*LT-DONG-SAMPLE*`
    per fill; no star global or cache was added.
  - `lt-gui-bind` whitelists the label and handles it in a read-only clause
    before the KL else: no `cpg-pick`, `tb-pick`, `entsel`, `getpoint`, or
    registration `setq`.
- `scripts/check_kl_export.py` — `lt-gui-stat` added to `HELPERS`; new
  `row_index` helper resolves row indexes from real `lt-gui-rows`; existing
  hardcoded 0/1/3 picks replaced; tests added for +20/-20/0 status strings,
  initial/deleted/cleared-sample blank status, status-row click leaving all
  stores, prompts, files, and lines untouched, and KL registration leaving
  `*LT-RAD*` unchanged.

Unchanged: DCL, matching/export/radius/`cpg-offset` code, `rtos` stub,
`scripts/check_cpdg_boundary.py`, all prior dirty BIENK98/PLD hunks.

## Checks (offline only)

- `uv run --no-sync python -X utf8 scripts/check_kl_export.py` — PASS; PASS line
  now names "read-only calibrated X status".
- `uv run --no-sync ruff check scripts/check_kl_export.py scripts/check_cpdg_boundary.py` — All checks passed.
- `uv run --no-sync ruff format --check scripts/check_kl_export.py` — already formatted.
- `git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py` — clean.
- LSP verified: one UTF-8 BOM, 6421 CRLF line endings, no lone LF.
- `scripts/check_cpdg_boundary.py` was not run; its known missing
  `cp-gui-seed` / `cp-gui-rows` failure is unrelated.

## Caveats

- Implementation initially remained uncommitted. The user subsequently requested
  `commit all`; all pending changes are included in the follow-up local commit.
  No push.
- Native AutoCAD UAT (APPLOAD, real DWG, dialog double-click) was not
  performed. The offline checker is not native acceptance.
- `scripts/check_kl_export.py` is untracked in this checkout, so the
  `git diff --check` invocation does not inspect it; `ruff format --check`
  covered that file.
