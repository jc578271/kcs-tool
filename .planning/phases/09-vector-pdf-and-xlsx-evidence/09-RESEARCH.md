# Phase 9: Vector PDF and XLSX Evidence - Research

**Researched:** 2026-09-09
**Domain:** Sourced evidence extraction from the KM122+000 vector PDF + culvert XLSX workbooks (page inventory, region/label/grid proposals, Excel cell evidence, edit/reject/approve with content-hash tokens) in `kcs_core`
**Confidence:** HIGH for codebase contracts and live-file probes (probed this session); MEDIUM for extractor design choices; LOW for anything touching unmeasured extractor accuracy

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions (from 09-CONTEXT.md `## Implementation Decisions` — copied verbatim, Vietnamese preserved)

**Chọn trang và cấu kiện**
- **D-01:** Công cụ đề xuất tập trang/sheet thuộc KM122+000 dựa trên nhãn đọc được, kèm vị trí nhãn làm căn cứ. Hiện riêng trang/sheet nghi thuộc công trình khác và phần chưa rõ; người dùng kiểm rồi xác nhận. Không chọn sẵn trang 1–20, không lấy tên file làm danh tính đã duyệt, không tự loại dấu hiệu mâu thuẫn khỏi inventory.
- **D-02:** Tổ chức phiếu kiểm theo cấu kiện: gom nguồn PDF và Excel liên quan đến thân cống, đầu cống, gia cố, lớp lót, mối nối… cạnh nhau. Mỗi mục vẫn giữ file/trang/sheet/vùng và có nhóm chưa phân loại. Gom để kiểm không phải gộp số, cộng các nguồn lặp hoặc giải mâu thuẫn.
- **D-03:** Trên trang đã chọn, công cụ/AGY đề xuất khung vùng nhãn/bảng và hiện lại trên trang gốc để người dùng giữ, sửa hoặc bỏ trước khi trích chi tiết. Vùng chưa rõ phải chờ; không mặc định cả trang hoặc khung tên là bảng khối lượng. Đây là hỗ trợ đề xuất vùng bằng chứng cống, không thay lựa chọn khoanh vùng mặt cắt nền ở Phase 07 và không chứng minh AGY có canvas tương tác.
- **D-04:** Xác nhận tập trang/sheet/vùng lần lượt theo cấu kiện, sau đó đọc tiếp phần đã chốt. Luôn giữ danh sách phạm vi còn chờ, chưa phân loại hoặc bị loại kèm căn cứ. Hoàn tất một cấu kiện không làm toàn bộ cống thành hoàn tất và không được bỏ các phần bắt buộc để tạo cảm giác đủ phạm vi.

**Xem và sửa bằng chứng**
- **D-05:** Với bảng, hiện cả lưới đề xuất cạnh vùng nguồn, giữ tiêu đề và đơn vị; đánh dấu ô đang kiểm cùng các ô có vấn đề. Cho mở chi tiết từng ô để thấy chuỗi gốc, số chuẩn hóa, địa chỉ nguồn và trạng thái. Liên kết hàng–cột–tiêu đề–cấu kiện–đơn vị phải kiểm được, không chỉ hiển thị một danh sách số rời.
- **D-06:** Nếu lưới bị lệch hàng/cột hoặc hiểu sai ô gộp, ưu tiên chỉnh lưới đề xuất đang có. Người dùng chỉ rõ hàng/cột cần tách, gộp hoặc gán lại; AGY đề xuất bản sửa và hiện lại cạnh nguồn. Giữ chuỗi và locator gốc, không sửa workbook/PDF nguồn, không tự kéo số bên cạnh sang lấp chỗ trống. Khoanh lại/trích lại không phải cách sửa duy nhất.
- **D-07:** Với kích thước, ký hiệu thép và ghi chú trên hình vẽ, kiểm theo cụm chi tiết: hiện cả vùng đã chọn, đánh dấu nhãn bằng mã và đặt danh sách đề xuất bên cạnh. Giữ đủ đường kích thước/ghi chú để biết mỗi số thuộc phần nào; không chỉ đưa crop sát chữ làm mất ngữ cảnh.
- **D-08:** Với XLSX, dùng bản trích ô có ngữ cảnh: các hàng/cột liên quan, địa chỉ ô, tiêu đề, đơn vị, giá trị, công thức và cached value. Ghi rõ đây là bản trích dữ liệu, không phải ảnh chụp giao diện Excel; giữ vị trí nguồn để mở kiểm khi cần. Không yêu cầu tính năng chụp ảnh Excel hay khởi động Excel mỗi lượt kiểm ở Phase 09.

**Ô Excel có vấn đề**
- **D-09:** Ô công thức thiếu cached value giữ trạng thái thiếu, hiện công thức và địa chỉ. Cách bổ sung được chọn là người dùng cung cấp số từ PDF/ô/tài liệu xác định được rồi kiểm và duyệt bản sửa. Ghi riêng đây là bổ sung của người, giữ sự thiếu cache ban đầu; không đổi nhãn thành cache gốc hoặc kết quả extractor. Không xây luồng tự tính lại bằng Excel cho lựa chọn này; tài liệu bổ sung cũng phải có danh tính/hash/locator theo hợp đồng nguồn.
- **D-10:** Khi kiểm ô công thức, mặc định hiện công thức, cache và các ô toán hạng trực tiếp trong workbook với địa chỉ/đơn vị. Tham chiếu không đọc được hoặc liên kết ngoài phải hiện là chưa kiểm; không tự mở file ngoài, cập nhật liên kết hay tự tính lại công thức. Hiển thị căn cứ không biến Phase 09 thành một Excel calculation engine.
- **D-11:** Xác nhận vai trò số theo vùng bảng/cột: BVTC, bóc tách hoặc đặt hàng là các vai trò đề xuất dựa trên tiêu đề/căn cứ để người dùng xác nhận. Không gán toàn workbook là số chuẩn theo tên `_Chuan.xlsx`, và không áp một vai trò mặc định che vùng/cột khác nghĩa. Chỗ chưa rõ giữ chờ.
- **D-12:** Gom việc cần xử lý theo nguyên nhân, ví dụ nhiều ô cùng thiếu một workbook liên kết. Hiện một việc cùng đầy đủ các ô/cấu kiện bị ảnh hưởng; mỗi ô vẫn giữ vấn đề và locator riêng. Bổ sung một căn cứ không tự duyệt mọi ô trong nhóm; không che lỗi bằng một thông báo tổng quát không có địa chỉ.

**Duyệt số và đơn vị**
- **D-13:** Trước khi duyệt số, hiện và xác nhận bảng quy ước theo vùng/cột: mm/m, dấu thập phân/phân nhóm, ký hiệu đường kính, trường số đếm; kèm ví dụ chuỗi gốc → cách hiểu. Ngoại lệ phải tách riêng để xác nhận, không áp một đơn vị cho mọi cột. Xác nhận quy ước không tự duyệt giá trị. Đọc số trong bảng không cần tim/cao độ; nếu thực sự đo hình học từ trang thì vẫn cần xác nhận tỷ lệ phù hợp.
- **D-14:** Duyệt giá trị theo bảng hoặc cụm chi tiết, với danh sách trường cụ thể và nội dung hiện rõ. Cho bỏ chọn trường chưa rõ; các trường đó vẫn hiện là chưa duyệt/có vấn đề và chặn các bước phụ thuộc, không bị duyệt ngầm cùng nhóm. Một lượt duyệt không bao trùm trường phát sinh sau hoặc nội dung ngoài danh sách đã trình.
- **D-15:** Cho người dùng nêu nhiều sửa trong một lượt, trong cùng bảng/cụm, định danh bằng mã trường/ô. Kiểm từng mục rồi tạo preview trước–sau để có quyết định riêng; mục không xác định được phải được nêu rõ, không đoán vị trí hoặc áp sang trường tương tự ngoài danh sách. Giữ nguồn gốc, lịch sử và danh sách phần cần duyệt lại; sửa không đồng nghĩa chấp thuận.
- **D-16:** Phân biệt xác nhận **đã trích đúng từng nguồn** với xác nhận **đủ điều kiện làm toán hạng**. Khi PDF/Excel có mâu thuẫn cho cùng nội dung/phạm vi, có thể ghi nhận đã đọc đúng từng phía nhưng các trường đang mâu thuẫn chưa được làm toán hạng đã duyệt. Giữ cả hai số, vai trò và locator cùng vấn đề để kỹ sư xử lý ở bước đối chiếu; không chọn bên thắng hoặc sửa cho khớp trong Phase 09.

