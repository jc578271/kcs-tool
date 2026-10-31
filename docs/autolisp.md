# Quy tắc AutoLISP

Đọc trước mọi thay đổi AutoLISP, kể cả `/gsd-fast`. Đây là quy tắc của repo, không sửa workflow GSD toàn cục.

## Bất biến chung

- Nguồn chỉ đọc. Chỉ tạo kết quả mới; không sửa/xóa nguồn, kết quả cũ hoặc layer cũ để ép thành công. Khi lỗi, chỉ dọn entity chứng minh được do lượt chạy hiện tại tạo.
- Giữ bộ lọc layer, vùng chụp, trạm đã đăng ký, ownership và không gian vẽ. Không kéo nguồn từ ngoài phạm vi hoặc trạm/space khác.
- Không tự nối khe, snap, tăng dung sai hoặc dựng cạnh thiếu. Ngoại lệ duy nhất là cạnh đóng cuối–đầu của DAP live dưới đây; không áp dụng sang CPDG/K98.
- Phải đọc lại và kiểm chứng hình học/kết quả theo hợp đồng từng lệnh; “tạo được polyline” không đủ. Hồi quy phải chạy **actual parsed AutoLISP**, không thay bằng Python geometry hoặc nới oracle cho PASS.
- Offline PASS không phải nghiệm thu AutoCAD. Host/deployment/UAT là checkpoint thủ công, không tự duyệt. Xác nhận một ca không chứng minh mọi DWG.

## DAP live — Bo K95

Luồng: `h566-op-bolopdap` → `dap-trace.lsp` / `dap-topology.lsp`.

- `Bo K95` là danh sách layer **có thứ tự**; layer đầu làm neo riêng từng mặt cắt. Lưu bằng persistence hiện có, không ENAME, không tự chuyển role Taluy/Đáy đắp cũ thành lựa chọn mới. Chỉ dùng nguồn trong selection/bucket trạm, cùng space đã biết với marker; không lấy khung in.
- Chỉ LINE/LWPOLYLINE/POLYLINE thẳng, đồng phẳng được hỗ trợ. Noding giao cắt, T-contact và hai đầu overlap theo miền gốc; giữ sửa roundoff hiện có, không hàn đầu gần nhau. Không dùng seed, pocket, inside-point, `BOUNDARY` hay helper lịch sử `cp-dap-pt`.
- Mỗi thành phần liên thông của layer đầu có neo canonical: cặp đầu mút nhỏ nhất theo X rồi Y. Thử đúng hai hướng của neo; chỉ giữ đường **thực sự clockwise**, không đi rồi đảo đỉnh. Nếu cả hai hợp lệ, hướng canonical nhỏ → lớn thắng; không chấm điểm diện tích. Xử lý neo rời độc lập, gộp vòng trùng một lần.
- **Mọi nút rẽ:** lấy tia ngược 180° của hướng tới làm mốc, quét **ngược chiều kim đồng hồ**, chọn tia nguồn hợp lệ đầu tiên, loại cạnh vừa đi ngược lại. Dừng ngay khi về **đỉnh đầu**, không đợi cạnh đầu. Không bóc nhánh cụt, thử nhánh khác, union/gom mặt/triệt cạnh trong hoặc chọn miền lớn/nhỏ; nét rời bên trong không tự thành lỗ phủ quyết đường đi.
- Taluy chỉ phân loại khi role đã cấu hình thực sự xuất hiện trên đường đi: clockwise theo X tăng → vật liệu dưới Taluy (đắp), X giảm → trên Taluy (đào). Chỉ nhận bằng chứng đắp không đối nghịch; bỏ đào, từ chối bằng chứng trái nhau/chỉ đứng. Không dựa trái/phải trạm hay đổi nhánh để ép đắp. Không có role áp dụng thì vẫn dùng neo Bo K95.
- **Ngoại lệ được duyệt 2026-10-30:** đến điểm mút thật **bậc 1** trước khi về đầu thì đóng bằng đúng **một đoạn thẳng cuối–đầu**, ghi rõ không phải nguồn. Không nối khe trung gian/nhảy nguồn/kéo dài nguồn. Khe `5e-7` vẫn là hai đỉnh riêng. Không đóng khi lặp chu trình/đỉnh/cạnh chưa về đầu, vượt giới hạn nửa cạnh, hình học không hỗ trợ hoặc topology mơ hồ; từ chối tự cắt/tự chạm/diện tích 0, kể cả do cạnh đóng.
- `job[4]` chỉ chứa atom nguồn thật; `job[6]` là `("endpoint-final-to-first" cuối đầu chiều-dài)` hoặc nil nếu khép bằng nguồn. Không giả provenance. Chỉ sau tạo + đọc lại hợp lệ mới in `DAP nối bổ sung cuối-đầu [endpoint-final-to-first; không phải nét nguồn]` kèm hai đầu và chiều dài. Metadata này tạm thời; cần giữ log để đối chiếu, không coi là audit bền vững.
- Kết quả: polyline mới đơn, kín, clockwise trên `566_LOPDAP`, **ACI 3**. Đọc lại layer/màu/mặt phẳng/space/đỉnh và provenance mọi cạnh. Vòng cùng owner/space đã có thì giữ nguyên, không tạo trùng hoặc in lại chẩn đoán tạo mới.

### Helper lịch sử `cp-dap-pt` — không phải DAP live

