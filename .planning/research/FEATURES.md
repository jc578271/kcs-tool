# Feature Research

**Domain:** Verified vector/clear-scan PDF ingest + box-culvert quantity and material takeoff (KCS Tool milestone v1.1)
**Researched:** 2026-09-08
**Confidence:** HIGH for facts read from `templates/betong-cong-km122+000/` (openpyxl read-only + local PyMuPDF, no upload, no Excel save); MEDIUM for how far v1 PDF tools can be reused; LOW for any numeric “answer” in `_Chuan.xlsx` or for generalization beyond this one 2×(4.0×4.0) m culvert

This file **replaces** the v1 earthwork FEATURES.md that still lives at `.planning/milestones/v1.0-research/FEATURES.md`. Do not treat that archive as the v1.1 backlog. v1 K95/K98 remains a **regression contract**, not a rebuild.

v1.1 boundary (user 2026-09-08): one Windows workstation; AGY (Antigravity) orchestrates CLI + MCP over **one** Python core; vector PDFs and **clear** scans; quantities for culvert concrete C30/C25/C16/C8, reinforcement, crushed-stone bedding, joint materials; design-vs-takeoff reconciliation; Excel/PDF quantity + material + order tables + audit. **Not** a full culvert KCS acceptance-form dossier. Sources stay immutable. No cloud OCR. No nested MCP. `_Chuan.xlsx` is **not** an approved golden.

Traceability, page/cell provenance, fail-closed checkpoints, and the split between **design quantity**, **takeoff quantity**, and **procurement stock** are user-visible product behavior.

## How to read this sample (not a golden)

Approved input set under `templates/betong-cong-km122+000/`:

| File | Bytes | Role in the sample | Authority? |
|------|------:|--------------------|------------|
| `01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` | 11 939 650 | 57-page A3 landscape BVTC plot (1191×842 pt). Mixed vector CAD + 1-bit table images + TCVN3/VNI-garbled SHX text | Drawing evidence. Page identity must be confirmed. **Not** a single-structure PDF. |
| `02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` | 26 856 | Concrete takeoff + BVTC columns + a concrete order sheet | Working book. Filename `_Chuan` is **not** approval. |
| `02 Khoi luong CH KM122+000 (1).xlsx` | 26 822 | Rebar “theo FS”, joint BOM, **and a leftover 2×(2×2) m sheet** | Working book. Contains foreign geometry. |
| `Don_dat_hang_KM122+000_1_sheet.xlsx` | 7 064 | Combined steel / joint / concrete order | Procurement conversion. Numbers are **not** design quantities. |

Workbook identity on `_Chuan.xlsx` `TH.KL Bê tông!A3`:

> HẠNG MỤC: CỐNG HỘP 2X(4.0X4.0)M - KM122+000 (CHIỀU DÀI L = 59.08M - 5 ĐỐT X 11.8M)

PDF page 4 thuyết minh (extractable vector text): khẩu độ 2×(4.0×4.0) m, chiều dài 59.08 m, 5 ống đúc tại chỗ 11.8 m, kích thước bản vẽ là **milimet**, cao độ là **m**. Same page labels body C30, lót C8 10 cm, đá dăm đệm 15 cm, BTXM C16 20 cm + vữa đệm, tường cánh/sân C25.

**There is no culvert kernel in `src/` today** (grep: no cống/rebar/culvert modules). v1 PDF tools (`pdf_pages` … `pdf_volume`) are earthwork calibration + AEA. Culvert maths is a new family.

## Seven jobs that must not be collapsed

A run that “extracts the PDF and dumps a total” is not this product. Keep these as separate user-visible steps:

| Job | What the engineer is doing | Sample evidence | Must not become |
|-----|----------------------------|-----------------|-----------------|
| **J1 Label read** | Read dimensions, material callouts, scales, title-block identity | PDF p.3–6: `BÊ TÔNG THÂN CỐNG C30`, `BÊ TÔNG LÓT C8 DÀY 10CM`, `ĐÁ DĂM ĐỆM DÀY 15CM`, `TL:1/75` / `1/125` / `1/250`; marks `F1-D18, L=10523` | A volume |
| **J2 Table extract** | Pull a BOQ / rebar schedule that is often a **raster image** on the same sheet as vector marks | PDF p.11 image R29 4064×4229 1-bit titled `BẢNG TỔNG HỢP KHỐI LƯỢNG THÂN CỐNG, l=11.80m (ĐỐT GIỮA)`; p.20 three 1-bit images, almost no table text; p.17/32/38 rebar BOQ images | Trusted m³/kg without confirm |
| **J3 Reconcile** | Put BVTC, takeoff, and notes on one row with a reason or `unresolved` | `_Chuan.xlsx` `TH.KL Bê tông` F/G/H/I; `KL.BT C30 Thân cống!C25:I31` | Auto-picking the closer total |
| **J4 Concrete/stone geometry** | L, H, W/area, count, pour split, haunch triangles | `KL.BT C30 Thân cống!C5=11.8, D5=0.6, E5=9.2`, `F5==C5*D5*E5`, `F7==D7*E7/2*C7*4` (300×300 haunch) | Earthwork AEA |
| **J5 Rebar schedule calc** | mark → Ø → count → bar length → n culvert units → **length**; kg only via a **confirmed** kg/m table | `KL thép theo FS!I4==E4*F4/1000*H4`; `S4==XLOOKUP(L4,$W$4:$X$17)` | Hard-coded TCVN unit weights |
| **J6 Joint count / length / area / volume** | Per-joint qty × joint count, native units (kg, thanh 6 m, cái, m, lít, tấm) | `KL mối nối!E5:L11` | Treating ROUNDUP stock as the design qty |
| **J7 Procurement conversion** | Stock length, bar count, waste/round-up, buy unit ≠ takeoff unit | `O4==ROUNDUP(M4/11.7,0)` for Ø≥10; `L6==ROUNDUP(K6/6,0)`; `Don_dat_hang` D8 as kg, D10+ as thanh | Mixing into NT/design totals |

## Feature Landscape

