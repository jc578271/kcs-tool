# Pitfalls Research

**Domain:** Culvert (cống) quantity takeoff + verified PDF ingest (vector and *clear* scans) for KCS Tool v1.1; AGY (Antigravity) as the real host, not a second kernel
**Researched:** 2026-09-08
**Confidence:** MEDIUM overall — HIGH for quoted library/spec/eval-protocol facts we actually extracted; LOW for Vietnamese TCVN / culvert method-of-measurement / rebar unit-mass tables (not extracted; must come from engineer-approved dossier). GSD `classify-confidence` in this runtime rates generic `webfetch` LOW (Context7 unavailable). Quoted official pages are still treated as HIGH *for those quotes*; search-only folklore is not used as authority.

This file is the **v1.1 pitfalls dimension only**. It does **not** re-litigate v1 earthwork pitfalls (those live in `.planning/milestones/v1.0-research/PITFALLS.md`). It does **not** treat old phase-review warnings as current defects. Roadmap phase names below are **suggested** for `/gsd-new-milestone` sequencing.

**Observation vs inference vs proposed:** every critical pitfall tags the claim type. Numeric accuracy targets in the PDF acceptance section are **PROPOSED NOT MEASURED**.

---

## Critical Pitfalls

### Pitfall 1: SHX / missing ToUnicode / ActualText — glyphs look right, extracted digits are wrong

**What goes wrong:**
A CAD-plotted PDF shows `D12`, `Ø25`, `1,50 m` correctly on screen. `page.get_text()` returns CID bytes, U+FFFD, comment text, hidden overlay text, or a different string than the painted glyphs. Those strings then enter rebar marks, diameters, and table cells. The audit looks complete because *some* text was extracted.

**Why it happens (observation from official docs):**
- AutoCAD `PDFSHX` (integer, registry, initial value **1**): **0** = no extra comments, SHX kept as **geometry**; **1** = comments from SHX text objects; **2** = **hidden text** from SHX text objects. Named `EPDFSHX` in AutoCAD 2016 SP1. Older PDF viewers may draw those comments on the page. PDF does not natively carry SHX fonts as PDF text. Source: Autodesk AutoCAD Help, PDFSHX. Confidence: HIGH for the quoted values.
- PyMuPDF default extraction includes `TEXT_USE_CID_FOR_UNKNOWN_UNICODE` (128). Missing/uncertain encoding is **hidden** unless that flag is turned **off** and the result is scanned for `U+FFFD`. `TEXT_IGNORE_ACTUALTEXT` (2048) exists because stored replacement text can disagree with displayed glyphs. Confidence: HIGH (PyMuPDF vars + recipes, docs through 1.28.2).
- ISO 32000-1:2008 clause 9.10 (ToUnicode mapping algorithm) was **not extracted this run** (PDF size limit). Do not treat search paraphrases of 9.10 as quoted spec. Inference: without a usable Unicode map, extractors are free to emit raw codes or replacements; that is a silent-wrong factory for digits. Confidence: MEDIUM inference.

**How to avoid:**
- Classify every PDF page: `has_tounicode_text` / `shx_geometry_or_comments` / `raster_only` / `mixed`. Refuse to treat geometry-only SHX as text.
- Extract twice: default flags, and flags with CID-for-unknown **off**. If `U+FFFD` appears, mark the span `encoding_uncertain` and **abstain**.
- Compare painted text vs ActualText when both exist; disagreement is a checkpoint, not a coin-flip.
- Vector dimensions that exist only as paths: propose from geometry **after** scale confirm, never from guessed OCR of line-art (PyMuPDF: Tesseract does not recognize vector graphics).
- Human must confirm critical numeric fields before compute. Agent-reviewer strings do not count (CARRY-01).

**Warning signs:**
Searchable PDF in Acrobat but `get_text()` is empty or garbage; comment layer named like SHX; lots of Type3 / CID fonts; `U+FFFD` after disabling CID-for-unknown; text extract and dimension-line geometry disagree.

**Phase to address:**
Vector PDF extract + encoding/locator/abstention (before any culvert number is official).

**Claim type:** observation (Autodesk, PyMuPDF) + inference (ISO 32000 unread).

---

### Pitfall 2: Digit / decimal / diameter / unit token confusion

**What goes wrong:**
`12,5` becomes `125` or `12.5` under the wrong locale. `Ø25` / `φ12` becomes `025` or `012` or a linear 25. Title-block **mm** is applied as **m**. One wrong token survives into kg or m³.

**Why it happens:**
- 22nd CGPM (2003) Resolution 10: the decimal marker **shall be either the point on the line or the comma on the line**; thousands groups use **spaces**, not dots/commas (reaffirm 9th CGPM 1948). Vietnamese drawings and Excel routinely use comma decimals. Confidence: HIGH (BIPM/CGPM page).
- ISO 129-1 (dimensioning) text was **not fetched** (403). Diameter-symbol vs zero is an **OCR class risk**, not a quoted ISO clause. Confidence: LOW as standard citation, MEDIUM as operational risk.
- Tesseract: quality drops with skew and with images well below ~300 dpi. Confidence: HIGH (tessdoc ImproveQuality).
- Inference: tokenizers that strip punctuation destroy the only signal that `1.250` is not `1250`.

