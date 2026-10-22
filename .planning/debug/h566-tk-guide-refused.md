---
status: resolved
trigger: "H566: đã chọn Lý trình, Dóng TK, Text TK nhưng không vẽ được dóng TK qua tim"
created: 2026-10-22
updated: 2026-10-22
host_uat: pending
---

## Current Focus

hypothesis: REPRODUCED OFFLINE — whole-chain copies of a shared column axis and unbounded EXTEND can cross station rows. The GUI now limits copies to radius bands split at neighbouring same-X station midpoints, uses explicit pre-existing zone boundaries, disables edge extrapolation temporarily, and bounds the final copied geometry after EXTEND too. Opaque PICKSET iteration and complete native EXTEND selection phases are covered. This proves the synthetic failure/fix, not the exact geometry or acceptance on the user's DWG.
next_action: Offline fix and parent acceptance complete; native UAT remains pending. Reload the latest Lisp and retry on a drawing copy, without an automatic host action or approval.

## Resume note

Resumed after an interrupted run. No debugger child was spawned by this session-manager; the work was done in-session, so there is no child to resume. Partial edits were inspected before continuing (see Evidence).

## Symptoms

expected: H566 Vẽ hình draws the correct centerline TK guide for each eligible selected cross section, using the separate station/Text TK offsets and zone∩radius source restriction.
actual: H566 accepts all three sample picks, accepts a zone, then refuses and produces zero guides.
error: No native exception; generic refusal after showing station offset .000, exact log below.
timeline: Reported immediately after uncommitted quick 261022-0sx implementation; host acceptance was never established by the offline tests.
repro: H566 → choose Lý trình → choose Dóng TK → choose Text TK → Vẽ hình dóng tim operation → pick two zone corners.

DATA_START
Command: H566
Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
Chọn mẫu Lý trình:
Chọn mẫu Dóng TK:
Chọn mẫu Text TK:
Góc thứ nhất của vùng quét:
Góc còn lại:
Khoảng cách X giữa chữ và dóng đã chọn: .000
Chưa đủ Text TK, bán kính hoặc dóng tim xác định trong vùng chọn. dóng TK dừng.
dóng TK đọc 0 nét, bỏ qua 0 dóng lệch lý trình, bỏ qua 0 dóng không có đầu dưới, bỏ qua 0 nét không thẳng.
Không có gì để vẽ. Không ghi bản vẽ ra đĩa.

không vẽ được dóng tk qua tim
DATA_END

## Constraints

- Preserve ALL current uncommitted work; branch v1.4, HEAD ae1f401. No stage/commit/push/reset/stash.
- GSD debug workflow active. No AutoCAD/DWG/GUI/MCP host access. No auto-approval of any checkpoint.
- Investigate real native-vs-evaluator mismatches and overly restrictive guide/text/zone/radius semantics; do not bypass all safeguards or select arbitrary guides.
- Extend existing scripts/check_kl_export.py bounded real-defun tests; scripts/check_low_line.py remains the regression gate.
- Existing legacy scripts/check_cpdg_boundary.py main fails on retired cp-gui-seed/cp-gui-rows; unrelated.
- After a fix, report headless evidence honestly; do not claim reproduction or acceptance on the user's DWG.

## Evidence

