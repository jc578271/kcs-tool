# Cống hộp và Hầm chui dân sinh (HCDS)

Dùng cho hai loại công trình này khi tổng hợp khối lượng hoặc giá trị. Cống hộp và HCDS có danh tính, nguồn, phạm vi cấu kiện và reconciliation riêng; chỉ ghép ở bảng tổng hợp sau khi đã kiểm tra phạm vi chồng lấn. Không dùng tên nhà thầu, hợp đồng, giá, thuế, số liệu hay layout của một job khác làm mặc định dùng chung.

## Cấu tạo và phạm vi vật liệu

Với cống hộp, đọc thiết kế từng cấu kiện thay vì gán một volume chung cho cả kết cấu: bản đáy, bản nóc, tường biên, tường ngăn giữa các khoang, haunch/gờ tăng cứng nếu có, đầu/cánh/sân ở các đầu, móng, bê tông lót, drainage/đệm, và cốt thép. Ghi riêng grade (ví dụ C30/C25/C16/C8 chỉ khi nguồn job chỉ định), đơn vị, vị trí, chiều dài/phạm vi và source locator. Hai grade cùng là bê tông vẫn là hai dòng quantity khác nhau.

HCDS có thể gồm bê tông, cốt thép và các cấu kiện/mối nối cùng vật liệu riêng; hãy đối soát cả ba nhóm nếu hồ sơ hiện hành thể hiện chúng. Không suy rằng một workbook cống hộp xác lập cấu tạo, tiết diện, grade, chiều dài, topology mối nối, bảng cắt thép, sheet pattern hay quy tắc trừ cho mọi HCDS. Mỗi structure identity và phạm vi cấu kiện phải được xác nhận riêng từ bản vẽ/schedule của chính HCDS.

## Công thức hình học có giả thiết rõ

Các công thức sau là quan hệ hình học kiểm tra được, không phải số liệu thiết kế hay engine khối lượng mới. Dùng mét cho mọi kích thước. Chỉ áp dụng cho thân lăng trụ nhiều khoang **hình chữ nhật, tiết diện không đổi, đầu cắt vuông góc, tường/bản có bề dày đều**; haunch, skew, chuyển tiếp, hốc, khe, lỗ mở và phần đầu chưa bao gồm.

Gọi `n` là số khoang; `b` là bề rộng thông thủy một khoang; `h` là chiều cao thông thủy; `t_w` là bề dày tường biên; `t_i` là bề dày mỗi tường ngăn; `t_b` là bề dày bản đáy; `t_r` là bề dày bản nóc; `L` là chiều dài thân. Bề rộng ngoài:

```text
B_out = n × b + 2 × t_w + (n − 1) × t_i
V_bottom = B_out × t_b × L
V_roof   = B_out × t_r × L
V_walls  = (2 × t_w + (n − 1) × t_i) × h × L
V_body   = V_bottom + V_roof + V_walls
```

Với cùng các giả thiết, có thể kiểm tra tương đương bằng gross-minus-void:

```text
V_body = (B_out × (t_b + h + t_r) − n × b × h) × L
```

Hai cách phải khớp trước khi cộng thêm cấu kiện ngoài thân. Không tính haunch/fillet nếu bản vẽ không chỉ định; nếu có, đo hình học theo chi tiết và cộng thành dòng riêng. Kiểm soát giao tuyến bản/tường để mỗi thể tích chỉ tính một lần; không cộng cả `gross-minus-void` lẫn các thành phần `V_bottom/V_roof/V_walls`.

Với đầu/cánh dạng tường có bề dày không đổi `t`, chiều dài theo phương đo `l`, và chiều cao biến tuyến tính từ `h1` tới `h2`, volume hình học tham khảo là `V = t × l × (h1 + h2) / 2`. Chỉ đúng khi tiết diện tam giác/trapezoid này trùng bản vẽ và không có thay đổi bề dày/độ xiên; shape khác cần lấy section/solid measurement có locator. Bản móng/lót/đệm hình hộp có thể kiểm tra bằng `V = B × L × thickness`; end pads, rãnh thoát nước và phần bù là cấu kiện riêng nếu hồ sơ có.

