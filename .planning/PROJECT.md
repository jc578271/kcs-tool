# KCS Tool

## What This Is

KCS Tool là bộ công cụ cục bộ cho kỹ sư KCS và quản lý khối lượng, được AGY (Antigravity) điều phối qua CLI và MCP trên một máy Windows. Lõi hiện có xử lý mặt cắt nền K95/K98; milestone v1.1 mở rộng sang bóc khối lượng cống, tổng hợp vật tư và đọc PDF vector/scan rõ có kiểm chứng nguồn.

Mọi kết quả phải có dấu vết đủ để kiểm tra số nguồn, hình học, công thức, đơn vị, nội suy, làm tròn và quyết định duyệt. Có file Excel/PDF trong `templates/` không có nghĩa tính năng đã được triển khai hoặc số trong file đã được duyệt làm golden.

## Core Value

Tạo ra số liệu khối lượng nền đường và vật liệu cống có thể kiểm chứng tới nguồn đầu vào, khớp bộ số mẫu đã duyệt sau quy tắc làm tròn tương ứng.

## Current Milestone: v1.1 Khối lượng cống & PDF kiểm chứng

**Goal:** Kỹ sư dùng AGY để đọc PDF vector hoặc scan rõ, kiểm tra và duyệt số liệu, bóc bê tông/cốt thép/đá dăm/vật liệu mối nối cống, rồi nhận bảng khối lượng và vật tư Excel/PDF có audit và đối chiếu BVTC.

**Target features:**
- Khối lượng cống theo cấu kiện, vật liệu, số lượng và đơn vị đúng nghiệp vụ; tổng hợp vật tư/đặt hàng tách biệt với khối lượng thiết kế và bóc tách.
- PDF vector + scan rõ: trích kích thước, chú thích vật liệu, bảng thép/khối lượng; truy nguồn tới trang/vùng/cell; đề xuất có duyệt, không đoán số thiếu.
- Bộ số chuẩn phải đối chiếu PDF/BVTC/Excel và được kỹ sư duyệt; báo mâu thuẫn, không lấy tên `_Chuan.xlsx` làm thẩm quyền.
- AGY kết nối KCS MCP, khám phá tool và chạy luồng thực từ PDF đến bảng khối lượng/vật tư, Excel/PDF và audit. Kiểm thử nội bộ không thay thế kiểm chứng trong AGY; CLI và MCP cùng lõi, cùng số, cùng checkpoint.
- Đưa UAT PDF nền và bằng chứng tích hợp AGY còn thiếu từ v1 vào đầu milestone này; giữ regression K95/K98.

**Scope decisions confirmed by user (2026-09-08):** PDF vector và scan rõ; đầu ra khối lượng + vật tư, chưa gồm bộ biểu mẫu nghiệm thu cống đầy đủ; tiếp số từ Phase 8; mang phần v1 chưa nghiệm thu sang, không đánh dấu đã đạt. Yêu cầu AGY sử dụng tool thực tế được người dùng bổ sung và xác nhận riêng.

**Acceptance choices recorded 2026-09-09:** Người dùng chọn chặn OFFICIAL khi còn vấn đề critical chưa giải nhưng cho DRAFT có watermark/danh sách chưa giải; extractor trước duyệt đạt ≥98% vector / ≥95% scan rõ với coverage ≥80% / ≥70%; số sau duyệt phải khớp 100% bộ đối chứng theo quy tắc đã duyệt. Đây là mục tiêu chưa đo, không phải cam kết đúng mọi PDF tương lai. Thiếu hold-out độc lập thì ghi `accuracy_not_demonstrated`, không đóng tiêu chí chất lượng. Vữa M100 và móng giật cấp C25 chỉ liệt kê, không tính trong v1.1. Chi tiết và mẫu số chấm điểm ở `.planning/REQUIREMENTS.md`. Người dùng xác nhận danh sách đầy đủ 38 yêu cầu và duyệt roadmap 6 phase (08–13) ngày 2026-09-09. Milestone sẵn sàng lập plan Phase 08, chưa triển khai/nghiệm thu; duyệt planning không thay xác nhận nghiệp vụ.

**Baseline status:** v1 có triển khai Phase 1–7 nhưng chưa nghiệm thu đầy đủ. Snapshot nguyên trạng và các việc chuyển tiếp ở `.planning/milestones/v1.0-*`; xem `v1.0-CARRYOVER.md`. Nhãn lưu trữ v1.0 chỉ định danh chu kỳ v1 cũ, không tuyên bố đã phát hành.

## Requirements

### Validated

