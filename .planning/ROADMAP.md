# Roadmap: KCS Tool — v1.1 Khối lượng cống & PDF kiểm chứng

> **TRẠNG THÁI: ĐÃ DUYỆT (2026-09-09).** Người dùng đã duyệt roadmap 6 phase (08–13) và ánh xạ 38 yêu cầu v1.1. Chưa có plan thực thi, chưa triển khai hay nghiệm thu các phase. Bước tiếp theo là `/gsd-plan-phase 08`; phê duyệt roadmap không thay thế các checkpoint nghiệp vụ.

## Overview

v1.1 đưa kỹ sư KCS từ PDF vector hoặc scan rõ đến bảng khối lượng và vật tư cống có thể kiểm chứng, trong khi nền K95/K98 của v1 vẫn phải giữ nguyên làm hợp đồng regression. Lộ trình mở đầu bằng việc nhận diện lại các việc v1 chưa nghiệm thu (UAT D-16, lỗi calibration PDF nền, phân biệt MCP stdio với thao tác thật trong AGY) và thiết lập tracer AGY thật gọi KCS MCP tới một checkpoint có người duyệt. Sau đó, bằng chứng PDF vector và XLSX được trích kèm nguồn, có sửa/từ chối/duyệt từng trường trước khi thành toán hạng. Scan rõ và bảng raster đi bằng đường OCR cục bộ trong cùng milestone, không hoãn. Khối lượng bê tông C30/C25/C16/C8, đá dăm, cốt thép và vật liệu mối nối chỉ được tính từ toán hạng đã duyệt, bằng công thức có tên — không dùng AEA nền cho cống. Đối chiếu BVTC với bóc tách giữ nguyên mâu thuẫn để kỹ sư quyết, xuất khối lượng/vật tư/đặt hàng Excel + PDF với cổng DRAFT/OFFICIAL và audit pack theo domain cống. Cuối cùng, chất lượng PDF được đo trên bộ hold-out độc lập đã khóa (hoặc tuyên bố trung thực `accuracy_not_demonstrated`) và luồng đầy đủ chạy trong AGY thật với CLI/MCP cùng lõi, cùng số.

**Bối cảnh milestone:** v1 (Phase 01–07) đã lưu trữ nguyên trạng tại `.planning/milestones/v1.0-ROADMAP.md` và chưa nghiệm thu đầy đủ — không có release, không có tag. Việc chuyển tiếp chi tiết nằm ở `.planning/milestones/v1.0-CARRYOVER.md` (CARRY-01..04).

**Phase Numbering:**

- Tiếp số từ **Phase 08** sau Phase 01–07 đã lưu trữ; không đặt lại từ 1.
- Integer phases (08, 09, ...): công việc lập kế hoạch của milestone v1.1.
- Decimal phases (ví dụ 9.1): chèn khẩn sau khi đã lập kế hoạch, đánh dấu INSERTED.

## Phases

- [x] **Phase 08: Carryover Gates and AGY Tracer** - Khóa regression nền, nhận diện lại lỗi PDF nền còn mở, và lần đầu AGY thật gọi KCS MCP tới checkpoint có người duyệt (completed 2026-09-09)
- [x] **Phase 09: Vector PDF and XLSX Evidence** - Đề xuất có nguồn từ PDF vector và Excel cống, có sửa/từ chối/duyệt và hiệu lực quyết định (completed 2026-09-11)
- [x] **Phase 10: Clear-Scan OCR and Uncertainty** - Scan rõ và bảng raster qua OCR cục bộ có duyệt, dữ liệu không chắc chắn bị nêu thay vì bị đoán hộ (completed 2026-09-14)
- [x] **Phase 11: Culvert Takeoff** - Bê tông, đá dăm, cốt thép, mối nối theo cấu kiện từ toán hạng đã duyệt, không AEA (completed 2026-09-17)
- [x] **Phase 12: Reconciliation and Controlled Outputs** - Đối chiếu trung thực, xuất khối lượng/vật tư/đặt hàng Excel + PDF, cổng DRAFT/OFFICIAL và audit cống (completed 2026-09-19)
- [x] **Phase 13: Independent Acceptance and AGY E2E** - Đo chất lượng trên hold-out độc lập và luồng đầy đủ trong AGY thật với CLI/MCP cùng số (completed 2026-09-21)

## Phase Details

### Phase 08: Carryover Gates and AGY Tracer

