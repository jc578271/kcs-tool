---
phase: 261020-krl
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
    - "The PLD list has one K98 row. A double-click accepts many layers and the lines index, stat index, and *GUI-ROWS* nth stay the same row."
    - "CPDG no longer has a both-inputs branch. Every U on that one layer list is classed by cp-k98-class."
    - "mở rộng đáy k98 reads that same one list and EXTENDs only an outer end of a classed LDXKC bottom: left toward smaller X, right toward larger X."
    - "An inner TC bottom, a reversed vertex order, and a no-eligible-extension case do not move an inward end."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "One K98 layer list, always-on cp-k98-class, outward LDXKC ends only"
      contains: "kb-out-sides"
    - path: scripts/check_kl_export.py
      provides: "Binding plus outward-end regression on the existing evaluator"
      contains: "kb-out-sides"
  key_links:
    - from: c:CPDG
      to: cp-k98-jobs
      via: "kb-k98-lays then cp-k98-class, both-role branch deleted"
      pattern: "cp-k98-jobs"
    - from: c:BIENK98
      to: kb-bottom
      via: "kb-out-sides returns only side -1.0 or +1.0"
      pattern: "kb-out-sides"
---

<objective>
One K98 layer list, many layers, for CPDG and for mở rộng đáy k98. CPDG always classifies with the existing cp-k98-class predicates. Base extension uses that class and the existing kb-bottom side argument, outward only.

Purpose: The two role rows and the both-selected shortcut are the behavior to remove. Do not add a classifier.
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
  <name>One multi-layer K98 row, CPDG always classifies</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <read_first>
    Read gui-seed, gui-bind, gui-lay-add, tb-pick-lays, kb-k98-lays, kb-k98-lays-demo, and c:CPDG in autolisp/hoang_566.lsp. Read HELPERS, drawing_host, and the gui-seed / gui-bind asserts in scripts/check_kl_export.py. Do not open a drawing and do not APPLOAD.
  </read_first>
  <action>
    Edit the working tree in place. Do not revert unrelated hunks. Leave lt-gui-bind's getreal radius path untouched. Do not edit autolisp/hoang_566.dcl, scripts/check_cpdg_boundary.py, .planning/STATE.md, or .gsd/dispatch-isolation-sentinel.json. Do not stage, commit, push, or branch. Keep the single UTF-8 BOM and CRLF on the lsp.

    gui-seed today plants two role rows between the nối row and Dóng TK, and gui-bind stores each as one entsel layer. Replace those two seed labels with one label K98. Keep the existing clause that nulls a row whose label is K98: it drops a stale entity payload, then the seed appends a clean row, and the layer string stays in *GUI-LAY*. Also null the two old role rows in that same keep walk. Fold their *GUI-LAY* strings onto K98 with the existing gui-lay-add, old left-role key first then old center-role key, then vl-remove those two assocs. Do not fold them onto the nối row. Do not entget a stale ename. A fresh nil session therefore lists Đường tự nhiên, Nối nét thấp, K98, Dóng TK, Khoảng cách X, Lý trình. A session that already had the two role rows gets K98 appended by the existing seed append, after Khoảng cách X is rebuilt after Dóng TK. Do not write an inserter.

    gui-bind: the K98 row uses the nối branch, tb-pick-lays until Enter, then gui-lay-put of cp-gui-join. Store nil on the row, not an ename. A repeat layer stays dropped by tb-lay-share. Khoảng cách X stays read-only. Every other row stays one entsel.

    kb-k98-lays reads only gui-lay-get of K98, still splitting on commas and dropping a repeated name. Update kb-k98-lays-demo to that one key. Delete the old two-key demo.

    c:CPDG: when *GUI-FROM*, lays is kb-k98-lays; otherwise one tb-pick-lays prompt, not two cp-ask-lays calls. Leave cp-ask-lays defined. Delete the roles list, the one flag, and the foreach role branch that stamps 566_CPDG_LDXKC or 566_CPDG_TC from which input list was set. Always read Dóng TK. If that layer list is empty, stop with the existing Chưa chọn Dóng TK message before any geometry edit. Otherwise always call cp-k98-jobs on cp-role-items of this one list. Output layer names stay 566_CPDG_LDXKC and 566_CPDG_TC. Do not add a comment that names the removed row labels.

    In drawing_host add vl-remove (drop items equal to the argument) and vl-string-search (nil when absent, else the 0-based index; never -1, because 0 is true in the evaluator). Add the new defuns this task calls to HELPERS: gui-lay-add, tb-lay-list, tb-lay-share, tb-lay-wild, tb-pick-lays, cp-gui-join, kb-k98-lays, cp-k98-class, cp-tim-gap, cp-tim-on. bc-mid is already loaded.

    Update the seven-label asserts to the fresh six-row order above. Point the ordinary entsel bind at Đường tự nhiên, not at a K98 row. Add one stale-session case: the two old rows plus *GUI-LAY* left-role L and center-role T,L become one K98 row, gui-lay-get K98 equals L,T, both old keys are gone, the Dóng TK ename remains, and Khoảng cách X stays immediately after Dóng TK. Add one K98 bind: two tb-pick results then nil, status A,B, a repeated name not appended, and the K98 index in the lines list equals the stat index and pld_index. Invoke kb-k98-lays for A,B and for a missing key. Invoke cp-k98-class on the four boxes already described in cp-k98-demo (L1 L2 R1 R2 at tim 0) and expect role order LDXKC, TC, TC, LDXKC. Assert the active seed list and both commands use only K98. The two old row-label strings are allowed only in gui-seed's live-session migration; do not prohibit the migration strings themselves.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py</automated>
  </verify>
  <done>
    Fresh and stale sessions have one K98 layer list, list indices match, and c:CPDG always reaches cp-k98-jobs. The checker passes. lt-gui-bind still stores a typed radius.
  </done>