Với đá dăm/đệm, giữ riêng diện tích mặt bằng, chiều dày và thể tích; không dùng concrete rate. Công thức thép tổng quát vẫn chỉ lấy từ bending schedule/approved bar list. Hooks, laps, couplers, wastage, stock lengths, cutting loss hay mua thép không suy từ đường kính hoặc concrete volume; cần schedule/rule và scope hợp đồng được duyệt. Không chuyển grade/unit hoặc cộng m³ với kg/tấn.

## Bê tông: cấu kiện và hai đợt đổ

Một workbook tham khảo cống hộp chia thân theo **đoạn giữa/thân chính** và **đoạn đầu**; đây là profile quan sát được, không phải cấu tạo mặc định của mọi cống hộp/HCDS. Trên bản vẽ được duyệt, tách các component không giao thể tích:

- **Đợt 1:** bản đáy + phần tường từ mặt trên bản đáy đến hết phần vát đáy + thể tích phần vát đáy; phân hoạch tường/vát thành các khối không chồng lấn.
- **Đợt 2:** bản nóc + phần tường còn lại từ ranh giới đã phân hoạch đến bản nóc + phần vát nóc/haunch trên; không lặp thể tích đã tính ở đợt 1.
- **Đoạn đầu:** thêm chân khay/tường đầu theo đúng bản vẽ.
- Đầu/cánh, sân, bê tông lót và móng/đệm là bucket riêng; không gộp vào thân hay bê tông kết cấu nếu grade/phạm vi khác.

Với mỗi component `j`, tính `V_j` từ hình học đúng mặt cắt và chiều dài đã đo; chỉ áp dụng công thức thân lăng trụ ở trên khi component đó thỏa giả thiết. Có thể kiểm tra riêng các hình cơ bản nếu bản vẽ xác nhận đúng shape:

```text
Haunch tam giác dạng lăng trụ vuông góc: V = n_haunch × (a × b / 2) × L
Chân khay hình thang dạng lăng trụ: A = (b_top + b_bottom) × height / 2; V = A × length
Tường chữ nhật trong một đợt: V = L × Σ(thickness_j × stage_height_j)
```

Mọi kích thước/chiều dài tính bằng mét; shape phải đều theo chiều lăng trụ và có nguồn geometry rõ. Công thức tường chỉ đúng khi các hình chữ nhật thuộc phần đó không giao nhau; phải chia ranh giới với haunch để union/partition thể tích không chồng lấn và không bỏ phần giao tuyến. Mỗi component được nhân count đúng một lần. Trong workbook tham khảo, một trường lưu thể tích **một component** (có dòng nhập tĩnh), trường kế tiếp là số lượng, và tổng khối lượng là `V_component × count`. Đây là cách trình bày nguồn, không bảo đảm mọi hàng là công thức hay thể tích đã sinh từ shape equations ở trên.

Báo cáo theo bucket:

```text
Pour_1 = Σ(V_j × count_j for components in pour 1)
Pour_2 = Σ(V_j × count_j for components in pour 2)
Actual_total = Σ(approved component totals, each included once)
Design_total = approved one-component design volume × confirmed component count
Delta = Actual_total − Design_total
Ratio = Delta / Design_total, only when Design_total ≠ 0
```

Đối chiếu theo segment type/đợt đổ và giữ số lẻ trung gian theo công thức nguồn; ghi rõ bước làm tròn và phân biệt kết quả công thức với số hiển thị. Nếu design bằng 0, ratio là undefined/pending, không tự gán 0. Tổng phụ có thể dùng `SUBTOTAL(9, detail_range)`. Nếu tổng lớn cũng quét cả detail lẫn các subtotal lồng bên trong, `SUBTOTAL` loại các subtotal lồng để tránh cộng đôi; filtered rows bị loại. `SUBTOTAL(9,...)` vẫn tính hàng bị ẩn thủ công, còn `SUBTOTAL(109,...)` loại cả hàng ẩn thủ công. Không thay bằng `SUM` trên cùng vùng detail + nested subtotal.

