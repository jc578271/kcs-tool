# Quy tắc AutoLISP — KCS Tool

Đọc và tuân thủ file này trước khi sửa AutoLISP trong dự án, kể cả khi dùng `/gsd-fast`.

## Helper DAP lịch sử: `cp-dap-pt`

Các quy tắc hộp nguồn dưới đây chỉ áp dụng khi kiểm tra trực tiếp helper lịch sử `cp-dap-pt`; chúng **không** mô tả đầu vào ẩn của đường chạy DAP live.

Với `cp-dap-pt`, phải thực hiện đúng thứ tự:

1. Lấy pocket cục bộ từ các tia quanh seed.
2. Thêm bắt buộc Taluy của job và đúng Đáy đắp mà job đã dóng trúng vào `out`.
3. Tính hộp gom nét nối từ toàn bộ `out` tại thời điểm này:

   ```lisp
   (setq ub (bc-union out))
   ```

   Không dùng riêng hộp pocket:

   ```lisp
   ;; Sai khi pocket chỉ giữ một đoạn đánh cấp ngắn trùng với đáy dài.
   (setq ub (bc-union (car pkt)))
   ```

4. Dùng hộp cố định đó để gom thêm các nét nguồn hợp lệ trong một lượt. Không mở rộng hộp lặp theo nét phụ hoặc khung in, không lấy cả mặt cắt tùy tiện.

Một đoạn đánh cấp ngắn có thể trùng với một phần Đáy đắp dài và thắng phép chọn nét gần nhất của tia. Hộp pocket vì thế phụ thuộc thứ tự đối tượng, có thể bỏ sót đoạn lề đất/mặt đường nối tiếp. Ngày 2026-10-28, người dùng xác nhận ca DAP đang lỗi đã bo thành công sau khi sửa hộp gom nét theo các nguồn bắt buộc. Điều này không cho phép tự giả định mọi bản vẽ đều có đủ nét nối hoặc mọi ca native đã được kiểm chứng.

## DAP live: layer `Bo K95`

DAP live không dùng seed, pocket, inside-point, `BOUNDARY`, Taluy/Đáy đắp bắt buộc hoặc `cp-dap-pt`. Người dùng cấu hình một danh sách layer có thứ tự trong ô `Bo K95`; tên layer đầu tiên là cạnh neo **riêng cho từng mặt cắt đã đăng ký**. Danh sách dùng persistence layer hiện có, giữ thứ tự, không lưu ENAME và không tự chuyển các role Taluy/Đáy đắp cũ thành lựa chọn mới.

Chỉ xét các nguồn đã nằm trong selection vùng chụp và bucket trạm gần nhất, thuộc layer được chọn, cùng không gian vẽ đã biết với marker đăng ký. Không lấy nét ngoài vùng, từ trạm khác, khác/không rõ không gian, layer không chọn hoặc khung in. Các nguồn chỉ được đọc.

`dap-trace.lsp` đọc đường thẳng đồng phẳng từ LINE/LWPOLYLINE/POLYLINE được hỗ trợ; `dap-topology.lsp` đi trực tiếp trên các cạnh nguồn đã noding. Giao cắt, T-contact và hai đầu overlap được noding trong miền gốc; không hàn/snap đầu mút gần nhau hoặc thay đổi tọa độ nguồn. Giữ nguyên bản sửa roundoff theo tọa độ; không thêm dung sai nối khe.

Tại **mọi nút rẽ**, `cp-dap-trace-next` lấy tia ngược 180° với hướng đang đi làm mốc, quét **ngược chiều kim đồng hồ** và lấy tia nguồn hợp lệ đầu tiên, loại cạnh vừa đi ngược lại. Không bóc nhánh cụt, thử lại nhánh khác, gom mặt, triệt cạnh trong, chọn miền lớn/nhỏ hoặc union để đổi quyết định này. Dừng ngay khi trở về **đỉnh bắt đầu**, không đợi lặp lại cạnh xuất phát. Nét rời bên trong không tự trở thành lỗ/miền để phủ quyết đường đi đã chọn.

Mỗi thành phần liên thông của layer đầu có một cạnh neo canonical: cặp đầu mút nhỏ nhất theo X rồi Y, không phụ thuộc thứ tự/chiều lưu entity. Chỉ xét hai hướng xuất phát của cạnh đó, mỗi hướng luôn tuân thủ quy tắc rẽ trên; giữ đường **thực sự clockwise**, không đi một đường khác rồi đảo danh sách đỉnh. Khi cả hai hướng đều hợp lệ, hướng đầu mút canonical nhỏ → lớn thắng, không chấm điểm diện tích. Các neo rời được xử lý độc lập; vòng trùng được gộp một lần.

Khi role `Taluy` đã cấu hình thực sự có trên đường đã đi, clockwise về X tăng trên Taluy nghĩa là vật liệu dưới Taluy (đắp), X giảm là trên Taluy (đào). Chỉ chấp nhận bằng chứng đắp không đối nghịch; bỏ đường đào, từ chối phía đối nghịch/chỉ đứng không xác định. Không dựa vào bên trái/phải trạm, không đổi nhánh rẽ để ép phân loại. Không có role áp dụng thì vẫn dùng neo `Bo K95`, không bắt buộc thêm role cũ.

