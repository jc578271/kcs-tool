---
phase: quick-261031-oey
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/actions/bienk98.lsp
  - autolisp/functions/k98-side.lsp
  - autolisp/actions/dongtk.lsp
  - autolisp/functions/registration-box.lsp
  - scripts/check_kl_export.py
autonomous: true
requirements: [QUICK-261031-oey]
estimate:
  tokens: 26000
  raw_tokens: 26000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "New bottom copies use exactly H566_dayk98 and new side copies exactly H566_bienk98; both dedicated layer records and effective entity colors are magenta ACI 6, matching Bo K98."
    - "New registered TK GUIDE lines use exactly H566_dongtk; its dedicated layer record and effective entity colors are yellow ACI 2."
    - "Colors do not depend on CECOLOR, CLAYER, source colors, an existing writable target's wrong color, or TrueColor overrides; locked/frozen targets remain refused without unlocking or thawing."
    - "Source geometry/properties/layers, markers and original GUIDE provenance remain intact. Repeat Draw replaces only that registration key's owned GUIDE, including when a legacy owned GUIDE uses its former source-derived output layer."
    - "Selection, station/radius/space rules, extension geometry, command/GUI keys, Undo/error ownership and cleanup of only current-run outputs remain unchanged; no drawing is opened, migrated or saved."
  artifacts:
    - path: autolisp/actions/bienk98.lsp
      provides: "Fixed, explicitly colored bottom/side destinations and matching preflight/messages"
    - path: autolisp/functions/k98-side.lsp
      provides: "Strict H566_bienk98 copy readback without changing geometric specifications"
    - path: autolisp/actions/dongtk.lsp
      provides: "Yellow H566_dongtk output with unchanged source-linked GUIDE payload"
    - path: autolisp/functions/registration-box.lsp
      provides: "Narrow GUIDE-only recognition of the fixed destination, retaining legacy ownership"
    - path: scripts/check_kl_export.py
      provides: "Actual parsed-Lisp layer/color/provenance regressions using existing host stubs"
  key_links:
    - from: autolisp/actions/bienk98.lsp
      to: autolisp/functions/k98-side.lsp
      via: "kb-extend-run sides destination/preflight and kb-side-copy-check agree on H566_bienk98"
    - from: autolisp/actions/dongtk.lsp
      to: autolisp/functions/registration-box.lsp
      via: "cp-reg-marks -> cp-reg-recs/cp-reg-owned-of recognizes new GUIDEs with original source-layer xdata"
---

<objective>
Change only generated output layer/color semantics: K98 bottom -> H566_dayk98, K98 sides -> H566_bienk98, both ACI 6; registered TK guides -> H566_dongtk, ACI 2 (D-01–D-04).
Purpose: distinguish these outputs consistently without changing engineering geometry or registration identity.
Output: five narrowly edited implementation/checker files and offline evidence.
</objective>

<execution_context>
Already-initialized GSD quick task; one sequential plan, ISOLATION=none, branch v1.4, planning HEAD e187317902c3c6c107d2ae7357e5b4a16b2193b0. The unresolved origin/HEAD base check was already handled. No worktree, branch creation, push, deployment, host/MCP/COM/GUI invocation or native approval. Leave staging/commits and STATE/ROADMAP bookkeeping to the orchestrator. Preserve the pre-existing .gsd/dispatch-isolation-sentinel.json bookkeeping change and any unrelated edits; halt on unexpected overlapping source edits.
</execution_context>

<context>
@.claude/CLAUDE.md
@docs/autolisp.md
@autolisp/actions/bienk98.lsp
@autolisp/functions/k98-side.lsp
@autolisp/actions/dongtk.lsp
@autolisp/functions/registration-box.lsp

Read only relevant checker sections, not its entire 600 KB: scripts/check_kl_export.py drawing_host, K98SideExtensionTests, main's bottom-output assertions and registered-guide cases. Read-only helper references: autolisp/functions/trim-select.lsp (tb-h566-lay, tb-cur-ed, tb-line-data, tb-poly-data), autolisp/functions/geometry-core.lsp (cp-lay, cp-lay-bad), autolisp/utils/entities.lsp (cp-mat-aci), autolisp/functions/registration-record.lsp (cp-reg-xdata), autolisp/screens/pld.lsp (existing GUI routing).

