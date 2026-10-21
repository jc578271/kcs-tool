---
status: awaiting_human_verify
trigger: "nó vẫn đang hiện 0 layer dù đã có layers"
created: 2026-10-21
updated: 2026-10-21
---

## Current Focus

hypothesis: Rendering-only, and the first fix was rejected. The selected-layer store is correct. Counts must stay digits only in the clickable value ("phần value chỉ hiện số lượng layer, bấm vào thì có một cửa sổ input khác"). The intermediate text tile + separate "Chọn" button fixed rendering but silently dropped that click requirement, so it is not acceptable. Final design: each multi-layer value is a compact single-item list_box under the original f_* key; the item is the count string and the existing action_tile on f_* opens the same layers_gui dialog.
test: Widget-aware offline regression: parse each DCL key's control type, model list_box value as the selected index ("" clears), seed nonzero lists, run gui-fill and lt-gui-fill, assert each single item is the exact digit count and unselected, click the count key itself (twice across a close/reopen), and click it with an empty list to see "0" still clickable.
expecting: PASS. The rejected text+button and the original static-zero button layouts both fail the list_box/type and click assertions.
next_action: manual native GUI UAT in AutoCAD (not performed here, no host access, no auto approval); no further offline work pending

## Symptoms

expected: Multi-layer value cells show the number of layers already selected/saved; their list dialog contains those selected layers.
actual: User reports the GUI still shows 0 layer despite layers being present.
errors: No error message supplied; do not infer that the native host produced none.
timeline: Reported immediately after the three-tab GUI change in quick 261021-p5l (c3e7561, ce20a49; docs 86313f6).
reproduction: Existing conversation establishes selected layers followed by viewing the multi-layer GUI value. Exact affected field and whether Add/reopen/restart occurred have not been supplied; inspect the shared implementation first rather than assume.

## Context / Constraints

- User chose native DCL and explicitly waived resizing. No DLL, new GUI stack or new dependency.
- No AutoCAD, GUI, COM, MCP, APPLOAD/NETLOAD, DWG reading/export, real host settings or drawing/template changes. Offline checks only; native GUI UAT remains manual and unperformed unless the user separately confirms it.
- Current checkout v1.4, HEAD 86313f65e9063a157a2af04ecaa7f148d7116bed. Live status before investigation: only pre-existing .gsd/dispatch-isolation-sentinel.json modified; index and source files clean.
- Source candidates (verify live): autolisp/hoang_566.lsp, autolisp/hoang_566.dcl, scripts/check_kl_export.py. Preserve BOM/CRLF in LSP/DCL and existing source-safety protections. Preserve other-session edits.
- gui-field-layers -> gui-lay-count returns a string count. gui-fill / lt-gui-fill call set_tile for f_noinet/f_k98/f_legec/f_matduong/f_kl, which are DCL buttons with label = "0". Whether set_tile can change a native button label needs verification, not a mock assumption.
- Existing checker simulates tile values and previously passed; that is not evidence of native widget rendering. Add the smallest regression for the root cause and retain all existing tests.
- Work is already inside /gsd-debug. Do not create another quick plan or perform a broad refactor/review. No commit or push requested for this debug; leave source changes uncommitted and report them. Main orchestrator handles final tracking.

## Evidence

- timestamp: 2026-10-21
  checked: gui-show -> gui-fill/lt-gui-fill -> set_tile; DCL controls for f_noinet/f_k98/f_legec/f_matduong/f_kl
  found: The count string comes from gui-lay-count over gui-field-layers. The same helper populates layers_gui's list. gui-fill pushed the count into :button tiles whose DCL caption was the literal "0"; the button has no DCL value attribute.
  implication: The layer list proves the store holds the layers; the divergence is the count control, not the selected-layer state.

- timestamp: 2026-10-21
  checked: DCL widget-type evidence in the installed AutoCAD 2025 base.dcl and shipped DCL/LSP trees
  found: base.dcl (Autodesk 2024) defines button : tile with fixed_height/is_tab_stop only; 0 of 478 shipped :button blocks declare a value attribute; no shipped Express/support LSP calls set_tile on a button key (cross-reference of 591 button keys).
  implication: The visible button caption is the declared label; a dynamic count must live on a tile whose value is painted (a :text tile, which shipped Autodesk code updates with set_tile for "msg"/"error"/"txt1").