- ✓ Công cụ có thể nhập mặt cắt từ DWG, PDF/ảnh và Excel/CSV mà không sửa file nguồn — Phase 1 (source immutability + CSV start-run slice: byte-identity, sha256, run.json manifest)
- ✓ Phương pháp tính, nội suy tại biên khoảng lý trình và quy tắc làm tròn được suy ra, tài liệu hóa và kiểm thử từ các bảng KCS/khối lượng mẫu — Phase 2 (GoldenProfile v1: 2 dp + ROUND_HALF_UP; AEA over actual station differences; off-cọc interpolation at full precision; extrapolation/reversed/equal bounds refused)
- ✓ Một ca K95 và một ca K98 đại diện trong `templates/` được dùng làm golden tests; kết quả tự động phải khớp số liệu mẫu sau làm tròn — Phase 2 (committed `tests/golden/k95_km30620_km30800.json` displayed 73484.24 and `k98_km30087_km30220.json` displayed 0.00; `compare_to_fixture` exact string compare)
- ✓ Công cụ nhận diện hoặc cho phép xác nhận đường đen/hiện trạng, đường thiết kế, đường hoàn công và ranh giới từng lớp K trên mỗi mặt cắt — Phase 3 (MappingProfile persist + propose-not-approve; confirm_section per-section; region-bounded discover; repair propose/accept/reject; profile.json survives rediscover)
- ✓ Người dùng có thể chọn một khoảng lý trình bất kỳ và nhận diện tích, khối lượng giữa đen–thiết kế, đen–hoàn công, thiết kế–hoàn công và riêng từng lớp K — Phase 3 (compute_section_areas per-station areas from confirmed role pairs; invalid geometry on named exception list, never in approved totals; units_confirmed gate; areas.json unit provenance)
- ✓ Công cụ sinh ranh giới K95/K98 từ đường chuẩn và quy tắc chiều dày/phạm vi cấu hình được, hiển thị preview và chỉ ghi vào bản sao DWG sau khi người dùng duyệt — Phase 4 (LiftProfile count/thickness/extents; generate_lifts K98 2×0.15 + K95 0.25 + one partial; preview DXF/JSON overlay; approve-section/range tokens; one commit.json; AutoCAD MCP host copy per LIFT_HOST_SEQUENCE; source DWG immutable)
- ✓ Công cụ xuất bảng Excel khối lượng, DWG đã cắt lớp/gắn nhãn, JSON kiểm toán, và bản sao hồ sơ KCS `.xlsm` giữ nguyên macro/định dạng rồi xuất PDF — Phase 4/5 (DOC-01..03: fill_dossier clone+fill qua Excel COM với cell_diff sạch; promote_pair cặp XLSM/PDF cùng stem sau token duyệt; checking.xlsx 3 sheet + DRAFT khi bị chặn; DWG cắt lớp qua AutoCAD host Phase 4; hồ sơ nguồn sha256 bất biến, UAT tự động 70/70 mục kiểm tra)
- ✓ Người dùng bóc bê tông C30/C25/C16/C8, đá dăm đệm, cốt thép và vật liệu mối nối theo cấu kiện, đơn vị và quy tắc của bộ mẫu được duyệt — Phase 11 (CUL-01..08: FORMULAS đóng có tên và toán hạng hiển thị mỗi dòng; không AEA nền, `takeoff.py` không import GoldenProfile/compute_aea/ReconcileRow; gộp đốt/parts/both-ends không tự nhân đôi phạm vi; C8 tách khỏi đá dăm; thép theo ký hiệu, kg/m chỉ từ bảng đã duyệt nếu thiếu là `missing_mass` chứ không suy; mối nối giữ đơn vị gốc; quy tắc làm tròn riêng theo đơn vị + cặp D-15 `total_by_rule`/`total_of_displayed`/`difference`; hạng mục ngoài phạm vi vào exclusions với nhãn `observed_out_of_scope`, không thành 0. Verification 18/18 must-haves sau khi 11-06 đóng CR-01 — đây là verification kỹ thuật, KHÔNG phải nghiệm thu milestone)
- ✓ Người dùng đối chiếu BVTC với Excel và duyệt bộ tham chiếu cống KM122+000; mỗi chênh lệch có nguyên nhân hoặc trạng thái chưa giải quyết, không tự sửa cho khớp tổng — Phase 12 (REC-01..03: ghép cặp là **đề xuất** khóa theo identity material+component+unit+sorted scope_ids; hai cell đã bind của cùng một identity mà lệch nhau là `conflict`, không bao giờ tự chọn bên thắng; thiếu một bên là JSON `null` + lý do có tên và `status pending`, số 0 không bao giờ được thay vào và không thực hiện phép trừ; điều chỉnh tách khỏi hình học đo, chỉ ghi vào dòng và mặc định `role display_only`; deselect được ghi lại chứ không xóa (`group_selected: false`). Bộ tham chiếu là **một khối**: từ chối thì ghi lại `preparing` kèm blockers chứ không chốt phần đã xong; "currently effective" dùng lại định nghĩa hiện hành của audit nên close và audit không thể bất đồng. Verification 5/5 must-haves sau khi 12-10 đóng SC5/DOC-07 — đây là verification kỹ thuật, KHÔNG phải nghiệm thu milestone)
- ✓ Người dùng xuất bảng khối lượng, bảng đối chiếu và tổng hợp vật tư/đặt hàng ra Excel/PDF có nguồn, công thức và quyết định duyệt; không trộn số mua hàng với số nghiệm thu — Phase 12 (DOC-04..DOC-07: một dòng mua luôn là **một** cơ sở — bvtc và takeoff không bao giờ cộng chung hay trộn trong cùng một dòng; purchase là `RULE_KINDS` thứ tư nên thừa hưởng trọn vòng đời rule propose→approve→content-hash→stale-date→audit-effective mà không thêm store hay op duyệt nào; remainder là số dư số học dưới khóa riêng, không được mô tả như kế hoạch cắt; workbook purchase **sao chép** `purchase.json` và từ chối run không có nó bằng tên, không tự tính lại; DRAFT viết bốn cách bên trong workbook và tên file không được mâu thuẫn với nhãn trong sách; PDF kiểm chứng nội dung so cả dạng có dấu lẫn ASCII-folded. Verification 5/5 must-haves sau khi 12-10 đóng SC5/DOC-07 — đây là verification kỹ thuật, KHÔNG phải nghiệm thu milestone)

