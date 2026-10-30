---
phase: quick-261030-inx
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/functions/trim-repair.lsp
  - autolisp/functions/lowline-run.lsp
  - autolisp/actions/danhcap.lsp
  - scripts/check_low_line.py
autonomous: true
requirements: [QUICK-261030-inx]
estimate:
  tokens: 26000
  raw_tokens: 26000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "Each emitted low-line starts at an actual minimum-X source point, including an interior polyline vertex or junction; equal minimum X selects the smaller Y, not a preferred degree-1 endpoint."
    - "At every junction the first eligible ray counterclockwise from the reverse incoming ray wins, even when it initially goes left; no rightward preference, alternative search, or sampled lower envelope changes that decision."
    - "The trace stops on first reaching any actual node at its input component's global maximum X; it does not require a particular endpoint entity or Y."
    - "A dead end or repeated node/edge before maximum X produces no partial/fallback result. Separate components remain separate under the existing 0.05 joining policy; no new jump or closing segment is invented."
    - "New open polylines use H566_noinetthap with entity ACI 2 regardless of selected-layer order/color; sources, existing results, layer colors, selection/registration boundaries and DAP/K95/K98 behavior stay unchanged."
    - "Verification is actual parsed AutoLISP against the existing synthetic offline host, not native acceptance; there is no deployment, GUI/DWG access, staging or commit."
  artifacts:
    - path: autolisp/functions/trim-repair.lsp
      provides: "Actual-source start selection and literal, bounded reverse-ray CCW traversal"
    - path: autolisp/functions/lowline-run.lsp
      provides: "Existing tolerance-aware noding/component orchestration and fixed-layer output writer"
    - path: autolisp/actions/danhcap.lsp
      provides: "Existing low-line entry with yellow output and no success fallback after failed tracing"
    - path: scripts/check_low_line.py
      provides: "Compact actual-Lisp command regression and retained offline compatibility checks"
  key_links:
    - from: autolisp/actions/danhcap.lsp
      to: autolisp/functions/lowline-run.lsp
      via: "h566-op-danhcap -> tb-low-paths -> tb-low-bands -> tb-low-one"
    - from: autolisp/functions/lowline-run.lsp
      to: autolisp/functions/trim-repair.lsp
      via: "tb-low-one -> tb-start/tb-walk -> tb-out/tb-best"
    - from: autolisp/actions/danhcap.lsp
      to: autolisp/functions/lowline-run.lsp
      via: "tb-red-poly receives literal ACI 2 rather than tb-lay-col(car picked)"
---

<objective>
Correct the existing Nối nét thấp operation: actual leftmost source start, literal first-ray CCW routing through every junction, completion at maximum X, and yellow new entities (D-01–D-05). Change only the existing low-line implementation and its checker; do not build a second geometry engine.

Purpose: the displayed line must reflect the user's traversal rule, not endpoint-degree/rightward heuristics or a successful-looking partial path.
Output: four narrowly edited files listed above and offline verification evidence returned to the orchestrator.
</objective>

<execution_context>
GSD quick execution, sequential, ISOLATION=none. No worktrees. The unresolved origin/HEAD base-check was already handled by the orchestrator. This plan does not authorize host access or git add/commit/push. Do not update STATE, ROADMAP, configuration, screenshots, or unrelated files.
</execution_context>

<context>
@.claude/CLAUDE.md
@docs/autolisp.md
@autolisp/functions/trim-repair.lsp
@autolisp/functions/lowline-run.lsp
@autolisp/actions/danhcap.lsp
@scripts/check_low_line.py

Read-only references when needed: autolisp/hoang_566.lsp (manifest), autolisp/functions/trim-weld.lsp (tb-open-pts/tb-hit-p/tb-prefer-ed), autolisp/screens/pld.lsp, autolisp/inputs/region.lsp, scripts/check_kl_export.py and scripts/check_cpdg_boundary.py.

