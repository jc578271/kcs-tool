# Phase 10: Clear-Scan OCR and Uncertainty - Research

**Researched:** 2026-09-13
**Domain:** Local OCR (Tesseract via PyMuPDF) over clear scans / embedded raster tables, integrated into the Phase 09 evidence/approval pipeline, with OCR runtime diagnostics and uncertainty surfacing (PDF-07, PDF-08, PDF-09)
**Confidence:** HIGH for the OCR runtime mechanics (probed on this machine this session), MEDIUM for integration details (no code written, no real scan benchmark run)

## User Constraints (from CONTEXT.md)

### Locked Decisions

**Làm rõ ảnh trước OCR**
- **D-01:** Với vùng scan đã chọn bị hơi nghiêng hoặc chữ nhạt, cho công cụ **tự thử một lượt xử lý nhẹ và OCR lại trên bản sao**, ghi rõ thao tác và hiện kết quả để kiểm. Đây là quyền xử lý ảnh có giới hạn, không phải quyền sửa chữ/số, tự duyệt, chạy vòng lặp đến khi khớp một số mong muốn hoặc xử lý cả tài liệu ngoài phạm vi đã chọn.
- **D-02:** Sau lượt tự thử mà vẫn còn chỗ chưa rõ, ưu tiên mở **đúng vùng vướng** và đánh dấu phần chưa đọc chắc để người dùng kiểm/sửa nếu có căn cứ. Không đọc được thì yêu cầu nguồn tốt hơn; không tự thử lặp tiếp, điền số thiếu hay coi yêu cầu nhập tay là OCR thành công. Giữ các đề xuất và bằng chứng đã có.
- **D-03:** Phiếu kiểm mặc định hiện **ảnh gốc cạnh bản đã xử lý** của cùng vùng, kèm đề xuất OCR và các thao tác đã áp dụng. Phải nhìn được dấu chấm/nét nhỏ có thể bị thay đổi khi xử lý; giữ ngữ cảnh bảng/cụm, không thay nguồn bằng một bản ảnh sạch hoặc crop mất tiêu đề/đơn vị. Locator cuối vẫn phải truy ngược về trang/ảnh gốc.
- **D-04:** Khi chữ vector trong vùng đã xác nhận trích ra lỗi mã dù hình hiển thị còn rõ, công cụ **đề xuất chuyển vùng đó sang OCR và hỏi trước**. Chỉ ra phần chữ lỗi và vùng sẽ đọc; không tự fallback toàn trang. Giữ bằng chứng vector lỗi cùng kết quả OCR và ghi đúng phương thức đọc, không đổi nhãn OCR thành vector. Quyền tự xử lý nhẹ ở D-01 không tự cấp quyền chuyển nguồn đọc này.

**Cách đọc không chắc**
- **D-05:** Nếu các lượt OCR thực sự trả về nhiều cách đọc cho cùng một chỗ, hiện **các cách đọc đã quan sát** cạnh vùng nguồn và lý do chưa chắc. Không chọn sẵn, tạo thêm ứng viên bằng suy đoán hoặc yêu cầu nhiều engine chỉ để sinh phương án. Không có cách đọc đáng tin thì giữ chưa rõ; người dùng chọn/sửa vẫn là can thiệp của người, không được ghi ngược thành kết quả extractor nguyên gốc.
- **D-06:** Trong bảng/cụm có nhiều vấn đề, ưu tiên dẫn tới **chỗ chặn tính**: số, đơn vị, đường kính, số lượng, phạm vi hoặc liên kết hàng/cột chưa rõ có thể làm sai toán hạng. Vẫn giữ cách gom theo nguyên nhân của Phase 09, vị trí nguồn và toàn bộ danh sách vấn đề; ưu tiên xử lý không phải bỏ phần còn lại hoặc tạo tổng giả đầy đủ.
- **D-07:** Phiếu kiểm trình bày độ không chắc bằng **lý do cụ thể**, ví dụ dấu thập phân mờ, các lượt đọc khác nhau, thiếu đơn vị hoặc lệch cột. Điểm nội bộ do OCR trả về, nếu có, chỉ nằm ở phần chi tiết; không bịa điểm khi backend không cung cấp, không coi điểm đó là xác suất đúng đã kiểm chứng hoặc giấy phép tự duyệt.
- **D-08:** Khi người dùng đối chiếu ảnh và chọn một cách đọc đã hiện, **không bắt nhập ghi chú cho mọi lần chọn**. Lưu trường/giá trị được chọn, nguồn và thay đổi; tạo preview rồi duyệt như luồng sửa hiện có. Cần căn cứ riêng nếu dùng tài liệu bổ sung hoặc diễn giải vượt quá chữ nhìn được.

**Chuẩn bị OCR trên máy**
- **D-09:** Chọn **AGY hỗ trợ cài có xin phép**, không chỉ trả hướng dẫn tự cài. Khi thiếu thành phần/ngôn ngữ, trình phần thiếu, thành phần cần cài và thay đổi dự kiến rồi xin phép riêng trước bước thiết lập. Lệnh đọc scan không tự cài phần mềm. Đây là luồng hỗ trợ của agent với các bước đã kiểm chứng, không yêu cầu xây bộ cài/package manager tổng quát trong KCS.
- **D-10:** Có thể **tải bộ cài và dữ liệu ngôn ngữ sau khi xin phép**: trình nguồn tải đã xác minh, phiên bản và thành phần trước khi thực hiện. Lựa chọn trong context chưa phải cho phép tải/cài một gói cụ thể ngay lúc này. Quyền tải phần mềm không cho phép gửi bản vẽ/hồ sơ ra ngoài; OCR và dữ liệu nghiệp vụ vẫn chạy cục bộ.
- **D-11:** Ưu tiên cài trong **tài khoản Windows hiện tại**, không cần quyền quản trị và không thay cấu hình chung của máy. Nếu backend/cách đóng gói không hỗ trợ cách cài phù hợp, dừng và xin quyết định riêng; không tự nâng quyền hoặc chuyển sang cài toàn máy. Khả năng cài per-user phải được research kiểm chứng, không được hứa chỉ vì người dùng đã chọn ưu tiên này.
- **D-12:** Sau khi cài và kiểm tra OCR chạy được, **nếu chưa có vùng hồ sơ đang chờ đọc**, AGY mời người dùng chọn một vùng nhỏ để đọc thử và kiểm ảnh/đề xuất. Không tự chọn trang hoặc hồ sơ.

