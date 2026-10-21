---
status: awaiting_human_verify
trigger: "lúc tôi chọn quét để bo cpdg, thì bị xóa hết bản vẽ"
created: 2026-10-21
updated: 2026-10-21
scope: source-and-offline-only
native_acceptance: not-passed
source_change: two-data-safety-fixes-plus-regressions
next_probe: native-uat-on-a-work-copy-with-the-fixed-lsp
---

## Current Focus

hypothesis: "Two source defects are proven offline. (1) `bc-tail-first` fell back to a bare `(entnext)` when its marker was nil, so the post-BOUNDARY walk counted and retagged every pre-existing entity onto 566_CPDG_LDXKC / 566_CPDG_TC. (2) `cp-view-get` read VIEWCTR through a DCS transform (`trans ... 2 0`), but AutoCAD documents VIEWCTR as a UCS point, so a panned view made the restore ZOOM _C land at the wrong centre. Neither is proven to be what happened in the user's run; no native transcript exists."
test: "Real bc-tail-first / bc-count / bc-retag / cp-bo-try / cp-undo-close / cp-view-get / cp-view-put from the source, evaluated in scripts/check_kl_export.py against synthetic drawings and a UCS/DCS-aware trans mock. Red before each fix, green after."
expecting: "Synthetic source entities remain unchanged in the covered success, failure, cancel and nil/dead-marker cases; U dispatch requires the owned/closed/changed guards; the view snapshot is a UCS->WCS point that no pan can move. Native entity preservation and undo history remain unverified."
next_action: "Native acceptance is PENDING and is not this session's work. When the user chooses, on a WORK COPY with the fixed LSP loaded: run H566 -> tick cpdg -> Thêm quét, then report whether the drawing stays intact and whether the view returns by itself. U vs ZOOM E is only a diagnostic hint, not proof of either root. Never save over the source drawing; do not re-run the old, unfixed LSP."

## Symptoms

expected: Quét/CPDG adds only the intended bo outputs; all pre-existing drawing entities keep their layer, color and existence. This is the required safety invariant, not a claimed user acceptance.
actual: User reports: "lúc tôi chọn quét để bo cpdg, thì bị xóa hết bản vẽ".
error: No AutoCAD command transcript or error text supplied.
timeline: Reported 2026-10-21 after the GUI-persistence update. The first affected revision and whether the drawing was saved are unknown.
reproduction: User selects Quét to bo CPDG in the H566 GUI. Exact selected layers, enabled sibling operations, boundary prompts, and drawing state are not supplied.

## Constraints and Baseline

- Entered through `/gsd-debug`; investigate and fix using code and synthetic/offline data only.
- Do not operate AutoCAD/GUI, call a host MCP, read/open/export/modify DWG, or touch templates/Office.
- Real drawing recovery is manual. Do not claim recovery or native UAT completion.
- No stage, commit, push, branch, worktree, install, reset, checkout, or stash. The no-commit restriction overrides GSD defaults.
- Preserve ALL existing uncommitted changes from quick `261020-wld`, especially GUI preferences and the corresponding checker. Baseline source diff before this session: `autolisp/hoang_566.lsp` 204 changed lines; `scripts/check_kl_export.py` 353 changed lines.
- Other initial dirty files: `.gsd/dispatch-isolation-sentinel.json`, `.planning/STATE.md`, and `.planning/quick/261020-wld-persist-autolisp-gui-settings-across-aut/`.
- Keep the single UTF-8 BOM and CRLF-only newlines in the LSP; reuse the existing bounded evaluator and actual source helpers.
- Prior mock checks and pytest passes do NOT validate native AutoCAD. This user report still blocks claiming the CPDG host flow is safe/accepted.

## Evidence

