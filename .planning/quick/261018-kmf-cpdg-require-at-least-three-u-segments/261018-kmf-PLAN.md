---
phase: 261018-kmf
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
autonomous: true
requirements: []
must_haves:
  truths:
    - "An open polyline is a U only with at least four native vertices, which is three segments."
    - "A LINE and an open polyline of one or two segments never enter either role's pool."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "Vertex-count gate inside the shared scan"
      contains: "cp-u-span"
  key_links:
    - from: cp-role-items
      to: tb-lwverts and tb-heavyverts
      via: "cp-u-span before cp-u-pt, for both c:CPDG role calls"
      pattern: "cp-u-span"
---

<objective>
Reject a one-line or two-segment object as a U. The scan currently keeps every open polyline with a nonflat box inside the window.
Output: autolisp/hoang_566.lsp only.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@autolisp/hoang_566.lsp
</context>

<tasks>

<task type="auto">
  <name>Require three U segments at the shared scan</name>
  <files>autolisp/hoang_566.lsp</files>
  <read_first>
    Read cp-role-items, its two c:CPDG calls, tb-lwverts, tb-heavyverts, and cp-gui-demo. Do not open a drawing or APPLOAD.
  </read_first>
  <action>
    Edit only autolisp/hoang_566.lsp. Keep the one UTF-8 BOM and CRLF. Do not edit the DCL, PLD, output layer names, ground trim, boundary, or undo.

    Add cp-u-span before cp-gui-demo AND its immediate load-time invocation, not below that invocation. It is true only when the vertex-record list has at least four records. Four vertices are three segments on an open polyline. Two records are one segment. Three records are two segments. Do not count cp-curve-segs and do not call tb-segs.

    In cp-role-items, after the existing open LWPOLYLINE or POLYLINE test and before cp-u-pt, read tb-lwverts or tb-heavyverts. Keep the entity only when cp-u-span accepts that list. A LINE stays out because the type test does not accept it. Leave the layer, closed, nonflat-box, and in-window tests. Both role calls already share this function.

    Extend cp-gui-demo with four pure calls and no entget. cp-u-span of two records and of three records is nil. cp-u-span of four and of five is true. Use the short placeholder lists in the acceptance probe; the pure helper only counts records, while production passes actual native vertex/bulge records. The failure princ stays cp-gui-demo failed.

    Commit only this lisp file. End the message with the Co-Authored-By trailer for Claude Code, with noreply@anthropic.com in angle brackets. Write the summary as status complete and say host tests are pending. Do not commit STATE, ROADMAP, or this plan.
  </action>
  <verify>
    <automated>PYTHONUTF8=1 uv run python -c "import pathlib; b=pathlib.Path('autolisp/hoang_566.lsp').read_bytes(); assert b.startswith(bytes([239,187,191])) and b.count(bytes([239,187,191]))==1 and b'\n' not in b.replace(b'\r\n', b''); t=b.decode('utf-8-sig'); i=t.find('(defun cp-role-items'); j=t.find('(defun cp-cell-rec'); body=t[i:j]; assert t.count('(')==t.count(')'); assert 'cp-u-span' in body and 'tb-lwverts' in body and 'tb-heavyverts' in body and 'cp-curve-segs' not in body and 'tb-segs' not in body; d=t[t.find('(defun cp-gui-demo'):t.find('(defun cp-gui-demo')+2200]; assert '(null (cp-u-span (list 1 2)))' in d and '(null (cp-u-span (list 1 2 3)))' in d and '(cp-u-span (list 1 2 3 4))' in d and '(cp-u-span (list 1 2 3 4 5))' in d; print('ok')"</automated>
  </verify>
  <done>The python check prints ok. Shorter open polylines cannot pass cp-role-items. The summary says host tests are pending.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| scanned entity to the U pool | A short curve must not become a wall or a seed |

## STRIDE Threat Register

ASVS L1. Block at high.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-kmf-01 | Tampering | cp-role-items | high | mitigate | Accept only an open LWPOLYLINE or POLYLINE with at least four native vertex records. A LINE and a shorter polyline stay out |
| T-kmf-SC | Tampering | package install | low | accept | No package is installed |
</threat_model>

<verification>
The python check prints ok and does not load AutoCAD. The demo runs on the next APPLOAD.
</verification>

<success_criteria>
Both U roles ignore a LINE and an open polyline with fewer than three segments.
</success_criteria>

<output>
Create .planning/quick/261018-kmf-cpdg-require-at-least-three-u-segments/261018-kmf-SUMMARY.md when done. Status complete. Host tests pending. Do not commit the summary.
</output>
