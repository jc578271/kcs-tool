---
status: resolved
trigger: "lỗi không bo được dù điểm đã nằm đúng trong vùng."
created: 2026-10-29
updated: 2026-10-29
native_uat: user_confirmed_coc53_only
---

## User-confirmed outcome — 2026-10-29

The user explicitly reported `đã được , lỗi do đâu?` after the bounded view-only retry build. This confirms reported native success for the Cọc 53 case, not a universal native acceptance or a golden quantity/area approval. The source set, seed, native tokens, gap tolerance and strict validator were unchanged by the retry; its local view is the distinguishing change. Together with the complete-source replay and subpixel neck measurement, the outcome supports view-scale loss in native BOUNDARY as the cause for this reported case. No additional host operation was performed by this session.

Current disposition: resolved for the reported case. No further geometry-rule change or user rerun is requested. Historical pending-native sections below document the investigation before that confirmation; broader profiles and engineering quantities are not automatically approved.

## Current Focus (historical, superseded by user confirmation above)

hypothesis: The rejection is CORRECT and native generation is now explained best by (B) view-resolution loss. The COMPLETE 40-source native set (safe parsed UTF-8 `scratch/dap-coc53-set.json`; parent-supplied) contains ALL 40 sources straight (`bulges=0`). The parent compared every selected-source edge against the candidate's closing extension at `1e-6`: NONE supports it beyond its own Taluy kink, so hypothesis A (a competing/shortcut selected path) is FALSIFIED for the observed closure. Exact Shapely `polygonize(unary_union(all 40 paths))` yields 41 faces and EXACTLY ONE seed-containing face; the real full closure therefore EXISTS in the actual set, and it is not a missing connector or frame-only enclosure. That source face covers the ENTIRE selected Taluy `22.240442629778904 m` including the full `2.003596765818911 m` berm; its area is `22.235895205452778 m²` vs the native `13.72033929135483 m²` (Hausdorff `8.7268917055 m`). Parent's independent local face bounds relative to Taluy start `(439255.849317205, 2443082.624308914)` are `(-0.65948208, -9.979154865, 20.1003852, 0.039568925)`; no holes. The captured view is 1280x537 with identity UCS/top/twist 0/HPGAPTOL 0/R70: vertical pixel `0.260707635 m`, so the `0.0337125142 m` berm neck is only `0.12931157 pixel`. The native result invented an unsupported tiny closing extension. This supports B as an evidence-backed HYPOTHESIS, not native-proven causation; only the controlled native view A/B can show it.
test: One bounded VIEW-ONLY native retry after an ORIGINAL owned coverage-rejected result has been safely cleaned, in the SAME owned Undo, with IDENTICAL seed, `bset` identity AND order, native tokens, HPGAPTOL, radius/admission/station ownership and shared strict validator. Only the view changes, fitted once to the ACTUAL local defining sources plus real closure peers. Offline: the new `case_dap_view_retry` proves the fitted box (and its protocol) but NOT native resolution.
expecting: On the manual run the first native attempt must remain unchanged at the 2R station view. If it is coverage-rejected and cleanly erased, the one retry runs in the fitted local view. If the result is then accepted by the same strict validator, B is supported (causation still user-facing). If it is refused again, only the bounded retry is cleaned and the outcome is still "chưa tạo được đường bo".
next_action: User reloads H566 after deploying `autolisp/functions/dap-audit.lsp` + `autolisp/actions/boundary.lsp` (the already deployed `boundary-records.lsp` is unchanged this pass), reruns Bo lớp đắp at the same Cọc 53 station, and returns the original refusal, the one `[DAP-RETRY v1]` line, and the strict acceptance/result/timing. No second retry exists.

## Symptoms

expected: Bo lớp đắp returns a verified closed contour following the actual Taluy and actual selected bottom around the correctly placed seed.
actual: User confirms seed lies correctly inside the intended region, but one newly created native result is rejected and removed: giữ 0, loại nét mới 1. Yellow seed dot remains.
errors: No native exception; rejection followed by CPDG chưa bo vùng X=439265.900 Y=2443077.143, nét=39, and DAP chưa tạo được đường bo.
timeline: New profile after captured-zone performance fix. Prior profile improved from 14.813s to 0.734s, user confirmed faster; do not regress that fix.
reproduction: H566 -> Bo lớp đắp -> selected section shown in screenshots/4.png (Cọc 53, around Km35+519.98). No native drawing/source/candidate coordinate dump supplied for this new case.

## Native evidence (user-supplied data)

- 773 selected marker candidates, 771 decoded markers, one matched station.
- DAP/doc-ly-trinh=.187s; gom-net=.219s; doc-U=.015s; tim-bao=.032s; BOUNDARY=.015s; bo=.171s; kiem-tra-ket-qua=.172s; total=.812s.
- Skipped other Taluy 256F622 because its intersection Y=2443091.707077 is not below registered station Y=2443082.876303; source warning is separate from the attempted job, not proof of this job's failure.
- Attempted job seed X=439265.900 Y=2443077.143; bset=39. Log: DAP kiểm tra Taluy/đáy: giữ 0, loại nét mới 1.
- Screenshot shows the yellow square between the red sloping/bermed line and yellow stepped line. Visual placement is evidence of the user's intended seed, NOT exact source geometry, closure, layers, Z, native candidate vertices or predicate rejection cause.

