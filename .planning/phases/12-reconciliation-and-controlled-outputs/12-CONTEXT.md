# Phase 12: Reconciliation and Controlled Outputs - Context

**Gathered:** 2026-09-17
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 12 cung cấp đối chiếu BVTC–bóc tách theo dòng/phạm vi, quyết định xử lý mâu thuẫn có căn cứ, bộ tham chiếu cống có phiên bản, bảng khối lượng/đối chiếu và vật tư/đặt hàng XLSX + PDF, cổng DRAFT/OFFICIAL và audit pack cống. Yêu cầu chủ trì: `REC-01`..`REC-03`, `DOC-04`..`DOC-07`, `AUD-03`.

Tiêu thụ bằng chứng, toán hạng, công thức, kết quả và quyết định hiện hành của Phase 09–11; không xây lại extractor/takeoff hoặc áp AEA nền cho cống. Mọi operation mới nối qua cùng lõi CLI/MCP ngay khi thêm. Giữ regression K95/K98 và bảo vệ nguồn/XLSM, nhưng không bắt run cống có fixture hoặc artifact nghiệp vụ nền không liên quan.

Không thêm bộ biểu mẫu nghiệm thu cống đầy đủ, tối ưu cắt thanh/ống, quản lý kho/đơn mua hàng tổng quát, loại cống mới, tính M100 hoặc móng giật cấp C25. Hold-out độc lập, đo chất lượng và AGY E2E đầy đủ vẫn Phase 13; việc đó không miễn các checkpoint cần cho chức năng Phase 12.

Buổi này chốt **cách làm**, không duyệt số liệu KM122, phạm vi thực, điều chỉnh, hệ số hao hụt, chiều dài thương phẩm, quy tắc số mua hoặc bộ golden. Chỉ đọc tài liệu/scout code và ghi planning; không chạy takeoff/test nghiệp vụ, mở host hoặc sửa nguồn. Không suy rộng override carryover Phase 08 thành quyền duyệt cống.

</domain>

<decisions>
## Implementation Decisions

### Ghép dòng đối chiếu
- **D-01:** Công cụ **đề xuất cặp/nhóm dòng BVTC–bóc tách rồi trình người dùng duyệt**, dựa trên danh tính cấu kiện, vật liệu, đơn vị và phạm vi, kèm nguồn hai phía. Cho giữ, sửa hoặc bỏ đề xuất; chưa rõ thì để chờ. Không ghép theo số gần nhau, tên file `_Chuan`, hoặc tổng mong muốn; ghép được không có nghĩa đã giải chênh lệch hay chọn bên đúng.
- **D-02:** Nếu BVTC có một dòng tổng còn bóc tách có nhiều dòng chi tiết **cùng phạm vi**, trình **tổng kèm dòng con**: tổng BVTC ↔ tổng nhóm bóc tách với danh sách thành viên cụ thể để kiểm/duyệt. Từng dòng con vẫn truy được, không phân bổ ngược tổng BVTC thành số thiết kế giả cho từng dòng, không cộng trùng cha–con. Phải nói rõ mức đối chiếu là nhóm, không tuyên bố từng dòng con đã có đối chứng BVTC riêng.
- **D-03:** Điều chỉnh có căn cứ riêng và đã được duyệt nằm ở **cột riêng**: BVTC, bóc tách hình học, điều chỉnh, số sau điều chỉnh, cùng căn cứ/quyết định. Không ghi ngược vào hình học, không tạo dòng bù chỉ để khớp tổng, không tự chấp nhận điều chỉnh quan sát trong workbook. Cột sau điều chỉnh không tự thay số BVTC, takeoff, expected value hay cơ sở mua; vai trò sử dụng phải rõ trong quyết định tương ứng. Giữ được chênh lệch hai phía ban đầu.
- **D-04:** Cho **duyệt nhóm các dòng có cùng nguyên nhân/căn cứ**, với danh sách dòng và tác động từng dòng hiện rõ; người dùng có thể bỏ chọn phần chưa rõ. Mỗi dòng vẫn giữ trạng thái, nguồn và liên kết quyết định riêng. Không áp quyết định sang dòng mới/nội dung đã đổi, không dùng một ghi chú chung để đóng mọi mâu thuẫn trong run.

