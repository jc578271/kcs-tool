# Phase 11: Culvert Takeoff - Context

**Gathered:** 2026-09-15
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 11 tính khối lượng bê tông C30/C25/C16/C8, đá dăm đệm, cốt thép và vật liệu mối nối theo cấu kiện/phạm vi từ toán hạng đã duyệt ở Phase 09/10. Mỗi dòng có công thức có tên, toán hạng và nguồn kiểm được; có phiếu kiểm, quy tắc làm tròn được xác nhận và quyết định kết quả theo nội dung. Yêu cầu chủ trì: `CUL-01`..`CUL-08`.

Không dùng AEA nền hoặc tổng Excel làm công thức cống; không suy kg/m, số lượng, phần vát, phạm vi hai đầu hay chuyển đơn vị khi thiếu căn cứ. Vữa M100 và móng giật cấp C25 chỉ liệt kê `observed_out_of_scope`, không tính.

Đối chiếu BVTC–bóc tách, xử lý mâu thuẫn/đóng bộ tham chiếu, bảng đặt hàng, phát hành workbook/PDF DRAFT/OFFICIAL và audit pack cống đầy đủ thuộc Phase 12. Phase 11 phải để lại số, công thức, nguồn, vấn đề và quyết định đủ cho bước đó; không kéo cả bộ xuất hay cơ chế đối chiếu lên. Kiểm chứng hold-out và AGY E2E đầy đủ vẫn Phase 13. Các operation mới phải đi qua cùng lõi CLI/MCP ngay khi thêm.

Buổi thảo luận này chốt lựa chọn triển khai, **không duyệt số liệu KM122, công thức cụ thể, bảng kg/m, hệ số đổi đơn vị, số lẻ hay phương pháp cộng tổng cụ thể**. Không chạy phép tính hoặc test, không mở host, không sửa nguồn và không xác nhận bộ cống là golden. Phase 08 đã đóng bằng override có phạm vi riêng; không mở lại carryover hoặc suy rộng override sang quyết định cống mới.

</domain>

<decisions>
## Implementation Decisions

### Lập dòng bê tông
- **D-01:** Công cụ **đề xuất dòng tính** từ các kích thước/toán hạng đủ điều kiện: nêu cấu kiện, công thức và liên kết từng toán hạng tới trường/ô nguồn. Người dùng kiểm, sửa rồi xác nhận cách dùng các số trong công thức. Duyệt giá trị nguồn không tự duyệt vai trò của nó là chiều dài, chiều dày hay số lượng. Thiếu căn cứ để đề xuất thì để chờ; không tự chọn số hoặc duyệt thay.
- **D-02:** **Gộp các đốt thân cống giống nhau** về kích thước, cách tính và phạm vi đã xác nhận: một dòng khối lượng mỗi đốt × số đốt, kèm danh sách mã đốt được tính. Khác kích thước, phần vát hoặc phạm vi thì tách riêng; cùng tên không đủ để gộp. Giữ identity từng đốt để kiểm việc đếm, không nhân số đốt lần nữa khi tổng hợp.
- **D-03:** Mỗi nhóm có **một dòng kết quả kèm diễn giải các phần cộng/trừ** và toán hạng có nguồn, thay vì bắt bảng chính có một dòng cho mọi phần. Diễn giải phải truy được từng bước và không được cộng lần nữa vào tổng. Bản đáy/vách/nắp/phần vát là ví dụ cách kiểm, không phải cấu tạo hoặc công thức mặc định đã được duyệt cho mọi đốt; phân chia phải tránh tính trùng phần giao nhau.
- **D-04:** Với **C25 đầu cống và C16 gia cố, tách thượng lưu/hạ lưu thành hai mục riêng**, mỗi mục nêu cấu kiện, vật liệu và phạm vi của mình. Có thể xác nhận cùng một lượt khi cả hai đầy đủ và đã trình rõ, nhưng không thay bằng một dòng một đầu ×2. Ghi chú “cả 2 đầu” không tự tạo hệ số nhân, không tự thêm móng giật cấp.