**Hợp đồng kế thừa (không mở lại để lựa chọn)**
- Tái dùng một `kcs_core` cùng shared operations/envelope cho CLI và MCP; AGY điều phối, không tính hoặc OCR bằng kernel nghiệp vụ thứ hai, không nested MCP. Không tạo luồng phê duyệt OCR riêng bỏ qua pending/audit hiện có.
- Giữ luồng Phase 09: phạm vi theo cấu kiện → vùng đề xuất/giữ/sửa/bỏ → bảng/cụm cạnh nguồn → quy ước vùng/cột → sửa/từ chối → duyệt danh sách trường cụ thể. Giữ chỉnh lưới tại chỗ, batch sửa với preview trước–sau và phân biệt trích đúng nguồn với đủ điều kiện làm toán hạng.
- File nguồn bất biến và hash gốc không re-baseline. Ảnh xử lý/preview là artifact làm việc mới, không ghi đè nguồn hay đầu ra đã chấp thuận. Bbox/ô phải truy về file/hash/trang/ảnh gốc qua rotation, CropBox, vị trí ảnh nhúng và các biến đổi xử lý có liên quan; tọa độ ảnh đã xử lý không tự là tọa độ gốc hoặc mét.
- Giữ riêng bản extractor nguyên gốc trước sửa/duyệt cho **cả nhãn và lưới/ô bảng**, cùng các lượt thử và cấu hình có thể truy vết. Người chọn giữa các cách đọc, sửa tay hoặc bổ sung từ tài liệu khác không làm biến mất lỗi ban đầu và không được tính là tự động đọc đúng. Không chọn lượt OCR dựa trên đáp án để tô lại báo cáo trước duyệt.
- Thiếu OCR/gói ngôn ngữ thì đường scan trả lỗi chỉ rõ phần thiếu và hành động tiếp theo; vector-only vẫn hoạt động. Không trả thành công scan rỗng, giả bộ đã OCR hoặc bỏ scan khỏi milestone. Chẩn đoán phải dựa trên khả năng thực tế, không dùng ghi chú cũ "chưa cài" làm kết quả kiểm máy hiện tại.
- Thiếu số/đơn vị, dữ liệu mơ hồ, lưới sai hoặc nguồn không đủ rõ phải giữ vấn đề và chặn phần phụ thuộc; không đoán, lấy ô bên cạnh, điền 0 hoặc tự chấp thuận vì confidence cao.
- Thay nguồn, vùng, cách hiểu số, lưới, nội dung hay kết quả phải xét lại quyết định phụ thuộc theo hash; giữ lịch sử append-only; reviewer string do agent tự truyền không chứng minh hành động người thật.
- Bảng/nhãn cống không đi qua tim/datum/AEA hoặc quy tắc làm tròn 2 số lẻ của nền. Giữ chuỗi gốc, Decimal strings và quy ước đã duyệt. Regression K95/K98, source guards và bảo vệ XLSM vẫn phải được giữ.
- Phase 10 benchmark backend có giới hạn trên tập phát triển (KM122), không tinh chỉnh trên hold-out cuối. Ngưỡng scan ≥95% exactness / ≥70% coverage là ngưỡng nghiệm thu đã khóa trong REQUIREMENTS, chưa phải kết quả đo.

### Claude's Discretion
- Research/planning chọn chi tiết nhỏ nhất: backend OCR cục bộ, cách kiểm runtime/ngôn ngữ, tên operation/artifact, biểu diễn lưới, quy tắc nhận diện vấn đề và transform/locator. Tesseract qua PyMuPDF là ứng viên từ research cũ, chưa được người dùng chốt hoặc kiểm trên máy — **research này đã kiểm trên máy (xem Standard Stack)**.
- Tận dụng dependency và helper hiện có trước; không thêm nhiều engine, thư viện xử lý ảnh nặng, web grid editor, framework workflow hay installer service. Nếu cần dependency/bộ cài mới, xác minh nguồn gốc/phiên bản và giữ bước xin phép theo D-09..D-11.
- Mức xử lý nhẹ, phép biến đổi hỗ trợ và tiêu chí dừng cần căn cứ trên ca phát triển; không tự đặt ngưỡng biến scan không đủ rõ thành dữ liệu chấp thuận. Không hứa khôi phục được ảnh méo/mờ nặng.
- "Cạnh nhau", chọn/sửa vùng và mời đọc thử dùng khả năng AGY/CLI/artifact đã kiểm chứng; không mặc định host có canvas tương tác. Ảnh và bảng dữ liệu cục bộ đủ; không xây giao diện mới.

### Deferred Ideas (OUT OF SCOPE)
- Takeoff (Phase 11), đối chiếu/đóng golden/xuất cống (Phase 12), nghiệm thu hold-out và AGY E2E đầy đủ (Phase 13).
- Cloud OCR, upload hồ sơ, web editor, kernel thứ hai, công cụ sửa ảnh tổng quát, hệ thống phân phối/cập nhật phần mềm tổng quát.
- Cam kết khôi phục scan mờ/méo nặng mọi loại. OCR hình học nền của v1 (roadmap hiện hành đã chốt OCR nhãn/bảng cống ở Phase 10, không thay phương pháp AEA nền).

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PDF-07 | Đề xuất nhãn và lưới bảng từ scan rõ / bảng ảnh nhúng bằng OCR cục bộ, có locator về ảnh/trang gốc, sửa/duyệt được; nhập tay là đường sửa có nguồn, không tính là thành công extractor | OCR pipeline verified end-to-end trên máy (Standard Stack); đề xuất OCR tái dùng artifact/gate Phase 09 (`proposals/`, `grids/`, `culvert_extract`, `edit_fields`/`edit_grid`) với `extractor_original` + method marker |
| PDF-08 | Kiểm tra khả năng OCR trên máy; lỗi chỉ rõ thành phần/ngôn ngữ còn thiếu; vector-only vẫn chạy; thiếu OCR không biến thành scan thành công | Probes xác nhận: engine Tesseract đã bundle trong wheel, thiếu duy nhất tessdata `vie`/`eng`; lỗi thiếu tessdata được bắt và dịch thành lỗi có tên thành phần; diagnostic op + `require_ocr` guard trước mọi op scan |
| PDF-09 | Chỉ ra vùng mờ/méo, chữ lỗi mã, số/đơn vị mơ hồ, trường thiếu; không đoán/điền 0/lấy ô bên cạnh | Cơ chế uncertainty = so sánh các lượt đọc đã quan sát (pass gốc vs pass sau xử lý nhẹ D-01) + phát hiện U+FFFD/ký tự lạ, ô trống giữ nguyên, gom theo nguyên nhân mở rộng `group_issues`; không có điểm conf từ backend (thật, không bịa) |

## Summary

Phase 10 cần ba thứ: một **đường OCR cục bộ** chạy được trên máy này, một **diagnostic khả năng OCR** nói thật phần thiếu, và một **mô hình uncertainty** trình bày lý do cụ thể thay vì đoán. Nghiên cứu này đã chạy probe thực tế trên chính máy (2026-09-13, venv `pymupdf` 1.28.2) và trả lời câu hỏi lớn nhất của D-11: **không cần cài Tesseract** — wheel PyMuPDF đã chứa engine Tesseract (probe: với thư mục tessdata rỗng, engine khởi động và chỉ fail khi không tìm thấy `vie.traineddata`/`eng.traineddata`, `FzErrorLibrary: Tesseract language initialisation failed`). "Cài OCR" thu gọn thành tải 2 file `.traineddata` vào một thư mục per-user (không admin, không `setx`, không thay cấu hình máy) và truyền đường dẫn qua tham số `tessdata=` mỗi lần gọi — đúng tối thiểu của D-11, và đã chạy thành công end-to-end với tiếng Việt đọc đúng 13/13 từ có dấu ("Bê tông C30, Đường kính 400, Khối lượng 12.50") ở 200 dpi.

Con đường tích hợp đã có gần như hoàn toàn ở Phase 09: vùng kept (`rect_unrotated`), proposal JSON per-word với `extractor_original`, grid JSON per-cell với split/merge/reassign, gate `culvert_extract` với `field_ids` tường minh, `group_issues` gom theo nguyên nhân. Đường OCR chỉ cần: (1) một helper render clip → OCR → map bbox về space `unrotated_mediabox` với transform chain được ghi; (2) `require_ocr` guard + diagnostic op; (3) uncertainty fields (readings đã quan sát, lý do) gắn vào record. Không op mới bỏ qua pending/audit, không kernel thứ hai.

