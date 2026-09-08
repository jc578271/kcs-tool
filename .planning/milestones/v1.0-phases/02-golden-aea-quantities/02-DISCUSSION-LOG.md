# Phase 2: Golden AEA Quantities - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-08-28
**Phase:** 2-Golden AEA Quantities
**Areas discussed:** Dạng bảng đầu vào, Biên nằm giữa cọc, Các chuỗi diện tích, Làm tròn golden

---

## Dạng bảng đầu vào

### Input-table contract

| Option | Description | Selected |
|--------|-------------|----------|
| Bảng gọn có ánh xạ | Mỗi hàng là một lý trình; người dùng chỉ rõ sheet, cột lý trình và cột diện tích. An toàn, dùng được cho CSV/XLSX và không đoán bố cục lặp. | ✓ |
| Tự dò tiêu đề | Tìm các tên cột tiếng Việt thường gặp rồi trình ánh xạ đã chọn. Tiện hơn nhưng dễ chọn nhầm trong workbook có nhiều khối lặp. | |
| Đọc đúng mẫu hiện có | Viết bộ đọc riêng cho các workbook K95/K98 và bảng chi tiết hiện tại. Khớp mẫu sớm nhưng phụ thuộc chặt vào bố cục hồ sơ này. | |

**User's choice:** Bảng gọn có ánh xạ.

### Selecting a sheet and columns

| Option | Description | Selected |
|--------|-------------|----------|
| Chỉ rõ mỗi lần | Người dùng truyền tên sheet và tên cột; công cụ ghi lại ánh xạ đã dùng và báo danh sách hợp lệ nếu sai. Ít đoán nhất, chưa cần hệ thống profile. | ✓ |
| Tự chọn nếu duy nhất | Tự dùng ứng viên duy nhất; nếu có từ hai ứng viên trở lên thì dừng để chọn. Tiện hơn nhưng cần quy tắc nhận diện tiêu đề. | |
| Lưu profile tái dùng | Tạo ánh xạ theo workbook/dự án để lần sau dùng lại. Có lợi khi lặp nhiều nhưng thêm vòng đời cấu hình ngoài nhu cầu golden đầu tiên. | |

**User's choice:** Chỉ rõ mỗi lần.

### Formula cells

| Option | Description | Selected |
|--------|-------------|----------|
| Giá trị cache + dấu vết | Đọc kết quả số đã lưu cùng địa chỉ ô/công thức; thiếu cache hoặc không phải số thì dừng. Không mở Excel, không tính lại và không sửa nguồn. | ✓ |
| Chỉ nhận số tĩnh | Từ chối mọi ô công thức và yêu cầu xuất bảng giá trị trước. Chắc chắn hơn nhưng gây thêm thao tác với hồ sơ thực tế. | |
| Mở Excel tính lại | Dùng Excel COM để recalculation trước khi đọc. Phụ thuộc Excel host và có rủi ro liên kết ngoài; phù hợp hơn với phase xuất hồ sơ. | |

**User's choice:** Giá trị cache + dấu vết.

### Blank, unordered, and duplicate rows

| Option | Description | Selected |
|--------|-------------|----------|
| Chuẩn hóa, xung đột thì dừng | Bỏ dòng trống; sắp theo mét; gộp bản ghi trùng chỉ khi mọi diện tích giống nhau và giữ đủ provenance. Khác giá trị thì báo toàn bộ lỗi, không tính một phần. | ✓ |
| Luôn dừng khi trùng | Bất kỳ canonical station nào lặp lại đều làm import thất bại, kể cả giá trị giống nhau. Đơn giản nhưng khó dùng với bảng sao chép. | |
| Bỏ dòng lỗi rồi tính | Tiếp tục với các hàng hợp lệ và đưa danh sách dòng bị bỏ. Tiện nhưng có thể âm thầm tạo khoảng dài sai khối lượng. | |

**User's choice:** Chuẩn hóa, xung đột thì dừng.

**Notes:** Existing code already provides canonical `Decimal` station identity and explicit ambiguity handling. No generic workbook mapper exists.

---

## Biên nằm giữa cọc

### Bound falls between known stations

| Option | Description | Selected |
|--------|-------------|----------|
| Nội suy tuyến tính | Tạo điểm biên tổng hợp bằng nội suy diện tích giữa hai cọc kề; ghi rõ hai nguồn, hệ số và giá trị nội suy. Chỉ nội suy trong miền dữ liệu. | ✓ |
| Yêu cầu đúng cọc | Từ chối mọi khoảng có biên không trùng lý trình đầu vào. Dễ kiểm chứng nhất nhưng không đáp ứng đầy đủ khoảng tùy ý. | |
| Nhập diện tích biên | Dừng và yêu cầu người dùng cung cấp diện tích tại mỗi biên ngoài cọc. Không tự nội suy nhưng tăng thao tác và cần thêm nguồn provenance. | |

**User's choice:** Nội suy tuyến tính.

### Requested range exceeds the source domain

