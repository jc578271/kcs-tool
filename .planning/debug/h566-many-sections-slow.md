---
status: verifying
trigger: "đã ok nhưng nếu nhiều mặt cắt thì load bị lâu. kiểm tra có phải đang quét objects bị layoff nên lag không. fix luôn cho tôi"
created: 2026-10-22
updated: 2026-10-22
offline_verification: passed
native_uat: pending
---

## Current Focus

hypothesis: CONFIRMED offline — registration and registered-row resolution repeated database selections and COM bounding-box reads per section. These repeated calls are avoidable; the exact contribution to native elapsed time, including hidden-layer selection traversal, remains unmeasured.
test: Count ssget X/C, entget, COM bbox and ssmemb calls while evaluating the real production defuns with the existing synthetic host, using 4/16/32 sections.
expecting: Eliminate per-section database/COM rereads while preserving station identity, TK calibration, exact clearance and output geometry.
next_action: none offline — native timing and result comparison on a disposable drawing copy pending

## Symptoms

expected: H566 handles many sections without multiplying expensive shared database/geometry work.
actual: User confirms current functionality works but processing/loading many sections is slow; they suspect layoff objects.
errors: No error message reported.
timeline: Reported after the H566_lytrinh marker-layer change was accepted.
reproduction: The exact native button and timing were not reported. Offline fixtures exercise c:GIUAK98, cp-reg-dongs and cpg-export over many sections; this is not an APPLOAD timing diagnosis.

## Evidence

- timestamp: 2026-10-22; registration previously called cp-reg-marks repeatedly per row and remeasured zone/prior-tag boxes. Registered-row resolution repeatedly selected and measured the same station/Text TK evidence.
- timestamp: 2026-10-22; agent baseline operation counts, before changes:

| Path / sections | ssget X | entget | COM bbox | ssmemb |
|---|---|---|---|---|
| Register 4 / 16 / 32 | 11 / 35 / 67 | 113 / 977 / 3473 | 90 / 1224 / 4752 | 16 / 64 / 128 |
| Export 4 / 16 / 32 | 21 / 69 / 133 | 228 / 2832 / 10784 | 72 / 1056 / 4160 | not recorded |

- timestamp: 2026-10-22; parent measured the final implementation after cache-safety corrections, including the complete cpg-export path and an assertion of N exported data rows:

| Path / sections | ssget X | entget | COM bbox | ssmemb |
|---|---|---|---|---|
| Register 4 / 16 / 32 | 4 / 4 / 4 | 69 / 225 / 433 | 40 / 160 / 320 | 12 / 48 / 96 |
| Export 4 / 16 / 32 | 9 / 9 / 9 | 76 / 304 / 608 | 20 / 80 / 160 | 0 / 0 / 0 |

- timestamp: 2026-10-22; adding 400 entities on an unrelated off layer adds no counted Lisp selections, entget or geometry calls. IMPORTANT: counters do not measure objects visited internally by the native ssget engine, CPU-only list loops, or elapsed time. This does not prove layoff objects cost nothing or exclude their contribution to real load time. ssget X can include off/frozen layers; calibrated hidden TK sources remain intentionally supported.
- timestamp: 2026-10-22; repeat registration leaves exactly 3N live TOP/BOTTOM/TAG markers. Existing correctness checks cover hidden source guides, original-layer XDATA, H566_lytrinh markers, generated GUIDE layers and source immutability.
- timestamp: 2026-10-22; parent reproduced a clearance regression in the initial optimization: endpoint-distance filtering ignored an old, larger tag whose real box overlaps the new tag corridor. The new mixed-size test failed with a new tag at (101,101), overlapping the old tag. Removed both 40-height proximity shortcuts and cached real tag boxes instead. Added a wide-current-style case proving a distant filled obstacle still blocks and rolls back all attempts.
- timestamp: 2026-10-22; parent added a stale-obstacle test: after re-registration, cached boxes must reference live entities only. Successful replacements now remove retired marker boxes and add the new tag box. Dynamic command-local cache bindings unwind on error/Escape; a signature contract enforces these bindings. Removed an unused resolver setq that could overwrite a caller's i under native dynamic scope.

## Eliminated / Limits

- No visibility-wide filter or tolerance increase: hidden TK guides are valid inputs, so skipping all off/frozen geometry would change accepted behavior.
- Foreign off-layer geometry does not cause extra detailed reads in the synthetic fixture. Native database traversal overhead is not ruled out.
- The measured database calls and geometry reads now scale linearly in these fixtures; total algorithmic CPU cost and native runtime are not claimed to be linear.

## Resolution

root_cause: Expensive common work was repeated once per station/registration: broad marker/evidence selections and bounding-box reads. The code evidence confirms this avoidable scaling, not an exclusive diagnosis of all native lag.
fix: c:GIUAK98 builds one owned-marker index and one live obstacle-box cache. cp-reg-one reuses them, caches actual prior/new tag boxes, and removes retired boxes only after a successful replacement. cp-st-ev reads common TK/station evidence once per scan; cp-reg-dongs dynamically binds that evidence for all its records. cp-reg-recs avoids redundant type reads. Vẽ dóng TK reuses one decoded marker list. Cache lifetime is bounded by dynamic command/function locals, including errors and cancellation. No persistent geometry cache or source/layer-state changes.
verification: All three offline checkers PASS: check_kl_export.py, check_cpdg_boundary.py and check_low_line.py. git diff --check is clean. Native LSP/DCL retain one UTF-8 BOM and CRLF only. Protected src/kcs_cli/main.py SHA256 remains ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689. No staging, commits, pushes or host operations.
files_changed: autolisp/hoang_566.lsp; scripts/check_kl_export.py; .planning/debug/h566-many-sections-slow.md; .planning/STATE.md

## Native UAT — pending, not authorized or performed

Reload the Lisp on a user-opened disposable drawing copy, repeat the same multi-section window, compare elapsed time, marker clearance/counts and KL results. Native elapsed-time gains cannot be inferred directly from reductions in synthetic operation counts.
