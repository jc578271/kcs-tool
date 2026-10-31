# Lỗi AutoLISP đã gặp

- **`cp-dap-pt` thiếu nguồn:** thêm Taluy và đúng đáy bắt buộc trước `bc-union out`; gom peer một lượt trong hộp cố định, không mở rộng qua khung in.
- **Lẫn phạm vi:** không lấy nguồn ngoài vùng chọn, sai layer, trạm, ownership hoặc space.
- **Rẽ sai nhánh:** quét CCW từ tia ngược 180°; không ưu tiên sang phải hoặc thử nhánh khác để ép kết quả.
- **Nối nét thấp bị kẹt:** nhận cạnh ngược bằng identity nút; cho quay lại đúng cạnh ở nhánh cụt; chỉ coi lặp cạnh cùng hướng là chu trình.
- **DAP sai vòng:** đi clockwise thực, dừng khi về đỉnh đầu; không đảo đỉnh, union hoặc chọn miền theo diện tích.
- **Tự nối hình thiếu:** không snap/nới dung sai. Chỉ DAP được đóng cuối–đầu tại mút bậc 1, ghi rõ cạnh bổ sung không phải nguồn; vẫn từ chối tự cắt/tự chạm/diện tích 0.
- **K98 đồng hạng giả:** nét chia lớp bị đếm thành đáy riêng. Chỉ loại khi mọi đầu mút khớp XYZ với đỉnh một profile cùng layer/space và mọi đoạn được đáy thấp hơn che. Không gộp nguồn theo layer/side/gap; giữ từ chối đồng hạng thật.
- **Mất nguồn/kết quả cũ:** chỉ tạo bản sao; chỉ dọn entity chứng minh được do lượt chạy hiện tại tạo.
- **Báo thành công sai:** đọc lại hình học, provenance, layer/màu/space trước khi nhận; không coi “có tạo polyline” là đủ hoặc tạo trùng khi chạy lại.
- **Nhầm offline với nghiệm thu:** chạy hồi quy actual parsed AutoLISP; AutoCAD UAT phải do người dùng xác nhận, không tự duyệt hoặc suy rộng một ca sang mọi DWG.
