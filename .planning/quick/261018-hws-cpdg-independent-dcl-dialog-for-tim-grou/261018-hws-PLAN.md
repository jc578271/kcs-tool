---
phase: 261018-hws
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
  - autolisp/hoang_cpdg.dcl
  - tests/test_cpdg_dialog.py
autonomous: true
requirements: []
estimate:
  tokens: 70000
  raw_tokens: 45000
  tasks: 1
  confidence: low
must_haves:
  truths:
    - "CPDG opens dialog cpdg_gui from hoang_cpdg.dcl and never opens the H566 dialog kcs_gui"
    - "Tim, ground, and U choices are enames kept across close, pick, and reopen inside one command; Enter keeps the previous ename; Close does not trim or bo"
    - "Run recomputes each U center from the native box and only then asks for the existing zone window"
    - "An empty U-list tile does not remove the first U, and a disabled Run tile is not the only gate"
    - "The prefix, the trim span, the thirteen locked helpers, cp-u-pt, cp-fix-demo, and hoang_566.dcl stay as they are on HEAD"
  artifacts:
    - path: autolisp/hoang_cpdg.dcl
      provides: "Independent CPDG dialog"
      contains: "cpdg_gui"
    - path: autolisp/hoang_566.lsp
      provides: "Dialog loop in front of the existing zone walk"
      contains: "cpdg_gui"
    - path: tests/test_cpdg_dialog.py
      provides: "Source and contract guard"
      contains: "cpdg_gui"
  key_links:
    - from: c:CPDG run return
      to: the existing zone getpoint
      via: "cp-ready revalidates tim, ground, and U enames, then cp-ask-pts"
      pattern: "cp-ask-pts"
    - from: cp-u-cen
      to: cp-cen
      via: "bc-ent-box then the unchanged cp-u-pt"
      pattern: "cp-u-pt"
    - from: a pick button
      to: tb-pick
      via: "unload the dialog, then pick outside action_tile"
      pattern: "unload_dialog"
    - from: the nested error handler
      to: drawing restore
      via: "existing sysvar, stash, HPGAPTOL, layer, and undo restore, plus unload of dcl-id"
      pattern: "HPGAPTOL"
---

<objective>
Give c:CPDG its own DCL dialog for the tim, the natural ground, and the U polylines. Keep the zone, cell, trim, and boundary walk that already runs after those inputs exist.

Purpose: The user picks the same three inputs H566-style, without sharing H566's dialog, its DCL, or its selection globals.
Output: autolisp/hoang_cpdg.dcl, an appended edit in autolisp/hoang_566.lsp, and tests/test_cpdg_dialog.py. Uncommitted. Manual CAD test pending.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@autolisp/hoang_566.lsp
@autolisp/hoang_566.dcl
</context>

<tasks>

