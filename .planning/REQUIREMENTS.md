# Requirements: KCS Tool v1.1

**Defined:** 2026-09-09
**Milestone:** v1.1 — Khối lượng cống & PDF kiểm chứng
**Core Value:** Tạo ra số liệu khối lượng nền đường và vật liệu cống có thể kiểm chứng tới nguồn đầu vào, khớp bộ số mẫu đã duyệt sau quy tắc làm tròn tương ứng.
**Status:** Người dùng đã duyệt danh sách 38 yêu cầu và roadmap v1.1 (Phase 08–13), gồm ánh xạ phase bên dưới, ngày 2026-09-09. Chưa có yêu cầu nào được triển khai/nghiệm thu trong milestone này.

## Scope and acceptance decisions

- Bê tông C30/C25/C16/C8, đá dăm đệm, cốt thép và vật liệu mối nối của cống hộp; bảng khối lượng, đối chiếu và vật tư/đặt hàng Excel/PDF + audit. Bộ KM122+000 2×(4.0×4.0)m là bộ phát triển ban đầu, chưa phải golden đã duyệt.
- PDF vector **và scan rõ đều bắt buộc trong v1.1**. Bảng ảnh nhúng trong PDF có chữ vẫn thuộc đường raster/OCR. Không hạ scan, thép, mối nối hoặc xuất PDF thành tính năng “nếu còn thời gian”.
- AGY (Antigravity) phải kết nối và gọi KCS MCP từ host thật. CLI/MCP dùng chung lõi; client stdio độc lập không thay thế bằng chứng AGY.
- Khi còn vấn đề critical chưa giải: chặn bản chính thức (OFFICIAL), cho phép bản DRAFT có watermark và danh sách chưa giải. DRAFT không phải hồ sơ đã được chấp thuận.
- Mục tiêu extractor **trước duyệt**: exactness ≥98% vector / ≥95% scan rõ, coverage ≥80% / ≥70%; số **sau duyệt** phải khớp 100% bộ đối chứng theo quy tắc làm tròn đã duyệt. Đây là ngưỡng nghiệm thu, **chưa phải kết quả đo**.
- Thiếu mẫu hold-out độc lập: ghi `accuracy_not_demonstrated`, không đánh dấu tiêu chí chất lượng hay milestone đã đạt. Không dùng PNG render từ PDF đã tinh chỉnh để thay scan thật hoặc chứng minh tổng quát hóa.
- Vữa M100 và móng giật cấp C25 chỉ liệt kê `observed_out_of_scope`, không tính trong v1.1. Không triển khai bộ phiếu/biên bản nghiệm thu cống đầy đủ.
- V1 nền K95/K98 là hợp đồng regression; hồ sơ v1 và việc còn mở nằm ở [snapshot](milestones/v1.0-REQUIREMENTS.md) và [carryover](milestones/v1.0-CARRYOVER.md). Không sửa lịch sử để coi v1 đã nghiệm thu/phát hành.

## v1.1 Requirements

Mỗi ID dưới đây phải được ánh xạ đúng một phase bắt đầu từ Phase 08. ID `PDF-01` được nâng từ backlog v1 vào milestone này với cùng mục tiêu làm vững đường PDF/ảnh nền; các ID ING/MAP/DOC/AUD/RUN mới tiếp số cũ. Các yêu cầu v1 đã lưu trong snapshot không được nhân đôi thành tính năng xây lại.

### A. Kế thừa nền đường và nghiệm thu còn mở

- [x] **BASE-01**: Kỹ sư vẫn nhận đúng kết quả golden K95/K98 sau làm tròn và giữ các bảo vệ nguồn/duyệt/xuất XLSM hiện có khi cài thêm chức năng cống; regression phải chạy lại trước nghiệm thu v1.1.
- [x] **PDF-01**: Kỹ sư dùng đường PDF/ảnh mặt cắt nền đã được làm vững: calibration suy biến, thiếu mốc hoặc hình học chưa hợp lệ bị chặn bằng lỗi có hành động tiếp theo, không tạo số được chấp thuận hoặc traceback thay cho checkpoint; không thay đổi phương pháp AEA đã duyệt.
- [x] **UAT-01**: Kỹ sư hoàn tất UAT D-16 trên cùng mặt cắt, cùng loại/phạm vi DWG–PDF và raster twin, xác nhận tỷ lệ/tim/cao độ/hình học và lưu đối chiếu cùng hash nguồn; nghiệm thu Phase 08 qua human override "bỏ qua human_needed" (kết quả kỹ thuật Km30+660 đạt, host elicitation accept chuyển sang Phase 13 E2E).