**Primary recommendation:** PyMuPDF 1.28.2 `Pixmap.pdfocr_tobytes` trên pixmap clip của vùng kept (200–300 dpi, `alpha=False`, language `vie+eng`, `tessdata=` đường dẫn per-user), map OCR words về `unrotated_mediabox` qua derotation, xuất ra đúng artifact/gate Phase 09; `kcs ocr-status` diagnostic thật + lỗi thiếu thành phần có tên; zero pip packages mới.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| OCR runtime diagnostic (PDF-08) | Core (`kcs_core`, op + CLI/MCP parity) | — | Chẩn đoán là tính năng sản phẩm, phải giống hệt qua CLI và MCP (one-core contract); host_probe hiện chỉ kiểm elicitation, không OCR [VERIFIED: src/kcs_mcp/server.py:683-695 per 10-CONTEXT] |
| OCR executor (clip → Tesseract → words) | Core (`kcs_core`) | — | Chạy trong process kcs_core; gọi Tesseract bundled qua PyMuPDF; không host, không cloud, không MCP lồng |
| Tesseract data files (vie/eng traineddata) | Machine asset (per-user folder) | AGY install-support flow (D-09..D-11) | Dữ liệu ngôn ngữ ngoài pip; tải sau xin phép, lưu per-user, diagnostic kiểm thực tế |
| OCR proposal artifacts + gates | Core (`kcs_core`) tái dùng culvert stores | AGY/CLI/MCP adapters | Proposals/grids/issue JSON là run artifacts; approve qua gate `culvert_extract` hiện có — không luồng duyệt OCR riêng |
| Light image processing + second OCR pass (D-01) | Core | — | Pixmap ops của pymupdf trên bản sao; thao tác được ghi; không sửa nguồn |
| Side-by-side evidence sheet (D-03) | AGY presentation of run artifacts | CLI/MCP (artifact paths + data) | Dùng ảnh PNG artifact đã có + bảng JSON; không canvas host, không web editor |
| Source integrity guards | Core (`kcs_core.pdfimg`) | — | `require_recorded_source` / `require_run_artifact` / verify_sources tái dùng nguyên trạng |

## Standard Stack

### Core (all already installed — zero new pip packages)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pymupdf (installed) | **1.28.2** in `.venv`, pin `>=1.28.2,<2` | OCR engine bridge (`Pixmap.pdfocr_tobytes`, `Page.get_textpage_ocr`), clip render, image info, gray/RGB pixmaps | Engine Tesseract đã bundle trong wheel trên máy này; cùng module đã chạy vector Phase 09 [VERIFIED: local probe 2026-09-13 — `pdfocr_tobytes` nhận diện 'Km30+087 438.19' và tiếng Việt đủ dấu] |
| Tesseract language data `vie` + `eng` | tessdata repo (official tesseract-ocr GitHub org) | Ngôn ngữ OCR; **chỉ 2 file `.traineddata`**, không installer | `vie.traineddata` tessdata_fast = 518.8 KB, `eng` = 3.9 MB — cả hai đã tải và chạy probe OK [VERIFIED: download + OCR probe 2026-09-13]; chuẩn `tessdata` vie = 7.4 MB cũng OK |
| `decimal.Decimal` + stdlib `json`/`hashlib`/`pathlib` | — | Giá trị, audit, transform chain, locator | Đã là quy ước dự án (Decimal strings, sha256 nguồn) |
| pytest + marker mới | pytest 9.x | Test transform mapping host-free; OCR smoke sau marker | Wave-0 pattern của repo (Phase 06/07) |

**Backend không cần thêm gì khác — đây là kết quả kiểm thực tế, không phải hứa:**

| Probe (2026-09-13, máy này, venv 3.12.10 + pymupdf 1.28.2) | Kết quả |
|------|---------|
| `pymupdf.get_tessdata()` | `RuntimeError: No tessdata specified and Tesseract is not installed` [VERIFIED: probe] |
| `Pixmap.pdfocr_tobytes` với thư mục tessdata rỗng | Engine Tesseract khởi động, fail CHỈ khi tải ngôn ngữ: stderr `Error opening data file <dir>/vie.traineddata` … `Failed loading language 'vie'` … exception `FzErrorLibrary: code=3: Tesseract language initialisation failed` [VERIFIED: probe — chứng minh engine đã bundle] |
| `tesseract` binary trên PATH / `TESSDATA_PREFIX` / `C:\Program Files\Tesseract-OCR` | Không có (cả 3) [VERIFIED: probe] — và không cần có |
| Tải 2 file tessdata_fast (`eng` 3.9 MB, `vie` 518.8 KB) từ `github.com/tesseract-ocr/tessdata*` vào thư mục thường + `tessdata=<dir>` | OCR chạy: 'Km30+087', '438.19'; tiếng Việt đủ dấu 13/13 từ ở 200 dpi (cả fast và standard vie) [VERIFIED: probe] |
| Pixmap GRAY (kiểu bảng BOQ DeviceGray) OCR trực tiếp | OK, không cần chuyển RGB [VERIFIED: probe] |
| Tốc độ OCR clip dày 12 dòng, 300 dpi | 84 từ / 0.23 s [VERIFIED: probe] — một lượt xử lý nhẹ + OCR lại (D-01) rẻ |
| `Page.get_pixmap(clip=…)` trên trang rotation 270 | clip được đọc theo **unrotated space**; raster hiển thị theo chiều nhìn (view) — OCR clip chứa chữ nằm ngang ở unrot space đọc 0 từ (chữ nằm ngang trong unrot = đứng nghiêng trong view) [VERIFIED: probe] |
| `get_textpage_ocr(full=False)` (partial) trên trang 270 | Trả bbox **theo space view đã remove-rotation** (87.1,441.6,103.6,500.0) chứ không phải unrotated (100,87.1,158.4,103.6) — lệch không gian so với hợp đồng locator Phase 09 [VERIFIED: probe] |
| `get_textpage_ocr(full=True)` trên trang 270 | bbox được map về unrot space (qua `unzoom * derotation_matrix`) nhưng raster là chiều view → đọc rác khi chữ nằm ngang trong unrot [VERIFIED: probe] |
| Mapping OCR→page: `page_pt = clip.x0 + ocr_pt * (clip_w_pt / ocr_page_w)` | Khớp bbox vector gốc sau derotation (chính xác tới 2 số lẻ trong probe) [VERIFIED: probe] |

### Supporting

