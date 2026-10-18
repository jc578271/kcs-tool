---
phase: 261018-qdp
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_cpdg_boundary.py
autonomous: true
requirements: []
estimate:
  tokens: 28000
  raw_tokens: 28000
  tasks: 1
  confidence: low
must_haves:
  truths:
    - "After the two window corners, CPDG gets past the UNDO settings banner to the first zone line or to a stop sentence. It does not sit there spinning."
    - "UNDO Begin, UNDO End, and the single-letter undo still go through cp-cmd, and that helper uses command for those three verbs even when command-s exists."
    - "Zoom previous still uses command-s. The undo-group guards, role scan, wall filter, and zoom coordinate conversion stay as they are."
    - "The offline checker fails on the old undo dispatch and passes after the helper change. AutoCAD acceptance stays pending."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "cp-cmd sends undo verbs through command"
      contains: "cp-cmd"
    - path: scripts/check_cpdg_boundary.py
      provides: "Evaluation of the real cp-cmd form against command and command-s stubs"
      contains: "cp-cmd"
  key_links:
    - from: c:CPDG
      to: cp-cmd
      via: "the undo-begin call after the zone-split stage and before the first zone stage"
      pattern: "cp-cmd"
    - from: cp-undo-close
      to: cp-cmd
      via: "end and single-letter undo on the same helper"
      pattern: "cp-cmd"
    - from: cp-zoom-back
      to: command-s
      via: "cp-cmd keeps command-s for zoom previous"
      pattern: "command-s"
---

<objective>
Stop c:CPDG spinning on the UNDO settings banner after the zone window.

Purpose: The supplied transcript already names the stalled call. Route undo verbs through the command processor this file already uses for them. Do not open AutoCAD and do not treat the offline check as host acceptance.
Output: autolisp/hoang_566.lsp and scripts/check_cpdg_boundary.py.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@autolisp/hoang_566.lsp
@scripts/check_cpdg_boundary.py
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Send CPDG undo verbs through command</name>
  <files>autolisp/hoang_566.lsp, scripts/check_cpdg_boundary.py</files>
  <behavior>
    - With COMMAND-S present, the real cp-cmd form opens the undo group bit on Begin, clears it on End, and records the single-letter undo, all on the command stub. The command-s stub records none of those three.
    - The same form still sends zoom previous only to the command-s stub.
    - With COMMAND-S absent, Begin still completes on the command stub and sets the group bit.
    - Before the lisp edit, the COMMAND-S-present undo check fails. After the edit, the whole checker passes.
  </behavior>
  <read_first>
    Read cp-cmd (autolisp/hoang_566.lsp around 4331), its four callers (cp-zoom-back around 4444, cp-undo-close around 4865, c:CPDG around 5024), and the stage lines around 4984 and 5054. Read the non-CPDG undo begins that call command directly (around 987, 1371, 1852, 2402, 3063) and the error handlers that apply command to undo end and the single-letter undo (around 884, 1223, 1802, 2959). Read scripts/check_cpdg_boundary.py from the evaluator through main, including the host stub that already stands in for cp-cmd. Do not read or edit the invalid-point debug note, the isolation sentinel, or the untracked hws quick directory. Do not APPLOAD or open a drawing.
  </read_first>
  <action>
    Edit only autolisp/hoang_566.lsp and scripts/check_cpdg_boundary.py. Keep the lisp file's one UTF-8 BOM and CRLF. Do not edit the DCL, PLD, c:H566, the undo-ready predicate, the undo-closer conditions, the stage markers, the role or wall helpers, or the zoom-box coordinate conversion. Do not add a package, a dialog, or an ActiveX undo mark. Do not move the CMDECHO assignment to before the begin call: the settings banner is UNDO's own preamble, and hiding it would mask the next stall.

    Evidence to preserve, not re-investigate: the transcript prints the source-read stage, then the zone-split stage, then the undo command name and the settings banner, and then nothing. In c:CPDG the zone-split stage is immediately followed by bc-cells and then one cp-cmd begin. The first per-zone stage is after that begin returns. bc-cells is a finite band split and had already returned, because the undo preamble had printed. The source-read stage had also returned, so the drawing-wide record pass is not this stall. Zoom and boundary run only after the per-zone stage, which was not printed. cp-cmd prefers command-s whenever that symbol exists. The other undo begins in this file call command directly and are not this path. command-s is the processor that did not return.

    Checker first. Extend the existing bounded evaluator; do not add a second interpreter. Parse the real cp-cmd definition. Stub setvar as a no-op, strcase as uppercase, type so a string's symbol matches the lowercased symbol the reader stores for the string type, and member as the Lisp tail (truthy only when the item is present). Stub atoms-family so one mode returns a list containing COMMAND-S and another returns an empty list. Stub vl-catch-all-apply to unpack the argument list into the command or command-s stub named by the quoted symbol. The command stub records the tokens, sets undo-control bit 8 on Begin, clears that bit on End, accepts the single-letter undo, and returns true. The command-s stub records zoom previous and returns true, but an undo verb only sets a flag and does not change the group bit. vl-catch-all-error-p is false for those true returns. Invoke the real form, not the startup host stub: Begin, End, and the single-letter undo with COMMAND-S present; zoom previous with COMMAND-S present; Begin with COMMAND-S absent. Assert the three undo results are true, the group bit tracks Begin and End, the command log holds the undo tokens, and the command-s log holds none of them. Assert zoom previous is only on the command-s log. Leave the existing startup walker on its cp-cmd stub so the six creation cases still test the guards rather than the processor. Leave the existing absence check that forbids a raw undo form inside c:CPDG. Add the processor result to the offline pass line, and keep the line that says AutoCAD was not run.

    Run that checker before editing the lisp. It must fail on this new undo-processor assertion and on no earlier assertion. If it fails earlier, the new test is wrong; fix the test. If it already passes, stop and report that; do not edit the lisp.

    Then change only the branch inside cp-cmd. When the first argument is a string and, case-insensitively, is the undo command or the single-letter undo already used by the three existing call sites, apply command to that same argument list. Otherwise keep the current command-s preference, including zoom previous. If COMMAND-S is absent, keep applying command for every call. Keep the catch-all and the boolean return. Add any new local to the definition's local list. One short comment may say why undo skips command-s. Do not rewrite the four call sites, and do not put a raw command undo form or the single-letter undo literal into c:CPDG, including comments. cp-zoom-back, cp-undo-close, and the begin call in c:CPDG stay callers of cp-cmd.

    Run the same checker after the edit; it must pass. Then run Ruff check on the checker and a scoped diff check of the two files. Commit only those two files. End the message with the Co-Authored-By trailer for Claude Code, with noreply@anthropic.com in angle brackets. Do not commit the summary, this plan, STATE, ROADMAP, the sentinel, the invalid-point note, or the hws directory. Do not push.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py &amp;&amp; uv run --no-sync ruff check scripts/check_cpdg_boundary.py &amp;&amp; git diff --check -- autolisp/hoang_566.lsp scripts/check_cpdg_boundary.py</automated>
  </verify>
  <done>The checker failed on the undo-processor assertion before the lisp edit and passes after it. Ruff check and the scoped diff check are clean. Begin, End, and the single-letter undo use command; zoom previous still uses command-s. The summary says the host run is unperformed.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| c:CPDG to the undo processor | A begin that does not return leaves the session busy and can leave a group open. |
