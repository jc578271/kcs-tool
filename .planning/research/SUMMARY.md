# Project Research Summary

**Project:** KCS Tool
**Domain:** Windows-local culvert (cống hộp) quantity/material takeoff + verified vector/clear-scan PDF, beside existing K95/K98 earthwork
**Milestone:** v1.1 — Khối lượng cống & PDF kiểm chứng
**Researched:** 2026-09-08
**Confidence:** MEDIUM overall — HIGH for as-built core contracts and sample *observations*; LOW that any sample cell is an approved golden; N/A for PDF accuracy (not measured)

This file **replaces** the 2026-08-27 v1 earthwork summary. Archived v1 research stays at `.planning/milestones/v1.0-research/`. Do not treat that archive as the v1.1 backlog. v1 K95/K98 is a **regression contract**, not a rebuild. v1 was archived without marking shipped. Next implementation phase number is **08**.

**How to read this file:** *quan sát* = measured or read in code/templates this research pass; *đề xuất* = recommendation for requirements/roadmap, **not yet user-approved**; *chưa quyết* = needs an engineer or source decision. Filename `_Chuan.xlsx` is not authority.

## Executive Summary

KCS Tool v1.1 is still a one-user Windows product: AGY (Antigravity) điều phối CLI + MCP trên **một** lõi Python. V1 đã có luồng đắp nền K95/K98 (AEA, golden 2 dp, XLSM COM). Milestone này thêm bóc cống hộp 2×(4.0×4.0) m KM122+000 — bê tông C30/C25/C16/C8, đá dăm đệm, cốt thép, vật liệu mối nối — và đọc PDF vector **cùng scan rõ** có duyệt người, rồi xuất bảng khối lượng / đối chiếu / vật tư-đặt hàng (Excel + PDF + audit). Không làm bộ hồ sơ nghiệm thu cống đầy đủ. Không Civil 3D. Không cloud OCR. Không nested MCP.

Cách làm đúng: **hai pipeline song song, một `ops` envelope**. Tái sử dụng `pdf_pages` / region / hash / propose≠approve / Decimal / Excel COM cho *bản sao đầu ra*. Không nhét cống vào AEA, `tabular.json`, `sections.json`, `GoldenProfile` 2 dp, hay `assert_official_writable`. Công thức cống là lăng trụ/đếm (`L×H×W×n`, haunch tam giác, thép `count × Lmm/1000 × n_đốt`) ghi rõ trên từng dòng. BVTC / bóc tách / đơn đặt hàng là **ba họ số**; mâu thuẫn (quan sát: C30 1043.150 vs 886.076 m³; đá dăm H16 vs ghi chú 83.20) phải thành discrepancy, không tự chọn bên thắng. PDF: lớp chữ extractable ≠ bảng BOQ đúng nghĩa — nhiều trang BOQ là ảnh 1-bit; 56/57 trang “có words” không chứng minh đã đọc được bảng.

Rủi ro chính không phải thiếu thư viện — là **số thanh toán sai mà không ai thấy**, AGY “xong” bằng stdio, và golden giả từ `_Chuan`. Giảm rủi ro: fail-closed; token gắn hash; reviewer là người thật (không `jc578271`, không `"human"`); cổng official cống riêng (không bỏ qua an toàn chỉ vì không gọi gate nền); OCR host Tesseract là **ứng viên tối thiểu chưa đo**; scan rõ **không được hoãn**. Vector chạy được khi chưa cài Tesseract; thiếu OCR thì **chặn** thao tác scan/raster-BOQ, không được tuyên bố milestone không cần scan.

## Key Findings

### Recommended Stack

See [STACK.md](STACK.md). **Không thêm pip package** cho extract v1.1. Không mở lại AEA/shapely/GoldenProfile.

**Core technologies (locked, reuse):**
- **CPython 3.12.10** (`>=3.10,<3.14`) — một lõi CLI + MCP
- **pymupdf 1.28.2** (`>=1.28.2,<2`) — vector text (`words`/`dict`/`rawdict`/`get_texttrace`), pixmap, `find_tables` (đề xuất lưới, không phải sự thật), cầu Tesseract
- **openpyxl 3.1.5** — đọc sách mẫu; ghi **xlsx mới** khối lượng/đối chiếu/đặt hàng
- **pywin32 312** — Excel COM PDF của sách *đầu ra* (không `save()` XLSM KCS)
- **mcp 1.x** pin `>=1.17,<2` — *quan sát:* venv hiện **1.29.1** (ghi chú cũ 1.27.2). Không lên 2.x
- **shapely 2.1.2 / ezdxf 1.4.4 / Decimal** — giữ cho nền; cống không import AEA
- **uv 0.11.28** — không `uv add` OCR

