---
phase: 261017-nlx
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
autonomous: true
requirements: []
estimate:
  tokens: 40000
  raw_tokens: 22000
  tasks: 1
  confidence: low
must_haves:
  truths:
    - "One command asks for one natural-ground curve, a TC boundary selection set, an LDXKC boundary selection set, then a window of many cross-sections"
    - "Natural-ground curves are trimmed in place where they lie inside a TC or LDXKC region, and that trim happens before the outline"
    - "Each processed section gets two new outlines on layer 566_CPDG, one from the TC set and one from the LDXKC set"
    - "A section that already has a curve on 566_CPDG is left alone, including the sample already drawn"
    - "The command does not save or open a drawing. One U undoes the trims and the new outlines"
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "c:CPDG appended after the existing commands"
      contains: "c:CPDG"
  key_links:
    - from: c:CPDG
      to: the inside portion of a natural-ground curve
      via: "_.TRIM with that region's boundary curves as cutting edges and a midpoint that cp-inside accepts"
      pattern: "_.TRIM"
    - from: c:CPDG
      to: layer 566_CPDG
      via: "_.-BOUNDARY at one interior seed per set, then retag only the newer entities"
      pattern: "_.-BOUNDARY"
    - from: the section window
      to: one pair of outlines per section
      via: "bc-cells on the TC and LDXKC curves only, not on the natural ground"
      pattern: "bc-cells"
---

<objective>
Append one command, c:CPDG, to autolisp/hoang_566.lsp. It learns the natural-ground layer from one pick, learns the TC layers and the LDXKC layers from two selection sets, windows many cross-sections, trims the natural ground that lies inside each region, then draws two outlines on layer 566_CPDG.

Purpose: Match the outline the user already drew, without a second lisp file and without a CAD session in this plan.
Output: The same lisp, BOM and CRLF kept, existing commands unchanged.

Trim the selected natural-ground curves in place, not a copy, because a copy would leave the original crossing the interior and the boundary command would still see it.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@autolisp/hoang_566.lsp
</context>

<tasks>

