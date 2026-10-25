---
status: awaiting_human_verify
trigger: "tốc độ đăng ký chậm, có cải thiện cái này được không?"
created: 2026-10-23
updated: 2026-10-25
offline_verification: passed
native_uat: pending
---

## Current Focus

hypothesis: Latest indexed native run: 302 resolved / 297 accepted, total140.157s, index build51.953s, pure matching63.422s of69.672s, source boxes14.891s, dots/tags3.485s. Single zone0.906s includes index0.187s and dots0.016s. The index improves placement but expensive recursive sort-key calculations and guide/anchor cross-products remain. Restrict this pass to caching identical midpoint sort keys and an exact sorted TK sweep; do not infer which part of pure matching dominates without native attribution.
test: RED 99-box index made10436 midpoint calls; GREEN198, identical ordered rectangle/axis query outputs. At128 guides/anchors the unchanged cp-st-tk-hit oracle made16512 subtraction calls vs510 for sorted sweep, with exact output equality; random/signed/duplicate/empty and 1e-6 edge fixtures pass and bounded subtraction work is linear after sorting. All five offline checkers PASS, including retired/new tags, all32 attempts, changed geometry and Escape; native time/geometry/Undo still manual.
expecting: Preserve exact station/guide/Text TK identity, original upper endpoint vs calibrated axis, source visibility and immutability, all 32 measured tag-clearance attempts and their ordering, failed-attempt cleanup, repeat ownership and one-command Undo. Geometry stays scoped to one tag call. No tolerance widening; native timing/clearance/Undo for this next change remain manual.
next_action: User manually APPLOADs the LSP with [khoa-hop-quet-TK] on a disposable work copy and repeats bulk/single zones. Return index-build, pure/enclosing matching, dots/tags and total times plus accepted/refused identities; verify actual clearance/Undo. No native speed prediction from offline counts; tolerance-table, row and diagnostic cross-products still remain. No host/agent or new stage/commit/push; previous commit-all authorization is complete.

## Symptoms / Native Evidence

expected: Multi-section H566 Đăng ký completes faster without changing accepted/rejected sections or source geometry.
actual: User reports slow registration. Supplied log registers 42 sections, reports many station-X and signed Text TK-X mismatches, and refuses KM121+380.00 because all 32 H566 label positions are blocked by A210BE/LWPOLYLINE on Diachat TN.
errors: No crash. Some guides remain unregistered; refusal diagnostics are data, not permission to relax geometric checks.
timeline: Reported after the user confirmed GetXData fixed registered-centre reading and explicitly committed that work (b185ac8, c0e46f4).
reproduction: User manually runs H566 -> captured window -> Đăng ký on the KM121 drawing. No native elapsed registration total was supplied. ZOOM 0.031s/0.031s/0.000s, marker selection 0.125s, names/raw/decode 0.000s.

## Boundaries

- Source/offline only; no AutoCAD, DWG, GUI, host COM/MCP, external AI CLI or peer-host access. No new/replacement agents; prior cancelled agent remains cancelled.
- No staging, commit, push, reset, checkout or stash. Prior commit-all authorization is complete.
- Native checkpoints stay manual; never infer geometry/Undo acceptance from command output alone.
- Preserve source-read policy, H566REG V2, original handles/layers/XYZ, exact captured-zone and circle/radius consumers, current-layer/current-space/Undo/error cleanup.
- Preserve one UTF-8 BOM and CRLF in LSP/DCL; do not touch src/kcs_cli/main.py (SHA256 ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689).

## Related Sessions

- h566-drawing-still-slow.md: GetXData bulk marker reader; user-confirmed centre stage 20.704s -> 0.219s, not a registration benchmark.
- h566-many-sections-slow.md: existing command-local obstacle boxes and evidence reuse; real tag sizes and stale-marker cache safety are mandatory.

## Evidence

