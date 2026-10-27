# Cống hộp & Hầm chui dân sinh (HCDS) — Tổng hợp khối lượng và giá trị giao khoán

Tài liệu hướng dẫn quy tắc bóc tách, tổng hợp khối lượng và xác định giá trị giao khoán cho các công trình Cống hộp và Hầm chui dân sinh (HCDS) thuộc gói thầu EC03, Dự án Cao tốc Cửa khẩu Hữu Nghị – Chi Lăng.

---

## 1. Phạm vi & Thư mục nguồn dữ liệu

- **Thư mục đầu vào (Input):** `templates/1. chi_lang/cong_HNCL/in/`
  * `KL CONG HOP DG-DN KM30-32.xlsx`
  * `KL HCDS, CONG HOP KM35500 - KM37000.xlsx`
  * `Quyen 2 Km35500-37000 IPC20 08.9.2026.xlsx`
  * `KL CONG HOP DG-DN KM35500-37000.xlsx` *(File trích xuất con trùng với Quyen 2, chú ý tránh tính đúp)*
  * `Phụ lục hợp đồng.pdf` *(Phụ lục khối lượng và giá trị HĐ số 1020/2024/HĐ-HL)*
- **File xuất đầu ra (Output):** `templates/1. chi_lang/cong_HNCL/Tong_hop_KL_Cong_hop_va_HCDS_Giao_khoan.xlsx`

---

## 2. Các nguyên tắc bắt buộc (Không được vi phạm)

1. **Quy tắc Sheet Visible:**
   - **Chỉ lấy dữ liệu từ các sheet ở trạng thái `Visible` (Hiển thị).**
   - Tuyệt đối loại bỏ toàn bộ dữ liệu từ các sheet bị ẩn (`sheet_state != 'visible'`).
   - Không lấy danh mục 12 công trình từ `Phụ lục hợp đồng.pdf` đè lên nếu công trình đó nằm ở sheet ẩn trong các file Excel nghiệm thu.
2. **Thông tin Đơn vị thuê khoán:**
   - Đơn vị thuê khoán (Bên A): **CÔNG TY TNHH XÂY DỰNG 564**
   - Mã số thuế: **2900871998**
   - Đại diện pháp luật: Giám đốc **Nguyễn Văn Thể**
   - Địa chỉ: Số 270 Võ Nguyên Hiến, khối Tân Lâm, P. Hưng Dũng, TP. Vinh, Nghệ An.
   - Không để tên Công ty Hoàng Long hay Liên danh Đèo Cả làm bên thuê khoán trong biểu tổng hợp này.
3. **Cấu trúc Workbook 4 Sheet chuẩn (Layout ban đầu):**
   - **`01. Tong_Hop_Chung`**: Bảng tổng hợp chung thanh lịch, chia 2 phần (Phần A: HCDS, Phần B: Cống hộp). Cột giá trị giao khoán liên kết công thức trực tiếp `='03. Chi_Tiet_PLHD'!F...`. Khung ký nhận chuẩn giữa Cty 564 và Đội khoán.
   - **`02. Ma_Tran_Khoi_Luong`**: Ma trận 2 chiều (Hàng là các công trình, cột là từng loại khối lượng chính: BT C30, BT C25, BT C16, BT C8, Đá đệm, Cốt thép và Thành tiền giao khoán).
   - **`03. Chi_Tiet_PLHD`**: Bảng chi tiết từng dòng công việc của 9 công trình, cột thành tiền là công thức `=Khối lượng * Đơn giá`.
   - **`04. Don_Gia_Dinh_Muc`**: Bảng tra cứu toàn bộ đơn giá định mức giao khoán theo Phụ lục hợp đồng.

---

## 3. Bảng đơn giá giao khoán theo Phụ lục Hợp đồng số 1020/2024/HĐ-HL

Phụ lục hợp đồng khoán gọn phần **Ván khuôn, đà giáo và đổ bê tông thương phẩm**:

