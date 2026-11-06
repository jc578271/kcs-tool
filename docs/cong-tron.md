# Cống tròn — catalog, hàng đã xác nhận và cấu kiện khác

Giữ riêng bốn kết quả khác nhau: (1) catalog tiêu đề PDF, (2) hàng kích thước do người cung cấp/đã xác nhận, (3) thể tích thành ống theo vành khăn, (4) các cấu kiện còn lại. Catalog không phải bóc khối lượng; thể tích ống không đại diện móng, đầu cống hay toàn công trình.

## Cấu tạo tham chiếu — profile có điều kiện, không phải mặc định

Bảng dưới đây phục hồi cấu tạo đã được tổng hợp trong hồ sơ cũ. Chỉ áp dụng nếu workspace xác nhận đúng bản vẽ, loại tuyến/đắp, vật liệu/grade và kiểu móng; lưu phiên bản/hash, locator cấu kiện và rule/profile nguồn trong audit. Không coi chữ “tham chiếu” là phê duyệt cho công trình khác.

| Cấu kiện | Cấu hình đã ghi trong profile tham chiếu | Giới hạn áp dụng |
|---|---|---|
| Thân ống | Ống BTCT đúc sẵn; profile ghi mỗi đốt dài 1,0 m. | Đọc đúng `D`, chiều dày, quy cách và chiều dài trên nguồn hiện hành; 1,0 m không phải chiều dài phổ quát. |
| Hai đầu | Tường đầu, tường cánh và sân ở thượng lưu/hạ lưu. | Kích thước/grade/khối lượng đầu và sân cần bản vẽ hoặc bảng quy tắc được xác nhận; profile-rate là lump cho cả hai đầu. |
| Móng/gối | Profile phân biệt móng BTXM C16 đổ tại chỗ ôm thân ở nhánh đắp cao với gối BTCT C20 đúc sẵn ở nhánh đắp thấp: K1 tại mối nối, K2 giữa các đốt. | Không suy kiểu móng từ đường kính/chiều dài; số gối K1/K2 là số đếm cần nguồn riêng. Móng C16 toàn thân có thể không dùng gối khi bản vẽ xác nhận, nhưng thiếu số gối không đồng nghĩa 0. |
| Lót/đệm | Dưới móng tham chiếu có bê tông lót C10 và đá dăm dày 10 cm. Nhánh “Siêu cao D750” ghi không có móng C16 thân, ống đặt trên đá dăm. | 10 cm, vật liệu và ngoại lệ Siêu cao chỉ là điều kiện của profile cũ; xác nhận thiết kế hiện hành trước khi tính. |
| Phủ ngoài | Profile ghi bitum 2 lớp. | Tách diện tích hình học bề mặt khỏi định mức tiêu hao; số lớp không tự nhân đôi diện tích hoặc tạo khối lượng vật liệu. |
| Mối nối | Bản vẽ tham chiếu ghi vữa xi măng C10 chèn khe và đai bê tông C16 ôm mối nối; không ghi gioăng cao su. | Không tự thêm gioăng; chỉ đưa vữa/đai/gioăng vào quantity khi bản vẽ hiện hành và phạm vi bảng tính xác định, có kích thước/công thức riêng. |

## Công thức và bảng hệ số tham khảo có điều kiện

Các biến phải cùng hệ đơn vị trước khi thay số: `D` đường kính trong (m), `t` chiều dày thành (m), `D_out = D + 2t`, `L` chiều dài **mỗi ống/đốt** (m), `n` số ống/cửa trong phạm vi hàng. Nếu `L` đã là tổng chiều dài của toàn bộ `n` ống thì không nhân `n` lần nữa. Gọi `A_annulus = π/4 × (D_out² − D²)` (m² = m³/m); thể tích thành ống `V = A_annulus × L × n` (m³). Đây là quantity thành ống, không gồm móng, gối, đầu/cánh/sân, lót, đá, joint hay bitum.

Bảng dưới giữ nguyên 8 giá trị tiết diện đã ghi trong diễn giải cũ; kích thước ký hiệu `D` tính mm, `t` tính cm, kết quả là `m²` tiết diện (tương đương `m³/m`). Đây là bảng tra tham chiếu đã làm tròn 4 chữ số, không thay phép tính từ kích thước gốc khi nguồn đủ rõ. Xác nhận đơn vị và dimensions với bản vẽ trước khi dùng.