- Initial working tree clean on v1.4 at c0e46f4. GSD debug initialized with @opengsd/gsd-core 1.18.0.
- Caller trace: GUI Đăng ký -> c:GIUAK98 -> cp-st-dongs/cp-st-resolve, one obstacle-box cache and cp-reg-marks, then cp-reg-one per resolved row. cp-reg-one -> cp-reg-dot twice + cp-reg-tag-put -> cp-reg-blocker/cp-reg-obst-p up to 32 times.
- Baseline cp-reg-dot verified each new SOLID with named-app entget. Baseline cp-reg-obst-p read overlapping entities and tb-segs anew for every label attempt. These were code-level repeated reads, not yet proven native dominant stages.

## Fix / Offline Verification — 2026-10-24

- cp-reg-dot reuses cp-reg-com-ed (GetXData/metadata) to verify its newly created owned SOLID. API or invalid-envelope failure falls back to named-app entget. A successful read lacking H566REG still deletes the undurable dot, as before. No source-guide read policy or schema change.
- cp-reg-tag-put dynamically binds *REG-GEOM* for this single placement call only. cp-reg-obst-p lazily decodes an object only after its real box overlaps a candidate, retains its straight segments including the closing edge, and reuses them across retries. Nil/unsupported/error geometry remains a conservative whole-box blocker. The next tag call starts fresh, and normal/Esc unwinding releases the cache. Nothing persists across sections/commands.
- Segment traversal now stops at the first intersection with vl-some; bbox padding, actual text boxes, obstacle ordering/first-blocker identity, all 32 placements and atomic failure cleanup are unchanged. No heuristic search radius or obstacle exclusion.
- RED normal-dot regression: old code issued one named-app entget instead of zero. GREEN direct/wrapped COM output uses zero entget; forced API/wrong-app errors use exactly one named-app fallback; missing XDATA deletes the created dot.
- RED blocked-polyline regression: 32 decodes, 4128 segment tests, 32 actual tag creations/removals. GREEN: one decode, 32 segment tests, still 32 tag creations/removals and the same Diachat TN refusal. These are bounded synthetic work counts, NOT native speed factors.
- Straight/curved/filled/decoding-error obstacles remain blocked conservatively. A second call using changed geometry on the same entity succeeds at the first valid position (two edge tests), proving the cache does not escape its call. Injected Escape after the first blocked attempt confirms a populated cache unwinds.
- Existing mixed-size old tag, wide current text, closing-edge/frame, source immutability/visibility, duplicated ownership, repeat registration, failed-dot/tag cleanup and Undo/consumer tests all pass. X/TK mismatch resolver is untouched.
- Registration now prints doc-mau-va-hieu-chuan, ghep-ly-trinh-dong-TextTK, mo-Undo-va-doc-hop-vat-can, doc-marker-cu, tao-cham-va-dat-nhan, dong-Undo-va-tra-cai-dat and tong-dang-ky. The total encloses all phases and is not additive. GUI timing begins at command entry; command-line timing can include manual prompt waits. The many-section command regression requires these labels with a numeric synthetic clock; this checks instrumentation, not native speed.
- Final commands PASS: uv run --no-sync python -X utf8 scripts/check_kl_export.py; scripts/check_cpdg_boundary.py; scripts/check_low_line.py; git diff --check. LSP one BOM, 8804 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. Protected CLI hash unchanged. No host access, agent dispatch, staging, commit or push.

## New Native Baseline and Second Optimization — 2026-10-24

After committing the full ActiveX migration (1dc3b9c, tracking 8a219c5), the user supplied a registration run with 300 resolved rows and 295 accepted:

| Stage | Native baseline |
|---|---|
| Matching station / guide / Text TK | 331.015s |
| Open Undo and read obstacle boxes | 16.672s |
| Old-marker scan, zero candidates | 0.109s |
| Dot creation and tag placement | 426.594s |
| Close Undo / restore settings | 0.000s |
| Total enclosing all stages | 774.390s |

Five labels exhausted all 32 placements: KM123+400.00 (DienTKTN polyline), KM123+200.00 and KM122+800.00 (00-DPC INSERT), KM122+600.00 (DienTKTN polyline), KM121+380.00 (Diachat TN polyline). Numerous KM121 station-X / signed TK-X mismatches were also reported. These refusals are not authorization to weaken evidence or remove obstacles.