**v1.1 delta (capability, not packages):**
- Vector-first trong clip người dùng. `find_tables(clip=…)` bắt buộc clip trên tờ CAD (unclipped → `paused: table_clip_required`).
- **Tesseract 5 host + tessdata `vie`+`eng`**, gọi qua pymupdf (`pdfocr_tobytes` ưu tiên; không pytesseract, không Pillow). *Quan sát 2026-09-08:* Tesseract **chưa có** trên máy này (`get_textpage_ocr` → `No tessdata specified and Tesseract is not installed`). Installer UB Mannheim / layout tessdata / packing `vie` **chưa kiểm trên PC này**.
- Nghĩa của “optional Tesseract”: thao tác **vector-only chạy được khi chưa cài OCR**. Milestone **vẫn bắt buộc hỗ trợ scan rõ**. Thiếu OCR → `blocked` trên ops scan/OCR/bảng raster, không im lặng bỏ yêu cầu, không hoãn sang v1.2.
- Benchmark có biên **trước khi** đóng backend OCR. Nếu Tesseract-on-clip không đạt cổng (sau khi user duyệt cổng), bake-off offline một ứng viên ONNX trên **cùng clip đã duyệt** — không cài máy mới trong research này, không đóng cửa alternatives.

**Không dùng:** pandas/`to_pandas()`, opencv, cloud OCR, mcp 2.x, nested OCR MCP, OCR mặc định `eng` @ 72 dpi, OCR mọi trang vector.

**Bất đồng STACK vs ARCHITECTURE (giữ nguyên hai file):** STACK đề xuất tool `health`; ARCHITECTURE nói đừng thêm `health` suy diễn, dùng `check` sau `start`. *Đề xuất tổng hợp:* báo `ocr_ready` / tessdata / `vie`+`eng` trên probe không mở CAD/Excel. Mặc định **mở rộng `check`** (hoặc `kcs health` mỏng nếu CLI cần verb riêng). Quyết lúc plan-phase. Không tạo kernel thứ hai.

**Bất đồng phiên bản (chưa quyết máy):** STACK pymupdf lock 1.28.2; ARCHITECTURE ghi wheel local `1.27.2.3` vs `pyproject >=1.28.2`. Plan-phase ghi `pymupdf.__version__` thực tế.

### Expected Features

See [FEATURES.md](FEATURES.md). Bảy việc **không được gộp** thành “đọc PDF ra một tổng”: **J1** đọc nhãn; **J2** trích bảng (thường là ảnh); **J3** đối chiếu; **J4** hình học bê tông/đá; **J5** thép (mét trước, kg chỉ khi có bảng kg/m đã duyệt); **J6** mối nối đơn vị gốc; **J7** chuyển mua hàng (ROUNDUP tồn kho ≠ khối lượng thiết kế).

**Must have (table stakes) — v1.1:**
- TS-REG-01…07 — regression K95/K98; nguồn bất biến; một lõi; fail-closed; audit; PDF nền vẫn còn; **D-16 human UAT là hạng mục hạng nhất** (CARRY-01)
- TS-PDF-01…04, 06…09 — inventory trang + **tập trang in-scope đã xác nhận**; nhãn + bbox + raw string; phân loại vector text / path / **bảng ảnh 1-bit** / scan trống; encoding thấp = checkpoint; đơn vị/tỷ lệ theo vùng; **coverage metrics tách** extract vs sau duyệt; không upload
- TS-CUL-01/02/05/06 — C30 thân + C8 lót + đá dăm từ công thức có tên (lát cắt dọc tối thiểu)
- TS-REC-01/02 — BVTC vs bóc tách vs delta vs ghi chú vs status; **không auto-pick**
- TS-OUT-01/02/05 — xlsx khối lượng + đối chiếu + audit (sách mới)
- TS-AGY-01/02 — AGY **thật** list + call + pause/deny/approve/resume; tiếng Việt; CLI parity
- CP-C01…C05, C08…C10 — checkpoint là sản phẩm

