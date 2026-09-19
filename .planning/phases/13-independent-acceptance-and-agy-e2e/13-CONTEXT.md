# Phase 13: Independent Acceptance and AGY E2E - Context

**Gathered:** 2026-09-19
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 13 khóa bộ đối chứng/giao thức trước đánh giá, đo chất lượng trích xuất PDF trên hold-out độc lập, kiểm chứng số cuối và bộ OFFICIAL theo tham chiếu được duyệt, chạy đầy đủ trong AGY thật và đối chiếu CLI/MCP cùng lõi. Yêu cầu chủ trì: `EVAL-01`, `EVAL-02`, `EVAL-03`, `AGY-02`, `RUN-02`; phụ thuộc Phase 10–12. Giữ regression K95/K98 và các bảo vệ nguồn/duyệt/XLSM.

Đây là kiểm chứng những chức năng đã có, không xây lại extractor/takeoff/output, kernel thứ hai hoặc nền tảng benchmark tổng quát. Không thêm cloud OCR, upload hồ sơ, web app, bộ biểu mẫu nghiệm thu cống, loại cống mới hay tối ưu cắt thanh/ống. Bộ chấm không tự tính lại nghiệp vụ để hợp thức hóa số từ một đường tính khác.

Buổi này chốt **cách tổ chức triển khai và nghiệm thu**, không giao mẫu độc lập, điền/duyệt đáp án, giải số liệu KM122, phát hành OFFICIAL hoặc xác nhận hệ thống đã đạt. Chỉ đọc planning/scout và ghi tài liệu; không chạy test nghiệp vụ, benchmark, host hay sửa code. Override carryover Phase 08 có phạm vi riêng, không cấp quyền bỏ bằng chứng người thật hoặc AGY E2E ở Phase 13. Thiếu mẫu/đáp án/bằng chứng vẫn cản đóng yêu cầu và phase, không coi tạo báo cáo trạng thái chờ là hoàn thành.

</domain>

<decisions>
## Implementation Decisions

### Bộ mẫu và đáp án
- **D-01:** **Chọn mẫu khi triển khai**: có checkpoint để người dùng chỉ định hồ sơ vector độc lập và scan rõ thật; công cụ kiểm nguồn, lập danh mục rồi trình khóa trước đánh giá. Chưa có mẫu thì giữ bước nghiệm thu chờ. Mốc 2 tài liệu vector + 2 scan thật vẫn là khuyến nghị chuẩn bị, không trở thành lời cam kết giao mẫu hoặc xác nhận cỡ mẫu đủ chỉ nhờ quyết định này.
- **D-02:** Công cụ tạo **phiếu nguồn với ô đáp án trống** để người dùng đọc hồ sơ và điền/kiểm. Không hiện kết quả extractor làm đáp án gợi ý trước khi khóa, không sao proposal rồi đổi nhãn thành ground truth. Danh mục trường/vùng và các thuộc tính critical phải kiểm được từ nguồn; không lấy riêng danh sách trường extractor đọc được làm mẫu số để bỏ sót phần khó.
- **D-03:** Phiếu đáp án là **workbook Excel mới**, thuận tiện kiểm nhiều trường: mã trường, nguồn/trang/vùng, giá trị, đơn vị, cấu kiện và ghi chú. Chỉ ghi file mới, không sửa hồ sơ nguồn. Ô đáp án trống; mọi giá trị/ngữ nghĩa được dùng làm chuẩn phải do người dùng điền/kiểm từ nguồn, không tự thành đáp án chỉ vì xuất hiện trong bảng gợi ý hoặc tên file.
- **D-04:** Sau khi điền Excel, **chính người dùng kiểm lại trong một lượt riêng trước khi khóa**. Trình đáp án cạnh nguồn theo nhóm trang/cấu kiện để đối chiếu và xác nhận nội dung cụ thể. Không bắt buộc thêm người thứ hai; tính độc lập bắt buộc là đối với extractor. Ghi đúng hành động/người kiểm đã xảy ra, không tự gán reviewer hoặc biến việc đã điền phiếu thành xác nhận khóa bộ.