### Active

- [ ] Kỹ sư hoàn tất hoặc xác định rõ lỗi còn mở của UAT PDF nền D-16; giữ nguyên sự phân biệt giữa kiểm thử agent và duyệt nghiệp vụ của con người.
- [ ] Người dùng đọc PDF vector hoặc scan rõ để lấy đề xuất kích thước, vật liệu, bảng thép/khối lượng, xem vị trí nguồn và sửa/duyệt trước khi tính; số thiếu, mâu thuẫn hoặc không đọc chắc phải được báo rõ.
- [ ] AGY kết nối KCS MCP và thực sự chạy luồng đọc PDF → đề xuất → chờ duyệt → tính → xuất Excel/PDF + audit; có bằng chứng thao tác trong AGY, không chỉ client stdio giả lập host hoặc unit test.
- [ ] CLI và MCP dùng chung lõi, cùng số và cùng checkpoint; thiếu xác nhận phải trả trạng thái chờ cùng thông tin cần bổ sung thay vì traceback hay ghi đầu ra chính thức.
- [ ] Độ chính xác PDF được đánh giá trên bộ dữ liệu có đáp án đã duyệt, đo riêng chất lượng trích xuất trước duyệt, độ bao phủ, lỗi số/đơn vị và số cuối sau duyệt; không tuyên bố đạt bằng cách từ chối mọi đầu vào khó.

### Out of Scope

- Đọc trực tiếp đối tượng Civil 3D như alignment, sample line, section, surface hoặc corridor — DWG/PDF/bảng dữ liệu đủ cho v1; chỉ thêm khi luồng K95/K98 đã được kiểm chứng.
- Tự động hóa đầy đủ đắp lề K95, thay đất, đào nền và đào khuôn — bộ mẫu vẫn được giữ làm tham chiếu, nhưng triển khai sau khi v1 K95/K98 ổn định.
- Số hóa ảnh scan hoàn toàn không cần người duyệt — rủi ro sai tỷ lệ và chọn nhầm đường không phù hợp với mục tiêu kiểm chứng.
- Web app, tài khoản, phân quyền, máy chủ hoặc cộng tác thời gian thực — v1 chạy cục bộ cho một người dùng trên Windows.
- Bộ sinh hồ sơ tổng quát cho mọi biểu mẫu KCS — v1 sao chép và điền đúng các workbook mẫu K95/K98 hiện có.
- Ghi đè bản vẽ hoặc hồ sơ nguồn — mọi thay đổi được ghi vào thư mục đầu ra hoặc bản sao mới.
- Bộ biểu mẫu nghiệm thu KCS cống đầy đủ — v1.1 được chốt ở bảng khối lượng, đối chiếu và vật tư/đặt hàng.
- Tự đọc chính xác mọi scan mờ hoặc ảnh chụp méo — v1.1 nhận PDF vector và scan rõ; nguồn không đủ rõ phải báo thiếu hoặc yêu cầu thay thế.
- Cloud OCR hoặc tự gửi bản vẽ lên dịch vụ bên ngoài — giữ môi trường cục bộ và file nguồn bất biến; không có chấp thuận truyền hồ sơ ra ngoài.

