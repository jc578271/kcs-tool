# Phase 9: Vector PDF and XLSX Evidence - Context

**Gathered:** 2026-09-09
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 09 cung cấp bằng chứng có truy nguồn từ PDF vector và XLSX cống: tạo run bất biến, kiểm inventory và phạm vi công trình/cấu kiện, đề xuất nhãn/kích thước/ký hiệu/vật liệu/lưới bảng/ô Excel, trình nguồn cạnh đề xuất, sửa hoặc từ chối, xác nhận cách hiểu số và duyệt nội dung cụ thể trước khi dùng làm toán hạng. Yêu cầu chủ trì: `ING-07`, `PDF-02`, `PDF-03`, `PDF-04`, `PDF-05`, `ING-08`, `PDF-06`, `MAP-05`, `MAP-06`.

Đầu ra của phase là bằng chứng và quyết định hiện hành, chưa phải khối lượng cống hay bộ số golden. Đọc đúng một nguồn không đồng nghĩa nguồn đó là đáp án đúng hoặc được chọn làm toán hạng. Nguồn, phạm vi, dữ liệu hay quy tắc đổi thì phần phụ thuộc phải được xét lại; token cũ không cấp quyền cho nội dung mới.

Không triển khai OCR scan/bảng ảnh (Phase 10), tính khối lượng cống (Phase 11), bộ đối chiếu/đóng golden/xuất khối lượng-vật tư chính thức (Phase 12), hoặc đo nghiệm thu hold-out và AGY E2E đầy đủ (Phase 13). Phase 09 phải nhận diện và nêu vùng cần OCR, không báo bảng ảnh đã được đọc nhờ chữ vector của khung tên. Không web app, kernel thứ hai, nested MCP, cloud OCR hay upload hồ sơ.

**Trạng thái kế thừa:** Phase 08 đã đóng qua human override ngày 2026-09-09; fingerprint GSD đã được làm mới và `ROADMAP.md` ghi Complete. Discussion này không mở lại UAT/D-16 hay biến override thành duyệt dữ liệu cống. Override chỉ đóng carryover của Phase 08, không phải duyệt số cống hay miễn bằng chứng người thật cho các quyết định mới; host elicitation-accept đầy đủ vẫn là follow-up của Phase 13.

</domain>

<decisions>
## Implementation Decisions

### Chọn trang và cấu kiện
- **D-01:** Công cụ đề xuất tập trang/sheet thuộc KM122+000 dựa trên nhãn đọc được, kèm vị trí nhãn làm căn cứ. Hiện riêng trang/sheet nghi thuộc công trình khác và phần chưa rõ; người dùng kiểm rồi xác nhận. Không chọn sẵn trang 1–20, không lấy tên file làm danh tính đã duyệt, không tự loại dấu hiệu mâu thuẫn khỏi inventory.
- **D-02:** Tổ chức phiếu kiểm theo cấu kiện: gom nguồn PDF và Excel liên quan đến thân cống, đầu cống, gia cố, lớp lót, mối nối… cạnh nhau. Mỗi mục vẫn giữ file/trang/sheet/vùng và có nhóm chưa phân loại. Gom để kiểm không phải gộp số, cộng các nguồn lặp hoặc giải mâu thuẫn.
- **D-03:** Trên trang đã chọn, công cụ/AGY đề xuất khung vùng nhãn/bảng và hiện lại trên trang gốc để người dùng giữ, sửa hoặc bỏ trước khi trích chi tiết. Vùng chưa rõ phải chờ; không mặc định cả trang hoặc khung tên là bảng khối lượng. Đây là hỗ trợ đề xuất vùng bằng chứng cống, không thay lựa chọn khoanh vùng mặt cắt nền ở Phase 07 và không chứng minh AGY có canvas tương tác.
- **D-04:** Xác nhận tập trang/sheet/vùng lần lượt theo cấu kiện, sau đó đọc tiếp phần đã chốt. Luôn giữ danh sách phạm vi còn chờ, chưa phân loại hoặc bị loại kèm căn cứ. Hoàn tất một cấu kiện không làm toàn bộ cống thành hoàn tất và không được bỏ các phần bắt buộc để tạo cảm giác đủ phạm vi.

