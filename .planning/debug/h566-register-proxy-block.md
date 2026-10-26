---
status: abandoned
trigger: "đã tính được, khoảng cách và cao độ, nhưng có lỗi khi đăng ký lý trình"
created: 2026-10-26
updated: 2026-10-26
---

## User supersedes label-placement work — 2026-10-26

The user explicitly stopped the label-placement investigation and requested removing the H566 text label, replacing it with a circle at the registered center using the already-entered radius, on exact layer `H566_vongtron` separate from the endpoint dots. Overlap is explicitly permitted for this circle; do not continue the diagonal/fallback placement fix or request proxy-inspection evidence for it. Implementation is tracked in quick `261026-h1b`. The previous failure and diagnostic evidence below remain historical, not proof of a fixed text-placement algorithm. Quick `261026-h1b` subsequently completed the circle-marker implementation offline: one native circle on `H566_vongtron` uses the accepted shared radius and existing upper-endpoint center, without collision preparation/search. All five H566 checkers PASS; native acceptance of the new circle behavior remains a fresh manual checkpoint. See the quick SUMMARY for verification and legacy-marker/source-isolation coverage.

## Current Focus
hypothesis: The new Km35+690.25 evidence may demonstrate exhaustion of the finite 32-position diagonal by two genuinely overlapping measured proxy bboxes, rather than false bbox/index arithmetic. Test the supplied boxes in the existing bounded real-LSP evaluator before changing placement.
bug_class_current: bohrbug (bounded deterministic placement with supplied measured boxes; native replay unavailable)
candidate_causes_current:
  - code: diagonal search domain ends before a bbox-edge escape; fallback coverage is absent beyond the original +/-4*tagh crossing window.
  - data: two measured unsupported proxy extents cover the full legacy diagonal, without evidence that either is inflated or empty.
  - config: locality/detachment threshold is a safety policy, not an implicitly approved larger step count.
and_gate_current: yes; actual padded overlap AND finite diagonal search jointly produce exhaustion; unsupported geometry requires conservative bbox policy. A safe fallback additionally requires local obstacle coverage and same-space/locality proof.
test_current: Reproduce all 32 first blockers and edge-clearance arithmetic; inspect collector, registration lifecycle, GUI zone representation and bounded checker helpers.
next_action_current: Read cp-reg-tag-put/cp-reg-one and their obstacle/space helpers plus case_registration_proxy_evidence; write a failing bounded fallback regression before any LSP edit.
approval_current: No new native-readiness, fallback-policy acceptance or fix approval was supplied. End with a genuine policy/native-readiness checkpoint; no host calls.
bug_class: bohrbug (provisional; deterministic placement path, native replay unavailable)
known_pattern_candidate: none; MemPalace CLI is absent and knowledge-base.md does not exist.
candidate_causes:
  - code: wrong bbox shape/index or loss of primitive geometry during ActiveX decoding could create a false collision.
  - data: the proxy's genuine or inflated measured extent could overlap some/all label candidates; native geometry is unavailable offline.
  - environment: unavailable object enabler could leave only proxy bbox evidence rather than inspectable strokes.
and_gate: possible; unsupported native geometry plus overlapping measured extent jointly invokes the conservative blocker. Neither alone proves all 32 positions are genuinely occupied.
test: Offline diagnostic verification complete; native reproduction must be done manually by the user only after explicit readiness confirmation.
expecting: The real per-candidate bbox/branch log plus manual proxy inspection will distinguish actual obstruction from inflated/unsupported geometry. No test result or task notification constitutes user approval.
next_action: The user selected Sẵn sàng in the explicit native-readiness question. Provide manual work-copy steps and wait for the actual Km35+700 rerun log including every [H566 nhãn k/32] line. This authorizes their manual diagnostic check, not host automation or acceptance of a registration fix. Do not save/modify/explode the source or waive its bbox.
checkpoint:
  type: human-action (native-readiness, NOT confirmation that registration is fixed)
  approval: Readiness confirmed by the genuine AskUserQuestion answer Sẵn sàng on 2026-10-26. Native execution and verification evidence are still pending; automated notifications are not approvals.
  prompt_vi: Bạn có sẵn sàng kiểm tra thủ công trên một bản sao DWG mới không? Chỉ sau khi bạn xác nhận sẵn sàng mới thực hiện lượt kiểm tra native.
  evidence_needed: Measured proxy/label WCS XY boxes and padding from every blocked candidate; whether the same proxy or different obstacles block later candidates; visual/object-enabler evidence of the proxy contents without changing source objects; marker cleanup/old-marker survival and native Undo behavior.
