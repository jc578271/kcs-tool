---
status: awaiting_human_verify
trigger: "Vẽ hình/Đánh cấp vẫn cần bật dóng TK và rất chậm dù đã đăng ký tâm lý trình"
created: 2026-10-22
updated: 2026-10-23
native_uat: pending
---

## Current Focus

hypothesis: CONFIRMED and FIXED — cp-reg-dongs revalidated every persisted H566REG pair through cp-st-ev + per-record cp-st-resolve, and Đánh cấp/K98/CPDG/Tính KL gated on live cpg-off/cpg-tk-off samples, so registration was re-derived from source TK on every consumer.
test: Real c:DANHCAP with real low-line geometry/output defuns produces the same two joined polylines with source TK visible/OFF/frozen/deleted and cleared GUI samples/calibration; runtime failure traps reject source evidence/resolver/calibration calls and source-guide entget. Real CPDGX/export keeps the same CSV with one marker scan under the same four states. Original cp-reg-dongs substituted in memory fails this exact Đánh cấp regression; restoring the current reader passes.
expecting: Registered rows project directly from validated V2 pairs (upper endpoint centre, separate axis X, persisted station handle via handent). No source-guide selection, no nearest-station fallback, no unbounded draw. Necessary geometry reads of selected visible drawing/KL inputs remain.
next_action: Await user-run native UAT on a manually opened work copy; no host run, native timing or acceptance claimed.

## Symptoms

expected: After registration, Đánh cấp/Vẽ hình/Tính KL use the stored upper endpoint, original calibrated axis X and pair identity without requiring source TK visibility or rediscovery.
actual: User must LAYON the source TK to draw; many sections load slowly and Đánh cấp emits fresh station/guide matching diagnostics.
errors: No crash; incorrect fresh matching and partial draw.
timeline: Reported after the audit enforcing visible-only source reads.
reproduction: H566 -> scan many already-registered sections -> Đánh cấp. Source TK off prevents drawing; source on prints unrelated nearby-station matching failures and draws only one new line.

## Native log (user evidence)

Command: H566
Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
Góc thứ nhất của vùng quét:
Góc còn lại:
Bỏ qua lý trình KM122+003.48: dóng gần nhất lệch X 39.1558384, cần X 423437.4875814, khớp dải Y nhưng khác X.
Bỏ qua lý trình KM122+000.50: dóng gần nhất lệch X 31.3334592, cần X 423507.9768790, khớp dải Y nhưng khác X.
Bỏ qua lý trình KM122+003.57: dóng gần nhất lệch X 41.4492163, cần X 423518.0926362, khớp dải Y nhưng khác X.
đánh cấp đã vẽ 1 nét mới từ 5 nét thẳng, không xóa nét cũ, để lại 0 đường kín, bỏ qua 0.
Nét mới nằm trên layer H566_ cộng layer nguồn. Lệnh không đổi layer hiện hành.
Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.

## Evidence

- Parent read current cp-reg-dongs: it builds *ST-EV* via cp-st-ev then invokes cp-st-resolve for every cp-reg-recs record and checks the live station handle. This is not an independent persisted-registration reader.
- Parent found remaining cpg-off/cpg-tk-off gates in c:DANHCAP (~1516), c:BIENK98 (~1875), c:CPDG (~7592), plus lt-gui-run/CSV caller paths that must be traced. Registration's own cpg-off use (~3649) and cp-st-ev remain valid for registration only.
- FIX: cp-reg-dongs projects cp-reg-recs directly: tlay identity (strcase/member, no visibility gate), centre = cp-reg-xy(top), axis = cp-reg-axis, station ENAME = handent(stag), box = centre-in-window, nil tlay refuses. No *ST-EV* binding.
- Removed live-calibration preconditions: c:DANHCAP, c:BIENK98, c:CPDG no longer read Dóng TK layer or cpg-off/cpg-tk-off; lt-gui-run drops Dóng TK/off and cpg-export drops the off argument.
- cpg-export binds each station text to its persisted axis (handle->axis from cp-reg-recs): anchors, dòng assignment and duplicate-text tie-break no longer use a scalar offset; CSV columns/headers/rounding unchanged.
- Tests: check_kl_export.py/check_cpdg_boundary.py stale resolver/5-arg-off contract replaced with the independent-reader-0 contract; obsolete "missing sample refuses" assertions replaced by same-output-without-sample; 6-section vs 12-section reader now asserts 0 bbox reads. Harness gained a faithful `handent` builtin.
- Verification: check_kl_export.py PASS, check_cpdg_boundary.py PASS, check_low_line.py PASS, git diff --check clean. Native UAT pending; no host, no commit.
- 2026-10-23 parent verification: added case_registered_command in check_low_line.py. The real c:DANHCAP, tb-low-paths, tb-open-pts and tb-red-poly join four accepted source strokes into the same two H566_NOI polylines for visible/OFF/frozen/deleted TK. Station labels are deliberately far below the saved upper endpoints and include unrelated secondary labels. Radius/zone controls exclude a nearby out-of-zone stroke, an outside-circle stroke and a circle-bbox corner stroke; invalid radius, missing BOTTOM roles and marker endpoints outside the captured zone produce no output. All pre-run entities remain unchanged and OSMODE/CMDECHO are restored.
- 2026-10-23 runtime traps: remove helper definitions before binding failure sentinels for cp-st-ev/cp-st-resolve/cp-st-dongs/cpg-off/cpg-tk-off/cpg-offset/cpg-tk-offset/cpg-dong-x, so evaluator helper precedence cannot bypass them. A source-guide entget trap also passes. Substituting the original HEAD cp-reg-dongs in memory fails with `registered Đánh cấp called cp-st-resolve`; restoring the current reader passes. No on-disk revert/reset occurred.
- 2026-10-23 parent correction: c:CPDGX still selected a source TK sample and called cpg-offset despite the earlier consumer-fix claim. It now asks only for a station-layer text and exports persisted registrations; the real CPDGX/export regression has runtime calibration traps and identical CSV under visible/OFF/frozen/deleted source TK with no remembered samples.
- 2026-10-23 parent correction: the export scanned H566REG twice (cp-reg-recs for axis lookup, then cp-reg-dongs for rows). New runtime scan-count assertion first failed with `repeated H566REG scan, 2`; export now reuses one cp-reg-dongs result for both axis lookup and circle/row ownership and the assertion passes. The 6/12-section registered-reader assertion now requires exactly one metadata scan and zero bbox reads.

