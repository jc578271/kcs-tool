---
status: awaiting_human_verify
trigger: "tôi thấy load lúc tính khoảng cách hơi lâu. tính KL cx vậy"
created: 2026-10-26
updated: 2026-10-26
---

## Commit authorization — 2026-10-26

The user explicitly requested `commit all` after the offline verification report. This authorizes committing the current changes, including the earlier Htim raw removal, but is not confirmation of native speed, CSV equivalence or host acceptance. No push was requested. This session remains `awaiting_human_verify` after the commit.

## Current Focus
hypothesis: Fixed overhead is amplified by repeated shared liveness/visibility/marshaling and a drawing-sized linear OwnerID alist plus registration-by-all-TK scans. Large real-defun counts confirm and distinguish them from the small selected-shape validator.
test: All five scoped checkers, five current redundant-work mutants, large X/KL byte oracles, index boundaries and wrap-safe nested-clock checks passed. Final protected-hash/encoding/diff checks also passed. Only a genuine human-operated native run can measure new elapsed weights and accept real responsiveness/output correctness.
bug_class: bohrbug (deterministic drawing-volume-dependent work; native sub-stage attribution pending)
candidate_causes:
  - code: repeated liveness/visibility/object marshaling in shared readers and already-visible alignment callers.
  - code: quadratic full-drawing TK owner-alist construction/lookups and all-label scans for every registration.
  - data: authoritative out-of-window labels, headings, registrations and KL objects amplify fixed work; selected-row count does not explain the supplied native timings.
  - environment: native selection/COM/bbox latency weights remain unknown inside the newly split stages; file-dialog wait is separate.
and_gate: yes for volume-dependent fixed overhead; redundant algorithms plus drawing-wide evidence volume jointly amplify it. Individual redundant sites need not all co-occur.
next_action: Await genuine human verification using the exact manual 1/19-station X/elevation and KL steps and expected timing labels in human_verification below. If native outputs/refusals/responsiveness do not all pass, use the supplied new fine-stage logs to resume investigation; do not archive, commit, touch the host or auto-approve.
reasoning_checkpoint:
  hypothesis: Fixed whole-drawing evidence collection repeatedly validates the same live entity/visibility, and stores every TK owner in a linear alist that is searched while it is built and for every geometry candidate; each registration also scans every TK label. These redundant reads/lookups grow with total drawing size, not selected-row count.
  confirming_evidence:
    - Current pre-change real-defun fixture with 27 registrations/378 TK/351 KL/54 station labels/2048 background entities makes 370566 owner-alist comparisons, 10206 TK visits and 1458 station visits in the source stage; at 81/1134/1053/162 the counts are 3334419, 91854 and 13122 (all 9x for a 3x drawing), with only one shape validation in each.
    - At 81 registrations doc-TextTK performs 2268 visibility/layer-table checks and 10206 object conversions for 1134 labels; source/geometry performs 1053 boxes, 7537 conversions and 2268 OwnerID reads. Unrelated 2048 background entities incur zero boxes. Exact current helpers show cp-source-visible-p calls h566-live-p before h566-read repeats it; h566-read converts/checks twice; kg-text-x repeats visibility already proven by its caller.
  falsification_test: Compare old/new whole-command CSV bytes and all non-timing diagnostics for all existing cases and new large fixtures; count each real helper and host/property operation. Any changed authority/refusal/output, disappeared global evidence, or unchanged quadratic owner/TK work disproves acceptance.
  fix_rationale: Read a live object once through the shared reader, split already-visible text alignment from its visibility wrapper, keep TK OwnerID on the command-local TK evidence instead of a growing global alist, and query the existing conservative index before the identical signed-X/band/owner tests. All native filters and engineering validators remain authoritative.
  blind_spots: Native COM/selection/box elapsed attribution inside the 37s stage is not yet available; counts prove redundant work/scaling, not a native speedup. Native user confirmation remains mandatory. Shared-reader edge/failure behavior requires all five offline neighbors.
  candidate_causes:
    - code: repeated liveness/visibility/property reads, quadratic owner alist and registration-by-all-TK scan.
    - data: many out-of-window TK/geometry candidates amplify fixed work; their authority cannot be narrowed away.
    - environment: COM/database latency can amplify the measured operations; exact native internal split remains unmeasured.
  and_gate: yes for the volume-dependent overhead; redundant read/lookup algorithms and a large authoritative drawing jointly amplify fixed work. No requirement that all independent redundant sites co-occur.
prior_reasoning_checkpoint:
  hypothesis: Export consumers rebuild evidence outside its consuming branch or rebuild evidence already read in this same command, causing deterministic excess full-drawing/COM/geometry work independent of marker GetXData cost.
  confirming_evidence:
    - cpg-export with 3 rows, positive radius and 32 unrelated off-window LINEs executes cpg-sects/bc-gather/cp-wall-drop/bc-cells once, five X selections, 44 boxes including all 32 background lines; only the no-radius branch consumes sects. cpg-export obtains 9 GetXData reads, unchanged target.
    - ltq-report with 12 registrations, 24 TK labels, 3 windowed rows and 32 background lines performs six X selections, 60 boxes, 12 source-guide tb-segs passes via unconditional cpg-off, 18 ltq-tk-for/st-col passes (12 ownership + 3 entries + 3 diagnostics), up to five Alignment reads on one station and 207 OwnerID reads. The already-read sts snapshot contains each named current station's alignment; off is used only if that live alignment is unavailable.
  falsification_test: Execute both whole commands against captured pre-fix definitions and the optimized definitions. Any CSV byte/diagnostic/authority/shape discrepancy, or unchanged redundant-operation count on the targeted fixture, refutes acceptance; no-radius must still gather its cells.
  fix_rationale: Gate section-cell work by its exact existing no-radius consumer; reuse only current command evidence and compute TK local hits once for every same-space registration, including outside-window rows. Lazy calibration must retain the original fallback whenever the source station snapshot cannot prove the live column. Do not cache across commands or narrow authoritative registrations/labels.
  blind_spots: No native host, real drawing, total elapsed measurement, COM marshalling/selection traversal cost, GUI time or CSV filesystem latency can be tested. Synthetic timing is not a native speedup; add native stages and totals to locate the remaining delay.
  candidate_causes:
    - code: unconditional/duplicated source evidence work, directly observed with real defuns and synthetic host counters.
    - config/data: positive radius, out-of-window geometry and many same-column registrations amplify redundant work; no-radius and stale/missing/changed station sources require preserved fallback semantics.
    - environment: native COM/selection/output costs remain unlocalized, not eliminated by offline counts.
  and_gate: No for the redundant-work mechanism (one evidence-lifetime/scope error with independent instances); total perceived native delay may have additional contributing conditions.