### Native evidence 2026-10-29 (second run, after the failure-only diagnostic)

- Candidate `2973A26 [LWPOLYLINE]` was rejected with
  `khong-bam-taluy canh=(439267.849,2443076.624)-(439269.849,2443076.504) dai=2.004 phu=0`.
- Seed X=439265.900 Y=2443077.143, bset=39; total .703 s; BOUNDARY .000, bo .172, acceptance .172.
- Therefore type/closure/space/path/plane/simple-ring/seed-X/Taluy-path gates all passed. The refused edge is a shallow ~6% 2 m Taluy berm to the RIGHT of the seed; the candidate covers none of it.
- `screenshots/4.png` is consistent with a Taluy/floor contact near that berm but pixels are NOT exact intersection evidence. Zero coverage of one edge does NOT by itself prove the native face is wrong.
- HEAD `f4c58b8`; the diagnostic changes are still unstaged. The parent's `*CP-DAP-OBJ*` reset BEFORE `entget` and the unreadable-native-read regression are preserved.

### Native evidence 2026-10-29 (third run, after the source-component patch; parent-supplied)

- The native check STILL FAILS identically: candidate `2973A8F [LWPOLYLINE]`,
  `khong-bam-taluy canh=(439267.849,2443076.624)-(439269.849,2443076.504) dai=2.004 phu=0`;
  seed 439265.900/2443077.143, bset 39, total .688 s, gather .110 s.
- The parent independently hashed BOTH deployed `C:/h566/functions` modules against
  this repo: `dap-audit.lsp` and `boundary-records.lsp` MATCH (no deployment drift).
- CONCLUSION: the contact fix did NOT resolve the actual case. The reported values
  are user/parent supplied, not a native approval. The ACTUAL ordered selected
  Taluy/bottom/candidate geometry is now indispensable, hence the telemetry below.
- The parent's `*CP-DAP-OBJ*` reset BEFORE `entget`, the unreadable-read regression
  and the X-monotone source-contact guard are preserved unchanged.

### Exact native 3-path evidence 2026-10-29 (user-supplied, immutable)

- Source of truth: `scratch/dap-coc53-rejected.json` (user pasted the
  `[DAP-GEOM v1]` output; coordinates are strings preserving 9 decimals). This
  session read it only as data. It is NOT an expected-output fixture.
- Seed `(439265.899509805, 2443077.142757740, 0)`; original lo/hi
  `439255.849317205` / `439275.949702405`; computed face is still the full
  interval. Candidate handle `2973AA6`, Taluy `256F623`, bottom `2972152`; all
  Model/LWPOLYLINE/elev 0. Candidate 19 samples (18 real vertices + closing
  sample), Taluy 4, bottom 51.
- Parent's independent replay (attributed; NOT duplicated here): Decimal-
  translated Shapely in `scratch/replay_dap_coc53.py` PASSes. The selected
  sources meet ONLY at the true right toe
  `(439275.949702405, 2443073.454116312)`; there is NO interior separating
  contact near the missing berm; the berm-start gap is 0.0337125142175538785 m
  (~3.37 cm). The candidate's last point
  `(439267.925936555, 2443076.585999239)` closes to Taluy first point
  `(439255.849317205, 2443082.624308914)`; that closing edge lies on the
  EXTRAPOLATION of the first 1:2 Taluy slope, continuing 0.076619350 m in X past
  the real kink `(439267.849317205, 2443076.624308914)` to the bottom berm. It
  omits the actual 6%/2 m berm and the later true slope/toe. The 1e-6
  endpoint-buffer intersection is only 2.55e-6 m, i.e. NOT edge coverage.
  Candidate is simple and the seed is inside.
- Candidate left steps (`cand[1..5]`) are not on the selected Taluy or the
  selected bottom either, so at least one OTHER member of the 39-set (or a
  native artifact) contributed. This supports generation hypothesis A but does
  not identify the member; it is not proof of complete native source closure.
- CONSEQUENCE: the native candidate is genuinely wrong relative to the chosen
  Taluy; the DAP rejection is correct. The source-contact predicate fix remains
  valid for its own case but is NOT this drawing's cause. Neither A nor B is
  proved from 3 paths.

### Complete 40-source native set 2026-10-29 (parent-supplied, immutable)

- Source: one capture written by the safeguarded failure-only `cp-dap-set-print`
  (40 sources, not 39). The raw 32340-token legacy-encoded file was NOT read by
  this session; the parent's safe UTF-8 parse `scratch/dap-coc53-set.json` is the
  evidence (ordered WCS/identity/layers, straight paths with `bulges=0`).
