---
phase: 261020-wld
plan: 01
subsystem: autolisp-gui
tags: [autolisp, gui, persistence, getenv, setenv, restart]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - scripts/check_kl_export.py
status: complete
metrics:
  tasks: 1
  completed: 2026-10-21
---

# Quick Task 261020-wld: Persist H566 GUI settings across AutoCAD restarts

## Status

Offline implementation and checks complete. **Nothing was staged, committed, or pushed** (higher-level no-commit restriction). **A real AutoCAD restart/APPLOAD was not run**; only a mocked restart through the bounded evaluator was exercised. No AutoCAD/GUI operation, no DWG read/open/export, no Office/template operation, and no MCP host call was performed.

## Implementation

### `autolisp/hoang_566.lsp`

One native store: the per-user environment variable **`H566_GUI_SETTINGS_V1`**, holding one `vl-prin1-to-string` data list. Loading uses `read` (never `eval`).

New defuns (inserted after `cp-gui-join`):

- `gui-snap-lay` — normalizes one comma layer string through the existing `tb-lay-list` / `cp-gui-names` / `cp-gui-join`; returns nil when the value is not a safe non-empty layer list.
- `gui-snap-lt-ok` — accepts nil, or a `cp-gui-names` list, optionally limited to exactly one element.
- `gui-snap-save` — serializes only the safe fields and calls `setenv` inside `vl-catch-all-apply`. Fields: the seven `*GUI-LAY*` labels (`Đường tự nhiên`, `tb-noi-lab`, `K98`, `Lề GC`, `Mặt đường`, `Dóng TK`, `Lý trình`), the four `*GUI-TICK*` keys (`giuak98`, `bienk98`, `danhcap`, `cpdg`) only as `"0"`/`"1"`, `*CPDG-RAD*`/`*LT-RAD*` only when positive numbers, `*LT-TEXT*`/`*LT-DONG*` nil-or-one-name, `*LT-KL*` nil-or-name-list, and `*GUI-PAGE*` only `"pld"`/`"lt"`. A catch-all error or nil result prints one warning naming the env var; success is silent. Entities, handles, sample references, windows, execution flags, selection indexes and derived X offsets are never written.
- `gui-snap-ok` — data-only whitelist: two-element entries only, string keys, no duplicates, named keys with their allowed types/ranges, whole snapshot rejected on any violation.
- `gui-snap-load` — `getenv`/`read`/validation are each guarded; nil, empty, unreadable, or rejected input leaves every global untouched and prints nothing. On acceptance it rebuilds `*GUI-LAY*`/`*GUI-TICK*` and sets only the two radii, three LT lists, and `*GUI-PAGE*`; it never writes `*GUI-ROWS*` and creates no entity.
- `gui-snap-once` — loads only while `*H566-GUI-LOADED*` is nil, then sets the marker. Called once at end of file after every defun and the existing demo; no load-time write.

Changed:

- `gui-bind` / `lt-gui-bind` now return `T` only for an accepted change and `nil` for Enter, cancel, a status row, or a refused pick (previously `princ` could return a truthy string).
- `c:H566` calls `gui-snap-save` immediately after each `gui-show` return, before the scan/registration/page-switch `cond`; an accepted `gui-bind`/`lt-gui-bind` saves once more. Close and page switches therefore persist; a cancelled registration adds no second write.
- `c:DANHCAP` calls `gui-snap-save` immediately after the accepted `gui-lay-put` at the successful end; the early stop branches are unchanged.
- File scope: `(gui-snap-once)` at the very end.

No save was added to `gui-lay-put`, `gui-lay-add`, `gui-stat`, `gui-seed`, `gui-save`, `gui-stat-demo`, or any getter/status path. Existing sample-calibration guards and geometry behavior are unchanged.

### `scripts/check_kl_export.py`