## Evidence
- timestamp: 2026-10-26
  checked: Resume baseline and available tooling before code changes.
  found: HEAD 541a5a3f1c64d713bb0af66356eafb1088a9c1b2; staged LSP/KL-checker Htim removal and staged+unstaged STATE changes present. Index SHA256 0de7157bbd9e9f54c74d7b17d44a37205aa94bc7397d3808174a0c4ceb0afea4; STATE SHA256 a6c3eaa548e071d1a5689f99a87ddde5273c1be296f800c21035682125066551; staged-diff SHA256 eda1acfb6b2181b8dfe5aebc1bc7d3432a2e5634ecd88caf9eecf598acc3a518; working LSP SHA256 7d7f21b02f97f102cebd80ec1cfb43ac8f3acda653e715468ce9b603f2a09e9c.
  implication: Compare these protected baselines at the end. No project skills/configured debugger skills found. GitNexus/MemPalace MCP unavailable and no knowledge-base.md exists; use direct call-chain reads and existing offline evaluator, without installing or indexing.

- timestamp: 2026-10-26
  checked: Complete export operation reproduction with real cpg-sects enabled (the existing CSV harness normally stubs it).
  found: Three-row positive-radius KL fixture with 32 off-window OTHER LINEs performs 5 X selections/44 boxes, including all 32 background boxes, before the fix; 4 X selections/6 boxes/0 background boxes after. Nine marker GetXData reads and three area/Closed reads are unchanged. No-radius still performs 5 selections/12 boxes and one real cell gather on the three-row/no-background fixture.
  implication: The unused positive-radius cell gather is demonstrated redundant work, not a claimed native marker bottleneck.
- timestamp: 2026-10-26
  checked: Twelve registrations, 24 TK labels, three selected-window rows, 32 unrelated background lines; real ltq-report.
  found: X selections 6→4; boxes 60→48; source-guide tb-segs 12→0; station max Alignment 5→1; actual local-column/band calculations 18→12; OwnerID reads 207→108; all COM getters/methods counted by the existing host wrapper (excluding boxes/Area/liveness) 975→606. Geometry gates remain three shapes/Coordinates/Normal/Closed, 12 raw GetBulge checks; GetXData remains 36. Ownership still includes every registration and label outside the window.
  implication: Current-command station/ownership/hit reuse removes repeated reads without narrowing authority; ltq-tk-for entry count itself is 18→30 because cached lookups are counted separately from the 12 real computations.
- timestamp: 2026-10-26
  checked: In-memory differential against the exact original working LSP reconstructed from the unchanged staged blob with CRLF. Reconstructed SHA256 equals captured original 7d7f21b02f97f102cebd80ec1cfb43ac8f3acda653e715468ce9b603f2a09e9c.
  found: Both representative command outputs and all 617 synthetic host instances produced by the entire existing KL checker have byte-identical serialized CSV lines and identical non-timing diagnostics before/after. The first broad comparison exposed only the staged LF vs working CRLF representation of an existing multiline message; normalizing the baseline to its captured original working bytes eliminated that harness confound.
  implication: New timer messages are the only intentional diagnostic additions; numeric/CSV/authority/error behavior matches the pre-fix model across the existing checker scenarios. No source CSV was read or written.
- timestamp: 2026-10-26
  checked: Fix-site mutation and counterfactual replay without any repository/index revert.
  found: Six in-memory mutants killed: restore unused positive-radius gather; remove required no-radius gather; reread live station instead of snapshot; disable TK-hit reuse; disable OwnerID reuse; restore eager cpg-off. Exact original definitions reproduce the old excess-operation counts; restored optimized definitions pass. No Stryker/AutoLISP mutation runtime installed or invoked.
  implication: Assertions protect root-cause work bounds as well as results; the only removed work is explicitly justified by its unused branch/reused evidence, not deletion of engineering validation.
- timestamp: 2026-10-26
  checked: Stage/total instrumentation and neighboring regression cases.
  found: Added per-command validation, label, marker/calibration, source/geometry/ownership, aggregation/CSV, file-dialog/write, pre-dialog-total and inclusive-total clocks using existing wrap-safe h566-perf; GUI wrappers also include common calibration, region-pick wait and inclusive GUI total. Synthetic clock injects 5.000s dialog wait plus 0.038s write/close: both report 0.000s pre-dialog, 5.000s dialog and 5.038s inclusive total. Radius nil/zero/negative/non-numeric retain cell gather; tiny positive skips it. Same-session OwnerID edits change the next result, empty/nil evidence is cached without re-reading, and unreadable marker evidence still aborts without output or leaked report tables.
  implication: Clocks distinguish user wait from computation; these artificial values verify accounting only and are not native elapsed measurements. Native total bottleneck and real-workflow improvement still require manual verification.

- timestamp: 2026-10-26
  checked: Final sequential execution after all regression hardening, with Python UTF-8 mode and bytecode writes disabled.
  found: python -B -X utf8 D:/cty566/kcs-tool/scripts/check_low_line.py; check_cpdg_boundary.py; check_h566_activex.py; check_h566_registration_perf.py; check_kl_export.py all exited 0. Final export regression includes real cell gathering, radius neighbors, same-session ownership edits, cached nil/empty evidence, unreadable-marker refusal and timer accounting. git -C D:/cty566/kcs-tool diff --check exited 0.
  implication: All five applicable offline checker gates pass on the final code/test state; no full pytest/lint suite, host application, source CSV write, install or external review was needed or performed.