### Table Stakes (Users Expect These)

Missing any of these = the number is a black box, or AGY is a demo.

#### A. Carry-in from v1 (regression, not re-scope)

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| TS-REG-01 | K95/K98 golden still matches after culvert work | Core value of v1 must not rot | MEDIUM | Fixtures `tests/golden/k95_km30620_km30800.json` and `k98_km30087_km30220.json`. Culvert must not reuse GoldenProfile 2 dp as a default for steel/order. |
| TS-REG-02 | Source files stay immutable | Legal records | LOW | Already in core (`verify_sources`, sha256). Culvert PDF/XLSX follow the same run manifest. Never `Workbook.save` on templates. |
| TS-REG-03 | One compute kernel behind CLI and MCP | Same number from chat and tests | MEDIUM | FastMCP tools wrap `kcs_core.ops`. Do not add an AGY-side calculator. |
| TS-REG-04 | Fail-closed checkpoints; missing confirm ≠ 0 | Silent guess is how KCS gets rejected | MEDIUM | Envelope `status/data/artifacts/checkpoints/errors`. Pause, do not traceback. |
| TS-REG-05 | Audit JSON beside every official result | “Where did this number come from?” | MEDIUM | Extend the pack with culvert provenance; do not invent a second audit format. |
| TS-REG-06 | Earthwork PDF ingest still exists | D-16 is unfinished, not deleted | HIGH | Tools already on the server: `pdf_pages`, `pdf_regions`, `pdf_calibration_propose/approve`, `pdf_paths`, `pdf_raster_draft`, `pdf_geometry_propose/approve`, `pdf_join`, `pdf_select_primary`, `pdf_volume`. `pdf_volume` is **AEA over sections** — not a culvert entry point. |
| TS-REG-07 | Human D-16 UAT is a first-class v1.1 item | CARRY-01 | HIGH | `07-UAT.md` still pending. Auto-run reviewer `jc578271` is **not** engineer sign-off. Close it with a real human, or keep it explicitly open. Do not relabel it passed. |

#### B. Verified PDF (vector + clear scan)

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| TS-PDF-01 | Page inventory with identity proposal | A 57-page file is not “the KM122+000 culvert” | MEDIUM | Reuse `pdf_pages`. Add title-block / sheet-name / station / structure proposal. PDF p.1 garbled cover `CèNG HéP KM122+000`; p.3 tail `CỐNG HỘP KM122+000, BxH=2x(4.0x4.0) BỐ TRÍ CHUNG(1/3)`; p.51 tail `CỐNG HỘP DG122-1 KM0+024.94` + `THÂN HẦM`; p.21 `BẢN DẦN 4M`; p.42 **0 words**, 3 images. |
| TS-PDF-02 | In-scope page set is a confirmed list | Mixing hầm / DG122-1 / 4 m beam into KM122+000 totals is a payment error | MEDIUM | Default proposal: pages 1–20 look like the named 2×4×4 KM122+000 set (chung 1/3–3/3, cốt thép thân 1/7–7/7, tường cánh, sân, BOQ p.20). Pages 21–57 include other structures. Engineer confirms the set. |
| TS-PDF-03 | Label proposals with page + bbox + raw string | J1 | HIGH | Vector text exists for materials and many dimensions. Keep the raw string (including garbled TCVN3) plus a normalized proposal. Never treat encoding repair as truth. |
| TS-PDF-04 | Classify each region: vector text / vector path / 1-bit image table / empty scan | Coverage, not a binary “can read / refuse all” | MEDIUM | BOQ pages 11, 14, 17, 20, 32, 38 are **image tables** (1-bit, thousands of px). Marks beside them are vector (`F2-D25, L=22351`). A tool that only reads `get_text` will miss the numbers the Excel notes cite as “Trang 11, 14, 20”. |
| TS-PDF-05 | Table-region propose + human typed/confirmed grid | J2 | HIGH | Reuse the `pdf_raster_draft` **untrusted proposal** pattern. AGY/vision may propose a grid; it does not authorize compute. Clear scans of the same tables are in scope; blurry/skewed scans halt. |
| TS-PDF-06 | Garbled or low-confidence text is a checkpoint | TCVN3 (`ThÐp m¹ kÏm`, `cèt thÐp`) is normal on this plot | MEDIUM | Same rule as v1: low confidence = missing, not a default. |
| TS-PDF-07 | Unit and scale confirm per region | Sheet note: mm vs m; many scales on one page | MEDIUM | PDF p.4: `KÍCH THƯỚC TRONG BẢN VẼ LÀ MILIMET, RIÊNG CAO ĐỘ GHI LÀ M`. Excel takeoff is metres (`11.8`, `0.6`, `9.2`). p.3 also has `L=59080` and `L=59840` on the same sheet — do not pick. |
| TS-PDF-08 | Extraction coverage metrics | User asked for accuracy **without** passing by refusing every hard page | MEDIUM | Report separately: (a) regions attempted, (b) auto-extracted vs human-typed, (c) digit/unit errors found at review, (d) post-approve quantities. Do not use model “confidence” as the score. |
| TS-PDF-09 | No upload; work copy under the run | Explicit constraint | LOW | PyMuPDF locally. Raster PNG twins stay in `run/work`. |