### Phiên chạy AGY thật
- **D-05:** **AGY dẫn từng chặng**: người dùng giao mục tiêu, AGY gọi đúng tool, trình nguồn/kết quả và dừng ở mỗi checkpoint cần người quyết. AGY chỉ điều phối qua KCS MCP/CLI theo `GEMINI.md`, không tự duyệt, tính ngoài `kcs_core`, gọi MCP lồng nhau hoặc dùng script tự tính thay tool dự án. Luồng phải thể hiện từ chối/sửa rồi duyệt và tiếp tục, không chỉ đường thuận lợi.
- **D-06:** Tổ chức **hai ca riêng**, một vector và một scan rõ thật, với run/bằng chứng riêng. Mỗi ca đi trọn phạm vi đã xác nhận từ nguồn → đề xuất → từ chối/sửa → duyệt → khối lượng/vật tư → Excel/PDF + audit. Không lấy vector đạt để che scan chưa chạy; không thay scan thật bằng raster twin. Hai ca E2E không tự thay toàn bộ corpus chấm hoặc biến nguồn phát triển thành hold-out; quan hệ giữa từng run và bộ nguồn được khóa phải rõ.
- **D-07:** Bằng chứng AGY là **log host + ảnh thật tại các mốc**: khám phá tool, dừng chờ, từ chối/sửa, người duyệt và nhận đầu ra; liên kết đúng run/nội dung/hash. Ảnh preview do tool sinh không phải ảnh host; file ảnh tồn tại không đủ chứng minh nó ghi lại thao tác cần kiểm. Không yêu cầu quay video. Research phải kiểm khả năng thu log/chụp và cơ chế xác nhận của host thật; thiếu bằng chứng thì ghi thiếu, không dựng lại ảnh/log hoặc giả accept.
- **D-08:** **Trình đối chiếu CLI cuối mỗi ca** vector/scan thay vì ngắt sau từng chặng. Bảng đối chiếu vẫn theo từng bước: cùng dữ liệu và quyết định nghiệp vụ → cùng chuỗi Decimal, lỗi và checkpoint; chỉ rõ bước lệch, giữ log, không chỉ so tổng cuối. Đây là lựa chọn thời điểm trình kết quả, không cho bỏ checkpoint, tái tạo phê duyệt người bằng agent hay chấp nhận kết quả lệch.

### Báo cáo nghiệm thu
- **D-09:** Ngoài dữ liệu chấm/audit JSON, bàn giao báo cáo **Markdown + workbook XLSX mới**. Markdown tóm tắt kết luận/việc thiếu; Excel chứa điểm, đối chiếu chi tiết và lỗi có nguồn để lọc/kiểm. Không thêm PDF cho chính báo cáo đánh giá. Hai PDF tương ứng hai workbook khối lượng/vật tư của bộ đầu ra Phase 12 vẫn bắt buộc, không bị bỏ bởi lựa chọn này.
- **D-10:** Mở báo cáo bằng **trạng thái từng yêu cầu** `EVAL-01/02/03`, `AGY-02`, `RUN-02`: kết luận, bằng chứng và việc chặn; sau đó mới tới điểm vector/scan và chi tiết. Không gộp thành một chữ PASS hoặc dùng test kỹ thuật xanh thay nghiệm thu. Phân biệt chưa đo/thiếu dữ liệu, không chấm được, đã đo nhưng không đạt và đã đạt trên đúng bộ đã kiểm; giữ các nhãn hợp đồng như `accuracy_not_demonstrated` và `cannot_score`.
- **D-11:** Bảng **lỗi trích xuất trong báo cáo đánh giá nhóm theo file/trang/vùng**, để kiểm hết tại một vị trí rồi chuyển trang. Mỗi dòng vẫn có loại lỗi số, đơn vị, cấu kiện, hàng/cột hoặc locator để lọc/tổng hợp. Đây là bố trí báo cáo đánh giá, không thay queue xử lý bằng chứng đang gom theo nguyên nhân của Phase 09/10 và không làm mất mẫu số/đề xuất thừa hoặc trùng.
- **D-12:** Mỗi dòng lỗi có **đáp án, kết quả extractor nguyên gốc, locator và link ảnh vùng/file nguồn cục bộ**. Giữ ngữ cảnh tiêu đề/đơn vị, không nhúng lặp ảnh vào workbook. Phải phân biệt locator đối chứng với locator extractor khi chính vị trí nguồn bị sai; ảnh cần kiểm về đúng nguồn/hash, không dùng một crop đẹp để che lỗi liên kết. Không upload nguồn/ảnh ra ngoài.

