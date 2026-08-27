# Feature Research

**Domain:** Road cross-section earthwork quantities and Vietnamese KCS acceptance dossiers (đắp nền K95/K98)
**Researched:** 2026-08-27
**Confidence:** HIGH for v1 table stakes (grounded in approved `templates/` dossiers); MEDIUM for competitor/legal landscape

V1 boundary: one Windows workstation, Antigravity + human checkpoints, K95/K98 complete vertical slice only. Golden package: `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/`. Later categories (đắp lề K95, thay đất, đào nền, đào khuôn) stay reference-only.

Traceability, source-file immutability, station normalization, rounding parity, and golden-sample comparison are user-visible product behavior, not implementation trivia.

## Feature Landscape

### Table Stakes (Users Expect These)

Features a KCS engineer will not trust without. Missing any of these = the number is a black box.

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| TS-01 | Source files stay immutable | Approved DWG/XLSM/PDF are legal records | LOW | Read-only ingest. Writes only to a new output folder. Record path, size, mtime, and content hash in the audit pack. |
| TS-02 | Station normalization with original display | Filenames and sheets mix `Km30+620`, `Km30620`, `30+087.00`, `30763.93`, `Km30+763,93`, `30103.11` | MEDIUM | Canonical meter value internally. Keep the source string for dossier text. Do not use `LEFT(2)&"+"&RIGHT(3)` (breaks on 5-digit+decimal stations). Excel custom format in golden dtich is `"Km"#"+"000.00`. |
| TS-03 | Project mapping profile | CAD layers/colors/linetypes are not stable across jobs | MEDIUM | Per-project map: đen/hiện trạng, thiết kế, hoàn công, tim, K-layer, labels. First-run suggestion only. |
| TS-04 | Confirm line roles on every section | Wrong line → wrong area → wrong KCS | HIGH | Auto-pick is a proposal. User must accept đen, TK, HC, and each K-boundary before compute. |
| TS-05 | Ingest cross-sections from DWG (copy, never edit source) | Golden geometry lives in `02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` (16.1 MB) | HIGH | 2D section drawings, not Civil 3D objects. Plot log shows A3 section sheets (`In A3 dao`, `30087-31280`). |
| TS-06 | Ingest Excel/CSV offsets and areas | Quantity workbooks already hold per-station m² | MEDIUM | CSV in the package is only a 3-point offset/elev stub (`K.cach toi tim`, `Cao do`). Real per-station K95 areas are in `Chi tiet KL DAP NEN theo MC.xlsx`. |
| TS-07 | PDF/image ingest with mandatory scale/tim/elev/geometry confirm | Scans exist; OCR is not truth | HIGH | Halt until user confirms scale, tim, cao độ, and picked polylines. See CP-02. |
| TS-08 | Areas for đen–TK, đen–HC, TK–HC, and each K layer | Core question of the tool | HIGH | Closed polygons from confirmed lines. Report m² per station, left/right if the section is split. |
| TS-09 | Geometry gate before any total | Hatch of crossing/open lines is how CAD quantities go wrong | HIGH | Unclosed, self-intersecting, missing-tim, or unmatched stations → unresolved. Exclude from approved totals until CP-03. |
| TS-10 | Arbitrary chainage range with end interpolation | User will ask `Km31+500–Km31+560` and also ranges that are not a stored station | MEDIUM | If a bound falls between sections, derive an area at that exact station, split the interval, AEA each subinterval. Extra NC stations (e.g. `30763.93`) already exist in the golden set. |
| TS-11 | Unequal station spacing | Golden Lýtrinh uses 20 m plus odd lengths (`30760→30763.93→30780`) | LOW | `L = station[i] − station[i-1]` in meters. Never assume 20 m. |
| TS-12 | Average-end-area volume matching the XLSM | That is the approved payment method in the sample | LOW | Golden `dtich`/`KL`: `V = L × (A_i + A_{i-1}) / 2`. First row uses `A/2 × L` only when an interval exists; Civil 3D also records 0 at the first sample line. Do not switch to prismoidal in v1. |
| TS-13 | Rounding parity with golden cells | Displayed 2-decimal totals are what gets printed | MEDIUM | Carry full precision internally. Match `Tong hop` `ROUND(x,2)` and `Muc luc` `ROUND(HLOOKUP(...),2)`. Number format `#,##0.00` is display-only. Never enable Excel “Precision as displayed”. |
| TS-14 | Current-period remaining vs BVTC and prior lots | KCS “thực tế” is this đợt, not lifetime as-built | MEDIUM | `Chi tiet KL DAP NEN` tracks BVTC, Đợt 1/4/…, Đợt 13 nền vs lề, Tổng NT, Còn lại. V1 K95 nền must not swallow lề (H column). Without prior-lot ledger, golden m² will not match. |
| TS-15 | Configurable K95/K98 lift cut | K-label is compaction, not geometry | HIGH | Thickness and lateral extent come from project rules + user preview, not from the string “K95”. TCVN 9436:2012 Table 2 only sets K vs depth/class. |
| TS-16 | Preview K-layer polylines; write a DWG copy only after approve | CAD write is irreversible in the engineer’s mind | HIGH | Preview hatch + labels. On approve, new DWG in output dir. Source DWG untouched. |
| TS-17 | Clone the matching K95/K98 `.xlsm` and fill it | Practitioners submit that workbook, not a new format | HIGH | One dossier per chainage range, as in `02 Dap nen K95/` (6 files) and `03 Dap K98/` (11 files). Not one file for Km30–32. |
| TS-18 | Fill the live KCS print set | MOT-style package is PYC + NT + geometry appendix + quantity appendix | HIGH | Visible sheets to treat as product: `DATA`, `Lýtrinh`, `dtich`, `KL`, `KT`, `PYC`, `NT`, `Muc luc`, `In HS`, `BIA1`/`BIAN`, `DM`. Per-lift rows in `Muc luc` (golden K95 In HS: layers “19 đến 3”). |
| TS-19 | Preserve VBA, formulas, print areas, hidden sheets | Macro-driven print is the dossier | HIGH | Copy workbook, write designated cells, keep names `dtichtt`, `lytrinh1`, `kthuoctt`. Recalc in Excel. Do not save as `.xlsx`. |
| TS-20 | Export PDF of the print set | That is what gets signed | MEDIUM | `ExportAsFixedFormat` with print areas honored (`IgnorePrintAreas=False`). Do not dump hidden working sheets. |
| TS-21 | Audit JSON beside every result | “Where did this m³ come from?” | MEDIUM | For each station/layer: source hash, mapping version, chosen entity ids, polygon, area, L, AEA formula, rounding stage, user decisions, tool version. |
| TS-22 | Golden compare on one K95 and one K98 range | Core value is matching the approved sample after rounding | MEDIUM | K95: `04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` vs sheet `Km30620-Km30800`. K98: `04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm`. Diff per station, per lift, per rounded total. Fail closed. |
| TS-23 | Stop on missing/low-confidence/invalid instead of guessing | Silent guess is how KCS gets rejected | MEDIUM | Checkpoint text names the station, the object, and the decision needed. Unresolved rows stay out of approved totals. |
| TS-24 | Antigravity step runner calling one core via CLI and MCP | Same number from chat, CLI, and CAD | MEDIUM | One compute kernel. CLI for golden tests; MCP for AutoCAD/Excel; Antigravity for CP-01…CP-09. |
| TS-25 | Vietnamese labels; keep diacritics in output | Dossier language is Vietnamese | LOW | Parse comma/dot decimals. Export original hạng mục names (`Đắp đất nền đường K95`, code `DDK95`). |
| TS-26 | Per-station quantity workbook (working Excel) | Engineers check m² before opening the XLSM | LOW | Same grain as `Chi tiet KL DAP NEN theo MC.xlsx`: station, BVTC, this lot, remaining. |