### Thép và bảng kg/m
- **D-05:** Phiếu kiểm mở đầu bằng **từng ký hiệu thép trong từng cấu kiện/nhóm đốt**: đường kính, chiều dài cắt, số thanh và số cấu kiện → tổng chiều dài; sau đó mới tổng hợp theo đường kính. Giữ liên kết về từng dòng bảng thép nguồn, không gộp mất ký hiệu hoặc cấu kiện.
- **D-06:** Nếu một ký hiệu có nhiều chiều dài cắt **được ghi rõ và đã duyệt**, **tách từng biến thể thành dòng con**, mỗi dòng có chiều dài và số thanh tương ứng. Không dùng chiều dài trung bình, tự suy chuỗi biến thiên hoặc điền số thanh/chiều dài còn thiếu.
- **D-07:** Công cụ **tìm và đề xuất bảng đường kính–kg/m trong tập tài liệu người dùng đã chọn**, trình nguồn và phiên bản để kiểm/duyệt. Không tìm thấy thì báo thiếu; không tự lấy bảng tiêu chuẩn trên mạng, công thức trọng lượng lý thuyết hoặc chọn giữa các bảng mâu thuẫn. Sự tồn tại của một bảng trong hồ sơ không phải chấp thuận sử dụng. Thiếu bảng hợp lệ chỉ có kết quả chiều dài với giới hạn rõ ràng, không có kg/tấn giả hoặc mặc định 0.
- **D-08:** Khi đủ điều kiện tính khối lượng, **dòng chi tiết hiện chiều dài và kg; tổng hợp hiện cả kg và tấn**. Không bắt mỗi biến thể lặp cả hai cột kg/tấn. Phép đổi và làm tròn vẫn kiểm được; một đơn vị hiển thị không thay hoặc tạo thêm một khoản khối lượng để cộng.

### Mối nối và đơn vị
- **D-09:** **Nhóm theo loại mối có cùng cấu tạo và định mức đã xác nhận**: danh mục vật liệu một mối × số mối, kèm mã/vị trí các mối thuộc nhóm. Khác cấu tạo thì tách; không suy số mối bằng số đốt trừ một, không lấy số lượng chỉ từ tên loại mối.
- **D-10:** Tổng hợp vật liệu mối nối **tách theo quy cách**, nối được về các loại mối sử dụng. Ví dụ ống cùng đường kính nhưng khác chiều dài cắt phải có dòng riêng; không gom các quy cách thành một dòng khó kiểm, không cộng chung đơn vị khác nhau. Các ví dụ chưa xác nhận bất kỳ kích thước/quy cách cụ thể nào trong hồ sơ.
- **D-11:** Nếu đủ dữ liệu và quy tắc chuyển đơn vị đã duyệt, **hiện phép đổi cạnh lượng gốc trên cùng dòng**: lượng/đơn vị gốc → công thức hoặc hệ số có nguồn → lượng/đơn vị sau đổi. Hai biểu diễn không phải hai khoản để cộng. Thiếu dữ liệu chuyển đổi giữ thiếu, không thay lượng gốc bằng số suy đoán. Ví dụ tấm → m² chỉ minh họa cách trình, không cấp hệ số mặc định hoặc quyền tự tính số mua.
- **D-12:** Dùng **bảng quy đổi chung trong một run**, mỗi quy tắc có nguồn và danh sách quy cách/dòng được áp dụng để người dùng kiểm/duyệt. Tái dùng đúng phạm vi đã trình, không tự bao trùm vật liệu, quy cách hoặc dòng mới. Quy tắc/quy cách đổi phải xét lại quyết định phụ thuộc; không tạo thư viện định mức toàn dự án hay framework quy đổi tổng quát chỉ vì có bảng này.