- timestamp: 2026-10-26
  checked: Final read-only protected-baseline comparison with GIT_OPTIONAL_LOCKS=0 and source encoding inspection.
  found: Raw index SHA256 0de7157bbd9e9f54c74d7b17d44a37205aa94bc7397d3808174a0c4ceb0afea4, STATE SHA256 a6c3eaa548e071d1a5689f99a87ddde5273c1be296f800c21035682125066551 and entire staged binary diff SHA256 eda1acfb6b2181b8dfe5aebc1bc7d3432a2e5634ecd88caf9eecf598acc3a518 exactly match the captured initial values. Branch remains v1.4; HEAD remains 541a5a3f1c64d713bb0af66356eafb1088a9c1b2. LSP has one BOM and 9936 LF/9936 CRLF; unchanged DCL has one BOM and 354 LF/354 CRLF.
  implication: No index/staged-state or parent-owned STATE content changed. The existing Htim raw removal remains intact. The only task-owned changes are the LSP, existing export/performance checkers and this existing debug record; DCL and source inputs were not edited.
- timestamp: 2026-10-26
  checked: Final unstaged production/test diff and exact source locations.
  found: The sole removed production work is positive-radius cell gathering and redundant current-command source/evidence reads. The original no-radius gather and all original numeric/CSV/engineering gates remain; new timers add diagnostic output only. Final locations are ltq-space-of 5606, ltq-st-col 5713, ltq-tk-for 5742, ltq-report 6031, cpg-export 9541 and conditional cell gathering 9663. Existing host checker adds only two nil-initialized dynamic symbols; performance regression is in export_work at line 380.
  implication: No-op/deletion gate passes under the recorded root-cause justification; native behavior/performance acceptance remains a genuine manual checkpoint, not an inferred or auto-approved result.

- timestamp: 2026-10-26
  checked: Two new genuine native runs of the X/elevation export on the same region, one selected station and 19 selected stations, with the new stage clocks.
  found: one-station XH/gui 0, selection wait 4.656, input 0, doc-TextTK 9.438, doc-ly-trinh 0.265, 243 markers/81 pairs select 0.110/GetXData 0.015/decode 0.016/pair-project 0, marker-plus-fallback 0.157; chon-nguon-TK-va-hinh-hoc 37.031; CSV 0; pre-dialog 46.891; dialog 14.328; write-or-stop 0.094; inclusive 61.313; GUI total 65.969.
  found: 19-station run selection 5.907, input 0.031, doc-TextTK 9.453, doc-ly-trinh 0.438, same 243 markers/81 pairs with select 0.109/GetXData 0.016/decode 0.031/projection 0.015, marker-plus-fallback 0.171; source/geometry 37.672; CSV 0.047; pre-dialog 47.812; dialog 15.625; write-or-stop 0.063; inclusive 63.500; GUI total 69.407.
  found: rejected Km35+119.98 handle 296F4C9 on layer 566_CPDG_LDXKC with 8 real corners from 8 original vertices — genuine non-quadrangle refusal, not a performance target.
  implication: the ~37s source/TK/geometry stage and the ~9.4s all-Text-TK stage are essentially identical for 1 and 19 stations (46.891 vs 47.812 pre-dialog). The overhead is therefore per-command fixed whole-drawing work, not per-selected-row work. Marker/GetXData stages remain trivial. Next: localize the fixed work inside chon-nguon-TK-va-hinh-hoc and the Text-TK scan with finer clocks plus real-defun counters, then remove only demonstrated redundant scanning while preserving all authority/geometry/numeric contracts. Do not treat these logs as native acceptance or as a measured speedup.

- timestamp: 2026-10-26
  checked: Continuation baseline before edits; required session read in full, GSD debug entry loaded. GitNexus/MemPalace tools unavailable; project skill directories absent and agent_skills empty. No KB file is listed.
  found: Branch/HEAD and raw index/staged-diff hashes match the original record. Parent-owned STATE now hashes to 0d1bc100228d8a9466413c566c4a1047b75c712daae162547ae186c72560b5e5, different from the prior invocation's a6c3... baseline before this continuation made any edits. Current working LSP SHA256 is 45d7b45fb4f130511e0a99e41665c666fc9ec714e13697444944ab1ad4ec8a3b.
  implication: Preserve this continuation's STATE bytes exactly; do not revert the parent's intervening change. Compare both historical and continuation hashes explicitly at final verification. Prior native runs are localization evidence only, not acceptance.

- timestamp: 2026-10-26
  checked: Coordinator directive for native-scale testing and ownership/shape decomposition.
  found: Native runs contain 243 markers / 81 global registrations versus the 12-registration synthetic fixture. Both native runs intentionally refused an existing filename, so native numeric CSV equivalence remains unproven.
  found: Required test shape is 243 markers / 81 registrations with unchanged all-space authority, compared at 1 versus 19 selected rows. Eager prebuild/global-ownership work must be separated from source bounding-box/shape operations by operation count, not synthetic wall-clock extrapolation. Add operation counts to native diagnostics where needed.
  implication: Scale the evaluator fixture to native counts and attribute the fixed stage by counts; do not archive, commit, or treat the supplied logs as acceptance. Keep the new STATE baseline 0d1bc100 protected.

- timestamp: 2026-10-26
  checked: Full current ltq-report/cpg-export paths, shared ActiveX/visibility/box/text readers, station/TK authority, registration and geometry helpers; real-defun fixed-stage baseline and first targeted optimization.
  found: Large deterministic fixtures (27 then 81 registrations, 14 TK and 13 KL objects per registration, 2 station headings per registration, plus 2048 unrelated entities) keep one selected object and one shape validation. Source-stage owner-alist steps grow 370566→3334419, TK loop visits 10206→91854 and station-heading loop visits 1458→13122 when drawing size triples. All 617 existing scenarios captured pre-change output/diagnostic SHA256 757f4cc16eb2f9cfdc125f7fee9827a20918f970bb07be447543fd44becf5746.
  found: At 81 registrations doc-TextTK alone performs 2268 cp-source-visible-p/tblsearch passes and 10206 ENAME conversions for 1134 labels; the source stage performs 3334419 owner comparisons, 1053 boxes and 7537 conversions, while only one shape is validated. 2048 background objects have zero boxes. These measured work counts, not synthetic wall times, distinguish redundant fixed scans from the small selected geometry validator.
  implication: Shared readers repeat liveness/object/visibility; the all-TK OwnerID alist and all-TK-per-registration loop dominate synthetic logical work, while mandatory all-candidate bbox/property work remains. Native clocks are being split to distinguish their real elapsed weights.
