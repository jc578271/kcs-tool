# Phase 10: Clear-Scan OCR and Uncertainty - Context

**Gathered:** 2026-09-13
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 10 bổ sung OCR cục bộ cho nhãn và lưới bảng trên scan rõ hoặc bảng ảnh nhúng, đưa đề xuất có locator về nguồn gốc vào luồng kiểm/sửa/duyệt bằng chứng cống đã có ở Phase 09. Công cụ kiểm tra khả năng OCR trên máy, báo đúng thành phần/ngôn ngữ còn thiếu, và nêu vùng mờ/méo, chữ lỗi mã, số/đơn vị mơ hồ hoặc trường thiếu thay vì đoán hộ. Yêu cầu chủ trì: `PDF-07`, `PDF-08`, `PDF-09`.

Đầu ra vẫn là bằng chứng và quyết định, chưa phải khối lượng cống, bộ golden hoặc hồ sơ OFFICIAL. Scan rõ và bảng raster là phần bắt buộc của v1.1; nhập tay chỉ là đường sửa có nguồn, không thay cho extractor OCR. Có chữ vector trên trang không chứng minh bảng ảnh đã được đọc.

Không kéo takeoff (Phase 11), đối chiếu/đóng golden/xuất cống (Phase 12), hay nghiệm thu hold-out và AGY E2E đầy đủ (Phase 13) vào phase này. Không thêm cloud OCR, upload hồ sơ, web editor, kernel thứ hai hoặc công cụ sửa ảnh tổng quát. Hạn chế OCR của v1/Phase 07 áp dụng cho luồng hình học nền lịch sử; roadmap v1.1 hiện hành đã chốt OCR nhãn/bảng cống ở Phase 10, không thay phương pháp AEA nền.

Buổi thảo luận này chỉ duyệt các lựa chọn triển khai. Chưa cài OCR, thay cấu hình máy, duyệt số liệu, chạy benchmark hoặc xác nhận độ chính xác. Phase 08 đã đóng bằng override có phạm vi riêng; không mở lại carryover và không suy rộng override thành phê duyệt dữ liệu OCR mới.

</domain>

<decisions>
## Implementation Decisions

### Làm rõ ảnh trước OCR
- **D-01:** Với vùng scan đã chọn bị hơi nghiêng hoặc chữ nhạt, cho công cụ **tự thử một lượt xử lý nhẹ và OCR lại trên bản sao**, ghi rõ thao tác và hiện kết quả để kiểm. Đây là quyền xử lý ảnh có giới hạn, không phải quyền sửa chữ/số, tự duyệt, chạy vòng lặp đến khi khớp một số mong muốn hoặc xử lý cả tài liệu ngoài phạm vi đã chọn.
- **D-02:** Sau lượt tự thử mà vẫn còn chỗ chưa rõ, ưu tiên mở **đúng vùng vướng** và đánh dấu phần chưa đọc chắc để người dùng kiểm/sửa nếu có căn cứ. Không đọc được thì yêu cầu nguồn tốt hơn; không tự thử lặp tiếp, điền số thiếu hay coi yêu cầu nhập tay là OCR thành công. Giữ các đề xuất và bằng chứng đã có.
- **D-03:** Phiếu kiểm mặc định hiện **ảnh gốc cạnh bản đã xử lý** của cùng vùng, kèm đề xuất OCR và các thao tác đã áp dụng. Phải nhìn được dấu chấm/nét nhỏ có thể bị thay đổi khi xử lý; giữ ngữ cảnh bảng/cụm, không thay nguồn bằng một bản ảnh sạch hoặc crop mất tiêu đề/đơn vị. Locator cuối vẫn phải truy ngược về trang/ảnh gốc.
- **D-04:** Khi chữ vector trong vùng đã xác nhận trích ra lỗi mã dù hình hiển thị còn rõ, công cụ **đề xuất chuyển vùng đó sang OCR và hỏi trước**. Chỉ ra phần chữ lỗi và vùng sẽ đọc; không tự fallback toàn trang. Giữ bằng chứng vector lỗi cùng kết quả OCR và ghi đúng phương thức đọc, không đổi nhãn OCR thành vector. Quyền tự xử lý nhẹ ở D-01 không tự cấp quyền chuyển nguồn đọc này.

