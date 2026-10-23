---
status: awaiting_human_verify
trigger: "trong autolisp, hiện tại khi tôi vẽ hình lisp chạy rất lâu, fix cho tôi"
created: 2026-10-23
updated: 2026-10-23
offline_verification: passed
native_uat: performance_confirmed_for_reported_sample; broader_functional_uat_pending
---

## Current Focus

hypothesis: Latest native run: names 0.015s, entget/XDATA collection 20.547s, decoding 0.016s, registered-centre total 20.704s. The two ~20s lines are nested, NOT two additive delays. The entget read path is the dominant confirmed API stage; named/wildcard retrieval and name-loop changes did not resolve it.
test: Implemented read-only ActiveX GetXData plus ObjectName/Layer metadata in the shared bulk reader; normal reads have zero entget calls. SafeArray/Variant outputs and XYZ points reconstruct only the DXF groups consumed by the unchanged validator. API/conversion/envelope/metadata failures fall back per candidate to named-app entget, with an aggregate fallback count. All three offline checkers pass, including exact records/order, both wrappers, empty app, ten failure modes and failed-read global duplicates.
expecting: Same full candidate set and global pairing/duplicates, captured-zone AND circle/radius, source visibility/immutability and quantity semantics. No source geometry reads, drawing purge, schema migration or persistent cache. User-confirmed performance for the reported sample: raw 0.063s, enclosing centre total 0.219s, fallback=0.
next_action: Commit all on the user's explicit /gsd-fast request, no push. Keep broader geometry/Undo/many-section native UAT pending; performance confirmation is limited to the supplied sample. The outer total includes the raw-read stage, not a second delay. No host operation was performed by this session.

## User-Confirmed GetXData Performance — 2026-10-23

The user ran H566 manually and reported "đã nhanh hơn". New native log: 814 candidates in 0.125s, name enumeration 0.000s, GetXData collection 0.063s with fallback=0, 813 decoded markers in 0.015s, pair/zone 0.016s, registered-centre total 0.219s, joining 0.109s. One new line from four straight strokes; no reported error. Compared with the preceding sample, raw reads fell from 20.547s to 0.063s and the enclosing centre stage from 20.704s to 0.219s (about 95x for that stage, not an overall benchmark). This confirms the performance fix for this reported sample only. Manual geometry inspection, Undo and many-section acceptance were not separately confirmed. Earlier pending-native statements below are historical; no host was accessed by this session. The user subsequently authorized "commit all" via /gsd-fast; no push or additional host operation is authorized.

## Previous Native Result / Scope — 2026-10-23

The user supplied timings confirming `[ssnamex]` was loaded: one output line from four straight strokes, followed by "đọc tâm đã đăng ký load rất lâu" and "tức là có 2 chỗ load tận 20s, fix cho tôi".

- Candidate selection: **814** entities in **0.110s**.
- Bulk name enumeration: **0.015s**.
- Separate entget/XDATA/list collection: **20.547s**.
- Pure decoding: **813** valid markers in **0.016s**.
- Pair/zone processing: one record in **0.016s**.
- Registered-centre stage total **20.704s**, INCLUDING the 20.547s read stage.
- Circle/COM-box filtering and vertex reading 0.000s.
- Joining 0.109s; output/settings/Undo 0.000s.

The two ~20s labels are nested, not two additive waits. Removing native XDATA selection, wildcard entget and bulk name enumeration have not resolved the dominant raw-read delay. Name enumeration is now independently ruled out for this sample; replacing the entget API is the next targeted change. No native GetXData result exists yet.

Earlier diagnostic A/B feedback was "nó có nhanh hơn những vẫn hơi chậm nếu quét nhiều lý trình", followed by "fix cho tôi để vừa dùng được tâm hình tròn, vừa nhanh". That experiment is complete; normal centre/radius safety is restored. No host operation, source drawing modification or commit is authorized. Preserve all earlier dirty-file optimizations.

## User-Approved Diagnostic Continuation — 2026-10-23