**How to avoid:**
- Keep `raw_token`, `normalized_value`, `unit`, `decimal_convention` (comma|point|unknown) as separate audit fields. Never discard the raw token.
- Do not guess decimal convention from a single token. Prefer title-block / sheet language; if mixed on one sheet, **abstain** on ambiguous numbers.
- Diameter/radius marks (`D`, `Ø`, `φ`, `R`) are part of the **critical triple** (number, unit, component), not optional prefix junk.
- Default drawing unit is a **confirmed** field, not mm-by-habit. Refuse compute until unit is confirmed (same spirit as v1 `units_confirmed`).
- Do not run OCR on vector text that already extracted cleanly.

**Warning signs:**
Same sheet contains both `1,50` and `1.50`; diameters without a mark; values ~1000× neighbours; OCR on a page that already has a text layer.

**Phase to address:**
PDF extract (token model) + culvert takeoff (unit gate).

**Claim type:** observation (CGPM, Tesseract) + inference (token design).

---

### Pitfall 3: Table row/column assignment and merged cells

**What goes wrong:**
The right number is read from the wrong cell: adjacent column (BVTC vs bóc tách), spanned header, or the row above. Totals still “look like a table.” ICDAR-style adjacency F1 can stay high while a whole column has shifted.

**Why it happens (observation):**
- PDFs almost never contain table objects. PyMuPDF: it is “normal, standard text, formatted to appear as tabular data.” `find_tables()` strategies: `lines` (default, vector grid), `lines_strict`, `text` (virtual lines from word alignment). Cells may be `None`. Finder lifetime equals the page. Confidence: HIGH.
- ICDAR 2019 cTDaR: recognition scored by **adjacency relations of non-empty cells** after IoU match; **blank cells generate no relations**; spans via start/end row/column. Confidence: HIGH.
- PubTabNet TEDS (Zhong et al., arXiv:1911.10683): `TEDS = 1 - EditDist / max(|Ta|,|Tb|)`. Adjacency F1 **under-reacts to cell shift** and **over-reacts to content noise**. Confidence: HIGH.
- Inference: `None` holes plus header spans are exactly how a steel-schedule quantity lands in the unit column.

**How to avoid:**
- Evaluate tables as **(row identity, column identity, cell value, locator)** — not “we found a grid.”
- Do not use adjacency-F1 as the only table metric (TEDS/structure-exact + critical-cell exactness).
- Merged/spanned cells: if the grid has `None` under a span, **do not invent** a value from the neighbour unless a human-approved span rule says so; otherwise abstain.
- Multi-page table fragments must be joined only under a confirmed header map.
- Every official cell stores `page`, bbox or grid address, and the raw string.

**Warning signs:**
Empty cells in the middle of a schedule; header text wider than one column; two numeric columns with similar magnitudes (the KM122-class BVTC vs bóc tách trap); pandas reshape that forward-fills blanks.

**Phase to address:**
PDF extract (tables) + discrepancy ledger.

**Claim type:** observation (PyMuPDF, ICDAR, TEDS) + inference (product mapping).

---

### Pitfall 4: Rotation, mixed pages, mixed viewports, mixed scales

**What goes wrong:**
Locators and measured lengths are computed in the wrong space. One sheet is 90° rotated; CropBox origin is not (0,0); one layout has a 1:100 viewport and a 1:20 detail. A length taken from page-space is treated as metres. v1 already recorded that plot scale is not geometry scale; that still applies.

**Why it happens (observation):**
- PyMuPDF (since v1.17.0): coordinates for `get_text` / drawings are **unrotated page** space. `Page.rect`/`bound()` reflect rotation; **CropBox does not**. Use `rotation_matrix` / `derotation_matrix` when talking to other readers. Confidence: HIGH.
- `get_drawings()` ignores clip/hide; reconstruction “is not perfect.” Hidden viewports still yield paths. Confidence: HIGH.
- Autodesk plot-to-scale articles 403’d this run. Inference from v1 project constraint + CAD practice: paperspace plot 1:1 with **viewport** scales; “Fit to paper” and PDF-viewer “fit” destroy scale. Confidence: MEDIUM inference, not a newly quoted Autodesk article.

**How to avoid:**
- Per page: `Rotate`, MediaBox, CropBox, UserUnit if present, and whether content coords are derotated. Store them in audit JSON.
- Per view: independent H/V scale confirm (carry v1 PDF checkpoint). Mixed viewports on one page = multiple scale frames, not one page scale.
- Never use PDF user-space units as metres without a confirmed scale frame.
- Raster OCR of a rotated scan: deskew first (Tesseract: skew hurts line segmentation). Do not OCR a vector page “to be safe.”

**Warning signs:**
BBoxes off by 90° vs screenshot; two north arrows; detail bubble with a second scale bar; page `rect` ≠ cropbox; dimensions that match paper millimetres instead of structure metres.

**Phase to address:**
Carryover PDF ingest regression + vector extract + clear-scan gate.

**Claim type:** observation (PyMuPDF, Tesseract) + inference (viewport scale).

---

### Pitfall 5: Wrong component identity (right number, wrong part)

**What goes wrong:**
C30 volume is assigned to the apron instead of the barrel; C8 bedding stone is billed as C16; a typical detail is applied to the wrong cell. The number matches *a* source box. The structure does not.

**Why it happens:**
Inference from document-IE practice (Document AI parent/child labels; TEDS global tree): field F1 does not measure **group/template** correctness. Culvert sheets reuse typical details. PROJECT.md: PDF/ảnh are not truth until the user confirms geometry and roles. Confidence: MEDIUM inference + HIGH project constraint.