**Ngoại lệ DAP duy nhất, được người dùng cho phép 2026-10-30:** nếu đường đi đến **điểm mút thật (bậc 1)** trước khi về đỉnh đầu, đóng polyline bằng **đúng một đoạn thẳng cuối–đầu**. Đoạn này là hình học bổ sung, **không phải nét nguồn**; không dùng để nối khe trung gian, nhảy sang nguồn gần nhất hoặc kéo dài nguồn. Không đóng bổ sung khi gặp chu trình/đỉnh/cạnh lặp không về đầu, vượt giới hạn nửa cạnh, hình học không hỗ trợ hoặc topology không xác định. Từ chối đường tự cắt/tự chạm và diện tích bằng 0, kể cả khi cạnh bổ sung gây lỗi. Khe 5e-7 vẫn là hai đỉnh riêng; chỉ được đóng theo ngoại lệ điểm mút này.

Job tạm giữ `job[4]` là các atom nguồn thật; `job[6]` tùy chọn là `("endpoint-final-to-first" cuối đầu chiều-dài)` cho đoạn bổ sung, không thêm provenance giả. Vòng đã khép bằng nguồn có `job[6] = nil`. Chỉ sau khi tạo và đọc lại hợp lệ mới in `DAP nối bổ sung cuối-đầu [endpoint-final-to-first; không phải nét nguồn]` cùng hai đầu mút và chiều dài. Đây là metadata tạm/chẩn đoán, không phải hồ sơ audit bền vững; cần giữ log nếu muốn đối chiếu đoạn bổ sung.

Chỉ tạo polyline mới đơn, kín, clockwise trên `566_LOPDAP`, ACI 3. Mọi cạnh đi trước cạnh đóng bổ sung phải có provenance nguồn thật. Đọc lại và xác nhận layer, màu, mặt phẳng, không gian và đúng các đỉnh trước khi tính thành công. Nếu kiểm chứng thất bại, chỉ entity mới mà lượt chạy chứng minh đã tạo mới được phép dọn; nguồn và kết quả cũ không bị xóa/sửa. Vòng cùng owner/space đã có thì giữ nguyên, không tạo bản sao hoặc in lại chẩn đoán tạo mới khi chạy lại. CPDG/K98 và helper lịch sử `cp-dap-pt` không nhận ngoại lệ nối cuối–đầu này.

## Các điều kiện toàn vẹn

- Giữ đúng danh tính nguồn, phạm vi mặt cắt, không gian vẽ và bộ lọc ownership đã đăng ký.
- Không coi “tạo được polyline” là đủ: kiểm tra kín, đơn giản, clockwise, provenance của cạnh nguồn và nhãn riêng cho đúng một cạnh cuối–đầu bổ sung nếu có.
- Chỉ ngoại lệ điểm mút DAP live mô tả trên được đóng cuối–đầu. Ngoài ngoại lệ đó, thiếu khép/topology mơ hồ phải từ chối; không tự vẽ nắp, nối khe, tăng dung sai hoặc sửa nguồn.
- Chỉ dọn ứng viên mới chứng minh được thuộc lượt chạy; không xóa nguồn hoặc kết quả cũ để ép thành công.
- Offline PASS không phải native acceptance. Triển khai, AutoCAD UAT và xác nhận kết quả vẫn là việc thủ công về sau.

## Kiểm tra khi thay đổi

Giữ nguyên hồi quy `case_dap_source_extent` trong `scripts/check_kl_export.py` cho helper lịch sử `cp-dap-pt`: đoạn nối nằm ngoài hộp pocket nhưng trong hộp nguồn bắt buộc phải được giữ ở cả hai thứ tự đối tượng; nét ngoài hộp nguồn không được kéo vào qua khung in. ROAD trong fixture là hình học phân tích, không được coi là nét thực trong bản vẽ.

Hồi quy DAP live phải chạy actual parsed AutoLISP qua `h566-op-bolopdap` và harness offline: noding T/giao cắt/overlap; oracle từng nửa cạnh qua nhiều nút với tia tới từ tây/đông/nam/chéo và wrap góc; đi divider/spur đúng quy tắc, không union; dừng ngay tại đỉnh đầu; đóng đúng một cạnh ở điểm mút thật (kể cả khe 5e-7 vẫn hai đỉnh riêng) và không metadata giả cho vòng nguồn đã kín; không đóng trên chu trình không về đầu/cap/tự cắt/diện tích 0; Taluy đắp/đào áp dụng trên đường đã chọn; anchor clockwise theo layer đầu bất kỳ, đảo chiều/thứ tự/đối xứng/tọa độ khảo sát, captured batch, station/space isolation, protected sources, provenance, readback/owned-only cleanup và rerun. Giữ CPDG/K98 cùng các assertion legacy đang áp dụng; không dùng Python geometry thay thế hay native-boundary mock để chứng minh DAP mới.

```bash
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 scripts/check_low_line.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only
```

Phân biệt kết quả offline với xác nhận native của người dùng; không tự duyệt checkpoint AutoCAD. Với thay đổi Bo K95 này chưa có deployment hay native verification; native UAT vẫn cần người dùng thực hiện thủ công trên bản sao dùng một lần.