| D trong (mm) | t (cm) | A annulus tham chiếu (m² = m³/m) |
|---:|---:|---:|
| 750 | 8 | 0,2086 |
| 1000 | 12 | 0,4222 |
| 1250 | 12 | 0,5165 |
| 1250 | 14 | 0,6114 |
| 1250 | 18 | 0,8086 |
| 1500 | 14 | 0,7213 |
| 1500 | 16 | 0,8344 |
| 2000 | 20 | 1,3823 |

### Profile suất đổ tại chỗ và vật liệu đệm (tham chiếu cũ)

Chỉ dùng sau khi workspace ghi rõ cùng profile, đúng `L`, tuyến, đường kính, số cửa, grade và kiểu móng. Chọn **nhánh khớp đầu tiên theo đúng thứ tự** dưới đây, giống thứ tự IF của bảng nguồn. Các suất thân là m³/m; nhánh hai cửa đã bao gồm hai cửa trong suất thân. Cột “đầu/cánh/sân” là m³ cho cả hai đầu, cộng đúng một lần, không nhân `L` hay `n`.

| Ưu tiên / điều kiện profile | C16 móng thân (m³/m) | C16 đầu+cánh+sân hai đầu (m³) | C10 lót thân (m³/m) | C10 sân/đầu (m³) | Đá dăm thân (m³/m) | Đá dăm sân/đầu (m³) | Diện tích bitum đầu/cánh cộng (m²) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1. Siêu cao | 0 | 1,5 | 0 | 0,25 | 0,115 | 0,2 | 2 |
| 2. Số cửa = 2 | 1,85 | 32 | 0,645 | 3,6 | 0,45 | 2,8 | 36 |
| 3. D = 2,0 m | 1,45 | 34 | 0,435 | 3,8 | 0,31 | 3,0 | 40 |
| 4. D = 1,5 m | 0,92 | 22 | 0,33 | 2,4 | 0,24 | 1,8 | 24 |
| 5. Đường gom, D = 1,25 m | 0,55 | 11 | 0,26 | 1,4 | 0,20 | 1,1 | 11 |
| 6. Đường gom, D = 1,0 m | 0,42 | 9,6 | 0,24 | 1,2 | 0,18 | 1,0 | 10 |
| 7. Đường gom còn lại | 0,35 | 6,5 | 0,18 | 0,8 | 0,14 | 0,6 | 6 |
| 8. Tuyến chính còn lại | 0,62 | 17 | 0,285 | 1,8 | 0,21 | 1,4 | 18 |

Theo đúng thứ tự và rounding của profile cũ:

- `V_C16_móng = ROUND(L × r_C16, 2)`; `V_C16_đầu = h_C16` cộng một lần.
- `V_C10 = ROUND(L × r_C10 + h_C10, 2)`.
- `V_đá = ROUND(L × r_đá + h_đá, 2)`.
- `A_bitum = ROUND(π × D_out × L × n, 2) + A_đầu_cánh`. Đây là diện tích bề mặt theo công thức đã ghi, không phải khối lượng bitum.

Các suất trên dùng grade C16/C10 và cấu hình lót/đệm của profile nguồn; chúng không được gán cho grade hoặc chi tiết khác. Nếu nguồn có quantity m³ gõ tay cho móng hỗn hợp thì giữ giá trị nguồn cùng locator và làm rõ basis; không ghi đè bằng suất đều. Không dùng phép `round()` của Python/float; khi dùng rule này, làm tròn Excel `ROUND`/`ROUND_HALF_UP` tới 2 chữ số ở đúng bước trên.

### Đếm thiết kế, quy tắc mua và chi phí vật liệu — ba lớp riêng