### Xem và sửa bằng chứng
- **D-05:** Với bảng, hiện cả lưới đề xuất cạnh vùng nguồn, giữ tiêu đề và đơn vị; đánh dấu ô đang kiểm cùng các ô có vấn đề. Cho mở chi tiết từng ô để thấy chuỗi gốc, số chuẩn hóa, địa chỉ nguồn và trạng thái. Liên kết hàng–cột–tiêu đề–cấu kiện–đơn vị phải kiểm được, không chỉ hiển thị một danh sách số rời.
- **D-06:** Nếu lưới bị lệch hàng/cột hoặc hiểu sai ô gộp, ưu tiên chỉnh lưới đề xuất đang có. Người dùng chỉ rõ hàng/cột cần tách, gộp hoặc gán lại; AGY đề xuất bản sửa và hiện lại cạnh nguồn. Giữ chuỗi và locator gốc, không sửa workbook/PDF nguồn, không tự kéo số bên cạnh sang lấp chỗ trống. Khoanh lại/trích lại không phải cách sửa duy nhất.
- **D-07:** Với kích thước, ký hiệu thép và ghi chú trên hình vẽ, kiểm theo cụm chi tiết: hiện cả vùng đã chọn, đánh dấu nhãn bằng mã và đặt danh sách đề xuất bên cạnh. Giữ đủ đường kích thước/ghi chú để biết mỗi số thuộc phần nào; không chỉ đưa crop sát chữ làm mất ngữ cảnh.
- **D-08:** Với XLSX, dùng bản trích ô có ngữ cảnh: các hàng/cột liên quan, địa chỉ ô, tiêu đề, đơn vị, giá trị, công thức và cached value. Ghi rõ đây là bản trích dữ liệu, không phải ảnh chụp giao diện Excel; giữ vị trí nguồn để mở kiểm khi cần. Không yêu cầu tính năng chụp ảnh Excel hay khởi động Excel mỗi lượt kiểm ở Phase 09.

### Ô Excel có vấn đề
- **D-09:** Ô công thức thiếu cached value giữ trạng thái thiếu, hiện công thức và địa chỉ. Cách bổ sung được chọn là người dùng cung cấp số từ PDF/ô/tài liệu xác định được rồi kiểm và duyệt bản sửa. Ghi riêng đây là bổ sung của người, giữ sự thiếu cache ban đầu; không đổi nhãn thành cache gốc hoặc kết quả extractor. Không xây luồng tự tính lại bằng Excel cho lựa chọn này; tài liệu bổ sung cũng phải có danh tính/hash/locator theo hợp đồng nguồn.
- **D-10:** Khi kiểm ô công thức, mặc định hiện công thức, cache và các ô toán hạng trực tiếp trong workbook với địa chỉ/đơn vị. Tham chiếu không đọc được hoặc liên kết ngoài phải hiện là chưa kiểm; không tự mở file ngoài, cập nhật liên kết hay tự tính lại công thức. Hiển thị căn cứ không biến Phase 09 thành một Excel calculation engine.
- **D-11:** Xác nhận vai trò số theo vùng bảng/cột: BVTC, bóc tách hoặc đặt hàng là các vai trò đề xuất dựa trên tiêu đề/căn cứ để người dùng xác nhận. Không gán toàn workbook là số chuẩn theo tên `_Chuan.xlsx`, và không áp một vai trò mặc định che vùng/cột khác nghĩa. Chỗ chưa rõ giữ chờ.
- **D-12:** Gom việc cần xử lý theo nguyên nhân, ví dụ nhiều ô cùng thiếu một workbook liên kết. Hiện một việc cùng đầy đủ các ô/cấu kiện bị ảnh hưởng; mỗi ô vẫn giữ vấn đề và locator riêng. Bổ sung một căn cứ không tự duyệt mọi ô trong nhóm; không che lỗi bằng một thông báo tổng quát không có địa chỉ.