reasoning_checkpoint:
  hypothesis: AcDbZombieEntity is returned unchanged by h566-kind, so cp-reg-obst-p cannot decode it as LINE/LWPOLYLINE/POLYLINE and conservatively blocks any padded label bbox overlapping its measured bbox. The present log loses the candidate and obstacle bounds and reports only one blocker, preventing native false-positive versus genuine-obstacle diagnosis.
  confirming_evidence:
    - bc-ent-box returns (entity minX minY maxX maxY) directly from ActiveX GetBoundingBox; batch construction removes exactly one wrapper before indexing, preserving ordered measured boxes.
    - h566-kind has no proxy-to-straight mapping, and cp-reg-obst-p returns T for an overlapping object with nil/failed straight-segment evidence. No size/layer waiver exists.
    - A synthetic AcDbZombieEntity with an enclosing bbox reproduces the exact supplied refusal for both flat and indexed paths; all 32 temporary labels are removed and sources are unchanged.
    - Synthetic contact at the padded boundary blocks; shifting the bbox 1e-7 beyond it clears. All five existing offline checkers pass unchanged.
  falsification_test: Show a disjoint measured proxy bbox being returned as blocker, or native readable straight strokes being ignored despite a supported kind; either would invalidate the suspected safety-only mechanism. Native coordinates are not available to run that counterexample.
  fix_rationale: No label-placement fix is justified yet. A bounded refusal-only trace will record each blocked candidate's measured WCS XY boxes, padding, first-blocker identity and actual straight-edge versus conservative-bbox branch using existing in-call evidence. This removes the diagnostic blind spot without waiving obstacles or adding source/host operations.
  blind_spots: Native proxy bbox, rendered contents/object enabler, actual label text style/extents, all other native blockers and native Undo behavior remain unavailable. Offline synthetic coordinates cannot prove the real position is clear.
  candidate_causes:
    - code: bbox wrapper/index mismatch (contradicted by source trace and passing flat/indexed differential tests); missing per-candidate diagnostic evidence is demonstrated.
    - data: real or inflated proxy bbox and other obstacles overlap candidates (not distinguishable without native trace).
    - environment: missing proxy object enabler may prevent inspectable strokes (unconfirmed offline).
  and_gate: The observed conservative branch requires unsupported/failed stroke evidence AND bbox overlap; both conditions reproduce the message synthetically. They do not establish a native false collision or justify ignoring the proxy.

## Symptoms
expected: Register the selected section using two yellow endpoint markers and an H566 label at a genuinely safe position; report an attributable refusal when no safe position can be established. Preserve source objects and Undo behavior.
actual: Registration at Km 35 + 700.00 is skipped; 0 sections registered. The user separately confirms the new X/elevation scan now computes distances and elevations.
error: Bỏ qua đăng ký dóng 1B33803 / lý trình F0363 (Km 35 + 700.00): 32 vị trí nhãn H566 đều bị chắn; vật cản đầu tiên 27B8FB7/AcDbZombieEntity layer 8
timeline: Latest user-supplied native H566 run on 2026-10-26, after the higher-position Text TK fix. Registration matching succeeds for one section; label placement then refuses. No evidence yet that the latest coordinate-scan changes caused this older registration-path issue.
repro: H566 -> choose Lý trình / Dóng TK / Text TK samples -> two scan-window corners -> registration. Native times: source matching 0.516s, old-marker reading 0.250s, label placement 0.015s, total registration 0.828s. Saved Lý trình-to-dóng X in this log is 0.0000000; do not confuse it with saved Text TK offset.

## Evidence
- User's native log identifies guide 1B33803, station text F0363, first obstacle 27B8FB7 / AcDbZombieEntity on layer 8. It provides no proxy bbox coordinates or per-candidate obstacle list.
- User statement: đã tính được, khoảng cách và cao độ. This is genuine native confirmation of the coordinate/elevation feature, not general acceptance of all geometry or registration cases.
- Existing dirty files before this investigation: .planning/STATE.md, autolisp/hoang_566.dcl, autolisp/hoang_566.lsp, scripts/check_cpdg_boundary.py, scripts/check_kl_export.py; existing untracked quadrilateral debug and two quick-task directories must remain intact.