The user reports continued lag and supplies a native log containing _.ZOOM _W and _.ZOOM _C before Đánh cấp creates one line from five strokes. They interrupt broader investigation with: "thử tạm tắt tâm điểm xem, khả năng là do cái này". Asked which meaning, they select **Lọc theo tâm/bán kính**, explicitly described as temporarily skipping centre filtering in Đánh cấp, preserving the scan window and leaving Tính KL and markers unchanged. This authorizes ONLY that reversible source-code experiment, not any host operation, native approval, marker deletion, hidden-source scan, quantity change or widening beyond the selected window/layers. The earlier exact-radius boundary is intentionally suspended for diagnostic Đánh cấp mode only; re-enabling the switch must restore it.

## Symptoms

expected: H566 -> Vẽ hình handles selected registered sections without unnecessary repeated database/marker work.
actual: The user reports very slow execution; Đánh cấp eventually draws one new line from five straight strokes, and Vẽ dóng TK eventually draws one line from registered markers.
errors: No error reported; an intervening *Cancel* appears in the command history.
timeline: Reported 2026-10-23 following persisted-registration reuse changes. Exact elapsed time/onset unknown.
reproduction: H566 -> scan-window corners -> Đánh cấp; then H566 -> scan-window corners -> Vẽ dóng TK.

## Native log (user evidence; data only)

Command: H566
Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
Góc thứ nhất của vùng quét:
Góc còn lại:
đánh cấp đã vẽ 1 nét mới từ 5 nét thẳng, không xóa nét cũ, để lại 0 đường kín, bỏ qua 0.
Nét mới nằm trên layer H566_ cộng layer nguồn. Lệnh không đổi layer hiện hành.
Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.
Command: *Cancel*
Command: H566
Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
Góc thứ nhất của vùng quét:
Góc còn lại:
Vẽ dóng TK đã kẻ 1 nét trên layer H566_ cộng layer gốc, chỉ từ marker đã Đăng ký. Không đọc lại hình nguồn, không Extend. Một lệnh U hoàn tác cả nhóm.

## Boundaries

- Source/offline work only; no AutoCAD/GUI/DWG/COM/host MCP/external AI CLI/peer-host operation. No staging, commit, push, reset, checkout or stash.
- Human/native checkpoints remain manual. Preserve source immutability, H566REG V2 ownership/pairing, original station identity, upper-endpoint centre vs calibrated axis X, exact captured zone AND radius, layer/current-space semantics and Undo/error restoration.
- Registration discovers visible sources only; consumers remain independent of source TK visibility/existence. No persistent geometry cache, dependencies, unrelated CLI or phase changes.
- Native LSP/DCL retain one UTF-8 BOM and CRLF. All changed helper callers traced.

## Related Sessions

- h566-many-sections-slow.md: command-local caches; synthetic counters do not measure native selection internals or elapsed time.
- h566-hidden-source-scans.md: source visibility policy; explicit owned-marker metadata remains readable.
- h566-registered-center-reuse.md: registered consumers no longer re-resolve source TK.

## Evidence

- Initial working tree clean on v1.4. GSD init.debug loaded; no-commit boundary overrides commit defaults.
- Flow traced: gui-actions -> gui-op -> gui-capture -> c:DANHCAP or c:H566DONGTK. The exact visible Crossing capture and its zoom/restore are unchanged. Their native cost has NOT been ruled out.
- c:H566DONGTK called cp-reg-recs (which selected/decoded all markers), then cp-reg-marks again for GUIDE ownership. c:DANHCAP reaches the same selector once through cp-reg-cens -> cp-reg-dongs -> cp-reg-recs.
- cp-reg-marks validates each marker's layer against H566_LYTRINH or H566_<stored original layer>, including old V2 markers. H566_* is a superset of all accepted marker layers, so adding that native selection filter preserves accepted markers, including OFF/frozen owned metadata. The native engine's internal filter ordering/XDATA cost is not measured.
- Agent measurement, production defuns with a synthetic host and 4000 unrelated entities:

