---
phase: quick-261021-ucw
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_low_line.py
  - .planning/STATE.md
  - .planning/quick/261021-ucw-autolisp-low-line-joining-left-to-right-/261021-ucw-SUMMARY.md
autonomous: true
requirements:
  - QUICK-261021-ucw
estimate:
  tokens: 22000
  raw_tokens: 22000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "At each junction, the first eligible outgoing branch encountered counterclockwise from incoming heading plus pi is selected, not the first branch from the forward heading."
    - "Traversal retains its existing left-start and rightward-availability rules, while vertical and left-only continuations remain possible as before."
    - "The incoming edge and already-visited nodes cannot be retraced; disconnected components, splitting, tolerance, and result/source-ID shapes remain unchanged."
    - "A runnable offline regression evaluates the production Lisp defuns, including tb-low-paths through tb-walk and tb-best, without invoking a CAD host or reading a DWG."
    - "Existing source-preservation, output-layer and UNDO behavior remain untouched, and native host UAT is explicitly pending human verification."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "Incoming-direction-aware CCW junction selection in the existing low-line traversal"
      contains: "(defun tb-best "
    - path: scripts/check_low_line.py
      provides: "Focused assert-based execution of real low-line Lisp defuns using the existing bounded evaluator"
      contains: "tb-low-paths"
  key_links:
    - from: autolisp/hoang_566.lsp
      to: autolisp/hoang_566.lsp
      via: "c:DANHCAP calls tb-low-paths, which calls tb-walk; tb-walk passes its actual incoming direction to tb-best"
      pattern: "tb-best cands"
    - from: scripts/check_low_line.py
      to: scripts/check_kl_export.py
      via: "Reuse load_source, drawing_host and ev to execute source-extracted defuns, not a Python traversal model"
      pattern: "check_kl_export"
---

<objective>
Change only the AutoLISP “Nối nét thấp” junction-selection rule: sweep CCW from the reverse of the actual incoming direction and take the first eligible outgoing branch, per D-01. Preserve the established left-to-right traversal semantics and drawing protections per D-02–D-04.

Output: a narrow Lisp change, one focused offline checker reusing the existing evaluator, and accurate quick-task/state records. This is one sequential quick plan, not a rewrite or a new milestone phase.
</objective>

<execution_context>
Execute through the current GSD quick workflow, sequentially on branch v1.4 with USE_WORKTREES=false and ISOLATION=none. All commands below assume the checkout root. No host operation, dependency installation, configuration change, ROADMAP update, or additional research/checker/verifier phase is authorized. Leave the pre-existing dispatch-isolation-sentinel modification alone. This plan grants no additional commit/push authorization; follow the invoking user's explicit instructions.
</execution_context>

<context>
@.claude/CLAUDE.md
@.planning/STATE.md
@autolisp/hoang_566.lsp
@scripts/check_kl_export.py
@scripts/check_cpdg_boundary.py

Locked request decisions, named here for traceability (there is no quick CONTEXT.md):
- D-01: At a junction the reference ray points BACK along the incoming stroke, incoming heading + pi. Choose the first eligible outgoing branch encountered CCW. The earlier forward-heading wording is superseded.
- D-02: Keep overall left-to-right behavior, determined from the current implementation rather than a newly invented monotonic-X restriction.
- D-03: Exclude the incoming/backtracking edge using the existing traversal semantics.
- D-04: Narrow logic change, no new dependencies or speculative abstractions; no AutoCAD/COM/GUI/MCP host operation or source-DWG access; host UAT remains manual and source protections remain intact.

Live observations at HEAD 67a8002, not edit authority inferred from STATE history:
- GUI callback op_danhcap -> gui-request -> c:H566 dispatch -> gui-op("danhcap") -> c:DANHCAP. Direct DANHCAP reaches the same core.
- c:DANHCAP (about lines 1406–1576) collects tb-open-pts and calls tb-low-paths at line 1522. It draws new open polylines with tb-red-poly, preserves sources, wraps changes in UNDO, and does not save a drawing.
- tb-low-paths (1232–1298) splits endpoint touches and interior crossings, builds a graph, selects a start via tb-start, and invokes tb-walk once per connected component. Preserve its return shape: ((point-list source-id-list) ...).
- tb-walk (1195–1227) is the ONLY production caller of tb-best. It already excludes used edge indices via skip and excludes candidate destinations in seen. It currently passes no incoming heading.
- tb-best (1118–1137) currently detects any candidate with dx > 1e-4 and, only then, removes candidates with dx < -1e-4. Verticals remain eligible. It ranks the remaining candidates using tb-low-p -> tb-probe. Those helpers have no other callers. tb-start favors the leftmost free end, otherwise the leftmost node, with its existing Y tie-break.
- Other tb-low-paths callers are the six tb-low-demo examples and its guarded load-time invocation. Do not confuse unused older welding helpers with this active flow.
- scripts/check_kl_export.py provides load_source(), drawing_host(), ev.read_form()/ev.invoke(), and native-primitive stubs. Its DANHCAP persistence check at about lines 2717–2749 replaces tb-low-paths with nil, so it does NOT currently verify the requested routing. scripts/check_cpdg_boundary.py supplies the shared bounded reader/evaluator, not a native AutoLISP runtime.