### Differentiators (Competitive Advantage)

Worth building only if they serve the core value (verifiable K95/K98 numbers). Most of these wait until the vertical slice is green.

| ID | Feature | Value Proposition | Complexity | Notes |
|----|---------|-------------------|------------|-------|
| DF-01 | Audit JSON + per-step diffs vs Civil 3D/GXD | Those tools emit a total; this tool emits a reconstructable trail | MEDIUM | Table-stakes internally (TS-21); differentiator vs market. Ship in v1. |
| DF-02 | Dual CLI/MCP same kernel | Repeatable tests and CAD interaction without two maths | MEDIUM | v1. |
| DF-03 | Range query that is not a stored sheet name | `Chi tiet KL` is pre-sliced; users still ask odd bounds | MEDIUM | v1 because PROJECT.md requires it. |
| DF-04 | PDF/image path with hard confirm | DWG-only would strand scan-only packages | HIGH | v1 capability, but DWG-first phase is enough to prove AEA/KCS. |
| DF-05 | Batch every K95/K98 range in the đợt | 6 K95 + 11 K98 files in the sample package | MEDIUM | After one range matches. Do not block v1 on batch. |
| DF-06 | Prior-lot ledger UI (đợt 1…n) | Makes “còn lại” inspectable | MEDIUM | Data is table-stakes (TS-14); a dedicated editor can wait. |
| DF-07 | Auto Muc luc dates/layer schedule | Golden Muc luc walks layers backward with NT dates | MEDIUM | Fill from `In HS`/`List NKTC` when present; do not invent a calendar. |
| DF-08 | Shoulder / replacement / excavation categories | Same engine, different polygons and templates | HIGH | Explicit v2. Templates already exist under `04 Dap le K95`, `02-2 Dap K95 thay dat`, `01 Dao nen`, `05 Dao khuon`. |
| DF-09 | Civil 3D alignment/sample-line/surface read | Cleaner than 2D DWG if the job is a corridor | HIGH | Out of scope until K95/K98 2D path is proven. |
| DF-10 | THKL / IPC payment book fill | `03 Khoi luong - Gia tri/THKL dot 13 doan Km30-32.xlsx` is the next consumer of KCS m³ | HIGH | v2. v1 stops at KCS dossier + working quantity table. |
| DF-11 | Compaction-test import into KT | Real K is lab/field density, not geometry | HIGH | v2. Do not fake KT with `RANDBETWEEN` (see AF-04). |
| DF-12 | Mass-haul / cost / invoice | What OpenRoads/Trimble add after quantities | HIGH | Never v1. |