| STT | Nội dung công việc giao khoán | ĐVT | Đơn giá khoán (VNĐ) | Diễn giải phạm vi theo Phụ lục HĐ |
|:---:|:---|:---:|:---:|:---|
| 1 | Bê tông thương phẩm C30 | m³ | **1,188,000** | Ván khuôn, đà giáo, đổ BT thân, vách, nóc, móng, đầu hầm, tường cánh C30 |
| 2 | Bê tông thương phẩm C25 | m³ | **1,188,000** | Ván khuôn, đổ BT tường cánh cống hộp, sân cống hộp C25 |
| 3 | Bê tông gia cố sân cống C16 | m³ | **300,000** | Ván khuôn, đổ BT C16 gia cố sân cống thượng hạ lưu |
| 4 | Bê tông đệm móng C8 | m³ | **270,000** | Ván khuôn, đổ BT đệm móng thân cống, móng hầm, móng sân cống |
| 5 | Đá dăm đệm / Đá hộc | m³ | **220,000** | Vận chuyển nội bộ, xếp đá hộc/đá đệm móng cống, miết mạch vữa xi măng |
| 6 | Cốt thép các loại | Tấn | *Ghi chú* | Bên A cấp vật tư (không thuộc phạm vi khoán đổ bê tông trong PLHĐ) |

---

## 4. Danh mục 09 công trình hợp lệ từ các Sheet Visible

### Phần A: Hầm chui dân sinh (HCDS) — 02 công trình
1. **Hầm chui dân sinh BXH=6.0x4.5m Km35+580.88 (L = 33.15 m)**
   - Nguồn: Sheet `I.8.86`, `I.8.89`, `I.8.90` (file `KL HCDS, CONG HOP KM35500 - KM37000.xlsx`)
   - Khối lượng: BT C30 = 533.40 m³; BT C8 = 24.83 m³; Cốt thép = 52.994 tấn
   - Thành tiền giao khoán: **640,383,300 VNĐ**
2. **Hầm chui dân sinh BXH=4.0x4.0m Km36+420.94 (L = 33.21 m)**
   - Nguồn: Sheet `I.8.86`, `I.8.89`, `I.8.90` (file `KL HCDS, CONG HOP KM35500 - KM37000.xlsx`)
   - Khối lượng: BT C30 = 347.72 m³; BT C8 = 17.42 m³; Cốt thép = 32.660 tấn
   - Thành tiền giao khoán: **417,794,760 VNĐ**
*-> Tổng Phần A (HCDS): **1,058,178,060 VNĐ** (25.08%)*

### Phần B: Cống hộp các loại — 07 công trình
1. **Cống hộp BXH=2x(2.5x2.5)m Km0+032.17 (ĐN KM30-CR2)**
   - Nguồn: Sheet `BT CH C30`, `BT CH C25`, `BT CH C8`, `CT CH` (file `KL CONG HOP DG-DN KM30-32.xlsx`)
   - Khối lượng: BT C30 = 62.61 m³; BT C25 = 31.91 m³; BT C8 = 11.60 m³; Cốt thép = 12.417 tấn
   - Thành tiền giao khoán: **115,421,760 VNĐ**
2. **Cống hộp BXH=2x(2.5x2.5)m Km0+054.18 (ĐG KM31-FR2)**
   - Nguồn: Sheet `BT CH C30`, `BT CH C25`, `BT CH C16`, `BT CH C8` (file `KL CONG HOP DG-DN KM30-32.xlsx`)
   - Khối lượng: BT C30 = 22.98 m³; BT C25 = 35.05 m³; BT C16 = 36.20 m³; BT C8 = 7.08 m³
   - Thành tiền giao khoán: **81,711,240 VNĐ**
3. **Cống hộp BXH=3x3m Km31+124 (ĐN KM30-CR2)**
   - Nguồn: Sheet `CT CH` (file `KL CONG HOP DG-DN KM30-32.xlsx`)
   - Khối lượng: Cốt thép = 7.480 tấn *(Phần bê tông nằm ở sheet ẩn, chỉ lấy sheet visible nên BT = 0)*
   - Thành tiền giao khoán: **0 VNĐ**