### Khi ca kiểm chưa đạt
- **D-13:** Nếu ca đã chấm xong nhưng trượt ngưỡng, **tiếp tục chấm các ca độc lập, an toàn trong bộ đã khóa rồi tổng hợp**; ca trượt vẫn là trượt. Lỗi nguồn/hash hoặc điều kiện an toàn chặn ngay phần phụ thuộc. Không bỏ ca/vùng khó khỏi mẫu số, sửa extractor giữa lượt rồi gộp kết quả, hoặc công bố đạt từ phần còn chạy được.
- **D-14:** Nếu lỗi AGY/Excel làm ca không đi tiếp được, **lưu lượt lỗi và sửa trong lượt riêng**: giữ log/file/checkpoint, chỉ rõ bước hỏng và cách tái hiện. Sau sửa có lượt kiểm lại phân biệt với lần thất bại; không xóa lịch sử, đổi nhãn lượt lỗi thành đạt hay ghép code/cấu hình khác nhau thành một lượt nghiệm thu. Giữ artifact/quyết định chưa đổi còn hợp lệ theo luật hiện có; điều này không yêu cầu xây hệ thống retry/job tổng quát.
- **D-15:** Trong lượt sửa riêng của quá trình nghiệm thu, **trình lỗi, tác động, hướng sửa và cách kiểm lại để người dùng quyết trước khi sửa code**. Không coi việc được phép đánh giá là quyền tự sửa. Số nguồn, đáp án, quy tắc và quyết định nghiệp vụ không thuộc quyền sửa lỗi kỹ thuật; thay đổi chúng cần căn cứ và xác nhận riêng. Đây là lựa chọn điều phối sửa lỗi Phase 13, không đổi cấu hình tự động toàn dự án.
- **D-16:** Nghi vấn đáp án chuẩn ghi sai được **gom thành phiếu cuối lượt để người dùng kiểm riêng từ hồ sơ gốc**. Giữ nguyên đáp án/điểm của lượt đã khóa. Chỉ sửa đáp án nếu có căn cứ độc lập với mong muốn khớp extractor, ghi lý do/phiên bản mới và chấm lại riêng; không ghi đè lịch sử hoặc coi kết quả extractor là thẩm quyền sửa gold.