Confirmed source/offline causes and fixes:

- `cp-st-resolve` called `kg-near` for each station/guide pair; each call searched the complete nearest-distance association list. `kg-near-xs` instead tests the existing tolerance-table entries directly once per station/row, using identical signed arithmetic, half-neighbour spacing and single-X 1e-3 fallback. Candidate entity order, row banding, tied ambiguities and diagnostics remain unchanged.
- Identical pure Text TK evidence is confirmed once per guide within this resolver invocation and reused in both passes. `cp-st-tk-hit` stops on the first exact 1e-6 match. No evidence cache crosses resolver invocations.
- During `cp-reg-one`, every owned TAG was looked up in the whole `*REG-OBS*` list for every section. New tags accumulate at the end of that large list. `*REG-TAGS*` is a separate command-local list of the same measured tag boxes, in marker order. It includes old tags outside the captured zone, removes retired sets, and appends newly measured tags. No per-tag lookup in all source boxes is needed.
- Old-tag measurement failure stops before marker creation instead of losing a blocker. A new tag's cache box is validated BEFORE retiring its previous set; failure removes only the new attempt and leaves old markers intact. The cache is dynamically local to c:GIUAK98 and cleared on normal/error paths. The existing per-tag-only geometry cache is unchanged.
- `cp-reg-blocker` now exits on the first blocker instead of traversing the unused remainder. Actual text creation/measurement, padding, object order and all 32 positions remain intact.
- Native output identifies this revision with `[tra-bang-1-luot]`. `doc-hop-nhan-cu` is timed separately after `doc-marker-cu`, so box-cache preparation is not mistaken for slow GetXData.

Reproduction/checks:

- New `scripts/check_h566_registration_perf.py` went RED before production edits: numeric association steps 1300/9800 at 12/24 guides, TK tests 24/48, and 67880 whole-obstacle lookup steps at 16 registered sections plus 512 background boxes. GREEN: both repeated association counts zero and TK tests 12/24, with identical explicit matched rows, 3 markers per section and immutable sources. Counts are not native seconds or speedup ratios; other quadratic pure loops remain.
- Threshold equivalence covers empty/single/duplicate X, signed offsets, neighbour midpoints/edge residuals and X near 423501.8, compared against the unchanged `kg-near` oracle. Tests also cover an unreadable old tag, failed new cache read preserving the complete old set, and batch-cache release.
- Existing distant wide-tag clearance and retired-box regressions now exercise the new cache path. All existing 32-placement, varied text-size, frame/closing-edge/contact, source visibility/immutability, strict pairing/duplicate, current-space and mocked Undo assertions still pass.
- PASS: `uv run --no-sync python -X utf8 scripts/check_h566_registration_perf.py`; `scripts/check_h566_activex.py`; `scripts/check_kl_export.py`; `scripts/check_cpdg_boundary.py`; `scripts/check_low_line.py`; `git diff --check`. LSP/DCL retain exactly one BOM and zero bare LF; no production entget remains; protected CLI hash unchanged. No dependencies, host access, agents or stage/commit/push.
- GSD debug was initialized and the existing record continued inline; agent dispatch and symptom re-questioning were skipped under existing boundaries and the already sufficient native log.

## Latest Native Timing Feedback — 2026-10-24

The user manually reran registration and asked whether further acceleration is possible:

| Stage | Previous native run | Latest native run |
|---|---:|---:|
| Matching station / guide / Text TK | 331.015s | 81.781s |
| Open Undo and read obstacle boxes | 16.672s | 15.375s |
| Old-marker scan | 0.109s | 0.125s |
| Old-tag boxes (new separate timer) | not separate | 0.000s |
| Dot creation and tag placement | 426.594s | 197.140s |
| Close Undo / restore settings | 0.000s | 0.000s |
| Total enclosing all stages | 774.390s | 294.421s |
| Resolved / accepted | 300 / 295 | 302 / 297 |