- timestamp: 2026-10-26
  checked: workflow initialization, project skill discovery, and Phase-0 recall
  found: /gsd-debug loaded; GSD runtime identity @opengsd/gsd-core 1.18.0 verified; no configured debugger skills and no project SKILL.md entries. MemPalace CLI and debug knowledge base are absent. GitNexus MCP tools are not exposed in this runtime, so use direct source/caller search without host or index writes.
  implication: Continue offline using the current debug record and existing checker harness; no prior resolution is assumed.
- timestamp: 2026-10-26
  checked: incremental pre-edit byte baseline (SHA-256, encoding and line endings)
  found: |
    autolisp/hoang_566.lsp: 1f3759bf74d90838e4b686735c7d1ff53eefe4f4c04ffeabd1ca1b0cef91e66f; 393007 bytes; BOM=yes; CRLF=9955; bare LF/CR=0/0.
    autolisp/hoang_566.dcl: da9b6d7868e4c1453600dd3de75439488a2b725d6001a892c1f744c9b6fbc356; 6024 bytes; BOM=yes; CRLF=354; bare LF/CR=0/0.
    scripts/check_cpdg_boundary.py: f316520e4bc65c28158e0a3029ac0a86af54283b677dc7fa350c38cf973b88f4; 42052 bytes; CRLF=1000.
    scripts/check_kl_export.py: 87b4ff0c6dcee6d2d1399d99dd8d56cbaa103611cf04eaf49d5eb67b2885c54b; 353268 bytes; LF=7381.
    This debug record before edits: 8f0eb6fd61b156e8a6b88a878c5910d8d9f7508180a7a45f30761ac21f522252.
    Protected STATE.md: 6c308157810d081f3ec44daffe8a519fa6f2c41d474facd4504c81e1427c72fb.
    Protected h566-quad-closed-flag.md: fe320faff213bcfadf34263414a9495d351d1994f66ea460cfe62fab07a90c6b.
    Existing diffs versus HEAD before work: LSP +992/-0, DCL +6/-0, boundary checker +9/-0, KL checker +948/-11. These are inputs, not this session's changes.
  implication: Only incremental changes may be attributed to this session. Preserve existing X/elevation behavior and protected-file bytes.

- timestamp: 2026-10-26
  checked: ActiveX reader -> obstacle collector -> ordered bbox index -> cp-reg-blocker -> cp-reg-obst-p -> cp-reg-tag-put; all local callers searched
  found: bc-ent-box measures WCS XY directly; index retains the original obstacle order. Straight chains use segment/box intersection (including closing edges). Unknown kinds including AcDbZombieEntity retain the whole measured bbox as conservative evidence. cp-reg-tag-put tries 32 diagonal positions, padding each measured text box by 0.25*tagh, removes failed labels, then logs only the first observed blocker without either bbox or the candidate number. cp-reg-one removes its new dots after tag refusal and retires old markers only on success.
  implication: The demonstrated local mechanism is conservative bbox collision, not registration matching failure. The supplied class name alone cannot establish a false positive or that the same proxy blocks every candidate.
- timestamp: 2026-10-26
  checked: baseline offline commands (all exit 0)
  found: |
    PYTHONDONTWRITEBYTECODE=1 uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_h566_registration_perf.py
    PYTHONDONTWRITEBYTECODE=1 uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_h566_activex.py
    PYTHONDONTWRITEBYTECODE=1 uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py
    PYTHONDONTWRITEBYTECODE=1 uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_low_line.py
    PYTHONDONTWRITEBYTECODE=1 uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_kl_export.py
  implication: Baseline is green, including current dirty X/elevation changes, frame/stroke/text/filled blockers, 32-attempt cleanup, geometry cache/Escape, index order/duplicates and replacement behavior. SBFL skipped: no failing per-test coverage spectrum exists; no git bisect because native repro/introducing revision is unavailable and the dirty tree must remain untouched. These bounded checkers are not full lint or native acceptance.
- timestamp: 2026-10-26
  checked: synthetic proxy experiment in the existing real-LSP bounded evaluator, flat and indexed
  found: An enclosing synthetic AcDbZombieEntity on layer 8 with synthetic handle 27B8FB7 reproduces the exact refusal text and deletes all 32 temporary labels. Changing only its bbox to padded-boundary contact blocks; moving 1e-7 outside the padded boundary clears. No source objects change. All experiment coordinates were invented test inputs, never represented as native geometry.
  implication: No demonstrated evidence supports blanket proxy/layer/bbox ignoring, larger search distance, guessed native strokes or a placement-algorithm change. Capture the missing native bounds instead.

