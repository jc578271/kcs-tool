---
phase: quick-261030-ovt-autolisp-mo-rong-bien-k98
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/functions/k98-side.lsp
  - autolisp/actions/bienk98.lsp
  - autolisp/screens/pld.lsp
  - autolisp/hoang_566.dcl
  - scripts/check_kl_export.py
autonomous: true
requirements:
  - QUICK-261030-OVT
estimate:
  tokens: 24000
  raw_tokens: 24000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "H566 > Vẽ hình has a separate Mở rộng biên K98 button; the existing mở rộng đáy k98 button retains its behavior."
    - "Each eligible open K98 source profile contributes two independent NEW open polylines coincident with its two complete side chains, without copying the connecting floor."
    - "Only the higher endpoint of each copy is selected for EXTEND along its upward terminal tangent; its lower endpoint and intermediate bends remain unchanged."
    - "The existing K98 layer selection, captured zone, persisted station registrations and positive station radius scope the new operation; no new distance setting is invented."
    - "Sources, their layers, pre-existing outputs, role classification and CPDG/K98 boundary, DAP/K95 and low-line calculations remain unchanged."
    - "Verification is headless only; there is no host deployment or git commit, and manual native UAT remains pending."
  artifacts:
    - path: autolisp/functions/k98-side.lsp
      provides: "Source-preserving extraction of the two complete K98 side chains"
    - path: autolisp/actions/bienk98.lsp
      provides: "Explicit bottom/side extension entry points sharing the existing guarded lifecycle"
    - path: autolisp/screens/pld.lsp
      provides: "New button callback, allowlist entry and direct operation dispatch"
    - path: autolisp/hoang_566.dcl
      provides: "Separate side-extension button beside the existing bottom-extension button"
    - path: scripts/check_kl_export.py
      provides: "One focused parsed-AutoLISP side-extension case and preserved existing regression assertions"
  key_links:
    - from: autolisp/hoang_566.dcl
      to: autolisp/screens/pld.lsp
      via: "op_morongbienk98 -> gui-request pld/morongbienk98/op -> gui-op"
    - from: autolisp/screens/pld.lsp
      to: autolisp/actions/bienk98.lsp
      via: "h566-op-morongbienk98 -> kb-extend-run with explicit sides mode"
    - from: autolisp/actions/bienk98.lsp
      to: autolisp/functions/k98-side.lsp
      via: "Registered, captured K98 records -> side chains -> copy specifications -> upper-end-only EXTEND tokens"
---

<objective>
Add the requested K98 side-extension button using the existing bottom-extension machinery, not a second drawing/boundary engine.

QUICK-261030-OVT is a task-local requirement derived from the user's request, not a new milestone requirement. Deliver two separate side overlays per eligible K98 source profile, preserving the originals and extending only upward.

Execution is sequential and repo-only. No agents, new dependencies, host operations/deployment, git add/commit/push, branch switches or global configuration changes. Offline PASS is not native acceptance; manual native UAT remains pending.
</objective>

<execution_context>
The orchestrator already initialized this GSD quick workflow. Implement only the five listed files, then return the outcome directly. Do not update ROADMAP, STATE or unrelated documentation as part of these tasks.
</execution_context>

<context>
@.claude/CLAUDE.md
@docs/autolisp.md
@autolisp/functions/k98-side.lsp
@autolisp/actions/bienk98.lsp
@autolisp/screens/pld.lsp
@autolisp/hoang_566.dcl

Read the named helpers and test regions below, not the entire large harness. Discovery level 0: existing AutoLISP/native command patterns and the installed parsed-Lisp harness suffice; no external integration or installation is introduced.

