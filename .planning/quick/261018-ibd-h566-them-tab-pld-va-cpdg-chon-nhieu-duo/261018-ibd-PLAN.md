---
phase: 261018-ibd
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.dcl
  - autolisp/hoang_566.lsp
autonomous: true
requirements: []
estimate:
  tokens: 45000
  raw_tokens: 25000
  tasks: 1
  confidence: low
must_haves:
  truths:
    - "H566 still opens the existing PLD page first. The line list, the four ticks, Đóng, and Thêm quét behave as they do now. The only addition on that page is a PLD/CPDG switch."
    - "CPDG is a second page in the same c:H566 loop, with the same two lists and no PLD ticks. Its rows are Tim tuyến, Đường tự nhiên, and Nét chữ U."
    - "Tim tuyến and Đường tự nhiên each keep one object. The status shows that object's layer and does not write the shared layer memory."
    - "Nét chữ U keeps several objects. The status is their handles joined by a comma with no spaces. Picking one that is already listed removes it."
    - "Chạy calls the existing c:CPDG without the three pick prompts. The window prompt, the trim, and the boundary walk stay. CPDG typed alone still prompts."
  artifacts:
    - path: autolisp/hoang_566.dcl
      provides: "PLD dialog kcs_gui plus CPDG dialog kcs_cpdg"
      contains: "kcs_cpdg"
    - path: autolisp/hoang_566.lsp
      provides: "Tab switch, comma-separated U handles, and the GUI pick source for c:CPDG"
      contains: "cp-gui-pts"
  key_links:
    - from: the CPDG button
      to: dialog kcs_cpdg
      via: "*GUI-TAB and done_dialog 4 inside the existing c:H566 loop"
      pattern: "kcs_cpdg"
    - from: the Nét chữ U row
      to: the status list
      via: "gui-csv joins group-5 handles with a comma"
      pattern: "gui-csv"
    - from: Chạy
      to: c:CPDG
      via: "*CP-FROM makes the tim, ground, and U prompts read *CP-ROWS instead of asking"
      pattern: "*CP-FROM"
    - from: those U enames
      to: the existing pts walk
      via: "cp-u-pt, then the unchanged cp-shift and boundary walk"
      pattern: "cp-gui-pts"
---

<objective>
Add a CPDG page to the H566 dialog. Page one stays the PLD registry. Page two registers the three picks c:CPDG already asks for, and the U row can hold more than one object, shown comma-separated.

Purpose: The user wants CPDG in the H566 window, not a second command UI and not a second geometry path.
Output: autolisp/hoang_566.dcl and autolisp/hoang_566.lsp. Uncommitted. Awaiting manual user test.

DCL has no tab tile. Two buttons, PLD and CPDG, swap two dialogs in the same file. That is the whole navigation. Do not add a UI library.

Selection today: a PLD row stores one ename. The status shows that entity's layer through gui-stat, which also writes *GUI-LAY*. The commands read the ename when *GUI-FROM* is set. CPDG's tim pick and ground pick are the same kind of single object, but c:CPDG then keeps only the layer of each one (one tlay, one glay). The U pick is the only multi-object input: each open polyline becomes a box center through cp-u-pt, and those points stay the pts list. Do not accept a comma list for tim or ground. A second tim layer or a second ground layer would be a new calculation.

Assumption: the H566 page stays the primary noun. CPDG is added beside PLD, not promoted over it. The user required both pages.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@autolisp/hoang_566.dcl
@autolisp/hoang_566.lsp
</context>

<tasks>

