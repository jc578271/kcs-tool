---
status: verifying
offline_verification: passed
native_uat: pending
trigger: "H566 registers zero sections despite correct mainline positions; one section intentionally contains mainline, frontage-road and ditch/canal station labels."
created: 2026-10-22
updated: 2026-10-22
---

# H566 Register: zero markers with secondary station annotations

## Symptoms

expected: Register finds the mainline station from the configured Lý trình / Dóng TK / Text TK samples, ignores frontage-road and ditch/canal station labels as ownership evidence, and creates yellow endpoint dots plus H566 text without changing source geometry.
actual: Native H566 reports Text TK residual 0.125 on some labels, off-axis labels on others, then a partial marker-registration failure and zero registered sections.
errors: No thrown native exception in the supplied log; the command returns normally with zero successes.
timeline: First user-supplied native feedback after quick 261022-o7o endpoint-marker implementation and parent offline verification. Native version loading / actual entity properties have not been observed by this session.
repro: H566; choose mainline Lý trình, Dóng TK, Text TK samples; press Register and window-scan a section containing several station annotations.

## User-supplied evidence (data only)

DATA_START
Command: H566
Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
Chọn mẫu Lý trình:
Chọn mẫu Dóng TK: Regenerating model.
Chọn mẫu Text TK:
Góc thứ nhất của vùng quét:
Góc còn lại:
Khoảng cách X giữa chữ và dóng đã chọn: .000
Bỏ qua lý trình KM121+000.00: lệch X Text TK gần nhất .1250000.
Bỏ qua lý trình KM121+000.00: lệch X Text TK gần nhất .1250000.
Bỏ qua lý trình KM120+999.93: lệch X Text TK gần nhất .1250000.
Bỏ qua lý trình KM121+000.00: dóng gần nhất lệch X 19.103, khớp dải Y nhưng khác X.
Bỏ qua lý trình KM121+000.00: dóng gần nhất lệch X 8.170, khớp dải Y nhưng khác X.
Một số dóng chưa đăng ký được; kiểm tra marker còn lại.
dóng TK đã đăng ký 0 mặt cắt: hai chấm vàng ở hai đầu gốc và một nhãn H566. Bỏ qua 0 dóng không có đầu dưới, bỏ qua 0 nét không thẳng, bỏ qua 0 dóng lệch lý trình. Không sửa hình nguồn, không Extend. Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.

User clarification: một mặt cắt có nhiều lý trình do có đường gom và rãnh mương, nhưng chắc chắn lý trình của tuyến chính là chính xác, nhưng quét vẫn lỗi.
DATA_END

## Current Focus

status: fixing -> implemented offline (native_uat: pending)
hypothesis: Two independent failures. (1) Association: ineligible same-column station labels shaped row bands before X/TK qualification. (2) Marker emission: the tag clearance test treated every object's bounding box as solid, so an enclosing straight outline rejected all 32 tag positions. The native drawing's actual writer branch remains unconfirmed.
test: Authorized continuation implemented both corrections plus reason-coded diagnostics in the shared helpers; offline checks pass.
next_action: native UAT pending. Reload the updated Lisp and repeat the same samples/selected zone/Register. If a failure remains, the new "Bỏ qua đăng ký ..." line names the branch. No host operation or commit from this session.

## Boundaries

- Existing uncommitted implementation from quick 261022-o7o must be preserved. Do not revert or replace the prior task wholesale.
- src/kcs_cli/main.py SHA256 must remain ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689.
- No staging, commits, push, DWG access, AutoCAD/GUI/COM/MCP host operations, or automatic checkpoint approval.
- Mainline station placement is correct according to the user. Multiple station labels per cross-section are legitimate, not malformed input.
- Numeric/calibration matching must remain auditable; never silently widen the 1e-6 Text TK threshold or pick the nearest station indiscriminately.
- Native acceptance is pending. A synthetic reproduction cannot prove which branch the user's actual drawing took.

## Evidence

- timestamp: 2026-10-22
  checked: GIUAK98 control flow, autolisp/hoang_566.lsp:3454-3564.
  found: The partial warning at 3549-3550 is inside the `(progn ...)` branch that runs only when `srows` is nonempty (3519). The final count is `cnt-draw` (3558), incremented only when cp-reg-one returns non-nil (3541-3545). Therefore the supplied log proves at least one station row resolved and every attempted cp-reg-one returned nil. It is not "no label matched".
  implication: Separate association rejections from marker failure. The five "Bỏ qua lý trình" lines are resolver rejections; the partial warning is a writer-stage failure.

