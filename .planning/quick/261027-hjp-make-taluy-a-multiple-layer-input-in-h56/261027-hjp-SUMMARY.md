---
phase: quick-261027-hjp
plan: "01"
status: complete
subsystem: autolisp-gui
tags: [tal uy, multi-layer, gui, dap, offline-check]
requires: []
provides:
  - f_taluy multiple_select for layer picking
  - Append semantics for generic multi-layer binding
affects: [autolisp/hoang_566.lsp, autolisp/hoang_566.dcl, scripts/check_kl_export.py]
tech-stack:
  added: []
  patterns: [reuse gui-lay-add for gui-multi-keys]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.dcl
    - autolisp/hoang_566.lsp
    - scripts/check_kl_export.py
decisions:
  - Chỉ đổi cờ DCL và guard binding; không đổi UI đếm, modal Add, Remove hay DAP.
metrics:
  tasks: 1
  completed: 2026-10-27
  native_ui: NOT RUN
---

# Phase quick-261027-hjp Plan 01: Taluy nhiều layer Summary

Taluy nhận nhiều layer qua binding chung, giữ nguyên danh sách qua lưu/đọc cài đặt và Bo lớp đắp dùng cả hai layer; không đổi luồng DAP.

## Thay đổi

- `autolisp/hoang_566.dcl`: `f_taluy` đặt `multiple_select = true`; `f_noinet`, `f_k98`, `f_kl` vẫn `false`.
- `autolisp/hoang_566.lsp` (`gui-field-pick`, nhánh `gui-common-keys`): khi có `lay`, dùng `gui-lay-add` cho key thuộc `gui-multi-keys` (đã có Taluy), còn lại vẫn `gui-lay-put`. Cancellation và `gui-row-put` giữ nguyên.
- `scripts/check_kl_export.py`:
  - Kiểm tra binding hai lần Taluy -> `TAL1,TAL2`; bỏ qua trùng không phân biệt hoa/thường; huỷ pick giữ danh sách.
  - Field một layer (`Đường tự nhiên`) vẫn thay thế.
  - Modal `gui-lay-add-live`: Enter ghi nhận, Esc bỏ toàn bộ draft.
  - Lưu/đọc `H566_GUI_SETTINGS_V1` giữ `TAL1,TAL2`.
  - `case_bo_lopdap`: hai layer Taluy cấu hình tạo hai seed `(15, -20.01, 0)` và `(15, -30.01, 0)`, hai outline, source không đổi.
  - Assertion cấu trúc DCL chỉ `f_taluy` là `multiple_select = true`.

## Kiểm chứng

- Red trước khi sửa nguồn: `FAIL` (binding thay thế thay vì cộng dồn).
- Green sau khi sửa:
  - `uv run --no-sync python -X utf8 scripts/check_kl_export.py` -> exit 0, toàn bộ PASS.
  - `git diff --check` -> exit 0.
- UTF-8 BOM + CRLF của cả ba file được giữ nguyên.
- Không chạy AutoCAD/GUI native, không đọc DWG.

## Ghi chú

- Native UI/DCL thực tế CHƯA CHẠY (offline only).
- Không commit/push, không cập nhật STATE/ROADMAP/sentinel theo yêu cầu.
- Giữ nguyên các thay đổi chưa commit trước đó (Bo lớp đắp, v.v.).

## Deviations from Plan

None - plan executed as written.