</task>

<task type="auto">
  <name>Extend only the two outer LDXKC ends</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <read_first>
    Read kb-bottom, kb-inpt, kb-clusters, c:BIENK98, cp-k98-class, cp-tim-gap, cp-tim-on, and cp-near-tim in autolisp/hoang_566.lsp. Read the evaluator's vl-sort and equal in scripts/check_kl_export.py. Do not open a drawing and do not APPLOAD.
  </read_first>
  <action>
    Reuse the existing classification and section grouping, not a new heuristic. Extract only the bucket-building part of cp-k98-jobs into cp-k98-buckets(items, xs, cells), preserving its current cp-u-cell / cp-cell-tim fallback / key / 1e-4 fuzz exactly. cp-k98-jobs then consumes those buckets as before. This shared helper has two real callers and avoids merging separate vertical sections that share a tim X. Do not send bottom boxes through cp-k98-jobs itself: cp-u-pt drops a flat box. cp-u-cell already has a bc-meet fallback for flat boxes.

    Add kb-out-sides(items, xs, cells), where each item is (cluster minx miny maxx maxy) and cluster is the segment list kb-bottom accepts. Consume cp-k98-buckets, classify each bucket with cp-k98-class, and keep only 566_CPDG_LDXKC pairs. Those pairs are already center-X ordered. Pick the first only for side -1.0 when its center is less than tim minus 1e-4; pick the last only for side +1.0 when its center is greater than tim plus 1e-4. A single offset LDXKC therefore gets its one outward end. If both LDXKC are on the same side of tim, emit ONLY the farthest outward one: never extend the other toward tim. Do NOT change cp-k98-class's role predicates to achieve this; this is an extension-direction guard required by the user. Return (cluster side) pairs. TC never yields an extension. No tim means no pairs.

    c:BIENK98 takes layers from kb-k98-lays when *GUI-FROM*, otherwise one tb-pick-lays prompt. Empty list: stop naming K98 only. Require Dóng TK before edits. Build a WCS window exactly as c:CPDG does (convert picked UCS points; whole drawing uses EXTMIN/EXTMAX). Obtain xs with cp-tim-xs, and use the same bc-gather / cp-wall-drop / bc-cells path as CPDG for per-section cells. Missing tim layer or no actual tim: stop before UNDO/entmake. Build one box per kb-clusters group from all its endpoint extrema, preserving flat boxes. Replace the unconditional two-ended kb-bottom/spec loop with kb-out-sides. For each eligible pair call kb-bottom once with that side, and create one existing-format single-end spec: pline inner to outer; only EXTEND pick is kb-inpt(outer, inner). Count skipped clusters without double-counting. Keep entmake on a NEW pline and EXTEND on entlast, not the source. No new numeric extension input, getreal, getdist, or zero side: 'one input' means the K98 layer list.

    Load the actual added helpers plus their existing pure dependencies in check_kl_export.py's existing evaluator. Assert: four-box L1/L2/R1/R2 yields only L1 -1.0 and R2 +1.0; reversed vertex order still selects smaller-X outer end on left / larger-X on right, with kb-inpt near that outer endpoint; two tim-crossing TC boxes yield none; one tim-centered TC box yields none; xs nil yields none; a single left/right LDXKC yields exactly its outward end; two same-side LDXKC never emit a toward-tim end; separate tims AND vertically separated cells sharing one tim X keep independent outer pairs. Include a flat bottom so it cannot disappear in cp-u-pt. Add the smallest actual command-path contract available to verify BIENK98 uses these pairs and one EXTEND pick per copied pline, and c:CPDG always uses classification. Preserve all existing dirty radius checks. Do not run the stale scripts/check_cpdg_boundary.py main.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py</automated>
  </verify>
  <done>
    Only a classed LDXKC end is extended, left through smaller X and right through larger X. Inner, reversed-inward, and no-eligible-extension cases add no inward pick. The checker passes without AutoCAD.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Session globals to drawing edits | Layer names and the window come from the operator; source geometry is only read |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-krl-01 | Tampering | c:CPDG, c:BIENK98 | medium | mitigate | No QSAVE, SAVE, or OPEN. EXTEND stays on the new entlast pline. Existing UNDO group unchanged. Source DWG not written. |
| T-krl-02 | Information disclosure | *GUI-LAY* | low | accept | Layer names stay in the AutoCAD session. No file export added. |
| T-krl-SC | Tampering | package install | low | accept | This plan installs nothing. |
</threat_model>

<verification>
Run uv run --no-sync python -X utf8 scripts/check_kl_export.py from the repo root. It must pass. Do not APPLOAD, do not open a drawing, and do not run scripts/check_cpdg_boundary.py. Its main still describes a removed cpdg_gui dialog and is not this regression. check_kl_export.py only imports that file as the evaluator.
</verification>

<success_criteria>
One K98 multi-layer row feeds both commands. CPDG always uses cp-k98-class. Base extension moves only the outward end of a classed LDXKC bottom. The offline checker passes. No commit and no host run.
</success_criteria>

<output>
Do not write a summary unless the executor workflow asks for it. Do not edit .planning/STATE.md.
</output>