**Should have (cùng milestone, sau lát C30 xanh):**
- TS-CUL-03/04 — C25/C16 với cờ phạm vi (hạ lưu vs “cả 2 đầu”)
- TS-CUL-07/08 — thép length + kg/m *đã xác nhận*; mối nối đơn vị gốc
- TS-REC-03, TS-OUT-03/04 — bảng đặt hàng tách; PDF in
- TS-PDF-05 — lưới bảng raster/scan rõ (p.11/14/20…). **Không được refuse-all** để “đạt accuracy”
- DF-06 — twin scan rõ **khi có file được duyệt** (hiện **không có** trong folder)

**Defer (v1.2+):**
- DF-07 culvert khác / hầm / 2×2 — leftover sheet 2×2 là **nhiễm**, không phải golden thứ hai
- DF-08 bộ NT cống đầy đủ
- DF-09 Civil 3D solids
- Đắp K95/K98 quanh cống từ PDF này (vẫn là bài nền, không trộn m³ cống)

**Anti-features (không làm):** `_Chuan` = golden; một tổng từ 57 trang; `pdf_volume`/AEA cho m³ cống; OCR/cloud im lặng; hard-code TCVN kg/m; ROUNDUP 11.7 m như số NT; điền XLSM NT cống; auto-double C25; plug 0.01 / −3.315 như hình học đo; overwrite nguồn; nested MCP; agent-reviewer = UAT.

*Quan sát mẫu (không phải đáp án):* PDF 57 trang A3, **rotation 270 mọi trang**; p.20/11/14/17/32/38 là BOQ ảnh; p.42 0 words; p.51+ DG122-1/hầm; Excel leftover `2×(2×2)m KM122+200` ≈ 346.055 m³ trùng `Don_dat_hang!F26`. *Đề xuất tập trang:* 1–20 cho 2×4×4 KM122+000 — kỹ sư xác nhận (CP-C02).

### Architecture Approach

See [ARCHITECTURE.md](ARCHITECTURE.md). Cây as-built là `kcs_core.ops` + domain modules — không phải sketch 2026-08-27 (`model.py`/`pipeline.py`/`odafc`).

**Major components:**
1. **`kcs_core.ops`** — orchestration duy nhất; envelope 5 khóa; propose triple; reviewer gate
2. **`kcs_cli` / `kcs_mcp`** — driver mỏng; MCP `json.dumps` giữ Decimal string; **thêm `culvert_*`**, không dispatcher, không `kcs pdf --volume` cho cống
3. **`kcs_core.pdfimg`** — tái sử dụng pages/region/words/hash; **không** `derive_calibration` (tim/datum) cho bảng thép; **không** `pdf_areas_table` → AEA
4. **`kcs_core.culvert` (NEW)** — IR dòng (cấu kiện, vật liệu, công thức, toán hạng, đơn vị, locator, sha256); lăng trụ/thép/mối nối; discrepancy; token riêng
5. **`culvert_approvals.json`** — ledger mới; **cấm** nhét token cống vào `approvals.json` không có `_decision_key` (unknown → `areas:confirm:{sid}`)
6. **Audit** — completeness **theo domain**: culvert-only không đòi golden K95/K98; export cống **không** gọi `assert_official_writable`
7. **Earthwork stack** (`calc`/`area`/`golden`/`dossier` XLSM) — **không đụng** trừ regression

**Cổng official cống (*đề xuất*):** không được “an toàn vì không gọi gate nền”. Dùng primitive dùng chung (`verify_sources`, `summary_hash`, `token_valid`, reviewer ≠ `"human"`, hash-guard write) + rule domain: mọi số official có locator + token + không discrepancy unresolved trên trường critical (hoặc export DRAFT có watermark — *chưa quyết* CP-C08: block vs DRAFT; *đề xuất:* official **block**; DRAFT có danh sách unresolved thì được).

**AGY:** host, không phải kernel. Pytest memory transport và Phase 06 stdio (24 tools) = **protocol**. Không đóng CARRY-02.

### Critical Pitfalls