- Parent's independent analysis (attributed, NOT repeated here):
  - All 40 paths are straight. No selected-source edge supports the candidate's
    closing extension beyond its own Taluy kink at `1e-6`.
  - Exact `polygonize(unary_union(all 40 paths))` gives 41 faces and EXACTLY ONE
    face containing the seed. The real full closure exists in the actual set; it
    is not a missing connector and not a frame-only enclosure.
  - That source face covers the whole selected Taluy `22.240442629778904 m`
    including the full `2.003596765818911 m` berm; area `22.235895205452778 m²`
    vs native `13.72033929135483 m²`, Hausdorff `8.7268917055 m`, no holes.
  - Face bounds relative to Taluy start `(439255.849317205, 2443082.624308914)`:
    `(-0.65948208, -9.979154865, 20.1003852, 0.039568925)`.
  - Request view: 1280x537, identity UCS/top/twist 0, HPGAPTOL 0, R70 =>
    `0.260707635 m` per vertical pixel; the `0.0337125142 m` neck is
    `0.12931157 pixel`. This supports B (resolution loss), but a controlled
    native view A/B is still the only causation proof.
- Reference area is analytical source geometry, NOT an approved/native/golden
  quantity.

## Historical interpretation of the first log

The following first-log limits are superseded where applicable by the second diagnostic run above: its `khong-bam-taluy` line establishes that the positive-request path reached real Taluy coverage. The selected sources' actual intersections and the full native contour remain unknown.

- PROVEN by the first log: the timed native request returned control and the owned tail contained one new main entity. That first log alone did NOT establish that `cp-bo-try` returned n>0: a failed/canceled request can append an entity and return a nonpositive count. The new `chua-co-so-net-moi` diagnostic distinguishes that refusal from a geometric validator failure.
- PROVEN by the log: `cp-dap-accept` ran idle on a live anchor (`giữ 0, loại nét mới 1`) and found one owned new main entity. That entity was not accepted and was erased (no "chưa dọn hết" suffix). The predicate may have returned nil/raised, or been skipped for a nonpositive native count.
- NOT PROVEN (and not decidable from this log): whether the native face was wrong (legitimate refusal), the sources/seed/Z/space were unsupported, the ring was degenerate, or the seed/source X interval or Taluy/Đáy coverage failed. The old predicate returned a bare boolean by design.
- NOT transferable: the older 435468.../9-source wrong-frame case is a different survey location, source set and contour. Its missing-shoulder diagnosis is NOT established here.
- The predicate itself is intentional: straight, simple, coplanar, same-space, closed, seed strictly interior, and continuous exact coverage of the ACTUAL job Taluy and the ACTUAL selected bottom across their shared X interval. It exists to reject a captured wrong frame/seed-only contour.

## Eliminated

- hypothesis: Native BOUNDARY was never invoked or failed to create anything.
  evidence: the native-request timer was emitted and accept then read exactly one owned new entity. Positive request status and retagging are not established by this quiet log; cancellation is not independently eliminated.
  timestamp: 2026-10-29
- hypothesis: the new result was accepted but counted as 0 by the count/retag path.
  evidence: cp-dap-accept re-enumerates the tail itself and validates each entity; the "loại nét mới 1" line comes from the validation loop, and the entity was erased as owned.
  timestamp: 2026-10-29
- hypothesis: the Cọc 53 native refusal is caused by the offline full-shared-interval source-contact defect (the selected Taluy and bottom meet inside the interval, so the required face wrongly spans beyond that contact).
  evidence: FALSIFIED FOR THIS CASE 2026-10-29 by the exact 3 native paths and the parent's independent Decimal/Shapely replay. The selected sources meet ONLY at the true right toe, which is the interval end; there is no interior separating contact and the computed face is the full interval. The refused edge is the real 2 m 6% berm, and the native candidate closes on the first 1:2 Taluy slope extended 0.076619350 m past its kink. The contact fix remains correct for its own analytical case but is not this refusal's cause.
  timestamp: 2026-10-29
- hypothesis: a reproducible false rejection exists in the shared predicate (fixture-only), so a guard fix is justified.
  evidence: HISTORICAL, SUPERSEDED 2026-10-29. At that time only the single positive contour (no source contact) was exercised, so no case was found. A real-contact contour does reproduce: a straight, coplanar, seed-interior, simple loop that follows the actual sources up to their REAL intersection was refused with `khong-bam-taluy ... phu=1x[0,5.385]` against a 10.770-long source edge. The second native run's first-refused-edge report made this branch testable. The old single-fixture conclusion is not evidence that the predicate is correct.
  timestamp: 2026-10-29
- hypothesis: A — a competing/shortcut selected-source path among the other members of the actual native set supplies the candidate's closing extension or left steps.
  evidence: FALSIFIED FOR THE OBSERVED CLOSURE 2026-10-29 by the COMPLETE 40-source set. All 40 paths are straight; the parent checked every selected-source edge at `1e-6` and none supports the closing extension beyond the Taluy's own kink. Exact polygonize yields 41 faces and exactly one seed face, whose real closure covers the entire selected Taluy including the full 2.0036 m berm. The native candidate's closing extension is therefore unsupported by the actual set, not a selected competitor.
  timestamp: 2026-10-29

## Evidence