### Duyệt số và đơn vị
- **D-13:** Trước khi duyệt số, hiện và xác nhận bảng quy ước theo vùng/cột: mm/m, dấu thập phân/phân nhóm, ký hiệu đường kính, trường số đếm; kèm ví dụ chuỗi gốc → cách hiểu. Ngoại lệ phải tách riêng để xác nhận, không áp một đơn vị cho mọi cột. Xác nhận quy ước không tự duyệt giá trị. Đọc số trong bảng không cần tim/cao độ; nếu thực sự đo hình học từ trang thì vẫn cần xác nhận tỷ lệ phù hợp.
- **D-14:** Duyệt giá trị theo bảng hoặc cụm chi tiết, với danh sách trường cụ thể và nội dung hiện rõ. Cho bỏ chọn trường chưa rõ; các trường đó vẫn hiện là chưa duyệt/có vấn đề và chặn các bước phụ thuộc, không bị duyệt ngầm cùng nhóm. Một lượt duyệt không bao trùm trường phát sinh sau hoặc nội dung ngoài danh sách đã trình.
- **D-15:** Cho người dùng nêu nhiều sửa trong một lượt, trong cùng bảng/cụm, định danh bằng mã trường/ô. Kiểm từng mục rồi tạo preview trước–sau để có quyết định riêng; mục không xác định được phải được nêu rõ, không đoán vị trí hoặc áp sang trường tương tự ngoài danh sách. Giữ nguồn gốc, lịch sử và danh sách phần cần duyệt lại; sửa không đồng nghĩa chấp thuận.
- **D-16:** Phân biệt xác nhận **đã trích đúng từng nguồn** với xác nhận **đủ điều kiện làm toán hạng**. Khi PDF/Excel có mâu thuẫn cho cùng nội dung/phạm vi, có thể ghi nhận đã đọc đúng từng phía nhưng các trường đang mâu thuẫn chưa được làm toán hạng đã duyệt. Giữ cả hai số, vai trò và locator cùng vấn đề để kỹ sư xử lý ở bước đối chiếu; không chọn bên thắng hoặc sửa cho khớp trong Phase 09. Việc ghi nhận vấn đề đã thấy không kéo toàn bộ cơ chế đối chiếu/đóng golden của Phase 12 vào phase này.

### Hợp đồng kế thừa — không mở lại để lựa chọn
- Một `kcs_core`, CLI/MCP cùng operation/envelope và checkpoint; AGY chỉ điều phối. Giữ proposal/preview và approval là thao tác riêng, không thêm một tool làm-tất-cả hoặc kernel cống trong host.
- Nguồn bất biến, hash gốc không được re-baseline; nguồn đổi/mất phải khóa theo hợp đồng nguồn. Đầu ra/preview mới nằm trong run hoặc bản sao mới, không ghi đè nguồn hay đầu ra đã chấp thuận. Không openpyxl save KCS XLSM, không tự cập nhật external links.
- Duyệt gắn đúng summary/canonical payload/hash đã trình, reviewer do người nhập, thời gian/driver/version và lịch sử append-only. Phân biệt effective/superseded/rejected/stale với lý do và nội dung bị thay. Tên reviewer, cờ hoặc token caller truyền không tự chứng minh hành động con người.
- Thay nguồn, tập trang/vùng, cấu kiện, lưới, toán hạng, đơn vị, quy tắc hoặc kết quả phải xét lại quyết định phụ thuộc. Hiện preview mới với phần đổi và danh sách cần duyệt lại; tái dùng phần không đổi còn hợp lệ, không xóa lịch sử. Từ chối mở bước hỏi cần sửa, không tự suy đoán sửa gì hoặc biến chạy lại thành đồng ý.
- Giữ riêng bản extractor nguyên gốc trước mọi sửa/duyệt để chấm điểm về sau; nhập tay không tính thành công tự động. Trường critical bao gồm số và ngữ nghĩa quyết định nó: đơn vị, cấu kiện, vai trò, ký hiệu, đường kính, số lượng/phạm vi. Locator phải đúng rotation/CropBox hoặc sheet/cell; một trang có text không chứng minh bảng ảnh đã đọc.
- Chuẩn bị tập phát triển, định nghĩa trường/đối sánh và kế hoạch hold-out ngay trong Phase 09 theo ROADMAP/REQUIREMENTS, nhưng không tự gán mẫu/đáp án đã duyệt. Thiếu hold-out độc lập vẫn `accuracy_not_demonstrated`; các ngưỡng nghiệm thu chưa phải kết quả đo. Bộ KM122 là nguồn phát triển, không là golden hoặc hold-out độc lập.
- Cống không dùng AEA/tim/datum/GoldenProfile nền để diễn giải bảng hay tính thể tích. Giữ Decimal strings và độ chính xác nguồn, không tự áp làm tròn 2 số lẻ cho cống. Không lấy số thiếu/chưa duyệt/lỗi làm 0. Regression K95/K98 và bảo vệ XLSM vẫn phải được giữ khi thực thi.