<task type="tracer">
  <name>Add the CPDG page and feed the existing picks</name>
  <files>autolisp/hoang_566.dcl, autolisp/hoang_566.lsp</files>
  <read_first>
    autolisp/hoang_566.dcl and autolisp/hoang_566.lsp in the working tree. Read by name: gui-path, gui-seed, gui-save, gui-arm, gui-stat, gui-actions, gui-fill, gui-show, gui-bind, c:H566, cp-ask-pts, cp-u-pt, cp-has-en, and the three pick sites plus the error handler inside c:CPDG. Do not read a drawing. Do not APPLOAD. Do not call a CAD host. Do not copy anything to C:/h566.
  </read_first>
  <action>
    Edit only autolisp/hoang_566.dcl and autolisp/hoang_566.lsp. Both stay one UTF-8 BOM and CRLF, with no bare LF and no second BOM. If the python check's prefix hash or the cp-inside span hash does not match before you edit, stop. New lisp defuns go after gui-bind and before c:H566. Do not insert a defun in front of gui-path, between gui-stat-demo and gui-actions, or anywhere from cp-inside through the line before c:CPDG.

    Leave these functions byte-identical: gui-path, gui-seed, gui-save, gui-arm, gui-lay-get, gui-lay-put, gui-stat, gui-stat-demo and the load hook that follows it, gui-src, gui-picked, gui-mid, gui-hatches, gui-on, gui-fire, gui-add, cp-u-pt, cp-ask-pts, and every function from cp-inside up to but not including c:CPDG. Do not edit the PLD commands. Do not add a pytest file, a third lisp file, or a docs file other than the summary this plan names. Do not git add, commit, or push. Do not stage the dispatch sentinel.

    The python check rejects a fixed token list inside the new defuns. Read that list from the verify command and keep every token out of the new defuns, including comments and strings. New comments and strings contain no parenthesis characters. New parameters and locals must not be the one-letter symbol AutoLISP treats as true. Do not call the list function whose name is last. Do not redefine cp-drop, cp-lay, or cp-join. The new defuns, in this order, are gui-csv, gui-csv-demo, cp-seed, cp-arm, cp-shown, cp-hdl, cp-u-ok, cp-unpick, cp-bind, cp-gui-sel, cp-gui-pts, gui-run.

    DCL. In kcs_gui, insert one row as the first child, before the existing list row. Two buttons, keys tab_pld and tab_cpdg, labels PLD and CPDG. Do not change the dialog name, the label Nhấp đúp tên để đăng ký, the list keys, the four toggle keys, Đóng, or Thêm quét. After kcs_gui, add dialog kcs_cpdg, label CPDG. Same tab row. Then one row with the Line list and the Status list, keys lines and stat, widths 18 and 36, height 10. Then one row with a spacer, Đóng as the cancel button key close, and Chạy key run. No toggles, no scan key, no action attribute, no parenthesis character. Attribute style stays one space on each side of the equals sign.

    gui-csv joins strings with a comma and no spaces. Skip a part that is not a non-empty string. No parts returns an empty string. gui-csv-demo returns true only when gui-csv of nil is the empty string, gui-csv of the one-element list A is A, gui-csv of A B C is A,B,C, and gui-csv of A then nil then B is A,B. On failure princ a newline and gui-csv-demo failed. Call it once at load through vl-catch-all-apply, and princ the same failure text when that apply catches an error. That hook sits immediately after gui-csv-demo.

    cp-seed rebuilds *CP-ROWS* as exactly three pairs in this order: Tim tuyến, Đường tự nhiên, Nét chữ U. Keep an existing cdr via assoc. A missing row is dotted with nil. Do not read or write *GUI-ROWS* or *GUI-LAY*. cp-arm reads the lines tile the way gui-arm does, stores the index in *GUI-PICK*, and does not call gui-save. cp-hdl returns the group-5 string of an ename, or nil. cp-shown, for Nét chữ U, returns gui-csv of cp-hdl on each stored ename. For the other two rows it returns the group-8 layer of the one ename, or the empty string. It must not call gui-stat or gui-lay-put. The label Đường tự nhiên is already a PLD row, so a CPDG status must not write the shared layer memory.

    cp-u-ok takes an ename and princs, then returns nil, for the same four failures as cp-ask-pts, in the same order, with these sentences: Đối tượng là BLOCK. Không phá khối. Chọn lại. — Chỉ nhận LWPOLYLINE hoặc POLYLINE đang mở. Chọn lại. — Nét đang kín. Chọn nét chữ U đang mở. — Hộp nét bị dẹp hoặc không đọc được. Chọn lại. Use tb-closed-p, vl-catch-all-apply of bc-ent-box, and cp-u-pt. A kept curve returns the cp-u-pt point. Do not modify the entity. Do not treat a repeated ename here.

    cp-unpick returns the list without that ename, order preserved. An empty result is nil. cp-bind reads nth of *GUI-PICK* in *CP-ROWS*. A missing row princs Chưa chọn tên. Danh sách giữ nguyên. Otherwise entsel with Chọn nét cho, the row name, and a colon, the same prompt shape gui-bind uses. A missed pick princs Chưa chọn nét. Danh sách giữ nguyên. For Nét chữ U, a failed cp-u-ok leaves the row unchanged. If cp-has-en already holds that ename, store cp-unpick and princ Đã bỏ nét này. Otherwise append the ename, first object included. For Tim tuyến and Đường tự nhiên, replace the cdr with that one ename. Do not append, do not comma-join, and do not validate them here. c:CPDG already refuses a block, a bad type, a frozen layer, and a locked layer when Chạy feeds it the ename. Do not call gui-lay-put. Do not write *GUI-ROWS*.

    cp-gui-sel takes a label and returns a one-pick list, the ename then the point 0,0,0, only when the cdr is an ename. Otherwise nil. cp-gui-pts walks the Nét chữ U enames in order, keeps each cp-u-ok point, and returns nil when none remain. gui-run sets *CP-FROM* true, applies c:CPDG, then sets *CP-FROM* nil. It must not set *GUI-FROM*.

    gui-show calls cp-seed beside the existing gui-seed call. The dialog name is kcs_cpdg only when *GUI-TAB* is cpdg. Otherwise it stays kcs_gui. gui-fill's non-cpdg branch is the current body, still filling *GUI-ROWS* through gui-stat and the ticks through set_tile. The cpdg branch lists *CP-ROWS* and cp-shown, and does not set_tile a tick. gui-actions on kcs_gui keeps the current tick, close, scan, and lines callbacks. Add the two tab callbacks there, each calling gui-save, setting *GUI-TAB* to pld or cpdg, then done_dialog 4. Build every new callback with chr 40 and chr 41 so the parenthesis characters stay out of string literals. On kcs_cpdg, do not bind the tick keys or scan. close is done_dialog 0 without gui-save. lines is cp-arm then done_dialog 3. run is done_dialog 6 without gui-save. The tab callbacks set *GUI-TAB* and done_dialog 4 without gui-save, because those tiles are not on this dialog.

    c:H566 calls cp-seed, then sets *GUI-TAB* to pld so each run starts on the PLD page, then the existing princ. Add one princ, with no parenthesis characters: Tab CPDG đăng ký tim, đường tự nhiên và nét chữ U. Keep the old princ. The loop still calls gui-add on status 2 and gui-bind on status 3. Status 6 calls gui-run. Status 4 has no extra call. The dialog opens again for any non-zero status. gui-bind, when *GUI-TAB* is cpdg, calls cp-bind and does not run the old body. The old body stays the other branch, still substituting into *GUI-ROWS*.

    Inside c:CPDG, change only the error-handler clear and the three pick expressions. Add *CP-FROM* nil beside the existing *GUI-FROM* nil. The tim test becomes not setq sel of: if *CP-FROM* then cp-gui-sel of Tim tuyến, else the existing tb-pick of Chọn tim tuyến. The ground test is the same with Đường tự nhiên and Chọn đường tự nhiên. The pts setq becomes if *CP-FROM* then cp-gui-pts, else cp-ask-pts. Do not set *CP-FROM* true inside c:CPDG. Do not edit the window prompt, the undo group, the trim, or the boundary walk. A nil tim, a nil ground, or a nil pts list still stops through the existing sentences, and a nil pts list still stops before the window and before undo. Standalone CPDG leaves *CP-FROM* unset, so the three prompts stay.

    After the python check prints ok, write the summary and stop. The summary must say uncommitted; awaiting manual user test. Do not APPLOAD the lisp and do not open a drawing.
  </action>
  <verify>
    <automated>PYTHONUTF8=1 uv run python -c "import hashlib,pathlib,re; p=pathlib.Path('autolisp/hoang_566.lsp'); d=pathlib.Path('autolisp/hoang_566.dcl'); b=p.read_bytes(); db=d.read_bytes(); bom=bytes([239,187,191]); assert b.startswith(bom) and b.count(bom)==1 and db.startswith(bom) and db.count(bom)==1; assert b'\n' not in b.replace(b'\r\n', b'') and b'\n' not in db.replace(b'\r\n', b''); body=b[3:]; text=body.decode('utf-8'); i=body.find(b'(defun gui-path'); assert i==109732 and hashlib.sha256(body[:i]).hexdigest()=='c326b9ac062f30b5c3e7166f9f356307c548312b04ab1a7cb69caa1962071ac6'; j=body.find(b'(defun cp-inside'); k=body.find(b'(defun c:CPDG'); assert j>0 and k>j and body.count(b'(defun cp-inside ')==1 and body.count(b'(defun c:CPDG')==1 and hashlib.sha256(body[j:k]).hexdigest()=='7d35e45431bf1b2994db458ee5c3bbbca93bc66d7866f069148bb8847fd224f0'; fn=lambda s,name: (lambda a,z: s[a:z if z>=0 else len(s)])(s.find('(defun '+name), s.find('\n(defun ', s.find('(defun '+name)+1)); lock={'gui-path':'091ef187433a570a9a316af646c2b3fe61ae543537e28d1855981fa51ac3dcfb','gui-seed':'77888632a2f0c408d8d01e786fb7ed664a247c351603bb09effcbccb0106c098','gui-save':'9452a469bbc6eee7855f92ec206000ce7d2769bf8af0440196cbc6e0fc0f437c','gui-arm':'fc1e85d4d9da273d3b1d42fef4389421881f2cea0aaab8e66f33a2802462758e','gui-lay-get':'5b5820a0e32658877812058b70c42e31d4715cf99abf0899d5774c0c1ddb7250','gui-lay-put':'8c97da051163d327f2340469a01fc8bca783de386dc5678f42f772af64a3a6c7','gui-stat':'47193d8376bc29c91f873c2e5979bef614babfb229e81f81c89fd92b82e3d254','gui-stat-demo':'4554f9599d95cc44d55ada546f59abd662717d2ac11c8bd2430de5533dc3a2bc','gui-src':'43b0899ea566797e64e636f82f44bdc43d640c15ad150e136eedb61f18c168ad','gui-picked':'e913ae199115f201614442b9f6f738a8db3198c692c863469eeb56044ffe07fc','gui-mid':'c74c414d4eca491e46bb8f9668fedd3c58ddb35a53e10b77ad605886bf6be8c4','gui-hatches':'1cde5141da79cad36a6dfdad548c7d0998289274db39aa556c43be6159fa3b31','gui-on':'755e9b145c69158a47ec9be1a6c3b7e4253e26c9ad006edae6c35de501b9c3a3','gui-fire':'d23b03ce73771c09b643354863bd62c0c3d83a362320003627634f56f0bce74a','gui-add':'64bdeba6bea8311dc882c99bcd544968d5d3610daff3b1e2da7a3add855fbac5'}; assert all(hashlib.sha256(fn(text,n).encode('utf-8')).hexdigest()==dig and fn(text,n).startswith('(defun '+n) for n,dig in lock.items()); dui=db.decode('utf-8-sig'); assert '(' not in dui and ')' not in dui and dui.lower().count(': dialog')==2; assert 'kcs_gui : dialog' in dui and 'kcs_cpdg : dialog' in dui and dui.find('kcs_cpdg') - dui.find('kcs_gui') > 0; assert 'Nhấp đúp tên để đăng ký' in dui and dui.count('label = \"PLD\"')==2 and dui.count('label = \"CPDG\"')==2 and dui.count('label = \"Chạy\"')==1 and dui.count('Thêm quét')==1; assert dui.find('kcs_cpdg') - dui.find('key = \"scan\"') > 0 and dui.find('key = \"run\"') - dui.find('kcs_cpdg') > 0; tail=dui[dui.find('kcs_cpdg'):]; assert all(k not in tail for k in ('giuak98','bienk98','duongcu','danhcap','scan')); news=('gui-csv','gui-csv-demo','cp-seed','cp-arm','cp-shown','cp-hdl','cp-u-ok','cp-unpick','cp-bind','cp-gui-sel','cp-gui-pts','gui-run'); blob='\n'.join(fn(text,n) for n in news); assert all(fn(text,n).startswith('(defun '+n) for n in news); demo=fn(text,'gui-csv-demo'); assert '(= (gui-csv nil) \"\")' in demo and '(= (gui-csv (list \"A\")) \"A\")' in demo and '(= (gui-csv (list \"A\" \"B\" \"C\")) \"A,B,C\")' in demo and '(= (gui-csv (list \"A\" nil \"B\")) \"A,B\")' in demo; assert text.count(\"(vl-catch-all-apply 'gui-csv-demo nil)\")==1; h=fn(text,'c:H566'); assert '(gui-add)' in h and '(gui-bind)' in h and '(gui-run)' in h and '(setq *GUI-TAB* \"pld\")' in h; cp=fn(text,'c:CPDG'); assert '(if *CP-FROM* (cp-gui-sel \"Tim tuyến\") (tb-pick' in cp and '(if *CP-FROM* (cp-gui-sel \"Đường tự nhiên\") (tb-pick' in cp and '(setq pts (if *CP-FROM* (cp-gui-pts) (cp-ask-pts)))' in cp and cp.count('tb-pick')==2 and cp.count('cp-ask-pts')==1 and cp.count('getpoint')==1 and '*CP-FROM* T' not in cp and '*CP-FROM* nil' in cp; assert 'gui-lay-put' not in blob and '*GUI-ROWS*' not in blob and 'Đã bỏ nét này.' in fn(text,'cp-bind') and 'cp-has-en' in fn(text,'cp-bind') and 'cp-u-ok' in fn(text,'cp-bind') and 'gui-csv' in fn(text,'cp-shown') and '(setq *CP-FROM* T)' in fn(text,'gui-run') and '(setq *CP-FROM* nil)' in fn(text,'gui-run') and '*GUI-FROM*' not in fn(text,'gui-run'); low=blob.lower(); bad=('entdel','entmod','ssget','vla-save','vla-open','_.qsave','_.saveas','_.open','(command'); assert all(x not in low for x in bad); whole=b.decode('utf-8-sig'); assert whole.count('(')==whole.count(')'); q=chr(34); assert all('(' not in s and ')' not in s for s in re.findall(q+r'([^'+q+r']*)'+q, blob)); assert all('(' not in line.split(';;',1)[1] and ')' not in line.split(';;',1)[1] for line in blob.splitlines() if ';;' in line); pats=[]; [pats.extend(m.group(1).replace('/',' ').split()) for m in re.finditer(r'\(defun\s+\S+\s*\(([^)]*)\)', blob)]; assert 't' not in [n.lower() for n in pats]; print('ok')"</automated>
  </verify>
  <done>The python check prints ok. Both autolisp files are modified and uncommitted. No drawing was opened. The summary says uncommitted; awaiting manual user test.</done>
