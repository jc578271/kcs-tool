---
status: resolved
trigger: "quét cao độ bị lỗi, lúc tôi ấn thì bị back về màn gui h566, fix cho tôi"
created: 2026-10-26
updated: 2026-10-26
---

## Current Focus

hypothesis: Confirmed and fixed. The TK calibration requirement itself is correct (live Dóng TK/Text TK sample pair, else the saved scalar). The defect was that lt-gui-quad-run had no recovery when both were absent, so it printed and returned to the GUI loop.
test: RED/GREEN through the bounded evaluator with nil calibration plus queued real entsel picks, a cancelled pick, only one missing row, and saved zero/signed scalars; then all five offline checkers.
expecting: Missing calibration now recovers through the station page's picker, measures and saves the signed offset, and scans; cancel writes nothing; numeric values never prompt.
next_action: Offline fix and all five checker runs complete, including missing-calibration recovery and whole-attempt cancellation rollback. Native AutoCAD UAT NOT run; the user can reload the Lisp and perform the real sample picks. No commit, push or checkpoint approval.

## Symptoms

expected: Clicking Quét X/cao độ proceeds to scanning with valid calibration, or provides an immediate way to supply the required sample instead of just returning to the H566 GUI.
actual: Clicking the scan returns to the H566 GUI without scanning or writing a file.
errors: |
  Command: H566
  Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
  [H566 time] XH/gui-va-hieu-chuan-TextTK: 0.000s
  Chưa có hiệu chuẩn Text TK/Dóng TK. Quét X/cao độ dừng, không ghi file.
  [H566 time] XH/tong-GUI-gom-chon-vung-va-hop-file: 0.016s
  Command:
timeline: Reported after the collinear-vertex fix; the exact calibration/sample history is unknown.
reproduction: Run H566 and click Quét X/cao độ when cpg-tk-off has no numeric result.

## Initial Evidence

- lt-gui-quad-run at autolisp/hoang_566.lsp:6335 calls cpg-tk-off and stops with the exact message at :6350 if it is not numeric. c:H566 :6426 then loops back to gui-show. ltq-report :6110 independently validates its scalar argument; this safety gate must remain.
- cpg-tk-off :5147 reads the independent live Dóng TK/Text TK pair via gui-src and cpg-tk-offset, then falls back to *CPDG-TK-OFF*. Station offset *CPDG-OFF* is a different calibration, not a substitute.
- gui-field-pick :4212 uses cpg-pick for samples and invalidates offsets on accepted source changes; gui-tk-dx :4357 measures the current sample pair. gui-snap-save/load and sample row persistence need tracing.
- Existing evaluator and GUI regressions in scripts/check_kl_export.py execute real Lisp defuns. Most quad tests pre-seed *cpdg-tk-off* = 0, so missing-calibration interaction is not exercised.

## Constraints

- GSD debug invoked before edits. No commit/push or automatic documentation commit is authorized.
- Preserve all pre-existing uncommitted changes from the collinear-vertex task: autolisp/hoang_566.lsp, scripts/check_kl_export.py, scripts/check_h566_registration_perf.py, and its debug note. Do not revert/overwrite them.
- No DWG/AutoCAD/GUI/Office operations by this session. Only offline evaluator tests; actual host verification must be reported as not run. Never auto-approve a checkpoint or act for the user.
- Do not invent calibration, default it to zero, borrow station-text calibration, or remove downstream validation. If recovery involves selecting samples, the actual AutoCAD user must perform those picks; cancel/invalid samples must write nothing and leave valid previous state intact.
- Prefer existing sample-pick/persistence helpers. Trace all callers before changing any shared function; keep the fix and runnable regression minimal.
- GitNexus service has no index for kcs-tool; direct file/caller searches are appropriate.

## Eliminated

- hypothesis: The saved scalar is lost on save/load (persistence regression).
  evidence: gui-snap-save writes cpg-tk-off from a live gui-tk-dx measurement else the remembered *CPDG-TK-OFF*; gui-snap-load restores it and clears it only when the snapshot lacks the key. Existing evaluator cases round-trip 4.0 through a shared store across two hosts and pass.
  timestamp: 2026-10-26
- hypothesis: A live picked sample pair is ignored for the scan.
  evidence: cpg-tk-off prefers gui-src "Dóng TK"/"Text TK" -> cpg-tk-offset; the evaluator case that picks k1 then g1 measures +4.0 through gui-tk-dx.
  timestamp: 2026-10-26