### Anti-Features (Commonly Requested, Often Problematic)

| ID | Feature | Why Requested | Why Problematic | Alternative |
|----|---------|---------------|-----------------|-------------|
| AF-01 | Fully automatic PDF/OCR to quantities | Skip the CAD click | Tesseract is sentence-biased; tables and digits (0/O, 1/l) fail; a 10.5 vs 105 error is a payment error | OCR may propose; CP-02 must accept scale/tim/lines before compute |
| AF-02 | Overwrite source DWG/XLSM | “Just hatch in place” | Destroys the approved record | Output copies only (TS-01, TS-16, TS-17) |
| AF-03 | Generic KCS form designer | One engine for every BGTVT form | Golden workbooks are job-specific macros with leftover names and `#REF!` | Clone the K95/K98 templates that already exist |
| AF-04 | Copy `RANDBETWEEN` “đo đạc” into KT/ĐO CHAT | Sheet already has width/elev noise | Hidden `ĐO CHAT` uses `RANDBETWEEN(-15,10)/1000` — simulated field error, not survey | Leave those formulas untouched or replace with confirmed survey; never treat random cells as truth |
| AF-05 | Treat leftover template sheets as project data | They are in the workbook | `TĐ` is a VN2000 control-point table from another job; `dtich` headers still say Bắc Giang–Lạng Sơn while `DATA` says Hữu Nghị–Chi Lăng; THKL `DatK98` title still says K95 | Drive identity from `DATA` + project profile. Ignore `TĐ` in v1 |
| AF-06 | Infer lift thickness from the K95/K98 label | Seems like a spec | TCVN 9436:2012 Table 2 is compaction vs depth/class, not 20 cm lifts | Configurable thickness/extent + preview (TS-15) |
| AF-07 | Prismoidal / TIN volume as default | Civil 3D offers it; “more accurate” | Golden KL/dtich are AEA; changing method breaks golden and the signed appendix | AEA only in v1. Other methods later as an explicit, labeled option |
| AF-08 | Excel “Precision as displayed” | Make SUM match the 2-decimal print | Microsoft: permanent data loss, workbook-wide | `ROUND` at documented cells (TS-13) |
| AF-09 | One XLSM for the whole Km30+087–Km32+000 | Fewer files | Sample splits by range and by category; Muc luc/PYC numbering is per range | One cloned workbook per range, matching filenames |
| AF-10 | Mix lề into nền K95 | Both are K95 | Quantity sheet splits Nền vs Lề; lề has its own folder `04 Dap le K95` | v1 computes nền K95/K98 only; keep lề as a separate leftover column |
| AF-11 | Civil 3D native objects in v1 | “We’re already in Civil 3D” | Different object model; not needed to prove the KCS slice | 2D DWG/PDF/tables now; corridor later (DF-09) |
| AF-12 | Web app, accounts, realtime collab | Familiar SaaS shape | v1 is one person on one Windows box beside AutoCAD/Excel | Local CLI + MCP + Antigravity |
| AF-13 | Auto-close gaps / auto-pick intersecting lines | Keep the run going | Invented geometry becomes paid m³ | Halt (TS-09, TS-23) |
| AF-14 | Fill payment/invoice/THKL in v1 | “While we’re in Excel” | Different workbook, different approval path | Quantity table + KCS dossier only |
| AF-15 | Silent unit/scale from PDF page size | Plot log already has `1:0.213993` | Paper units are not meters; two scales appear in the same plot.log | User-confirmed scale (CP-02) |
| AF-16 | Rebuild VBA / replace named ranges | Cleaner code | Print macros and `dtichtt`/`lytrinh1`/`kthuoctt` are the product | Write cells; keep the machine |