**Goal**: Kỹ sư mở milestone v1.1 với nền K95/K98 vẫn đạt golden, các lỗi PDF nền còn mở được kiểm tra lại thật (không dựa vào báo cáo cũ), và lần đầu tiên thấy AGY thật kết nối KCS MCP, gọi được luồng nhỏ và dừng chờ một con người quyết định — bằng chứng duyệt gắn nội dung và hành động người thật, không phải tên reviewer do agent tự điền.
**Depends on**: Không (phase đầu của v1.1; kế thừa Phase 01–07 đã lưu trữ và CARRY-01..04)
**Requirements**: BASE-01, PDF-01, UAT-01, AGY-01, MAP-07
**Success Criteria** (what must be TRUE):

  1. Kỹ sư chạy lại regression golden K95/K98 (Km30+620–Km30+800 và Km30+087–Km30+220) trên code đã thêm hạ tầng cống và thấy vẫn khớp sau làm tròn; không có test nền bị bỏ qua, tắt hay xóa
  2. Kỹ sư tái kiểm tra các lỗi PDF nền được báo cáo trước đây (ví dụ trường hợp hai mốc cùng y có thể ghi `s_v="None"` rồi hỏng khi normalize) trên code hiện hành, phân loại lỗi còn đúng, và thấy calibration suy biến, thiếu mốc hay hình học chưa hợp lệ bị chặn bằng lỗi có hành động tiếp theo — không traceback, không số được chấp thuận, không đổi phương pháp AEA đã duyệt
  3. Kỹ sư hoàn tất UAT D-16 trên cùng mặt cắt, cùng loại/phạm vi DWG–PDF và raster twin, xác nhận tỷ lệ/tim/cao độ/hình học, lưu số đối chiếu và hash nguồn không đổi cùng bằng chứng duyệt nghiệp vụ thật; thiếu bằng chứng này thì UAT-01 và Phase 08 chưa hoàn thành, vẫn `human_needed` — chỉ ghi trạng thái chờ hoặc chạy auto-run không đạt tiêu chí này
  4. Kỹ sư thấy trong phiên AGY thật: danh sách tool KCS MCP được khám phá, và một luồng nhỏ tạo run → đọc nguồn/kiểm tra → checkpoint dừng có hành động tiếp theo chạy được, với bằng chứng (log/kết quả) xuất phát từ AGY và xử lý đúng đường dẫn/tên tiếng Việt trên Windows; client stdio độc lập hoặc unit test không được tính là bằng chứng này
  5. Kỹ sư thấy mọi bằng chứng duyệt ghi nội dung/hash của nội dung được duyệt và hành động của người thật; agent tự gọi approve hoặc tự điền reviewer không được hệ thống chấp nhận làm xác nhận con người

**Plans**: 5/5 plans complete
**Wave 1**

- [x] 08-01-PLAN.md — Wave 1: baseline regression evidence (BASE-01) + CR-01 tracer: fail-closed calibration from MCP tool to core (PDF-01)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 08-02-PLAN.md — Wave 2: WR-01..WR-07 carryover fixes re-verified RED-first across area.py / pdfimg.py / ops.py (PDF-01)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 08-03-PLAN.md — Wave 3: human_evidence mechanism on official_provenance + op_pdf_reject/op_pending/op_host_probe + CLI parity; blocking-human pydantic legitimacy gate (MAP-07)

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 08-04-PLAN.md — Wave 4: MCP tool wiring + stdio smoke + live AGY session to the checkpoint with honest host-probe evidence (AGY-01, MAP-07)

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 08-05-PLAN.md — Wave 5: D-05 identity-checked D-16 UAT session, honest UAT-01/MAP-07 close, final golden regression (UAT-01, BASE-01, MAP-07)

### Phase 09: Vector PDF and XLSX Evidence

