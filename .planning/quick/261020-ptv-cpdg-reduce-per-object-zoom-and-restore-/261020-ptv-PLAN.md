---
phase: 261020-ptv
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
    - "Each BOUNDARY still runs in the exact per-U window cp-zoom-pt currently computes. No whole-cell or whole-drawing substitution."
    - "N attempted bo windows use N window zooms and at most one original-view restore, instead of one previous-view zoom after every U."
    - "A failed or perspective snapshot retains the old ordering: zoom, bo, then ZOOM _P. Never return before bo."
    - "The original view is captured in stable WCS coordinates, restored on normal/error exits only while idle, and the existing owned UNDO group is preserved."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "Small original-view snapshot/restore helpers and CPDG loop cleanup"
      contains: "cp-view-put"
    - path: scripts/check_kl_export.py
      provides: "Bounded real-helper regression for original-view restoration and zoom command count"
      contains: "cp-view-get"
  key_links:
    - from: c:CPDG
      to: cp-zoom-pt
      via: "unchanged local target, no per-U restore when a snapshot exists"
      pattern: "cp-zoom-pt"
    - from: c:CPDG
      to: cp-view-put
      via: "normal and error cleanup, before ending the owned UNDO group"
      pattern: "cp-view-put"
---

<objective>
Optimize item 1 only: remove CPDG's repeated return to the original view after every U, while preserving each native BOUNDARY call's view and geometry inputs. Move directly between bo windows and restore the initial view once.

No geometry cache, BOUNDARY/bset rewrite, radius/classification change, dependencies, or host operation. Scope is autolisp/hoang_566.lsp and scripts/check_kl_export.py only. Preserve UTF-8 BOM/CRLF and all existing work. No stage, commit, push, branch, reset, restore, or stash. Parent owns STATE.md.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<assumption_delta_decision>
noun: the original view for one CPDG run
decision: promote
rationale: One captured run view replaces per-U previous-view returns when safe; unsupported snapshots retain the legacy path.
</assumption_delta_decision>

<tasks>
<task type="auto">
  <name>Capture a stable original view and test native zoom calls offline</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <read_first>Read cp-zoom-box, cp-zoom-pt, cp-zoom-back, cp-cmd, and the existing bounded checker HELPERS/drawing_host. Do not open a drawing.</read_first>
  <action>
    Keep cp-zoom-pt's target calculation and cp-zoom-box's ZOOM _W unchanged. Add only small cp-view-get and cp-view-put helpers (no test-only Lisp driver, generic viewport framework, named view, entity, or globals).

    cp-view-get validates getvar VIEWCTR and positive VIEWSIZE, refuses a perspective VIEWMODE or failed reads/transforms, and captures once. VIEWCTR is DCS: transform the center from DCS (2) to WCS (0) AT CAPTURE TIME, padding a 2D center with Z=0. Store the WCS center and original absolute height. Do not save a raw DCS point and transform it after later pans: the DCS frame can change. Guard against restoring into a different TILEMODE/CVPORT context with the smallest practical context check. A failed/unsupported snapshot returns nil for legacy fallback.

    cp-view-put validates the snapshot/context and refuses nonzero CMDACTIVE. Transform the stored WCS center 0->1 at restore time and use cp-cmd with ZOOM _C, that point, and the original numeric height (no X suffix, no final ZOOM _P, no COM Magnify guess). Catch read/transformation/native failures and return nil rather than recursively throwing from error cleanup. One restore attempt only; a failed restore must be reported, not described as successful.

    Extend existing HELPERS and bounded host stubs only as necessary. In Python exercise the real snapshot, cp-zoom-pt/box, and restore helpers; do not add a production cp-view-pass just to test. Verify 0/1/3 windows yield respectively no restore / one _W plus one _C / three _W plus one _C. Use a non-origin center and a transform whose DCS mapping changes after a zoom, proving _C still uses the original WCS center and height. Verify nil/missing size, malformed center, perspective/read/transform failure, different viewport context, busy command, and failed native restore are safe. Unsupported snapshot fallback must maintain zoom -> BOUNDARY -> previous-view order (a source contract suffices for native-loop wiring). Do not claim measured wall-clock speed.
  </action>
  <verify><automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py</automated></verify>
  <done>Original-view coordinates are stable across pans; the bounded real-helper check proves reduced native zoom call count and safe failure behavior.</done>
</task>

<task type="auto">
  <name>Remove per-U returns and restore on both CPDG exits</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <read_first>Read the actual c:CPDG job loop, *error* handler, and cp-undo-close.</read_first>
  <action>
    Keep all new state local to c:CPDG. Lazily attempt the snapshot once just before the first eligible bo zoom (after prompts); a separate initialized flag prevents a failed snapshot being retried after a local view has already replaced the original. Keep the direct cp-zoom-pt call and native bo order intact. With a valid snapshot, do not return between U jobs. Without one, retain cp-zoom-back AFTER cp-bo-one and only under its existing successful-zoom guard. Do not wrap zoom and previous-view return together before BOUNDARY.

    Mark restoration needed BEFORE attempting a window zoom, not only after it returns true: the first zoom may change the view and then error/Esc. If no window zoom was attempted, no restore is sent. After the loop and existing active-command cleanup, restore once BEFORE cp-undo-close ends the owned group. Keep the view change in that group so the promised one U still undoes CPDG; do not add a standalone post-group view undo step. In *error*, after cancellation handling but BEFORE the owned group is ended, restore once when safe. Never send a zoom while CMDACTIVE remains nonzero. Clear the pending flag before the attempt to prevent duplicate/recursive restoration; report a refused/failed restore once. Preserve all existing UNDO ownership, OSMODE, CMDECHO, CLAYER, rollback and error safeguards.

    Add a small source/AST contract for one capture attempt, pending marked before zoom, fallback return after native bo, no unconditional per-U return, normal restore before cp-undo-close, and error restore after cancellation and before ending the owned group. Retain all prior KL/radius/classification/outward-extension tests. Leave BOUNDARY, bset, point/24-ray/wall selection, CPDGX, LT, and BIENK98 untouched. Run checker, Ruff, BOM/CRLF integrity and git diff --check. Do not run the stale check_cpdg_boundary.py main. Write this task's summary with status: complete only on actual completion, verification: offline-only, commit: uncommitted. Host UAT and real timing are NOT RUN.
  </action>
  <verify><automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py && uv run --no-sync ruff check scripts/check_kl_export.py && git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py</automated></verify>
  <done>Normal and error exits safely attempt one original-view restore, the existing fallback runs bo before returning, no extra post-group undo step is introduced, and all offline checks pass.</done>
</task>
</tasks>

<threat_model>
ASVS level 1; blocking threshold high. No new external integration or schema.

| Threat | Severity | Mitigation |
|---|---|---|
| Bad/stale view coordinates move the wrong view | medium | Validate snapshot, capture DCS->WCS immediately, verify viewport context, safe legacy fallback |
| Zoom during a busy native command or recursive error cleanup | medium | CMDACTIVE guard, caught failures, pending cleared before one restore attempt |
| Optimization changes bo geometry or weakens one-U rollback | high | Same per-U target, unchanged native bo inputs, fallback after bo, restore inside existing owned group |
</threat_model>

<verification>
Run the repo-root-relative commands above plus a byte-integrity assertion for one UTF-8 BOM and no bare LF. No AutoCAD, DWG, GUI, host MCP, or automated checkpoint approval. No host speedup claim. No commit.
</verification>