## Thép: số thanh, chiều dài và khối lượng

Mỗi dòng schedule cần giữ component/position, bar mark, nhãn đường kính, số lượng thanh `N`, chiều dài cắt `cut_length_mm`, đường kính số `d` và hệ số lặp component `M`; ánh xạ các trường sang workbook của job phải được xác nhận. Công thức lượng tổng quát là:

```text
total_length_m = cut_length_mm × N × M / 1000
Total_length_d (m) = SUMIFS(total_length_m, diameter, d)
Mass_kg_d = Total_length_d × approved_kg_per_m(d)
Mass_t_d = Mass_kg_d / 1000
```

Không khử trùng thanh chỉ bằng bar mark lặp lại: khóa đối chiếu phải gồm structure + segment + component/position + bar mark + drawing version/locator. Thanh cánh trái/phải là cấu kiện riêng, không phải duplicate chỉ vì mark giống nhau.

Khối lượng đơn vị dưới đây là **bảng tra tham khảo có điều kiện** (đường kính mm → kg/m), không thay bảng tiêu chuẩn/schedule được duyệt của job:

| Ø mm | kg/m | Ø mm | kg/m | Ø mm | kg/m |
|---:|---:|---:|---:|---:|---:|
| 6 | 0.222 | 8 | 0.395 | 10 | 0.617 |
| 12 | 0.888 | 14 | 1.21 | 16 | 1.58 |
| 18 | 2.00 | 20 | 2.47 | 22 | 2.98 |
| 25 | 3.85 | 28 | 4.83 | 30 | 5.55 |
| 32 | 6.31 | 36 | 7.99 | — | — |

Một nguồn dùng tra khớp đường kính chính xác (`VLOOKUP` exact match). Không tự nội suy đường kính hoặc lấy chuỗi nhãn làm số nếu parse không chắc. Parser kiểu `RIGHT(label,2)*1` hoặc `MID(label,2,5)*1` chỉ là mẹo của nguồn cụ thể; phải kiểm tra định dạng nhãn đường kính thật, không lấy mã thanh như S1/H1 làm đường kính. Kiểm tra mọi đường kính có trong detail đều được phủ bởi nhóm tổng hợp và bảng tra.

Nguồn tham khảo còn có cột quy đổi cây thương phẩm `IF(d>=10,ROUNDUP(total_length/11.7,0),"")`, và hai cách điều chỉnh khối lượng theo đường kính: `ROUND(kg/1000*1.1,2)` hoặc không làm tròn `kg/1000*1.1`; tổng cuối được tính `ROUND(SUM(kg)/1000*1.1,2)`. Chiều dài 11.7 m và hệ số 1.1 là **tham số quan sát được**, không phải hao hụt/cấu hình mua hàng mặc định. Tổng đã làm tròn từng đường kính không nhất thiết bằng tổng làm tròn một lần từ kg thô. Stock ceiling chỉ ước số cây theo chiều dài giả định, không phải tối ưu cắt; chiều dài đặt, kerf, móc, nối chồng và hao hụt cần rule riêng được duyệt. Danh sách thép BVTC là đối chiếu riêng, không tự cộng thêm vào bảng thép thi công.

## Mối nối: thân-thân và thân-cánh

Tách topology thành hai họ **thân-thân** và **thân-cánh**. Lấy `N_body` và `N_wing` từ layout mối nối được xác nhận; không mặc định số mối nối bằng số đốt trừ một vì tường giữa, đầu và cánh làm thay đổi topology. Với từng vật liệu `m`:

```text
q_total(m) = q_one_body(m) × N_body + q_one_wing(m) × N_wing
```

Giữ bảy bucket vật liệu và đơn vị riêng trong profile tham khảo:

| Nhóm vật liệu | Đơn vị lượng gốc `q_total` | Đơn vị/công thức báo cáo hoặc đặt mua trong profile |
|---|---|---|
| Thép xoắn D8 | kg | Giữ kg; không tự đổi sang cây/thanh. |
| Thép mạ kẽm D25 | m | Báo m thô; `N_stock_6m = ROUNDUP(q_total_m / 6, 0)` chỉ khi profile đặt thanh 6 m được xác nhận. |
| Ống mạ kẽm D42.2/38.2 | m | Báo m thô; cùng công thức quy đổi thanh 6 m có điều kiện như trên. |
| Nắp D48.2/44.2 | cái theo nhãn nguồn | Hệ số một mối nối đang có số lẻ; cần xác minh căn cứ trước khi coi là số cái hoặc làm tròn. |
| Waterstop W200 | m | Giữ m; không giả định profile HCDS nào cũng dùng W200. |
| Bitum chèn hộp chốt | lít | Giữ lít; không đồng nhất với lớp phủ bitum kg/m² hoặc toàn bộ thể tích khe. |
| Cao su đàn hồi dày 20 mm | tấm theo khổ được chỉ định, có thể là phân số | Giữ số tấm theo nguồn; m² phải được đổi sang tấm có căn cứ, không tự ceil khi chưa chốt khổ và sơ đồ cắt. |

Đường kính, thanh/ống 6 m, W200, độ dày và khổ tấm chỉ là profile nguồn tùy chọn, không phải mặc định HCDS. Trong nguồn, `SUMIF(material_names, selected_material, reported_quantities)` chỉ lọc theo **tên vật liệu**, không có điều kiện đơn vị. Trước khi dùng tổng phải kiểm tra mỗi tên ánh xạ tới đúng một đơn vị/phạm vi; cùng tên nhưng khác đơn vị thì cần tách nhóm, không tin rằng công thức đã tự xử lý. Với dòng không quy đổi stock, lượng cột báo cáo giữ nguyên từ lượng gốc (`L = K`). Không cộng chồng source detail và summary thêm lần nữa.

Khổ cao su cần chốt: nhãn tấm `1.2 × 2.4 m` không khớp ghi chú `1.22 × 2.44 m`. Xác nhận kích thước mua thực và sơ đồ cắt trước quy đổi; không tự ceil số tấm. Tương tự, số lẻ của hệ số nắp trên mỗi mối nối cần căn cứ chi tiết/cách phân bổ, không làm tròn thành cái hoặc bù số âm thầm. Không cộng thép xoắn/chi tiết mối nối lần nữa vào structural steel nếu đã nằm trong bar schedule; bitum chèn khe tính lít, không đồng nhất với lớp phủ bitum theo kg/m².

Nguồn tham khảo có các công thức phụ sau, chỉ được dùng khi bản vẽ/layout xác nhận đúng kích thước và cách đặt. `B` là bề rộng mối nối, `H` là chiều cao mối nối, `t` là bề dày thành, `c` là khoảng trừ ở mỗi đầu theo chi tiết, `s` là bước bố trí; mọi kích thước tính bằng mét. `n_h` và `n_v` là số vị trí theo hai phương; `P_body`/`P_wing` là chiều dài đường đi băng cản nước của hai họ nối trong profile này. `c=0.025 m` và `s=0.25 m` chỉ là tham số tham khảo có điều kiện. Hệ số `3n_v` thuộc cấu tạo nguồn có nối tường giữa, không tự áp sang một khoang hoặc HCDS khác:

```text
n_h = ROUND(((B − t) − 2c) / s + 1, 0)
n_v = ROUND(((H − t) − 2c) / s, 0)
body dowels      = 2n_h + 3n_v
body-wing dowels = n_h + 2n_v
P_body = 2(B − t) + 2(H − t)
P_wing = (B − t) + 2(H − t)
```