<task type="tracer">
  <name>Append c:CPDG</name>
  <files>autolisp/hoang_566.lsp</files>
  <read_first>
    autolisp/hoang_566.lsp is the only source. Read the working tree, not HEAD. Reuse tb-pick, tb-closed-p, kg-segs, bc-gather, bc-cells, bc-union, bc-meet, bc-lay-has, bc-lay-only, and bc-count. Do not redefine any existing defun. Do not edit the dialog file, src, tests, or templates. Do not open a drawing and do not call a CAD host.
  </read_first>
  <action>
    Edit only autolisp/hoang_566.lsp by appending. The file is CRLF and starts with a UTF-8 BOM. The first 119121 bytes stay byte-identical. SHA256 of those bytes is 5c5f50f112f37ff8d68d2a7210c99985ba4bf3ff6e767a644229445480400acd. If the hash does not match, stop and do not write. The file already ends with a newline, so the append starts on a fresh line. New lines use CRLF. Do not convert the existing body, do not add a second BOM, and do not insert a bare LF. Do not edit any other file.

    New file-level names are cp-inside, cp-inside-demo, cp-curve-segs, cp-seed, cp-lay, and c:CPDG. The only inner defun is the error handler. Locals and parameters must not be the one-letter symbol AutoLISP treats as true. Comments and strings contain no parenthesis characters. The automated check rejects a set of tokens in the appended bytes. Do not write any rejected token, including in comments and strings. Do not call the existing helper that already runs a command-line boundary and then retags onto the BO layer. Do not call the mud-overlap cutter. Do not call the line splitter or the polyline splitter. Those rebuild kept pieces onto a prefixed layer, so a trimmed ground line would leave its layer. The new code never deletes an entity itself. Removal is only what the trim command removes. Do not save or open a drawing. Do not change which layer is current. Do not zoom.

    Header comment, parenthesis-free: c:CPDG trims natural ground that lies inside the TC and LDXKC regions, then runs the command-line boundary command once per region. APPLOAD this file in a drawing you opened yourself, then run CPDG. The command never opens a drawing and never writes a drawing to disk. One U reverts the trims and the new outlines. Curves already on layer 566_CPDG stay. Trim the selected natural-ground curves in place, not a copy, because a copy would leave the original crossing the interior and the boundary command would still see it.

    cp-inside takes a point and a list of segments. Each segment is two points. Ignore Z. Return nil when the point is within 1e-6 of any segment. Otherwise return true on an odd count of crossings of a ray that goes to plus X, using the usual half-open Y test so a vertex is not counted twice. A nil segment list returns nil.

    cp-inside-demo builds a unit square from (0,0) to (1,0) to (1,1) to (0,1) and back. The center is inside. A point at (2,2) is outside. The midpoint of the bottom edge is not inside. Return true only when all three answers match. Princ cp-inside-demo failed otherwise. Call it once at load through vl-catch-all-apply, and princ the same failure text when that apply catches an error. The demo must not call command, ssget, or entsel.

    cp-curve-segs returns kg-segs when that returns segments. When kg-segs returns nothing, sample nine points from the start param through the end param and return the eight chords. A curve that cannot be sampled returns nil. Comment above that fallback, parenthesis-free: ponytail: even-odd on the drawn segments. A gap is a miss. Eight chords when the segment helper returns nothing.

    cp-seed takes a segment list. The candidate is the center of the segment bounding box, Z 0. Use it when cp-inside is true. Otherwise walk each segment midpoint and try both perpendicular offsets of the greater of 0.01 and one percent of the box diagonal. Return the first point cp-inside accepts. Return nil when none do. Do not bridge a gap.

    cp-lay creates layer 566_CPDG when tblsearch misses it. Color 7, Continuous, on, thawed, unlocked. When the layer already exists, leave its color and linetype alone. Return the name 566_CPDG. Do not prefix that name. Do not retag any entity that was already on it.

    c:CPDG installs the error handler before any prompt. Save OSMODE, CMDECHO, and TRIMEXTENDMODE when that sysvar returns a number. The handler restores those three, restores the previous error handler, and clears the two GUI dynamic symbols the other handlers clear. If the undo flag is set, and a command is still active, send one nil through command to close it, then _.UNDO _End and one _.U. If the layer-isolate flag is set, run _.LAYERP before the undo end. A cancel or quit prints nothing. Any other error princ starts with CPDG dừng vì lỗi. Every exit ends with princ. The final form restores the previous error handler on the early exits too.

    Prompt order. tb-pick with Chọn đường tự nhiên. Nil stops with Chưa chọn đường tự nhiên. CPDG dừng. An INSERT stops with an alert that the command does not explode blocks. Anything other than LINE, ARC, SPLINE, LWPOLYLINE, or POLYLINE stops with a short alert. Remember that layer. A frozen or locked natural-ground layer stops with a short alert. Then princ Chọn nét bao tuyến chính TC and ssget the same curve filter. Nil stops with Chưa chọn nét bao TC. CPDG dừng. Then princ Chọn nét bao làn dừng LDXKC and ssget the same filter. Nil stops with Chưa chọn nét bao LDXKC. CPDG dừng. Collect the layer names in each set with bc-lay-has. A layer that appears in both sets stops with an alert that TC and LDXKC share a layer. The natural-ground layer in either set stops with an alert that the ground layer matches a boundary layer. Do not hardcode either boundary layer name. The two sets only teach the layer names. Later steps gather every curve on those layers inside the window.

    Then getpoint Góc thứ nhất, hoặc Enter để lấy cả bản vẽ. Nil means the whole drawing, using EXTMIN and EXTMAX sorted into a low corner and a high corner. Otherwise getcorner Góc còn lại. A missing second corner stops with Chưa chọn góc thứ hai. CPDG dừng. Do not open undo yet.

    Call cp-lay. Build one box as a list of the low point then the high point, the shape bc-gather already takes. Gather TC curves with bc-gather on the TC layer list, gather LDXKC curves with bc-gather on the LDXKC layer list, and append the two item lists. Cluster with bc-cells. Do not put natural-ground curves into that cluster, because one long ground line would glue every section into one cell. Comment above the cap, parenthesis-free: ponytail: 0.05 drawing units collapses two hits. Cap 2000 cells. If there are more than 2000 cells, keep the first 2000 and remember the cap.

    Set OSMODE to 0 and CMDECHO to 0. Set TRIMEXTENDMODE to 0 when it was saved. If that sysvar exists and the set fails, princ that trim mode could not be set and stop before any trim, with no undo group. Open one _.UNDO _Begin and set the undo flag only when at least one cell exists.

    For each cell, in order, re-gather. Do not reuse entity names from an earlier cell. The cell box is bc-union. If bc-gather of that box on layer 566_CPDG returns any item, increment the left-alone count and do not trim or outline that cell. Otherwise, for the TC layer list and then the LDXKC layer list: gather that set's edges in the cell. Build a segment list by appending cp-curve-segs of each edge. Gather natural-ground curves in the cell. Skip a ground curve when tb-closed-p is true. For each open ground curve, intersect it with each edge using vla IntersectWith and extend mode 0. Map each hit to a distance along the ground curve. Drop a hit that cannot be mapped. Sort the distances, collapse any two within 0.05, and add the start distance 0 and the curve length. For every consecutive pair longer than 0.05, take the midpoint. When cp-inside accepts that point against this set's segments, keep the point as a trim pick. Run one _.TRIM per pick. Before each pick, gather the natural-ground curves in the cell again and snap the pick to the closest point on one of those open curves. Skip the pick when that closest point is farther than 0.05. Each TRIM passes every edge of this set, an empty string, the snapped point, and an empty string. If CMDACTIVE is still not 0, send one more empty string. If it is still not 0, set the hang flag and stop the walk. Do not send a cancel character. Each TRIM that was sent increments the trim count by one.

    After the trims for that set, ask cp-seed for an interior point. Nil increments the miss count and does not call boundary. Otherwise remember entlast, call bc-lay-only with that set's layers plus the natural-ground layer, and remember whether it returned true. Run the command-line boundary command at the seed as token _.-BOUNDARY followed by an empty string. If CMDACTIVE is still not 0, send one more empty string. If it is still not 0, set the hang flag and stop. Walk only entities newer than the remembered entlast, the same way bc-count walks, and move each one onto 566_CPDG with color 7 by entmod. Drop true-color pairs. Do not delete them. Add bc-count of the remembered entlast to the created count. Zero new entities increments the miss count. When isolate returned true, run _.LAYERP and clear the isolate flag before the next set. A hang stops both the remaining set and the remaining cells.

    Then _.UNDO _End when the undo flag is set, clear it, restore OSMODE, CMDECHO, and TRIMEXTENDMODE, and restore the previous error handler. Princ one line: CPDG đã trim, then the trim count, then bo, then the created count, then đường trên layer 566_CPDG, then bỏ qua, then the miss count, then để nguyên, then the left-alone count. Then princ Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa. If the cap was hit, also princ Đã dừng ở 2000 mặt cắt. If the command stayed open, also princ Lệnh bo còn treo. CPDG dừng phần còn lại.

    After the python check prints ok, commit only autolisp/hoang_566.lsp. Message: feat(261017-nlx): outline CPDG after trimming natural ground. End with the Co-Authored-By trailer for Claude Code. Do not stage the dispatch sentinel, this plan, src, tests, templates, or any drawing. Do not push. Do not APPLOAD the lisp and do not open a drawing.
  </action>
  <verify>
    <automated>uv run python -c "import hashlib, pathlib, re; p=pathlib.Path('autolisp/hoang_566.lsp'); b=p.read_bytes(); assert b.startswith(b'\xef\xbb\xbf'); assert len(b)>119121; assert hashlib.sha256(b[:119121]).hexdigest()=='5c5f50f112f37ff8d68d2a7210c99985ba4bf3ff6e767a644229445480400acd'; assert b'\n' not in b.replace(b'\r\n', b''); rest=b[119121:].decode('utf-8'); text=b.decode('utf-8-sig'); assert text.count('(')==text.count(')'); low=rest.lower(); assert 'defun c:cpdg' in low and 'defun cp-inside' in low and 'cp-inside-demo' in low; assert '566_cpdg' in low and '_.-boundary' in low and '_.trim' in low and low.find('_.-boundary') > low.find('_.trim'); assert '_begin' in low and '_end' in low and '_.u' in low and '_.layerp' in low; assert 'trimextendmode' in low and 'bc-cells' in low and 'bc-lay-only' in low and 'bc-gather' in low and 'kg-segs' in low and 'tb-pick' in low and 'tb-closed-p' in low; need=('Chọn đường tự nhiên','Chọn nét bao tuyến chính TC','Chọn nét bao làn dừng LDXKC','Góc thứ nhất, hoặc Enter để lấy cả bản vẽ','Góc còn lại','CPDG đã trim','đường trên layer 566_CPDG','Một lệnh U hoàn tác cả nhóm','Không ghi bản vẽ ra đĩa','Đã dừng ở 2000 mặt cắt','Lệnh bo còn treo','ponytail: even-odd','ponytail: 0.05'); assert all(s in rest for s in need); bad=('entdel','tb-trim-one','tb-line-split','tb-poly-split','tb-poly-data','tb-h566-lay','bc-bo','h566_','vla-save','vla-open','_.qsave','_.saveas','_.save','_.open','dwgname','defun tb-','defun bc-','defun kb-','defun hc-','defun kg-','defun gui-','defun c:danhcap','defun c:bocat','defun c:h566'); assert all(x not in low for x in bad); q=chr(34); assert all('(' not in line.split(';;',1)[1] and ')' not in line.split(';;',1)[1] for line in rest.splitlines() if ';;' in line); assert all('(' not in s and ')' not in s for s in re.findall(q+r'([^'+q+r']*)'+q, rest)); pats=[]; [pats.extend(m.group(1).replace('/',' ').split()) for m in re.finditer(r'\(defun\s+\S+\s*\(([^)]*)\)', rest)]; assert 't' not in [n.lower() for n in pats]; print('ok')"</automated>
  </verify>
  <done>The python check prints ok. The only commit is autolisp/hoang_566.lsp. The lisp was not loaded and no drawing was opened.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| user picks to the open drawing | The ground pick, two boundary sets, and the window choose which curves may be trimmed and where outlines are added |