## Human-review checkpoints and failure behavior

These are features. A run that skips them is not v1.

| ID | When | User must confirm | On reject / missing | On pass |
|----|------|-------------------|---------------------|---------|
| CP-01 | Ingest | File list, hashes, category = K95 or K98, chainage range | Abort. Do not start compute | Lock source set as read-only inputs |
| CP-02 | PDF/image only | Scale, tim, cao độ datum, section identity | Do not compute that section | Store confirmed transform in audit |
| CP-03 | After auto-map | Line roles per section (đen, TK, HC, K-bounds) | Section stays unresolved | Freeze entity ids used for polygons |
| CP-04 | After polygon build | Invalid/missing/crossing list | Exclude from approved totals; show station-level reason | Areas enter working set |
| CP-05 | Range request | Included stations, interpolated ends, L values | Re-pick range | Freeze station list + interpolation record |
| CP-06 | K-layer cut | Thickness, lateral limits, preview hatch on copy | Do not write DWG | Write labeled copy only |
| CP-07 | Quantities | Per-station m²/m³ vs golden or vs BVTC/prior lot | Block dossier fill | Freeze numbers for fill |
| CP-08 | XLSM fill | Mapped cells (DATA identity, Lýtrinh, dtich, KL) | Do not save | Save copy, Excel recalc |
| CP-09 | PDF | Print-set pages (PYC, NT, KT, KL, bìa) | Re-export after print-area fix | PDF sits next to XLSM + audit JSON |

Failure rules (testable):

1. Any CP unanswered → process paused, not “best effort complete”.
2. Unresolved stations contribute 0 to approved totals and appear as a named exception list.
3. Low OCR/vision confidence is the same as missing data: CP-02, never a default scale.
4. Golden mismatch after documented rounding → fail the run with station/lift/cell coordinates, not a blended “close enough”.
5. CLI and MCP must refuse to write CAD/Excel without the same CP tokens the Antigravity path uses.

## Feature Dependencies