Giữ đúng `ROUND` của nguồn; không tự đổi sang `ROUNDUP` cho bước thanh. Hệ số vật liệu theo từng loại trong bảng chính được nhập riêng và không tự động liên kết với helper hình học trên, nên không được coi mọi `q_one_*` đã suy ra từ các công thức đó. Chỉ dùng quan hệ chiều dài/thể tích/diện tích tổng quát (ví dụ tổng chiều dài thanh × khối lượng/mét; chiều dài waterstop theo perimeter; `bitumen_litre = 1000 × volume_m3`; diện tích cao su/chia diện tích tấm) sau khi có hình học, layout và quy tắc chuyển đổi/đặt mua được duyệt. Không phát sinh coefficient còn thiếu.

## Lỗi công thức và đối soát vật liệu đã quan sát

Các trường hợp dưới đây là quan sát trên **một workbook tham khảo cống hộp**; chúng là checklist chẩn đoán, không phải khẳng định về mọi workbook cống hộp hoặc mọi HCDS.

| Triệu chứng | Sai giả định / nguyên nhân | Kiểm tra và cách xử lý |
|---|---|---|
| Ô số mối nối tự tham chiếu chính nó; tổng khe không liên kết tới số lượng topology ở nơi khác. Excel read mode hiện ô trống/0. | Coi giá trị hiển thị/cache trống như số 0 đã tính đúng, hoặc nhãn/một bảng count riêng là đủ chứng minh công thức nối đúng. | So raw formula/reference chain và `<v>` cache; cache rỗng không chứng minh zero. Không nhận quantity; cần chủ hồ sơ sửa/cung cấp nguồn công thức được duyệt và xác nhận count theo layout. |
| Một dòng bê tông lưu số tĩnh 8.85; các operand 11.8 × 0.35 × 3.2 cho phép nhân thử ra 13.216 m³, còn ghi chú cùng vùng nêu 0.60 và 9.20. Dòng khác giữ hardcoded 0 dù có kích thước/ghi chú. | Coi nhãn nguồn “Khớp100%BVTC” là kiểm tra độc lập, chọn một operand theo suy đoán, hoặc tin ô không rỗng/hardcoded. | Đây là dấu hiệu cần tra mapping/scope/grade và công thức gốc; phép nhân không tự xác định operand đúng. Phân biệt static, formula, cached value, displayed rounding; giữ mismatch/0 pending, không tự ghi đè. |
| Main steel summary và một range phụ SUMIFS quét tới cuối hàng khác nhau; phần đuôi đang trống. | Từ lệch range kết luận ngay có dòng thép bị thiếu, hoặc cộng bảng BVTC vào bảng thi công. | Xác định active detail boundary, so công thức và dòng có dữ liệu. Range lệch là maintenance risk, chưa đủ chứng minh ảnh hưởng total; reconciliation BVTC là view riêng. |
| Một số ô công thức đã chọn có cache `<v>` rỗng; workbook yêu cầu full calculation khi mở nhưng không có cài đặt iterate rõ ràng. | Coi cache của các ô đã xem là cache rỗng trên toàn workbook, hoặc xem cấu hình tính lại là bằng chứng đã recalculate/verified. | Chỉ mô tả trạng thái các ô đã kiểm tra; raw `<v>` rỗng không chứng minh quantity bằng 0 hay đã tính lại. Ghi formula/cache riêng; chỉ recalculate workbook output theo phê duyệt/host gate. Không tự sửa liên kết hoặc phát hành quantity. |
| Tổng bê tông và FS không khớp trực tiếp. | Cho rằng hai bảng đang cùng scope/component set. | Một workbook tham khảo có FS gồm sân và cánh trái/phải trong khi bảng bê tông là thân; lập mapping bucket/scope trước khi so sánh, không kết luận thiếu/sai chỉ từ chênh tổng. |

## Workbook views và valuation

Có thể tổ chức workbook mới thành bốn **view có thể tùy chỉnh** theo yêu cầu job: (1) tóm tắt theo cấu kiện/công trình, (2) ma trận công trình × grade/material, (3) chi tiết dòng công việc với scope, unit, source locator, operands/formula và rate identity, (4) bảng rate/định mức đã phê duyệt. Đây là cấu trúc thông tin tham khảo, không phải tên sheet/cell/layout toàn cục.