- timestamp: 2026-10-26
  checked: First optimized real-defun replay and differential against exact continuation output; additional read-only comparison with the protected staged original.
  found: One-row 81-registration fixture reduces owner-alist steps 3334419→98577, TK candidate visits 91854→4374, doc-TextTK conversions 10206→3402, doc-TextTK visibility/table checks 2268→1134, source-stage conversions 7537→4377, whole-command conversions 19930→8994. Mandatory boxes 2349, GetXData 243, all 81 registration ownership calculations and one shape remain unchanged. Existing 617-scenario digest and new 27/81 one-row CSV/diagnostic bytes match. Protected staged original also produces identical large X/KL CSV/diagnostics for 27/81 registrations and 1/19 selected rows.
  implication: Only redundant evidence transport/visibility/marshaling and conservative broad-phase work changed. Highest-Y, signed offset, all global authority and shape gates remain final. This establishes offline root cause/work reduction, not native responsiveness acceptance.
- timestamp: 2026-10-26
  checked: Optional immutable layer-table snapshot experiment, then removed it before acceptance.
  found: The bounded host's vl-catch-all-apply closes over its factory environment instead of propagating all caller dynamic bindings. A layer snapshot did not reduce observed tblsearch counts (786 vs 784 at 27 registrations) despite unchanged output. The layer-cache experiment was fully removed rather than broadening the evaluator/production fix. Native dynamic-scope behavior cannot be inferred from that failed measurement.
  implication: No new layer-state cache is shipped. Reported savings include only directly observed repeated visibility/table checks removed by the shared-reader/alignment fix. Existing helper-catch dynamic-scope limitations must remain explicit; no claimed operation reduction relies on the discarded cache.

- timestamp: 2026-10-26
  checked: Final continuation real-defun fixed-work scaling and 1-versus-19 selected-row comparison after all production/test changes.
  found: At 81 registrations/1134 TK/1053 KL/162 headings/243 markers/2048 background entities, Text-TK conversions fall 10206→3402 and visibility/table checks 2268→1134. Source-stage owner-alist comparisons fall 3334419→98577, TK visits 91854→4374 and conversions 7537→4377; all 1053 source boxes remain. Whole-X conversions 19930→8994, tblsearch 3646→2350, boxes 2349→2349, GetXData 243→243 and station visits 13122→13122. At 19 selected rows the fixed Text-TK/station/marker snapshots are identical; shape validations change 1→19, conversions 8994→9048 and owner comparisons 98577→100467. Large KL conversions fall 9396→5265 with 1215 boxes and 243 GetXData unchanged.
  implication: The fix removes measured redundant work, not mandatory evidence or validation. Native elapsed speedup remains unknown. Residual local-row/station/owner/candidate work can still be quadratic in dense same-column data; no globally linear complexity claim is made.

- timestamp: 2026-10-26
  checked: Final continuation output equivalence, conservative TK-index boundaries, targeted counterfactuals and nested-clock accounting.
  found: All 617 existing synthetic host scenarios retain continuation-entry digest 757f4cc16eb2f9cfdc125f7fee9827a20918f970bb07be447543fd44becf5746. Captured large 27/81-registration X and 81-registration 1/19-row X/KL CSV/diagnostic byte oracles pass. Five current in-memory mutants (tk-full-scan, duplicate-read, duplicate-visible, duplicate-alignment, large-owner-alist) are killed by counts-bearing work-bound assertions; unmutated replay passes. Index boundaries cover both signs, zero/nil, empty/singleton, duplicates/order, ±1e-6 neighbours and large coordinates. Artificial clock starts 1000 and 2147483600 yield identical exact accounting: Text-TK fine stages 0.050+0.030+0.138+0.114+0.180=0.512; shape 0.168 within geometry 0.297; dialog 5.000; inclusive-minus-pre-dialog 5.024 including stubbed writes/close.
  implication: Current five mutants are separate from six historical prior-invocation mutants. Synthetic clock values test attribution/wrap only, not native cost. No real CSV file or repository/index counterfactual rewrite was used.

- timestamp: 2026-10-26
  checked: Final sequential five-checker verification on the final production/test state.
  found: python -B -X utf8 D:/cty566/kcs-tool/scripts/check_low_line.py; check_cpdg_boundary.py; check_h566_activex.py; check_h566_registration_perf.py; check_kl_export.py all exit 0. git -C D:/cty566/kcs-tool diff --check exits 0. Subsequent changes are confined to this existing debug record.
  implication: All applicable offline guards pass. No full pytest/lint, install, external review, host/MCP/GUI/Office access, source/output CSV I/O, or Git mutation was performed. The next gate is genuine manual native verification, not resolution.

- timestamp: 2026-10-26
  checked: Read-only protected-state and encoding recheck after final Resolution/manual-checkpoint documentation, with GIT_OPTIONAL_LOCKS=0.
  found: Index 0de7157bbd9e9f54c74d7b17d44a37205aa94bc7397d3808174a0c4ceb0afea4, staged binary diff eda1acfb6b2181b8dfe5aebc1bc7d3432a2e5634ecd88caf9eecf598acc3a518 and continuation STATE 0d1bc100228d8a9466413c566c4a1047b75c712daae162547ae186c72560b5e5 all match. Branch/HEAD unchanged. Final LSP 76ec4e93fac3817c46ed848d78481361e117a46a6fa1e65b7083582e1ff285b9 has one BOM and 9995 LF=CRLF; unchanged DCL da9b6d7868e4c1453600dd3de75439488a2b725d6001a892c1f744c9b6fbc356 has one BOM and 354 LF=CRLF. git diff --check exits 0. Git emits only pre-existing LF→CRLF advisory warnings for STATE/Python; no rewrite was performed.
  implication: Frozen parent STATE, index, staged Htim-raw changes, branch/HEAD and source encoding remain preserved. Offline guardrail accepted; stop at the manual native verification gate without archive/commit or acceptance claims.

## Symptoms
expected: Quét X/cao độ and Tính KL respond promptly for a small selected region without redundant COM/full-drawing work, while preserving engineering output and safety.
actual: The user reports noticeable loading delay for both commands. Both commands succeed in the supplied native runs; no computation or output failure is reported.
error: none; this is a performance report.
timeline: Latest native use after H566_vongtron circle registration and removal of Htim raw from the Excel-facing export. No previous total-time baseline or measured slowdown magnitude supplied.
repro: H566 -> Quét X/cao độ -> two window corners -> CSV; H566 -> Tính KL -> two window corners -> CSV. Each reads 9 marker entities and pairs 3 registered sections. First exports 3 objects with 0 skipped; second exports 1 section with all skip counters 0.