### Cách đọc không chắc
- **D-05:** Nếu các lượt OCR thực sự trả về nhiều cách đọc cho cùng một chỗ, hiện **các cách đọc đã quan sát** cạnh vùng nguồn và lý do chưa chắc. Không chọn sẵn, tạo thêm ứng viên bằng suy đoán hoặc yêu cầu nhiều engine chỉ để sinh phương án. Không có cách đọc đáng tin thì giữ chưa rõ; người dùng chọn/sửa vẫn là can thiệp của người, không được ghi ngược thành kết quả extractor nguyên gốc.
- **D-06:** Trong bảng/cụm có nhiều vấn đề, ưu tiên dẫn tới **chỗ chặn tính**: số, đơn vị, đường kính, số lượng, phạm vi hoặc liên kết hàng/cột chưa rõ có thể làm sai toán hạng. Vẫn giữ cách gom theo nguyên nhân của Phase 09, vị trí nguồn và toàn bộ danh sách vấn đề; ưu tiên xử lý không phải bỏ phần còn lại hoặc tạo tổng giả đầy đủ.
- **D-07:** Phiếu kiểm trình bày độ không chắc bằng **lý do cụ thể**, ví dụ dấu thập phân mờ, các lượt đọc khác nhau, thiếu đơn vị hoặc lệch cột. Điểm nội bộ do OCR trả về, nếu có, chỉ nằm ở phần chi tiết; không bịa điểm khi backend không cung cấp, không coi điểm đó là xác suất đúng đã kiểm chứng hoặc giấy phép tự duyệt. Các ví dụ là dạng vấn đề cần trình bày, không phải tuyên bố đã có bộ phát hiện hoàn hảo.
- **D-08:** Khi người dùng đối chiếu ảnh và chọn một cách đọc đã hiện, **không bắt nhập ghi chú cho mọi lần chọn**. Lưu trường/giá trị được chọn, nguồn và thay đổi; tạo preview rồi duyệt như luồng sửa hiện có. Cần căn cứ riêng nếu dùng tài liệu bổ sung hoặc diễn giải vượt quá chữ nhìn được. Ghi chú không thay bằng chứng nguồn, không cho phép đoán số; mâu thuẫn giữa tài liệu vẫn giữ nguyên để kỹ sư quyết theo hợp đồng Phase 09/12.

### Chuẩn bị OCR trên máy
- **D-09:** Chọn **AGY hỗ trợ cài có xin phép**, không chỉ trả hướng dẫn tự cài. Khi thiếu thành phần/ngôn ngữ, trình phần thiếu, thành phần cần cài và thay đổi dự kiến rồi xin phép riêng trước bước thiết lập. Lệnh đọc scan không tự cài phần mềm. Đây là luồng hỗ trợ của agent với các bước đã kiểm chứng, không yêu cầu xây bộ cài/package manager tổng quát trong KCS.
- **D-10:** Có thể **tải bộ cài và dữ liệu ngôn ngữ sau khi xin phép**: trình nguồn tải đã xác minh, phiên bản và thành phần trước khi thực hiện. Lựa chọn trong context chưa phải cho phép tải/cài một gói cụ thể ngay lúc này. Quyền tải phần mềm không cho phép gửi bản vẽ/hồ sơ ra ngoài; OCR và dữ liệu nghiệp vụ vẫn chạy cục bộ.
- **D-11:** Ưu tiên cài trong **tài khoản Windows hiện tại**, không cần quyền quản trị và không thay cấu hình chung của máy. Nếu backend/cách đóng gói không hỗ trợ cách cài phù hợp, dừng và xin quyết định riêng; không tự nâng quyền hoặc chuyển sang cài toàn máy. Khả năng cài per-user phải được research kiểm chứng, không được hứa chỉ vì người dùng đã chọn ưu tiên này.
- **D-12:** Sau khi cài và kiểm tra OCR chạy được, **nếu chưa có vùng hồ sơ đang chờ đọc**, AGY mời người dùng chọn một vùng nhỏ để đọc thử và kiểm ảnh/đề xuất. Không tự chọn trang hoặc hồ sơ. Chạy thử chứng minh khả năng chạy ở ca đó, không phải duyệt số hay chứng minh đạt độ chính xác. Nếu đã có run/vùng chờ, giữ hợp đồng tiếp đúng run, kiểm nguồn/quyết định và checkpoint đã chốt từ các phase trước; không tự tạo run khác chỉ vì vừa cài OCR.