Observed verification baseline:
- uv run --no-sync python -X utf8 scripts/check_kl_export.py: PASS, offline only.
- uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py: pre-existing FAIL, “missing defuns: cp-gui-seed, cp-gui-rows”. Do not repair that unrelated checker or claim it passed.
- An in-memory probe loaded the real low-line defuns into drawing_host, added only native last support, and ran all six tb-low-demo examples without failure messages.
- That probe also exercised this discriminating connected path: main (-4,0)->(-4,4)->(2,4)->(2,2)->(0,2), upper (0,2)->(-1,3), lower (0,2)->(-1,1), all Z=0 and tol=0.05. Current Lisp ends at (-1,1). Correct reverse-ray CCW routing must end at (-1,3): arrival is westward, reverse ray is eastward, and NW is encountered before SW. A sweep from the forward ray also chooses the wrong lower branch. This fixture uses an already-supported left-only continuation; it adds no new eligibility rule.
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Prove reverse-ray CCW selection through the real low-line flow</name>
  <files>autolisp/hoang_566.lsp, scripts/check_low_line.py</files>
  <read_first>
    Before ANY edit, search all callers/references of tb-best, tb-low-p, tb-probe, tb-walk, tb-low-paths, tb-low-demo, c:DANHCAP and gui-op across autolisp, scripts and tests. Confirm the call graph above and inspect the actual function bodies. Read the relevant source ranges once: autolisp/hoang_566.lsp around 340–354, 530–535, 630–685, 1009–1368, 1406–1576 and 3483–3517; scripts/check_kl_export.py around 62–125, 214–216, 507–597, 628–698 and 2717–2749; scripts/check_cpdg_boundary.py around 19–321. Check branch/status and preserve unrelated changes. Halt for an unexpected caller that changes the contract rather than widening scope silently.
  </read_first>
  <behavior>
    - Per D-01, the connected west-arrival fixture above returns one path ending at (-1,3), with upper included and lower excluded from selected source IDs. Capture RED against the current Lisp before changing it.
    - Per D-01/D-03, an eastward arrival with downward, straight-right and upward branches chooses downward from the reverse westward ray, never the incoming edge. This distinguishes CCW from a forward-ray or clockwise sweep.
    - Per D-02, the same existing leftmost start, rightward-availability filter and vertical eligibility are used; output shape and selected-source bookkeeping do not change.
  </behavior>
  <action>
    Create scripts/check_low_line.py as a small stdlib assert-based executable checker, using scripts/check_kl_export.py's load_source, drawing_host(Drawing()) and ev to read and evaluate the actual production defuns. Load the low-line dependency closure into that host's helper dictionary: tb-hit-p, tb-cross, tb-param, tb-xing, tb-uniq-num, tb-node-at, tb-add-node, tb-out, tb-probe, tb-low-p, tb-best, tb-index-live, tb-comp, tb-start, tb-walk, tb-low-paths, tb-low-has and tb-low-demo; reuse tb-v-, tb-dot, tb-len and tb-at already loaded there. Add missing native primitives locally in this checker, not to the shared evaluator: last returns the final item or nil; angle computes the XY heading of its two supplied points in [0, 2*pi), using math.atan2 and normalization. Keep production traversal and branch ranking in Lisp, never mirror them in Python. Do not evaluate the Lisp file's top-level forms or invoke a native command. Make assertions raise/nonzero on failure, with case names and actual paths. Start with the discriminating fixture and confirm RED for the intended wrong endpoint, not an unsupported evaluator primitive.

    Implement D-01 at the existing tb-best/tb-walk seam. Change tb-best to accept cands, incoming direction vector and tol; update its sole production call in tb-walk. Initialize a per-walk incoming vector to +X, which gives a reverse -X ray at the start without changing tb-start. After selecting an edge, carry its actual ph-to-pt XY vector into the next junction; do not derive direction from original entity vertex ordering or from a world-X constant at every junction. For each eligible candidate use native angle on XY vectors, calculate the normalized CCW sweep (outgoing heading - (incoming heading + pi)) modulo 2*pi, and select the smallest sweep. Use bounded add/subtract normalization; zero sweep is valid. Keep tb-low-p only as the existing deterministic fallback when sweeps are equal, not as the primary ranking. Do not add a configuration option or a second traversal implementation.

    Per D-02, retain tb-best's existing dx > 1e-4 / dx < -1e-4 rightward-availability filtering unchanged, including vertical candidates and left-only continuation. Per D-03 retain skip, seen, component consumption, graph splitting, tolerance checks and ID aggregation unchanged. Update the now-inaccurate junction-rule comments at the file header, tb-best, tb-low-paths and the DANHCAP fuzz comment; preserve the truthful source/UNDO comments and the tb-low-p tie-break explanation. Per D-04 do not change entity selection, output creation, layer/color choice, fallback output handling, undo/error handling, GUI/DCL or persistence logic. Preserve the Lisp file's single UTF-8 BOM and CRLF bytes when editing; the existing load_source check enforces both. Run the new checker GREEN through tb-low-paths, not just a direct comparator call.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_low_line.py</automated>
  </verify>
  <done>The focused checker fails on the original source for the incorrect west-arrival branch, then passes against the modified production Lisp. Both entry paths still reach the same core, and the diff changes only junction selection, incoming-direction propagation, related comments and the focused checker.</done>