**Hợp đồng kế thừa — không mở lại để lựa chọn**
- Một `kcs_core`, CLI/MCP cùng operation/envelope và checkpoint; AGY chỉ điều phối. Giữ proposal/preview và approval là thao tác riêng, không thêm một tool làm-tất-cả hoặc kernel cống trong host.
- Nguồn bất biến, hash gốc không được re-baseline; nguồn đổi/mất phải khóa theo hợp đồng nguồn. Đầu ra/preview mới nằm trong run hoặc bản sao mới, không ghi đè nguồn hay đầu ra đã chấp thuận. Không openpyxl save KCS XLSM, không tự cập nhật external links.
- Duyệt gắn đúng summary/canonical payload/hash đã trình, reviewer do người nhập, thời gian/driver/version và lịch sử append-only. Phân biệt effective/superseded/rejected/stale với lý do và nội dung bị thay. Tên reviewer, cờ hoặc token caller truyền không tự chứng minh hành động con người.
- Thay nguồn, tập trang/vùng, cấu kiện, lưới, toán hạng, đơn vị, quy tắc hoặc kết quả phải xét lại quyết định phụ thuộc. Hiện preview mới với phần đổi và danh sách cần duyệt lại; tái dùng phần không đổi còn hợp lệ, không xóa lịch sử. Từ chối mở bước hỏi cần sửa, không tự suy đoán sửa gì hoặc biến chạy lại thành đồng ý.
- Giữ riêng bản extractor nguyên gốc trước mọi sửa/duyệt để chấm điểm về sau; nhập tay không tính thành công tự động. Trường critical bao gồm số và ngữ nghĩa quyết định nó: đơn vị, cấu kiện, vai trò, ký hiệu, đường kính, số lượng/phạm vi. Locator phải đúng rotation/CropBox hoặc sheet/cell; một trang có text không chứng minh bảng ảnh đã đọc.
- Chuẩn bị tập phát triển, định nghĩa trường/đối sánh và kế hoạch hold-out ngay trong Phase 09 theo ROADMAP/REQUIREMENTS, nhưng không tự gán mẫu/đáp án đã duyệt. Thiếu hold-out độc lập vẫn `accuracy_not_demonstrated`; các ngưỡng nghiệm thu chưa phải kết quả đo. Bộ KM122 là nguồn phát triển, không là golden hoặc hold-out độc lập.
- Cống không dùng AEA/tim/datum/GoldenProfile nền để diễn giải bảng hay tính thể tích. Giữ Decimal strings và độ chính xác nguồn, không tự áp làm tròn 2 số lẻ cho cống. Không lấy số thiếu/chưa duyệt/lỗi làm 0. Regression K95/K98 và bảo vệ XLSM vẫn phải được giữ khi thực thi.

### Claude's Discretion (verbatim)
- Không có lựa chọn sản phẩm bổ sung được người dùng giao tùy ý. Research/planning chọn chi tiết tối thiểu phù hợp các quyết định trên: tên operation/artifact, schema/ID, bố cục preview cụ thể, biểu diễn lưới và cách theo dõi phụ thuộc.
- Tái sử dụng run/hash, Decimal serialization, shared ops/envelope, thumbnail/region và mẫu ledger theo nội dung. Không chốt tên module hoặc dùng nguyên `approvals.json` chỉ vì scout nêu ví dụ; phải tránh classifier/gate nền hiểu nhầm bằng chứng cống. Không cần framework workflow, web grid editor, formula evaluator tổng quát hoặc host screenshot/recalc pipeline không được chọn.
- Hiển thị "cạnh nguồn" là yêu cầu kiểm tra được trong luồng AGY/CLI và artifact cục bộ, không cho phép giả định host có canvas hay tạo web app. Chi tiết transform/rotation/CropBox và xử lý công thức không hỗ trợ là việc researcher kiểm trên nguồn/API thật, không tự đặt số mặc định để qua gate.
- **Điều phối research Phase 09:** người dùng yêu cầu "research bằng sonnet". Scout đã chạy lại bằng Sonnet; dùng Sonnet tường minh cho researcher Phase 09 tiếp theo.

### Deferred Ideas (OUT OF SCOPE)
- OCR scan/bảng ảnh (Phase 10), tính khối lượng cống (Phase 11), đối chiếu/đóng golden/xuất khối lượng-vật tư (Phase 12), hold-out đo nghiệm thu và AGY E2E đầy đủ (Phase 13). Phase 09 phải nhận diện và nêu vùng cần OCR, không báo bảng ảnh đã được đọc nhờ chữ vector của khung tên.
- Ảnh chụp Excel và tính lại công thức trên bản sao là các lựa chọn đã không được chọn.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-07 | Culvert run from PDF/XLSX with manifest + source hashes; records land in new copies/outputs; changed/missing source locks dependents, never re-baselines | `start_run`/`verify_sources` already accept pdf/xlsx/csv suffixes (`run.py:16-29`, `186-219`); `require_recorded_source` (`pdfimg.py:74-95`) is the opener guard. Reuse; no re-baseline path exists |
| PDF-02 | Page/region inventory distinguishing vector text, vector paths, embedded image tables, scan/no trustworthy text; text never reported as a read image table | `list_pages` counts words only (no classification) — gap. Live probes give classification inputs: 1-bit grayscale images with huge dims on ~27 pages (p10 image 4064x4229 while page words=265); `find_tables` unclipped detects page frames |
| PDF-03 | Confirm page/sheet set + project identity, chainage, components; foreign sheets/mixed drawings named, excluded from KM122+000 totals | Live: DG122 marks on p20, p42, p50–56 in the same PDF; `KL mối nối` sheet contains "Cống 2x2x2 Km122+000" leftovers. Scope proposal/confirm must be an op with an approval gate |
| PDF-04 | Dimension/rebar-mark/material-note proposals with raw string, normalized value, file/page/bbox locator correct under rotation/CropBox; unit/interpretation confirm before operand use | **Critical finding:** words + drawings are in UNROTATED space (y extent 1169 > page.rect 842); rendered pixmap is 1191x842. Region rects from the rendered view must be transformed via `rotation_matrix`/`derotation_matrix` before containment tests. Per-region convention table (D-13) is its own confirm step |
| PDF-05 | Vector table grid proposals keeping row–column–title–component–unit link + per-cell locator; misidentified title block / unclear structure waits for approval | `find_tables(clip=user_rect, strategy="lines")` + `Table.extract()` as PROPOSAL only; grid repair is an edit of the proposed grid (D-06) keeping raw strings + locators |
| ING-08 | Read culvert XLSX with value/formula/cached distinguished + file/sheet/cell; missing cache, formula error, unverified external ref become per-cell issues | `tabular._read_xlsx` dual-open pattern is the base but fails-all on errors — needs a per-cell variant. Live: `_Chuan` 220 formulas 0 missing; `(1).xlsx` 283 formulas 1 missing-cache (cached empty string `""`), 1 ArrayFormula (`=_xlfn.UNIQUE(G4:G49)`); `Don_dat_hang` 17 formulas ALL without cached value |
| PDF-06 | Confirm units + number interpretation per region (mm/m, decimal marker, diameter, counts); table numbers never forced through tim/elevation/AEA | D-13 convention table as a separate confirmed artifact per region/column with raw→interpretation examples; no `derive_calibration`/tim/datum on tables |
| MAP-05 | View source evidence beside each proposal, edit or reject field/grid/operand, then confirm specific content before approved use | Existing propose/approve machinery (envelope + `_proposal_triple` + content-hash token + append-only ledger) extends to new gates; per-cell/field detail view is the D-05 cell detail |
| MAP-06 | Re-approve dependents on source/page-set/operand/unit/rule/result change; old token never licenses new content; history append-only | Mechanism already exists: `token_valid` hash match (`profile.py:147-153`), proposal rewrite changes hash → prior token stale, `op_pending` reads gates. New gates must register in `audit._decision_key`/`_current_hashes` + `op_pending` |
</phase_requirements>