### B. Nguồn và bằng chứng PDF vector / Excel

- [x] **ING-07**: Kỹ sư tạo run cống từ PDF/XLSX với manifest và hash nguồn; mọi ghi nằm ở bản sao/đầu ra mới, nguồn thay đổi hoặc mất phải khóa các bước phụ thuộc thay vì cập nhật lại hash để tiếp tục.
- [x] **PDF-02**: Kỹ sư xem inventory trang/vùng PDF phân biệt chữ vector, đường vector, bảng ảnh và scan/không có chữ đáng tin; trang có text không được báo là đã đọc thành công bảng ảnh trên trang đó.
- [x] **PDF-03**: Kỹ sư xác nhận tập trang/vùng cùng danh tính công trình, lý trình và cấu kiện thuộc bài toán; trang/sheet khác cống hoặc bản vẽ lẫn phải được nêu rõ và không lọt vào tổng của KM122+000.
- [x] **PDF-04**: Kỹ sư nhận đề xuất kích thước, ký hiệu thép và chú thích vật liệu từ PDF vector, kèm chuỗi gốc, giá trị chuẩn hóa và file/trang/bbox đủ để kiểm tra lại trên trang hiển thị đúng rotation/CropBox.
- [x] **PDF-05**: Kỹ sư nhận đề xuất bảng vector trong vùng đã chọn, giữ đúng liên kết hàng–cột–tiêu đề–cấu kiện–đơn vị và locator từng ô; bảng nhận nhầm khung tên hoặc cấu trúc chưa rõ phải chờ duyệt, không thành bảng số chính thức.
- [x] **ING-08**: Kỹ sư đọc bảng cống XLSX với giá trị, công thức và cached value phân biệt rõ, kèm file/sheet/cell; ô thiếu cache, lỗi công thức hoặc tham chiếu ngoài chưa kiểm chứng được gắn vấn đề, không tự coi cached value là đáp án đã duyệt và không ghi lại nguồn.
- [x] **PDF-06**: Kỹ sư xác nhận đơn vị và cách diễn giải số theo vùng trước khi dùng làm toán hạng, gồm mm/m, dấu thập phân, đường kính và số đếm; nếu đo hình học từ trang phải xác nhận tỷ lệ, còn đọc số trong bảng không bị ép qua tim/cao độ hay AEA của mặt cắt nền.

### C. Scan rõ, bảng raster và dữ liệu không chắc chắn

- [x] **PDF-07**: Kỹ sư lấy được đề xuất nhãn và lưới bảng từ scan rõ hoặc bảng ảnh nhúng bằng đường OCR cục bộ, có locator về ảnh/trang gốc và khả năng sửa/duyệt; nhập tay là đường sửa lỗi có ghi nguồn, không được tính là thành công tự động của extractor.
- [x] **PDF-08**: Kỹ sư nhận kiểm tra khả năng OCR trên máy và lỗi chỉ rõ thành phần/ngôn ngữ còn thiếu khi thao tác scan không chạy; vector-only vẫn hoạt động, nhưng thiếu OCR không được biến thành kết quả scan thành công hoặc bỏ yêu cầu scan khỏi milestone.
- [x] **PDF-09**: Kỹ sư được chỉ ra vùng mờ/méo, chữ lỗi mã, số hoặc đơn vị mơ hồ và trường thiếu để sửa hoặc thay nguồn; công cụ không đoán, điền 0, lấy số bên cạnh hay âm thầm dùng giá trị kém tin cậy làm dữ liệu đã xác nhận.

### D. Sửa, duyệt và hiệu lực quyết định