#### C. Culvert quantities (this sample, configurable inputs)

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| TS-CUL-01 | Member takeoff: length × thickness × width/area × count, with named formula | That is how `_Chuan.xlsx` is built | MEDIUM | C30 nắp: `F9==C9*D9*E9` then `H9==F9*G9`. Haunch: `F7==D7*E7/2*C7*4` (four 300×300 triangles). Walls ×3. Decimal; display format on this book is `#,##0.000` (3 dp), **not** earthwork 2 dp. |
| TS-CUL-02 | C30 body members | User-approved material | MEDIUM | Rows: bản nắp, bản sườn (tường+vát), bản đáy, chân khay (2 biên), tường đầu (2 biên). Pour split “lần 1 / lần 2” is construction sequencing — keep it in the working sheet, do not let it replace member totals. |
| TS-CUL-03 | C25 wing walls + apron as **scoped ends** | User-approved material | HIGH | Sample takeoff sheet is **hạ lưu only** (`KL.BT C25 Đầu cống!A4`, `H13=50.1763`) while `TH.KL Bê tông!J17` says `16.30m³ cả 2 đầu` and `J18` says `84.09m³ cả 2 đầu`. Feature = compute the confirmed scope and **flag** the both-ends note. Do not silently double. |
| TS-CUL-04 | C16 gia cố | User-approved material | MEDIUM | Main slabs `20 cm × 7.93 × 20` and `25 cm × 12.18 × 10`. Rows `KL.BT C16 Gia cố!F6` and `F10` are **0.01 m³ fudge** “to match BVTC”. Surface as adjustment rows, not geometry. |
| TS-CUL-05 | C8 lót 10 cm | User-approved material | MEDIUM | Body: `11.8 × 0.1 × 9.4 × 5 = 55.46`. Head: includes `F11=-3.315` “điều chỉnh theo phạm vi lót thực tế”. Same rule as C16 fudge. |
| TS-CUL-06 | Đá dăm đệm 15 cm | User-approved material | LOW | `KL.BT C8 Lót móng!C16:H16` → `11.8 × 0.15 × 9.4 × 5 = 83.19` with note I16 `83.20 m³`. Different column, different rounding, **not** a license to rewrite 83.19. |
| TS-CUL-07 | Rebar **length** from a confirmed schedule; mass only with a confirmed kg/m table | User-approved material | HIGH | `KL thép theo FS` rows 4–49: `I = count * length_mm/1000 * n_ck`. Column C (ký hiệu) is mostly empty — marks live on the PDF (`F1-D18`, `H5-D16`). Do **not** ship TCVN/AISC unit weights as product defaults. The sample lookup `W4:X17` (D6=0.222 … D40=9.86 kg/m) is **workbook data**, not an approved standard. |
| TS-CUL-08 | Joint materials in native units | User-approved material | HIGH | `KL mối nối`: thép xoắn D8 **kg**; D25 mạ kẽm **thanh 6 m**; ống D42,2/38,2 **thanh 6 m**; nắp D48,2/44,2 **cái**; W200 **m**; bitum **lít**; cao su 20 mm **tấm 1,2×2,4**. PDF p.5 vector: `D25, L=1000`, `D42.2/38.2mm, L=515mm`, bitum, nắp. Title `C4=Cống 2x2x2 Km122+000` is the **wrong size** — treat as a discrepancy, not a second product. |
| TS-CUL-09 | Stay on this culvert type + configurable inputs justified by evidence | User: not all culvert types / not a form designer | LOW | Inputs: n đốt, L đốt, khẩu độ, thickness, joint count, kg/m table, stock length. Do not build a generic culvert library in v1.1. |
| TS-CUL-10 | Observed-but-out-of-list materials are listed, not computed | Honesty | LOW | PDF p.3–4 vữa đệm M100 2 cm; Excel `J21` “kèm vữa đệm 12.69m³”, `J22` “3.19m³”. Thuyết minh p.4 also “móng cống giật cấp C25”. Not in the approved v1.1 material list. Show as `observed_out_of_scope` until the engineer adds them. |

#### D. Reconciliation, outputs, AGY

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| TS-REC-01 | Row-level BVTC vs takeoff vs delta vs note vs status | The `_Chuan` TH.KL sheet **is** this feature, including its contradictions | MEDIUM | `H=G-F`, `I=H/F`. Status ∈ {match, rounding, scope, method, foreign_sheet, unresolved}. |
| TS-REC-02 | Do not auto-resolve material contradictions | CARRY-04 | LOW | C30 thân F12/G12 = **1043.150 vs 886.076** (−157.074, −15.1%). Bản sườn F8/G8 = **446.05 vs 283.2**. Note I29: “BVTC tính theo hệ số mở rộng chéo hoặc tiết diện quy ước” is a **hypothesis in a cell**, not a verdict. |
| TS-REC-03 | Procurement conversion is a **different table** | Buy unit ≠ NT unit | MEDIUM | Steel: `ROUNDUP(total_m / 11.7, 0)` for Ø≥10; D8 stays kg (`Don_dat_hang!F9=927.334`). Joints: `ROUNDUP(m / 6, 0)` for 6 m bars/pipe. Concrete order in `_Chuan` `Đơn đặt hàng Bê tông!F9` pulls **BVTC F12=1043.15**, not takeoff 886.076. `Don_dat_hang!F26=346.055` is the leftover **2×2** C30 total (see contradictions). Both policies exist; neither is golden. |
| TS-OUT-01 | Quantity Excel (working) | Engineers check members before any order | MEDIUM | New file under the run. Clone-from-template is OK if the template is a **copy**. Do not write sources. |
| TS-OUT-02 | Reconciliation Excel | Design vs takeoff | MEDIUM | Same grain as `TH.KL Bê tông` + steel/joint sections. Unresolved rows stay visible. |
| TS-OUT-03 | Material / order Excel | Procurement | MEDIUM | Separate sheet/book. Label every qty `design`, `takeoff`, or `stock`. |
| TS-OUT-04 | PDF of those tables | What gets emailed/printed | MEDIUM | Excel COM `ExportAsFixedFormat` on the **output** workbook. Not a KCS NT package. |
| TS-OUT-05 | Audit JSON | Reconstruct the number | MEDIUM | Source hashes, page/bbox or sheet/cell, formula string, rounding, reviewer, in-scope page set, kg/m table version. |
| TS-AGY-01 | AGY actually discovers and uses the tools | User-added acceptance; CARRY-02 | HIGH | Listing 24 tools from a Python stdio client (Phase 06 UAT) is **protocol** evidence, not AGY evidence. See “Exact AGY acceptance” below. |
| TS-AGY-02 | Vietnamese I/O; keep original strings | Dossier language | LOW | PYTHONUTF8=1. Do not round-trip TCVN3 through cp1252. |

### Differentiators (Competitive Advantage)

