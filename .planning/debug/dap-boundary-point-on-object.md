---
status: awaiting_human_verify
trigger: "H566 Bo lớp đắp has two seeds but creates one boundary; native first request reports Point is directly on an object."
created: "2026-10-27"
updated: "2026-10-27"
---

## Current Focus

hypothesis: DAP handed native BOUNDARY an incomplete local wall set. The old path passed cp-pocket(cell) — the nearest ray hit of each of 24 sampled rays over the covering bc-cells cell. That cell can hold only part of the local linework (horizontal strokes fall in adjacent bands), and even a cell plus rays can omit a short cap that sits between two sampled rays. Native then has no closed face around the seed and reports "Valid hatch boundary not found." The correction hands DAP the covering cell plus every allowed wall that meets its grown box.

next_action: Native UAT pending. APPLOAD the updated LSP on a work copy, run H566 → bo lớp đắp over the same two Taluy sources. Expect two BOUNDARY requests, each with the complete local wall set, two green 566_LOPDAP outlines, and no offset prompt. Send the log if a rejection remains.

## Symptoms

expected: Both valid Taluy seeds create their intended local fill outlines without modifying sources or jumping to another compartment, and the command never asks for the downward offset.
actual: After the previous view-tightening fix, the default offset prompt still appeared. Both seeds failed native BOUNDARY: "Valid hatch boundary not found.", CMDACTIVE 0, 0 new entities. Final DAP count 0 made. Seed 1 X=431230.172 Y=2442081.099, nét=4. Seed 2 X=431264.779 Y=2442078.566, nét=3.
errors: "Valid hatch boundary not found." twice; CMDACTIVE 0; new entity count 0 both times.
reproduction: User runs H566, picks scan corners, runs bo lớp đắp with both Taluy points. Native log supplied by the user; no DWG was available here.
timeline: Reported after adding Bo lớp đắp and multiple Taluy input. The previous view-only mitigation did not change the host result.

## Evidence

- Both jobs still reach native BOUNDARY; CMDACTIVE is 0 and no entity is appended. This is not a missing Taluy input, missing job, or a stuck command.
- The exact cp-free-pt preflight (1e-6) passed both seeds; otherwise the "Điểm bo nằm trên nét" message would appear before BOUNDARY.
- The reported wall counts (nét=4 and nét=3) are the size of the set cp-pocket returned, not the size of the covering cell.
- Fixture reproduction (real line geometry, chamfered closed cell, seed 0.01 below its floor): cp-pocket returned 4 walls and omitted the short chamfer cap; through cp-bo-run the BOUNDARY selection set was ['left','right'] only. RED captured by reverting the DAP selection line to cp-pocket.
- With cp-dap-pt the same fixture request carries every allowed local wall (left, right, low, floor, taluy, cap) and the seed is [12.0, -0.01, 0.0]. GREEN.
- The covering bc-cells cell alone is not enough: on the fixture site it held only the two vertical walls, so the correction expands it with every allowed wall meeting the grown cell box.
- The previous 3-pixel pick-aperture model was an offline hypothesis only. It never explained the host run and the host still failed, so the mitigation and its model-based test are removed rather than promoted to CONFIRMED.

## Eliminated

- hypothesis: The seed lies on a wall, so native rejects the internal point.
  evidence: The user reports "Valid hatch boundary not found.", not "Point is directly on an object."; the exact preflight also passed.
  timestamp: 2026-10-27
- hypothesis: A view/picking-aperture mismatch is the cause of the host failure.
  evidence: The view-only tightening was applied and the user's next host run still failed with the boundary-not-found message.
  timestamp: 2026-10-27
- hypothesis: The Taluy inputs or the job list are missing.
  evidence: Both seeds produce a job, reach cp-pocket and call BOUNDARY; CMDACTIVE returns 0.
  timestamp: 2026-10-27

## Kept hypotheses and limits

- KEPT: an incomplete local selection set for DAP (confirmed by fixture reproduction and consistent with nét=4/nét=3).
- LIMIT: the exact user cell content, drawing space and native BOUNDARY internals were not read here. The fixture reproduces the mechanism, not the user's exact geometry.
- LIMIT: native acceptance of the corrected set is unverified; UAT pending.

## Resolution

root_cause: For DAP, cp-bo-run built the BOUNDARY selection from cp-pocket, the nearest hit of 24 sampled rays over the covering bc-cells cell. The covering cell can hold only part of the local linework, so the native face around the seed could not close ("Valid hatch boundary not found."). Fixture geometry shows both omissions: the covering cell held two vertical walls, and the ray set dropped a short chamfer cap that no sampled ray crossed.
fix: DAP now always uses a fixed 0.01 downward offset with no prompt, and cp-dap-pt hands native BOUNDARY the covering cell plus every allowed wall that meets its box grown by 1.0 — the same station zone, radius, drawing space, source and earlier-result exclusions already applied to recs. far is the farthest cell corner from the seed so the fit contains every wall extent. cp-gap-pt and the VIEWSIZE/SCREENSIZE tightening are removed; cp-zoom-pt again fits all group extents plus the seed and never tightens beyond that. DAP passes bc-union(grp) as the zoom cell so walls added outside the covering cell are never clipped; CPDG and K98 still use cp-pocket and cbox; Taluy multi-input, ACI 3 output and K98 behaviour are unchanged.
verification: Offline only. Both checkers pass (exit 0), git diff --check clean. The new fixture regression is RED with cp-pocket (request ['left','right'], cap omitted) and GREEN with cp-dap-pt (all six allowed local walls, seed 12.0/-0.01). The session manager also removed the now-unused pick-aperture model from the checker harness, so no rejected hypothesis remains in the test as if it were proof. No AutoCAD, DWG or native BOUNDARY was run.
files_changed:
  - autolisp/hoang_566.lsp (cp-dap-pt at 8841; cp-bo-run 9147, DAP call 9306 and selection 9420; cp-gap-pt removed; cp-zoom-pt 7398 restored)
  - scripts/check_kl_export.py (case_dap_complete_cell, DAP fixed-offset checks)
  - scripts/check_cpdg_boundary.py (removed helpers and fit-all-walls assertions)

## Checks

- `uv run --no-sync python -X utf8 scripts/check_kl_export.py` — PASS (exit 0).
- `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` — PASS (exit 0).
- `git diff --check` — clean.
- New regression RED before the DAP selection change, GREEN after, shown above with real fixture geometry.
- Native AutoCAD BOUNDARY, the two user seeds, shape completeness, colour and UNDO — NOT RUN; native UAT pending.

## Constraints

- Preserve previous uncommitted Bo lớp đắp and multiple-input changes; nothing staged, committed, pushed or branch-switched.
- No AutoCAD/GUI/DWG access, installs or uploads by the debugger.
- Host checkpoints stay manual. No agent notification is human approval.

## Reference context (not native evidence)

- https://help.autodesk.com/cloudhelp/2015/ENU/AutoCAD-Core/files/GUID-8A66252D-7639-4BA5-8F40-6F673376F04F.htm — Current Viewport versus explicitly selected New boundary set.
- https://forums.autodesk.com/t5/visual-lisp-autolisp-and-general/boundary-does-not-work-if-boundary-segments-not-visible/m-p/7082881 — community reports of the same message; not a measured tolerance guarantee.