**Goal**: Kỹ sư nhận đề xuất có truy nguồn từ PDF vector và bảng Excel cống — nhãn, kích thước, ký hiệu, lưới bảng, giá trị/công thức ô — xem bằng chứng gốc cạnh từng đề xuất, sửa hoặc từ chối, và duyệt nội dung cụ thể trước khi nó được dùng làm toán hạng; đổi nguồn hoặc thay đổi dữ liệu thì phải duyệt lại.
**Depends on**: Phase 08
**Requirements**: ING-07, PDF-02, PDF-03, PDF-04, PDF-05, ING-08, PDF-06, MAP-05, MAP-06
**Success Criteria** (what must be TRUE):

  1. Kỹ sư tạo một run cống từ PDF/XLSX với manifest và hash nguồn; mọi ghi nằm ở bản sao/đầu ra mới, và khi nguồn thay đổi hoặc mất, các bước phụ thuộc bị khóa thay vì re-baseline hash để chạy tiếp
  2. Kỹ sư xem inventory từng trang phân biệt chữ vector, đường vector, bảng ảnh nhúng và scan/không có chữ đáng tin, rồi xác nhận tập trang/vùng cùng danh tính công trình, lý trình và cấu kiện thuộc bài toán KM122+000; trang/sheet khác cống hoặc bản vẽ lẫn được nêu rõ và không lọt vào tổng của KM122+000 — và một trang có text không bao giờ bị báo là đã đọc thành công bảng ảnh trên trang đó
  3. Kỹ sư nhận đề xuất kích thước, ký hiệu thép và chú thích vật liệu từ PDF vector kèm chuỗi gốc, giá trị chuẩn hóa và locator file/trang/vùng hiển thị đúng rotation/CropBox; trước khi làm toán hạng, kỹ sư được yêu cầu xác nhận đơn vị và cách diễn giải số theo vùng (mm/m, dấu thập phân, đường kính, số đếm), và số đọc trong bảng không bị ép qua tim/cao độ hay AEA của mặt cắt nền
  4. Kỹ sư nhận đề xuất bảng vector giữ đúng liên kết hàng–cột–tiêu đề–cấu kiện–đơn vị với locator từng ô, và đọc bảng cống XLSX phân biệt rõ giá trị, công thức và cached value kèm file/sheet/cell; bảng nhận nhầm khung tên hoặc cấu trúc chưa rõ phải chờ duyệt, và ô thiếu cache, lỗi công thức hay tham chiếu ngoài chưa kiểm chứng được bị gắn vấn đề thay vì bị coi là đáp án đã duyệt
  5. Kỹ sư xem bằng chứng nguồn cạnh từng đề xuất PDF/XLSX, sửa hoặc từ chối trường/lưới/toán hạng rồi xác nhận nội dung cụ thể; khi đổi nguồn, tập trang, toán hạng, đơn vị, quy tắc hay kết quả, hệ thống yêu cầu duyệt lại phần phụ thuộc, token cũ không cấp quyền cho nội dung mới và lịch sử quyết định không bị ghi đè

**Plans:** 7/7 plans complete

**Wave 1**

- [x] 09-01-PLAN.md — Wave 0 tests + tracer: propose → extract-approve/reject → stale-on-edit → source-lock (ING-07, MAP-05, MAP-06)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 09-02-PLAN.md — Page inventory classes + per-component scope gate (PDF-02, PDF-03, D-01, D-02, D-04)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 09-03-PLAN.md — Derotated locators, region preview, label clusters (PDF-04, D-03, D-07)

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 09-04-PLAN.md — Vector grid propose + structure edit (PDF-05, D-05, D-06)

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 09-05-PLAN.md — Per-cell XLSX evidence, roles, grouped issues (ING-08, D-08..D-12)

**Wave 6** *(blocked on Wave 5 completion)*

- [x] 09-06-PLAN.md — Convention gate, extract vs operand, batch edit (PDF-06, MAP-05, MAP-06, D-13..D-16)

**Wave 7** *(blocked on Wave 6 completion)*

- [x] 09-07-PLAN.md — Eval-prep artifacts + full-suite golden regression (MAP-05, MAP-06)

### Phase 10: Clear-Scan OCR and Uncertainty

**Goal**: Kỹ sư đọc được nhãn và lưới bảng từ scan rõ hoặc bảng ảnh nhúng bằng đường OCR cục bộ có duyệt, thấy rõ trạng thái khả năng OCR trên máy, và luôn được chỉ ra những chỗ mờ/méo/mơ hồ để sửa hoặc thay nguồn — công cụ không bao giờ đoán hộ.
**Depends on**: Phase 09
**Requirements**: PDF-07, PDF-08, PDF-09
**Success Criteria** (what must be TRUE):

  1. Kỹ sư nhận đề xuất nhãn và lưới bảng từ scan rõ hoặc bảng ảnh nhúng qua OCR cục bộ, có locator về ảnh/trang gốc và khả năng sửa/duyệt; khi kỹ sư nhập tay, đó là đường sửa lỗi có ghi nguồn và không được tính là thành công tự động của extractor
  2. Kỹ sư thấy trạng thái khả năng OCR trên máy; khi thiếu thành phần hoặc gói ngôn ngữ, thao tác scan báo lỗi chỉ rõ phần còn thiếu, vector-only vẫn hoạt động, và thiếu OCR không bao giờ biến thành kết quả scan thành công hay bỏ yêu cầu scan khỏi milestone
  3. Kỹ sư được chỉ ra vùng mờ/méo, chữ lỗi mã, số hoặc đơn vị mơ hồ và trường thiếu để sửa hoặc thay nguồn; không có trường hợp nào bị đoán, điền 0, lấy số bên cạnh hay âm thầm dùng giá trị kém tin cậy làm dữ liệu đã xác nhận

**Plans:** 5/5 plans complete

Plans:
**Wave 1**