### Hợp đồng kế thừa — không mở lại để lựa chọn
- Ngưỡng trước sửa/duyệt vẫn là exactness ≥98% vector / ≥95% scan rõ và coverage ≥80% / ≥70%, đạt đồng thời. Khóa file/hash, vùng/trường, đáp án, quy tắc đối sánh/chuẩn hóa, phiên bản extractor/cấu hình và người kiểm trước đánh giá cuối. Không thay ngưỡng, dùng dung sai che lỗi chữ số hoặc chỉ chấm phần dễ.
- Chấm bản extractor nguyên gốc trước mọi sửa/chọn/duyệt của người. Đối sánh một–một; đề xuất thừa/trùng là lỗi, không giúp coverage; vùng abstain/từ chối trong tập đủ điều kiện đã khóa vẫn ở mẫu số coverage. Mẫu số 0 là `cannot_score`, không là 100%. Báo số đếm, tỷ lệ đúng trên toàn ground truth, nhập tay, lỗi số/đơn vị/cấu kiện/hàng–cột, locator riêng và giới hạn thống kê/tài liệu; không coi các field cùng bản vẽ độc lập hoàn toàn.
- Tách vector và raster/OCR, nhãn và bảng. Chữ khung tên không chứng minh bảng ảnh đã đọc. KM122 và raster twin đã dùng phát triển không là hold-out độc lập; PNG render không thay scan thật. Nếu tinh chỉnh extractor dựa trên hold-out, tập đó chuyển thành development và cần hold-out mới cho tuyên bố cuối. Không che việc sửa sau quan sát bằng cách đổi mã bộ mẫu.
- EVAL-03 đòi 0 critical sai, 0 dữ liệu bịa, 0 critical chưa giải và 100% dòng/công thức/tổng sau làm tròn khớp bộ tham chiếu tương ứng đã duyệt; tổng khớp tình cờ không đủ. Bộ tham chiếu chốt toàn phạm vi theo Phase 12 và có nguồn/rule/quyết định hiện hành; `_Chuan.xlsx`, số mua hoặc mâu thuẫn KM122 chưa giải không là đáp án. Phiếu đáp án trích xuất không tự thay bộ tham chiếu khối lượng hoặc duyệt phát hành.
- Giữ hai bước chốt tham chiếu và duyệt bộ file phát hành, OFFICIAL nguyên bộ hai XLSX + hai PDF + audit cùng phiên bản. Các blocker hiện có không bị nới; DRAFT phải có nhãn/danh sách chưa giải bên trong tài liệu, thiếu không thành 0, không bỏ phạm vi bắt buộc để giả tổng đầy đủ. Kết quả đạt một phần không đóng toàn phase/milestone; không release/tag từ việc hoàn tất code/report.
- Một `kcs_core` và shared operations/envelope cho CLI/MCP; AGY điều phối. Bảng parity có thể phân biệt metadata driver/path/thời điểm hợp lệ, nhưng không bỏ khác biệt giá trị, lỗi, checkpoint, quyền hoặc nguồn để làm hai kết quả trông giống nhau. Replay/test tự động không được gắn nhãn như một hành động duyệt mới của con người.
- Duyệt phải gắn nội dung/hash và hành động người thật; reviewer string/nhãn driver không đủ. Giữ `agent_param`/`human_confirmed: false` trung thực nếu chưa có cơ chế/bằng chứng phù hợp. Probe elicitation `cancel` không là `accept` trên một checkpoint nghiệp vụ. Phần nối duyệt người thật còn thiếu phải được research/plan giải quyết hoặc giữ chờ, không mượn override Phase 08.
- Nguồn bất biến, hash gốc không re-baseline; mọi ghi ở artifact/bản sao mới, không ghi đè đầu ra được chấp thuận. Đổi nguồn/nội dung/đơn vị/quy tắc/kết quả/file thì xét lại quyết định phụ thuộc; lịch sử append-only. Cống không AEA/GoldenProfile nền; JSON Decimal strings, quy tắc theo đơn vị/bước đã duyệt; giữ regression và đường XLSM Excel COM.

### Research và Claude's Discretion
- Người dùng yêu cầu trực tiếp **research với Haiku**; scout chỉ đọc đã dùng Haiku. Dùng Haiku cho phần research Phase 13; không sửa model mặc định/config và không suy yêu cầu này sang các phase khác.
- Không có lựa chọn sản phẩm bổ sung được giao “tùy ý”. Research/planning chọn cơ chế nhỏ nhất đáp ứng quyết định: tên operation/artifact, schema khóa bộ chấm, đường lưu cục bộ, layout sheet, matching đã khóa, phân loại trạng thái và kịch bản kiểm parity/E2E. Không hỏi lại các ngưỡng/phạm vi đã quyết.
- Tái dùng `extractor_original`, manifest/hash, ledger/provenance, pending, reference/output/audit, test parity và dependency hiện có. Không thêm framework đánh giá, job scheduler, web editor, kho dữ liệu hoặc renderer PDF mới vì suy đoán. Workbook đáp án/báo cáo mới dùng đường XLSX hiện có; không dùng openpyxl save KCS XLSM.
- Research kiểm chứng API/khả năng host và trạng thái code thực tế, không coi scout grep, ảnh chưa xem, stdio test hoặc trạng thái technical verification là bằng chứng nghiệm thu. Những warning đang ghi trong STATE là đầu mối kiểm phụ thuộc; không tự nhận toàn bộ backlog thành phạm vi sửa, cũng không bỏ lỗi an toàn còn ảnh hưởng đường nghiệm thu.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.** Quyết định/yêu cầu hiện hành thắng ghi chú nghiên cứu và trạng thái lịch sử; không suy số liệu hay approval từ tên file.