- timestamp: 2026-10-21
  checked: pre-fix source run of the new regression
  found: FAIL on the gui-fill expectation, showing f_noinet/f_k98/f_legec/f_matduong receiving the counts; the text-tile version then passed, but the coordinator rejected it as a regression of the explicit click requirement.
  implication: Root cause is reproduced offline; the rendering mechanism was right but the replacement control was wrong.

- timestamp: 2026-10-21
  checked: shipped Autodesk DCL/LSP for native list_box behavior (AutoCAD 2025 Express)
  found: aceturl.dcl declares `: list_box { height = 2; fixed_height = true; }`; ddins2.lsp fills one via start_list/add_list/end_list, registers action_tile on the list key, and uses `(set_tile "bl_match" "")` to clear the selection; tblname.lsp/cdorder.lsp set a list_box tile to a string index. No shipped code changes a button caption with set_tile.
  implication: A one-item list_box is a supported minimum control; its value is the selected index and "" clears it. That makes the count item itself the click target while keeping the same f_* action keys.

- timestamp: 2026-10-21
  checked: final offline regression (scripts/check_kl_export.py)
  found: PASS with list_box controls: seeded counts 1/2/1/3 and KL 1 render as single digit items, start unselected, clicking f_noinet opens ["pld","Nối nét thấp","layers"] both before and after a close/reopen, and an empty Nối nét thấp list renders ["0"] yet still opens the same dialog.
  implication: The clickable-count contract is now source-tested. Native painting/clicking is inferred from shipped DCL examples, not human-confirmed in AutoCAD. The original selected-list helper correlation remains evidence, not the user's exact native repro.

## Eliminated

- hypothesis: The selected-layer state is lost before rendering.
  evidence: The layers_gui list is built from the same gui-field-layers helper as gui-lay-count (source-tested correlation, not human-confirmed list visibility); the offline Add flow stores the names before the main dialog re-renders. The user reported only that layers were present.
  timestamp: 2026-10-21

- hypothesis: Count calculations (gui-lay-count / tb-lay-list) return 0.
  evidence: The checker drives the real defuns and gets 1/2/3 from the seeded store; the new pre-fix failure shows nonzero strings being assigned.
  timestamp: 2026-10-21

- approach: Keep the count on a :text tile with a separate "Chọn" button.
  evidence: Rejected by the coordinator as a regression of the explicit requirement that the numeric value itself is the click target. Replaced with a single-item list_box under the original f_* key; no separate picker control remains.
  timestamp: 2026-10-21

## Resolution

root_cause: The count was rendered by set_tile into DCL :button tiles. A native DCL button paints its declared label, and button tiles have no value attribute, so the caption stayed "0" even though the store and the layer list held the selected layers. Rendering-only failure, not lost state.
fix: Each multi-layer value is now a compact single-item list_box under the original key (f_noinet, f_k98, f_legec, f_matduong, f_kl): width 8, height 2, fixed size, multiple_select false. gui-lay-count-fill rebuilds the list with exactly the count string and clears the selection so the digits themselves are a one-click target; the existing action_tile on f_* opens the same layers_gui dialog. No separate text/Chọn control, no dynamic button caption, no new dependency, no change to stored layer strings or numerical operations.
verification: scripts/check_kl_export.py PASS with a widget-aware host (list_box value = selected index, "" clears) proving seeded counts 1/2/1/3 and KL 1, unselected single items, two clicks across close/reopen, and "0" still clickable with an empty list; pre-fix differential shows HEAD's f_noinet is a button with static label 0 and is rejected; git diff --check clean; LSP/DCL retain one UTF-8 BOM and CRLF-only, checker stays LF. Native AutoCAD painting/clicking was NOT run: source-tested/inferred only, manual GUI UAT outstanding (not requested/auto-approved).
files_changed:
  - autolisp/hoang_566.lsp (gui-lay-count-fill helper; gui-fill/lt-gui-fill populate f_* list boxes)
  - autolisp/hoang_566.dcl (five f_* count list_boxes replace static-zero buttons; no text/Chọn rows)
  - scripts/check_kl_export.py (control-type parser, list_box selection model, click/close-reopen/zero-click regression, DCL assertions)