</task>

<task type="auto">
  <name>Task 2: Pin traversal edge cases and record the offline/manual boundary</name>
  <files>scripts/check_low_line.py, .planning/STATE.md, .planning/quick/261021-ucw-autolisp-low-line-joining-left-to-right-/261021-ucw-SUMMARY.md</files>
  <behavior>
    - Reverse-ray angular ordering works for oblique arrivals and wraparound across 0/2*pi; no negative sweep wins accidentally. For incoming NW (-1,1), eligible east (1,0) beats south (0,-1): reverse SE to east is 45 degrees, versus 315 degrees to south.
    - Existing six tb-low-demo cases remain valid: lower fork, mid-edge tee, reversed plain join, stepped path versus long chord, left-return branch suppressed when a right branch exists, and a lone line.
    - Non-degenerate item permutations and reversed input point-list directions produce the same geometric path. A true equal-angle tie remains deterministic under the existing tie-break for fixed edge records.
    - Empty/zero-length input, disconnected groups, tolerance-near versus wider gaps, and a loop terminate with the established result shape; the walk does not retrace a seen node. Direction resets for each component.
  </behavior>
  <action>
    Extend scripts/check_low_line.py with the focused cases above, using real source-extracted tb-low-paths/tb-walk calls for path behavior and real tb-best calls for exact angle/tie cases. Assert actual selected vertices and IDs, not just a truthy result. Explicit expected coordinates/rays are the oracle; do not write a Python graph walker or selector. Invoke the real tb-low-demo and assert that its captured output contains no failure messages, since those examples print on failure rather than reliably returning false. Keep the helper-stub limitations visible in the final PASS output. Do not modify the existing DANHCAP persistence test to masquerade as geometry coverage.

    Run the focused command, the existing passing KL checker, and git diff --check 67a8002 -- autolisp/hoang_566.lsp scripts/check_low_line.py. Preserve the known unrelated check_cpdg_boundary baseline failure in the execution summary; it is not a required green gate for this narrow change and may not be silently suppressed, marked passed, or repaired in this task. If the passing KL checker regresses because of this change, fix only the in-scope cause before completion.

    Per D-04, write the quick SUMMARY with the actual RED/GREEN evidence, commands/results, caller search, changed files, unchanged source/UNDO/output protections, and host_uat=human_needed. Update only the applicable quick-task/last-activity portions of .planning/STATE.md with the same honest status; preserve unrelated milestones, blockers and prior records. Do not change .planning/ROADMAP.md. Native host verification is not executed here and is never auto-approved; do not infer acceptance from bounded evaluation. Do not read, export, edit or save any DWG.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_low_line.py && uv run --no-sync python -X utf8 scripts/check_kl_export.py && git diff --check 67a8002 -- autolisp/hoang_566.lsp scripts/check_low_line.py</automated>
    <human-check>Pending manual UAT only: after fresh explicit human approval, the user may load the Lisp into a disposable drawing/copy they opened themselves and exercise DANHCAP directly and H566 “Nối nét thấp”. Check eastward, oblique and westward-arrival junctions against the reverse-ray CCW rule; verify original entities remain, new output uses the existing H566_ layer convention, and one U undoes the generated group. Do not save over a source. This plan does not authorize an agent to perform these host actions or record them as accepted.</human-check>
  </verify>
  <done>The focused real-defun regression and existing KL checker pass, diff whitespace checks pass, the pre-existing CPDG checker failure is disclosed, and quick artifacts/STATE agree that offline checks passed while native host UAT remains human_needed.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Selected source vertices -> graph traversal | Branch geometry can contain crossings, short segments, loops and tolerance joins; selection must not introduce retracing or nontermination. |
