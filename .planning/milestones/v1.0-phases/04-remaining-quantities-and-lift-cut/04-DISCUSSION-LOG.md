# Phase 4: Remaining Quantities and Lift Cut - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-02
**Phase:** 4-Remaining Quantities and Lift Cut
**Areas discussed:** Đối soát còn lại, Chia chiều dày, Giới hạn ngang, Duyệt bản vẽ

---

## Đối soát còn lại

### Nguồn sự thật cho số còn lại

| Option | Description | Selected |
|--------|-------------|----------|
| Tính lại + đối chiếu | Core tính `BVTC nền - tổng các đợt nền trước`, đồng thời đối chiếu `Tổng NT/Còn lại`; lệch thì dừng checkpoint. Lề bị loại khỏi cả hai phía. | ✓ |
| Tin cột Còn lại | Giá trị `Còn lại` đã lưu trong workbook là authority; các cột chi tiết chỉ là provenance. | |
| Chỉ tính từ chi tiết | Core chỉ dùng BVTC và từng đợt nền, không yêu cầu khớp ô tổng/còn lại có sẵn. | |

**User's choice:** Tính lại + đối chiếu.
**Notes:** Workbook totals are corroboration; nền and lề must remain separate.

### Thời điểm của số còn lại

| Option | Description | Selected |
|--------|-------------|----------|
| Hiện cả trước và sau | Hiện `còn lại trước đợt`, `khối lượng đợt hiện tại`, và `còn lại sau đợt`. | ✓ |
| Trước đợt hiện tại | “Còn lại” chỉ là phần khả dụng sau các đợt trước. | |
| Sau đợt hiện tại | “Còn lại” chỉ là số dư sau khi trừ đợt đang chạy. | |

**User's choice:** Hiện cả trước và sau.
**Notes:** Avoid one overloaded “còn lại” label.

### Nguồn khối lượng đợt hiện tại

| Option | Description | Selected |
|--------|-------------|----------|
| Chọn region của đợt | Người dùng chọn rõ các approved `k_region` thuộc đợt hiện tại; core tính từ các region đó và đối chiếu workbook. | ✓ |
| Mọi region đã duyệt | Mọi K-region đã xác nhận trong section đều được coi là đợt hiện tại. | |
| Cột đợt hiện tại | Workbook current-lot column is primary; geometry is only a warning/check. | |

**User's choice:** Chọn region của đợt.
**Notes:** Do not assume all confirmed regions belong to the current lot.

### Số dư âm

| Option | Description | Selected |
|--------|-------------|----------|
| Dừng và duyệt vượt | Giữ nguyên số âm và mức vượt; dừng checkpoint và yêu cầu xác nhận, không ép về 0. | ✓ |
| Báo vượt rồi tiếp tục | Đánh dấu `vượt BVTC` nhưng không yêu cầu approval riêng. | |
| Giới hạn tại 0 | Hiện số dư 0 và đưa phần vượt thành cảnh báo riêng. | |

**User's choice:** Dừng và duyệt vượt.
**Notes:** Preserve the signed reconciliation result.

---

## Chia chiều dày

### Đường neo và hướng cắt

| Option | Description | Selected |
|--------|-------------|----------|
| Từ đường trên xuống | Người dùng xác nhận đường chuẩn trên; cắt xuống dưới, K98 ở phía trên và K95 tiếp tục bên dưới. | ✓ |
| Từ đường dưới lên | Neo ở biên dưới rồi xếp lớp lên trên. | |
| Chọn hướng mỗi lần | Mỗi run chọn lại đường neo và hướng cắt. | |

**User's choice:** Từ đường trên xuống.
**Notes:** The upper reference is explicit and cannot be inferred from a CAD layer name.

### Phần chiều cao dư

| Option | Description | Selected |
|--------|-------------|----------|
| Lớp dư ở đáy | Giữ các lớp đủ chiều dày từ trên xuống; phần dư thành lớp đáy riêng với chiều dày thực và approval bắt buộc. | ✓ |
| Chia đều phần dư | Phân phối phần dư vào mọi lớp. | |
| Dừng để nhập lại | Không preview cho đến khi người dùng nhập số lớp/chiều dày chia hết. | |

**User's choice:** Lớp dư ở đáy.
**Notes:** No silent redistribution of configured lift thickness.

### Ranh chuyển K98/K95

| Option | Description | Selected |
|--------|-------------|----------|
| Theo profile đã duyệt | Profile quy định tổng chiều sâu hoặc số lớp K98 từ đường trên; phần dưới là K95; giá trị được xác nhận/override trước preview. | ✓ |
| Chọn ranh từng mặt cắt | Chọn thủ công một transition line trên từng section. | |
| Gán từng lớp thủ công | Sinh ranh trước rồi gán K95/K98 cho từng lớp. | |

**User's choice:** Theo profile đã duyệt.
**Notes:** Research must resolve whether the golden sample encodes K98 depth or count.

### Phạm vi áp dụng profile

