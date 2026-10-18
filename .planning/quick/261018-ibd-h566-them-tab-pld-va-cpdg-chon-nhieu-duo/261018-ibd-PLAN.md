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
---

<objective>
Add tab-like navigation to H566: PLD first with the existing controls and behavior, CPDG second with registration of the three inputs CPDG already requests. Multiple U polylines must appear comma-separated. Reuse CPDG's existing geometry, window selection, validation and undo behavior; preserve the standalone CPDG command.

DCL has no native tab control: two labeled PLD / CPDG buttons switch between two dialog definitions in the existing H566 loop. No new UI library.
</objective>

<context>
@.planning/STATE.md
@.claude/CLAUDE.md
@autolisp/hoang_566.dcl
@autolisp/hoang_566.lsp
</context>

<tasks>
<task type="auto">
  <name>Add PLD/CPDG navigation and registered CPDG input</name>
  <files>autolisp/hoang_566.dcl, autolisp/hoang_566.lsp</files>
  <action>
Read the GUI section and CPDG entrypoint, cp-ask-pts, cp-u-pt, cp-has-en and callers before editing. Current live scope is these two files; the tree was clean on branch v1.4 before the planning commit. Work sequentially in this checkout; origin/HEAD is unresolved, so worktree.base-check requires ISOLATION=none. Do not stage the generated .gsd sentinel.

- Add PLD / CPDG navigation above the original kcs_gui controls. Preserve the PLD list, toggles, layer-memory behavior, close and scan actions. Opening H566 initially selects PLD; switching away and back keeps existing registrations and toggles.
- Add a CPDG dialog in the same DCL file, with matching navigation and Line / Status registration lists, plus Close and Run. Disable the current tab button to make the active page apparent. Match the existing Vietnamese UI and double-click registration interaction.
- Keep separate CPDG registration state so its ground selection cannot overwrite the PLD ground/layer mapping. Rows: Tim tuyến, Đường tự nhiên, Nét chữ U. Tim and ground are representative objects whose layers feed existing CPDG, unchanged from standalone behavior. U supports multiple distinct open polylines; append selected objects and show their identifiers separated by a comma. Re-selecting an existing U removes it, preserving the others. Avoid duplicate registrations and handle deleted/missing entities safely. No need for typed CSV editing or a new parser.
- Reuse the existing U validation rather than copying it: extract its type/open-polyline/bounding-box-center checks from cp-ask-pts into one shared helper used by both standalone and GUI input, keeping the existing refusal messages and point calculation. This is input plumbing, not a new geometry algorithm.
- Run on CPDG feeds registered tim, ground and U centers to the existing c:CPDG and then prompts for the existing scan window. It must not repeat the three registration prompts or fall back to interactive picks when a required registration is absent. Preserve c:CPDG validation for tim/ground type, locked/frozen and conflicting layers. Missing inputs stop before drawing changes. Clear GUI execution flags both on completion and in the existing error/cancel cleanup. Standalone CPDG still uses the original interactive pick sequence.
- Reuse helpers and existing GUI callback construction; add only the functions needed for the above. Keep the geometry engine, trim/boundary code and PLD commands unchanged. Preserve UTF-8 BOM and CRLF. Use no reserved T locals.
- Leave ONE small runnable AutoLISP self-check, following gui-stat-demo's existing style, for comma formatting including empty, single and multiple inputs. Do not add a test framework, new dependency or large hash/string-contract suite.

No drawing access, APPLOAD, host GUI automation, deployment/copy to C:/h566, or source DWG changes. Host smoke testing is manual and unperformed. The /gsd-quick workflow authorizes an atomic source commit after successful offline checks; manual AutoCAD testing does not authorize running a host and is not a prerequisite for committing source. Do not push. End every commit message with Co-Authored-By: Claude Code <noreply@anthropic.com>.
  </action>
  <verify>
    <automated>Run a small Python standard-library tokenizer from the repository root using PYTHONUTF8=1 uv run python. Check balanced Lisp parentheses outside comments/string literals, balanced DCL braces outside strings, one UTF-8 BOM and CRLF in each source, and that both dialog definitions, navigation keys and Run-to-CPDG routing exist. Run git diff --check. Inspect the focused diff to ensure only GUI/input plumbing changed. The AutoLISP self-check is runnable when manually loaded in AutoCAD; do not claim to have run it here.</automated>
    <manual>Not run by this workflow: APPLOAD matching LSP and DCL on a work-copy drawing; verify default PLD and toggle persistence, CPDG registration, comma-separated U objects and removal, missing/invalid input refusal, Run asks only for the window, standalone CPDG prompts normally, and U undoes the resulting operation. Do not save the source drawing.</manual>
  </verify>
  <done>Both tabs and CPDG registration are connected to the existing command; focused offline syntax/encoding checks pass; source changes committed atomically; manual host test explicitly remains pending.</done>
</task>
</tasks>

<assumption_delta_decision>
noun: H566 page
decision: add-alongside
rationale: PLD remains the first page and CPDG uses the existing three-input contract on a separate page. Multiple U objects are stored as a list; a comma-separated status is display only, not executable input.
</assumption_delta_decision>

<threat_model>
ASVS level 1; block at high. Dialog callbacks contain only fixed program actions, never interpolated entity/layer input. Invalid or stale entities must fail validation before drawing changes. Existing undo and error restoration must remain intact. No drawing open/save, external service, package installation or permission change is in scope. No external API integration or database schema change.
</threat_model>

<output>
Create .planning/quick/261018-ibd-h566-them-tab-pld-va-cpdg-chon-nhieu-duo/261018-ibd-SUMMARY.md with status: complete after source implementation and offline verification. Record the source commit, exact checks and the unperformed manual AutoCAD smoke test. Do not commit PLAN, SUMMARY or STATE; the orchestrator handles the documentation commit. Do not update ROADMAP or STATE.
</output>