- [x] 10-01-PLAN.md — Wave 0 tests + tracer: OCR diagnostic, require_ocr, kept-region label proposals (PDF-08, PDF-07)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 10-02-PLAN.md — Light pass, D-03 side-by-side PNGs, uncertainty reasons, D-04 switch-ask (PDF-09, PDF-07)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 10-03-PLAN.md — OCR grid, extractor_original, group_issues raster, inventory bbox (PDF-07, PDF-09, PDF-08)

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 10-04-PLAN.md — Permissioned ocr_setup + tessdata_fast confirm (PDF-08)

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 10-05-PLAN.md — Gap: first-success CLI/MCP OCR envelopes list D-03 original/processed clips

### Phase 11: Culvert Takeoff

**Goal**: Kỹ sư tính khối lượng bê tông C30/C25/C16/C8, đá dăm đệm, cốt thép và vật liệu mối nối theo cấu kiện và vật liệu, từ các toán hạng đã được duyệt ở Phase 09/10, với công thức có tên và toán hạng hiển thị trên từng dòng — không dùng AEA nền, không tự suy kg/m, không tự nhân đôi phạm vi.
**Depends on**: Phase 09 (Phase 10 có thể chạy song song; các cấu kiện lấy toán hạng từ bảng scan chỉ chốt khi Phase 10 có đề xuất đã duyệt)
**Requirements**: CUL-01, CUL-02, CUL-03, CUL-04, CUL-05, CUL-06, CUL-07, CUL-08
**Success Criteria** (what must be TRUE):

  1. Kỹ sư tính bê tông C30 thân cống theo cấu kiện/đốt từ kích thước, tiết diện, phần vát và số lượng đã xác nhận, và tính C25 đầu cống cùng C16 gia cố đúng phạm vi đầu thượng/hạ lưu đã xác nhận — thấy công thức có tên cùng toán hạng mỗi dòng, ghi chú "cả 2 đầu" không tự nhân đôi phạm vi một đầu hay tự thêm móng giật cấp, và tổng Excel hay AEA nền không bao giờ bị dùng làm công thức cống
  2. Kỹ sư tính C8 lót và đá dăm đệm từ phạm vi, chiều dày và số lượng đã xác nhận, tách thành từng vật liệu với công thức và đơn vị m³ kiểm tra được
  3. Kỹ sư tính chiều dài cốt thép theo ký hiệu, đường kính, số thanh, chiều dài cắt và số cấu kiện/đốt từ bảng đã duyệt; khối lượng kg/tấn chỉ xuất hiện khi bảng kg/m có nguồn và phiên bản được duyệt — thiếu bảng thì kỹ sư thấy báo thiếu khối lượng và chỉ nhận kết quả chiều dài với giới hạn rõ ràng, không có bảng TCVN suy đoán nào được dùng ngầm
  4. Kỹ sư tính vật liệu mối nối theo loại và số mối đã xác nhận, giữ nguyên đơn vị gốc của waterstop, bitum, thép/ống/nắp/cao su; mọi chuyển đổi tấm–m², lít, mét, cái hay đơn vị mua chỉ xảy ra khi có dữ liệu và quy tắc được duyệt
  5. Kỹ sư xem và duyệt quy tắc làm tròn riêng cho m³, mét, kg/tấn và đơn vị mua trước khi chốt kết quả (tính bằng Decimal, giữ độ chính xác trung gian, lưu JSON dạng chuỗi, không áp mặc định quy tắc AEA 2 số lẻ); kỹ sư thấy vữa M100, móng giật cấp C25 và hạng mục nhận ra ngoài phạm vi trên danh sách loại trừ có nguồn với nhãn `observed_out_of_scope` — không bị biến thành 0 đã tính hay âm thầm cộng vào tổng

**Plans:** 6/6 plans complete

**Wave 1**

- [x] 11-01-PLAN.md — Wave 0 tests + C30 named-formula tracer, rounding preview, CLI/MCP (CUL-01, CUL-07)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 11-02-PLAN.md — Đốt grouping, parts, both-ends, C8 vs đá dăm, exclusions (CUL-01, CUL-02, CUL-03, CUL-08)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 11-03-PLAN.md — Steel length/variants + kg/m discovery (CUL-04, CUL-05)

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 11-04-PLAN.md — Joint native units + conversion table (CUL-06)

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 11-05-PLAN.md — Convention units, per-unit rounding, two totals, stale-token, golden (CUL-07)

**Wave 6** *(gap closure; blocked on Wave 5)*

- [x] 11-06-PLAN.md — CR-01: multi-field grid operand license + fid membership (CUL-01)

### Phase 12: Reconciliation and Controlled Outputs