4. **Cống hộp BXH=3.0x3.0m Km35+660.52 (L = 65.2 m)**
   - Nguồn: Sheet `I.7.3.60`, `I.7.3.61`, `I.7.3.63`, `I.7.3.64` (file `KL HCDS, CONG HOP KM35500 - KM37000.xlsx`)
   - Khối lượng: BT C30 = 631.42 m³; BT C25 = 65.62 m³; BT C8 = 31.33 m³; Cốt thép = 68.830 tấn
   - Thành tiền giao khoán: **836,542,620 VNĐ**
5. **Cống hộp BXH=2x(3.0x3.0)m Km36+445.47 (L = 73.9 m)**
   - Nguồn: Sheet `I.7.3.60`, `I.7.3.61`, `I.7.3.63`, `I.7.3.64` (file `KL HCDS, CONG HOP KM35500 - KM37000.xlsx`)
   - Khối lượng: BT C30 = 1,082.10 m³; BT C25 = 69.64 m³; BT C8 = 56.75 m³; Cốt thép = 111.618 tấn
   - Thành tiền giao khoán: **1,383,589,620 VNĐ**
6. **Cống hộp BXH=3x(3.0x2.5)m Km0+029.89 (ĐN KM36_CR1)**
   - Nguồn: Sheet `III.4.3.127`, `130`, `131`, `133` (file `Quyen 2 Km35500-37000 IPC20 08.9.2026.xlsx`)
   - Khối lượng: BT C30 = 309.94 m³; BT C8 = 25.49 m³; Đá dăm đệm = 38.23 m³; Cốt thép = 37.208 tấn
   - Thành tiền giao khoán: **383,501,620 VNĐ**
7. **Cống hộp BXH=3x(3.0x2.5)m Km0+020.19 (ĐN KM35_CR1)**
   - Nguồn: Sheet `III.4.3.127`, `130`, `131`, `133` (file `Quyen 2 Km35500-37000 IPC20 08.9.2026.xlsx`)
   - Khối lượng: BT C30 = 291.44 m³; BT C8 = 22.89 m³; Đá dăm đệm = 34.05 m³; Cốt thép = 39.144 tấn
   - Thành tiền giao khoán: **359,902,020 VNĐ**
*-> Tổng Phần B (Cống hộp): **3,160,668,880 VNĐ** (74.92%)*

---

### TỔNG HỢP TOÀN BỘ WORKBOOK
- **Tổng giá trị giao khoán (chưa VAT):** **4,218,846,940 VNĐ**
- **Giá trị làm tròn sau thuế GTGT:** **4,218,847,000 VNĐ**
  *(Bằng chữ: Bốn tỷ, hai trăm mười tám triệu, tám trăm bốn mươi bảy nghìn đồng)*
- **Tổng hợp khối lượng chính:**
  * Bê tông C30: **3,281.61 m³**
  * Bê tông C25: **202.22 m³**
  * Bê tông C16: **36.20 m³**
  * Bê tông C8: **197.39 m³**
  * Đá dăm đệm: **72.28 m³**
  * Cốt thép: **362.353 tấn** (362,353.22 kg)

---

## 5. Quy trình kỹ thuật khi tổng hợp lượt sau

1. **Kiểm tra trạng thái Sheet nguồn:**
   - Dùng script Python kiểm tra `wb[sname].sheet_state == 'visible'`. Nếu có sheet mới được unhide hoặc bổ sung trong file nguồn, đối chiếu lý trình xem có thuộc phạm vi 564 giao khoán hay không.
2. **Tuân thủ quy tắc Elsewhere:**
   - Không tạo script bừa bãi ở thư mục khác. Mọi script kiểm tra hoặc tạo file phải đặt trong `scratch/`, chạy bằng `uv run python scratch/...` và **xóa sạch thư mục `scratch/` sau khi chạy xong**.
   - Không chạy `python -c` hoặc `uv run python -c`.
3. **Định dạng bảng tính Excel:**
   - Sử dụng font chữ thống nhất: `Times New Roman`.
   - Màu sắc nhận diện: Header Navy/Steel Blue (`#2E5B82`), Subtotal (`#E9EEF4`), Grand Total (`#C6D9F1`).
   - Mọi ô thành tiền và tổng cộng đều phải là công thức Excel (`SUM`, phép nhân `*`, phép chia `/`), không gõ cứng giá trị số tính tay.
