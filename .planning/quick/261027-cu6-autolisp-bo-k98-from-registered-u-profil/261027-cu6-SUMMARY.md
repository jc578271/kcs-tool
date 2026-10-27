---
phase: quick-261027-cu6
plan: "01"
subsystem: autolisp + offline verifiers
tags: [autolisp, k98, cpdg, boundary, offline-tests]
status: complete
commit: uncommitted
native_uat: not_run
requires: [registered station/radius markers, saved K98 input layers, pre-run CPDG/K98 result outlines]
provides: [c:BOK98, op_bok98 button, shared cp-bo-run(kind) worker, K98 seed/skip/colour rules]
affects: [c:CPDG, h566-retag, kl export selected layers]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_cpdg_boundary.py
    - scripts/check_kl_export.py
    - scripts/check_h566_registration_perf.py
decisions:
  - K98 seed is the actual U floor line at its span midpoint raised a fixed 0.01 drawing unit; never the U box centre and never scaled by the U diagonal.
  - One shared cp-bo-run(kind) lifecycle; c:CPDG and c:BOK98 pass explicit "CPDG"/"K98" modes.
  - Local exclusion uses actual closed-outline segments (cp-inside/cp-hit) with role + station owner + drawing-space matching; bbox is not evidence.
  - New results use ACI 5 (CPDG) and ACI 6 (K98) through the single h566-retag setter; H566_BO stays ACI 7.
metrics:
  completed: 2026-10-27
actuals:
  tasks: 2
  commits: 0
---

# Quick 261027-cu6: bo k98 from registered U profiles

One-liner: A new **bo k98** drawing-page button builds K98 boundaries from each registered U's real floor midpoint (fixed +0.01), skips only matching local CPDG/earlier K98 regions, and writes separate `566_K98_LDXKC`/`566_K98_TC` layers in purple ACI 6 through the existing native-boundary lifecycle.

## What changed

- `autolisp/hoang_566.lsp`
  - Added `cp-mat-aci`, `cp-k98-map-lay`, `cp-k98-bot`, `cp-k98-bot-jobs`, `cp-out-buckets`, `cp-out-at`, `cp-k98-taken`; generalized `cp-out-recs(recs lays)` and `cp-lay(name aci)`.
  - Extracted the former `c:CPDG` lifecycle into `cp-bo-run(kind)`; `c:CPDG`/`c:BOK98` are thin explicit-mode wrappers. The worker rejects any other kind and keeps the existing gather/grid/cell/pocket, 2000-job cap, owned UNDO group, idle/cancel checks, view snapshot/restore, HPGAPTOL and system-variable cleanup.
  - K98 snapshots CPDG and K98 results, tests the shifted seed against same-role/same-owner/same-space closed outlines (actual segments; unreadable geometry conservatively suppresses), and excludes both K98 result layers from wall sources.
  - `h566-retag` now sets ACI 5/6/7 by layer; setting the ACI clears inherited TrueColor.
  - `gui-actions`/`gui-op` dispatch literal `bok98` to `c:BOK98`; `kb-floors` was extracted from `kb-bottom` without changing its order/fallback semantics.
- `autolisp/hoang_566.dcl`: added `op_bok98` labelled `bo k98` in the existing Vẽ hình operation row.
- `scripts/check_kl_export.py`: new runnable `case_bo_k98` and `case_bo_k98_colors` (12 + 5 synthetic hosts) covering fixed floor rise on a 30-wide/0.15-thin U, reversed vertices, missing/competing floors, real button capture/dispatch, CPDG inside/contact/concave/wrong-role/other-space cases, prior-K98 duplicate and concave no-skip, CPDG-after-K98 mode isolation, wall-layer exclusion, ACI 5/6/7, layer creation, and per-layer KL export. Existing shared-worker tests were adapted to `cp-bo-run`; CPDG expectation moved from white to blue.
- `scripts/check_cpdg_boundary.py`: structural checks/loads now target `cp-bo-run`; wrappers assert `"CPDG"`/`"K98"`.
- `scripts/check_h566_registration_perf.py`: recaptured only `export_equivalence_digest` to **812 / 33be0418…** (see deviation 2).

## Verification (all exit 0, offline only)

- `uv run --no-sync python -X utf8 -c "… case_bo_k98(); case_bo_k98_colors()"` — PASS.
- `scripts/check_cpdg_boundary.py` — PASS.
- `scripts/check_kl_export.py` — PASS (full suite).
- `scripts/check_h566_activex.py` — PASS.
- `scripts/check_low_line.py` — PASS.
- `scripts/check_h566_registration_perf.py` — PASS, including unchanged independent work/CSV/diagnostic hashes.
- `git diff --check` — clean (only the pre-existing GEMINI.md CRLF notice).

## Deviations from Plan

1. **Seed offset corrected to a fixed 0.01** (coordinator refinement): the planner's `max(0.01, 1% diagonal)` would rise 0.30 on a 30-wide thin U and jump into a CPDG region above a 0.15-thick K98. `cp-k98-bot` now always raises exactly 0.01; a wide/thin regression asserts it.
2. **Aggregate oracle recaptured**: 792 → 812. Re-running the unchanged HEAD tree gave 795 / fe0d5702…, so 3 of the delta predate this change; the two new cases contribute 17 hosts (12 + 5). Independent export hashes were not altered.
3. **TrueColor clearing** relies on the existing `vla-put-Color` ACI setter (which clears TrueColor) rather than adding an unverified `ColorMethod` write.
4. **Sloped-floor correction after execution**: the first implementation rejected a split sloped bottom because its segments had different midpoint elevations. A runnable probe reproduced the failure. The final helper sorts floor segments into one connected chain and reads its height at the horizontal midpoint, supporting split straight and asymmetric two-slope floors in either vertex direction; disconnected/overlapping floors still refuse. Added actual-Lisp checks in the existing five-host seed fixture and restored local `sa` declarations in both bottom helpers. The K98 completion message now names K98 rather than CPDG. The aggregate diagnostic checker correctly went red after that message change; the recaptured 812-host digest is `33be0418fdcc7ef5d239461b6084fd8372a3ca76fa8920e9ce9a30a0d6c7ad36`, with the independent fixed-export hashes unchanged.

## Known Stubs

None.

## Not run / unresolved

- Native AutoCAD UAT is **not performed**: no AutoCAD MCP/COM/GUI, DWG read/save, or real BOUNDARY/UNDO was used. Synthetic evidence does not prove native geometry, undo restoration, or visible color.
- No git staging/commit/push was performed; the five implementation files remain uncommitted alongside pre-existing unrelated changes (`GEMINI.md`, `.gsd/dispatch-isolation-sentinel.json`, untracked `docs/cong-hop-hcds.md`).
- Edge cases left conservative: disconnected/overlapping floor segments, an unreadable result outline, or unknown drawing space suppresses/refuses rather than guessing.