Live-code grounding:
- `autolisp/hoang_566.dcl:244-249` exposes `op_bienk98` as `mở rộng đáy k98`. `autolisp/screens/pld.lsp:3-16,30-76` queues the request, allowlists the operation, captures once, dispatches directly and clears transient flags. `autolisp/screens/main.lsp:167-183` persists settings before dispatching.
- `autolisp/inputs/region.lsp:10-57` supplies authoritative captured membership and view restoration. `autolisp/functions/bocat-records.lsp:130-155` intersects source reads with that membership and visibility; no source selection may widen after capture.
- `autolisp/actions/bienk98.lsp:135-166` uses `cp-reg-dongs`, station circles, `kb-out-sides` and `kb-bottom`. `autolisp/functions/k98-side.lsp:119-153` does NOT extract two side chains: it chooses one outward floor end for each LDXKC object.
- `autolisp/functions/station-roles.lsp:94-103,145-251` classifies whole source objects by horizontal gap to calibrated TK X, not by layer spelling. More than two objects selects the two farthest as LDXKC; two zero-gap objects are TC; mixed/ambiguous populations refuse. Leave this rule unchanged. `autolisp/functions/k98-layers.lsp:97-173` supplies nearest registered-station buckets and refuses tied ownership.
- The actual source is an open ordered polyline, not the closed `566_K98_*` result polygon. `scripts/check_kl_export.py:3371-3407` has upright open-U profiles; `:9353-9386` also has inverted profiles. Both have a connecting floor run and two side chains. Storage direction is not an upward direction.
- `kb-floors`, `kb-src-segs`, `kb-inpt` live in `autolisp/functions/k98-side.lsp`; `kg-chain` is in `autolisp/functions/kg-chain.lsp:26-38`; `tb-poly-data`, `tb-cur-ed`, `tb-h566-lay` are in `autolisp/functions/trim-select.lsp:113-144,206-221`. Output convention is NEW open LWPOLYLINE on `H566_` plus source layer, current entity color, unchanged current layer.
- `autolisp/actions/bienk98.lsp:179-229` owns one undo group, uses standard `TRIMEXTENDMODE=0`, transforms WCS pick points to UCS and sends one complete EXTEND stream. There is NO configurable extension length: `*CPDG-RAD*` scopes station candidates, not extension length; `kb-inpt`'s 0.5/25% is a pick inset, not a length to extend. Keep the existing native boundary-selection behavior and caller's EDGEMODE, rather than inventing a cap or distance.
- `scripts/check_kl_export.py` already provides `Drawing`, `drawing_host`, `load_source`, `without_defun`, `run_body`, `bo_site`, `bo_host`, GUI callback tests at `case_gui_routing`, and an EXTEND intersection model currently nested in `main` (`native_cmd`/`extend_cmd`, approximately 9422-9560). Reuse the bounded evaluator and that host model; do not implement the production geometry in Python.

Geometry contract: for EACH eligible selected open K98 profile, the two sides are the ordered source chains before and after its uniquely identified contiguous interior floor run. They are not the two LDXKC objects, a bounding rectangle, the two extreme individual segments, or a computed closed K98 outline. Copy every bend in each side, exclude the connecting floor, orient each side from its lower endpoint to its higher endpoint, and select only the higher endpoint for continuation along the last source segment with positive WCS Y. This applies to TC and LDXKC sources alike; the new operation does not need to reclassify roles. An ambiguous split or an endpoint without an upward continuation must refuse explicitly, not guess.
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Wire the separate K98 side-extension button through real geometry and the existing output lifecycle</name>
  <files>autolisp/functions/k98-side.lsp, autolisp/actions/bienk98.lsp, autolisp/screens/pld.lsp, autolisp/hoang_566.dcl, scripts/check_kl_export.py</files>
  <behavior>
    - One focused `K98SideExtensionTests` case drives actual parsed production Lisp from the new GUI request to the newly created entities and EXTEND stream, stubbing only host edges.
    - A registered four-profile station produces two independent open side copies per eligible source, including TC profiles. A side with an intermediate bend retains that bend. Upright/inverted source profiles and reversed storage order still select their higher endpoints.
    - Against a declared synthetic upper crossing, the bounded EXTEND response moves only each copy's upper endpoint along its terminal segment. Lower endpoints, intermediate vertices, all source entities and pre-existing outputs remain identical.
    - The original bottom route still produces exactly its two outward LDXKC floor copies with its existing pick tokens and undo behavior.
  </behavior>
  <action>
Start with the failing focused case in `scripts/check_kl_export.py`, exposed through a single `unittest.TestCase` named `K98SideExtensionTests`. The focused command below currently fails because this class does not exist; demonstrate a behavioral RED for missing side routing/output before implementing production changes. Reuse `bo_site`/`drawing_host` or `bo_host`, persisted registration creation and the existing evaluator. Hoist the existing nested `native_cmd`/`extend_cmd` host model to module scope if needed so both old and new cases use the same model; do not copy it or create another harness. Keep expected side coordinates and upper intersections explicit in the fixture, independent of the production extractor. Include one bent side and an inverted or reversed source so an endpoint-only or storage-direction implementation fails.

Add a small `kb-side-chains` helper in `autolisp/functions/k98-side.lsp`. Use ordered `kb-src-segs`, existing `kb-floors` and `kg-chain` to locate the actual contiguous INTERIOR floor run and return the complete chains on its two sides. Require both chains to be nonempty, connected and reproducible from the actual open straight source. Normalize endpoint order by Y, not source enumeration; the outward terminal vector at the higher end must have strictly positive Y. Keep the existing floor tolerance; do not introduce a snap/join tolerance, bounding-box sides or synthetic connecting geometry. Validate the source plane and preserve representable elevation in output metadata; refuse curved/fitted/extruded or otherwise unrepresentable geometry rather than flattening it. Do not alter existing geometry readers or bottom helpers.

