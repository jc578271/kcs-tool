# Cống tròn — đọc được gì thì suy được gì

Phạm vi: gói EC03, cao tốc Đồng Đăng – Trà Lĩnh, quyển II.5. Nguồn số: `templates/cong_tron/boc_tach_dat_hang_cong_tron.xlsx`, sheet `Chi_Tiet_Cong` (công thức đang dùng) và `Dien_Giai_Cong_Thuc` (diễn giải). 31 dòng cống (dòng 6–36). Tiêu đề sheet vẫn ghi 28 — đừng “sửa” thành 28.

Đây không phải lệnh tính của `kcs`. `kcs pipe --volume` chỉ tính bê tông thành ống (vành khăn) sau khi người xác nhận từng dòng. File này không thay lệnh đó và không bịa m³ khi thiếu số đọc được.

Bản PDF `II.5 … (thẩm định).pdf` là 233 trang ảnh, không lớp chữ, không nét trên trang mẫu. Đừng vision cả file, đừng `pipe --scan`, đừng `pipe --catalog` trên file đó (catalog chỉ thấy tờ tiêu đề ≤ 12 từ dạng `CỐNG TRÒN … D…M KM…`, và file này không có tờ đó). Catalog ra đường kính / lý trình / số cửa, không ra m³.

## Cấu tạo một cống

- Ống BTCT đúc sẵn, mỗi đốt dài 1,0 m (cột quy cách sheet `Tuyen_Chinh`). D_ngoài = D + 2t.
- Hai đầu: tường đầu, tường cánh, sân. Thượng lưu và hạ lưu.
- Thân, đắp cao: móng BTXM C16 đổ tại chỗ, ôm ống. Đắp thấp: gối đúc sẵn BTCT C20, loại K1 (tại mối nối) và K2 (giữa đốt).
- Dưới móng: bê tông lót C10, dưới nữa đá dăm đệm dày 10 cm. Siêu cao D750: không móng C16 thân, đặt trên đá dăm.
- Ngoài ống: bitum 2 lớp. Mối nối theo BVTC: khe nối nhét vữa xi măng C10 và đai móng BTXM C16 ôm mối nối (không có gioăng cao su trong BVTC). Mối nối vữa không nằm trong các cột tính của `Chi_Tiet_Cong` — không suy ra m³ vữa.

## Phải đọc được, không được suy

Lý trình, tuyến (`Tuyến chính` | `Đường gom` | `Siêu cao`), số cửa, D (m), t (m), L (m).

Số đốt thiết kế và số gối K1, K2 là số đếm. Trên sheet chúng là số gõ tay. Không có công thức từ số đốt ra số K1/K2. Cống móng C16 toàn thân có K1 = 0 và K2 = 0 dù có hàng chục đốt. Thiếu số đốt hoặc thiếu kiểu móng thì dừng, ghi thiếu, không điền 0 cho có.

Quan sát trên 31 dòng (không phải công thức Excel): số đốt thiết kế = floor(L) × số cửa. Chỉ dùng khi bản vẽ/text không ghi số đốt. Nếu text đã ghi số đốt, lấy số đó.

## Suy được sau khi có các số trên

Gọi Nđ = số đốt thiết kế, N1 = số K1, N2 = số K2 thiết kế, n = số cửa.

- Bù đốt khi L ≥ 50 m: trừ n đốt, không thì 0. Công thức sheet: `IF(L>=50, -n, 0)`. Đốt đặt mua = Nđ + bù.
- Bù K2 theo số K2 thiết kế, không theo L: N2 ≥ 20 thì −2, N2 ≥ 8 thì −1, không thì 0. `IF(N2>=20,-2,IF(N2>=8,-1,0))`. Tiêu đề cột ghi `K2>=10` — sai so với công thức. Dùng công thức.
- K2 đặt mua = N2 + bù. Tổng gối đặt mua = N1 + K2 đặt mua.
- Mối nối cống: Không tính gioăng cao su (BVTC không quy định gioăng cao su; mối nối sử dụng vữa xi măng C10 chèn khe và đai bê tông C16).
- Nếu ô m³ trên sheet đã là số gõ tay (cống móng hỗn hợp), giữ số đó, không đè bằng suất.

