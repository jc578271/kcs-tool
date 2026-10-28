---
phase: quick-261027-qk9
plan: "01"
status: complete
implementation: complete
native_uat: pending
committed: false
requirements: [QUICK-261027-QK9]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_kl_export.py
---

# Quick task 261027-qk9: input layer Đáy đắp cho bo lớp đắp

## One-liner

Đáy đắp là danh sách layer độc lập như Taluy; DAP chỉ tạo job khi tia đứng xuống từ giao Taluy (chưa dịch) gặp cạnh thật của Đáy đắp trong cùng mặt cắt/vùng quét/OwnerID, seed giữ nguyên X và hạ đúng 0.1 và phải còn cao hơn đáy gần nhất.

## Thay đổi (working tree, CHƯA commit)

| Tệp | Điểm tích hợp | Nội dung |
|---|---|---|
| `autolisp/hoang_566.dcl` | `f_daydap` | Dòng `Đáy đắp`, `list_box`, `multiple_select = true` như `f_taluy`. |
| `autolisp/hoang_566.lsp` | `gui-common-keys`, `gui-multi-keys` | Thêm khóa `"Đáy đắp"` (persistence + multi-layer). |
| `autolisp/hoang_566.lsp` | `gui-actions`, `gui-fill` | Mở danh sách layer thật và hiển thị số đếm. |
| `autolisp/hoang_566.lsp` | `cp-dap-items` | Thêm cờ `closep`; Taluy giữ open-only, pool Đáy đắp dùng `kg-segs` nên polyline kín tính cả cạnh đóng. |
| `autolisp/hoang_566.lsp` | `cp-dap-bottom-hit` | Tia xuống tại đúng X giao Taluy trên cạnh thật của pool cùng bucket, lọc `cp-reg-same-space`; cạnh đứng chứa điểm Taluy cho khoảng cách 0, cạnh đứng thấp hơn cho đầu mút gần nhất. |
| `autolisp/hoang_566.lsp` | `cp-dap-owner-p`, `cp-dap-point-p` | Đối chiếu OwnerID với marker đã đăng ký và kiểm tra giao thực trong đĩa owner/cửa sổ GUI. |
| `autolisp/hoang_566.lsp` | `cp-dap-jobs` | Bucket một lượt trên hợp Taluy+đáy. Giao Taluy phải duy nhất, đúng không gian/vùng và thấp hơn tim trước khi dịch; giao đáy phải trong vùng, thấp hơn seed ngoài 1e-6. Thiếu đáy/quá sát báo bỏ qua từng Taluy; `*CP-K98-WHY*` (owner mơ hồ) vẫn dừng toàn lệnh. |
| `autolisp/hoang_566.lsp` | `cp-bo-run` | `bottomlays` chỉ đọc ở nhánh DAP (GUI lấy field, CLI hỏi `tb-pick-lays`); rỗng thì dừng trước gather. Pool đáy qua `cp-wall-drop` loại layer kết quả trước khi gọi `cp-dap-jobs`. |
| `scripts/check_kl_export.py` | `bo_host` | Fixture có `("Đáy đắp", "DAYDAP")`. |
| `scripts/check_kl_export.py` | `dap_bottom`, `dap_site`, các ca DAP dương | Bổ sung đáy thật; không sinh đáy ngầm trong `dap_run`. |
| `scripts/check_kl_export.py` | `case_dap_bottom_guard`, `main` | Thêm và chạy hồi quy layer/persistence/hình học/không gian/vùng chọn/tiếp tục. |
| `scripts/check_kl_export.py` | Các ca snapshot/count | Thêm `f_daydap` và cập nhật số khóa do trường mới. |

## Kiểm thử đã chạy (offline, không host)

1. `PYTHONUTF8=1 uv run --no-sync python -X utf8 -c 'import runpy; c=runpy.run_path("scripts/check_kl_export.py"); c["case_bo_lopdap"](); c["case_dap_complete_cell"](); c["case_dap_bottom_guard"]()'` — PASS cả ba.
2. `PYTHONUTF8=1 uv run --no-sync python -X utf8 scripts/check_kl_export.py` — PASS toàn bộ (kết thúc bằng PASS, không còn `FAIL:`).
3. `PYTHONUTF8=1 uv run --no-sync python -X utf8 scripts/check_low_line.py` — PASS, exit 0.
4. `git diff --check -- autolisp/hoang_566.lsp autolisp/hoang_566.dcl scripts/check_kl_export.py` — sạch (exit 0). Checker đã tự kiểm BOM/CRLF của DCL; `load_source` đọc LSP bình thường.