Với mỗi dòng valuation: `Amount_i = Approved_quantity_i × Approved_unit_rate_i`; subtotal/tổng là `SUM` của dòng detail được chọn theo phạm vi; tax/withholding/rounding là dòng/quy tắc riêng theo căn cứ hợp đồng hiện tại. Không gõ cứng tổng hoặc KPI. Quantity correctness không chứng minh rate, bên ký, tax basis hay labor/material inclusion.

## Lỗi hồ sơ thường gặp — triệu chứng, nguyên nhân và kiểm tra

| Triệu chứng | Sai giả định / nguyên nhân | Kiểm tra và cách xử lý |
|---|---|---|
| Một cấu kiện xuất hiện hai lần | Workbook trích xuất là bản con/copy của source workbook nhưng được tính như nguồn độc lập. | So hash/provenance, locator, source version và phạm vi; chỉ tính một dòng quantity cho cùng scope, giữ mối quan hệ bản gốc–bản trích trong audit. |
| Một danh mục hợp đồng lấn lên dữ liệu nghiệm thu | Lấy danh sách trong contract appendix làm chứng cứ để override sheet/structure bị ẩn trong workbook. | Tách contract scope khỏi quantity evidence; người có thẩm quyền chọn sheet/page theo job. Hidden/missing là excluded/unknown có lý do, không phải quantity 0 và cũng không tự được bổ sung từ danh mục khác. |
| Sheet ẩn được ghi quantity 0 hoặc bị âm thầm coi là ngoài scope | Visible-only bị xem như quy luật kỹ thuật/toàn dự án. | Ghi visibility và scope decision thực tế của job; nếu chưa xác định, giữ pending, không báo zero. |
| Bên thuê khoán/đơn vị ký hoặc phân bổ vật tư sai | Tên tổ chức/person được sao chép từ báo cáo cũ; bên cấp thép bị nhầm là bên nhận toàn bộ labor hoặc ngược lại. | Đối chiếu hợp đồng/job evidence mới; phân biệt bên cấp vật tư, bên thi công, labor inclusion và valuation từng dòng. Không copy danh tính từ hồ sơ lịch sử. |
| Thành tiền/tổng/KPI không khớp detail | Tổng hoặc số KPI được gõ tay, hoặc rate/scope đổi nhưng tổng không theo công thức. | Tính từ approved quantity × approved rate; trace công thức tới detail; so sánh cached/display với formula và ghi chênh lệch. |
| Tiêu đề “sau VAT” nhưng không có căn cứ tính thuế | Số đã làm tròn/đổi nhãn bị hiểu là tax-included total. | Xác minh tax base, rate, thời điểm, rule làm tròn và hợp đồng; nếu chỉ là rounding hoặc chưa rõ, đặt nhãn đúng và không tự suy thuế. |
| Tổng thép/đá/bê tông được cộng chung | Bỏ qua unit hoặc grade/component. | Giữ bucket riêng theo grade/unit; chỉ chuyển đổi khi có nguồn/rule được duyệt và ghi phép đổi. |
| Cống hộp và HCDS chồng quantity | Cùng nằm trong workbook/appendix nên structure identity bị nhập làm một. | Reconcile theo structure ID + station/scope + component/source; người phụ trách giải quyết overlap trước tổng hợp. |

## 1. Chuẩn bị đầu vào chung

Trước khi đọc workbook, lập danh sách cho đúng workspace:

- Công trình/loại cấu kiện, tuyến/lý trình hoặc phạm vi, kỳ hồ sơ và nguồn phiên bản được phép dùng.
- Danh sách workbook/bản vẽ/phụ lục hợp đồng và nguồn phái sinh; hash/phiên bản nếu workspace quản lý; tên sheet, trạng thái hiển/ẩn và trang/cell locator.
- Quy tắc chọn sheet/trang, kể cả visible-only nếu người phụ trách xác nhận đó là phạm vi của job. Không tự áp visible-only cho mọi job và không tự đưa mọi sheet hiển thị vào phạm vi.
- Vật liệu/grade, thành phần, quantity, đơn vị, quy tắc khấu trừ/làm tròn và định nghĩa phạm vi từng dòng theo tài liệu được duyệt.
- Nguồn hợp đồng/đơn giá/thuế riêng nếu có định giá; người phê duyệt quantity và người phê duyệt valuation là các quyết định cần bằng chứng thực tế, không điền tên thay họ.
- Vị trí đặt workbook bàn giao mới trong workspace; tên file, cấu trúc sheet, ô, vùng in và quy tắc trình bày lấy từ yêu cầu/mẫu đã duyệt của chính job.

