---
phase: quick-261027-hjp
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified: [autolisp/hoang_566.dcl, autolisp/hoang_566.lsp, scripts/check_kl_export.py]
autonomous: true
requirements: [261027-hjp]
estimate: {tokens: 7000, raw_tokens: 7000, tasks: 1, confidence: low}
must_haves:
  truths:
    - Accepted Taluy layers accumulate without case-insensitive duplicates and survive persistence.
    - Enter commits the layer-add transaction; Esc preserves previously accepted layers.
    - Bo lớp đắp consumes both configured Taluy layers without modifying source entities.
  artifacts:
    - {path: autolisp/hoang_566.dcl, provides: Taluy multiple_select setting}
    - {path: autolisp/hoang_566.lsp, provides: Append semantics for generic multi-layer binding}
    - {path: scripts/check_kl_export.py, provides: Offline multi-Taluy regression coverage}
  key_links:
    - {from: gui-field-bind, to: gui-lay-add, via: gui-field-pick multi-key guard}
    - {from: "Taluy persisted value", to: cp-dap-items, via: "tb-lay-list and existing DAP flow"}
---
<objective>
Make Taluy accept and retain multiple layer inputs for Bo lớp đắp; requirement 261027-hjp is the quick-task request, not a new roadmap phase.
The main f_taluy list displays one count item, not layer rows: its flag alone does not implement multi-layer accumulation.
Preserve prior uncommitted feature edits and source BOM+CRLF. No new dependencies, abstractions, GUI, or shared Remove redesign.
</objective>
<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
</execution_context>
<context>
Use supplied live findings and targeted excerpts only: LSP gui-lay-add/gui-field-pick around 4217–4273, existing gui-lay-add-live/snapshot paths, DAP around 9200; DCL f_taluy around 198; checker case_bo_lopdap around 3739, Taluy count fixture around 4389, structural assertions around 4740. Do not read entire large files.
Modern count/modal Add already accumulates layers transactionally; Taluy is already in gui-multi-keys. DAP already reads all Taluy layers. Reuse these paths unchanged.
</context>
<tasks>
<task type="tracer" tdd="true">
  <name>Retain successive Taluy inputs through binding, persistence, and Bo</name>
  <files>autolisp/hoang_566.dcl, autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <behavior>Drive valid entity-layer inputs TAL1 then TAL2 through generic binding; both survive existing snapshot save/reload, f_taluy displays 2, and DAP produces the expected boundary from each layer. TAL1/tal1 duplicates do not grow the list. Modal Enter commits; Esc discards only that transaction. Cancelled generic picks retain accepted values; single-layer fields still replace.</behavior>
  <action>Add failing regressions using existing drawing_host/evaluator and GUI cases, then change only f_taluy multiple_select to true. In gui-field-pick's gui-common-keys branch, when lay exists, call existing gui-lay-add for membership in gui-multi-keys; otherwise retain gui-lay-put. Preserve gui-row-put and cancellation handling. Update the DCL assertion to expect true only for f_taluy and false for f_noinet/f_k98/f_kl. Extend case_bo_lopdap with two configured layers contributing distinct valid floors/stations; assert both expected seeds/results and frozen source entities. Exercise production binding, add/rollback, and snapshot calls, not just a prefilled two-layer string. Cover duplicate and single-layer replacement cases. Keep modern modal, persistence, and DAP production code unchanged; leave layers_gui multiple_select and its single-index Remove unchanged. Use existing fakes only.</action>
  <verify><automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py</automated></verify>
  <done>Both Taluy inputs survive persistence and contribute Bo results; duplicates, Enter/Esc, cancellation, and single-layer replacement pass. Count remains a clickable single count item; production diff is the Taluy flag and shared binding guard only.</done>
</task>
</tasks>
<threat_model>
ASVS level 1; high-severity mitigation. Trust boundary: picked entity → configured layers → DAP output.
| Threat ID | Category | Severity | Disposition | Mitigation |
|---|---|---|---|---|
| T-261027-hjp-01 | Tampering | high | mitigate | Reuse entity layer extraction and existing helpers; test valid layers, Esc transactional rollback, and unchanged source entities. |
| T-261027-hjp-SC | Tampering | high | mitigate | No package installs or new dependencies. |
</threat_model>
<verification>Run the existing offline checker only during execution; no AutoCAD, DWG, or GUI access. Do not stage, commit, push, or edit STATE. Offline success is not native-host acceptance.</verification>
<success_criteria>Both Taluy layers retained, deduplicated, persisted, counted, and consumed by Bo; source encoding and existing uncommitted edits preserved. Source coverage: GOAL/REQ quick request → task 1; RESEARCH not supplied/not applicable; CONTEXT supplied findings and constraints → task 1. Policy snapshot reused: external-API detector skip (no external API integration), assumption-delta advisory, no schema scope.</success_criteria>
<output>
Return changed paths and checker result to the orchestrator; it owns STATE and any subsequent manual host checkpoint.
</output>