**How to avoid:**
- Critical output key is a **triple**: `(component_id, quantity_kind, unit)` plus source locator. A number without component_id cannot become official.
- Typical-detail reuse is a checkpoint (“this detail applies to N cells”), never an implicit multiply.
- Material grade (C30/C25/C16/C8, stone, joint compound, bar mark) is its own confirmed field.
- Do not fold culvert volumes into K95/K98 AEA machinery.

**Warning signs:**
One grade total with no component breakdown; typical mark with count 1; locator points at a note, not the schedule row; same m³ reused across two components.

**Phase to address:**
Culvert component takeoff (after extract, before Excel).

**Claim type:** inference + project constraint.

---

### Pitfall 6: mm vs m — linear ×10³, area ×10⁶, volume ×10⁹

**What goes wrong:**
Drawings dimension in mm; billed concrete is m³; rebar length is m; stone may be m³. Converting only once, or after multiplying, explodes or shrinks the pay/order number while the sketch still looks right.

**Why it happens:**
SI arithmetic (not a construction code): 1000 mm = 1 m ⇒ 10⁹ mm³ = 1 m³. CGPM: number and unit are a pair; unit symbols are not decorations. Confidence: HIGH for the arithmetic and CGPM decimal-marker resolution. No TCVN clause extracted.

**How to avoid:**
- Canonical store: `Decimal` value + unit. Convert **each linear** to the formula unit **before** multiply. Audit the conversion.
- Dimensional check: concrete → m³, bar length → m, bar mass → kg, joint sealant → m or kg as the **approved** schedule says, not as a global default.
- Sanity bounds per component class (order-of-magnitude vs structure size) as **warnings that force review**, not as auto-corrections.
- Do **not** reuse GoldenProfile v1 (2 dp + ROUND_HALF_UP AEA) as the culvert rounding rule. Rounding comes from the approved culvert sheets after contradiction resolution.

**Warning signs:**
Volumes in the thousands of m³ for a 2×4×4 cell; bar lengths in mm stored as m; mixed unit labels in one column.

**Phase to address:**
Culvert takeoff unit gate; golden tests with a deliberate mm/m fixture that must fail closed.

**Claim type:** observation (SI arithmetic, CGPM) + project constraint (do not copy AEA rounding).

---

### Pitfall 7: Haunch, joints, and exclusions silently included or omitted

**What goes wrong:**
Haunch concrete is missed or double-counted with slab/wall. Joint material is cubed like concrete. Openings/chamfers/voids are deducted with a rule that is not the project’s. The total is tidy and wrong.

**Why it happens:**
RICS NRM2 exists as a **building** measurement ruleset (current suite 28 Oct 2021, reissued Oct 2022, “no material changes”). This run did **not** extract NRM2 tabulated deduction thresholds. Importing 0.05 m³-class folklore into Vietnamese culvert KCS would be an invented standard. Confidence: HIGH that NRM2 is the wrong default to copy; LOW on any specific deduction number.

**How to avoid:**
- Explicit inclusion/exclusion list per component, sourced from the **approved** BVTC/notes, not from a named foreign method of measurement.
- Haunch, bedding stone, joint filler, and voids are **separate line items** with their own units and locators.
- If the drawing is silent, **abstain** and ask; do not “do what NRM2 would do.”
- Discrepancy ledger when Excel and PDF disagree on whether a haunch is in the total (do not pick a winner).

**Warning signs:**
One lump “bê tông C30” with no haunch line; joint items in m³; chamfer notes with no quantity effect and no explicit “excluded.”

**Phase to address:**
Culvert takeoff + discrepancy ledger. Needs a short **phase-level** research flag: derive inclusion rules from the approved KM122 set *after* the engineer resolves contradictions — do not invent TCVN.

**Claim type:** inference (takeoff class) + negative claim (do not import NRM2 numbers).

---

### Pitfall 8: Rebar count / cutting length / kg vs mill-stock order

**What goes wrong:**
The tool reports one “thép” number. It is actually a mash of piece count, cutting length, theoretical mass, and bars to order from 11.7 m (or other) stock. Order waste is billed as design; design kg is used as a purchase list.

**Why it happens:**
No EN 10080 / ACI / TCVN rebar clause was extracted. Unofficial pages quote density 7.85 kg/dm³ and `d²/162` — **not authority**. Inference: those four quantities are different objects in every serious BBS/order workflow. PROJECT.md: do not mix purchase numbers with acceptance/design takeoff. Confidence: HIGH project constraint; LOW on any mass table.

**How to avoid:**
- Four layers, always: (1) piece count + mark + diameter, (2) cutting length per piece, (3) theoretical mass using the **approved** unit-mass table (from the dossier, not hard-coded), (4) stock/order quantity (stock length, offcuts, extras) as a **separate** workbook/PDF.
- Laps, hooks, haunch bars, “typ.” multiples: either sourced and confirmed or abstain. Do not assume 40d.
- Never apply earthwork AEA rounding to kg.
- Official output of layer 3 cannot be the purchase order for layer 4 without an explicit transform the user approves.

**Warning signs:**
Single kg total with no mark schedule; order sheet equals theoretical kg to the gram; unit mass not cited; diameter as text `D12` parsed as 12 m length.

**Phase to address:**
Culvert takeoff (1–3) then qty-vs-order outputs (4).

**Claim type:** inference + project constraint. **Do not invent** a unit-mass standard.