## Boundaries

- NO AutoCAD/DWG/GUI/COM/MCP/external CLI/peer host operation; native UAT pending, not permission. No staging/commit/push/reset/revert of unrelated changes.
- Preserve entire dirty working tree, native UTF-8 BOM/CRLF and protected CLI SHA256 ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689.
- Keep source visibility policy: registration only reads visible sources. Do not restore hidden-source discovery or bypass calibration when registering.
- Registered readers use already validated matching TOP/BOTTOM V2 metadata and exact station+guide key, original station layer/identity, original source layer, original endpoints and axis X. No source-guide reading and no per-record fresh resolver calls.
- Keep marker layer H566_lytrinh, tiny yellow endpoints/text, GUIDE layer H566_<original source layer>, original-layer XDATA and old V2 compatibility. No migration, deletion of source geometry, or unrequested auto-approval.
- Preserve exact captured-zone AND radius behavior, same-space restrictions, circle-centre/axis distinction, duplicate/partial/mismatched marker rejection, no geometry output if the registration/radius is invalid, original KL formulas/rounding and headers.
- Keep one marker scan per consumer invocation rather than per section; caches remain command-scoped. No stale global geometry cache.
- Test real production defuns; all check_kl_export.py, check_cpdg_boundary.py, check_low_line.py and git diff --check must pass. Update obsolete test contracts that demanded resolver reuse, but never weaken quantity/source-safety/pairing assertions.

## Resolution

root_cause: cp-reg-dongs re-resolved each persisted pair through live source evidence (cp-st-ev + cp-st-resolve), and Đánh cấp/K98/CPDG/Tính KL required live cpg-off/cpg-tk-off samples before consulting registered rows
fix: cp-reg-dongs is now a direct projection of validated H566REG V2 pairs (upper-endpoint centre, separate axis X, original station handle via handent, layer identity, box filter); live calibration/evidence/resolver preconditions removed from c:DANHCAP, c:BIENK98, c:CPDG, lt-gui-run, cpg-export and c:CPDGX. Export reuses one registered-row scan for station-axis bindings and circle ownership. CPDGX no longer picks a source guide.
verification: check_kl_export.py PASS; check_cpdg_boundary.py PASS; check_low_line.py PASS; git diff --check clean. Real Đánh cấp and CPDGX/export yield identical geometry/CSV with source TK visible/OFF/frozen/deleted and cleared samples, with runtime failure traps. Original reader fails the same command regression in memory; restored fix passes. Native BOM/CRLF and protected CLI hash unchanged; no host run, elapsed-time claim or commit, native UAT pending.
files_changed: autolisp/hoang_566.lsp (cp-reg-tlay accessor; cp-reg-dongs; c:DANHCAP; c:BIENK98; c:CPDG; lt-gui-run; cpg-export; c:CPDGX), scripts/check_kl_export.py, scripts/check_cpdg_boundary.py, scripts/check_low_line.py, .planning/debug/h566-registered-center-reuse.md, .planning/STATE.md
