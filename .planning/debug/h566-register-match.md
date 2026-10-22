---
status: resolved_offline
trigger: "H566: giữ input bán kính ở Lý trình nhưng chỉ lọc Vẽ hình/Tính KL; Đăng ký từ chối dù lý trình/dóng/Text TK đã khớp"
created: 2026-10-22
updated: 2026-10-22
host_uat: pending
guardrail_verdict: offline_proven
---

## Current Focus

hypothesis: Confirmed offline. `cp-st-resolve` built each station's Y row band from
the mid Y of every lý trình label in the captured zone, without column ownership.
A label in an unrelated column could split the band above/below a correct guide,
so the guide was dropped before the X and exact signed-TK checks ever ran. Fixed
with a section-local band (horizontal label-box overlap). The radius-input move in
quick 261022-jlz was a separate misunderstanding and is reverted.
next_action: Native UAT on the user's drawing remains manual. Đăng ký with two
corners over matching sections; if it still refuses, read the new per-station
diagnostic (nearest guide X residual / band side / Text TK residual).

## Symptoms

expected: One shared Bán kính input remains on Lý trình only. It affects objects in Vẽ hình/Tính KL only, never the station-tab inputs or Đăng ký. Đăng ký accepts the currently calibrated lý trình + dóng + Text TK evidence in the selected zone.
actual: Previous task removed radius from Lý trình and added it to the other two tabs. Registration prints station and TK mismatch messages and creates no guide despite the user checking the match.
error: No native exception; semantic refusal below.
timeline: Reported after uncommitted quick task 261022-jlz. Exact native geometric cause not established offline.
repro: H566 -> Đăng ký -> select two corners covering matching sections.

DATA_START
Command: H566
Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
Góc thứ nhất của vùng quét:
Góc còn lại:
Khoảng cách X giữa chữ và dóng đã chọn: .000
Bỏ qua lý trình KM123+642.27: không có dóng khớp X trong zone.
Dóng tim không khớp khoảng X Text TK hiện tại.
Không xác định được dóng tim trong vùng chọn. dóng TK dừng.
dóng TK đọc 0 nét, bỏ qua 0 dóng lệch lý trình, bỏ qua 0 dóng không có đầu dưới, bỏ qua 0 nét không thẳng.
Không có gì để vẽ. Không ghi bản vẽ ra đĩa.
DATA_END

## Constraints

- GSD debug workflow active. Existing symptoms supplied; do not re-ask routine intake questions.
- Preserve all existing uncommitted work on v1.4, base b2c4a36. No git add/commit/push/reset/stash/clean.
- User requested Haiku execution. No new dependencies or large infrastructure; reuse the existing bounded real-Lisp harness.
- No AutoCAD/Excel/DWG/GUI/MCP host actions. Any native UAT remains manual and not auto-approved. Offline completion is not native acceptance.
- LSP/DCL must retain one UTF-8 BOM and CRLF-only line endings.
- Keep Đăng ký in Lý trình, keep H566REG marked-guide-only detection for Vẽ hình/Tính KL. Do not reintroduce old/off-layer guide scans there.
- Preserve separate signed station/TK offsets. A nearest-but-wrong TK offset must still fail; do not merely widen epsilon or remove proof to silence the refusal.
- Correct radius DCL actions/fills and real callbacks in tests; do not weaken/delete other behavioral tests or bypass real helpers.
- Existing quick plan/summary wrongly specify moving radius. Record this correction, not a claim that the old plan matches the user's intent.

## Evidence

- timestamp: 2026-10-22 RED, before the resolver patch. Added a real-defun
  regression to `scripts/check_kl_export.py` (`band_site`/`band_rows`): section 1
  label (100,100) with its guide at (100,140..180), TK anchor x=96 (signed
  offset 4), plus an unrelated column label (300,120). Running
  `uv run --no-sync python -X utf8 scripts/check_kl_export.py` failed with
  `FAIL: (False, None, [(100.0, 400.0, 'ng2')], ['\\nBỏ qua lý trình Km35+0.00:
  không có dóng khớp X trong zone.', '\\nBỏ qua lý trình Km35+0.20: không có
  dóng khớp X trong zone.'])`. Only the section untouched by the unrelated
  label resolved. The excluded guide was dropped by `kg-band-meet` (min Y 140 >
  upper band edge 110), before `kg-near` and `cp-st-tk-hit` ran. This is the
  same "không có dóng khớp X trong zone" line as the supplied log.
- timestamp: 2026-10-22 Root cause in `cp-st-resolve` pass 1: `ys` collected
  `(bc-mid it 1)` for every selected station label in the zone, with no column
  key. `kg-st-band` then split at the midpoint to the nearest Y anywhere in the
  zone. A correctly matched guide above/below its own label could therefore be
  outside the band. The per-candidate X slack (`kg-near-tab`/`kg-near`) and the
  exact signed TK test (`cp-st-tk-hit`, 1e-6) were never reached.
- timestamp: 2026-10-22 GREEN after the patch: `check_kl_export.py`,
  `check_cpdg_boundary.py`, `check_low_line.py` all print PASS;
  `git diff --check` exits 0; both `hoang_566.lsp` and `hoang_566.dcl` keep
  exactly one UTF-8 BOM and LF == CRLF.