## Summary

Phase 09 turns the KM122+000 culvert sources into **sourced, human-decided evidence**: an immutable run over the 57-page BVTC PDF and three XLSX workbooks, a page/sheet inventory that separates vector text from vector paths from embedded image tables, confirmed scope per component (D-01..D-04), per-cell/per-field proposals with raw strings + normalized values + locators that survive the 270° page rotation (PDF-04/PDF-05), a per-cell XLSX read that distinguishes value/formula/cached and attaches issues instead of failing wholesale (ING-08, D-09..D-12), and content-hash approval tokens for both "extracted correctly" and "fit as operand" decisions (MAP-05/MAP-06, D-16).

The research probed the real sources this session. The single most consequential finding: **on every page of the BVTC PDF (rotation 270), `get_text("words")` and `get_drawings()` coordinates live in the UNROTATED mediabox space (842x1191) while the rendered pixmap and `page.rect` are 1191x842.** A region rect marked from the rendered view will never contain the right words unless the two spaces are reconciled with `page.rotation_matrix`/`derotation_matrix`. Second: the embedded subset fonts decode to **plausible-but-wrong Vietnamese** (`CèNG HéP KM122+000`, `B¶N DÉN 4M`, `§èT GI÷A`) and no flag combination (CID-for-unknown off, ActualText ignored) changes it — so raw-string preservation + human confirmation is the only safe number path, and "trustworthy text" classification cannot be keyed on U+FFFD. Third: the order workbook has **all 17 formulas without cached values** and the steel workbook has one cell whose cached result is the empty string (reads as `None` through `openpyxl data_only=True`; raw OOXML shows `<v/>`) — the exact ING-08 issue cases D-09/D-12 must handle.

No new packages. Everything needed exists in installed pymupdf 1.28.2 / openpyxl 3.1.5 plus the established `kcs_core` contracts (envelope, hash tokens, append-only ledger, fail-closed guards). The phase must also seed the evaluation prep (critical-field list, matching rules, development set, hold-out plan) as artifacts without assigning approved answers.

**Primary recommendation:** build a new `kcs_core/culvert.py` evidence layer + `op_culvert_*` shared ops (CLI + MCP wired in this phase), reusing run/hash/token/ledger/envelope contracts unchanged; classify pages from words+images+drawings counts; normalize all locators to one declared space (derotated page space recommended) with rotation metadata recorded; read XLSX with a per-cell issue model (dual-open, `Tokenizer` for direct operands, no recalculation, no external-link updates); register new gates in `approvals.json` with `_decision_key`/`_current_hashes`/`op_pending` extensions.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Immutable run + source hash/lock | Core (`run.py`) | CLI/MCP envelope | Already the ING-07 contract; PDF/XLSX suffixes registered |
| Page inventory classification (vector text / paths / image table / scan) | Core (`pdfimg` or new `culvert`) | AGY displays | pymupdf reads words/drawings/images in core; AGY only displays the artifact |
| Scope/page-set/component confirmation (D-01/D-03/D-04) | Core (op + approval gate) | AGY shows evidence, user decides | Decision is a checkpoint product, never a tool default |
| Region proposal + preview (D-03/D-07) | Core (`mark_region` pattern + work-copy overlay) | AGY/CLI present PNG + JSON | Artifact-based "beside source" is verifiable without a host canvas |
| Vector label/dimension/rebar proposals (PDF-04) | Core (pymupdf words/texttrace + Decimal) | AGY displays list beside region | Text extraction is headless; approval is separate |
| Vector grid proposals (PDF-05) | Core (`find_tables(clip=...)` + `extract()`) | User edits grid (D-06) | Library proposes; never truth |
| XLSX cell evidence value/formula/cached (ING-08) | Core (`tabular` dual-open pattern + `Tokenizer`) | AGY shows excerpt (D-08) | openpyxl read-only; never Excel COM in Phase 09 |
| Issue queues grouped by cause (D-12) | Core (artifact + op) | AGY renders list | One work item names all affected cells, each cell keeps its locator |
| Unit/number-convention confirmation (PDF-06/D-13) | Core (confirmed artifact + gate) | AGY shows table | Confirmation is its own checkpoint before value approvals |
| Approval/reject/re-approval mechanics (MAP-05/MAP-06) | Core (`summary_hash`, `token_valid`, `official_provenance`, append-only ledger, `op_pending`) | CLI/MCP thin wrappers | One-core contract; drivers never invent approval semantics |
| Host elicitation accept | MCP tool layer (Phase 13 follow-up) | — | Phase 08 recorded `human_evidence` default `agent_param`/`human_confirmed: false`; do not claim more |

## Standard Stack

### Core (all already installed and pinned — no new packages)

| Library | Version (verified in `.venv` this session) | Purpose | Why Standard |
|---------|---------|---------|--------------|
| CPython | 3.12.10 (pin `>=3.10,<3.14`) | One core, CLI + MCP | Existing venv; pyproject `requires-python = ">=3.10,<3.14"` [VERIFIED: pyproject.toml:1-18] |
| pymupdf | **1.28.2** (pin `>=1.28.2,<2`) | words/dict/texttrace (rotated labels carry `dir`), `get_drawings`, `find_tables(clip=)`, pixmaps, rotation/derotation matrices | Already approved (Phase 07 T-07-SC) and installed; every Phase 09 PDF need is covered [VERIFIED: local probe — `pymupdf.__version__ == '1.28.2'`] |
| openpyxl | **3.1.5** (pin `>=3.1.5,<4`) | Read-only dual-open XLSX; `openpyxl.formula.tokenizer.Tokenizer` for direct-operand extraction; never `save()` a source | Read path proven by `tabular._read_xlsx`; Tokenizer verified live [VERIFIED: local probe] |
| mcp | **1.29.1** in venv (pin `>=1.17,<2`) | FastMCP stdio for new tools | One-core contract; stay off 2.x [CITED: .planning/research/STACK.md; [ASSUMED] version re-check at execution] |
| stdlib `decimal` | — | Every proposed/normalized number as Decimal **string**; never float or builtin `round()` | Live IEEE artifacts verified: `15.792192000000002`, `-162.85000000000002`, `438.18999999999994` class of noise |
| pytest | 9.x (pin `>=8,<10`) | Unit + golden regression; 370 tests collected today | Existing suite; Phase 09 adds tests, never removes [VERIFIED: `pytest --collect-only` → 370 tests] |

### Supporting

| Item | Purpose | When to Use |
|------|---------|-------------|
| `openpyxl.formula.tokenizer.Tokenizer` | Direct-operand cell refs from formula text (RANGE tokens, incl. sheet-qualified) | D-10 display of operand cells; anything unparseable becomes a per-cell issue, not a parse failure |
| `zipfile` + raw OOXML read | Distinguish cached-empty-string (`<v/>`) from a genuinely absent cache when ING-08 semantics need it | Only if the per-cell issue model needs the distinction; openpyxl alone cannot provide it (verified) |
| `pymupdf.TextPage` flags + `get_texttrace()` | Span-level `dir` for rotated labels; raw char tuples | PDF-04 locators on 270-degree pages |
| `require_run_artifact` / `require_recorded_source` | Every artifact write and document open | All new ops (WR-02 contract) |
| `PYTHONUTF8=1` | Windows console with Vietnamese paths/sheet names | Every CLI run and test (cp1252 crash reproduced this session) |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Single `approvals.json` + new gate names | Fifth ledger `culvert_approvals.json` (ARCHITECTURE suggestion) | Separate ledger needs `audit.LEDGERS` + writer + MCP parity changes anyway; single ledger with `_decision_key` branches is the smallest diff and matches the Phase 08 pattern-map fix. Either is acceptable — but unknown gates fall through to `areas:confirm:{sid}`, so **whichever ledger, the audit keys must be extended** |
| `find_tables` proposals | Hand-built grid from `get_drawings` lines | p2 alone has ~3.3k drawings (ARCHITECTURE counted 68k on p1); detection ≠ correctness. find_tables as proposal aid only |
| `Tokenizer` operand display | Full formula evaluator | Forbidden by D-10 contract ("not a calculation engine") and by CONTEXT ("no formula evaluator tổng quát") |
| Normalizing bboxes into rect (rotated) space | Derotating user rects into unrotated space | One canonical space must be chosen and recorded; derotated page space is recommended because every extractor coordinate is already there — only the user-facing render differs |

