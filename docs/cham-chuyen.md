# Chấm chuyến tổng hợp

Dùng để đối soát và tổng hợp số chuyến từ sổ/bảng Excel, CSV hoặc dữ liệu ngày đã xác nhận trong workspace: theo xe, ngày, đội xe và kỳ báo cáo được yêu cầu. Không mặc định đầu vào là ảnh và không chạy OCR khi chỉ cần tổng hợp dữ liệu hiện có.

Với **ảnh TimeMark của một ngày**, đọc [Chấm chuyến theo ngày — ảnh TimeMark](cham-chuyen-theo-ngay.md): chạy một lần, kiểm tra sidecar, xử lý fallback/biển/giờ và bàn giao bảng chuyến đã xác nhận. Hai tài liệu có cùng quy tắc nguồn bất biến và duyệt người thật, nhưng không thay thế bước đối soát của nhau.

## 1. Đầu vào và phạm vi tổng hợp

- Chọn workspace, kỳ/ngày, đội xe, nguồn được phép dùng, phiên bản sổ và mẫu báo cáo. Giữ file nguồn và bản đã duyệt read-only; đầu ra mới thuộc workspace.
- Xác định độ chi tiết của từng nguồn: một dòng/chuyến, một dòng/xe/ngày, hay số lũy kế của kỳ. Ghi file, sheet/cell hoặc dòng CSV, đơn vị, trạng thái xác nhận và quan hệ bản gốc–bản trích.
- Xác nhận roster/biển thật, tên lái xe và quy tắc gộp xe; folder không tự xác định danh tính. Không thêm dấu/sửa tên hoặc dùng ánh xạ của job cũ.
- Với nguồn TimeMark, nhận bảng đã đối soát cùng ảnh/locator, correction ledger, quyết định người thật và unresolved. Sidecar OCR chưa duyệt chỉ là đề xuất, không mặc nhiên là dữ liệu nghiệm thu.
- Chốt ngày/ca/nghỉ, cách xử lý qua nửa đêm, dòng thiếu, chuyến trùng, chuyến cuối và phạm vi cập nhật sổ. Không có lịch ca hoặc một layout cố định dùng chung.

## 2. Đối soát nguồn và chống cộng trùng

1. Lập danh sách nguồn, ngày/phạm vi và trạng thái xác nhận; nhận diện sổ gốc, bản trích và bản tổng hợp của cùng dữ liệu.
2. Với bảng từng chuyến, kiểm tra khóa theo **ngày/phạm vi + biển đã xác nhận + giờ đã xác nhận** hoặc mã chuyến được job duyệt. Quy tắc biển + `HH:MM` của một ngày không được dùng để xóa hai chuyến khác ngày. Dữ liệu thiếu giờ không được tự bịa giờ để khử trùng.
3. Với bảng số chuyến theo xe/ngày, tổng hợp ở đúng độ chi tiết đó; không dựng các chuyến/giờ xuất bến tưởng tượng từ một số tổng. Nếu cùng phạm vi đã được tính từ bảng từng chuyến thì dùng bảng xe/ngày để đối chiếu, không cộng thêm lần nữa.
4. Không cộng đồng thời số lũy kế với các kỳ thành phần. Bản trích/copy không phải nguồn lượng độc lập. Khi số liệu khác nhau, ghi cả hai locator và chênh lệch, chờ người có thẩm quyền chọn nguồn/cách xử lý.
5. Tách accepted, excluded có lý do và unresolved. Trống/thiếu nguồn không phải 0 chuyến; không loại hoặc xác nhận hàng loạt để ép tổng khớp.

## Công thức và bố cục báo cáo có thể tái dùng

Trước khi tính, lập bảng đối soát chuyến duy nhất với ngày, biển đã xác nhận, giờ khởi hành kiểu Excel Time khi nguồn có, ảnh/locator, status và cờ trùng. Đây là nguồn cho bảng chi tiết, summary và KPI. Tên sheet, cột, formula cells, template, dashboard, file name và pagination là cấu hình job-local; các cấu trúc dưới đây chỉ là pattern báo cáo tham khảo.