Worth building only if they serve verifiable culvert numbers + PDF provenance. Most wait until the vertical slice is green.

| ID | Feature | Value Proposition | Complexity | Notes |
|----|---------|-------------------|------------|-------|
| DF-01 | Per-row provenance (PDF page/bbox **or** Excel cell + formula) | Civil/Bluebeam emit a total; this tool emits a reconstructable trail | MEDIUM | v1.1 ship. Table-stakes internally (TS-OUT-05). |
| DF-02 | Explicit design / takeoff / stock columns | Stops the 1043 vs 886 vs 346 class of error | LOW | v1.1 ship. |
| DF-03 | Coverage scoreboard instead of “AI confidence” | Honest accuracy claim | MEDIUM | v1.1 ship at least as JSON; a pretty UI can wait. |
| DF-04 | AGY checkpoint runner on the real host | The engineer already works in Antigravity | HIGH | Acceptance criterion, not a second kernel. |
| DF-05 | Dual CLI/MCP same culvert kernel | Tests without AutoCAD | MEDIUM | v1.1. |
| DF-06 | Clear-scan twin of a raster BOQ page | Unlocks p.20-class tables | HIGH | Need an **approved** scan; none is in the folder today. |
| DF-07 | Batch more culverts / 2×2 / hầm | Same engine | HIGH | Only after KM122+000 2×4×4 is approved. The leftover 2×2 sheet and DG122-1 pages are **temptation**, not scope. |
| DF-08 | Full culvert KCS NT XLSM (PYC/NT/KT…) | Familiar package | HIGH | Explicitly out of v1.1. |
| DF-09 | Civil 3D corridor/culvert solids | “We’re in C3D” | HIGH | Out of scope. |
| DF-10 | Auto steel-grade / TCVN unit-weight pack | Fewer clicks | LOW | Anti-feature until an engineer-approved table is a project input. |

### Anti-Features (Commonly Requested, Often Problematic)

| ID | Feature | Why Requested | Why Problematic | Alternative |
|----|---------|---------------|-----------------|-------------|
| AF-01 | Treat `_Chuan.xlsx` / “khớp chính xác” as golden | Filename sounds approved | F12/G12 disagree by 157 m³; I16 says 83.20 while H16 is 83.19; C16/C8 contain 0.01 and −3.315 plugs | Freeze golden only after TS-REC + human decisions |
| AF-02 | One grand total from the 57-page PDF | “Just read the BVTC” | File contains KM122+000, DG122-1 KM0+024.94 hầm, bản dầm 4 m, and a 0-word scan page | Confirmed page set (TS-PDF-02) |
| AF-03 | `pdf_volume` / AEA for culvert m³ | Reuse v1 | AEA is earthwork stations. Culvert is prisms + counts | New takeoff ops |
| AF-04 | Silent OCR / cloud vision as truth | Skip the click | Payment digits; TCVN3 already garbles vector text; BOQ is 1-bit images | Propose → human confirm (J1/J2) |
| AF-05 | Infer kg/m, lap, waste, grade (CB300→Ø) from “standards” | Complete the steel table | Not in the approved input; would launder a guess into kg | Confirmed project table; missing kg stays length-only |
| AF-06 | ROUNDUP 11.7 m / 6 m as design quantity | Matches the order sheet | That is stock. Design length is column I/M | TS-REC-03 split |
| AF-07 | Fill culvert NT/PYC XLSM in v1.1 | “While we’re in Excel” | User excluded full KCS culvert dossiers | Quantity + recon + order tables |
| AF-08 | Generic KCS / culvert form designer | One engine for every BGTVT form | v1 already learned leftover sheets and `#REF!` | Clone the **output** workbooks we emit, not MOT forms |
| AF-09 | Use leftover `KL BT.C30 thân cống` (2×2×2 KM122+200) | It’s in the same xlsx | A1 literally `2X(2X2)M KM122+200`; its H22 ≈ **346.055 m³** — the number sitting in `Don_dat_hang!F26` | Exclude with a named discrepancy |
| AF-10 | Auto-double C25 “cả 2 đầu” | Note text says 16.30 / 84.09 | Takeoff geometry is hạ lưu; doubling without a confirmed thượng lưu model invents m³ | Flag scope; wait |
| AF-11 | Treat 0.01 m³ / −3.315 plugs as measured geometry | Makes SUM match BVTC | They are matching fudge | Adjustment rows with source “plug to cited BVTC” |
| AF-12 | Overwrite source PDF/XLSX | “Fix the Chuan file” | Destroys the record | Output copies |
| AF-13 | Nested MCP (KCS → AutoCAD/Excel MCP) | Convenience | Fragile, two maths | AGY calls each server; core may use Excel COM for **output** workbooks |
| AF-14 | Pass accuracy by refusing every raster table | Easy “no errors” | User: coverage is in scope; p.20 **is** the cited BVTC BOQ | Raster-table workflow + metrics |
| AF-15 | Web app / cloud OCR / Civil 3D compute | Familiar SaaS or C3D | Out of PROJECT.md | Local CLI + MCP + AGY |
| AF-16 | Apply earthwork 2 dp ROUND_HALF_UP to steel kg and 11.7 m bars | One rounding module | This book uses 3 dp on concrete, ROUNDUP on bars, mixed kg/tấn | Per-family rounding, documented from the approved set — **after** that set exists |
| AF-17 | Count agent auto-reviewer `jc578271` as human UAT | Green dashboard | CARRY-01/02 forbid it | Real engineer checkpoint |

## Human-review checkpoints and failure behavior

These are features. A run that skips them is not v1.1.

