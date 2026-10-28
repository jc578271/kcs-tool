---
status: awaiting_human_verify
trigger: "trong phần vẽ nỗi nét thấp trong autolisp, nếu không nằm trong screen thì không vẽ được. fix cho tôi"
created: 2026-10-27
updated: 2026-10-27
---

## Current Focus

hypothesis: CONFIRMED OFFLINE — c:DANHCAP re-ran a native Crossing `(ssget "C" p1 p2 flt)` at the view gui-capture had restored; native Crossing only returns on-screen geometry, so the off-screen part of the picked window was dropped. Fixed through the shared cp-window-ssget.
test: visibility-model regression on the real c:DANHCAP and on the shared helper.
expecting: both sections joined in GUI and command-line paths; zero Crossing selections in a GUI operation.
next_action: Human native UAT on a drawing copy: run the dialog row "nối nét thấp" over a window larger than the view (pan between the two corner picks) and confirm every section in the window produces its red nối nét thấp polyline, with the view restored afterwards.

## Symptoms

expected: Vẽ/nối nét thấp hoạt động cả khi hình học liên quan nằm ngoài screen hiện tại.
actual: Theo người dùng, không nằm trong screen thì không vẽ được.
errors: Người dùng chưa cung cấp thông báo lỗi.
reproduction: Chạy phần vẽ/nối nét thấp khi mặt cắt/hình học không nằm trong vùng màn hình đang hiển thị; tên lệnh cần xác định trong mã.
started: Người dùng chưa cung cấp thời điểm phát sinh.

## Constraints

- Sửa nguyên nhân chung với diff tối thiểu; xác minh tất cả caller trước khi sửa.
- Chỉ kiểm tra offline; không điều khiển AutoCAD/GUI, mở/sửa/lưu DWG hay tự duyệt checkpoint host.
- Không commit/push: người dùng chưa yêu cầu.
- Các chi tiết chưa cung cấp ở trên là chưa biết, không được tự giả định là đã xác nhận.

## Eliminated

- hypothesis: Hình học / entmake bị giới hạn bởi màn hình (TBL / vẽ nét mới).
  evidence: c:DANHCAP vẽ bằng `entmake` LWPOLYLINE trong tb-red-poly (hoang_566.lsp:1558); entmake ghi thẳng database, không phụ thuộc viewport. Điểm đọc/ghi hình học khác đều qua ActiveX hoặc ssget "X".
  timestamp: 2026-10-27
- hypothesis: Lọc layer/tâm-bán kính (cp-reg-cens, cp-k98-in-circles) là nguồn gốc.
  evidence: cp-reg-cens -> cp-reg-dongs dùng cp-reg-marks (ssget "X", hoang_566.lsp:3290) rồi lọc theo box hình học (hoang_566.lsp:8355-8361), không dùng viewport.
  timestamp: 2026-10-27

## Evidence

- timestamp: 2026-10-27
  checked: autolisp/hoang_566.lsp:1591-1806 (c:DANHCAP) và 4106 (tb-noi-lab = "Nối nét thấp").
  found: Lệnh vẽ nối nét thấp là c:DANHCAP. GUI (nút op_danhcap -> gui-op, dòng 4449/4625) lấy p1/p2 từ *GUI-WIN*, rồi dòng 1656 chạy lại `(ssget "C" p1 p2 flt)` ở view đã được gui-capture khôi phục.
  implication: Nguồn duy nhất còn phụ thuộc màn hình trong lệnh là phép chọn Crossing đó.
- timestamp: 2026-10-27
  checked: autolisp/hoang_566.lsp:4556-4591 (gui-capture) và .planning/debug/h566-tk-guide-refused.md:114-122.
  found: Chính repo đã xác lập: native Crossing chỉ chọn hình học đang hiển thị, nên gui-capture zoom vừa khung -> `ssget "C"` -> khôi phục view, và *GUI-ZONE* mới là tập chuẩn. Lỗi cùng lớp đã được sửa cho gui-capture nhưng c:DANHCAP vẫn tự chọn lại.
  implication: *GUI-ZONE* chứa hình học ngoài màn hình; phép chọn lại ở dòng 1656 cắt mất phần ngoài màn hình.
- timestamp: 2026-10-27
  checked: Toàn bộ `ssget "C"` trong file: 1656 (c:DANHCAP), 3146 (kg-text-xs, nhánh command line), 3930 (c:H566DONGTK nhánh command line), 4575 (gui-capture), 2529 (bc-hit-lays, hộp nhỏ quanh đỉnh nét mới - chỉ để chẩn đoán layer).
  found: Chỉ gui-capture tự xử lý viewport. Ba caller còn lại chọn Crossing ở view hiện tại; người dùng có thể pan giữa 2 lần pick góc nên cửa sổ lớn hơn màn hình.
  implication: Sửa gốc = một đường chọn cửa sổ dùng chung; bc-hit-lays để nguyên (zoom theo từng đỉnh sẽ phá hiệu năng, chỉ là chẩn đoán).