- `drawing_host(drawing, store=None)` gained a shared mocked native store: `getenv` returns the stored string or None, `setenv` stores and returns it, a queued exception is raised by either, and every write is counted.
- `vl-prin1-to-string` is stubbed with a small printer over the real evaluated data; `read` reuses the existing `ev.read_form` parser through a bounded data decoder that maps native `nil`/`()` to None and restores string escapes. The save prints text and the load parses that same text — no Python-object bypass. Regression coverage includes a PLD-only configuration with all LT lists unset, Unicode, escaped strings, and rejection of unquoted symbols.
- `vl-catch-all-apply` handles `getenv`/`setenv`/`read`, returning a `CatchError` on failure.
- `gui-snap-load` and `gui-snap-once` were added to the existing in-place `global_defun` wrappers so their global `setq` persists, instead of being lost in the evaluator's per-call environment copy.
- `run_body` now handles parameterless defuns and returns the body value.
- `without_defun` drops `c:DANHCAP`'s inline `*error*` defun (which only restores OSMODE/undo and never touches GUI state) so the bounded evaluator can execute the real command body.
- New restart suite covers a full field round-trip into a second host sharing only the store, restored values after `gui-seed`, missing/empty/non-list/unknown-key/ENAME/bad-radius/over-long-sample/string-LT-list/bad-tick/duplicate-key snapshots, queued storage failures on save and load, the demo writing nothing, warm-APPLOAD marker behavior, rc 0/4/2 dialog returns with a scan error after the write, cancelled vs accepted PLD and LT registrations, real bind return values, and accepted vs early-stop `c:DANHCAP`.
- The PASS line now names the safe-GUI mocked-restart clause.

## Verification

| Command | Result |
|---|---|
| `.venv/Scripts/python.exe -B -X utf8 scripts/check_kl_export.py` | PASS (exit 0); `PASS: ... the safe GUI settings survive a mocked restart through H566_GUI_SETTINGS_V1` |
| `git diff --check` | clean (exit 0) |
| `.venv/Scripts/python.exe -B -X utf8 -m pytest -q --tb=short -m "not requires_acad and not requires_excel"` | 603 passed, 8 deselected, 12 warnings; 43.38s (exit 0). Host integrations excluded. Warnings: ZipFile cleanup on a closed file and an unsupported WMF image. |
| Byte check | LSP: exactly one UTF-8 BOM, 6761 CRLF and no lone LF/CR, balanced parens. Checker: UTF-8, LF, no BOM (unchanged from before). |

`scripts/check_cpdg_boundary.py` was not run; only its bounded evaluator is imported.

## Deviations

- **Rule 3 (test-harness limitation):** the bounded evaluator cannot evaluate an inline `defun`, which `c:DANHCAP` uses for its local `*error*` handler. The checker drops only that block with `without_defun` to run the real command body; the handler clears transient execution flags and restores OSMODE/CMDECHO/undo, and touches none of the settings this check persists. This is test scaffolding only — the source function is unchanged.
- `gui-snap-load`/`gui-snap-once` were added to the checker's existing in-place global wrappers (the plan anticipated extending them) rather than changing the evaluator.
- The LSP was modified with byte-level replacements so unchanged bytes, the single BOM, and CRLF were preserved; the file was not rewritten wholesale.
- Orchestrator verification found the mock parser treated `nil` as a symbol, rejecting a PLD-only snapshot with unset LT lists. That regression initially failed; the test-only decoder was corrected, the case was kept, and the full checker now passes. No production change was needed.
- GSD's schema-backed quick-task append was used for STATE. Its generated baseline HEAD reference was then labelled `uncommitted` so it cannot imply this feature was committed; commit/push steps were deliberately skipped.

## Remaining manual acceptance / limits

- **Real restart UAT not run.** The store is the Windows per-user environment variable; persistence across an actual AutoCAD APPLOAD/restart, and the native `read`/`vl-prin1-to-string` behavior on this host, remain unverified. Only the mocked restart is exercised here.
- No commit, stage, push, branch, or worktree was created. The executor touched neither planning state nor the sentinel; the orchestrator recorded the required sequential-dispatch sentinel and updated `STATE.md` with the uncommitted quick-task result. `ROADMAP.md`, config, the DCL, and `scripts/check_cpdg_boundary.py` remain untouched.
- `gui-snap-save` runs after every `gui-show` return as the plan ordered, including the 0 returned when the DCL cannot be opened; it then stores the current in-session values rather than discarding them.