Locked quick-brief decisions, labeled here for traceability; no separate CONTEXT.md exists:
- D-01: Actual minimum X over eligible source geometry; follow toward maximum X. Keep existing independent component/band processing: extrema are global within each complete component, not just the visited prefix. Disconnected components are not joined to manufacture a station-wide path.
- D-02: At EVERY junction reverse actual travel by 180 degrees, sweep CCW, choose the FIRST eligible outgoing source ray; no branch retries or rightward bias.
- D-03: New result entity override ACI 2, not a selected layer's color. Keep H566_noinetthap; do not recolor inputs or layers.
- D-04: Preserve selected layers, captured selection, registered station/circle and existing space/source-protection checks, settings persistence, UNDO and source immutability. DAP/K95/K98 are not being changed.
- D-05: Fail closed on an unfinished/looping trace. No fabricated jump/closure, no automatic native UAT or deployment. Preserve the evidenced 0.05 low-line gap policy.

Initialization convention: retain tb-walk's incoming +X vector, hence initial reference ray -X. Among exactly equal minimum X coordinates choose lowest Y, consistent with existing X/Y ordering. Do not use the joining tolerance to rank extrema. At the far side, stop at the FIRST reached actual source graph node with maximum X, regardless of Y; never choose another branch to force a predetermined Y. These are deterministic initialization/termination conventions, not a lower-Y envelope algorithm.
</context>

<source_grounding>
Grep-authoritative live route: PLD op_danhcap callback -> gui-request -> H566 request dispatch -> gui-op("danhcap") -> h566-op-danhcap. There is no live c:DANHCAP defun to add or repair. The action also retains its existing non-GUI branch.

Production caller inventory for functions to change:
- tb-start and tb-walk: only tb-low-one.
- tb-best: only tb-walk; tb-low-p is its equal-angle tie-break, not its traversal strategy.
- tb-low-one: only tb-low-paths; tb-low-paths: h566-op-danhcap and six tb-low-demo examples.
- tb-red-poly and tb-lay-col: only h566-op-danhcap; keep the writer's existing three-argument contract and pass 2 at that caller. No writer refactor is needed.
- scripts/check_low_line.py loads/evaluates these real definitions and invokes tb-best/tb-low-paths directly. scripts/check_kl_export.py has a persistence-only fixture at lines 9152–9186 that intentionally stubs tb-low-paths to nil and tb-red-poly; it does not prove routing or color and need not change when the fallback is removed.

Actual mismatches confirmed at planning HEAD:
1. tb-start ranks degree-1 nodes ahead of all other nodes, so it can ignore the real leftmost interior vertex/junction.
2. tb-best discards negative-dX candidates whenever a positive-dX candidate exists, before calculating the otherwise correct reverse-ray CCW angle.
3. tb-walk removes already-seen destinations/used edges before angular choice, never checks a maximum-X completion condition, and returns prefixes after dead ends/loops. Filtering visited alternatives before choice can silently select a later ray.
4. h566-op-danhcap copies each original item into paths when tracing returns nil, including after a caught tracing error.
5. The action passes tb-lay-col of the first picked layer to tb-red-poly instead of 2.

Reuse and load compatibility: retain tb-param, tb-xing, tb-uniq-num, tb-add-node, tb-out, tb-comp and tb-low-bands for existing straight-segment noding, contact tolerance and partitioning. Items are (source-id points); edges are (node-a node-b source-a source-b source-id); tb-out candidates are (edge-index other-node here there source-id). Keep tb-low-paths output ((point-list source-id-list) ...), and tb-walk output (point-list source-id-list forked), with a nil point-list on refusal.