## Context

**v1.1 — bộ cống và giới hạn số chuẩn:**
- Bộ đầu vào: `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf`, `02 Khoi luong Be tong CH KM122+000_Chuan.xlsx`, `02 Khoi luong CH KM122+000 (1).xlsx`, `Don_dat_hang_KM122+000_1_sheet.xlsx`.
- Bảng bê tông hiện có C30/C25/C16/C8, đá dăm đệm; bảng còn lại có thép theo FS và vật liệu mối nối. Đây là đầu vào tham chiếu, chưa phải bộ golden được chấp thuận.
- Ví dụ cần giải quyết: `TH.KL Bê tông` F12/G12 ghi C30 BVTC 1043.150 so với bóc tách 886.076 m³; dòng đá dăm H16/I16 của `KL.BT C8 Lót móng` ghi 83.190 so với ghi chú BVTC 83.20 m³. Không tự chọn bên thắng hoặc sửa cho khớp.
- AGY là Antigravity, không phải một kernel tính toán riêng. Chỉ có client script MCP stdio chạy được là chưa đủ tiêu chí AGY mà người dùng yêu cầu.
- PDF nền hiện có calibration/two-step approval/overlay; cần kiểm tra khả năng tái sử dụng cho trích bảng và kích thước cống, không ép bảng thép hoặc thể tích cấu kiện vào AEA.

**Baseline nền đường (v1):**
- Quy trình hiện tại phụ thuộc nhiều vào thao tác CAD/Excel thủ công: xác định diện tích trên từng mặt cắt, tổng hợp theo lý trình, chia lớp đắp và điền nhiều sheet hồ sơ KCS. Dự án nhằm giảm thao tác lặp nhưng không đánh đổi khả năng kiểm tra số liệu.
- Antigravity là nơi người dùng đặt câu hỏi, chọn đầu vào, xem cảnh báo/preview và xác nhận thao tác. CLI phục vụ xử lý lặp lại, kiểm thử và gọi từ agent; MCP phục vụ tương tác với AutoCAD/Civil 3D hoặc các thao tác cần ngữ cảnh ứng dụng.
- Bộ tham chiếu hiện có tại `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/`, gồm:
  - `02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` và CSV liên quan;
  - bảng chi tiết khối lượng đào/đắp theo mặt cắt;
  - các workbook `.xlsm` hoàn chỉnh cho K95, K98, đắp lề, thay đất, đào nền và đào khuôn;
  - bảng tổng hợp khối lượng/giá trị và tài liệu PDF.
- Workbook K95/K98 mẫu chứa các sheet dữ liệu, lý trình, diện tích, kiểm tra, khối lượng và biểu mẫu in. Công thức phụ lục khối lượng đã quan sát dùng phương pháp diện tích đầu cuối trung bình dạng `L × (A₁ + A₂) / 2`; tuy nhiên toàn bộ quy tắc nội suy và làm tròn vẫn phải được truy vết từ mẫu trước khi đóng thành đặc tả.
- Các tên lớp CAD, màu, kiểu đối tượng và cách bố trí mặt cắt có thể thay đổi giữa dự án. V1 cần hồ sơ ánh xạ theo dự án và một bước người dùng xác nhận thay vì phụ thuộc vào suy luận không kiểm soát.
- Dữ liệu và giao diện nghiệp vụ dùng tiếng Việt, gồm nhiều cách viết lý trình như `Km30+087`, `Km30087`, dấu chấm/phẩy thập phân và các tên hạng mục có dấu; parser phải chuẩn hóa nhưng vẫn giữ nguyên biểu diễn gốc để xuất hồ sơ.

## Constraints