### Claude's Discretion
- Không có lựa chọn sản phẩm bổ sung được người dùng giao tùy ý. Research/planning chọn chi tiết tối thiểu phù hợp các quyết định trên: tên operation/artifact, schema/ID, bố cục preview cụ thể, biểu diễn lưới và cách theo dõi phụ thuộc.
- Tái sử dụng run/hash, Decimal serialization, shared ops/envelope, thumbnail/region và mẫu ledger theo nội dung. Không chốt tên module hoặc dùng nguyên `approvals.json` chỉ vì scout nêu ví dụ; phải tránh classifier/gate nền hiểu nhầm bằng chứng cống. Không cần framework workflow, web grid editor, formula evaluator tổng quát hoặc host screenshot/recalc pipeline không được chọn.
- Hiển thị “cạnh nguồn” là yêu cầu kiểm tra được trong luồng AGY/CLI và artifact cục bộ, không cho phép giả định host có canvas hay tạo web app. Chi tiết transform/rotation/CropBox và xử lý công thức không hỗ trợ là việc researcher kiểm trên nguồn/API thật, không tự đặt số mặc định để qua gate.
- **Điều phối research Phase 09:** người dùng yêu cầu “research bằng sonnet”. Scout đã chạy lại bằng Sonnet; dùng Sonnet tường minh cho researcher Phase 09 tiếp theo. Không đổi model/config mặc định toàn dự án và không suy rộng yêu cầu này thành lựa chọn vĩnh viễn cho mọi phase.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.** Các tài liệu research cũ là quan sát/đề xuất; quyết định người dùng và yêu cầu hiện hành thắng khi có khác biệt. Đường dẫn phase v1 bên dưới dùng vị trí lưu trữ hiện hành, không sửa snapshot để trỏ theo roadmap v1.1.

### Phạm vi, trạng thái và hợp đồng
- `.planning/ROADMAP.md` § Phase 09, Ràng buộc kỹ thuật xuyên phase, Milestone release và acceptance blockers — chín yêu cầu, phạm vi bằng chứng và chuẩn bị đánh giá trước Phase 13. Phase 08 trên ROADMAP là Complete sau khi fingerprint được làm mới; không dùng đó làm duyệt cống.
- `.planning/REQUIREMENTS.md` § B, D, Acceptance contract, Traceability — ING-07/08, PDF-02..06, MAP-05/06; critical fields, mẫu số exactness/coverage, locator, source/approval và đối chiếu không chọn hộ.
- `.planning/PROJECT.md` § Context, Constraints, Current Milestone — bộ KM122, bất biến, một lõi và ranh giới khối lượng/vật tư.
- `.planning/STATE.md` § Current Position, Blockers/Concerns — Phase 08 đóng qua override có phạm vi; số cống/hold-out/OCR còn chưa giải. Không dùng các ghi chú lịch sử mâu thuẫn nhau làm phê duyệt nghiệp vụ mới.
- `.claude/CLAUDE.md` — Windows/Python, host/core, PyMuPDF, Excel COM/openpyxl và bảo vệ nguồn/template.
- `.planning/milestones/v1.0-CARRYOVER.md` — lịch sử CARRY-01..04, đặc biệt bộ cống chưa phải golden; trạng thái mới hơn theo STATE/REQUIREMENTS.

### Quyết định và mẫu tái sử dụng
- `.planning/phases/08-carryover-gates-and-agy-tracer/08-CONTEXT.md` — AGY điều phối, đề xuất khác duyệt, sửa có preview, nguồn bất biến và provenance; điều kiện đóng Phase 08 đã được override riêng, không dùng để mở lại phase.
- `.planning/phases/08-carryover-gates-and-agy-tracer/08-PATTERNS.md` — đầu mối shared ops/provenance/source guards; đối chiếu với source hiện tại, không sao chép giả định cũ.
- `.planning/milestones/v1.0-phases/06-audit-pack-and-one-core/06-CONTEXT.md` — envelope, payload parity, history/effective/stale và summary tại thời điểm quyết định; không full-chat audit.
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md` — primitive trang/vùng/preview và giới hạn calibration nền, không ép bảng cống qua tim/datum.
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md` — analog kỹ thuật PDF/ops/CLI/MCP, không phải hợp đồng nghiệp vụ cống.

