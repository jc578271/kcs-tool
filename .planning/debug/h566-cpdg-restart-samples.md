---
status: awaiting_human_verify
trigger: "lúc tôi tắt bật lại autocad thì bị lỗi này"
created: 2026-10-21
updated: 2026-10-21
scope: source-and-offline-only
native_acceptance: not-passed
source_change: shared-calibration-provider-plus-snapshot-scalar
next_probe: native-uat-on-a-work-copy-after-a-real-restart
---

## Current Focus

hypothesis: "Confirmed. After a restart the snapshot restores the safe layer names and radii but deliberately not the two sample ENAMEs. CPDG's guard required `(gui-src \"Lý trình\")` and `(gui-src \"Dóng TK\")`, so it stopped before any geometry. CPDG itself needs only a numeric X calibration (`off`) plus layer names, not the live ENAMEs."
test: "Real gui-snap-save/load, cpg-off, cp-st-cens and the consuming source through the bounded evaluator: save in one host, load into a fresh host that shares only the native store, then match stations."
expecting: "Remembered layer names and a signed scalar calibration are usable after restart only with matching current geometry. This is a configuration-consistency check, not a drawing-identity binding or a new human approval. No ENAME persistence or LT guard weakened."
next_action: "Native UAT is PENDING. On a work copy with the fixed LSP: register the sample pair once, close and reopen AutoCAD, run H566, tick cpdg (and optionally dóng TK / mở rộng đáy k98), scan. Report the exact outcome. Do not save over the source drawing."

## Root cause (established from source)

- Emitting guard: `c:CPDG`'s cond clause that prints "Chưa chọn đủ chữ lý trình và dóng TK mẫu. CPDG dừng." It required both live sample ENAMEs via `gui-src` and a numeric `cpg-offset` of that pair. `c:BIENK98` has the identical guard ("... mở rộng đáy k98 dừng."). `c:GIUAK98` had a parallel head guard requiring a live dong pick and a live text pick.
- Snapshot design: `H566_GUI_SETTINGS_V1` stores layer lists, toggles, `cpg-rad`, `lt-rad`, LT lists, page. It intentionally stores no `*GUI-ROWS*` payload and no ENAME. After APPLOAD the rows are seeded with nil payloads; only `*GUI-LAY*` has the remembered names.
- What the scan actually consumes: `cp-st-cens` matches each Lý trình TEXT/MTEXT X to a Dóng TK curve X through `cpg-dong`/`kg-keep`; the only calibration is the signed difference `dong_x - text_x`. Text and dong layers come from `*GUI-LAY*`. The ENAMEs themselves, their boxes, and their handles are never needed by CPDG after the offset is known. `c:GIUAK98` likewise needs `off` plus the two layer names.
- The LT page is different: `lt-gui-run` and `c:CPDGX` require a fresh `*LT-TEXT-SAMPLE*`/`*LT-DONG-SAMPLE*` pair picked in that session. Those guards are genuine calibration gates for the CSV/LT calculation and were left untouched.
- Interaction with the persistence quick task: the old guards were written before persistence and were satisfiable because the user re-picked samples every session. Persistence removed that implicit re-pick without reconciling the guards.

## Symptoms

expected: The H566 settings previously registered in the GUI should remain usable after closing and reopening AutoCAD, without repeating avoidable configuration work.
actual: After restart, H566 Quét refuses to run CPDG because the station-text and design-ordinate samples are missing.
error: "Chưa chọn đủ chữ lý trình và dóng TK mẫu. CPDG dừng."
timeline: Reported 2026-10-21 after the GUI-persistence and CPDG safety changes; the first affected revision is not established.
reproduction: Configure H566, close/reopen AutoCAD, run H566, choose the two corners of a scan region. User supplied the native command transcript below. Which exact saved fields were populated is not yet established.

### Native transcript supplied by the user

```text
Command: H566
Nhấp đúp tên bên trái để đăng ký nét. Thêm quét kẻ các đường đang tick trong vùng vừa chọn.
Góc thứ nhất của vùng quét:
Góc còn lại:
Chưa chọn đủ chữ lý trình và dóng TK mẫu. CPDG dừng.
Command:
```

This transcript confirms a native precondition failure only. It does not confirm that the earlier disappearance bug was resolved, that source entities were preserved, or that native UNDO/view restoration passed.

## Constraints and Baseline

- Entered through `/gsd-debug`. Work in the existing checkout, branch v1.4; no worktree, branch, stage, commit, push, reset, stash, install, or unrelated edits.
- Source/offline-only: no AutoCAD GUI, host MCP, DWG open/read/export/modify, Office, or template modifications. Native UAT is manual and must never be auto-approved.
- Preserve all current dirty changes: GUI persistence quick `261020-wld`, nil/dead tail safety guard, VIEWCTR UCS-to-WCS fix, their regressions, and existing planning records.
- Current dirty tracked files: `.gsd/dispatch-isolation-sentinel.json`, `.planning/STATE.md`, `autolisp/hoang_566.lsp`, `scripts/check_kl_export.py`. Existing untracked debug/quick artifacts must remain.
- Keep one UTF-8 BOM and CRLF-only LSP newlines. Reuse existing helpers and the real-source bounded evaluator; no dependencies or speculative storage framework.
- Existing native profile key: `H566_GUI_SETTINGS_V1`. No ENAMEs, drawing windows, execution state, or naked geometry approvals are persisted; loaded data is read as data, never evaluated.
- If CPDG only needs safe remembered layer names, fix that dependency at the shared correct boundary. Do not weaken a genuinely necessary sample/calibration guard without understanding its consumers.
- Prior independently verified baseline: checker PASS; host-excluded pytest 603 passed / 8 deselected / 12 warnings; one BOM and 6765 CRLF. This is not native acceptance.
- Existing `.planning/debug/cpdg-scan-erases-drawing.md` remains awaiting human verification. Do not close or mark it accepted based on this new failure transcript.

