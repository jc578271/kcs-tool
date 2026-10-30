---
phase: quick-261030-ovt-autolisp-mo-rong-bien-k98
plan: 01
subsystem: autolisp
tags: [k98, autolisp, gui, extend, side-chain]
requires: []
provides:
  - "Separate Mở rộng biên K98 button routed through the existing guarded capture/lifecycle"
  - "Exactly two NEW outward, floor-adjacent side copies per registered section, selected from the outer K98 pair"
  - "Focused parsed-AutoLISP regression plus existing offline regressions"
affects:
  - autolisp/functions/k98-side.lsp
  - autolisp/actions/bienk98.lsp
  - autolisp/screens/pld.lsp
  - autolisp/hoang_566.dcl
  - scripts/check_kl_export.py
tech-stack:
  added: []
  patterns:
    - "Shared worker kb-extend-run with explicit bottom/sides mode wrappers"
    - "Shared outer-object role rule plus exact source-edge incidence at the outward floor endpoint"
key-files:
  created: []
  modified:
    - autolisp/functions/k98-side.lsp
    - autolisp/actions/bienk98.lsp
    - autolisp/screens/pld.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_kl_export.py
decisions:
  - "Reuse the existing BIENK98 lifecycle and EXTEND stream instead of a second drawing engine"
  - "Fix the branch nesting defect in place rather than adding a mode flag or a parallel code path"
metrics:
  duration: "resumed execution; wall time not recorded"
  tasks: 2
  commits: 0
status: complete
actuals:
  tokens: 17089
  tasks: 2
  commits: 0
plan_head_before: 34712d7d977078bc2d3586a248a84d63dee123d8
plan_head_after: 34712d7d977078bc2d3586a248a84d63dee123d8
---

# Phase quick-261030-ovt Plan 01: K98 side-extension summary

Separate Mở rộng biên K98 route now selects the two outer eligible K98 objects per registered section and copies one real side edge incident to each outward floor endpoint. Only the upper ends are extended along those lower side segments; middle objects and upper terminal tangents are not targets. This supersedes the earlier per-object full-chain interpretation, which the user rejected in native testing. The original bottom button keeps its existing behavior.

## What was verified

All checks are offline host-stub or parsed-AutoLISP checks. No AutoCAD, DWG, COM, MCP or GUI was run.

| Check | Result |
|-------|--------|
| `uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests` | OK, 1 test, 8.151 s |
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only` | PASS, exit 0 |
| `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only` | PASS (46 modules, 530 defuns), exit 0 |
| `uv run --no-sync python -X utf8 scripts/check_low_line.py` | PASS, exit 0 |
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py` (full, run once after the fix) | PASS, exit 0 |
| `uv run --no-sync python -X utf8 scripts/check_autolisp.py` | PASS, 47 files, 186 ms |
| `git diff --check` | exit 0 |

The full regression's final PASS includes the real BIENK98 four-profile station case (two outward bottom copies), the shared CPDG/K98 classification case, and the later busy-host error-handler case.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Sides branch swallowed the bottom route (misplaced closing parenthesis)**
- **Found during:** full `scripts/check_kl_export.py` run; it failed at the existing bottom-extension case with `FAIL: []`.
- **Issue:** the `(if (= side-mode "sides") ...)` form had no `else`. The `foreach b` body never closed, so the layer preflight and cleanup became extra `foreach b` body forms, the bottom `progn` became an extra body form of the sides `progn`, and the bottom route was unreachable. In sides mode the bottom logic also ran.
- **Fix:** closed `foreach b` before the layer preflight, kept the sides `progn` as the `then` branch and the bottom `progn` as its `else`, and rebalanced the trailing closers. No new flags or code paths.
- **Files modified:** `autolisp/actions/bienk98.lsp`
- **Commit:** none (commits forbidden by this workflow)

**2. [Rule 1 - Bug] Isolated error-handler fixture lacked the new `opname` local**
- **Found during:** the next full run, after fix 1, which then failed with `FAIL: 'opname'`.
- **Issue:** the harness extracts the production `*error*` body and evaluates it with a synthetic local environment. The handler now prints `opname`, which the fixture did not bind.
- **Fix:** added `"opname"` to that isolated fixture's inputs. Production behavior and all assertions are unchanged.
- **Files modified:** `scripts/check_kl_export.py`
- **Commit:** none

## Preserved behavior

- Source entities, their layers, pre-existing `H566_*` outputs, role classification, CPDG/K98 boundary, DAP/K95 and low-line behavior remain covered by the existing assertions, which were not weakened.
- The bottom button still produces exactly two outward LDXKC floor copies with its existing pick tokens and one owned undo group.
- Side outputs are `H566_<source layer>`, current color, open LWPOLYLINE; only upper ends are selected for EXTEND.
- Changed LSP/DCL files retain one UTF-8 BOM and CRLF line endings.

## Known Stubs

None.

## Scope notes

- No git commits, staging, branch switches, deployment or host operations were performed.
- `.claude/settings.json` and `scripts/check_autolisp.py` were left untouched.
- Offline PASS is not native acceptance. Manual native UAT remains pending and must be done later on a disposable drawing copy: verify both complete side overlays follow every bend, preserve lower ends, extend only upward, leave sources and old results untouched, undo together, and that the old bottom button behaves as before.

## Follow-up: native floor-run refusal (2026-10-30)

The first reported native run read 13 sources but refused `bien-day-noi-mo-hoac-khong-o-giua`; the earlier offline completion above was not native acceptance. Follow-up is tracked in `.planning/debug/k98-side-floor-refusal.md` (`awaiting_human_verify`).