| ID | When | User must confirm | On reject / missing | On pass |
|----|------|-------------------|---------------------|---------|
| CP-C01 | Ingest | File list, hashes, “this is culvert KM122+000 2×4×4, not earthwork AEA” | Abort | Lock sources |
| CP-C02 | PDF pages | In-scope page ids + structure name + station | Foreign pages excluded by name, not silently dropped from a total | Frozen page set in audit |
| CP-C03 | Labels (J1) | Material, dimension, unit, scale per region | Region stays `unconfirmed`; no compute from it | Freeze raw text + bbox + normalized value |
| CP-C04 | Tables (J2) | Grid values from vector **or** typed from raster/clear scan | Table unused | Freeze grid + source kind (`vector`/`image`/`typed`) |
| CP-C05 | Geometry inputs (J4) | L, thicknesses, counts, which ends (hạ/thượng) | Member omitted from approved totals | Freeze member recipe |
| CP-C06 | Rebar (J5) | Marks ↔ rows, kg/m table **or** length-only | Mass blank; length may still stand | Freeze schedule |
| CP-C07 | Joints (J6) | Joint counts (sample F12=4, R12=2), units | Joint family omitted | Freeze BOM |
| CP-C08 | Reconcile (J3) | Each delta: accept-as-unresolved, or record engineer decision | Official export blocked **or** export marked DRAFT with unresolved list (product must pick one rule and keep it) | Freeze reference set |
| CP-C09 | Outputs | Quantity / recon / order are the right family | Do not promote | Copies + PDF + audit |
| CP-C10 | AGY | Human reviewer on the host, not a seeded string | UAT stays pending | Evidence pack |

Failure rules (testable):

1. Any CP unanswered → `status=blocked` with the missing field named, not a traceback, not a guessed number.
2. Unresolved members contribute **nothing** to approved totals and appear on an exception list (not 0.00 pretending to be measured).
3. Raster table with no typed grid → J2 missing, even if nearby vector marks parsed.
4. CLI and MCP refuse official Excel/PDF without the same tokens.
5. Golden compare is **off** until CP-C08 produces an engineer-approved reference set. Until then, tests assert discrepancies are *reported*, not that G12 equals F12.

## Feature Dependencies

```
TS-REG-02 immutability
    └──requires──> CP-C01

TS-PDF-01 pages
    └──requires──> TS-REG-06 pdf_pages (reuse)
TS-PDF-02 in-scope set
    └──requires──> TS-PDF-01 + CP-C02
TS-PDF-03 labels (J1)
    └──requires──> TS-PDF-02
TS-PDF-05 tables (J2)
    └──requires──> TS-PDF-04 classify + pdf_raster_draft pattern
TS-CUL-01..06 geometry takeoff (J4)
    └──requires──> CP-C05; inputs from J1 and/or confirmed Excel — not from AEA
TS-CUL-07 rebar (J5)
    └──requires──> J2 schedule or confirmed Excel rows + optional kg/m table
TS-CUL-08 joints (J6)
    └──requires──> J1 joint details (p.5) and/or confirmed `KL mối nối` inputs
TS-REC-01 reconcile (J3)
    └──requires──> J4/J5/J6 + cited BVTC cells/pages
TS-REC-03 procurement (J7)
    └──requires──> J5/J6/J4 totals; ──conflicts──> writing stock into design columns
TS-OUT-*
    └──requires──> CP-C08/CP-C09
TS-AGY-01
    └──requires──> tools that exist on the server AGY lists; ──conflicts──> stdio-script-as-AGY
TS-PDF-05 raster tables
    └──conflicts──> AF-14 refuse-all
TS-CUL-01 prisms
    └──conflicts──> AF-03 pdf_volume AEA
TS-REC-02 open contradictions
    └──conflicts──> AF-01 _Chuan-as-golden
v1.1 quantity+order tables
    └──conflicts──> AF-07 full culvert NT dossier
```

### Dependency Notes

- **Labels and tables are different parsers.** p.4 C30/C8/C16 callouts are J1. p.20 BOQ is J2 (image). Excel “BVTC Trang 20” cannot be auto-filled from `page.get_text()`.
- **Takeoff can start from confirmed Excel dimensions** while PDF table extract is still being built — but then the Excel values are *inputs*, not proof the PDF was read.
- **Rebar kg depends on a table the engineer owns.** Length does not.
- **Procurement depends on takeoff (or design) but must not overwrite it.**
- **AGY acceptance depends on tools being listed in the host**, not on pytest.

## MVP Definition

### Minimum vertical slice (v1.1 launch)

One culvert, one PDF, one honest recon, one AGY pass. Not every member, not every page, not NT forms.

1. **TS-REG-01…05, TS-REG-07** — do not break earthwork; D-16 human UAT is scheduled, not swept.
2. **TS-PDF-01, TS-PDF-02, CP-C02** — AGY lists pages; engineer confirms KM122+000 pages vs foreign sheets.
3. **TS-PDF-03 + TS-PDF-04** — propose material/dimension labels on p.3–6 with bbox; classify p.11/14/20 as image tables (do not invent 1043.15 from text that is not there).
4. **TS-CUL-01, TS-CUL-02, TS-CUL-05, TS-CUL-06** — C30 body + C8 pad + đá dăm from **confirmed** dimensions (PDF labels and/or Excel recipe after CP-C05).
5. **TS-REC-01, TS-REC-02** — emit F/G/H/I style recon including C30 1043.150 vs 886.076 as **unresolved**.
6. **TS-OUT-01, TS-OUT-02, TS-OUT-05** — quantity + recon Excel copies + audit. Order sheet can be a stub that **refuses** to copy `Don_dat_hang!F26=346.055` without a warning.
7. **TS-AGY-01, TS-REG-03** — real AGY session, same numbers as CLI.

Then, still inside v1.1 but after the slice is green:

8. C25/C16 with scope flags (TS-CUL-03, TS-CUL-04).
9. Rebar length + optional confirmed kg/m (TS-CUL-07) + joint BOM (TS-CUL-08).
10. Procurement table with stock ROUNDUP clearly labeled (TS-REC-03, TS-OUT-03, TS-OUT-04).
11. Raster/clear-scan table extract for p.20/p.11 (TS-PDF-05, TS-PDF-08) so BVTC cited numbers can be *traced*, not only re-typed from `_Chuan` F column.

### Launch With (v1.1)