Elapsed total is about 62% lower, but counts differ: this is indicative improvement, not a controlled identical-workload benchmark. The same five labels exhausted all 32 placements: KM123+400.00 (A6CBB2, DienTKTN), KM123+200.00 (7EF53B, 00-DPC INSERT), KM122+800.00 (7EF522, 00-DPC INSERT), KM122+600.00 (A6AD47, DienTKTN), KM121+380.00 (A210BE, Diachat TN). Strict station-X/signed TK-X refusals remain. Do not waive them. Dots/tags now account for about 67% of total; within-stage native attribution is not measured. Timing feedback alone does not accept native geometry or Undo.

## Further Narrow Optimization / Offline Verification — 2026-10-24

- `cp-reg-blocker` builds the padded window once from the actual measured candidate box and uses existing `bc-meet` before `cp-reg-obst-p`. Inclusive contact and pad arithmetic are unchanged; the original ordered obstacle list and exact geometry predicate remain. No guessed 32-position envelope, distance cutoff, spatial index or persistent geometry cache.
- RED disjoint geometry-entry calls: 9184 for 16 synthetic sections and 512 background boxes; GREEN zero. The boxes are still visited by the broad phase: this does NOT mean zero obstacle work or that the algorithm is now sublinear. The main checker still requires all 32 real create/measure/remove attempts for blocked straight/curved/filled/read-error fixtures.
- `cp-st-resolve` reuses `rowxs`, `rowgs` and the existing tolerance table only when the immediately preceding band's two bounds are exactly equal. `lastband` is a local, reset per invocation; changing or returning to another band recomputes. Guide order, individual text X checks, TK membership, tied ambiguity refusal and source visibility are unchanged. No multi-band cache or geometry retention.
- RED band tests 144/576 and tolerance builds 13/25 at 12/24 same-band guides; GREEN 12/24 and 2/2, with explicit identical resolved rows. Changed-band/revisited-band ordering and a second resolve with fresh guide identities pass. Other quadratic matching work remains; no global linearity claim.
- `cp-st-dongs` now separately times `doc-hop-dong-goc`, `doc-truc-dong-goc`, `doc-ly-trinh-va-TextTK`, and `ghep-bang-chung-thuan`. It builds the same evidence once in the existing dynamically local `*ST-EV*`. The enclosing matching timer is unchanged. Revision marker: `[loc-hop-do-thuc]`.
- The boundary checker initially failed its exact source-text assertion requiring the old nested `(cp-st-gs (bc-records dlay))` expression. Timers split that expression without changing flow; the assertion now checks both actual calls plus the once-built local evidence. It then PASSed. No runtime failure was hidden.
- PASS: all five offline checker commands and `git diff --check`. Encoding: LSP one BOM, 8882 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. No production entget. Protected CLI SHA256 remains ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689. No dependencies, host/agent access or stage/commit/push.

## Bulk vs Single Zone Native Evidence — 2026-10-24

The user explicitly identified these as a many-station zone versus a one-station zone:

| Stage | Bulk zone | Single-station zone |
|---|---:|---:|
| Guide boxes | not supplied separately | 0.125s |
| Guide axes | not supplied separately | 0.000s |
| Station / Text TK reads | not supplied separately | 0.281s |
| Pure matching | 58.969s | 0.000s |
| Enclosing matching | 65.313s (300 resolved) | 0.406s (1 resolved) |
| Open Undo / obstacle boxes | 14.687s | 0.157s |
| Old markers (zero candidates) | 0.125s | 0.109s |
| Old tag boxes | 0.000s | 0.000s |
| Dots / tag placement | 135.906s | 0.016s |
| Total | 216.031s | 0.688s |
| Accepted | 295 | 1 |

The same five bulk labels exhaust all32 positions, with the same first blockers as before. Signed X/TK mismatch refusals also remain. A small captured zone can include more than one station-like text; strict identity still decides which one passes. These are not identical-workload timings; do not promise `0.688 * 300` or extrapolate an index speedup from them. Pure matching is about 90% of the enclosing bulk matching time: the size penalty is not just COM/source reads. Printed Undo/source assurances are not acceptance evidence.