`kb-side-chains` no longer requires the global `kb-floors` set to be one contiguous interior run. It takes the consecutive steep runs at the two ordered ends, before the first and after the last predominantly-horizontal edge; intermediate steps are not copied. Bottom helpers and the old bottom action are unchanged. Horizontal ordered ends and unsupported source geometry still refuse; the actual failing source vertices are not known from the screenshot/log.

A synthetic stepped-connector regression reproduced the exact refusal before the fix and passed afterward: 8 expected copies, the specified terminal chains extended upward, sources and prior output unchanged. Focused `K98SideExtensionTests` PASS (~8.1 s), static checker PASS (47 files), BOM/CRLF and `git diff --check` PASS. The full KL/GUI/layout/low-line checks in the earlier table were NOT rerun for this narrow helper fix. No AutoCAD, deployment or commit; the user's drawing still requires manual verification.

### Native retest failed; investigation reopened (2026-10-31)

The user reloaded 46 modules from `C:\h566` and still received `bien-day-noi-mo-hoac-khong-o-giua` with 13 sources, 0 skipped. Read-only byte comparisons show the deployed `functions/k98-side.lsp` and `actions/bienk98.lsp` match the repository. The preceding synthetic GREEN did not resolve the actual native issue. Production-reader inspection disproved the segment-order hypothesis: consecutive edges retain source vertex order. The remaining refusal is a predominantly-horizontal first and/or last edge, but the actual source vertices are unknown. The helper now logs the exact branch, source handle/layer/type and ordered edges using native decimal drawing coordinates (`rtos`, precision 8; no int32 scaling). This is diagnostics only, NOT a geometric fix. Final static PASS (47 files), focused PASS (2 tests, 9.533 s, including survey-scale coordinate text), BOM/CRLF and diff check PASS. `C:\h566` is a separate installation and has NOT been updated by this session; diagnostic helper installation/reload and the resulting source log are needed next. No full regression or host operation; native acceptance remains FAILED, not granted.

### Exact native blocker fixed offline (2026-10-31)

The user supplied the diagnostic: source handle `2748996`, layer `TK-DBO-1803-Mc kết cấu nền mã 3`, one LWPOLYLINE edge `(431853.75434913,2442082.30852976)>(431856.15420945,2442082.18218087)`. This is a single predominantly-horizontal stroke with no side, not a complete two-sided profile. Requiring every source to be a full profile made this one irrelevant source veto all 13.

`kb-side-chains` now returns nil/no reason only for a validated nondegenerate all-horizontal-dominant source with continuous segments. The side worker counts that as skipped, while genuine errors and their diagnostics still refuse. Existing two-side extraction, native EXTEND/readback and bottom route are unchanged. BOTH `functions/k98-side.lsp` and `actions/bienk98.lsp` must be loaded/updated; neither was deployed by this session.

The exact native source reproduces RED then safely skips GREEN with its entity unchanged. A captured/in-radius flat source added below the test profiles preserves all 8 full output-coordinate oracles and the exact new-entity EXTEND tokens, prints one skip, and leaves every original/prior output unchanged. An all-flat batch creates nothing, calls no EXTEND, and reports 4 skips. Final static PASS (47 files), focused PASS (3 tests, 11.407 s), layout PASS (46 modules/532 defuns) and diff check PASS. No full KL/AutoCAD/commit. This fixes the supplied blocker offline, not proof that the other 12 unknown native sources work; native retest remains pending.

### Clarified two-outer-side selection (2026-10-31, current contract)

The user confirmed creation now works but rejected the 6 outputs: they want exactly one floor-adjacent outward side from each of the TWO outer K98 objects, not upper-terminal tangents or middle objects. The earlier 6/8-output per-profile interpretation is superseded.

Side mode validates the captured/station-owned source population, excludes all-floor strokes from eligibility, reuses `cp-k98-class` for the outer LDXKC pair, and copies the single real upward edge incident to `kb-bottom`'s outward floor endpoint. It extends that two-vertex copy along its lower side direction. Middle/TC objects and inward sides get no output; ambiguous or absent floor-side incidence refuses with source identity. Original bottom helpers/command and copy readback are unchanged. Obsolete terminal-chain extraction was removed after tracing all callers; the native flat-source regression now exercises the live eligibility path. No new geometry engine, source repairs or tolerance changes.

Final offline evidence: synthetic bent-top/reversed-order profiles produce exactly `(-10,-20)→(-10,-18)` and `(16,-20)→(16,-18)`, never the old upper tangents or middle outputs. Exact ENAME/pick-token, open PLINE/layer/color, source/prior-output, Undo/system-variable/persisted-setting assertions pass. Exact native horizontal source remains excluded safely; an all-flat batch skips without a false no-object error. Static PASS (47 files, 183 ms); focused PASS (3 tests, 10.187 s); GUI-routing PASS; layout PASS (46 modules/536 defuns); diff check and BOM/CRLF PASS. Earlier full KL results above are historical; no full KL was rerun for this correction. The combined checks completed successfully after backgrounding at 60 seconds.

Both `functions/k98-side.lsp` and `actions/bienk98.lsp` need manual installation/reload. No `C:\h566` write, AutoCAD execution, commit or native approval. Six previously created wrong outputs are not automatically removed; use a disposable copy without those old outputs for native comparison.

### Same six-output log; installed files verified current (2026-10-31)

The user still reports 6 outputs/10 skips. Read-only comparison now shows k98-side.lsp, bienk98.lsp, station-roles.lsp and k98-layers.lsp in C:/h566 are byte-identical to the repository; no further copying is needed. No duplicate definitions of the main worker/class/wrapper were found there. The remaining next step is explicit same-drawing LOAD of those four files with a visible marker, then H566 on a disposable copy; active in-memory definitions have not been observed, so stale runtime/override is not confirmed. No further geometry changes, deployment or native approval in this continuation; debug status awaiting_native_reload_check.