- [ ] TS-REG-* regression + D-16 human path
- [ ] TS-PDF-01…04, TS-PDF-06…09 page identity, labels, classification, coverage, no upload
- [ ] TS-CUL-01,02,05,06 C30/C8/stone prisms
- [ ] TS-REC-01,02 recon without auto-pick
- [ ] TS-OUT-01,02,05
- [ ] TS-AGY-01, TS-AGY-02
- [ ] CP-C01…C05, C08…C10

### Add After the slice is trusted (still v1.1 if time)

- [ ] TS-CUL-03 C25 with hạ vs both-ends discrepancy
- [ ] TS-CUL-04 C16 + fudge rows
- [ ] TS-CUL-07 rebar
- [ ] TS-CUL-08 joints
- [ ] TS-REC-03 / TS-OUT-03 / TS-OUT-04 procurement + PDF print
- [ ] TS-PDF-05 raster/clear-scan grids
- [ ] DF-06 only when a clear-scan twin is supplied

### Future (v1.2+)

- [ ] DF-07 other culvert sizes / hầm / 2×2 — trigger: second **approved** package, not the leftover sheet
- [ ] DF-08 full culvert KCS NT forms — trigger: user re-opens scope
- [ ] DF-09 Civil 3D objects — not until 2D/PDF path is trusted
- [ ] Đắp K95/K98 around the culvert from this PDF — already a v1 earthwork problem; do not mix into culvert m³

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| TS-REG-01 K95/K98 regression | HIGH | MEDIUM | P1 |
| TS-REG-07 D-16 human UAT | HIGH | MEDIUM | P1 |
| TS-PDF-01/02 page identity | HIGH | MEDIUM | P1 |
| TS-PDF-03/04 labels + classify | HIGH | HIGH | P1 |
| TS-CUL-01/02/05/06 C30/C8/stone | HIGH | MEDIUM | P1 |
| TS-REC-01/02 recon | HIGH | LOW | P1 |
| TS-OUT-01/02/05 | HIGH | MEDIUM | P1 |
| TS-AGY-01 real AGY | HIGH | MEDIUM | P1 |
| TS-PDF-05 raster tables | HIGH | HIGH | P1 (capability) / after label+prism slice |
| TS-CUL-07 rebar | HIGH | HIGH | P1 after C30 recon |
| TS-CUL-08 joints | HIGH | MEDIUM | P1 after C30 recon |
| TS-CUL-03/04 C25/C16 | HIGH | MEDIUM | P1 after scope flags designed |
| TS-REC-03 / TS-OUT-03 order | HIGH | MEDIUM | P1 but **after** design/takeoff split is visible |
| DF-07 more culvert types | MEDIUM | HIGH | P3 |
| DF-08 NT dossier | MEDIUM | HIGH | P3 (out of milestone) |
| AF-* | — | — | Do not build |

**Priority key:** P1 must have for v1.1; P2 after one approved reference set; P3 later milestone.

## Atomic user-centered requirement candidates

Roadmap fodder (one user action each):

1. As a KCS engineer, I confirm the KM122+000 source files by hash and get a run that cannot rewrite them.
2. As a KCS engineer in AGY, I see the KCS tools listed by the host and can invoke them without a hand-written stdio script.
3. As a KCS engineer, I mark which PDF pages belong to cống hộp 2×(4.0×4.0) KM122+000 and which belong to other structures in the same file.
4. As a KCS engineer, I accept or correct proposed material/dimension labels with page and bbox shown.
5. As a KCS engineer, I am told when a “bảng khối lượng” is an image, and I type/confirm its grid before it enters maths.
6. As a KCS engineer, I confirm metres vs millimetres and the scale of the region I am reading.
7. As a KCS engineer, I get C30/C8/đá dăm member m³ from named formulas and counts, not from a single black-box total.
8. As a KCS engineer, I see BVTC vs takeoff vs delta on each member, including the C30 −157 m³ row, without the tool “fixing” it.
9. As a KCS engineer, I get C25/C16 only for the ends and thicknesses I confirmed, with notes about “cả 2 đầu” left unresolved if I did not confirm the other end.
10. As a KCS engineer, I get rebar **metres** from a confirmed schedule; kilograms appear only if I confirmed a kg/m table.
11. As a KCS engineer, I get joint quantities in the units on the joint sheet, with 4+2 joint counts confirmed.
12. As a KCS engineer, I get a separate order table where 11.7 m bars and 6 m pipes are stock, and I am warned if C30 buy qty is 1043, 886, or 346.
13. As a KCS engineer, I export quantity, reconciliation, and order workbooks plus PDF and audit, all as new files.
14. As a KCS engineer, I can tell extraction quality (pages/tables needing edits) apart from post-approve totals.
15. As a KCS engineer, I still get the same K95/K98 golden numbers as v1.

## Approved reference-set process (before any “golden test”)

Do this in the product, not in a researcher memo:

1. Lock source hashes (PDF + three XLSX).
2. Confirm in-scope PDF pages (proposed: 1–20 for this 2×4×4; engineer may trim).
3. For every number that will become a test expected value, store `{kind, value, unit, source: {file, page|sheet, bbox|cell, formula?}, decision}`.
4. List contradictions (next section) as `unresolved` unless the engineer writes a decision.
5. Only then freeze `tests/golden/culvert_km122.json` (or similar) from **those decisions**.
6. Filename `_Chuan` never appears as a reason in that JSON.

Until step 5, automated tests assert **reporting** (the −157.074 row exists; leftover 2×2 is flagged; p.20 is `image_table`), not numeric equality to 1043.150 or 886.076.

## Exact AGY acceptance (not optional)

A v1.1 feature is **not done** if only pytest and a stdio harness pass.

**Done looks like:**

- KCS MCP is the server AGY is configured to load (same core as CLI).
- In an AGY session, the agent **lists** the culvert/PDF tools from the host (not from memory).
- The agent starts a run on the KM122+000 files, proposes pages/labels, **stops** for human approval, then computes and writes output copies.
- Checkpoints name the missing field in Vietnamese-capable text.
- CLI on the same run directory reproduces the same Decimal strings.
- Evidence is an AGY log/screenshot/session artifact. Phase 06’s Python client listing 24 tools remains valid **protocol** evidence and is **insufficient** AGY evidence (CARRY-02).
- Reviewer identity is a human the engineer recognizes. `jc578271` from the D-16 auto-run does not count.