### Phạm vi, tiêu chí và điều phối
- `.planning/ROADMAP.md` § Phase 13, Milestone release và acceptance blockers, Ràng buộc kỹ thuật xuyên phase — năm yêu cầu và điều kiện đóng phase; một số ghi chú môi trường lịch sử cần đối chiếu trạng thái hiện hành.
- `.planning/REQUIREMENTS.md` § H, I, Acceptance contract — công thức exactness/coverage, critical fields, mẫu số, hold-out, số cuối và bằng chứng AGY/CLI.
- `.planning/PROJECT.md` § Current Milestone, Active, Context, Constraints, Key Decisions — phân biệt triển khai/verification/nghiệm thu; bộ KM122 còn phải duyệt theo nguồn.
- `.planning/STATE.md` § Blockers/Concerns — thiếu hold-out, dữ liệu cống cần quyết, bằng chứng AGY còn thiếu và warning Phase 11/12 ảnh hưởng đường kiểm; không tự coi warning đã sửa.
- `.claude/CLAUDE.md` — Windows/Python, host/core, source safety, Decimal, XLSM và GSD workflow.
- `GEMINI.md` — routing AGY tới KCS MCP/CLI/host, không scratch kernel hoặc nested MCP.
- `.planning/WINDOWS.md` — hướng dẫn vận hành cục bộ để research đối chiếu với host/cấu hình thật.
- `.planning/milestones/v1.0-CARRYOVER.md` — bối cảnh các phần v1 chưa nghiệm thu; đọc cùng override có phạm vi trong STATE, không biến lịch sử thành sign-off mới.