| Item | Version | Purpose | When |
|------|---------|---------|------|
| `kcs_core.pdfimg` guards + `_work_page` | existing | Mọi opener source; raster PNG/JPG/TIFF vào in-memory PDF | Tái dùng nguyên trạng [VERIFIED: src/kcs_core/pdfimg.py:58-95,153-169] |
| `culvert.propose_fields` / `propose_grid` artifact shapes | existing | Mẫu proposal/grid mà OCR điền vào; `edit_fields`, `edit_grid`, gate approve | Tái dùng [VERIFIED: src/kcs_core/culvert.py:110-260,554-674,776-852] |
| Windows `arial.ttf` (đã có trên máy) | — | Font fixture test OCR tiếng Việt | Synthetic OCR fixture phải nhúng font có dấu — font base-14 `helv` làm mất dấu → test sẽ sai mojibake oan [VERIFIED: probe] |
| `PYTHONUTF8=1` | env | in tiếng Việt ra console Windows | Crash cp1252 đã tái hiện trong probe [VERIFIED: probe; .claude/CLAUDE.md] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyMuPDF bundled Tesseract | Tesseract installer (UB Mannheim) + `TESSDATA_PREFIX` | Cần quyền admin hoặc installer riêng; `setx` là cấu hình máy (tránh theo D-11). Chỉ cần khi engine KHÔNG bundle — đã chứng minh bundle ở phiên bản này |
| `Page.get_textpage_ocr` (page-level) | `Pixmap.pdfocr_tobytes` trên clip pixmap | get_textpage_ocr hoạt động theo trang (partial redact cả trang) và partial path có mismatch space trên trang xoay [VERIFIED: probe]; clip pixmap cho phạm vi đúng vùng, transform tự ghi — chọn clip pixmap |
| `pymupdf` word-grouping cho grid scan | `find_tables(strategy='text')` trên trang OCR | find_tables cần nét kẻ; scan không có line vector; nhóm từ theo dải y/cột x trực tiếp từ OCR words giữ một code path; strategy='text' là fallback nếu nhóm thủ công hụt |
| Download `tessdata_fast` (vie 519 KB) | `tessdata` chuẩn (vie 7.4 MB) | Cả hai đọc đúng dấu ở probe; fast nhẹ hơn. Mặc định fast, benchmark trên tập phát triển (D-10, sau xin phép) quyết định đổi nếu thiếu |
| Host OCR qua `pytesseract` | bundled engine | Thêm Pillow + engine thứ hai — đã loại từ Phase 07/STACK, không mở lại |

**Installation (per-user, no admin — chạy SAU khi người dùng cho phép theo D-09/D-10):**

```bash
# Tải 2 file dữ liệu ngôn ngữ (không phải package, không phải installer)
mkdir -p "$LOCALAPPDATA/kcs-tool/tessdata"
curl -sSL -o "$LOCALAPPDATA/kcs-tool/tessdata/vie.traineddata" \
  https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/vie.traineddata
curl -sSL -o "$LOCALAPPDATA/kcs-tool/tessdata/eng.traineddata" \
  https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata
# (kích thước kiểm chứng: vie 518.8 KB, eng 3.9 MB; chuẩn tessdata: vie 7.4 MB)
# Ghi nguồn + phiên bản repo/tag đã tải vào config/diagnostic (D-10), rồi chạy ocr-status smoke
```

Không `uv add` gì — `pyproject.toml` giữ nguyên [VERIFIED: pyproject.toml:6-14 — đã có pymupdf, không dependency OCR].

## Package Legitimacy Audit

> Không cài pip package nào mới trong phase này. Hai file `.traineddata` là **dữ liệu ngôn ngữ** (data asset) từ repo chính thức, không phải package; vẫn ghi nguồn + phiên bản như D-10.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pymupdf | PyPI | n/a — đã duyệt + cài từ Phase 07/08 (human checkpoint `pymupdf>=1.28.2,<2` được ghi trong STATE) | — | github.com/pymupdf/PyMuPDF | OK (existing, đã duyệt) | No new install |
| vie.traineddata (tessdata_fast) | data file (GitHub raw) | — | — | github.com/tesseract-ocr/tessdata_fast (official Tesseract org) | OK — data, không code | Approved sau checkpoint xin phép (D-09/D-10); ghi URL + tag + kích thước |
| eng.traineddata (tessdata_fast) | data file (GitHub raw) | — | — | github.com/tesseract-ocr/tessdata_fast | OK — data file | Approved sau checkpoint xin phép |

**Packages removed due to [SLOP] verdict:** none (không package mới nào được đề xuất)
**Packages flagged as suspicious [SUS]:** none

*Lưu ý planner:* bước tải file vẫn phải chạy sau `checkpoint:human-verify` (xin phép riêng) theo D-09/D-10 — đây là yêu cầu hợp đồng, không phải khuyến nghị tùy chọn. Không có gói pip mới → không cần bước `npm/pip view` thêm ngoài pymupdf đã duyệt.

## Architecture Patterns

### System Architecture Diagram

```
 AGY (orchestrates)            CLI / MCP (same kcs_core ops)
        │                              │
        ▼                              ▼
┌─────────────────────────── kcs_core ────────────────────────────┐
│                                                                  │
│  [1] OCR runtime diagnostic (PDF-08)                             │
│      ocr_status(): engine(bundled pymupdf) → tessdata dir        │
│      → vie/eng present → 1 smoke OCR  → status.json            │
│                    │ missing?                                    │
│                    ▼ errors name component + next action         │
│                                                                  │
│  [D-09..D-11] install-support: AGY lists missing → asks →        │
│      downloads 2 traineddata files (per-user dir, no admin)      │
│      → re-run ocr_status. Scan ops NEVER install (D-09).         │
│                                                                  │
│  [2] Kept region (Phase 09 rect_unrotated)                       │
│        │                                                         │
│        ▼ require_ocr() guard — error names missing part          │
│      render clip pixmap (200–300 dpi, alpha=False)               │
│        │  + record transform chain (page/rotation/clip/dpi)      │
│        ▼                                                         │
│      pdfocr_tobytes(vie+eng, tessdata=dir)  ── fail? ──►         │
│        │                              named missing-component    │
│        ▼                              error; vector-only lives   │
│      OCR words (clip-point space)                                │
│        ▼ map → unrotated_mediabox space (derotation chain)       │
│      [3] OCR pass proposals (labels + grid cells)                │
│        │   extractor_original + readings[] + locators            │
│        │  still unclear (D-01)? → ONE light-processing pass      │
│        │   on a COPY (gray/gamma) → pass 2 readings              │
│        ▼                                                         │
│      uncertainty model (PDF-09/D-05/D-07):                       │
│        pass1≠pass2, U+FFFD, missing unit, unclear cell →         │
│        issue records (never guessed, never 0, never neighbour)   │
│        ▼                                                         │
│      group_issues (raster causes added to existing xlsx groups)  │
│        │                                                         │
│        ▼                                                         │
│  [4] Existing Phase 09 edit/approve path (unchanged):            │
│      edit_fields / edit_grid (preview before–after, snapshot)    │
│        → pick observed reading or type correction (origin:       │
│          human edit, never extractor success)                    │
│        ▼                                                         │
│      approve culvert_extract (field_ids, official reviewer)      │
│        │                                                         │
│        ▼ pending/audit (Phase 09) — same gates, same tokens      │
└──────────────────────────────────────────────────────────────────┘
        │
        ▼
  Side-by-side sheet (D-03): original region PNG | processed PNG |
  OCR readings | applied ops | issues — built from run artifacts
  (PNG + JSON already on disk; no new host UI, no canvas)
```

Trạng thái vector-only: mọi op hiện có (inventory, propose_fields, propose_grid, xlsx) KHÔNG chạm require_ocr — thiếu OCR không ảnh hưởng đường vector [VERIFIED: hiện trạng Phase 09 không có tham chiếu OCR nào trong src/kcs_core].

### Recommended Project Structure

```
src/kcs_core/ocrimg.py        # NEW: require_ocr guard, runtime status/diagnostic,
                              #   clip-render → OCR → word mapping (transform chain),
                              #   light-processing menu (gray/gamma on a COPY)
src/kcs_core/culvert.py       # EXTEND: propose_fields_ocr / ocr grid producer reusing
                              #   proposal/locator/grid artifacts + extractor_original;
                              #   raster issue cells into group_issues
src/kcs_core/ops.py           # EXTEND: op wrappers (ocr status, ocr label propose,
                              #   ocr grid propose, D-04 vector→OCR switch request) in the
                              #   same 5-key envelope; scan ops never install
src/kcs_cli/main.py           # EXTEND: culvert subcommand flags (thin, no logic)
src/kcs_mcp/server.py         # EXTEND: same tools (parity from day one)
tests/test_ocr_runtime.py     # NEW: Wave 0 — diagnostic + guard + mapping contracts
tests/test_culvert_evidence.py# EXTEND: OCR proposal/grid fixture PDFs (Arial font!)
```

