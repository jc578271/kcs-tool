---
phase: 261020-jwp
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
autonomous: true
requirements: []
must_haves:
  truths:
    - "Double-clicking Bán kính asks for one number. A positive integer or fraction is stored in *LT-RAD* as typed and the existing status text shows it."
    - "A later positive entry replaces that value. Enter and cancel leave the previous value in place."
    - "Zero and negative entries are not stored. No layer, sample pair, scan, or point pick is required before the prompt."
    - "Tính still stops before a window or file prompt when its layer or sample-offset checks fail, and when it runs it passes the typed *LT-RAD* through unchanged."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "Bán kính clause in lt-gui-bind reads one positive getreal into *LT-RAD*"
      contains: "getreal"
    - path: scripts/check_kl_export.py
      provides: "Numeric queue and regression asserts for typed radius, reject, cancel, and unchanged export"
      contains: "getreal"
  key_links:
    - from: lt-gui-bind
      to: "*LT-RAD*"
      via: "initget 6 then getreal, setq only when the result is a number greater than zero"
      pattern: "getreal"
    - from: lt-gui-run
      to: cpg-export
      via: "existing argument *LT-RAD*, unchanged"
      pattern: "*LT-RAD*"
---

<assumption_delta_decision>
noun: the KL radius stored in *LT-RAD*
decision: promote
rationale: The typed number is the only radius source. The point-derived centre distance is deleted, not kept beside it.
</assumption_delta_decision>

<objective>
Replace the Ly Trinh Bán kính double-click. It currently scans station text and dóng entities, derives centres, and stores the distance to a picked point. Delete that path. A double-click prompts for one positive drawing-unit number and stores it in the existing *LT-RAD*. Enter and cancel keep the previous value.

Purpose: The derived radius is the behavior the user rejected. The value they type is the value Tính already passes to cpg-export.
Output: autolisp/hoang_566.lsp and scripts/check_kl_export.py only.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@autolisp/hoang_566.lsp
@scripts/check_kl_export.py
</context>

<tasks>