| cp-cmd to later user undo | U from a later command must not be aimed at work from before this run. |

## STRIDE Threat Register

ASVS L1. Block at high.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-qdp-01 | Denial of service | cp-cmd | high | mitigate | Undo verbs call command, which returns. command-s stays only for non-undo calls such as zoom previous. The existing per-zone stage still prints once begin returns. |
| T-qdp-02 | Tampering | cp-undo-close | high | mitigate | Begin, End, and the single-letter undo share the corrected helper, so the error exit is not wedged in command-s. The ready and close conditions stay: no U unless this run owns a closed, changed group. |
| T-qdp-SC | Tampering | package installs | high | accept | This plan installs nothing. |
</threat_model>

<verification>
Offline: the checker command in the task, then Ruff check, then the scoped diff check. The checker must be seen failing the new undo assertion before the lisp edit.

Host confirmation is not part of the automated check and stays pending. On a new copy of the drawing, never the source: APPLOAD D:\cty566\kcs-tool\autolisp\hoang_566.lsp, run CPDG, pick the same U LDXKC and U TC samples and the same two corners. The settings banner may still appear. The next line must be the first zone stage or a stop sentence, and the pointer must not keep spinning. If the banner is still the last line, press Esc once, do not start U, and report that line. A hand-typed UNDO Begin on the same copy, plus UNDOCTL from before CPDG, separates a native undo wedge from this dispatch. Do not mark that run passed from this session.
</verification>

<success_criteria>
The real cp-cmd form, evaluated with stubs, refuses command-s for all three undo verbs and still uses it for zoom previous. The existing guard, wall, role, and zoom-corner checks still pass. No host acceptance is claimed.
</success_criteria>

<output>
Create .planning/quick/261018-qdp-c-cpdg-ang-b-quay-m-i-m-d-ng-command-cpd/261018-qdp-SUMMARY.md when done. Status complete for the offline edit only. Say AutoCAD was not run and the manual copy above is unanswered.
</output>