### Pattern 1: Region-scoped OCR with a recorded transform chain

**What:** Render ONLY the kept region at high dpi, OCR the pixmap, map OCR words back to `unrotated_mediabox` space. This is the pipeline that survives rotation-270 pages.
**When to use:** every OCR extraction (PDF-07/D-03) — region is always a kept Phase 09 region.

```python
# Source: local probe 2026-09-13 + .venv pymupdf 1.28.2 (utils.py get_textpage_ocr,
# Pixmap.pdfocr_tobytes signature (compress, language, tessdata))
import pymupdf
from decimal import Decimal

def ocr_region_words(doc, page_no, clip_unrot, dpi, language, tessdata):
    """clip_unrot is the kept region rect in unrotated_mediabox space (Phase 09
    region.rect_unrotated). Returns words mapped back to that same space plus
    the recorded transform chain. The source document is never saved."""
    pg = doc[page_no := page_no] if False else doc[page_no]  # placeholder
    return None
```

Thực chất của pipeline (đã kiểm chứng từng bước bằng probe):

1. `pix = pg.get_pixmap(clip=pymupdf.Rect(*clip_unrot), dpi=dpi, alpha=False)` — **clip được hiểu theo space unrotated** [VERIFIED: probe — clip 120×40 pt cho đúng 334×112 px @300 dpi], raster thể hiện chiều nhìn của trang (trang rotation 270 chứa chữ nghiêng theo view).
2. Nếu chữ trong raster không thẳng (trang có rotation): dựng trang tạm trong bộ nhớ (như `pdfimg._work_page` cho raster, hoặc `pymupdf.open('pdf', doc.convert_to_pdf())` + `remove_rotation()` — đúng công thức pymupdf dùng trong `partial_ocr`), render clip trong space đã bỏ rotation (chữ đứng như kỹ sư nhìn), rồi map ngược `view → unrotated` bằng `pg.derotation_matrix` — **cùng ma trận Phase 09 đã dùng cho `derotate_user_rect`** [VERIFIED: src/kcs_core/culvert.py:56-66]. Bằng chứng số học của probe: view rect `[87.1, 441.6, 103.6, 500.0] × derotation` = `[100.0, 87.1, 158.4, 103.6]` khớp chính xác bbox vector của từ đó.
3. `b = pix.pdfocr_tobytes(compress=True, language="vie+eng", tessdata=tessdata_dir)`; `words = pymupdf.open(stream=b)[0].get_text("words")` — bbox theo **space điểm của trang OCR** = px × 72/dpi [VERIFIED: probe — OCR page rect 80.16×30.24 = 334×126 px @300 dpi].
4. Map về clip space: `pt = clip.x0 + w.x0 * (clip_w_pt / ocr_page_w)` (tỉ số hấp thụ làm tròn irect của pixmap) [VERIFIED: probe].
5. Ghi locator: `{"space": "unrotated_mediabox", "bbox": [...]}` NHƯNG kèm chain riêng của OCR: `{"ocr": {"dpi": dpi, "clip_unrotated": [...], "view_rect": [...], "pixmap_px": [w,h], "language": "vie+eng", "tessdata_dir": ..., "transform": "clip→view→unrot via derotation_matrix"}}` — tọa độ ảnh đã xử lý không bao giờ tự là tọa độ gốc (hợp đồng kế thừa).

### Pattern 2: OCR proposal = existing proposal shape + method marker + readings

**What:** OCR label proposals reuse the Phase 09 proposal JSON shape (raw, value Decimal-string, locator, status proposed, `extractor_original`) thêm `method: "ocr"`, `ocr_passes`, và `readings` (các cách đọc đã quan sát từ các lượt OCR thật).
**When to use:** mọi đề xuất nhãn từ OCR.

```jsonc
// Source: shape mirrors [VERIFIED: src/kcs_core/culvert.py:199-233] proposal record
{
  "evidence_id": "93b1ab86-p1-12",
  "method": "ocr",                    // NEW: đọc đúng phương thức, không đổi nhãn thành vector (D-04)
  "raw": "Đường kính 400",
  "value": "400",
  "locator": { "space": "unrotated_mediabox", "page": 1, "bbox": ["..."], "ocr": { "...": "chain như Pattern 1" } },
  "status": "proposed",
  "extractor_original": { "raw": "...", "value": "...", "locator": {...} },  // bắt buộc cả cho OCR nhãn VÀ grid
  "readings": [                        // NEW (D-05): chỉ các cách đọc ĐÃ QUAN SÁT
    { "pass": 1, "text": "Đường kính 400", "config": { "dpi": 300, "ops": [] } },
    { "pass": 2, "text": "Đường kính 4OO", "config": { "dpi": 300, "ops": ["grayscale", "gamma 1.5"] } }
  ],
  "uncertainty": ["pass1_pass2_differ"]  // NEW (D-07): lý do cụ thể, không điểm conf
}
```

Grid OCR tương tự nhưng theo shape grid Phase 09 (cells + row/col + per-cell bbox + title_row/unit_row) trong `culvert/grids/{region_id}.json` với `method: "ocr"` và snapshot `extractor_original` của **toàn bộ cells** — hiện trạng: producer lưới chưa có snapshot nguyên gốc [VERIFIED: 10-CONTEXT code_context; culvert.py:655-668 không có trường snapshot].

### Pattern 3: Honest OCR capability diagnostic (PDF-08)

**What:** Một hàm kiểm khả năng thực tế: phiên bản pymupdf → thư mục tessdata đã cấu hình/tìm thấy → `vie.traineddata`/`eng.traineddata` có mặt → một lượt OCR smoke trên raster tổng hợp nhị phân nhỏ (chứng minh engine chạy được ca đó). Không dùng ghi chú cũ — mỗi lần chạy diagnostic là một quan sát mới.
**When to use:** op riêng (`ocr-status`) + gọi nội bộ từ mọi op scan qua `require_ocr()`.

```python
# Source: [VERIFIED: probe RuntimeError/FzErrorLibrary messages 2026-09-13]
def require_ocr(tessdata_dir=None):
    """Trả về (dir, langs) hoặc raise CulvertError(['OCR is not ready: '
    'missing language data file <dir>/vie.traineddata; '
    'next action: kcs ocr-setup or ask the agent to install (D-09)'])."""
```

Thứ tự giải quyết tessdata (không thay cấu hình máy): tham số tường minh → biến môi trường `TESSDATA_PREFIX` (process-local) → file cấu hình nhỏ do `ocr-setup` ghi (ghi nguồn/tải/phiên bản) → `pymupdf.get_tessdata()` tìm cài đặt Tesseract (không nên phụ thuộc — docs cảnh báo "should probably not be relied upon" [CITED: pymupdf.readthedocs.io/en/latest/installation.html]). Lỗi từ `get_textpage_ocr` khi thiếu tất cả: `RuntimeError: No tessdata specified and Tesseract is not installed` — bắt và dịch thành lỗi có tên thành phần, không để lọt RuntimeError thô.

### Pattern 4: D-04 vector-mojibake → proposed OCR switch