Locked quick-brief decisions, labeled for traceability; no separate CONTEXT.md:
- D-01: Bottom H566_dayk98 and sides H566_bienk98, both magenta like Bo K98. Existing cp-mat-aci maps 566_K98_LDXKC and 566_K98_TC to ACI 6; use 6.
- D-02: Registered TK guide output H566_dongtk, yellow ACI 2.
- D-03: Pin dedicated LAYER records AND effective entity color, including pre-existing writable targets with incorrect ACI/TrueColor. Refuse locked/frozen destinations; do not alter source layers or arbitrary entities.
- D-04: Preserve geometry/properties, selection/station/space, marker schema and original GUIDE provenance, Undo/error ownership, command/GUI keys and existing owned-output replacement. Offline only; no live drawing migration.

Caller/contract grounding: PLD gui-op bienk98 -> h566-op-bienk98 -> kb-extend-run("bottom"); morongbienk98 -> h566-op-morongbienk98 -> kb-extend-run("sides"). kb-side-copy-check is called only by that worker after side EXTEND. dongtk -> h566-op-dongtk -> cp-reg-marks/recs/owned-of. Keep these signatures and the original side spec ((source-layer elevation) points extension-picks).

Important consumer seam: cp-reg-marks currently accepts GUIDE only on H566_ plus the stored original layer. A writer-only rename loses GUIDE ownership and duplicates repeat output. Its layer predicate therefore needs the narrow fixed-GUIDE exception in Task 2; do not falsify cp-reg-olay or broaden marker identity generally.

Helpers already suffice for entity construction: supplying an already-prefixed layer to tb-line-data/tb-poly-data does not double-prefix it. cp-lay creates missing layers but deliberately leaves existing colors unchanged; tb-cur-ed inherits CECOLOR. Neither alone satisfies D-03. Keep their generic behavior unchanged. Preserve UTF-8 BOM + CRLF in all four Lisp files; the Python checker is UTF-8 without BOM and uses LF.
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Run K98 bottom and side actions end-to-end with fixed magenta outputs</name>
  <files>autolisp/actions/bienk98.lsp, autolisp/functions/k98-side.lsp, scripts/check_kl_export.py</files>
  <behavior>
    - Real bottom and side actions produce their exact respective destination names, dedicated LAYER ACI 6 and entity ACI 6 without a competing TrueColor override, under nonmatching CLAYER and CECOLOR values (numeric, BYLAYER and RGB).
    - A writable pre-existing destination with wrong ACI/TrueColor is normalized only in its color; source/prior entity definitions, source-layer properties, destination flags and unrelated layer properties remain unchanged.
    - Lock/freeze the NEW fixed target while the former source-derived target remains writable: side preflight refuses without geometry creation or EXTEND. Existing extension, exact elevation, station/space, corrupt-copy and cleanup oracles still apply.
  </behavior>
  <action>
First update K98SideExtensionTests' obsolete output assertions (including the multi-layer bottom case) and add compact OutputLayerColorTests to the same checker. Run the new assertions RED before changing Lisp. Reuse drawing_host, station_host, extend_cmd, load_source and run_body; execute actual action/writer/validator definitions, not Python replacements. Extend only the necessary host primitives to retain real LAYER records, expose tblobjname/native layer Color access, and clear modeled TrueColor when ACI is set. Keep layer-table objects distinct from created drawing entities and preserve existing layer-state/visibility behavior. Assert actual stored records and effective entity colors, not just helper arguments. Retain prior H566_K98 entities as preservation fixtures rather than renaming every occurrence.

Implement D-01/D-03 locally in kb-extend-run. Choose one literal destination by existing side-mode: H566_dayk98 or H566_bienk98. Preflight the fixed destination, including the side path currently deriving H566_ plus source. Refuse existing locked/frozen targets without repairing flags. After the existing owned Undo group opens, create a missing target through cp-lay with ACI 6, check cp-lay-bad, and normalize only that dedicated writable LAYER's color using the native Color setter on its table-record object (tblobjname -> vlax-ename->vla-object -> vla-put-Color). Verify its ACI and removal of a competing TrueColor; a failed create/set/readback must not be reported as success. Do not change LayerOn/lock/freeze or any non-color layer property. Build new polylines via tb-poly-data with explicit fixed group 8 and group 62 = 6, retaining the current side elevation. Do not feed these outputs through tb-cur-ed; no source/CECOLOR RGB override may reach them. Leave shared helpers and unrelated material color maps untouched.