**Installation:**
```bash
# No installs. Both libraries are already [project] dependencies and locked.
uv sync
```

## Package Legitimacy Audit

> Protocol run this session. **This phase installs no new packages** — both packages are existing `[project]` dependencies, already human-approved in earlier phases (pymupdf Phase 07 T-07-SC; openpyxl in v1 planning).

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pymupdf | PyPI | 2026-08-06 | unknown (seam cannot see PyPI download counts) | github.com/pymupdf/pymupdf | [SUS] (unknown-downloads only) | Approved — already installed, pinned, human-approved at Phase 07; canonical repo; no postinstall |
| openpyxl | PyPI | 2024-06-28 | unknown (seam cannot see PyPI download counts) | foss.heptapod.net/openpyxl/openpyxl | [SUS] (unknown-downloads only) | Approved — already in the lock since v1; no new install this phase |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none requiring action — both flags are the seam's "unknown-downloads" artifact (PyPI JSON exposes no download counts), both packages are installed, pinned, canonical-repo, and pre-approved by a human in earlier phases. No `checkpoint:human-verify` is required because this phase performs **no install**. If a plan adds any *new* package, that install must get a blocking-human legitimacy checkpoint first.

*No package was discovered via WebSearch this session; the two libraries above were read from `pyproject.toml` and the venv.*

## Architecture Patterns

### System Architecture Diagram

```
AGY / CLI (thin drivers, same ops)
  │
  ▼
kcs_core.ops  (envelope {status,data,artifacts,checkpoints,errors})
  │  verify_sources first — a locked run reports the lock, never a pending list
  ▼
IMMUTABLE RUN  (run.json: path/size/sha256/role of PDF + 3 XLSX)
  │   any source change/loss ⇒ verify_sources writes status=locked; dependents refuse
  │
  ├─► inventory op ────────────► run/culvert/pages.json  (+ thumbs PNG)
  │       per page: rotation, page.rect, mediabox/cropbox, word_count,
  │       class = {vector_text, image_table, mixed, image_only_or_scan}
  │       (words>0 AND image>0 ⇒ mixed; words==0 AND image>0 ⇒ raster/OCR-needed flag, never "read")
  │
  ├─► scope op (D-01/D-03/D-04) ─► run/culvert/scope.json  ── checkpoint: confirm pages/regions
  │       proposals from labels found in text; foreign sheets (DG122 marks, 2x2x2 leftovers)
  │       stay listed as suspect/out-of-scope with evidence, user confirms per component
  │
  ├─► pdf evidence propose ────► run/culvert/proposals/*.json (+ region previews)
  │       words/labels in user rect → raw string + normalized Decimal + locator
  │       find_tables(clip=rect) → grid cells with row/col/title/unit links (PROPOSAL only)
  │       coordinates normalized to ONE declared space (rotation recorded)
  │
  ├─► xlsx read op ────────────► run/culvert/xlsx_evidence.json
  │       dual-open: cached value vs formula text; Tokenizer → direct operands
  │       per-cell status: ok | cache_missing | formula_unclear | external_ref_unverified
  │       (no recalculation, no external link updates, no Excel COM)
  │
  ├─► edit/reject ops (D-06/D-15) ─► grid/label edits rewrite the proposal JSON
  │       hash changes ⇒ prior approval tokens go stale automatically
  │
  └─► approve/reject ops (MAP-05/MAP-06) ──► approvals.json (append-only)
          two distinct confirmations per D-16:  extraction-confirmed  ≠  operand-eligible
          convention table confirm (D-13) gates value approvals (PDF-06)
  │
  ▼
op_pending  lists every gate awaiting a human (calibration-style, from persisted artifacts only)
```

### Recommended Project Structure

```
src/kcs_core/
├── culvert.py            # NEW: evidence IR (labels, grids, cells), issue model,
│                         # xlsx dual-open reader with per-cell statuses, scope artifact
├── ops.py                # EXTEND: op_culvert_* (inventory, scope, propose, xlsx_read,
│                         # edit, approve/reject) — envelope + proposal-triple + reviewer gate
├── pdfimg.py             # REUSE: require_recorded_source, list_pages, mark_region,
│                         # preview/overlay pattern; DO NOT route culvert through
│                         # derive_calibration/normalize_to_engineering/pdf_areas_table
├── audit.py              # EXTEND: _decision_key + _current_hashes for the new gates
├── ops.py op_pending     # EXTEND: pending list reads the new culvert artifacts
├── run.py / profile.py / result.py   # UNCHANGED (hash, tokens, append-only ledger)
src/kcs_cli/main.py      # ADD culvert subparser (thin; render_envelope)
src/kcs_mcp/server.py    # ADD typed tools (no dispatcher); driver="mcp" on approvals;
│                         # update INTEGRATE_TOOLS exact set in tests
tests/
├── test_culvert_evidence.py   # NEW (Wave 0): contracts below
└── test_kcs_mcp.py          # EXTEND: INTEGRATE_TOOLS set + in-memory session parity
```

### Pattern 1: Propose ≠ approve, content-hash tokens (MAP-05/MAP-06)
**What:** A proposal op persists an artifact + returns the `_proposal_triple` (summary, canonical payload, payload hash) and a `checkpoints` entry with `status="ok"`; an approve op hashes the *stored* artifact and appends an append-only ledger row; any later edit that rewrites the proposal invalidates old tokens automatically because `token_valid` re-hashes current content.
**When:** Every new gate this phase.
**Example (existing code, verbatim contract):**
```python
# Source: src/kcs_core/profile.py:147-153 — token_valid
def token_valid(token, summary: dict) -> bool:
    """True when the approval token is approved and its hash still matches the
    summary content (D-05, CR-01). Accepts an ApprovalToken or the persisted
    ledger dict. An unapproved row never licenses compute."""
    if isinstance(token, ApprovalToken):
        return token.approved is True and summary_hash(summary) == token.summary_hash
    return token.get("approved") is True and summary_hash(summary) == token["summary_hash"]
```

### Pattern 2: New gates must register in the audit classifier (or a culvert token silently becomes an areas-confirm row)
**What:** `_decision_key` (`audit.py:344-371`) maps ledger rows to content keys — `gate == "pdf_calibration"` → `"pdf:calibration:{sid}"`, `gate == "pdf_geometry"` → `"pdf:geometry:{sid}"`, anything else → `"areas:confirm:{sid}"`. A new gate name without a branch lands in the earthwork areas lookup. [VERIFIED: src/kcs_core/audit.py:354-364]
**When:** The first `op_culvert_*` approval token is designed.

### Pattern 3: Per-cell issues, not fail-all (ING-08/D-09/D-12)
**What:** The existing `_read_xlsx` is a fail-closed all-or-nothing ingest ("a missing or non-numeric cache is an error"; "a partial table is never produced"). The culvert evidence read must instead emit per-cell records with status and keep going, then group issues **by cause** for the work queue — each cell keeps its own locator and problem.
**Example (existing pattern to diverge from, verbatim):**
```python
# Source: src/kcs_core/tabular.py:154-157 (docstring) and 197-241 (row loop)
def _read_xlsx(source: Path, mapping: TabularMapping, errors: list[str]) -> list[TableRow]:
    """Dual-open the workbook: data_only=True for cached numbers, data_only=False
    for formula text (D-03). Never save. Formula cells keep formula + address +
    cached Decimal on provenance; a missing or non-numeric cache is an error."""
```
The dual-open, cell-ref builder (`_cell_ref`, `tabular.py:59-66`) and the `prov = {"ref": ref, "cached": str(value)}` shape are reusable; the aggregation/error contract is not.