```
TS-01 immutability
    └──requires──> CP-01 ingest lock

TS-02 station canon
    └──requires──> TS-01
TS-03 mapping profile
    └──requires──> TS-05/TS-06/TS-07 ingest
TS-04 line-role confirm
    └──requires──> TS-03
TS-08 areas
    └──requires──> TS-04 + TS-09 geometry gate
TS-12 AEA volumes
    └──requires──> TS-08 + TS-11 spacing + TS-10 range/interpolation
TS-14 remaining vs prior lots
    └──requires──> TS-08 + TS-02
TS-13 rounding parity
    └──requires──> TS-12
TS-15/TS-16 K-layer cut
    └──requires──> TS-04 + TS-08 + CP-06
TS-17/TS-18/TS-19 dossier fill
    └──requires──> TS-12 + TS-13 + TS-14 + TS-15 + CP-08
TS-20 PDF
    └──requires──> TS-19
TS-21 audit JSON
    └──enhances──> every TS above (write-through, not a post-pass)
TS-22 golden compare
    └──requires──> TS-13 + TS-18 + TS-21
TS-24 CLI/MCP/Antigravity
    └──requires──> one kernel implementing TS-08…TS-13
TS-07 PDF path
    └──requires──> CP-02; ──conflicts──> AF-01 silent OCR
TS-12 AEA
    └──conflicts──> AF-07 prismoidal default
TS-15 configurable thickness
    └──conflicts──> AF-06 thickness-from-K-label
TS-17 per-range clone
    └──conflicts──> AF-09 one-file-for-whole-package
v1 K95/K98
    └──conflicts──> DF-08 other categories, DF-10 THKL, AF-12 web
```

### Dependency Notes

- **Areas require confirmed lines:** Computing hatch from a guessed layer name is how the product would fail its own core value.
- **AEA requires real L:** Golden Lýtrinh already has non-20 m gaps; a constant interval will miss `30763.93`.
- **Dossier fill requires rounding parity first:** Filling KL from a Python float that Excel later `ROUND`s differently will fail TS-22.
- **K-layer cut requires preview:** Writing source DWG is an anti-feature; preview is the only safe CAD write.
- **PDF path conflicts with silent OCR:** Same ingest family, opposite trust model.
- **v1 conflicts with other earthwork categories:** Templates for lề/thay đất/đào are present so the taxonomy is known; implementing them now splits the golden target.

## MVP Definition

### Launch With (v1)

Minimum trustworthy slice: read sections → confirm lines → AEA on a user range → cut K95/K98 lifts → fill one K95 and one K98 dossier → PDF + audit, matching golden after rounding.

- [ ] TS-01 Source immutability
- [ ] TS-02 Station canon + original strings
- [ ] TS-03/TS-04 Mapping + line-role checkpoints
- [ ] TS-05 DWG ingest (primary geometry)
- [ ] TS-06 Excel/CSV ingest for areas/stations already tabulated
- [ ] TS-08/TS-09 Areas + geometry gate (đen–TK, đen–HC, TK–HC, K-layer)
- [ ] TS-10/TS-11/TS-12 Range, unequal L, AEA
- [ ] TS-13 Rounding parity
- [ ] TS-14 Remaining vs BVTC/prior lots (nền only)
- [ ] TS-15/TS-16 K-layer preview and DWG copy
- [ ] TS-17/TS-18/TS-19 Clone+fill K95 and K98 XLSM, macros intact
- [ ] TS-20 Print-area PDF
- [ ] TS-21 Audit JSON
- [ ] TS-22 Golden K95 `Km30+620–Km30+800` and K98 `Km30+087–Km30+220`
- [ ] TS-23/CP-01…CP-09 Stop-on-ambiguity
- [ ] TS-24 One core behind Antigravity, CLI, MCP
- [ ] TS-25 Vietnamese I/O
- [ ] TS-26 Working quantity workbook

PDF/image (TS-07, CP-02) is in the v1 *product* contract but can trail DWG in phase order: do not let OCR block the first golden match.

### Add After Validation (v1.x)

- [ ] DF-05 Batch all K95/K98 ranges in the đợt — trigger: one range matches golden
- [ ] TS-07 PDF/image path hardened — trigger: DWG path trusted
- [ ] DF-06 Prior-lot ledger UI — trigger: TS-14 mismatches on a second đợt
- [ ] DF-07 Muc luc/NKTC date fill from `List NKTC` — trigger: dossier print set otherwise complete

### Future Consideration (v2+)