---

### Pitfall 9: Stale approvals after edits (token licenses the wrong bytes)

**What goes wrong:**
User approved a proposal. Source PDF is replaced, a repair is applied, or Excel mapping changes. Old token still promotes official XLSM/PDF. Or an agent writes `approved_by=jc578271` and the UAT is marked done.

**Why it happens:**
Observation from **this project’s locked v1 decisions** (PROJECT.md / CARRY-01/02): tokens bind `summary_hash` / sha256; reviewer strings in auto-run are **not** human sign-off; D-16 UAT is still `human_needed`. MCP spec (2025-06-18): tools are discovered with `tools/list` and executed with `tools/call`; hosts **SHOULD** keep a human able to deny invocations. Listing tools is not running the culvert workflow in AGY. Confidence: HIGH for project decisions + MCP spec.

**How to avoid:**
- Reuse v1 pattern: approval token = content hash of the exact proposal (PDF bytes + extract version + mapping + rounding profile). Any byte change invalidates.
- Human checkpoint is a host action in AGY (or an engineer-signed UAT artifact), not a string the agent can type.
- `tools/list` + a stdio script is protocol evidence (CARRY-02 keeps that result). It is **not** AGY E2E.
- Do not nest MCP servers.

**Warning signs:**
Token older than source sha256; UAT “passed” with agent reviewer; MCP client script relabeled as AGY; compute after repair without re-confirm.

**Phase to address:**
Carryover gates first; AGY E2E last. Bind tokens in every write path in between.

**Claim type:** observation (project + MCP spec).

---

### Pitfall 10: Contradictory references treated as one golden number

**What goes wrong:**
`_Chuan.xlsx` is believed because of the filename. Two cells disagree (PROJECT.md examples: C30 BVTC **1043.150** vs bóc tách **886.076** m³; đá dăm **83.190** vs note **83.20** m³). The tool picks a winner or nudges to match a total. Tests “pass.” Engineering truth is undefined.

**Why it happens:**
PROJECT.md / CARRY-04: those files are **inputs**, not an approved golden. Filename is not authority. Auto-reconcile hides the only useful product: a discrepancy with locators. Confidence: HIGH as project fact; the numerical examples are **as stated in planning docs**, not re-measured in this research.

**How to avoid:**
- Gold for contradictions is the **discrepancy record**, not a single m³.
- Every compared number has locator (PDF page/bbox **or** Excel sheet!cell) and role (BVTC / bóc tách / order).
- No silent average, no silent match-to-total, no “Chuan wins.”
- Close a golden takeoff set only after the engineer records a decision per discrepancy.

**Warning signs:**
One total with two sources; tests that assert equality to `_Chuan.xlsx` without a decision log; rounding used to erase 83.190 vs 83.20.

**Phase to address:**
Discrepancy ledger **before** freeze of culvert goldens.

**Claim type:** observation (project planning).

---

### Pitfall 11: Fake AGY provenance and “looks done” host proof

**What goes wrong:**
Unit tests pass. A Python stdio client lists 24 tools and runs start→ingest. Someone pastes that log as “AGY works.” The engineer still cannot complete PDF → propose → approve → compute → Excel/PDF+audit **inside Antigravity**.

**Why it happens:**
MCP spec: `tools/list` ≠ `tools/call` ≠ host UX. CARRY-02: stdio evidence is kept as protocol proof and must not be rewritten as AGY. PROJECT.md: AGY must discover and operate tools with real human approvals. Confidence: HIGH.

**How to avoid:**
- Separate evidence classes: (a) core/CLI pytest, (b) MCP stdio protocol, (c) **AGY session** (host log / screenshots / run dir produced by AGY), (d) **human UAT**.
- (c) requires the host process, not a renamed script. (d) requires the engineer, not `approved_by` in JSON.
- Missing confirm → wait-state with what is needed, not traceback, not official output (project constraint).

**Warning signs:**
“AGY” in a commit message with only pytest; UAT checked by the implementing agent; tools listed but checkpoints never shown in the host.

**Phase to address:**
Define evidence classes in carryover; execute AGY E2E as its own phase, not as a checkbox on unit tests.

**Claim type:** observation (MCP spec + CARRY-02).

---

### Pitfall 12: Evaluation theater — 100%, reject-all, zero-denominator, synthetic twins as scan proof

**What goes wrong:**
The milestone “passes PDF accuracy” because: every hard page was abstained (precision 100%, coverage ~0); metrics were computed on 0 gold fields; a PNG dump of the vector PDF was OCR’d and matched itself; or marketing copy says 100% accurate.

**Why it happens:**
- Document AI: raising the confidence threshold **raises precision and lowers recall**. “False Negatives (Below Threshold)” exist so you cannot hide cutoffs. Confidence: HIGH (Google Cloud evaluate, updated 2026-09-03).
- Geifman & El-Yaniv (arXiv:1705.08500, 2017): selective classification **trades coverage for risk**. A target risk without a coverage floor is reject-all. Confidence: HIGH.
- Binomial zero events: if 0 errors in *n* independent trials, a ~95% one-sided upper bound on the rate is **≈ 3/n** (Hanley & Lippman-Hand, *JAMA* 1983, as commonly stated; PubMed page not fetched this run). 0/5 errors does **not** support “<1% silent-wrong.” Confidence: MEDIUM for the citation, HIGH for the arithmetic.
- Tesseract ≥300 dpi; skew hurts. A **raster twin** of a vector PDF has no scanner noise. Confidence: HIGH for tessdoc; HIGH as construct-validity argument that twins ≠ scans.
- Project: v1.1 is vector + **clear** scans; blurry/distorted photos are out of scope and must **fail closed**, not be scored as success.