See [PITFALLS.md](PITFALLS.md). Top risks:

1. **SHX / ToUnicode / ActualText** — chữ trên màn đúng, digit extract sai. Dual-flag extract; `U+FFFD` → abstain. *Quan sát docs:* PDFSHX 0/1/2; pymupdf CID-for-unknown mặc định che encoding.
2. **Token số / thập phân / Ø / mm↔m** — `12,5` vs `12.5`; mm³ ×10⁹. Giữ `raw_token` + unit; convert linear **trước** nhân. Không copy GoldenProfile 2 dp sang thép.
3. **Sai cột bảng / merged / identity cấu kiện** — adjacency-F1 không bắt column shift. Triple `(component_id, quantity_kind, unit)` + locator. `find_tables` unclipped = khung trang, không phải schedule (*quan sát:* 38/57 trang “có table”).
4. **`_Chuan` / mâu thuẫn = một golden** — CARRY-04. Gold của contradiction là **discrepancy record**.
5. **Eval theater + fake AGY** — refuse-all = precision 100%; PNG twin ≠ scan; `tools/list` ≠ `tools/call` trong AGY; reviewer agent ≠ người. **Cấm 5% silent-wrong trên số official/trả tiền.** Ngưỡng 2–5% / 70–80% coverage bên dưới là **đề xuất pre-review extractor**, không phải SLA thanh toán, không phải kết quả đo.

## Implications for Roadmap

v1.1 = một cống KM122+000 2×(4.0×4.0) có đối chiếu trung thực + PDF có nguồn + AGY host thật + regression nền. Phase numbering tiếp **08**. Requirements/roadmap chi tiết **chưa** được user duyệt — đây là *đề xuất* cho roadmapper.

### Phase 08: Carryover gates + AGY tracer + khóa regression nền
**Rationale:** Không được tuyên bố PDF/AGY xong khi D-16 còn `human_needed` và Phase 06 chỉ có stdio. Định nghĩa lớp bằng chứng trước khi viết culvert.
**Delivers:** Chính sách UAT người vs agent; CARRY-01 D-16 vẫn mở hoặc đóng bởi kỹ sư (không `jc578271`); CARRY-03 kiểm `s_v="None"` trên **đường nền**, không gắn culvert; K95/K98 golden xanh; AGY **tracer**: host `tools/list` + `start` + `pdf_pages`/`check` + một propose → **dừng** cho người duyệt → resume; log/screenshot AGY. CLI parity trên cùng run dir.
**Addresses:** TS-REG-01…07, TS-AGY-01 (mảnh tracer), CARRY-01/02/03
**Avoids:** Pitfall 9 (token/stale reviewer), 11 (stdio = AGY), AF-17
**Không giao:** số cống; không đóng D-16 bằng culvert E2E

### Phase 09: Vector PDF + XLSX evidence (chưa tính m³)
**Rationale:** Rác encoding/trang lạ không được thành khối lượng. Tách J1/J2 classification khỏi compute.
**Delivers:** `op_culvert_evidence_propose/approve` + `op_culvert_xlsx_read`; inventory trang; đề xuất in-scope (1–20 *đề xuất*); phân loại image_table vs vector; nhãn + bbox + raw (kể cả TCVN3); locators typed `culvert_pdf`/`culvert_xlsx`; rotation 270 / CropBox trong audit; dual-open Excel; **không** tim/datum; **không** `get_drawings` mặc định (p.2 ~68k paths). Vector path **không cần** Tesseract.
**Addresses:** TS-PDF-01…04, 06, 07, 09; CP-C01…C04 (vector); TS-REG-02
**Uses:** pymupdf clip text/texttrace; reuse `list_pages`/`mark_region`
**Avoids:** Pitfall 1, 2, 4; AF-02/03; anti-pattern tim-for-rebar
**Implements:** `culvert.py` IR evidence + `culvert_approvals.json` skeleton