<task type="auto">
  <name>Store a typed positive KL radius</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <read_first>
    Read lt-gui-bind, lt-gui-stat, and lt-gui-run in autolisp/hoang_566.lsp. Read drawing_host, run_body, and the Bán kính asserts in scripts/check_kl_export.py. Do not open a drawing and do not APPLOAD.
  </read_first>
  <action>
    Edit the working tree in place. Do not revert unrelated hunks. Do not touch .gsd/dispatch-isolation-sentinel.json, .planning/debug/h566-radius-1700-km3745998.md, ROADMAP, STATE, autolisp/hoang_566.dcl, scripts/check_cpdg_boundary.py, or any defun other than lt-gui-bind. Do not stage, commit, push, branch, or install. Keep the single UTF-8 BOM and CRLF already on the lsp; do not rewrite the file.

    In lt-gui-bind, delete the whole Bán kính pipeline: the layer and cpg-offset guards, the text and dóng scans, centre derivation, getpoint, trans, and distance. Leave the other cond branches and the opening member test unchanged, including Bán kính as a legal row. The replacement clause has no geometry prerequisite. Call initget with bits 6 immediately before getreal. Bits 2 and 4 reject zero and negative; bit 1 stays off so Enter may return nil. Do not use getint, getdist, or getpoint. Prompt once: newline, Nhập bán kính dương. Enter giữ nguyên. If getreal returns a number greater than zero, setq *LT-RAD* to that exact return value. Otherwise do not setq *LT-RAD* and do not princ. Do not wrap the call, do not rtos the stored number, and do not add a global or a mode flag. Drop the now-unused locals pt, xs, it, dx, dxs, pts, best, i, and off. Keep lab, got, lay, and sel. Reuse got for the getreal result. A short comment above the defun may say Bán kính reads one positive number; do not name the deleted calls in that comment.

    lt-gui-stat, lt-gui-run, cpg-export, and the nil-radius export fallback stay as they are. Tính still requires its layers and a numeric sample offset, then passes *LT-RAD* in the same argument position.

    In drawing_host, add an empty reals queue and an empty initgets list on the existing namespace. Stub initget to append its integer bits and ignore any keyword argument. Stub getreal through the same pop helper the point queue uses, then raise the popped value when it is an exception instance. Return every other popped value unchanged, including None, zero, and negatives. Do not re-prompt and do not branch on the bits. That stub is not native AutoCAD: native initget 6 would re-prompt on zero or negative. Say so in one test comment. Do not change run_body, the evaluator, or the point, corner, or pick queues.

    Point the two old radius binds at the numeric queue. On the labels drawing, after the sample-pair asserts, queue 1700 for Bán kính instead of the point that used to become 204. For that call, record ssget, getpoint, trans, and distance, and drop cpg-cens, bc-records, and cpg-offset from the helper map passed to that call only. None of them may run. *LT-RAD* must be 1700, not a distance, even though that drawing has two station texts at nearly the same X and different Y. Status for Bán kính must be 1700.000. Queue 12.5 next and expect that exact value and status 12.500. Queue None and expect the previous value. Queue 0 and then a negative and expect the previous value, with every captured initget equal to 6. Queue a RuntimeError instance for cancel, catch it outside run_body, and expect the previous value. Do not catch that error inside run_body or the evaluator. The scan recorders and the reduced helper map apply only to the 1700 call; they observe and must not raise, and later binds on that host use the normal map. After cancel leaves 12.5, set *LT-KL* to the drawing's TC layer and run lt-gui-run once with a window point and corner queued. Pass a helper map that omits cpg-export and an env lambda that records the arguments, as the CPDGX spy already does. The fifth argument must be that same 12.5.

    On a fresh host whose *LT-* stores are still nil, the same Bán kính bind must accept a positive number with no picks and no sample pair. lt-gui-run on that host must still stop with no getpoint and no file.

    In the signed-offset loop, queue 4.0 instead of the point at Y 105. Keep the export row, the Khoảng cách X asserts, the later window points, and the CPDGX point picks. The KL row must still leave the radius alone.

    Split the missing-sample loop. Khoảng cách X stays blank. lt-gui-run still makes no prompt and writes no file. Bán kính, on that same broken pair, still accepts a queued positive number and does not call getpoint. The nil sample-offset case still stops Tính the same way. Leave the cpg-export guards, the blank-X asserts, and the PLD block unchanged.

    Extend the PASS line so it says the KL radius is the typed number. Keep the checker reusable without git history: do not add a permanent HEAD comparison. The orchestrator will separately compare the LSP outside lt-gui-bind against HEAD after dropping the BOM and normalizing CRLF to LF as a one-off scope check; the index is LF, so raw bytes are not that proof. Do not run scripts/check_cpdg_boundary.py and do not repair its missing cp-gui-seed and cp-gui-rows.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py && uv run --no-sync ruff check scripts/check_kl_export.py scripts/check_cpdg_boundary.py && uv run --no-sync ruff format --check scripts/check_kl_export.py && git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py</automated>
  </verify>
  <done>check_kl_export.py exits 0. A typed positive number, including 1700 and a fraction, is stored and shown; Enter, cancel, zero, and negative do not replace it; the radius bind does not scan or pick; Tính still refuses bad calibration and exports the typed value. Ruff accepts both checkers and the format check accepts check_kl_export.py. git diff --check is clean on the two edited files. The lsp still has one BOM and CRLF. Every other defun matches HEAD after line-ending normalization. The DCL file is untouched.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| typed radius to *LT-RAD* | A dialog number becomes the filter Tính passes into cpg-export |
| cancel or empty entry to the stored radius | Enter and cancel must not clear a value already accepted |

## STRIDE Threat Register

ASVS L1. Block at high. No package is installed. The offline checker is the control. AutoCAD is not run.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-jwp-01 | Tampering | lt-gui-bind | high | mitigate | initget bits 6 plus a greater-than-zero test. Zero and negative queue values must leave *LT-RAD* unchanged. The checker records the bits and returns those values without re-prompting |
| T-jwp-02 | Tampering | lt-gui-bind | medium | mitigate | setq *LT-RAD* only after that test. None and a raised cancel happen before any setq. The checker asserts the previous value both times |
| T-jwp-03 | Information disclosure | lt-gui-stat | low | accept | The existing status text shows the number the user just typed. No new file or network write |
| T-jwp-SC | Tampering | package install | high | mitigate | This plan installs nothing and adds no package-manager command |
</threat_model>

<verification>
From the repo root, the automated command above is the proof. Do not treat a run of scripts/check_cpdg_boundary.py as a pass. AutoCAD is not driven, and there is no host checkpoint.
</verification>

<success_criteria>
Double-clicking Bán kính stores only a positive typed number in *LT-RAD*. Enter and cancel keep the old number. The point scan is gone. Tính still stops when its existing calibration checks fail, and otherwise exports the typed radius. The offline checker passes without a DCL edit and without a host run.
</success_criteria>

<output>
Create .planning/quick/261020-jwp-h566-manual-numeric-kl-radius-instead-of/261020-jwp-SUMMARY.md when done. Do not commit the summary, the plan, or the source edits.
</output>