**How to avoid:**
Use the scheme in **Measurable PDF acceptance** below. Coverage floor + silent-wrong among **accepted** fields + independent hold-out + real scans. No universal 100% claim, ever.

**Warning signs:**
Accuracy reported without denominator; only vector pages in the “scan” set; abstention rate ≈ 1.0 and still “passed”; CI omitted on zero errors.

**Phase to address:**
Hold-out measurable eval (after extract exists, before claiming the PDF requirement done).

**Claim type:** observation (Document AI, Geifman, tessdoc) + statistical arithmetic.

---

## Measurable PDF acceptance (PROPOSED NOT MEASURED)

This section is a **bounded evaluation contract** for user approval. **No number below is a measured result on KM122 or any other drawing.** Do not paste these thresholds into a release note as achieved.

### What this is not

| Forbidden proof | Why it is invalid |
|-----------------|-------------------|
| “100% accurate” | Zero-event samples cannot demonstrate zero risk; 3/n bound. |
| Precision-only / F1-only | Hide silent wrongs and reject-all. |
| Coverage with denominator 0 | Undefined; treat as **cannot score**. |
| Pass by abstaining everything | Violates coverage floor. Same knob as Document AI threshold. |
| Synthetic PNG twins as the **only** scan proof | Tests rasterization + OCR on clean render, not scanner DPI/skew/background. Allowed only as a **diagnostic** of the raster path vs vector text. |
| Tuning on KM122 then scoring KM122 | Not a hold-out. |
| Agent self-label vs gold | Not human review. |
| Filename `_Chuan.xlsx` as gold | CARRY-04; contradictions are gold *as contradictions*. |

### Corpus classes (keep separate)

| Class | Role | May freeze gold? |
|-------|------|------------------|
| **T-V** Tuning vector | KM122 BVTC and similar **dev** pages | No. Extractor fitting only. |
| **H-V** Hold-out vector | Other culvert BVTC PDFs, **not** used to tune rules/prompts/thresholds | Yes, after dual human review. |
| **H-S** Hold-out **clear scan** | Real scanner PDFs (legible, roughly level, not phone-warped). Independent of T-V/H-V | Yes, after dual human review. |
| **D-R** Raster twin | PNG/pixmap of a **vector** page | Diagnostic only. Never the scan score. |
| **X-P** Distorted photo / blurry scan | Out of scope | Fail-closed fixtures. Not a quality score. |
| **C-X** Contradiction items | Known dual values (BVTC vs bóc tách vs note) | Gold = discrepancy records, not a picked total. |

**Hold-out must be independently reviewed documents/clear scans, separate from tuning fixtures.** If the project only has KM122 today, **acceptance cannot be claimed** — extra samples are a gate, not a nicety.

### Gold record (minimum fields)

For each critical item: `doc_id`, `page`, locator (bbox **or** table `sheet/row/col` / grid), `component_id`, `quantity_kind`, `raw_token`, `value`, `unit`, `role` (BVTC / takeoff / order / note), `absent_ok` (true if the field is truly not on the page). Two engineers or engineer+checker. Disagreements go to a third decision or stay unresolved (not averaged).

Critical fields (v1.1): numeric quantities that enter Excel/PDF **and** their unit **and** component identity. Non-critical: decorative notes, unreadable stamps.

### Metrics (every one has a denominator; skip if denom = 0)

Let:
- \(G\) = gold critical fields on the scored class (H-V or H-S)
- \(A\) = system outputs **accepted** (non-abstain) that attempt a critical field
- \(A_{\mathrm{right}}\) = accepted and exact on the **triple** (value after documented normalize, unit, component)
- \(A_{\mathrm{wrong}}\) = accepted and wrong on any of the three (**silent-wrong** if the system did not flag uncertainty)
- \(Abstain_G\) = gold-present fields the system refused
- \(Halluc\) = accepted fields with no gold (invented)
- Locator correct = page exact, and (bbox IoU ≥ 0.5 **or** exact table address), matching ICDAR-style geometric match — IoU 0.5 is a **proposed** operating point, not a law

| Metric | Formula | What it catches | PROPOSED operating target (NOT MEASURED) |
|--------|---------|-----------------|------------------------------------------|
| **Critical-field exactness (accepted)** | \(A_{\mathrm{right}} / A\) | Silent wrongs among emitted numbers | ≥ **0.98** on H-V; ≥ **0.95** on H-S |
| **Critical-field exactness (vs gold, pre-review)** | \(A_{\mathrm{right}} / G\) | Combined miss+wrong | Report only; do not use as the single pass knob |
| **Silent-wrong rate** | \(A_{\mathrm{wrong}} / A\) | The dangerous rate | ≤ **0.02** H-V; ≤ **0.05** H-S |
| **Hallucination rate** | \(Halluc / A\) | Filled absent fields | **0** on critical fields (any hallucination is a fail for that item) |
| **Coverage (recall of attempts)** | \((A \cap G) / G_{\mathrm{present}}\) | Reject-all | ≥ **0.80** H-V; ≥ **0.70** H-S, **and** silent-wrong target held |
| **Abstention on gold-present** | \(Abstain_G / G_{\mathrm{present}}\) | Over-refuse | Complementary to coverage; not a pass by itself |
| **Row coverage (tables)** | rows with all critical cells exact-or-abstain / gold rows | Shifted grids | ≥ **0.90** H-V tables |
| **Locator correctness** | locators correct / accepted critical fields | Right number, wrong box | ≥ **0.95** page; ≥ **0.80** bbox-or-cell |
| **Post-review field exactness** | after human checkpoint on the same items | Checkpoint quality | **1.00** on fields the engineer accepted into official output (mismatch ⇒ process bug) |
| **Final rounded quantities** | official Excel/PDF totals vs **engineer-approved** gold totals after rounding rules | End-to-end | Exact string match on approved displayed values — **only after** CARRY-04 decisions exist |