### Phase 10: Scan rõ + bảng raster + benchmark OCR có biên
**Rationale:** User đã duyệt scan rõ trong scope. “Optional Tesseract” ≠ hoãn scan. BOQ p.20 mà Excel trích “Trang 20” **không có** trong `get_text()`.
**Delivers:** OCR chỉ khi clip không có text đáng tin / user hỏi / SHX-as-strokes đã rasterize; `vie+eng`, 200–300 dpi, tessdata tường minh; thiếu OCR → `blocked` trên ops scan/OCR/bảng raster; scan mờ/méo → `source_insufficient`; lưới đề xuất + người gõ/xác nhận; metrics coverage **tách** (vùng thử / auto vs typed / lỗi digit-unit lúc review / số sau duyệt). Benchmark trên clip **kỹ sư duyệt**, local, không upload. Twin PNG chỉ diagnostic. Nếu Tesseract trượt cổng đã duyệt → bake-off có điều kiện, không cài lúc research.
**Addresses:** TS-PDF-05, TS-PDF-08; DF-06 khi có scan được giao
**Avoids:** Pitfall 12 (refuse-all, twin-as-scan, zero-denominator); AF-04, AF-14
**Blocker mẫu:** folder hiện **không có** scan rõ; không bịa gói thứ hai

### Phase 11: Culvert takeoff (lăng trụ trước, thép/mối nối sau)
**Rationale:** Toán hạng đã freeze mới được nhân. Cấm AEA.
**Delivers:** `op_culvert_compute`. P1: C30 thân + C8 + đá dăm, công thức có tên, Decimal string, 3 dp *quan sát trên sách mẫu* (chưa đóng profile). P1b: C25/C16 + cờ phạm vi + dòng fudge tách khỏi hình học. P1c: thép **mét**; kg chỉ với bảng kg/m **đã duyệt** (sample `W:X` không phải TCVN). P1d: mối nối đơn vị gốc; title 2×2×2 = discrepancy. Unit gate mm/m; fixture mm/m phải fail-closed.
**Addresses:** TS-CUL-01…08; CP-C05…C07
**Avoids:** Pitfall 5, 6, 7, 8; AF-03, AF-05, AF-10, AF-11, AF-16
**Không:** import `calc.compute_aea`; không `sections.json`

### Phase 12: Đối chiếu + xuất qty/order + audit domain
**Rationale:** Ledger trước golden. Mua hàng sau khi đã thấy design vs takeoff.
**Delivers:** `op_culvert_reconcile` (status match/rounding/scope/method/foreign_sheet/unresolved); export xlsx **tách** khối lượng / đối chiếu / đặt hàng; PDF COM trên sách đầu ra; audit pack culvert; completeness không đòi K95/K98; **không** `assert_official_writable`. Cảnh báo nếu C30 mua là 1043 / 886 / 346 mà chưa có quyết định.
**Addresses:** TS-REC-01…03; TS-OUT-01…05; CP-C08/C09
**Avoids:** Pitfall 8 layer-4, 10; AF-01, AF-06, AF-07, AF-09
**Golden tests:** cho đến CP-C08, test **báo cáo** mâu thuẫn (hàng −157 m³ tồn tại; leftover 2×2 bị cờ; p.20 = `image_table`), **không** `assert G12 == F12`

### Phase 13: Đo PDF trên hold-out + AGY E2E đầy đủ
**Rationale:** Metric sau khi đã có locator; AGY sau khi tool tồn tại. Không gộp vào pytest Phase 09.
**Delivers:** Corpus tách T-V / H-V / H-S / D-R / X-P / C-X; gold dual-human; bảng metric **đo được** hoặc tuyên bố trung thực “extractor shipped, accuracy not demonstrated”; AGY E2E PDF→propose→pause→approve→compute→xlsx/PDF+audit; CLI parity; D-16 vẫn độc lập nếu Phase 08 chưa đóng.
**Addresses:** TS-PDF-08; TS-AGY-01; PROJECT active “độ chính xác PDF…”
**Avoids:** Pitfall 11, 12
**Blocker:** thiếu H-V + H-S độc lập → **không** được claim requirement accuracy

### Phase Ordering Rationale

- Carryover trước để v1.1 không “xong PDF” bằng nợ D-16/stdio.
- Evidence vector trước compute — token rác không thành m³/kg. Vector không phụ thuộc Tesseract.
- Scan/raster **cùng milestone**, không chặn lát C30 từ Excel/nhãn đã duyệt, nhưng **không drop** khỏi v1.1.
- Discrepancy trước freeze golden — nếu không, test đóng băng một cuộc cãi giữa hai ô.
- Export có cổng domain riêng; regression nền vẫn `verify_golden` trên run nền.
- Eval + AGY E2E cuối vì cần tool và (với accuracy) mẫu hold-out. **Định nghĩa** bằng chứng AGY thuộc Phase 08.