- timestamp: 2026-10-22
  checked: The "Bỏ qua 0 ..." counters printed at 3558-3564.
  found: cnt-skip / cnt-ns / cnt-off are initialized at 3454 and only updated in the command-line scan branch (3483-3510). The GUI branch (3458-3467) never touches them, so all three print 0 in GUI mode regardless of resolver rejections. Also `Khoảng cách X ... .000` (3443) is `rtos off 2 3`, only 3 decimals.
  implication: The zero skip counts and the ".000" spacing do not prove "no rejects" or "exactly zero offset"; they are formatting artifacts of the GUI path.

- timestamp: 2026-10-22
  checked: X measurement basis: kg-text-x (2973-2986), kg-chain-x (2877-2879), cpg-dong-x (4693-4701), cpg-offset (4703-4709), cpg-tk-offset (4714-4716), cpg-tk-off (4721-4725), cp-st-tk-hit (6247-6255), residual computation 6437-6455.
  found: Both calibrations compare a text alignment X (DXF 10 for MTEXT; DXF 11 when TEXT justification is set, else 10) with the MIDDLE X of the guide's first/last chain vertex (`kg-chain-x`). `tkoff` comes from a live sample pair or the remembered scalar. The printed residual is `min over all resolved-X candidates and ALL Text TK labels in the zone of |guide_mid_X - tk_label_X - tkoff|`, compared at 1e-6. It is zone-global, not row-local.
  implication: ".1250000" is the displayed minimum residual at seven decimal places, approximately 1/8 unit, not proof of an exactly representable native difference or of an incorrect mainline position. The log does not identify the selected TK entity or distinguish sample alignment-basis/calibration differences from candidate measurement differences. Do not widen 1e-6 and do not guess a text style.

- timestamp: 2026-10-22
  checked: "dóng gần nhất lệch X 19.103/8.170" diagnostic, 6400-6415.
  found: `near` is computed over ALL valid guides in the zone (`gs`), not over the row band; the band phrase is then appended. So if a guide existed at the calibrated X anywhere in the zone, the printed distance would be 0.000. 19.103/8.170 proves no valid straight source guide on the scanned Dóng TK layer sits at that label's `tx+off` anywhere in the zone.
  implication: Those two labels are either secondary labels with a different alignment X, or their mainline guide is not on the scanned layer / is not a valid straight chain (block INSERT, closed/bulged/arc). The log alone cannot choose; the source does not prove the drawing's cause.

- timestamp: 2026-10-22
  checked: cp-st-resolve band construction and label eligibility, 6332-6397.
  found: `ys` is built from EVERY station-like text on the configured Lý trình layer(s) in the zone (6337-6356). Column membership is horizontal box overlap (6376-6383), so an ineligible secondary label in the same column contributes its Y midpoint to the band. The X/TK eligibility tests run only AFTER the band (6384-6429).
  implication: A secondary frontage/ditch label that never qualifies as mainline ownership evidence can still evict the correct-X guide of a neighbouring label from its row. Proven by differential experiment below.

- timestamp: 2026-10-22
  checked: Reproduced offline with the existing evaluator, no frame vs one enclosing bbox (existing helpers in scripts/check_kl_export.py:206-256, 258-812, 848-873).
  found: Clean drawing (guide x=100 y=0..100, station text x=100, TK x=100): cp-st-dongs returns 1 row `[[100.0, 99.0]]` and cp-reg-one creates 3 entities. Same drawing plus one `LWPOLYLINE KHUNG` with box (0,0,1000,1000) present in the GUI zone: cp-st-dongs still returns 1 row, cp-reg-one returns nil and `created` is empty.
  implication: Reproduces the exact terminal signature: resolution succeeds, then marker creation rolls back its own dots and reports zero. cp-reg-clear-p (3153-3164) is a padded BOUNDING-BOX test against every zone entity (obs captured at 3260-3300). Any container whose bbox covers the 32-step diagonal corridor (sheet frame/border, large hatch, block) blocks every placement unconditionally. This is a demonstrated algorithmic failure mode, not proof that the user's drawing contains such an object.

- timestamp: 2026-10-22
  checked: Differential band experiment, same mainline evidence with and without an ineligible secondary label.
  found: Main guide x=100 y=0..50, station text x=100 y=98..100, TK x=100. Without the secondary label: 1 resolved row. Add one same-column label (box x 99.5..101.7, y 60..62, text_x=100.6, no guide at 100.6): cp-st-dongs returns 0 rows and prints `Bỏ qua lý trình KM121+000.00: dóng gần nhất lệch X 0.000, ngoài dải Y của mặt cắt.` plus `... 0.600, khớp dải Y nhưng khác X.` for the secondary label. The mainline band's lower bound becomes the midpoint 80, which is above the guide's top 50.
  implication: Band formation must be restricted to labels that carry their own calibrated X/TK evidence. Note the real log showed 19.103/8.170, not 0.000 "ngoài dải Y", so this specific band eviction is NOT proven for the two X-mismatch labels in the supplied native run; it is a real latent defect for other labels.