- timestamp: 2026-10-26
  checked: new case_registration_proxy_evidence regression against unchanged LSP
  found: RED as expected (exit 1): AssertionError (False, []) at len(trace) == 32. The original refusal/cleanup assertions already pass, but there are no per-candidate measured-box records. The test uses two synthetic blockers so one proxy does not incorrectly stand for all positions; it also covers padded-boundary neighbours and success at candidate 19 when only the later blocker is removed.
  implication: The confirmed fixable issue is missing diagnostic evidence, not proven native placement unsafety. Only diagnostic instrumentation will be added; the real refusal remains pending native evidence.

- timestamp: 2026-10-26
  checked: diagnostic-only LSP change and targeted proxy/clearance checks
  found: cp-reg-tag-put now retains (candidate-number, actual first-blocker, measured label-box) only for blocked attempts and emits the trace only when the entire placement fails. Each line identifies the actual test branch, measured WCS XY bbox pair with 7 decimals, and padding. It does not collect new source geometry or alter cp-reg-blocker/cp-reg-obst-p/placement/cleanup. A newline-escape transport issue during patching was caught by the existing CRLF guard, corrected before acceptance, then both case_registration_proxy_evidence and case_registration_clearance_reads passed (exit 0).
  implication: The added diagnostic now distinguishes 18 proxy-blocked from 14 fill-blocked synthetic candidates; removing only the fill permits candidate 19 with no refusal-trace output. No native safe placement or native geometry has been established.

- timestamp: 2026-10-26
  checked: final offline verification, incremental counterfactual and scoped mutation checks
  found: |
    All five exact baseline commands above were repeated after the diagnostic change and exit 0. The final full KL checker exceeded its 120s foreground window, continued as task bip8o2tc4, and the completion notification/output confirmed exit 0 (not user approval). Registration operation counts stayed identical to baseline (including 0 disjoint geometry calls, 480 source-cache visits, 1 background-box test).
    The proxy evidence case covers flat/indexed equivalence, different blockers across 32 candidates, measured bbox/branch/padding, boundary delta -1e-7/0/+1e-7, source immutability, cleanup and a genuine later safe position. Existing clearance tests additionally assert 32 stroke-versus-conservative-branch records and preserve cached decoding/Escape unwind.
    A separate synthetic diagnostic metadata-read failure experiment caused all 32 added identity reads to fail; every record explicitly reported unreadable identity and retained bbox evidence, refusal/cleanup persisted and sources were unchanged.
    In-memory restore of only cp-reg-tag-put reproduced RED (False, []); restoring the new function produced GREEN. The reconstructed complete pre-edit LSP SHA-256 exactly equals the recorded baseline; no disk/git revert was used.
    3/3 manually seeded in-memory mutants were killed: wrong candidate number, reusing the first blocker for later candidates, and an unsafe unsupported-geometry waiver. No Stryker is configured; the manual checks are supplemental, not a claimed Stryker run.
    git -C D:/cty566/kcs-tool diff --check exited 0. This is a whitespace check, not full lint or native verification.
  implication: The diagnostic change is independently verified; the original native refusal remains intentionally unresolved pending real bbox/rendered-geometry evidence and manual readiness approval.
- timestamp: 2026-10-26
  checked: final byte hashes, exact incremental scope and protected files
  found: |
    LSP final SHA-256: 1f984fceddc87c339f491fcfe8c46f0976973afdbcd975d1c98335cf4ace0e34; 394024 bytes; one UTF-8 BOM; CRLF=9973, bare LF/CR=0/0. Only cp-reg-tag-put differs incrementally (+20/-2 lines); reconstructing its original body restores the initial whole-file SHA-256 exactly.
    KL checker final SHA-256: 6ba4e7b56e69eaa11d7f22c360e239f6b652d185199559b95c0a8f6c232ef548; LF-only; +54/-0 incremental lines. Removing just this session's new case/invocation/branch assertions restores its recorded pre-edit hash exactly.
    DCL, boundary checker and STATE.md hashes equal their initial hashes; none were edited. No Git index/history changes, new dependencies, source CSV/DWG writes, AutoCAD/DWG/GUI/MCP/Excel calls, external review, quick-summary changes or other debug edits were performed.
    The parent-owned h566-quad-closed-flag.md changed concurrently from fe320faff213bcfadf34263414a9495d351d1994f66ea460cfe62fab07a90c6b (19624 bytes) to 5cc87ce384d1fdd44eb7824cd84dc3e87041fbfa7e2e40ad76d230827b1eb843 (20117 bytes). This session never edited that file and did not revert or modify that external change.
  implication: Pre-existing dirty H566 X/elevation changes are preserved exactly in both edited code/checker files. Only this debug record, the LSP diagnostic function, and the KL checker were changed by this session.