**Not done:** unit tests of `op_pdf_*`; a local script that speaks MCP stdio; an agent filling `--approve-*` itself.

## Independent examples required to claim accuracy / generalization

Do **not** invent a second approved package. State the gap:

| Claim you want to make | What exists today | What you still need |
|------------------------|-------------------|---------------------|
| “We can read vector labels on this BVTC” | PDF p.3–6, 8–16, 18 have extractable marks/dims | Engineer-confirmed subset of those labels (CP-C03) |
| “We can read BVTC BOQ totals from Trang 20” | p.20 is 1-bit images; `get_text` is title-block only | Either typed grid from the engineer, or a **clear scan/PNG twin of p.20** plus confirmation. Not in the folder. |
| “We can read rebar BOQ tables” | p.11/14/17/32/38 are images; marks beside them are vector | Same as above for at least one middle-span and one wing-wall table |
| “Clear scans work” | v1 raster_draft path exists; this folder has no scan | One clear scan of a table page **and** one of a section, with human answers. Blurry/skewed remains out of scope. |
| “Numbers generalize to other culverts” | Leftover 2×2 sheet + DG122-1 pages are **contaminants**, not extra goldens | A second engineer-approved culvert package. Until then, claim only KM122+000 2×(4.0×4.0). |
| “Earthwork PDF is accepted” | D-16 auto-run only | CARRY-01 human UAT on the BVHC plot, not this culvert PDF |

## Competitor Feature Analysis

| Feature | Manual CAD+Excel (current) | PDF takeoff tools (Bluebeam-class) | Civil 3D / GXD | Our approach |
|---------|----------------------------|------------------------------------|----------------|--------------|
| Geometry | Type L×W×H from paper | Scale polyline / area on PDF | Solids / corridor | Confirmed dimensions + named prism formulas; no AEA |
| PDF tables | Re-type | OCR + click | N/A | Classify image vs vector; propose; human grid |
| Rebar | FS sheet + ROUNDUP | Count marks | Rebar CAD | Schedule rows; kg/m is a project table |
| Design vs buy | Mixed in one xlsx (this sample already mixed) | Usually one qty | Material lists | Three families: design, takeoff, stock |
| KCS NT culvert forms | Fill XLSM by hand | Not their job | GXD macros | **Out of v1.1** |
| Trust | Engineer is the audit | Software total | Macro total | Halt + provenance + AGY checkpoint |
| Scope | Everything, slowly | Many drawing types | Earthwork+ | **This 2×4×4 sample + configurable inputs** |

MEDIUM for vendor behavior (v1 archive + generic market shape). HIGH for “what this sample already does by hand”.

## Evidence catalog (local citations)

### Concrete (`_Chuan.xlsx`)

| Item | Where | What |
|------|-------|------|
| Identity | `TH.KL Bê tông!A3` | 2×(4.0×4.0), L=59.08 m, 5×11.8 m |
| Columns | `A5:J5` | BVTC F vs bóc tách G vs chênh H vs tỷ lệ I vs tham chiếu J |
| C30 nắp | F7=271.4, G7=`H9+H19` of C30 sheet | Match note J7 `54.28×5` |
| C30 sườn | F8=446.05, G8=sum of wall+haunch H cells | **−162.85** |
| C30 đáy | F9=325.7, G9=`H5+H14` | −0.02 |
| C30 extras | F10=0, G10=chân khay; F11=0, G11=tường đầu | Takeoff-only members |
| **C30 cộng** | **F12=SUM F7:F11, G12=SUM G7:G11** | **1043.150 vs 886.076** (cached); J12 `BVTC Trang 20 mục A.I.2` |
| C8 thân | F14=55.45, G14=`KL.BT C8 Lót móng!H6` | 55.46 takeoff |
| C25 | F17=8.15, F18=42.04; J17/J18 both-ends notes | Takeoff sheet hạ lưu only |
| C16 | F21=31.73, F22=30.46 | Includes 0.01 plugs in detail sheet |
| C8 đầu | F25=21, G25=`H12` | Includes −3.315 plug |
| Grand | F27/G27 | 1231.98 vs 1074.85 |
| Order-from-BVTC | `Đơn đặt hàng Bê tông!F9==TH.KL!F12` | Buys **1043.15** C30 |

C30 recipe (same file, `KL.BT C30 Thân cống`): `C5=11.8 D5=0.6 E5=9.2`; walls `*3`; haunch `/2*4`; biên G=2, giữa G=3; chân khay `E17==(0.5+0.7)*0.35/2`. Display `#,##0.000`.

Đá dăm: `KL.BT C8 Lót móng!H16==F16*G16` with `C16=11.8 D16=0.15 E16=9.4 G16=5` → 83.19; I16 text claims 83.20.

### Rebar + joints (`02 Khoi luong CH KM122+000 (1).xlsx`)

| Item | Where | What |
|------|-------|------|
| Length | `I4==E4*F4/1000*H4` | count × mm × n_ck |
| Mass | `N4==M4*S4/1000`, `S4==XLOOKUP` to `W4:X17` | **Sample lookup only** |
| Stock bars | `O4==IF(L4>=10,ROUNDUP(M4/11.7,0),"")` | Procurement |
| Partial kg sum | `T12==SUM(T4:T11)` | Not a full-book total |
| Leftover geometry | `KL BT.C30 thân cống!A1` | `2X(2X2)M KM122+200`; 4×11.8 m + 2×10.1 m; reconstructed H22 ≈ **346.05525 m³** |
| Joint title | `KL mối nối!C4` | `Cống 2x2x2 Km122+000` vs header box culvert |
| Joint counts | `Q12=4`, `R12=2` | Body joints / body–wing |
| Stock 6 m | `L6==ROUNDUP(K6/6,0)` | D25 mạ kẽm, ống |
| Unit clash | D11 `Tấm (1,2x2,4)m` vs D18 `m2` | Same cao su line |