`N_d` (số đốt thiết kế), `N1` (K1), `N2` (K2) và `n` phải lấy từ nguồn hoặc xác nhận người thật; K1/K2 không được suy ra chỉ từ `N_d`. Hồ sơ cũ quan sát rằng `floor(L) × n` khớp số đốt với các đốt 1,0 m trong 31 dòng; đây là phép quan sát trong mẫu đó, không phải công thức mặc định. Chỉ dùng nếu bản vẽ/text thiếu số đốt **và** workspace xác nhận cùng quy cách 1,0 m, cách đếm và quy tắc này; nếu text ghi số đốt thì dùng số nguồn.

| Quy tắc mua trong profile cũ | Công thức | Phân biệt |
|---|---|---|
| Bù đốt khi `L ≥ 50 m` | `bù_đốt = IF(L>=50,-n,0)`; `N_đốt_mua = N_d + bù_đốt` | Chỉ là procurement count; không đổi chiều dài thiết kế hay vành khăn. |
| Bù K2 theo số K2 thiết kế | `bù_K2 = IF(N2>=20,-2,IF(N2>=8,-1,0))`; `K2_mua = N2 + bù_K2` | Tiêu đề cột cũ ghi `K2>=10`, nhưng công thức bắt đầu tại `N2>=8`; phải đối chiếu rule/job hiện hành và không lấy tiêu đề làm logic. |
| Tổng gối đặt mua | `N1 + K2_mua` | Không cộng thành volume hoặc thay số gối thiết kế đã duyệt. |

Hệ số thể tích một gối trong diễn giải cũ cũng chỉ là tham chiếu chưa thành cột tính trong `Chi_Tiet_Cong`: D1000 → 0,180 m³/gối; D1250 → 0,280; D1500 → 0,400; D2000 → 0,650. Không nhân vào tổng nếu source/workbook hiện hành không có dòng và phạm vi được duyệt.

Ghi chú vật tư cũ nêu 1,25 kg/m² bitum và phuy 200 kg. Chỉ là conversion note cho nguồn đó, không phải consumption coefficient phổ quát, không xác định 1,25 là mỗi lớp hay tổng hai lớp, không tự cộng hao hụt, số phuy, hoặc quantity `kcs`. Nếu job dùng thì phải xác nhận cơ sở m²/lớp, lớp phủ, định mức, quy tắc mua và rounding từ tài liệu hiện hành.

## Lỗi kỹ thuật đã gặp trong hồ sơ cống tròn

| Triệu chứng | Sai giả định / nguyên nhân | Kiểm tra và cách xử lý |
|---|---|---|
| Bảng nguồn có 31 dòng dữ liệu nhưng tiêu đề ghi 28 | Lấy số trên tiêu đề làm số dòng hoặc “sửa” tiêu đề thành số mẫu cũ. Đây là quan sát của một hồ sơ lịch sử, không phải count hiện tại. | Đối chiếu từng dòng, phạm vi và nguồn gốc trong workspace hiện tại; lưu discrepancy, không chép 31/28 thành default. |
| Catalog trống trên hồ sơ PDF scan/ảnh | Nghĩ rằng không có catalog row nghĩa là không có cống/khối lượng. Một PDF scan-only lịch sử không có text tiêu đề phù hợp; catalog chỉ nhận tiêu đề ngắn, không OCR/đo trang. | Với mục tiêu catalog/quantity, nếu đã biết source chỉ là ảnh hoặc không có title text phù hợp thì không gọi `pipe --catalog`, `pipe --scan` hay OCR toàn bộ để dò; báo giới hạn/thiếu source và xin bảng/drawing có thể đọc. `pipe --scan` chỉ dành cho yêu cầu phân loại trang riêng đã được chọn, không tạo kích thước. Empty không phải zero. |
| K2 adjustment khác với tiêu đề `K2>=10` | Dùng chữ ở header thay vì công thức lưu trong bảng. | So đối chiếu công thức `N2>=8`, rule version và job approval; giữ formula-source và không tự chọn ngưỡng. |
| Thể tích hoặc vật liệu đầu cống bị nhân đôi | Nhân `n` lần nữa lên suất thân nhánh hai cửa, hoặc nhân `L`/`n` lên lump đầu/cánh/sân đã tính cho cả hai đầu. | Kiểm tra đơn vị m³/m so với m³ lump, branch precedence, n đã nằm trong suất chưa; cộng đầu/lump đúng một lần. |
| Bảng thêm gioăng cao su dù bản vẽ không ghi | Mượn chi tiết quen thuộc thay vì đọc joint detail. | Kiểm tra callout mối nối; profile cũ ghi vữa C10 và đai C16, không có rubber gasket. Chỉ tính đúng cấu kiện được bản vẽ hiện hành chỉ định. |
| Quantity móng hỗn hợp bị đổi theo suất thân đều | Áp suất toàn thân lên cấu kiện có thiết kế hỗn hợp hoặc số m³ nguồn nhập tay. | Giữ giá trị nguồn, locator và phạm vi; tính lại chỉ khi kỹ sư cung cấp detail/rule tương thích. |
| Số lượng mua bị đưa vào quantity thiết kế | Cộng bù đốt/K2 hoặc gối mua vào khối lượng kết cấu. | Tách cột design quantity, procurement quantity, valuation; không đưa adjustment mua vào `V` hay hồ sơ nghiệm thu. |
| Suất thể tích gối hoặc ghi chú nhựa đặc bị cộng tự động | Dùng ghi chú diễn giải như một cột trong `Chi_Tiet_Cong`; bỏ qua scope/unit. | Chỉ đưa vào bảng khi job có dòng, nguồn, đơn vị và approval tương ứng; không suy `kg`, `phuy` hay m³ từ note. |