| Vẽ dóng TK / sections | ssget X before / fixed | entget before / fixed | lines before / fixed |
|---|---|---|---|
| 2 | 2 / 1 | 16 / 10 | 2 / 2 |
| 60 | 2 / 1 | 480 / 300 | 60 / 60 |

- New 12-section regression failed on pre-fix production: ssget_X 2, entget 96. Fixed: one scan, 60 reads, same 12 lines. Existing pairing, old-V2, hidden/deleted TK, source immutability and repeat-replacement assertions pass.
- Parent found the initial reuse fix still rescanned when the decoded index was nil. Added empty and legacy-only real-command cases; the empty case failed with ssget_X 2, entget 0. Made cp-reg-recs a pure supplied-index decoder; cp-reg-dongs explicitly supplies cp-reg-marks. Both cases now require exactly one scan and no output (legacy marker read once, empty drawing zero reads).
- Parent added 20 foreign-layer SOLIDs carrying copied valid H566REG XDATA. The fixed 12-section draw remains at 60 entget reads. In-memory removal of ONLY the native marker-layer filter fails this same regression with 80 reads and ssget_X 1. No on-disk revert or source mutation was used for this counterfactual.
- Parent reran all three checkers: check_kl_export.py PASS, check_cpdg_boundary.py PASS, check_low_line.py PASS. git diff --check PASS. LSP has one BOM, 8664 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. Protected CLI SHA256 unchanged: ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689.
- 2026-10-23 diagnostic bypass: c:DANHCAP GUI centre/radius block now tests `*H566-DANHCAP-NO-CEN*` (nil by default). When T it prints `[chẩn đoán] đánh cấp đang bỏ qua lọc tâm/bán kính ...` and leaves `all-lst` exactly as filtered above (ssget "C" window, selected layers, `gui-zone-has`, `cp-source-visible-p`). No other command reads the switch.
- Regression added to scripts/check_low_line.py (`case_danhcap_no_cen_bypass`) as the real c:DANHCAP command with runtime traps on cp-reg-cens/dongs/marks/recs, cp-k98-in-circles and the resolver helpers; `host_ops` requires bbox 0 and ssget_x 0. Case A: no radius, no registration, two in-zone sections drawn, outside-zone/KHAC/far-away lines excluded. Case B: real registrations + radius 10, and a line outside every circle is still drawn (3 paths). Existing `case_registered_command` now sets the switch to nil explicitly and still refuses bad radius, partial pairs and out-of-zone markers.
- Counterfactual RED (in-memory only, toggle replaced with nil in the loaded c:DANHCAP body): case A draws nothing and aborts with the radius/lý trình refusal. No on-disk revert.
- Re-ran after the bypass edit: check_kl_export.py PASS, check_cpdg_boundary.py PASS, check_low_line.py PASS, git diff --check CLEAN; LSP one BOM, 8672 CRLF, zero bare LF. No host, stage, commit or push.

## Eliminated / Limits

- Duplicate marker decoding is directly demonstrated and removed. The layer prefilter demonstrably avoids decoding foreign-layer XDATA in Lisp.
- These counters do not prove every eligible native candidate's XDATA was loaded, quantify native selection internals, establish a speedup factor, or show this was the only cause of the user's delay.
- GUI zoom/regeneration, remaining whole-drawing traversal and CPU-only pairing loops remain unmeasured. No speculative rewrite or removal of visible-capture validation.

## Resolution