- Before the host report, check_kl_export.py and check_low_line.py passed. Core pytest: 602 passed, 9 deselected, 8 warnings, excluding requires_excel/requires_tessdata.
- Current quick task and summary: .planning/quick/261022-0sx-autolisp-text-tk-centerline-calibration-/.
- Existing symptoms fully supplied in conversation; no need to re-ask the five standard symptom questions.
- HEAD ae1f401 had no `cp-st-dongs`: its GUI GIUAK98 branch used the command-line scan (`kg-text-xs` + `ssget "C"` + `kg-keep`). 261022-0sx replaced that branch with the shared resolver, so the regression is the new conjunction, not the old scan.
- Pre-fix conditions inspected (working tree before editing): `cp-st-tk-hit` required `(cpg-disk (cadr tk) (list dx y) *CPDG-RAD*)` on the TK label *and* an exact 1e-6 `dx - tkx = tkoff`; `(or miss amb)` discarded every resolved station if one station lacked a candidate. The positive-radius gate is a deliberate contract (user requires zone AND radius) and is retained.
- RED probe with synthetic geometry (radius 5, guide crossing the station row, TK label 200 units above): the discarded predicate `cpg-disk(TK-box, [100 99], 5)` evaluates False for the TK annotation while `cpg-disk(guide-box, [100 99], 5)` evaluates True. The old conjunction therefore rejected a valid station on the label's position alone. This proves the label-disk defect on a synthetic host, not the user's DWG.
- GREEN after corrected fix: `scripts/check_kl_export.py` PASS (exit 0): TK label outside the circle resolves with the correct TK offset; a wrong/missing TK relation refuses even with one candidate; two station-qualified guide Xs keep the one nearest the calibrated TK target (reversed enumeration identical) and an equal-residual tie refuses; a missing positive radius refuses with the explicit radius message; a no-guide Lý trình label is skipped; a source outside the zone or outside the radius is excluded.
- `scripts/check_low_line.py` PASS (exit 0) after the change; standalone/PLD path untouched (`*GUI-FROM*` nil takes the old nearest-to-tx+off branch).
- Native behavior is still unverified: no AutoCAD/DWG/DCL host was run. The user's actual drawing radius and Text TK geometry remain unknown, so the exact cause of the reported run is not confirmed. Because the user's flow log shows no radius entry, a missing positive radius is a plausible host-side trigger for the generic refusal, but that is a settings/diagnostic finding, not proof.

## Follow-up native report — duplicate guide

DATA_START
nó lại bị vẽ 2 dóng tk (tôi kiểm tra thì khoảng cách ngang từ text tk đến tim của dóng tk thứ 2 khác với với khoảng cách mà lisp đo được, nhưng vẫn vẽ vào)
DATA_END

The previous offline resolution is superseded by this report. User confirms a drawn second guide has the wrong horizontal TK distance. Broad spacing-derived tolerance/nearest-candidate fallback is not authorized for the independent TK calibration: require the measured signed offset within numerical epsilon. Exact native geometry is still unknown; reproduce the predicate/source-body failure headlessly without claiming DWG acceptance.

## Eliminated

- Picker/row storage: `gui-field-pick` stores layer + ENAME for all three roles; `gui-src` returns the ENAME and `cpg-tk-off` measures the live pair. The reported log shows all three samples accepted, so calibration storage is not the cause.
- `bc-ent-box` shape mismatch: records are flat `(ename x0 y0 x1 y1)` and every `cpg-disk`/`cp-st-tk-hit` caller passes that shape; `(car (cadr g))` is the guide ENAME.
- `gui-zone-has`/`ssmemb` type comparison: ENAME vs ENAME and unrestricted outside a GUI operation; no native-vs-stub divergence found.
- `kg-sep` zero padding from duplicate guides: near-equal X values within 1e-6 are ignored, so duplicates cannot collapse the station tolerance to zero.

## Resolution

root_cause: Synthetic defects proven in the 261022-0sx resolver: (1) `cp-st-tk-hit` required the Text TK label — a reference annotation, not a source object — to satisfy the station radius circle, so a label drafted outside the section geometry invalidated an otherwise valid guide; (2) the same helper matched the signed TK X relation to 1e-6, so ordinary drafted label placement failed; (3) `(or miss amb)` discarded every station when any selected station lacked a candidate. The positive-radius requirement is a user settings contract (zone AND radius), not a defect; only its refusal was opaque. The exact trigger on the user's DWG is unconfirmed.
fix: `cp-st-dongs` keeps the GUI gate on the station offset + Text TK layer/scalar + positive station radius, with an explicit "Chưa nhập bán kính dương cho lý trình" diagnostic. Source guides stay confined to zone AND positive radius. `cp-st-tk-hit` no longer disk-tests the label and uses the shared `kg-keep` drafting slack; it now confirms EVERY station-qualified GUI candidate (not just ambiguous ones) and keeps a candidate only when no other candidate X is strictly nearer the calibrated TK target for the same anchor (1e-6 ties survive, so ambiguity refusal stays authoritative). A no-guide station label is skipped with a diagnostic; failed TK evidence, tied ambiguity, or a missing radius refuses the operation. Standalone GIUAK98/CPDGX/BIENK98/KL contracts and source/undo safeguards are unchanged.
verification: Parent reran check_kl_export.py PASS (exit 0) and check_low_line.py PASS (exit 0) after final changes; git diff --check clean. Also localized cp-st-tk-hit's loop variable, replaced GIUAK98's old generic missing-input claim with neutral failure text, asserted the specific ambiguity reason, and added/asserted a per-station skip diagnostic. RED probe of the discarded TK predicate recorded above. Native host UAT not performed; no AutoCAD/DWG/DCL access. STATE.md updated by parent with offline resolution and pending native verification.
files_changed: autolisp/hoang_566.lsp, scripts/check_kl_export.py, .planning/debug/h566-tk-guide-refused.md