- timestamp: 2026-10-29
  checked: autolisp/functions/boundary-records.lsp cp-dap-path / cp-dap-span / cp-dap-covers / cp-dap-valid / cp-dap-accept / cp-dap-taken; autolisp/actions/boundary.lsp cp-bo-run DAP branch; autolisp/functions/geometry-boundary.lsp cp-bo-try; autolisp/functions/dap-jobs.lsp cp-dap-jobs.
  found: predicate checks, in order: CMDACTIVE idle; seed XY + numeric Z; candidate is LWPOLYLINE/POLYLINE; closed flag; same space as Taluy; same space as the selected bottom; candidate path straight/coplanar at seed Z; >3 pts; Taluy path straight at seed Z; bottom path straight at seed Z; ring non-zero edges, no adjacent fold, no non-adjacent crossing; lo/hi shared X interval; seed X strictly inside; seed not on the ring; seed inside; Taluy span continuous over [lo,hi]; candidate covers every Taluy edge; same for the bottom.
  implication: exactly one of ~16 branches refused the Cọc 53 candidate; the log could not say which.
- timestamp: 2026-10-29
  checked: seed construction in cp-dap-jobs and the Z contract in cp-dap-path.
  found: seed Z is hard-coded 0.0 (cp-dap-hit and the midpoint both produce Z 0.0); cp-dap-path requires every source/candidate vertex Z within 1e-6 of that seed Z. Sources are read only through vlax-curve params, never flattened from OCS.
  implication: a real drawing whose section linework sits at a non-zero elevation would fail the source path branch. This is a CANDIDATE cause only; the previous accepted DAP case used Z-0 linework, so it is not established for Cọc 53.
- timestamp: 2026-10-29
  checked: cp-dap-taken (prior suppression) and cp-dap-accept (new result) both call cp-dap-valid.
  found: both share the identical strict predicate; only accept erases and counts. Prior-result rejection is expected and silent; it must not become a log flood.
  implication: emission must be keyed to a NEW owned result being dropped, never to the predicate itself.
- timestamp: 2026-10-29
  checked: production patch in cp-dap-valid / cp-dap-covers / cp-dap-accept.
  found: predicate returns the same boolean and the same order of checks; the FIRST failing branch is recorded in *CP-DAP-WHY*, the first uncovered source edge + merged coverage in *CP-DAP-GAP*, and the candidate handle/type in *CP-DAP-OBJ* — all from values the pass already computed (no second entget, no second path read).
  implication: acceptance, prior suppression, cleanup, cancellation and timing paths are unchanged.
- timestamp: 2026-10-29
  checked: emitted sample lines from the real accept path (analytical fixture).
  found: `DAP loại nét mới 4 [LWPOLYLINE]: khong-bam-taluy canh=(0.000,5.000)-(4.000,4.760) dai=4.007 phu=0` and `... khong-bam-day canh=(0.000,0.000)-(4.000,0.000) dai=4.000 phu=0`.
  implication: the next native log names the branch, the candidate, and the exact source edge with its covered interval.
- timestamp: 2026-10-29
  checked: the second native run's rejected candidate and first refused edge (user-supplied).
  found: `2973A26 [LWPOLYLINE]: khong-bam-taluy canh=(439267.849,2443076.624)-(439269.849,2443076.504) dai=2.004 phu=0`. The refused 2 m ~6% Taluy berm lies to the RIGHT of seed X=439265.900; every earlier gate passed.
  implication: the refusal is Taluy coverage, not an earlier contour type/closure/plane/ring/seed gate. The existing predicate requires coverage over the whole shared X interval without classifying real source contacts. Whether this particular uncovered native edge lies beyond a separating Taluy/bottom contact is still a hypothesis.
- timestamp: 2026-10-29
  checked: independent analytical reproduction in the existing evaluator (`case_dap_source_contact`): Taluy (0,4)-(10,0) and bottom (0,0)-(10,4) cross at (5,2); each seed-side face is a closed, straight, coplanar, simple loop containing its seed.
  found: BEFORE the fix the left face is refused with `khong-bam-taluy canh=(0.000,4.000)-(10.000,0.000) dai=10.770 phu=1x[0.000,5.385]` (RED). AFTER the fix both sides pass, including reversed and split source order and survey coordinates (440000/2443000). This is analytical geometry, NOT the Cọc 53 drawing and NOT a native replay.
  implication: the full-shared-interval coverage requirement is a real logical defect whenever the two selected sources meet inside that interval; the Cọc 53 instance is a hypothesis until the next native run.
- timestamp: 2026-10-29
  checked: conservative source-component derivation `cp-dap-face` (dap-audit.lsp) and its use in `cp-dap-valid`.
  found: only REAL intersections between the selected Taluy and selected bottom split the interval; no contact keeps the full original bounds; a collinear/inseparable or seed-aligned contact returns nil (`nguon-cham-khong-ro`), i.e. rejection. Arbitrary candidate crop, wrong frame, short rectangle and partial required edge still fail `khong-bam-taluy`/`khong-bam-day`; valid prior suppresses; a refused owned new result is the only one erased.
  implication: the fix is bounded by real source geometry, not by candidate vertices, a fixed range, a candidate cap or a relaxed tolerance; both new-result and prior-result paths still share the same boolean predicate.
- timestamp: 2026-10-29
  checked: third native run after the source-component patch; deployed `dap-audit.lsp`/`boundary-records.lsp` hashes (parent-supplied).
  found: identical `khong-bam-taluy canh=(439267.849,2443076.624)-(439269.849,2443076.504) dai=2.004 phu=0`, seed 439265.900/2443077.143, bset 39, total .688 s; both deployed modules match this repo.
  implication: the contact fix did not resolve the actual case and deployment drift is excluded. The actual ordered source/candidate paths are required before any further geometry decision.