Do NOT route low-line through cp-dap-trace-node/walk: DAP uses exact contacts, DAP refusal globals and its own endpoint-closure exception. Also trim-repair and lowline-run (including the startup tb-low-demo call) load BEFORE dap-topology/dap-trace. The existing low-line noder is the compatible reusable implementation; no manifest reorder, new module or change to DAP helpers is justified. Preserve UTF-8 BOM + CRLF in Lisp. Existing layout exception for trim-repair is not permission for unrelated growth.
</source_grounding>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Trace actual leftmost geometry through the real low-line entry to yellow output</name>
  <files>autolisp/functions/trim-repair.lsp, autolisp/functions/lowline-run.lsp, autolisp/actions/danhcap.lsp, scripts/check_low_line.py</files>
  <behavior>
    - One compact case_leftmost_ccw_yellow regression runs real h566-op-danhcap, tb-low-paths and tb-red-poly with the existing registered synthetic host, without replacing any geometry selector/walker with Python.
    - Main source vertices: (0,3), (2,2), (0,0), (2,-2), (4,0). Second source: (2,-2), (1,-3), (1,-4), (5,-4). Expected output vertices: (0,0), (2,-2), (1,-3), (1,-4), (5,-4).
    - At (2,-2), incoming SE reverses to NW: the southwest branch is 90 degrees CCW away and must beat the northeast/right branch at 270 degrees. The degree-1 point (0,3) must not beat minimum-X/smaller-Y point (0,0).
    - The newly created open LWPOLYLINE has layer H566_noinetthap and header group 62 = 2, with no source TrueColor override, while all source entities and pre-existing results remain byte-for-byte equivalent in the synthetic table.
  </behavior>
  <action>
Add case_leftmost_ccw_yellow in scripts/check_low_line.py, reusing host(), kl.Drawing/register_guide, kl.load_source, ev.read_form and kl.run_body as case_registered_command does. Use ordinary synthetic LINE segments for the listed paths or native-shaped straight polyline DXF data; use the existing native-only angle/last primitives. Set distinguishable non-yellow source-layer colors through the local host's tblsearch primitive, keeping its visibility/lock flags intact. First run the focused command RED against unchanged production definitions: planning already observed the old path start (0,3), finish (4,0), and select right-later rather than left-first.

Implement D-01/D-02 at the existing helpers. Have tb-start compare every original endpoint carried by the component edges, not degree classes or representative insertion order, and return (node-id actual-source-point); update its sole consuming tb-walk interpretation, retaining the existing call arities. Seed the output with that exact source point. Compute maximum X over the complete component before walking, then stop as soon as a traversed source endpoint/node reaches that X, irrespective of Y. Preserve original segment endpoints for split parameters 0 and 1 in tb-low-one rather than reconstructing them through floating-point interpolation; interior cuts keep the existing noder.

Remove tb-best's right/fwd prefilter; compare normalized CCW sweeps from angle(dir, origin) for all eligible candidates. Retain the existing equal-angle tie-break and +X initial direction; do not use sampled elevations to choose non-equal rays. In tb-walk exclude only the immediate geometric reverse of the incoming edge from eligibility, including duplicate copies of that reverse. Choose the first ray BEFORE deciding whether its node/edge was previously visited; a repeated selection, exhausted walk before maximum X, or bounded traversal exhaustion invalidates the path rather than exposing a later candidate. Bound traversal by the component edge count (at most twice that count). Keep (path ids forked), with nil path on refusal and only actually traversed source IDs on success. Existing 0.05 contact joining remains; extrema and angular ordering are not tolerance-rounded.

Implement D-03/D-05 in h566-op-danhcap: pass literal 2 to the unchanged tb-red-poly interface, and remove the original-items fallback for nil/error paths. Valid unrelated components may still succeed; failed components yield no copied/prefix output. Preserve selection, radius, registration, visibility, UNDO/error handling and persistence per D-04. Run the focused regression GREEN; do not edit DAP, CPDG/K98, GUI/DCL, manifest or common source-reading helpers.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 -c "import sys; sys.path.insert(0, 'scripts'); import check_low_line as c; c.case_leftmost_ccw_yellow()"</automated>
  </verify>
  <done>The actual-Lisp action creates exactly the expected min-X -> first-CCW -> max-X open yellow path; the regression demonstrates RED then GREEN without host access or changed source entities.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Pin endpoint/refusal semantics and preserve the existing offline boundaries</name>
  <files>scripts/check_low_line.py, autolisp/functions/lowline-run.lsp, autolisp/functions/trim-repair.lsp, autolisp/actions/danhcap.lsp</files>
  <behavior>
    - Source enumeration/point direction and selected-layer color/order do not alter the expected tracer path or ACI 2. A non-endpoint strictly farther left than a degree-1 node also wins, not just the equal-X fixture.
    - When two source nodes share maximum X, success stops at the first one the literal trace reaches even if another has lower Y; no forced-Y target or continuation past maximum X.
    - If the first ray ends early or enters a loop before maximum X while a later ray could succeed, the real command creates no result for that component; a caught routing failure likewise creates no original-item fallback.
    - Existing 0.03 gap joining, 0.2 gap separation, T/intersection/overlap noding, disconnected independent components, registered/off-screen selection and source snapshots retain their applicable assertions.
  </behavior>
  <action>