- User report of drawing disappearance is the only native evidence available.
- Initial git status: branch v1.4; HEAD `1ac34ec24b00a435be3b4fea6db7c799cb52773f`; source and planning changes listed above remain uncommitted.
- Baseline offline suite before any edit: `scripts/check_kl_export.py` PASS; 603 pytest passed, 8 deselected, 12 warnings.
- Source audit of the scan (`gui-add` -> `gui-fire` -> `c:GIUAK98` / `c:BIENK98` / `c:DANHCAP` / `c:CPDG`): no `_.ERASE`, no `vla-delete`, no `entdel` on the CPDG path. `tb-line-split`, `tb-poly-split`, `tb-trim-one` and `tb-weld` are the only entdel users and `tb-split`, `tb-trim-one`, `tb-weld` have no callers. `bc-lay-only` (`-LAYER _OFF *`) and `LAYERP` belong to `c:BOCAT`, which `gui-fire` never calls.
- CPDG's write surface: `cp-lay` layer creation, `entmod` retag of the post-`entlast` tail, view zoom/restore, `-BOUNDARY` output, and the owned-group `U`.
- DEFECT 1 (proven, offline, real helpers): the old `bc-tail-first` was `(setq e (if from (entnext from) (entnext)))`. AutoLISP `(entnext)` with no argument returns the drawing's FIRST entity. RED with `entlast` -> nil: `bc-tail-first` -> `old1`, `bc-count` -> 3, `cp-bo-try` -> 3, `entmod` applied to `old1 old2 old3` - every pre-existing entity moved to the output layer and recolored. The RED now lives permanently in the checker as an in-memory `old-count` / `old-retag` mutation and fails the same assertions.
- PRECISION on defect 1: the nil branch is proven. Whether a truthy but erased ename reached `(entnext from)` natively is NOT proven; that was an invented host behaviour. The check still fails closed on it (`(entget from)` nil -> no tail), and the dead-marker stub raises `AssertionError("a dead marker was traversed")` if any walk touches it, so the fixture cannot silently assume native semantics.
- DEFECT 2 (proven, offline): `cp-view-get` captured VIEWCTR with `(trans ctr 2 0)`. Autodesk's system-variable reference states VIEWCTR is a 3D point "Expressed as UCS coordinates", while DCS moves with the view. RED with UCS `[30,-40]` and DCS `[10,-20]`: captured snapshot was `[[1010.0, 480.0, 0.0], 100.0, 1, 2]` (DCS leaked in). Fixed to `(trans ctr 1 0)`: green `[[970.0, 540.0, 0.0], 100.0, 1, 2]`, and a DCS origin of `[1e6, -1e6]` leaves it byte-identical. `cp-view-put` already did WCS->current-UCS (`0 1`) and was not changed.
- The previous view tests encoded the DCS assumption and therefore ratified the bug; they were replaced with a UCS->WCS inverse in the mock, a translated UCS capture, a huge-DCS-origin assertion, and a restore after a UCS change (`[[995.0, 525.0, 0.0], ...]` in the new UCS) that still targets the same physical WCS centre.
- GREEN after both fixes: nil marker -> `bc-tail-first` nil, `bc-count` 0, `cp-bo-try` 0, zero `entmod`s; dead marker -> same, stub never traversed; a live tail `old3` with boundary-appended `new1`/`new2` -> only `new1 new2` retagged (layer `566_CPDG_TC`, color 7) and all three originals keep `SRC` / color 7 / existence; cancel -> no retag; still-busy -> no retag.
- Undo sweep over the real `cp-undo-close`: the synthetic owned/changed/discard flags, idle command and confirmed EndUndoMark control U dispatch. Busy, failed/unclosed, unowned and discard-nil cases suppress it. This checks dispatch guards only; it does not establish native history ownership or actual rollback scope.
- Official VIEWCTR reference: https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-Core/files/GUID-6F641FE3-8F12-491A-905B-A097D5B9718B.htm — "Expressed as UCS coordinates."

## Eliminated

