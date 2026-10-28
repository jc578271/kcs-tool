# Quy tắc AutoLISP — KCS Tool

Đọc và tuân thủ file này trước khi sửa AutoLISP trong dự án, kể cả khi dùng `/gsd-fast`.

## Bo lớp đắp: gom đủ nét khép vùng

**Có đúng điểm bo, Taluy và Đáy đắp chưa đồng nghĩa với có đủ đường khép vùng.**

Với DAP (`cp-dap-pt`), phải thực hiện đúng thứ tự:

1. Lấy pocket cục bộ từ các tia quanh seed.
2. Thêm bắt buộc **Taluy của job và đúng Đáy đắp mà job đã dóng trúng** vào `out`.
3. Tính hộp gom nét nối từ toàn bộ `out` tại thời điểm này:

   ```lisp
   (setq ub (bc-union out))
   ```

   Không dùng riêng hộp pocket:

   ```lisp
   ;; Sai khi pocket chỉ giữ một đoạn đánh cấp ngắn trùng với đáy dài.
   (setq ub (bc-union (car pkt)))
   ```

4. Dùng hộp cố định đó để gom thêm các nét nguồn hợp lệ trong một lượt.
   **Không mở rộng hộp lặp theo nét phụ hoặc khung in**, không lấy cả mặt cắt tùy tiện.

### Vì sao

Một đoạn đánh cấp ngắn có thể trùng với một phần Đáy đắp dài và thắng phép chọn nét gần nhất của tia.
Hộp pocket vì thế phụ thuộc thứ tự đối tượng, có thể bỏ sót đoạn lề đất/mặt đường nối tiếp.
Nếu chuỗi Taluy chưa khép mà khung in lại nằm trong tập bo, `BOUNDARY` có thể trả về vòng ngoài theo khung in và đáy.

Ngày 2026-10-28, người dùng xác nhận ca DAP đang lỗi đã bo thành công sau khi sửa hộp gom nét theo các nguồn bắt buộc.
Điều này không cho phép tự giả định mọi bản vẽ đều có đủ nét nối hoặc mọi ca native đều đã được kiểm chứng.

## Các điều kiện không được bỏ

- Giữ đúng danh tính nguồn, phạm vi mặt cắt, không gian vẽ và các bộ lọc nguồn hợp lệ.
- Không coi “tạo được polyline” hoặc “polyline chứa seed” là đủ: kết quả DAP phải là vòng kín hợp lệ, bám Taluy và đáy thật theo bộ kiểm tra hiện có.
- Thiếu nét khép vùng thì báo thiếu/từ chối; không tự vẽ nắp, nối khe, tăng dung sai hoặc sửa hình học nguồn.
- Không đổi seed/zoom để chữa lỗi thiếu nét khi chưa có bằng chứng. Giữ hành vi CPDG/K98 ngoài phạm vi thay đổi.
- Chỉ dọn ứng viên mới chứng minh được thuộc lượt chạy; không xóa nguồn hoặc kết quả cũ để ép bo thành công.

## Kiểm tra khi thay đổi

Giữ hồi quy `case_dap_source_extent` trong `scripts/check_kl_export.py`: đoạn nối nằm ngoài hộp pocket nhưng trong hộp nguồn bắt buộc phải được giữ ở cả hai thứ tự đối tượng; nét ngoài hộp nguồn không được kéo vào qua khung in.
Đoạn ROAD trong ca kiểm thử là hình học phân tích, không được coi là nét thực đã có trong bản vẽ.

```bash
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 scripts/check_low_line.py
```

Phân biệt kết quả offline với xác nhận native của người dùng; không tự duyệt checkpoint AutoCAD.