`case_dap_bottom_guard` chứng minh: bind 2 layer đáy cộng dồn/bỏ trùng hoa-thường, Taluy độc lập, save/load giữ cả hai, snapshot legacy thiếu khóa xóa giá trị đang có và DAP từ chối; chỉ layer đáy được chọn mới là bằng chứng; bbox phủ tia nhưng cạnh chỉ gặp phía trên Taluy → bỏ qua; đáy tại Taluy/tại seed/giữa Taluy-seed/quá sát → bỏ qua, không chọn đáy xa hơn; cạnh đứng trùng tia = giao 0 (bỏ qua), cạnh đứng thấp hơn = job hợp lệ; khác OwnerID (khác không gian) → không cấp job; một Taluy thiếu đáy bị bỏ qua riêng, Taluy hợp lệ cùng mặt cắt vẫn được bo.

## Lỗi/khác biệt

- Không mở rộng phạm vi chức năng. Sau executor, điều phối viên phát hiện và bổ sung các cổng lọc layer kết quả, OwnerID của marker và vị trí giao thực; chi tiết đối chứng RED/GREEN ở mục xác minh cuối bên dưới.
- `scripts/check_cpdg_boundary.py`: **KHÔNG chạy trong quick task này**; lần chạy trước báo lỗi `'the run label must be a local'` (thiếu `cp-log-tag`) có sẵn ở HEAD, ngoài phạm vi, không được coi là PASS.
- Executor không sửa `scripts/check_low_line.py`, STATE.md, ROADMAP.md hay sentinel; các thay đổi có sẵn được giữ nguyên. Điều phối viên cập nhật STATE.md để ghi nhận quick task. Không đổi dữ liệu nguồn/template.
- Không git add/commit/push; toàn bộ thay đổi còn trong working tree cùng các sửa đổi có sẵn từ trước.

## Xác minh cuối của điều phối viên

- Đối chứng RED phát hiện hai lỗ hổng còn lại: chọn layer kết quả `566_CPDG_TC` làm đáy vẫn sinh 1 request (mong đợi 0); bbox đáy chạm đĩa nhưng giao thực ngoài bán kính vẫn được nhận.
- Đã đóng các cổng trong chính luồng DAP: pool đáy qua `cp-wall-drop` loại kết quả CPDG/K98/DAP và `H566_BO`; `cp-dap-owner-p` đối chiếu OwnerID của Taluy với marker mút trên đã đăng ký; `cp-dap-point-p` bắt cả giao Taluy và giao đáy nằm trong đĩa owner và cửa sổ GUI thực (WCS). Các phép thử helper hình học độc lập có thể dùng rows=nil; entry point production vẫn bắt buộc có registration từ `cp-reg-dongs`.
- Bổ sung hồi quy cho layer kết quả, giao nằm ngoài vòng tròn/cửa sổ dù bbox chạm, và Taluy/đáy cùng không gian nhưng khác marker đăng ký. Không sửa cơ chế source/KL toàn cục.
- Chạy lại ba ca DAP targeted: PASS. Sau các sửa cuối, chạy lại toàn bộ `scripts/check_kl_export.py` và `scripts/check_low_line.py`: cả hai exit 0. `git diff --check`: sạch. Không chạy AutoCAD và không tạo commit.

## Native UAT — CHƯA CHẠY (chờ người dùng)

1. APPLOAD `hoang_566.lsp` trên **bản sao** DWG; mở tab Vẽ hình, chọn 2 layer Đáy đắp, đóng/mở lại hộp thoại và AutoCAD → còn đủ 2 layer; thử Xóa từng layer và Xóa tất cả.
2. Bo lớp đắp trên mặt cắt có đáy thật dưới Taluy → có 1 đường bo trên `566_LOPDAP`, ACI 3, seed thấp hơn giao Taluy 0.1.
3. Chạy trên mặt cắt **không có** Đáy đắp hoặc đáy nằm cao hơn/ngay seed → có thông báo bỏ qua, các mặt cắt hợp lệ khác vẫn được bo.
4. Chọn nhầm layer kết quả làm Đáy đắp, chạy lại → không bo nhầm; thử cấu hình cũ thiếu Đáy đắp → DAP từ chối, K98/CPDG vẫn chạy.
5. Kiểm tra nguồn bất biến và một lần UNDO nhóm.