## Exact Measured-Box Index / Offline Verification — 2026-10-25

- `cp-reg-box-index/node/hits/query/band` build a balanced alternating-axis hierarchy of actual measured boxes. Leaves hold at most eight items. Each item carries a unique input ordinal; sorted query results preserve original order and duplicates even when boxes/centres are identical. Bounding unions and inclusive intersection use no scale/tolerance adjustment, guessed search radius or proxy geometry. Invalid input boxes stop instead of disappearing.
- `c:GIUAK98` builds one source-box tree for a captured GUI batch. `cp-reg-one` no longer rebuilds/copies the full source list for every station. Current TAG boxes retain the existing ordered prefix; newly added source-cache TAG entries retain their previous append order. Retired names mask the static tree only after a replacement passes all checks. Existing new-box validation still precedes retirement; failures leave old drawing/registration intact. Non-indexed/manual contexts retain the old flat path.
- Each actual measured trial box queries the tree only after testing the original TAG/new-box prefix, excluding the same own guide/old set and prior retired markers. Exact `cp-reg-obst-p` runs unchanged on survivors. Lazy geometry and closing edges still live only within one tag call. Wide tags, closed frames, supported/unsupported geometry, contact and all32 real attempts retain their policy.
- The same box helper indexes the resolver's eligible station-label boxes once. Horizontal column overlap queries return the exact original ordered column members; row banding, nearest-X tolerance table, Text TK checks, ambiguity/diagnostics and guide discovery remain unchanged. The index is a `cp-st-resolve` local, not a drawing/geometry cache.
- RED/GREEN: 16 stations + 512 backgrounds produced 18400 whole-cache record visits / 8192 background bbox tests before, 480 / 1 after. The remaining record visits are small TAG overlays. Query build/geometry work is not zero and there is no global sublinear or native speed-ratio claim.
- Column lookup RED label-bound reads: 492/1848 at 12/24 stations. GREEN repeated lookup reads 210/420, with one-time construction separately visible at 466/1176. Index overhead can exceed savings on tiny inputs. The 96-station fixture has 1680 repeated bound reads plus 7556 construction reads. Other cross-products remain, including tolerance scans, TK confirmation, guide banding, output deduplication and diagnostics.
- Fixed-seed exhaustive ordered flat oracles cover duplicate identical records, reversed input, wide/zero-size boxes, boundary contact and open-ended axis queries. Indexed registration output is compared to the unchanged flat path through successful/repeated replacements and blocked failures, including a wide retired TAG whose stale box would block another station. Added/new tag caches contain live entries; row exclusions unwind. All32 curved/straight/filled/read-error, source geometry change and Escape cases also run through the indexed blocker path. The new-cache-read failure test now uses the index and preserves the complete old registration.
- One new empty-index assertion initially expected Python `None`; the bounded evaluator represents `mapcar` of nil as an empty list. The assertion was corrected to accept Lisp-false, without a production logic change. All five offline checkers PASS. No failing native result was hidden.
- Added revision marker `[chi-muc-zone]` and separate `lap-chi-muc-hop-vat-can` timer so tree construction cost is not hidden in matching/tag timing. Index/overlays/drop masks are command locals cleared on success/error; exclusion list is row-local. GSD continued inline without agents/questions because the existing boundaries and logs are sufficient.
- Integrity: `git diff --check` PASS; LSP one BOM, 8949 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. No production entget. Protected CLI SHA256 remains ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689. No dependencies, host/agent access or stage/commit/push.

## Indexed Native Feedback and Cached Keys / TK Sweep — 2026-10-25

| Stage | Indexed bulk (302 resolved / 297 accepted) | Indexed single (1 accepted) |
|---|---:|---:|
| Pure matching | 63.422s | 0.000s |
| Enclosing matching | 69.672s | 0.406s |
| Obstacle boxes | 14.891s | 0.172s |
| Old markers (zero candidates) | 0.125s | 0.125s |
| Old tag boxes | 0.031s | 0.000s |
| Build box index | 51.953s | 0.187s |
| Dots/tags | 3.485s | 0.016s |
| Total | 140.157s | 0.906s |