| open drawing to disk | The command may trim and add entities in memory and must not write the drawing |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-nlx-01 | Tampering | c:CPDG trim of natural ground | high | mitigate | Trim only curves on the picked natural-ground layer, only spans whose midpoint is inside the current set. One UNDO Begin/End. Never save or open. Never entity-delete. Skip any cell that already contains layer 566_CPDG so the existing sample stays |
| T-nlx-02 | Tampering | layer isolate and sysvars | medium | mitigate | bc-lay-only is paired with LAYERP. OSMODE, CMDECHO, and TRIMEXTENDMODE are restored. The current layer is not assigned. New outlines are entmodded onto 566_CPDG only |
| T-nlx-03 | Denial of Service | section walk | medium | mitigate | Stop at 2000 cells. Stop the walk when TRIM or BOUNDARY leaves CMDACTIVE set. Do not send a cancel character |
| T-nlx-SC | Tampering | package install | low | accept | No package is installed. AutoLISP only |
</threat_model>

<verification>
From the repo root, the task's python check prints ok. It locks the existing bytes, checks the new command and layer name, and rejects a save, an entity delete, and a retag onto a prefixed layer.
</verification>

<success_criteria>
c:CPDG is appended, the prefix hash is unchanged, and the static check prints ok. No drawing was opened.
</success_criteria>

<output>
Create .planning/quick/261017-nlx-autolisp-select-natural-ground-select-cp/261017-nlx-SUMMARY.md when done
</output>