- hypothesis: *CPDG-OFF* (station offset) can substitute for the TK calibration.
  evidence: gui-tk-dx/cpg-tk-off read only the guide/Text TK pair; cpg-off is a separate signed measurement with its own revalidation. The gate message names Text TK/Dóng TK.
  timestamp: 2026-10-26

## Evidence

- timestamp: 2026-10-26
  checked: Operation entry and guard ordering
  found: lt-gui-quad-run :6335-6350 validates Lý trình layer, KL layers, Text TK layer, then tkoff. The exact log message is the tkoff branch, so all three layer lists were populated; cpg-tk-off returned nil. ltq-report :6109 repeats the numeric gate. c:H566 :6426 saves then calls the operation and loops to gui-show, which is the observed return to the GUI.
  implication: The layer inputs are present; only the calibration value is missing, and nothing in the operation lets the user supply it.
- timestamp: 2026-10-26
  checked: Every write and clear of *CPDG-TK-OFF*
  found: Cleared by gui-field-pick on a Text TK/Dóng TK sample (then remeasured by the following gui-snap-save when both live samples remain), gui-clear-field, gui-clear-all, gui-mig-apply (legacy set cannot invent TK), and a ver-1 snapshot without the key. No other mutation exists.
  implication: A nil value here means the session truly has no live measurable pair and no saved scalar; it is not a transient clobber inside the quad path.
- timestamp: 2026-10-26
  checked: Existing recovery helpers
  found: gui-field-pick :4212 owns one pick transaction for a text key (cpg-pick validates geometry, stores layer + sample row, invalidates only the owned scalar), prints "Hủy chọn. Giữ nguyên." and returns nil on cancel. gui-snap-save persists the remeasured pair.
  implication: The missing-calibration branch can reuse these helpers instead of inventing a value or suppressing the gate.
- timestamp: 2026-10-26
  checked: Existing quad tests
  found: All eight lt-gui-quad-run calls seed a numeric *cpdg-tk-off* (0.0, -0.25, 2.5, -2.5, tkoff) and case_quad_tk_auto asserts no entsel prompts; nothing exercises a nil value.
  implication: The missing-calibration path is untested, and numeric reuse stays compatible with the new branch.
- timestamp: 2026-10-26
  checked: RED probe (scratch/probe_quad_calib.py, deleted after use) against the unmodified source
  found: `uv run --no-sync python -X utf8 scratch/probe_quad_calib.py` printed `missing + picks: lines=0 files=[] picks=[]` with only `\nChưa có hiệu chuẩn Text TK/Dóng TK. Quét X/cao độ dừng, không ghi file.` Two queued real entsel picks were never consumed. The same probe wrote one OK row for saved 0.0 and -2.5.
  implication: Reproduced the exact user log before the change; the gate is reached before any prompt, so the picks could not help.
- timestamp: 2026-10-26
  checked: GREEN probe after the change (same probe)
  found: `missing + picks: lines=3 ... picks=['picks','picks']`, tkoff note `tkoff đã lưu=4.0000000`, CSV row `Km35+0.00,KL,4,0.000,0.000,4.000,0.000,OK,2,5.000,100.000,100.000`; `missing + cancel: lines=0 files=[] ... '\nHủy chọn. Giữ nguyên.' + stop message`; zero/signed still write with no picks.
  implication: Recovery measures the real sample pair and preserves cancel/no-write semantics.
- timestamp: 2026-10-26
  checked: Focused regression then full offline checkers
  found: `uv run --no-sync python -X utf8 scripts/check_kl_export.py` PASS; `check_h566_activex.py` PASS; `check_cpdg_boundary.py` PASS; `check_low_line.py` PASS; `check_h566_registration_perf.py` PASS. `git diff --check` exits 0; the Lisp keeps one UTF-8 BOM and CRLF-only endings.
  implication: The new case runs the real defuns; no existing oracle changed.
- timestamp: 2026-10-26
  checked: Frozen export digest
  found: Appending the regression case adds 12 evaluator hosts, so export_equivalence_digest() is now (645, b50ae0c69e589438645478f84ffbd61a86eb1e8d621d31d1135c4c48dc2a4518); the pre-existing collinear correction and its 633-host value are otherwise untouched.
  implication: The digest update is required only because the regression appends hosts; it is not a behavior change for any prior scenario.