### Research Flags

Cần `/gsd-plan-phase --research-phase` (hoặc spike trong phase):

- **Phase 08:** CARRY-03 — đọc code calibration hiện tại; đừng tin review cũ mù. Host AGY registration (ngoài repo).
- **Phase 09:** Profile SHX/ToUnicode/comment **thật** của BVTC KM122 (chưa spike trong research). `find_tables(clip)` trên vài vùng — proposal aid only.
- **Phase 10:** Layout Tesseract Windows + `vie` trên clip đã duyệt; bounded digit/unit/cell error. **Không** survey engine trừ khi trượt cổng.
- **Phase 11:** Quy tắc include/exclude haunch/void/mối nối **từ hồ sơ đã duyệt sau khi giải mâu thuẫn** — không bịa TCVN/NRM2. Bảng kg/m do kỹ sư. Quantize m³ vs kg vs thanh.
- **Phase 13:** Thu thập H-V/H-S; dual annotation; 3/n bound. Host AGY E2E không đóng trong pytest.

Pattern chuẩn (skip research-phase):

- **Phase 12:** openpyxl `Workbook.save` new xlsx (như `write_checking`); envelope ops; MCP tool additive + cập nhật `INTEGRATE_TOOLS`
- Arithmetic Decimal có tên + pytest fixture **copy vào tests**, không live `_Chuan` làm expected

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM | HIGH APIs đã cài / pin; MEDIUM dây Tesseract-via-pymupdf; **không đo** accuracy; tessdata chưa có trên máy |
| Features | HIGH quan sát mẫu; LOW số “đúng” | openpyxl/pymupdf read-only; không có kernel cống trong `src/` |
| Architecture | HIGH as-built; MEDIUM AGY host | Đọc ops/pdfimg/golden_gate; AGY chưa có session trong research |
| Pitfalls | MEDIUM | HIGH cho quote thư viện/MCP/CGPM; LOW TCVN/SoM/kg/m; metric **PROPOSED NOT MEASURED** |

**Overall confidence:** MEDIUM rằng hướng (parallel culvert pipeline, vector-first, Tesseract host cho scan, ledger trước golden, AGY host E2E) là đúng; LOW rằng KM122 đã có đáp án; **không có** cơ sở tuyên bố độ chính xác PDF.

### Gaps to Address

- **Đáp án kỹ sư (CARRY-04):** X-01…X-13 trong FEATURES — C30 1043.150 vs 886.076; C25 cả 2 đầu vs hạ lưu; đá dăm 83.19 vs ghi chú 83.20; plug C16/C8; L=59080 vs 59840 vs 59.08 m; đơn 1043 vs 886 vs 346.055; joint 2×2×2; cao su tấm vs m²; kg/m; vữa M100 / móng giật cấp C25 out-of-list. *Chưa quyết.*
- **CP-C08 policy:** official block vs DRAFT-with-unresolved. *Đề xuất: block official.*
- **Tập trang in-scope** và identity p.21–57. *Đề xuất 1–20, chưa duyệt.*
- **Scan rõ + hold-out:** cần ≥2 PDF vector độc lập (H-V) và ≥2 scan rõ thật (H-S) + dual gold. Twin PNG không thay. Không bịa gói. Thiếu → accuracy **not demonstrated**.
- **OCR backend:** ứng viên Tesseract `vie+eng`; installer/layout chưa verify; không đóng cửa alternative nếu benchmark trượt.
- **Health vs check:** xem bất đồng stack.
- **D-16** trên plot BVHC nền — khác bài bảng cống; không lấy làm điểm số table culvert.
- **Bằng chứng AGY** (list + call + deny/approve/resume + export + parity) là deliverable, không phải ghi chú.
- **Rounding cống:** không copy AEA 2 dp; reverse-engineer sau khi có số đã duyệt.

## Proposed acceptance metrics (cần user duyệt — không phải kết quả đo)

PITFALLS đề xuất hợp đồng đánh giá. **Không dán vào release note như đã đạt.**