Vành khăn thành ống, chỉ khi đã có D, t, L và đã xác nhận (đây là công thức `kcs` / diễn giải, làm tròn 3 chữ số ở sheet diễn giải):

V = (π/4) × ((D+2t)² − D²) × L_đốt

π của Excel là PI(). Suất tiết diện trong diễn giải, m²/m: D750 t8 → 0,2086; D1000 t12 → 0,4222; D1250 t12 → 0,5165; D1250 t14 → 0,6114; D1250 t18 → 0,8086; D1500 t14 → 0,7213; D1500 t16 → 0,8344; D2000 t20 → 1,3823.

## Suất đổ tại chỗ (nhân L rồi cộng khối đầu/sân)

Chọn nhánh đúng thứ tự dưới đây, cùng thứ tự `IF` trong `Chi_Tiet_Cong`. Đơn vị suất thân là trên mét dài cống (đã gồm số cửa nếu là cống đôi). Khối đầu/sân là cả hai đầu, cộng một lần, không nhân L.

Móng C16 (m³) = round(L × suất, 2). Suất: Siêu cao 0; số cửa = 2 thì 1,85; D = 2 thì 1,45; D = 1,5 thì 0,92; Đường gom và D = 1,25 thì 0,55; Đường gom và D = 1 thì 0,42; Đường gom còn lại 0,35; mọi tuyến chính còn lại 0,62.

Đầu + cánh + sân C16 (m³), không nhân L: Siêu cao 1,5; số cửa = 2 thì 32; D = 2 thì 34; D = 1,5 thì 22; Đường gom D = 1,25 thì 11; Đường gom D = 1 thì 9,6; Đường gom còn lại 6,5; còn lại 17.

Lót C10 (m³) = round(L × suất_thân + sân, 2): Siêu cao 0 và 0,25; cửa = 2 thì 0,645 và 3,6; D = 2 thì 0,435 và 3,8; D = 1,5 thì 0,33 và 2,4; Đường gom D = 1,25 thì 0,26 và 1,4; Đường gom D = 1 thì 0,24 và 1,2; Đường gom còn lại 0,18 và 0,8; còn lại 0,285 và 1,8.

Đá dăm (m³) = round(L × suất_thân + sân, 2): Siêu cao 0,115 và 0,2; cửa = 2 thì 0,45 và 2,8; D = 2 thì 0,31 và 3; D = 1,5 thì 0,24 và 1,8; Đường gom D = 1,25 thì 0,2 và 1,1; Đường gom D = 1 thì 0,18 và 1; Đường gom còn lại 0,14 và 0,6; còn lại 0,21 và 1,4.

Bitum (m²) = round(π × (D+2t) × L × n, 2) + mặt đầu/cánh: Siêu cao +2; cửa = 2 thì +36; D = 2 thì +40; D = 1,5 thì +24; Đường gom D = 1,25 thì +11; Đường gom D = 1 thì +10; Đường gom còn lại +6; còn lại +18.

Suất thể tích một gối đúc sẵn trong diễn giải (chưa thành cột trên `Chi_Tiet_Cong`, đừng nhân vào tổng nếu sheet không có ô): D1000 → 0,180 m³/gối; D1250 → 0,280; D1500 → 0,400; D2000 → 0,650.

Nhựa đặc, chỉ là ghi chú diễn giải, không có cột trên `Chi_Tiet_Cong`: 1,25 kg/m² bitum, 1 phuy = 200 kg. Không cộng vào khối lượng `kcs`.

## agy làm gì

1. Đọc file này trước khi bóc cống tròn.
2. Số đã có trong xlsx thì đọc bằng excel-mcp (đường dẫn tuyệt đối). Không chép lại bằng script, không viết scratch.
3. Chỉ suy những mục ở trên, từ số đã đọc. Thiếu D, t, L, tuyến, số cửa, số đốt hoặc kiểu móng thì dừng dòng đó.
4. Không vision 233 trang. Không xuất PNG. Không coi điểm trang là mét. Không sửa file trong `templates/`.