Với dữ liệu một dòng/chuyến đã xác nhận:

- Số chuyến theo biển trong một ngày/tập đã lọc đúng phạm vi: `COUNTIF(accepted_trips[plate],[@plate])`.
- Chuyến đầu/cuối của cùng ngày/phạm vi: `MINIFS(accepted_trips[departure_time],accepted_trips[plate],[@plate])`, `MAXIFS(...)`.
- Khi bảng chứa nhiều ngày, thêm điều kiện ngày/phạm vi bằng `COUNTIFS`/`MINIFS`/`MAXIFS`; không lấy giờ sớm nhất của mọi ngày làm chuyến đầu của một ngày. Không có timestamp thì không tính chuyến đầu/cuối.
- KPI tổng chuyến/số xe phải đếm bảng đã xác nhận và danh mục biển duy nhất trong đúng phạm vi, không nhập cố định số của kỳ cũ.

Với nguồn đã là số chuyến theo xe/ngày, `Tổng_chuyến_kỳ = Σ(Số_chuyến_ngày_đã_duyệt)` trên các ngày không chồng lấn; dùng `SUMIFS` theo xe/ngày/phạm vi tương ứng. Đây là nhánh thay thế cho đếm bảng từng chuyến, không phải lượng được cộng thêm vào nó.

### Khoảng giờ giữa các chuyến

Với hai chuyến liên tiếp **cùng xe, cùng ngày/ca**, đã sắp theo giờ và không vắt qua khoảng nghỉ được duyệt:

```text
Thời_gian_chuyến_i = Giờ_xuất_bến_(i+1) − Giờ_xuất_bến_i
```

Giờ là Excel time value, format giờ đọc được (`hh:mm`), không phải text và không để hiển thị serial fraction. Ví dụ dưới dùng giờ ở `C5`/`C6`, break start/end đã **được workspace định nghĩa** tại `$B$2`/`$B$3`; đây là ô minh họa cần map vào template thực tế, không đặt giờ nghỉ phổ quát:

```excel
=IF(OR(C5="",C6="",AND(C5<$B$3,C6>$B$2)),"",C6-C5)
```

Formula để trống khi chuyến hiện tại/kế tiếp thiếu hoặc khoảng giữa chúng giao với break interval; chuyến cuối cũng blank, không ghi `-`. Không lấy chuyến đầu của xe/ngày kế tiếp để tính cho chuyến cuối. Nếu job có ca qua nửa đêm thì lưu ngày + giờ và áp đúng policy đó; không trừ hai time-only values như cùng ngày. Công thức chỉ là elapsed gap, không chứng minh xe đã chạy liên tục; người duyệt phải chốt cách xử lý idle time/ca/nghỉ.

### Pattern trình bày và liên kết

Một pattern báo cáo trước đây dùng 4 cột detail `STT | Biển số | Giờ xuất bến | Thời gian chạy`, 5 cột summary `STT | Biển số | Số chuyến | Chuyến đầu | Chuyến cuối`, dashboard chọn xe nằm ngoài bảng detail và PDF có summary + một trang detail mỗi xe hoạt động. Chỉ tái dùng nếu workspace phê duyệt cấu trúc; không khóa theo tên sheet/cột/file/date hoặc page count cũ. Báo cáo nhiều ngày phải có ngày/phạm vi hoặc phân nhóm rõ để không nhập lẫn chuyến.

Các công thức giữ liên kết tới bảng accepted trips/roster; không dán số thay formula. Workbook/PDF đầu ra là bản mới theo job; không chỉnh monthly book hoặc `.xlsm` ngoài phạm vi duyệt. Dùng công cụ Excel đang thực sự expose, kiểm tra schema trước khi gọi; thiếu tool thì dừng theo `GEMINI.md`, không tự viết script thay thế. KCS `.xlsm` chỉ ghi trên bản sao qua Excel COM trong workflow được phép.