In kb-side-copy-check require exactly H566_bienk98 and the intended effective ACI 6, while retaining every existing vertex-count/base/normal/elevation/upward-collinear-extension test. Keep the spec's SOURCE layer and all caller arities unchanged; accepting arbitrary prefixed layers or changing spec metadata is not a fix. Preserve the worker's exact bottom/side source classification, EXTEND stream/picks, scope/space checks and current-run-only cleanup per D-04. Update only the two success descriptions to name the correct fixed layer and purple color. Run focused checks GREEN.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 -m unittest discover -s scripts -p check_kl_export.py -k K98SideExtensionTests -k OutputLayerColorTests -v</automated>
  </verify>
  <done>Both actual K98 entry paths emit the exact fixed magenta layer/entity contract, including wrong-color existing targets; strict side readback and all original geometry/source/Undo refusal checks pass.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Emit yellow TK guides while keeping original provenance and repeat ownership</name>
  <files>autolisp/actions/dongtk.lsp, autolisp/functions/registration-box.lsp, scripts/check_kl_export.py</files>
  <behavior>
    - Real h566-op-dongtk creates H566_dongtk LINEs with dedicated LAYER ACI 2 and entity ACI 2 under conflicting current/source/target colors and TrueColor; target lock/freeze refuses without deleting a previous owned GUIDE.
    - Decoded GUIDE xdata still records the actual original source layer, station/source handles, endpoints and calibrated axis. Source marker schema/records remain unchanged, and Draw still works after source guides are removed.
    - A second Draw replaces each key's GUIDE rather than duplicating it; an old owned source-derived GUIDE is recognized without migrating unrelated old/unmarked entities. Fixed-layer foreign-app/malformed/unmarked entities never become owned output.
  </behavior>
  <action>
Extend OutputLayerColorTests RED with the actual registered Draw path, exact layer/table/entity colors, full original GUIDE payload comparison, repeat replacement, legacy owned-GUIDE recognition, locked/frozen refusal and source/marker snapshots. Use persisted registration fixtures and real cp-reg-marks/recs/owned-of. Include negative marker decoding cases so a layer match alone cannot grant ownership. Update main's expected generated-guide destination tuples and destination-lock fixture; retain deliberately legacy H566_DONG markers, prior GUIDEs and unmarked entities as compatibility/protection fixtures. Update the bottom-output expectation in main to H566_dayk98 if not already covered in Task 1; do not rewrite unrelated source-layer literals.

Implement D-02/D-03 in h566-op-dongtk using the same local dedicated-layer policy as Task 1, ACI 2, within the existing owned Undo lifecycle. Preflight/create/check/normalize H566_dongtk only; refuse locked/frozen targets and leave prior owned GUIDEs intact on failure. Pass explicit H566_dongtk/group 62 = 2 into tb-line-data without inheriting CECOLOR/TrueColor. Preserve all existing cp-reg-xdata arguments, especially cp-reg-olay en: destination naming is not source provenance. Delete a key's old owned GUIDE only after successful creation of its replacement, retaining the current ownership guards. Update the success description to the exact new layer and yellow color.

In cp-reg-marks add only a GUIDE-role, LINE-type allowance for H566_dongtk (case-insensitive layer comparison consistent with existing code). Keep the existing source-derived GUIDE allowance for saved owned results and every schema/field/type/endpoint/key/space/duplicate validation. TOP/BOTTOM/TAG destinations and xdata schema do not change (D-04). Keep the single scan and existing cp-reg-owned-of interface. Run the focused checks GREEN, then the complete post-edit offline verification below. No geometry refactor, generic helper changes, new module/configuration/framework, host call or drawing migration.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 -m unittest discover -s scripts -p check_kl_export.py -k OutputLayerColorTests -v</automated>
  </verify>
  <done>Yellow fixed-layer GUIDEs round-trip through the real marker reader with original provenance, repeat/legacy ownership works without unrelated deletion, protected targets refuse safely, and post-edit offline checks pass.</done>
</task>

</tasks>