**Normalize (documented, not silent):** trim spaces; comma/point per confirmed convention; no thousands separators; unit aliases (`m3`/`m³`). Do **not** treat 83.190 vs 83.20 as a normalize step — that is a discrepancy.

**Risk–coverage:** plot silent-wrong vs coverage while sweeping the abstain threshold (Geifman-style). Pass requires a point that meets **both** coverage floor and silent-wrong cap. If no such point, the system is not acceptable yet — do not “pass” at coverage 0.1.

### Sample size honesty (PROPOSED)

To even *talk* about a 2% silent-wrong cap with 0 observed errors at a ~95% one-sided bound, \(3/n \le 0.02\) ⇒ **n ≥ ~150 accepted critical fields** on the hold-out class. For 1%, **n ≥ ~300**. Until those counts exist, report the **3/n** upper bound and do **not** claim the target is demonstrated.

Independence: many fields on one typical-detail sheet are not independent. Prefer **document-level** also: fraction of hold-out documents with **zero** silent-wrongs on critical fields. Proposed reporting: both field-level and document-level, without pretending they are i.i.d.

### Extra samples / gold still required before “PDF accuracy” can be claimed

1. Engineer-reviewed gold on KM122 **including** unresolved discrepancies (C-X), not a forced total.
2. At least **two** additional vector culvert PDFs (H-V) from other stations/cells, independently annotated. One project PDF cannot be both tune and test.
3. At least **two** real **clear scans** (H-S) of structural sheets (schedules and/or sections), not phone photos, not twins of the same vector file.
4. Dual annotation on H-V and H-S; record annotator disagreement rate (if annotators disagree 8%, a 2% system target is not interpretable).
5. Frozen extract version + hash of each hold-out file (immutable sources).
6. D-16 human UAT for *nền* PDF (CARRY-01) closed or explicitly residual — that is a different geometry task; do not use it as the culvert-table score, and do not skip it.
7. AGY session evidence (Pitfall 11) for the same documents the metrics used — metrics on CLI-only runs do not close the AGY requirement.

If 2–4 cannot be supplied in-milestone, the honest status is: **extractor shipped with fail-closed abstention; accuracy not demonstrated.** That is acceptable as a scoped result; claiming the Active requirement “độ chính xác PDF được đánh giá trên bộ dữ liệu có đáp án đã duyệt” is not.

### Before vs after review

Report **pairs**: pre-review accepted exactness / coverage / silent-wrong, and post-review official exactness. A system that is sloppy pre-review but safe post-review can still be useful **if** AGY checkpoints are real. A system that is sloppy pre-review and then auto-promotes is a fail.

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| OCR every page | One pipeline | Destroys good vector text; 1000× slower; SHX geometry still unread | Never as default. OCR only when text layer empty **and** page is a clear raster |
| Hard-code `d²/162` or EN 10080 table | Fast kg | Wrong mass basis; untraceable | Never. Pin unit mass from approved BBS/spec |
| Copy v1 AEA 2 dp rounding | Reuse | Wrong for bars/order | Never for culvert |
| Adjacency-F1 as only table QA | Familiar ICDAR number | Misses column shift | Diagnostic only |
| Raster twin as scan QA | Cheap | False scan quality | Diagnostic of raster path only |
| Treat `_Chuan.xlsx` as gold | Fast tests | Encodes a contradiction | Never |
| Stdio log as AGY | Fast checkbox | False integration | Never |
| Import NRM2 void thresholds | Feels “standard” | Invented rule vs Vietnamese dossier | Never without an explicit project decision |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| AutoCAD-plotted PDF | Assume `get_text()` equals SHX notes | Detect PDFSHX geometry/comments/hidden text; abstain if digits are not real PDF text |
| PyMuPDF `get_text` | Leave CID-for-unknown on, never look for U+FFFD | Dual extract; flag encoding_uncertain |
| PyMuPDF `get_drawings` | Treat paths as the visible clip | Remember hidden paths; reconstruction not perfect |
| PyMuPDF `find_tables` | Forward-fill `None` as merged truth | Abstain or confirm spans |
| Tesseract via PyMuPDF | OCR vector line-art dimensions | Official: Tesseract does not recognize vector graphics |
| Excel COM fill | Write order kg into design qty cells | Separate books; same core, different mapping |
| MCP / AGY | `tools/list` as done | `tools/call` in the **AGY host** with human deny/approve |
| Cloud OCR | Upload drawings | Out of scope; local only |
| Nested MCP | KCS MCP calls AutoCAD MCP | Antigravity orchestrates; core stays local |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| OCR all pages | Minutes per sheet | Vector text first; OCR once to a TextPage and reuse (`textpage=`) | First multi-page scan set |
| `TEXT_PRESERVE_IMAGES` default on dict | RAM spike | Official PyMuPDF warning: turn images off unless needed | Large BVTC PDFs |
| `get_drawings` on heavy CAD PDF | Huge path lists including hidden clips | Page/region clip after scale frames; don’t boolean-area every path | 16 MB-class plots |
| Re-extract per field | Quadratic page walks | One extract snapshot hashed into the approval token | Interactive AGY review |