</task>

</tasks>

<assumption_delta_decision>
noun: H566 page
decision: add-alongside
rationale: The user required the existing PLD page and a CPDG page. Promoting CPDG would remove PLD. A later promote is only if PLD is retired.
</assumption_delta_decision>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| dialog action string to the AutoLISP reader | A tab or list callback is evaluated as lisp. An ename or a handle must never be concatenated into that string |
| registered ename to the open drawing | A U row chooses the curves whose box centers enter the existing boundary walk. A bad curve must not be stored, and the stored enames must not be edited |

## STRIDE Threat Register

ASVS L1. Block at high.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-ibd-01 | Tampering | gui-actions callbacks | high | mitigate | Build every new callback with chr 40 and chr 41. The callbacks only call gui-save, cp-arm, set *GUI-TAB*, or done_dialog. Do not put an ename, a handle, or a layer name into an action string |
| T-ibd-02 | Tampering | Nét chữ U row | high | mitigate | cp-u-ok uses the same four refusals as cp-ask-pts before an ename is stored. cp-gui-pts runs cp-u-ok again and drops failures. Points still come only from cp-u-pt. Tim and ground stay one ename each and still pass through the existing c:CPDG type and layer refusals |
| T-ibd-03 | Tampering | undo and save path | high | mitigate | *CP-FROM* only replaces the three pick sources. Do not edit the window prompt, the undo group, or the boundary walk. gui-run and the existing error handler both clear *CP-FROM*. No new save and no new open |
| T-ibd-04 | Information disclosure | status handles | low | accept | Group-5 handles are shown only in the dialog the user opened. They are not written to a file and not passed to a drawing command |
| T-ibd-SC | Tampering | package install | low | accept | No package is installed. AutoLISP and DCL text only |
</threat_model>