root_cause: Confirmed avoidable duplicate marker reads (earlier fix), quadratic all-key/all-marker grouping, global pairwise segment/graph work spanning disjoint sections, and continuing circle tests after an exact hit. User native A/B confirms centre filtering contributes to delay, not an exclusive wall-time attribution.
fix: Preserve one H566_*-restricted decoded marker scan. Sort/group registrations once with duplicate-safe ordinal ties and restore original record order. Partition low-line joining across provably disjoint XY bands while retaining the original local geometry algorithm. Short-circuit exact circle membership. Remove temporary bypass entirely, including any effect of stale T.
verification: Existing three checkers plus new 8/16/32/64 CPU-count regression, 10 geometry equivalence fixtures, 30 baseline marker-order comparisons and diff --check PASS. Real-command tests enforce circles even with stale diagnostic T. Source, schema/duplicate/pair validation and quantity semantics preserved. No hosts, commits or pushes; native final timing/acceptance pending.
files_changed: autolisp/hoang_566.lsp; scripts/check_kl_export.py; scripts/check_cpdg_boundary.py; scripts/check_low_line.py; .planning/debug/h566-drawing-still-slow.md; .planning/STATE.md

## Centre-ON Optimization — 2026-10-23

The diagnostic branch is REMOVED. `*H566-DANHCAP-NO-CEN*` is no longer read, even when the drawing retains T. Đánh cấp always enforces its original captured-zone AND registered-circle/radius admission. The old bypass test was replaced by circle-ON tests with stale T deliberately set; invalid radius, missing pairs, hidden/deleted TK and out-of-zone cases still pass.

Confirmed CPU-level root causes, separate from native zoom/COM costs:
- `cp-reg-recs` rescanned every decoded marker for every key. It now sorts decorated markers once, groups adjacent keys once, then restores first-seen record order. Unique input indices prevent native vl-sort from erasing duplicate roles, which must invalidate a key.
- `tb-low-paths` compared/split every source segment against every other source and built one graph spanning all distant sections. New `tb-low-bands` partitions only X/Y gaps greater than the exact joining tolerance; equal bounds/duplicate strokes use unique indices, spanning strokes remain grouped, and original input order is retained inside each group. The original algorithm is renamed `tb-low-one` without changing its implementation.
- `cp-k98-in-circles` uses native vl-some to stop after the first exact cpg-disk hit. No bbox/circle approximation or radius relaxation.

Measured bounded-host operation counts on identical synthetic 32-section geometry:

| Work | Before | Fixed |
|---|---|---|
| Marker-key comparisons | 3072 | 380 |
| Segment split/intersection probes | 12096 | 192 |
| Graph edge visits | 14336 | 448 |
| Exact circle checks | 1024 | 528 |

The 8/16/32/64-section regression pins bounded joining work, exact geometry and original marker-record order. A direct first-circle-hit check requires one disk call. Circle checks in the general helper remain worst-case O(objects × centres); each dense overlapping XY band still uses the original pairwise geometry algorithm. No claim that total native runtime is linear.

Validation: all three checkers PASS and git diff --check PASS. Ten shuffled/reversed, duplicated/forked/mid-edge-contact fixtures, including strokes spanning multiple columns, match the untouched all-pairs algorithm exactly after canonicalizing independent path order. Additional in-memory comparison of the new marker decoder with the saved pre-change decoder passes 30 shuffled duplicate/partial/zone cases with identical records and order. The renamed geometry implementation is byte-equivalent to the saved original defun after replacing only its name (comparison uses raw CRLF bytes). The first ad-hoc byte comparison incorrectly normalized baseline newlines and failed; raw-byte decoding corrected that comparison without a source change.

No AutoCAD/DWG/GUI/COM host was used, no source drawing changed, no commit/push. Native zoom/crossing and per-source COM-box costs are unchanged and unmeasured. Reload and test the same window; this verifies the actual remaining native delay rather than inferring wall time from offline counts.

## Native Stage Diagnostics — 2026-10-23

Added temporary `h566-perf` using native `MILLISECS`, numeric-clock guards, floating-point subtraction and signed 32-bit rollover handling. It only reads the clock and prints diagnostics; it does not alter geometry or run host commands.