### Làm tròn và chốt số
- **D-13:** Công cụ **khảo sát công thức/quy định hồ sơ và đề xuất bảng quy tắc theo đơn vị, bước tính**, kèm căn cứ và ví dụ để người dùng duyệt. Chưa đủ căn cứ thì hỏi tại checkpoint thực, không tự chọn số lẻ hoặc mode. Định dạng ô chỉ cho biết cách hiển thị, không tự chứng minh nơi làm tròn, mode hay cách cộng tổng. Không lấy quy tắc nền 2 số lẻ làm mặc định; giữ độ chính xác trung gian bằng Decimal và JSON strings. Buổi này không chốt cộng số gốc hay cộng số đã hiển thị là phương pháp tổng dùng chính thức.
- **D-14:** Nếu **toán hạng đã duyệt và công thức đã xác nhận** nhưng quy tắc làm tròn còn chờ, cho **xem số Decimal chưa làm tròn trên phiếu kiểm**, ghi rõ chưa chốt và quy tắc còn thiếu. Quyền xem này không cho tính từ toán hạng chưa duyệt/mâu thuẫn, tự duyệt công thức hoặc chốt kết quả cuối. Đây là preview tính toán trong Phase 11, không phải chức năng xuất DRAFT/OFFICIAL của Phase 12.
- **D-15:** Nếu tổng theo quy tắc đã duyệt khác tổng cộng các dòng hiển thị do làm tròn, **hiện ngay hai tổng và chênh lệch**, ghi rõ tổng nào là kết quả dùng và quy tắc tương ứng. Không giấu chênh, tạo dòng bù hoặc sửa số cho khớp. Đây là giải thích làm tròn của cùng phép tính, không thay cơ chế đối chiếu BVTC–bóc tách Phase 12.
- **D-16:** **Duyệt kết quả theo từng cấu kiện/phạm vi**, trên nhóm dòng cụ thể đã trình với công thức, toán hạng và quy tắc hiện hành. Phần thiếu vẫn hiện chờ; duyệt một phần không làm toàn cống hoàn tất hoặc đủ điều kiện OFFICIAL. Giữ danh sách phạm vi bắt buộc còn thiếu, phần đã kiểm và các quyết định cần duyệt lại khi nội dung đổi.

### Hợp đồng kế thừa — không mở lại để lựa chọn
- Một `kcs_core` và shared operations/envelope cho CLI/MCP; AGY chỉ điều phối. Tái sử dụng luồng bằng chứng/sửa/duyệt Phase 09/10, không thêm kernel trong AGY/Civil 3D, nested MCP, web editor hoặc tool làm-tất-cả. Routing của AGY theo `GEMINI.md`; không tự tính trong script ngoài lõi.
- Tiêu thụ **toán hạng đủ điều kiện và còn hiệu lực**, không chỉ proposal hoặc xác nhận trích đúng nguồn. Từng tham số tính phải có nghĩa/đơn vị/cấu kiện/phạm vi rõ. Không suy một `field_id` hoặc một nhãn scope là đã xác nhận vai trò trong công thức. Gắn nguồn PDF/XLSX/OCR tới số dùng tính, không làm mất cách đọc nguyên gốc và các sửa của người.
- File nguồn bất biến, hash gốc không re-baseline; nguồn đổi/mất chặn theo hợp đồng hiện có. Artifact mới trong run hoặc bản sao mới, không ghi đè nguồn/đầu ra đã được chấp thuận. Bảo toàn đường XLSM qua Excel COM và regression K95/K98.
- Nguồn, tập trang/vùng, cấu kiện, trường/ô, quy ước, bảng kg/m, hệ số, công thức, số lượng, quy tắc làm tròn hoặc kết quả đổi thì xét lại mọi quyết định phụ thuộc theo nội dung/hash. Tái dùng phần không đổi còn hợp lệ, giữ lịch sử append-only và preview trước–sau; chạy lại không là đồng ý.
- Reviewer string, nhãn driver hoặc metadata agent tự truyền không chứng minh người thật xác nhận. Không nâng `agent_param`/`human_confirmed: false` thành sign-off; phần AGY E2E còn lại ở Phase 13 không miễn checkpoint cho số cống mới.
- Tính **C8 lót và đá dăm đệm riêng từng vật liệu**, từ phạm vi/chiều dày/số lượng đã xác nhận, có công thức m³. Cùng nhóm scope “lining” không có nghĩa C16 gia cố, C8 lót và đá dăm là một cấu kiện/vật liệu hoặc có cùng chiều dày.
- Thiếu, mơ hồ, mâu thuẫn hoặc chưa duyệt không thành 0. Cho kiểm phần độc lập đã đủ điều kiện, nhưng không bỏ dòng/phạm vi bị chặn để tạo tổng giả đầy đủ. Không tự giải bất đồng PDF/Excel, chọn bên thắng theo filename/tổng gần khớp; quyết định xử lý đối chiếu thuộc Phase 12.
- Cốt thép không tự cộng nối chồng, hao hụt, neo hoặc số thanh thiếu. Mối nối giữ đơn vị nguồn của waterstop/bitum/thép/ống/nắp/cao su; mọi chuyển đổi phải có dữ liệu/quy tắc được duyệt. Số thiết kế, bóc tách và mua hàng có vai trò riêng; không lấy `ROUNDUP` thanh thương phẩm hoặc đơn đặt hàng làm khối lượng hình học.
- Vữa M100, móng giật cấp C25 và hạng mục nhận ra ngoài phạm vi nằm trên **danh sách loại trừ có locator nguồn**, trạng thái `observed_out_of_scope`, không phải một dòng 0 đã tính. Ghi chú/dòng điều chỉnh trong workbook không tự trở thành phần hình học; giữ vấn đề/căn cứ cho Phase 12, không bù để khớp tổng.
- Bộ KM122 là dữ liệu phát triển/tham chiếu, chưa là golden hoặc hold-out. Ngưỡng nghiệm thu đã khóa vẫn chưa phải kết quả đo; thiếu hold-out độc lập/đáp án được kiểm vẫn `accuracy_not_demonstrated`. Đóng context không duyệt dữ liệu, nguồn hoặc khả năng OCR/AGY thực tế.