## Reopened: user reports a second TK guide drawn on one section (supersedes prior claim)

- Retraction: the earlier assertion that the strict 1e-6 TK offset was itself a defect was never proven and is withdrawn. The user measured the second guide's Text TK distance and it differs from the sample, yet it was drawn.
- Proven synthetic root cause: `cp-st-tk-hit` accepted `res <= tol` with `tol = 0.5 * min guide spacing`, so a guide merely nearest to a zone-wide anchor was licensed instead of the guide at the sampled signed distance. RED: the two-guide/two-label fixture returned `[[[100,99],'ga'],[[110,99],'gw']]` (gw residual 1.5 <= old tol 5). GREEN after exact `<= 1e-6`: only `ga` resolves and GUI GIUAK98 copies exactly one guide at X=100.
- Fix: `cp-st-tk-hit` takes `(dx tkoff tks)` and requires the sampled distance exactly; nearest is not evidence. A station whose candidates all fail is skipped (not an abort), with reason `Dóng tim không khớp khoảng X Text TK hiện tại.`; true ambiguity (two identities) still refuses. Zone AND positive radius, label-outside-circle, and the separate station-text tolerance are unchanged.
- Regressions added: singleton wrong distance rejected for both signs and zero; two close Xs select only the exact one (reversed enumeration identical); sole/nearest wrong guide for a second nearby label skipped while the measured guide is copied once in real `cp-st-dongs` and GUI GIUAK98. Obsolete "nearest off by 0.2 is okay" fixture changed to the exact invariant.
- Evidence: RED `scripts/check_kl_export.py` FAIL `[[[100.0,99.0],'ga'],[[110.0,99.0],'gw']]`; GREEN `check_kl_export.py` exit 0, `check_low_line.py` exit 0. Host UAT remains unperformed; exact cause/acceptance on the user's DWG is unconfirmed until they retry.
- Borrowed-anchor note: exact matching still allows an anchor from another section to confirm a guide only if the sampled distance coincides exactly; not reproduced with the user's data and no vertical calibration/persistence was added.

## Reopened: large selected zone emits only one guide

DATA_START
Command: H566
Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
Góc thứ nhất của vùng quét:
Góc còn lại:
Khoảng cách X giữa chữ và dóng đã chọn: .000
dóng TK đã đè 1 pline lên dóng tim và Extend đầu dưới, bỏ qua 0 dóng không có đầu dưới, bỏ qua 0 nét không thẳng, bỏ qua 0 dóng lệch lý trình. Nét mới nằm trên layer H566_ cộng layer nguồn, màu hiện hành. Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.

khi tôi quét rất nhiều mặt cắt, thì nó chỉ trả về 1 dóng tk được vẽ, nhưng nếu tôi quét ít (1 hoặc 3 4 mặt cắt) thì lại được. fix cho tôi
DATA_END

- Expected: every eligible selected section produces its own correct TK guide; selecting extra unrelated sections cannot remove an already eligible guide.
- Actual: bulk zone creates one guide; small 1–4 section zones work. No refusal or skip is shown in the supplied log.
- This new native report supersedes the earlier offline resolution as an acceptance claim. Do not weaken the independently measured signed TK distance to address the bulk symptom.
- All current uncommitted work and the same no-host/no-commit/manual-checkpoint constraints remain in force. GitNexus has no index for this repository (only unrelated repositories available); inspect the live source and all callers directly.

## Resolution: bulk zone (supersedes the acceptance claim)