The same five blocked labels and first blockers remain. The index accelerates queries/placement, but its construction is now expensive. Pure matching did not improve in this run. Prior run was300/295, not302/297; single zones also differ, so these are not controlled benchmark pairs. Include construction cost when comparing placement phases; timing alone does not accept clearance/Undo.

This bounded follow-up changes only:

- `cp-reg-box-index` stores the identical X/Y midpoint sort keys beside each measured box and unique ordinal. `cp-reg-box-node` compares those cached numbers rather than repeatedly calling `bc-mid` for every comparator at every recursive level. Box extents, partition axes, unique tie ordering and query results are unchanged. RED99-box fixture10436 midpoint calls; GREEN198. One-time label-bound construction reads at12/24/96 fell466/1176/7556 ->250/500/2000, while query reads stay210/420/1680. Tree sorting itself remains recursive; no claim of eliminating all construction cost.
- `cp-st-tk-xs` sorts guide/anchor X lists and sweeps them monotonically using exactly `(- (- guide-X anchor-X) tkoff)` and the existing inclusive1e-6 check. A matching anchor remains available for another guide. Duplicate Xs add no identity because the caller only uses X membership; actual guide identities/order/ambiguity handling remain unchanged. The unchanged `cp-st-tk-hit` stays as the independent oracle. Empty lists and nonnumeric offsets remain refused, no endpoint tolerance is widened, and no inverse `text-X + offset` arithmetic is substituted.
- RED resolver still called the per-guide anchor scan at12/24/96 guides. GREEN uses the sweep;128 guides/anchors require510 subtraction calls instead of16512 for the original oracle. Fixed-seed tests compare exact admitted X sets for reversed orders, duplicates, empty inputs, signed/zero/large offsets, coordinates near423501.8 and both sides of1e-6. Work bound is2*(guide count + anchor count) subtractions after sorting. Other matching cross-products remain; these counters do not establish which native substage dominates.
- All five offline checkers PASS on final production changes; the performance checker also passes the final128-guide count assertion. Ordered box queries, wide retired/new tags, atomic new-box-read failure, all32 attempts, unsupported geometry, source changes, Esc unwinding, strict station/TK pairing and source immutability remain covered.
- Revision marker `[khoa-hop-quet-TK]`. No additional framework, dependencies, spatial/numeric tree design, agent or host access. No staging/commit/push. CLI hash unchanged; LSP one BOM,8963 CRLF,zero bare LF; DCL one BOM,348 CRLF,zero bare LF; no production entget; git diff --check PASS.

## Native UAT — pending for cached keys / TK sweep

User manually APPLOADs autolisp/hoang_566.lsp on a disposable work copy, confirms `[khoa-hop-quet-TK]`, and repeats bulk/single zones with the same samples/window as practicable. Return `lap-chi-muc-hop-vat-can`, pure/enclosing matching, dots/tags and total timings, accepted/refused identities, actual tag clearance and one-command Undo observations. Latest measured baseline140.157s bulk /0.906s single; no native timing exists for this newer revision. No host checkpoint is auto-approved. GSD state is tracked; no handoff file is needed.

## Commit All — 2026-10-25

- The user's new `commit all` request separately authorized staging and committing the current changes on `v1.4`; the no-stage/commit notes above describe the preceding debugging passes. No host access, agents, push, reset, checkout or stash were authorized or used.
- Execution commit: `2999e3813efdf64dbb023d12d4288fc821f8d9c8` — `perf(autolisp): accelerate H566 batch registration`. Includes the AutoLISP optimizations, three checker files, existing culvert-joint documentation corrections, and planning records (seven files).
- All five offline checkers were rerun and PASS before committing, as did `git diff --check`. GSD Quick Tasks row 81 records the actual execution commit.
- Native timing/clearance/Undo acceptance for `[khoa-hop-quet-TK]` remains pending. The commit does not constitute native acceptance.