### Research và các ca cần kiểm chứng
- `.planning/research/SUMMARY.md` § Expected Features, Phase 09, Gaps to Address — quan sát PDF hỗn hợp, rotation 270, sheet lẫn và hạn chế nguồn; “trang 1–20” chỉ là đề xuất chưa duyệt.
- `.planning/research/STACK.md` — API/thư viện hiện có và giới hạn host; kiểm phiên bản thực khi research, không đổi package vì ghi chú lịch sử.
- `.planning/research/PITFALLS.md` — SHX/ToUnicode/encoding, số–đơn vị, cột/ô gộp, locator và đánh giá trung thực.
- `.planning/research/FEATURES.md` — nguồn các trường hợp KM122 và vai trò BVTC/bóc tách/đặt hàng; số quan sát không phải đáp án.

### Nguồn phát triển chỉ đọc và kiểm tra kế thừa
- `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` — PDF phát triển; cần inventory và xác nhận tập trang/vùng/cấu kiện thực.
- `templates/betong-cong-km122+000/02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` — nguồn Excel tham chiếu, không tự có thẩm quyền vì tên `_Chuan`.
- `templates/betong-cong-km122+000/02 Khoi luong CH KM122+000 (1).xlsx` — bảng cống/thép/mối nối cần giữ vai trò và identity từng vùng.
- `templates/betong-cong-km122+000/Don_dat_hang_KM122+000_1_sheet.xlsx` — nguồn đặt hàng tham chiếu, không thay số thiết kế/bóc tách.
- `tests/test_pdf_ingest.py`, `tests/test_pdf_calibration.py` — hợp đồng PDF nền cần giữ; không phải bằng chứng extractor bảng cống đã có.
- `tests/test_tabular.py`, `tests/test_ops.py`, `tests/test_kcs_mcp.py` — read-only XLSX, lỗi/envelope và parity; phải phân biệt fake/in-memory tests với AGY thật.
- `tests/golden/k95_km30620_km30800.json`, `tests/golden/k98_km30087_km30220.json` — hai golden nền kế thừa, không dùng làm đáp án cống.

Không có SPEC.md/ADR riêng hoặc tài liệu bên ngoài mới được người dùng cung cấp cho Phase 09. `09-DISCUSSION-LOG.md` chỉ là nhật ký cho con người, không phải đầu vào bắt buộc của researcher/planner.

</canonical_refs>

<code_context>
## Existing Code Insights

Scout chỉ đọc bằng Sonnet; không chạy test, không mở host AGY/Excel/AutoCAD và không duyệt dữ liệu nguồn. Không có codebase maps hoặc extractor cống hiện hành trong phạm vi khảo sát. Các điểm dưới đây là nơi tái sử dụng, không chứng nhận đã đạt yêu cầu Phase 09.

### Reusable Assets
- `src/kcs_core/run.py:131–219` — `start_run` nhận PDF/XLSX, manifest path/size/sha256/role; `verify_sources` khóa khi đổi/mất nguồn và giữ hash gốc. Tái dùng cho run cống, không kết luận ING-07 đã nghiệm thu chỉ vì helper tồn tại.
- `src/kcs_core/pdfimg.py:58–95` — `require_run_artifact`/`require_recorded_source`; `:193–268` — `list_pages`, thumbnail, `mark_region` và preview trên bản trang làm việc; `:271–345` — đầu mối đề xuất station từ nhãn vùng.
- `src/kcs_core/tabular.py:154–242` — `_read_xlsx` mở giá trị cache và công thức riêng, không save. Tái dùng mẫu dual-open/provenance; đường này hiện bắt station/area, dừng toàn bộ khi thiếu cache, không phù hợp dùng nguyên cho bảng cống có issues từng ô.
- `src/kcs_core/profile.py:86–153` — `summary_hash`, `official_provenance`, `token_valid`; `src/kcs_core/result.py:211–222` — mẫu append-only approvals. `human_evidence` mặc định agent_param/human_confirmed false không chứng minh người duyệt.