### Vật tư/đặt hàng
- **D-05:** Chọn và duyệt **cơ sở BVTC hoặc bóc tách theo nhóm vật liệu**, ví dụ bê tông, thép, mối nối. Mỗi dòng mua ghi rõ cơ sở, giá trị nguồn và phạm vi sử dụng; không pha hai cơ sở trong cùng dòng. Buổi này chưa chọn cơ sở cụ thể cho bất kỳ nhóm KM122 nào; số đặt hàng trong workbook tham chiếu không tự cấp quyết định này.
- **D-06:** **Gom nhu cầu trong toàn phạm vi đã xác nhận theo vật liệu/quy cách**, chỉ gộp các phần cùng đơn vị, cơ sở và quy tắc mua; một dòng mua kèm danh sách cấu kiện đóng góp. Khác quy cách/cơ sở thì tách; không gom BVTC với takeoff, không cộng hai biểu diễn đơn vị của cùng một lượng. Quy tắc và bước làm tròn khi gom vẫn cần căn cứ/duyệt thực tế, không được chốt ngầm bằng quyết định bố trí nhóm này.
- **D-07:** Công cụ **khảo sát tập tài liệu đã chọn và đề xuất bảng hao hụt, quy cách thương phẩm, quy đổi/làm tròn số mua**, có nguồn, phạm vi áp dụng và ví dụ tác động để người dùng sửa/duyệt. Thiếu căn cứ thì để thiếu; không mặc định hao hụt 0%, chiều dài thanh/ống hoặc một công thức `ROUNDUP` từ hồ sơ chưa duyệt. Không tự tìm nguồn bên ngoài hoặc thêm tài liệu vào run.
- **D-08:** **Kiểm/chốt kết quả mua theo từng nhóm vật liệu**, trình lượng gốc → hao hụt/quy đổi → số mua và phần dư do làm tròn có thể kiểm. Nhóm thiếu vẫn chờ; duyệt một nhóm không làm cả bảng đủ điều kiện OFFICIAL. Phần dư số học không được mô tả là phương án cắt tối ưu hoặc chứng minh cắt đủ từng chi tiết; chỉ áp phương pháp/quy tắc đã có căn cứ và được duyệt.

### Bố cục Excel/PDF
- **D-09:** Bàn giao **hai workbook riêng**: một XLSX khối lượng + đối chiếu, một XLSX vật tư/đặt hàng. **Mỗi workbook có PDF tương ứng**; cùng mã lần xuất/phiên bản và liên kết audit để không lẫn số mua với số thiết kế/bóc tách. Đây là các file đầu ra mới, không ghi lại các workbook nguồn.
- **D-10:** Workbook khối lượng **mở bằng tổng hợp**: phạm vi, trạng thái và tổng theo vật liệu; sau đó đối chiếu, rồi chi tiết cấu kiện. Tổng chưa đầy đủ phải có nhãn rõ và dẫn tới phần còn thiếu, không được xuất một con số trông như tổng toàn cống bằng cách bỏ dòng bị chặn.
- **D-11:** Bộ XLSX/PDF có **phụ lục đủ để kiểm trên bản in**: dòng chính mang mã tham chiếu và nguồn ngắn; sheet/phần phụ lục trong cùng workbook/PDF chứa công thức, toán hạng, đơn vị, quy tắc và file/trang/vùng/ô. Audit JSON vẫn đi kèm nhưng không phải nơi duy nhất chứa diễn giải. Không cần nhúng toàn bộ tài liệu nguồn hoặc xây Excel formula engine; mọi số vẫn từ cùng lõi đã kiểm.
- **D-12:** **Bảng rộng ưu tiên A3 ngang**, giữ BVTC/bóc tách/điều chỉnh/chênh lệch cùng dòng khi bố trí; lặp tiêu đề khi sang trang. Không ép toàn bảng vào một trang hoặc thu chữ quá nhỏ. Khổ in của bảng ngắn, tên sheet, font, độ rộng cột và cách ngắt trang cụ thể là chi tiết planning; phải giữ đơn vị, identity và mã tham chiếu kiểm được.