- `gui-capture`: ZOOM Window, authoritative Crossing selection, view restoration.
- `c:DANHCAP`: layer-filtered source selection, registered centres, circle/COM-box filtering, vertex reading, joining, output/settings/Undo.
- No selection, radius, source-visibility, geometry or Undo policy changes. Timing labels also identify a freshly loaded version.
- Added a runnable real-defun clock check: 1000→2250 prints 1.250s; 2147483640→-2147483640 prints 0.016s. Existing offline hosts without a numeric clock remain supported.
- After instrumentation: check_low_line.py, check_kl_export.py and check_cpdg_boundary.py all PASS; git diff --check PASS. LSP: one UTF-8 BOM, 8726 CRLF, zero bare LF. DCL: one BOM, 348 CRLF, zero bare LF. Protected CLI SHA256 unchanged. No AutoCAD/DWG/GUI/COM/host MCP, commit or push.

## Candidate-Only Marker Selection — 2026-10-23

The 21.047s native stage routes through cp-reg-cens -> cp-reg-dongs -> cp-reg-marks. Traced every caller, including registration ownership/batch indexing, Draw TK, CPDG, K98 and quantity/export consumers. Removed only the `(-3 ("H566REG"))` predicate from the native type/layer candidate scan. Existing `entget en '("H566REG")`, app/schema/type/layer/payload validation and global duplicate/pair checks are unchanged. This trades native XDATA filtering for explicit reads of plain H566_* candidates; the actual runtime trade-off must be measured, not inferred from offline counters. No persistent cache or visible-only/captured-only marker shortcut.

Added aggregate timings/counts: `chon-marker-theo-layer (N)`, `doc-XDATA-marker (N)`, `ghep-cap-va-zone (N)`, `chieu-tam-da-dang-ky`. cp-reg-dongs still makes exactly one marker scan and explicitly passes its decoded index to cp-reg-recs, including nil.

Regression `case_marker_candidate_scan` first failed RED on the unchanged production selector: native XDATA predicate forbidden. It now matches the old app-filtered oracle exactly for valid/current and old-V2 markers, untagged TEXT/SOLID/LINE, another app, malformed/legacy payloads and copied foreign-layer XDATA. Both OFF and frozen owned layers remain readable. A selected top recovers its out-of-zone hidden counterpart; a duplicate outside the zone still invalidates that key. The real centre reader requires one scan, 12 candidate entget reads, zero COM boxes and no entity mutation. Substage labels execute with a numeric clock.

An existing CPDGX scan counter initially failed because it identified marker scans by the removed -3 predicate (`repeated H566REG scan`, count 0). Updated its detector to the actual H566_* selector and added a no-native-XDATA assertion; retained the exactly-one-scan requirement. Final check_kl_export.py, check_cpdg_boundary.py and check_low_line.py all PASS. Encoding: LSP one BOM, 8738 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. Protected CLI hash unchanged; diff --check PASS. No host access, source drawing modification, agent replacement, commit or push.

## Raw Read / Decode Split — 2026-10-23

The candidate-only revision is natively confirmed STILL SLOW: 814 selected in 0.110s, 813 read/decoded in 20.328s. Do not attribute that time to ssget or to entget alone. No native host operation by this session is authorized.

`cp-reg-marks` now collects command-local `(ename . entity-data)` rows first and separately validates/decodes them in original selection order. `lay-XDATA-tho` measures the native ssname/entget/app retrieval loop plus list collection; `giai-ma-XDATA-marker (N)` measures pure decoding. No persistent cache, extra entity read, wildcard-app retrieval, COM alternative or source rediscovery. The existing outer registered-centre timer still measures total cost.

Removed two forms of confirmed redundant work inside this hotspot: selection length is read once (instead of n+2 times including diagnostics), and native cdr/nth expressions replace ten fixed-field helper calls per full V2 marker. The now-unused cp-reg-fld defun and helper-list entry were removed; all callers were traced. These changes reduce calls, NOT establish a measured native speedup.