| Traversal result -> existing drawing command | Preserve source entities and existing new-output/UNDO handling; automated work must not touch a drawing host or DWG. |
| Offline evaluation -> acceptance claim | A bounded evaluator checks production defuns but cannot certify native host geometry, GUI or UNDO restoration. |

ASVS level 1; high/critical threats block completion. No new install or external-service integration is planned.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261021-ucw-01 | Tampering | Source entities and output command | high | mitigate | Task 1 confines production changes to tb-best/tb-walk and related comments, preserving c:DANHCAP source retention and UNDO/output logic; D-04 forbids all host/DWG operations. |
| T-261021-ucw-02 | Denial of service | tb-walk on cyclic/degenerate graphs | medium | mitigate | Preserve skip/seen, zero-length filtering and component consumption; Task 2 executes loop/degenerate regressions through real defuns under the existing evaluator loop bound. |
| T-261021-ucw-03 | Repudiation | Offline test/UAT reporting | medium | mitigate | Task 2 records actual source-executed assertions and known baseline failures, with human_needed for native UAT and no fabricated approvals. |
| T-261021-ucw-SC | Tampering | Package installation | high | mitigate | No install tasks or dependency/lockfile edits; run the installed environment with uv --no-sync. Any installation need is outside this plan and requires the legitimacy/approval workflow first. |
</threat_model>

<source_audit>
| Source | ID | Required outcome/constraint | Coverage |
|--------|----|-----------------------------|----------|
| GOAL | quick request | Change low-line routing to reverse-incoming CCW first eligible branch | Task 1 tracer; Task 2 edge cases |
| GOAL | ROADMAP | No milestone phase assigned to this quick task; ROADMAP remains unchanged | Execution scope; Task 2 |
| REQ | QUICK-261021-ucw | Local quick-task tracking ID for the corrected request, not a newly invented milestone requirement | Both tasks |
| RESEARCH | live discovery | Existing tb-best filter, sole caller, graph semantics, reusable runnable evaluator, BOM/CRLF, and stale CPDG baseline | Both tasks; no separate RESEARCH artifact or new library is needed |
| CONTEXT | D-01 | Reverse ray plus CCW angular ordering, not forward ray or world-height ranking | Task 1; Task 2 oblique/wrap tests |
| CONTEXT | D-02 | Retain observed left-start/rightward-availability behavior without adding monotonic-X restrictions | Task 1; Task 2 vertical/left-only/demo coverage |
| CONTEXT | D-03 | Existing used-edge/seen-node backtracking exclusion | Both tasks |
| CONTEXT | D-04 | Narrow scope, no dependencies/host/DWG operation, preserved protections and manual UAT | Both tasks; threat model; pending human-check |

No CONTEXT.md, RESEARCH.md, phase requirement assignment or deferred feature list exists for this quick directory. Scope is the corrected request and the live observations above, not unrelated historical STATE work.
</source_audit>

<verification>
Required green commands, from checkout root:
1. uv run --no-sync python -X utf8 scripts/check_low_line.py
2. uv run --no-sync python -X utf8 scripts/check_kl_export.py
3. git diff --check 67a8002 -- autolisp/hoang_566.lsp scripts/check_low_line.py

The first checker is created by Task 1; the second command was verified passing during planning. The separate scripts/check_cpdg_boundary.py failure is pre-existing and must remain disclosed. Native host UAT stays pending.
</verification>

<success_criteria>
- Junction choice uses normalized CCW angle from the reverse incoming ray, including an actual path where old height-ranking and the superseded forward-ray interpretation both select the wrong branch.
- Existing eligibility, splitting, component traversal, tolerance, IDs and drawing protections are preserved.
- Focused production-Lisp execution and the existing runnable KL harness pass without host access or installs.
- Quick summary and STATE reflect actual evidence and manual UAT status; ROADMAP and unrelated working-tree changes remain untouched.
</success_criteria>

<output>
At execution completion create .planning/quick/261021-ucw-autolisp-low-line-joining-left-to-right-/261021-ucw-SUMMARY.md and narrowly update .planning/STATE.md. Record host UAT as human_needed unless the human supplies fresh verification evidence. The planner writes only this PLAN.md and makes no implementation changes or commits.
</output>