### Chốt chuẩn, phát hành
- **D-13:** Sau các lượt kiểm/duyệt nhóm, **đóng một bộ tham chiếu có phiên bản cho toàn phạm vi bắt buộc của run**, gồm nguồn, phạm vi, số đối chứng có locator, quy tắc và các quyết định liên quan. Còn thiếu thì giữ đang chuẩn bị, không đóng nhiều bộ một phần rồi gọi toàn cống là golden. Expected value phải có vai trò và căn cứ đã kiểm; không lấy filename, số mua hoặc mâu thuẫn chưa giải làm thẩm quyền. Bộ tham chiếu phát triển không tự thành hold-out độc lập.
- **D-14:** **Phát hành OFFICIAL nguyên bộ một lượt**: hai XLSX, hai PDF và audit cùng phiên bản. Khi một phần xuất/kiểm lỗi thì cả lượt chưa là OFFICIAL; không bàn giao một phần dưới nhãn đủ bộ. Bản đã phát hành trước nguyên vẹn; các artifact làm việc/chẩn đoán không được tự nâng thành chính thức. Không cần framework giao dịch tổng quát, nhưng kết quả bàn giao phải giữ tính trọn bộ này.
- **D-15:** **Hai bước duyệt riêng**: (1) chốt nguồn/số đối chứng/quy tắc của bộ tham chiếu; (2) kiểm đúng bộ XLSX/PDF/audit sẽ bàn giao rồi duyệt phát hành. Chốt bộ tham chiếu không tự cấp quyền phát hành file. Quyết định phát hành gắn đúng nội dung và bộ file đã trình; chạy lại/xuất lại hoặc đổi file không thừa hưởng quyền một cách ngầm định.
- **D-16:** DRAFT **được hiện giá trị nguồn/đề xuất và preview được phép để kiểm**, nhưng phải phân biệt rõ với số đã duyệt, có watermark và danh sách chưa giải **trong workbook/PDF**, cùng trạng thái audit; không chỉ thêm chữ DRAFT vào tên file. Quyền xem không cấp quyền tính từ toán hạng chưa đủ điều kiện, tự duyệt số hoặc đưa số chờ vào tổng đã chấp thuận. Dòng/phạm vi thiếu vẫn hiện, không thành 0.

### Hợp đồng kế thừa — không mở lại để lựa chọn
- Một `kcs_core` cùng shared operations/envelope cho CLI/MCP; AGY chỉ điều phối theo `GEMINI.md`. Không kernel thứ hai, nested MCP, web app, cloud OCR hoặc gửi hồ sơ ra ngoài. Không đợi Phase 13 mới nối các thao tác Phase 12 vào hai driver.
- File nguồn bất biến, hash gốc không re-baseline; nguồn đổi/mất chặn phần phụ thuộc. Không ghi đè đầu ra đã chấp thuận. KCS XLSM giữ đường Excel COM, không openpyxl save; XLSX mới và PDF xuất từ chính workbook đầu ra phải khớp nội dung/vùng in.
- Các số phải truy được tới hash nguồn, trang/vùng/ô, cấu kiện/phạm vi, vai trò toán hạng, công thức, chuyển đơn vị, làm tròn và quyết định. Trích đúng nguồn, đủ điều kiện làm toán hạng, duyệt cách tính, giải mâu thuẫn, chốt tham chiếu và duyệt phát hành không phải cùng một hành động.
- Thay nguồn, tập trang/vùng, nội dung, đơn vị, nhóm dòng, công thức, bảng kg/m, quy tắc mua/làm tròn, điều chỉnh, kết quả hoặc file xuất thì kiểm lại hiệu lực quyết định phụ thuộc. Giữ lịch sử append-only, phần không đổi còn hợp lệ và preview trước–sau; chạy lại không phải đồng ý. Không bỏ conflict hoặc đổi nhãn vai trò để lách cổng.
- Reviewer string, driver hay metadata agent tự truyền không chứng minh người thật xác nhận. Không nâng `agent_param`/`human_confirmed: false` thành sign-off; chưa có bằng chứng cần thiết thì giữ chờ, không mượn override Phase 08.
- OFFICIAL chỉ khi **toàn bộ phạm vi bắt buộc** có dữ liệu, quyết định hiện hành và kiểm tra đạt; critical chưa giải thì chặn. Không bỏ các dòng/phạm vi bắt buộc để vượt cổng, không có đường bypass qua CLI/MCP. DRAFT được cho phép không có nghĩa có thể bỏ source/integrity guards.
- Giữ các quyết định Phase 11: gộp đốt có identity; phần cộng/trừ không cộng trùng cha–con; C25/C16 tách thượng/hạ lưu; C8 tách đá dăm; thép giữ ký hiệu/biến thể và kg/m được duyệt; mối nối giữ quy cách/đơn vị gốc. Số thiếu, mơ hồ, mâu thuẫn không thành 0; không suy hao hụt/neo/nối chồng hay số lượng để đủ bảng.
- Decimal trung gian và JSON strings; quy tắc cống riêng theo đơn vị/bước tính đã duyệt, không mặc định `GoldenProfile` nền 2dp. Giữ cặp tổng theo quy tắc/tổng các dòng hiển thị và chênh làm tròn của Phase 11; không dùng dung sai hay dòng điều chỉnh để che khác biệt hoặc lỗi chữ số.
- Vữa M100, móng giật cấp C25 và phần ngoài phạm vi giữ `observed_out_of_scope` cùng locator, không là dòng 0 hoặc khoản được cộng. C30 `1043.150 / 886.076 / 346.055`, đá dăm `83.190 / 83.20`, phạm vi hai đầu, sheet 2×2 và dòng điều chỉnh là các **ca cần kiểm/giải quyết**, chưa có đáp án được chọn ở đây.
- Thiếu hold-out độc lập/đáp án đã kiểm vẫn `accuracy_not_demonstrated`. Các ngưỡng nghiệm thu đã khóa không phải kết quả đo; code/golden tổng hợp hoặc đóng context không thay phê duyệt nghiệp vụ, kiểm chứng AGY thật hay nghiệm thu milestone.