<threat_model>
ASVS=1; security_enforcement=true; block_on=high. Trust boundary: admitted drawing sources/registered metadata -> newly owned outputs and the three dedicated target layer records. Only this color/output boundary changes.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|---|---|---|---|---|---|
| T-261031-oey-01 | Tampering | Output writers and target layers | high | mitigate | Tasks 1–2 modify only new entities and exact dedicated target colors after writable checks inside owned Undo; snapshot sources/prior entities/layers and retain current-run cleanup. No drawing migration or host execution. |
| T-261031-oey-02 | Spoofing | GUIDE decoding/replacement | high | mitigate | Task 2 admits the fixed layer only for a fully valid GUIDE LINE; preserve original identity payload, legacy ownership and malformed/foreign/unmarked rejection before deleting an owned predecessor. |
| T-261031-oey-SC | Tampering | Package installation | high | mitigate | No package installs/downloads; reuse the existing parsed-Lisp evaluator, unittest and installed environment. |
</threat_model>

<verification>
Run from checkout root. Per-task commands are focused feedback; run these compatibility commands once after all edits:
- uv run --no-sync python -X utf8 -m unittest discover -s scripts -p check_kl_export.py -k K98SideExtensionTests -k OutputLayerColorTests -v
- uv run --no-sync python -X utf8 scripts/check_autolisp.py autolisp
- uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only
- PYTHONUTF8=1 uv run --no-sync python scripts/check_kl_export.py
- git diff --check

Observed planning baseline at e187317: existing K98SideExtensionTests PASS 5 tests in 17.466 seconds; focused GUI routing PASS; static AutoLISP PASS 47 files. The coordinator reports the full pre-change command PYTHONUTF8=1 uv run --no-sync python scripts/check_kl_export.py completed with exit 0, all reported PASS across 32 log lines, without a native host. Its output confirms Bo K98 ACI 6 and the former guide expectation H566_ plus the original layer. Do not rerun the pre-edit baseline. OutputLayerColorTests is added by this plan and must first fail against old output semantics. The post-edit full checker remains required compatibility evidence, not the under-60-second feedback loop. All checks use synthetic host stubs and do not establish native acceptance. Inspect fresh status/diff before edits and after tests; retain each file's original BOM/newline style and limit implementation changes to the five listed files.
</verification>

<source_audit>
| SOURCE | ID | Item | Coverage |
|---|---|---|---|
| GOAL | quick brief | Exact K98/TK output names and colors | Tasks 1–2, COVERED |
| REQ | QUICK-261031-oey | Local quick identifier; no milestone requirement/ROADMAP phase assigned | Tasks 1–2, COVERED |
| RESEARCH | source discovery | ACI 6 mapping; generic helper contracts; fixed side preflight/readback; GUIDE consumer seam; existing evaluator and encodings | Tasks 1–2, COVERED |
| CONTEXT | D-01 | Fixed bottom/side names, Bo K98 magenta | Task 1, COVERED |
| CONTEXT | D-02 | Fixed yellow TK output | Task 2, COVERED |
| CONTEXT | D-03 | Layer records plus effective entity color; wrong-color targets; locked/frozen refusal | Tasks 1–2, COVERED |
| CONTEXT | D-04 | Geometry/source/scope/space/provenance/Undo/GUI invariants; offline only | Tasks 1–2 and verification, COVERED |

No standalone CONTEXT/RESEARCH or phase requirements are assigned; use the supplied quick brief and source inspection, not unrelated milestone work. Level-0 discovery: existing helpers/harness, no external dependency. Task 2 follows Task 1 because both modify the checker; no parallel dispatch. Calibration factor=1, sample_count=0, confidence=low. No deferred feature is implemented. Cached active planner contributions were applied without rendering hooks again. Security uses ASVS 1/high above. The API detector examined this plan and returned detected=false with no signals; the assumption-delta query returned skipped=true, reason=phase_unresolved, not a negative finding. No scoped file matches the schema/ORM patterns. None requires an added checkpoint or coverage/schema artifact for this output-only quick task.
</source_audit>

<success_criteria>
All three exact destination names, dedicated layer colors and effective entity colors are behaviorally pinned; original source/marker metadata and owned replacement remain correct. Existing geometry/scope/Undo/GUI checks pass with only superseded output expectations changed. Report actual offline results and any pre-existing failure separately; native acceptance remains unclaimed.
</success_criteria>

<output>
Return the exact changed files and RED/GREEN/compatibility results to the quick orchestrator. Do not create additional reports, deploy files, touch a live drawing, or modify STATE/ROADMAP. Summary/bookkeeping and commit decisions remain orchestrator-owned.
</output>
