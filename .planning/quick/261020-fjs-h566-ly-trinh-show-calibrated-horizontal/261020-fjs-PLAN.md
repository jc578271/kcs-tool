---
phase: 261020-fjs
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
    - "Ly Trinh shows a read-only row Khoảng cách X immediately after Dóng TK."
    - "That status is the signed sample offset, dóng X minus text alignment X, at 3 decimals, and blank when the pair is missing, deleted, or not numeric."
    - "Double-clicking Khoảng cách X does not prompt and does not change a registration."
    - "KL and Bán kính still register from their own rows. Export, radius math, and the DCL file stay as they are."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "Status row computed by lt-gui-stat from cpg-offset, ignored by lt-gui-bind"
      contains: "Khoảng cách X"
    - path: scripts/check_kl_export.py
      provides: "Label lookup plus signed, blank, and read-only checks"
      contains: "lt-gui-stat"
  key_links:
    - from: lt-gui-fill
      to: cpg-offset
      via: "lt-gui-stat on each fill, no stored distance"
      pattern: "cpg-offset"
    - from: lt-gui-bind
      to: "Khoảng cách X"
      via: "cond clause before the KL else"
      pattern: "Khoảng cách X"
---

<objective>
Show the calibrated horizontal distance on the Ly Trinh tab. The value is the signed result already returned by cpg-offset of *LT-TEXT-SAMPLE* and *LT-DONG-SAMPLE* (dóng X minus text alignment X). Recompute it when the dialog fills. Do not store it, and do not change matching, export, or radius arithmetic.

Purpose: the distance is already measured for Tính and for Bán kính, but the tab does not show it.
Output: autolisp/hoang_566.lsp and scripts/check_kl_export.py only.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@autolisp/hoang_566.lsp
@scripts/check_kl_export.py
@autolisp/hoang_566.dcl
</context>

<tasks>

<task type="auto">
  <name>Show Khoảng cách X and keep the other rows on their labels</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <read_first>
    Read lt-gui-rows, lt-gui-stat, lt-gui-fill, and lt-gui-bind in autolisp/hoang_566.lsp. Read the *lt-pick* assignments and HELPERS in scripts/check_kl_export.py. Do not open a drawing and do not APPLOAD.
  </read_first>
  <action>
    Edit the working tree in place. Do not revert unrelated hunks in autolisp/hoang_566.lsp or autolisp/hoang_566.dcl. Do not touch .gsd/dispatch-isolation-sentinel.json, screenshots/2.png, .planning/debug/h566-kl-radius-no-objects.md, scripts/check_cpdg_boundary.py, ROADMAP, or STATE. Do not stage, commit, push, branch, or install. Keep the single UTF-8 BOM and CRLF already on the lsp; do not rewrite the file.

    In lt-gui-rows, insert Khoảng cách X immediately after Dóng TK. The list is Lý trình, Dóng TK, Khoảng cách X, KL, Bán kính. Do not edit autolisp/hoang_566.dcl. Both list boxes in lt_gui are already height 10, and five rows fit.

    In lt-gui-stat, add a local and a clause for that label. Call the existing cpg-offset on *LT-TEXT-SAMPLE* and *LT-DONG-SAMPLE*. When the result is a number, display it with rtos mode 2 and 3 decimals, the same call the Bán kính clause already makes. Otherwise return an empty string, which covers a missing sample, a deleted entity, and any non-number cpg-offset already returns. Do not setq a new star global, and do not change lt-gui-fill: it already calls lt-gui-stat once per row, so the next fill recomputes. Do not change cpg-offset, cpg-export, cpg-dong, lt-gui-run, or the Bán kính clause.

    In lt-gui-bind, add Khoảng cách X to the known-label member list and give it a cond clause before the KL else. That clause only princs a read-only note. It must not call cpg-pick, tb-pick, entsel, or getpoint, and it must not setq *LT-TEXT*, *LT-DONG*, *LT-KL*, *LT-RAD*, or either sample. Leave the KL else as the loop it is. Do not build the distance into an action_tile string; the lines tile keeps its current static action.

    In scripts/check_kl_export.py, add lt-gui-stat to HELPERS and a helper that returns the index of a label from the real lt-gui-rows. Replace every *lt-pick* of 0, 1, or 3 with that lookup: 0 is Lý trình, 1 is Dóng TK, 3 is Bán kính. None stays None. Inside the existing signed-offset loop, after the samples are registered, invoke lt-gui-stat on Khoảng cách X and expect 20.000, -20.000, and 0.000 for the three offsets. Do not change the rtos stub. Where a sample entity is removed, and where the text sample is cleared, expect an empty string. Once, with a valid pair, bind the Khoảng cách X index with empty queues and assert the other *lt-* stores, prompts, files, and lines are unchanged. Once, bind the KL index with one layer pick and a terminating empty pick, and assert that layer is stored and *lt-rad* is unchanged. The existing Bán kính radius asserts stay, now addressed by label. Extend the PASS line with a short Khoảng cách X clause. Do not run scripts/check_cpdg_boundary.py and do not repair its missing cp-gui-seed and cp-gui-rows; those asserts are not reached, and this row does not change them.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py && uv run --no-sync ruff check scripts/check_kl_export.py scripts/check_cpdg_boundary.py && uv run --no-sync ruff format --check scripts/check_kl_export.py && git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py</automated>
  </verify>
  <done>check_kl_export.py exits 0 and its PASS line names Khoảng cách X. Ruff accepts both checkers and the format check accepts check_kl_export.py. git diff --check is clean on the two edited files. The lsp still has one BOM and CRLF. The DCL file is untouched.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| sample pair to status text | Entity geometry is formatted into the dialog list |
| list double-click to registrations | A status click must not write layer or radius stores |

## STRIDE Threat Register

ASVS L1. Block at high. No package is installed. Host UAT is not available; the offline check is the control.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-fjs-01 | Tampering | lt-gui-bind | high | mitigate | A clause for Khoảng cách X stands before the KL else. It does not pick and does not setq a registration. The offline check double-clicks that index and compares the stores |
| T-fjs-02 | Tampering | lt-gui-stat | medium | mitigate | The number is passed to add_list through the existing fill loop. It is not concatenated into an action_tile string |
| T-fjs-03 | Information disclosure | lt-gui-stat | low | accept | The dialog shows a delta this session already measures for Tính. No new file, command, or network write |
| T-fjs-SC | Tampering | package install | high | mitigate | This plan installs nothing and adds no package-manager command |
</threat_model>

<verification>
From the repo root, the automated command above is the proof. Do not treat a run of scripts/check_cpdg_boundary.py as a pass; it still fails on the unrelated missing cp-gui-seed and cp-gui-rows defuns. AutoCAD is not driven, and there is no host checkpoint.
</verification>

<success_criteria>
The Ly Trinh status list shows Khoảng cách X under Dóng TK, signed to 3 decimals, or blank when the sample pair cannot be measured. Double-clicking it changes nothing. KL and Bán kính still bind by their labels. The offline checker passes without a DCL edit and without a host run.
</success_criteria>

<output>
Create .planning/quick/261020-fjs-h566-ly-trinh-show-calibrated-horizontal/261020-fjs-SUMMARY.md when done. Do not commit the summary, the plan, or the source edits.
</output>
