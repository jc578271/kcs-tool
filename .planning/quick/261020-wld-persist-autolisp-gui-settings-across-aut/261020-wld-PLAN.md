---
phase: 261020-wld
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
    - "A fresh session loads the last accepted PLD layer lists, four toggles, both radii, LT layer lists, and the last page from one native env var."
    - "Closing the dialog, switching pages, accepting a registration, and an accepted DANHCAP layer list each write that snapshot before any later action can fail."
    - "A missing, corrupt, or rejected snapshot leaves the built-in defaults and does not stop APPLOAD or a command."
    - "APPLOAD and the layer-status demo never write the snapshot, and a second APPLOAD in the same session does not replace values the user already changed."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "One versioned getenv/setenv snapshot, loaded once and written only after accepted dialog and DANHCAP changes"
      contains: "H566_GUI_SETTINGS_V1"
    - path: scripts/check_kl_export.py
      provides: "Restart suite on the existing bounded evaluator with a mocked native store"
      contains: "H566_GUI_SETTINGS_V1"
  key_links:
    - from: c:H566
      to: setenv
      via: "gui-snap-save after start_dialog returns and after an accepted gui-bind or lt-gui-bind"
      pattern: "gui-snap-save"
    - from: gui-snap-load
      to: "*GUI-LAY* *GUI-TICK* *CPDG-RAD* *LT-RAD* *LT-TEXT* *LT-DONG* *LT-KL* *GUI-PAGE*"
      via: "read of the saved string, whitelist checks, then setq of the safe globals only"
      pattern: "read"
---

<objective>
Keep the existing H566 dialog settings across an AutoCAD restart. One namespaced versioned env-var string is the only store. The load happens once, after the existing definitions and the layer-status demo. A save happens only after a dialog returns or after an accepted registration, including standalone DANHCAP.

Purpose: The settings already live in globals, but those globals die with the session. Native getenv/setenv is the persistence already on the host, so no file, framework, or DCL change is needed.
Output: autolisp/hoang_566.lsp and scripts/check_kl_export.py only.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@autolisp/hoang_566.lsp
@scripts/check_kl_export.py
</context>

<tasks>