Giữ mọi file nguồn read-only. Tạo output mới; nếu đường dẫn đích đã tồn tại thì dừng và hỏi cách đặt đích khác, không ghi đè.

## 2. Cống hộp — quy trình đối soát riêng

1. **Chọn nguồn:** xác nhận từng workbook/bản vẽ thuộc cống hộp và đúng phiên bản; tìm bản trích/copy và ghi mối quan hệ với nguồn gốc để tránh cộng lại cùng một dòng.
2. **Đọc workbook có kiểm soát:** kiểm tra metadata/thông tin workbook trước; sau đó chỉ đọc các sheet/cell được phép theo scope đã xác nhận. Chọn chức năng đang thực sự expose trong Excel MCP và kiểm tra schema/arguments hiện tại. Không giả định tên tool hoặc signature của một server/máy khác. Nếu không có khả năng metadata/đọc, dừng theo nhánh thiếu tool ở `GEMINI.md`.
3. **Ghi locator và trạng thái:** mỗi hàng chép/đọc cần file, phiên bản/hash nếu có, sheet, cell/range hoặc drawing/page, nội dung gốc, công thức/cached value khi liên quan, trạng thái sheet và lý do include/exclude/unknown. Không lấy tên workbook làm bằng chứng.
4. **Gắn cấu kiện và phạm vi:** xác định đúng công trình, loại cấu kiện, grade/vật liệu, quantity, đơn vị, phần giao nhau với bảng khác và quy tắc phạm vi từ hồ sơ được duyệt. Không suy một ô trống thành 0 hay lấy ô gần đó.
5. **Khử trùng và reconcile:** đối chiếu dòng trùng về cùng locator/source; giữ cả bản gốc và trích xuất trong audit, nhưng chỉ tính một lần khi cùng phạm vi. Tách các grade/vật liệu/đơn vị; ghi chênh lệch, công thức chưa rõ, giá trị cache thiếu, sheet ẩn hoặc nguồn mâu thuẫn thành pending.
6. **Duyệt và xuất:** người phụ trách duyệt danh sách dòng, phạm vi và mọi xử lý ngoại lệ. Tạo workbook mới theo mẫu đã duyệt, liên kết từng chi tiết tới nguồn/công thức và tạo subtotal/tổng bằng công thức thay vì gõ cứng. Không phát hành tổng khi còn dòng ảnh hưởng chưa giải quyết.

Không có CLI `kcs` riêng cho bóc/tổng hợp cống hộp trong workflow này. Không đổi tên lệnh cống tròn hoặc các thao tác `kcs culvert` khác thành lệnh cống hộp; dùng chúng chỉ khi đúng tác vụ và đúng hợp đồng tool hiện có.

## 3. HCDS — quy trình đối soát riêng