- timestamp: 2026-10-26
  checked: Session-manager independent verification
  found: "Focused re-run through the existing bounded evaluator: case_quad_calibration_recovery OK and case_ltq_shape_normalize OK. scripts/check_h566_registration_perf.py exit 0, printing PASS 'all 633 prior CSV/diagnostic scenarios' against the 645-host digest (its export_equivalence_digest() call also drives the whole check_kl_export.main(), including the new case). git diff --check exit 0. The Lisp keeps one BOM and 10048 LF / 10048 CRLF. scripts/check_kl_export.py had been left LF-only by the edit; its original CRLF-only ending was restored byte-for-byte (7739 LF / 7739 CRLF), leaving only the 147 added lines in git diff. The pre-existing ltq-mid-p correction and the parent's (max 1e-9 (* 1e-9 (distance a c))) bound are untouched."
  implication: The fix and its regression are load-bearing and check-clean offline; nothing outside the intended diff changed.

- timestamp: 2026-10-26
  checked: Coordinator cancellation hardening and final verification
  found: Cancelling the second pick initially left [('Dóng TK', 'g1')] in *GUI-ROWS* and invalidated the station scalar. Added rollback of *GUI-LAY*, *GUI-ROWS*, *CPDG-OFF* and *CPDG-TK-OFF* whenever the complete calibration attempt fails. Actual-Lisp tests now cover cancellation at either pick and an invalid second sample, preserving a pre-existing signed station calibration (7.5), all layers and rows, with no CSV or store write. Final focused regression and all five complete offline checkers PASS; final frozen digest is (649, e6c167a7161544b8c1c5762ea426d59904e4eee59ace2d8639990eb1e27bbd25), and git diff --check passes.
  implication: Recovery is transactional across both samples, not merely one pick at a time; the earlier collinear fix remains passing. Native AutoCAD was not run and no user approval is assumed.

## Resolution

root_cause: lt-gui-quad-run required a numeric Text TK/Dóng TK calibration but offered no way to supply one. The value is nil when the session has no live measurable sample pair and no saved scalar, which happens after a legacy migration, a Text TK/Dóng TK field clear, a re-pick that invalidated the pair, or a snapshot written before the calibration existed. Persistence (gui-snap-save/gui-snap-load) and live-pair reuse (gui-src/cpg-tk-offset) are intact; the defect was the missing recovery at the gate, so the operation printed and returned to the GUI loop.
fix: In lt-gui-quad-run, when cpg-tk-off is not numeric, snapshot the layer/sample rows and both calibration scalars, collect missing samples (Dóng TK then Text TK; both when existing rows no longer measure), and re-pick through gui-field-pick. Re-read the measured scalar and Text TK layer, persist valid calibration and continue scanning only when numeric. Restore the entire snapshot when either pick is cancelled or invalid, preventing partial sample changes or loss of the independent station calibration; no CSV or store write occurs on failed recovery. ltq-report's own numeric gate and all other validation are unchanged.
verification: Actual Lisp evaluated offline, not a Python reimplementation. RED reproduced the exact missing-calibration message; a second RED exposed partial state after second-pick cancellation. Final GREEN measures +4.0, writes the expected CSV row and round-trips calibration through persistence; saved 0.0 and -2.5 scan without prompts, and only the missing sample is requested. Cancelling the first or second pick or selecting an invalid second sample restores layers, sample rows and both offsets, without a CSV or store write. The previous native-coordinate collinear regression still passes. Final `uv run --no-sync python -X utf8 scripts/<checker>` runs all exit 0: check_kl_export.py, check_h566_activex.py, check_cpdg_boundary.py, check_low_line.py, check_h566_registration_perf.py (649-host digest e6c167a7161544b8c1c5762ea426d59904e4eee59ace2d8639990eb1e27bbd25); git diff --check passes. Native AutoCAD UAT was NOT run: no DWG opened, no real sample picked and no checkpoint auto-approved. No commit or push.
files_changed:
  - autolisp/hoang_566.lsp (lt-gui-quad-run recovery only; the earlier ltq-mid-p collinear correction is untouched)
  - scripts/check_kl_export.py (new case_quad_calibration_recovery, wired into main)
  - scripts/check_h566_registration_perf.py (frozen export digest 633 -> 645)
  - .planning/debug/h566-quad-calibration-gate.md
