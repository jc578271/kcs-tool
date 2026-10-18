# Quick Task 261018-v1f: tôi muốn thêm một lệnh là xuất thành excel của cpdg (tc và ldxkc), kèm lý trình của từng mặt cắt - Context

**Gathered:** 2026-10-18
**Status:** Ready for planning

<domain>
## Task Boundary

tôi muốn thêm một lệnh là xuất thành excel của cpdg (tc và ldxkc), kèm lý trình của từng mặt cắt

</domain>

<decisions>
## Implementation Decisions

### Nguồn lý trình
- Người dùng chọn hai layer: layer chữ lý trình, và layer dóng tk.
- Dóng tk chỉ đi qua tim tuyến của mặt cắt. Không lấy tâm khung của bao LDXKC/TC làm mốc lý trình.
- Mỗi chữ lý trình gắn với dóng có khoảng cách ngang X nhỏ nhất. Không dùng khoảng cách Euclid tới bao.
- Bao LDXKC và bao TC của mặt cắt mà dóng đó đi qua tim nhận cùng lý trình đó.

### Cột trong file
- Mỗi dòng là một mặt cắt: lý trình, diện tích LDXKC, diện tích TC.
- Thêm khối lượng giữa hai mặt cắt liền nhau, tính riêng LDXKC và riêng TC, công thức (A1+A2)/2×L. L là hiệu lý trình thật, không phải lưới đều.
- Không lọc theo một đoạn Km nhập thêm.

### Lệnh chạy ở đâu
- Một lệnh AutoLISP trên bản vẽ đang mở. Lệnh tự ghi CSV để Excel mở được.
- Không gọi Python. Không ghi xlsx. Không đụng file xlsm mẫu.

### Claude's Discretion
- Tên lệnh, cửa sổ chọn, thứ tự dòng, và cách xử lý dóng không có chữ hoặc không có bao.
- Độ chính xác khi ghi số, dấu phân cách CSV cho Excel tiếng Việt.
- Cách lấy diện tích bao kín đã có trên 566_CPDG_LDXKC và 566_CPDG_TC.

</decisions>

<specifics>
## Specific Ideas

- CPDG hiện chỉ tạo bao kín trên 566_CPDG_LDXKC và 566_CPDG_TC. Bao không mang lý trình.
- Khối lượng một đoạn đã được mô tả là bình quân hai đầu. Lệnh này xuất cả dãy mặt cắt, không hỏi Km đầu và Km cuối.

</specifics>

<canonical_refs>
## Canonical References

- src/kcs_core/calc.py — compute_aea, V = (A1+A2)/2×L theo hiệu lý trình thật
- autolisp/hoang_566.lsp — c:CPDG, layer kết quả 566_CPDG_LDXKC và 566_CPDG_TC

</canonical_refs>