<task type="auto">
  <name>Open an independent CPDG dialog before the zone walk</name>
  <files>autolisp/hoang_566.lsp, autolisp/hoang_cpdg.dcl, tests/test_cpdg_dialog.py</files>
  <read_first>
    autolisp/hoang_566.lsp, working tree, not an old quick plan. Read by name only: gui-path, c:H566, cp-u-pt, cp-ask-pts, cp-has-en, cp-cen, tb-pick, tb-closed-p, bc-ent-box, and c:CPDG through the zone getpoint. Do not read a drawing. Do not APPLOAD. Do not call a CAD host. Do not edit the prefix or autolisp/hoang_566.dcl.
  </read_first>
  <action>
    Stop before writing if the prefix hash, the trim-span hash, or a balanced extract of any locked helper differs from HEAD. git show may drop CR, so compare after both sides are CRLF. The lisp file stays one UTF-8 BOM and CRLF, with no bare LF. Ignore any earlier quick-plan hash.

    The prefix is the first 119121 bytes after the BOM and must stay SHA256 65f18424365b0ecadbb80fd6538c96c2bfd1488035874d2741b1f2a6aa146dde. The trim span is the text from the start of cp-circle-nearest up to but not including cp-in-grp, and its UTF-8 SHA256 must stay 1be9f7016e3b37a11e76e5a9478d33ecf386e6bba1e7c0647f2fdf0bfb20b0fa. Extract the thirteen locked helpers by walking parentheses from each defun's opening paren, skipping parentheses inside quotes and comments, until depth returns to zero. Do not cut at the next defun. The thirteen are cp-cen, cp-in-grp, cp-free-pt, cp-bo-set, cp-bo-seeds, cp-bo-try, cp-bo-one, cp-ray-at, cp-pocket, cp-shift, cp-cut-grounds, cp-grp-at, and cp-zoom-back. Also leave cp-u-pt and cp-fix-demo byte-identical to HEAD by the same extractor. Do not edit gui-path, c:H566, autolisp/hoang_566.dcl, src, templates, tests other than the new file, or older quick-task artifacts.

    Create autolisp/hoang_cpdg.dcl as UTF-8 with one BOM and CRLF, no bare LF. One dialog, id cpdg_gui, label CPDG. No action attribute, no is_default, no allow_accept, no preview. Tiles, in order: button key tim label Chọn tim tuyến; text key tim_lay label Chưa chọn tim tuyến.; button key gnd label Chọn đường tự nhiên; text key gnd_lay label Chưa chọn đường tự nhiên.; a static text Nét chữ U TC/LDXKC; list_box key ulist, single selection, width 40, height 8; button key u_add label Thêm nét chữ U; button key u_drop label Bỏ nét đang chọn; button key run label Chạy CPDG with is_enabled false; button key cancel label Đóng with is_cancel true.

    Append only cp- helpers, and edit only cp-ask-pts plus the input portion of c:CPDG. New comments and new string literals contain no parenthesis characters. New locals and parameters must not be the one-letter symbol AutoLISP treats as true. Do not call the list-tail function whose name is last. Callbacks are action_tile of a key and vl-prin1-to-string of a quoted constant form. Do not build those forms by concatenating parenthesis characters, and do not put user text inside them. AutoLISP is dynamically scoped: a constant callback may set a local of the function that called start_dialog. Do not claim that a string callback is isolated from those locals. Do not read or write the H566 selection globals. Do not call gui-show, gui-fire, or new_dialog of kcs_gui. Do not load hoang_566.dcl.

    cp-dcl-path returns the first existing hoang_cpdg.dcl and otherwise nil. Search order: the directory of findfile hoang_566.lsp, then a bare findfile of hoang_cpdg.dcl, then the APPLOAD history walk already used by gui-path. In that history, accept only a FileN value whose base name is HOANG_566 and whose extension is .LSP, then look for hoang_cpdg.dcl beside it. Do not probe C:/h566. Do not embed a repo path. Do not require hoang_566.dcl to exist.

    cp-lay-name reads one ename with entget and returns group 8 when that value is a non-empty string. Otherwise nil. Never call tb-lay.

    cp-dcl-off unloads dcl-id when it is a number greater than or equal to 1, then sets dcl-id to nil. It does nothing when dcl-id is nil. dcl-id is a local of c:CPDG. cp-show and the pick helpers must not declare their own dcl-id.

    cp-curve-ok takes an ename and a circle flag. It alerts and returns nil when entget fails, when the type is INSERT, when the type is outside the allowed set, or when the layer table entry is missing, not numeric, frozen, or locked. The frozen and locked test is the existing logand of bits 1 and 4. Tim allows LINE, ARC, CIRCLE, SPLINE, LWPOLYLINE, and POLYLINE. Ground allows the same set without CIRCLE. Alerts, with no claim that the command has already stopped: Đối tượng chọn là BLOCK. Lệnh không phá khối. — Chỉ nhận LINE ARC CIRCLE SPLINE LWPOLYLINE hoặc POLYLINE. — Chỉ nhận LINE ARC SPLINE LWPOLYLINE hoặc POLYLINE. — Layer đang đóng băng hoặc đang khóa. — Không đọc được đối tượng đã chọn. A nil return does not modify the drawing.

    cp-take-curve takes a prompt, the circle flag, and the other curve's ename. It calls cp-dcl-off, then one tb-pick. A nil pick returns nil. A failed cp-curve-ok returns nil. When both layers exist and their strcase values match, alert Layer tim tuyến trùng layer đường tự nhiên. and return nil. Success returns the new ename. The caller replaces its stored ename only when the return is non-nil, so Enter and a rejected pick both keep the previous ename.

    cp-u-cen takes one ename, does not modify it, and is the only new center path. INSERT prints Đối tượng là BLOCK. Không phá khối. Chọn lại. A type other than LWPOLYLINE or POLYLINE prints Chỉ nhận LWPOLYLINE hoặc POLYLINE đang mở. Chọn lại. A closed curve, using tb-closed-p, prints Nét đang kín. Chọn nét chữ U đang mở. A failed or empty bc-ent-box, or a nil cp-u-pt, prints Hộp nét bị dẹp hoặc không đọc được. Chọn lại. Success returns that cp-u-pt point and prints nothing. cp-u-pt still calls cp-cen. Do not read vertices and do not call cp-box-of or cp-center.

    Replace cp-ask-pts so it takes one ename list and does not pick. Nil or empty returns nil. Walk in list order. The first nil from cp-u-cen returns nil rather than a shorter list. Otherwise return the centers in that same order. Its only caller is the run gate.

    cp-u-index takes the list tile string and the U count. Return nil when the value is not a string, when it is empty, when any character is not a digit, or when the resulting index is outside the list. Only a non-empty digit string may reach atoi. The string 0 is a real index when the list is not empty. The drop path calls cp-u-index and does not call atoi itself.

    cp-add-u calls cp-dcl-off, then repeats tb-pick with the prompt Chọn nét móng chữ U, Enter để xong: until the pick is nil. A duplicate ename, using cp-has-en, prints Nét này đã chọn. and adds nothing. A cp-u-cen point adds the ename only, at the end of the pick order, and the point is discarded. A nil from cp-u-cen adds nothing. Enter keeps every ename already stored.

    cp-drop-u calls cp-u-index with the tile captured for this dialog return. Nil prints Chưa chọn nét chữ U trong danh sách. and does not change the list. A real index rebuilds the list without that item and keeps the relative order of the rest.

    cp-show takes the tim ename, the ground ename, and the U ename list. It finds the DCL with cp-dcl-path. A miss prints Không thấy hoang_cpdg.dcl. CPDG dừng. and returns 0 without load_dialog. A load_dialog result that is not a number greater than or equal to 1 prints Không mở được hộp thoại. CPDG dừng. and returns 0. A failed new_dialog of cpdg_gui unloads that id, prints the same open failure, and returns 0. On success, set dcl-id, fill the tiles, install callbacks, start_dialog, unload with cp-dcl-off, and return the dialog code. Fill tim_lay and gnd_lay with the layer name, or with Không đọc được layer. when the ename exists but has no layer, or with the initial chưa chọn sentence when the ename is nil. Fill ulist in pick order with the same layer rule. mode_tile run is enabled only when all three inputs are present; otherwise it stays disabled. Enabling the tile does not authorize the walk. Callbacks, and no others: tim does done_dialog 2; gnd does done_dialog 3; u_add does done_dialog 4; u_drop sets cp-tile from get_tile of ulist and then does done_dialog 5; run does done_dialog 1; cancel does done_dialog 0. Those callbacks must not pick, must not call cp-ask-pts, and must not call command.

    cp-ready rechecks outside the dialog. The tim ename must pass cp-curve-ok with circles allowed. The ground ename must pass without circles. The two layers must both exist and differ in strcase. cp-ask-pts of the U ename list must return a point list. Only then set tlay, glay, and pts from those live results and return true. Any miss prints Đầu vào không còn hợp lệ. CPDG chưa chạy. and returns nil. Do not reuse a center stored earlier.

    In c:CPDG, add locals for dcl-id, cp-tile, the tim ename, the ground ename, the U ename list, the dialog code, and the go flag. Initialize dcl-id and the selections to nil. Delete the error-handler assignment that clears the two H566 dialog globals. Leave every other restore in that handler: the previous error function, the existing error sentence, cp-esc, cp-unstash, HPGAPTOL, LAYERP, the undo end and undo, OSMODE, CMDECHO, TRIMEXTENDMODE, and CLAYER. Also call cp-dcl-off from that handler. Replace the tim pick, the ground pick, and the old cp-ask-pts call with a loop. Start the code at 1. While the code is non-nil and non-zero and go is still nil, clear cp-tile, call cp-show, and branch: 2 takes the tim, 3 takes the ground, 4 adds U curves, 5 drops one U, 1 sets go only when cp-ready returns true. Code 0, or a nil code, leaves go nil. When go is true, enter the existing progn whose first input form is the zone getpoint Góc thứ nhất, hoặc Enter để lấy cả bản vẽ. When go is nil, print CPDG dừng. and do not enter that progn. Do not open an undo group before that progn. Do not edit any form inside the zone progn. Do not change cp-shift, the cell split, the trim, the boundary walk, HPGAPTOL's use inside the walk, or the undo group. Do not feed the tim or the ground into bc-cells. Do not add a farther hit, a wider gap, another seed, a second isolation, or a direct-ring fallback. A center that later lies on a wall stays refused by the unchanged boundary helper.

    Esc during a pick may still enter the nested error handler. That path must restore the drawing and unload the dialog, and it must not start the zone walk. Enter during a pick must not.

    Write tests/test_cpdg_dialog.py with pytest and the standard library only. No new dependency and no Lisp interpreter. The module docstring states that a pure index helper in the test does not execute AutoLISP and does not prove the drawing. Cover all of the following, and leave this file as the durable guard: one UTF-8 BOM, CRLF, no bare LF, the prefix hash, and the trim-span hash; balanced extracts of the thirteen locked helpers, of cp-u-pt, and of cp-fix-demo equal HEAD after CRLF normalization; hoang_566.dcl bytes equal HEAD; the new DCL has the cpdg_gui id, the nine keys, Đóng as is_cancel, run without is_default, and no action attribute; every action_tile in the appended region is a vl-prin1-to-string form whose quoted body does not pick or run the walk; the appended region has no H566 dialog globals, no load of hoang_566.dcl, no kcs_gui, no gui-fire, and no gui-show; cp-dcl-path contains neither C:/h566 nor hoang_566.dcl; appended comments and string literals contain no parenthesis characters; new defun local and parameter lists do not contain the one-letter true symbol; no call of the list-tail function whose name is last; atoi appears only inside cp-u-index and only after the empty-string refusal; the zone-prompt slice of c:CPDG through the end of that defun, after stripping one trailing run of closing parentheses and whitespace, equals the same slice of HEAD; the run branch reaches cp-ask-pts before that prompt; the error handler still contains the restore names above and unload_dialog. Parse the appended region enough to reject an if with fewer than two branches or more than three. Also reject an appended call of entdel, of the trim and split helpers tb-trim-one, tb-line-split, and tb-poly-split, of tb-h566-lay, of bc-bo, of bc-map, of an h566_ name, of vla-save, of vla-open, of a save or open command, or of a new c:H566. The small Python index helper must treat an empty string as no index, the string 0 as index 0 when the list is not empty, a non-digit as no index, and an out-of-range digit string as no index. Say in that test's docstring that it locks the rule and does not run the lisp.

    Run the verify commands from the repo root. Delete any temporary checker under scratch before finishing. Then write the summary. Do not git add, commit, or push. Do not stage the dispatch sentinel. The summary must say uncommitted; manual CAD test pending. Do not mark that manual test green, and do not run it. Do not open a drawing and do not APPLOAD.
  </action>
  <verify>
    <automated>uv run pytest tests/test_cpdg_dialog.py -q &amp;&amp; git diff --check</automated>
  </verify>
  <done>pytest prints a passing run for tests/test_cpdg_dialog.py, git diff --check is clean, and the three implementation files are the only task edits. The lisp is uncommitted. No drawing was opened. The summary says uncommitted; manual CAD test pending.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| dialog tile to command state | Tile values and picked enames are untrusted until the run gate checks them again |