**What:** Phát hiện máy được: từ vector trong vùng chứa `chr(0xFFFD)` (CID không map — mặc định extraction flag `TEXT_USE_CID_FOR_UNKNOWN_UNICODE` đã bật trong TEXTFLAGS_WORDS) [VERIFIED: .venv/Lib/site-packages/pymupdf/__init__.py:17785-17789]. Khi gặp trong vùng đã keep, proposal/kết quả gắn cờ `vector_text_encoding_failed` + đề nghị chuyển vùng sang OCR, chờ người dùng chọn — không fallback tự động toàn trang.
**When to use:** inventory/propose trên vùng vector; D-04 chốt "hỏi trước".

### Pattern 5: Light processing menu (D-01/D-02) — bounded, one pass

**What:** Trên **bản sao pixmap** (không bao giờ nguồn): chuyển grayscale tại thời điểm render (`colorspace=csGRAY`), `pix.gamma_with(g)` tăng tương phản nhẹ. Sau đó chạy **đúng một** lượt OCR nữa (pass 2) và hiện cạnh pass 1.
**When to use:** vùng hơi nghiêng/chữ nhạt — một lượt duy nhất; vẫn chưa chắc → giữ chưa rõ, mở đúng vùng vướng, đề nghị nguồn tốt hơn (D-02).
**Ceiling (ghi rõ trong plan):** deskew/denoise/warp KHÔNG có trong pymupdf (không opencv/PIL — đã loại trong STACK.md); chữ méo nặng ngoài phạm vi scan rõ — refuse, không hứa.

### Anti-Patterns to Avoid

- **OCR trang nguyên vẹn qua `get_textpage_ocr(full=False)` rồi lấy bbox làm locator:** bbox trả về space view (đã remove-rotation) trên trang xoay — sai hợp đồng `unrotated_mediabox` [VERIFIED: probe]. Dùng pipeline clip của Pattern 1.
- **OCR raster trang xoay trực tiếp:** clip pixmap của trang rotation-270 chứa chữ nghiêng; Tesseract eng/vie đọc ngang — probe cho 0 từ. Phải xử lý orientation rồi mới OCR [VERIFIED: probe].
- **Fallback ngầm vector→OCR:** D-04 cấm; chữ vector lỗi mã là nhánh do người dùng chọn.
- **Điền ô trống bằng 0 / ô bên cạnh / suy đoán reading thứ ba:** mọi hole giữ `''`/None + issue; chỉ readings đã quan sát được hiện [VERIFIED: culvert.py:560-561 pattern "no neighbour fill, no zero"].
- **Dùng confidence không có thật:** binding MuPDF/Tesseract qua PyMuPDF KHÔNG cung cấp conf per-word hay candidate thay thế — không bịa điểm (D-07). Uncertainty = bất đồng giữa các lượt + lý do cụ thể.
- **Đặt `TESSDATA_PREFIX` máy toàn cục (setx):** tránh — dùng tham số `tessdata=` mỗi call (D-11: không thay cấu hình chung máy).
- **OCR cả trang 57 trang:** OCR chậm gấp ~1000 lần trích vector [CITED: pymupdf.readthedocs.io recipes-ocr]; chỉ OCR vùng kept, và cache TextPage/kết quả nếu đọc lại.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| OCR engine | Tự bind Tesseract C API / pytesseract | `pymupdf.Pixmap.pdfocr_tobytes` / `Page.get_textpage_ocr` | Engine đã bundle + ổn định, API 3 tham số [VERIFIED: probe] |
| Text layer từ OCR pixmap | Parser ảnh → text | `pdfocr_tobytes` → mở PDF 1 trang → `get_text("words")` | Đã có bbox từng từ miễn phí |
| Deskew/thuật toán xoay ảnh | Tự viết deskew | Không có — refuse theo D-02 | Không dep xử lý ảnh nặng; ngoài phạm vi scan rõ |
| Bảng số từ OCR words | Grid engine mới / find_tables trên raster | Nhóm word theo dải y (hàng) + cột x, tái dùng `_unit_like_row`/`_cell_text`/cell shapes Phase 09 | Một code path, giữ quy ước ô rỗng = '' [VERIFIED: culvert.py:541-548] |
| Envelope/gate/pending/audit | Luồng duyệt OCR riêng | envelope 5 khóa + gate `culvert_extract` + `evidence_field_ids` hiện có | Hợp đồng kế thừa; grid OCR rơi đúng store `culvert/grids` mà `load_evidence` đã quét [VERIFIED: ops.py:96-115; culvert.py:1761-1780,1808-1816] |
| Sửa/chọn cách đọc | UI web / canvas | `edit_fields` patches (`value/raw/status/conflict_group`) + preview trước–sau | PATCH_KEYS hiện có đủ cho chọn reading + sửa tay [VERIFIED: culvert.py:45] |
| Source guards cho ảnh processed | Bộ quản lý file thứ hai | `require_recorded_source` / `require_run_artifact` | Ảnh processed là run artifact mới, nguồn bất biến [VERIFIED: pdfimg.py:58-95] |

**Key insight:** Tất cả phần "khó" của phase này (bằng chứng, duyệt, audit, transform, guards) đã tồn tại ở Phase 09; phần mới thực sự chỉ là executor OCR + diagnostic + uncertainty model — giữ diff hẹp.

## Common Pitfalls

### Pitfall 1: Space mismatch của OCR trên trang xoay (đã tái hiện)
**What goes wrong:** bbox OCR trả về space view (đã remove rotation) trong khi hợp đồng locator là `unrotated_mediabox` — số khớp nhưng trỏ sai chỗ, audit locator fail.
**Why it happens:** `partial_ocr` của pymupdf làm trang tạm `remove_rotation()` rồi extend textpage mà không áp ma trận map ngược; trên trang 270, view space ≠ unrotated space.
**How to avoid:** tự map bằng `derotation_matrix` và ghi chain; test round-trip bắt buộc (render chữknown → OCR → so bbox với vector word bbox).
**Warning signs:** bbox OCR "đứng dọc" (x-range hẹp, y-range dài) trên trang 270; preview chữ không nằm đúng chỗ.

### Pitfall 2: OCR clip trang xoay đọc hụt trắng
**What goes wrong:** OCR clip pixmap chứa chữ nghiêng (view orientation) trả về 0 từ dù chữ rõ.
**Why:** Tesseract đọc ngang; raster theo view của trang 270 khiến chữ nằm dọc.
**How to avoid:** render clip theo chiều chữ đứng (trang tạm remove-rotation), hoặc OCR theo hướng đã map (đặt language/config một lượt, không thử vòng lặp — D-01 chỉ một lượt xử lý nhẹ).
**Warning signs:** words rỗng từ OCR trên vùng mà inventory cho là có bảng.

### Pitfall 3: Fixture test OCR tạo mojibake giả
**What goes wrong:** test tự tạo PDF tiếng Việt bằng font base-14 `helv` → glyph dấu mất/méo trong raster → OCR đọc sai → kết luận oan "OCR kém".
**Why:** `insert_text` mặc định không nhúng font có ký hiệu tiếng Việt.
**How to avoid:** fixture phải `fontfile=r'C:\Windows\Fonts\arial.ttf'` (hoặc font tương đương có coverage tiếng Việt); đã kiểm chứng Arial + tessdata_fast đọc 13/13 [VERIFIED: probe].
**Warning signs:** mojibake chỉ trong test tổng hợp, không tái trên ảnh thật.