Expand the same compact regression with the endpoint/refusal variants above and call it from main(); keep the existing checker, not a new test framework or per-helper suite. Include a mixed request with a refused component and an independent valid component so a failure cannot trigger fallback copies or erase unrelated success. For dead-end/loop cases leave the later successful branch present, proving failure is not hidden by retry or pre-pruning. Preserve the known gap threshold rather than replacing low-line topology with exact DAP topology (D-01/D-02/D-04/D-05).

Update only assertions/comments that explicitly describe superseded contracts: the rightward-availability filter, degree-first start, prefixes ending before max-X, loop truncation, and tb-low-demo's former preference for a rightward route over a CCW-left dead end. Keep meaningful east/west/south/oblique/wrap/equal-angle angular oracles by exercising actual tb-best directly when an old end-to-end fixture now reaches its maximum X before the intended junction. Do not merely delete those oracles. Keep initial-direction reset, XY-band equivalence, duplicate/source protection, performance-operation bounds and real registered/off-screen command coverage; adjust their endpoint expectations to first max-X arrival where necessary. Keep all six startup demo checks meaningful under the new contract and update the checker's docstring/PASS description accordingly. Make only local corrections exposed by these checks, with no speculative refactor.

Run the complete low-line checker and the existing compatibility commands in verification. DAP/K95/K98, including DAP's separately authorized final-to-first behavior, must remain unchanged; that exception is not imported into low-line. Leave the persistence-only KL fixture and shared evaluator untouched. Finish with scoped diff review and git diff --check. Report offline evidence and any pre-existing failure separately, never native acceptance.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_low_line.py</automated>
    <human-check>Later, only when the user explicitly chooses to perform native UAT, they can test on a disposable drawing copy and inspect the start, every junction, maximum-X stop and entity ACI 2. This is not an execution checkpoint and does not block finishing this offline task.</human-check>
  </verify>
  <done>D-01–D-05 are covered by actual-Lisp assertions, obsolete expectations are replaced rather than silently weakened, all applicable offline regressions pass, and only the four authorized implementation/checker files differ.</done>
</task>

</tasks>

<threat_model>
Configured workflow.security_enforcement=true, security_asvs_level=1, security_block_on=high. Critical/high unresolved findings block completion; this local offline task introduces no network, authentication or database surface.

## Trust Boundaries

| Boundary | Description |
|---|---|
| Selected drawing sources -> graph | Only previously admitted selected-layer/captured-zone/registered-circle sources enter existing low-line noding; preserve registration-space and source protection checks. |
| Graph -> result entity | A chosen source-supported trace may create a new result, never edit/recolor a source or certify an unfinished walk. |
| Synthetic evaluator -> evidence | Parsed production Lisp executes against native-shaped offline primitives; a PASS is not host acceptance. |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|---|---|---|---|---|---|
| T-261030-inx-01 | Tampering | h566-op-danhcap source/output boundary | high | mitigate | Retain source/selection/registration filters and fresh result creation; snapshot sources/prior outputs in the real-command regression; no input-layer recoloring or source mutation. |
| T-261030-inx-02 | Tampering | tb-walk and nil/error fallback | high | mitigate | Select the literal first eligible ray, reject repeats/dead ends before max-X, remove original-item fallback; test a later viable branch that must not be retried. |
| T-261030-inx-03 | Denial of service | cyclic component traversal | medium | mitigate | Visited-node/edge refusal after angular selection and a finite component-sized traversal cap; exercise a pre-target loop through parsed Lisp. |
| T-261030-inx-04 | Repudiation | offline verification claims | low | accept | Bounded synthetic evaluation cannot establish native behavior; report offline-only status and leave native acceptance to explicit user action. |
| T-261030-inx-SC | Tampering | package installation | high | mitigate | No install tasks, packages, downloads or new geometry dependencies are allowed; reuse the existing offline evaluator and stdlib. |
</threat_model>