### Pattern 4: Rotation normalization (PDF-04)
**What:** On the BVTC PDF every page is rotation 270; words and drawings live in unrotated space while the rendered pixmap and `page.rect` are in rotated space. All evidence locators must be expressed in ONE declared space with the rotation recorded, and any user region coming from the rendered view must be transformed with `page.derotation_matrix` (rect × matrix) before containment tests against word bboxes.
**Example (probe-verified on the real file):**
```python
# Source: local probe, venv pymupdf 1.28.2, page 2 of
# templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf
page.rotation            # 270
page.rect                # Rect(0.0, 0.0, 1191.0, 842.0)  (rotated)
page.mediabox            # Rect(0.0, 0.0, 842.0, 1191.0)  (unrotated; words live here)
page.get_pixmap(Matrix(1,1)).size  # (1191, 842)                    (render space)
# word x extent [23..825], y extent [77..1169] — inside mediabox, OUTSIDE page.rect
# get_drawings extent x[22..820] y[79..1168] — same unrotated space
page.rotation_matrix     # Matrix(0.0, -1.0, 1.0, 0.0, 0.0, 842.0)
page.derotation_matrix   # Matrix(0.0, 1.0, -1.0, 0.0, 842.0, -0.0)
# A rendered-view region rect must be mapped:
unrot = pymupdf.Rect(*user_rect_from_render) * page.derotation_matrix
```

### Pattern 5: Grid proposals as editable structure (D-05/D-06)
**What:** `find_tables(clip=user_rect, strategy="lines")` + `Table.extract()` produce the *first* grid; the artifact stores cells as `(row, col, raw_string, bbox_or_address, status)` with the table's title/unit row recorded. User edits (split/merge/reassign, D-06) mutate the stored grid — never the PDF/XLSX — keeping original strings and locators; every edit rewrites the canonical payload (new hash → re-approval list).
**When:** PDF-05 table proposals; never as truth ("bảng nhận nhầm khung tên hoặc cấu trúc chưa rõ phải chờ duyệt").

### Anti-Patterns to Avoid
- **Routing culvert evidence through `derive_calibration` / `normalize_to_engineering` / `op_pdf_volume` / `pdf_areas_table`:** tim/datum/AEA are nền contracts; a rebar cell has no chainage tim (ARCHITECTURE "Do not reuse" table). Culvert evidence ids must never enter `sections.json`/`summaries/*.json`.
- **Treating `find_tables` output or `_Chuan.xlsx` as truth:** name is not authority; detection is not correctness (p10: 2 unclipped vs 1 clipped).
- **Reporting a page with words as having read its image table:** p10 has 265 words AND a 4064x4229 1-bit image; the words are frame/rebar-label text, the BOQ is the image. Classification must be per-region, not per-page text presence.
- **Filling missing caches or contradicting cells with a neighbour's number, 0, or a recalculation:** every such case is a per-cell issue (D-09/D-12).
- **`get_drawings` as the default extractor:** p2 alone has 3,301 paths (probe) — clip is mandatory and words come first.
- **A second compute kernel or nested MCP; Excel COM in Phase 09** (D-08 explicitly defers screenshots/recalc).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Table grid detection | Line-intersection grid solver over `get_drawings` | `Page.find_tables(clip=rect, strategy="lines")` + `Table.extract()` | Ship-tested; unclipped pages produce page-frames, so clipping is the actual safety mechanism |
| Rotated-space coordinate mapping | Manual 270° swap arithmetic per corner | `page.rotation_matrix` / `page.derotation_matrix` (rect × matrix) | Verified semantics on the live file; MediaBox 842x1191 vs rect 1191x842 trap |
| Rotated text direction | Angle guessing from bbox aspect ratio | `get_text("dict")` line `dir` / `get_texttrace()` span `dir` | Live probe: `(0.0, 1.0)` dir on the 270° pages; span-level direction is already computed |
| Formula operand surfacing (D-10) | Regex ad-hoc formula parser | `openpyxl.formula.tokenizer.Tokenizer` (installed; RANGE tokens incl. `'Sheet'!A1`) | Verified live on `IF`, `XLOOKUP`, `ROUNDUP`, sheet-qualified refs; unparseable → per-cell issue |
| Value/formula dual read | Raw OOXML zip parsing everywhere | openpyxl dual-open (existing `tabular` pattern) | Raw XML only for the rare `<v/>`-vs-missing distinction if the issue model requires it |
| Run immutability, hash locks, tokens, pending list | New ledger/token machinery | `run.py`, `profile.py`, `result.py`, `ops.op_pending` | Established, regression-tested, classifier-compatible |
| Evidence previews beside source | Web grid editor / host canvas | `mark_region` preview-PNG pattern + JSON status tables (`_pdf_status_table` precedent) | "Beside source" is a CLI/MCP-artifact requirement, not a canvas (D-03) |

**Key insight:** every numeric or approval decision already has a proven `kcs_core` contract; Phase 09's novelty is the *classification and per-issue evidence model*, not new plumbing.

## Common Pitfalls

### Pitfall 1: Rotation coordinate-space mismatch (verified live)
**What goes wrong:** A region marked on the rendered thumbnail (1191x842) is tested against word bboxes that live in unrotated mediabox space (842x1191); containment silently selects wrong/no words — and worse, a locator that "checks out" in one viewer fails in the other.
**Why it happens:** `page.rect`/rendered pixmaps reflect rotation; `get_text`/`get_drawings` coordinates do not (mediabox space).
**How to avoid:** Choose ONE locator space (recommended: unrotated page space — it is where both words and drawings already are), transform user rects with `derotation_matrix`, and record `rotation`, `mediabox`, `cropbox`, and the chosen space on every locator and in the audit JSON.
**Warning signs:** Word extents beyond `page.rect`; proposals that find nothing on a rotated page; bboxes "off by 90°" vs the render.

### Pitfall 2: Plausible-but-wrong Vietnamese from subset fonts (verified live)
**What goes wrong:** `CèNG HéP KM122+000` (should be CỐNG HỘP), `B¶N DÉN 4M`, `§èT GI÷A` — legacy VNI/TCVN-style mappings inside subset fonts (`VPXNME+TT98A2o00`). Extracted text is *not* empty and *not* U+FFFD; digits can be equally misdecoded.
**Why it happens:** Subset fonts with wrong/absent ToUnicode; no extraction flag fixes it (default, CID-for-unknown off, ActualText-ignored all identical this session).
**How to avoid:** Never normalize silently into numbers without a confirmed convention (D-13); keep `raw_token` always; per-region "trustworthy text" classification must come from user confirmation, not flags alone. Numbers-only fields that agree with a confirmed convention may be approved; Vietnamese *labels/identity* from such pages stay proposed.
**Warning signs:** Repeated junk tokens (`Màu` x8, `vườn` on p1), correct-looking ASCII mixed with mojibake in the same string.

### Pitfall 3: "Missing cache" has two different meanings (verified live)
**What goes wrong:** `KL thép theo FS!O8` raw XML is `<c r="O8" s="87" t="str"><f t="shared" si="4"/><v/></c>` — the formula *did* cache a result, and the result is the empty string `""` (L8=8 < 10). openpyxl `data_only=True` returns `None`, indistinguishable from a workbook written without computation. Meanwhile `Don_dat_hang` has 17/17 formula cells with genuinely absent caches.
**Why it happens:** openpyxl models both as `None`; only raw OOXML (`<v/>` present but empty vs `<v>` element missing) distinguishes them.
**How to avoid:** The operative ING-08 question is "is there a usable numeric value" — classify both as `no numeric cache`, but consider raw-XML inspection if D-09 semantics ever need to separate "formula deliberately empty" from "never calculated". Group the 17 same-cause cells into one work item (D-12); a user-supplied number stays marked as a human supplement (D-09), never relabeled as the original cache.
**Warning signs:** A "missing cache" count that spikes on `IF(...,"")`-style formulas.

### Pitfall 4: ArrayFormula and shared-formula shapes
**What goes wrong:** `L4` is `=_xlfn.UNIQUE(G4:G49)` with spill ref `L4:L11`; `c.value` is an `openpyxl.worksheet.formula.ArrayFormula` object, not a string; naive `str()`/`"[" in c.value` handling breaks or misclassifies. Shared formulas (`<f t="shared" si="4"/>`) carry the text only on the master cell.
**How to avoid:** Special-case `ArrayFormula` (`.text`, `.ref`) and record the spill ref as the value-bearing range; openpyxl expands shared formulas (141 str + 1 ArrayFormula in the steel sheet).
**Warning signs:** `AttributeError`/`TypeError` on formula display; a "formula" cell whose text renders as the object repr.