- [ ] DF-08 Đắp lề K95, K95 thay đất, đào nền, đào khuôn — why defer: different polygons and workbooks; would dilute golden K95/K98
- [ ] DF-09 Civil 3D native objects — why defer: 2D DWG is sufficient and in-scope
- [ ] DF-10 THKL / IPC / giá trị — why defer: downstream of accepted KCS m³
- [ ] DF-11 Real compaction/lab into KT — why defer: not needed to match geometry quantities
- [ ] DF-12 Mass-haul/cost — why defer: not a KCS problem

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| TS-01 immutability | HIGH | LOW | P1 |
| TS-02 station canon | HIGH | MEDIUM | P1 |
| TS-04 line-role confirm | HIGH | HIGH | P1 |
| TS-05 DWG ingest | HIGH | HIGH | P1 |
| TS-08/TS-09 areas + gate | HIGH | HIGH | P1 |
| TS-10 range + interpolate | HIGH | MEDIUM | P1 |
| TS-12 AEA | HIGH | LOW | P1 |
| TS-13 rounding parity | HIGH | MEDIUM | P1 |
| TS-14 prior-lot remaining | HIGH | MEDIUM | P1 |
| TS-15/TS-16 K-layer cut + preview | HIGH | HIGH | P1 |
| TS-17–TS-20 KCS XLSM + PDF | HIGH | HIGH | P1 |
| TS-21 audit JSON | HIGH | MEDIUM | P1 |
| TS-22 golden compare | HIGH | MEDIUM | P1 |
| TS-23/CP checkpoints | HIGH | MEDIUM | P1 |
| TS-24 CLI/MCP one core | HIGH | MEDIUM | P1 |
| TS-07 PDF/image | MEDIUM | HIGH | P1 (capability) / phase-after-DWG |
| DF-05 batch ranges | MEDIUM | MEDIUM | P2 |
| DF-06 lot ledger UI | MEDIUM | MEDIUM | P2 |
| DF-08 other categories | HIGH later | HIGH | P3 |
| DF-09 Civil 3D objects | MEDIUM | HIGH | P3 |
| DF-10 THKL/IPC | MEDIUM | HIGH | P3 |
| AF-* items | — | — | Do not build |

**Priority key:**
- P1: Must have for launch (K95/K98 vertical slice)
- P2: Should have once one range is trusted
- P3: Nice to have after product-market fit on K95/K98

## Competitor Feature Analysis

| Feature | Manual CAD+Excel (current) | Civil 3D / OpenRoads / Trimble | QLCL GXD / Excel KCS macros | Our Approach |
|---------|----------------------------|--------------------------------|-----------------------------|--------------|
| Section geometry | Hatch by hand | Surfaces/corridors, section views | Import CAD/Lisp params | 2D DWG + confirmed lines; PDF only after CP-02 |
| Method | Whatever the hatch+Excel does | AEA / prismoidal / composite, curve correction | Spreadsheet AEA | **AEA only**, copied from golden `dtich`/`KL` |
| Station range | Pre-sliced sheets | Named boundaries / station range reports | Start/end lý trình in one Excel | Arbitrary range + interpolate ends; still emit per-range XLSM |
| K-layer cut | Offset/hatch in DWG | Material criteria / corridor shapes | Not CAD | Configurable thickness/extent, preview, copy DWG |
| KCS dossier | Fill XLSM by hand | Not their job | Auto PYC/NT/KL from Excel | Clone the **existing** K95/K98 `.xlsm`, fill cells, keep VBA |
| Prior lots / còn lại | `Chi tiet KL DAP NEN` columns | Material lists, not Vietnamese đợt | Varies | First-class ledger so this đợt matches golden |
| Audit | None | XML reports, assumptions often hidden | Little provenance | Audit JSON + station diffs (TS-21/TS-22) |
| Trust model | Engineer is the audit | Software total is trusted | Macro total is trusted | Halt on ambiguity; human CPs; golden parity |
| Scope | Everything, slowly | Earthwork + mass haul | Many form types | **K95/K98 only** in v1 |

Civil 3D users still expect: pick a method, see included material in section view, report a station range, and know that curve-correction/spacing can change the total. We keep the review/disclosure behavior and drop corridor/mass-haul.

QLCL GXD users still expect: PYC, NT, phụ lục cao độ/KTHH, phụ lục khối lượng, batch print. We keep that package shape via the golden XLSM rather than a parallel form engine.

## Sources

Golden package (direct inspection, HIGH for “what v1 must emit”):

- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/02 Dap nen K95/*.xlsm` — 6 range dossiers; sheets `DATA`, `Tong hop`, `Lýtrinh`, `dtich`, `KL`, `KT`, `PYC`, `NT`, `Muc luc`, `In HS`
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/03 Dap K98/*.xlsm` — 11 range dossiers
- `templates/.../02 Ban ve hoan cong/Chi tiet KL DAP NEN theo MC.xlsx` — per-station BVTC / prior lots / nền vs lề
- `templates/.../02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` + `.csv` + `plot.log`
- `templates/.../03 Khoi luong - Gia tri/THKL dot 13 doan Km30-32.xlsx` — downstream, not v1
- `templates/.../List NKTC dot 13 Km30-32.xlsx` — NT dates/layers per category
- Observed formulas: `dtich!G27=(D26+D27)/2*C27`; `KL!I14=IF($D14>0,E14*(F14+F13)/2,"")`; `Muc luc!I51=ROUND(HLOOKUP(...),2)`; named ranges `dtichtt`, `lytrinh1`, `kthuoctt`
- Observed anti-data: `ĐO CHAT!W30=RANDBETWEEN`; leftover `TĐ` control points; `#REF!` on `dtich`; THKL `DatK98` still titled K95

Project contract:

- `.planning/PROJECT.md` — v1 K95/K98, checkpoints, immutability, golden match after rounding

External (MEDIUM unless noted; websearch `--verified` = MEDIUM; webfetch PDF export = LOW, not used as authority):

- [TCVN 9436:2012](https://thuvienso.hcmute.edu.vn/tailieu/2019/20190303/nhanprovt/tcvn_9436_2012_tieu_chun_thi_cong_va_ng_7845.pdf) — Table 2: K is compaction vs depth/class, not lift geometry (extracted from official PDF text)
- [Công văn 6553/BGTVT-CQLXD (2022-06-29)](https://caselaw.vn/van-ban-phap-luat/431684-cong-van-so-6553-bgtvt-cqlxd-ngay-29-06-2022-cua-bo-giao-thong-van-tai-thong-nhat-mau-ho-so-nghiem-thu-quy-trinh-thu-tuc-nghiem-thu-thanh-toan-trong-giai-doan-thuc-hien-du-an-cac-du-an-ket-cau-ha-tang-giao-thong-do-bo-giao-thong-van-tai-quan-ly) — PYC + NTCVXD; K95/K98 listed as separate NT steps
- [Civil 3D sectional volumes](https://help.autodesk.com/cloudhelp/2020/ENU/Civil3D-UserGuide/files/GUID-1E3A9CD9-DFD6-4455-9EB1-D8E46721A0B4.htm) — AEA / prismoidal / composite; first sample line volume 0
- [Excel floating-point / ROUND / Precision as displayed](https://learn.microsoft.com/en-us/office/troubleshoot/excel/floating-point-arithmetic-inaccurate-result) (updated 2026-03-30)
- [Workbook.ExportAsFixedFormat](https://learn.microsoft.com/en-us/office/vba/api/excel.workbook.exportasfixedformat) — print areas honored unless ignored
- [Tesseract ImproveQuality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) — dictionaries vs digits; tables weak
- [QLCL GXD sample dossiers](https://qlcl.gxd.vn/bieu-mau/ho-so-chat-luong.html) — market expectation for PYC/NT/KL automation
- [FHWA Federal Lands earthwork (Section 200)](https://highways.dot.gov/sites/fhwa.dot.gov/files/docs/federal-lands/construction/14886/section-200.pdf) — AEA, extra stations, payment limits
- OpenRoads / Trimble corridor reports (cached sibling research, MEDIUM) — visual review + method disclosure are table stakes in desktop earthwork tools

Gaps (do not pretend they are closed):

- Exact compacted lift thickness for this BOT package is **not** in TCVN Table 2; it must be reverse-engineered from the golden Tong hop / DWG offsets during a later phase.
- Whether “thực tế” in KL is always this-đợt remaining (TS-14) vs as-built polygon must be confirmed by comparing computed Hatch vs `Chi tiet KL DAP NEN` G/I columns on the golden K95 range.
- DWG layer names were not fully recovered without a DXF library; mapping profile is therefore a v1 requirement, not an assumed layer list.

---
*Feature research for: KCS Tool — K95/K98 earthwork quantities and acceptance dossiers*
*Researched: 2026-08-27*