- [x] **MAP-05**: Kỹ sư xem bằng chứng nguồn cạnh đề xuất PDF/XLSX, sửa hoặc từ chối các trường/lưới/toán hạng, rồi xác nhận nội dung cụ thể trước khi chúng được dùng cho khối lượng được chấp thuận.
- [x] **MAP-06**: Kỹ sư được yêu cầu duyệt lại phần phụ thuộc khi đổi nguồn, tập trang, toán hạng, đơn vị, quy tắc hay kết quả; token cũ không cấp quyền cho nội dung mới và lịch sử quyết định không bị ghi đè.
- [x] **MAP-07**: Kỹ sư thực sự quyết định các checkpoint nghiệp vụ trong luồng AGY; bằng chứng duyệt ghi nội dung/hash và hành động của người, không coi việc agent tự điền tên reviewer hoặc tự gọi approve là xác nhận con người; đóng Phase 08 qua human override "bỏ qua human_needed" (Branch A quyết định trước đó được miễn cưỡng đóng carryover; elicitation-accept đầy đủ thực hiện trong Phase 13 E2E).

### E. Khối lượng cống theo cấu kiện và vật liệu

- [x] **CUL-01**: Kỹ sư tính bê tông C30 thân cống theo cấu kiện/đốt từ kích thước, tiết diện, phần vát và số lượng đã xác nhận, xem công thức có tên cùng toán hạng mỗi dòng; không lấy tổng Excel hay AEA nền làm công thức cống.
- [x] **CUL-02**: Kỹ sư tính C25 đầu cống và C16 gia cố đúng cấu kiện, chiều dày và phạm vi đầu thượng/hạ lưu đã xác nhận; ghi chú “cả 2 đầu” không được tự nhân đôi phạm vi một đầu hoặc tự thêm móng giật cấp.
- [x] **CUL-03**: Kỹ sư tính C8 lót và đá dăm đệm từ phạm vi, chiều dày và số lượng đã xác nhận, tách thành từng vật liệu và giữ công thức/đơn vị m³ có thể kiểm tra.
- [x] **CUL-04**: Kỹ sư tính chiều dài cốt thép theo ký hiệu, đường kính, số thanh, chiều dài cắt và số cấu kiện/đốt từ bảng đã duyệt; không tự suy diễn nối chồng, hao hụt, chiều dài neo hoặc số thanh thiếu.
- [x] **CUL-05**: Kỹ sư nhận khối lượng thép kg/tấn từ chiều dài cùng bảng kg/m có nguồn và phiên bản được duyệt; thiếu bảng thì báo thiếu khối lượng, chỉ được cung cấp kết quả chiều dài với giới hạn rõ ràng, không mặc nhiên dùng một bảng TCVN suy đoán.
- [x] **CUL-06**: Kỹ sư tính vật liệu mối nối theo loại và số mối đã xác nhận, giữ đơn vị gốc của waterstop, bitum, thép/ống/nắp/cao su; mọi chuyển đổi tấm–m², lít, mét, cái hoặc đơn vị mua phải có dữ liệu và quy tắc được duyệt.
- [x] **CUL-07**: Kỹ sư xem và duyệt quy tắc làm tròn riêng cho m³, mét, kg/tấn và đơn vị mua trước khi chốt kết quả; tính toán dùng Decimal, giữ độ chính xác trung gian và lưu JSON dạng chuỗi, không áp mặc định quy tắc AEA 2 số lẻ cho cống.
- [x] **CUL-08**: Kỹ sư thấy vữa M100, móng giật cấp C25 và hạng mục nhận ra ngoài phạm vi trên danh sách loại trừ có nguồn; chúng mang `observed_out_of_scope`, không bị biến thành 0 đã tính hoặc âm thầm cộng vào tổng v1.1.

### F. Đối chiếu và bộ tham chiếu được duyệt

- [x] **REC-01**: Kỹ sư đối chiếu BVTC với bóc tách theo đúng cấu kiện/vật liệu/đơn vị/phạm vi, xem giá trị hai phía, chênh lệch và trạng thái từng dòng; không chỉ so một tổng cuối hoặc tự chọn phía gần số mong muốn.
- [x] **REC-02**: Kỹ sư ghi quyết định và căn cứ xử lý từng mâu thuẫn, gồm khác phạm vi, sheet lẫn, ghi chú trái giá trị và dòng điều chỉnh; điều chỉnh phải tách khỏi hình học đo, vấn đề chưa giải vẫn hiện rõ và không được “sửa cho khớp”.
- [x] **REC-03**: Kỹ sư đóng bộ tham chiếu cống có phiên bản sau khi duyệt nguồn, phạm vi, quy tắc và các quyết định liên quan, với expected value truy tới dòng/cell/trang; golden tests dùng bộ này, không dùng tên `_Chuan.xlsx`, số mua hàng hay mâu thuẫn chưa giải làm thẩm quyền.

