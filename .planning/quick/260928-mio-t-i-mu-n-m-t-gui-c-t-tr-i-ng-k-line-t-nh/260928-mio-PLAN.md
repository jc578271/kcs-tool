---
phase: 260928-mio-gui
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - scratch/hoang_566.lsp
  - scratch/hoang_566.dcl
autonomous: true
requirements: []
estimate:
  tokens: 45000
  raw_tokens: 45000
  tasks: 1
  confidence: low
must_haves:
  truths:
    - "GUI opens one dialog. The left list starts as Tự nhiên, Vết bùn, Đánh cấp, K98. The right side has five ticks, TRIMBUN, K98BIEN, HTCU, BOCAT, K98GIUA, all off"
    - "Đóng closes the dialog, draws nothing, and leaves the list and the ticks in lisp globals for the next GUI"
    - "Thêm quét hides the dialog, takes one entity pick, appends one row, and opens the dialog again. The first extra row is labeled Quét 1 because the four seed labels are already used"
    - "The dialog does not run the five existing entry points. Their bytes stay as they are"
    - "Nothing is opened or written to disk. The dialog file is found beside the lisp, with no drive-letter path in the new code"
  artifacts:
    - path: scratch/hoang_566.dcl
      provides: "One DCL dialog, two columns, exactly two buttons"
      contains: "kcs_gui"
    - path: scratch/hoang_566.lsp
      provides: "AutoLISP command c:GUI appended after the existing commands"
      contains: "c:GUI"
  key_links:
    - from: c:GUI
      to: scratch/hoang_566.dcl
      via: findfile of hoang_566.lsp, then the same directory
      pattern: findfile
    - from: the five toggles
      to: the tick global
      via: get_tile while the dialog is open
      pattern: get_tile
    - from: Thêm quét
      to: the row global
      via: one entsel, then append, then the dialog opens again
      pattern: entsel
    - from: the row global
      to: the left list
      via: start_list and add_list on every open
      pattern: add_list
---

<objective>
Append c:GUI to scratch/hoang_566.lsp and add scratch/hoang_566.dcl. One dialog shows the line registry on the left and one tick per existing output name on the right. Đóng keeps that state in memory and draws nothing. Thêm quét picks one entity and appends one row.

Purpose: The user wants the registry and the ticks visible before any later task binds them to geometry.
Output: The dialog file and the new command, UTF-8 with BOM on both files, existing lisp bytes unchanged.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@scratch/hoang_566.lsp
</context>

<tasks>