root_cause: Two distinct size-dependent defects, in the order the log points at them.
(1) **Native capture (primary, matches the log signature).** `gui-op` captured the authoritative `*GUI-ZONE*` with a bare `ssget "C" p1 p2` while the drawing stayed at the user's opening view. Native Crossing selects only geometry visible in the drawing area (Autodesk ssget reference contrasts `X` as the method that includes entities "out of the visible screen"; Lee Mac's reference states the caution explicitly and recommends zooming to the selection window, then zoom previous). For a large zone most sections were never in `*GUI-ZONE*`; `gui-zone-has` therefore never gathered their station labels, guides or Text TK anchors. An omitted station is silently absent, which is why the supplied log shows 1 guide copied with **zero** per-station skip diagnostics — candidate rejection would have printed `Bỏ qua lý trình ...`. Small 1–4 section zones fit in the view, so they worked.
(2) **Resolver slack (secondary, proven offline).** `cp-st-dongs` computed one `kg-sep` over EVERY guide X in the zone and used half of it as each station's station-offset slack. One unrelated near-duplicate guide anywhere in a large scan shrank that slack below other sections' residual (ordinary drafted label placement), so adding unrelated sections could remove an already eligible guide. This violates "union of selected sections == separate scans" even with a complete zone.
Eliminated as size-dependent: `bc-records`/station gathers (they only filter by the captured zone; their own `ssget "X"` is drawing-wide), `cp-st-dongs` dynamic locals and identity dedup (dedup only collapses identical `(dx,y)`, which cannot represent two distinct sections), and GIUAK98 output consumption (per-spec `entmake`/EXTEND; the zero counters in the log show `srows` itself had one row).

fix:
- New `gui-capture (p1 p2)` is the one shared capture used by `gui-op`. It snapshots the opening view with the existing `cp-view-get`, zooms the same WCS box of the UCS corners with `cp-zoom-box`, captures the **same** `ssget "C" p1 p2`, then restores with `cp-view-put` (or `cp-zoom-back` when no snapshot exists) and restores the caller's OSMODE. Zooming moves the view only: zone membership, UCS corner semantics and source safety are unchanged, and the scan is never widened to `ssget "X"`.
- `cp-st-dongs` now measures the station-offset slack on the station's own row, per candidate, not from unrelated columns: `rowxs` holds the guide Xs that pass the same radius test the candidate loop applies, `kg-near-tab` sorts them once per row (`vl-sort`, which also drops exact duplicates) and gives each X the distance to its nearest different neighbour in one adjacent-pair pass, and `kg-near` allows half that distance (`<=`) — or the 1e-3 numerical fallback when the X has no distinct neighbour at all. A remote tight pair on the same Y therefore tightens only its own column, never a station in another column. Outside a GUI operation `keep` stays the old `kg-keep` over every guide, so standalone GIUAK98/CPDGX/BIENK98/KL semantics are byte-for-byte unchanged.
- `gui-capture` refuses to capture or dispatch when the window zoom does not confirm, guards every native call on the path with `vl-catch-all-apply` (view snapshot, zoom, crossing, view restore, previous-view fallback), restores the caller's OSMODE unconditionally, and returns nil on a failed or exceptional selection. `gui-op` treats that nil as the same empty-zone refusal.
- All prior invariants retained: exact signed TK offset (`cp-st-tk-hit`, <= 1e-6), source in zone AND positive station circle, Text TK annotation allowed outside the circle, true two-identity ambiguity refusal, source immutability, independent station/TK offsets.

verification (offline only):
- RED for defect (2), zone-wide slack, with the pre-fix resolver: `scripts/check_kl_export.py` FAIL
  `([(200.0, 999.0, 'gx')], [(200.0, 99.0, 'ga'), (200.0, 399.0, 'gb'), (200.0, 699.0, 'ge'), (200.0, 999.0, 'gx')])`
  — the bulk union resolved only the one exact section while the separate scans resolved all four.
- RED for defect (2) after the row-only intermediate fix, same-Y remote pair: FAIL
  `([(200.0, 399.0, 'gb')], [(200.0, 99.0, 'ga'), (200.0, 399.0, 'gb'), (300.0, 699.0, 'gc')])`
  — a tight unlabelled pair at X=800/800.7 sharing row a's Y (and 900/900.7 sharing row c's Y) still entered the row set, because the row circle tested only Y, and its 0.7 spacing removed the eligible X=200 and X=300 stations from the union scan.