### Quyết định kế thừa và chuẩn bị đánh giá
- `.planning/phases/10-clear-scan-ocr-and-uncertainty/10-CONTEXT.md` — OCR cục bộ, bản extractor trước sửa, locator, quy trình sửa/duyệt và scan thật khác raster twin.
- `.planning/phases/11-culvert-takeoff/11-CONTEXT.md` — công thức/toán hạng/rule/rounding, phạm vi duyệt, thép/mối nối/loại trừ; không suy số để khớp tổng.
- `.planning/phases/12-reconciliation-and-controlled-outputs/12-CONTEXT.md` — reference toàn phạm vi, hai bước duyệt, hai workbook/hai PDF, OFFICIAL trọn bộ và DRAFT.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/DEV-SET.md` — KM122 development-only và nguồn đã ghi nhận; không tự là đáp án/hold-out.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/MATCHING-RULES.md` — đối sánh một–một, score trước sửa, mẫu số/abstain, lỗi dư/trùng và locator.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md` — bộ độc lập chưa giao, điều kiện khóa, scan thật và chuyển dev sau tinh chỉnh.

### Code/test và đầu mối phụ thuộc
- `src/kcs_core/culvert.py`, `src/kcs_core/ocrimg.py` — proposal/grid, bản trích gốc, locator và OCR hiện có.
- `src/kcs_core/ops.py`, `src/kcs_cli/main.py`, `src/kcs_mcp/server.py` — shared operations, adapter và host probe/elicitation.
- `src/kcs_core/profile.py`, `src/kcs_core/run.py`, `src/kcs_core/result.py` — hash/token/provenance, nguồn và ledger.
- `src/kcs_core/culvert_reconcile.py`, `src/kcs_core/culvert_output.py`, `src/kcs_core/audit.py`, `src/kcs_core/office.py` — reference, xuất/kiểm bộ file và audit dùng lại, không tính ngoài lõi.
- `tests/test_kcs_mcp.py`, `tests/test_ops.py`, `tests/test_culvert_evidence.py` — mẫu parity/envelope và giữ bản extractor; không thay dữ liệu độc lập/bằng chứng host.
- `tests/golden/k95_km30620_km30800.json`, `tests/golden/k98_km30087_km30220.json` — regression nền, không dùng làm chuẩn cống.
- `.planning/phases/11-culvert-takeoff/11-REVIEW.md`, `.planning/phases/11-culvert-takeoff/11-VERIFICATION.md` — đầu mối conflict lưới, role mua, parts/exclusions được STATE ghi còn mở; xác minh lại nếu đường kiểm bị ảnh hưởng.
- `.planning/phases/12-reconciliation-and-controlled-outputs/12-REVIEW.md`, `.planning/phases/12-reconciliation-and-controlled-outputs/12-VERIFICATION.md` — đầu mối lỗi staging/content check/DRAFT và giới hạn technical verification; ID review có thể đổi giữa các lượt.

Không có SPEC.md/ADR riêng hoặc nguồn mẫu/tài liệu bên ngoài mới do người dùng giao trong buổi này. `13-DISCUSSION-LOG.md` chỉ dành cho con người, không phải đầu vào bắt buộc của researcher/planner. Bộ nguồn phát triển cụ thể đã được liệt kê trong DEV-SET và context trước; không tự chọn thêm chúng vào run nghiệm thu.

</canonical_refs>

<code_context>
## Existing Code Insights

Scout bằng Haiku, chỉ đọc; không chạy test, OCR, host hoặc nghiệp vụ. Không có map `.planning/codebase/*.md`, nên dùng tìm kiếm có mục tiêu và đoạn code liên quan. Các đầu mối dưới đây cần được research kiểm lại đầy đủ trước sửa; không là chứng nhận nghiệm thu hoặc code review.

### Reusable Assets
- `src/kcs_core/culvert.py` cùng producers/ops OCR giữ `extractor_original` cho bằng chứng trước sửa; `tests/test_culvert_evidence.py` có kiểm liên quan. Dùng đúng snapshot cho chấm, không lấy view đã edit/approve thay thế; kiểm đủ nhãn và grid/cell trong research.
- `src/kcs_core/culvert_reconcile.py`: `prepare_reference`, `close_reference`, `verify_reference` và artifact reference có phiên bản — đầu mối EVAL-03, không tự thay bằng gold lấy từ filename. Cần kiểm phạm vi đối chiếu dòng/công thức/tổng thực tế của helper trước khi tuyên bố bao phủ yêu cầu.
- `src/kcs_core/culvert_output.py`: staging/export manifest, xây workbook, kiểm nội dung PDF và các blocker DRAFT/OFFICIAL; `audit.py` phân biệt domain cống từ artifact. Dùng bộ đầu ra thực và verdict hiện hành, không tạo đường xuất/kiểm riêng bỏ cổng.
- `src/kcs_core/run.py`, `profile.py`, `result.py`: source hash, content hash, provenance và ledger — nền tảng khóa/version/evidence cần tái dùng phù hợp, không thêm mô hình danh tính hoặc store duyệt thứ hai theo suy đoán.

### Established Patterns
- CLI và MCP đi qua `src/kcs_core/ops.py`. `tests/test_kcs_mcp.py` có mẫu so op, CLI và MCP session, cùng helper chuẩn hóa payload. Đây là hạ tầng kiểm parity; chưa chứng minh AGY thực hoặc mọi trường hợp EVAL/RUN-02 đã đạt.
- `src/kcs_mcp/server.py` có host probe dùng khả năng elicitation của session; `op_host_probe` lưu quan sát. `official_provenance` mặc định trung thực `agent_param`/`human_confirmed: false`, kiểm các trường cần cho elicitation accept khi đánh dấu human. Dùng lại ràng buộc này, không chỉ truyền metadata hợp lệ rồi gọi đó là hành động người.
- Log/checkpoint nghiệp vụ, sửa làm stale token, named error và một lõi số đã có; phép chấm/so cần giữ distinctions đó. Không bắt run cống có fixture nền, nhưng regression nền vẫn chạy ở cấp suite.

### Integration Points and Evidence Gaps
- Prep Phase 09 đã có ba tài liệu eval có nội dung: dev set, matching rules, hold-out plan. Chưa có corpus/đáp án độc lập được duyệt được tìm thấy trong các vị trí khảo sát; không tuyên bố đã khóa bộ chấm hoặc đo chất lượng. Research xác định phần scorer/lock/report còn thiếu thay vì mặc định phải xây một framework mới.
- Chưa tìm thấy run cống có reference được kỹ sư duyệt trong phần `runs/`/`out/` đã khảo sát. Code/reference test không thay bộ nghiệm thu thật; checkpoint chọn mẫu/lập đáp án và chốt reference vẫn là việc phải thực hiện.
- Tracer Phase 08 có `host_probe.json` ghi elicitation `cancel`; không là accept nghiệp vụ. Scout thấy file ảnh nhưng chưa xác minh nội dung; không dùng sự tồn tại đó để đóng bằng chứng host. Nối approve-tool tới hành động người, bằng chứng nội dung/hash và phiên AGY đầy đủ là phụ thuộc cần kiểm ở Phase 13.
- OCR backend đã được triển khai qua PyMuPDF/Tesseract và STATE ghi setup per-user ở Phase 10; phải chẩn đoán runtime hiện tại khi thực thi, không lặp ghi chú roadmap cũ “chưa cài” như kết quả kiểm máy mới.
- STATE nêu các warning Phase 11/12 về conflict/role/phạm vi và PDF staging/DRAFT. Chỉ có thể đóng nghiệm thu khi các điều kiện an toàn thực sự đúng; nếu cần sửa, áp dụng D-14/D-15, không tự mở một chiến dịch dọn toàn bộ code trong discussion.

</code_context>

<specifics>
## Specific Ideas

- Chuẩn bị chấm: `người dùng chọn nguồn độc lập → kiểm danh mục/phạm vi → Excel đáp án trống có nguồn → người dùng điền → lượt kiểm riêng → khóa nguồn/đáp án/protocol/extractor/config → chấm bản gốc → báo cáo`.
- Phiên AGY: hai ca tách biệt, AGY dẫn, người dùng quyết tại checkpoint; log/ảnh host gắn nội dung thực, đối chiếu từng bước với CLI được trình cuối mỗi ca. Không chọn file hoặc điền đáp án hộ trong buổi planning.
- Hai workbook mới phục vụ **hai vai trò khác nhau**: phiếu đáp án để lập ground truth trước chấm và báo cáo để đọc kết quả sau chấm. Không trộn báo cáo vào đáp án đang khóa hoặc nhầm chúng với hai workbook khối lượng/vật tư của Phase 12.
- Một dòng báo cáo lỗi nối được: tài liệu/hash/trang/vùng/field → đáp án đã khóa ↔ extractor nguyên gốc → loại lỗi/locator → link ảnh ngữ cảnh; sửa của người được báo riêng, không xóa lỗi extractor ban đầu.
- Xử lý chưa đạt: giữ đủ kết quả/lượt lỗi → phiếu vấn đề và nghi vấn đáp án → trình hướng sửa → người dùng quyết → sửa/phiên bản mới có căn cứ → kiểm lại. Dữ liệu hold-out dùng để tinh chỉnh extractor không được tái dùng như bộ độc lập cuối.
- Người dùng chưa cung cấp mẫu thật, đáp án, quy tắc số, giải quyết mâu thuẫn KM122 hoặc ký duyệt artifact nào. 16 quyết định là chỉ dẫn triển khai, không là kết quả EVAL/AGY đã đạt.

</specifics>

<deferred>
## Deferred Ideas

Không có ý tưởng mới ngoài phạm vi được yêu cầu. Các phương án không chọn (video, nhập đáp án qua hội thoại, báo cáo nghiệm thu PDF, ảnh nhúng Excel, tự sửa code trong lượt nghiệm thu) không phải cam kết bổ sung sau.

Thiếu hold-out, duyệt kỹ sư, reference thực hoặc bằng chứng AGY không bị chuyển sang future để đóng Phase 13: đó vẫn là điều kiện nghiệm thu hiện hành. Không mở rộng thành web editor, benchmark service, job/retry framework, cloud OCR hoặc thêm nghiệp vụ cống ngoài roadmap.

</deferred>

---

*Phase: 13-independent-acceptance-and-agy-e2e*
*Context gathered: 2026-09-19*