### Claude's Discretion
- Không có lựa chọn sản phẩm bổ sung được giao “tùy ý”. Research/planning chọn cách nhỏ nhất phù hợp các quyết định trên: module/schema/ID, tên operation/artifact, biểu diễn các công thức có tên, kiểm đơn vị/đếm và cách theo dõi phụ thuộc.
- Tái sử dụng source guards, content hash, ledger, evidence resolver và shared envelope. Chỉ mượn **mẫu** trace/Decimal/fail-closed của nền; không dùng nguyên `ReconcileRow`, `GoldenProfile`, các gate golden nền hoặc AEA cho cống vì chúng mang semantics nền đường.
- Không cần Excel formula engine, evaluator biểu thức tùy ý, thư viện cống mọi loại, workflow framework, registry vật liệu liên dự án hay dependency mới vì suy đoán. Công thức hỗ trợ và phép chuyển đơn vị phải có căn cứ nguồn và kiểm tra đầu vào, không tự đặt hằng số nghiệp vụ để hoàn tất ca mẫu.
- Phiếu nhóm/diễn giải/bảng quy đổi có thể là artifact cục bộ và nội dung CLI/MCP mà AGY trình được; không giả định host có canvas hoặc xây web app. Bố cục cụ thể là việc planning, khả năng kiểm từng dòng là yêu cầu.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.** Yêu cầu/quyết định hiện hành thắng research lịch sử. Số quan sát, tên file, công thức trong ô hoặc phương án đề xuất không tự là số/quy tắc đã duyệt.