### G. Khối lượng, vật tư và xuất có kiểm soát

- [x] **DOC-04**: Kỹ sư xuất workbook XLSX mới chứa bảng khối lượng theo cấu kiện/vật liệu và bảng đối chiếu, có đơn vị, công thức/toán hạng hoặc tham chiếu audit cùng locator nguồn; nguồn và các đầu ra đã được chấp thuận trước đó không bị ghi đè.
- [x] **DOC-05**: Kỹ sư xuất bảng vật tư/đặt hàng riêng từ cơ sở thiết kế hoặc bóc tách đã chọn và duyệt, ghi rõ hao hụt, chiều dài thanh/ống thương phẩm, làm tròn số mua và đơn vị; số mua không thay thế khối lượng thiết kế hoặc bóc tách.
- [x] **DOC-06**: Kỹ sư xuất PDF đúng bảng khối lượng/đối chiếu/vật tư của workbook đầu ra bằng Excel COM, bảo toàn vùng in và kiểm tra nội dung khớp Excel; không viết lại nguồn hoặc dùng openpyxl lưu KCS XLSM.
- [x] **DOC-07**: Kỹ sư được xuất DRAFT có watermark và danh sách chưa giải khi còn vấn đề, nhưng chỉ phát hành OFFICIAL khi toàn bộ phạm vi bắt buộc có dữ liệu, quyết định hiện hành và kiểm tra đạt; số thiếu không biến thành 0, các dòng chưa giải không bị bỏ để giả tổng đầy đủ, CLI/MCP không có đường bỏ qua cổng này.
- [x] **AUD-03**: Kỹ sư mở audit pack cống để truy mỗi số ra hash nguồn, trang/vùng/ô, cấu kiện, toán hạng, công thức, chuyển đơn vị, làm tròn và quyết định duyệt; đánh giá đầy đủ theo domain cống mà không đòi fixture K95/K98 không liên quan, đồng thời không bỏ các kiểm tra an toàn dùng chung.

### H. AGY thực tế và một lõi CLI/MCP

- [x] **AGY-01**: Kỹ sư kết nối KCS MCP trong AGY, khám phá danh sách tool thật và gọi được một luồng nhỏ tạo run → đọc nguồn/kiểm tra → nhận checkpoint có hành động tiếp theo; có bằng chứng xuất phát từ AGY, xử lý đúng đường dẫn/tên tiếng Việt trên Windows; đóng Phase 08 qua human override "bỏ qua human_needed" (38 tools verified trên stdio + probe payload confirmed, host screenshot session đầy đủ thực hiện trong Phase 13 AGY E2E).
- [x] **RUN-02**: Kỹ sư chạy cùng dữ liệu và quyết định qua CLI hoặc MCP nhận cùng chuỗi Decimal, lỗi và checkpoint từ các operation chung trong `kcs_core`; AGY chỉ điều phối, không tính lại bằng kernel khác hoặc gọi MCP lồng nhau.
- [ ] **AGY-02**: Kỹ sư hoàn tất trong AGY thật luồng PDF vector và scan rõ → đề xuất → từ chối/sửa → duyệt → tiếp tục → khối lượng/vật tư → Excel/PDF + audit, lưu bằng chứng host và đối chiếu CLI; test unit hoặc client MCP stdio độc lập không đủ để đóng yêu cầu này. Đóng Phase 13 ngày 2026-09-21: kỹ sư hoãn walk host vector+scan, screenshot S1–S5, business accept và parity case-level sang version sau; MCP `kcs` đã cấu hình cho AGY; không coi stdio/unit test là AGY-02.

### I. Chứng minh chất lượng PDF và số cuối