### Order (`Don_dat_hang_KM122+000_1_sheet.xlsx`)

`F9=927.334` kg D8 (= `T4`); `F10=29` thanh D10 (= `O10`); … `F16=1045` thanh D25 (= `O5`); joints `F18:F24` match `L5:L11`; **`F26=346.055` m³ C30** = leftover 2×2 total, **not** 1043.15 or 886.076.

### PDF (`01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf`)

| Page (1-based) | Drawings / images / words | User-visible content |
|----------------|---------------------------|----------------------|
| 1 | 11 / 0 / 3 | Garbled cover |
| 2 | 68642 / 23 / 542 | Plan; `get_drawings` is expensive — clip to region |
| 3 | 3301 / 1 / 559 | Bố trí chung 1/3; C30/C8/C16/C25 labels; `L=59080` **and** `L=59840` |
| 4 | 2504 / 0 / 595 | Sections; mm-vs-m note; 59.08 m; 5×11.8 m |
| 5 | 8810 / 2 / 372 | Joint details; 1-bit images; D25/D42.2/nắp/bitum |
| 6 | 2167 / 0 / 409 | Wing/apron dimensions |
| 11 | 2180 / 1 / 265 | Vector marks + **image** BOQ đốt giữa l=11.80 m |
| 14 | 2313 / 1 / 299 | Same for đốt biên |
| 17 | 1770 / 1 / 156 | Image BOQ tường cánh hạ lưu |
| 20 | 1769 / 3 / 157 | Image BOQ toàn cống — the sheet Excel cites as Trang 20 |
| 21–30 | mixed | Includes bản dầm 4 m and other details |
| 32, 38 | ~4500 dwg / 1 img / **10 words** | Image-only rebar BOQ thượng/hạ lưu |
| 42 | 4840 / 3 / **0** | No extractable text |
| 51, 57 | — | **DG122-1 KM0+024.94** / thân hầm / other BOQ |

Fonts are mostly embedded `TT####o00` (SHX-like) plus Helvetica title blocks. Encoding repair is J1, not maths.

## Contradictions that need a human, not a default

| ID | Observation | Do not |
|----|-------------|--------|
| X-01 | C30 BVTC 1043.150 vs takeoff 886.076 (`TH.KL Bê tông!F12/G12`) | Pick a winner; scale walls to match 89.21×5 |
| X-02 | Bản sườn 446.05 vs 283.2; note I29 is speculation | Encode “hệ số mở rộng chéo” as a formula |
| X-03 | C25 notes “cả 2 đầu” vs hạ-lưu-only takeoff | Auto-double |
| X-04 | Đá dăm 83.19 vs note 83.20 | Rewrite H16 |
| X-05 | C16 0.01 and C8 −3.315 plugs | Treat as measured |
| X-06 | PDF p.3 `L=59080` vs `L=59840` vs Excel 59.08 m | Average them |
| X-07 | `Don_dat_hang!F26=346.055` = leftover 2×2 C30 | Use as KM122+000 buy qty |
| X-08 | `_Chuan` order uses BVTC 1043.15; other order uses 346.055; takeoff is 886.076 | One “official C30” without a decision |
| X-09 | Joint sheet titled 2×2×2 | Change joint maths to 2×2 |
| X-10 | Cao su unit tấm vs m2 | Convert without confirm |
| X-11 | kg/m table in W:X | Call it TCVN |
| X-12 | Thuyết minh “móng giật cấp C25” vs takeoff C25 = walls+apron | Add a foundation member from prose |
| X-13 | Vữa M100 on PDF / in J21–J22 vs v1.1 material list | Compute it silently or drop the label |

## What v1 PDF tools already cover (reuse, don’t fork)

Use: run immutability, `pdf_pages`, region rects, two-step approve tokens, `pdf_raster_draft` as untrusted, Decimal, overlays, fail-closed envelopes, Excel COM for **output** workbooks, audit pack shape.

Do not use as-is: `pdf_volume` (AEA), calibration-to-metres for **section hatch** as the culvert quantity path, GoldenProfile 2 dp, lobe candidates as culvert members, earthwork mapping profile (đen/TK/HC).

Culvert needs new ops (names indicative): page-identity propose/approve, label propose/approve, table-grid propose/approve, member takeoff, rebar schedule, joint BOM, reconcile, procurement convert, export tables. Same `ops` + MCP tool wrapping as v1.

## Sources

Local inspection (HIGH), 2026-09-08, read-only:

- `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` — PyMuPDF 1.27.2.3, selected pages only, no upload
- `templates/betong-cong-km122+000/02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` — openpyxl 3.1.5, formulas + cached values, never saved
- `templates/betong-cong-km122+000/02 Khoi luong CH KM122+000 (1).xlsx`
- `templates/betong-cong-km122+000/Don_dat_hang_KM122+000_1_sheet.xlsx`
- `src/kcs_mcp/server.py` — existing MCP tools including `pdf_*`
- `src/kcs_core/pdfimg.py` — earthwork PDF contract
- `.planning/PROJECT.md`, `.planning/milestones/v1.0-CARRYOVER.md`
- `.planning/milestones/v1.0-research/FEATURES.md` — v1 earthwork landscape (archived)
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-UAT.md` — D-16 still pending
- `.planning/milestones/v1.0-phases/06-audit-pack-and-one-core/06-UAT.md` — stdio MCP, not AGY

No TCVN/AISC unit-weight document was used. No sample number was treated as an approved answer.

Gaps left open on purpose:

- True BVTC m³ on p.20 (image; not extracted).
- Whether thượng lưu C25/C16 exists in this takeoff on purpose or by omission.
- Which C30 (1043.15 / 886.076 / 346.055) anyone should buy.
- kg/m authority for steel.
- A second approved culvert or a clear-scan twin.

---
*Feature research for: KCS Tool v1.1 — culvert quantities and verified PDFs*
*Researched: 2026-09-08*
*Sample path: `templates/betong-cong-km122+000/`*