## Native evidence supplied by the user
- X/elevation: marker selection 0.094s, marker naming 0s, GetXData 0.156s, decoding/pairing/projection 0s. Correct highest-position numeric TK at Km35+690.25: selected handle 2651C5A, raw 201.32, Y 2443070.7040802 over 1B31E6D at Y 2443067.1040802. Saved tkoff -0.25 remains signed. Two local numeric labels, unique highest.
- KL: marker selection 0.109s, naming 0s, GetXData 0.016s, decoding/pairing/projection 0s. Both pasted logs omit remaining source-label/candidate scans, geometry work, output serialization/write and total operation time.
- Output paths named by user: templates/2. that_khe/cpdg/TN_KM35-KM40_  TKKTPD.csv and kl.csv. They have not been read in this investigation and are read-only inputs if inspected later.

## Constraints
- /gsd-debug started. Root D:/cty566/kcs-tool; branch v1.4; HEAD 541a5a3f1c64d713bb0af66356eafb1088a9c1b2.
- Preserve the current dirty/staged removal of Htim raw in LSP, KL checker and STATE.md. Capture index/staged and unstaged baselines separately; do not stage, unstage, commit, push, reset or discard user changes.
- No AutoCAD/DWG/GUI/MCP/Excel calls or source CSV writes; no installs or external review services. Native actions require a new genuine manual checkpoint.
- Keep one UTF-8 BOM and CRLF-only LSP/DCL, ActiveX-only readers, H566_vongtron source exclusion, legacy/new marker compatibility, signed TK and highest-Y semantics, full geometry/ambiguity checks and numeric/CSV contracts.
- Do not remove global TK ownership/read uncertainty just to narrow scans; out-of-window registrations still constrain datum authority. No cross-command stale caches or guessed measurements.
- Optimize only demonstrated redundant work with before/after output equivalence and representative operation counts. If native bottleneck remains unknown, add accurate stage/total timing and state the limitation instead of claiming a speedup.
- Parent owns STATE.md and other planning records; the delegated investigator owns this new debug file and necessary scoped implementation/tests.

## Eliminated
- hypothesis: Existing marker timings identify GetXData as the dominant total bottleneck.
  evidence: Both supplied runs omit source collection, TK ownership/diagnostics, geometry, CSV/dialog/write and total time. No total attribution is possible from ~0.25s/~0.125s marker stages.
  timestamp: 2026-10-26

## Investigation observations
- Targeted experiments, one change at a time: positive-radius cell gating changed cpg-export from 5→4 X selections, 44→6 bbox calls and 32→0 unrelated background bbox reads with unchanged CSV. Station snapshot reuse alone reduced ltq-report max per-station Alignment 5→2; deferring cpg-off when all current source stations are in sts then reduced X selections 6→4, bbox 60→48 and source-guide tb-segs 12→0. Command-local prebuilt read-only OwnerID/TK-hit alists (dynamically bound in ltq-report, no helper mutation) then reduced OwnerID 207→108 and actual ltq-st-col/band computations 18→12. Full check_kl_export.py still exits 0.
- The two tables preserve nil ownership/empty hits as cached refusal evidence, cover all registrations and TK labels (including out-of-window) and unwind with the report on success/error. They do not survive the command. Actual ltq-tk-for entry calls increase 18→30 because 12 calls build the snapshot and 18 reuse it; only 12 now execute the band/ownership scan. Do not misreport entry-call counts as work reductions.
- Baseline command: python -X utf8 scripts/check_low_line.py && python -X utf8 scripts/check_cpdg_boundary.py && python -X utf8 scripts/check_h566_activex.py && python -X utf8 scripts/check_h566_registration_perf.py && python -X utf8 scripts/check_kl_export.py. All five exit 0 before changes, with offline/native limitations reported.
- Full real command bodies read: ltq-report 6025–6223 = Quét X/cao độ; cpg-export 9499–9844 = Tính KL (GUI dispatch 5246–5275 and 6226–6263). The scope's association of these labels to function names was reversed; both actual flows remain in scope.
- Read shared readers, liveness/refusal, visibility, source selection, marker GetXData/validation/pair/projection, station/TK collection, TK local bands/global ownership/highest-Y/diagnostics, outline normalization/checks/binding and CSV formatting/writes. Existing cpg-export harness stubs cpg-sects; the performance regression must enable the real cpg-sects/bc-gather/cp-wall-drop/bc-cells chain, or it will miss the unrelated-layer scan.
- SBFL skipped: no failing test plus per-test coverage spectrum exists. Git bisect skipped: current dirty-tree performance investigation with no native total-time baseline and no index/tree rewrites allowed. Use deterministic work counts and differential execution against the captured staged source.

## Operation inventory (one complete invocation, before → after)

These are deterministic invocation counts from the existing synthetic host running real defuns, not timings or AutoCAD internal traversal measurements. C+ = cpg-export with 3 registrations/3 KL outlines/32 off-window OTHER LINEs/radius 3.125; C0 = same 3 registrations/outlines, no background, radius nil; XH = ltq-report with 12 registrations/24 TK labels/12 KL outlines, only 3 rows in the window, 32 background LINEs. All runs are read-only and write five CSV lines to the in-memory file stub only.

### Selection sets and entity loops
| Operation | C+ | C0 | XH |
|---|---:|---:|---:|
| ssget X | 5→4 | 5→5 | 6→4 |
| ssget C / ssmemb / native entity reader | 0→0 | 0→0 | 0→0 |
| Selection result cardinalities in execution order | [9,3,3,38,0]→[9,3,3,0] | [9,3,3,6,0]→same | [24,12,12,12,36,12]→[24,12,36,12] |
| ssname (ordinary per-entity source loops) | 44→6 | 12→12 | 72→48 |
| ssnamex (bulk marker loop) | 1→1 | 1→1 | 1→1 |
| Marker entities decoded/paired | 9→9 / 3→3 | 9→9 / 3→3 | 36→36 / 12→12 |
| sslength | 48→9 | 16→16 | 78→52 |
| handent | 3→3 | 3→3 | 12→12 |
| Source-guide calibration geometry passes (tb-segs) | 0→0 | 0→0 | 12→0 |
| Section gather/wall-filter/cell-building passes | 1→0 each | 1→1 each | 0→0 |
| Actual TK-band computations / TK candidate loop visits | 0 | 0 | 18→12 / 432→288 |
| ltq-tk-for calls including cached lookups | 0 | 0 | 18→30 |
| TK same-X diagnostic candidate loop visits | 0 | 0 | 72→72 |
| Global ownership registration coverage | n/a | n/a | 12→12, including 9 outside window |