- [ ] **EVAL-01**: Kỹ sư có bộ đối chứng và giao thức chấm được khóa trước đánh giá cuối, tách dữ liệu phát triển với hold-out theo tài liệu nguồn, gồm vector độc lập và scan rõ thật có đáp án được kiểm tra; thiếu mẫu, đáp án hoặc mẫu số hợp lệ phải báo `accuracy_not_demonstrated`, không đánh dấu đạt. Đóng Phase 13 ngày 2026-09-21: kỹ sư hoãn hold-out độc lập sang version sau; catalog giữ `accuracy_not_demonstrated`; KM122 không phải hold-out.
- [ ] **EVAL-02**: Kỹ sư xem báo cáo trích xuất trước sửa/duyệt trên hold-out, đạt đồng thời exactness ≥98% vector / ≥95% scan rõ và coverage ≥80% / ≥70%, kèm số đếm, lỗi số/đơn vị/cấu kiện/locator, tỷ lệ nhập tay và giới hạn mẫu; từ chối tất cả hoặc chỉ đo phần dễ không được tính pass. Đóng Phase 13 ngày 2026-09-21: chưa đo (`not_measured`); hoãn scoring sang version sau; không tuyên bố ngưỡng đã đạt.
- [ ] **EVAL-03**: Kỹ sư kiểm chứng các đầu ra OFFICIAL trên bộ nghiệm thu đã duyệt có 0 trường critical sai, 0 dữ liệu bịa, 0 vấn đề critical chưa giải và 100% dòng/công thức/tổng sau làm tròn khớp đúng bộ tham chiếu tương ứng; không lấy tổng khớp tình cờ để che sai từng dòng. Đóng Phase 13 ngày 2026-09-21: hoãn OFFICIAL/`culvert_release` sang version sau; KM122+212 còn DRAFT.

## Acceptance contract

### Extraction is not approval

- `critical field` là số dùng tính/đối chiếu/đặt hàng hoặc thuộc tính quyết định cách hiểu nó: đơn vị, ký hiệu, đường kính, vật liệu, cấu kiện, số lượng và phạm vi. Đúng chuỗi số nhưng sai đơn vị/cấu kiện/cột vẫn là sai.
- `exactness = số đề xuất critical đúng / tổng đề xuất critical không abstain`, chấm trên bản extractor nguyên gốc trước người sửa. Chuẩn hóa chỉ theo quy tắc đã khóa; không dùng dung sai số để che lỗi chữ số. Đề xuất thừa, trùng hoặc không có trường nguồn tương ứng bị tính lỗi, không giúp tăng coverage.
- `coverage = số trường critical trong ground truth có đề xuất tương ứng / tổng trường critical có mặt trong tập nguồn đủ điều kiện đã khóa`. Đối sánh một–một; trường sai vẫn làm giảm exactness. Báo thêm tỷ lệ trường đúng trên toàn bộ ground truth để không che lỗi bằng số lần thử.
- Tách điểm vector và scan rõ; trong PDF hỗn hợp, bảng ảnh được báo ở nhóm raster/OCR, không cộng sự hiện diện của chữ khung tên vào điểm bảng. Báo riêng nhãn và bảng, gồm tính đúng hàng/cột; đơn vị chấm không chỉ là ký tự OCR.
- Mẫu số bằng 0 là `cannot_score`, không phải 100%. Vùng bị từ chối trong tập scan rõ đã khóa vẫn ở mẫu số coverage; không được loại khỏi tập sau khi thấy kết quả xấu. Vùng nhập tay không tính là extractor tự đọc được.
- Báo tính đúng locator (file/trang/bbox hoặc sheet/cell) riêng. Mọi số OFFICIAL phải có locator kiểm chứng được; nguồn trỏ sai không đạt audit dù tổng đúng.
- “100% sau duyệt” là tiêu chí đối chiếu trên **bộ nghiệm thu và phạm vi đã kiểm tra**, không phải cam kết OCR đúng với mọi PDF/scan tương lai. Sai khác còn lại trên bộ nghiệm thu phải sửa hoặc giữ chưa đạt, không hạ ngưỡng trong báo cáo.

### Hold-out and evidence

