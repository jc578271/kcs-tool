---
phase: 261019-eir
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.dcl
  - autolisp/hoang_566.lsp
  - scripts/check_cpdg_boundary.py
autonomous: true
requirements: []
must_haves:
  truths:
    - "H566 remembers a third page, lt, the same way it remembers pld and cpdg, and opens a Ly Trinh tab."
    - "Lý trình and Dóng TK each register one layer. KL registers many layers and shows them comma-separated."
    - "Tính writes one CSV of closed-object area and interval volume per KL layer, one row per station, and does not write a workbook."
    - "The station anchor stays the dóng X. A missing area stays blank. c:CPDG and the PLD toggles stay as they are."
    - "Command-line CPDGX still prompts twice and still passes the two default result layers. The offline checker passes. APPLOAD stays manual."
  artifacts:
    - path: autolisp/hoang_566.dcl
      provides: "Third H566 dialog lt_gui and a Ly Trinh tab button on the existing dialogs"
      contains: "lt_gui"
    - path: autolisp/hoang_566.lsp
      provides: "Page lt, the three layer stores, and a CSV export that accepts a KL layer list"
      contains: "cpg-export"
    - path: scripts/check_cpdg_boundary.py
      provides: "Offline lock for the new dialog, the page list, and the unchanged pair interval"
      contains: "KCS_GUI_BASELINE"
  key_links:
    - from: c:H566
      to: lt_gui
      via: "*GUI-PAGE* value lt"
      pattern: "lt_gui"
    - from: lt-gui-run
      to: cpg-export
      via: "*LT-TEXT* *LT-DONG* *LT-KL* with no prompt"
      pattern: "cpg-export"
    - from: c:CPDGX
      to: cpg-export
      via: "two cp-ask-lays calls and the two default result layers"
      pattern: "566_CPDG_LDXKC"
    - from: cpg-export
      to: cpg-intervals
      via: "one call per KL layer of metres, that area, and nil"
      pattern: "cpg-intervals"
    - from: cpg-export
      to: cpg-near
      via: "bc-mid axis 0 of the text, the dóng, and each closed outline"
      pattern: "cpg-near"
---

<objective>
Add an H566 tab, Ly Trinh, that picks a station-text layer, a dóng layer, and a list of KL layers, then writes the same read-only CSV CPDGX already writes. The tab does not scan, does not draw, and does not replace c:CPDG.

Locked decisions, implemented by both tasks:
- Session page token is lt, stored in *GUI-PAGE* the same way pld and cpdg are stored.
- Row Lý trình picks one text layer. Row Dóng TK picks one layer. Neither row loops.
- Row KL picks many layers until Enter. The status text is comma-separated, with no space, as in 566_CPDG_TC,566_CPDG_LDXKC.
- The dóng that crosses the centerline is the section anchor. Bind by the smallest horizontal X. Do not use an outline-box center as the station anchor.
- Tính sums closed objects on each KL layer, one row per station. Each layer's interval volume is (A1+A2)/2 times the real station difference. A missing area is blank, not zero. No Km-range prompt.
- Write a CSV only. Do not write a workbook and do not call another program.
- Do not change c:CPDG scanning, the PLD toggles, or the removed tim/bo names.

Purpose: the quantity layers are no longer only the two CPDG result layers, and the user asked for a third tab rather than a new command.
Output: autolisp/hoang_566.dcl, autolisp/hoang_566.lsp, scripts/check_cpdg_boundary.py. Host APPLOAD stays pending.
</objective>

<assumption_delta_decision>
- Noun that stays primary: one dóng X is still one section. The Decimal core in src/kcs_core/calc.py stays the golden quantity path.
- Decision: add-alongside. The GUI stores a list of KL layers. c:CPDG and its two source rows stay as they are.
- Rationale: the user asked for a third tab, not a replacement of CPDG scan.
- Accepted debt: c:CPDGX still knows two hardcoded result layers when started from the command line. The tab passes the picked list. Do not merge those two into one abstraction unless the existing cpg-intervals pair test can stay green without a rewrite.
</assumption_delta_decision>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@autolisp/hoang_566.dcl
@autolisp/hoang_566.lsp
@scripts/check_cpdg_boundary.py
</context>

<tasks>