### Pitfall 5: Modern functions and sheet-qualified refs must stay unresolved-or-locatable (verified live)
**What goes wrong:** `S4: =+_xlfn.XLOOKUP(L4,$W$4:$W$17,$X$4:$X$17)` and `TH.KL Bê tông!G7: ='KL.BT C30 Thân cống'!H9+...` mix operand kinds. A naive same-sheet ref extractor misses sheet-qualified operands or invents one from a table ref.
**How to avoid:** `Tokenizer` RANGE tokens include sheet-qualified refs verbatim — resolve against the workbook's sheets, mark cross-sheet refs as *locatable but shown with sheet+address*; any construct the tokenizer misclassifies becomes `formula_unclear` (issue), never a silent partial operand list.
**Warning signs:** Operand list missing a term the formula visibly contains.

### Pitfall 6: `find_tables` detection ≠ correctness
**What goes wrong:** Unclipped, 38/57 pages return ≥1 "table" (many are the page frame ~5×6); on p10 (image-table page) unclipped=2, clipped=1. A near-full-page bbox can concatenate rebar notes and the title block into one cell (ARCHITECTURE observation).
**How to avoid:** Always clip to a confirmed region; store the proposal with the title/unit row and per-cell locators; unclear structure → pending approval (PDF-05), never an official grid.
**Warning signs:** A table whose bbox ≈ page frame; cells spanning hundreds of points.

### Pitfall 7: Mixed-identity content inside one source
**What goes wrong:** DG122 marks on p20, p42, p50–56 in the KM122 PDF; `KL mối nối` sheet header row contains `Cống 2x2x2 Km122+000`; `Don_dat_hang!F26=346.055` matches the leftover 2×2 C30.
**How to avoid:** Inventory flags identity evidence per page/sheet (labels + positions); the scope confirm (D-01/D-03) keeps suspect items listed as suspect/out-of-scope with basis — nothing silently excluded, nothing silently summed.
**Warning signs:** Identity strings that contradict the run's project label; totals that move when a "foreign" sheet is toggled.

### Pitfall 8: IEEE float artifacts in cached values (verified live)
**What goes wrong:** Cached values like `15.792192000000002`, `-162.85000000000002`, `-6.140620202652335e-05` carry noise; float comparisons or float math corrupt evidence.
**How to avoid:** `Decimal(str(value))` into strings everywhere; never `Decimal(float)`; provenance stores the cached value as the exact string.
**Warning signs:** Long tails of 9s; scientific-notation strings in evidence.

### Pitfall 9: Windows console encoding
**What goes wrong:** Vietnamese text crashes cp1252 stdout (`UnicodeEncodeError: 'charmap' codec...`) — reproduced this session without `PYTHONUTF8=1`.
**How to avoid:** `PYTHONUTF8=1` for every CLI/test run; `encoding="utf-8"` + `ensure_ascii=False` on all writes (already the codebase norm).
**Warning signs:** Any traceback containing `cp1252`.

### Pitfall 10: Full-page `get_drawings` volume
**What goes wrong:** p2 alone yields 3,301 drawing paths; ARCHITECTURE counted 68,642 drawings on p1 — unclipped extraction drowns the operator and the run artifacts.
**How to avoid:** Words + user rect first; drawings only inside a confirmed region and only for graphics-only dimensions.
**Warning signs:** Multi-hundred-MB JSON artifacts; UI listing thousands of paths.

## Code Examples

### Per-cell XLSX evidence read (dual-open + Tokenizer, per-cell status)
```python
# Source: pattern verified against installed openpyxl 3.1.5 this session
from openpyxl.formula.tokenizer import Tokenizer

def cell_record(ws_cached, ws_formula, coord: str) -> dict:
    c = ws_formula[coord]
    v = ws_cached[coord].value
    rec = {"ref": coord, "raw": None, "value": None, "formula": None,
           "cached": None, "operands": [], "issue": None}
    if c.data_type == "f":
        fval = c.value
        formula_text = fval.text if hasattr(fval, "text") else str(fval)  # ArrayFormula
        rec["formula"] = formula_text
        cached = ws_cached[coord].value          # None for <v/> empty AND for absent cache
        rec["cached"] = str(cached) if cached is not None else None
        toks = Tokenizer(formula_text)
        rec["operands"] = [t.value for t in toks.items if t.subtype == "RANGE"]
        if cached is None:
            rec["issue"] = "no_numeric_cache"     # D-09: stays missing; human supplies value
        # UNRESOLVED: unknown funcs / table refs / cross-workbook refs -> issue, not silence (D-10)
    else:
        rec["raw"] = str(c.value)
        rec["value"] = str(c.value)               # Decimal(str(...)) later; never float math
    return rec
# Verified live behaviors this code must survive:
#   O8: formula '+IF(L8>=10,ROUNDUP(M8/11.7,0),"")', openpyxl cached None (raw XML <v/>)
#   L4: ArrayFormula text '=_xlfn.UNIQUE(G4:G49)' ref 'L4:L11', cached 20
#   S4: '+_xlfn.XLOOKUP(L4,$W$4:$W$17,$X$4:$X$17)' -> operands ['L4','$W$4:$W$17','$X$4:$X$17']
#   G7 (Chuan): "='KL.BT C30 Thân cống'!H9+'KL.BT C30 Thân cống'!H19" (sheet-qualified)
```

### Rotated-region normalization (PDF-04 locator)
```python
# Source: local probe on the KM122 BVTC PDF, pymupdf 1.28.2
doc = pymupdf.open(src)
page = doc[page_no]
rot = page.rotation                 # 270 on every BVTC page
# a rect the user/AGY marked on the RENDERED page (page.rect space):
unrot = pymupdf.Rect(*rect_from_render) * page.derotation_matrix
words = [w for w in page.get_text("words")        # word bbox in UNROTATED space
         if unrot.x0 <= w[0] and w[2] <= unrot.x1
         and unrot.y0 <= w[1] and w[3] <= unrot.y1]
locator = {  # recorded on every proposal
    "source": str(src), "sha256": sha256_file(src), "page": page_no,
    "space": "unrotated_mediabox", "rotation": rot,
    "mediabox": [str(page.mediabox.x0), str(page.mediabox.y0),
                 str(page.mediabox.x1), str(page.mediabox.y1)],
    "bbox": [str(Decimal(str(v))) for v in (w[0], w[1], w[2], w[3])],
}
# To draw a preview over the RENDERED view, map back:
rendered = pymupdf.Rect(unrot) * page.rotation_matrix
```

### Grid proposal (clip mandatory)
```python
# Source: local probe + ARCHITECTURE.md "find_tables() as truth" caveat
tabs = page.find_tables(clip=pymupdf.Rect(*unrot), strategy="lines")
for t in tabs.tables:
    cells = t.extract()        # list[list[str|None]] — None holes are issues, never filled
    # store: bbox, row_count, col_count, title row text, unit candidates,
    #        per-cell (row, col, raw, bbox) — a PROPOSAL the user edits/confirms (D-05/D-06)
# unclipped on p10 returns 2 tables vs 1 clipped: never run unclipped on CAD sheets
```