## Evidence

- Native log supplied by the user: scan exits with the exact missing-samples message after restart.
- The snapshot's stored field list (`gui-snap-save`) contains no sample or offset field; `gui-snap-load` sets only `*GUI-LAY*`, `*GUI-TICK*`, radii, LT lists and page.
- Source consumers of the live samples: `cpg-offset(gui-src "Lý trình", gui-src "Dóng TK")` in the CPDG and BIENK98 guards, `cp-st-cens`, `gui-dong-dx`, `lt-gui-run`/`c:CPDGX` (LT only).
- `cp-st-cens` uses `off` only through `cpg-dong` -> `kg-keep` -> `cpg-near`; layer names come from parameters. No geometry handle or box of the sample is used by CPDG after `off`.
- RED before the fix, from the real source: after saving in one host and loading into a fresh host that shares only the native store, the saved list had no calibration (`("Dóng TK" "DONG") ("Lý trình" "LYTRINH") ("cpdg" "1") ("cpg-rad" 12.5) ...`), and `cp-st-cens` returned nil because `gui-src` was nil.
- GREEN after the fix: the same restart round-trip stores `("cpg-off" 0.6...)`, the fresh host restores it, and `cp-st-cens` returns `[[100.0, 99.0]]` with no live ENAMEs.

## Eliminated

- A missing radius or layer in the user's actual profile is not ruled out from the transcript alone. The red fixture has valid saved names and radius yet still stops because calibration is missing. That establishes the source defect; malformed or incomplete configurations must continue to fail safely.
- CPDG needing the sample entity's box, handle or colour: only the signed X difference is consumed.
- Persisting ENAMEs or rehydrating handles: not needed and explicitly rejected.
- Reusing the remembered offset blindly across drawings or after geometry edits: a stored value is accepted only when a current text/dóng pair sits exactly `off` apart (1e-6).
- Weakening the LT page guards: `lt-gui-run`/`c:CPDGX` still require their fresh per-session samples; the remembered PLD calibration is not used there.

## Resolution

root_cause: "The restart snapshot restored layer names but not the sample ENAMEs, while the CPDG/BIENK98/GIUAK98 guards demanded a live sample pair to obtain the signed X calibration. The scan commands do not need the entities, only that number and the remembered layer names, so the guard rejected a usable remembered configuration."
fix: "Added cpg-off: live samples are measured as before; otherwise the saved signed scalar must match current text/dong coordinates within 1e-6. GUI scans CPDG/BIENK98/GIUAK98 and cp-st-cens use it. Snapshot save/validation/load now include cpg-off, preserving it when no live samples exist. The PLD status displays the remembered setting; LT sample/calibration guards remain untouched. Standalone GIUAK98 still measures its explicit command-line picks, not global GUI samples. Sorted coordinate walks avoid a Cartesian match, and the iterator is local."
verification: "Orchestrator independently ran .venv/Scripts/python.exe -B -X utf8 scripts/check_kl_export.py (PASS), git diff --check (clean), and .venv/Scripts/python.exe -B -X utf8 -m pytest -q --tb=short -m 'not requires_acad and not requires_excel': 603 passed / 8 deselected / 12 warnings in 38.49s. Warnings remain ZipFile cleanup on a closed file and unsupported WMF. One UTF-8 BOM, 6810 CRLF, no lone CR/LF. No AutoCAD/DWG or native acceptance."
orchestrator_followup: "Actual-source fresh-store round trips cover negative, zero and positive offsets, missing samples, mismatching geometry/layers, live-pair precedence, later saves and invalid scalar payloads. Additional RED exposed standalone GIUAK98 ignoring valid picks: (None, ['Không đo được lệch X giữa chữ lý trình và dóng TK. dóng TK dừng.']). Corrected the CLI branch to cpg-offset(tent, ent); the real command body now passes with empty or conflicting saved calibration and makes no drawing command in the probe. PLD status displays 0.600 without writing the store or restoring LT samples. A 24-text/24-dong mismatch fixture checks at most 48 offset comparisons, not 576. This is an operation-count check, not a native timing benchmark."
files_changed: "autolisp/hoang_566.lsp (cpg-off; GUI scan guards; cp-st-cens; scalar snapshot fields; gui-stat display; standalone GIUAK98 explicit-pick preservation), scripts/check_kl_export.py (restart/calibration cases, invalid payloads, actual CLI command-body regression, read-only display and comparison-count checks)"
migration: "Older snapshots never saved the X offset. Load the fixed LSP and register the Lý trình and Dóng TK pair once so the new scalar is stored; do not guess the missing value from layer names. Subsequent restarts load that value and validate current coordinates. A coordinate match is not an identity binding or a human acceptance record."
manual_uat: "PENDING. On a work copy with the fixed LSP: register the pair once, verify the PLD X display, close/reopen AutoCAD, run H566, tick cpdg (and optionally sibling scan ticks), scan. Report the exact outcome. Native acceptance is not claimed; never save over the source."