- Mốc thu thập đề xuất để lập phase: ít nhất 2 tài liệu vector độc lập và 2 tài liệu scan rõ thật, không lấy các trang cùng bộ KM122 đã dùng tinh chỉnh làm hold-out độc lập. Mốc này chưa phải xác nhận người dùng đã giao hoặc cam kết giao mẫu.
- Khóa danh sách file/hash, vùng/trường được chấm, quy tắc đối sánh, đáp án, phiên bản extractor/cấu hình và người kiểm tra trước đánh giá cuối. Đáp án không được lấy từ chính extractor rồi đổi nhãn thành gold; sửa đáp án phải có lý do độc lập và phiên bản.
- Chọn cỡ mẫu theo loại trường và tài liệu trong giao thức chấm, báo số lượng/lỗi quan sát và giới hạn thống kê; vài trường không chứng minh được độ tin cậy tổng quát. Không coi các field cùng bản vẽ là các mẫu độc lập hoàn toàn.
- PNG/raster twin hữu ích cho regression và D-16, không thay scan thật cho EVAL-01/02. Nếu điều chỉnh extractor dựa trên hold-out, tập đó trở thành tập phát triển và cần hold-out mới cho tuyên bố cuối.
- Thiếu bộ mẫu hoặc duyệt kỹ sư không cản viết code/test tổng hợp, nhưng **cản đóng EVAL-01/02/03 và nghiệm thu milestone**. Không phát hành lời tuyên bố “PDF chính xác” từ số liệu chưa đo.

### Output and engineering decisions

- OFFICIAL chỉ trong phạm vi đã xác nhận, không đồng nghĩa phê duyệt thanh toán pháp lý hay bộ biên bản nghiệm thu cống đầy đủ. DRAFT phải hiện nhãn trong workbook/PDF và trạng thái audit, không chỉ trong tên file.
- Khi nguồn đổi, chỉ dùng hash gốc để phát hiện; không ghi đè nguồn hoặc tái lập baseline để làm token cũ hợp lệ. Phát hành bản mới không ghi đè bản đã chấp thuận trước.
- C30 1043.150 / 886.076 / 346.055 m³; đá dăm 83.190 / ghi chú 83.20; C25 một/cả hai đầu; sheet 2×2; kg/m; dòng điều chỉnh là **các trường hợp phải được báo và quyết định**, không phải đáp án được yêu cầu chọn trong planning.
- Các công thức kích thước/số lượng chỉ áp dụng khi phạm vi và toán hạng đã xác nhận. Không tự đo hình học chưa hiệu chuẩn hoặc suy công thức từ mong muốn khớp tổng.
- DRAFT có thể hiển thị số thiết kế/đề xuất/chênh lệch để kỹ sư kiểm tra, nhưng phải phân biệt với số đã được chấp thuận và không biến thiếu dữ liệu thành tổng đầy đủ.

## Future Requirements

Giữ backlog cũ, chưa ánh xạ vào roadmap v1.1. `PDF-01` đã được nâng lên v1.1 ở trên, không đồng thời để ở future.

- **C3D-01**: Nhập đối tượng alignment/sample line/surface/section Civil 3D như nguồn hình học thay thế.
- **BAT-01**: Chạy hàng loạt các khoảng K95/K98 của một đợt sau khi luồng đơn đã được nghiệm thu.
- **PAY-01**: Điền THKL/IPC từ khối lượng KCS được chấp thuận.
- **IDX-01**: Điền mục lục/NKTC từ lịch và danh sách thực, không tự bịa ngày.
- **CAT-01**: Xử lý đắp lề K95, thay đất, đào nền, đào khuôn bằng quy tắc/biểu mẫu riêng.
- **LAB-01**: Nhập kết quả thí nghiệm/độ chặt thật vào KT.
- **HAUL-01**: Xuất mass-haul hoặc chi phí.
- **CUL-09**: Mở rộng takeoff sang loại cống/hầm khác và batch nhiều công trình sau khi có bộ tham chiếu độc lập được duyệt.
- **CUL-10**: Tính vữa M100 và móng giật cấp C25 khi người dùng mở phạm vi và có quy tắc/nguồn được duyệt.
- **DOC-08**: Tạo bộ phiếu/biên bản nghiệm thu KCS cống đầy đủ từ biểu mẫu được chấp thuận.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Tự tính từ OCR/vision chưa duyệt hoặc tự giả reviewer | Phá checkpoint nghiệp vụ; tên reviewer không phải bằng chứng người xác nhận |
| Hứa đọc chính xác mọi scan mờ, méo hoặc mọi loại PDF | V1.1 chỉ vector và scan rõ, chất lượng phải đo trên tập có đáp án |
| Cloud OCR, upload bản vẽ lên dịch vụ bên ngoài | Công cụ và dữ liệu chạy cục bộ; không có chấp thuận truyền hồ sơ |
| Cống mọi loại, hầm, sheet 2×2 lẫn tự thành bộ golden thứ hai | Phạm vi takeoff ban đầu là cống hộp có cấu hình được xác nhận từ bộ KM122 |
| Tính vữa M100 hoặc móng giật cấp C25 trong v1.1 | Người dùng chọn chỉ liệt kê, không tính |
| Bộ mẫu nghiệm thu cống đầy đủ, generic form designer | Người dùng chọn khối lượng + vật tư, không cả bộ hồ sơ KCS cống |
| Tự chọn giá trị đúng từ `_Chuan`, BVTC, đơn đặt hàng | Nguồn mâu thuẫn cần quyết định kỹ sư; filename không là thẩm quyền |
| Tự suy kg/m, nối chồng, hao hụt hoặc đổi đơn vị mua | Thiếu căn cứ làm sai kg/số thanh; cần dữ liệu và quy tắc dự án đã duyệt |
| Kernel thứ hai trong AGY/Node/Civil 3D; nested MCP | CLI và MCP phải gọi chung lõi; cống không dùng AEA nền |
| Ghi đè nguồn; openpyxl save KCS XLSM; cập nhật external links nguồn | Mất chứng cứ hoặc hỏng macro/công thức/định dạng; chỉ ghi đầu ra mới, Excel COM khi cần |
| Web app, tài khoản, cloud service, cộng tác thời gian thực | Một máy Windows dùng AGY/CLI/MCP là môi trường đã chốt |