- timestamp: 2026-10-29
  checked: new failure-only telemetry in `autolisp/functions/boundary-records.lsp` (stash at the two coverage branches, reset at validation start and on a nonpositive count, wrapped emission before cleanup) and `autolisp/functions/dap-audit.lsp` (`cp-dap-geom-path`, `cp-dap-geom-id`, `cp-dap-geom-print`).
  found: one block, only for an owned NEW Taluy/bottom coverage refusal: `[DAP-GEOM v1] seed=<9dp> lo=<9dp> hi=<9dp> face=(<9dp>,<9dp>)`; `[DAP-GEOM v1] candidate|taluy|day handle=... type=... layer=... elev=... space=...`; `[DAP-GEOM v1] path-candidate|path-taluy|path-day n=<count> [(x,y) ...]` with the validator's own order (closed candidates include the closing sample). All coordinates use `rtos` 2 9; no printer default.
  implication: the next native log can reconstruct the ACTUAL Cọc 53 topology offline without another rule guess. Successes, prior scans, cancellations, nonpositive counts, early branch failures and stale snapshots print nothing.
- timestamp: 2026-10-29
  checked: exact user-supplied `[DAP-GEOM v1]` data in `scratch/dap-coc53-rejected.json`; parent's independent Decimal/Shapely replay (attributed, not repeated here).
  found: candidate 2973AA6 is simple, seed-inside, same Model/LWPOLYLINE/elev-0 space; its last point (439267.925936555,2443076.585999239) closes to Taluy p0 along the EXTENSION of the first 1:2 slope, 0.076619350 m past the real kink, and it omits the 6%/2 m berm and true slope/toe; selected sources meet only at the true right toe; the berm-start gap is ~3.37 cm. Its left steps are on neither selected source.
  implication: the native candidate is genuinely wrong and the rejection is correct. The source-contact hypothesis is falsified for Cọc 53. Generation cause A (competitor among the other 36 actual set members) vs B (view resolution) is unresolved because those 36 are unknown.
- timestamp: 2026-10-29
  checked: new durable regression `case_dap_coc53_rejected` in `scripts/check_kl_export.py`; real `cp-dap-valid`/`cp-dap-accept` on the exact evidence (no mock geometry).
  found: GREEN as a NEGATIVE fixture. `made=0`; the exact first refusal is `khong-bam-taluy canh=(439267.849,2443076.624)-(439269.849,2443076.504) dai=2.004 phu=0`; the `[DAP-GEOM v1]` header, identities and the 19/4/51-point 9-decimal paths reproduce the user evidence; only the rejected new candidate is erased, both sources and the seed dot are untouched; validation reads each path once. The test does NOT assert a reconstructed "desired" contour and does NOT claim the other 36 paths close anything.
  implication: the actual native wrong result is now a durable offline regression, independent of `scratch/`.
- timestamp: 2026-10-29
  checked: one-shot failure-only capture `cp-dap-set-file`/`cp-dap-set-view`/`cp-dap-set-lines`/`cp-dap-set-print` (`dap-audit.lsp`) and its trigger in `cp-bo-run` (`boundary.lsp`).
  found: it runs only when an OWNED NEW result was rejected at a Taluy/bottom COVERAGE branch (`*CP-DAP-GEOM*`, `nnew <= 0`). It writes ONE file with the ACTUAL native boundary set (handle, role=job-taluy/job-day/other, raw DXF, poly OCS/bulges, ordered WCS vertices) and the request-time view snapshot (VIEWCTR/VIEWSIZE/SCREENSIZE/VIEWMODE/TILEMODE/CVPORT/VIEWDIR/VIEWTWIST/UCSORG/UCSXDIR/UCSYDIR/HPGAPTOL, radius, station). The path is always printed (`DAP đã ghi tập nguồn native: ...`; normally `%TEMP%\h566-dap-bset-<unique>.txt`). Open/write failures are reported, the handle is closed on success and on write failure, and no geometry/acceptance/count/cleanup state changes.
  implication: one native run supplies two missing signals: actual set members that could supply the candidate's closing extension/left steps, and request-time view scale. A matching member shows a possible competing path, not automatically an improper source; subpixel scale supports a resolution hypothesis but does not establish it without a controlled native comparison. Capture is failure-only, one file, no routine/success noise and no rejected-entity retention.
- timestamp: 2026-10-29
  checked: targeted and full offline suites.
  found: `case_dap_coc53_rejected`, `case_dap_set_capture`, `case_dap_rejection_reason`, `case_dap_source_contact`, `case_dap_acceptance_run`, `case_dap_source_extent`, `case_dap_source_acceptance`, `case_dap_acceptance_edges`, `case_dap_gather_captured_zone`, `case_dap_native_audit`, `case_dap_bset_audit`, `case_dap_bottom_guard` PASS; full `check_kl_export.py`, `check_low_line.py`, `check_cpdg_boundary.py --layout-only` (44 modules, `boundary-records.lsp` 400, `dap-audit.lsp` 261) and `check_kl_export.py --gui-routing-only` PASS. BOM + CRLF preserved on the AutoLISP modules; `boundary-records.lsp` unchanged this pass.
  implication: no acceptance/coverage/component/tolerance/seed change; the capture cannot alter the outcome. Native generation is still NOT fixed or verified.