### Hợp đồng kế thừa — không mở lại để lựa chọn
- Tái dùng một `kcs_core` cùng shared operations/envelope cho CLI và MCP; AGY điều phối, không tính hoặc OCR bằng một kernel nghiệp vụ thứ hai, không nested MCP. Không tạo luồng phê duyệt OCR riêng bỏ qua pending/audit hiện có.
- Giữ luồng Phase 09: phạm vi theo cấu kiện → vùng đề xuất/giữ/sửa/bỏ → bảng/cụm cạnh nguồn → quy ước vùng/cột → sửa/từ chối → duyệt danh sách trường cụ thể. Giữ chỉnh lưới tại chỗ, batch sửa với preview trước–sau và phân biệt trích đúng nguồn với đủ điều kiện làm toán hạng.
- File nguồn bất biến và hash gốc không re-baseline. Ảnh xử lý/preview là artifact làm việc mới, không ghi đè nguồn hay đầu ra đã chấp thuận. Bbox/ô phải truy về file/hash/trang/ảnh gốc qua rotation, CropBox, vị trí ảnh nhúng và các biến đổi xử lý có liên quan; tọa độ ảnh đã xử lý không tự là tọa độ gốc hoặc mét.
- Giữ riêng bản extractor nguyên gốc trước sửa/duyệt cho **cả nhãn và lưới/ô bảng**, cùng các lượt thử và cấu hình có thể truy vết. Người chọn giữa các cách đọc, sửa tay hoặc bổ sung từ tài liệu khác không làm biến mất lỗi ban đầu và không được tính là tự động đọc đúng. Không chọn lượt OCR dựa trên đáp án để tô lại báo cáo trước duyệt.
- Thiếu OCR/gói ngôn ngữ thì đường scan trả lỗi chỉ rõ phần thiếu và hành động tiếp theo; vector-only vẫn hoạt động. Không trả thành công scan rỗng, giả bộ đã OCR hoặc bỏ scan khỏi milestone. Chẩn đoán phải dựa trên khả năng thực tế, không dùng ghi chú cũ “chưa cài” làm kết quả kiểm máy hiện tại.
- Thiếu số/đơn vị, dữ liệu mơ hồ, lưới sai hoặc nguồn không đủ rõ phải giữ vấn đề và chặn phần phụ thuộc; không đoán, lấy ô bên cạnh, điền 0 hoặc tự chấp thuận vì confidence cao. Việc kiểm tiếp phần không phụ thuộc không làm toàn phạm vi thành đầy đủ.
- Thay nguồn, vùng, cách hiểu số, lưới, nội dung hay kết quả phải xét lại quyết định phụ thuộc theo hash; giữ lịch sử append-only và tái dùng phần không đổi còn hợp lệ. Reviewer string, nhãn driver hoặc metadata do agent tự truyền không chứng minh hành động người thật; không nâng `agent_param`/`human_confirmed: false` thành sign-off. Phần chứng minh AGY E2E còn lại ở Phase 13 không miễn checkpoint cho số liệu mới.
- Bảng/nhãn cống không đi qua tim/datum/AEA hoặc quy tắc làm tròn 2 số lẻ của nền. Giữ chuỗi gốc, Decimal strings và quy ước đã duyệt. Regression K95/K98, source guards và bảo vệ XLSM vẫn phải được giữ khi triển khai.
- Phase 10 benchmark backend có giới hạn trên tập phát triển, không tinh chỉnh trên hold-out cuối. Ngưỡng scan ≥95% exactness / ≥70% coverage và các tiêu chí sau duyệt đã khóa trong REQUIREMENTS, chưa phải kết quả đo. Thiếu hold-out độc lập/đáp án được kiểm vẫn `accuracy_not_demonstrated`; ảnh render/raster twin không thay scan thật cho EVAL-01/02.