## 1. Chuẩn bị nguồn và phạm vi

Trước khi đọc hoặc tính, xác nhận với người phụ trách công việc:

- Workspace/job, lý trình hoặc phạm vi công trình, số tuyến/cửa/ống, cách phân biệt đốt và quy tắc gom các hạng mục.
- Nguồn có thẩm quyền cho từng trường: file phiên bản hiện hành, sheet/cell, trang/vùng bản vẽ hoặc locator khác; giữ cả tên nguồn và nội dung/phiên bản. Không dựa vào tên file làm bằng chứng kích thước.
- Đơn vị ban đầu và chuyển đổi sang mét; đường kính trong `D`, chiều dày thành `t`, chiều dài mỗi ống/đốt `L`, số lượng `count`, hệ số/số cửa, và cách xử lý đầu/cánh/sân, móng/gối, lót, đá, bitum, mối nối hay cấu kiện riêng.
- Ranh giới phạm vi để tránh tính trùng bản gốc, bản trích, nhiều bộ hồ sơ hoặc nhiều nguồn cùng mô tả một công trình.
- Người thật có thẩm quyền xác nhận geometry, scale, số lượng, lựa chọn nguồn và phạm vi. Ghi rõ các mục excluded/unknown và lý do; không biến chúng thành 0.

Nguồn gốc luôn read-only. Catalog/workbook đầu ra phải là file mới trong workspace và không được đặt cạnh PDF nguồn.

## 2. Nhánh A — catalog tiêu đề PDF (một lần)

Catalog chỉ đọc một số ít trang tiêu đề có dòng chữ ngắn phù hợp bộ nhận diện hiện có. Nó có thể lập chỉ mục thông tin được nhận dạng như đường kính, lý trình và số cửa; không OCR, không đo pixel, không đưa ra `m³`, và không xác nhận các trường đó thay người.

Chọn một đích `.xlsx` mới bên trong workspace, khác thư mục PDF nguồn, rồi gọi đúng một lần:

```text
kcs --workspace "workspaces/<job>" pipe --catalog --source "input/<drawing.pdf>" --xlsx "out/<new-catalog.xlsx>"
```

MCP tương đương cũng là một built-in call duy nhất; truyền `root` tường minh vì đây là thao tác không gắn run:

```mcp-example
pipe_catalog(source="input/<drawing.pdf>", xlsx="out/<new-catalog.xlsx>", root="workspaces/<job>")
```

Không lật trang bằng vòng lặp, không gọi catalog lặp lại để dò, không viết script catalog và không vision toàn bộ PDF. Nếu tiêu đề/nguồn không có nội dung phù hợp, báo đúng giới hạn và xin nguồn khác hoặc chỉ dẫn của kỹ sư; không tự dựng danh mục hay thay bằng số đo chưa được duyệt. Kiểm tra workbook mới cùng từng locator/giá trị được nhận dạng trước khi xem xét sử dụng.