- timestamp: 2026-10-29
  checked: the COMPLETE 40-source native capture (safe UTF-8 parse, parent-supplied) and the parent's independent source-face analysis.
  found: all 40 sources are straight; no selected edge supports the candidate's closing extension beyond its own Taluy kink at 1e-6; exact polygonize gives 41 faces and exactly one seed face covering the full selected Taluy incl. the 2.003596765818911 m berm; face bounds rel. Taluy start `(-0.65948208, -9.979154865, 20.1003852, 0.039568925)`; request view 1280x537, identity top, HPGAPTOL 0, R70 => `0.260707635 m`/vertical pixel and a `0.12931157 pixel` berm neck.
  implication: A is falsified for the observed closure and a real full closure exists in the actual set. B is now an evidence-backed generation hypothesis (subpixel neck + invented unsupported tiny closing extension), but native causation is still NOT proven; a controlled view A/B is required.
- timestamp: 2026-10-29
  checked: new view-only helper `cp-dap-view-box`/`cp-dap-same-xy` (`dap-audit.lsp`) and the one bounded retry in `cp-bo-run` (`boundary.lsp`).
  found: the fit takes the ACTUAL selected Taluy and bottom clipped to the validator's shared X interval, then ONE fixed peer pass against that box only; exact duplicates of the required sources and the print frame add nothing. On the durable fixture the box is exactly the parent's independent face bounds `(439255.189835125, 2443072.645154049)-(439275.949702405, 2443082.663877839)`, width 20.760 m, height 10.019 m; existing `cp-zoom-box` margin 1.038 m gives a 12.095 m view and the 3.37 cm neck 1.50 px, while the full bottom (91.49 m x 29.24 m) and frame (76.8 m x 59.4 m) never enter. The retry is gated on DAP + owned coverage refusal + exactly 0 kept + idle host + restorable opening view; it reuses the same `pick`, `bset` object/order, `cp-bo-one`/`cp-bo-try` tokens, HPGAPTOL 0 and `cp-dap-accept`; the fresh anchor is taken AFTER cleanup; no loop exists.
  implication: the view change is bounded, local and evidence-derived, and cannot relax acceptance, sources, seed, radius or ownership. Offline tests prove the protocol and box, not native resolution.
- timestamp: 2026-10-29
  checked: new durable regression `case_dap_view_retry` with `tests/fixtures/dap_coc53_set.json`; scoped DAP suites.
  found: the real captured geometry (Taluy, bottom, closure peer, frame + exact duplicate sources) fits the independent face bounds and excludes full-bottom/frame inflation; a duplicate cannot change the box. Declared native answers prove, in the real `cp-bo-run` wiring: same two requests/seed/bset order/tokens, HPGAPTOL 0 on both, first wrong erased before the fresh anchor, retry accepted only through `cp-dap-accept`, view-only retry marker once, opening view restored, sources/sysvars untouched. Wrong-again, no-fit, busy-zoom, busy-native, cancel and erase-failure are all bounded at <=2 requests with no third and no unowned deletion. `case_dap_coc53_rejected`, `case_dap_set_capture`, `case_dap_acceptance_run`, `case_dap_rejection_reason`, `case_dap_source_contact`, `case_dap_source_extent`, `case_dap_source_acceptance`, `case_dap_acceptance_edges`, `case_dap_gather_captured_zone`, `case_dap_native_audit`, `case_dap_bset_audit`, `case_dap_bottom_guard`, `case_dap_complete_cell`, `case_dap_worker_timings` PASS.
  implication: the protocol invariants are pinned offline; native resolution and the manual A/B remain PENDING. `boundary-records.lsp` is unchanged this pass (still 400 lines); `dap-audit.lsp` 331/400; layout/loader PASS.

## Resolution