### Claude's Discretion
- Không có lựa chọn sản phẩm nào khác được người dùng giao “tùy ý”. Research/planning chọn chi tiết nhỏ nhất phù hợp các quyết định trên: backend OCR cục bộ, cách kiểm runtime/ngôn ngữ, tên operation/artifact, biểu diễn lưới, quy tắc nhận diện vấn đề và transform/locator. Tesseract qua PyMuPDF mới là ứng viên từ research cũ, không phải backend đã được người dùng chốt hoặc kiểm trên máy trong buổi này.
- Tận dụng dependency và helper hiện có trước; không thêm nhiều engine, thư viện xử lý ảnh nặng, web grid editor, framework workflow hay installer service vì suy đoán. Nếu cần dependency/bộ cài mới, xác minh nguồn gốc/phiên bản và giữ bước xin phép thực tế theo D-09..D-11.
- Mức xử lý nhẹ, phép biến đổi hỗ trợ và tiêu chí dừng cần có căn cứ trên ca phát triển; không tự đặt ngưỡng để biến scan không đủ rõ thành dữ liệu được chấp thuận. Không hứa khôi phục được ảnh méo/mờ nặng ngoài phạm vi scan rõ.
- “Cạnh nhau”, chọn/sửa vùng và mời đọc thử phải dùng khả năng AGY/CLI/artifact đã kiểm chứng; không mặc định host có canvas tương tác. Có thể dùng ảnh và bảng dữ liệu cục bộ, không cần xây giao diện mới.
- Yêu cầu dùng Sonnet ghi ở context Phase 09 chỉ áp dụng cho research Phase 09. Buổi Phase 10 không đổi model hoặc config mặc định dự án.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.** Yêu cầu/quyết định hiện hành thắng ghi chú research lịch sử; các số/khả năng quan sát trước đây phải được kiểm trên nguồn và môi trường thực khi triển khai.

### Phạm vi và quyết định đã khóa
- `.planning/ROADMAP.md` § Phase 10, Milestone release và acceptance blockers, Ràng buộc kỹ thuật xuyên phase — PDF-07..09, OCR bắt buộc, benchmark phát triển và ranh giới Phase 11–13.
- `.planning/REQUIREMENTS.md` § C, D, Acceptance contract, Hold-out and evidence — nhãn/lưới raster, runtime/ngôn ngữ, không đoán, critical fields, exactness/coverage, locator và tách nhập tay khỏi extractor.
- `.planning/PROJECT.md` § Current Milestone, Context, Constraints, Key Decisions — nguồn cục bộ/bất biến, một lõi, bộ KM122 chưa phải golden.
- `.planning/STATE.md` § Current Position, Blockers/Concerns — Phase 09 hoàn thành, Phase 10 chưa triển khai; OCR/hold-out và bằng chứng AGY cần phân biệt trạng thái lịch sử với quan sát mới.
- `.claude/CLAUDE.md` — Windows/Python, host/core, thư viện hiện có và bảo vệ nguồn/XLSM; áp dụng phạm vi OCR v1.1 theo roadmap hiện hành, không mở OCR hình học nền của v1.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/09-CONTEXT.md` — D-01..16 về vùng, cấu kiện, lưới/ô, quy ước, sửa/duyệt, snapshot trước sửa và hiệu lực theo nội dung.
- `.planning/phases/08-carryover-gates-and-agy-tracer/08-CONTEXT.md` — đề xuất khác duyệt, tiếp đúng run, provenance người thật; điều kiện đóng carryover đã có override riêng trong trạng thái mới hơn.
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md` — primitive vùng/ảnh/overlay và calibration hình học nền; không ép bảng cống qua tim/cao độ hoặc lấy raster twin làm scan thật.