In `autolisp/actions/bienk98.lsp`, extract the EXISTING command body into `kb-extend-run` with an explicit bottom/sides mode. Keep `h566-op-bienk98` as its no-argument bottom entry and add private `h566-op-morongbienk98` as its no-argument sides entry. This is reuse for two real operations, not a new framework or persistent flag. Preserve the old bottom branch, selected K98 list, registration/circle gather, wildcard checks, guarded undo and busy-host error handling. Change only specification creation and operation labels by mode. New-side specifications use `cp-k98-buckets` with the real registration rows; verify each source's known drawing space matches its owning registration via `cp-reg-same-space`. Process both chains of each eligible profile without the LDXKC-only `kb-out-sides` filter or a new role rule. Prepare and validate the complete new-side specification list before creating entities, so an ambiguous required profile cannot leave a partial batch.

Use the existing NEW-polyline output convention, current color, `kb-inpt` and WCS-to-UCS transformation. Each new-side specification contains a full point chain and exactly one upper/adjacent pick pair. Only proven newly created ENAMEs may appear in EXTEND target tokens. Retain one complete standard-mode EXTEND stream and one owned undo group; do not add fixed extension lengths, reuse radius as length, change EDGEMODE, or touch the sources. Preserve and restore OSMODE/CMDECHO/TRIMEXTENDMODE and the existing transient GUI flags on normal/error paths. For side mode, preflight an existing destination layer without unlocking, thawing or recoloring it, and read back new outputs to check open status, expected output layer/plane, unchanged base/bends and nonnegative upward continuation. Failure may clean only outputs proven new to this run; never delete or repair sources or old outputs. A command that cannot confirm extension must report that honestly; a missing upper target must not cause a fabricated length or moved base.

Add DCL button `op_morongbienk98` with label `Mở rộng biên K98` next to the existing bottom button. Add its literal `gui-request` callback, allowlist membership and direct `h566-op-morongbienk98` dispatch in `autolisp/screens/pld.lsp`; reuse `gui-op`'s capture/cleanup, not a new window picker. Keep H566 the only public command and keep the manifest unchanged by placing functions in the already-loaded files. Preserve one UTF-8 BOM and CRLF in changed LSP/DCL files.

Update the existing harness loading/body-inspection sites affected by extracting the worker: inspect the real shared worker/error handler, separately assert both wrapper modes, and retain the original bottom assertions rather than weakening them. Register new helpers and the shared worker in the existing helper/global-defun mechanism where shared refusal state requires it; never replace the worker or extractor with Python geometry. Extend `case_gui_routing`'s operation tuple to cover the new callback, queued request, direct dispatch and H566 dialog loop.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests</automated>
  </verify>
  <done>The new button reaches actual parsed Lisp, creates two complete side copies per eligible profile, selects only their upper ends and preserves the original bottom behavior. The focused RED becomes GREEN with explicit geometry/source-unchanged assertions; no production file outside the five-file scope changes.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Pin refusal/source-safety guards and run the affected offline regressions</name>
  <files>scripts/check_kl_export.py</files>
  <behavior>
    - The same focused case includes meaningful subcases for missing/nonpositive radius or registration, ambiguous side extraction, and uncaptured/wrong-space/out-of-circle sources; no invalid source is copied and preflight refusal creates no geometry.
    - Unknown/cancelled/empty GUI capture never invokes the new endpoint; only that endpoint runs for its button and shared GUI flags unwind.
    - Source and old-output snapshots, source layer state, settings, current layer/color, and base vertices are unchanged; only newly created objects are EXTEND targets or cleanup candidates.
  </behavior>
  <action>
Extend the SAME focused side-extension case only for guards that would expose a real regression: retain an unselected same-layer source, a source in another drawing space or outside the owning circle, and an old H566 output as protected sentinels. Assert exact before/after source geometry, layers and old-output data, not just an empty setter log. Include a missing registration/radius refusal and a source with no uniquely separable two sides or no upward terminal direction, and require named refusal before new geometry. Check that an unsuccessful/no-target host response never moves a base or reports an unverified completed extension. Exercise failed new-entity/readback ownership only with the existing host facilities; no new cleanup subsystem.