root_cause: REJECTION VERIFIED CORRECT. The native candidate `2973AA6` does not follow the selected Taluy `256F623`: its closing edge is an unsupported tiny extension past the real Taluy kink, it omits the actual 6%/2 m berm and true slope/toe, and its left steps are on neither selected source. The COMPLETE 40-source native set falsifies A: every path is straight, no selected edge supports the closing extension at 1e-6, and exact polygonize yields exactly one real seed face covering the FULL selected Taluy incl. the 2.003596765818911 m berm. The actual closure therefore exists; the native result invented its own closing extension. The best generation explanation is (B) view-resolution loss: the captured view makes the 3.37 cm berm-start neck `0.129 pixel`, which is an evidence-backed HYPOTHESIS, NOT native-proven causation. The offline source-contact defect (below) is real and its fix is retained, but it is FALSIFIED as this refusal's cause. No acceptance/coverage/component/tolerance/source/seed rule changed.
fix: (1) Retained prior work: `cp-dap-valid` keeps its boolean contract/order and the failure-only `*CP-DAP-WHY*`/`*CP-DAP-GAP*`/`*CP-DAP-OBJ*` capture; `cp-dap-face` keeps the seed's real source component; `cp-dap-accept` prints one line per dropped OWNED NEW result and the `[DAP-GEOM v1]` block at a coverage refusal; `cp-dap-set-print` remains the failure-only capture. (2) New `cp-dap-same-xy` + `cp-dap-view-box` (`dap-audit.lsp`, view-only): the box is the ACTUAL selected Taluy and bottom clipped to the validator's shared X interval, plus ONE fixed peer pass admitted against that box only; exact duplicates of the required sources, the full bottom and the print frame cannot inflate it. (3) New one bounded retry in `cp-bo-run` (`boundary.lsp`): only for DAP after the ORIGINAL owned coverage-refused result was fully cleaned (`nnew = 0`), the host is idle, and the opening view was snapshotted. It fits the view once with the existing `cp-zoom-box`, then reruns the SAME `pick`, the SAME `bset` object/order, the SAME native tokens, HPGAPTOL 0 and the SAME `cp-dap-accept`; the fresh anchor is taken AFTER the rejected output is gone. No second retry, no retry on busy/cancel/erase-failure/unsupported fit. One bounded `[DAP-RETRY v1]` marker plus one outcome line; routine success logs stay quiet. (4) New `tests/fixtures/dap_coc53_set.json` (real Taluy, bottom, closure peer, frame) is the fixture input; `scratch/` is not a runtime test dependency. No source geometry or acceptance decision changed; user radius, osnap/layer/gap and the opening view restore are untouched.
verification: OFFLINE PROTOCOL ONLY; native resolution is NOT verified. `case_dap_view_retry` GREEN: the fit equals the parent's independent actual face bounds `(439255.189835125, 2443072.645154049)-(439275.949702405, 2443082.663877839)` (20.760 m x 10.019 m), excludes full-bottom/frame inflation, and the existing 5% margin gives a 12.095 m view where the 3.37 cm neck is 1.50 px; exact duplicates cannot change it. In the REAL `cp-bo-run` wiring the two requests carry the same seed/bset order/tokens, HPGAPTOL 0 on both, the first wrong output is deleted before the fresh anchor, and only the validator-kept retry increments `nmade`; `wrong-again`, `no-fit`, `busy-zoom`, `busy-native`, `cancel` and `erase-failure` stay bounded at <=2 requests with no third and no unowned deletion; sources/sysvars/opening view stay restored. Exact Cọc 53 negative replay, capture, acceptance, worker-timing and all older DAP suites remain GREEN. Full `check_kl_export.py`, `check_low_line.py`, `check_cpdg_boundary.py --layout-only` (44 modules, `dap-audit.lsp` 331, `boundary-records.lsp` 400, `boundary.lsp` 599 soft-limit) and `check_kl_export.py --gui-routing-only` PASS. BOM + CRLF preserved. Native UAT PENDING; no native generation fix is claimed.
files_changed:
- D:/cty566/kcs-tool/autolisp/actions/boundary.lsp
- D:/cty566/kcs-tool/autolisp/functions/dap-audit.lsp
- D:/cty566/kcs-tool/scripts/check_kl_export.py
- D:/cty566/kcs-tool/tests/fixtures/dap_coc53_set.json
- prior retained: D:/cty566/kcs-tool/autolisp/functions/boundary-records.lsp

## Coordinator safety verification

- Added a RED counterexample after the initial contact patch: a selected Taluy retracing the same sloped line in X could obtain a guessed local interval and pass. X intersection positions do not identify components for a backtracking source.
- `cp-dap-face` now refuses X direction reversals when internal contacts would shorten the interval, while allowing reversed monotone chains and vertical stair legs. When there are no internal contacts, original full-span behavior is preserved.
- The new backtracking-source regression is GREEN, together with contact positives on both sides/reversed/split/survey, exact wrong-frame rejection, old acceptance/cleanup, rejection-reason and mandatory-source-bound checks. No native resolution is claimed.
- Source comments distinguish preserved type/plane/ring/seed checks from the new source-component coverage interval. Original bounds remain on sides without a real source contact.

## Coordinator capture safety checks

- Capture paths now use native `vl-filename-mktemp` with a unique suffix instead of overwriting a fixed text file; repeated-capture regression verifies distinct paths.
- Request-view sampling is caught independently: a failed advisory getvar cannot abort result validation, HPGAPTOL restoration or owned Undo closure. A real-worker regression simulates this failure.
- Temp-name, open, write and close failures are reported without a false success message or any change to geometry/cleanup. Exact Cọc 53 negative replay, capture/error paths, source acceptance, worker timing and loader/layout checks PASS after these safeguards.
- No native generation/acceptance correction is claimed for Cọc 53. The next run must supply the actual source-set file.

## Coordinator retry verification

- Independently invoked the real `cp-dap-view-box` on ALL 40 parsed native members, not only the minimal persistent fixture: the fitted box is `(439255.189835125,2443072.645154049)-(439275.949702405,2443082.663877839)`, matching the full-source face bounds. With the existing view margin, the 3.37 cm neck is approximately 1.497 vertical pixels at the captured 537-pixel viewport. This is geometry/view arithmetic, not a native BOUNDARY success.
- Added a RED retry-error case where setting HPGAPTOL changes it before returning a caught failure; fixed the refusal path to restore the saved value before continuing. The regression is GREEN.
- Added a missing retry-marker case; native retry now requires a live `retrylast` immediately before issuing the request, so an unknown anchor never creates unowned retry geometry.
- Targeted bounded-retry, exact Cọc 53 negative, real acceptance, failure-capture, mandatory-source bounds and captured-zone performance checks PASS after these safeguards. No native verification or deployment was performed.