<verification>
Run from repository root; inherit these already-working commands exactly:
- uv run --no-sync python -X utf8 scripts/check_low_line.py
- uv run --no-sync python -X utf8 scripts/check_kl_export.py
- uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only
- uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only
- git diff --check

All four existing checker commands exited 0 during planning at HEAD 035b30800426592eac4b193e8194f435a8e50ce0. The full KL checker exceeds a 60-second focused check; it is compatibility verification, not the per-task feedback loop. The new focused command must fail on the unmodified routing/color behavior before implementation.

Before editing and after verification inspect fresh git status/diff. At planning time the pre-existing changes were .gsd/dispatch-isolation-sentinel.json and untracked screenshots/5.png; neither belongs to this task. Do not revert, stage or touch them. Preserve unrelated concurrent changes and halt rather than overwrite an unexpected edit to the four target files. No git add/commit/push, STATE/ROADMAP updates, deployment or native host calls.
</verification>

<source_audit>
| SOURCE | ID | Item | Coverage |
|---|---|---|---|
| GOAL | quick brief | Actual minimum-X -> literal first-ray CCW -> maximum-X yellow low-line | Tasks 1–2 |
| REQ | QUICK-261030-inx | Local quick-task identifier; no milestone requirement is assigned to this repair | Tasks 1–2; no milestone acceptance changes |
| RESEARCH | source discovery | Reuse existing tolerance noder/evaluator; DAP exact noder and closure are incompatible; startup load order must remain valid | Task 1 and layout verification |
| CONTEXT | D-01 | Actual extrema, deterministic start/initial ray, any first reached max-X node | Tasks 1–2 |
| CONTEXT | D-02 | First eligible reverse-ray CCW at every junction, including leftward branches | Tasks 1–2 |
| CONTEXT | D-03 | New entity ACI 2 without input/layer recoloring | Tasks 1–2 |
| CONTEXT | D-04 | Preserve selection/station/space/source boundaries and unrelated DAP/K95/K98 | Tasks 1–2 and compatibility verification |
| CONTEXT | D-05 | Fail closed; retain gap policy; offline-only/no deployment | Tasks 1–2 |

No standalone quick CONTEXT/RESEARCH or ROADMAP phase exists; the supplied brief and authoritative source discovery supply those rows. No deferred feature is implemented. Level-0 discovery is sufficient: existing offline Lisp/helpers, no external dependency or new integration. Task 2 depends on Task 1 inside this single sequential Wave-1 plan. Calibration factor=1, sample_count=0, confidence=low.

Active plan:pre contributions were applied with their configured behavior. The API-coverage detector examined this plan and returned detected=false with no signals: no coverage checkpoint applies. The assumption-delta query for 261030-inx returned skipped=true, reason=phase_unresolved; that is not a negative finding, and its advisory checkpoint is skipped. Schema-push detection has no matching ORM/schema path among these four files, so no schema-push task applies. Security uses the configured ASVS1/high threshold above. Do not create extra coverage/research/report artifacts for these detector-negative/phase-unresolved quick-scope results.
</source_audit>

<success_criteria>
The regression demonstrates the specified leftmost/literal-CCW/max-X/yellow behavior and refusal instead of alternative routing or copied source output. All applicable offline checks pass without edits to common evaluator, DAP/K95/K98 or selection/persistence infrastructure. Only the authorized low-line/checker implementation changes are made; native UAT remains pending without blocking offline completion.
</success_criteria>

<output>
Return changed files and exact RED/GREEN/compatibility results to the quick-task orchestrator. Do not create additional report files, update STATE/ROADMAP, deploy, or stage/commit/push. Native acceptance is pending, not inferred from offline PASS.
</output>