**Goal**: Kỹ sư nhận bảng đối chiếu trung thực giữa BVTC và bóc tách theo từng dòng, xuất bảng khối lượng, đối chiếu và vật tư/đặt hàng ra Excel/PDF có nguồn, công thức và quyết định duyệt, với cổng DRAFT/OFFICIAL chặn bản chính thức khi còn vấn đề chưa giải, và audit pack cho phép truy từng số về nguồn.
**Depends on**: Phase 11
**Requirements**: REC-01, REC-02, REC-03, DOC-04, DOC-05, DOC-06, DOC-07, AUD-03
**Success Criteria** (what must be TRUE):

  1. Kỹ sư đối chiếu BVTC với bóc tách theo đúng cấu kiện/vật liệu/đơn vị/phạm vi và thấy giá trị hai phía, chênh lệch và trạng thái của từng dòng — không chỉ so một tổng cuối, không tự chọn phía gần số mong muốn
  2. Kỹ sư ghi quyết định và căn cứ xử lý cho từng mâu thuẫn (khác phạm vi, sheet lẫn, ghi chú trái giá trị, dòng điều chỉnh); điều chỉnh tách khỏi hình học đo, vấn đề chưa giải vẫn hiện rõ, và không có cơ chế nào "sửa cho khớp" tổng
  3. Kỹ sư đóng bộ tham chiếu cống có phiên bản sau khi duyệt nguồn, phạm vi, quy tắc và các quyết định liên quan, với expected value truy tới dòng/cell/trang; golden tests dùng đúng bộ này — tên file `_Chuan.xlsx`, số mua hàng hay mâu thuẫn chưa giải không được dùng làm thẩm quyền
  4. Kỹ sư xuất workbook XLSX mới chứa bảng khối lượng theo cấu kiện/vật liệu và bảng đối chiếu có đơn vị, công thức/toán hạng hoặc tham chiếu audit cùng locator nguồn, xuất riêng bảng vật tư/đặt hàng từ cơ sở thiết kế hoặc bóc tách đã chọn và duyệt (ghi rõ hao hụt, chiều dài thanh/ống thương phẩm, làm tròn số mua và đơn vị), rồi xuất PDF đúng nội dung workbook đầu ra bằng Excel COM bảo toàn vùng in — nguồn và các đầu ra đã chấp thuận trước đó không bị ghi đè, số mua không thay thế khối lượng thiết kế/bóc tách
  5. Kỹ sư thấy DRAFT có watermark và danh sách chưa giải ngay trong workbook/PDF khi còn vấn đề, và OFFICIAL chỉ được phát hành khi toàn bộ phạm vi bắt buộc có dữ liệu, quyết định hiện hành và kiểm tra đạt; số thiếu không biến thành 0, các dòng chưa giải không bị bỏ để giả tổng đầy đủ, và CLI/MCP không có đường bỏ qua cổng này; audit pack cống cho phép truy mỗi số ra hash nguồn, trang/vùng/ô, cấu kiện, toán hạng, công thức, chuyển đơn vị, làm tròn và quyết định duyệt, đánh giá đầy đủ theo domain cống mà không đòi fixture K95/K98 không liên quan nhưng vẫn giữ các kiểm tra an toàn dùng chung

**Plans:** 10/10 plans complete

**Wave 1**

- [x] 12-01-PLAN.md — Wave 0 host probe + tracer: identity pair → DRAFT quantity xlsx → culvert-domain audit (REC-01, DOC-06, DOC-07, AUD-03)

**Wave 2** *(blocked on Wave 1)*

- [x] 12-02-PLAN.md — Group form, unmatched exclusions, isolated adjustment op, group approve (REC-01, REC-02)

**Wave 3** *(blocked on Wave 2)*

- [x] 12-03-PLAN.md — RULE_KINDS purchase + --kind, discover_purchase, purchase compute op (DOC-05)

**Wave 4** *(blocked on Wave 3)*

- [x] 12-04-PLAN.md — Versioned reference set preparing/closed + synthetic verify (REC-03)

**Wave 5** *(blocked on Wave 4)*

- [x] 12-05-PLAN.md — Two workbooks, A3 layout, PDF via office.export_pdf, DRAFT-in-PDF (DOC-04, DOC-06, DOC-07)

**Wave 6** *(blocked on Wave 5)*

- [x] 12-06-PLAN.md — Whole-set OFFICIAL promote, two-step release, culvert audit pack (DOC-07, AUD-03)

**Wave 7** *(gap closure, blocked on Wave 6)*

- [x] 12-07-PLAN.md — Reachable OFFICIAL via shared ops: draft predicate, release pre-check, hashed culvert_release row (DOC-07)

