---
status: awaiting_human_verify
trigger: "tôi có test và sau khi quét zone  nó đang bị freeze, con trỏ chuột xoay vô cực (bị lag)"
created: "2026-10-18"
updated: "2026-10-18"
source_commit: 5353956d0d21613c7570bcb113c48802d3f1f8bb
scope: source-and-offline-only
native_acceptance: unperformed
---

## Current Focus

hypothesis: Confirmed source performance defect: CPDG repeatedly scanned all role-layer curves and fetched their host bounding boxes inside the cell/seed loops. This is compatible with the reported post-window freeze, but the user's actual stall location and elapsed time are unknown. Native BOUNDARY/UNDO and other expensive finite geometry work remain possible causes.
test: Source/call-site inspection, bounded evaluation of actual decision helpers with host stubs, comparison of old/new role selection and order, and the existing offline regression checker. No AutoLISP or host execution.
expecting: Role-layer records are gathered once per populated role and reused for cell filtering; this reduces repeated host work without changing U eligibility, role walls, result layers or undo decisions. Native responsiveness still requires human evidence.
next_action: Ask the user to test on a new work-copy DWG, reload exactly D:/cty566/kcs-tool/autolisp/hoang_566.lsp, manually LAYOFF natural ground, and run H566/CPDG on the same registrations/window. Request elapsed post-window time, final command log, output presence, and whether Esc recovers the host if it still stalls. Do not run a host tool here.

## Symptoms

expected: After selecting a CPDG zone, the command should finish scanning the registered U LDXKC/TC layers and create the intended outlines or report why a region cannot be bounded; it must not trim natural ground.
actual: User reports AutoCAD freezes after scanning/selecting the zone, with an indefinitely spinning pointer/lag.
errors: No new transcript, last progress message, or error string supplied. Do not infer absence of errors.
timeline: The report follows the BO-only change (source 8a4af28, docs 83c99f2). The actual LSP loaded in the host is not independently confirmed; no successful BO-only native run is established.
reproduction: Run H566/CPDG and scan a zone, then observe the reported freeze. Exact layers, zone size, entity count and native prompt are unknown.

## Baseline and Constraints

- Investigation baseline: D:/cty566/kcs-tool, branch v1.4, HEAD 83c99f25963824a3170bc362230e212d4a0e6f47.
- GSD debug workflow active. init.debug: debugger_model=haiku, tdd_mode=false, commit_docs=true.
- Live isolation resolved harness-worktree, then worktree.base-check degraded with fork-ref-unknown. Work sequentially with ISOLATION=none; no worktree, branch or remote changes. Only the GSD resolver refreshes its own sentinel before dispatch.
- NO AutoCAD GUI/MCP, Civil 3D, COM, native LISP execution, APPLOAD, DWG reading/opening/analysis/export/save, or deployment to C:/h566. This user's failed test report is NOT host authorization.
- NO package installs/sync, permission/config/CLAUDE changes, external uploads, fetch/push, or delegation to bypass restrictions/denials.
- Preserve BO-only: no natural-ground input, trim, BREAK, stash, isolation or automatic layer on/off. User controls LAYOFF manually.
- Preserve PLD/DCL/H566 routing, two U roles, result layers 566_CPDG_LDXKC and 566_CPDG_TC, >=3 native-segment U seeds, short role-layer wall candidates, exact U centers, and owned/changed/idle/confirmed-Begin-and-End undo guards.
- LSP/DCL retain one UTF-8 BOM and CRLF. No reserved T local.
- Preserve the pre-existing modified .gsd/dispatch-isolation-sentinel.json, untracked .planning/debug/cpdg-boundary-invalid-point.md and untracked .planning/quick/261018-hws-cpdg-independent-dcl-dialog-for-tim-grou/. Do not edit/stage/restore/delete them. A prior sentinel restore was denied; no alternative cleanup is permitted.
- Earlier Invalid-point debug remains awaiting_human_verify. No native BO/undo/UAT pass is implied by this fix.
- Checkpoints stay manual: ask the actual user and wait, never auto-select or treat an agent report as approval.
- Global review routing: formal reviews use gsd-review; never caveman:cavecrew-reviewer or guessed unlisted skills.
- Commit only current-task files, ending with Co-Authored-By: Claude Code <noreply@anthropic.com>. No push.

## Evidence

- timestamp: "2026-10-18"
  checked: Actual human report, preserved verbatim in trigger.
  found: Freeze/spinning cursor after zone scanning; no new native prompt, command log or timing provided.
  implication: Source performance can be investigated offline, but the particular host stall is not diagnosed by the report alone.