This product is single-user local. Optimize for **correct abstention**, not 1M users.

---

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Upload PDF to cloud OCR | Leak of construction dossiers | Local PyMuPDF/Tesseract only; no network document send |
| Trust MCP tool annotations | MCP spec: annotations untrusted unless server trusted | Pin KCS MCP; do not take annotation “readOnly” as safety |
| Official output without human deny path | MCP SHOULD keep a human in the loop | AGY confirmation UI; tokens |
| Agent-written `approved_by` | Fake audit | Human UAT artifact / host approval id that the agent cannot mint |
| Source overwrite | Destroy approved BVTC | Immutable sources; copies only (existing v1 constraint) |

---

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Dump 400 low-confidence cells | Rubber-stamp or rage-quit | Critical fields first; abstain the rest with locators |
| No source highlight | Cannot check a number in 5 seconds | Page thumbnail + bbox / cell address on every proposal |
| Mixing design m³ and order kg on one screen without labels | Wrong sheet gets signed | Separate views: bóc tách vs vật tư/đặt hàng |
| Silent unit convert | User trusts a familiar magnitude | Show raw token → unit → converted value |
| Checkpoint that looks like a log line | Agent “approves” it | Host control the engineer actually clicks (AGY) |

---

## "Looks Done But Isn't" Checklist

- [ ] **PDF text:** Encoding probe (U+FFFD with CID flag off) run on hold-out — not only a happy-path extract.
- [ ] **SHX:** Pages classified; geometry-only SHX not counted as text accuracy.
- [ ] **Tables:** At least one gold case with a merged header and a BVTC-vs-takeoff pair of columns.
- [ ] **Units:** Deliberate mm/m fixture fails closed (volume off by 10⁹ if conversion skipped).
- [ ] **Haunch/joint:** Explicit include/exclude list from *approved* notes — not a copied foreign SoM.
- [ ] **Rebar:** Count, length, kg, order are four outputs or four clearly labeled columns.
- [ ] **Contradictions:** 1043.150 vs 886.076-class items remain discrepancies until the engineer decides.
- [ ] **Tokens:** Edit PDF bytes → old approval unusable.
- [ ] **D-16:** Human UAT still pending unless the engineer closed it; auto-run reviewer ≠ closed.
- [ ] **AGY:** Evidence class (c) from Antigravity, not stdio.
- [ ] **Metrics:** Hold-out H-V and H-S scored with denominators; twins not used as the scan score; coverage floor met.
- [ ] **No 100% banner** on any user-facing accuracy claim.

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Bad encoding extract in a run | LOW | Re-extract with flags; invalidate token; do not patch numbers in Excel |
| Wrong table column map | MEDIUM | New mapping version; re-confirm; discrepancy diff vs previous official |
| mm/m in official output | HIGH | Recall outputs; unit-gate regression; re-approve |
| Mixed design/order kg | MEDIUM | Split files; keep audit of which number went where |
| Fake AGY pass | LOW–MEDIUM | Re-run in host; leave stdio evidence labeled protocol-only |
| Frozen false golden from `_Chuan.xlsx` | HIGH | Convert tests to discrepancy fixtures; engineer decisions; then freeze |

---

## Pitfall-to-Phase Mapping

Suggested v1.1 phase order (dependencies, not an existing ROADMAP):

| Pitfall | Prevention phase (suggested) | Verification |
|---------|------------------------------|--------------|
| 9 stale tokens, 11 fake AGY, D-16 leftover | **0 – Carryover gates** | Human UAT policy; evidence classes a–d named; K95/K98 regression still green; do not “fix” old reviews blindly |
| 1 SHX/ToUnicode, 2 tokens, 3 tables, 4 rotation/scale | **1 – Vector PDF extract + abstention + locators** | Dual-flag encoding probe; locator JSON; no official qty yet |
| 4 (scans), 12 (twins) | **2 – Clear-scan gate** | Reject blurry/warped; OCR only when no text layer; twins diagnostic-only |
| 5 identity, 6 units, 7 haunch/joint, 8 rebar layers 1–3 | **3 – Culvert takeoff** | Triple key; unit gate; four rebar layers started; **phase research** for dossier measurement rules |
| 10 contradictions | **4 – Discrepancy ledger** | C-X fixtures; no forced totals |
| 8 layer 4, Excel/PDF/audit | **5 – Qty vs order outputs** | Separate books; COM fill of copies; audit locators |
| 12 eval theater | **6 – Hold-out measurable eval** | H-V/H-S gold exists; metrics table filled with **measured** numbers; 3/n reported |
| 11 AGY E2E | **7 – AGY + human approvals** | Host session on real PDF→Excel; engineer sign-off |

**Phase ordering rationale:**
- Carryover first so v1.1 does not declare PDF/AGY done with leftover D-16/stdio.
- Extract+abstain before takeoff so garbage tokens never become m³/kg.
- Discrepancy ledger before goldens, or tests encode a fight between two cells.
- Measurable eval **after** the pipeline can emit locators, otherwise there is nothing honest to score.
- AGY last among feature phases because it needs the tools to exist — but the **definition** of AGY evidence belongs in phase 0 so people do not “pass” it early.