**Wave 8** *(gap closure, blocked on Wave 7)*

- [x] 12-08-PLAN.md — Unsettled purchase pending/status keeps DRAFT and blocks OFFICIAL (DOC-07)

**Wave 9** *(gap closure, blocked on Wave 8)*

- [x] 12-09-PLAN.md — Stale purchase rule after re-approve keeps DRAFT and blocks OFFICIAL (DOC-07)

**Wave 10** *(gap closure, blocked on Wave 9)*

- [x] 12-10-PLAN.md — JSON-number 0 % waste is a current decision; DRAFT can clear and OFFICIAL can promote (DOC-07)

### Phase 13: Independent Acceptance and AGY E2E

**Goal**: Kỹ sư nhận báo cáo chất lượng PDF đo được trên bộ hold-out độc lập đã khóa trước khi đánh giá (hoặc tuyên bố trung thực `accuracy_not_demonstrated` khi thiếu mẫu), kiểm chứng đầu ra OFFICIAL trên bộ nghiệm thu đã duyệt, và hoàn thành luồng đầy đủ trong AGY thật với CLI/MCP cùng lõi, cùng số.
**Depends on**: Phase 10, Phase 11, Phase 12
**Requirements**: EVAL-01, EVAL-02, EVAL-03, AGY-02, RUN-02
**Success Criteria** (what must be TRUE):

  1. Kỹ sư có bộ đối chứng thực và giao thức chấm đã khóa trước đánh giá cuối — file/hash, vùng/trường được chấm, quy tắc đối sánh, đáp án, phiên bản extractor/cấu hình và người kiểm tra — với hold-out vector độc lập và scan rõ thật tách khỏi dữ liệu phát triển. Thiếu mẫu/đáp án hoặc mẫu số không hợp lệ thì EVAL-01 và Phase 13 chưa hoàn thành (`accuracy_not_demonstrated`), không coi việc ghi trạng thái chờ là đạt. Mốc thu thập 2 tài liệu vector độc lập và 2 tài liệu scan rõ thật chỉ là khuyến nghị, không phải dữ liệu đã giao hay cam kết giao của người dùng
  2. Kỹ sư nhận báo cáo đo thực trước sửa/duyệt đạt đồng thời exactness ≥98% vector / ≥95% scan rõ và coverage ≥80% / ≥70% theo đúng mẫu số đã khóa trong REQUIREMENTS.md, kèm số đếm, lỗi số/đơn vị/cấu kiện/locator, tỷ lệ nhập tay và giới hạn mẫu. Chưa đo hoặc không đạt ngưỡng thì EVAL-02 và Phase 13 chưa hoàn thành; từ chối tất cả hay chỉ đo phần dễ không được tính pass, mẫu số 0 là `cannot_score`, không phải 100%
  3. Kỹ sư kiểm chứng các đầu ra OFFICIAL trên bộ nghiệm thu đã duyệt: 0 trường critical sai, 0 dữ liệu bịa, 0 vấn đề critical chưa giải và 100% dòng/công thức/tổng sau làm tròn khớp đúng bộ tham chiếu tương ứng — tổng khớp tình cờ không được dùng để che sai từng dòng
  4. Kỹ sư hoàn tất trong AGY thật luồng đầy đủ từ PDF vector VÀ scan rõ → đề xuất → từ chối/sửa → duyệt → tiếp tục → khối lượng/vật tư → Excel/PDF + audit, với bằng chứng host lưu lại và đối chiếu CLI; unit test hoặc client MCP stdio độc lập không đủ để đóng yêu cầu này
  5. Kỹ sư chạy cùng dữ liệu và quyết định qua CLI hoặc MCP và nhận cùng chuỗi Decimal, cùng lỗi và cùng checkpoint từ các operation chung trong `kcs_core`; AGY chỉ điều phối, không tính lại bằng kernel khác và không gọi MCP lồng nhau

**Đóng phase (2026-09-21):** kỹ sư chấp nhận SC1–SC4 (EVAL-01/02/03, AGY-02 host) hoãn sang version sau. Phase 13 đóng trên máy pending trung thực + RUN-02 shared-ops. Không tuyên bố PDF chính xác; không mint `culvert_release`; không reconstruct screenshot AGY.

**Plans:** 16/16 plans complete

**Wave 1**

- [x] 13-01-PLAN.md — Wave 0 named tests + tracer: empty hold-out → accuracy_not_demonstrated → D-10 Markdown+XLSX report → CLI/MCP (EVAL-01, RUN-02)

**Wave 2** *(blocked on Wave 1)*

- [x] 13-02-PLAN.md — Designate sources, blank gold workbook, recheck-then-lock, source-moved fail-closed (EVAL-01)

