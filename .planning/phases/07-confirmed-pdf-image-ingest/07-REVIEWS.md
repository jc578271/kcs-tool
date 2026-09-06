---
phase: 07
reviewers: [codex]
reviewed_at: 2026-09-06T03:23:41Z
plans_reviewed: [07-01-PLAN.md, 07-02-PLAN.md, 07-03-PLAN.md, 07-04-PLAN.md, 07-05-PLAN.md]
models:
  codex: "unknown"
model_sources:
  codex: "unknown"
---

# Cross-AI Plan Review — Phase 07

## Codex Review

codex review failed or returned empty output. stderr:
[2m2026-09-06T03:21:19.566340Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: 401 Unauthorized: {
  "error": {
    "message": "Could not validate your refresh token. Please try signing in again.",
    "type": "invalid_request_error",
    "param": null,
    "code": "invalid_refresh_token"
  }
}
[2m2026-09-06T03:21:19.566404Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:19.566777Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:19.567318Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:19.568560Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:19.568801Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:19.578485Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:20.025753Z[0m [31mERROR[0m [2mcodex_models_manager::manager[0m[2m:[0m failed to refresh available models: unexpected status 401 Unauthorized: Could not parse your authentication token. Please try signing in again., url: https://chatgpt.com/backend-api/codex/models?client_version=0.144.1, cf-ray: a36a57cf2e098554-HKG, request id: req_76d78fe27578477eb2a204d2dcd502a1, auth error: 401, auth error code: unauthorized_unknown
[2m2026-09-06T03:21:20.174896Z[0m [31mERROR[0m [2mcodex_models_manager::manager[0m[2m:[0m failed to refresh available models: unexpected status 401 Unauthorized: Could not parse your authentication token. Please try signing in again., url: https://chatgpt.com/backend-api/codex/models?client_version=0.144.1, cf-ray: a36a57cf2b29cb79-HKG, request id: req_8050b769aa134dedaaeb9abc2cdb9eb1, auth error: 401, auth error code: unauthorized_unknown
[2m2026-09-06T03:21:20.175481Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
OpenAI Codex v0.144.1
--------
[2m2026-09-06T03:21:21.079410Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[1mworkdir:[0m D:\cty566\kcs-tool
[1mmodel:[0m gpt-5.6-sol
[1mprovider:[0m openai
[1mapproval:[0m never
[1msandbox:[0m workspace-write [workdir, /tmp, $TMPDIR]
[1mreasoning effort:[0m low
[1mreasoning summaries:[0m none
[1msession id:[0m 01a074bc-1c2f-7370-8cf2-374ebb7b1621
--------
[36muser[0m
# Cross-AI Plan Review Request

You are reviewing implementation plans for a software project phase (already implemented).
Provide structured feedback on plan quality, completeness, and risks.

## Project Context
# KCS Tool

## What This Is

KCS Tool là bộ công cụ cục bộ cho kỹ sư KCS nền đường, được Antigravity điều phối qua CLI và MCP trên một máy Windows. Công cụ đọc bản vẽ mặt cắt ngang và dữ liệu liên quan, nhận diện các đường đen/hiện trạng, thiết kế, hoàn công và ranh giới lớp K; sau đó tính diện tích, khối lượng theo khoảng lý trình, cắt lớp đắp K95/K98 có bước duyệt, và xuất lại bản vẽ cùng hồ sơ KCS theo mẫu.

V1 tập trung làm trọn luồng đắp nền K95/K98 bằng chính bộ hồ sơ mẫu trong `templates/` làm nguồn quy tắc và bộ kiểm thử chuẩn. Mọi kết quả phải có dấu vết đủ để người dùng kiểm tra nguồn hình học, công thức, nội suy, làm tròn và dữ liệu đã điền vào hồ sơ.

## Core Value

Tạo ra số liệu diện tích và khối lượng K95/K98 có thể kiểm chứng, khớp hồ sơ mẫu đã duyệt sau cùng quy tắc làm tròn.

## Requirements

### Validated

- ✓ Công cụ có thể nhập mặt cắt từ DWG, PDF/ảnh và Excel/CSV mà không sửa file nguồn — Phase 1 (source immutability + CSV start-run slice: byte-identity, sha256, run.json manifest)
- ✓ Phương pháp tính, nội suy tại biên khoảng lý trình và quy tắc làm tròn được suy ra, tài liệu hóa và kiểm thử từ các bảng KCS/khối lượng mẫu — Phase 2 (GoldenProfile v1: 2 dp + ROUND_HALF_UP; AEA over actual station differences; off-cọc interpolation at full precision; extrapolation/reversed/equal bounds refused)
- ✓ Một ca K95 và một ca K98 đại diện trong `templates/` được dùng làm golden tests; kết quả tự động phải khớp số liệu mẫu sau làm tròn — Phase 2 (committed `tests/golden/k95_km30620_km30800.json` displayed 73484.24 and `k98_km30087_km30220.json` displayed 0.00; `compare_to_fixture` exact string compare)
- ✓ Công cụ nhận diện hoặc cho phép xác nhận đường đen/hiện trạng, đường thiết kế, đường hoàn công và ranh giới từng lớp K trên mỗi mặt cắt — Phase 3 (MappingProfile persist + propose-not-approve; confirm_section per-section; region-bounded discover; repair propose/accept/reject; profile.json survives rediscover)
- ✓ Người dùng có thể chọn một khoảng lý trình bất kỳ và nhận diện tích, khối lượng giữa đen–thiết kế, đen–hoàn công, thiết kế–hoàn công và riêng từng lớp K — Phase 3 (compute_section_areas per-station areas from confirmed role pairs; invalid geometry on named exception list, never in approved totals; units_confirmed gate; areas.json unit provenance)
- ✓ Công cụ sinh ranh giới K95/K98 từ đường chuẩn và quy tắc chiều dày/phạm vi cấu hình được, hiển thị preview và chỉ ghi vào bản sao DWG sau khi người dùng duyệt — Phase 4 (LiftProfile count/thickness/extents; generate_lifts K98 2×0.15 + K95 0.25 + one partial; preview DXF/JSON overlay; approve-section/range tokens; one commit.json; AutoCAD MCP host copy per LIFT_HOST_SEQUENCE; source DWG immutable)
- ✓ Công cụ xuất bảng Excel khối lượng, DWG đã cắt lớp/gắn nhãn, JSON kiểm toán, và bản sao hồ sơ KCS `.xlsm` giữ nguyên macro/định dạng rồi xuất PDF — Phase 4/5 (DOC-01..03: fill_dossier clone+fill qua Excel COM với cell_diff sạch; promote_pair cặp XLSM/PDF cùng stem sau token duyệt; checking.xlsx 3 sheet + DRAFT khi bị chặn; DWG cắt lớp qua AutoCAD host Phase 4; hồ sơ nguồn sha256 bất biến, UAT tự động 70/70 mục kiểm tra)

### Active

- [ ] Người dùng có thể yêu cầu và duyệt từng bước xử lý từ Antigravity; Antigravity gọi cùng một lõi nghiệp vụ qua CLI và MCP.
- [ ] Với PDF/ảnh, công cụ nhận dạng vector/OCR khi có thể và bắt buộc người dùng xác nhận tỷ lệ, tim, cao độ và các đường hình học trước khi tính.
- [ ] Khi dữ liệu thiếu, đường giao nhau không hợp lệ hoặc nhận dạng có độ tin cậy thấp, công cụ dừng tại checkpoint và nêu rõ nội dung cần người dùng xác nhận thay vì tự đoán.

### Out of Scope

- Đọc trực tiếp đối tượng Civil 3D như alignment, sample line, section, surface hoặc corridor — DWG/PDF/bảng dữ liệu đủ cho v1; chỉ thêm khi luồng K95/K98 đã được kiểm chứng.
- Tự động hóa đầy đủ đắp lề K95, thay đất, đào nền và đào khuôn — bộ mẫu vẫn được giữ làm tham chiếu, nhưng triển khai sau khi v1 K95/K98 ổn định.
- Số hóa ảnh scan hoàn toàn không cần người duyệt — rủi ro sai tỷ lệ và chọn nhầm đường không phù hợp với mục tiêu kiểm chứng.
- Web app, tài khoản, phân quyền, máy chủ hoặc cộng tác thời gian thực — v1 chạy cục bộ cho một người dùng trên Windows.
- Bộ sinh hồ sơ tổng quát cho mọi biểu mẫu KCS — v1 sao chép và điền đúng các workbook mẫu K95/K98 hiện có.
- Ghi đè bản vẽ hoặc hồ sơ nguồn — mọi thay đổi được ghi vào thư mục đầu ra hoặc bản sao mới.

## Context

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

## Phase 07: Confirmed PDF/Image Ingest
### Roadmap Section
### Phase 7: Confirmed PDF/Image Ingest

**Goal**: User can ingest PDF or image cross-sections only after confirming scale, tim, elevation, and picked lines
**Mode:** mvp
**Depends on**: Phase 6
**Requirements**: ING-05
**Success Criteria** (what must be TRUE):

  1. User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines
  2. User sees a PDF/image section stay uncomputed when scale, tim, elevation, or line picks are unconfirmed or low-confidence
  3. User can obtain the same area and volume kinds from a confirmed PDF/image section as from the DWG path; this path is not required for the first DWG golden match

**Plans:** 5/5 plans executed (4 executed; 1 gap closure)

Plans:
**Wave 1**

- [x] 07-01-PLAN.md — Wave 0 tests and pymupdf runtime pin

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 07-02-PLAN.md — Tracer: confirmed vector PDF through areas and AEA

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 07-03-PLAN.md — Raster drafts, edits, fragments, primary station, external measure

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 07-04-PLAN.md — Audit projection and D-16 paired UAT

**Wave 5** *(gap closure; blocked on Wave 4)*

- [x] 07-05-PLAN.md — Raster-draft geometry confirm and same-page path-id namespace

### Requirements Addressed
# Requirements: KCS Tool

**Defined:** 2026-08-27
**Core Value:** Tạo ra số liệu diện tích và khối lượng K95/K98 có thể kiểm chứng, khớp hồ sơ mẫu đã duyệt sau cùng quy tắc làm tròn.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Ingest

- [x] **ING-01**: User can run a job without modifying source DWG, XLSM, PDF, XLSX, or CSV; all writes go to a new run output folder and source hashes are recorded
- [x] **ING-02**: User can enter mixed station strings (`Km30+087`, `Km30087`, `30763.93`, comma or dot decimals) and see the original display string preserved in outputs
- [x] **ING-03**: User can ingest 2D cross-sections from a DWG via AutoCAD MCP into a working DXF copy without QSAVE of the source drawing
- [x] **ING-04**: User can ingest tabulated stations and areas from Excel/CSV as corroborating quantity data
- [x] **ING-05**: User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines; this path may trail the first DWG golden match
- [x] **ING-06**: User can keep Vietnamese labels and diacritics through ingest and dossier export

### Mapping and review

- [x] **MAP-01**: User can store a per-project mapping profile for existing/design/as-built/K-layer CAD layers, colors, and linetypes
- [x] **MAP-02**: User must confirm existing, design, as-built, and K-boundary lines on every cross-section before that section is computed
- [x] **MAP-03**: User can review proposed CAD gap/topology repairs and apply them only after per-location approval
- [x] **MAP-04**: User sees the run pause, not complete, when a required checkpoint is unanswered; CLI and MCP refuse CAD/Excel writes without the same approval tokens

### Geometry and quantities

- [x] **GEO-01**: User can obtain per-station areas for existing–design, existing–as-built, design–as-built, and each K layer
- [x] **GEO-02**: User does not see unclosed or self-intersecting polygons included in approved totals; those stations stay on a named exception list
- [x] **QTY-01**: User can request an arbitrary chainage range, including unequal station spacing and extra cọc, and receive interval lengths from actual station differences
- [x] **QTY-02**: User can obtain volumes using average-end-area `V = L × (A₁ + A₂) / 2` matching the approved sample method
- [x] **QTY-03**: User can obtain printed totals that match golden workbook cells after the documented rounding policy; intermediate values keep full precision
- [x] **QTY-04**: User can obtain this-period remaining quantities versus BVTC and prior lots for nền only, without mixing shoulder (lề) into nền K95

### Layer cut

- [x] **LAY-01**: User can generate K95/K98 lift boundaries from sample-derived, configurable thickness and lateral extent — not from the K-label string or invented TCVN folklore
- [x] **LAY-02**: User can preview hatch and labels, then write a new annotated DWG copy only after approval; the source DWG stays unchanged

### Dossier and audit

- [x] **DOC-01**: User can clone the matching K95 or K98 `.xlsm` template for a chainage range, fill mapped cells, and keep VBA, formulas, named ranges, and print areas
- [x] **DOC-02**: User can export a PDF of the KCS print set with print areas honored
- [x] **DOC-03**: User can export a working quantity workbook (xlsx) at per-station grain for checking before opening the XLSM
- [x] **AUD-01**: User can inspect an audit JSON that records source hashes, mapping version, chosen entity ids, polygons, areas, lengths, AEA formula, rounding stage, and approval decisions
- [x] **AUD-02**: User can fail a run when golden K95 `Km30+620–Km30+800` or K98 `Km30+087–Km30+220` differs after documented rounding, with station/lift/cell coordinates
- [x] **RUN-01**: User can drive the same calculation core from Antigravity, CLI, and MCP so chat, tests, and CAD produce the same numbers

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap until promoted.

### After DWG path is trusted (v1.x)

- **C3D-01**: User can ingest Civil 3D alignment, sample line, and surface/section objects as an alternative geometry source
- **PDF-01**: User can rely on a hardened PDF/image path (same CP-02 confirms) without blocking DWG golden tests
- **BAT-01**: User can batch all sample-package K95 and K98 ranges in one đợt after a single range matches golden

### After KCS numbers are trusted (v1.x)

- **PAY-01**: User can fill THKL / IPC payment workbooks from accepted KCS quantities
- **IDX-01**: User can fill Muc luc / NKTC dates from existing lists only, without inventing a calendar

### Later categories (v2+)

- **CAT-01**: User can process đắp lề K95, K95 thay đất, đào nền, and đào khuôn with their own templates
- **LAB-01**: User can import real compaction/lab results into KT sheets
- **HAUL-01**: User can produce mass-haul or cost outputs

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Silent OCR/vision to paid quantities | Digit/scale errors become payment errors; CP-02 is mandatory |
| Overwrite source DWG/XLSM/PDF | Approved records are legal artifacts |
| Auto-close CAD gaps without approval | Invented geometry would become m³ |
| Prismoidal / TIN volume as default | Golden KL/dtich use AEA; changing method breaks signed appendices |
| Excel “Precision as displayed” | Permanent workbook-wide data loss |
| One XLSM for entire Km30–32 package | Sample splits by range and category |
| Mix lề into nền K95 | Quantity sheet and folders already split them |
| Generic KCS form designer | v1 clones existing K95/K98 workbooks |
| Treat `RANDBETWEEN` / leftover `TĐ` sheets as survey truth | Template junk, not field data |
| Web app, accounts, realtime collab | v1 is one Windows workstation beside AutoCAD/Excel |
| openpyxl `save()` of KCS `.xlsm` | Drops VBA/ActiveX/print settings |
| Nested MCP / two calculation kernels | Same number must come from CLI, MCP, and Antigravity |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| ING-01 | Phase 1 | Complete |
| ING-02 | Phase 1 | Complete |
| ING-03 | Phase 3 | Complete |
| ING-04 | Phase 2 | Complete |
| ING-05 | Phase 7 | Complete |
| ING-06 | Phase 1 | Complete |
| MAP-01 | Phase 3 | Complete |
| MAP-02 | Phase 3 | Complete |
| MAP-03 | Phase 3 | Complete |
| MAP-04 | Phase 3 | Complete |
| GEO-01 | Phase 3 | Complete |
| GEO-02 | Phase 3 | Complete |
| QTY-01 | Phase 2 | Complete |
| QTY-02 | Phase 2 | Complete |
| QTY-03 | Phase 2 | Complete |
| QTY-04 | Phase 4 | Complete |
| LAY-01 | Phase 4 | Complete |
| LAY-02 | Phase 4 | Complete |
| DOC-01 | Phase 5 | Complete |
| DOC-02 | Phase 5 | Complete |
| DOC-03 | Phase 5 | Complete |
| AUD-01 | Phase 6 | Complete |
| AUD-02 | Phase 6 | Complete |
| RUN-01 | Phase 6 | Complete |

**Coverage:**

- v1 requirements: 24 total
- Mapped to phases: 24
- Unmapped: 0

---
*Requirements defined: 2026-08-27*
*Last updated: 2026-08-27 after roadmap mapping*

### User Decisions (CONTEXT.md)
# Phase 7: Confirmed PDF/Image Ingest - Context

**Gathered:** 2026-09-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 7 adds vector PDF and raster-image cross-sections as geometry sources for the existing K95/K98 calculation core. The user selects pages and section regions, confirms station identity and an explicit page/image-to-engineering-coordinate calibration, then confirms the selected or traced lines. A section remains uncomputed while scale, tim, elevation datum, line picks, or their confidence remain unresolved.

Confirmed geometry must yield the same area and volume kinds as the DWG path through the existing Shapely/Decimal area and AEA functions, not a second calculation kernel. Source identity, calibration evidence, transformations, chosen geometry, corrections, and approvals must remain reconstructable in the existing audit path. CLI and MCP expose the same shared business operations for Antigravity.

This phase does not add a web application, cloud OCR service, in-core AI/automatic raster-vectorization engine, Civil 3D object ingestion, other earthwork categories, or batch processing of an entire đợt. Antigravity may supply proposed raster points, but those are untrusted drafts until the user reviews and confirms them. Source DWG/PDF/images and reference documents remain read-only; generated previews, fixtures, and outputs are new run-local/work-copy artifacts.

**Dependency status at discussion:** ROADMAP.md still lists Phase 6 as In Progress, with 5/5 plans executed. Capturing this context does not mark Phase 6 complete or replace its normal verification/transition step.

</domain>

<decisions>
## Implementation Decisions

### Pages, section regions, and station identity
- **D-01:** Begin PDF selection with a page list and thumbnails. The user chooses the relevant pages before geometry extraction; do not extract geometry from the entire document by default or introduce automatic page classification as the primary flow.
- **D-02:** The user explicitly identifies a rectangular region for each section on the selected page/preview. Show the region back for confirmation and retain enough of the drawing to identify its lines, tim, and reference marks. Do not automatically partition pages into sections based on guessed layout.
- **D-03:** Use existing PDF text labels only as proposed station identity. The user confirms or corrects the label-to-region association; when a scan has no extractable text, the user supplies the station. Reuse station normalization while retaining the original display string. Do not add OCR merely to manufacture a station label.
- **D-04:** When several pages/images contain the same canonical station, present the candidates and require the user to choose one primary geometry source for the current calculation. Other candidates remain traceable references, not additional contributions. Never silently merge or average geometry from competing versions.

### Calibration, tim, and elevation evidence
- **D-05:** Capture calibration through marked dimensions: two image/page points with a known real horizontal distance, and two points with a known real elevation difference. Derive and show horizontal and vertical scales separately for review; neither pixels, PDF points, page size, nor DPI are engineering metres by default.
- **D-06:** The user directly marks the tim and an elevation-datum line/point on the image, and enters its real elevation. The preview shows the resulting axes, left/right direction, and elevation reference. Do not infer tim from the crop midpoint, envelope midpoint, or design endpoints.
- **D-07:** Calibrate every section region independently with its own horizontal/vertical anchors. Similar appearance or placement on the same page does not authorize sharing a scale. Tim and datum are also section-local.
- **D-08:** A dimension/elevation value that is unreadable on the image may be supplied from another identified document, with the document and page/cell locator retained as evidence alongside the marked anchor. The anchor's position on the actual image must still be identifiable; external numbers do not license guessing a blurred point. Referenced source files follow the inherited identity/hash and read-only contracts.

### Vector picks and raster proposals
- **D-09:** For vector PDFs, render extracted candidate paths with IDs. The user selects IDs and assigns existing/design/as-built/K-boundary roles. Do not rely on PDF stroke color or style to assign authoritative CAD semantics, and do not build an automatic role classifier for the selected flow.
- **D-10:** For raster images, **Antigravity supplies the initial proposed point sequences**. The user reviews, corrects, and confirms them against the original-image overlay. KCS accepts and validates these drafts through its shared operations; it does not embed an OCR/vision provider or automatically vectorize scans. A host-generated proposal is not a human approval and cannot itself authorize computation.
- **D-11:** Allow correction of individual points or segments by adding, deleting, or changing points on the affected line, while retaining other lines. Regenerate the overlay and require a fresh geometry approval for the affected section. An unchanged calibration need not be repeated, but the old geometry token must not authorize corrected coordinates.
- **D-12:** When a logical vector line is split into several paths, let the user select multiple IDs and inspect their ordering and joins as one logical line. Any missing bridge or other topology repair still follows the existing per-location proposal/approval flow. Selecting fragments is not permission to invent connecting geometry.

### Preview, confirmation sequence, and first reference case
- **D-13:** The required review view is an overlay on the original image, accompanied by a parameter/status table. Show selected lines and IDs, tim, marked calibration anchors, H/V scales, elevation reference, role assignments, and unresolved items. Preserve the original drawing beneath the overlay so the user can see tracing errors rather than inspecting only a clean redraw.
- **D-14:** Use two explicit approval steps per section: first station identity plus calibration/tim/datum, then the selected/traced geometry on the calibrated overlay. A line-only edit invalidates the section's geometry approval while leaving unchanged calibration valid. Changing calibration requires renewed calibration and geometry approval for that section, and invalidates dependent quantities/output approvals under the inherited content-hash rules. Proposing content and approving it remain separate operations.
- **D-15:** In Antigravity, the user may enter the reviewer identity once for a run. Display that identity at each approval, allow it to be changed, and pass it explicitly with every approval operation. This is a host interaction convenience, not removal of the shared-core reviewer requirement, Windows-account inference, a generic `human` approval, or permission to approve subsequent steps automatically.
- **D-16:** The first visual/reference exercise uses vector PDF and raster-image versions of selected sections from a **working copy of the existing sample DWG**, compared with the same confirmed reference geometry. Never alter or QSAVE the source DWG. Establish the actual sections and usable anchors during research; do not invent fixture measurements or treat generated imagery as already approved. This controlled paired-source exercise is not proof of accuracy on every real-world scan or distorted photograph.

### Inherited safety and calculation contracts
- Source files remain immutable and hash-guarded; source changes are not resolved by silently accepting a new baseline.
- Missing, low-confidence, unconfirmed, or invalid required geometry never becomes an accepted zero or an approved total. Existing named exceptions and paused/provisional behavior continue; unresolved PDF/image sections themselves remain uncomputed.
- Use the existing area and full-precision Decimal AEA/rounding paths. Preserve explicit source/page/region, transform, line/point, station/component, and approval provenance rather than dropping it at normalization.
- Official approvals retain the Phase 6 summary, canonical payload/hash, reviewer, timestamp, driver, version, and effective/stale history. Existing golden and official-write gates remain applicable.

### Claude's Discretion
- No additional product choices were explicitly delegated. Research/planning may choose the smallest implementation details consistent with the decisions above: module/helper names, CLI/MCP operation names, JSON shapes, stable path/point IDs, artifact filenames, and thumbnail/overlay layout.
- Use existing local dependencies and shared operation/approval patterns. The page/point selection contract must be usable from CLI/MCP and Antigravity without introducing a separate interactive web application or in-core AI service.
- Choose coordinate-frame representation and transformation bookkeeping, provided original page/image coordinates, crop/render orientation, real anchors, and the effective transform are explicit and auditable. Derive validation/approximation policy from evidence; do not invent trusted scale defaults, silently smooth traces, or certify unsupported distorted inputs.
- Choose the minimal approved-section-area-to-AEA adapter and calibration-aware audit extensions. Reuse current calculation functions rather than taking a new numeric path or assuming missing adapters already exist.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and inherited contracts
- `.planning/ROADMAP.md` § "Phase 7: Confirmed PDF/Image Ingest" — Fixed ING-05 scope, Phase 6 dependency, and the three success criteria, including area/volume-kind parity.
- `.planning/REQUIREMENTS.md` § `ING-05`, `ING-01`, `MAP-02`, `MAP-04`, `AUD-01`, `RUN-01`, and "Out of Scope" — Human-confirmed inputs, immutable sources, shared drivers, auditability, and prohibition of silent OCR-to-quantities.
- `.planning/PROJECT.md` § "Constraints" and "Key Decisions" — Existing source, station, Decimal/AEA, geometry, and approval contracts.
- `.claude/CLAUDE.md` — Authoritative Python/Windows stack and host/core split; PyMuPDF for PDF extraction/rendering, human confirmation of raster proposals, no nested MCP, no in-core OCR/vectorization engine, and AutoCAD work-copy handling.
- `.planning/phases/03-confirmed-dwg-geometry/03-CONTEXT.md` — Existing role picks, per-section confirmation, explicit topology repairs, invalid-geometry exceptions, and content-bound approvals.
- `.planning/phases/04-remaining-quantities-and-lift-cut/04-CONTEXT.md` — Confirmed tim/reference/envelope semantics, components, downstream preview hashes, and official-write gating.
- `.planning/phases/06-audit-pack-and-one-core/06-CONTEXT.md` — Shared operation envelope, proposal/approval separation, explicit reviewer provenance, self-contained audit, and driver parity.

### PDF/image-specific research and caveats
- `.planning/research/FEATURES.md` § `CP-02` and `CP-03` — Scale/tim/datum/section identity and audited transformation, followed by confirmation of line roles.
- `.planning/research/PITFALLS.md` — PDF/image horizontal/vertical scale and confirmation pitfalls; unconfirmed raster input is not quantity evidence.
- `.planning/research/ARCHITECTURE.md` — Historical PDF adapter/transform concepts only. Its proposed module layout is not evidence of implemented code; current source and project instructions take precedence.

### Reference source and executable reuse evidence
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` — User-selected source for the first paired vector-PDF/raster-image exercise; use a work copy and confirmed reference sections only.
- `tests/conftest.py` — Existing confirmed-section tracer/helper and canonical geometry summary shape.
- `tests/test_confirm.py` — Existing CLI discovery/confirmation/area tracer with a 20 m² reference, paused totals, and units-confirmation checks; a controlled reuse/test anchor, not a substitute for the selected DWG exercise.
- `tests/test_area.py` — Existing area kinds, components, and invalid-geometry behavior.
- `tests/test_calc.py` — Existing Decimal AEA, interpolation, and invalid-range behavior.
- `tests/test_kcs_mcp.py` — Existing CLI/MCP canonical-payload parity patterns.

No separate Phase 7 `SPEC.md`, external specification, or ADR was supplied. The roadmap/requirements, inherited contracts, decisions above, and verified source evidence govern this phase.

</canonical_refs>

<code_context>
## Existing Code Insights

These are read-only scout findings, not executed validation or claims that Phase 7 is already implemented.

### Reusable Assets
- `src/kcs_core/run.py`: source path/type/role/size/SHA-256 and the changed/missing-source lock. PDF registration already exists, but the current extension allowlist does not accept images.
- `src/kcs_core/geometry.py`: `SectionProposal` carries identity, station, confidence, entities, blocking reason, and evidence. Existing discovery groups CAD text/geometry; it is not a PDF page or crop detector.
- `src/kcs_core/profile.py` and `src/kcs_core/area.py`: complete-summary hashes, matching approval tokens, `units_confirmed`, selected-point polygon calculation, exceptions, and provisional results without run totals. Current confirmation does **not** establish complete H/V/tim/datum confirmation; adding fields to a hash alone does not implement CP-02.
- `src/kcs_core/calc.py`: existing full-precision AEA, actual station differences, interpolation, and report rounding. `src/kcs_core/reconcile.py` provides approved K-region loading and `_remaining_table()` as adapter precedents.
- `src/kcs_core/ops.py`, `src/kcs_cli/main.py`, and `src/kcs_mcp/server.py`: the shared-operation seam already exists, with the `status/data/artifacts/checkpoints/errors` envelope and human-summary/canonical-payload/hash proposal pattern.
- `src/kcs_core/audit.py`: existing effective geometry and decision aggregation can be extended with source-page/region, calibration, transform, and raster-proposal evidence.
- `pyproject.toml` and `uv.lock`: PyMuPDF is currently in the **development** dependency group, with the lockfile recording 1.28.2. A shipped ingest path cannot assume a runtime-only installation includes it. No PDF/image extraction or calibration implementation surfaced in the targeted source scout.

### Established Patterns
- Keep adapters thin and quantities in one core. Both CLI and MCP must enforce the same calibration and geometry gates, not merely document them in the Antigravity conversation.
- Keep numeric serialization as Decimal strings and preserve human-readable station labels alongside canonical identity.
- Bind approvals to the exact displayed summary and current canonical content. Retain append-only history and distinguish effective, superseded, rejected, and stale decisions.
- Never turn uncertain input into plausible geometry through implicit repair, automatic smoothing, inferred tim, or a source/metadata fallback.

### Integration Points and Gaps to Address in Planning
- Add source-aware PDF/image proposals and validated calibration at the confirmed-summary boundary, carrying original coordinates and transformation evidence into normalized engineering geometry.
- The current `op_volume()` consumes tabular artifacts, not calculated section areas. Area calculation and AEA both exist, but a general confirmed-section-area-to-AEA bridge is **not already wired**. Reuse the engines and adapter precedents to meet the Phase 7 volume-kind criterion.
- Existing audit geometry uses an explicit field projection. New calibration/page metadata added to a summary will **not automatically reach audit.json**; extend that projection deliberately.
- Existing section confirmation still has legacy reviewer behavior. New PDF/image approvals must use the explicit reviewer/provenance contract rather than copying a hardcoded `human` default.
- The lift convenience helper in `src/kcs_core/lift.py` derives an envelope midpoint/top reference. Those values are not evidence of user-confirmed PDF/image tim or elevation datum and must not substitute for D-06.
- No PDF/image test fixtures or established real cross-section PDF/image source surfaced in the scout. D-16 defines the first paired reference exercise; research must determine the actual working-copy extraction and confirmed anchors before locking fixtures.

</code_context>

<specifics>
## Specific Ideas

- Preferred flow: `page thumbnails → selected page → explicit section rectangle → confirmed station → calibration preview/approval → vector ID picks or Antigravity raster points → corrected overlay/geometry approval → shared areas and AEA`.
- A useful review row contains source/page/region, original station label, horizontal anchors and distance, vertical anchors and elevation difference, H/V scales, marked tim, datum/elevation, selected line IDs/roles, and outstanding issues.
- Raster assistance belongs to the externally orchestrating Antigravity host. The user chose host-proposed points rather than requiring every initial trace to be typed manually; this must not be reinterpreted as permission for an automatic OCR/AI subsystem inside KCS.
- Separate calibration and geometry approval keeps line corrections local without making users repeat unchanged measurements. A changed scale or datum must not leave old geometry/quantity approvals apparently valid.
- Controlled PDF/raster images derived from the sample DWG give a known source for comparison. Report their coverage honestly; do not claim arbitrary scan/photo reliability from those cases.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope. No new feature or backlog item was requested. Broader real-world PDF/image hardening remains distinct from the controlled first reference exercise and is already identified as `PDF-01` in `.planning/REQUIREMENTS.md`.

</deferred>

---

*Phase: 7-Confirmed PDF/Image Ingest*
*Context gathered: 2026-09-05*

### Research Findings
# Phase 7: Confirmed PDF/Image Ingest - Research

**Researched:** 2026-09-05
**Domain:** Human-confirmed vector-PDF and raster-image cross-section ingest feeding the existing K95/K98 Shapely/Decimal area + AEA core
**Confidence:** HIGH for codebase contracts and installed-stack behavior (read/probed this session); MEDIUM for PyMuPDF doc citations; LOW for web-search synthesis (corroboration only)

## Summary

Phase 7 is an **adapter + checkpoint** phase, not a new calculation phase. Every numeric behavior already exists: `compute_section_areas()` produces per-kind areas from confirmed summaries (`src/kcs_core/area.py`), and `compute_aea()` produces full-precision AEA over any per-station series (`src/kcs_core/calc.py`). The reconcile module already proves the adapter shape: `_remaining_table()` packs computed rows into a `TabularTable` and hands it to `compute_aea` so "compute_aea owns interval math and report rounding (QTY-02 reuse; no second volume formula)" `[VERIFIED: src/kcs_core/reconcile.py:248-272]`. Phase 7's real work is: (1) PyMuPDF page/region/station/path extraction as *proposals*, (2) a confirmed, content-hashed calibration (H/V anchors, tim, datum) that maps page/image coordinates into the engineering frame the area engine already consumes, (3) a two-step approval sequence with explicit reviewer provenance, and (4) a thin confirmed-section-area-to-AEA bridge using the `_remaining_table` precedent.

PyMuPDF 1.28.2 is already installed in the project env and its exact API behavior was probed end to end this session: `get_drawings()` returns path dicts with `('l'|'c'|'re'|'qu', Point...)` items; `get_text('words')` returns `(x0,y0,x1,y1,word,block,line,word_no)`; `get_pixmap(matrix=Matrix(z,z), alpha=False).tobytes('png')` renders; a raster image opens as a one-page document (`pymupdf.open(stream=..., filetype='png')`) with zero drawings and zero words; and the page coordinate space is points with **y increasing downward** — MuPDF docs: "Units are in points, where 72 points is 1 inch" `[CITED: pymupdf.readthedocs.io/en/latest/rect.html]`. The decisive trap verified by probe: an image opened as a document reports `page.rect` in points = **pixels x 72/96** (a 96-dpi assumption), so pixel counts and page coordinates differ by exactly 4/3. All anchors, picks, and overlays must live in ONE declared page space, recorded in calibration evidence.

**Primary recommendation:** Build one new core module (`src/kcs_core/pdfimg.py`, name is discretionary) that proposes pages/regions/stations/paths, validates and content-hashes calibration, normalizes picked geometry into engineering `(offset, elev)` Decimal coordinates, and reuses `compute_section_areas`/`compute_aea` unchanged behind new `op_pdf_*` shared operations with two approval steps (calibration, then geometry) carrying explicit reviewer provenance. Promote `pymupdf` from the dev dependency group to runtime dependencies. Generate Phase 7 test fixtures synthetically with PyMuPDF (AutoCAD-free); reserve the D-16 DWG-derived paired exercise for UAT with a work-copy host sequence.

## User Constraints (from CONTEXT.md)

### Locked Decisions (verbatim from 07-CONTEXT.md)

### Pages, section regions, and station identity
- **D-01:** Begin PDF selection with a page list and thumbnails. The user chooses the relevant pages before geometry extraction; do not extract geometry from the entire document by default or introduce automatic page classification as the primary flow.
- **D-02:** The user explicitly identifies a rectangular region for each section on the selected page/preview. Show the region back for confirmation and retain enough of the drawing to identify its lines, tim, and reference marks. Do not automatically partition pages into sections based on guessed layout.
- **D-03:** Use existing PDF text labels only as proposed station identity. The user confirms or corrects the label-to-region association; when a scan has no extractable text, the user supplies the station. Reuse station normalization while retaining the original display string. Do not add OCR merely to manufacture a station label.
- **D-04:** When several pages/images contain the same canonical station, present the candidates and require the user to choose one primary geometry source for the current calculation. Other candidates remain traceable references, not additional contributions. Never silently merge or average geometry from competing versions.

### Calibration, tim, and elevation evidence
- **D-05:** Capture calibration through marked dimensions: two image/page points with a known real horizontal distance, and two points with a known real elevation difference. Derive and show horizontal and vertical scales separately for review; neither pixels, PDF points, page size, nor DPI are engineering metres by default.
- **D-06:** The user directly marks the tim and an elevation-datum line/point on the image, and enters its real elevation. The preview shows the resulting axes, left/right direction, and elevation reference. Do not infer tim from the crop midpoint, envelope midpoint, or design endpoints.
- **D-07:** Calibrate every section region independently with its own horizontal/vertical anchors. Similar appearance or placement on the same page does not authorize sharing a scale. Tim and datum are also section-local.
- **D-08:** A dimension/elevation value that is unreadable on the image may be supplied from another identified document, with the document and page/cell locator retained as evidence alongside the marked anchor. The anchor's position on the actual image must still be identifiable; external numbers do not license guessing a blurred point. Referenced source files follow the inherited identity/hash and read-only contracts.

### Vector picks and raster proposals
- **D-09:** For vector PDFs, render extracted candidate paths with IDs. The user selects IDs and assigns existing/design/as-built/K-boundary roles. Do not rely on PDF stroke color or style to assign authoritative CAD semantics, and do not build an automatic role classifier for the selected flow.
- **D-10:** For raster images, **Antigravity supplies the initial proposed point sequences**. The user reviews, corrects, and confirms them against the original-image overlay. KCS accepts and validates these drafts through its shared operations; it does not embed an OCR/vision provider or automatically vectorize scans. A host-generated proposal is not a human approval and cannot itself authorize computation.
- **D-11:** Allow correction of individual points or segments by adding, deleting, or changing points on the affected line, while retaining other lines. Regenerate the overlay and require a fresh geometry approval for the affected section. An unchanged calibration need not be repeated, but the old geometry token must not authorize corrected coordinates.
- **D-12:** When a logical vector line is split into several paths, let the user select multiple IDs and inspect their ordering and joins as one logical line. Any missing bridge or other topology repair still follows the existing per-location proposal/approval flow. Selecting fragments is not permission to invent connecting geometry.

### Preview, confirmation sequence, and first reference case
- **D-13:** The required review view is an overlay on the original image, accompanied by a parameter/status table. Show selected lines and IDs, tim, marked calibration anchors, H/V scales, elevation reference, role assignments, and unresolved items. Preserve the original drawing beneath the overlay so the user can see tracing errors rather than inspecting only a clean redraw.
- **D-14:** Use two explicit approval steps per section: first station identity plus calibration/tim/datum, then the selected/traced geometry on the calibrated overlay. A line-only edit invalidates the section's geometry approval while leaving unchanged calibration valid. Changing calibration requires renewed calibration and geometry approval for that section, and invalidates dependent quantities/output approvals under the inherited content-hash rules. Proposing content and approving it remain separate operations.
- **D-15:** In Antigravity, the user may enter the reviewer identity once for a run. Display that identity at each approval, allow it to be changed, and pass it explicitly with every approval operation. This is a host interaction convenience, not removal of the shared-core reviewer requirement, Windows-account inference, a generic `human` approval, or permission to approve subsequent steps automatically.
- **D-16:** The first visual/reference exercise uses vector PDF and raster-image versions of selected sections from a **working copy of the existing sample DWG**, compared with the same confirmed reference geometry. Never alter or QSAVE the source DWG. Establish the actual sections and usable anchors during research; do not invent fixture measurements or treat generated imagery as already approved. This controlled paired-source exercise is not proof of accuracy on every real-world scan or distorted photograph.

### Inherited safety and calculation contracts
- Source files remain immutable and hash-guarded; source changes are not resolved by silently accepting a new baseline.
- Missing, low-confidence, unconfirmed, or invalid required geometry never becomes an accepted zero or an approved total. Existing named exceptions and paused/provisional behavior continue; unresolved PDF/image sections themselves remain uncomputed.
- Use the existing area and full-precision Decimal AEA/rounding paths. Preserve explicit source/page/region, transform, line/point, station/component, and approval provenance rather than dropping it at normalization.
- Official approvals retain the Phase 6 summary, canonical payload/hash, reviewer, timestamp, driver, version, and effective/stale history. Existing golden and official-write gates remain applicable.

### Claude's Discretion (verbatim)
- No additional product choices were explicitly delegated. Research/planning may choose the smallest implementation details consistent with the decisions above: module/helper names, CLI/MCP operation names, JSON shapes, stable path/point IDs, artifact filenames, and thumbnail/overlay layout.
- Use existing local dependencies and shared operation/approval patterns. The page/point selection contract must be usable from CLI/MCP and Antigravity without introducing a separate interactive web application or in-core AI service.
- Choose coordinate-frame representation and transformation bookkeeping, provided original page/image coordinates, crop/render orientation, real anchors, and the effective transform are explicit and auditable. Derive validation/approximation policy from evidence; do not invent trusted scale defaults, silently smooth traces, or certify unsupported distorted inputs.
- Choose the minimal approved-section-area-to-AEA adapter and calibration-aware audit extensions. Reuse current calculation functions rather than taking a new numeric path or assuming missing adapters already exist.

### Deferred Ideas (OUT OF SCOPE)
- None — discussion stayed within phase scope. Broader real-world PDF/image hardening remains distinct from the controlled first reference exercise and is already identified as `PDF-01` in `.planning/REQUIREMENTS.md`.

## Project Constraints (from CLAUDE.md)

Directives from `.claude/CLAUDE.md` that bind this phase:

- **Stack lock:** Python 3.12 (`>=3.10,<3.14`), PyMuPDF for PDF extraction/rendering, shapely 2.1.2 exact-pin, Decimal quantities, openpyxl read-only for spreadsheets. PyMuPDF pixmaps write PNG without Pillow.
- **Host/core split:** Core never opens `.dwg` or drives AutoCAD/Excel; AutoCAD MCP is the DWG host; **no nested MCP** — Antigravity orchestrates hosts; kcs MCP exposes typed tools over `kcs_core.ops` only.
- **No OCR/vision in core:** PyMuPDF text is a proposal; raster point sequences come from the Antigravity host as untrusted drafts; never auto-vectorize scans; human confirmation is mandatory before compute (CP-02).
- **Sources read-only:** all outputs (thumbnails, overlays, JSON) are new artifacts under the run directory; source DWG/PDF/images hash-guarded, never re-baselined.
- **Quantities:** Decimal strings in JSON; builtin `round()` and float `==` forbidden; report-cell rounding only via GoldenProfile (2 dp, ROUND_HALF_UP).
- **GSD workflow:** no direct repo edits outside a GSD workflow; `PYTHONUTF8=1` for Vietnamese paths/sheets.
- **Do NOT use:** openpyxl `save()` on KCS templates, nested MCP, pandas, in-core OCR (Tesseract/OpenCV), ReportLab/HTML-to-PDF, web app/FastAPI/Docker, `ezdxf.addons.odafc`, Civil 3D volume APIs.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Page list + thumbnails (D-01) | API/Backend (kcs_core pdfimg + ops) | CLI/MCP present paths | Pure file parsing + rendering; host Antigravity only displays PNG artifacts |
| Section region marking + station proposal (D-02, D-03) | API/Backend | Antigravity host (marks/enters via MCP/CLI) | Region is user input validated in core; station normalization is `parse_station` |
| Calibration anchors -> H/V scales, tim, datum (D-05..D-07) | API/Backend | — | Deterministic Decimal math; must be identical from CLI/MCP |
| Vector path candidates + raster point drafts (D-09, D-10) | API/Backend | Antigravity (supplies raster drafts only) | Core extracts/validates; host may propose, never approve |
| Overlay preview PNG (D-13) | API/Backend | Antigravity (renders artifact) | PyMuPDF draw-on-copy + pixmap; no web tier exists |
| Two-step approvals + reviewer provenance (D-14, D-15) | API/Backend | — | Content-hashed tokens in run-dir ledgers; both drivers enforce |
| Area + AEA volume kinds (success criterion 3) | API/Backend (existing area.py/calc.py) | — | One kernel; PDF path only feeds it |
| Source immutability + hash guard | API/Backend (existing run.py) | — | `_SUPPORTED_SUFFIXES` extension needed |

There is no browser/CDN/DB tier in this product; "Frontend" is Antigravity rendering JSON + PNG artifacts returned in envelopes.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-05 | User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines; this path may trail the first DWG golden match | PyMuPDF extraction proposal API verified; calibration model (D-05/D-06) and two-step token design; fail-closed gates at `compute_section_areas` (units/token) extended with calibration+geometry gates |
| (criterion 2) | Section stays uncomputed when scale/tim/elevation/line picks are unconfirmed or low-confidence | Existing paused-run machinery: `compute_areas` skips sections without valid tokens; new calibration/geometry tokens must gate the PDF path identically |
| (criterion 3) | Same area and volume kinds from a confirmed PDF/image section as from the DWG path | Bridge: confirmed kind totals -> `TabularTable` -> `compute_aea` (precedent `reconcile._remaining_table`); area kinds computed by the unchanged `_compute_pair`/`_compute_k_region` |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pymupdf | **1.28.2** (`>=1.28.2,<2`) | PDF page render (thumbnails, overlays), `get_drawings()` vector paths, `get_text('words')` label proposals, raster image opened as one-page document | Already pinned in `uv.lock` and the dev group; installed in the project venv; API probed this session |
| shapely | **2.1.2** (pinned) | Area engine via existing `area.py` (`polygonize`, `is_valid`, `unary_union`) — reused unchanged | Locked project stack; PDF path adds no geometry calls of its own |
| decimal.Decimal | stdlib | Calibration scales/transforms and every quantity | Locked: builtin `round()` and float `==` are forbidden |
| ezdxf | **1.4.4** | Only the pre-existing DXF path; NOT used for PDF/image | Not touched by this phase |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| hashlib (via existing `run.py`) | stdlib | sha256 identity of PDF/image sources and calibration/geometry payload hashes | Always (existing `sha256_file`) |
| json/pathlib (existing `result.py` writers) | stdlib | Persist proposals, calibration JSON, artifacts under run dir | Always |
| pytest | **9.1.1** | Unit tests incl. in-test synthetic PDF fixture generation | Wave 0 |

**No new packages.** The only dependency change is moving `pymupdf` from `[dependency-groups] dev` to `dependencies` (it is a runtime requirement of the ingest path).

**Version verification:** `uv.lock` records `pymupdf 1.28.2` (`>=1.28.2,<2`) `[VERIFIED: uv.lock:817-819,423]`; installed in the venv and imported successfully on Python 3.12.10 `[VERIFIED: local probe 2026-09-05]`; PyPI publish date of 1.28.2 is 2026-08-06 `[VERIFIED: package-legitimacy seam]`.

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyMuPDF `get_drawings()` + user ID picks | pypdf/pdfminer/pdfplumber | Weak vector path access (project CLAUDE.md); rejected |
| PyMuPDF pixmap for raster ingest | Pillow/PIL image reading | Pillow not needed (CLAUDE.md: pixmaps write PNG without it); one image stack only |
| Overlay via PyMuPDF draw-on-copy | Pillow compositing on pixels | Draw-on-copy keeps vector precision and re-render fidelity; avoids re-adding Pillow |
| Antigravity-proposed raster points (D-10) | In-core Tesseract/OpenCV vectorization | Explicitly out of scope (AF-01, PROJECT.md); host drafts + human confirm only |
| `cluster_drawings()` auto section partition | User-marked rectangle (D-02) | Clustering is a proposal aid at most; D-02 forbids automatic partition as the primary flow |

**Installation:**
```bash
# edit pyproject.toml: move "pymupdf>=1.28.2,<2" from [dependency-groups] dev to [project] dependencies
uv lock && uv sync
```

## Package Legitimacy Audit

> Seam `package-legitimacy check --ecosystem pypi pymupdf` returned:

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pymupdf | PyPI | release 2026-08-06 | unknown to seam | github.com/pymupdf/pymupdf | [SUS] ("too-new", "unknown-downloads") | Flagged — planner inserts `checkpoint:human-verify` before the pyproject dependency-group move |

`pymupdf` [WARNING: flagged as suspicious — verify before using.] Mitigating context, all verified this session: the official Artifex repo is recorded by the seam itself, the exact version 1.28.2 is already pinned in this project's `uv.lock` and installed in its venv, and the stack is locked by project CLAUDE.md. The seam's SUS reasons are heuristics (latest-release recency + missing download stats), not evidence of impersonation. **No new package is introduced** — the human-verify checkpoint covers only promoting the existing pinned dependency into runtime dependencies.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** pymupdf (mitigated as above; checkpoint before the dependency-group move)

## Architecture Patterns

### System Architecture Diagram

```
Source PDF / raster image (read-only, sha256 in run.json)
      │  op_pdf_pages: pymupdf.open → page list + thumbnail PNGs (run/pdf/thumbs/)
      ▼
User selects pages ──► user marks section rectangle(s) (D-02)
      │  op_pdf_regions: region stored + preview PNG showing crop context
      ▼
Station proposal: get_text('words') labels near region → parse_station (D-03)
      │  user confirms/corrects; no-text scans: user supplies station
      ▼
Calibration marks (D-05/D-06/D-07): 2 H anchors + real distance, 2 V anchors + Δelev,
tim mark + direction, datum mark + real elevation  ──►  Decimal s_h, s_v
      │  op_pdf_calibration_propose → axes/scales overlay PNG + parameter table
      ▼  op_pdf_calibration_approve(reviewer, driver)  [D-14 step 1: content-bound token]
      │
      ├── vector PDF: get_drawings() candidate paths with IDs ──► user selects IDs + roles (D-09, D-12)
      └── raster:    Antigravity point sequences registered as UNTRUSTED drafts (D-10)
      │  (D-11) point/segment edits → new overlay, geometry token invalidated, calibration kept
      ▼
Normalize picked geometry → engineering (offset, elev) via confirmed transform (Decimal strings)
      │  op_pdf_geometry_propose: overlay PNG on ORIGINAL page + status table (D-13)
      ▼  op_pdf_geometry_approve(reviewer, driver)  [D-14 step 2: full-summary content hash]
      ▼
compute_section_areas (EXISTING area.py, unchanged) → existing-design / existing-asbuilt /
design-asbuilt / k95 / k98 kinds
      ▼
Volume bridge (NEW, thin): confirmed kind totals → TabularTable → compute_aea (EXISTING calc.py)
      ▼
audit.py projection EXTENDED: source page/region, anchors, scales, transform, raster-draft evidence
```

Primary trace: read-only source → pages → region → station → calibration approval → picks/drafts → geometry approval → areas → AEA. Unconfirmed at any step ⇒ section stays uncomputed (paused), never a zero.

### Recommended Project Structure
```
src/kcs_core/
├── pdfimg.py          # NEW: PyMuPDF page/region/paths/text extraction, calibration
│                      #   derivation/validation, overlay rendering, summary normalization
├── ops.py             # EXTEND: op_pdf_* envelopes (extraction, proposals, approvals, areas, volume)
├── area.py / calc.py  # UNCHANGED numeric kernel (reuse; no second kernel)
├── audit.py           # EXTEND: LEDGERS/_decision_key + geometry projection for calibration evidence
src/kcs_cli/main.py    # EXTEND: thin argparse commands calling the same op_pdf_*
src/kcs_mcp/server.py  # EXTEND: one typed tool per new op (06-CONTEXT D-09)
tests/
├── test_pdf_ingest.py      # Wave 0
├── test_pdf_calibration.py # Wave 0
├── test_pdf_geometry.py    # Wave 0
└── test_pdf_volume.py      # Wave 0
```

### Pattern 1: Extraction is a proposal, confirmation is a token (D-09/D-10/D-14)
**What:** Everything PyMuPDF or Antigravity produces is a *proposal* artifact (candidate IDs, station suggestion, raster point draft). Compute is licensed only by content-hashed approval tokens, in two steps.
**When to use:** Every PDF/image section.
**Example:** the existing pattern to mirror — `op_repair_propose` returns the D-11 triple (`summary`, `canonical_payload`, `payload_hash`) and a separate approve op appends the token (`[VERIFIED: src/kcs_core/ops.py:139-146, 343-387]`).

### Pattern 2: Calibration as derived, validated, content-hashed evidence (D-05/D-06/D-07)
**What:** From two H anchors + real distance and two V anchors + real Δelevation, derive `s_h`, `s_v` in Decimal; tim mark + left/right direction + datum elevation complete the frame. All marks stay in the declared page space; the transform is stored with the summary.
```python
# s_h = real_distance / page_dist(a_h1, a_h2); s_v = real_delev / |a_v1.y - a_v2.y|
# NOTE the y-flip: PyMuPDF page y grows DOWNWARD, elevation grows UPWARD.
# engineering offset = s_h * (x - x_tim);  elevation = elev_datum + s_v * (y_datum - y)
# Page-space dist with Decimal: sqrt((x1-x2)^2 + (y1-y2)^2) exactly like geometry._distance
# [VERIFIED: src/kcs_core/geometry.py:252-256 _distance uses Decimal arithmetic]
```
**When to use:** per section region, independently (D-07); an external document may supply an unreadable *number* (D-08) but the anchor mark is still required on the image.
**Validation to enforce:** positive non-zero scales, anchors inside the section region, distinct anchor points, Decimal-convertible numerics — fail closed into the error envelope, never default a scale (CONTEXT: "do not invent trusted scale defaults").

### Pattern 3: Two approval steps with two hashes (D-11/D-14)
**What:** Calibration approval binds `summary_hash` of the calibration payload; geometry approval binds the full summary hash (calibration block included). A line-only edit changes only the full-summary hash → geometry token stale, calibration token still valid. A calibration change invalidates both.
**Why this works with existing machinery:** `token_valid()` checks `approved is True and summary_hash(summary) == token.summary_hash` (`[VERIFIED: src/kcs_core/profile.py:118-124]`), and `compute_areas` treats a section without a matching last-approved token as paused (`[VERIFIED: src/kcs_core/area.py:330-337]`). Store `calibration` + `calibration_hash` inside the summary so both gates are content-bound and audit-visible.
**Ledger choice (discretion):** either gate-tagged rows in `approvals.json` or a new ledger (precedent: `remaining_approvals.json` exists "so confirm tokens stay valid" `[VERIFIED: src/kcs_core/result.py:255-258]`). Either way, `audit.py` `LEDGERS` and `_decision_key` must be extended — they are a fixed tuple today: `LEDGERS = ("approvals", "remaining_approvals", "lift_approvals", "dossier_approvals")` `[VERIFIED: src/kcs_core/audit.py:20]`.

### Pattern 4: Volume parity via the `_remaining_table` adapter precedent (success criterion 3)
**What:** Pack confirmed per-kind section totals into a `TabularTable` (station + series columns) and call `compute_aea(start, end, series=[...])`. Interval math, interpolation, and report rounding stay in `calc.py`.
```python
# Precedent [VERIFIED: src/kcs_core/reconcile.py:248-272]:
# mapping = TabularMapping(sheet=None, station_col="station",
#     areas=[SeriesMapping("remaining_before_current", "remaining_before_current"), ...])
# table_rows = [TableRow(r.station, {...areas...}, {}) for r in rows]
# then compute_aea(table, start, end, series=[...])  -> write via a volume writer
```
**Fail-closed note:** `compute_aea` raises on any selected series missing an area at any partition station (`station {m} {a}: missing area`), on reversed/equal bounds, and on extrapolation — so a mixed/partial range fails closed exactly like the DWG path `[VERIFIED: src/kcs_core/calc.py:81-114,163-170]`.

### Pattern 5: Render overlays by drawing on a COPY, never the source (D-13)
**What:** Open the source PDF, copy to a new run-local document (or `pymupdf.open()` + `insert_pdf`), draw overlay vectors (`page.new_shape()` / `draw_line` / `draw_circle` / `finish` / `commit(overlay=True)`), then `get_pixmap(matrix=...)` → PNG artifact. For raster sources, overlay on a re-render of the original page so the original pixels stay beneath the overlay (D-13). Probed: a drawn line round-trips through save + `get_drawings` as `('l', Point(10,10), Point(200,100))` `[VERIFIED: local probe 1.28.2]`; docs list the same Shape API `[CITED: pymupdf.readthedocs.io/en/latest/recipes-drawing-and-graphics.html]`.

### Anti-Patterns to Avoid
- **Storing anchors/picks in different spaces:** thumbnail pixels vs page points vs image-doc points. One declared page space per source; record `page.rect` and (for raster) the pixel/point factor in calibration evidence.
- **Sharing calibration between regions on one page:** D-07 forbids it; every region gets its own anchors/tim/datum.
- **Auto-assigning roles from stroke color/style:** D-09 forbids; stroke `color` in `get_drawings` output is display metadata only.
- **Silent geometry repair or smoothing on traces:** inherited contract; repairs go through the existing per-location propose/approve flow (D-12).
- **Hardcoding `reviewer="human"`:** forbidden on official gates; ops refuses it explicitly.
- **Auto-partitioning pages into sections:** D-02; `cluster_drawings()` may at most *suggest*, never drive.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PDF rendering, path extraction, text rects | Raster/vector parsers | PyMuPDF `get_pixmap`, `get_drawings`, `get_text('words')` | Verified in-stack; reconstruction subtleties already handled |
| Overlay drawing | Pixel manipulation loops | PyMuPDF Shape/`draw_*` on a doc copy + re-render | Vector-precise, no Pillow |
| Area of confirmed sections | New polygon math | `area.compute_section_areas` / `_build_kind_geometry` (validity gates, lobes, exceptions) | Existing GEO-01/GEO-02 behavior must not fork |
| AEA volumes | Second volume formula | `calc.compute_aea` via the reconcile adapter precedent | One kernel (RUN-01); golden rounding parity preserved |
| Approval token binding | New hash scheme | `profile.summary_hash` + `token_valid` + `write_*_approvals` ledgers | Established content-hash contract, audit-classifiable |
| Station identity | PDF-specific parser | `station.parse_station` (grammar: Km-plus / Km-compact / bare-compact / bare-ambiguous / bare-int / peg) | D-03 explicitly reuses it; original display string preserved |
| Source identity | New hashing | `run.sha256_file` + `verify_sources` | Hash-guard + tamper lock already enforced |
| CLI/MCP surface | New rendering paths | `ops.op_*` envelope + typed FastMCP tools | D-10 06-CONTEXT: CLI renders envelope, MCP serializes it |

**Key insight:** the only genuinely new numeric code in this phase is calibration derivation/validation and the Decimal transform of picked points. Everything downstream already exists and is golden-tested.

## Common Pitfalls

### Pitfall 1: Page space ≠ engineering metres — and raster page space ≠ pixels
**What goes wrong:** Areas off by orders of magnitude; overlay marks land offset from picks.
**Why:** Page coordinates are points (72/inch), y grows downward `[CITED: pymupdf.readthedocs.io/en/latest/rect.html]`. Probe-verified trap: a PNG opened as a document reports `page.rect = (315.75, 223.5)` for a 421×297-px image — **pixels × 72/96** (96-dpi assumption) `[VERIFIED: local probe pymupdf 1.28.2]`. A pixmap rendered with `Matrix(z,z)` has `pix.width = page_width × z` pixels, again a different space.
**How to avoid:** Declare one canonical page space per source (the space `get_drawings`/`get_text('words')` return), store all marks in it, record the raster pixel/point factor in evidence, and derive engineering metres ONLY from confirmed anchors (D-05). The sample `plot.log` already proves page scale is not model scale (`1:0.213993` and `1:0.19538` in one file) `[CITED: .planning/research/PITFALLS.md Pitfall 1/11]`.

### Pitfall 2: get_drawings returns everything, including clutter and hidden paths
**What goes wrong:** Grid lines, borders, dimension leaders, hatching flood the candidate list; docs warn reconstruction "is not perfect" and `get_drawings()` "will always return all paths" (ignoring hide instructions) `[CITED: recipes-drawing-and-graphics.html]`.
**How to avoid:** Expect a large candidate set; render candidates with IDs (D-09) and let the user filter; a user rectangle bounds extraction (D-02). Probe: one drawn line + circle produced one path dict with `items [('l',...), ('c',...4 Points...)]`, `rect`, `color`, `type='s'` `[VERIFIED: local probe]`.

### Pitfall 3: Text-to-section association is unreliable
**What goes wrong:** Word order is positional, not logical; a nearby `Km30+620` word may belong to a neighbor or dimension text.
**How to avoid:** `get_text('words')` yields `(x0,y0,x1,y1,word,block,line,word_no)` in page points `[VERIFIED: local probe]`; use distance-from-region as *proposal* evidence only — D-03 requires user confirmation of the label→region association, and scans with zero words get a user-entered station (probe: raster doc returned 0 words).

### Pitfall 4: Curved ('c') items must become polylines with a documented policy
**What goes wrong:** Silent approximation or silent smoothing violates the inherited "never silently smooth" contract; circles arrive as ≥4 Béziers `[CITED: recipes-drawing-and-graphics.html]`.
**How to avoid:** Fixed subdivision count (e.g. per-segment flattening with a named constant like the existing `ARC_SAGITTA` precedent `[VERIFIED: src/kcs_core/cad.py:56-59]`), the policy recorded in the summary/audit; no smoothing of user-picked points ever.

### Pitfall 5: Decimal conversion of page floats
**What goes wrong:** `Decimal(0.1)`-style binary contamination or float `==` comparisons.
**How to avoid:** `Decimal(str(x))` everywhere, exactly as `cad.py` does for DXF coordinates `[VERIFIED: src/kcs_core/cad.py:82,96-98]`; distances via the existing Decimal `sqrt` helper.

### Pitfall 6: section_id collision between DWG and PDF sections of the same station
**What goes wrong:** `discover` builds `section_id=f"sec-{st.canonical_id}"` (`[VERIFIED: src/kcs_core/geometry.py:139]`); a PDF section for the same station would collide on `summaries/{sid}.json` and trip the duplicate-handle guard in `compute_section_areas` (`source handle ... appears in multiple confirmed summaries` `[VERIFIED: src/kcs_core/area.py:261-271]`).
**How to avoid:** Source-qualified section IDs for PDF/image sections; D-04 primary/reference selection maps to the existing `sections.json` excluded flag — `_discovered_sections` filters `sec.get("excluded")` `[VERIFIED: src/kcs_core/area.py:100]` — so non-primary candidates persist as traceable references without entering compute.

### Pitfall 7: Legacy hardcoded reviewer on the confirm path
**What goes wrong:** `confirm_section` still writes `ApprovalToken(..., reviewer="human")` `[VERIFIED: src/kcs_core/profile.py:264-270]`, and `_official_reviewer_error` refuses the literal `"human"` on official gates `[VERIFIED: src/kcs_core/ops.py:123-136]`.
**How to avoid:** New PDF/image approval ops must accept an explicit reviewer (D-15: entered once per run in Antigravity, displayed at each approval, passed explicitly) and persist `official_provenance` (timestamp, driver, core_version, gate, action, summary, payload, reviewer) `[VERIFIED: src/kcs_core/profile.py:93-115]`.

### Pitfall 8: Audit projection is explicit — new fields do not flow automatically
**What goes wrong:** `audit._geometry` projects named fields only (`section_id, station, roles, closures, lobes, repairs, entities[handle/dxftype/points], kinds`) `[VERIFIED: src/kcs_core/audit.py:155-201]`; calibration/page/transform/raster-draft evidence would silently vanish.
**How to avoid:** Extend the projection deliberately (07-CONTEXT gap list), and extend `LEDGERS`/`_decision_key` for the new approval gates so classification yields `effective/superseded/rejected/stale` correctly.

### Pitfall 9: Dependency placement — pymupdf is dev-only today
**What goes wrong:** A deployed/runtime-only install lacks PyMuPDF.
**How to avoid:** `[VERIFIED: pyproject.toml:46-49]` `dev = ["pymupdf>=1.28.2,<2"]` — move to `[project] dependencies` and `uv lock && uv sync`.

### Pitfall 10: op_volume consumes tabular.json only
**What goes wrong:** `op_volume` calls `load_tabular(run_dir)` — a PDF/image run with no tabular ingest cannot produce volumes through it `[VERIFIED: src/kcs_core/ops.py:268-277]`.
**How to avoid:** A new bridge op building the TabularTable from confirmed section areas (Pattern 4), writing its own volume artifact, and extending the audit AEA-step reader if a new filename is chosen (`_aea_steps` reads `volume.json` and `remaining_volume.json` only `[VERIFIED: src/kcs_core/audit.py:48-76]`).

### Pitfall 11: Golden gate assumes tabular data exists
**What goes wrong:** `verify_golden` raises `GoldenGateError("no tabular.json ...")` fail-closed `[VERIFIED: src/kcs_core/golden_gate.py:243-251]`, and accepted-audit requires a fresh passing both-fixture verify `[VERIFIED: src/kcs_core/audit.py:298-327]` — a PDF/image-only run can never satisfy the current acceptance condition.
**How to avoid:** Do NOT loosen the golden gate. Surface this as a planning decision (see Open Questions 2): PDF/image-only runs keep `audit-DRAFT.json` unless the planner adds an explicit, separately-named acceptance condition for the phase-7 parity exercise.

### Pitfall 12: Registration gate rejects images
**What goes wrong:** `start_run` accepts only `_SUPPORTED_SUFFIXES = {"dwg", "xlsm", "pdf", "xlsx", "csv"}` `[VERIFIED: src/kcs_core/run.py:16]` — PNG/JPG/TIFF sources are refused today.
**How to avoid:** Extend the allowlist for image suffixes; hashes work unchanged (`sha256_file` is type-agnostic).

## Code Examples

All snippets verified against the installed stack (`pymupdf 1.28.2`, Python 3.12.10, `uv run`) this session unless noted.

### Extract candidate paths from a page (vector PDF)
```python
# Probe output: paths[0]['items'][:2] -> ('l', Point(10,10), Point(200,100)),
#               ('c', Point(80,50), Point(80,61.05), Point(88.95,70), Point(100,70))
#               rect Rect(10,10,200,100), color (1.0,0.0,0.0), type 's'
import pymupdf
doc = pymupdf.open(source_path)          # PDF; also opens PNG/JPG/TIFF as 1-page docs
page = doc[page_no]
paths = page.get_drawings()              # list of dicts: items/color/fill/width/rect/...
words = page.get_text("words")           # (x0,y0,x1,y1,word,block,line,word_no) in points
```

### Thumbnail + overlay on a copy, source untouched
```python
import pymupdf
zoom = 0.5
thumb = doc[page_no].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).tobytes("png")

overlay_doc = pymupdf.open(source_path)              # fresh open = untouched source
page = overlay_doc[page_no]
shape = page.new_shape()
shape.draw_line(pymupdf.Point(10, 10), pymupdf.Point(200, 100))
shape.draw_circle(pymupdf.Point(100, 50), 20)
shape.finish(color=(1, 0, 0), width=2)
shape.commit(overlay=True)
png = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).tobytes("png")
# write png under run/pdf/... ; artifact path returned in the op envelope
```

### Raster image as a one-page document (D-10/D-13 raster flow)
```python
# Probe: pymupdf.open(stream=png_bytes, filetype='png') -> 1 page,
#   page.rect (315.75, 223.5) for a 421x297 px image  (pixels * 72/96, 96-dpi assumption)
#   get_drawings() -> [] and get_text("words") -> []  (a scan: no vectors, no text)
imgdoc = pymupdf.open(stream=image_bytes, filetype="png")
page = imgdoc[0]
# All raster marks live in page space (points); record pixel dims + px/pt factor in evidence.
```

### Calibration math in Decimal (mirrors geometry._distance)
```python
from decimal import Decimal
def _distance(p1, p2):  # [VERIFIED: src/kcs_core/geometry.py:252-256]
    dx = Decimal(p1[0]) - Decimal(p2[0]); dy = Decimal(p1[1]) - Decimal(p2[1])
    return (dx * dx + dy * dy).sqrt()

s_h = Decimal(real_distance_m) / _distance(a_h1, a_h2)          # metres per page unit
s_v = Decimal(real_delta_elev) / abs(a_v1.y - a_v2.y)           # independent vertical scale
# engineering: offset = s_h * (x - x_tim); elevation = elev_datum + s_v * (y_datum - y)
# (page y grows downward -> explicit flip; all values Decimal strings in JSON)
```

### Volume bridge (adapter precedent)
```python
# [VERIFIED: src/kcs_core/reconcile.py:248-272] — build a TabularTable from computed rows
# and let compute_aea own interval math + rounding; Phase 7 reuses the same shape with
# confirmed section totals as the series values.
from kcs_core.calc import compute_aea
from kcs_core.tabular import SeriesMapping, TabularMapping, TabularTable, TableRow
mapping = TabularMapping(sheet=None, station_col="station",
    areas=[SeriesMapping("existing-design", "existing-design")])
rows = [TableRow(station, {"existing-design": total}, provenance) for ...]
result = compute_aea(TabularTable(mapping=mapping, rows=rows), start, end, series=["existing-design"])
```

### Synthetic in-test fixture (AutoCAD-free unit tests)
```python
# Build a tiny vector PDF with a known drawing + text in-test (no binary fixture needed):
doc = pymupdf.open(); page = doc.new_page(width=842, height=595)
shape = page.new_shape(); shape.draw_line(...); shape.finish(color=(0,0,0)); shape.commit()
page.insert_text((50, 50), "Km30+620", fontsize=10)
doc.save(path)  # then assert extraction + calibration + area on known coordinates
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `import fitz` | `import pymupdf` (probe-verified on 1.28.2; upstream docs use the new namespace) | 1.24+ | Use `import pymupdf` in new code |
| `page.get_drawings()` as experimental | Stable API returning path dicts with `items ('l','c','re','qu')` | 1.18.0+ `[CITED: recipes-drawing-and-graphics.html]` | Safe to build the vector flow on |
| `fitz.open(...)` polymorphic input | `pymupdf.open(filename | pathlib.Path | bytes stream)`; type from content; images open as docs | current 1.28 | Raster ingest needs no Pillow |
| PyMuPDF coordinates bottom-up (raw PDF) | Top-left origin, y downward, points | documented in Rect chapter `[CITED: rect.html]` | Explicit y-flip in calibration transform |

**Deprecated/outdated:** none in the chosen path; `extended=True` variants of `get_drawings` exist but the plain form suffices (probe).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | AutoCAD MCP `plot_pdf` (or the DWG-to-PDF driver) emits a **vector** PDF with extractable paths/text for the D-16 work-copy exercise | Architecture / D-16 fixtures | The paired exercise would need a different producer (e.g. AutoCAD-confirmed export settings); fixture work shifts, core design unchanged |
| A2 | The sample DWG sections contain identifiable calibration anchors (a horizontal dimension pair and an elevation pair) on their plotted pages | Open Questions 1 | D-16 says to establish anchors during research/planning; if a section lacks usable pairs, pick another confirmed section — do not invent values |
| A3 | Exact ledger placement for the two new approval gates (gate-tagged rows vs new ledger file) and exact op names | Pattern 3 / Structure | Low: both are Claude's-discretion naming/shape choices; audit extension is required either way |
| A4 | `pymupdf.open` image-doc 96-dpi page-space conversion is stable across 1.28.x | Pitfall 1 | Verified empirically on 1.28.2 only; the calibration evidence records the factor so a future change is visible, not silently absorbed |
| A5 | The D-16 paired reference geometry can be reused from an existing Phase 3-confirmed run's summaries | Validation Architecture | If no suitable confirmed run exists in `runs/`, the exercise needs a fresh confirm pass on the work copy first |

## Open Questions (RESOLVED)

1. **RESOLVED: Which sample sections and anchors for the D-16 exercise?**
   - What we know: `templates/` contains **no cross-section PDF or image** (only a payment-summary PDF) — the paired sources must be *generated* from a work copy of `BVHC dao dap dot 13.dwg` `[VERIFIED: templates tree listing this session]`. D-16 explicitly defers section/anchor selection.
   - Plan-locked answer: D-16 is end-of-phase human UAT in 07-04, not a unit fixture. AutoCAD MCP opens a work copy, plots or exports one or two confirmed pages to a new PDF under the run, pymupdf writes a PNG raster twin as a new file, and the user marks the real anchors on that plot. Do not invent fixture measurements or sample-DWG numbers (D-16).
2. **RESOLVED: Accepted-audit treatment for PDF/image-only runs** (Pitfall 11).
   - Plan-locked answer: keep the golden gate untouched. PDF/image-only runs remain `audit-DRAFT.json`. `verify_golden` still requires `tabular.json` and both K95/K98 fixtures (07-04 `test_pdf_only_run_stays_draft`).
3. **RESOLVED: Calibration anchor projection detail:** Euclidean pair distance vs projection onto the confirmed tim axis.
   - Plan-locked answer: Euclidean pair distance via the existing `geometry._distance` Decimal helper; anchors must sit inside the region (07-02 `derive_calibration`).
4. **RESOLVED: Mixed-source ranges** (a PDF station between DWG stations in one AEA range).
   - Plan-locked answer: mixed-source AEA is allowed under the D-04 primary-source rule (one primary geometry per canonical station). The 07-02 parity tracer uses single-source ranges.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | ✓ | 3.12.10 (probe) | — |
| pymupdf | page/thumbnail/paths/overlay | ✓ (dev group — move to runtime) | 1.28.2 (probe + uv.lock) | none (stack-locked) |
| shapely | existing area engine | ✓ | 2.1.2 (probe) | — |
| ezdxf | existing DWG path (untouched) | ✓ | 1.4.4 (probe) | — |
| pytest | Wave 0 / validation | ✓ | 9.1.1 (probe) | — |
| uv | venv/lock/run | ✓ | project standard | — |
| AutoCAD MCP host | D-16 work-copy PDF/PNG production only | ✓ per project records | `D:\projects\autocad-mcp` v3.0.0 `[CITED: .claude/CLAUDE.md]` | none for the paired exercise (unit tests are AutoCAD-free) |
| Pillow | not needed | not required | — | PyMuPDF writes PNG (`tobytes`) — probe-verified |

**Missing dependencies with no fallback:** none for the core implementation; the D-16 paired exercise needs AutoCAD (available per project records, not re-probed this session).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 (`[VERIFIED: probe]`), configured in `pyproject.toml` (`pythonpath=["src"]`, `--import-mode=importlib`) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/test_pdf_ingest.py tests/test_pdf_calibration.py tests/test_pdf_geometry.py tests/test_pdf_volume.py -q` |
| Full suite command | `uv run pytest -q` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ING-05 | PDF/image sources register with hashes; images accepted after allowlist extension | unit | `uv run pytest tests/test_pdf_ingest.py -x -q` | ❌ Wave 0 |
| ING-05 | Page list + thumbnails; region proposal stored; station label proposal via words (user confirms) | unit | `uv run pytest tests/test_pdf_ingest.py -x -q` | ❌ Wave 0 |
| ING-05 | Calibration: anchors+scales derive in Decimal; H/V independent; fail-closed on bad anchors; section-local | unit | `uv run pytest tests/test_pdf_calibration.py -x -q` | ❌ Wave 0 |
| ING-05 | Two-step approval: geometry token stale after line edit, calibration kept; calibration change invalidates both | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ❌ Wave 0 |
| ING-05 | Vector picks + fragments-as-one-line; raster drafts registered as untrusted, never computed unconfirmed | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ❌ Wave 0 |
| ING-05 (crit. 2) | Unconfirmed/low-confidence section stays uncomputed (paused, no totals) | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ❌ Wave 0 |
| ING-05 (crit. 3) | Confirmed section areas -> compute_section_areas kinds -> bridge -> compute_aea intervals/totals | unit | `uv run pytest tests/test_pdf_volume.py -x -q` | ❌ Wave 0 |
| ING-05 | Same numbers via core/CLI/MCP (envelope parity pattern) | unit (async) | `uv run pytest tests/test_kcs_mcp.py -q` (extend) | ✅ pattern exists |
| D-16 | Paired vector-PDF/raster exercise vs confirmed reference geometry | manual/UAT (requires_acad) | human checkpoint | ❌ planned UAT item |

**Fixture strategy:** unit fixtures are synthesized in-test with PyMuPDF (known page coordinates → known areas after calibration) — deterministic, no AutoCAD, no binary slop. The D-16 DWG-derived exercise is the phase's human-verified UAT item, not a unit fixture.

### Sampling Rate
- **Per task commit:** quick run command above
- **Per wave merge:** `uv run pytest -q`
- **Phase gate:** full suite green before `/gsd-verify-work`; the D-16 paired exercise is a named UAT checklist item with honest coverage limits (not proof for arbitrary scans)

### Wave 0 Gaps
- [ ] `tests/test_pdf_ingest.py` — source registration (images), pages/regions/station proposals
- [ ] `tests/test_pdf_calibration.py` — anchors → scales → transform, Decimal, fail-closed
- [ ] `tests/test_pdf_geometry.py` — picks/fragments/edits, tokens, unconfirmed-stays-uncomputed
- [ ] `tests/test_pdf_volume.py` — confirmed-area → TabularTable → compute_aea parity
- [ ] pyproject dependency move (pymupdf dev → runtime) verified by a test importing pymupdf

## Security Domain

### Applicable ASVS Categories (security_enforcement: true, ASVS L1)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Single-user local tool; approval tokens are the compute authorization |
| V3 Session Management | no | No sessions; run_id directories only |
| V4 Access Control | partial | Content-hash approval tokens gate compute/official writes (existing `token_valid`, `assert_official_writable`) |
| V5 Input Validation | yes | Explicit fail-closed validation of calibration marks, anchor values, raster point sequences (Decimal-convertible, in-region, distinct, positive scales); `parse_station` for labels; error aggregation into one envelope |
| V6 Cryptography | yes | sha256 via stdlib `hashlib` only (existing `sha256_file`); never hand-rolled |
| V7 Errors/Logging | partial | Error envelopes (`status/data/artifacts/checkpoints/errors`) with aggregated error lists; no tracebacks past op boundaries |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Untrusted Antigravity raster point drafts entering quantities | Tampering / Elevation of privilege (of data) | Registered as drafts with proposer provenance; compute only behind the geometry approval token (D-10) |
| Wrong or guessed scale/datum becoming paid m³ | Tampering | Dual independent H/V confirmation, two-step approval, calibration hash in audit (CP-02, D-05..D-07, D-14) |
| Source overwrite / modification | Tampering | Read-only source policy, `verify_sources` hash lock, artifacts only under the run dir (ING-01) |
| Path traversal via user-supplied paths | Information disclosure / Tampering | Follow `require_working_dxf` precedent: resolved artifacts must live under the run directory `[VERIFIED: src/kcs_core/cad.py:176-191]` |
| File-type confusion (renamed binaries) | Tampering | PyMuPDF detects type from content; explicit suffix allowlist + parse errors fail closed |
| Silent repair/smoothing inventing geometry | Repudiation | No auto-repair; named exceptions; repair proposals only (inherited Phase 3 contracts) |

## Sources

### Primary (HIGH confidence — tool-verified this session)
- Local runtime probe: `uv run python` — PyMuPDF 1.28.2 on Python 3.12.10: `get_drawings()` item tuples, `get_text('words')` tuple shape, `get_pixmap(matrix=...)`, raster-doc behavior (0 drawings/0 words; page.rect = px×72/96), draw-on-copy round-trip, PNG bytes without Pillow
- `src/kcs_core/run.py:16` — source suffix allowlist; `src/kcs_core/geometry.py` — discovery/repairs/Decimal distance; `src/kcs_core/profile.py` — summary_hash/token_valid/official_provenance/legacy reviewer; `src/kcs_core/area.py` — kinds, units gate, token gate, excluded filter; `src/kcs_core/calc.py` — compute_aea contract; `src/kcs_core/tabular.py` — TableRow/TabularTable; `src/kcs_core/reconcile.py:248-272` — adapter precedent; `src/kcs_core/ops.py` — envelope + op surface + reviewer refusal; `src/kcs_core/audit.py` — LEDGERS/projection/golden acceptance; `src/kcs_core/golden_gate.py` — fail-closed gate; `src/kcs_core/cad.py` — DXF IR + require_working_dxf; `src/kcs_core/result.py` — writers/ledgers
- `tests/conftest.py:15-64` — canonical confirmed-summary shape; `tests/` inventory; `uv.lock` (pymupdf 1.28.2 dev-only); `pyproject.toml`
- Templates tree listing — no cross-section PDF/image source exists

### Secondary (MEDIUM confidence)
- [PyMuPDF Rect chapter](https://pymupdf.readthedocs.io/en/latest/rect.html) — y-axis top-to-bottom, units points 72/inch
- [PyMuPDF drawing/graphics recipes](https://pymupdf.readthedocs.io/en/latest/recipes-drawing-and-graphics.html) — `get_drawings()` path dict keys, item codes, Shape draw API, reconstruction-not-perfect caveat
- [PyMuPDF Document chapter](https://pymupdf.readthedocs.io/en/latest/document.html) — `pymupdf.open` filename/stream; images open as documents (convert_to_pdf recipe)
- [PyMuPDF Tutorial](https://pymupdf.readthedocs.io/en/latest/tutorial.html) — image file types openable as documents
- [PyMuPDF Page chapter](https://pymupdf.readthedocs.io/en/latest/page.html) — coordinates relative to unrotated page since v1.17; `cluster_drawings`

### Tertiary (LOW confidence — corroboration only)
- WebSearch synthesis on CAD-plot PDF extraction pitfalls (page-points-not-metres, text association unreliability, hidden-path return) — consistent with probe + project evidence; not used as sole authority

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — pymupdf version pinned in uv.lock, installed and probed; no new packages
- Architecture: HIGH — every contract read in source this session; adapter precedent exists and is exercised by reconcile tests
- Pitfalls: HIGH for probe/codebase-verified items; MEDIUM for doc-cited reconstruction caveats; websearch-only corroboration flagged LOW

**Research date:** 2026-09-05
**Valid until:** 2026-10-05 (stable stack; re-verify PyMuPDF only if the pin moves)

---

*Research for Phase 7 — Confirmed PDF/Image Ingest*
### Plans to Review
#### gsd-review-plan-07-01-PLAN.md
---
phase: 07-confirmed-pdf-image-ingest
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - pyproject.toml
  - uv.lock
  - tests/test_pdf_ingest.py
  - tests/test_pdf_calibration.py
  - tests/test_pdf_geometry.py
  - tests/test_pdf_volume.py
  - tests/test_kcs_mcp.py
autonomous: false
requirements:
  - ING-05
estimate:
  tokens: 40000
  raw_tokens: 40000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - "pyproject.toml [project] dependencies pins pymupdf>=1.28.2,<2 and the installed distribution version starts with 1.28 (ING-05, T-07-SC)"
    - "tests/test_pdf_ingest.py defines test_png_source_registers_with_hash, test_jpeg_source_registers, test_tiff_source_registers, test_unsupported_suffix_refused, test_pdf_pages_list_and_thumbnails, test_pages_skips_path_extraction, test_region_preview_png_under_run, test_station_proposal_from_words, test_scan_without_words_user_station, test_source_bytes_unchanged_after_pages, and test_pymupdf_runtime_import (ING-05, D-01, D-02, D-03)"
    - "tests/test_pdf_calibration.py defines test_hv_scales_independent_decimal, test_transform_y_flip, test_fail_closed_zero_distance, test_fail_closed_anchor_outside_region, test_fail_closed_coincident_anchors, test_section_local_calibration, test_pixels_not_metres, test_tim_mark_required, and test_external_value_needs_image_anchor (ING-05, D-05, D-06, D-07, D-08)"
    - "tests/test_pdf_geometry.py defines test_vector_ids_no_stroke_role, test_geometry_stale_after_line_edit, test_calibration_change_invalidates_geometry, test_unconfirmed_section_uncomputed, test_low_confidence_uncomputed, test_raster_draft_not_compute, test_fragments_one_line_no_bridge, test_competing_station_primary, test_reviewer_required_non_generic, and test_overlay_keeps_original (ING-05, D-04, D-09, D-10, D-11, D-12, D-13, D-14, D-15)"
    - "tests/test_pdf_volume.py defines test_kinds_via_compute_section_areas, test_bridge_compute_aea, test_unconfirmed_volume_refused, and test_two_station_aea_interval (ING-05 criterion 3)"
    - "tests/test_kcs_mcp.py defines test_mcp_pdf_pages_envelope, test_parity_pdf_volume, and test_pdf_proposal_approve_not_combined (ING-05, RUN-01 parity)"
    - statement: "ING-05 edge-probe row was unclassified; acceptance is the CONTEXT D-01..D-16 plus ROADMAP criteria (confirm scale/tim/datum/picks before compute; unconfirmed stays uncomputed; same area/volume kinds as DWG) rather than a guessed extra classifier (ING-05)"
      verification: backstop
  artifacts:
    - path: pyproject.toml
      provides: "pymupdf runtime pin"
    - path: tests/test_pdf_ingest.py
      provides: "ING-05 Wave 0 ingest tests"
    - path: tests/test_pdf_calibration.py
      provides: "ING-05 Wave 0 calibration tests"
    - path: tests/test_pdf_geometry.py
      provides: "ING-05 Wave 0 geometry/token tests"
    - path: tests/test_pdf_volume.py
      provides: "ING-05 Wave 0 area/AEA tests"
    - path: tests/test_kcs_mcp.py
      provides: "PDF MCP/parity Wave 0 names"
  key_links:
    - from: pyproject.toml
      to: tests/test_pdf_ingest.py
      via: "test_pymupdf_runtime_import imports pymupdf after the runtime pin"
      pattern: "test_pymupdf_runtime_import"
    - from: tests/test_pdf_volume.py
      to: src/kcs_core/calc.py
      via: "bridge test will call compute_aea (implemented 07-02)"
      pattern: "compute_aea"
    - from: tests/test_pdf_geometry.py
      to: src/kcs_core/profile.py
      via: "two-step tokens bind via summary_hash / token_valid (implemented 07-02)"
      pattern: "token_valid"
  prohibitions:
    - statement: "Do not send unconfirmed OCR or vision output into paid quantities"
      status: unresolved
    - statement: "Do not treat pixels, PDF points, page size, or DPI as engineering metres"
      status: unresolved
    - statement: "Do not auto-vectorize raster scans inside kcs_core"
      status: unresolved
    - statement: "Do not overwrite source DWG, PDF, or image bytes"
      status: unresolved
    - statement: "Do not nest AutoCAD or Excel MCP inside the KCS server"
      status: unresolved
    - statement: "Do not invent connecting geometry when joining path fragments"
      status: unresolved
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- Wave 0 tests named above
- `pymupdf>=1.28.2,<2` in `[project] dependencies` (this plan)
- Later plans: `PdfImgError`, `HOST_SEQUENCE`, `BEZIER_STEPS`, `list_pages`, `mark_region`, `propose_station`, `derive_calibration`, `propose_paths`, `register_raster_draft`, `normalize_to_engineering`, `render_overlay`, `require_run_artifact`, `pdf_areas_table`, `calibration_token`, `geometry_token`, `op_pdf_pages`, `op_pdf_regions`, `op_pdf_calibration_propose`, `op_pdf_calibration_approve`, `op_pdf_paths`, `op_pdf_raster_draft`, `op_pdf_geometry_propose`, `op_pdf_geometry_approve`, `op_pdf_volume`, CLI `kcs pdf`, matching FastMCP tools, audit projection keys for page/region/calibration/transform/raster-draft

<objective>
Seed Wave 0 tests for ING-05 and promote the already-pinned pymupdf 1.28.2 from the uv dev group to runtime dependencies after a blocking package-legitimacy check (D-01..D-16 names locked in tests; T-07-SC).

Purpose: Nyquist — named tests exist before pdfimg/ops implementation. Do not implement src/kcs_core/pdfimg.py or op_pdf_* in this plan.

Output: pymupdf importable from a runtime install; four new test modules plus three new names in tests/test_kcs_mcp.py.
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/STATE.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-VALIDATION.md
@pyproject.toml
@tests/conftest.py
@tests/test_kcs_mcp.py
@tests/test_confirm.py
@tests/test_calc.py

<interfaces>
From pyproject.toml:
- [project] dependencies currently ezdxf, mcp[cli], openpyxl, pywin32, shapely (mcp listed twice; do not "fix" that in this plan)
- [dependency-groups] dev currently holds only pymupdf>=1.28.2,<2
- [project.optional-dependencies] dev holds pytest and ruff — leave it

From tests/conftest.py:
- write_json(path, obj)
- build_tracer_summary(model, section_id) — canonical confirmed-summary shape PDF summaries must extend

From tests/test_kcs_mcp.py:
- _fixture_run, _combined_table, TRANSPORT_KEYS
- imports of kcs_mcp.server live inside test functions
- existing test_typed_tools_not_dispatcher / test_proposal_approve_not_combined stay; add three new names, do not rename old ones

From tests/test_confirm.py:
- 20 m² existing-design tracer is the area target later plans reuse; this plan only names the tests

From 07-RESEARCH.md Package Legitimacy Audit:
- pymupdf [SUS] (too-new / unknown-downloads) — already in uv.lock at 1.28.2; Artifex github.com/pymupdf/pymupdf
</interfaces>
</context>

## Flagged assumptions (EDGE_ABSENT / PROHIB_ABSENT — not dropped)

- ING-05 probe row was unclassified: do not invent extra edge classes. Verifiable truths are D-01..D-16 plus the three ROADMAP success criteria.
- RESEARCH A3: two PDF gates are gate-tagged rows in approvals.json (not a new ledger file) so area._token last-wins plus token_valid keep working (ponytail: no pdf_approvals.json).
- RESEARCH A4: raster page.rect is px times 72/96 on pymupdf 1.28.2; record the factor in calibration evidence.
- RESEARCH open question 2: do not loosen verify_golden; PDF-only runs stay audit-DRAFT.json.
- D-16 paired DWG-derived PDF/raster is UAT in 07-04; Wave 0 tests synthesize PDFs in-process with PyMuPDF and must not invent sample-DWG measurements.
- Path traversal of run artifacts is canon security (cad.require_working_dxf precedent) — breadcrumb only, not a minted prohibition.

<tasks>

<task type="checkpoint:human-verify" gate="blocking-human">
  <name>Confirm pymupdf 1.28.x package legitimacy before moving it to runtime</name>
  <read_first>.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md, pyproject.toml</read_first>
  <action>
    RESEARCH Package Legitimacy Audit verdict for pymupdf is SUS (too-new / unknown-downloads). This phase does not add a new package; it promotes the already-pinned pymupdf greater than or equal to 1.28.2 and less than 2 from [dependency-groups] dev into [project] dependencies. Before any pyproject edit or uv lock, open https://pypi.org/project/pymupdf/ and confirm: the project is Artifex / github.com/pymupdf/pymupdf; 1.28.2 is a published 1.28.x release; uv.lock already records that version. Resume only when that pin is accepted. Do not uv add a different name or a 2.x line.
  </action>
  <what-built>No code yet. Package-legitimacy gate for promoting pymupdf 1.28.x to runtime (T-07-SC, ING-05).</what-built>
  <how-to-verify>
    1. Open https://pypi.org/project/pymupdf/
    2. Confirm the project links to github.com/pymupdf/pymupdf (Artifex)
    3. Confirm 1.28.2 exists on the 1.28 line (local ground truth: uv.lock)
    4. Confirm the plan pin is pymupdf greater than or equal to 1.28.2 and less than 2, not an unpinned install
  </how-to-verify>
  <resume-signal>Type approved if the 1.28.x runtime pin is accepted, or describe why it is not</resume-signal>
  <verify>
    <human-check>PyPI project pymupdf is the official Artifex distribution and the 1.28.x pin is accepted</human-check>
  </verify>
  <done>Human accepted pymupdf greater than or equal to 1.28.2 and less than 2 as a runtime dependency (T-07-SC).</done>
  <acceptance_criteria>
    - Resume signal is approved
    - No pyproject.toml dependency-group move and no uv lock has run before this checkpoint
  </acceptance_criteria>
</task>

<task type="auto">
  <name>Move pymupdf from the uv dev group to runtime dependencies</name>
  <files>pyproject.toml, uv.lock</files>
  <read_first>pyproject.toml, .planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md</read_first>
  <reversibility rating="costly">Runtime installs after this pin require pymupdf; rolling it back means a lockfile and wheel change for every environment that already synced.</reversibility>
  <action>
    After the legitimacy checkpoint, cut the pymupdf greater than or equal to 1.28.2 and less than 2 specifier out of [dependency-groups] dev and append the same specifier to [project] dependencies. If [dependency-groups] would then be empty, delete the whole [dependency-groups] table. Do not add Pillow, pytesseract, OpenCV, pypdf, or pymupdf 2.x. Do not edit the ezdxf, mcp, openpyxl, pywin32, or shapely pins and do not "clean up" the duplicate mcp line. Then run uv lock and uv sync so uv.lock still resolves pymupdf 1.28.2.
  </action>
  <verify>
    <automated>uv run python -c "from importlib.metadata import version; from pathlib import Path; v=version('pymupdf'); assert v.startswith('1.28'), v; t=Path('pyproject.toml').read_text(encoding='utf-8'); start=t.index('dependencies'); end=t.index('[project.scripts]'); block=t[start:end]; assert 'pymupdf>=1.28.2' in block, block; dg=t.split('[dependency-groups]')[1] if '[dependency-groups]' in t else ''; assert 'pymupdf' not in dg; import pymupdf"</automated>
    <fails_when>non-zero exit, pymupdf version does not start with 1.28, specifier missing from the [project] dependencies slice, or pymupdf still listed under [dependency-groups]</fails_when>
  </verify>
  <done>pymupdf 1.28.x is a runtime dependency and import pymupdf succeeds (ING-05, T-07-SC).</done>
  <acceptance_criteria>
    - importlib.metadata.version('pymupdf') starts with 1.28
    - pyproject.toml [project] dependencies slice contains pymupdf>=1.28.2,<2
    - [dependency-groups] no longer names pymupdf
    - import pymupdf succeeds under uv run
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Write ING-05 Wave 0 tests</name>
  <files>tests/test_pdf_ingest.py, tests/test_pdf_calibration.py, tests/test_pdf_geometry.py, tests/test_pdf_volume.py, tests/test_kcs_mcp.py</files>
  <read_first>tests/conftest.py, tests/test_kcs_mcp.py, tests/test_confirm.py, tests/test_calc.py, .planning/phases/07-confirmed-pdf-image-ingest/07-VALIDATION.md, .planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md, .planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md</read_first>
  <behavior>
    - test_png_source_registers_with_hash: start_run accepts a .png source; run.json sources[] has file_type PNG, size, sha256 matching kcs_core.run.sha256_file (D-16 inherited hash contract)
    - test_jpeg_source_registers / test_tiff_source_registers: same for .jpg/.jpeg and .tif/.tiff
    - test_unsupported_suffix_refused: a .exe (or other non-allowlisted) path still raises StartRunError mentioning unsupported file type
    - test_pdf_pages_list_and_thumbnails: list_pages writes one thumbnail PNG per page under the run dir and returns page index plus page.rect; user has not yet picked geometry (D-01)
    - test_pages_skips_path_extraction: the pages artifact has no candidate path list (D-01 — no full-document extraction)
    - test_region_preview_png_under_run: mark_region stores the user rectangle and a preview PNG resolved under the run directory (D-02)
    - test_station_proposal_from_words: get_text words near the region yield a proposed Station via parse_station; original display string preserved; proposal is not an approval (D-03)
    - test_scan_without_words_user_station: a PNG opened as a document with zero words does not invent a station; the user-supplied original is parsed (D-03)
    - test_source_bytes_unchanged_after_pages: source PDF/PNG sha256 after list_pages equals the run.json recorded hash
    - test_pymupdf_runtime_import: import pymupdf succeeds
    - test_hv_scales_independent_decimal: two H anchors plus real distance and two V anchors plus real delta yield s_h and s_v as Decimal strings, not equal when H and V page distances differ (D-05)
    - test_transform_y_flip: engineering elevation increases when page y decreases (D-05, D-06)
    - test_fail_closed_zero_distance / test_fail_closed_anchor_outside_region / test_fail_closed_coincident_anchors: PdfImgError.errors aggregates; no default scale (D-05)
    - test_section_local_calibration: two regions on one page keep distinct s_h/s_v/tim/datum (D-07)
    - test_pixels_not_metres: a raster page.rect matching px times 72/96 is recorded as evidence, never used as metres (D-05)
    - test_tim_mark_required: omitting the tim mark fails closed; crop midpoint is not substituted (D-06)
    - test_external_value_needs_image_anchor: a real distance taken from another source still requires identifiable page-space anchors plus document/page/cell locator (D-08)
    - test_vector_ids_no_stroke_role: candidate paths have stable ids; color/style fields are evidence only and do not set roles (D-09)
    - test_geometry_stale_after_line_edit: after a point edit, token_valid on the old geometry token is False while the calibration token still matches the calibration block (D-11, D-14)
    - test_calibration_change_invalidates_geometry: changing an anchor invalidates both tokens (D-14)
    - test_unconfirmed_section_uncomputed / test_low_confidence_uncomputed: compute_section_areas / compute_areas leave the section paused with no approved totals and no numeric zero (ING-05 criterion 2)
    - test_raster_draft_not_compute: register_raster_draft without geometry approval does not license compute (D-10)
    - test_fragments_one_line_no_bridge: multiple path ids concatenate in user order; vertex count equals the sum of fragment vertices (D-12)
    - test_competing_station_primary: two regions with the same canonical_id require an explicit primary; the other is excluded/reference and does not enter compute (D-04)
    - test_reviewer_required_non_generic: approve ops with missing reviewer or the confirm_section hardcoded identity return envelope status error (D-15)
    - test_overlay_keeps_original: overlay PNG is drawn on a copy; source hash unchanged (D-13)
    - test_kinds_via_compute_section_areas: confirmed PDF summary produces existing-design (and other available kinds) through unchanged area.compute_section_areas
    - test_bridge_compute_aea / test_two_station_aea_interval: pdf_areas_table plus calc.compute_aea owns interval math; formula remains V = L * (A1 + A2) / 2
    - test_unconfirmed_volume_refused: op_pdf_volume (or core bridge) errors/pauses when geometry tokens are missing
    - test_mcp_pdf_pages_envelope: in-process FastMCP tool pdf_pages returns JSON with keys status, data, artifacts, checkpoints, errors
    - test_parity_pdf_volume: ops vs CLI vs MCP match after dropping TRANSPORT_KEYS
    - test_pdf_proposal_approve_not_combined: pdf_calibration_propose and pdf_calibration_approve are distinct tools; same for geometry
  </behavior>
  <action>
    Create the four new test modules. Import kcs_core.pdfimg, new op_pdf_* names, and kcs_mcp.server only inside test functions so collection succeeds while 07-02..07-03 are still unwritten. Follow tests/test_kcs_mcp.py for lazy imports and in-process MCP. Follow tests/conftest.py write_json and tmp_path runs. Synthesize vector PDFs and PNG bytes with pymupdf in the test body (RESEARCH Code Examples: pymupdf.open, new_page, new_shape, insert_text, save). Do not commit binary fixtures. Do not implement src/kcs_core/pdfimg.py. Do not pytest.skip except the existing requires_excel pattern (not used here). Do not mark these tests requires_acad. Assertions must be real so the tests fail at runtime until later plans. Append the three new function names to tests/test_kcs_mcp.py without renaming existing tests.
  </action>
  <verify>
    <automated>uv run python -c "from pathlib import Path; d={'tests/test_pdf_ingest.py':'test_png_source_registers_with_hash test_jpeg_source_registers test_tiff_source_registers test_unsupported_suffix_refused test_pdf_pages_list_and_thumbnails test_pages_skips_path_extraction test_region_preview_png_under_run test_station_proposal_from_words test_scan_without_words_user_station test_source_bytes_unchanged_after_pages test_pymupdf_runtime_import','tests/test_pdf_calibration.py':'test_hv_scales_independent_decimal test_transform_y_flip test_fail_closed_zero_distance test_fail_closed_anchor_outside_region test_fail_closed_coincident_anchors test_section_local_calibration test_pixels_not_metres test_tim_mark_required test_external_value_needs_image_anchor','tests/test_pdf_geometry.py':'test_vector_ids_no_stroke_role test_geometry_stale_after_line_edit test_calibration_change_invalidates_geometry test_unconfirmed_section_uncomputed test_low_confidence_uncomputed test_raster_draft_not_compute test_fragments_one_line_no_bridge test_competing_station_primary test_reviewer_required_non_generic test_overlay_keeps_original','tests/test_pdf_volume.py':'test_kinds_via_compute_section_areas test_bridge_compute_aea test_unconfirmed_volume_refused test_two_station_aea_interval','tests/test_kcs_mcp.py':'test_mcp_pdf_pages_envelope test_parity_pdf_volume test_pdf_proposal_approve_not_combined'}; missing=[f+' '+n for f,s in d.items() for n in s.split() if n not in Path(f).read_text(encoding='utf-8')]; assert not missing, missing"</automated>
    <fails_when>non-zero exit or a listed test function name absent from its file</fails_when>
  </verify>
  <done>All Wave 0 function names exist on disk (ING-05, D-01..D-15). pytest green is not required except test_pymupdf_runtime_import may already pass.</done>
  <acceptance_criteria>
    - Each named test function string is present in its file
    - src/kcs_core/pdfimg.py does not exist yet
    - tests/test_golden.py is unmodified
    - No binary PDF/PNG fixture is added under tests/fixtures
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| PyPI → uv.lock | Untrusted package metadata; human legitimacy gate before the dependency-group move |
| executor → tests/ and pyproject.toml | New tracked files only |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-SC | Tampering | uv dependency-group move of pymupdf | high | mitigate | blocking-human legitimacy checkpoint; pin pymupdf greater than or equal to 1.28.2 and less than 2; assert installed version starts with 1.28 |
| T-07-01 | Tampering | untrusted raster drafts (Wave 0 names only) | high | mitigate | test_raster_draft_not_compute exists so 07-03 cannot skip the gate |
| T-07-02 | Tampering | guessed scale | high | mitigate | test_pixels_not_metres and fail-closed calibration names exist |
| T-07-03 | Tampering | source overwrite | high | mitigate | test_source_bytes_unchanged_after_pages names the hash-guard |
</threat_model>

<verification>
Wave 0 files named by 07-VALIDATION.md exist. pymupdf 1.28.x is a runtime dependency. Do not require the new pytest modules green — kcs_core.pdfimg and op_pdf_* are created in 07-02..07-03. uv run pytest tests/test_golden.py -x must still pass.
</verification>

<success_criteria>
- Human accepted the pymupdf 1.28.x runtime pin
- version('pymupdf') starts with 1.28
- All Wave 0 test function names exist
- tests/test_golden.py still passes
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-01-SUMMARY.md` when done
</output>

#### gsd-review-plan-07-02-PLAN.md
---
phase: 07-confirmed-pdf-image-ingest
plan: 02
type: execute
wave: 2
depends_on:
  - "07-01"
files_modified:
  - src/kcs_core/pdfimg.py
  - src/kcs_core/run.py
  - src/kcs_core/ops.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
autonomous: true
requirements:
  - ING-05
estimate:
  tokens: 80000
  raw_tokens: 80000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "User can start a run whose source PDF or PNG/JPEG/TIFF stays byte-identical while thumbnails, region previews, overlays, and JSON land under the run directory (ING-05, D-01, ING-01)"
    - "User sees a page list plus thumbnail PNGs and must pick pages before any get_drawings extraction (ING-05, D-01)"
    - "User marks an explicit section rectangle, sees it drawn back on a preview, and confirms or corrects a parse_station proposal that keeps the original display string (ING-05, D-02, D-03)"
    - "User confirms independent horizontal and vertical scales from marked anchors plus tim and datum; pixels/PDF points/DPI are not metres (ING-05, D-05, D-06)"
    - "User approves calibration then geometry as two tokens; a line-only edit stale-dates only geometry; a calibration edit stale-dates both; missing reviewer or the confirm_section hardcoded identity is refused (ING-05, D-14, D-15)"
    - "User obtains existing-design (and other available kinds) from compute_section_areas on the confirmed PDF summary and AEA volumes from compute_aea via a TabularTable bridge; unconfirmed sections stay paused with no approved totals (ING-05 criteria 2 and 3, D-09)"
    - "CLI kcs pdf and MCP pdf_* tools call the same op_pdf_* functions and return the five-key envelope; propose and approve stay separate tools (ING-05, D-11 from phase 6, D-14)"
  artifacts:
    - path: src/kcs_core/pdfimg.py
      provides: "PdfImgError, HOST_SEQUENCE, BEZIER_STEPS, list_pages, mark_region, propose_station, derive_calibration, propose_paths, normalize_to_engineering, render_overlay, require_run_artifact, pdf_areas_table, calibration_token, geometry_token"
      exports: ["PdfImgError", "HOST_SEQUENCE", "BEZIER_STEPS", "list_pages", "mark_region", "propose_station", "derive_calibration", "propose_paths", "normalize_to_engineering", "render_overlay", "require_run_artifact", "pdf_areas_table", "calibration_token", "geometry_token"]
    - path: src/kcs_core/run.py
      provides: "image suffixes on _SUPPORTED_SUFFIXES"
    - path: src/kcs_core/ops.py
      provides: "op_pdf_pages, op_pdf_regions, op_pdf_calibration_propose, op_pdf_calibration_approve, op_pdf_paths, op_pdf_geometry_propose, op_pdf_geometry_approve, op_pdf_volume"
      exports: ["op_pdf_pages", "op_pdf_regions", "op_pdf_calibration_propose", "op_pdf_calibration_approve", "op_pdf_paths", "op_pdf_geometry_propose", "op_pdf_geometry_approve", "op_pdf_volume"]
    - path: src/kcs_cli/main.py
      provides: "kcs pdf subcommand rendering the same envelopes"
    - path: src/kcs_mcp/server.py
      provides: "typed FastMCP tools wrapping each op_pdf_*"
  key_links:
    - from: src/kcs_cli/main.py
      to: src/kcs_core/ops.py
      via: "_cmd_pdf calls op_pdf_* and render_envelope"
      pattern: "op_pdf_pages"
    - from: src/kcs_mcp/server.py
      to: src/kcs_core/ops.py
      via: "one @mcp.tool per op_pdf_*; driver mcp on approve tools"
      pattern: "op_pdf_calibration_approve"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/area.py
      via: "confirmed summaries use write_summary plus geometry token so compute_section_areas is unchanged"
      pattern: "write_summary"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/result.py
      via: "normalize_to_engineering writes summary key transform with page_space, y_flip, s_h, s_v, tim, datum"
      pattern: "transform"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/calc.py
      via: "pdf_areas_table copies reconcile._remaining_table then compute_aea"
      pattern: "compute_aea"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/run.py
      via: "require_run_artifact calls verify_sources and rejects paths outside the run dir"
      pattern: "verify_sources"
  prohibitions:
    - statement: "Do not send unconfirmed OCR or vision output into paid quantities"
      status: resolved
      verification: test
    - statement: "Do not treat pixels, PDF points, page size, or DPI as engineering metres"
      status: resolved
      verification: test
    - statement: "Do not overwrite source DWG, PDF, or image bytes"
      status: resolved
      verification: test
    - statement: "Do not nest AutoCAD or Excel MCP inside the KCS server"
      status: unresolved
    - statement: "Do not auto-vectorize raster scans inside kcs_core"
      status: unresolved
    - statement: "Do not invent connecting geometry when joining path fragments"
      status: unresolved
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- `PdfImgError(errors: list[str])` same shape as CadError
- `HOST_SEQUENCE` tuple documenting AutoCAD MCP plot_pdf of a work copy (never a live client)
- `BEZIER_STEPS` named int for flattening `c` items; recorded on the summary
- `list_pages`, `mark_region`, `propose_station`, `derive_calibration`, `propose_paths`, `normalize_to_engineering` (summary keys include `transform` with `page_space`, `y_flip`, `s_h`, `s_v`, `tim`, `datum`), `render_overlay`, `require_run_artifact`, `pdf_areas_table`
- `calibration_token` / `geometry_token` dicts with official_provenance
- `op_pdf_pages` / `op_pdf_regions` / `op_pdf_calibration_propose` / `op_pdf_calibration_approve` / `op_pdf_paths` / `op_pdf_geometry_propose` / `op_pdf_geometry_approve` / `op_pdf_volume`
- CLI `kcs pdf` and MCP tools `pdf_pages`, `pdf_regions`, `pdf_calibration_propose`, `pdf_calibration_approve`, `pdf_paths`, `pdf_geometry_propose`, `pdf_geometry_approve`, `pdf_volume`
- Run artifacts: `pdf/thumbs/page-N.png`, `pdf/regions/*.json`, overlay PNGs, `summaries/pdf-p{page}-{canonical_id}.json`, gate-tagged rows in `approvals.json`, `volume.json` from the bridge

<objective>
Ship the production tracer: one synthetic vector PDF through pages, region, station, calibration approval, path picks, geometry approval, compute_section_areas, and compute_aea, exposed by CLI and MCP over the same op_pdf_* functions (ING-05, D-01, D-02, D-03, D-05, D-06, D-09, D-13, D-14, D-15).

Purpose: Prove the adapter plus two-step tokens plus unchanged area/AEA kernel end-to-end before raster drafts, fragment joins, competing stations, and audit projection.

Scope: estimate.tokens 80000 is uncalibrated (sample_count 0, ADR-2629). 2 tasks and 5 files stay inside plan limits; this plan stays unsplit.

Output: the pytest names listed in verification exit 0; tests/test_golden.py still passes.
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/STATE.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-01-PLAN.md
@src/kcs_core/cad.py
@src/kcs_core/ops.py
@src/kcs_core/run.py
@src/kcs_core/profile.py
@src/kcs_core/area.py
@src/kcs_core/calc.py
@src/kcs_core/reconcile.py
@src/kcs_core/result.py
@src/kcs_core/geometry.py
@src/kcs_cli/main.py
@src/kcs_mcp/server.py
@tests/conftest.py
@tests/test_pdf_ingest.py
@tests/test_pdf_calibration.py
@tests/test_pdf_volume.py
@tests/test_pdf_geometry.py
@tests/test_kcs_mcp.py

<interfaces>
From src/kcs_core/cad.py (copy shape, do not import CadError for PDF):
- HOST_SEQUENCE is a documented tuple, never a live MCP client
- CadError(errors: list[str])
- ARC_SAGITTA named Decimal — PDF uses BEZIER_STEPS named int analog
- Decimal(str(page_float)) for every get_drawings / words / anchor coordinate
- require_working_dxf: verify_sources must be active; resolved path is_relative_to run_dir

From src/kcs_core/run.py:
- _SUPPORTED_SUFFIXES currently dwg, xlsm, pdf, xlsx, csv — add png, jpg, jpeg, tif, tiff
- sha256_file, start_run, verify_sources, StartRunError
- file_type stored as suffix.upper() so PNG/JPG/JPEG/TIF/TIFF

From src/kcs_core/profile.py:
- summary_hash(summary: dict) -> str
- official_provenance(gate, action, summary_text, canonical_payload, reviewer, driver="cli") -> dict
- token_valid(token, summary) -> bool
- confirm_section still hardcodes its reviewer identity — new PDF tokens must not copy that; ops calls _official_reviewer_error first

From src/kcs_core/area.py:
- compute_section_areas(run_dir, section_id) requires units_confirmed is True and last approvals.json row for that section passing token_valid against the full summary
- _token last-wins approved rows with matching section key
- compute_areas skips sections without a matching token (paused, no totals)
- entities[handle].points are {x, y, bulge} strings in engineering metres
- section_id must not collide with CAD sec-{canonical_id}; use pdf-p{page}-{canonical_id}

From src/kcs_core/ops.py:
- envelope / _error_envelope / resolve_run / _proposal_triple / _official_reviewer_error / _load_json
- op_discover, op_repair_propose, op_lift_approve_section shapes to copy
- op_volume loads tabular.json only — do not extend it; add op_pdf_volume

From src/kcs_core/reconcile.py:
- _remaining_table(rows) builds TabularMapping(sheet=None, station_col="station", areas=[SeriesMapping(kind, kind)...]) then TableRow(station, {kind: Decimal}, {})
- pdf_areas_table copies that shape from areas.json confirmed kind totals

From src/kcs_core/result.py:
- write_summary, write_approvals, write_sections, write_areas, write_volume
- write_approvals appends dicts via _to_dict (passthrough for dict)

From src/kcs_core/geometry.py:
- _distance(p1, p2) Decimal Euclidean — import or duplicate the four lines with a docstring saying so
- parse_station stays in kcs_core.station

From src/kcs_cli/main.py:
- render_envelope is the only printer; add kcs pdf with mutually exclusive actions like kcs lift
- import new op_pdf_* next to the existing op_* import block

From src/kcs_mcp/server.py:
- One @mcp.tool per op; _dumps(envelope); approve tools take reviewer: str and pass driver="mcp"
- Add a PDF section before main(); no generic dispatcher

Calibration math (D-05, D-06) — all Decimal:
- s_h = real_distance / _distance(h1, h2)
- s_v = real_delta_elev / abs(v1.y - v2.y)
- offset = s_h * (x - x_tim)
- elevation = elev_datum + s_v * (y_datum - y)
- Euclidean pair distance (RESEARCH Q3 RESOLVED)
- fail closed: non-positive scales, coincident anchors, anchors outside region, non-Decimal numerics

Two hashes (D-14):
- calibration token summary_hash = summary_hash(calibration_block); gate pdf_calibration; section = section_id; approved True; plus official_provenance
- geometry token summary_hash = summary_hash(full_summary including calibration and calibration_hash); gate pdf_geometry
- Append both to approvals.json (ponytail: no new ledger). Last-wins _token plus token_valid on the full summary means a calibration-only last row cannot license compute.

Synthetic tracer geometry (in tests, not invented sample-DWG numbers):
- Page 842 x 595; two pages
- H anchors (100,500) and (200,500) real 10 m; V anchors (80,400) and (80,500) real 10 m; tim (100,500); datum (100,500) elev 100
- Existing (100,500)-(200,500); design (100,480)-(200,480); closures at x=100 and x=200 between y=500 and y=480 so engineering 10 m by 2 m = 20 m² existing-design
- Page 0 station text Km30+620; page 1 station text Km30+640
- Overlay zoom Matrix(1,1) or 0.5; draw on a freshly opened copy; never doc.save of the source path
</interfaces>
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>End-to-end confirmed vector PDF — pages through AEA</name>
  <precondition>07-01 completed: pymupdf 1.28.x is importable and the Wave 0 test function names exist</precondition>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/run.py</files>
  <read_first>src/kcs_core/cad.py, src/kcs_core/run.py, src/kcs_core/profile.py, src/kcs_core/area.py, src/kcs_core/reconcile.py, src/kcs_core/result.py, src/kcs_core/geometry.py, tests/test_pdf_ingest.py, tests/test_pdf_calibration.py, tests/test_pdf_volume.py, tests/test_pdf_geometry.py, .planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md, .planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md</read_first>
  <behavior>
    - Tracer node-ids fail until this module exists, then pass without AutoCAD: all tests/test_pdf_ingest.py names; tests/test_pdf_calibration.py::test_hv_scales_independent_decimal, test_transform_y_flip, test_fail_closed_zero_distance, test_fail_closed_anchor_outside_region, test_fail_closed_coincident_anchors, test_pixels_not_metres, test_tim_mark_required; tests/test_pdf_volume.py::test_kinds_via_compute_section_areas, test_bridge_compute_aea, test_two_station_aea_interval; tests/test_pdf_geometry.py::test_vector_ids_no_stroke_role, test_calibration_change_invalidates_geometry, test_unconfirmed_section_uncomputed, test_overlay_keeps_original
    - Two confirmed PDF sections at Km30+620 and Km30+640 each yield existing-design total Decimal 20 through compute_section_areas; pdf_areas_table plus compute_aea over that range yields interval length 20 and V = 20 * (20+20)/2 (D-05, D-09, criterion 3)
  </behavior>
  <reversibility rating="costly">Calibration JSON keys and pdf-p{page}-{canonical_id} become the content hashed by tokens and later audit projection; renaming them later churns fixtures and Antigravity payloads.</reversibility>
  <action>
    Create src/kcs_core/pdfimg.py copying cad.py module shape: docstring that sources are read-only and artifacts live under the run; HOST_SEQUENCE names AutoCAD drawing/open read-only, drawing/plot_pdf to a new run/work file, and a pymupdf raster twin as a new file — never a live MCP client and never QSAVE of the source DWG (D-16 host contract). PdfImgError(errors: list[str]). BEZIER_STEPS named int; flatten get_drawings `c` items with that count and record it on the summary; never smooth user-picked points.

    Extend _SUPPORTED_SUFFIXES in src/kcs_core/run.py with png, jpg, jpeg, tif, tiff only. Leave sha256_file and the unsupported-type error text unchanged.

    require_run_artifact(run_dir, path): verify_sources must return active; Path.resolve().is_relative_to(run_dir.resolve()) or raise PdfImgError. Overlay/thumbnail/JSON writers use it.

    list_pages(run_dir, source_path): pymupdf.open the source (import pymupdf, not fitz); write thumbs under run/pdf/thumbs/page-{n}.png via get_pixmap(matrix=Matrix(0.5,0.5), alpha=False).tobytes("png"); persist pdf/pages.json with page index, width/height from page.rect, word_count; do not call get_drawings (D-01).

    mark_region(run_dir, source_path, page, rect): store pdf/regions/{region_id}.json with the rectangle in declared page space; write a preview PNG showing the rectangle on a copy (D-02). propose_station uses page.get_text("words") tuples (x0,y0,x1,y1,word,...) near the region as a proposal through parse_station; scans with zero words leave station None for the user to supply (D-03). Do not add an OCR engine.

    derive_calibration: Decimal(str(...)) on every page coordinate; s_h and s_v independent (D-05); tim and datum required marks, never crop/envelope/design midpoint (D-06); section-local (D-07 — this tracer uses one calibration per section even on a shared page). Record page.rect and, for raster, pixel dimensions plus the px/pt factor. Fail closed into PdfImgError.errors.

    propose_paths: get_drawings only after page plus region exist; clip by region rect; stable id p{page}-d{index}; stroke color is evidence not a role (D-09).

    normalize_to_engineering writes a summary compatible with tests/conftest.py build_tracer_summary plus keys source, page, region, calibration, calibration_hash, and transform. The transform object on the section summary includes page_space (declared page space: page.rect and, for raster, pixel dimensions plus the px/pt factor), y_flip, s_h, s_v, tim, and datum (numeric fields as Decimal strings). 07-04 copies transform from this summary; write it here, not in audit.py. entities points are engineering metres as strings with bulge 0. section_id pdf-p{page}-{canonical_id}. units metres; set units_confirmed True only when writing the geometry-approved summary. write_summary for the file; write_sections so compute_areas can discover the section (excluded false).

    calibration_token / geometry_token: dicts with section, summary_hash, approved True, gate pdf_calibration or pdf_geometry, plus official_provenance. Reviewer comes from the caller. Append via write_approvals.

    render_overlay: fresh pymupdf.open of the source; Shape draw of the region rectangle, H/V calibration anchors, tim, datum/elevation-datum mark, offset axis, elevation axis, left/right direction mark, and picked paths; commit(overlay=True); pixmap PNG under the run (D-13, D-06). Never save the source path.

    D-13 parameter/status table is JSON on the calibration/geometry proposal payload and on the written summary (CLI/MCP envelopes in task 2 carry the same fields; Antigravity displays them — not a browser page). Required keys: source, page, region, original station display, horizontal anchors plus real_distance, vertical anchors plus real_delta, s_h, s_v as Decimal strings, tim, datum elevation, selected line ids and roles, unresolved items (missing marks, low-confidence, competing station).

    pdf_areas_table(run_dir): verify_sources active; read areas.json confirmed approved kind totals; build TabularTable like reconcile._remaining_table; caller runs compute_aea then write_volume (reuse volume.json so audit._aea_steps already sees it). Do not add a second volume formula. Do not change area.py or calc.py.

    Raster drafts, fragment concatenation, D-04 primary selection, and D-08 external locators stay unimplemented here (07-03).
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_ingest.py tests/test_pdf_calibration.py::test_hv_scales_independent_decimal tests/test_pdf_calibration.py::test_transform_y_flip tests/test_pdf_calibration.py::test_fail_closed_zero_distance tests/test_pdf_calibration.py::test_fail_closed_anchor_outside_region tests/test_pdf_calibration.py::test_fail_closed_coincident_anchors tests/test_pdf_calibration.py::test_pixels_not_metres tests/test_pdf_calibration.py::test_tim_mark_required tests/test_pdf_volume.py::test_kinds_via_compute_section_areas tests/test_pdf_volume.py::test_bridge_compute_aea tests/test_pdf_volume.py::test_two_station_aea_interval tests/test_pdf_geometry.py::test_vector_ids_no_stroke_role tests/test_pdf_geometry.py::test_calibration_change_invalidates_geometry tests/test_pdf_geometry.py::test_unconfirmed_section_uncomputed tests/test_pdf_geometry.py::test_overlay_keeps_original -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>One vector PDF path produces 20 m² existing-design and AEA over two stations through the existing kernel; source bytes unchanged (ING-05, D-01, D-02, D-03, D-05, D-06, D-09, D-13, D-14).</done>
  <acceptance_criteria>
    - src/kcs_core/pdfimg.py exists and defines PdfImgError, HOST_SEQUENCE, BEZIER_STEPS, list_pages, mark_region, propose_station, derive_calibration, propose_paths, normalize_to_engineering, render_overlay, require_run_artifact, pdf_areas_table, calibration_token, geometry_token
    - run.py _SUPPORTED_SUFFIXES includes png, jpg, jpeg, tif, tiff
    - area.py and calc.py are unmodified
    - Overlay PNG marks region, H/V anchors, tim, datum, offset/elevation axes, and left/right direction (D-13, D-06)
    - Proposal/summary JSON includes the D-13 status-table keys named in the action (source, page, region, station display, H/V anchors and reals, s_h, s_v, tim, datum elevation, selected line ids/roles, unresolved items)
    - normalize_to_engineering writes an explicit transform object on the section summary with keys page_space, y_flip, s_h, s_v, tim, datum
    - The automated pytest command exits 0
    - Source sha256 after overlay equals the run.json hash
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Wire op_pdf_*, kcs pdf, and typed MCP tools</name>
  <files>src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py</files>
  <read_first>src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, src/kcs_core/pdfimg.py, tests/test_kcs_mcp.py, tests/test_pdf_geometry.py</read_first>
  <behavior>
    - test_reviewer_required_non_generic: approve ops with empty reviewer or the confirm_section hardcoded identity return status error and write no ledger row (D-15)
    - test_mcp_pdf_pages_envelope: tool pdf_pages JSON has exactly keys status, data, artifacts, checkpoints, errors
    - test_pdf_proposal_approve_not_combined: pdf_calibration_propose and pdf_calibration_approve are distinct tools; same for geometry; propose envelopes include summary, canonical_payload, payload_hash
    - test_parity_pdf_volume: op_pdf_volume vs kcs pdf --volume vs MCP pdf_volume match after dropping TRANSPORT_KEYS
    - test_unconfirmed_volume_refused: op_pdf_volume is not status ok when geometry tokens are missing
  </behavior>
  <reversibility rating="costly">Typed MCP tool names become an Antigravity contract; renaming them later needs a client migration (phase 6 D-09).</reversibility>
  <action>
    Add op_pdf_pages, op_pdf_regions, op_pdf_calibration_propose, op_pdf_calibration_approve, op_pdf_paths, op_pdf_geometry_propose, op_pdf_geometry_approve, op_pdf_volume to src/kcs_core/ops.py. Each returns envelope(...). Extraction ops: resolve_run, require_run_artifact / verify_sources, call pdfimg, persist JSON, put artifact paths on the envelope; PdfImgError via _error_envelope; OSError/ValueError separately. Propose ops return _proposal_triple plus checkpoints gate pdf_calibration or pdf_geometry and do not append a ledger row (D-14 propose/approve split). Approve ops: required section and reviewer first, then _official_reviewer_error, then write_approvals of calibration_token or geometry_token with driver from the caller (default cli). op_pdf_volume builds the table via pdf_areas_table, compute_aea, write_volume; paused/error when any requested section lacks a valid geometry token.

    CLI: one pdf subcommand with mutually exclusive flags --pages --region --calibrate --approve-calibration --paths --geometry --approve-geometry --volume, plus --run, --source, --page, --rect, --section, --anchors, --picks, --start, --end, --series, --reviewer. _cmd_pdf only parses and calls the matching op, then render_envelope. No new printers.

    MCP: one @mcp.tool per op named pdf_pages, pdf_regions, pdf_calibration_propose, pdf_calibration_approve, pdf_paths, pdf_geometry_propose, pdf_geometry_approve, pdf_volume. Approve tools require reviewer: str and pass driver="mcp". Return _dumps of the op envelope. Do not add a generic operation dispatcher. Do not import AutoCAD or Excel MCP.

    Raster-draft tools wait for 07-03.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py::test_reviewer_required_non_generic tests/test_pdf_volume.py::test_unconfirmed_volume_refused tests/test_kcs_mcp.py::test_mcp_pdf_pages_envelope tests/test_kcs_mcp.py::test_parity_pdf_volume tests/test_kcs_mcp.py::test_pdf_proposal_approve_not_combined tests/test_golden.py -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>CLI and MCP drive the same op_pdf_* tracer path with explicit reviewer provenance (ING-05, D-14, D-15).</done>
  <acceptance_criteria>
    - src/kcs_core/ops.py defines each op_pdf_* listed in artifacts.exports
    - kcs_cli.main imports those ops and registers parser pdf
    - kcs_mcp.server defines the eight tools and none of them both propose and approve
    - The automated pytest command exits 0
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| untrusted PDF/image bytes → pdfimg | Page operators and raster pixels cross into calibration/picks |
| Antigravity/CLI args → op_pdf_* | Paths, rectangles, anchors, reviewer strings |
| op_pdf_* → area/calc kernel | Only token-gated engineering coordinates may enter quantities |
| pdfimg writers → run directory | Artifacts must stay under the run; sources stay read-only |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-02 | Tampering | derive_calibration | high | mitigate | Independent H/V anchors, fail-closed PdfImgError, no DPI/page-size default metres (D-05, D-06) |
| T-07-03 | Tampering | list_pages / render_overlay | high | mitigate | Fresh open, never save source; sha256_file compared in tests; outputs under run/pdf |
| T-07-04 | Tampering | require_run_artifact | medium | mitigate | verify_sources plus is_relative_to(run_dir) like cad.require_working_dxf |
| T-07-05 | Tampering | start_run suffixes + pymupdf.open | medium | mitigate | Allowlist png/jpg/jpeg/tif/tiff/pdf; parse errors fail closed |
| T-07-06 | Repudiation | propose_paths | high | mitigate | Color/style not roles; compute only after geometry token (D-09, D-14) |
| T-07-08 | Tampering | propose_station | high | mitigate | Words are proposals; parse_station; no in-core OCR (D-03) |
| T-07-SC | Tampering | pymupdf runtime | high | mitigate | Already gated in 07-01; this plan only imports the pinned module |
</threat_model>

<verification>
Task 1 tracer node-ids plus task 2 pytest names exit 0. tests/test_golden.py still passes. test_section_local_calibration, test_external_value_needs_image_anchor, test_geometry_stale_after_line_edit, test_raster_draft_not_compute, test_low_confidence_uncomputed, test_fragments_one_line_no_bridge, and test_competing_station_primary stay for 07-03 — leave those tests failing rather than pytest.skip.
</verification>

<success_criteria>
- Confirmed synthetic PDF sections compute 20 m² existing-design through compute_section_areas
- Two-station AEA uses compute_aea via pdf_areas_table
- Unconfirmed sections stay paused
- CLI and MCP envelopes match on pdf_volume after dropping transport keys
- Source files remain hash-identical
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-02-SUMMARY.md` when done
</output>

#### gsd-review-plan-07-03-PLAN.md
---
phase: 07-confirmed-pdf-image-ingest
plan: 03
type: execute
wave: 3
depends_on:
  - "07-02"
files_modified:
  - src/kcs_core/pdfimg.py
  - src/kcs_core/ops.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
autonomous: true
requirements:
  - ING-05
estimate:
  tokens: 70000
  raw_tokens: 70000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - "User can register Antigravity-proposed raster point sequences as untrusted drafts; those drafts never authorize compute until geometry approval on the overlay (ING-05, D-10)"
    - "User can add, delete, or change points on one line, keep the other lines, regenerate the overlay, and must re-approve geometry while an unchanged calibration token stays valid (ING-05, D-11, D-14)"
    - "User can select several vector path ids as one logical line in explicit order; missing gaps still go through the existing repair propose/approve flow and are not filled with invented vertices (ING-05, D-12)"
    - "When two pages or images share a canonical station, the user picks one primary; the other remains an excluded reference and does not contribute area or volume (ING-05, D-04)"
    - "Two regions on the same page each carry their own anchors, s_h, s_v, tim, and datum (ING-05, D-07)"
    - "An unreadable dimension number may come from another hashed source with a page/cell locator, but the anchor still has to be marked on the image (ING-05, D-08)"
  artifacts:
    - path: src/kcs_core/pdfimg.py
      provides: "register_raster_draft (summary key raster_draft), edit_line_points, join_path_fragments, select_primary_station, attach_external_measure"
      exports: ["register_raster_draft", "edit_line_points", "join_path_fragments", "select_primary_station", "attach_external_measure"]
    - path: src/kcs_core/ops.py
      provides: "op_pdf_raster_draft plus flags on existing op_pdf_* for edits, fragments, primary, external measure"
    - path: src/kcs_cli/main.py
      provides: "kcs pdf --draft --edit --join --primary --external"
    - path: src/kcs_mcp/server.py
      provides: "pdf_raster_draft and matching typed tools/params"
  key_links:
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/ops.py
      via: "op_pdf_raster_draft calls register_raster_draft; compute still requires geometry_token"
      pattern: "op_pdf_raster_draft"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/result.py
      via: "register_raster_draft copies summary key raster_draft with proposer, trusted false, draft ids"
      pattern: "raster_draft"
    - from: src/kcs_cli/main.py
      to: src/kcs_core/ops.py
      via: "kcs pdf --edit forwards the edit payload to op_pdf_geometry_propose (D-11)"
      pattern: "--edit"
    - from: src/kcs_mcp/server.py
      to: src/kcs_core/ops.py
      via: "pdf_geometry_propose optional edit param calls op_pdf_geometry_propose (D-11)"
      pattern: "pdf_geometry_propose"
    - from: src/kcs_core/ops.py
      to: src/kcs_core/pdfimg.py
      via: "op_pdf_geometry_propose edit payload calls edit_line_points then render_overlay; no geometry_token append (D-11)"
      pattern: "edit_line_points"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/area.py
      via: "excluded flag on non-primary sections.json rows so _discovered_sections skips them (D-04)"
      pattern: "excluded"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/geometry.py
      via: "fragment gaps are not auto-bridged; existing propose_repairs remains the repair path (D-12)"
      pattern: "join_path_fragments"
  prohibitions:
    - statement: "Do not auto-vectorize raster scans inside kcs_core"
      status: resolved
      verification: test
    - statement: "Do not invent connecting geometry when joining path fragments"
      status: resolved
      verification: test
    - statement: "Do not send unconfirmed OCR or vision output into paid quantities"
      status: resolved
      verification: test
    - statement: "Do not treat pixels, PDF points, page size, or DPI as engineering metres"
      status: resolved
      verification: test
    - statement: "Do not overwrite source DWG, PDF, or image bytes"
      status: resolved
      verification: test
    - statement: "Do not nest AutoCAD or Excel MCP inside the KCS server"
      status: unresolved
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- `register_raster_draft(run_dir, section_id, drafts, proposer)` — persists untrusted drafts with proposer provenance on `pdf/drafts/{section_id}.json` and on summary key `raster_draft`
- `edit_line_points` — per-line point add/delete/change; invalidates geometry hash only; reached from `kcs pdf --edit` and MCP `pdf_geometry_propose` edit payload via `op_pdf_geometry_propose`
- `join_path_fragments` — ordered concatenation, no inserted vertices
- `select_primary_station` — D-04 primary vs excluded reference
- `attach_external_measure` — D-08 number-from-document plus on-image anchors
- `op_pdf_raster_draft` and CLI/MCP `pdf_raster_draft`
- Extensions on geometry propose for --picks fragment lists and --edit payloads

<objective>
Expand the 07-02 tracer with raster drafts (D-10), line edits (D-11), fragment joins (D-12), competing-station primary (D-04), section-local calibration already enforced plus a two-region test (D-07), and external measure evidence (D-08).

Purpose: Cover the remaining ING-05 confirmation gates without a second kernel or an in-core vision engine.

Scope: estimate.tokens 70000 is uncalibrated (sample_count 0, ADR-2629). 3 tasks and 4 files stay inside plan limits; this plan stays unsplit.

Output: the remaining tests/test_pdf_geometry.py names plus D-07/D-08 calibration tests exit 0.
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-02-PLAN.md
@src/kcs_core/pdfimg.py
@src/kcs_core/ops.py
@src/kcs_core/area.py
@src/kcs_core/geometry.py
@src/kcs_core/run.py
@src/kcs_cli/main.py
@src/kcs_mcp/server.py
@tests/test_pdf_geometry.py
@tests/test_pdf_calibration.py

<interfaces>
From 07-02 pdfimg.py (read the file; names below are the tracer contract):
- PdfImgError, derive_calibration (already section-local), propose_paths, normalize_to_engineering, render_overlay, geometry_token, calibration_token
- Raster images open via pymupdf.open(stream=..., filetype="png") or filename; get_drawings and words are empty

From src/kcs_core/area.py:
- _discovered_sections filters sec.get("excluded")
- compute_section_areas duplicate-handle guard — PDF path ids must stay unique across summaries

From src/kcs_core/geometry.py:
- propose_repairs / apply_repair already exist; D-12 must call that flow rather than inserting bridge vertices

From src/kcs_core/ops.py:
- _proposal_triple, _official_reviewer_error, envelope
- Add op_pdf_raster_draft; extend op_pdf_geometry_propose to accept picks as a list of ids (fragments) and an optional edit payload
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Register raster drafts and line-point edits</name>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, tests/test_pdf_geometry.py, .planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md</read_first>
  <behavior>
    - test_raster_draft_not_compute: register_raster_draft writes a draft artifact with proposer provenance and copies raster_draft onto the section summary; compute_section_areas still raises or compute_areas stays paused until geometry_token matches the confirmed overlay coordinates (D-10)
    - test_geometry_stale_after_line_edit: edit_line_points changes one role's points, regenerates overlay, leaves calibration_hash unchanged, and token_valid(old_geometry_token, new_summary) is False (D-11, D-14)
    - test_low_confidence_uncomputed: a draft or pick marked confidence low / blocked True is not computed (ING-05 criterion 2)
  </behavior>
  <action>
    Add register_raster_draft(run_dir, section_id, drafts, proposer): persist pdf/drafts/{section_id}.json with the raw point sequences in declared page space, proposer string, and trusted False. Also copy that provenance onto the section summary under key raster_draft with fields proposer, trusted false, and draft ids — not only the sidecar JSON. Later summary rewrites in this plan (normalize_to_engineering, edit_line_points) copy raster_draft onto the written summary so 07-04 can project it. Do not call normalize_to_engineering until the user confirms those points through op_pdf_geometry_propose/approve. Do not run get_drawings on a raster and invent polylines. Do not import an OCR or vision library.

    Add edit_line_points(run_dir, section_id, role, points): replace that role's page-space points, keep other roles, rewrite the summary (new full hash), render_overlay again. Do not rewrite calibration. Do not append a geometry token. The previous geometry token remains in approvals.json but token_valid against the rewritten summary is False, so compute stays paused until a fresh geometry approval (D-11).

    Add op_pdf_raster_draft returning a proposal triple (not an approval). CLI kcs pdf --draft and MCP tool pdf_raster_draft wrap it. Geometry approve still uses _official_reviewer_error.

    Extend op_pdf_geometry_propose with an optional edit payload: named line/role plus points to add, delete, or change. When the payload is present, call edit_line_points, regenerate the overlay, and return _proposal_triple with checkpoint gate pdf_geometry so the user must re-approve geometry. This path must not call write_approvals or geometry_token (D-11). CLI: add kcs pdf --edit taking that JSON payload (role plus add/delete/change points) as a mutually exclusive pdf action next to --geometry/--draft; _cmd_pdf forwards the payload to op_pdf_geometry_propose then render_envelope. MCP: add the same optional edit parameter on the existing pdf_geometry_propose tool. Do not add a new MCP tool, a new op, or a generic dispatcher.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py::test_raster_draft_not_compute tests/test_pdf_geometry.py::test_geometry_stale_after_line_edit tests/test_pdf_geometry.py::test_low_confidence_uncomputed -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>Raster drafts are untrusted until geometry approval; line edits stale-date only the geometry token (D-10, D-11, D-14).</done>
  <acceptance_criteria>
    - pdfimg.py defines register_raster_draft and edit_line_points
    - ops.py defines op_pdf_raster_draft
    - register_raster_draft copies provenance onto the section summary under key raster_draft with fields proposer, trusted false, and draft ids
    - op_pdf_geometry_propose accepts an optional edit payload, calls edit_line_points, regenerates the overlay, and returns a proposal that requires fresh geometry approval (D-11)
    - kcs pdf --edit forwards that payload to op_pdf_geometry_propose (D-11)
    - kcs_mcp.server pdf_geometry_propose accepts the matching optional edit param (D-11)
    - the edit path does not append a geometry token; the old geometry token does not authorize the corrected coordinates (D-11)
    - The automated pytest command exits 0
    - No new third-party import appears in pdfimg.py besides pymupdf
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Join fragments, pick primary station, keep calibration section-local</name>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/geometry.py, src/kcs_core/area.py, tests/test_pdf_geometry.py, tests/test_pdf_calibration.py</read_first>
  <behavior>
    - test_fragments_one_line_no_bridge: join_path_fragments concatenates points in the user-specified id order; len(points) equals the sum of fragment vertex counts; no vertex is inserted between fragments (D-12)
    - test_competing_station_primary: two regions proposing the same canonical_id stay uncomputed until select_primary_station marks one primary and the other excluded True; only the primary appears in compute_areas (D-04)
    - test_section_local_calibration: two regions on one synthetic page with different anchors keep different s_h (D-07)
  </behavior>
  <action>
    Add join_path_fragments(path_dicts, ordered_ids): concatenate items in that order. If endpoints do not meet, leave them open and surface a checkpoint that the existing kcs repair propose/accept path must handle — do not insert a bridge vertex here (D-12).

    Add select_primary_station(run_dir, canonical_id, section_id): require an explicit choice when two non-excluded sections share canonical_id; set the others' sections.json excluded True so area._discovered_sections skips them; keep their JSON as traceable references (D-04). Never average coordinates.

    Confirm derive_calibration is called per region with no page-level cache (D-07). If 07-02 shared a calibration dict across regions, stop doing that.

    Wire --join / --primary on kcs pdf and MCP params on pdf_geometry_propose / a small pdf_select_primary tool if a separate op is cleaner. Prefer extending op_pdf_geometry_propose with a primary_section argument over adding a dispatcher.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py::test_fragments_one_line_no_bridge tests/test_pdf_geometry.py::test_competing_station_primary tests/test_pdf_calibration.py::test_section_local_calibration -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>Fragments join without invented vertices; competing stations need an explicit primary; calibrations stay section-local (D-04, D-07, D-12).</done>
  <acceptance_criteria>
    - join_path_fragments inserts no extra vertices
    - non-primary sections.json rows have excluded true
    - The automated pytest command exits 0
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Attach external measure evidence without guessing anchors</name>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/run.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_pdf_calibration.py</read_first>
  <behavior>
    - test_external_value_needs_image_anchor: attach_external_measure stores document path, recorded sha256 via sha256_file, and page/cell locator next to the real_distance or real_delta; omitting page-space anchors still raises PdfImgError (D-08)
  </behavior>
  <action>
    Add attach_external_measure(run_dir, calibration, source_path, locator, kind): kind is horizontal_distance or vertical_delta. Copy the numeric value into the calibration block and set evidence.external = {path, sha256, locator, kind}. The source_path must already be a recorded run.json source (hash-guarded, read-only). Anchors in page space remain mandatory; do not infer a blurred point from the external number (D-08). Call verify_sources before hashing. Wire locator fields through op_pdf_calibration_propose optional extra fields. CLI kcs pdf --calibrate accepts --external (source path), --locator (page or cell string), and --kind (horizontal_distance or vertical_delta) and forwards them to that op. MCP tool pdf_calibration_propose takes the same optional parameters. Keep a single pdf_calibration_propose tool.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_calibration.py::test_external_value_needs_image_anchor tests/test_pdf_geometry.py tests/test_pdf_ingest.py tests/test_pdf_volume.py tests/test_golden.py -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>External numbers are evidence beside marked anchors; they never replace the image mark (D-08).</done>
  <acceptance_criteria>
    - attach_external_measure is defined
    - PdfImgError still fires when anchors are missing even if locator and number are present
    - kcs_cli.main pdf --calibrate exposes --external, --locator, and --kind and forwards them to op_pdf_calibration_propose (D-08)
    - kcs_mcp.server pdf_calibration_propose accepts those locator params (D-08)
    - The automated pytest command exits 0
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Antigravity raster drafts → register_raster_draft | Host-proposed points are untrusted input |
| user fragment order → join_path_fragments | Ordering is user intent; connecting is not |
| external document → calibration number | Identity/hash must match run.json sources |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-01 | Tampering | register_raster_draft | high | mitigate | trusted False until geometry token; D-10 tests |
| T-07-06 | Repudiation | join_path_fragments | high | mitigate | no inserted vertices; repair stays MAP-03 |
| T-07-02 | Tampering | attach_external_measure | high | mitigate | number without image anchors fails closed (D-08) |
| T-07-03 | Tampering | select_primary_station | high | mitigate | no silent merge/average of competing geometry (D-04) |
</threat_model>

<verification>
All tests/test_pdf_geometry.py tests plus tests/test_pdf_calibration.py::test_section_local_calibration and test_external_value_needs_image_anchor pass. tests/test_golden.py still passes.
</verification>

<success_criteria>
- Raster drafts cannot compute without geometry approval
- Line edits stale-date geometry only
- Fragments do not grow vertex counts beyond the parts
- Competing canonical stations require a primary
- External measure evidence cannot skip anchors
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-03-SUMMARY.md` when done
</output>

#### gsd-review-plan-07-04-PLAN.md
---
phase: 07-confirmed-pdf-image-ingest
plan: 04
type: execute
wave: 4
depends_on:
  - "07-03"
files_modified:
  - src/kcs_core/audit.py
  - tests/test_audit.py
autonomous: true
requirements:
  - ING-05
user_setup:
  - service: AutoCAD
    why: "D-16 work-copy plot of BVHC dao dap dot 13.dwg; unit tests do not need it"
estimate:
  tokens: 45000
  raw_tokens: 45000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "User can inspect audit-DRAFT.json (and audit.json when other gates pass) that includes PDF page, region, calibration anchors, H/V scales, tim/datum, effective transform, path/point ids, and raster-draft provenance instead of dropping those fields at projection time (ING-05, D-05, D-06, D-10, D-13, AUD-01)"
    - "PDF calibration and geometry ledger rows classify as effective, superseded, rejected, or stale using gate-specific current hashes (ING-05, D-14, D-15)"
    - "A PDF/image-only run does not become accepted audit.json just because PDF sections computed; verify_golden still requires tabular.json and both K95/K98 fixtures (ING-05, RESEARCH open question 2)"
    - "HOST_SEQUENCE documents AutoCAD plot_pdf of a work copy and forbids in-place save of the sample DWG; the D-16 paired exercise is a human UAT item that does not invent fixture measurements (ING-05, D-16)"
  artifacts:
    - path: src/kcs_core/audit.py
      provides: "_geometry PDF keys, _decision_key pdf_calibration/pdf_geometry, _current_hashes for those keys"
    - path: tests/test_audit.py
      provides: "test_pdf_calibration_in_geometry_chain, test_pdf_decision_keys, test_pdf_only_run_stays_draft, test_pdf_host_sequence_documents_work_copy"
  key_links:
    - from: src/kcs_core/audit.py
      to: src/kcs_core/pdfimg.py
      via: "_geometry reads summary keys source, page, region, calibration, calibration_hash, transform, raster_draft"
      pattern: "calibration_hash"
    - from: src/kcs_core/audit.py
      to: src/kcs_core/profile.py
      via: "_current_hashes uses summary_hash on the calibration block and on the full summary"
      pattern: "pdf:calibration"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/cad.py
      via: "HOST_SEQUENCE is a documented tuple like cad.HOST_SEQUENCE, not a live client"
      pattern: "HOST_SEQUENCE"
  prohibitions:
    - statement: "Do not nest AutoCAD or Excel MCP inside the KCS server"
      status: resolved
      verification: test
    - statement: "Do not send unconfirmed OCR or vision output into paid quantities"
      status: resolved
      verification: test
    - statement: "Do not treat pixels, PDF points, page size, or DPI as engineering metres"
      status: resolved
      verification: test
    - statement: "Do not overwrite source DWG, PDF, or image bytes"
      status: resolved
      verification: test
    - statement: "Do not auto-vectorize raster scans inside kcs_core"
      status: resolved
      verification: test
    - statement: "Do not invent connecting geometry when joining path fragments"
      status: resolved
      verification: test
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- audit._geometry keys: source, page, region, calibration (anchors, s_h, s_v, tim, datum), calibration_hash, transform, raster_draft
- audit._decision_key values pdf:calibration:{sid} and pdf:geometry:{sid}
- audit._current_hashes entries for those keys
- tests/test_audit.py::test_pdf_calibration_in_geometry_chain, test_pdf_decision_keys, test_pdf_only_run_stays_draft, test_pdf_host_sequence_documents_work_copy
- Assertions that HOST_SEQUENCE names plot/PDF into run/work and does not instruct a save of the recorded source (D-16; constant authored in 07-02)

<objective>
Project PDF/image calibration and draft evidence into the existing audit pack, classify the two new gates, keep the golden gate untouched, and record the D-16 work-copy host sequence for UAT (ING-05, D-13, D-14, D-16, AUD-01).

Purpose: New summary fields do not flow automatically (Pitfall 8). Without this plan they vanish from audit.json.

Output: the new test_audit.py names plus existing tests/test_audit.py exit 0; D-16 listed as human-check.
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-RESEARCH.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-PATTERNS.md
@.planning/phases/06-audit-pack-and-one-core/06-CONTEXT.md
@src/kcs_core/audit.py
@src/kcs_core/pdfimg.py
@src/kcs_core/cad.py
@src/kcs_core/golden_gate.py
@tests/test_audit.py
@tests/test_golden.py

<interfaces>
From src/kcs_core/audit.py:
- LEDGERS = ("approvals", "remaining_approvals", "lift_approvals", "dossier_approvals") — keep this tuple; PDF tokens live on approvals.json with gate pdf_calibration / pdf_geometry (07-02 discretion)
- _geometry currently copies section_id, station, roles, closures, lobes, repairs, entities, kinds — add named keys deliberately
- _decision_key(ledger, row): approvals currently always areas:confirm:{sid} — branch on row.get("gate") for pdf_calibration and pdf_geometry
- _current_hashes: add pdf:calibration:{sid} = summary_hash(summary["calibration"]) and pdf:geometry:{sid} = summary_hash(summary) when those keys exist
- _aea_steps already reads volume.json — pdf_areas_table writes that file; do not add a third volume filename
- build_audit still never opens a PDF/DWG and never calls compute_aea

From src/kcs_core/golden_gate.py:
- verify_golden raises GoldenGateError when tabular.json is missing — do not change that (Pitfall 11)

From src/kcs_core/cad.py:
- HOST_SEQUENCE tuple style to match in pdfimg.py

From tests/test_audit.py:
- lazy or direct imports already work; add three functions without renaming existing tests
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Project PDF calibration into audit and classify two gates</name>
  <files>src/kcs_core/audit.py, tests/test_audit.py</files>
  <read_first>src/kcs_core/audit.py, src/kcs_core/pdfimg.py, tests/test_audit.py, tests/test_pdf_volume.py</read_first>
  <behavior>
    - test_pdf_calibration_in_geometry_chain: after a 07-02-style confirmed PDF summary exists, build_audit geometry section for that section_id includes source, page, region, calibration anchors, s_h, s_v, tim, datum, calibration_hash, transform, and raster_draft when present; it still omits unused discovered paths (D-02, D-05, D-06, D-10, D-13)
    - test_pdf_decision_keys: a pdf_calibration row keys as pdf:calibration:{sid} and a pdf_geometry row as pdf:geometry:{sid}; CAD confirm rows without those gates still key as areas:confirm:{sid}; stale geometry after a line edit keeps the approved hash and the replacing hash (D-14, D-15)
    - test_pdf_only_run_stays_draft: a run with confirmed PDF areas but no tabular.json writes audit-DRAFT.json and not audit.json; verify_golden still errors on missing tabular.json (RESEARCH open question 2)
  </behavior>
  <action>
    Extend _geometry in src/kcs_core/audit.py with named keys source, page, region, calibration, calibration_hash, transform, raster_draft taken from the summary when present. 07-04 is projection-only: copy transform and raster_draft from the summary; do not write those keys and do not edit pdfimg.py (07-02 writes transform; 07-03 writes raster_draft). Prefer a summary produced by normalize_to_engineering (and register_raster_draft when asserting raster_draft) over a hand-built dict that omits those keys. Do not dump the entire summary. Do not recompute scales.

    Extend _decision_key: if ledger is approvals and gate is pdf_calibration return pdf:calibration:{sid}; if gate is pdf_geometry return pdf:geometry:{sid}; otherwise keep areas:confirm:{sid}.

    Extend _current_hashes: when a summary has a calibration mapping, set pdf:calibration:{sid} to summary_hash of that mapping and pdf:geometry:{sid} to summary_hash of the full summary.

    Leave LEDGERS unchanged. Leave golden_gate.py unchanged. Do not embed source PDF bytes.

    Add the three test functions to tests/test_audit.py using tmp_path plus the same synthetic PDF helpers the Wave 0 tests use (import from test_pdf_ingest if they extracted a helper; otherwise duplicate the tiny pymupdf.new_page fixture). Do not invent D-16 sample-DWG measurements.
  </action>
  <verify>
    <automated>uv run pytest tests/test_audit.py::test_pdf_calibration_in_geometry_chain tests/test_audit.py::test_pdf_decision_keys tests/test_audit.py::test_pdf_only_run_stays_draft tests/test_audit.py tests/test_golden.py tests/test_golden_gate.py::test_official_write_blocked_on_mismatch -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
  </verify>
  <done>Audit JSON shows PDF calibration/transform/draft evidence; PDF-only runs stay draft; golden gate still requires tabular.json (D-13, D-14, AUD-01).</done>
  <acceptance_criteria>
    - audit.py _geometry copies the named PDF keys including transform and raster_draft from the summary
    - _decision_key distinguishes pdf_calibration and pdf_geometry from areas:confirm
    - golden_gate.py is unmodified
    - this plan does not modify src/kcs_core/pdfimg.py
    - The automated pytest command exits 0
  </acceptance_criteria>
</task>

<task type="auto" tdd="true">
  <name>Lock D-16 host sequence and record the paired UAT check</name>
  <files>tests/test_audit.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/cad.py, tests/test_audit.py, .planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md</read_first>
  <behavior>
    - test_pdf_host_sequence_documents_work_copy: kcs_core.pdfimg.HOST_SEQUENCE is a non-empty tuple; joined lowercase text contains pdf or plot and contains work or run; it does not contain drawing/save of the recorded source path (D-16)
  </behavior>
  <action>
    Add tests/test_audit.py::test_pdf_host_sequence_documents_work_copy that imports HOST_SEQUENCE from kcs_core.pdfimg (created in 07-02, cad.py style; raster-draft keys land in 07-03). Assert it is a tuple of strings, mentions a plot or PDF export into a run/work path, and does not instruct the host to save over the recorded source DWG (D-16). Do not edit pdfimg.py in this plan (depends_on 07-03; this plan only reads HOST_SEQUENCE). Do not add requires_acad unit tests and do not commit plotted binaries. Do not invent section chainages, anchor distances, or expected square metres for BVHC dao dap dot 13.dwg — those are marked during UAT.
  </action>
  <verify>
    <automated>uv run pytest tests/test_audit.py::test_pdf_host_sequence_documents_work_copy -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line</fails_when>
    <human-check>
      D-16 paired exercise (end-of-phase UAT, not a unit fixture):
      1. Copy BVHC dao dap dot 13.dwg to a work path; open that copy via AutoCAD MCP; do not save the templates/ source in-place.
      2. Plot or export one or two confirmed cross-section pages to a new PDF under a KCS run directory.
      3. Render a PNG raster twin from that PDF with pymupdf (new file).
      4. Run kcs pdf pages, then region, then station, then calibration using real anchors on the plot, then path picks or raster drafts, then geometry approve with an explicit reviewer name.
      5. Compare existing-design (and other available kinds) to the already-confirmed DWG geometry for the same stations. Record honest coverage limits: this is not proof for arbitrary scans.
      6. Confirm the templates/ source DWG hash is unchanged.
    </human-check>
  </verify>
  <done>HOST_SEQUENCE documents the work-copy plot path; D-16 remains a named UAT checkpoint without invented measurements (D-16).</done>
  <acceptance_criteria>
    - test_pdf_host_sequence_documents_work_copy exists and the automated pytest command exits 0
    - This plan does not modify src/kcs_core/pdfimg.py
    - No new binary under tests/fixtures for the sample DWG plot
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| summaries/*.json → audit._geometry | Projection must not drop calibration evidence or invent it |
| PDF-only run → accepted audit.json | Golden/tabular gate must remain the acceptance condition |
| AutoCAD host → source DWG | D-16 must not QSAVE templates/ |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-02 | Tampering | audit._geometry omitting scales | high | mitigate | Explicit projection of anchors/s_h/s_v/tim/datum |
| T-07-03 | Tampering | D-16 source DWG | high | mitigate | HOST_SEQUENCE work-copy only; UAT checks templates/ hash |
| T-07-07 | Elevation of privilege | nested MCP | medium | mitigate | HOST_SEQUENCE is comments/constant; kcs_mcp still does not import AutoCAD MCP |
| T-07-06 | Repudiation | audit dropping raster_draft | high | mitigate | Named raster_draft key when present |
</threat_model>

<verification>
New audit tests plus tests/test_audit.py and tests/test_golden.py pass. D-16 is harvested as a human-check at end of phase. Full suite uv run pytest -q is the wave merge command.
</verification>

<success_criteria>
- PDF calibration evidence is visible in the audit geometry chain
- Two PDF gates classify with distinct keys
- PDF-only runs remain audit-DRAFT.json
- HOST_SEQUENCE is plot-to-work-copy, not source QSAVE
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-04-SUMMARY.md` when done
</output>

#### gsd-review-plan-07-05-PLAN.md
---
phase: 07-confirmed-pdf-image-ingest
plan: 05
type: execute
wave: 5
depends_on:
  - "07-04"
files_modified:
  - src/kcs_core/pdfimg.py
  - src/kcs_core/ops.py
  - tests/test_pdf_geometry.py
autonomous: true
gap_closure: true
requirements:
  - ING-05
estimate:
  tokens: 40000
  raw_tokens: 40000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines"
    - "User can register Antigravity-proposed raster point sequences as untrusted drafts; those drafts never authorize compute until geometry approval on the overlay"
    - "A PNG with registered draft line_ids becomes engineering entities through normalize_to_engineering / op_pdf_geometry_propose after geometry_token with a named reviewer, then compute_section_areas yields kinds (ING-05, D-10, D-13, D-14, D-15)"
    - "Two confirmed regions on one PDF page own disjoint path handles and both compute_section_areas (ING-05, D-07, D-09)"
    - statement: "ING-05 edge-probe row was unclassified; acceptance is CONTEXT D-01..D-16 plus ROADMAP criteria rather than a guessed extra classifier (ING-05)"
      verification: backstop
  artifacts:
    - path: src/kcs_core/pdfimg.py
      provides: "draft line_ids resolve as pick candidates; propose_paths ids namespaced by source and region"
    - path: src/kcs_core/ops.py
      provides: "op_pdf_geometry_propose calls render_overlay and lists the overlay PNG on the envelope"
    - path: tests/test_pdf_geometry.py
      provides: "test_raster_draft_geometry_approve_computes, test_same_page_regions_distinct_handles_compute"
  key_links:
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/pdfimg.py
      via: "register_raster_draft JSON is read by normalize_to_engineering as pick candidates, still units_confirmed false until geometry_token (D-10)"
      pattern: "_load_raster_draft"
    - from: src/kcs_core/ops.py
      to: src/kcs_core/pdfimg.py
      via: "op_pdf_geometry_propose calls render_overlay on the written summary picks (D-13)"
      pattern: "render_overlay"
    - from: src/kcs_core/pdfimg.py
      to: src/kcs_core/area.py
      via: "namespaced path ids so compute_section_areas does not see one handle on two confirmed summaries (D-09, D-07)"
      pattern: "propose_paths"
  prohibitions:
    - statement: "Unconfirmed or untrusted drafts MUST NOT produce paid m²"
      status: resolved
      verification: test
    - statement: "Source PDF or PNG bytes MUST NOT be rewritten"
      status: resolved
      verification: test
    - statement: "Pixels or PDF points MUST NOT be treated as metres"
      status: resolved
      verification: test
---

## Phase Goal

**As a** KCS nền-đường engineer, **I want to** ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, **so that** the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

## Artifacts this phase produces

- Private pick-candidate lookup in `src/kcs_core/pdfimg.py` used by `normalize_to_engineering` and `render_overlay`: vector `propose_paths` rows union registered raster-draft rows for the derived `section_id`
- Namespaced `propose_paths` id `{source_sha256[:8]}-p{page}-x{xmin}y{ymin}x{xmax}y{ymax}-d{idx}` with each rect coord `str(Decimal(str(v)))` (D-09, D-07)
- Draft entity handles `{section_id}:{line_id}` so two sections cannot share a host line_id in `compute_section_areas`
- `op_pdf_geometry_propose` calls `render_overlay` and returns the overlay PNG under `pdf/overlays/` via `require_run_artifact` (D-13)
- `tests/test_pdf_geometry.py::test_raster_draft_geometry_approve_computes`
- `tests/test_pdf_geometry.py::test_same_page_regions_distinct_handles_compute`
- `test_vector_ids_no_stroke_role` asserts unique, stable, and disjoint-across-rects ids (no dense per-clip index)

## assumption_delta_decision

`gsd_run query assumption-delta scan "7"` returned `detected: false`. Treat raster drafts as a **promote**, not a second confirm API: one pick row (`path_id` plus optional `points`) already used by vector ids, fragment lists, and D-11 edits. Draft `line_id` values enter that same map. Do not add `op_pdf_raster_approve` or a parallel MCP tool.

<objective>
Close the two ING-05 verification holes: feed registered raster-draft points into `normalize_to_engineering` / `op_pdf_geometry_propose` as confirmable picks gated on `geometry_token` (D-10, D-13, D-14), and namespace path ids by source and region so two regions on one page both compute (D-07, D-09).

Purpose: Image ingest and same-page multi-section sheets are named by the phase goal and failed truths 1 and 13. The vector-PDF one-region tracer already works; do not rebuild it.

Output: PNG draft → propose/approve with a named reviewer → overlay PNG → `compute_section_areas` kinds; two same-page regions with disjoint handles both compute. `test_raster_draft_not_compute` still refuses compute before the geometry token.
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/REQUIREMENTS.md
@.planning/STATE.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-VERIFICATION.md
@.planning/phases/07-confirmed-pdf-image-ingest/07-03-SUMMARY.md
@src/kcs_core/pdfimg.py
@src/kcs_core/ops.py
@src/kcs_core/area.py
@tests/test_pdf_geometry.py
@tests/test_pdf_volume.py
@tests/test_pdf_calibration.py

<interfaces>
From src/kcs_core/pdfimg.py:
- propose_paths(run_dir, source_path, page, rect) -> list[dict] with id, points, closed, color/fill/width/type evidence. Today id is only page plus drawing index, reset per clip.
- normalize_to_engineering(run_dir, source_path, page, rect, calibration, picks, station) looks up pick path_id (or path_id list for D-12) only in propose_paths. Sid is pdf-p{page}-{canonical_id}, assigned after the pick loop. Move sid derivation before the pick loop so drafts for that sid can join the candidate map.
- register_raster_draft(run_dir, section_id, drafts, proposer) writes pdf/drafts/{section_id}.json with trusted false and copies raster_draft provenance. It must stay a proposal: no token, no units_confirmed.
- _load_raster_draft(run_dir, section_id) already exists; reuse it.
- render_overlay(run_dir, source_path, page=0, region=None, calibration=None, picks=None) writes pdf/overlays/page-{page}-overlay.png. Prefer pick["points"] then candidate lookup. Add section_id so the file is pdf/overlays/{section_id}-overlay.png when known; otherwise page plus rect slug. require_run_artifact on the path.
- pick rows already carry path_id, role, confidence, points after normalize.

From src/kcs_core/ops.py:
- op_pdf_geometry_propose(run, source, page, rect, picks, section=None, station=None, edit=None) calls normalize_to_engineering then returns the proposal triple. It does not call render_overlay (edit path does). After normalize, call render_overlay with summary page, region, calibration, summary["picks"], section_id=sid. Put the overlay path on artifacts. Do not append a geometry token here (D-14).
- op_pdf_geometry_approve still requires a named reviewer (not the generic confirm_section identity), a matching pdf_calibration token, and blocked false (D-15, D-14).
- op_pdf_raster_draft and op_pdf_calibration_propose already persist drafts and calibration JSON. Reuse them in the tracer test. No new op or MCP tool.

From src/kcs_core/area.py:
- compute_section_areas refuses a source handle owned by two confirmed summaries. Do not change area.py. Fix the ids.

From tests/test_pdf_geometry.py:
- RECT, H_ANCHORS, V_ANCHORS, TIM, DATUM, DATUM_ELEV, RV, _png_bytes, _synthetic_pdf, _picks, _confirm_pdf_section, test_raster_draft_not_compute.
- _png_bytes is an 800x600 pixmap. Opened as an image document, page height is 450 pt. RECT ymax 520 does not fit. Use a region inside the PNG page (same band as test_pixels_not_metres: (60, 280, 260, 420)) with matching anchors and draft points so s_h and s_v are Decimal 0.1 and existing-design is 20 m².
- test_vector_ids_no_stroke_role currently expects dense page-plus-index ids. Update it in task 2, not by weakening uniqueness/stability/no-role assertions.
- Do not pytest.skip or delete test_raster_draft_not_compute.

From tests/test_pdf_calibration.py:
- RECT_B = (300, 380, 500, 520) for the second same-page region (D-07). The two-region compute test must draw a second existing/design/closure cluster inside RECT_B with a different station word (Km30+640), not the same canonical as region A (D-04 primary is a different gate).

Decimal: every scale and coordinate is Decimal(str(...)). Do not call the builtin round function. Do not treat page points as metres (D-05).
</interfaces>
</context>

<tasks>

<task type="tracer">
  <name>End-to-end raster-draft confirm and same-page two-region compute</name>
  <files>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, tests/test_pdf_geometry.py</files>
  <read_first>src/kcs_core/pdfimg.py, src/kcs_core/ops.py, src/kcs_core/area.py, tests/test_pdf_geometry.py, tests/test_pdf_volume.py, .planning/phases/07-confirmed-pdf-image-ingest/07-VERIFICATION.md, .planning/phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md</read_first>
  <action>
    Add two named tests in tests/test_pdf_geometry.py that fail on current code, then implement until they pass. Do not add a new MCP tool, CLI flag, or confirm API. Promote the existing pick row (path_id plus optional points) so raster drafts and vector ids share one lookup (D-10, assumption_delta promote).

    test_raster_draft_geometry_approve_computes (probe A / D-10 / D-13 / D-14 / D-15): start_run a PNG from _png_bytes; mark_region with a rectangle that fits the image page; derive_calibration with independent H/V anchors, tim, and datum_elev so s_h and s_v are Decimal 0.1 (D-05, D-06); persist that calibration through op_pdf_calibration_propose for section pdf-p0-30620 and approve it with reviewer RV via op_pdf_calibration_approve; register_raster_draft (or op_pdf_raster_draft) with proposer antigravity and four page-space polylines (existing, design, two closures) that normalize to the same 10 m by 2 m existing-design rectangle as tests/test_pdf_volume.py; assert raster_draft.trusted is False and compute_section_areas still raises AreaError; call op_pdf_geometry_propose with picks whose path_id values are those draft line_ids, role existing/design/closure, confidence high, and station Km30+620; assert envelope artifacts include an overlay PNG under the run that exists on disk (D-13); assert the summary units_confirmed is False and raster_draft.trusted stays False; op_pdf_geometry_approve with reviewer RV; compute_section_areas for pdf-p0-30620 returns existing-design total Decimal 20. Source PNG sha256 is unchanged. Do not import an OCR or vision library.

    test_same_page_regions_distinct_handles_compute (probe C / D-07 / D-09): one-page synthetic PDF with two non-overlapping clusters (RECT around Km30+620 and RECT_B around Km30+640), each with existing, design, and two closures analog to _synthetic_pdf. Mark both regions, derive_calibration per region (D-07), propose_paths per rect, confirm each through normalize_to_engineering plus calibration_token and geometry_token with RV (reuse _confirm_pdf_section shape with per-region rect/anchors/station). Assert the two summaries' entity handle sets are disjoint. compute_section_areas succeeds for both section ids and each existing-design total is Decimal 20. Do not change src/kcs_core/area.py.

    In pdfimg.py, derive section_id from the parsed station before resolving picks. Build one candidate map: propose_paths rows plus, when pdf/drafts/{sid}.json exists, each draft as points in declared page space keyed by the host line_id. Entity key written into roles/entities/closures for a draft is {sid}:{line_id}. Vector ids from propose_paths become {sha256_file(source)[:8]}-p{page}-x{xmin}y{ymin}x{xmax}y{ymax}-d{idx} with each rect number str(Decimal(str(v))) and idx dense over that clip only. Same source plus rect plus index is stable across propose_paths, normalize_to_engineering, and render_overlay. If a draft line_id equals a vector id, raise PdfImgError. Missing pick id still raises PdfImgError naming the id and page. Draft points outside the region fail closed like D-11 edits. Decimal(str) for every coordinate; no builtin rounding.

    register_raster_draft stays untrusted: trusted false, no approvals.json row, units_confirmed not set true.

    In op_pdf_geometry_propose (non-edit path), after normalize_to_engineering succeeds, call render_overlay with the summary's source, page, region rect, calibration, picks, and section_id. Include that overlay path in envelope artifacts. Keep propose/approve split. Reviewer checks stay in the approve ops.

    Discovery is Level 0: existing pymupdf, no new dependency.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py::test_raster_draft_geometry_approve_computes tests/test_pdf_geometry.py::test_same_page_regions_distinct_handles_compute tests/test_pdf_geometry.py::test_raster_draft_not_compute -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line, or "0 passed" in the summary line</fails_when>
  </verify>
  <done>PNG drafts become paid kinds only after geometry_token; two same-page regions both compute with disjoint handles (ING-05, D-10, D-09, D-13, D-07).</done>
  <acceptance_criteria>
    - tests/test_pdf_geometry.py defines test_raster_draft_geometry_approve_computes and test_same_page_regions_distinct_handles_compute
    - The automated pytest command exits 0 with those three node-ids passed
    - test_raster_draft_not_compute still asserts trusted is False, no pdf_ gate token, paused compute_areas, and AreaError from compute_section_areas
    - After geometry approve, compute_section_areas existing-design for the PNG section is Decimal 20
    - op_pdf_geometry_propose artifacts include a PNG under the run directory
    - Two confirmed same-page summaries have disjoint entity keys and both return existing-design Decimal 20
    - src/kcs_core/area.py is unmodified
    - No new FastMCP tool name and no new kcs pdf flag
  </acceptance_criteria>
</task>

<task type="auto">
  <name>Lock namespaced path ids and keep the existing geometry suite green</name>
  <files>tests/test_pdf_geometry.py</files>
  <read_first>tests/test_pdf_geometry.py, src/kcs_core/pdfimg.py, tests/test_pdf_volume.py</read_first>
  <action>
    Update test_vector_ids_no_stroke_role (D-09): keep assertions that ids are unique, stable across two propose_paths calls on the same rect, color/style survive as evidence, and no role is inferred from stroke. Stop expecting dense page-plus-index-only ids. Assert two different rects on page 0 produce disjoint id sets, and every id contains sha256_file(src)[:8] plus the page and the Decimal rect slug used by propose_paths.

    Re-run the existing geometry, volume, and golden tests so the vector tracer, fragment join (D-12), competing primary (D-04), overlay source-hash guard (D-13), unconfirmed pause, and 20 m² existing-design kinds still pass. Do not skip or delete tests. Do not change tests/test_golden.py.
  </action>
  <verify>
    <automated>uv run pytest tests/test_pdf_geometry.py tests/test_pdf_volume.py tests/test_golden.py -x</automated>
    <fails_when>non-zero exit, or failed in the pytest summary line, or "0 passed" in the summary line</fails_when>
  </verify>
  <done>Path ids are unique per source and region; existing ING-05 geometry and golden tests stay green (D-09, D-07).</done>
  <acceptance_criteria>
    - test_vector_ids_no_stroke_role passes without requiring page-plus-index-only ids
    - Two rects on one page yield disjoint propose_paths id sets
    - The automated pytest command exits 0
    - tests/test_golden.py is unmodified
  </acceptance_criteria>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| host raster points → pdfimg | Antigravity-proposed vertices cross into candidate lookup; they are untrusted until geometry_token |
| untrusted PDF/image bytes → pdfimg | Page operators and pixels still cannot be metres |
| op_pdf_geometry_propose → overlay file | Run-dir write; source bytes stay read-only |
| confirmed summaries → compute_section_areas | Duplicate handles would mix two stations' paid m² |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-07-01 | Tampering | register_raster_draft → normalize_to_engineering | high | mitigate | Drafts stay trusted false; units_confirmed stays false until geometry_token with a named reviewer; test_raster_draft_not_compute must remain green (D-10, D-14, D-15) |
| T-07-11 | Tampering | propose_paths ids / compute_section_areas | high | mitigate | Namespace ids by source sha256 prefix, page, and rect slug so two regions cannot share one handle and pay the wrong m² (D-09, D-07) |
| T-07-03 | Tampering | render_overlay | high | mitigate | Fresh open, never save the source; overlay path under the run via require_run_artifact; sha256 of the PNG/PDF source unchanged |
| T-07-04 | Tampering | overlay path | medium | mitigate | require_run_artifact is_relative_to(run_dir) on the overlay PNG (primary run-dir boundary) |
| T-07-13 | Tampering | op_pdf_geometry_propose overlay skip | high | mitigate | Propose calls render_overlay so the reviewer sees picked draft or vector points on the original image before approve (D-13) |
</threat_model>

<verification>
Task 1 node-ids plus test_raster_draft_not_compute exit 0. Task 2 full test_pdf_geometry.py, test_pdf_volume.py, and test_golden.py exit 0. Do not invent sample-DWG measurements. D-16 paired AutoCAD UAT stays human (07-USER-SETUP.md).
</verification>

<success_criteria>
- Failed truth 1 is observable: image sections confirm picked draft lines after scale/tim/datum tokens, and same-page vector regions both compute
- Failed truth 13 is observable: drafts remain untrusted until overlay geometry approval, then kinds exist
- Unconfirmed drafts still produce no paid m²
- Source PNG/PDF bytes unchanged
- area.py and golden fixtures unchanged
</success_criteria>

<output>
Create `.planning/phases/07-confirmed-pdf-image-ingest/07-05-SUMMARY.md` when done
</output>

## Review Instructions

**Verify against source — do not review the plan text in isolation.** The plans reference real files, tests, and commits in this repo.
1. Open the referenced files and check each claim against the actual code.
2. For every strength or concern, cite concrete `path/to/file:line` evidence plus the mechanism.
3. When a plan asserts a mechanism works (a guard, a token gate, a test that exercises a path), trace whether it actually does what is claimed — do not take the plan's word for it.
4. If you cannot read the repo (no file access), say so and downgrade that finding to an open question rather than asserting it.

Findings citing `file:line` evidence are weighted far more heavily than impressionistic ones; a review that only restates the plan's own claims has low value.

Note: this phase is already implemented (plans 07-01..07-05 executed; see git log). Review the implemented code against the plans' must_haves, prohibitions, and threat-model mitigations, plus the phase goal.

Analyze each plan and provide:

1. **Summary** — One-paragraph assessment
2. **Strengths** — What's well-designed (bullet points)
3. **Concerns** — Potential issues, gaps, risks (bullet points with severity: HIGH/MEDIUM/LOW)
4. **Suggestions** — Specific improvements (bullet points)
5. **Risk Assessment** — Overall risk level (LOW/MEDIUM/HIGH) with justification

Focus on:
- Missing edge cases or error handling
- Whether confirm/token gates (calibration_token, geometry_token, named reviewer) are actually enforced in code
- Whether unconfirmed pixels/drafts can produce paid m² (they must not)
- Scope creep or over-engineering
- Security considerations (source bytes read-only, Decimal not float, no builtin round)
- Whether the plans actually achieve the phase goals

Output your review in markdown format.

[2m2026-09-06T03:21:21.945752Z[0m [31mERROR[0m [2mrmcp::transport::worker[0m[2m:[0m worker quit with fatal: Transport channel closed, when UnexpectedServerResponse("HTTP 401: {\n  \"error\": {\n    \"message\": \"Could not parse your authentication token. Please try signing in again.\",\n    \"type\": null,\n    \"code\": \"unauthorized_unknown\",\n    \"param\": null\n  },\n  \"status\": 401\n}")
[2m2026-09-06T03:21:22.236668Z[0m [31mERROR[0m [2mrmcp::transport::worker[0m[2m:[0m worker quit with fatal: Transport channel closed, when UnexpectedServerResponse("HTTP 401: {\n  \"error\": {\n    \"message\": \"Could not parse your authentication token. Please try signing in again.\",\n    \"type\": null,\n    \"code\": \"unauthorized_unknown\",\n    \"param\": null\n  },\n  \"status\": 401\n}")
[2m2026-09-06T03:21:36.005926Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:36.084928Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:36.325662Z[0m [31mERROR[0m [2mrmcp::transport::worker[0m[2m:[0m worker quit with fatal: Transport channel closed, when UnexpectedServerResponse("HTTP 401: {\n  \"error\": {\n    \"message\": \"Could not parse your authentication token. Please try signing in again.\",\n    \"type\": null,\n    \"code\": \"unauthorized_unknown\",\n    \"param\": null\n  },\n  \"status\": 401\n}")
[1mhook:[0m [2mSessionStart[0m
[2m2026-09-06T03:21:36.651589Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:36.657402Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[1mhook:[0m [2mSessionStart[0m Completed
[2m2026-09-06T03:21:37.203871Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:37.204078Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:37.204447Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:37.749492Z[0m [31mERROR[0m [2mcodex_api::endpoint::responses_websocket[0m[2m:[0m failed to connect to websocket: HTTP error: 401 Unauthorized, url: wss://chatgpt.com/backend-api/codex/responses
[2m2026-09-06T03:21:37.751701Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:37.751929Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:37.752079Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:38.202680Z[0m [31mERROR[0m [2mcodex_api::endpoint::responses_websocket[0m[2m:[0m failed to connect to websocket: HTTP error: 401 Unauthorized, url: wss://chatgpt.com/backend-api/codex/responses
[1m[31mERROR:[0m[0m Your access token could not be refreshed. Please log out and sign in again.
[1m[31mERROR:[0m[0m Your access token could not be refreshed. Please log out and sign in again.
[2m2026-09-06T03:21:38.213754Z[0m [31mERROR[0m [2mcodex_login::auth::manager[0m[2m:[0m Failed to refresh token: Your access token could not be refreshed. Please log out and sign in again.


---

## Consensus Summary

The only selectable non-self reviewer lane (codex) was invoked but failed authentication
before producing any review content — the Codex CLI could not refresh its OpenAI access
token (`invalid_refresh_token`, HTTP 401). No grounded review was obtained, so no
cross-AI consensus can be assessed for this phase. The stub above preserves the
diagnostics verbatim and is not a review verdict.

Gemini, Qwen, Cursor and CodeRabbit binaries are not installed; the claude lane is
skipped for independence (this session runs inside Claude Code); the opencode and
antigravity lanes require jq, which is not installed. To obtain the cross-AI review,
run `codex login` (and install jq to unlock the remaining lanes), then re-run
`/gsd-review 07`. This gate is advisory and does not block phase execution.