### Claude's Discretion
- Không có lựa chọn sản phẩm bổ sung được giao “tùy ý”. Research/planning chọn cách nhỏ nhất phù hợp 16 quyết định: module/schema/ID, tên operation/artifact/sheet, khóa ghép theo ngữ nghĩa, biểu diễn trạng thái, quy ước dấu chênh lệch có nhãn, cách lưu phiên bản và cơ chế phát hành trọn bộ.
- Tái dùng results/evidence/rules, source guards, content hash, ledger, pending và adapter hiện có. Phân biệt domain ở gate/audit, không gọi nguyên `ReconcileRow`, AEA, `GoldenProfile` hoặc golden gate nền cho cống. Không chốt một framework/ledger mới chỉ vì scout nêu đường dẫn ví dụ.
- Phiếu đề xuất/kiểm/duyệt dùng khả năng AGY/CLI/artifact đã kiểm chứng, không giả định canvas mới. Ưu tiên stdlib/dependency và native Excel sẵn có; không thư viện báo cáo/rounding/framework mới nếu không cần. Bố cục cụ thể không được làm mất watermark, phụ lục, các dòng chưa giải hoặc chữ dễ đọc.
- Không tự giải số liệu KM122, chọn nguồn thắng, đặt expected values hoặc duyệt hệ số để hoàn tất ca mẫu. Không cần quản lý kho, lịch sử mua hàng, tối ưu cắt, evaluator Excel tổng quát hay registry vật tư liên dự án cho phạm vi này.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.** Quyết định/yêu cầu hiện hành thắng research và trạng thái lịch sử. Các file mẫu chỉ là nguồn phát triển; không suy từ tên file hoặc ví dụ ra approval.