**Research flags:**
- Phase 3 (takeoff rules, haunch/joint, unit-mass table): **needs deeper research against the approved dossier** once contradictions are decided. Do not invent TCVN/EN.
- Phase 6 (eval): needs extra H-V/H-S samples (see corpus). Without them, do not claim the accuracy requirement.
- Phases 1–2: standard PyMuPDF/Tesseract patterns; encoding/SHX still deserves a spike on the **actual** KM122 PDF in implementation (not done in this research; private files not opened).
- Phase 7: host-specific; cannot be closed in pytest.

---

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| SHX / PDFSHX / PyMuPDF encoding flags | HIGH | Autodesk Help PDFSHX; PyMuPDF vars/recipes fetched |
| ISO 32000-1 §9.10 ToUnicode algorithm | LOW–MEDIUM | Authorized PDF not extractable this run; not quoted |
| Table eval (ICDAR adjacency, TEDS) | HIGH | cTDaR page + arXiv:1911.10683 HTML |
| Decimal comma vs point | HIGH | CGPM 2003 Resolution 10 |
| Diameter symbol as ISO 129 clause | LOW | ISO 129-1 not fetched |
| Scan DPI/skew | HIGH | Tesseract ImproveQuality |
| Selective prediction / threshold gaming | HIGH | Document AI evaluate; Geifman 2017 |
| 3/n zero-event bound | MEDIUM citation / HIGH arithmetic | JAMA 1983 not fetched; binomial bound is standard |
| Culvert SoM, haunch, TCVN, EN 10080 tables | LOW | Not extracted; must not be invented |
| AGY vs stdio | HIGH | MCP 2025-06-18 tools + CARRY-02 |
| Proposed numeric targets | N/A | **PROPOSED NOT MEASURED** |

---

## Sources

Official / primary (fetched and used):

- PyMuPDF text recipes (docs through 1.28.2): https://pymupdf.readthedocs.io/en/latest/recipes-text.html
- PyMuPDF drawing recipes: https://pymupdf.readthedocs.io/en/latest/recipes-drawing-and-graphics.html
- PyMuPDF Page API (rotation, cropbox, find_tables, coordinates): https://pymupdf.readthedocs.io/en/latest/page.html
- PyMuPDF text flags (`TEXT_USE_CID_FOR_UNKNOWN_UNICODE`, `TEXT_IGNORE_ACTUALTEXT`): https://pymupdf.readthedocs.io/en/latest/vars.html
- PyMuPDF OCR recipe: https://pymupdf.readthedocs.io/en/latest/recipes-ocr.html
- Autodesk AutoCAD Help — PDFSHX: https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-Core/files/GUID-56EA988C-A1DA-4E85-8765-B3F31A01AB02.htm
- 22nd CGPM (2003) Resolution 10, decimal marker: https://www.bipm.org/en/committees/cg/cgpm/22-2003/resolution-10
- Tesseract ImproveQuality: https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html
- ICDAR 2019 cTDaR evaluation: https://cndplab-founder.github.io/cTDaR2019/evaluation.html
- Zhong et al., PubTabNet / TEDS, arXiv:1911.10683: https://arxiv.org/abs/1911.10683 and https://arxiv.org/html/1911.10683
- Geifman & El-Yaniv, selective classification, arXiv:1705.08500: https://arxiv.org/abs/1705.08500
- Google Cloud Document AI — Evaluate performance (page “Last updated 2026-09-03 UTC”): https://docs.cloud.google.com/document-ai/docs/evaluate
- MCP specification 2025-06-18 — Tools (`tools/list`, `tools/call`, human in the loop): https://modelcontextprotocol.io/specification/2025-06-18/server/tools
- RICS NRM landing (what NRM2 is; edition dates; **not** the tabulated rules): https://www.rics.org/profession-standards/rics-standards-and-guidance/sector-standards/construction-standards/nrm
- Project planning (observation, not a public standard): `.planning/PROJECT.md`, `.planning/milestones/v1.0-CARRYOVER.md`

Not fetched / not used as authority:

- ISO 32000-1:2008 full text (Adobe authorized PDF size-limited)
- ISO 129-1:2018 (403)
- EN 10080 product tables, `d²/162` blogs
- NRM2 PDF deduction thresholds
- Autodesk “searchable PDF” / “print to scale” support articles (403)
- Hanley & Lippman-Hand, *JAMA* 1983 (PubMed cookie wall) — cited only as the usual source of the 3/n mnemonic

---

## Evidence still needed (implementation / later phase research)

- Actual font/ToUnicode/SHX/comment profile of the KM122 BVTC PDF (local spike; do not assume).
- Engineer decisions on CARRY-04 contradictions before any culvert **quantity** golden.
- Named unit-mass table and rounding for steel/concrete/order from the **approved** sheets.
- Inclusion rules for haunch, bedding, joints, voids from that same set (or an explicit “not shown → abstain”).
- H-V and H-S documents + dual gold (see corpus).
- D-16 human UAT outcome (pass, fail, or residual) — not an agent reviewer line.
- AGY host logs for the real PDF→Excel path.

---

*Pitfalls research for: KCS Tool v1.1 culvert takeoff + verified PDF + AGY provenance*
*Researched: 2026-09-08*