<task type="auto">
  <name>Lock the Ly Trinh tab in the offline checker</name>
  <files>scripts/check_cpdg_boundary.py</files>
  <read_first>
    Read scripts/check_cpdg_boundary.py from KCS_GUI_BASELINE through the H566 member assert, the cp-gui-rows assert, and the CPDGX section through the pair cpg-intervals call. Do not edit autolisp/hoang_566.dcl or autolisp/hoang_566.lsp. Do not open a drawing.
  </read_first>
  <action>
    Edit only scripts/check_cpdg_boundary.py. Keep it an offline source check. Do not add a package and do not stub a dialog or a CSV file as if AutoCAD had run.

    Leave the existing CPDG Quét assert, the cp-gui-rows LDXKC/TC assert, the file-wide absence of the removed tim/bo names, and the pair-shaped cpg-intervals evaluation untouched. That evaluation stays metres 30087 with areas 10 and 4, then metres 30100 with areas 12 and nil, expecting nil L and nil volumes on the first record, then L 13, LDXKC volume 143, and a nil TC volume. Leave the cpg-aea call of 2, 4, and 10 expecting 30.

    Grow the c:H566 member assert so the accepted page list is pld, cpdg, and lt, in that order. Give the failure text the token member page lt so a red run is obvious.

    After the existing pair evaluation, and before the PASS print, add the rest of the contract. Require key tab_lt in the DCL text and require the dialog lt_gui. Split the text after KCS_GUI_BASELINE on the lt_gui dialog start. The CPDG slice must still contain one Quét label. The Ly Trinh slice must contain the label Tính, the key tab_lt, and is_enabled false on that current tab. Require three is_enabled false flags in the whole normalized DCL. Require the Python baseline constant itself to contain tab_lt, so kcs_gui cannot gain the button only in the file.

    Require defun cpg-export. On that defun only, require bc-lay-str, bc-records, both result-layer reads via the passed list rather than a second prompt, tb-closed-p, vlax-curve-getArea, vl-load-com, bc-ent-box, bc-mid, cpg-near, getvar of INSUNITS, both vl-registry-read keys, getfiled, open, write-line, close, sep=, XLINE, RAY, and the duplicate-X notice. Require vl-sort to appear before cpg-intervals. Require cpg-safe-lay to be called before getfiled. Apply the read-only absence list already used for c:CPDGX (no entmod, entdel, entmake, command call, vla-delete, vla-put-, distance, UNDO, SAVE, or QSAVE) to both c:CPDGX and cpg-export. Also require both defuns to lack a workbook extension and an interpreter name; put those needles only in this checker, not in a lisp comment.

    Require c:CPDGX to keep exactly two cp-ask-lays calls, the two default result layer names 566_CPDG_LDXKC and 566_CPDG_TC, and a call to cpg-export. Require lt-gui-rows to contain the three labels Lý trình, Dóng TK, and KL in that order. Require lt-gui-bind to call cp-ask-lays exactly twice, to call tb-pick, and to contain while. Require cp-ask-lays to stay free of while. Require lt-gui-run to call cpg-export and not to call c:CPDG, cp-ask-lays, or getpoint. Require the two-way page assignment that flips only between pld and cpdg to be absent from c:H566. Require gui-actions, cp-gui-actions, and the new lt actions to set *GUI-PAGE* from the literals pld, cpdg, and lt, and require gui-show to name lt_gui.

    Load cpg-safe-lay with the other cpg defuns once it exists and evaluate it with the primitives those helpers already use. A normal layer and a comma separator returns the same layer. A layer containing that separator, a double quote, or a newline returns nil. A layer whose first character is =, +, -, or @ returns nil. An empty string returns nil.

    Next to the existing pair case, evaluate cpg-intervals on metres 30087 area 10 and nil, then metres 30100 area 12 and nil. Expect L 13, volume 143, and a nil unused volume. Do not change the defun under test. Extend the PASS line with a Ly Trinh clause. Keep the existing PASS sentence.
  </action>
  <verify>
    <automated>PYTHONUTF8=1 uv run ruff check scripts/check_cpdg_boundary.py && PYTHONUTF8=1 uv run ruff format --check scripts/check_cpdg_boundary.py && PYTHONUTF8=1 uv run python -c "import pathlib,subprocess,sys; p=pathlib.Path('scripts/check_cpdg_boundary.py'); compile(p.read_text(encoding='utf-8'), str(p), 'exec'); r=subprocess.run([sys.executable, str(p)], capture_output=True, text=True); blob=r.stdout+r.stderr; assert r.returncode!=0 and 'member page lt' in blob; print('red ok')"</automated>
  </verify>
  <done>Ruff accepts the checker. Running it against the current sources fails on the page-list assert and prints member page lt. The red command prints red ok.</done>
</task>