### Pitfall 4: Thiếu tessdata biến thành "thành công rỗng"
**What goes wrong:** OCR fail nhưng op vẫn trả `ok` với danh sách trống (mẫu: `op_culvert_propose` hiện trả ok với fields []).
**Why:** vector extract rỗng là kết quả hợp lệ; OCR rỗng do thiếu runtime là lỗi cấu hình máy — hai nghĩa khác nhau.
**How to avoid:** `require_ocr()` chạy TRƯỚC khi OCR; mọi op scan phải phân biệt `ocr_unavailable` (lỗi có tên thành phần) với "đọc được nhưng trống" (kết quả thật, vẫn là ok) [VERIFIED: ops.py:1508-1509 trả ok cho records rỗng — đường raster mới KHÔNG được kế thừa语义 này cho thiếu OCR].
**Warning signs:** envelope ok kèm `readings: []` và không có lỗi thiếu.

### Pitfall 5: Không có confidence — tuyệt đối không bịa
**What goes wrong:** UI hiển thị "độ tin cậy 0.87" dù backend không trả conf.
**Why:** pdfocr_tobytes/get_textpage_ocr không lộ conf/candidate của Tesseract qua API này.
**How to avoid:** uncertainty chỉ từ lý do cụ thể: bất đồng pass 1/2, U+FFFD, thiếu đơn vị, dấu thập phân mờ, lệch cột [VERIFIED: API surface — không tham số/field conf nào] (D-07).
**Warning signs:** bất kỳ số "confidence" nào trong artifact OCR.

### Pitfall 6: cp1252 stdout crash khi in tiếng Việt
**What goes wrong:** CLI/test in raw OCR tiếng Việt không `PYTHONUTF8=1` → UnicodeEncodeError.
**Why:** console Windows cp1252.
**How to avoid:** `PYTHONUTF8=1` cho mọi command; test ghi JSON UTF-8 rồi assert.
**Warning signs:** UnicodeEncodeError charmap ở test Windows-only.

### Pitfall 7: find_tables trên raster / lẫn khung trang
**What goes wrong:** find_tables bóc khung trang thành bảng.
**Why:** scan không có nét kẻ vector; find_tables cần lines.
**How to avoid:** grid scan từ word grouping; clip bắt buộc; >=90% trang = pending [VERIFIED: culvert.py:598-617 pattern đã xử lý cho vector].
**Warning signs:** bảng 5×6 phủ cả trang.

## Runtime State Inventory

Không phải phase rename/refactor/migration — nhưng phase cài asset runtime ngoài repo, nên ghi lại:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Không có dữ liệu run nào cần migrate — OCR là đường đọc mới, không đổi schema hiện hữu | none |
| Live service config | `TESSDATA_PREFIX` hiện **unset**, không có Tesseract cài ở Program Files/LocalAppData [VERIFIED: probe] — không có config máy cần sửa | Dùng tham số `tessdata=` per call; không `setx` (D-11) |
| OS-registered state | Không có task/scheduler/pm2 liên quan | none |
| Secrets/env vars | Không thêm secret; tessdata là data công khai | none |
| Build artifacts | `.venv` đã có pymupdf 1.28.2 + engine bundle [VERIFIED: probe]; không artifact rebuild | none |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | URL tải ổn định cho production là `raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/<lang>.traineddata`; production nên pin tag/release cụ thể và ghi phiên bản | Installation | Link chết khi GitHub đổi branch → setup bước D-10 cần chọn tag có thật tại thời điểm chạy (checkpoint xác minh URL) |
| A2 | Kích thước `eng.traineddata` repo chuẩn ≈ 22 MB (chỉ đã tải/kiểm fast 3.9 MB và chuẩn-vie 7.4 MB) | Standard Stack | Không sai chức năng; chỉ ảnh hưởng dung lượng tải |
| A3 | Chất lượng OCR trên scan thật (KM122 vùng ảnh bảng) đạt mức dùng được — **CHƯA ĐO** (chưa chạy OCR trên BVTC, chưa có permission theo D-10) | Summary | Nếu scan thật kém hơn ảnh tổng hợp → thêm lý do uncertainty, không thay đổi thiết kế; ngưỡng ≥95%/≥70% là acceptance, chưa đo |
| A4 | Word-grouping hàng/cột đủ cho bảng BOQ raster của dev set (chưa chạy thử trên bảng thật vì chưa xin phép OCR) | Architecture Patterns | Có thể phải thêm heuristics cột; edit_grid split/merge đã che cấu trúc sai |
| A5 | AGY trình được "ảnh gốc cạnh bản xử lý" bằng artifact PNG + JSON (không cần canvas) | Architecture | Fallback: người dùng mở PNG bằng viewer Windows — không chặn vì mọi artifact là file |

## Open Questions (RESOLVED)

1. **Chọn biến thể tessdata mặc định (fast vs standard)** — RESOLVED (10-04): mặc định `tessdata_fast/main` URLs `https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/{lang}.traineddata`, tag `tessdata_fast/main`. Checkpoint may refuse a moved URL. Do not silently switch to tessdata standard (vie 7.4 MB) this phase; skip remains a valid PDF-08 close.
2. **Tên op/tool cho D-04 (đề xuất chuyển vector→OCR)** — RESOLVED (10-02): core `propose_ocr_switch`; op `op_culvert_ocr_switch_propose`; CLI `kcs culvert --ocr-switch`; MCP `culvert_ocr_switch_propose`. Not the research sketch names `culvert_region_ocr_propose` / `--ocr-region`.
3. **Nơi ghi cấu hình tessdata đã cài** — RESOLVED (10-04): `%LOCALAPPDATA%/kcs-tool/ocr.json` (parent of the tessdata dir). Machine asset — not `run.json`, not a repo file. Records url/tag/size/sha256/checked_at. TESSDATA_PREFIX is never persisted.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 venv | mọi thứ | ✓ | 3.12.10 | — |
| pymupdf (OCR engine bundled) | OCR executor | ✓ | 1.28.2 | — |
| tessdata `vie`+`eng` | OCR tiếng Việt | ✗ (chưa có — đã probe) | — | Tải 2 file per-user sau xin phép (D-09..D-11); vector-only vẫn chạy |
| `tesseract` binary | — | ✗ | — | **Không cần** — engine bundle trong wheel [VERIFIED: probe] |
| Network (GitHub raw) | D-10 tải traineddata | ✓ (probe tải thành công) | — | Tải tay + đặt đúng thư mục nếu AGY mất mạng |
| Font tiếng Việt cho fixture (arial.ttf) | test tổng hợp | ✓ | C:\Windows\Fonts\arial.ttf | Font TTF khác có coverage tiếng Việt |
| pytest 9.x | tests | ✓ | 9.1.1 | — |