- timestamp: 2026-10-22 Radius input: DCL now has exactly one `v_rad`/`f_rad`
  row, in `station_gui`; `kcs_gui`/`lt_gui` have none. `station-gui-actions`
  owns the `f_rad` pick request and `station-gui-fill` owns the displayed value.
  `gui-actions`, `gui-fill`, `lt-gui-actions`, `lt-gui-fill` carry neither.
  Tests assert layout rows, real callback text and fill output, not layout text
  alone.
- timestamp: 2026-10-22 Remaining native unknowns (not claimed as solved):
  the supplied log also ends with "Dóng tim không khớp khoảng X Text TK hiện
  tại", which requires at least one station whose candidates passed the band
  and X relation but failed the exact TK residual. Text TK anchors are gathered
  from the captured native Crossing selection only, so an anchor on an off or
  frozen layer (or outside the window) is absent; `gui-zone-has`'s hidden-layer
  fallback covers Dóng TK geometry, not TEXT anchors. The user's DWG was not
  read, so which trigger applied there is unknown. New per-station diagnostics
  now report the nearest guide X residual, whether the band or X rejected it,
  and the nearest Text TK residual (or that no anchor survived the zone).

## Resolution

root_cause:
- Registration refusal (offline repro): the shared resolver filtered candidate guides by a drawing-wide Y band built from every station label in the zone. Labels in other columns split the band, so an exact same-column guide above/below its label was rejected before the X and signed-TK checks.
- Separate process cause: quick 261022-jlz moved the single radius input off Lý trình onto Vẽ hình/Tính KL. That was our misunderstanding; the user never approved it.

fix:
- `cp-st-resolve`: pass 1 keeps each station label box; per-label band uses only
  labels whose box horizontally overlaps this label's box (section column own
  their alignment X), so another column can never narrow the band. No radius is
  read. Same-X stacked sections still split at their own midpoints.
- Removed the leftover `(princ (list 'IT ...))` and `*GUI-DBG*` write from the
  candidate dedupe.
- Added bounded per-station retry diagnostics: nearest guide X residual and
  band side when no candidate passed, nearest signed Text TK residual (or
  missing anchor) when TK evidence rejected the survivors. Exact TK epsilon
  and signed offsets are unchanged.
- `hoang_566.dcl`: one radius row (`v_rad`/`f_rad`) restored in `station_gui`;
  removed from `kcs_gui` and `lt_gui`. `hoang_566.lsp`: `station-gui-actions`
  and `station-gui-fill` own the radius edit/display; object pages neither
  register the callback nor fill the tile. `*CPDG-RAD*` remains the one stored
  radius and is read only by Vẽ hình/Tính KL object filtering.
- Tests updated to assert the real callbacks/fills and the new ownership, plus
  the column-local band (reversed enumeration and radius nil/tiny/large give
  identical rows) and the per-station diagnostic residual.

verification:
- `uv run --no-sync python -X utf8 scripts/check_kl_export.py` PASS
- `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` PASS
- `uv run --no-sync python -X utf8 scripts/check_low_line.py` PASS
- `git diff --check` clean; one BOM and CRLF-only in both LSP and DCL.
- Native UAT NOT run and NOT accepted: no DWG, AutoCAD, Excel or GUI action.

corrective_pass_2026-10-22:
- Found by targeted verification after the first green: `(setq near (cons d (cadr g)))`
  flattened `(d en x0 y0 x1 y1)`, so the diagnostic passed an ENAME to
  `kg-band-meet` and would throw on a finite band side. Reverted to
  `(list d (cadr g))` and declared `d` local in `cp-st-resolve`.
- Real-defun RED (pre-fix forms): new `outside` fixture — two same-column labels
  (100,100)/(100,400), nearest guide at x=101 y=300..340 (outside os1's edge
  250), no qualifying candidate — failed with
  `TypeError: '<=' not supported between instances of 'str' and 'float'` inside
  `kg-band-meet`. GREEN after the fix: the command refuses normally and prints
  "ngoài dải Y của mặt cắt" for Km35+0.00.
- Text TK residual now printed with 7 decimals (`rtos tkres 2 7`): a 0.0005
  near miss at the 1e-6 gate previously printed "0.001"/"0.000" and read as an
  exact match. Regression asserts "0005000" in the refusal note.
- All three checks and `git diff --check` rerun PASS after the corrective pass.


files_changed:
- autolisp/hoang_566.lsp
- autolisp/hoang_566.dcl
- scripts/check_kl_export.py
- scripts/check_cpdg_boundary.py
- .planning/quick/261022-jlz-autolisp-station-registration-and-radius/261022-jlz-SUMMARY.md

## Manual UAT remaining

1. APPLOAD the patched `hoang_566.lsp`, run H566; confirm Bán kính is on Lý
   trình only, editable there, and absent from Vẽ hình/Tính KL.
2. On Lý trình, pick Lý trình, Dóng TK, Text TK and the radius; run Đăng ký over
   two corners covering the matching sections. Expect new H566REG guides.
3. If it still refuses, capture the new per-station diagnostic lines: they name
   the nearest guide X residual, whether the row band or the X relation rejected
   it, and the nearest Text TK residual / missing anchor.
4. Vẽ hình and Tính KL must still use the stored radius for object filtering
   and only H566REG-marked guides.