| Option | Description | Selected |
|--------|-------------|----------|
| Một profile + ngoại lệ | Một approved profile cho cả khoảng; section khác biệt có explicit override, đổi preview hash và phải duyệt lại. | ✓ |
| Một profile cố định | Section khác phải tách thành run/range mới. | |
| Nhập từng mặt cắt | Mỗi section có bộ chiều dày/số lớp riêng từ đầu. | |

**User's choice:** Một profile + ngoại lệ.
**Notes:** Defaults remain auditable while physical exceptions stay possible.

---

## Giới hạn ngang

### Mốc ngang

| Option | Description | Selected |
|--------|-------------|----------|
| Tim được xác nhận | Mỗi section phải có confirmed centerline/offset zero; thiếu tim thì checkpoint, không suy từ trung điểm. | ✓ |
| Tọa độ x = 0 | Dùng x=0 của normalized geometry làm tim. | |
| Trung điểm thiết kế | Suy tim từ trung điểm hai đầu đường thiết kế. | |

**User's choice:** Tim được xác nhận.
**Notes:** No implicit centerline inference.

### Biểu diễn phạm vi ngang

| Option | Description | Selected |
|--------|-------------|----------|
| Trái/phải độc lập | Profile lưu khoảng cách từ tim sang trái và phải riêng; có thể cùng một default hoặc override khi bất đối xứng. | ✓ |
| Một nửa bề rộng | Một symmetric half-width cho cả hai phía. | |
| Chọn hai biên CAD | Chọn trực tiếp biên trái/phải từng section. | |

**User's choice:** Trái/phải độc lập.
**Notes:** The current `8.5` sample clue may seed equal defaults only after research verifies it.

### Vượt bao nền

| Option | Description | Selected |
|--------|-------------|----------|
| Cắt theo bao + báo thiếu | Xem configured distance là maximum, clip vào valid fill envelope, ghi actual width và yêu cầu duyệt shortfall. | ✓ |
| Dừng ngay section | Không sinh ranh nếu không đạt đủ target width. | |
| Giữ đủ bề rộng | Kéo ranh đủ configured width dù ra ngoài envelope. | |

**User's choice:** Cắt theo bao + báo thiếu.
**Notes:** Generated layers never extend outside confirmed fill solely to meet a width target.

### Mảnh rời sau clipping

| Option | Description | Selected |
|--------|-------------|----------|
| Giữ từng mảnh | Mỗi component giữ ID, side, area, provenance riêng; tổng chỉ cộng approved components và không nối khoảng trống. | ✓ |
| Gộp thành một lớp | Nối các mảnh thành một polygon. | |
| Loại cả section | Bất kỳ split nào cũng loại toàn bộ section. | |

**User's choice:** Giữ từng mảnh.
**Notes:** Continues the Phase 3 component-retention rule.

---

## Duyệt bản vẽ

### Mức approval

| Option | Description | Selected |
|--------|-------------|----------|
| Từng section + chốt khoảng | Approve từng section để sửa cục bộ; final range approval mới cho phép ghi DWG. | ✓ |
| Một lần cho cả khoảng | Một approval chung sau khi xem toàn bộ preview. | |
| Từng component | Approve riêng mọi component. | |

**User's choice:** Từng section + chốt khoảng.
**Notes:** Local corrections do not force re-review of unchanged sections, but no host write occurs before the final range gate.

### Nội dung preview

| Option | Description | Selected |
|--------|-------------|----------|
| Overlay + bảng thông số | Overlay source/reference lines, tim, envelope, generated boundaries, hatch, labels; table includes thickness, widths, partial lift, clipping, components, warnings. | ✓ |
| Chỉ preview CAD | Visual only; details remain in JSON. | |
| Chỉ bảng số liệu | Numeric/coordinate review without a visual overlay. | |

**User's choice:** Overlay + bảng thông số.
**Notes:** Both visual and numeric evidence are mandatory before approval.

### Mức chi tiết nhãn

| Option | Description | Selected |
|--------|-------------|----------|
| Mỗi mảnh một nhãn | Every component displays K class, lift index, left/right side, and actual thickness. | ✓ |
| Mỗi lớp một nhãn | One label on the largest component per lift. | |
| Chỉ ID ngắn | DWG shows only a compact identifier; details live in the table/JSON. | |

**User's choice:** Mỗi mảnh một nhãn.
**Notes:** Stable IDs link labels to preview/result records.

### Ghi DWG khi còn section chưa duyệt

| Option | Description | Selected |
|--------|-------------|----------|
| Không ghi cho đến đủ | Preserve previews/valid approvals but create no official DWG until all target sections pass; then write one atomic copy. | ✓ |
| Ghi bản partial | Write a clearly marked partial DWG containing approved sections only. | |
| Một DWG mỗi section | Write each approved section into its own file immediately. | |

**User's choice:** Không ghi cho đến đủ.
**Notes:** No partial official DWG and no per-section output files.

---

## Claude's Discretion

- Exact CLI names, profile/result JSON shape, stable ID syntax, and output-copy filename.
- Smallest preview format that still includes the complete visual overlay and parameter table.
- CAD layers, hatch patterns/colors, text height, and collision-aware label placement.
- Explicit workbook mapping syntax and internal profile representation, after research resolves the sample formulas.

## Deferred Ideas

None — discussion stayed within Phase 4 scope.