| DCL file to AutoCAD | A dialog file on the search path can contribute tiles, so this command must load only its own file and id |
| command to the open drawing | The selection change must not start trim or bo, and must not weaken the existing undo and sysvar restore |

## STRIDE Threat Register

ASVS L1. Block at high.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-hws-01 | Tampering | action_tile | high | mitigate | Callbacks are vl-prin1-to-string of quoted constants. The DCL has no action attribute. Callbacks only return a dialog code or copy the U-list tile |
| T-hws-02 | Tampering | cp-u-index | high | mitigate | An empty or non-digit tile returns nil before atoi. The drop path has no atoi of its own, so an empty selection cannot remove the first U |
| T-hws-03 | Tampering | cp-ready | high | mitigate | Store enames, not centers. On run, recheck tim, ground, layer clash, and every U, then recompute centers through bc-ent-box, cp-u-pt, and cp-cen. A disabled tile is not the gate |
| T-hws-04 | Tampering | H566 dialog state | high | mitigate | Load only hoang_cpdg.dcl and new_dialog cpdg_gui. Do not call gui-show or gui-fire. Remove the error-handler write of the two H566 dialog globals and do not replace it |
| T-hws-05 | Tampering | dialog id and undo | high | mitigate | Unload dcl-id on every normal return, before every pick, and in the nested error handler. Keep the existing sysvar, stash, HPGAPTOL, layer, and undo restore. A failed dialog does not open an undo group |
| T-hws-06 | Denial of service | missing DCL | high | mitigate | A missing file, a failed load_dialog, or a failed new_dialog prints the stop sentence and returns before the zone getpoint |
| T-hws-07 | Spoofing | cp-dcl-path | high | mitigate | Accept only the file name hoang_cpdg.dcl beside the lisp, on the search path, or beside the APPLOAD history entry for this lisp. No repo path and no C:/h566 probe |
| T-hws-SC | Tampering | package install | low | accept | No package is installed. AutoLISP, one DCL file, and one pytest file only |
</threat_model>

<verification>
From the repo root, uv run pytest tests/test_cpdg_dialog.py -q passes and git diff --check is clean. The test locks the prefix, the trim span, the thirteen helpers, the untouched center demo, the H566 DCL bytes, the dialog keys, the callback form, the run-before-zone order, and the empty-tile rule.
</verification>

<success_criteria>
c:CPDG collects tim, ground, and U enames through cpdg_gui, recomputes native box centers only after an explicit run, and then uses the unchanged zone walk. The lisp and the new DCL are uncommitted. The manual CAD test is pending, not passed.
</success_criteria>

<output>
Create .planning/quick/261018-hws-cpdg-independent-dcl-dialog-for-tim-grou/261018-hws-SUMMARY.md when done. Record uncommitted; manual CAD test pending. Do not commit.
</output>