- timestamp: 2026-10-27
  checked: scripts/check_low_line.py:237-328 (case_registered_command) và scripts/check_kl_export.py:8226-8242 (mô hình visibility `view_ssget`).
  found: Đã có harness offline chạy thật c:DANHCAP và mô hình "Crossing chỉ thấy tên on-screen cho tới khi có `_.ZOOM _W`".
  implication: Có thể tái hiện offline triệu chứng ngoài màn hình mà không cần AutoCAD.
- timestamp: 2026-10-27
  checked: RED: tạm hoàn nguyên dòng 1656 về `(ssget "C" p1 p2 flt)` rồi chạy scripts/check_low_line.py.
  found: FAIL `([((-4.0, -2.0), (0.0, -2.0), (4.0, -2.0))], ...)` — chỉ 1 trong 2 mặt cắt được nối; với bản sửa thì cả 2.
  implication: Regression bắt đúng lỗi người dùng mô tả, không phải test hình thức.

## Resolution

reasoning_checkpoint:
  hypothesis: "c:DANHCAP selects its source lines with a fresh native Crossing at the restored view; native Crossing only returns geometry visible in the drawing area, so sections of the picked window that are off screen at that view are never joined."
  confirming_evidence:
    - "hoang_566.lsp:1656 (pre-fix) ran `(ssget \"C\" p1 p2 flt)` even when *GUI-ZONE* (captured under a fitted zoom by gui-capture) was authoritative."
    - "gui-capture's own comment and .planning/debug/h566-tk-guide-refused.md:115 record the same native limit and the same class of defect already fixed for the capture step."
    - "Offline RED with a visibility model (Crossing sees only on-screen names until _.ZOOM _W): pre-fix c:DANHCAP drew 1 of 2 sections, exactly the reported symptom."
  falsification_test: "If the crossing re-selection kept both sections with the right one off screen, the visibility-model regression would pass on the pre-fix line."
  fix_rationale: "One shared helper replaces every command-line Crossing: GUI operations filter the captured zone (viewport independent), other windows are fitted into view, selected, then restored. This removes the cause for all callers, not just the reported command."
  blind_spots: "No AutoCAD was run; the visibility model is synthetic. cp-zoom-box/cp-view-put behaviour on the user's drawing and paper-space viewports is unverified."
  candidate_causes:
    - "code: native Crossing re-selection in c:DANHCAP (and kg-text-xs, c:H566DONGTK)"
    - "environment: restored view after gui-capture shows less than the picked window"
    - "data: window larger than the view because corners were picked with transparent pan/zoom"
  and_gate: "yes — both a viewport-limited selection and a window larger than the current view must be present; the visibility model reproduces exactly that conjunction."

root_cause: c:DANHCAP (nối nét thấp) re-selected its source lines with a native Crossing `(ssget "C" p1 p2 flt)` at the view gui-capture had just restored. Native Crossing returns only geometry visible in the drawing area, so any part of the picked window that is off screen at that view is dropped, even though the authoritative *GUI-ZONE* (captured under the fitted zoom) contains it. The same viewport-limited call existed in kg-text-xs (command-line H566DONGTK) and the command-line windows of c:H566DONGTK; bc-hit-lays keeps it deliberately (micro diagnostic, per-vertex view fits would be far more expensive).
fix: One shared helper `cp-window-ssget (p1 p2 typs lays)` (hoang_566.lsp:4594). Inside a GUI operation it re-applies the type/layer filter to *GUI-ZONE* and issues no selection; otherwise it delegates to `gui-capture`, now taking the caller's ssget filter, which fits the same WCS box into view, selects, and restores the view and OSMODE. c:DANHCAP:1656, kg-text-xs:3147 and c:H566DONGTK:3931/8499 call it; gui-op passes nil at 4651. No whole-drawing scan was added and the captured zone stays authoritative.
verification: OFFLINE ONLY. `uv run --no-sync python -X utf8 scripts/check_low_line.py` PASS (exit 0), including the new case_offscreen_window: GUI window larger than the view draws both sections and issues zero Crossing selections; command-line helper call fits the window (_.ZOOM _W), selects both off-screen sections, restores the view and OSMODE. RED with the pre-fix line: `FAIL: ([((-4.0, -2.0), (0.0, -2.0), (4.0, -2.0))], ...)` — one section only. `scripts/check_kl_export.py` PASS (exit 0) with the updated gui-capture pins and the new structural pins (no command takes its own Crossing). Paren balance 17211/17211 on strip_lisp; UTF-8 BOM present, CRLF-only, 0 lone LF. `scripts/check_cpdg_boundary.py` still fails at a pre-existing stale pin ("*cp-log-tag*", absent from HEAD's source too); unrelated. Native AutoCAD UAT NOT performed: the visibility model is synthetic, and cp-zoom-box/cp-view-put on the user's drawing remain unverified.
files_changed: [autolisp/hoang_566.lsp, scripts/check_kl_export.py, scripts/check_low_line.py]