### Phạm vi và quyết định đã khóa
- `.planning/ROADMAP.md` § Phase 11, Phase 12, Ràng buộc kỹ thuật xuyên phase — CUL-01..08, đầu ra phải để lại cho bước đối chiếu/xuất, CLI/MCP nối lõi ngay khi thêm operation.
- `.planning/REQUIREMENTS.md` § E, Acceptance contract, Output and engineering decisions — bê tông/đá dăm/thép/mối nối, làm tròn, loại trừ, không chọn hộ dữ liệu và phân biệt preview/khối lượng/đặt hàng.
- `.planning/PROJECT.md` § Current Milestone, Context, Constraints — một lõi, nguồn bất biến, KM122 chưa là bộ chuẩn.
- `.planning/STATE.md` § Current Position, Blockers/Concerns — trạng thái hiện hành và các việc số cống/hold-out/AGY còn mở; không dùng dòng lịch sử chưa cập nhật làm quyết định mới.
- `.claude/CLAUDE.md` — Windows/Python, host/core, Decimal, nguồn và bảo vệ XLSM; phạm vi cống v1.1 theo roadmap hiện hành.
- `GEMINI.md` — routing AGY tới KCS MCP/CLI, không kernel ngoài lõi hoặc scratch tại home.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/09-CONTEXT.md` — D-01..16: phạm vi theo cấu kiện, quy ước vùng/cột, sửa/lưới/ô, extraction khác operand, hiệu lực theo hash.
- `.planning/phases/10-clear-scan-ocr-and-uncertainty/10-CONTEXT.md` — OCR vào cùng luồng bằng chứng/duyệt, nguyên gốc trước sửa, không đoán số và truy nguồn raster.
- `.planning/phases/08-carryover-gates-and-agy-tracer/08-CONTEXT.md` — proposal khác approval, tiếp đúng run, provenance người thật; override đóng carryover không được suy rộng sang cống.

### Research tham chiếu — kiểm lại trên nguồn hiện hành
- `.planning/research/FEATURES.md` § Seven jobs, Culvert quantities, Human-review checkpoints — đầu mối công thức cấu kiện, ký hiệu thép/lookup kg/m, vật liệu mối nối và các dòng điều chỉnh. Các cách ưu tiên “if time” trong research cũ không hạ các CUL bắt buộc đã được duyệt.
- `.planning/research/PITFALLS.md` — số/đơn vị/cấu kiện, nhầm phạm vi, bảng/cache/nguồn và độ chính xác có kiểm chứng.
- `.planning/research/ARCHITECTURE.md` — định hướng luồng bằng chứng–tính–đối chiếu; kiểm code hiện hành, tên module dự kiến không phải code đã có.
- `.planning/research/SUMMARY.md` — bối cảnh phát triển KM122 và các khoảng trống nghiệp vụ, không phải sign-off.

### Bộ nguồn phát triển chỉ đọc
- `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` — nguồn bản vẽ; tập trang/vùng và các số phải được xác nhận, không tự chọn trang từ research.
- `templates/betong-cong-km122+000/02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` — công thức/tham chiếu bê tông và đá dăm; `_Chuan` không là thẩm quyền.
- `templates/betong-cong-km122+000/02 Khoi luong CH KM122+000 (1).xlsx` — đầu mối bảng thép/mối nối; kiểm identity, vai trò và phạm vi từng sheet/vùng.
- `templates/betong-cong-km122+000/Don_dat_hang_KM122+000_1_sheet.xlsx` — tham chiếu **vai trò đặt hàng**, không thay số bóc tách hoặc kg/m đã duyệt.

### Nguồn bổ sung được phát hiện khi scout — chưa được chọn vào run
- `templates/moi-noi/02 Khoi luong moi noi CH KM122+000.xlsx`.
- `templates/moi-noi/02 Khoi luong moi noi CH KM122+000_Chuan.xlsx`.
- `templates/moi-noi/02 Khoi luong CH KM122+000 (1).xlsx`.
- `templates/moi-noi/BG 566 - Thanh D25, ống D42, TCS, BCN 25.6.26.pdf`.

Bốn file bổ sung mới được xác nhận **tồn tại**, chưa đọc nội dung hoặc xác nhận có bảng kg/m/hệ số cần thiết. Có thể khảo sát chỉ đọc làm đầu mối research; không tự thêm làm nguồn run, suy nguồn nào đúng hoặc dùng báo giá/đơn vị mua làm đáp án. D-07 chỉ cho đề xuất bảng kg/m từ tập tài liệu người dùng đã chọn.

### Hợp đồng code và kiểm tra kế thừa
- `src/kcs_core/culvert.py`, `src/kcs_core/ops.py` — evidence/convention/operand views và thao tác chung hiện hành; điểm vào cho takeoff.
- `src/kcs_core/profile.py`, `src/kcs_core/run.py`, `src/kcs_core/result.py`, `src/kcs_core/audit.py` — hash, provenance, source guard, lịch sử và phân loại quyết định.
- `src/kcs_cli/main.py`, `src/kcs_mcp/server.py` — adapter mỏng; không tính lại trong driver.
- `tests/test_culvert_evidence.py`, `tests/test_ops.py`, `tests/test_kcs_mcp.py` — mẫu kiểm bằng chứng/hiệu lực/envelope/parity; không thay kiểm khối lượng cống hoặc bằng chứng AGY thật.
- `tests/golden/k95_km30620_km30800.json`, `tests/golden/k98_km30087_km30220.json` — golden nền cần giữ, không làm đáp án hoặc điều kiện domain cống.

Không có SPEC.md/ADR riêng hoặc tài liệu bên ngoài mới do người dùng cung cấp cho Phase 11. `11-DISCUSSION-LOG.md` chỉ là nhật ký cho con người, không phải đầu vào bắt buộc của researcher/planner.

</canonical_refs>

<code_context>
## Existing Code Insights

Khảo sát chỉ đọc, không chạy test, không mở nguồn binary hoặc host. Chưa tìm thấy bộ tính khối lượng cống trong source hiện hành; có evidence/operand và bộ tính nền. Các đầu mối dưới đây cần tái dùng có chọn lọc, không phải chứng nhận CUL đã đạt.

### Reusable Assets
- `src/kcs_core/culvert.py:2661–2737` — `_operand_view_path`, `operand_view`, `write_operand_view`, `_operand_token`: artifact `run/culvert/operands/{evidence_id}.json` chứa evidence hash, convention hash và danh sách field cụ thể, không phải một record khối lượng có nghĩa sẵn. Đường artifact có guard ID/containment.
- `src/kcs_core/ops.py:2152–2257` — `op_culvert_operand_approve` đã ghi rõ Phase 11 tiêu thụ persisted operand view; kiểm nguồn, convention hiện hành, field thuộc evidence/đã extract-confirmed và conflict group trước khi ghi token. Takeoff phải resolve lại giá trị/ngữ nghĩa và hiệu lực hiện tại, không chỉ thấy file view là coi đã đủ quyền.
- `src/kcs_core/culvert.py` — `load_evidence`, `evidence_field_ids`, `extract_confirmed_fields`, `conflict_state`: đầu mối dùng chung cho field/grid/cell. Toán hạng từ OCR và vector/XLSX phải đi cùng đường eligibility, không tách kernel.
- `src/kcs_core/profile.py` — `summary_hash`, `token_valid`, `official_provenance`; `src/kcs_core/run.py` — `verify_sources`; `src/kcs_core/result.py` — `write_approvals`. Tái dùng ràng buộc nội dung, không suy actor authenticity chỉ từ reviewer string.

### Established Patterns
- `src/kcs_core/ops.py` — `envelope`, `exit_code`, `op_pending`; `src/kcs_core/audit.py` — phân loại quyết định theo gate/content. Gate/phạm vi kết quả cống mới phải có pending/hiệu lực đúng nghĩa, không rơi vào gate nền. Audit pack đầy đủ vẫn Phase 12.
- `src/kcs_core/reconcile.py:41–55` — `ReconcileRow` chứa station, nền/prior/current/remaining; **không tái dùng nguyên type này** cho takeoff. Chỉ tham khảo mẫu Decimal, named errors, trace operands và không biến thiếu thành 0.
- `src/kcs_core/golden.py` — `GoldenProfile` là chính sách nền; không dùng làm chính sách cống. D-13 cần quy tắc theo đơn vị/bước tính đã duyệt, không một hằng số 2dp dùng toàn bộ domain.

### Integration Points and Gaps
- `src/kcs_cli/main.py` nhóm `culvert` và `src/kcs_mcp/server.py` nhóm `culvert_*` hiện dừng ở bằng chứng/duyệt toán hạng, chưa có takeoff. Thao tác mới phải nối tới shared `op_*` ngay trong phase này.
- `src/kcs_core/culvert.py:2566–2658` — `_convention_columns` chỉ **đề xuất tự động** mm/m, phần khác là unknown; `approve_conventions` duyệt payload đang lưu. Không suy từ tập giá trị đề xuất rằng cả hệ thống cấm đơn vị khác. Research phải kiểm đường sửa/chuẩn hóa/xác nhận thực để hỗ trợ kg/m, m³, kg/tấn và đơn vị mối nối, không tự nới ngữ nghĩa hoặc điền mặc định.
- `SCOPE_COMPONENTS` trong `src/kcs_core/culvert.py` là nhóm bằng chứng (`body`, `headwall`, `lining`, `joint`, `unclassified`), chưa thay identity/loại vật liệu/đầu thượng-hạ/đốt của dòng tính. Đặc biệt nhóm lining không đủ để phân biệt C16, C8 và đá dăm.
- Mapping nguồn → vai trò toán hạng → công thức có tên → kết quả/đơn vị → quyết định là phần mới cần làm rõ trong research/planning. Không xây evaluator Excel hoặc lấy cached total làm shortcut; công thức/đầu vào không hỗ trợ phải hiện chỗ thiếu.
- Chưa có golden cống được duyệt. Có thể viết test công thức/biên/hiệu lực bằng ca tổng hợp có ghi vai trò; không sao số mâu thuẫn của `_Chuan.xlsx` thành expected được cho là kỹ sư đã duyệt. Đóng bộ tham chiếu vẫn REC-03 ở Phase 12.

</code_context>

<specifics>
## Specific Ideas

- Luồng mong muốn: `toán hạng hiện hành → đề xuất cấu kiện/phạm vi/công thức + binding nguồn → kiểm/sửa/xác nhận → tính đủ điều kiện → số chưa làm tròn nếu quy tắc còn chờ → bảng quy tắc có căn cứ và duyệt → phiếu kết quả + chênh làm tròn → duyệt nhóm dòng theo cấu kiện`.
- Phiếu bê tông gọn nhưng có thể mở tới: nhóm/mã đốt → mỗi đốt × số đốt → phần cộng/trừ → tên tham số/đơn vị → file/hash/trang/vùng/ô. Không cộng dòng cha và dòng diễn giải như hai khoản.
- Phiếu thép: cấu kiện → ký hiệu → biến thể dài cắt/số thanh → số cấu kiện → mét → bảng kg/m có nguồn/phiên bản → kg; tổng hợp theo đường kính có kg/tấn. Không tự áp bảng cốt thép cho ống rỗng hoặc vật liệu khác chỉ vì có đường kính.
- Phiếu mối nối: loại mối + danh sách vị trí → vật liệu/quy cách mỗi mối × số mối → lượng gốc → quy tắc chuyển đơn vị được duyệt → lượng sau đổi. Quy cách thương phẩm/hao hụt và số mua không thay lượng bóc tách.
- Các ca C30 `1043.150 / 886.076 / 346.055`, đá dăm `83.190 / 83.20`, C25 một/cả hai đầu, sheet 2×2, thiếu kg/m và dòng điều chỉnh là **đầu mối cần báo/kiểm theo nguồn**, không số được chọn trong discussion. Không hợp thức hóa bằng khớp tổng.
- Không có hold-out mới, bảng kg/m, bảng quy đổi hoặc quy tắc số cụ thể được người dùng giao/duyệt trong buổi này. Ví dụ hình học/đơn vị trong câu hỏi là ví dụ cách trình, không approval toán hạng.

</specifics>

<deferred>
## Deferred Ideas

Không có ý tưởng mới ngoài phạm vi được yêu cầu. Đối chiếu/giải mâu thuẫn/đóng golden, bảng vật tư–đặt hàng, xuất Excel/PDF DRAFT/OFFICIAL và audit pack vẫn Phase 12; hold-out và AGY E2E đầy đủ vẫn Phase 13. Quy tắc số mua phải được kiểm/duyệt theo CUL-07 và DOC-05 khi có nghiệp vụ đặt hàng, không dùng chúng để sửa khối lượng Phase 11.

Các phương án trình bày không được chọn không phải cam kết xây thêm sau. Không mở rộng cống mọi loại hoặc thêm tính M100/móng giật cấp C25; chỉ ghi loại trừ có nguồn như yêu cầu đã chốt.

</deferred>

---

*Phase: 11-culvert-takeoff*
*Context gathered: 2026-09-15*