- timestamp: 2026-10-22
  checked: Shared resolver impact on registered rows.
  found: Same synthetic registered marker (guide 0..50, station y=98..100, registered, 3 entities) plus the ineligible secondary label: `cp-reg-dongs` returns nil. Without the secondary label it returns 1 row. cp-reg-dongs (6642-6655) is used by Vẽ hình / Tính KL / export, so the same band contamination can silently drop an already-registered section.
  implication: The two-pass eligibility fix belongs in cp-st-resolve, the shared helper, not in GIUAK98.

- timestamp: 2026-10-22
  checked: Exact reproduction of the native .125 line.
  found: Guide x=100, station x=100, Text TK label at x=100.125, tkoff=0 → cp-st-dongs returns nil and prints exactly `Bỏ qua lý trình KM121+000.00: lệch X Text TK gần nhất 0.1250000.`
  implication: The message format and value are fully explained by the source. The source of the 0.125 geometric difference is not determinable offline.

- timestamp: 2026-10-22
  checked: All cp-reg-one refusal paths, 3216-3347.
  found: For a row that already resolved, the guide chain is guaranteed non-degenerate and the station handle/text exist, so the reachable refusals are: (a) output layer missing/frozen/locked via cp-lay-bad (3313, 5159-5164; H566_<source> is created by tb-h566-lay at 135-156); (b) top or bottom SOLID entmake failure (3316-3323); (c) tag TEXT entmake failure (3327-3329); (d) all 32 tag placements blocked by a bbox in obs (3184-3209). Any failure deletes this attempt's own entities (3339-3341). cp-reg-recs already tolerates a registration with no TAG (6593, 6609-6613, 6621).
  implication: The zero count is consistent with any of (a)-(d). (d) is reproduced above; (a) and (b) are already covered by the existing offline checks (scripts/check_kl_export.py:5236-5274). The log has no per-row reason, so the native branch remains unknown.

- timestamp: 2026-10-22
  checked: Read-only guard.
  found: `sha256sum src/kcs_cli/main.py` = ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689; no source edits were made. GitNexus graph tools were not used; targeted Grep/Read only, because the graph may be stale for AutoLISP.
  implication: Diagnosis-only boundary respected.

## Eliminated

- hypothesis: The .000 X spacing printed by the command proves the sampled offset is exactly zero.
  evidence: It is `rtos off 2 3`, only three decimals (3443). A nonzero calibration below 0.0005 prints as .000 and would still fail the 1e-6 comparisons.
  timestamp: 2026-10-22

- hypothesis: The log's "Bỏ qua 0 ..." counters prove no labels were rejected.
  evidence: Those counters are only updated in the command-line branch 3483-3510; the GUI branch never updates them (3454, 3458-3467).
  timestamp: 2026-10-22

- hypothesis: The "19.103/8.170" messages name the nearest guide inside the row band.
  evidence: `near` iterates all `gs` drawing-wide (6403-6407); the band phrase is an extra annotation. If the calibrated-X guide existed anywhere, the distance printed would be 0.000.
  timestamp: 2026-10-22

- hypothesis: The marker failure is simply "no labels matched" (empty srows).
  evidence: The partial-failure message at 3549-3550 is printed only inside the nonempty-srows branch; the zero count comes from every cp-reg-one returning nil.
  timestamp: 2026-10-22

- hypothesis: entmake of the XDATA payload fails because 1010 points are 2D.
  evidence: tb-pt forces a 3D point (73-77) and tb-segs routes LINE and straight polylines through it (538-567), so stored endpoints are 3-element lists.
  timestamp: 2026-10-22

## Resolution