### Every observed ActiveX property/method read
| Property/method | C+ | C0 | XH |
|---|---:|---:|---:|
| GetBoundingBox (explicit proxy counter) | 44→6 | 12→12 | 60→48 |
| GetXData | 9→9 | 9→9 | 36→36 |
| ObjectName | 21→15 | 21→21 | 135→81 |
| Layer | 65→21 | 33→33 | 198→132 |
| Visible | 53→9 | 21→21 | 150→84 |
| OwnerID | 12→12 | 12→12 | 207→108 |
| Handle | 3→3 | 3→3 | 36→36 |
| TextString | 3→3 | 3→3 | 36→36 |
| Alignment | 3→3 | 3→3 | 66→36 |
| InsertionPoint | 3→3 | 3→3 | 66→36 |
| StartPoint / EndPoint | 0→0 each | 0→0 each | 12→0 each |
| Closed | 3→3 | 3→3 | 3→3 |
| Coordinates | 0→0 | 0→0 | 3→3 |
| GetBulge | 0→0 | 0→0 | 12→12 |
| Normal | 0→0 | 0→0 | 3→3 |
| vlax-curve-getArea | 3→3 | 3→3 | 0→0 |
All other COM properties/methods are zero in these fixtures. Accepted XH outlines retain all raw-bulge, plane, normalization, topology, upper-edge, ambiguity and radius checks. TK highest-Y ranking calls 6→6, numeric parsing calls 21→21; station parse calls C+=3→3, C0=3→3, XH=12→12. These pure decode costs were not falsely reported as removed.

### Remaining host helpers / marshaling / file operations
| Operation | C+ | C0 | XH |
|---|---:|---:|---:|
| vl-load-com | 1→1 | 1→1 | 1→1 |
| vlax-ename->vla-object (instrumented calls, excludes bbox stub internals) | 195→69 | 99→99 | 945→540 |
| vlax-erased-p | 165→39 | 69→69 | 618→354 |
| vlax-variant-value | 102→102 | 102→102 | 492→438 |
| vlax-safearray->list (excludes bbox stub internals) | 39→39 | 39→39 | 240→186 |
| trans | 3→3 | 3→3 | 66→36 |
| tblsearch | 63→12 | 30→30 | 155→85 |
| tblnext | 9→0 | 8→8 | 0→0 |
| getvar (includes added timers) | 9→22 | 9→22 | 10→21 |
| vl-registry-read | 2→2 | 2→2 | 2→2 |
| getfiled / open / close | 1→1 each | 1→1 each | 1→1 each |
| findfile | 0→0 | 0→0 | 2→2 |
| write-line (in-memory only) | 5→5 | 5→5 | 5→5 |
| Host command / edit / save / external process | 0→0 | 0→0 | 0→0 |
The bbox proxy stands for real bc-ent-box = one ENAME conversion + one GetBoundingBox + two SafeArray-to-list conversions per box; do not double-count those as directly observed getter events. The real helper was read, but AutoCAD is unavailable. Getvar increases reflect instrumentation, not a claimed saving. Normal marker enumeration is ssnamex; its existing fallback/uncertainty checks remain tested by check_kl_export.py.

### Instrumented native stage boundaries
- XH: input/layout checks; all Text TK reads; all station headings; marker pairing plus lazy fallback calibration; source selection + command-local ownership/TK resolution + validated shapes; CSV serialization; file-dialog wait; write/close or stop; pre-file-dialog total; total including file dialog.
- KL: input checks; marker/axis projection; all station labels/axis binding; KL boxes; no-radius-only section cells; area/registration assignment/REGION count; summation/sort; CSV preparation; file-dialog wait; serialize/write/close or stop; pre-dialog total; total including dialog.
- Both GUI wrappers: common-input preparation (XH includes independent signed TK sample calibration); region-pick wait; wrapper total explicitly including region/file-dialog waits. Report totals begin at the report function entry after the region was picked. Marker substage clocks are nested, not additional durations to add to the outer stages.

## Resolution
root_cause:
  - Positive-radius cpg-export unconditionally ran cpg-sects/bc-gather/cp-wall-drop/bc-cells over visible drawing layers even though circle binding never consumes those cells, adding one whole-drawing selection and unrelated bounding-box reads.
  - ltq-report eagerly revalidated fallback calibration and repeatedly reread station alignment, OwnerID and TK local matches already available in the same read-only invocation. Entries, all-registration ownership and diagnostics rebuilt the same evidence rather than sharing it.
  - Remaining fixed work repeatedly marshaled/revalidated the same live entities: h566-read converted and checked liveness twice, cp-source-visible-p repeated that liveness check, and already-visible Text-TK/station callers asked kg-text-x to validate visibility again.
  - The report stored all TK owners in a linear ENAME alist searched during construction and for every geometry owner lookup, then scanned every TK label for each global registration. Large evidence volume amplifies these code defects: owner comparisons and TK/station loop visits grow 9x for a 3x drawing with one selected shape.
  - Genuine native evidence localizes remaining ~9.4s Text-TK and ~37s source/geometry costs as fixed per-command work. Offline counts identify and remove redundant sub-operations there; their exact native elapsed proportions and post-fix responsiveness remain unmeasured until the new clocks are run manually.