<task type="tracer">
  <name>Add the GUI dialog and c:GUI</name>
  <files>scratch/hoang_566.lsp, scratch/hoang_566.dcl</files>
  <read_first>
    scratch/hoang_566.lsp in the working tree is the only lisp source. Read its tail so the append point is the end of c:K98GIUA. Do not study or edit the geometry. Before writing, confirm the file is 82394 bytes, starts with the UTF-8 BOM, contains no CR byte, ends with a newline, and the SHA256 of the whole file is f602a529efad17a3d5dc31f486778d6ff9ec2d0c6b607b474a75ba16cf3c3726. If any of that fails, stop and do not write. Do not open a drawing and do not call a CAD or Excel host.
  </read_first>
  <action>
    Write both files as bytes. Do not let an editor save rewrite the existing lisp: that drops the BOM or inserts CR. Read the lisp bytes, assert the hash above, and write those exact bytes plus new UTF-8 bytes. The new lisp bytes must not include a second BOM and must not include a CR. The new dialog file is UTF-8 with one leading BOM and LF only. The letter D-with-stroke in Đóng cannot be stored in this machine's ANSI code page, so do not transcode the dialog to ANSI.

    The automated check rejects a token list. Do not write a rejected token anywhere in the appended lisp, including comments and strings. Comments and strings in the appended lisp contain no parenthesis characters. No new or edited defun uses the one-letter symbol that AutoLISP treats as true, not as a parameter, not as a local, not in lambda, not in foreach, and not as a setq target. Write the true symbol the same way the existing cond clauses write it. Do not replace the error handler. Do not read or assign a system variable. Do not start an undo group. Do not create, delete, or modify entities. Do not read entity data. Do not call the five existing entry points. Do not invoke a drawing command. The picked entity is stored as an ename and is never concatenated into an action string.

    Create scratch/hoang_566.dcl. The dialog name is kcs_gui, introduced as the text kcs_gui : dialog. Its label attribute is the ASCII word GUI. Every attribute is written with one space on each side of the equals sign and ends with a semicolon. Tile introducers are a colon, a space, then the tile name. The first row has two children: a list_box, then a column. The list_box key is lines, width 24, height 10. The column holds five toggle tiles and nothing else, in this order, keys trimbun, k98bien, htcu, bocat, k98giua, labels TRIMBUN, K98BIEN, HTCU, BOCAT, K98GIUA, each value the quoted character 0. The second row starts with one spacer tile that has no attributes, then exactly two button tiles. The spacer is what pushes the buttons to the right. The first button key is close, label Đóng, and it is the cancel tile so Esc dismisses the dialog. The second button key is scan, label Thêm quét. Neither button is the default button. The file has exactly eight label attributes: GUI, the five output names, Đóng, and Thêm quét. It has no action attribute, no parenthesis character, no standard accept or cancel cluster, and no prototype button. Callbacks live in the lisp.

    Append to the lisp, starting on the next line, a header in the same dash-banner style as the existing commands. The comment sentences are exactly these, and there are no other comment sentences. None of them contain a parenthesis:
    c:GUI opens one dialog from hoang_566.dcl beside this file.
    The left list is the line registry. The right side is one tick per output name. Ticks start off. Both stay in memory after the dialog closes.
    APPLOAD this file in a drawing you opened yourself, then run GUI.
    The command never opens a drawing and never writes a drawing to disk.
    ponytail: rows and ticks live in globals until a later command binds them. This command draws nothing.
    Use the same semicolon comment mark and the same dash banner the existing command headers use.

    New defuns, in this order, and no others: gui-path, gui-seed, gui-label, gui-save, gui-actions, gui-fill, gui-show, gui-add, c:GUI. Locals, in order: gui-path has lsp; gui-seed has none; gui-label has seeds, used, lab, n, try, s; gui-save has pair, key, val, out; gui-actions has lp, rp, pair, save, act0, act2; gui-fill has row, pair; gui-show has path, id, rc; gui-add has sel; c:GUI has rc. The two globals are *GUI-ROWS* and *GUI-TICK*. They are not locals. Never assign nil to either global after the seed. The characters gui-save appear exactly twice: the defun name and one string inside gui-actions.

    gui-path calls findfile on hoang_566.lsp. That filename appears exactly twice in the append: this argument, and the missing-file sentence. If findfile returns nil, return nil. Otherwise return vl-filename-directory of that path, a forward slash, and hoang_566.dcl. The forward-slash form is one quoted string. hoang_566.dcl appears exactly twice: the header comment and this string. kcs_gui appears exactly once in the lisp. Do not write a drive letter or an absolute path.

    gui-seed, only when *GUI-ROWS* is nil, sets it to four pairs in this order: Tự nhiên, Vết bùn, Đánh cấp, K98, each dotted with nil. Only when *GUI-TICK* is nil, sets it to five pairs in this order: trimbun, k98bien, htcu, bocat, k98giua, each dotted with the quoted character 0. Those four seed strings appear exactly twice in the append, once here and once in gui-label, in that same order both times, and nowhere else. Each quoted tick key appears exactly once. The only quoted character 0 strings are these five. The quoted keys close, scan, and lines appear exactly once each, later, not here.

    gui-label sets seeds to those four strings and used to the cars of *GUI-ROWS*. Walk the seeds with foreach on s. Keep the first seed that is not a member of used. If none remain, start n at 1 and keep going while lab is nil. The candidate is the word Quét, one space, then itoa of n. That Quét string appears once. If the candidate is already used, add one to n, else keep it. Return the label. The four initial rows already use the seeds, so the first appended row is Quét 1.

    gui-save runs only while a dialog is open. Build a new list with foreach on pair. key is the car. val is get_tile of key. If val is non-nil, cons key and val onto out. If val is nil, cons the old pair onto out. Do not write a quoted zero there. Reverse out into *GUI-TICK* so the order stays the same.

    gui-actions builds lp and rp with chr 40 and chr 41, each of those calls exactly once. save is lp, the string gui-save, rp. act0 is save, then lp, the string done_dialog 0, rp. act2 is save, then lp, the string done_dialog 2, rp. foreach pair in *GUI-TICK* calls action_tile with the car and save, so a tick click stores the tiles and does not close the dialog. Then action_tile close with act0, and action_tile scan with act2. The source therefore contains action_tile exactly three times. Esc dismisses through the cancel button without reading the tiles; tick clicks already stored still remain. Both buttons read the tiles before they close.

    gui-fill calls start_list on lines with mode 3, foreach row add_list of the car, end_list, then foreach pair set_tile of the car to the cdr.

    gui-show sets path from gui-path. If path is nil, princ Không thấy hoang_566.lsp. GUI dừng. and return 0. That sentence appears once. If load_dialog fails, is not a number, or is below 1, princ Không mở được hộp thoại. GUI dừng. and return 0. Do not unload on that branch. If new_dialog of kcs_gui fails, unload once, princ that same cannot-open sentence, and return 0. The cannot-open sentence therefore appears twice. Otherwise gui-fill, gui-actions, start_dialog, unload once, and return that status. unload_dialog appears exactly twice. Every princ string starts with a newline escape, including the two in gui-add. entsel appears exactly once.

    gui-add calls entsel with Chọn một nét: . If that returns nil, princ Chưa chọn nét. Danh sách giữ nguyên. and do not append. Otherwise append one pair: gui-label dotted with the car of the pick. Do not loop inside gui-add.

    c:GUI calls gui-seed, sets rc to 2, and while rc is 2 sets rc from gui-show and, when it is 2, calls gui-add. End with princ. Draw nothing.

    After the check prints ok, commit only the two scratch files. scratch is gitignored, so git add -f those two paths and commit those same two paths. Message: feat(260928-mio): add GUI dialog for line registry and ticks. End the message with the Co-Authored-By trailer for Claude Code. Do not stage the dispatch sentinel, this plan, the summary, STATE.md, src, or tests. Do not push. Do not APPLOAD the lisp and do not open a drawing.
  </action>
  <verify>
    <automated>PYTHONUTF8=1 uv run python -c "import hashlib,pathlib,re; b=pathlib.Path('scratch/hoang_566.lsp').read_bytes(); d=pathlib.Path('scratch/hoang_566.dcl').read_bytes(); assert b.startswith(bytes([239,187,191])) and d.startswith(bytes([239,187,191])); assert bytes([13]) not in b and bytes([13]) not in d; assert len(b)>82394; assert hashlib.sha256(b[:82394]).hexdigest()=='f602a529efad17a3d5dc31f486778d6ff9ec2d0c6b607b474a75ba16cf3c3726'; rest=b[82394:].decode('utf-8'); text=b.decode('utf-8-sig'); assert text.count('(')==text.count(')'); low=rest.lower(); dui=d.decode('utf-8-sig'); dlow=dui.lower(); q=chr(34); assert low.count('defun c:')==1 and low.count('defun gui-')==8; assert rest.count('gui-save')==2 and rest.count('(chr 40)')==1 and rest.count('(chr 41)')==1; assert rest.count('entsel')==1 and rest.count('unload_dialog')==2 and rest.count('(action_tile')==3; assert rest.count(q+'0'+q)==5; seeds=('Tự nhiên','Vết bùn','Đánh cấp','K98'); assert all(rest.count(s)==2 for s in seeds); fa=tuple(rest.find(s) for s in seeds); fb=tuple(rest.rfind(s) for s in seeds); assert fa[0]<fa[1]<fa[2]<fa[3]<fb[0]<fb[1]<fb[2]<fb[3]; ks=('trimbun','k98bien','htcu','bocat','k98giua'); kp=tuple(rest.find(q+k+q) for k in ks); assert all(rest.count(q+k+q)==1 for k in ks) and kp[0]<kp[1]<kp[2]<kp[3]<kp[4]; assert rest.count(q+'close'+q)==1 and rest.count(q+'scan'+q)==1 and rest.count(q+'lines'+q)==1; assert rest.count('kcs_gui')==1 and rest.count('hoang_566.lsp')==2 and rest.count('hoang_566.dcl')==2; assert 'findfile' in low and 'vl-filename-directory' in low and q+'/hoang_566.dcl'+q in rest; assert '(start_list '+q+'lines'+q+' 3)' in rest; assert '(action_tile '+q+'close'+q in rest and '(action_tile '+q+'scan'+q in rest; assert '(new_dialog '+q+'kcs_gui'+q in rest; assert 'done_dialog 0' in rest and 'done_dialog 2' in rest and '(while (= rc 2)' in rest; assert '(null *GUI-ROWS*)' in rest and '(null *GUI-TICK*)' in rest and '(append *GUI-ROWS*' in rest and 'Quét ' in rest; need=('Không thấy hoang_566.lsp. GUI dừng.','Không mở được hộp thoại. GUI dừng.','Chọn một nét:','Chưa chọn nét. Danh sách giữ nguyên.'); assert rest.count(need[0])==1 and rest.count(need[1])==2 and rest.count(need[2])==1 and rest.count(need[3])==1; assert 'D:' not in rest and 'd:/' not in low and 'ponytail:' in rest; assert all('(' not in s and ')' not in s for s in re.findall(q+r'([^'+q+r']*)'+q, rest)); assert all('(' not in line.split(';;',1)[1] and ')' not in line.split(';;',1)[1] for line in rest.splitlines() if ';;' in line); assert not re.search(r'\(setq\s+t\b', rest, re.I); assert not re.search(r'\(lambda\s*\(\s*t\b', rest, re.I); assert not re.search(r'\(foreach\s+t\b', rest, re.I); pats=[]; [pats.extend(m.group(1).replace('/',' ').split()) for m in re.finditer(r'\(defun\s+\S+\s*\(([^)]*)\)', rest)]; assert 't' not in [n.lower() for n in pats]; bad=('c:trimbun','c:k98bien','c:htcu','c:bocat','c:k98giua','ssget','entmake','entdel','entget','entmod','entupd','(command','vl-cmdf','command-s','setvar','clayer','cecolor','hatchgenerateboundary','vla-','_.open','_.save','_.qsave','break','extend','fillet','offset'); assert all(x not in low for x in bad); assert dlow.count(': button')==2 and dlow.count(': toggle')==5 and dlow.count(': row')==2 and dlow.count(': column')==1 and dlow.count(': list_box')==1 and dlow.count(': spacer')==1 and dlow.count(': dialog')==1; assert 'ok_cancel' not in dlow and 'ok_button' not in dlow and 'cancel_button' not in dlow and 'is_default' not in dlow and 'action' not in dlow and '(' not in dui; assert dui.count('label = ')==8 and dui.count('value = '+q+'0'+q)==5 and dui.count('is_cancel = true')==1; assert 'kcs_gui : dialog' in dlow and 'width = 24;' in dui and 'height = 10;' in dui; seq=('key = '+q+'lines'+q,'key = '+q+'trimbun'+q,'key = '+q+'k98giua'+q,': spacer','key = '+q+'close'+q,'key = '+q+'scan'+q); sp=tuple(dui.find(t) for t in seq); assert all(i>=0 for i in sp) and sp[0]<sp[1]<sp[2]<sp[3]<sp[4]<sp[5]; labs=('TRIMBUN','K98BIEN','HTCU','BOCAT','K98GIUA'); lp=tuple(dui.find('label = '+q+lab+q) for lab in labs); assert all(i>=0 for i in lp) and lp[0]<lp[1]<lp[2]<lp[3]<lp[4]; assert dui.count('Đóng')==1 and dui.count('Thêm quét')==1 and 'label = '+q+'GUI'+q in dui; print('ok')"</automated>
  </verify>
  <done>The python check prints ok. The only commit is scratch/hoang_566.lsp and scratch/hoang_566.dcl. The lisp was not loaded and no drawing was opened.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| user pick to lisp global | One entsel stores an ename. It must not become a command string or a path |