root_cause: The native zero-success result is localized to cp-reg-one after nonempty association results, but its exact drawing-specific refusal branch is not determined from the generic log. Two independent code failure modes were reproduced offline and are now fixed: cp-st-resolve let ineligible station annotations shape row bands before X/TK qualification (also affecting registered rows), and cp-reg-tag-put's all-entity bounding-box clearance rejected all 32 tag positions inside an enclosing object's bbox, causing cp-reg-one to roll back its dots. Neither reproduction proves the user's drawing took that branch; layer state and native entity creation remain unresolved alternatives.
fix: Applied in D:/cty566/kcs-tool/autolisp/hoang_566.lsp. cp-st-resolve builds column/row bands only from labels that carry their own calibrated X and TK evidence (falling back to all station boxes only when no label qualifies, preserving the existing outside-band diagnostic); both cp-st-dongs and cp-reg-dongs use it. cp-reg-tag-put now uses cp-reg-blocker/cp-reg-obst-p: a straight LINE or straight open/closed polyline blocks only by its own strokes (closed outline closing edge included), while text, filled/unsupported objects and non-straight geometry keep the conservative bbox refusal. Every cp-reg-one refusal prints a reason-coded line with guide/station handles and label text, naming entmake/XDATA, layer, identity, or the first clearance blocker. The sample offset and band/TK diagnostics print 7 decimals with tkoff and Text TK X. GUI mode no longer prints the command-line-only skip counters as zeros.
verification: REGRESSION RED before production edits: `uv run --no-sync python -X utf8 scripts/check_kl_export.py` -> `FAIL: an ineligible secondary label must not resplit the band` (exit 1). After the fix the debugger and manager independently ran all required commands from D:/cty566/kcs-tool: `uv run --no-sync python -X utf8 scripts/check_kl_export.py` -> two PASS lines and OFFLINE ONLY notice, exit 0; `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` -> one PASS line and OFFLINE ONLY notice, exit 0; `uv run --no-sync python -X utf8 scripts/check_low_line.py` -> one PASS line and OFFLINE ONLY/Host UAT pending notice, exit 0; `git diff --check` -> no output, exit 0. Combined exact manager status: `EXITS: check_kl_export=0 check_cpdg_boundary=0 check_low_line=0 diff_check=0`. Regression tests use the loaded production defuns: band differential for cp-st-dongs and cp-reg-dongs, a real closed 4-vertex frame, a stroke and a text blocker forcing tag movement, and an enclosing HATCH refusal with atomic cleanup. Protected CLI SHA256 remains ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689; Lisp UTF8 BOM retained, 8548 CRLF and 0 bare LF. Native UAT not performed.
files_changed: D:/cty566/kcs-tool/autolisp/hoang_566.lsp, D:/cty566/kcs-tool/scripts/check_kl_export.py, D:/cty566/kcs-tool/.planning/debug/h566-register-zero-markers.md, D:/cty566/kcs-tool/.planning/STATE.md

### Historical diagnosis-stage proposal (implementation disposition in Resolution above)

1. cp-st-resolve: add a first qualification pass so only labels with their own calibrated X relation (and TK confirmation) contribute to `ys`/column bands; then run the existing band resolver. This removes the reproduced band eviction without touching the 1e-6 TK threshold and without deleting secondary annotations. Applies to both cp-st-dongs and cp-reg-dongs because both call this helper.
2. cp-reg-one/cp-reg-tag-put: emit one reason per nil return (layer state/handle/type; which entmake failed; the first clearance blocker's handle, entity type and bbox; tagh and max k). Also split the 6400-6415 diagnostic into nearest-overall and nearest-in-band, and print the sampled `tkoff` plus the winning TK label X/handle so a native retry can tell sample-basis error from local geometry.
3. Preserve the current registration contract (two dots plus H566 label) while identifying the actual failed branch. The reader accepting TOP+BOTTOM without TAG (6593, 6621) does not by itself authorize declaring a label-less registration successful; that would be a deliberate behavior change requiring a separate decision. Likewise, a large containing bbox is not proof that its entity is harmless: do not automatically ignore frames/hatches/blocks by size or containment alone. If logging selects tag clearance as the native cause, make only a targeted clearance correction that distinguishes a containing object's empty interior from actual obstructing geometry, with the enclosing-frame reproduction as its regression case. Keep layer/entity-creation failures atomic and observable.
4. The two-pass eligibility proposal removes the reproduced influence of INELIGIBLE secondary annotations. It must not arbitrarily select a label where multiple labels genuinely satisfy the same X/TK evidence; retain explicit ambiguity handling rather than a nearest-label fallback.

Parent verification: corrected the implicit closed-outline edge to last endpoint -> first endpoint and made segment/rectangle contact inclusive, including collinear and corner touches. Added executable checks for the actual closing edge and boundary contacts; these failed before the correction. Localized the obstacle-loop variable for native AutoLISP dynamic scope. Reran all three existing checkers and git diff --check after the final corrections: all exit 0. Protected CLI SHA256 unchanged; native Lisp retains BOM+CRLF. Native UAT remains pending.

cycles: 1 bounded investigation dispatch + 1 authorized fix cycle (offline).
prevention: why not caught: existing offline registration fixtures did not cover enclosing straight-outline clearance or ineligible secondary-label band contamination; guard: both differential reproductions now live in scripts/check_kl_export.py using the loaded production defuns.
manager_disposition: Authorized implementation continuation complete offline. Regression RED was captured before the production edits; all required offline checks pass. The actual native writer-failure branch remains unconfirmed and native_uat is pending. No staging, commit, archive, or host operation was performed.