fix:
  - Evaluate section cells only in the original non-positive/non-numeric-radius branch that consumes them; retain no-radius geometry unchanged.
  - Reuse the current station snapshot and defer cpg-off unless a registration's source station is absent from it, retaining the original live/fallback behavior where needed.
  - Build read-only OwnerID and per-space TK-hit snapshots dynamically scoped to ltq-report, covering all registrations and labels including outside-window authority. Preserve nil/empty evidence and unwind on success/error; do not cache across commands.
  - Add real per-stage, pre-dialog-total, inclusive-total and GUI-wrapper clocks through existing wrap-safe h566-perf, separating region/file-dialog wait from computation.
  - Return the live object from the shared h566-object reader and let h566-live-p remain its Boolean wrapper; h566-read reuses that object. cp-source-visible-p relies on that same liveness proof rather than converting again. Live conversion failures still perform the original main-entity existence/refusal check.
  - Split kg-text-x-read from the public visibility-checking wrapper. Only ltq-tks, ltq-sts and cpg-export call the raw alignment helper immediately after their existing visibility gate; TEXT OCS/alignment and MTEXT insertion rules are unchanged.
  - Keep nil/readable TK OwnerID as the fifth field on report-local TK evidence, leaving only registration owners in the small ENAME alist. Build the existing cp-reg-box-index once over every label's alignment X; reuse its ordinal-preserving query for TK ownership and diagnostics before the unchanged signed-X/band/owner gates. Relative padding is conservative, not a new engineering tolerance. No labels, registrations, geometry or validations are narrowed away.
  - Extend h566-perf with silent wrap-safe elapsed accumulation and explicit accumulated-duration emission. Split Text-TK selection/visibility/alignment/bbox/text-handle and source owner snapshots/index/selection/local rows/all-registration hits/ownership/diagnostics/geometry owner+metadata+shape stages. Shape validation remains a nested selected-candidate clock. No timers are to be summed with their parent totals twice.
oracle_type:
  primary: derived (original engineering/registration/CSV contract and exact captured pre-fix output)
  secondary: specified (12-field X/elevation schema without Htim raw; signed -0.25 TK offset; unique highest-position 201.32 wins over lower-position 999.99)
  metamorphic: same-session ownership changes must affect the next report; radius boundary neighbors retain the correct branch and source entities remain unchanged
verification:
  scope: Offline evaluator executing real production defuns only. No AutoCAD/DWG/GUI/MCP/Excel access, real CSV output, install or external AI review. Native speedup and native workflow acceptance remain unverified.
  target_test:
    result: pass
    test: D:/cty566/kcs-tool/scripts/check_h566_registration_perf.py:export_work, fixed_export_work, fixed_export_checks, tk_index_edges, nested_clock_accounting
    evidence: Final sequential run exits 0. Complete-export checks retain radius boundaries, same-session OwnerID edits, cached nil/empty hits and unreadable-marker refusal. New 27/81-registration fixtures enforce reader/owner/TK work bounds and exact CSV/diagnostic hashes for large X and KL 1/19-row cases. Index tests preserve order/duplicates at signed tolerance neighbours, zero/nil/negative offsets and large coordinates. Artificial positive-cost clocks match exact Text-TK substage totals, shape/geometry totals and dialog/write separation both normally and across signed MILLISECS wrap.
  mutation_check:
    result: skipped
    reason_if_skipped: Stryker is absent/not configured for this AutoLISP project; no installation authorized. No standard mutation score is claimed.
    mutant_killed: not_applicable
  targeted_manual_mutation:
    result: pass
    killed: 5
    total: 5
    method: Current continuation uses in-memory real-defun substitutions against fixed_export_work work bounds, requires a counts-bearing assertion for a valid kill, then reconfirms the unmutated replay. No repository/index revert or file mutation.
    mutants: tk-full-scan; duplicate-read; duplicate-visible; duplicate-alignment; large-owner-alist
    historical_prior_run: Six earlier mutants also passed in the prior invocation (unused positive-radius gather; required no-radius gather; station snapshot; TK-hit reuse; OwnerID reuse; eager cpg-off). These are historical results, not five new mutants plus an additional six reruns.
  no_op_deletion:
    result: pass
    deletion_justified_by_rca: true
    evidence: The positive-radius cell gather has no consumer. Shared live-object/alignment evidence removes repeated conversions/visibility checks; inline TK owners remove repeated linear evidence lookup; the existing conservative X index skips only labels that cannot pass the unchanged signed residual. Required no-radius gathering, unreadable-evidence refusal, all-label/all-registration authority, signed/highest-Y semantics and shape/ambiguity gates remain tested. Mandatory bbox work stays 2349 at 81 registrations, and selected shape validations remain 1 or 19.
  adjacent_tests:
    result: pass
    invocation: Each of the following was run sequentially with python -B -X utf8 after the final production/test change. No full pytest/lint suite was run.
    suites_run:
      - D:/cty566/kcs-tool/scripts/check_low_line.py (exit 0)
      - D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py (exit 0)
      - D:/cty566/kcs-tool/scripts/check_h566_activex.py (exit 0)
      - D:/cty566/kcs-tool/scripts/check_h566_registration_perf.py (exit 0)
      - D:/cty566/kcs-tool/scripts/check_kl_export.py (exit 0)
  output_equivalence:
    result: pass
    evidence: All 617 existing synthetic host scenarios retain the exact continuation-entry CSV/non-timing diagnostic digest 757f4cc16eb2f9cfdc125f7fee9827a20918f970bb07be447543fd44becf5746. Large 27/81-registration X fixtures retain captured pre-change CSV and diagnostic byte hashes. Large 81-registration X and KL cases at 1/19 selected rows also match protected staged-original definitions executed in memory (current-only helper names supplied where needed). Timing messages alone are intentional additions. No real source/output CSV file was read or written.
  revert_and_reconfirm:
    result: pass
    bug_returned_on_revert: true
    fixed_on_reapply: true
    method: Run pre-change/counterfactual real defuns and then final defuns in memory. Current five redundant-work mutants each fail the driving work-bound assertion; unmutated replay passes. No Git/file/index revert, stash, reset or reapply was performed; Boolean revert fields describe only in-memory counterfactual evidence.
    evidence: At 81 registrations/one selected shape, continuation baseline owner comparisons/TK visits/object conversions are 3334419/91854/19930 versus final 98577/4374/8994. Reintroducing the five individual redundant sites is detected; restoring final definitions passes work bounds and byte oracles. Prior invocation's cell/station/OwnerID counterfactual figures remain historical Evidence.
  hygiene:
    result: pass
    evidence: Final git diff --check exits 0. Raw index SHA256 remains 0de7157bbd9e9f54c74d7b17d44a37205aa94bc7397d3808174a0c4ceb0afea4; entire staged binary diff remains eda1acfb6b2181b8dfe5aebc1bc7d3432a2e5634ecd88caf9eecf598acc3a518. Frozen STATE remains the continuation-entry 0d1bc100228d8a9466413c566c4a1047b75c712daae162547ae186c72560b5e5 (already different from historical a6c3... before continuation edits; never reverted). Final LSP SHA256 76ec4e93fac3817c46ed848d78481361e117a46a6fa1e65b7083582e1ff285b9 has one UTF-8 BOM and 9995 LF/9995 CRLF. Unchanged DCL SHA256 da9b6d7868e4c1453600dd3de75439488a2b725d6001a892c1f744c9b6fbc356 has one BOM and 354 LF/354 CRLF. Branch v1.4 and HEAD 541a5a3f1c64d713bb0af66356eafb1088a9c1b2 unchanged. No stage/unstage/commit/push/reset/clean/branch/worktree operations performed.
  guardrail_verdict: accepted
  guardrail_scope: Offline redundant-work fix only, subject to the native human-verification checkpoint below; not a claim that total native latency is fixed.