### Research và chuẩn bị kiểm chứng
- `.planning/research/STACK.md` — đầu mối OCR Windows/Tesseract/PyMuPDF và ngôn ngữ; đề xuất kỹ thuật cần kiểm lại, không phải xác nhận runtime đã sẵn sàng.
- `.planning/research/ARCHITECTURE.md` — định hướng luồng bằng chứng và tích hợp; đối chiếu code hiện hành, không xem tên module dự kiến là triển khai đã có.
- `.planning/research/PITFALLS.md` — chữ lỗi mã, số/đơn vị, bảng/ô gộp, nguồn tọa độ và giới hạn đánh giá OCR.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/DEV-SET.md` — KM122 là tập phát triển chỉ đọc, không đáp án/golden/hold-out.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/MATCHING-RULES.md` — chấm bản extractor trước sửa, đối sánh một–một, mẫu số coverage, phương thức vector/raster và locator riêng.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md` — thiếu hold-out độc lập, scan thật khác ảnh render, trách nhiệm EVAL thuộc Phase 13.

### Nguồn phát triển và kiểm tra kế thừa
- `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` — PDF phát triển có bảng ảnh được ghi nhận trước đây; kiểm file/hash/trang/vùng thực, không tự duyệt phạm vi hoặc giá trị.
- `tests/test_culvert_evidence.py` — hợp đồng bằng chứng cống và các PDF chứa ảnh tổng hợp phục vụ inventory; không phải benchmark scan rõ thật.
- `tests/test_ops.py`, `tests/test_kcs_mcp.py` — mẫu envelope/parity/checkpoint dùng chung; unit/stdio test không thay AGY thật.
- `tests/test_pdf_ingest.py`, `tests/test_pdf_calibration.py` — regression luồng PDF nền, không thay kiểm bảng/nhãn OCR cống.
- `tests/golden/k95_km30620_km30800.json`, `tests/golden/k98_km30087_km30220.json` — golden nền kế thừa, không là số đối chứng cống.

Không có SPEC.md/ADR riêng hoặc tài liệu bên ngoài mới do người dùng cung cấp cho Phase 10. `10-DISCUSSION-LOG.md` chỉ là nhật ký cho con người, không phải đầu vào bắt buộc của researcher/planner.

</canonical_refs>

<code_context>
## Existing Code Insights

Khảo sát chỉ đọc; không chạy test, OCR, benchmark hoặc mở host. Các điểm sau là nơi tái sử dụng và giới hạn hiện hành, không phải tuyên bố Phase 10 đã đạt.

### Reusable Assets
- `src/kcs_core/culvert.py:110–300,355–478,554–674` — đề xuất từ, locator nguồn, snapshot từ gốc, label clusters, preview vùng và lưới vector có tiêu đề/đơn vị. Đây là các dictionary/artifact bằng chứng hiện có, chưa phải extractor OCR.
- `src/kcs_core/culvert.py:776–852,2162–2252` — sửa cấu trúc lưới và batch sửa trường/ô có preview trước–sau. Dùng lại cho sửa kết quả OCR; sửa không đồng nghĩa duyệt.
- `src/kcs_core/pdfimg.py:58–95,154–185,193–268` — source guards, trang làm việc raster trong bộ nhớ, metadata pixel/page và preview. Không cần engine nguồn hoặc bộ quản lý file thứ hai.
- `src/kcs_core/culvert.py:56–66,199–224,355–435` — chuyển rectangle từ render-space và locator `unrotated_mediabox` với hash/page/bbox, rotation/CropBox; là đầu mối mở rộng cho ảnh nhúng/ảnh xử lý, chưa tự giải quyết toàn bộ transform OCR.

### Established Patterns
- `src/kcs_core/ops.py:96–154,1602–1697,1896–2001` — envelope chung, canonical payload/hash, duyệt tập trường cụ thể và hai cổng extraction/convention–operand.
- `src/kcs_core/ops.py:1161–1363` và `src/kcs_core/audit.py:408–472,497–543` — dựng pending và phân loại effective/superseded/rejected/stale bằng nội dung hiện hành; OCR phải tích hợp vào đường này.
- `src/kcs_core/culvert.py:69–77,199–224,548–674,1938–2047` — giữ raw words, parse cơ học token số đơn giản, ô thiếu là chuỗi rỗng/None chứ không 0; quy ước chỉ là đề xuất trước khi duyệt.

### Integration Points and Gaps
- `src/kcs_cli/main.py:338–407` và `src/kcs_mcp/server.py:512–680` — adapter mỏng qua shared operations; nối thao tác OCR/chẩn đoán vào cả hai khi thêm, không chờ Phase 13 mới cung cấp parity.
- Chưa tìm thấy executor OCR hoặc chẩn đoán engine/ngôn ngữ trong source. `pyproject.toml:6–20` đã có PyMuPDF, chưa có dependency OCR riêng; điều này không xác minh Tesseract/tessdata có hay không trên máy. `host_probe` ở `src/kcs_mcp/server.py:683–695` kiểm MCP elicitation, không kiểm OCR.
- `src/kcs_core/culvert.py:948–1076` inventory ảnh nhúng có kích thước/colourspace/image index nhưng chưa có placement bbox hoặc chuỗi transform xử lý. Deskew/ảnh xử lý cần truy ngược vị trí nguồn, không chỉ sao bbox ảnh sau xử lý.
- `text_encoding="raw_unconfirmed"` là nhãn inventory, chưa phải bộ phát hiện lỗi mã. Chưa có đánh giá blur/skew, confidence OCR hoặc tập cách đọc cạnh tranh. `group_issues` tại `src/kcs_core/culvert.py:1697–1749` hiện dựng queue từ bằng chứng XLSX, chưa gom vấn đề raster.
- Word proposals đã có `extractor_original`; producer lưới chưa có snapshot nguyên gốc tương đương trong scout. Phải bảo toàn bản OCR nhãn và bảng trước sửa, không giả định snapshot từ đã bao trùm mọi grid/cell.
- `src/kcs_core/ops.py:1475–1527` trích vector rỗng có thể trả `ok` với danh sách evidence rỗng. Đó không phải OCR thành công; đường raster mới phải có trạng thái/phần thiếu đúng nghĩa.
- `tests/test_culvert_evidence.py:76–100,313–340` tạo PDF chứa ảnh tổng hợp cho inventory. Không dùng các test đó để tuyên bố đã đọc nhãn/lưới scan rõ hoặc đạt ngưỡng chất lượng.

</code_context>

<specifics>
## Specific Ideas

- Luồng mong muốn: `vùng đã xác nhận → kiểm khả năng OCR → OCR cục bộ → nếu cần, một lượt xử lý nhẹ + OCR lại → ảnh gốc cạnh bản xử lý và lưới/cụm đề xuất → ưu tiên chỗ chặn tính → sửa/chọn có preview → duyệt nội dung cụ thể`.
- Chữ vector trích lỗi là nhánh riêng: `hiện lỗi và vùng dự kiến → người dùng chọn chuyển → OCR`, không phải fallback ngầm của inventory.
- Phiếu kiểm hữu ích nối được: file/hash/trang/vùng gốc → bản xử lý/thao tác → các cách đọc thực tế → ô/hàng/cột/đơn vị/cấu kiện → lý do chưa chắc → sửa trước–sau → quyết định hiện hành. Chữ/số nhìn có vẻ hợp lý không thay liên kết đúng ô và ngữ nghĩa.
- Thiết lập OCR là `chẩn đoán thật → trình nguồn/phiên bản/thay đổi → xin phép tải/cài → ưu tiên per-user → kiểm chạy → nếu chưa có vùng chờ, mời chọn vùng nhỏ đọc thử`. Không xây tool đọc-scan kiêm cài đặt.
- Không có bộ scan thật/hold-out mới được người dùng giao hoặc cam kết giao trong buổi này. Bộ KM122 và ảnh tổng hợp/render chỉ có vai trò phát triển tương ứng; việc cài OCR chạy được không giải quyết thiếu mẫu nghiệm thu độc lập.

</specifics>

<deferred>
## Deferred Ideas

Không có ý tưởng mới ngoài phạm vi được yêu cầu. Takeoff vẫn Phase 11; đối chiếu/đóng golden/xuất vẫn Phase 12; hold-out và AGY E2E đầy đủ vẫn Phase 13. Không biến hỗ trợ cài OCR thành hệ thống phân phối/cập nhật phần mềm tổng quát, hoặc xử lý scan rõ thành cam kết khôi phục scan mờ/méo mọi loại.

</deferred>

---

*Phase: 10-clear-scan-ocr-and-uncertainty*
*Context gathered: 2026-09-13*