## Traceability

Ánh xạ được người dùng duyệt ngày 2026-09-09 theo `.planning/ROADMAP.md` (Phase 08–13). Mỗi ID v1.1 có đúng một phase chủ trì; các kiểm thử regression xuyên phase (nền K95/K98) không tạo ánh xạ trùng. Pending là chưa triển khai/nghiệm thu, không phải chưa duyệt planning.

| Requirement | Phase | Status |
|-------------|-------|--------|
| BASE-01 | Phase 08 | Complete |
| PDF-01 | Phase 08 | Complete |
| UAT-01 | Phase 08 | Complete |
| AGY-01 | Phase 08 | Complete |
| MAP-07 | Phase 08 | Complete |
| ING-07 | Phase 09 | Complete |
| PDF-02 | Phase 09 | Complete |
| PDF-03 | Phase 09 | Complete |
| PDF-04 | Phase 09 | Complete |
| PDF-05 | Phase 09 | Complete |
| ING-08 | Phase 09 | Complete |
| PDF-06 | Phase 09 | Complete |
| MAP-05 | Phase 09 | Complete |
| MAP-06 | Phase 09 | Complete |
| PDF-07 | Phase 10 | Complete |
| PDF-08 | Phase 10 | Complete |
| PDF-09 | Phase 10 | Complete |
| CUL-01 | Phase 11 | Complete |
| CUL-02 | Phase 11 | Complete |
| CUL-03 | Phase 11 | Complete |
| CUL-04 | Phase 11 | Complete |
| CUL-05 | Phase 11 | Complete |
| CUL-06 | Phase 11 | Complete |
| CUL-07 | Phase 11 | Complete |
| CUL-08 | Phase 11 | Complete |
| REC-01 | Phase 12 | Complete |
| REC-02 | Phase 12 | Complete |
| REC-03 | Phase 12 | Complete |
| DOC-04 | Phase 12 | Complete |
| DOC-05 | Phase 12 | Complete |
| DOC-06 | Phase 12 | Complete |
| DOC-07 | Phase 12 | Complete |
| AUD-03 | Phase 12 | Complete |
| EVAL-01 | Phase 13 | Deferred |
| EVAL-02 | Phase 13 | Deferred |
| EVAL-03 | Phase 13 | Deferred |
| AGY-02 | Phase 13 | Deferred |
| RUN-02 | Phase 13 | Complete |

**Coverage:**

- v1.1 requirements: 38
- Mapped to phases: 38 (Phase 08–13, đã duyệt)
- Unmapped: 0
- Implemented/accepted in this milestone: 34 Complete + 4 Deferred (EVAL-01/02/03, AGY-02 → later version, 2026-09-21)

---
*Requirements defined: 2026-09-09 from confirmed scope and acceptance choices.*
*Detailed list and roadmap approved: 2026-09-09 (Phase 08–13); research findings are evidence/recommendations, not engineering sign-off.*