**Wave 3** *(blocked on Wave 2)*

- [x] 13-03-PLAN.md — Scorer on extractor_original: cannot_score, one-to-one, group split, manual rate, simultaneous thresholds, append-only history (EVAL-02)

**Wave 4** *(blocked on Wave 3)*

- [x] 13-04-PLAN.md — Grouped error report + region PNGs, EVAL-03 release-gate bind, host-log extract, step-by-step parity table (EVAL-02, EVAL-03, AGY-02, RUN-02)

**Wave 5** *(blocked on Wave 4)*

- [x] 13-05-PLAN.md — MCP elicitation → human_evidence on the E2E approve path; decline/cancel stay agent_param (AGY-02, RUN-02)

**Wave 6** *(blocked on Wave 5)*

- [x] 13-06-PLAN.md — Blocking-human D-01 designate (or none) and D-04 fill/recheck/lock/score (EVAL-01, EVAL-02)

**Wave 7** *(blocked on Wave 6)*

- [x] 13-07-PLAN.md — Blocking-human AGY MCP reload + vector E2E + independent scan E2E with host log, screenshots, CLI parity (AGY-02, RUN-02, EVAL-03)

**Wave 8** *(gap closure; blocked on Wave 7)*

- [x] 13-08-PLAN.md — Scorer matches real extractor ids and C30 labels; hold-out filter (EVAL-02)
- [x] 13-10-PLAN.md — EVAL-03 official set via verify_reference + unresolved_critical, or honest not_measured (EVAL-03)

**Wave 9** *(gap closure; blocked on 13-08)*

- [x] 13-09-PLAN.md — Repeat D-01 hold-out designate/lock/score with the 13-08 instrument (EVAL-01, EVAL-02)

**Wave 10** *(gap closure; blocked on 13-08 and 13-09)*

- [x] 13-11-PLAN.md — D-15 envelope decision, WR-01 D-10 cells, live AGY vector+scan E2E (AGY-02, RUN-02)

**Wave 11** *(gap closure; blocked on 13-11)*

- [x] 13-12-PLAN.md — Empty CLI/MCP step lists cannot print the D-10 RUN-02 pass cell (RUN-02, CR-03)

**Wave 12** *(gap closure; blocked on 13-12)*

- [x] 13-13-PLAN.md — Designate blank gold page matches real extractor id; sourceless grid cells inherit then fail closed (EVAL-02, CR-01)

**Wave 13** *(gap closure; blocked on 13-13)*

- [x] 13-14-PLAN.md — Resume D-01 designate/lock/score or honest none (EVAL-01, EVAL-02)
- [x] 13-15-PLAN.md — Resume EVAL-03 closed official set or honest not_measured (EVAL-03)

**Wave 14** *(gap closure; blocked on 13-14)*

- [x] 13-16-PLAN.md — Resume live AGY vector+scan E2E, host tool count, business accept, parity (AGY-02, RUN-02)

## Milestone release và acceptance blockers

Các cổng dưới đây phải đóng trước khi milestone v1.1 được **phát hành**. Phase 13 đã đóng 2026-09-21 với EVAL-01/02/03 và AGY-02 hoãn sang version sau. Cho đến lúc các cổng này đóng: **không release, không tag**.

1. **UAT D-16 / UAT-01 cần duyệt người thật.** Bằng chứng auto-run cũ (kể cả reviewer do agent tự điền tên) không phải duyệt nghiệp vụ. Thiếu duyệt của kỹ sư trên cùng mặt cắt, cùng loại/phạm vi DWG–PDF và raster twin: UAT-01 giữ `human_needed` và milestone chưa nghiệm thu. Đây là phân biệt giữa kiểm thử agent và chấp nhận nghiệp vụ — thiếu bằng chứng là việc còn mở, không phải một dependency library bị thiếu.
2. **Hold-out độc lập chưa có.** EVAL-01/02 chỉ đo được khi có bộ mẫu có đáp án đã khóa (mốc thu thập đề xuất: tối thiểu 2 tài liệu vector độc lập và 2 tài liệu scan rõ thật — chưa phải dữ liệu đã giao hay cam kết giao). Thiếu mẫu: ghi `accuracy_not_demonstrated`, không đóng tiêu chí chất lượng hay nghiệm thu milestone. PNG render từ PDF đã tinh chỉnh không thay scan thật.
3. **OCR host chưa cài.** Tesseract qua PyMuPDF là ứng viên tối thiểu chưa kiểm chứng. Thiếu OCR: các thao tác scan/raster bị chặn với lỗi chỉ rõ thành phần/ngôn ngữ còn thiếu; vector-only vẫn chạy; scan không được bỏ khỏi milestone.
4. **Quyết định dữ liệu KM122 chưa giải.** C30 1043.150 / 886.076 / 346.055 m³; đá dăm 83.190 so với ghi chú 83.20; C25 một hay cả hai đầu; bảng kg/m; tập trang và danh tính sheet; leftover 2×2 — các trường hợp này phải được kỹ sư báo cáo và quyết định. Roadmap không chọn bên thắng và không tự phê duyệt trang 1–20. Quy tắc, phạm vi và xác nhận nguồn phải có trước khi dùng trong tính toán đã duyệt.
5. **Cổng OFFICIAL.** Khi còn vấn đề critical chưa giải: OFFICIAL bị chặn, chỉ phát hành DRAFT có watermark và danh sách chưa giải (lựa chọn của người dùng ngày 2026-09-09). Không có đường bỏ qua cổng từ CLI hay MCP.
6. **Không tuyên bố hộ.** Các ngưỡng ≥98%/≥95% exactness, ≥80%/≥70% coverage và 100% sau duyệt là mục tiêu nghiệm thu chưa đo, chỉ áp dụng trên bộ đã kiểm tra — không phải cam kết đúng cho mọi PDF tương lai.