## 3. Nhánh B — phân loại trang/preview (không ra số đo)

Chỉ dùng `pipe --scan` khi PDF đã được đăng ký là source của run. `--scan` phân loại các trang và có thể ghi ảnh preview cho trang `image_or_scan`; không suy mét, không OCR kích thước và không xác nhận khối lượng. Chọn workspace rõ ràng khi tạo run; `--source` vẫn là input tương đối với workspace (không phải run-relative), và phải chỉ đúng source đã đăng ký:

```text
kcs --workspace "workspaces/<job>" start --source "input/<drawing.pdf>"
kcs --workspace "workspaces/<job>" pipe --run "<run-id>" --scan --source "input/<registered-drawing.pdf>"
```

MCP public tools tương ứng; `run` là đường dẫn cụ thể trả về từ `start`:

```mcp-example
start(sources=["input/<drawing.pdf>"], root="workspaces/<job>")
pipe_scan(run="<explicit-run-path-returned-by-start>", source="input/<registered-drawing.pdf>")
```

Inventory được lưu dưới `run/culvert/pipe_scan/inventory.json`; preview (nếu có trang ảnh/scan) nằm dưới `run/culvert/pipe_scan/pages/`. Pixels chỉ là bằng chứng để người xem xét; không gắn chúng thành `D`, `t` hay `L` tự động. Nếu preview/nguồn thiếu, mờ, không cùng trang hoặc không có scale đã được xác nhận, dừng và nêu yêu cầu nguồn/bằng chứng tiếp theo.

## 4. Nhánh C — hàng dữ liệu người xác nhận

KCS không tự trích các trường kích thước từ PDF. Người làm hồ sơ lập từng hàng từ nguồn được phép đọc, lưu locator, nêu rõ phạm vi/đơn vị và xin người thật xác nhận trước khi đánh dấu `confirmed: true`. Mỗi hàng cần:

| Trường | Ý nghĩa / kiểm tra trước xác nhận |
|---|---|
| `row_id` | ID duy nhất, chỉ là định danh hàng; không phải path, không có slash/backslash hoặc `..`. |
| `confirmed` | Boolean `true` chỉ khi người có thẩm quyền xác nhận hàng; chuỗi `"true"` không thay cho boolean. |
| `scale` | Ghi nguồn/căn cứ scale đã xác nhận dưới dạng text; core không diễn giải nó thành hệ số. |
| `inner_diameter_m` | Đường kính trong `D`, mét. |
| `wall_thickness_m` | Chiều dày thành `t`, mét. |
| `length_m` | Chiều dài của một ống/đốt, mét; không nhầm với tổng chiều dài toàn tuyến nếu row đại diện nhiều đốt. |
| `count` | Số lượng ống/đốt/cửa đúng với phạm vi hàng; xác nhận đơn vị đếm và không nhân lần nữa ở phần tổng hợp. |

Lưu JSON của hàng trong `--rows` hoặc MCP `pipe_rows` dưới dạng **chuỗi JSON list**, không truyền đường dẫn file. CLI parser kiểm tra cú pháp lệnh, không kiểm định bằng chứng hay tính đúng của hàng:

```text
kcs --workspace "workspaces/<job>" pipe --run "<run-id>" --rows '[{"row_id":"<unique-id>","confirmed":false,"scale":null,"inner_diameter_m":null,"wall_thickness_m":null,"length_m":null,"count":null}]'
```

```mcp-example
pipe_rows(run="<explicit-run-path-returned-by-start>", rows="<JSON list string supplied from the checked job rows>")
```

Core lưu nội dung hàng đã cung cấp vào `run/culvert/pipe_scan/rows.json`; nó không đọc một file được đặt trong `rows`. ID trùng/sai hoặc ID có dạng path khiến thao tác từ chối. Hàng thiếu trường, `confirmed` không phải boolean `true`, thiếu scale, kích thước thiếu/không dương sẽ bị loại khỏi phép tính với lý do; sửa từ nguồn và xác nhận lại, không biến hàng lỗi thành 0. Giữ toàn bộ source locator bên cạnh bảng đối soát của job vì schema hàng tính không thay thế hồ sơ bằng chứng.