<verification>
From the repo root, the task python check prints ok. It locks the lisp prefix and the CPDG calculation span, locks the unchanged GUI helpers, and checks the tab dialogs, the comma demo forms, and the three *CP-FROM* pick branches.

Manual smoke, after the user APPLOADs the lisp in a drawing they opened. This does not gate the python check, and this plan must not run it:
- H566 opens on PLD. The old list, four ticks, Đóng, and Thêm quét still work. Double-click a name, pick one object, and the status shows its layer.
- CPDG shows Tim tuyến, Đường tự nhiên, and Nét chữ U. No ticks.
- Two different open U polylines produce two handles separated by a comma and no spaces. Picking one of them again removes that handle.
- Chạy asks for the window only. It does not ask for the tim, the ground, or a U.
- Typing CPDG with the dialog closed still asks for the tim, then the ground, then the U curves, then the window.
- Do not save the drawing.
</verification>

<success_criteria>
The PLD page still registers one object per row. The CPDG page registers one tim, one ground, and a comma-separated U list, and Chạy feeds those objects to the existing c:CPDG. The prefix and calculation hashes still match. The lisp is uncommitted for a manual user test. No drawing was opened.
</success_criteria>

<output>
Create .planning/quick/261018-ibd-h566-them-tab-pld-va-cpdg-chon-nhieu-duo/261018-ibd-SUMMARY.md when done. Record uncommitted; awaiting manual user test. Do not commit.
</output>