<task type="auto">
  <name>Add the Ly Trinh tab and pass its layer list to the CSV writer</name>
  <files>autolisp/hoang_566.dcl, autolisp/hoang_566.lsp, scripts/check_cpdg_boundary.py</files>
  <read_first>
    Read kcs_gui and cpdg_gui in autolisp/hoang_566.dcl. Read gui-actions, gui-show, c:H566, cp-gui-actions, cp-gui-bind, cp-gui-pick-layer, cp-ask-lays, tb-pick, and c:CPDGX in autolisp/hoang_566.lsp. Read the new checker asserts. Do not open a drawing and do not APPLOAD.
  </read_first>
  <action>
    Keep one UTF-8 BOM and CRLF on both autolisp files. Do not edit c:CPDG, the PLD toggle keys, src/kcs_core/calc.py, or cpg-aea. Do not edit cpg-intervals. Do not put the removed tim/bo names back. Do not add a load-time demo. Do not add a package. Do not touch .gsd/dispatch-isolation-sentinel.json. If a checker literal does not match this wiring, fix the checker without deleting an existing CPDG, undo, wall, GUI, or pair-interval case.

    In autolisp/hoang_566.dcl, add one enabled button to the existing tab row of kcs_gui, after the CPDG button and before that row closes. Match the CPDG button's indent. Key tab_lt, label Ly Trinh. Change nothing else in kcs_gui. Add that same button to cpdg_gui's tab row and leave the CPDG button disabled. Update KCS_GUI_BASELINE so it is still exactly the normalized kcs_gui text, including the new button and the blank line before cpdg_gui. The checker compares the file after turning CRLF into LF.

    Add dialog lt_gui by copying cpdg_gui. Three tab buttons in the same order, with only tab_lt disabled. Keep the Mục and Status columns, the lines and stat list boxes, the stat width of 36, Đóng, and key run. The run label is Tính. Do not give this dialog the CPDG run label.

    In autolisp/hoang_566.lsp, store *LT-TEXT*, *LT-DONG*, and *LT-KL*. The first two are one-item layer lists, the same shape cp-ask-lays already returns, because bc-lay-str walks a list. *LT-KL* is a list of layer names. lt-gui-seed clears a value that fails cp-gui-names, and clears a text or dóng value whose length is not 1. Call it from c:H566 beside cp-gui-seed. Do not let these stores write *GUI-ROWS*, *CPDG-LDX*, or *CPDG-TC*.

    lt-gui-rows returns Lý trình, Dóng TK, KL. Status for each row is cp-gui-join of its store. Fill, arm, and actions follow the CPDG page, with *LT-PICK* instead of *CPDG-PICK*. Double-click still closes the dialog and binds outside it.

    Each tab button sets *GUI-PAGE* to a literal page name and then done_dialog 4. The PLD page's two tab actions still call gui-save first. The other pages do not. Wire tab_lt on the PLD and CPDG pages, and wire tab_pld and tab_cpdg on the Ly Trinh page. Delete the rc 4 branch that assigns *GUI-PAGE* by flipping pld and cpdg; the tile has already stored the page. gui-show opens kcs_gui, cpdg_gui, or lt_gui from that variable and fills the matching page. rc 2 on lt calls lt-gui-run, rc 3 on lt calls lt-gui-bind, and the other pages keep gui-add, cp-gui-run, gui-bind, and cp-gui-bind.

    Leave cp-ask-lays as one pick with no while. Split the acceptance cond out of cp-gui-pick-layer into cp-gui-lay-of on an existing selection, and keep cp-gui-pick-layer as entsel plus that function so the call inside cp-ask-lays stays. Lý trình and Dóng TK each call cp-ask-lays once, outside any while. A miss stores nil. KL calls tb-pick until Enter, then cp-gui-lay-of on that selection. A refused object does not end the loop. A repeated name is not appended. Enter with no accepted layer leaves *LT-KL* as it was. Enter after one or more accepted layers replaces *LT-KL*. Do not add removal-by-reselect.

    Move the c:CPDGX body that follows the two prompts into cpg-export of tlay, dlay, and klays. Leave the two prompts, their nil stops, and one call that passes the two default result layers in c:CPDGX. Call vl-load-com in the export so the tab path loads COM too. A nil text layer, dóng layer, or KL list prints and returns before any selection and before getfiled.

    Keep the moved station grammar, dóng read, duplicate-X stop, bc-mid axis 0, and cpg-near binding. The dóng X remains the section anchor. Sum closed outlines with a numeric area above 0 per KL layer after binding each outline to a dóng. Drop a repeated layer name before summing. Do not sum REGION entities; count them and print the count. Sort station rows with vl-sort before any interval call.

    For each KL layer, call the existing cpg-intervals once with rows of metres, that layer's area, and nil. The volume is the fifth element. The unused volume stays nil. L is the metre difference already on that record. Do not pass 0 for a missing area and do not round before cpg-aea. Run cpg-safe-lay on every KL name, using the registry separator, before getfiled. A nil result prints and writes no file. cpg-safe-lay may use only the operations cpg-at and cpg-flat already use.

    The CSV header is Ly trinh, Ly trinh (m), one DT column per KL layer, L (m), one KL column per KL layer, then Ghi chu. Keep the current INSUNITS labels, including the unitless print and the raw labels that omit squared and cubed units. Metres and L stay at 3 places, areas at 3, volumes at 6, through cpg-cell. A missing area or volume is blank. The note is no plus the layer name when the area is missing, or the layer name and the count when the count is above 1, joined with a semicolon, and it is one cpg-csv field. Do not copy drawing text into the note. No total row. No Km prompt and no window prompt on the tab path. lt-gui-run only calls cpg-export with the three stores.

    Commit only autolisp/hoang_566.dcl, autolisp/hoang_566.lsp, and scripts/check_cpdg_boundary.py. End the message with the Co-Authored-By trailer for Claude Code, with noreply@anthropic.com in angle brackets. Do not commit the sentinel, STATE, ROADMAP, or this plan.
  </action>
  <verify>
    <automated>PYTHONUTF8=1 uv run python scripts/check_cpdg_boundary.py && PYTHONUTF8=1 uv run ruff check scripts/check_cpdg_boundary.py && PYTHONUTF8=1 uv run ruff format --check scripts/check_cpdg_boundary.py</automated>
    <human-check>
      <test>On a disposable copy of the drawing, APPLOAD autolisp/hoang_566.lsp, run H566, open Ly Trinh, pick one station layer, one dóng layer, and at least two KL layers, then press Tính and open the CSV. Also run CPDGX from the command line. Do not save the source DWG.</test>
      <expected>The drawing is unchanged. The tab writes one CSV and no workbook. Each station is one row, each KL layer has its own area and volume, a missing area is blank, and one interval matches L times (A1+A2) / 2. Command-line CPDGX still asks for two layers and still exports the two default result layers. PLD and CPDG still scan as before.</expected>
      <why_human>AutoCAD and Excel cannot be driven from this plan. APPLOAD stays a manual check.</why_human>
    </human-check>
  </verify>
  <done>The checker prints its PASS line, including the existing CPDGX sentence and the Ly Trinh clause, and exits 0. Ruff accepts the checker. Both autolisp files still have one BOM and CRLF. APPLOAD is not claimed.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| picked layer name to CSV header and note | A layer name crosses into a file Excel will open |