- **Nền tảng**: Chạy cục bộ trên Windows cùng Antigravity, AutoCAD và Microsoft Office — đây là môi trường làm việc thực tế của người dùng.
- **Tích hợp**: Cung cấp cả CLI và MCP nhưng dùng chung một lõi tính toán — tránh hai cách tính cho cùng một dữ liệu.
- **An toàn dữ liệu**: File nguồn chỉ đọc; DWG/XLSM/PDF đầu ra luôn là bản sao mới — tránh mất hoặc làm hỏng hồ sơ đã duyệt.
- **Độ chính xác**: Golden tests phải khớp số liệu mẫu sau cùng quy tắc làm tròn — sai khác phải được báo theo từng mặt cắt và từng bước tính.
- **Khả năng kiểm toán**: Mỗi kết quả lưu nguồn đầu vào, phiên bản cấu hình, đường đã chọn, diện tích, khoảng cách, công thức và quyết định duyệt — số cuối không được là “hộp đen”.
- **Tương thích hồ sơ**: Khi điền `.xlsm`, phải bảo toàn macro, công thức, định dạng, vùng in và cấu trúc sheet của template.
- **Nhận dạng**: PDF/ảnh chỉ được dùng để tính sau khi người dùng xác nhận chuẩn tỷ lệ và hình học — không coi OCR/vision là nguồn sự thật tuyệt đối.
- **Phạm vi v1**: K95/K98 trước; các loại đào/đắp khác chỉ được thêm sau khi luồng dọc đã chạy và được đối chiếu thành công.
- **Phạm vi v1.1**: Khối lượng cống + vật tư, PDF vector/scan rõ, AGY dùng được tool thật; giữ bộ K95/K98 và mở đầu bằng xử lý các việc nghiệm thu/tích hợp còn thiếu.
- **Chuẩn số cống**: Không áp mặc định quy tắc làm tròn AEA nền cho thép, bê tông hoặc đơn đặt hàng; xác định từ hồ sơ và quyết định được duyệt, tách số thiết kế/bóc tách/mua hàng.
- **Bằng chứng chất lượng PDF**: Báo riêng độ chính xác trích xuất, độ bao phủ/tỷ lệ cần sửa và khối lượng sau duyệt trên mẫu có đáp án; không lấy confidence tự báo hay kết quả tổng khớp tình cờ làm thước đo duy nhất.

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Antigravity điều phối cả CLI và MCP | CLI dễ lặp lại/kiểm thử; MCP cần cho tương tác CAD, nhưng cả hai phải gọi chung lõi nghiệp vụ | — Pending |
| Quy trình có checkpoint duyệt | Số liệu KCS và thao tác ghi CAD cần người dùng xác nhận, đặc biệt khi nhận dạng từ PDF/ảnh | — Pending |
| Dùng hồ sơ mẫu cộng với quy tắc được tài liệu hóa | Mẫu phản ánh cách làm đã được duyệt; quy tắc rõ ràng giúp tránh sao chép mù và cho phép kiểm thử | — Pending |
| V1 chỉ hoàn thiện K95/K98 | Đây là lát cắt nhỏ nhất bao trọn đọc mặt cắt → tính → cắt lớp → xuất KCS; giảm rủi ro mở rộng sớm | — Pending |
| Sao mẫu XLSM rồi xuất PDF | Bảo toàn biểu mẫu, macro và định dạng đã dùng thực tế thay vì xây lại hệ thống tài liệu | — Pending |
| PDF/ảnh nhận dạng có duyệt | Tận dụng tự động hóa nhưng không để sai tỷ lệ hoặc đường nhận dạng sai đi thẳng vào khối lượng | — Pending |
| Kết quả phải khớp mẫu sau làm tròn | Mục tiêu v1 là độ tin cậy và khả năng kiểm chứng, không chỉ tạo ra một con số gần đúng | — Pending |
| Mọi file nguồn là bất biến | Hồ sơ mẫu và bản vẽ gốc là tài liệu quan trọng; đầu ra phải tách biệt và có thể tái tạo | — Pending |
| run.json schema_version 1: một manifest mỗi run dir (option-a) | Một file mà các phase sau mở; UTF-8 JSON là định dạng golden; khớp D-16 (path/size/sha256) và D-09 (original + metres) | — Phase 1 (locked) |
| Station canonical_id = str(metres) | Km30+087 và Km30087 chia sẻ identity 30087 (D-12); hai cách viết cùng metres giữ nguyên original + provenance | — Phase 1 (locked) |
| verify_sources khóa run khi nguồn đổi/mất, không re-baseline sha256 | Hash-guard bảo toàn dấu vết đầu tiên; kcs check --run báo active/locked (D-13, D-14, D-15) | — Phase 1 (locked) |
| GoldenProfile v1: 2 dp + ROUND_HALF_UP (Excel ROUND) là quantization duy nhất ở ô báo cáo | Khớp Excel ROUND half-away-from-zero; interval và tổng giữ full precision, không dùng builtin round() (D-14, D-15) | — Phase 2 (locked) |
| AEA trên hiệu số metres thực; cọc phụ 30763.93 là station hạng nhất, không phải lưới 20 m | Độ dài interval luôn là chênh lệch metres canonical; station đầu đóng góp volume 0 (QTY-01, D-08) | — Phase 2 (locked) |
| Biên ngoài cọc nội suy full precision thành InterpolatedRow; ngoại suy/biên đảo/bằng bị từ chối | Nội suy t = (bound-left)/(right-left) không quantize; exact-on-coc giữ nguyên station (D-05..D-08) | — Phase 2 (locked) |
| Golden fixtures lưu displayed authority + volume full precision dạng JSON string; compare_to_fixture so khớp chuỗi chính xác | dtich G77 cached IEEE artifact không bao giờ là expected total; GoldenMismatch nêu bước sai đầu tiên (D-13, D-16) | — Phase 2 (locked) |
| Ingest fail-closed: CSV thiếu field, XLSX station trống trên hàng có area, coalesce theo Station.metres | Ragged CSV/XLSX không bao giờ thành zero hay crash ngoài IngestError; trùng lặp nhóm theo Decimal equality (D-04, CR-01..03) | — Phase 2 (locked) |
| Core không bao giờ mở DWG; AutoCAD MCP xuất DXF bản sao vào run/work | DWG là định dạng gốc AC1021; ezdxf chỉ đọc DXF; working DXF là file mới dưới run dir, hash-guard verify_sources trước parse (ING-03, T-03-01) | — Phase 3 (locked) |
| LWPOLYLINE/POLYLINE bulge densify qua virtual_entities, không giữ chord gốc | ARC_SAGITTA = 0.1 m; một _densify_virtual dùng chung cho cả hai; cung không thành chord, không self-overlap/sliver (ING-03, CR-04) | — Phase 3 (locked) |
| Applied repairs mutate working linework; compute dùng last approved approvals.json row (last-wins) | Re-confirm sau apply khôi phục compute_section_areas; ledger append-only, token cũ không license geometry mới; token_valid cần approved True + summary_hash khớp (CR-01/CR-02, D-05) | — Phase 3 (locked) |
| reject_repair exclude ghi kind+section_id; compute omits kind đó khỏi approved totals | status excluded + total None + lý do, không bao giờ là approved 0; repick khiến confirm_section từ chối handle đã bỏ (D-10, CR-03) | — Phase 3 (locked) |
| kcs discover load profile.json khi có; ghi default chỉ khi vắng | Profile version 2 được promote sống sót qua rediscover; discover ghi cad_meta.json; compute_areas copy insunits/measurement/profile_version/gap_tolerance/units lên areas.json; compute_section_areas từ chối khi units_confirmed chưa True (MAP-01, D-06, D-09, WR-04) | — Phase 3 (locked) |
| K98 1.275 là diện tích mỗi bên (8.5 × 0.15), không phải chiều dày; lưu per_side_area | Tránh nhầm depth/thickness; fixture Tong hop K98 ghi rõ per-side area (D-07, A1) | — Phase 4 (locked) |
| A1-A5 option-a: count × thickness (k98 2×0.15, k95 0.25, L/R extent độc lập 8.5) | Chiều dày/phạm vi suy từ golden Tong hop, sample-derived, override được (D-07, D-08, D-10) | — Phase 4 (locked) |
| QTY-04 roles: D=BVTC nền, E/F=prior nền, G=current-lot, H=lề loại trừ, K trộn lề, P=Còn lại nền-only | lề (le) bị từ chối làm mọi operand nền; fail-closed một ReconcileError (A4, T-04-04) | — Phase 4 (locked) |
| remaining.json = {remaining_payload_hash, rows}; overrun token gắn hash | Hash pin đúng rows mà token overrun có thể duyệt; remaining_approvals.json là ledger riêng (D-04, T-04-05) | — Phase 4 (locked) |
| Chỉ leftover ngắn hơn k95_lift_thickness là partial bottom lift duy nhất | Không trải đều phần dư; full K95 band dùng chiều dày cấu hình (D-06, A2) | — Phase 4 (locked) |
| Preview overlay DXF là identity D-14 (envelope + upper reference); component_id là xdata appid-KCS + trong JSON hash | Nhãn D-15 (class/index/side/thickness); token gắn preview_canonical hash (D-15) | — Phase 4 (locked) |
| Range gate là license commit duy nhất, gắn {section_id: preview_hash}; commit.json một output_path .dwg | Sequential preview không cross-invalidate; core không bao giờ mở/ghi DWG; host AutoCAD vẽ bản sao (D-16, T-04-01) | — Phase 4 (locked) |
| Dossier chain clip→fill→cell_diff→manifest→PDF→promote; mọi bản sao là DIAGNOSTIC trước duyệt | Official XLSM/PDF chỉ được promote sau token nội dung (summary_hash + sha256); cell_diff bẩn từ chối export; template nguồn byte-identical (CR-01, D-05, D-09, D-13) | — Phase 5 (locked) |
| Culvert proposal chỉ là bằng chứng, không phải khối lượng | Đề xuất từ PDF/XLSX không bao giờ đi qua helper tim/datum/AEA (PDF-06, D-13); số đề xuất phải được con người duyệt trước khi trở thành operand (Phase 9) | — Phase 9 (locked) |
| conflict_group chỉ là khóa nhóm của kỹ sư, không phải phê duyệt | Đề xuất giá trị mâu thuẫn lưu cả hai dưới cùng group; approve từ chối khi group còn bất đồng — không chọn bên thắng (D-16, T-09-07) | — Phase 9 (locked) |
| Evidence id được resolve ngược artifact run, không parse id | `_proposal_path` từ chối `/`, `\`, `.`/`..` trước mọi read/write (guard CR-01 dùng `_valid_section_name`); id ngoài proposals/ không thể chạm approvals.json (T-09-03, T-09-06) | — Phase 9 (locked) |
| Không có hold-out đã khóa ⇒ `accuracy_not_demonstrated` | EVAL-01/02/03 không thể đóng khi thiếu mẫu độc lập; docs eval ghi nguồn development-only, không sao chép số đáp án (Phase 9-07) | — Phase 9 (locked) |
| human_evidence mặc định trung thực `agent_param`/`human_confirmed: false` | Mỗi quyết định ghi đúng cơ chế thật; agent không thể tự xác nhận người (MAP-07, D-01, D-02) | — Phase 9 (locked) |
| OCR chỉ đề xuất, dùng lại record Phase 09 (method=ocr, readings pass 1, locator.ocr); id có hậu tố `-ocr{n}` | Vector và OCR trên cùng một vùng không đụng id; edit/approve gate của Phase 09 không phải sửa (PDF-07, D-05) | — Phase 10 (locked) |
| Pass sáng duy nhất (grayscale + gamma_1_5) bật ở tầng driver, core mặc định tắt | `op_culvert_ocr_propose`/`..._grid_ocr` mặc định `light=True` nên CLI/MCP luôn có pass D-01; test 10-01 giữ `readings == [pass 1]` trên gọi trần (D-01) | — Phase 10 (locked) |
| Trang xoay được OCR trên bản sao một trang trong bộ nhớ rồi ánh xạ lại bằng `page.derotation_matrix` | `Page.get_textpage_ocr` không bao giờ được gọi — lệch view-space đã probe; `propose_fields_ocr` không ghi lại `cluster.json` (RESEARCH Pitfall 1) | — Phase 10 (locked) |
| `op_ocr_setup` tải đúng hai URL `tessdata_fast` chính thức bằng `urllib.request`, ghi `ocr.json` cạnh thư mục tessdata | Không subprocess, không `setx`, không `TESSDATA_PREFIX` bền, không cài Tesseract; `confirm=True` là bước tường minh (D-10/D-11, T-10-SC) | — Phase 10 (locked) |
| Thiếu tessdata là `data.missing` + status ok ở `op_ocr_status`, nhưng op scan thì từ chối bằng lỗi có tên | Chẩn đoán thành công ≠ có bằng chứng: op scan không bao giờ ok với danh sách evidence rỗng (D-09, Pitfall 4) | — Phase 10 (locked) |
| Token `culvert_operand` hash theo **danh sách** `field_ids` đã duyệt; `operand_view` không truyền `field_ids` để đọc lại danh sách đã lưu, và `field_id` buộc là thành viên trước `token_valid` | Cùng một phép tính hash với `audit._current_hashes`; hash một phần tử của field đã buộc không bao giờ khớp token cấp cho hai cell, còn bỏ kiểm thành viên thì `extract_confirmed` lọt qua (D-14, CR-01) | — Phase 11 (locked) |
| Đơn vị dòng lấy từ `_FORMULA_UNITS` (m3 cho bốn công thức thể tích), không thêm khóa `unit` | Giữ nguyên shape `lines.json` đã pin; đơn vị gốc của mối nối đi theo ref `unit_volume` trên group (CUL-02, D-09/D-10) | — Phase 11 (locked) |
| Bảng làm tròn chỉ dùng được khi có `culvert_rule kind=rounding` token_valid **và** ít nhất một dòng mang cả `places` lẫn `mode` | Hai dòng mâu thuẫn cho cùng `(unit, step)` là `TakeoffError` chứ không chọn bên thắng; thiếu bảng thì dòng ở `preview_unrounded` và nêu tên rule thiếu (CUL-07, D-14) | — Phase 11 (locked) |
| Khóa gộp đốt là **nguồn** toán hạng của mọi role (`evidence_id`/`field_id`/`unit`), không phải số đã resolve lại | Hai dòng cùng nguồn khác số là một đốt; khác nguồn không bao giờ gộp; `group_count` vẫn là bội số đếm duy nhất nên `dot_ids` không nhân đôi phạm vi (CUL-01/02, D-02) | — Phase 11 (locked) |
| Bảng kg/m đã phát hiện chỉ dùng được cho khối lượng khi `culvert_rule kind=kgm` token_valid | Thiếu bảng là `missing_mass` và `results.missing_rule` nêu `kgm`; `takeoff.py` không chứa bảng đường kính→kg/m hay hằng số mật độ thép nào (CUL-05, D-08) | — Phase 11 (locked) |
| Cặp D-15 nằm TRONG `results['totals']` theo từng đơn vị gốc (`m3` và `m` không bao giờ cộng chung) | Đơn vị không có dòng `(unit, step total)` đã duyệt thì **không** có rule total, chỉ được nêu tên trong `missing_total_rule`; `difference` giữ nguyên Decimal của phép trừ, không quantize lại (CUL-07, D-15) | — Phase 11 (locked) |
| DRAFT nằm **bên trong** workbook (oddHeader từng sheet + banner trong `print_title_rows`), và file draft không được mang tên artefact đã duyệt | Một trang in ra không thể bị nhầm là bản đã duyệt; nhãn trong sách là thẩm quyền, tên file không được mâu thuẫn với nó (DOC-07, D-16) | — Phase 12 (locked) |
| Ghép cặp là **đề xuất** khóa theo identity (material + component + unit + sorted scope_ids); hai cell lệch nhau là `conflict`; thiếu một bên là `null` + lý do có tên | Không tự chọn phía gần số mong muốn và không thay số thiếu bằng 0; một proposal không ghi dòng `approvals.json` nào (REC-01, D-01, WR-04) | — Phase 12 (locked) |
| OFFICIAL do `official_blockers` quyết, còn `draft_blockers` là **hàm riêng** chứ không phải filter của `_culvert_blockers` | Audit và workbook trả lời hai câu hỏi khác nhau có chủ đích; `require_token` mặc định True nên chỉ một call site nới được (DOC-07, D-16) | — Phase 12 (locked) |
| Purchase là `RULE_KINDS` thứ tư; workbook purchase **sao chép** `purchase.json` và từ chối run không có nó, bằng tên | Thừa hưởng trọn vòng đời rule propose→approve→content-hash→stale-date→audit-effective mà không thêm store hay op duyệt; một writer tự tính lại là đường số thứ hai, một bảng mặc định là số đặt hàng vô căn cứ trên giấy (DOC-04..06, D-05, D-07, D-09) | — Phase 12 (locked) |
| Bộ tham chiếu là một khối: từ chối thì ghi lại `preparing` kèm blockers; "currently effective" dùng lại định nghĩa của audit | Một golden bộ phận không phải golden; close và audit không thể bất đồng về việc một group đã duyệt hay chưa (REC-03, D-13, D-15) | — Phase 12 (locked) |
| `_purchase_unsettled` là **một** helper cho cả hai predicate; so sánh coi `None` là rỗng, còn lại so dạng text kèm fallback Decimal-equality | Cờ DRAFT và cổng OFFICIAL không thể trôi khỏi nhau; số 0 hợp lệ dạng JSON number (`0`/`0.0`) phải settle được với `"0"` đã persist, nếu không một bảng đã đủ điều kiện sẽ không bao giờ rời DRAFT (DOC-07, D-08, D-16, 12-10) | — Phase 12 (locked) |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-09-19 after Phase 12 (reconciliation and controlled outputs) — verification passed 5/5 must-haves (SC5/DOC-07 closed by 12-10), code review 0 critical / 3 warning / 4 info, full suite 522 passed and the regression gate green across prior phases 08–11. REC-01..03 and DOC-04..07 moved to Validated; Phase 12 decisions logged here. Ready to plan Phase 13, not milestone acceptance.*