- Direct `entdel`/ERASE mass deletion in CPDG: none exists on the path (audited all entdel callers; the trimming/weld helpers are unreachable from `gui-fire`).
- `c:DANHCAP` as the source: it never deletes ("không xóa nét cũ") and only draws new polylines.
- `c:GIUAK98` as the source: it only entmakes new polylines and runs EXTEND on them; it never entdels.
- GUI persistence (`gui-snap-*`): stores and restores data only; it creates no entity and calls no editing command. It can restore an older tick/layer set, which changes what the scan does, but not by itself.
- Layer OFF/FREEZE inside the scan: the only `-LAYER _OFF` call is in `bc-lay-only` for `c:BOCAT`, not reachable from the scan.
- Native U over-reach or literal deletion: NOT eliminated. No native undo stack or before/after entity inventory was observed. The guard sweep does not prove that the owned/changed flags matched native history or that U affected only this run. Retagging or a view jump can explain disappearance, but neither establishes what happened to the user's drawing.
- `entlast` returning nil in a non-empty model-space drawing is NOT established natively; that is why defect 1 is described as a proven guard gap, not as the confirmed trigger.

## U vs ZOOM E: feedback only

Pressing U can also undo the view change (`cp-view-put` / ZOOM), so a U that brings the drawing back does NOT by itself identify the retag root, and a U that does nothing followed by ZOOM E does not by itself prove the view root. Treat the outcome as one diagnostic signal among others. The source fixes stand on their own offline evidence.

## Resolution

root_cause: "Two proven source defects. (1) `bc-tail-first` fell back to a bare `(entnext)` for a nil marker, so `bc-count`, `bc-retag` and `cp-bo-try` walked the whole drawing from its first entity; `cp-bo-try` then moved and recolored every pre-existing entity onto the CPDG result layers and reported them as new outlines, and `nmade > 0` suppressed the zero-output rollback. (2) `cp-view-get` stored VIEWCTR through a DCS transform although AutoCAD documents VIEWCTR as UCS, so any panned view restored to a shifted centre. Neither is proven to be the trigger of the user's actual run."
fix: "(1) `bc-tail-first` now walks only from a live marker via `(if (and from (entget from)) (entnext from) nil)`; a nil or erased marker yields no tail. (2) `cp-view-get` now captures with `(trans ctr 1 0)` (UCS->WCS); the comment states the documented reason. `cp-view-put` already did WCS->current-UCS and is unchanged. No other behaviour, command, geometry or undo policy changed."
verification: "Offline only. RED then GREEN for both defects against the real helpers, plus cancel/busy/U state sweeps and a live-tail fixture that appends new1/new2 during the stubbed -BOUNDARY. Reproduce: `.venv/Scripts/python.exe -B -X utf8 scripts/check_kl_export.py` (PASS, ends with the tail-marker and view sentences); `git diff --check` clean; `.venv/Scripts/python.exe -B -X utf8 -m pytest -q --tb=short -m \"not requires_acad and not requires_excel\"` -> 603 passed, 8 deselected, 12 warnings; source still has one BOM and 6765/6765 CRLF. No AutoCAD, no DWG, no native acceptance."
files_changed: "autolisp/hoang_566.lsp (bc-tail-first guard; cp-view-get transform 2 0 -> 1 0 and comment), scripts/check_kl_export.py (UCS/DCS trans mock, view snapshot/restore/DCS-leak assertions, nil/dead/live tail-marker regressions with in-memory red mutation, cp-undo-close sweep, HELPERS entry, PASS line)"
orchestrator_verification: "Independently reran the checker (PASS), git diff --check (clean), and host-excluded pytest (603 passed, 8 deselected, 12 warnings in 36.06s). Warnings are ZipFile cleanup on a closed file and unsupported WMF content. Independently checked one UTF-8 BOM, 6765 CRLF and no lone CR/LF. Source changes remain uncommitted; actual AutoCAD acceptance stays pending."
manual_uat: "PENDING, user's choice, work copy only, with the fixed LSP loaded. Native acceptance is not claimed. Never save over the source and do not re-run the unfixed version."