### Phạm vi và quyết định đã khóa
- `.planning/ROADMAP.md` § Phase 12, Phase 13, Ràng buộc kỹ thuật xuyên phase — tám yêu cầu Phase 12, giới hạn nghiệm thu Phase 13, nối CLI/MCP trong phase.
- `.planning/REQUIREMENTS.md` § F, G, Acceptance contract, Output and engineering decisions — REC/DOC/AUD, nguồn đối chứng, cổng OFFICIAL và giới hạn DRAFT.
- `.planning/PROJECT.md` § Current Milestone, Context, Constraints, Key Decisions — nguồn bất biến, một lõi, phân biệt thiết kế/bóc tách/mua, bộ KM122 chưa duyệt.
- `.planning/STATE.md` § Current Position, Blockers/Concerns — tình trạng hiện hành, phụ thuộc Phase 11 và việc nghiệm thu còn mở; không lấy dòng lịch sử cũ để mở lại carryover đã có override riêng.
- `.claude/CLAUDE.md` — môi trường Windows/Python, host/core, Decimal, nguồn và bảo vệ XLSM; phạm vi cống theo roadmap v1.1 hiện hành.
- `GEMINI.md` — routing AGY tới KCS MCP/CLI/host, không tính ngoài lõi hoặc nested MCP.
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/09-CONTEXT.md` — identity/phạm vi, vùng/cột, trích đúng khác đủ điều kiện dùng tính, sửa/duyệt và hiệu lực.
- `.planning/phases/10-clear-scan-ocr-and-uncertainty/10-CONTEXT.md` — OCR vào cùng luồng bằng chứng, giữ bản gốc trước sửa, locator và thiếu/không chắc.
- `.planning/phases/11-culvert-takeoff/11-CONTEXT.md` — D-01..16 và đầu ra Phase 11 bàn giao; nhóm đốt, parts, thép/kgm, đơn vị mối nối, rounding, duyệt phạm vi.

### Code và phụ thuộc đã ghi nhận
- `src/kcs_core/takeoff.py`, `src/kcs_core/culvert.py` — kết quả/công thức/rule/exclusions, bằng chứng/convention/operand; kiểm code hiện hành trước khi tái dùng.
- `src/kcs_core/ops.py`, `src/kcs_core/audit.py`, `src/kcs_core/profile.py`, `src/kcs_core/run.py`, `src/kcs_core/result.py` — shared operation, pending, hash/provenance/ledger/source guard và phân loại quyết định.
- `src/kcs_core/dossier.py`, `src/kcs_core/office.py`, `src/kcs_core/golden_gate.py`, `src/kcs_core/reconcile.py` — mẫu xuất/gate/audit nền; không nhập nguyên semantics nền vào cống.
- `src/kcs_cli/main.py`, `src/kcs_mcp/server.py` — adapter tới cùng shared operations.
- `.planning/phases/11-culvert-takeoff/11-PATTERNS.md` — analog triển khai; đối chiếu code hiện hành.
- `.planning/phases/11-culvert-takeoff/11-REVIEW.md`, `.planning/phases/11-culvert-takeoff/11-VERIFICATION.md` — các warning/advisory đã ghi nhận, đặc biệt conflict lưới và sửa role mua; không coi technical verification là nghiệm thu dữ liệu.
- `.planning/milestones/v1.0-phases/05-kcs-dossier-export/05-05-SUMMARY.md`, `.planning/milestones/v1.0-phases/05-kcs-dossier-export/05-SECURITY.md` — lịch sử workaround xuất PDF và cảnh báo artifact staging; không sao chép hành vi chọn file theo mtime hoặc coi file chưa kiểm là đủ quyền.
- `.planning/milestones/v1.0-research/STACK.md` — tài liệu được code Office dẫn; chỉ bối cảnh lịch sử, không thay kiểm API/host hiện hành.

### Research tham khảo — không là đáp án
- `.planning/research/FEATURES.md` § Seven jobs, Reconciliation/Procurement, Human-review checkpoints — các ca điều chỉnh/phạm vi/số mua và công thức quan sát; chưa là quyết định kỹ sư.
- `.planning/research/PITFALLS.md` — nhầm nguồn, đơn vị, phạm vi, bảng/cache và thước đo chất lượng.
- `.planning/research/ARCHITECTURE.md` — định hướng evidence–takeoff–reconcile–output; tên module dự kiến không phải code đã tồn tại.

### Bộ nguồn phát triển chỉ đọc
- `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` — BVTC phát triển; trang/vùng và số cần kiểm/duyệt thực.
- `templates/betong-cong-km122+000/02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` — đầu mối bê tông/đá dăm/đối chiếu/điều chỉnh; `_Chuan` không là thẩm quyền.
- `templates/betong-cong-km122+000/02 Khoi luong CH KM122+000 (1).xlsx` — đầu mối thép/mối nối, có các vấn đề identity/vai trò/phạm vi phải kiểm.
- `templates/betong-cong-km122+000/Don_dat_hang_KM122+000_1_sheet.xlsx` — ví dụ bảng đặt hàng; không thay BVTC/takeoff hoặc tự cung cấp quy tắc đã duyệt.

Các file bổ sung `templates/moi-noi/` được liệt kê đầy đủ trong `11-CONTEXT.md` vẫn chỉ là đầu mối research, chưa được chọn vào run hoặc xác nhận làm nguồn hệ số. Buổi này không cung cấp nguồn mới, SPEC.md/ADR riêng hoặc tài liệu bên ngoài mới. `12-DISCUSSION-LOG.md` chỉ dành cho con người, không phải đầu vào bắt buộc của researcher/planner.

</canonical_refs>

<code_context>
## Existing Code Insights

Scout chỉ đọc; không chạy test nghiệp vụ, mở workbook/PDF nguồn hoặc host. Các điểm dưới đây là đầu mối tái sử dụng/kiểm trong research, không chứng nhận Phase 12 đã có hoặc đã đạt. Chưa có luồng đối chiếu/xuất/audit cống đầy đủ trong phạm vi khảo sát.

### Reusable Assets
- `src/kcs_core/takeoff.py:1492–1582` — `compute()` ghi `run/culvert/takeoff/results.json`; kết quả mang scope/status/unit/native quantity/rollup/đốt. Tái dùng làm phía bóc tách, không tính lại trong writer. Phải kiểm độ mới và dependency, không chỉ thấy results.json là dùng được.
- `src/kcs_core/takeoff.py:171–184,525–580` — paths cho lines/results/rules/exclusions và các ghi nhận ngoài phạm vi/adjustment_note. Dùng nguồn ghi nhận sẵn có cho REC-02; một adjustment_note hiện có không tự là điều chỉnh số đã được duyệt.
- `src/kcs_core/takeoff.py:104` và `src/kcs_core/ops.py:2541–2677` — bảng `kgm`, `conversion`, `rounding`, mẫu propose/discover/approve. Là analog cho bảng mua, không suy các rule đó đã bao phủ hao hụt/stock hoặc dùng rounding nền.
- `src/kcs_core/profile.py`, `src/kcs_core/run.py`, `src/kcs_core/result.py` — summary_hash/token_valid/official_provenance, verify_sources và ledger. `takeoff.py:151–168` tái dùng containment guards của `pdfimg`; giữ boundary này ở artifact mới.

### Established Patterns
- `src/kcs_core/ops.py:2433–2461,1369–1388` và `src/kcs_core/audit.py:385–387,491–496` — duyệt takeoff theo scope, pending và phân loại theo hash. `approve_group` tại `takeoff.py:1628` hash group **lines.json**, không phải bộ file phát hành/results.json; không coi token đó đã cấp quyền chốt tham chiếu hoặc OFFICIAL.
- `src/kcs_core/dossier.py:118–200,299–332` — mẫu bảng kiểm DRAFT và kiểm điều kiện ghi. Hành vi nhãn tiêu đề/tên file nền không tự đáp ứng watermark + danh sách chưa giải của DOC-07/D-16.
- `src/kcs_core/office.py:22–183` — boundary COM cho fill/recalc/layout/PDF. Scout ghi nhận helper PDF hiện dùng `SaveAs` với `FileFormat=57`, có lịch sử workaround trong 05-05-SUMMARY; researcher phải kiểm đường xuất COM thực, DOC-06 và hợp đồng vùng in/nội dung, không biến workaround cũ thành lựa chọn API người dùng đã chốt. Không xây renderer PDF ngoài Excel.
- `src/kcs_core/audit.py:312–341,581–641` và `src/kcs_core/golden_gate.py:233–323` — audit/gate accepted hiện còn điều kiện golden cả K95/K98. Cần đánh giá đủ theo domain cống nhưng giữ kiểm nguồn, quyết định, code/config và artifact liên quan; không bỏ toàn bộ safety checks hoặc yêu cầu tabular/fixture nền trong run cống.

### Integration Points and Known Dependencies
- Shared `op_*` trong `src/kcs_core/ops.py` là điểm tích hợp; nối `culvert` CLI tại `src/kcs_cli/main.py` và nhóm `culvert_*` MCP tại `src/kcs_mcp/server.py` trong chính Phase 12. Audit/pending phải hiểu gate mới, không rơi về gate diện tích nền.
- `src/kcs_core/reconcile.py` là đối chiếu nền theo station/prior/current/remaining, không là model REC-01 cống. Chỉ tham khảo Decimal, named error và trace; identity cống và hai phía BVTC–takeoff phải có đúng nghĩa theo D-01/D-02.
- `STATE.md` ghi Phase 11 còn warning **WR-04** về conflict_group của cell lưới không chặn operand và **WR-02** về `edit_lines set_role` không lặp guard purchase roles. Đây là phụ thuộc liên quan trực tiếp đến đối chiếu/đặt hàng/gate: research/planning phải kiểm để không đưa bypass vào bản chính thức. Chưa sửa hoặc xác minh lại trong discussion; không tự nhận toàn bộ backlog review làm tính năng Phase 12.
- Advisory Phase 11 về exclusions chỉ khớp scope_id và sum_parts phụ thuộc thứ tự cần được cân nhắc khi nhóm/đối chiếu/export. Không tin một fixture tình cờ có thứ tự/identity thuận lợi là bằng chứng tổng đã đầy đủ.
- Thiếu bộ tham chiếu kỹ sư duyệt vẫn là blocker dữ liệu riêng. Có thể triển khai và kiểm bằng ca tổng hợp có nhãn, không sao các tổng mâu thuẫn của KM122 thành expected được cho là đã được duyệt.

</code_context>

<specifics>
## Specific Ideas

- Luồng: `kết quả/bằng chứng hiện hành → đề xuất nhóm đối chiếu → kiểm/giải quyết theo dòng/căn cứ → chọn cơ sở và quy tắc mua → kiểm kết quả nhóm → chốt bộ tham chiếu đầy đủ → tạo/kiểm hai XLSX + hai PDF + audit → duyệt phát hành nguyên bộ`.
- Bảng đối chiếu nối được: mã nhóm/thành viên → BVTC + nguồn ↔ bóc tách + công thức/nguồn → chênh lệch → điều chỉnh có căn cứ riêng → số sau điều chỉnh → trạng thái/quyết định. Không có đối chứng chi tiết thì không bịa số BVTC cho dòng con.
- Bảng mua nối được: cơ sở đã chọn + cấu kiện đóng góp → vật liệu/quy cách/đơn vị → nhu cầu gốc → quy tắc có nguồn → lượng mua và chênh do quy đổi/làm tròn. Không đổi nhãn số mua thành khối lượng hình học/thiết kế.
- Hai workbook cùng lần xuất, có PDF đúng nội dung từng workbook và phụ lục kiểm được ngay trên giấy. DRAFT phân biệt giá trị đề xuất/preview/đã duyệt, không chỉ đổi tên file; OFFICIAL không phát hành nửa bộ khi một PDF còn lỗi.
- Không có hệ số, quy cách, giá trị điều chỉnh, số đối chứng, nguồn mới hoặc bộ hold-out nào được người dùng giao/duyệt trong 16 lựa chọn này.

</specifics>

<deferred>
## Deferred Ideas

Không có ý tưởng mới ngoài phạm vi được yêu cầu. Hold-out và AGY E2E đầy đủ vẫn Phase 13. Các phương án không được chọn (ghép tay là đường bắt đầu duy nhất, workbook chung, A4 là khổ ưu tiên, chốt tham chiếu từng phần hoặc phát hành từng cặp) không phải cam kết làm thêm sau.

Không mở rộng sang tối ưu cắt, tồn kho, quy trình mua hàng, mẫu nghiệm thu cống đầy đủ, M100/móng giật cấp C25 hoặc framework xuất hồ sơ tổng quát. Các kiểm tra cần để giữ source/approval/output an toàn không được coi là tính năng tùy chọn rồi bỏ qua.

</deferred>

---

*Phase: 12-reconciliation-and-controlled-outputs*
*Context gathered: 2026-09-17*