| Option | Description | Selected |
|--------|-------------|----------|
| Từ chối vượt miền | Không ngoại suy; báo rõ biên thiếu và miền dữ liệu hiện có. Tránh tạo m³ từ xu thế chưa được đo. | ✓ |
| Cho nhập điểm biên | Cho người dùng bổ sung diện tích có provenance tại biên thiếu rồi tính lại. Linh hoạt nhưng mở thêm luồng dữ liệu thủ công. | |
| Ngoại suy có cảnh báo | Kéo dài tuyến tính từ hai cọc gần nhất và đánh dấu cảnh báo. Tiện nhưng không có căn cứ trong mẫu đã duyệt. | |

**User's choice:** Từ chối vượt miền.

### Visibility of interpolated boundaries

| Option | Description | Selected |
|--------|-------------|----------|
| Hiện như một hàng riêng | Đánh dấu `interpolated`; hiển thị lý trình, diện tích đầy đủ, hai cọc nguồn và hệ số nội suy trước các đoạn AEA liên quan. | ✓ |
| Chỉ dùng nội bộ | Bảng chỉ hiện các cọc gốc và tổng; chi tiết nội suy nằm trong dữ liệu máy. Gọn hơn nhưng khó kiểm tra bằng mắt. | |
| Tách bảng phụ | Bảng AEA chính giữ cọc gốc; mọi điểm biên tổng hợp nằm trong một bảng provenance riêng. | |

**User's choice:** Hiện như một hàng riêng.

### Range ordering and inclusion

| Option | Description | Selected |
|--------|-------------|----------|
| Start < end, gồm hai biên | Khoảng đóng `[start, end]`; từ chối biên đảo hoặc bằng nhau thay vì tự sửa. Mọi cọc, kể cả cọc phụ, nằm trong khoảng đều chia đoạn AEA. | ✓ |
| Tự đảo nếu nhập ngược | Chấp nhận hai biên theo bất kỳ thứ tự nào rồi sắp lại. Tiện hơn nhưng có thể che lỗi nhập liệu. | |
| Cho khối lượng có dấu | Giữ hướng người dùng nhập; khoảng ngược tạo chiều dài/khối lượng âm. Hữu ích toán học nhưng không phù hợp bảng KCS thông thường. | |

**User's choice:** Start < end, gồm hai biên.

**Notes:** The concrete example was `Km30+635–Km30+775`; golden data already proves that extra pegs such as `30763.93` must split intervals rather than be snapped to a 20 m grid.

---

## Các chuỗi diện tích

### Number of series per calculation

| Option | Description | Selected |
|--------|-------------|----------|
| Nhiều cột được chọn | Người dùng chọn một hoặc nhiều cột; công cụ tính từng chuỗi độc lập trên cùng các đoạn và trả kết quả song song. Không khóa tên nghiệp vụ. | ✓ |
| Một chuỗi mỗi lần | Mỗi lệnh chỉ có một cột diện tích và một tổng khối lượng. Ít cấu trúc nhất nhưng phải chạy lặp để so sánh ba cột mẫu. | |
| Cố định ba chuỗi | Luôn yêu cầu Thiết kế/Thực tế/Nghiệm thu như sheet KL. Khớp biểu mẫu hiện tại nhưng không phù hợp mọi bảng CSV/XLSX. | |

**User's choice:** Nhiều cột được chọn.

### Series identity

| Option | Description | Selected |
|--------|-------------|----------|
| Alias rõ ràng + tên gốc | Người dùng đặt mã ổn định cho từng cột, ví dụ `accepted=H`; kết quả giữ cả alias lẫn tiêu đề gốc và địa chỉ cột. | ✓ |
| Dùng nguyên tiêu đề cột | Ít tham số hơn nhưng tiêu đề trùng, ô merge hoặc thay đổi dấu/cách viết sẽ làm định danh không ổn định. | |
| Tên cố định nghiệp vụ | Chỉ cho phép `design`, `actual`, `accepted`. Dễ nối hồ sơ sau này nhưng loại bỏ các bảng diện tích có tên khác. | |

**User's choice:** Alias rõ ràng + tên gốc.

### Missing value in one selected series

| Option | Description | Selected |
|--------|-------------|----------|
| Dừng toàn bộ yêu cầu | Số 0 vẫn là giá trị hợp lệ; ô trống/không phải số là thiếu dữ liệu. Báo mọi cọc và chuỗi lỗi, không trả bộ kết quả lệch đoạn. | ✓ |
| Tính các chuỗi đủ | Trả kết quả cho chuỗi hoàn chỉnh và đánh dấu chuỗi thiếu là thất bại. Linh hoạt nhưng các tổng trong cùng lần chạy không còn cùng mức hoàn tất. | |
| Nội suy chỗ trống | Tự nội suy từ hai cọc lân cận trong cùng chuỗi. Tiện nhưng biến dữ liệu thiếu thành diện tích suy đoán ngoài quy tắc biên đã duyệt. | |

