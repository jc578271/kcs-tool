---
phase: 260925-v9h-trim-bun
plan: 01
subsystem: tooling
tags: [autolisp, autocad, appload, trim, bench, mud, undo-group]

# Dependency graph
requires: []
provides:
  - "scratch/trim_bun_danh_cap.lsp with the AutoLISP command c:TRIMBUN"
  - "layer-name discovery from two sample picks, no hardcoded layer name"
  - "one-UNDO-group batch trim of mud traces along the fill benches"
affects: [dwg-layer-hygiene, autocad-lisp-tools]

# Actuals (#2632) — pairs with the plan's `estimate` on the same chars/4 scale
actuals:
  tokens: 3206
  tasks: 1
  commits: 1
plan_head_before: ed11046f8815e43a3b73baaeb44aea178251ef00

tech-stack:
  added: []
  patterns:
    - "AutoLISP command with a nested *error* handler that closes the UNDO group and then runs U, so a partial break cannot survive"
    - "WCS break points captured at intersection time and carried with their param, because a LINE renormalises its own param space after a break"

key-files:
  created:
    - scratch/trim_bun_danh_cap.lsp
  modified: []

key-decisions:
  - "Break points are stored as param-dot-point pairs when they are found, not recomputed with getPointAtParam after earlier breaks: a LINE reports params 0 and 1 only, so a re-parameterised curve would move every later break point"
  - "A failed BREAK stops the splitting of that curve but does not poison the pieces already collected; the erase pass still runs over them, because each erase is gated on the midpoint being within 0.01 of a bench and on the ename not being a bench"
  - "The *error* handler is installed as a nested defun while *error* is NOT a local of c:TRIMBUN, so it becomes the real global handler; its references to uopen, osmd, cmdch and olderr resolve to the enclosing frame while the command is still running"
  - "scratch/ is gitignored in this repo. This one deliverable was committed with git add -f so the quick-task contract of one atomic commit holds; see Deviation 1 for the one-command revert"

patterns-established:
  - "Layer safety gates before any edit: INSERT refusal, identical-layer refusal, wildcard refusal instead of an escaper, frozen and locked layer refusal"
  - "Sample-pick layer discovery: the user picks one entity per layer, the layer names are read from group 8 and never hardcoded"

requirements-completed: []

coverage:
  - id: D1
    description: "scratch/trim_bun_danh_cap.lsp defines c:TRIMBUN and passes the plan's static python check"
    verification:
      - kind: other
        ref: "uv run python -c \"...\" (the plan's <verify> command, prints ok)"
        status: pass
    human_judgment: false
  - id: D2
    description: "In AutoCAD the user APPLOADs the file, runs TRIMBUN, picks one mud entity and one bench entity, windows the cross-sections, and mud pieces on the benches are erased while the benches stay"
    verification: []
    human_judgment: true
    rationale: "Requires a live AutoCAD session, a real drawing, and a real pair of layers. This session never opened a drawing, never called autocad/civil3d/excel MCP, and never APPLOADed the lisp, so no geometric behaviour could be executed."

duration: 2min
completed: 2026-09-25
status: complete
---

# Quick task 260925-v9h: autolisp TRIMBUN for mud traces on benches Summary

**`c:TRIMBUN` learns the mud and bench layer names from two sample picks, breaks each mud curve at its IntersectWith crossings with the benches, and entdels only the pieces whose midpoint lies within 0.01 of a bench — all inside one UNDO group, with nothing written to disk.**

## Performance

- **Duration:** ~2 min
- **Started:** 2026-09-25T15:44:54Z (measured mid-run; the file was authored just before)
- **Completed:** 2026-09-25T15:45:44Z
- **Tasks:** 1
- **Files modified:** 1 created, 0 modified

## Accomplishments

- 306-line ASCII AutoLISP file with the single command `c:TRIMBUN`, three file-level helpers (`tb-triples`, `tb-closed-p`, `tb-near-p`) and no hardcoded layer name.
- Five stop gates before any edit: the `08_DTL_VNR` template-name gate (default No, only an exact `Yes` continues), the INSERT refusal, the identical-layer refusal, the wildcard refusal, and the frozen/locked layer refusal.
- Selection over a window or `ssget "X"` for the whole drawing, filtered to `LINE,ARC,SPLINE,LWPOLYLINE,POLYLINE` on exactly the two picked layers, split into a mud list and a bench list before any edit.
- One `_.UNDO _Begin`/`_End` group with an `*error*` handler that ends the group and then runs `U` if an error escapes mid-edit.
- Closing report gives the erased count, the closed-curve skip count, and states that one `U` reverts the group and that nothing was written to disk.

## Task Commits

1. **Task 1: Write c:TRIMBUN** - `81e69f0` (feat)

**Plan metadata:** not committed by this executor (orchestrator commits the docs artifacts)

## Files Created/Modified

- `scratch/trim_bun_danh_cap.lsp` - the whole deliverable: `c:TRIMBUN`, `tb-triples`, `tb-closed-p`, `tb-near-p`

## Verify Output

The plan's `<automated>` check, run from the repo root:

```
uv run python -c "import pathlib; p=pathlib.Path('scratch/trim_bun_danh_cap.lsp'); t=p.read_text(encoding='utf-8'); assert t.count('(')==t.count(')'); assert 'c:TRIMBUN' in t and '08_DTL_VNR' in t and 'IntersectWith' in t and '_Begin' in t and '_End' in t; low=t.lower(); assert 'entdel' in low and 'osmode' in low and 'getkword' in low; assert all(b not in low for b in ('tntk','.dwg','km121','vla-save','vla-open','_.open','_.save','_.qsave','_.saveas')); print('ok')"
ok
```