### Established Patterns
- `src/kcs_core/ops.py:95–154` — envelope `status/data/artifacts/checkpoints/errors`, kiểm reviewer và proposal triple summary/canonical payload/hash; CLI/MCP phải cùng đi qua shared operations.
- `src/kcs_core/ops.py:1078–1245` — `op_pdf_reject` hiện chỉ calibration; `op_pending` đọc trạng thái chờ từ artifact. Không có sửa/từ chối field/grid cống; không coi đổi path-point là đã đáp ứng MAP-05.
- PDF geometry tokens và chỉnh line có trong `src/kcs_core/pdfimg.py:1469–1599`; các gate/`units_confirmed` hiện theo mặt cắt. Tái dùng cách content binding/staleness, không dùng ý nghĩa “đã chuẩn tim/datum/metres” làm đơn vị ô bảng.
- `src/kcs_core/audit.py:360–363` có phân loại gate PDF nền riêng. Khi thêm bằng chứng cống phải giữ domain/decision identity rõ, không để token lạ bị hiểu thành duyệt diện tích nền.

### Integration Points and Gaps
- `src/kcs_cli/main.py:250–316,563–683` và `src/kcs_mcp/server.py:349–503` — adapter mỏng cho PDF/pending và shared `op_*`; thêm thao tác bằng chứng phải nối cả CLI và MCP ngay trong Phase 09, không đợi Phase 13 mới nối.
- `list_pages` hiện chủ yếu đếm words và render thumbnails: chưa phân biệt vector text/path/image-table/scan, chưa ghi đủ rotation/CropBox. Chữ khung tên không được trở thành kết luận bảng đã đọc; locator của bằng chứng mới phải khớp trang hiển thị thực.
- `propose_paths` và `get_drawings` có sẵn cho chọn hình học nền, nhưng không phải extractor nhãn/lưới bảng cống. `render_overlay` hiện vẽ tim/datum/H-V axes: không dùng nguyên overlay này cho bảng.
- Không dùng `derive_calibration`, `op_pdf_volume`, `calc.compute_aea`, mapping `--station-col`/`--area` hoặc `tabular.json` nền để ép số bảng thành dữ liệu cống. Vị trí module/schema cụ thể do research/planning chọn theo source hiện hành và các hợp đồng trên.
- Không xây Excel formula engine chỉ để hiển thị toán hạng trực tiếp: công thức/tham chiếu chưa hỗ trợ phải thành vấn đề có nguồn. Khả năng host chứng minh user action còn giới hạn; không hứa reviewer string sẽ đủ cấp quyền mới.

</code_context>

<specifics>
## Specific Ideas

- Luồng đã chọn: `inventory có căn cứ → nhóm cấu kiện → đề xuất/chỉnh vùng → xác nhận phạm vi cấu kiện → bảng/cụm chi tiết cạnh nguồn → quy ước vùng/cột → sửa/từ chối → duyệt danh sách trường cụ thể`.
- Một phiếu bảng cần nối được: cấu kiện/vai trò → tiêu đề/cột/đơn vị → chuỗi gốc/công thức/cache → giá trị đề xuất → locator → vấn đề/quyết định hiện hành. Trích đúng mà chưa đủ căn cứ dùng tính phải có trạng thái phân biệt.
- Các ca C30 `1043.150 / 886.076 / 346.055`, đá dăm `83.190 / 83.20`, C25 một/cả hai đầu, sheet 2×2 và bảng kg/m là đầu mối vấn đề từ tài liệu hiện có, không có đáp án nào được chọn trong discussion này. Không gán số ở các vai trò/phạm vi khác nhau thành cùng một toán hạng chỉ vì muốn đối chiếu.
- Các quan sát 57 trang, rotation 270 và bảng ảnh trong research ngày 2026-09-08 phải được kiểm trên file/hash hiện hành khi research/execute. Discussion không kiểm lại từng trang và không duyệt trước trang 1–20.
- Không có bộ hold-out/scan thật mới được người dùng giao hoặc cam kết giao trong buổi này. Không nâng dữ liệu phát triển, ảnh render hoặc số bổ sung bằng tay thành kết quả đo độc lập.

</specifics>

<deferred>
## Deferred Ideas

Không có ý tưởng mới ngoài phạm vi được yêu cầu. OCR vẫn Phase 10; takeoff Phase 11; xử lý đối chiếu/đóng golden/xuất Phase 12; hold-out và AGY E2E/elicitation đầy đủ Phase 13. Không kéo các việc đó lên chỉ để hợp thức hóa bằng chứng chưa duyệt.

Ảnh chụp Excel và tính lại công thức trên bản sao là các lựa chọn đã không được chọn, không phải tính năng được hứa cho một phase sau. Không thêm chúng nếu không có yêu cầu mới.

</deferred>

---

*Phase: 09-vector-pdf-and-xlsx-evidence*
*Context gathered: 2026-09-09*