| dialog action to page token | A tile callback must not treat a layer name as lisp |
| dóng X to row identity | The dóng, not an outline center, decides the station |
| command to drawing database | The export must not be able to modify entities |

## STRIDE Threat Register

ASVS L1. Block at high. No package is installed.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-eir-01 | Tampering | cpg-safe-lay | high | mitigate | Before getfiled, refuse a KL name that contains the registry separator, a quote, a newline, or a leading =, +, -, or @. Station text still passes through cpg-flat. Notes are built from those accepted names and quoted by cpg-csv |
| T-eir-02 | Tampering | c:CPDGX and cpg-export | high | mitigate | The checker asserts both defuns lack entmod, entdel, entmake, a command call, vla-delete, and vla-put-. No undo group and no save |
| T-eir-03 | Tampering | cpg-near | high | mitigate | Keep bc-mid on axis 0 and cpg-near. Do not bind a station to an outline center. The existing cpg-near cases stay |
| T-eir-04 | Tampering | cpg-intervals | high | mitigate | Do not edit the helper. A missing area is passed as nil, once per KL layer. The pair case and the one-area case must both stay nil rather than 0 |
| T-eir-05 | Tampering | action_tile | medium | mitigate | Page names are source literals. Layer names are stored with setq and never concatenated into an action string |
| T-eir-06 | Information disclosure | getfiled | low | accept | The user picks the new CSV path. The command never opens a template |
| T-eir-SC | Tampering | package install | high | mitigate | This plan installs nothing. No package-manager command is added |
</threat_model>

<verification>
The checker and ruff pass from the repo root and do not load AutoCAD. The PASS line still covers the existing CPDG guards and the CPDGX sentence, and it also names Ly Trinh. The human check is the only host run.
</verification>

<success_criteria>
H566 opens a Ly Trinh tab, remembers lt, and lets one station layer, one dóng layer, and a comma-separated KL list produce one CSV. Each KL layer has its own blank-or-area and its own interval volume. c:CPDG and command-line CPDGX keep their current prompts. The offline checker passes. Manual APPLOAD remains pending.
</success_criteria>

<output>
Create .planning/quick/261019-eir-th-m-tab-gui-ly-trinh-trong-h566-d-ng-1-/261019-eir-SUMMARY.md when done. Status complete. Host APPLOAD pending. Do not commit the summary.
</output>