1. Chọn danh sách nguồn HCDS, phiên bản, phạm vi lý trình/công trình và các schedule/drawing được phép; ghi nguồn gốc của bản trích từ workbook/bản vẽ khác.
2. Đọc metadata rồi đúng sheet/cell/trang được chọn bằng khả năng đang expose của host. Trước khi gọi, xem schema thực tế; không dựa vào tên tool cũ hay đoán cú pháp. Nếu công cụ thiếu/không đọc được cấu trúc cần thiết, dừng, nêu tên server/tool/capability còn thiếu và chờ người dùng kiểm tra cấu hình AGY CLI.
3. Với mỗi dòng HCDS, lưu locator cụ thể và xác định công trình, cấu kiện, grade/vật liệu, quantity, đơn vị, trạng thái nguồn/công thức và phạm vi. Dòng thiếu nguồn/locator hoặc không phân biệt được hai công trình thì giữ unknown, không gán 0.
4. So sánh các schedule/worksheet/bản trích với nguồn gốc, giữ khác biệt và lý do include/exclude. Khử trùng theo định danh cấu kiện + nguồn/phạm vi, không chỉ so tên mô tả.
5. Kiểm tra giao nhau với cống hộp riêng. HCDS không được cộng lại như cống hộp chỉ vì cùng nằm trong một workbook hoặc cùng grade; unresolved overlap phải được người phụ trách giải quyết.
6. Người có thẩm quyền xác nhận quantity và phạm vi trước khi tạo output mới. Mọi chi tiết, subtotal, total trong workbook phải liên kết tới dòng nguồn/công thức và giữ riêng đơn vị/vật liệu.

## 4. Lựa chọn sheet/trang, giá trị và valuation

Sheet hiển thị/ẩn, page range, visible-only, formula-vs-value và scope là lựa chọn chứng cứ của job. Ghi rõ những gì được xem, bị loại hoặc chưa đọc cùng căn cứ; sheet ẩn hoặc thiếu nguồn là `excluded`/`unknown` có giải thích, không phải quantity 0. Không mặc định đọc toàn bộ workbook hoặc chỉ đọc visible cho mọi bộ hồ sơ.

Tách ba lớp: dữ liệu quantity gốc, quantity đã reconcile/duyệt, và valuation. Đơn giá, hợp đồng, thuế, cơ sở tính, đơn vị, mode/precision làm tròn, layout và người duyệt phải có nguồn hiện hành của workspace với locator. Giá thiếu là pending/unknown, không phải giá 0. Công thức thành tiền và tổng liên kết tới detail/rate đã duyệt; không gõ một số tổng từ tính tay. Báo riêng mọi khác biệt đơn vị, giá chưa có, phạm vi chồng lấn và quy tắc làm tròn chưa chốt.

Nếu workbook cần `.xlsm`, không dùng Excel MCP/openpyxl để lưu. Chỉ sau khi có phê duyệt riêng mới byte-copy template sang output mới, thao tác bằng Excel COM theo quy trình được phép, bảo toàn macro/formula/ActiveX/print areas, rồi kiểm tra cell diff, cấu trúc/fingerprint và audit. Hướng dẫn này không cấp quyền mở Excel/AutoCAD hoặc sửa hồ sơ nguồn.

## 5. Dừng và bàn giao

Dừng trước khi phát hành nếu thiếu workspace/nguồn/locator/đơn vị, version/sheet scope chưa rõ, bản trích trùng chưa đối chiếu, công trình hoặc cấu kiện giao nhau, formula/cache mơ hồ, quantity không cân, đơn giá/thuế chưa có căn cứ, thiếu công cụ đọc cần thiết, output có nguy cơ ghi đè hoặc chưa có người thật duyệt. Nêu chính xác file/sheet/cell hoặc quyết định còn thiếu và người cần xác nhận.

Checklist:

- [ ] Cống hộp và HCDS có danh sách nguồn, scope và bảng reconciliation tách riêng.
- [ ] Mỗi quantity có source + sheet/cell/page locator, đơn vị, grade/cấu kiện và trạng thái xác nhận.
- [ ] Sheet visibility/page range được kiểm tra và ghi theo lựa chọn đã duyệt; không suy ẩn/thiếu thành 0.
- [ ] Bản trích/copy/dòng overlap được truy về nguồn; không cộng đúp giữa cống hộp và HCDS.
- [ ] Quantity tách khỏi giá trị; rate/thuế/làm tròn có nguồn hiện hành, không có giá mặc định.
- [ ] Chi tiết, công thức và tổng liên kết; workbook deliverable là file mới, không sửa nguồn/approved book.
- [ ] Unresolved và duyệt người thật được liệt kê, không tạo danh tính/chấp thuận thay người.
