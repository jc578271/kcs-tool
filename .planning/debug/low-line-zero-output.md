---
status: awaiting_human_verify
trigger: "H566: đánh cấp đã vẽ 0 nét mới từ 23 nét thẳng; no-forward-ray, stop=min."
created: 2026-10-30
updated: 2026-10-30
---

## Current Focus

hypothesis: Two independently reproduced walker regressions are now fixed: permanently excluding the incoming source at dead ends, and identifying reverse copies by raw coordinate equality instead of the graph's existing node identity. These bugs can discard an entire otherwise traversable component. The exact native 23-source outcome remains unverified.
test: Production parsed-Lisp regressions now pass for first-CCW dead-end returns, near-duplicate reverse sources at local and survey coordinates, source permutations, revisited junctions and reverse bridges. Restoring either broken condition in memory makes its regression fail again.
expecting: The updated walker follows existing source edges to max-X, without copying inputs as a fallback, choosing a later forward ray, increasing tolerance or fabricating a connector.
next_action: Await a manual rerun of the updated Lisp on the same selection in a disposable drawing copy. Do not block delivery of these proven local fixes on DXF submission. Native host actions/deployment/acceptance remain manual; no staging or commits.

## Symptoms

expected: Start at the actual min-X selected-layer source point, take the first CCW source ray from the reverse incoming direction at each arrival, reach max-X and create an open yellow ACI-2 result without changing sources.
actual: Native H566 reports 0 new results from 23 readable straight sources; 0 closed, 0 skipped; no thrown routing or entmake error.
timeline: After quick-261030-inx replaced the old degree/rightward heuristics and removed its source-copy fallback.
reproduction: H566 -> two region corners -> Nối nét thấp/đánh cấp, with one registered station pair. Exact native source coordinates have not been supplied.

## Native Evidence

- First native report: 771 markers, one station pair, noi-net=0.266s, 0 results from 23 sources.
- After the separate node/directed-edge correction, native report still failed: `[H566 low-line refuse] reason=no-forward-ray edges=123 max-x=431681.73131572 min=(431609.82951305,2441095.92757881) stop=(431609.82951305,2441095.92757881) next=nil`; noi-net=0.297s. Stop and min coincide at printed precision. This is failure evidence, not acceptance.
- User then explicitly asked why drawing worked previously and requested a fix, rather than another request for a DXF.
- The log establishes candidate exhaustion, not the exact source-level path that led there. Do not claim that a particular synthetic fixture is the actual 23-source drawing.

## Confirmed Code Defects and Fixes

### Earlier correction retained

The original new walker treated every repeated vertex and every reused undirected edge as a cycle. Parsed production Lisp proves valid first-CCW routes may revisit a junction or cross a bridge in the reverse direction and still reach max-X. The walker now rejects only repeating the same directed edge `(edge index, origin node)`, with a finite `2 * edge count` cap. Exact-path, source-provenance and reversed-enumeration/point-order regressions cover both cases.

### Current correction 1: complete the sweep at a dead end

The new walker permanently removed the incoming reverse edge, then discarded the entire path when no candidates remained. A three-source fixture `lead (0,0)->(2,0)`, `spur (2,0)->(3,-1)`, `exit (2,0)->(5,0)` reproduced `no-forward-ray` and zero output before the fix.

A dead end still has its incoming source edge. It is now the LAST ray of the full sweep, used only when there is no different outgoing graph branch. The actual first-ray route is `(0,0),(2,0),(3,-1),(2,0),(5,0)`. This is source-backed return traversal, not a retry of a later branch with unchanged incoming direction, a jump or a fabricated closing edge.

### Current correction 2: match the graph's reverse-ray identity

The walker used `equal` with 1e-9 raw-coordinate tolerance to exclude reverse copies, although its noder already merges endpoints within the existing 0.05 policy. Thus a near-duplicate selected source could be treated as a new zero-angle forward candidate and send the walk back toward its start.

Reproduced with `lead (0,0)->(2,0)`, `duplicate (0,0)->(2.000001,0.000001)`, `exit (2,0)->(5,0)`: old output `[]`, with a repeated-directed-edge refusal at the start. The fixed walker identifies all rays back to the previous graph node, without changing the noder or joining tolerance. Expected output is exactly `(0,0),(2,0),(5,0)`, with lead/exit provenance. Tests cover source order and direction changes and translation to `(431609.82951305,2441095.92757881)`.

### Why older code could still draw

Before the min-X/first-CCW change, a stopped trace could be returned as a prefix; if tracing returned nil/error, h566-op-danhcap could copy each source into a result. Removing that fallback while adding blanket dead-end refusal exposed zero output. The fix does NOT restore source copies or claim an unfinished path as success; it corrects source traversal.

## Verification

Final production commands all PASS, exit 0:

```bash
uv run --no-sync python -X utf8 scripts/check_low_line.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only
git diff --check
```

- Initial read-only in-memory probe reproduced both defects before the source edits. Its first attempt to replace a multiline source block failed because extracted formatting differed; no file changed. The subsequent exact parsed-production comparison reproduced RED and both proposed corrections reached max-X.
- After source edits, independently restoring either the coordinate-only reverse check or the no-return-at-dead-end condition in memory made its regression fail. Restoring the actual production walker made both GREEN again. No git revert/stash or source reset was used.
- Full actual-action tests create yellow output for the first-ray spur-and-return route and its independent companion component, while preserving input/prior-result snapshots and caught-error refusal without fallback copies.
- The direct interior-face walker fixture still rejects a genuine repeated directed edge. Dead ends are no longer falsely asserted to be unavoidable failures.
- All six load-time tb-low-demo cases remain checked, including the now-correct source-backed dead-end return.
- UTF-8 BOM/CRLF verified for all three modified Lisp files; zero lone LF bytes.

## Boundaries and Remaining Limits

- No AutoCAD/GUI/DWG/COM/MCP host access, deployment, staging, commits or pushes. Native acceptance remains pending.
- Existing 0.05 low-line contact policy, selected layers, captured region, registered stations, source ownership/space protections, max-X stop and entity ACI 2 remain unchanged. DAP/K95/K98 topology and closure rules are separate and unchanged.
- Earlier probes found existing sub-tolerance raw-extremum collapse and max-X node-alias completion limitations; these were not changed or attributed to the native selection.
- Preserve all earlier WIP and screenshots/5.png. STATE activity bookkeeping may reflect this debugging work; do not overwrite unrelated edits.

## Resolution

root_cause: Confirmed code regressions in reverse-ray eligibility and unconditional dead-end refusal, in addition to the separately corrected visited-node/undirected-edge guard. The exact native 23-source path is not established from the single refusal line.
fix: Use graph-node identity for the back ray; complete the sweep on the actual incoming source edge only at a dead end; retain directed-edge cycle detection, actual first forward-ray choice, finite bound, max-X completion, source protection and yellow output. Never restore copied-source/partial output fallback.
verification: Four offline checker commands, focused counterfactual RED/GREEN, encoding and diff checks passed after final code edits.
native_verification: pending manual rerun; not performed or inferred.
files_changed:
  - autolisp/functions/trim-repair.lsp
  - autolisp/functions/lowline-run.lsp
  - autolisp/actions/danhcap.lsp (earlier diagnostics and yellow-output changes retained)
  - scripts/check_low_line.py
  - .planning/debug/low-line-zero-output.md
  - .planning/STATE.md (activity bookkeeping)