## Ràng buộc kỹ thuật xuyên phase

- Một lõi `kcs_core`: CLI, MCP và AGY dùng chung operation; không kernel thứ hai, không nested MCP, không tính khối lượng trong Civil 3D.
- Tái sử dụng hạ tầng dùng chung: ops envelope, source hash, decision hash, Decimal, các helper vùng PDF. Culvert không dùng AEA; bằng chứng bảng không phải calibration tim/cao độ. Các operation mới đi qua lõi chung ngay khi được thêm, không đợi kiểm thử RUN-02 ở Phase 13 mới nối CLI/MCP.
- Chuẩn bị đánh giá từ Phase 09: xác định trường critical, quy tắc đối sánh, tập phát triển và kế hoạch thu thập hold-out; không đợi Phase 13 mới tìm mẫu. Phase 10 benchmark OCR có giới hạn trên tập phát triển để kiểm chứng backend; không tinh chỉnh trên hold-out cuối. EVAL-01 vẫn chỉ có một phase chủ trì nghiệm thu là Phase 13.
- Golden/regression và bảo vệ nguồn/duyệt/XLSM nền được kiểm tra xuyên các thay đổi liên quan và chạy lại trước nghiệm thu v1.1; ánh xạ BASE-01 vào Phase 08 không miễn kiểm tra hồi quy ở cuối milestone.
- Cổng xuất và audit theo domain cống: không đòi fixture K95/K98 không liên quan, nhưng không bỏ các kiểm tra an toàn dùng chung.
- File nguồn bất biến; đầu ra là bản sao mới; Excel COM khi cần bảo toàn macro/vùng in; không cloud OCR, không upload bản vẽ; không bộ sinh biểu mẫu generic.

## Progress

**Execution Order:**
Phases execute in numeric order: 08 → 09 → 10 → 11 → 12 → 13. Phase 11 có thể bắt đầu song song với Phase 10 cho phần toán hạng vector/Excel; các cấu kiện lấy dữ liệu từ bảng scan chỉ chốt khi Phase 10 có đề xuất đã duyệt. Phase 13 cần cả 10, 11, 12.

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 08. Carryover Gates and AGY Tracer | 5/5 | Complete   | 2026-09-09 |
| 09. Vector PDF and XLSX Evidence | 7/7 | Complete    | 2026-09-11 |
| 10. Clear-Scan OCR and Uncertainty | 5/5 | Complete    | 2026-09-14 |
| 11. Culvert Takeoff | 6/6 | Complete    | 2026-09-17 |
| 12. Reconciliation and Controlled Outputs | 10/10 | Complete    | 2026-09-19 |
| 13. Independent Acceptance and AGY E2E | 16/16 | Complete    | 2026-09-21 |

## Coverage

38/38 yêu cầu v1.1 đã ánh xạ đúng một phase chủ trì (5 + 9 + 3 + 8 + 8 + 5). Chi tiết ở `.planning/REQUIREMENTS.md` → Traceability. Các kiểm thử regression xuyên phase (nền K95/K98) không tạo ánh xạ trùng.

## Backlog (later version)

- EVAL-01: khóa hold-out độc lập (vector + scan rõ thật, không dùng KM122).
- EVAL-02: đo exactness/coverage trên bộ đã khóa; đạt ngưỡng hoặc giữ `not_measured`.
- EVAL-03: đóng reference + `culvert_release` OFFICIAL, khớp từng dòng.
- AGY-02: walk host vector + scan, screenshot S1–S5, business accept, parity case-level, live host-UI tool count.