files_changed:
  - D:/cty566/kcs-tool/autolisp/hoang_566.lsp (shared reader/alignment reuse, report-local TK owner evidence and conservative existing-index reuse, fine wrap-safe clocks; prior performance/Htim-raw changes preserved)
  - D:/cty566/kcs-tool/scripts/check_h566_registration_perf.py (large real-defun fixtures/counters, byte oracles, five targeted mutants, index boundary and nested-clock/wrap checks)
  - D:/cty566/kcs-tool/scripts/check_kl_export.py (register h566-object, kg-text-x-read and ltq-tk-xs in the existing host; initialize *ltq-tk-index* alongside prior dynamic evidence; pre-existing Htim raw removal preserved)
  - D:/cty566/kcs-tool/.planning/debug/h566-export-slow.md (update this existing session only; no new plan/summary/handoff)
human_verification:
  status: pending for this continuation's optimized code; supplied prior native 1/19-station logs are localization evidence, not latest-fix acceptance
  action: A genuine human-operated native run is required to measure real responsiveness and remaining fine-stage weights. This session has not driven and must not drive AutoCAD/DWG/GUI/MCP/Excel or auto-approve any host gate.
  steps:
    - In an authorized manually operated AutoCAD session, load D:/cty566/kcs-tool/autolisp/hoang_566.lsp. Use the same drawing, layers, saved calibration and registered region as the supplied 81-registration logs; do not save the source DWG.
    - Run H566 -> Quét X/cao độ with the same one-station selection, then repeat with the same 19-station selection. Run H566 -> Tính KL for the comparable one/19-station regions. Keep signed tkoff -0.25 and all normal authority/geometry gates; do not edit registrations or source objects for the measurement.
    - Choose genuinely unused new output filenames for each run, outside approved/source records; do not pick an existing filename and stop before output again. Compare CSV bytes/numeric fields and non-timing refusal diagnostics with the accepted outputs. X/elevation must retain exactly 12 fields without Htim raw.
    - Check highest-position TK selection remains unchanged (new supplied native example handle 2650F07/raw 204.55; earlier Km35+690.25 example 2651C5A/raw 201.32 above 1B31E6D where that case is used). Do not select by largest numeric value. Preserve the genuine Km35+119.98/296F4C9/566_CPDG_LDXKC eight-corner refusal; it is not an optimization target.
    - Capture the complete command-line logs, including every new fine timing label below and existing outer/marker/KL/GUI totals. Note pre-dialog responsiveness separately from region selection and file-dialog wait. No native seconds/speedup target is asserted by the synthetic model.
    - Report confirmed fixed only if outputs, refusals and real responsiveness all pass; otherwise return all new stage logs and what remains slow or incorrect. This record stays awaiting_human_verify until genuine confirmation; no archive, knowledge-base resolution or commit is authorized.
  expected_fine_timing_lines:
    - '[H566 time] XH/TextTK/selection: <seconds>s'
    - '[H566 time] XH/TextTK/visibility-layer: <seconds>s'
    - '[H566 time] XH/TextTK/alignment: <seconds>s'
    - '[H566 time] XH/TextTK/bbox: <seconds>s'
    - '[H566 time] XH/TextTK/text-handle: <seconds>s'
    - '[H566 time] XH/nguon/doc-owner-TK: <seconds>s'
    - '[H566 time] XH/nguon/doc-owner-marker: <seconds>s'
    - '[H566 time] XH/nguon/lap-chi-muc-TK: <seconds>s'
    - '[H566 time] XH/nguon/chon-KL: <seconds>s'
    - '[H566 time] XH/nguon/hang-theo-owner: <seconds>s'
    - '[H566 time] XH/nguon/TK-tat-ca-hang: <seconds>s'
    - '[H566 time] XH/nguon/phan-giai-quyen-TK: <seconds>s'
    - '[H566 time] XH/nguon/chan-doan-TK: <seconds>s'
    - '[H566 time] XH/KL/shape-validation: <seconds>s'
    - '[H566 time] XH/nguon/KL-owner: <seconds>s'
    - '[H566 time] XH/nguon/KL-metadata-bbox-hinh: <seconds>s'
  expected_outer_timing_lines:
    - '[H566 time] XH/doc-TextTK: <seconds>s'
    - '[H566 time] XH/chon-nguon-TK-va-hinh-hoc: <seconds>s'
    - '[H566 time] XH/tong-truoc-hop-file: <seconds>s'
    - '[H566 time] XH/hop-chon-file: <seconds>s'
    - '[H566 time] XH/tong-gom-hop-file: <seconds>s'
    - '[H566 time] XH/tong-GUI-gom-chon-vung-va-hop-file: <seconds>s'
    - '[H566 time] KL/tong-truoc-hop-file: <seconds>s'
    - '[H566 time] KL/hop-chon-file: <seconds>s'
    - '[H566 time] KL/tong-gom-hop-file: <seconds>s'
    - '[H566 time] KL/tong-GUI-gom-chon-vung-va-hop-file: <seconds>s'
  accounting: Fine lines can repeat per owner/candidate. Shape validation is nested in geometry, Text-TK fine clocks are nested in doc-TextTK, and source fine clocks are nested in chon-nguon-TK-va-hinh-hoc. Never add child clocks again to their parent totals. <seconds> denotes a future real measurement, not an expected numerical result.