<task type="auto">
  <name>Round-trip the safe GUI globals through one native env var</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <read_first>
    Read gui-seed, gui-save, gui-lay-put, gui-lay-add, gui-stat, gui-stat-demo, gui-actions, gui-bind, lt-gui-actions, lt-gui-bind, c:H566, and the accepted gui-lay-put in c:DANHCAP in autolisp/hoang_566.lsp. Read HELPERS, drawing_host, the in-place mutation wrappers, run_body, and the PLD asserts in scripts/check_kl_export.py. Do not open AutoCAD, drive a dialog, or read a DWG.
  </read_first>
  <action>
    Edit the working tree in place. Do not revert unrelated hunks. Do not touch .gsd/dispatch-isolation-sentinel.json, ROADMAP, STATE, autolisp/hoang_566.dcl, scripts/check_cpdg_boundary.py, or any Python module besides scripts/check_kl_export.py. Do not stage, commit, push, branch, or install. Keep the single UTF-8 BOM and CRLF already on the lsp. Do not rewrite the file.

    Add minimal shared snapshot helpers next to the GUI helpers: gui-snap-save, gui-snap-load, and gui-snap-once. A small shared validator is allowed if needed to avoid divergent save/load rules. Use the literal env name H566_GUI_SETTINGS_V1. Do not add a config file, a second storage variable, or a prefs framework.

    gui-snap-save builds one data-only list and prints it with vl-prin1-to-string. The list holds exactly these fields, omitting a field whose value is not safe: the seven *GUI-LAY* keys "Đường tự nhiên", the result of tb-noi-lab, "K98", "Lề GC", "Mặt đường", "Dóng TK", and "Lý trình", each a non-empty string that cp-gui-names accepts after splitting on commas with the existing layer-list helper, then joined again with cp-gui-join; the four *GUI-TICK* keys giuak98, bienk98, danhcap, and cpdg, each the string "0" or "1"; *CPDG-RAD* and *LT-RAD* only when each is a number greater than zero; *LT-TEXT*, *LT-DONG*, and *LT-KL* only when each is nil or a list that cp-gui-names accepts, with *LT-TEXT* and *LT-DONG* also limited to one element; *GUI-PAGE* only when it is "pld" or "lt". Never read or print *GUI-ROWS*, *GUI-PICK*, *GUI-WIN*, *GUI-FROM*, *LT-PICK*, *LT-TEXT-SAMPLE*, *LT-DONG-SAMPLE*, or any ENAME. Call setenv inside vl-catch-all-apply. A catch-all error or nil result gets one non-fatal princ warning that names the env var; a successful stored string stays silent. Do not call gui-snap-save from gui-lay-put, gui-lay-add, gui-stat, gui-seed, gui-save, gui-stat-demo, or any status or getter path.

    gui-snap-load calls getenv inside vl-catch-all-apply. nil, an error, an empty string, and a read error all return without setq and without princ. Read the string with read, never eval. Reject a result that is not a list, then accept only the fields and shapes named above. An unknown key, a bad type, an empty or non-string layer name, a tick other than "0" or "1", a radius that is not a positive number, a sample list longer than one string, a nil list that is not nil, or a page other than "pld" or "lt" rejects the whole snapshot. On acceptance, replace only the safe globals: rebuild *GUI-LAY* and *GUI-TICK* from the accepted pairs, set the radii and the three LT lists, and set *GUI-PAGE*. Do not create entities and do not write *GUI-ROWS*. A restored layer name is a remembered string, not approval of geometry. Existing sample-offset and layer guards stay as they are.

    gui-snap-once runs gui-snap-load only when *H566-GUI-LOADED* is nil, then sets that marker to T. Place one call to gui-snap-once at the end of the file, after every defun and after the existing gui-stat-demo call. Do not reset the marker and do not save during that load. A later APPLOAD in the same session therefore sees the marker and leaves the current globals alone.

    In c:H566, keep the existing seed, page default, loop, and dispatch. Save immediately after each gui-show returns, before the cond that runs Scan or Tính, registration, or a page switch. Also save after gui-bind and lt-gui-bind return from an accepted change. Enter, cancel, and a refused pick keep the old values, so those returns must not save. Close already returns 0 with no rollback, and page switches already change *GUI-PAGE* before the dialog returns, so save those returns too. Do not add an OK-only commit.

    In c:DANHCAP, the existing gui-lay-put of the accepted layer list at the successful end must be followed by gui-snap-save. Do not save on the early stop branches.

    In scripts/check_kl_export.py, add the three new defuns to HELPERS. Stub getenv and setenv on the drawing_host namespace with a dict that starts empty. getenv returns the stored string or None. setenv stores a string and returns it. A queued storage exception is raised by the stub so the Lisp catch-all path can be exercised. Mock only the native storage calls; do not invent an undocumented host string-size limit. Stub read and vl-prin1-to-string for the real data shapes using the existing evaluator's parser where possible, including lists, dotted pairs, strings, numbers, and nil. Parsing alone must never execute a form: production whitelist validation rejects executable-looking or otherwise invalid snapshots. Round-trip the actual serialized string through read, rather than bypassing it with a Python object or a parser-only source assertion. Do not add eval. Keep the existing in-place wrappers for gui-lay-put and gui-lay-add.

    Add one restart suite at the end of the existing GUI checks. Seed a host, set all seven layer strings, all four ticks, both positive radii, one-element *LT-TEXT* and *LT-DONG*, a multi-element *LT-KL*, and *GUI-PAGE* "lt". Save, clear those globals, and load into a second environment that shares the mocked store. Every safe field must match. Then replace the store with None, with an empty string, with text that is not a data list, with a list containing an unknown key, with an ENAME-shaped payload, with a non-positive radius, with an over-long sample list, and with a bad tick. Each load leaves the defaults and raises nothing. Queue one storage exception on save and expect the warning plus unchanged globals. Run the demo path and assert the store is still empty. Set the loaded marker, change one global, run the once-loader again, and assert that change survives. Drive the dialog-return path with rc 0 and rc 4 and expect a save before any scan. Queue a scan error after the return and expect the snapshot to exist already. Cancel a registration and expect no new write. Accept one registration and expect a write. Accept the DANHCAP layer write and expect a write. Extend the PASS line with one clause that the safe GUI settings survive a mocked restart. Do not add a permanent git comparison and do not run scripts/check_cpdg_boundary.py.
  </action>
  <verify>
    <automated>.venv/Scripts/python.exe -B -X utf8 scripts/check_kl_export.py ; git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py</automated>
  </verify>
  <done>The checker exits 0. A second mocked session restores both tabs and every safe field. Missing, corrupt, and rejected snapshots do not change defaults or raise. APPLOAD and the demo do not write, and a warm reload keeps the in-session edit. Close, page switch, accepted registration, and accepted DANHCAP save before a later scan error. Cancelled registration does not save. git diff --check is clean on the two files. The lsp still has one BOM and CRLF. No DCL, package, config file, or host run was added.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| env var to GUI globals | The stored string is untrusted text read back into the session |
| remembered layer names to later commands | A restored string must not become an entity or an approval of geometry |

## STRIDE Threat Register

ASVS L1. Block at high. No package is installed. The offline checker is the control. AutoCAD is not run.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-wld-01 | Tampering | gui-snap-load | high | mitigate | Read the string as data and reject the whole snapshot unless every field is one of the named keys with its allowed type and value. The checker feeds an ENAME-shaped payload, an unknown key, a bad tick, a bad radius, and an over-long list |
| T-wld-02 | Denial of service | getenv and setenv | medium | mitigate | Wrap both calls in vl-catch-all-apply. nil, empty, unreadable, and a raised storage error skip the update. The checker queues the storage failure and expects one warning |
| T-wld-03 | Spoofing | restored layer strings | medium | accept | A restored name is only a remembered string. Existing command guards still decide whether a layer can be used. No entity is recreated |
| T-wld-SC | Tampering | package install | high | mitigate | This plan installs nothing and adds no package-manager command |
</threat_model>

<verification>
From the repo root, the automated command above is the proof. Do not treat a run of scripts/check_cpdg_boundary.py as a pass. AutoCAD is not driven and no DWG is read.
</verification>

<success_criteria>
Restarting restores the seven layer lists, four toggles, both positive radii, the LT layer lists, and the last page. A bad snapshot changes nothing. APPLOAD does not save, and a second load in the same session does not clobber current settings. Dialog returns and accepted registrations save before later work can fail. The offline checker passes without a DCL edit and without a host run.
</success_criteria>

<output>
Do not commit, stage, or push. Leave the implementation and any GSD docs uncommitted. The orchestrator handles STATE. Do not change ROADMAP.
</output>