## Lỗi OCR/đối soát đã gặp và cách xác minh

Khi nhận dữ liệu từ ảnh, kiểm tra nó đã qua [đối soát TimeMark theo ngày](cham-chuyen-theo-ngay.md#lỗi-ocrđối-soát-đã-gặp-và-cách-xác-minh). Từng có hiệu chỉnh lịch sử `00:20→10:20`; đó là quyết định trên một ảnh đã xem, không phải quy tắc sửa mọi giờ `00`. Không mở lại toàn bộ ảnh hoặc OCR lại chỉ để tổng hợp; dòng chưa được xác nhận quay về nhánh ngày với đúng locator.

| Triệu chứng | Nguyên nhân thường gặp | Kiểm tra/cách xử lý |
|---|---|---|
| Tổng số ảnh bị dùng làm tổng chuyến | Chưa phân biệt bằng chứng ảnh, đề xuất OCR và chuyến đã xác nhận. | Nhận bảng chuyến accepted; ảnh trùng chỉ là provenance, không cộng chuyến. |
| Số chuyến thay đổi sau khi ghép nhiều ngày | Khử trùng chỉ theo biển + giờ, mất chiều ngày; hoặc cộng cả detail và summary. | Dùng khóa đủ phạm vi, kiểm tra độ chi tiết và nguồn phái sinh; đối chiếu tổng ngày–xe–kỳ, chỉ tính một lần. |
| Thiếu xe/ngày bị ghi 0 | Ô trống, thiếu sheet hoặc chưa nhận nguồn bị coi là không hoạt động. | Giữ unknown và nêu phần thiếu; chỉ ghi 0 khi nguồn/quyết định thực tế chứng minh. |
| KPI/tổng không đổi khi sửa detail | Số tổng gõ cứng hoặc công thức vẫn trỏ kỳ cũ. | Kiểm tra vùng dữ liệu, điều kiện ngày/xe, named range và liên kết nguồn; tổng phải theo bảng đã chốt. |
| Khoảng giờ âm/bất thường hoặc thời gian chạy quá lớn | Trộn xe/ngày, text time, ca qua ngày hoặc cộng thời gian nghỉ. | Kiểm tra kiểu ngày/giờ, thứ tự trong từng nhóm, ca/nghỉ; giữ blank khi chưa đủ căn cứ. Không dùng `gap_*` OCR như thời gian chạy đã duyệt. |
| Biển/tên lái xe bị đổi theo folder | Tự chuẩn hóa hoặc mang roster của job khác sang. | Đối chiếu danh mục được duyệt và locator nguồn; lưu nguyên chuỗi gốc cùng quyết định sửa. |

## 3. Kiểm tra và bàn giao

- [ ] Nguồn, phiên bản, độ chi tiết, ngày/kỳ và danh mục xe được xác định; nguồn gốc giữ read-only.
- [ ] Chỉ accepted được vào tổng chính thức; unresolved/excluded có locator và lý do, không tự đổi thành 0.
- [ ] Tổng theo xe, theo ngày và toàn kỳ đối chiếu cùng một tập dữ liệu; không cộng đúp bản trích, detail/summary hoặc lũy kế/kỳ thành phần.
- [ ] Giờ Excel, khoảng nghỉ, ca qua ngày, chuyến cuối và công thức/KPI đúng phạm vi; không có số tổng gõ cứng thay liên kết.
- [ ] Mẫu Excel/PDF, nơi xuất mới trong workspace và phạm vi sửa sổ được xác nhận; không ghi đè nguồn/bản duyệt hoặc dùng Excel MCP/openpyxl lưu KCS `.xlsm`.
- [ ] Bàn giao bảng đối soát, công thức, nguồn/locator, chênh lệch và người thật cần duyệt. Dừng phát hành khi số chưa cân hoặc quyết định còn thiếu; không tự chấp thuận.