**Official / số trả tiền (bắt buộc, không thương lượng 5%):**
- 0 trường critical **accepted** mà sai (value + unit + component) đi vào Excel/PDF official
- 0 hallucination trên trường critical
- 0 discrepancy unresolved trên cổng official (hoặc không gọi là official)
- Tổng sau làm tròn **khớp chuỗi** với bộ tham chiếu kỹ sư đã duyệt — chỉ sau CARRY-04
- Coverage: refuse-all **không** được tính pass; reject blurry là đúng scope, reject mọi BOQ ảnh thì fail TS-PDF-05
- Denominator = 0 → **cannot score**, không phải 100%

**Pre-review extractor (*đề xuất operating point*, chưa đo, cần user approve hoặc đổi):**
- Exactness trên **accepted** fields: ≥ 0.98 hold-out vector (H-V); ≥ 0.95 hold-out clear scan (H-S)
- Silent-wrong trong accepted: ≤ 0.02 H-V; ≤ 0.05 H-S — đây là **rủi ro extractor trước checkpoint**, không phải tỷ lệ cho phép trên hồ sơ ký
- Coverage (attempt/gold-present): ≥ 0.80 H-V; ≥ 0.70 H-S **và** giữ trần silent-wrong (risk–coverage, không chọn coverage 0.1)
- Locator: page ≥ 0.95; bbox IoU 0.5 **hoặc** địa chỉ ô ≥ 0.80 (*IoU 0.5 là operating point đề xuất*)
- Row coverage bảng H-V ≥ 0.90
- Post-review trên field kỹ sư đưa vào official: **1.00** (lệch = lỗi quy trình)
- Cỡ mẫu trung thực: 0 lỗi với bound ~95% 3/n ≤ 2% ⇒ n ≳ 150 accepted critical fields hold-out; báo 3/n cho đến khi đủ. Field trên một typical-detail **không i.i.d.** — báo thêm document-level

**Tách metric (bắt buộc khi báo):**
- Locator đúng ≠ field đúng ≠ unit đúng ≠ component đúng ≠ nonzero denominator
- Extract pre-review ≠ số sau duyệt
- Có lớp chữ trên trang ≠ bảng BOQ semantic (56/57 pages-with-words không phải 56/57 bảng đã đọc)

## Sources

### Primary (HIGH)

- `.planning/PROJECT.md` (v1.1 scope 2026-09-08), `.planning/milestones/v1.0-CARRYOVER.md` (CARRY-01…04)
- As-built: `src/kcs_core/{ops,run,pdfimg,tabular,calc,area,golden,golden_gate,audit,dossier,office,profile}.py`, `src/kcs_cli/main.py`, `src/kcs_mcp/server.py`, `tests/test_kcs_mcp.py`
- Local read-only 2026-09-08: `templates/betong-cong-km122+000/` (PDF counts/API; openpyxl formulas + cached; never saved)
- Installed: pymupdf 1.28.2 APIs present; Tesseract missing (quoted RuntimeError); mcp 1.29.1 in venv; openpyxl 3.1.5; pywin32 312
- v1.0-phases 06/07 UAT/VERIFICATION — stdio ≠ AGY; D-16 `human_needed`

### Secondary (MEDIUM)

- PyMuPDF 1.28.2 docs: text/OCR/page/find_tables/flags
- Autodesk PDFSHX; CGPM 2003 decimal marker; Tesseract ImproveQuality; ICDAR cTDaR; TEDS arXiv:1911.10683; Geifman 2017; Document AI evaluate; MCP spec 2025-06-18 tools
- UB Mannheim Tesseract installer name — **not executed**
- mcp SDK upstream v2 warning — pin stays `<2`

### Tertiary (LOW) / not authority

- ISO 32000-1 §9.10 (unread this run); ISO 129-1 (403); EN 10080 / `d²/162` blogs; NRM2 deduction tables; TCVN unit-mass
- 3/n mnemonic (JAMA 1983 unread; arithmetic OK)
- Competitor Bluebeam/GXD behavior
- Mọi số trong `_Chuan` / đơn đặt hàng / ghi chú “khớp chính xác”

---
*Research completed: 2026-09-08*
*Ready for roadmap: yes (phase suggestions 08–13). Detailed requirements and roadmap **not** user-approved yet.*