**User's choice:** Dừng toàn bộ yêu cầu.

### Shared station axis

| Option | Description | Selected |
|--------|-------------|----------|
| Chung một bảng và trục | Mọi cột được chọn nằm trên cùng các hàng lý trình; một bộ đoạn dùng cho tất cả chuỗi. Không cần join dữ liệu. | ✓ |
| Cho khác sheet | Các chuỗi có thể ở nhiều sheet trong cùng workbook và được ghép theo canonical station. Hữu ích nhưng thêm quy tắc join/xung đột. | |
| Cho khác file và trục | Mỗi chuỗi có thể đến từ file, cọc và khoảng riêng rồi tính độc lập. Đây là bộ phối hợp nguồn rộng hơn nhu cầu golden hiện tại. | |

**User's choice:** Chung một bảng và trục.

**Notes:** The golden `KL` sheet exposes Thiết kế/Thực tế/Nghiệm thu as separate columns, but Phase 2 will model selected named series rather than hard-code those three labels.

---

## Làm tròn golden

### Golden authority

| Option | Description | Selected |
|--------|-------------|----------|
| Giá trị hiển thị tại ô chuẩn | So sánh các ô/range đã chỉ định sau đúng number format/quy tắc làm tròn; đồng thời giữ raw value và công thức để chẩn đoán. | ✓ |
| Giá trị số thô của ô | Phải khớp toàn bộ giá trị lưu bên dưới định dạng Excel. Rất nghiêm nhưng có thể coi sai dù hồ sơ in giống hệt. | |
| Chỉ tổng cuối cùng | Chỉ đối chiếu tổng m³ ký/in, không yêu cầu từng diện tích hoặc đoạn AEA khớp. Dễ bỏ lọt sai số bù trừ. | |

**User's choice:** Giá trị hiển thị tại ô chuẩn.

### Rounding stage

| Option | Description | Selected |
|--------|-------------|----------|
| Chỉ khi công thức/ô yêu cầu | Diện tích, nội suy, từng đoạn và tổng giữ Decimal đầy đủ; chỉ quantize tại ô xuất hoặc tại `ROUND(...)` có thật trong mẫu. Không làm tròn ngầm. | ✓ |
| Làm tròn diện tích trước | Đưa mỗi diện tích về số chữ số hiển thị rồi mới tính AEA. Dễ kiểm bằng tay nhưng có thể lệch công thức Excel dùng raw value. | |
| Làm tròn từng đoạn | Tính AEA raw rồi làm tròn từng m³ trước khi cộng tổng. Tổng khớp phép cộng các hàng in nhưng có thể khác SUM trên giá trị thô. | |

**User's choice:** Chỉ khi công thức/ô yêu cầu.

### Precision and tie behavior

| Option | Description | Selected |
|--------|-------------|----------|
| Khóa trong profile golden | Research xác minh từ K95/K98 rồi lưu policy có phiên bản theo loại ô; mỗi kết quả ghi policy đã dùng. Người chạy không tùy đổi. | ✓ |
| Cố định 2 số, half-up | Một quy tắc toàn Phase 2 cho mọi diện tích/khối lượng. Ngắn nhất nhưng chỉ đúng nếu mọi ô chuẩn thực sự giống nhau. | |
| Cho chọn mỗi lần chạy | Người dùng truyền số chữ số và rounding mode. Linh hoạt nhưng một dữ liệu có thể cho nhiều “kết quả chuẩn”. | |

**User's choice:** Khóa trong profile golden.

### Mismatch reporting

| Option | Description | Selected |
|--------|-------------|----------|
| Sai từng ô/đoạn, exact | So sánh chuỗi sau quantize chính xác; báo file/sheet/cell hoặc cọc–đoạn, expected, actual, raw operands và policy. Không dùng float tolerance. | ✓ |
| Cho dung sai số thô | Pass nếu raw value nằm trong epsilon dù giá trị hiển thị có thể khác. Hợp tính gần đúng nhưng trái mục tiêu ký/in. | |
| Chỉ báo tổng lệch | Báo expected/actual của tổng cuối; ít dữ liệu nhưng khó tìm cọc hoặc bước tính gây sai. | |

**User's choice:** Sai từng ô/đoạn, exact.

**Notes:** Sample cells display two decimal places while some source values retain more precision. The exact decimal/tie rules are to be derived from the designated K95/K98 cells rather than assumed globally.

---

## Claude's Discretion

- Exact CLI names and the smallest result-file schema beneath the existing run directory.
- Internal module/dataclass names and XLSX cached-formula loading mechanics.
- Alias syntax and the storage format/version naming for the locked golden profile.
- Non-blocking large-gap warnings that do not invent missing areas or change actual station lengths.

## Deferred Ideas

- During discussion the user clarified whether this was the lift-cutting phase. Phase 2 remains the tabular AEA/golden phase; K95/K98 lift generation, preview, approval, and DWG-copy writing remain Phase 4 after Phase 3 geometry confirmation.