### Inventory classification inputs (PDF-02)
```python
# Source: local probe on the KM122 BVTC PDF (values verified this session)
words = page.get_text("words")           # count only — the existing list_pages pattern
imgs  = page.get_images(full=True)       # e.g. p10: [(4064, 4229, colorspace=1, 'png')]
drw   = page.get_drawings()              # only for classification count / later clip
# classification per page/region:
#   vector_text   = words and not imgs
#   image_table   = imgs and (words are frame/title only)   -> OCR needed (Phase 10), never "read"
#   mixed         = words and imgs                          -> classify per region, not per page
#   image_or_scan = not words and imgs                      -> p41 has 0 words, 3 images
# verified page facts: 57 pages, rotation 270 all; p41 words=0;
# p0 words=3 ('CèNG HéP KM122+000' mojibake); p31/p37 words=10
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Nested `official_provenance` on token rows | Splat at row level (Phase 08 WR-01) | 2026-09-09 | New culvert tokens classify `current` with audit unchanged if splatted the same way |
| `op_pending` for two gates | Same op reads all gate kinds from persisted artifacts | Phase 08 | Extend, don't duplicate |
| mcp 1.x FastMCP | mcp 2.1.1 exists upstream | 2026-07-28 spec | **Stay on `>=1.17,<2`** until Antigravity migrates (v1 decision) |
| `find_tables` as production path | Proposal-aid under confirmed clip | ARCHITECTURE observation | Keeps grid truth with the user |

**Deprecated/outdated:** none introduced by this phase; "research SUMMARY suggested `culvert_approvals.json`" is superseded-in-strength by the Phase 08 pattern-map single-ledger + `_decision_key` fix (either remains plan-compatible; keys must be registered either way).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `find_tables(clip=…)` grids on the real KM122 schedule pages are good enough to *propose* (quality unmeasured — verified detection only, on p10/p20/p21) | Standard Stack / Patterns | Grid proposals need heavier user edits (D-06 saves it; schedule slips) |
| A2 | The VNI/TCVN-style mojibake pattern applies broadly across the 57 pages (verified on p0/p10/p20/p32 samples only) | Pitfalls | More labels than expected need Phase 10 OCR or manual entry; inventory must still flag them |
| A3 | AGY can render proposal-vs-source "beside" using run artifacts (PNG + JSON) without a host canvas — display mechanism assumed viable because artifacts are plain files the host already shows | Architecture / Open Questions | UX friction; fallback is CLI `render_envelope` paths + user opening artifacts |
| A4 | mcp in the venv is 1.29.1 (recorded 2026-09-08 by project research; not re-verified this session) | Standard Stack | Version drift; pin `<2` unaffected |
| A5 | Cross-workbook/external references don't occur in these three workbooks (verified `external links: 0` for `_Chuan`; `(1).xlsx`/`Don_dat_hang` checked by formula-text heuristics only) | ING-08 | A cross-file ref would be misclassified as same-sheet unless the ref parser checks sheet existence — mitigate by flagging any operand whose sheet doesn't resolve as `external_ref_unverified` |
| A6 | The one missing-cache cell in `(1).xlsx` is `O8` and the cached-empty-string vs absent-cache distinction does not change D-09 status semantics (verified raw XML; interpretation is design judgment) | Pitfalls | If the planner wants distinct statuses, raw-XML read is required |
| A7 | Full pytest suite runtime stays within the per-wave budget after adding culvert tests (~370 today; Phase 08 ended at 360 passed) | Validation Architecture | Slower waves; mitigation is targeted quick runs per task |

## Open Questions (RESOLVED)

1. **Exact page-set identity basis for KM122+000 (D-01)** — RESOLVED
   - What we know: labels exist (p2 `TIM TUYỄN`, `CỐNG HỘP BXH=2x(4.0X4.0)-KM 122+000.00` readable; DG122 marks on p20/p42/p50–56; p41 no text).
   - What's unclear: the user must confirm the actual set; no tool default is allowed ("Không chọn sẵn trang 1–20").
   - Recommendation: inventory proposes per-page identity evidence + labels; scope confirm is an approval gate per component group (D-02/D-04).
   - Resolution: 09-02 `inventory_pages` / `propose_scope` / `op_culvert_scope_approve` implement that recommendation. Confirmed scope is a per-component gate; filename and pages 1–20 never pre-fill include_ids; suspect/foreign labels stay listed with basis (D-01, D-02, D-04). The live KM122 page set remains a human confirm, not a planner default.

2. **How much of the BOQ tables live only in the 1-bit images** — RESOLVED
   - What we know: ~27 pages embed large 1-bit images; p10/p13/p16/p17/p18/p19/p31/p32/p37/p40/p41 confirmed with image dims; those are Phase 10 (OCR) territory.
   - What's unclear: exact per-page split between "vector table exists" and "table is the image".
   - Recommendation: classification must be per-region (mixed pages); Phase 09 only flags `image_table` regions — never reads them.
   - Resolution: 09-02 `classify_page` assigns class `image_table` when words coexist with a large 1-bit/DeviceGray embedded image (title-frame + BOQ raster); smaller/color image + words stays `mixed`; `image_table_read` stays false on `image_table`/`mixed`/`image_or_scan`. Inventory may also record those rasters as `image_table` regions. Phase 09 never reads them; Phase 10 OCR does. The exact live split is inventory output, not a baked page list.

3. **Gate/ledger naming (planner discretion)** — RESOLVED
   - What we know: two viable shapes — single `approvals.json` with new `_decision_key` branches (recommended, smallest diff, Phase 08 pattern) vs a fifth ledger `culvert_approvals.json` (ARCHITECTURE suggestion; needs `audit.LEDGERS` + writer changes).
   - Recommendation: single ledger + registered gates; but either way `_decision_key`/`_current_hashes`/`op_pending` must know the new gates, and culvert ids must never enter `sections.json`/`summaries/*.json`.
   - Resolution: 09-01 uses the existing `approvals.json` ledger. Gates: `culvert_extract`, `culvert_operand`, `culvert_scope`, `culvert_convention`. Content keys: `culvert:extract:{id}`, `culvert:operand:{id}`, `culvert:scope:{component}`, `culvert:convention:{region_id}`. `_decision_key` / `_current_hashes` / `op_pending` register them so they cannot fall through to `areas:confirm`. Culvert ids never enter `sections.json` / `summaries/`.

4. **D-16 two-confirmation modeling** — RESOLVED
   - What we know: "đã trích đúng" vs "đủ điều kiện làm toán hạng" are distinct approvals on the same evidence; a value can be extraction-confirmed while disputed between PDF/Excel (D-16 keeps both).
   - Recommendation: two distinct actions/gates (or two confirmed fields on the evidence record); operand-eligible requires the D-13 convention confirm first. Naming is the planner's.
   - Resolution: two distinct gates (09-01 keys, 09-06 ops): `op_culvert_extract_approve` vs `op_culvert_operand_approve`. Operand requires a token_valid `culvert_convention` row first (D-13/PDF-06). `conflict_group` is a production field written via `op_culvert_edit` / `apply_batch_edits` (`set_conflict_group`); operand-approve refuses while the group still disagrees; both values and locators remain (D-16).

5. **Development set / field definitions / hold-out plan artifacts (inherited contract)** — RESOLVED
   - What we know: Phase 09 must prepare the critical-field list, matching rules, development set, and hold-out collection plan per ROADMAP cross-phase constraint — without assigning approved answers.
   - Recommendation: produce them as planning/evidence artifacts this phase (definitions + plan documents), no gold data.
   - Resolution: 09-06 Task 3 writes `eval/DEV-SET.md`, `eval/MATCHING-RULES.md`, and `eval/HOLD-OUT-PLAN.md`. KM122 is development-only; milestone status is `accuracy_not_demonstrated`; no approved answers assigned.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| CPython venv | all | ✓ | 3.12.10 | — |
| pymupdf | PDF inventory/labels/grids | ✓ | 1.28.2 | — |
| openpyxl (+ Tokenizer) | XLSX evidence | ✓ | 3.1.5 | — |
| mcp (FastMCP) | MCP tools | ✓ (recorded 1.29.1, [ASSUMED] re-check) | — | — |
| uv | venv/run | ✓ | 0.11.28 | — |
| Tesseract + tessdata `vie`/`eng` | **Phase 10 only** | ✗ (STATE blocker) | — | Not needed in Phase 09: vector-only path must run without OCR; image-table regions are flagged, never read |
| Microsoft Excel / AutoCAD | NOT required this phase | n/a | — | D-08 forbids Excel COM recalc/screenshots in Phase 09 |

**Missing dependencies with no fallback:** none for Phase 09 (OCR host absence blocks only Phase 10 operations).
**Missing dependencies with fallback:** Tesseract — deferred by design; Phase 09 evidence must surface `image_table`/OCR-needed regions, not fail.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x (pin `>=8,<10`), `pythonpath = ["src"]`, `--import-mode=importlib` |
| Config file | `pyproject.toml [tool.pytest.ini_options]` [VERIFIED: pyproject.toml:24-32] |
| Quick run command | `PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest tests/test_culvert_evidence.py -x -q` |
| Full suite command | `PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest tests -q` (370 collected today; Phase 08 ended 360 passed) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ING-07 | Culvert run over PDF+XLSX; tamper → locked, dependents refuse | unit | `pytest tests/test_culvert_evidence.py -k ing07 -x` | ❌ Wave 0 |
| PDF-02 | Inventory classes vector_text/image_table/mixed/image_or_scan; image-table never "read" | unit (synthetic PDF w/ embedded image) | `pytest tests/test_culvert_evidence.py -k pdf02 -x` | ❌ Wave 0 |
| PDF-03 | Scope proposals name foreign sheets; confirmed scope gate | unit | `pytest tests/test_culvert_evidence.py -k pdf03 -x` | ❌ Wave 0 |
| PDF-04 | Rotated-page locator: rendered rect → derotated containment; raw + normalized value | unit (rotated synthetic PDF) | `pytest tests/test_culvert_evidence.py -k pdf04 -x` | ❌ Wave 0 |
| PDF-05 | Grid proposal keeps row/col/title/unit links + per-cell locator; unclear structure pending | unit | `pytest tests/test_culvert_evidence.py -k pdf05 -x` | ❌ Wave 0 |
| ING-08 | Per-cell value/formula/cached + issues (missing cache, ArrayFormula, external ref) — fixture copies, not live workbooks | unit | `pytest tests/test_culvert_evidence.py -k ing08 -x` | ❌ Wave 0 |
| PDF-06 | Convention table per region confirmed before value approvals | unit | `pytest tests/test_culvert_evidence.py -k pdf06 -x` | ❌ Wave 0 |
| MAP-05 | Edit/reject/confirm ops; per-field approval list | unit | `pytest tests/test_culvert_evidence.py -k map05 -x` | ❌ Wave 0 |
| MAP-06 | Edit → stale token; source change → lock; append-only history | unit | `pytest tests/test_culvert_evidence.py -k map06 -x` | ❌ Wave 0 |
| MCP parity | New tools in `INTEGRATE_TOOLS`; envelope parity | unit | `pytest tests/test_kcs_mcp.py -x` | ✅ extend |
| Regression | K95/K98 goldens untouched | suite | `PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest tests -q` | ✅ |

### Sampling Rate
- **Per task commit:** quick run of the touched test file(s)
- **Per wave merge:** full suite green
- **Phase gate:** full suite + golden fixtures untouched (`tests/golden/` zero-diff check) before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_culvert_evidence.py` — ING-07/PDF-02..06/MAP-05/06 contracts, synthetic rotated PDF with embedded-image fixture (copy `_synthetic_pdf` scaffold from `tests/test_pdf_calibration.py:21-70`)
- [ ] XLSX fixture: build a small workbook **in-test** with a missing-cache formula, an ArrayFormula and a sheet-qualified ref (do **not** read live `templates/` as expected answers)
- [ ] `tests/test_kcs_mcp.py` `INTEGRATE_TOOLS` extension list
- [ ] Framework install: none needed (pytest present)

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local single-user tool; no accounts |
| V3 Session Management | no | No web/session layer |
| V4 Access Control | yes | Approval tokens bound to content hash + non-generic reviewer gate (`_official_reviewer_error`, ops.py:131-144); agent actions never self-certify (`human_evidence` default) |
| V5 Input Validation | yes | Aggregated `.errors` fail-closed errors; region/rect Decimal validation (`_rect`, `_point`); `_valid_section_name` path-traversal refusal; unsupported file types refused at start_run |
| V6 Cryptography | no (beyond existing sha256) | sha256 source integrity only; no new crypto |
| V7 Error/Logging | yes | Envelope errors name item + next action, no tracebacks; append-only ledgers preserve history |
| V8 Data Protection | yes | Sources read-only + hash-locked; outputs only under run dir (`require_run_artifact`); no upload/cloud |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Agent self-approval / reviewer = agent parameter | Repudiation | `official_provenance` `human_evidence` default `{"mechanism": "agent_param", "human_confirmed": False}`; wired elicitation accept stays a Phase 13 follow-up |
| Source tampering or silent re-baseline | Tampering | `verify_sources` locks on missing/mismatch, never re-baselines [VERIFIED: src/kcs_core/run.py:186-219] |
| Unrecorded file feeding evidence | Information disclosure / spoofing | `require_recorded_source` on every document opener [VERIFIED: src/kcs_core/pdfimg.py:74-95] |
| Path traversal via section/file ids | Tampering | `_valid_section_name` before any write/load |
| Silent wrong numbers (mojibake, missing cache, image-table) | Tampering (data) | Per-cell issues + pending gates + approval-before-operand; nothing unreadable becomes an approved number |
| Encoding/locale data corruption | DoS (pipeline) | PYTHONUTF8=1; utf-8 + ensure_ascii=False everywhere |

## Sources

### Primary (HIGH confidence)
- Live probes this session (2026-09-09, `.venv` Python 3.12.10, pymupdf 1.28.2, openpyxl 3.1.5) on:
  - `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` (sha256 `93b1ab86…6dafc`) — 57 pages, rotation 270 ×57; word/drawing unrotated extents; pixmap/rect vs mediabox; p10 words+image coexistence; mojibake flag comparison; find_tables clipped/unclipped; texttrace `dir`; DG122 marks p20/p42/p50–56
  - `02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` (sha256 `fc3404cb…769d`) — 6 sheets, 220 formulas, 0 missing caches, 0 external links, role columns F/G/H/I/J with "BVTC Trang …" references
  - `02 Khoi luong CH KM122+000 (1).xlsx` (sha256 `7fac5b93…2821`) — 3 sheets, 283 formulas (141 str + 1 ArrayFormula `=_xlfn.UNIQUE(G4:G49)`), missing-cache O8 raw XML `<c r="O8" s="87" t="str"><f t="shared" si="4"/><v/></c>`, XLOOKUP, `Cống 2x2x2 Km122+000` leftover, kg/m table W4:X17, ROUNDUP(M/11.7)
  - `Don_dat_hang_KM122+000_1_sheet.xlsx` (sha256 `df8acaf1…8b89`) — 1 sheet, 17 merged ranges, 17 formulas all `cached=None` (e.g. `I9 =IF(OR(F9="",H9=""),"",F9*H9)`)
  - `openpyxl.formula.tokenizer.Tokenizer` live: RANGE tokens incl. sheet-qualified refs
- Code read this session: `src/kcs_core/run.py` (full), `src/kcs_core/tabular.py` (full), `src/kcs_core/profile.py` (full), `src/kcs_core/pdfimg.py` (full), `src/kcs_core/ops.py:90-210, 906-1250`, `src/kcs_core/audit.py:344-444`, `src/kcs_core/result.py:211-264`, `src/kcs_mcp/server.py:1-80`, `src/kcs_cli/main.py` (op import surface), `pyproject.toml`

### Secondary (MEDIUM-HIGH, curated in-repo)
- `.planning/research/SUMMARY.md`, `STACK.md`, `PITFALLS.md`, `FEATURES.md`, `ARCHITECTURE.md` (2026-09-08) — phase plan, pitfall catalog (encoding/token/table/rotation/component/mm-m/haunch/rebar/stale/contradiction/AGY/eval), X-01..X-13 contradiction inventory, culvert architecture guidance and do-not-reuse tables
- `.planning/phases/08-carryover-gates-and-agy-tracer/08-PATTERNS.md` — verbatim analogs (envelope, reviewer gate, splat provenance, proposal triple, gate-filtered ledger lookup, test scaffolds)
- `.planning/ROADMAP.md` § Phase 09 + Ràng buộc kỹ thuật xuyên phase; `.planning/REQUIREMENTS.md` § Acceptance contract

### Tertiary (LOW)
- Nothing external fetched this session; all doc claims that matter were verified against installed library behavior. PITFALLS.md flags (ISO 32000-1 §9.10, ISO 129-1, NRM2, TCVN) remain unread/unquoted — do not cite them as authority.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new packages; versions verified in venv; pins already human-approved
- Architecture: HIGH for reuse contracts (code read + Phase 08 patterns); MEDIUM for module/op naming (planner discretion)
- Pitfalls: HIGH for the four live-probed traps (rotation space, mojibake, cache semantics, ArrayFormula); MEDIUM for grid-proposal quality and mojibake breadth
- Live-file observations: HIGH for counts/locators measured today; any "answer" value (C30 1043.150/886.076/346.055 etc.) remains an unresolved engineer decision (CARRY-04), not an approved fact

**Research date:** 2026-09-09
**Valid until:** 2026-10-09 (30 days; sources are static templates — re-probe hashes if files change)