## Next needed native evidence (ONE manual A/B run, same station)

This is the explicit bounded A/B checkpoint. The ORIGINAL first pass is
unchanged: same seed, same selected source set, same native token stream, same
`HPGAPTOL=0`, same `2R` station view, same radius, same ownership/cleanup, and
the same strict validator. Only if that first pass produces an OWNED coverage
refusal that is fully cleaned, the run makes at most ONE extra native attempt in
a view fitted to the actual local sources. No loop exists.

Deploy `autolisp/functions/dap-audit.lsp` and `autolisp/actions/boundary.lsp`
through the normal C:/h566 workflow (the already deployed `boundary-records.lsp`
is unchanged this pass), reload H566, and rerun Bo lớp đắp at the same Cọc 53
station. Return:

1. Every `[DAP-GEOM v1]` line and the ONE `[DAP-RETRY v1] box=...` line,
   verbatim.
2. Every `DAP loại nét mới ...`, `DAP kiểm tra Taluy/đáy`, `DAP thử lại ...`,
   `CPDG chưa bo vùng` and `[H566 time]` line.
3. The capture file path printed as
   `DAP đã ghi tập nguồn native: <path>` (normally
   `%TEMP%\h566-dap-bset-<unique>.txt`). If opening/writing fails, send the
   printed `DAP không mở được...` / `DAP lỗi ghi...` line.

How to read the outcome:

- First attempt unchanged and accepted: the retry does not exist; nothing about
  B is learned, and the original behaviour is preserved.
- First attempt refused, retry accepted by the SAME validator: strong support
  for B (view resolution) in this drawing; the accepted result is still the
  user's to approve, and its numbers must still be checked.
- First attempt refused, retry refused again: B remains unproven, both owned
  outputs were cleaned, and no acceptance/source/seed rule was relaxed.
- No `[DAP-RETRY v1]` after a refusal means the retry gate refused: unsupported
  local fit, busy host, canceled/erase-failed cleanup, or no restorable opening
  view. The message names which.

The fit uses the ACTUAL selected Taluy and bottom clipped to the validator's
shared X interval plus real closure peers. It is local (about 20.8 m x 10.0 m on
this drawing), deliberately excludes the 91.5 m bottom extent and the print
frame, and is NOT a general zoom rule for other first passes. Native
verification and the user checkpoint remain PENDING; no generation fix is
claimed.

## Existing source observations

- cp-dap-path / span / covers / valid / accept / taken live in autolisp/functions/boundary-records.lsp (now ~lines 140-310; module at the hard 400-line budget).
- cp-dap-fail / cp-dap-gap / cp-dap-face / cp-dap-geom-print, the failure-only capture (cp-dap-set-file / cp-dap-set-view / cp-dap-set-lines / cp-dap-set-print) and the view-only fit (cp-dap-same-xy / cp-dap-view-box) live in autolisp/functions/dap-audit.lsp (loaded before boundary-records; now 331/400 lines). cp-dap-face is the only decision helper there; it splits the required X interval at REAL Taluy/bottom intersections and refuses an inseparable contact. cp-dap-view-box never decides.
- cp-dap-valid has TWO callers: native-new cp-dap-accept and prior-result cp-dap-taken; both share the same strict validation semantics, including the new required-span component.
- Current strict predicate was introduced for an EXACTLY CAPTURED old wrong frame/bottom contour. That earlier case is at different survey coordinates (435468...), with 9 sources; the present case is 439265... with the COMPLETE 40-source set captured.
- Read docs/autolisp.md before changes. Keep pocket -> mandatory job Taluy+actual bottom -> fixed bc-union(out) -> single peer pass; never recursive expansion, invented caps/gaps, increased tolerance or seed/zoom changes.

## Boundaries

GSD debug, source/offline only. No AutoCAD/GUI/COM/MCP/DWG access, no native TEMP capture read (only the safe parsed JSON), no deployment C:/h566, no git add/commit/push/branch/reset/stash/index edits, no new dependencies, no source data edits. This pass changes only `autolisp/actions/boundary.lsp`, `autolisp/functions/dap-audit.lsp`, `scripts/check_kl_export.py`, the new durable fixture `tests/fixtures/dap_coc53_set.json` and this session. `autolisp/functions/boundary-records.lsp`, `screenshots/4.png`, `scratch/dap-coc53-rejected.json`, `scratch/dap-coc53-set.json`, the index, docs, config/STATE, the old performance session and prior task artifacts are untouched (all unstaged prior work is preserved).

Native user checkpoints are manual. This log is a FAILURE report, not native approval. Do not claim a closed source region solely from the image or accept a candidate merely because it contains the seed. The analytical source-contact fixture is NOT the Cọc 53 drawing and NOT evidence that its Taluy and bottom meet.