## Constraints
- Started through /gsd-debug. Work sequentially in the existing working tree. No stage, commit, push, reset or discard of pre-existing edits; generic commit_docs configuration is overridden for this task.
- No AutoCAD/DWG/GUI/MCP/Excel operations and no source CSV writes. Native checks remain a manual checkpoint; never auto-approve or simulate them.
- Preserve one UTF-8 BOM and CRLF-only line endings in LSP/DCL. Readers remain ActiveX, no entget reintroduction.
- Reuse existing obstacle/geometry helpers and bounded harness. Do not blanket-ignore proxy entities, AcDbZombieEntity, layers, real geometry collisions, or unreadable authority. Do not delete or alter drawing source objects to make placement succeed.
- Offline root-cause fixes/tests are authorized; stop for user input only when a real geometry/policy decision or unavailable native evidence prevents a sound fix.

## Eliminated

- hypothesis: The proxy class alone blocks labels even when its measured bbox is disjoint from the padded label bbox.
  evidence: The real cp-reg-obst-p and cp-reg-blocker clear the same synthetic proxy immediately outside the padded boundary and block overlap/contact; flat and indexed results agree.
  timestamp: 2026-10-26
- hypothesis: The batch bbox index is required to reproduce this refusal (a new index-only false-positive mechanism).
  evidence: The exact supplied refusal is reproduced by the unchanged flat path too. Existing ordered flat/indexed differential tests, random bbox/contact queries, and the new changing-blocker fixture agree.
  timestamp: 2026-10-26

## Resolution
root_cause: The local refusal mechanism is confirmed: unsupported AcDbZombieEntity geometry is conservatively represented by its ActiveX bbox; a padded tag bbox overlapping it is blocked. Whether 27B8FB7 has genuinely blocking geometry, inflated bounds, or only blocks some candidates remains unconfirmed without native evidence. The original log omits the boxes and per-candidate blockers needed to distinguish those causes.
fix: Diagnostic instrumentation only; no placement/collision safety behavior changed. Add bounded refusal-only records for measured label/first-obstacle bounds, candidate number, padding and edge-versus-bbox branch. Do not treat the native registration problem as fixed.
oracle_type: derived (existing measured-box/ordered-blocker contract, explicit per-candidate telemetry and synthetic text-box model; no guessed native coordinates)
verification:
  scope: Diagnostic-only instrumentation, NOT acceptance of a native label-placement fix.
  target_test: {result: pass, case: case_registration_proxy_evidence, baseline_red: true, final_green: true}
  mutation_check: {result: skipped, reason_if_skipped: Stryker absent/not configured for this AutoLISP harness}
  manual_scoped_mutants: {result: pass, killed: 3, total: 3, kinds: [candidate-index, reuse-first-blocker, unsafe-proxy-waiver]}
  no_op_deletion: {result: pass, deletion_justified_by_rca: false, detail: No geometry/collision/placement/cleanup functionality removed or short-circuited; only bounded refusal diagnostics added.}
  adjacent_tests:
    result: pass
    suites_run: [scripts/check_h566_registration_perf.py, scripts/check_h566_activex.py, scripts/check_cpdg_boundary.py, scripts/check_low_line.py, scripts/check_kl_export.py]
    exact_command_pattern: PYTHONDONTWRITEBYTECODE=1 uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/<suite>
    exit_codes: [0, 0, 0, 0, 0]
  revert_and_reconfirm: {result: pass, bug_returned_on_revert: true, fixed_on_reapply: true, detail: Restore only the pre-edit function in memory; whole-file pre-edit hash matches baseline; disk/index/history unchanged.}
  guardrail_verdict: accepted
  guardrail_scope: Diagnostic evidence only; the original native registration issue remains open and has not been declared fixed.
  encoding: one UTF-8 BOM and CRLF-only preserved in LSP/DCL; KL checker remains LF-only
  native_geometry_and_undo: not run; no host/DWG/GUI/MCP/Excel operation
  native_readiness: awaiting genuine explicit user confirmation; do not archive or mark resolved
files_changed:
  - autolisp/hoang_566.lsp (cp-reg-tag-put diagnostics only)
  - scripts/check_kl_export.py (proxy evidence regression, existing clearance branch assertions, main invocation)
  - .planning/debug/h566-register-proxy-block.md