- GREEN after the per-candidate fix: `check_kl_export.py` PASS (exit 0) and `check_low_line.py` PASS (exit 0); `git diff --check` clean.
- New same-Y regression (real `cp-st-dongs` and real GUI `c:GIUAK98`): three stations in two columns, one aligned sample pair, remote tight pairs at 800/800.7 and 900/900.7 on the same Y as eligible stations, subset-vs-union identity equality, reversed insertion order equality, and three copies at the measured X (200/200/300) in GUI GIUAK98.
- New capture-failure regressions: a zoom that raises (after clearing OSMODE) calls no selection, dispatches nothing, prints the refusal, and leaves OSMODE at the caller's value; a selection exception after a confirmed zoom still restores the view (`_.ZOOM _W` then `_.ZOOM _C`) and OSMODE, and dispatches nothing.
- New visibility model (bounded synthetic wrapper, explicitly not native evidence): the host stub adds one rule — a Crossing selection returns only on-screen names until a `_.ZOOM _W` runs. Under that model the old bare `gui-op` capture hands the real `c:GIUAK98` one section and creates one guide, while the real `gui-capture` zooms first, captures the full crossing and creates all three. This validates our branch order and the refusal path only; it cannot establish native host acceptance.
- New regression (real `cp-st-dongs` and real `c:GIUAK98`): many repeated-X/stacked rows plus irregular second columns, a live aligned sample pair (off = 0), labels drafted 0.4 off their guide, one bulk-only unlabelled near pair (200.0 / 200.7), a two-station row whose nearer guide has a wrong TK distance (must be skipped, not drawn), subset-vs-union equality, reversed insertion order equality, four copies at the measured X in GUI GIUAK98, and a frozen-source snapshot proving no source entity changed.
- New capture regression: `gui-capture` snapshots, issues exactly `_.ZOOM _W`, captures exactly one `"C"` selection after that zoom, then `_.ZOOM _C`; without a usable snapshot it falls back to `_.ZOOM _P`; OSMODE is restored; the captured set is the crossing result, not a widened scan.
- Proven vs not proven: the resolver defect (2) is **reproduced offline** (RED→GREEN above) and is independent of the native display. The capture/visibility defect (1) is **documented and consistent with the supplied log** (Autodesk `ssget` reference and Lee Mac's explicit caution; 1 guide copied with zero per-station skip diagnostics) but is **not reproduced on the user's DWG** — the host stub has no display model, and the synthetic visibility wrapper only models our branch order. `host_uat: pending`; exact acceptance on `BVHC dao dap dot 13.dwg` is unconfirmed until the user retries a bulk scan on a copy.

files_changed: autolisp/hoang_566.lsp (new `gui-capture` with guarded native calls; `gui-op` refusal message; new `kg-near-tab` and `kg-near`; `cp-st-dongs` per-candidate slack), scripts/check_kl_export.py (same-Y/remote-pair bulk regression, visibility model, zoom-failure and selection-exception cleanup; `gui-capture`/`kg-near-tab` registered, gui-op catch count updated), .planning/debug/h566-tk-guide-refused.md.

### Parent acceptance and final cleanup

- Independently reran both AutoLISP headless checkers successfully after the final agent patch.
- An additional failure injection found that a zoom could move the view and then raise or return nil: the first guarded implementation refused drawing but did not restore the available view snapshot on that failure. RED: `FAIL: [['_.ZOOM', '_W']]` (missing restore). `gui-capture` now restores a valid opening snapshot regardless of zoom confirmation, attempts Zoom Previous only after a confirmed zoom, and refuses dispatch if view restoration is unconfirmed. Added both exception-after-movement and nil-after-movement checks; existing selection-exception cleanup remains covered.
- Final parent run: `check_kl_export.py` PASS, `check_low_line.py` PASS, `git diff --check` clean. Source encoding checks remain part of `check_kl_export.py` (one UTF-8 BOM, CRLF-only AutoLISP/DCL).
- Independent offline Python core suite: `602 passed, 9 deselected, 8 warnings in 33.25s`, excluding requires_excel/requires_tessdata. Warnings concern the existing openpyxl WMF support and ZipFile cleanup. No production Python core files changed in the subsequent Lisp-only cleanup.
- Native visibility documentation independently checked: https://www.lee-mac.com/ssget.html states that C/W select only visible objects and recommends zooming to the selection window then restoring the view. This is documentation evidence, not a run of the user's DWG.
- No native host access or auto-approved checkpoint; no stage/commit/push/reset/stash. Native UAT remains pending.

## Reopened: bulk guide crosses multiple station labels

DATA_START
nếu quét quá nhiều mặt cắt cùng lúc, nó sẽ kẻ dóng tk đi qua nhiều lý trình cùng lúc. quét ít thì ko sao
DATA_END

- Expected: each section's TK guide remains local to its assigned section and is not extended through other station labels merely because more sections are selected.
- Actual: large scans produce a guide crossing multiple lý trình; small scans do not. No new error log or native geometry has been provided.
- Investigate both ownership/duplicate use of long source guides and the native creation/EXTEND cutting-edge scope; do not assume one is proven without a reproducer.
- Previous synthetic regressions checked counts, X, identity and source immutability, but did not establish actual endpoint/extension isolation. Their acceptance claims are superseded by this new report.
- Existing no-host/no-commit/source-safety/manual-checkpoint constraints remain. Do not weaken exact signed TK distance or zone∩positive-radius to address the symptom.

## Resolution: section isolation (supersedes the previous acceptance claims)

root_cause: The resolver hands the *same* source guide entity to several station rows when one long axis serves a stacked column, and `c:GIUAK98` then copied that source's whole vertex chain per row (`tb-poly-data` copies every vertex). Every emitted guide therefore ran the full length of the source axis and crossed every other lý trình label in the column — the exact reported symptom, and the reason it only appears when many sections are scanned. The resolver was not assigning a wrong owner: one guide genuinely passes several rows, which is normal drafting for a column axis. The defect was that the *output* kept the source's global extent instead of the station it was drawn for. A second, independent defect amplified it: GUI `EXTEND` was issued with an empty boundary response, so boundaries were every entity present at command time — this run's fresh copies and curves outside the zone included — and an end could be pulled to another section's edge.

fix (smallest proven change, GUI path only):
- `kg-clip-y (pts lo hi)` (hoang_566.lsp:2745) cuts a copied chain to the row's own positive-radius Y band `[yrow - *CPDG-RAD*, yrow + *CPDG-RAD*]` before the spec is built (`c:GIUAK98`, clip applied at 3118). A chain that never enters the band is left unchanged; an existing band edge is not duplicated. No arbitrary length and no tolerance is involved: the band is the station's own radius, already required for source eligibility.
- `kg-bnd-set (recs cen rad skip)` (2783) builds each station's boundary selection from **pre-existing** zone curve records whose box meets that station's circle (`cpg-disk`), skipping the resolved guide entities themselves. `c:GIUAK98` gathers zone curve boxes once into `brecs` (zone membership unchanged), and issues one `EXTEND` per station with that explicit selection set (3232). A station with no local edge issues no `EXTEND` rather than borrowing a neighbour's; the standalone/CLI path keeps its single drawing-wide stream untouched.
- The `(ename pick)` token still targets the copy's outer end (`kb-inpt`, unchanged); only the allowed cutting edges and the emitted extent became station-local.

verification (offline only, bounded host stubs; AutoCAD was not run):
- New section-isolation fixture (`scripts/check_kl_export.py:4408`, `iso_site`) with real `cp-st-dongs` and the real GUI `c:GIUAK98`: six stacked rows in one column sharing a single guide axis spanning y 0–1800, a same-Y row of three sections at x 300/500/700 with short guides, one local edge for row 0 and one for section `js0`, a far edge below the column, a top edge, an edge outside the captured zone, and a frozen-source snapshot. The EXTEND stub (`extend_cmd`, 3197) models proper crossings, the nearest edge, and updates both the endpoint and the box, so assertions check **both Y endpoints**, band ownership and boundary identities — not count/X.
- RED, hypothesis (a) shared source chain copied whole (clip removed, real bodies): `check_kl_export.py` FAIL
  `([(0.0, 1800.0), (0.0, 1800.0), (0.0, 1800.0), (0.0, 1800.0), (0.0, 1800.0), (0.0, 1800.0), (1942.0, 1985.0), (1945.0, 1985.0), (1945.0, 1985.0)], [(39.0, 159.0), (339.0, 459.0), (639.0, 759.0), (939.0, 1059.0), (1239.0, 1359.0), (1539.0, 1659.0), (1942.0, 1985.0), (1945.0, 1985.0), (1945.0, 1985.0)])`
  — six copies each spanning the whole column, crossing all six station labels.
- RED, hypothesis (b) global cutting edges (clip present, GUI `EXTEND` boundary response `""`): FAIL
  `([(20.0, 159.0), (339.0, 459.0), ...], [(39.0, 159.0), (339.0, 459.0), ...])`
  — row 0's lower end was dragged from its band edge y=39 to the outside-zone edge at y=20, i.e. out of its own station circle and beyond any local edge.
- GREEN with the fix: nine copies, spans equal to the six radius bands plus `(1942,1985)` and two `(1945,1985)`; every span fits exactly one station band with no other row mid inside; exactly two `EXTEND` commands, each with an explicit pre-existing zone set (`ifoot` for row 0, `jfoot` for `js0`), no created copy and no outside-zone entity used as an edge; `UNDOCTL` still 1; source snapshot unchanged; reversed insertion order equal; a separate scan of one row equals that row's union span `(639,759)`; resolver identities identical between one-zone and union scans.
- `check_kl_export.py` PASS (exit 0), `check_low_line.py` PASS (exit 0), `git diff --check` clean (exit 0). AutoLISP: one UTF-8 BOM, 7698 CRLF, 0 lone LF. Python: no BOM, LF-only.
- Not proven: native `EXTEND` behaviour on the user's drawing (especially collinear cutting edges) and the user's actual section layout. The stub is a bounded model. `host_uat: pending`. Evidence still needed from the host if the report persists: the source guide entity's start/end Y and X, which station rows its X serves, and whether the drawn guide lies inside any station's radius band.

files_changed (this round): autolisp/hoang_566.lsp — section-local clip/band/boundary helpers and GUI GIUAK98 wiring; scripts/check_kl_export.py — endpoint-aware native boundary model and section-isolation fixtures; this debug artifact. Parent also updated STATE.md and the quick summary after acceptance.

### Parent acceptance — native contracts and overlapping bands

The radius-only intermediate described above was insufficient and is superseded by the final rules below. Whole-column drafting is a synthetic fixture, not a confirmed fact about the user's drawing.

- Native PICKSET is not an AutoLISP list. The initial `foreach en *GUI-ZONE*` failed when the test used an opaque selection object: RED `foreach requires a list`. The code now iterates via `sslength`/`ssname`; the opaque-PICKSET regression remains.
- Explicit EXTEND cutting edges require a terminating empty response before selecting a copy. The initial stream omitted it; the phase-faithful stub failed on `['_.EXTEND', ['jfoot'], ['new2', [300,1945.5,0]], '']`. Fixed stream: `EXTEND`, boundary set, `""`, `(copy pick)`, `""`. Standalone stream is unchanged.
- A boundary box touching a circle is not proof that its actual ray intersection lies in that station. Added an in-zone diagonal whose box overlaps the circle but intersects at y=20 outside row 0's band, and a finite edge whose EDGEMODE=1 extrapolation hits y=1900. RED endpoints included `(20,159)` and `(1900,1985)` instead of `(39,159)` and `(1945,1985)`. GUI now saves/disables/restores EDGEMODE and re-clips only each newly created copy after native EXTEND; source entities are never edited. Busy native commands suppress further command/entity work. A failed final limit removes that new copy rather than leaving a spanning line; failure injection proves all sources survive and the undo group/settings restore.
- Radius bands themselves can overlap. New fixture uses radius 400 for station spacing 300. Counterfactual run with radius-only `kg-row-band` fails: `('new3',1199,1800,[1299,1599])` — one copy crosses two station rows. Final `kg-row-band` intersects the user's radius with midpoints to adjacent resolved station centres on the same guide X. Final output is limited to this band before AND after EXTEND; all six column copies contain exactly one station midpoint even for overlapping radii.
- `kg-clip-y` now refuses no-hit or disconnected pieces rather than inventing a connecting segment. Both cases are tested. The native DXF stub preserves dotted scalar pairs, so freshly created LWPOLYLINE copies can be parsed again by the real `tb-segs` and checked/modified by identity rather than silently treating a scalar `cdr` as a singleton list.
- Final parent run: `check_kl_export.py` PASS (including nine output copies, exact Y endpoints, reversed order, non-overlapping separate/union equality, oversized radii, EDGEMODE=1 restore, finite/diagonal/outside-zone edges, failed-limit removal, opaque selections and complete native command phases); `check_low_line.py` PASS; `git diff --check` clean. Encoding checks pass (one BOM, CRLF-only Lisp/DCL). No native host/DWG access, stage, commit or push. HEAD remains ae1f401; host_uat remains pending.

Final source anchors: `kg-clip-y` 2743, `kg-row-band` 2779, `kg-limit-copy` 2798, `kg-bnd-set` 2824, `c:GIUAK98` 3002; the final clip/EXTEND handling is inside that command's owned undo group.