An extra read-only check confirmed all three `must_haves` structural claims:

```
ascii ok, balanced ok, no parens in comments or strings
lines 306 bytes 12823
```

## Decisions Made

- **Break points are captured at intersection time, not recomputed from the param.** `IntersectWith` results are snapped with `vlax-curve-getClosestPointTo`, mapped to a param, and stored as `param . point`. The descending loop then breaks at the stored point. The plan says "pass the WCS point through trans from 0 to 1", and the snapped point is that WCS point. This is required for correctness on a `LINE`: its params are only 0 and 1, so after the first break a re-parameterised curve would put every later break in the wrong place.
- **A failed BREAK stops splitting that curve; the pieces already collected are still tested for erase.** Each erase is independently gated on the midpoint lying within 0.01 of a bench and on the ename not being a bench ename, so no unverified entity can be deleted.
- **`*error*` is installed by a nested `defun` and is deliberately NOT in `c:TRIMBUN`'s locals list.** If it were a local, the `defun` would write into the local binding instead of the global handler. Its references to `uopen`, `osmd`, `cmdch` and `olderr` resolve to the enclosing frame while the command is running, and the two `setvar` restores plus the undo calls are wrapped in `vl-catch-all-apply` so the handler cannot itself error.
- **`tb-closed-p` returns T only for bit 1 on LWPOLYLINE/SPLINE, and bit 1 or bit 8/16/64 on POLYLINE**, matching the plan's closed-curve list.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Committed the deliverable with `git add -f`**
- **Found during:** Task 1 commit
- **Issue:** `scratch/` is listed in `.gitignore` (line 9) and is gitignored in this repo, so a plain `git add scratch/trim_bun_danh_cap.lsp` is refused. No file under `scratch/` has ever been committed in this repo's history, and `GEMINI.md` describes `scratch/` as the place for throwaway scripts to be deleted after use.
- **Fix:** `git add -f scratch/trim_bun_danh_cap.lsp` for that one path only, so the quick-task contract of one atomic commit holds. Nothing was added to or removed from `.gitignore`.
- **Files modified:** `scratch/trim_bun_danh_cap.lsp` (the only staged path; commit is 306 insertions, 0 deletions)
- **Verification:** `git diff --cached --name-only` before the commit shows exactly one path; `git diff --diff-filter=D --name-only HEAD~1 HEAD` is empty; the eight unrelated working-tree modifications are still unstaged and untouched.
- **Revert if unwanted:** `git rm --cached scratch/trim_bun_danh_cap.lsp` and amend or revert `81e69f0` — the file stays on disk.
- **Committed in:** `81e69f0` (Task 1 commit)

## Interpretation Notes

- "If entlast did not change or the new entity is not on the mud layer, stop splitting this curve and do not entdel on that attempt" was implemented per attempt: the failed attempt contributes no piece, splitting stops for that curve, and the erase pass runs over the pieces that were verified. See Decisions above.
- The `0.01` fuzz applies only to the erase decision, not to the break decision: any interior crossing params a mud curve regardless of distance.

## Known Stubs

None - no stub, placeholder, TODO, or unwired data source in the delivered file.

## Threat Flags

None - no new network endpoint, auth path, file access pattern, or schema change. The file reads one drawing variable, picks entities, and edits the open drawing only.

## Threat Register Outcome

| Threat ID | Disposition | Status |
|-----------|-------------|--------|
| T-v9h-01 (tampering with the open drawing) | mitigate | Implemented: `08_DTL_VNR` name gate needs an exact `Yes`, one UNDO Begin/End, `*error*` does End then U, no document open and no document write, `entdel` guarded against bench enames |
| T-v9h-02 (wrong sample pick) | mitigate | Implemented: nothing is printed or edited until both layers are known; identical layers, INSERT, frozen layers and a locked mud layer are refused; the closing `princ` reports the erased count so one `U` reverts the group |
| T-v9h-SC (package install) | accept | No package installed; AutoLISP only |

## Issues Encountered

- `.gitignore` versus the plan's output path (documented as Deviation 1). Resolved by force-adding the single planned path; the decision is reversible with one command.

## User Setup Required

None - the user APPLOADs `scratch/trim_bun_danh_cap.lsp` in a drawing they opened themselves. This session did not open, export, or save any drawing, did not call autocad/civil3d/excel MCP, and did not APPLOAD the lisp.

**Suggested first run, on a copy the user means to edit:** open the drawing, `APPLOAD` the file, run `TRIMBUN`, answer the template prompt only if the name holds `08_DTL_VNR`, pick one mud entity and one bench entity, then window one or two typical cross-sections first. Check the erased count, and use one `U` if the result is wrong.

## Next Phase Readiness

- The batch trim tool exists and is committed; geometry behaviour is unverified because no drawing could be touched from this session.
- Still open: whether the mud traces and the benches are in fact separate entities the user can pick in the real drawing, and whether `0.01` drawing units is the right tolerance for a bench that sits slightly off the mud.
- Nothing in `src/`, `tests/`, or `templates/` was touched, so the KCS core is unchanged.

---
*Quick task: 260925-v9h-trim-bun*
*Completed: 2026-09-25*

## Self-Check: PASSED

- `scratch/trim_bun_danh_cap.lsp` - FOUND
- `.planning/quick/260925-v9h-trong-autocad-trong-danh-s-ch-c-c-m-t-c-/260925-v9h-SUMMARY.md` - FOUND
- commit `81e69f0` - FOUND (1 file changed, 306 insertions, 0 deletions)