- timestamp: "2026-10-18"
  checked: bc-gather and pre-fix CPDG callers.
  found: bc-gather uses ssget X with entity-type/layer filters and fetches bc-ent-box (VLA bounding box) for each matched object before testing the window. cp-role-items gathered once per role; cp-wall-items repeated the role gather inside the per-seed loop. A separate per-job gather checks the output layer.
  implication: Source-layer host work scales with seed count times all matched role-layer entities, even for a small selected zone. That repeated host work is a confirmed performance defect, not proof of this drawing's freeze cause.
- timestamp: "2026-10-18"
  checked: Pre-fix wall and seed selection semantics.
  found: Both helpers consumed the all-records list from bc-gather, i.e. records satisfying bc-meet before its size filter. Exact source-layer membership and native U eligibility are checked afterwards.
  implication: Caching the role-layer records and applying the same bc-meet filter preserves the selected data; seed scan order must also be preserved.
- timestamp: "2026-10-18"
  checked: Source fix 5353956 and orchestrator comparison against 83c99f2.
  found: Added bc-records, guarded against nil layers. c:CPDG computes ldx-rec/tc-rec once, passes them to cp-role-items, carries them in jobs, and filters through cp-wall-items without re-gathering source layers. Only cp-role-items, cp-wall-items and c:CPDG changed, with bc-records added. Other helpers, PLD/H566 routing, DCL, boundary calls, native U gate and undo helpers match the baseline after newline normalization.
  implication: The fix removes repeated source-layer host enumeration, not every drawing-wide query or every possible long-running operation.
- timestamp: "2026-10-18"
  checked: Orchestrator bounded helper evaluation using host stubs.
  found: Actual old/new cp-role-items produce the same eligible U records in the same order with short and foreign-layer candidates rejected. Actual bc-records with nil layers returns nil without selecting. The existing checker exercises cached wall filtering, short-cap retention, foreign/far rejection and empty-role/fallback behavior, plus prior undo safety checks.
  implication: Offline data-routing equivalence evidence only; no native geometry, timing or cancellation was exercised.
- timestamp: "2026-10-18"
  checked: Independent orchestrator verification.
  found: The existing checker, Ruff check, Ruff format check and scoped git diff --check passed. The debugger also reported three in-memory mutation rejections; the orchestrator did not independently rerun those mutations. LSP syntax/BOM/CRLF checks passed.
  implication: Source/check regressions covered by those checks pass. Human host verification remains open.

## Hypotheses and Limitations

- Loop inspection did not identify a nonprogressing Lisp counter loop. Finite-looking loops and call-graph enumeration do NOT prove that native calls return or that all source work is acceptably bounded. Do not claim all nontermination or the user's host freeze has been ruled out.
- cp-ring/cp-free can still do substantial finite geometry work on many segments; this fix does not measure or change that path.
- The per-job output-layer bc-gather remains. Prior results may be present; the current freeze report supplies no outline count. The older zero-outline log is not evidence about this new run.
- Native -BOUNDARY/UNDO may independently stall. No timing, native cancellation or result geometry was observed here.
- No progress messages were added. A repeated freeze may therefore still require the last command log and Esc behavior to narrow down the stage.

## Manual Checkpoint — Pending

1. Use a NEW work-copy DWG, never save over the source. Reload exactly D:/cty566/kcs-tool/autolisp/hoang_566.lsp manually; DCL is unchanged. This workflow performed no APPLOAD or DWG action.
2. Manually LAYOFF natural ground, then run H566 -> CPDG with the same U LDXKC/TC registrations and window.
3. Report whether it finishes, approximate elapsed time after window selection, the final command log, and whether the two output layers contain the intended outlines.
4. If still busy, try Esc if the host accepts input and report whether it recovers. Do not assume Esc success proves which stage stalled; do not blindly send an additional U or force-close unsaved work.
5. No human has answered this checkpoint. Status remains awaiting_human_verify.

## Resolution

root_cause: "Confirmed source performance defect: repeated drawing-wide role-layer gathering and bounding-box calls inside cell/seed processing. Compatibility with the reported freeze is established, but the user's actual native root cause is not confirmed."
fix: "5353956 caches source-layer records once per populated role and reuses them for seed/cell wall filtering. Output-layer checks remain per job; no native performance guarantee is claimed. BO-only behavior, role outputs, U gate, original seed centers and undo safety are preserved."
verification: "Offline checks pass. Parent compared protected source and bounded old/new role filtering/order. AutoCAD, DWG access, native BO/undo/cancellation/timing and UAT remain unperformed. Checkpoint unanswered."
commits:
  - 5353956
files_changed:
  - autolisp/hoang_566.lsp
  - scripts/check_cpdg_boundary.py