Regression evidence:
- Clock separation first failed RED on the preceding combined implementation, whose only marker label reported the synthetic 0.300s as combined decoding.
- In the real split defun, 12 entget calls charged 25ms each produce `lay-XDATA-tho: 0.300s`, while decoding six valid markers reports `giai-ma-XDATA-marker (6): 0.000s`. The synthetic clock is only a label-attribution oracle, not a performance estimate.
- An explicit full marker-record oracle covers every payload field and original order. Hidden counterpart recovery, foreign/malformed/legacy rejection, global duplicate-role refusal and source immutability remain enforced.
- A separate length-call assertion failed RED at 14 calls for 12 candidates. Fixed: exactly one. A trap forbids returning to the per-field helper.
- Final check_kl_export.py, check_cpdg_boundary.py and check_low_line.py PASS; diff --check PASS. LSP one BOM, 8737 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. Protected CLI hash unchanged. No host, commit or push.

## Wildcard Attached-App Retrieval — 2026-10-23

The split/lean native revision still takes 20.437s in raw collection and only 0.016s in decoding. Changed only the bulk marker loop's app request from `(entget en '("H566REG"))` to `(entget en '("*"))`; the shared cp-reg-app-of still admits ONLY H566REG, and every V2 payload/layer/role/pair/duplicate/zone/circle rule remains unchanged. Native source guards and the other one-entity entget calls are unchanged. Start label is now `bat-dau-doc-marker [entget-*]` to identify the loaded revision.

This is a targeted retrieval-path experiment, not a verified explanation of native app-filter internals. It deliberately reads other apps attached to the restricted H566_* candidate set, potentially using more temporary memory. It does not read source layers, alter/purge a drawing, persist a cache, introduce COM, or reduce global duplicate safety. If raw collection remains slow, do not claim wildcard retrieval solved anything; ssname/entget timing may need further discrimination.

Updated the bounded entget stub to support app wildcards and native single -3 grouping of multiple apps. The marker regression now compares against an explicit named-app read plus the old app-filtered candidate oracle and a complete independent record oracle. Valid-looking OTHER app data is placed before H566REG on one marker, after it on another, and alone on a foreign-app candidate: all exact records/order remain unchanged and foreign-only data is rejected. OFF/frozen counterpart and out-of-zone duplicate cases remain enforced. A request assertion first failed RED on named-app production reads; the wildcard loop passes with unchanged one scan, 12 entity reads, one sslength call, zero COM boxes and no mutation. Raw/decode synthetic-clock assertions remain unchanged.

Final check_kl_export.py, check_cpdg_boundary.py and check_low_line.py PASS; diff --check PASS. LSP one BOM, 8737 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF; protected CLI hash unchanged. No host access, new/replacement agents, stage, commit or push.

## Bulk Selection-Name Enumeration — 2026-10-23

The wildcard experiment is retired after native raw/centre times stayed at 21.281s/21.422s. Restored the specific H566REG app request; retrieving other apps gave no demonstrated benefit. No cache, COM path, source scan or drawing purge.

`cp-reg-marks` now gets the X pickset's entity names in one native `ssnamex` call, instead of one `ssname` call per candidate. It accepts only ENAME entries (ignores polygon metadata), preserves returned selection order, and compares the collected count against the single native sslength snapshot. If ssnamex fails, returns a non-list or omits/malforms an entity entry, discard the bulk names and recover the ENTIRE original pickset by indexed ssname. A partial set must never hide a duplicate registration. Fallback prints `[H566 time] ssnamex-fallback`.

The new `lay-ten-marker` label measures only enumeration and any fallback. `lay-XDATA-tho` now measures only entget plus list collection, after enumeration is complete. Decoder, global duplicate/pair validation, captured zone and circle/radius admission are unchanged. Start label is `[ssnamex]`. All registration/Draw TK/CPDG/K98/quantity callers still use this shared reader.

Regression first failed RED with bulk=0, indexed=12 on the previous production loop. The opaque-pickset case now requires one bulk call and ZERO indexed calls, with exactly the original full marker records/order, one selection scan, one length read and one entget per candidate. A synthetic 75ms bulk clock charge and 12×25ms entity charges must print enumeration 0.075s separately from XDATA 0.300s and decoding 0.000s; these are attribution checks, not runtime forecasts. Forced exception, non-list, partial response missing the TOP marker, and bad ENAME type must recover all 12 candidates in original order via fallback. Polygon metadata does not trigger fallback or hide any marker. Existing hidden counterpart, remote duplicate and source-immutability checks pass.

Final check_kl_export.py, check_cpdg_boundary.py and check_low_line.py PASS; git diff --check PASS. LSP one BOM, 8746 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. Protected CLI hash unchanged. No host access, replacement agents, staging, commit or push. Native speedup remains unverified.

## GetXData Bulk Marker Reader — 2026-10-23

The ssnamex native run isolates 20.547s in entget collection, not enumeration or pure decoding. `cp-reg-com-val` unwraps VARIANT/SAFEARRAY values, including full XYZ endpoints. `cp-reg-com-ed` reads GetXData for H566REG and ObjectName/Layer from the same marker object. It reconstructs only groups 0, 8 and -3 for the existing validator, never using entget even for a header on the normal path. Both AcDbSolid and AcDbTrace metadata are accepted as SOLID within the unchanged TEXT,SOLID,LINE selection (TRACE itself remains excluded); unknown classes fall back. SOLID's shared DXF subclass is documented in the [Autodesk DXF reference](https://forums.autodesk.com/autodesk/attachments/autodesk/visual-lisp-autolisp-customization-forum-en/89892/3/acad_dxf_2009.pdf).

The bulk caller catches API/conversion failures and falls back to the original named-app entget for that entity. Invalid array/header/app/metadata envelopes also fall back, not silently omit a counterpart or duplicate. A successful no-app read retains basic metadata and is rejected normally by the unchanged schema decoder. Start label is `[GetXData]`; raw timing includes the aggregate `fallback=N`, including zero. Existing name-enumeration fallback remains intact. No persistent cache, source geometry read, registration/schema change, purge or dependency.

Regression evidence:
- RED before switching the bulk loop: one scan but 12 entget calls, failing the new zero-entget assertion.
- GREEN: same exact six marker records/order from 12 candidates, zero entget and bbox calls, exactly 12 GetXData calls. Explicit XYZ oracle uses nonzero Z. Both direct and VARIANT-wrapped arrays, plain/foreign no-app, AcDbTrace metadata, OFF/frozen markers and out-of-zone counterpart recovery pass. TRACE and foreign-layer objects are never read.
- Ten failure modes each require exactly one named-app fallback and identical records: API error, unequal lengths, wrong app, wrong header, invalid code, invalid array, conversion error, property error, unknown class and invalid layer. A failed COM read of a remote duplicate still invalidates its registration key.
- The evaluator models GetXData's two quoted output symbols in the caller frame. Its synthetic clock charges both APIs the SAME 25ms, proving label attribution only, not predicting speed.
- Updated stale linear-work assertions for the new API: six/twelve sections have 18/36 GetXData reads and zero bulk entget; empty/legacy Draw TK have zero/one GetXData reads and no rescan. Geometry, ownership, source-read, quantity and one-command Undo assertions remain enforced.
- Final check_kl_export.py, check_cpdg_boundary.py and check_low_line.py PASS; git diff --check PASS. LSP one BOM, 8790 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. Protected CLI SHA256 unchanged. No host access, replacement agents, stage, commit or push. Native performance remains unverified.

## Native UAT — pending

User reloads autolisp/hoang_566.lsp with APPLOAD on a manually opened disposable work copy; no re-registration is needed. Confirm `[GetXData]` in the start label and repeat the same H566 → Đánh cấp window with registered circles/radius active. Return `lay-XDATA-tho [GetXData; fallback=N]` and `doc-tam-da-dang-ky`, plus any ssnamex-fallback line; check output geometry and Undo. Compare against the latest raw/outer baseline of 20.547s/20.704s, which is ONE nested read cost. If fallback is nonzero, do not assume the slow API was fully avoided. Native runtime and final acceptance remain pending.