| dialog file path | The dcl path is the directory of the found lisp, not a typed path |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-mio-01 | Tampering | c:GUI on the open drawing | high | mitigate | No entity create, delete, or modify. No drawing command. No document open and no document save. The prefix hash stops the edit if the existing commands have changed |
| T-mio-02 | Tampering | dialog load path | medium | mitigate | findfile of hoang_566.lsp plus the same directory and a fixed file name. No drive-letter literal. Action strings are constants built with chr, never the picked ename |
| T-mio-SC | Tampering | package install | low | accept | No package is installed. AutoLISP and one DCL file only |
</threat_model>

<verification>
From the repo root, the python check in the task prints ok. Do not APPLOAD the lisp and do not open a drawing.
</verification>

<success_criteria>
The user can APPLOAD scratch/hoang_566.lsp in a drawing they opened, run GUI, and see one dialog. The left list is Tự nhiên, Vết bùn, Đánh cấp, K98. The right side is one off tick each for TRIMBUN, K98BIEN, HTCU, BOCAT, and K98GIUA. Đóng draws nothing and the next GUI shows the same list and ticks. Thêm quét hides the dialog, accepts one entity, appends Quét 1 on the first use, and shows the dialog again. The five existing commands are unchanged and are not called. Nothing is written to disk.
</success_criteria>

<output>
Create .planning/quick/260928-mio-t-i-mu-n-m-t-gui-c-t-tr-i-ng-k-line-t-nh/260928-mio-SUMMARY.md when done. Do not commit that summary.
</output>