## 5. Nhánh D — thể tích thành ống đã xác nhận

Chỉ tính khi `D`, `t`, `L`, `count`, đơn vị/scale và phạm vi đều đã được kiểm tra, xác nhận. Với mỗi hàng, đường kính ngoài `Dngoài = D + 2t`; thể tích thành ống:

```text
V = (π / 4) × ((D + 2t)² − D²) × L × count
```

Dùng duy nhất phép tính Decimal của KCS, không `round()` bằng float, không tự làm tròn lại khác quy tắc báo cáo. `count` nhân đúng một lần; ghi rõ `L` là chiều dài mỗi đốt hay chiều dài đại diện cho cả hàng. Gọi sau khi đã lưu hàng:

```text
kcs --workspace "workspaces/<job>" pipe --run "<run-id>" --volume
```

```mcp-example
pipe_volume(run="<explicit-run-path-returned-by-start>")
```

Kết quả là `run/culvert/pipe_scan/volume.json`, gồm hàng included/excluded và tổng `total_m3`. Nếu không có hàng hợp lệ/confirmed, `total_m3` là `null`, không phải 0. Không nhận `null` hoặc kết quả partial như khối lượng nghiệm thu; xử lý từng lý do loại và xin xác nhận còn thiếu.

## 6. Cấu kiện khác và tổng hợp bàn giao

Vành khăn chỉ gồm vật liệu thành ống theo công thức trên. Tường đầu/cánh, sân, móng, gối, lót, đá, bitum, mối nối, đai, gioăng, thép, vận chuyển và đặt mua không nằm mặc định trong nó. Mỗi cấu kiện cần nguồn kích thước hoặc bảng hệ số được duyệt **cho đúng job**, locator, công thức, đơn vị và phạm vi riêng; thiếu một yếu tố thì để pending/excluded có lý do. Không sao chép suất, quy cách hay giá từ lịch sử khác, kể cả khi một workbook cũ có công thức/giá trị nhập tay.

Workbook tổng hợp mới nên liên kết từng dòng chi tiết tới source + sheet/cell/page/row, công thức, đơn vị, số đếm, trạng thái confirmed và phạm vi. Giữ đơn vị/vật liệu riêng; không cộng các đại lượng khác đơn vị hoặc cộng cả dòng cha và các dòng thành phần trùng phạm vi. Tách quantity khỏi valuation; chỉ dùng giá/hệ số/làm tròn có nguồn hợp đồng/định mức đã duyệt, không mặc định giá thiếu là 0. Với XLSM tuân theo quy trình Excel COM riêng; không lưu template nguồn bằng Excel MCP/openpyxl.

## 7. Điều kiện dừng và checklist

Dừng trước khi phát hành số nếu workspace/run không rõ, nguồn không khớp/không đọc được, thiếu locator/scale/unit/D/t/L/count, có phạm vi hoặc hàng trùng chưa giải, catalog không có tiêu đề phù hợp, run bị khóa, file đích đã tồn tại, hàng chưa được người thật xác nhận, `total_m3` là `null`, hoặc không có căn cứ được duyệt cho cấu kiện/hệ số. Nêu nguồn/giá trị cụ thể cần người dùng cung cấp; không tự vision toàn PDF, tự chọn kích thước gần nhất hay tự duyệt.

- [ ] Đúng workspace, công trình/phạm vi và source version; nguồn vẫn read-only.
- [ ] Catalog (nếu dùng) gọi một lần, output `.xlsx` mới nằm trong workspace và không cạnh PDF; không trình bày catalog như m³.
- [ ] Scan/preview (nếu dùng) chỉ phân loại trang; không diễn thành kích thước/scale đã xác nhận.
- [ ] Mỗi hàng có locator, đơn vị, chiều dài từng ống/đốt, count và trạng thái xác nhận.
- [ ] Included/excluded, ID trùng/sai, hàng thiếu và `null` tổng đã được xử lý hoặc ghi unresolved.
- [ ] Vành khăn và cấu kiện khác tách riêng; số nhân count một lần; công thức/đơn vị/rounding truy vết được.
- [ ] Workbook/output là bản mới; chưa có approval nào được giả định hoặc tự tạo.