Reuse `case_gui_routing`'s real callback/request/dialog-loop and cancellation/error checks for the added key. Keep the historical main/export measurement fixture and all existing CPDG, K98 classification, bottom extension, DAP/K95, low-line, captured-zone and off-screen selection assertions. Adjust extraction-sensitive worker references explicitly, never delete or relax their behavioral oracles. Run the four existing commands in overall verification plus the focused case; distinguish a pre-existing failure from a change-induced failure and report either without widening edit scope. Preserve harness encoding/layout checks and run `git diff --check`. Do not stage, commit, deploy or run a host to obtain a PASS.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests && uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only && uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only && git diff --check</automated>
  </verify>
  <done>The focused case proves negative/source-unchanged and upward-only contracts, GUI routing includes the new operation, and affected existing checks are run with their results reported accurately. No unrelated files or host resources are changed; no git commit exists for this task.</done>
</task>

</tasks>

<threat_model>
ASVS level 1; high/critical unmitigated findings block completion.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Captured selection/registration -> source records | A matching layer name or XY box is not authorization to consume another station or drawing space. |
| Read-only source geometry -> writable copies/native EXTEND | Source ENAMEs, layers and old results must never become edit/cleanup targets. |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261030-ovt-01 | Tampering | kb-extend-run output/cleanup | high | mitigate | Task 1 targets only acknowledged NEW ENAMEs, preserves base/bends, validates readback and retains owned-undo/busy-host guards; Task 2 snapshots sources and old outputs. |
| T-261030-ovt-02 | Spoofing | Source station/space membership | medium | mitigate | Reuse captured `bc-records`, registered rows and nearest-circle buckets, require known matching drawing space, refuse ambiguity; sentinel assertions in Task 2. |
| T-261030-ovt-03 | Tampering | Side-chain interpretation | medium | mitigate | Split actual ordered source chains around one interior floor run; reject ambiguous/nonrepresentable geometry and non-upward continuation; bent/reversed-source coordinate oracles in Task 1. |
| T-261030-ovt-SC | Tampering | Package installation | high | mitigate | No installation or dependency changes allowed; use the existing harness and installed runtime only. |
</threat_model>

<verification>
Run from the repository root, using the existing documented commands unchanged:

- `uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests`
- `uv run --no-sync python -X utf8 scripts/check_kl_export.py`
- `uv run --no-sync python -X utf8 scripts/check_low_line.py`
- `uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only`
- `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only`
- `git diff --check`

Planning baseline on the live tree: all four existing commands above PASS (full KL/K98/bottom/DAP checks, low-line, focused GUI routing and layout; combined exit 0). The focused class command fails with `AttributeError: module 'scripts.check_kl_export' has no attribute 'K98SideExtensionTests'` before implementation. These are offline baselines only. `git diff --check` intentionally checks the uncommitted tree: this workflow forbids commits, so a commit-range comparison is not the intended check.

<human-check>Manual native UAT PENDING and outside this execution. After a separate explicit user approval, on a disposable drawing copy, verify the two separate side overlays follow all bends, preserve the lower ends, extend toward upper boundaries, leave originals/old results untouched and undo together; verify the old bottom button still behaves as before. This session must not open/read a DWG, drive AutoCAD/GUI/COM/MCP/Excel, deploy files or auto-approve a checkpoint.</human-check>
</verification>

<source_audit>
| SOURCE | ID | Item | Coverage |
|--------|----|------|----------|
| GOAL | User quick request | Separate K98 side-extension button, side overlays then upward EXTEND | Task 1 |
| REQ | QUICK-261030-OVT | Two complete independent NEW open side chains, preserve bases/sources and old bottom behavior | Tasks 1-2 |
| RESEARCH | Not supplied | No RESEARCH artifact; level-0 live code grounding and existing harness replace external discovery | Named helpers/test regions above, Tasks 1-2 |
| CONTEXT | Orchestrator constraints | Shared settings/capture/registration, no role/boundary/DAP/K95/low-line changes, no host/commit/dependencies, manual native UAT pending | Tasks 1-2 and verification |

No roadmap-phase requirement or CONTEXT decision artifact was supplied for this quick task; none is invented or reassigned. No requested item is deferred. Host/native acceptance is explicitly excluded by the supplied execution scope, not claimed as completed.
</source_audit>

<success_criteria>
The five-file change adds the requested independent button and full side-chain overlays without altering the protected calculations or original geometry. One focused runnable parsed-AutoLISP regression, real GUI routing and the affected existing regression commands provide offline evidence. Any failure is reported, not bypassed. No git commits or host deployment; native UAT remains manual and pending.
</success_criteria>

<output>
Return a concise implementation/test result, changed-file list and any exact failing command. State explicitly: no git commits; no deployment; offline evidence only; manual native UAT pending. Do not create unrelated report files.
</output>
