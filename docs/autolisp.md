# Quy tắc AutoLISP — KCS Tool

Đọc và tuân thủ file này trước khi sửa AutoLISP trong dự án, kể cả khi dùng `/gsd-fast`.

## Helper DAP lịch sử: `cp-dap-pt`

Các quy tắc hộp nguồn dưới đây chỉ áp dụng khi kiểm tra trực tiếp helper lịch sử `cp-dap-pt`; chúng **không** mô tả đầu vào ẩn của đường chạy DAP live.

Với `cp-dap-pt`, phải thực hiện đúng thứ tự:

1. Lấy pocket cục bộ từ các tia quanh seed.
2. Thêm bắt buộc Taluy của job và đúng Đáy đắp mà job đã dóng trúng vào `out`.
3. Tính hộp gom nét nối từ toàn bộ `out` tại thời điểm này:

   ```lisp
   (setq ub (bc-union out))
   ```

   Không dùng riêng hộp pocket:

   ```lisp
   ;; Sai khi pocket chỉ giữ một đoạn đánh cấp ngắn trùng với đáy dài.
   (setq ub (bc-union (car pkt)))
   ```

4. Dùng hộp cố định đó để gom thêm các nét nguồn hợp lệ trong một lượt. Không mở rộng hộp lặp theo nét phụ hoặc khung in, không lấy cả mặt cắt tùy tiện.

Một đoạn đánh cấp ngắn có thể trùng với một phần Đáy đắp dài và thắng phép chọn nét gần nhất của tia. Hộp pocket vì thế phụ thuộc thứ tự đối tượng, có thể bỏ sót đoạn lề đất/mặt đường nối tiếp. Ngày 2026-10-28, người dùng xác nhận ca DAP đang lỗi đã bo thành công sau khi sửa hộp gom nét theo các nguồn bắt buộc. Điều này không cho phép tự giả định mọi bản vẽ đều có đủ nét nối hoặc mọi ca native đã được kiểm chứng.

## DAP live: layer `Bo K95`

DAP live không dùng seed, pocket, inside-point, `BOUNDARY`, Taluy/Đáy đắp bắt buộc hoặc `cp-dap-pt`. Người dùng cấu hình một danh sách layer có thứ tự trong ô `Bo K95`; tên layer đầu tiên là cạnh neo **riêng cho từng mặt cắt đã đăng ký**. Danh sách dùng persistence layer hiện có, giữ thứ tự, không lưu ENAME và không tự chuyển các role Taluy/Đáy đắp cũ thành lựa chọn mới.

Chỉ xét các nguồn đã nằm trong selection vùng chụp và bucket trạm gần nhất, thuộc layer được chọn, cùng không gian vẽ đã biết với marker đăng ký. Không lấy nét ngoài vùng, từ trạm khác, khác/không rõ không gian, layer không chọn hoặc khung in. Các nguồn chỉ được đọc.

`dap-trace.lsp` đọc đường thẳng đồng phẳng từ LINE/LWPOLYLINE/POLYLINE được hỗ trợ. Giao cắt, T-contact và hai đầu overlap được noding trong miền gốc; không hàn đầu mút gần nhau, kéo dài, nối khe hay thêm cạnh giả. Nhánh cụt chỉ bị loại khỏi graph, không sửa entity nguồn. Mặt được duyệt theo cạnh nguồn và chiều kim đồng hồ; traversal bị chặn theo số nửa cạnh. Thiếu neo/khép, cạnh hở dù nhỏ, nguồn cong/bulged/fitted/3D/không đọc được, mặt có lỗ, topology không xác định bằng số hoặc nhiều mặt khác nhau cho cùng component neo đều bị từ chối.

Chỉ một vòng kín đơn, đơn giản, theo chiều kim đồng hồ và được hỗ trợ liên tục bởi nguồn thật—including cạnh đóng cuối–đầu—mới được tạo thành polyline mới trên `566_LOPDAP`, ACI 3. Đọc lại và xác nhận layer, màu, mặt phẳng, không gian và đường biên trước khi tính thành công. Nếu kiểm chứng thất bại, chỉ entity mới mà lượt chạy chứng minh đã tạo mới được phép dọn; nguồn và kết quả cũ không bị xóa/sửa. Vòng cùng owner/space đã có thì giữ nguyên, không tạo bản sao khi chạy lại. CPDG/K98 tiếp tục dùng các đường chạy riêng hiện có.

## Các điều kiện toàn vẹn

- Giữ đúng danh tính nguồn, phạm vi mặt cắt, không gian vẽ và bộ lọc ownership đã đăng ký.
- Không coi “tạo được polyline” là đủ: phải kiểm tra vòng kín, đơn giản, chiều kim đồng hồ và mọi cạnh có provenance nguồn.
- Thiếu cạnh khép hoặc có topology mơ hồ thì báo/từ chối; không tự vẽ nắp, nối khe, tăng dung sai hoặc sửa hình học nguồn.
- Chỉ dọn ứng viên mới chứng minh được thuộc lượt chạy; không xóa nguồn hoặc kết quả cũ để ép thành công.
- Offline PASS không phải native acceptance. Triển khai, AutoCAD UAT và xác nhận kết quả vẫn là việc thủ công về sau.

## Kiểm tra khi thay đổi

Giữ nguyên hồi quy `case_dap_source_extent` trong `scripts/check_kl_export.py` cho helper lịch sử `cp-dap-pt`: đoạn nối nằm ngoài hộp pocket nhưng trong hộp nguồn bắt buộc phải được giữ ở cả hai thứ tự đối tượng; nét ngoài hộp nguồn không được kéo vào qua khung in. ROAD trong fixture là hình học phân tích, không được coi là nét thực trong bản vẽ.

Hồi quy DAP live phải chạy actual parsed AutoLISP qua harness offline: noding T/giao cắt/overlap, khe hở, anchor theo layer đầu, ambiguity, station/space isolation, provenance, readback/cleanup và rerun. Giữ CPDG/K98 cùng các assertion legacy đang áp dụng; không dùng Python geometry thay thế hay native-boundary mock để chứng minh đường DAP mới.

```bash
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 scripts/check_low_line.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only
```

Phân biệt kết quả offline với xác nhận native của người dùng; không tự duyệt checkpoint AutoCAD. Với thay đổi Bo K95 này chưa có deployment hay native verification; native UAT vẫn cần người dùng thực hiện thủ công trên bản sao dùng một lần.