Lấy ray pocket → thêm **Taluy của job + đúng Đáy đắp đã dóng trúng** vào `out` → tính **`(setq ub (bc-union out))`** → gom nét nối hợp lệ **một lượt trong hộp cố định**. Không dùng riêng hộp pocket, không mở rộng đệ quy qua nét phụ/khung in hoặc lấy cả mặt cắt. Nét đánh cấp ngắn có thể thắng tia và che đáy dài; vì vậy hộp phải bao gồm nguồn bắt buộc.

Giữ `case_dap_source_extent` ở cả hai thứ tự đối tượng; ROAD trong fixture là hình học phân tích, không phải nét đã xác nhận trong DWG.

## Nối nét thấp

Luồng: `h566-op-danhcap` → `tb-low-paths` → `tb-low-one` → `tb-walk`. Mỗi thành phần liên thông độc lập; không nhảy sang thành phần khác.

- Bắt đầu ở X nhỏ nhất, hòa X lấy Y nhỏ hơn; không ưu tiên đầu bậc 1. Hướng đầu +X, tia ngược −X. Dừng ở nút đầu tiên đạt max-X toàn thành phần, không ép một Y đích.
- Mỗi nút quét **CCW từ tia ngược 180°**, lấy nhánh hợp lệ đầu tiên; không ưu tiên sang phải. Nhận mọi cạnh về nút trước là tia ngược bằng **identity nút graph**, không bằng so tọa độ `1e-9` trong khi noder dùng `0.05`. Không đổi dung sai/toạ độ nguồn.
- Tia ngược nằm **cuối vòng quét**, không bị cấm. Hết nhánh khác thì quay lại trên **đúng cạnh nguồn vừa đi**, rồi quét với hướng tới mới. Không bóc nhánh cụt, giữ hướng cũ để thử nhánh sau, hay vẽ đoạn nối.
- Cho phép gặp lại nút/đi ngược cạnh cũ. Chỉ lặp **cùng cạnh + cùng hướng** `(edge index, origin node)` mới là chu trình; giới hạn `2 × số cạnh`. Chưa tới max-X mà lặp/vượt hạn/hết đường thì từ chối với `[H566 low-line refuse]`; không xuất đường dở/fallback sao chép nguồn.
- Chỉ kết quả mới là polyline **mở**, layer `H566_noinetthap`, **ACI 2 (vàng)**. Không đổi màu/sửa nguồn hoặc kết quả cũ. Không mang dung sai `0.05`, quay đầu nhánh cụt hay polyline mở sang DAP/K95/K98.
- Ca 0/23 ngày 2026-10-30: so cạnh ngược quá chặt và cấm quay đầu nhánh cụt làm hủy toàn tuyến; người dùng xác nhận bản sửa đã chạy ở ca này.

## Mở rộng đáy K98 — nhiều layer

Luồng: nhánh đáy `h566-op-bienk98` → `kb-out-sides` → `kb-bottom`; dùng toàn bộ danh sách layer K98 đã cấu hình, tách bucket trạm trước khi xét nguồn.

- **Lỗi 2026-10-31:** 13 nguồn bị tính thành 13 đáy, dù có nét chia lớp nội bộ cùng khoảng cách tới tim. Cutoff thứ 2/3 đồng hạng → `dong-hang-khong-xac-dinh` → bỏ toàn bộ trước khi vẽ. Chỉ lọc nét không có đáy là chưa đủ; sau sửa nét chia lớp, người dùng xác nhận ca này đã chạy.
- `kb-out-sides` kiểm tra **mọi nguồn** bằng `cp-k98-ok` trước khi lọc. Nguồn sai phải từ chối có lý do, không âm thầm bỏ để phân loại lại. Nét không có cạnh đáy không được tham gia xếp hạng.
- `kb-lift-p` chỉ nhận nét **toàn cạnh dạng đáy** là chia lớp nội bộ khi **mọi đầu mút khớp XYZ chính xác với đỉnh thật của cùng một profile có cạnh bên**, **cùng layer + space**, và **mọi đoạn được floor thấp hơn của profile che theo `kb-floors`**. Gần nhau, trùng bbox/gap hoặc chỉ chạm một đầu không đủ.
- Giữ từng nguồn độc lập; **không gộp theo layer/side/gap**, không dựng U từ nhiều nguồn. Đáy phẳng độc lập và TC qua tim vẫn là ứng viên; đồng hạng thật vẫn từ chối. Giữ nguyên `cp-k98-class`; bản sao chỉ lấy đoạn của đúng nguồn đã chọn. Không tự đổi CPDG, Bo K98, DAP hay nhánh mở rộng biên K98.
- Giữ hồi quy nhiều layer qua lệnh live: đúng layer/đỉnh/nguồn; nét chia lớp; đáy phẳng độc lập; khe `5e-7`, khác layer/space, đáy trùng, U rời cùng gap và cutoff thật phải không bị gộp/bỏ nhầm; một trạm lỗi không để kết quả dở từ trạm khác.

## Kiểm tra

Giữ hồi quy DAP noding/rẽ nhiều hướng/anchor clockwise/ngoại lệ điểm mút/provenance/readback/rerun; Nối nét thấp first-CCW/quay đầu/chu trình có hướng; và lọc capture/trạm/space/nguồn của mọi lệnh. Không thay bằng oracle “có tạo nét”.

```bash
uv run --no-sync python -X utf8 scripts/check_autolisp.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests
uv run --no-sync python -X utf8 scripts/check_low_line.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only
```