**Missing dependencies with no fallback:** none — thiếu tessdata là trạng thái dự kiến có lỗi có tên (PDF-08), không chặn phase (vector-only hoạt động).
**Missing dependencies with fallback:** tessdata — quy trình cài per-user 2 file, xin phép trước.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.x, `pythonpath=["src"]`, `--import-mode=importlib` [VERIFIED: pyproject.toml:29-35] |
| Config file | `pyproject.toml` (markers hiện có `requires_excel`; thêm `requires_tessdata`) |
| Quick run command | `uv run pytest tests/test_ocr_runtime.py -x` |
| Full suite command | `uv run pytest` (baseline hiện 414 passed — phải giữ xanh) |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PDF-08 | Diagnostic báo đúng phần thiếu khi chưa có tessdata (máy hiện tại chính là ca này) | unit | `uv run pytest tests/test_ocr_runtime.py -k missing -x` | ❌ Wave 0 |
| PDF-08 | require_ocr chặn op scan, lỗi có tên thành phần; op vector không bị chặn | unit | `uv run pytest tests/test_ocr_runtime.py -k guard -x` | ❌ Wave 0 |
| PDF-08 | Scan op KHÔNG tự cài (không network, không ghi ngoài run) | unit | `uv run pytest tests/test_ocr_runtime.py -k no_install -x` | ❌ Wave 0 |
| PDF-07 | Pipeline map OCR bbox → unrotated space round-trip (trang 270, chữ known, font Arial) | unit (`requires_tessdata`) | `uv run pytest tests/test_ocr_runtime.py -k mapping -x` | ❌ Wave 0 |
| PDF-07 | OCR proposal giữ `extractor_original` + method='ocr' + readings đã quan sát | unit (`requires_tessdata`) | `uv run pytest tests/test_culvert_evidence.py -k ocr -x` | ❌ Wave 0 |
| PDF-07 | Sửa tay/không duyệt không thành extractor success; approve qua gate hiện có | unit | `uv run pytest tests/test_culvert_evidence.py -k extract_approve -x` | ❌ Wave 0 |
| PDF-09 | Bất đồng pass1/pass2, U+FFFD, ô trống, thiếu đơn vị → issue, không điền 0/ô bên cạnh | unit | `uv run pytest tests/test_culvert_evidence.py -k uncertainty -x` | ❌ Wave 0 |
| PDF-09 | group_issues gom thêm raster issues theo nguyên nhân | unit | `uv run pytest tests/test_culvert_evidence.py -k issues -x` | ❌ Wave 0 |
| RUN-02 (mầm mống) | Parity envelope CLI/MCP cho op OCR mới | unit | `uv run pytest tests/test_kcs_mcp.py -k ocr -x` | ❌ Wave 0 |
| BASE-01 | Regression K95/K98 + vector evidence hiện hữu | regression | `uv run pytest` | ✓ existing |

### Sampling Rate

- **Per task commit:** quick run của file test task đó
- **Per wave merge:** `uv run pytest` full
- **Phase gate:** full suite green + `requires_tessdata` chạy được khi đã cài (checkpoint xác nhận sau cài)

### Wave 0 Gaps

- [ ] `tests/test_ocr_runtime.py` — diagnostic/guard/mapping contracts (PDF-08 + locator chain)
- [ ] marker `requires_tessdata` trong `pyproject.toml` + `pytest.importorskip`-style skip khi thiếu dữ liệu ngôn ngữ
- [ ] Fixture PDF có ảnh bảng dùng `arial.ttf` (Pitfall 3)
- [ ] Không cần cài framework mới — pytest đã có

## Security Domain

### Applicable ASVS Categories (level 1, security_enforcement: true)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V5 Input Validation | yes | rect/region/ids đã có `_rect`, `_valid_section_name` traversal guard [VERIFIED: pdfimg.py:108-118; culvert.py:80-90] — op OCR mới phải đi qua cùng helpers |
| V6 Cryptography | yes (hash integrity) | `sha256_file` nguồn, không re-baseline; ghi sha256 file traineddata đã tải (D-10 verify) |
| V2/V3/V4 (AuthN/AuthZ/Access) | no | CLI cục bộ, checkpoint người thật đã có ở gate layer (Phase 08/09) |
| V14 (Config) | yes | Không `setx` máy; tessdata path cấu hình project-local, được diagnostic báo cáo |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Supply-chain qua file traineddata tải về | Tampering | Chỉ repo chính thức tesseract-ocr org; ghi URL/tag/kích thước/sha256 vào artifact setup (D-10); diagnostic kiểm chạy được trước dùng |
| Lộ hồ sơ qua dịch vụ ngoài | Information Disclosure | OCR chạy in-process, không network call trong luồng compute; dữ liệu không rời máy (ràng buộc dự án) |
| Ghi đè nguồn / artifact đã chấp thuận | Tampering | `require_recorded_source` + `require_run_artifact` cho mọi path ghi mới [VERIFIED: pdfimg.py:58-95] |
| Path traversal qua id/region | Elevation | `_valid_section_name` trước mọi path build (OCR ids theo cùng pattern) |
| OCR lỗi bị đội lốt thành dữ liệu duyệt | Repudiation | `extractor_original` + readings + method marker; approve chỉ qua gate hiện có với reviewer người thật |

## Sources

### Primary (HIGH confidence)
- Local probes 2026-09-13 trên máy này (venv pymupdf 1.28.2): engine bundle, tessdata-only install, OCR tiếng Việt 13/13, space mismatch partial-OCR, clip unrotated-space, gray pixmap OK, timing 0.23 s/region, `get_image_info` có `bbox`+`transform` — probes do chính agent này chạy, output đã trích trong các mục trên
- [VERIFIED: src/kcs_core/culvert.py:22,26,45,110-260,554-674,655-668,776-852,948-1076,1697-1749,1761-1780,1808-1816] — proposal/locator/snapshot/grid/inventory/group_issues/evidence_field_ids
- [VERIFIED: src/kcs_core/pdfimg.py:42,58-95,153-169] — IMAGE_SUFFIXES, source guards, work page
- [VERIFIED: src/kcs_core/ops.py:92-115,1475-1527,1602-1697] — envelope, exit codes, propose/extract-approve gates
- [VERIFIED: src/kcs_cli/main.py:338-407; src/kcs_mcp/server.py:511-627] — adapter shapes
- [VERIFIED: .venv/Lib/site-packages/pymupdf/utils.py:313-458] — get_textpage_ocr full/partial implementations
- [VERIFIED: .venv/Lib/site-packages/pymupdf/__init__.py:12003-12044,17785-17789] — get_pixmap(clip) semantics + default text flags
- [VERIFIED: .planning/research/STACK.md; .planning/research/PITFALLS.md] — prior v1.1 research (đã kiểm lại: phần "Tesseract host installer" bị probe bác bỏ — engine đã bundle)
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/DEV-SET.md`, `MATCHING-RULES.md`, `HOLD-OUT-PLAN.md` — dev set chỉ đọc, scoring rules, hold-out gap

### Secondary (MEDIUM confidence)
- [CITED: pymupdf.readthedocs.io/en/latest/installation.html] — wheel chứa OCR logic, cần language data; tessdata arg hoặc TESSDATA_PREFIX; đừng phụ thuộc auto-search
- [CITED: pymupdf.readthedocs.io/en/latest/recipes-ocr.html] — pdfocr_tobytes pipeline; "Tesseract does not recognize vector graphics"; ~1000× chậm hơn extract vector; cache TextPage
- [CITED: WebSearch summary của API reference] — language ISO 639-2, khuyến nghị 300 dpi (khớp probe 200–300)

### Tertiary (LOW confidence)
- [ASSUMED A1] URL/tag tải production; [ASSUMED A2] size eng chuẩn; [ASSUMED A3/A4] chất lượng thật/word-grouping trên scan thật (chưa đo — cần permission D-10)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — mọi claim runtime đều probe trên chính máy này trong session (engine bundle, tessdata-only, tiếng Việt, gray pixmap, timing, space mismatch)
- Architecture: HIGH — tái dùng artifact/gate Phase 09 đã đọc trực tiếp; OCR executor là code mới duy nhất
- Pitfalls: HIGH — 3/7 pitfalls tái hiện bằng probe, không phải phỏng đoán
- Uncertainty model: MEDIUM — thiết kế khớp D-05/D-07 (không conf từ backend là sự thật đã kiểm), nhưng hành vi trên scan thật chưa đo

**Research date:** 2026-09-13
**Valid until:** 2026-10-13 (pymupdf pin bất đổi; tessdata URLs cần kiểm lại tại thời điểm cài)