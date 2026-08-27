# Pitfalls Research

**Domain:** Road cross-section earthwork quantities and Vietnamese KCS dossiers (K95/K98 v1)
**Researched:** 2026-08-27
**Confidence:** MEDIUM overall — HIGH for sample-workbook failure modes (direct inspection of `templates/`); MEDIUM for library/CAD/AEA behavior (official docs + web, GSD `classify-confidence` rates webfetch/websearch MEDIUM when verified); LOW / unknown for Vietnamese regulatory K95/K98 thickness, testing frequency, and compaction factors — those must be derived from golden samples, not invented.

This file is the pitfalls dimension only. Roadmap phases below are **suggested names** for `/gsd-new-project` sequencing (no ROADMAP.md exists yet).

---

## Critical Pitfalls

### Pitfall 1: Units, scale, and coordinate transforms look right on screen and still explode area

**What goes wrong:**
A 1 000× linear unit error (mm stored as m, or m read as mm) becomes a **1 000 000× area error**. A paperspace plot scale (sample `plot.log` records `1:0.213993` and `1:0.19538` in the same DWG) or a vertical exaggeration on mặt cắt ngang quietly scales only one axis. Block INSERT scale, OCS extrusion, and UCS origins move geometry without changing how the sheet *looks*. The resulting polygon still looks like a road section; the number is garbage.

**Why it happens:**
DXF/DWG coordinates are unitless; `$INSUNITS` is the modelspace unit flag and ezdxf's `modelspace.units` is always 0 (unitless) — using it as meters is a real bug. CAD auto-scales XREFs/blocks when source and host INSUNITS differ. Cross-section sheets are often 2D layouts in modelspace, not station/offset world coordinates. PDF print from CAD bakes viewport scale. Visual review compares shape, not a known dimension.

**How to avoid:**
- Canonical model: meters, station increasing, offset signed (document left-negative vs left-positive once per project mapping).
- On ingest, read `$INSUNITS` and `$MEASUREMENT`, then **measure a known dimension** (labeled offset, 2 m shoulder, grid). Refuse compute until the user confirms independent **H scale and V scale**.
- Never treat `plot.log` plot scale as geometry scale.
- Convert OCS→WCS; explode/apply INSERT scale explicitly; reject non-uniform scale on bulged polylines.
- Store the transform in the audit JSON (units, scales, origin, confirmation id).

**Warning signs:**
Areas ~10⁶ too big/small vs sample; offsets of 8 500 instead of 8.5; elevations 311 000 instead of 311; mixed plot scales in `plot.log`; `$INSUNITS` 0 or 4 on a drawing labeled meters.

**Phase to address:**
Geometry ingest (before any area). Golden tests must include a deliberate mm/m fixture that must fail closed.

**Concrete failure that passes visual review:**
PDF of MC looks identical at 1:100 vs 1:200. User sees a familiar section. Area quadruples. Volume follows.

---

### Pitfall 2: Cross-section grouping and order (wrong MC, right-looking table)

**What goes wrong:**
Many mặt cắt live in one DWG, tiled in modelspace and/or paperspace layouts (`In A3 dao`, `30087-31280`). Grouping by proximity, by layout, or by the nearest `Km…` TEXT attaches the wrong polygon to the wrong station. Unsorted stations make `L = sta[i]-sta[i-1]` negative or huge. Duplicate stations from overlapping layouts double-count a slice.

**Why it happens:**
There is no Civil 3D sample-line object in v1 (out of scope). TEXT labels drift. Layout names use compact stations (`30087-31280`) while model TEXT uses `Km30+087`. Spatial clustering merges two adjacent sheets.

**How to avoid:**
- Identity of a section is `(station_m, source_handle_or_bbox, user_confirmed)`.
- Group candidates, then **require user confirmation** of the set and order before compute (PROJECT.md checkpoint).
- Sort by canonical station; fail on duplicates unless the user marks left/right carriageway or a named cọc (`30-NC27`).
- Do not use paperspace title blocks as geometry.

**Warning signs:**
Station list not monotone; two polygons share a bbox; table order follows CAD draw-order not chainage; a gap of 200 m next to 20 m without a flag.

**Phase to address:**
Geometry ingest + line-semantics checkpoint.

---

### Pitfall 3: Station parsing — `Km30+087`, `Km30087`, `30+087.00`, `30763.93`, `Km30+103,11`

**What goes wrong:**
Parsers that "strip non-digits" turn `Km30+087` and `Km30087` into the same integer (good) but also turn `Km3+0087` or `30.087 km` into collisions. Compact encoding `30620` with template `MID(...,1,D3)` and `D3=2` means "first two digits are km". That breaks at km≥100 and at km<10. Filename `Km30087-Km30220` vs sheet `Km30+620 - Km30+800` vs cọc `30-31` vs fractional `30763.93` vs comma `Km30+763,93` vs `Km30103.11` are **all in the sample set**. A miss here assigns areas to the wrong interval; the table still prints `Km30+xxx` via number format `"Km"#"+"000.00`.

**Why it happens:**
Excel stores compact meters (`30620`) and *displays* `Km30+620`. VBA/macros and `Muc luc!D8` rebuild strings with `MID`. Humans mix plus, comma, dot, spaces. `MATCH` in `In HS` is called **without match_type** (Excel default approximate). `IFERROR(VLOOKUP(...),0)` hides a miss as station 0.

**How to avoid:**
- One canonical type: `station_m: float` plus `original: str` plus `compact: int` only when the value is within 0.001 of an integer millimetre.
- Accept the sample grammar explicitly: `Km?\s*\d+\s*\+\s*\d+([.,]\d+)?`, compact `\d{5,6}([.,]\d+)?`, cọc `\d+-\d+|…-NC\d+`.
- Vietnamese decimal: comma is decimal in labels/sheet names; compact `30620` is **not** 30.620 km.
- Exact lookup only (`VLOOKUP` range_lookup 0, `MATCH` type 0). Log misses; never coerce to 0.
- Preserve original text for hồ sơ output (PROJECT.md).

**Warning signs:**
Two originals map to one canonical; `In HS!B2=30620` formatted as `Km30+620` while filename says something else; `MATCH` hits the wrong row on an unsorted list; leftover `Km49+311.61` text from an older project still in `dtich` headers.

**Phase to address:**
Ingest & identity — first computational phase, with a table-driven parser test file taken from every sample filename/sheet/cell format.

---

### Pitfall 4: Line semantics — đen / thiết kế / hoàn công / lớp K by color, layer, or linetype

**What goes wrong:**
The tool hatches "the black line to the red line" on the wrong pair. Existing ground (đường đen), design, as-built, and K-layer boundaries often share layers or are color-by-entity. Plot styles (CTB) and PDF print make everything black. A hatch that *looks* like fill K95 is a leftover from another lớp.

**Why it happens:**
PROJECT.md already states CAD names/colors change per project. Sample CSV is three points, not a legend. DXF color 7 vs 250 vs layer color. Vision/OCR on PDF has no reliable color.

**How to avoid:**
- Per-project mapping file: layer/color/linetype/weight → role, with a **user confirmation step** before compute.
- Never default "darkest line = existing".
- If PDF/raster: user traces or accepts proposed polylines; do not auto-assign roles.
- Audit records the mapping version and entity handles.

**Warning signs:**
Area ≈ full embankment when the KCS sheet's *thực tế* is ~12 m² (sample K95 `dtich` E26≈11.84 vs design D26=734.55); K98 workbook `dtich` still labeled `Đắp đất nền đường K95`.

**Phase to address:**
Line semantics checkpoint. Golden tests must pin the mapping used for the sample DWG, not a guessed ACI table.

**Unknown (do not invent):**
Which exact layers/colors in `BVHC dao dap dot 13.dwg` mean which role — extract during geometry-ingest research/spike against the DWG, not from regulation folklore.

---

### Pitfall 5: Intersections and topology (visually closed, computationally open)

**What goes wrong:**
A 1 mm gap, a self-crossing at a slope intersection, a polyline that is not `closed` (LWPOLYLINE flag), or a bulge ignored as a chord, all produce a plausible polygon. Shapely still returns `.area` on invalid geometry. `make_valid` / `buffer(0)` can split a bow-tie into two polygons (areas **add**) or drop spikes to LineStrings (area 0). Overlapping K-layer polygons double-count if union is skipped.

**Why it happens:**
CAD users close by eye. `get_points("xy")` in ezdxf **drops bulge**. Hatches vs boundary polylines disagree. Boolean difference of design−existing creates slivers.

**How to avoid:**
- Refuse `is_valid=False`; surface `is_valid_reason`; checkpoint, do not silent-repair into a pay quantity.
- Expand bulges to arcs before area (`xyb` / `virtual_entities`).
- Require closed rings (flag or first≈last within a documented tolerance, then still check validity).
- Layer areas: compute each lớp as a simple polygon; assert pairwise overlap area < epsilon or user-approved shared boundary.
- Compare CAD AREA / sample cell vs engine on the same ring (golden).

**Warning signs:**
`explain_validity` contains `Self-intersection`; area changes after `make_valid`; left+right ≠ total; hatch area ≠ polyline area.

**Phase to address:**
Area engine, with fixtures: open ring, bow-tie, bulge vs chord, overlap.

---

### Pitfall 6: Partial chainage ranges and irregular L

**What goes wrong:**
User asks Km30+650–Km30+700 but sections exist at 620, 640, 660, …. Using full 20 m slices overstates volume. Skipping a mid-range section uses a 40 m L across a break. Sample **does** use actual deltas, including `30763.93` with L=3.93 then 16.07 back to 30780 — a parser that snaps to 20 m grid is wrong. Sample K98 files jump `30220` → `30260` (40 m gap). Treating the gap as fill **or** as "no work" without a flag both can look tidy.

**Why it happens:**
AEA wants consecutive representative sections. Software likes uniform grids. Template `dtich` C column: `IF(B27-B26>0,B27-B26,"0")` — **string `"0"`** on non-positive gaps, silently dropping reverse/duplicate stations.

**How to avoid:**
- Volume only between consecutive confirmed sections whose stations lie in range.
- If a range bound falls between sections: insert an interpolated area at the bound (document method), split L; do not invent this as TCVN — **verify against sample if a bound ≠ a cọc**.
- Flag gaps > configured threshold (start 25 m, tune from sample) as checkpoint: bridge, culvert, missing MC, or true skip.
- Use numeric L, never the string `"0"`.

**Warning signs:**
All L=20 except the ones that aren't; string zeros in C; K98 In HS lists many ranges in one book selected by `L1`.

**Phase to address:**
Volume & range engine.

**Unknown:**
Why 30220–30260 is empty (structure vs not-yet vs other hạng mục). Do not auto-fill.

---

### Pitfall 7: Area sign, left/right, and overlap

**What goes wrong:**
Shoelace sign depends on winding. Taking `abs()` hides a reversed ring that actually included the wrong side of tim. Left and right computed independently then summed can overlap at centerline or miss a median. Sample `Tong hop` has separate trái/phải columns and keys `l{layer}c{station_index}` plus `D{side}L{layer}COC{station}`. Summing the wrong side pair, or summing K26:L26 (2 layers) vs K:BZ (all layers) vs M:AC (skip layers 1–2), is **already in the templates**.

**Observed in samples (HIGH):**
- K95 `dtich!E26=SUM(K26:L26)` (layers 1–2 only) then later rows `SUM(K:BZ)`.
- K98 `dtich!E26=SUM(M26:AC26)` (skips K,L = layers 1–2) then `E27=SUM(K27:L27)` then `E50=SUM(K50:BZ50)`.
These are plausible-looking totals. Reimplementing "the mathematically complete sum" will **fail golden tests** and also may be what a reviewer wants. Treat as a spec conflict: reproduce template formula vs compute independent total, and **diff them**.

**How to avoid:**
- Engine computes signed area, then project rule: fill areas positive; cut vs fill is a later hạng mục.
- Always emit left, right, total, and overlap.
- Golden tests: match template cell formulas for dossier fill; separately report engine-true sum if they diverge.
- Do not `abs()` without logging orientation.

**Warning signs:**
K98 labeled K95 in `dtich`; first-row SUM range ≠ later rows; left+right ≠ VLOOKUP total.

**Phase to address:**
Area engine + KCS fill (two different truths).

---

### Pitfall 8: Rounding timing — display 0.00 is not ROUND

**What goes wrong:**
Matching "the number on the printed page" by rounding every intermediate area produces a different total than Excel, which stores full IEEE and **formats** `0.00` / accounting `#,##0.00`. Cached values in the sample K95 `dtich` are like `11.844033177243546` and AEA `(734.55+682.5)/2*20 = 14170.5` exactly. The only `ROUND(...,2)` found is on `Muc luc` via `HLOOKUP` of layer volumes. Rounding in the engine too early makes golden tests flake by 0.01–0.04 m³ per slice, then meters cubed off the dossier.

**Why it happens:**
Excel number formats are not `ROUND`. Python `round` uses bankers rounding; Excel `ROUND` is away-from-zero on .5. `0.1+0.2` residue shows up (`K12=438.18999999999994` in DAP sheet).

**How to avoid:**
- Internal: full float (or Decimal if matching Excel becomes necessary).
- Round only at the documented report cell, with Excel-compatible ROUND, after matching the sample (`Muc luc` 2 d.p. is observed — **confirm per sheet with golden**).
- Compare tests at two levels: unrounded engine vs cached `data_only` (tolerance ~1e-6 relative) and rounded report vs displayed/printed.
- Never round L before multiplying.

**Warning signs:**
Engine matches 2 d.p. per row but total is off; tests pass on `0.00` formatted CSV export but fail on `data_only`.

**Phase to address:**
Volume engine + golden tests. Do not "clean" numbers in ingest.

---

### Pitfall 9: Cumulative vs current acceptance quantities (lũy kế / đợt / còn lại)

**What goes wrong:**
Writing this đợt's volume into `Muc luc` **Lũy kế** (`J9=I9+J8`) or into the wrong **Đợt N** column double-pays or under-pays. Sample DAP sheet: columns `Đợt 5`, `Đợt 7`, `Đợt 12`, `Tổng NT`, `Còn lại`; current piece is `G=D-E-F-I` (BVTC − previous đợt − remaining), `H=SUM(E:G)` (does not include còn lại). Sample DAO sheet **inconsistently** uses `L=SUM(E:K)` (includes `K=D-I` remaining, so Tổng NT collapses toward BVTC) vs `L=SUM(E:J)` on other rows. KL sheet sets Thiết kế = Thực tế = Nghiệm thu (`G13=+F13`, `H13=F13`) for that K95 file — copying "design area 734" into KL would not match.

**Why it happens:**
Payment dossiers accumulate. Column letters drift per file. `Còn lại` means leftover work, leftover this layer, or design−actual depending on sheet. IPC 13 ≠ column "Đợt 13".

**How to avoid:**
- Explicit quantity kinds in the domain model: `design`, `actual`, `accepted_this_period`, `accepted_cumulative`, `remaining`.
- Map each output cell from the **sample workbook**, not from Vietnamese synonyms.
- Never infer đợt index from folder name `dot 13`.
- Guard: `cumulative == sum(periods)` and `design ≈ cumulative + remaining` within rounding; fail closed if not.

**Warning signs:**
`J` grows while `I` is already a total; DAP `K` (Tổng NT duplicate) ≠ `H`; DAO `SUM` range changes mid-sheet.

**Phase to address:**
KCS fill, after volume engine. Needs a cell-map extracted from one K95 and one K98 golden.

---

### Pitfall 10: K95 / K98 rules guessed from regulation instead of the sample

**What goes wrong:**
Inventing lift thickness, compaction 95%/98%, K95 as "body" and K98 as "capping", or testing frequency `5000/1.13` as a legal rule. The sample **does** contain `Muc luc!R5=5000/1.13` and `Q8=IF(J8>=$R$5,1,"")` (tần suất). K95 `Muc luc` numbers layers **down from 60**; K98 golden uses layers **2 and 1**. K98 `dtich` number format and header still say K95. Wrong layer count or thickness draws pretty polylines that do not match `Tong hop` keys `l{n}c{i}`.

**Why it happens:**
Engineers know TCVN/22 TCN folklore. The approved dossier is a specific workbook with leftover cells from another project (`#REF!`, `Km49+…`, `Bắc Giang - Lạng Sơn` text in a Hữu Nghị–Chi Lăng file).

**How to avoid:**
- v1 rules = documented extraction from golden K95 + K98 workbooks + user-confirmed thickness/range config (PROJECT.md).
- Mark every compaction/thickness/frequency constant as `sample-derived, verify`.
- Do not write K-layer geometry to source DWG; preview then copy.
- Layer keys must round-trip: engine area for `(station, layer, side)` equals `VLOOKUP("l"&layer&"c"&idx, dtichtt, …)`.

**Warning signs:**
K98 file with K95 labels; `#REF!` in `dtich!C10` and `Muc luc!Q9`; named ranges `display_area_2=#N/A`, `hhkl` pointing at missing `Sheet1`.

**Phase to address:**
K95/K98 layer rules phase, **after** area/volume engines, with a written RULES.md sourced only from samples.

**Unknown business rules (explicit):**
- What `1.13` is (swell/shrink/compacted factor?).
- Legal K95 vs K98 zone geometry.
- Whether nghiệm thu must equal thực tế (true in inspected KL, maybe not always).
- Required extra MC at slope breaks vs using existing cọc only.

---

### Pitfall 11: PDF / OCR / raster as if they were CAD

**What goes wrong:**
A vector PDF from `PDF reDirect v2` still has plot scale and may flatten colors. A scan has no geometry. OCR reads `Km30+087` as `Km30+08T` or swaps comma/dot. Auto-traced polylines look like the section. Quantities then follow the trace, not the design.

**Why it happens:**
Takeoff tools encourage "just calibrate scale". PROJECT.md forbids unsupervised digitizing.

**How to avoid:**
- Classify input: DWG/DXF, vector PDF, raster.
- Vector PDF: extract paths, still require scale + role confirmation.
- Raster: propose, never compute until user confirms tim, datum, H/V scale, and each role line.
- Low-confidence tokens (OCR station, OCR elevation) block the pipeline.

**Warning signs:**
No selectable text; mixed raster/vector; plot scale ≠ 1; OCR station not in the Excel cọc list.

**Phase to address:**
Geometry ingest (PDF path), after DWG path works.

---

### Pitfall 12: DWG mutations and non-round-trip CAD

**What goes wrong:**
Opening AC1021 DWG in ezdxf without ODA File Converter fails or silently no-ops. Writing back "the same" DWG via DXF round-trip drops proxies, hatches, annotative scales, and paperspace viewports. Explode/offset for K-layer preview, then save over the source, destroys the nghiệm thu drawing. Civil 3D AEC objects are not LWPOLYLINE.

**Why it happens:**
ezdxf is DXF-native; DWG is ODA. Sample is `.dwg` 16 MB AC1021. PROJECT.md: source files immutable; Civil 3D objects out of scope.

**How to avoid:**
- Ingest: ODA→DXF or AutoCAD COM/MCP extract to a domain JSON; never require in-place DWG edit.
- Output: new file in output dir; preview in a sidecar DXF/DWG.
- After write, entity-count and bbox diff vs source; fail if source hash changed.
- If ODA is missing, fail with install instructions, do not parse binary DWG as text (layer names are not in clear ASCII in this file).

**Warning signs:**
`odafc.is_installed()==False`; entity counts collapse; paperspace layouts missing; source timestamp changed.

**Phase to address:**
Geometry ingest + export. Spike ODA vs AutoCAD COM early.

---

### Pitfall 13: XLSM macros, WMF, print areas, defined names

**What goes wrong:**
`openpyxl.load_workbook(keep_vba=True)` on the sample already warns **WMF image format is not supported so the image is being dropped**. Saving `.xlsx` or omitting `keep_vba` strips VBA (`vba=True` on both K95 and K98). Print areas are sheet-specific (`KL!C1:L58`, `dtich!A1:J161`, `NT!A1:S51`, `KT!F1:P332`, `BIA1!B2:M41`) with scales 81–95. ~600 defined names including `dtichtt`, `lytrinh1`, `kthuoctt`, plus dead `Sheet1` names. Losing `dtichtt` makes every VLOOKUP 0 — volumes print as empty/zero and look like "no work this lớp".

**Why it happens:**
openpyxl is not Excel. Print_Area as whole-column/defined-name can be dropped. DrawingML incomplete. 599 names are a minefield.

**How to avoid:**
- **Preferred on this Windows+Office machine:** `shutil.copyfile` template → output `.xlsm`, fill designated cells via Excel COM, `CalculateFull`, save, export PDF from Excel (honors print area).
- If openpyxl is used at all: `keep_vba=True`, save `.xlsm`, then **inventory** VBA part, WMF/media, print_area, page_setup, defined names vs the template; fail the job if any required part vanished.
- Fill values that feed formulas; do not rewrite AEA formulas.
- Never touch source templates (`templates/` is gitignored; still copy-out only).

**Warning signs:**
File size collapse (~2.5 MB K95 → tens of KB); macros disabled banner; print preview missing header/logo; `#NAME?` on `dtichtt`.

**Phase to address:**
KCS fill & PDF export.

---

### Pitfall 14: PDF export from the workbook is not "Save as PDF"

**What goes wrong:**
Exporting the whole workbook prints DATA, Tong hop (8348 rows, landscape), code-in sheets, and skips the actual hồ sơ print areas. Each print sheet has a different scale (KL 87, dtich 81, NT 95, KT 85, BIA 95). Wrong printer/paper (paper size 9 = A4) vs CAD A3. Vietnamese date format `"Lạng Sơn, ngày "dd" tháng "mm" năm "yyyy` uses **combining diacritics** (`ngày`); a rebuilt string in NFC looks the same but may not match a golden PDF hash.

**How to avoid:**
- Export only the print set the macros use (`Danh mục In` / `code in`). Reverse that list from the sample, do not guess.
- Use Excel `ExportAsFixedFormat` with the sheet's print area.
- Golden: PDF page count and a few raster hashes of BIA/NT/KL, not the whole-byte file if fonts substitute.

**Warning signs:**
PDF page count ≠ sample; Tong hop appears; logos missing (WMF dropped).

**Phase to address:**
KCS PDF export, after fill.

---

### Pitfall 15: Audit is a final number (not reproducible)

**What goes wrong:**
A reviewer asks "why 14170.5?" and the tool has no station pair, areas, L, formula, rounding stage, mapping version, or source hash. Re-running later on the same DWG yields a different float because order of boolean ops or CAD explode changed.

**Why it happens:**
PROJECT.md requires provenance; it is easy to ship the Excel and skip JSON.

**How to avoid:**
- Every quantity row: source files+hashes, config version, entity ids, polygon WKT or handle list, A1, A2, L, formula `L*(A1+A2)/2`, rounding stage, user confirmation ids.
- Engine must be deterministic (sort vertices/ids).
- Refuse to emit hồ sơ if audit JSON is missing.

**Warning signs:**
No JSON in output dir; JSON without formula; different totals on second run.

**Phase to address:**
Cross-cutting; enforce in volume engine and fill.

---

### Pitfall 16: Locale, Unicode paths, and Excel decimal comma

**What goes wrong:**
`float("30,087")` throws or becomes 30087 depending on locale. Sheet `Km30+763,93-Km30+980` vs `30763.93`. Path `13 Nghiem thu dot 13 Km30+087-Km32+000\01 Ho so KCS\…` plus Vietnamese names plus `+` can hit Win32 **MAX_PATH (260)**; Python open fails with FileNotFoundError that looks like a bad mapping. NFC vs NFD: sample date format uses decomposed `ngày`. Matching NFC-normalized path to on-disk NFD (or vice versa) "loses" the file. CSV header has a leading space: ` STT diem`. Elevation `+311.58` with a plus.

**How to avoid:**
- Parse numbers with an explicit function: Vietnamese labels allow comma decimal; CSV of this project uses `.` ; compact station integers never use a decimal comma in the middle of km+m.
- Open files with the OS path as opaque (Microsoft: do not normalize for Win32 I/O). Use a separate NFC key only for in-memory identity.
- Enable long paths (`LongPathsEnabled` + `longPathAware`) or `\\?\` absolute backslash paths for output.
- Round-trip original Unicode into Excel cells; do not `unidecode` names on BIA.

**Warning signs:**
Works on a short `C:\kcs\` copy, fails from the real hồ sơ tree; `Km30+087` parsed as 30.087 m; CSV columns shifted because of leading spaces.

**Phase to address:**
Ingest & identity (first).

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| `IFERROR(VLOOKUP,0)` like the template | Matches Excel when a lớp is absent | Missing geometry looks like zero work | Only when filling template cells; engine must log misses separately |
| openpyxl-only XLSM fill | No Excel COM | Lost VBA/WMF/print areas | Never as the only path on a machine that has Excel |
| `abs(shapely.area)` on invalid polygons | Always a number | Wrong topology ships | Never |
| Silent `make_valid` | Pipeline doesn't stop | Area meaning changes | Never for pay quantities |
| Assume 20 m spacing | Simple loop | Wrong L at `30763.93` | Never — sample contradicts |
| Hard-code ACI colors | No mapping UI | Next project is wrong | Never — mapping file + confirm |
| Round every area to 2 d.p. | Matches print visually | Totals diverge from Excel | Never — round at report cells only |
| Invent TCVN thickness | Feels complete | Golden fail + legal risk | Never — sample-derived + user config |
| Parse binary DWG as strings | No ODA | Empty layers | Never |
| Rewrite AEA formulas in KL/dtich | "Cleaner" workbook | Macro/print mismatch | Never — fill inputs, keep formulas |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| ezdxf + DWG | `ezdxf.readfile("*.dwg")` | ODA `odafc.readfile` or AutoCAD COM/MCP extract; check `is_installed()` |
| ezdxf LWPOLYLINE | `get_points("xy")` | `"xyb"` / `virtual_entities`; honor `closed` |
| ezdxf units | `msp.units` | `doc.units` / `$INSUNITS`; explicit conversion_factor |
| AutoCAD MCP/COM | Two engines (COM area vs Python area) | One domain core; CAD is I/O |
| openpyxl XLSM | load/save like xlsx | copy template; COM fill; or keep_vba + inventory |
| Excel COM PDF | `Workbook.ExportAsFixedFormat` whole book | Print the macro's sheet list with each print_area |
| Pillow missing | all images dropped | Depend on Pillow **and** still expect WMF loss |
| Windows paths | `/` + NFC normalize + relative `\\?\` | Absolute `\`, opaque names, long-path opt-in |
| CSV | `csv.reader` default and `float` | Strip header spaces; parse `+elev`; don't assume comma decimal in this CSV |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Loading Tong hop 8348×39 with data_only twice | Multi-second opens, RAM | Fill only needed cells; don't recompute Tong hop in Python | Already at one dossier |
| Boolean ops on unsimplified CAD polylines (thousands of vertices) | Minutes per MC | Simplify only after validity check, with documented tolerance | ~50 MC × many lớp |
| Raster OCR every page every run | GPU/CPU, nondeterminism | Cache OCR with source hash; user confirm once | Multi-page scans |
| Excel COM visible + screen updating | UI freeze | `ScreenUpdating=False`, one Excel instance | Batch of K98 files (11 in sample) |
| Re-ODA-converting 16 MB DWG per query | Slow MCP | Convert once to working DXF/JSON in output/cache | Interactive Antigravity use |

v1 scale is one user, one Windows PC, one đợt (~100 MC). Do not design a cluster. Do not skip the validity checks to go faster.

---

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Writing into source DWG/XLSM | Destroy approved hồ sơ | Read-only open; output dir only; source hash check after job |
| `odafc` executable path hijack | ezdxf docs: running an external converter is a security issue | Pin ODA path in config; don't take it from the DWG |
| Trusting OCR/LLM line roles | Wrong pay quantity | Checkpoint; no compute on low confidence |
| Macro-enabled output from untrusted templates | VBA malware | v1 only copies **this** project's templates; do not execute unknown macros |
| Path traversal in CLI output path | Overwrite elsewhere | Resolve output under a configured root |

This is a local engineering tool, not a web app. The real "security" failure is **corrupting legal quantity documents**.

---

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Dumping 80 CAD warnings | User clicks through, then gets a bad number | One checkpoint list: scale, tim, roles, invalid rings, gaps |
| Auto-fix geometry | User thinks CAD was wrong, quantities change | Show overlay; user accepts or edits |
| Replacing compact `30620` with `Km30+620` in a numeric cell | Breaks VLOOKUP | Write the type the formula expects; let number format render |
| English-only errors | KCS user stalls | Vietnamese messages, keep original filenames |
| Preview without numbers | User approves pretty lines | Preview + per-MC area vs last golden/sample |

---

## "Looks Done But Isn't" Checklist

- [ ] **Station parser:** All sample filenames, sheet names, `Lýtrinh` display formats, cọc `30-NC27`, fractional `30763.93`, comma `763,93` — verify round-trip to `station_m` and back to the cell's expected type.
- [ ] **AEA:** First row `A/2*L` vs subsequent `(A1+A2)/2*L`; empty C26 → volume 0; irregular L at NC cọc — verify against cached `data_only`.
- [ ] **SUM ranges:** Independent engine total vs template `SUM(K:L)` / `SUM(M:AC)` / `SUM(K:BZ)` — verify both are reported.
- [ ] **Thiết kế vs thực tế vs nghiệm thu vs lũy kế vs đợt:** mapped per sheet, not by synonym — verify DAP/DAO/KL/Muc luc.
- [ ] **Invalid geometry:** bow-tie fixture must **block**, not emit area.
- [ ] **Scale:** mm/m fixture must **block** without user confirm; H and V independent.
- [ ] **XLSM:** after fill, VBA present, print_area unchanged, WMF/logo policy documented, `#REF!` not introduced.
- [ ] **PDF:** page count and print set match sample, not the whole workbook.
- [ ] **Source immutability:** hashes of inputs unchanged.
- [ ] **Audit JSON:** every KL row reconstructible from JSON without the drawing.
- [ ] **Unicode paths:** job runs from the real `templates/13 Nghiem thu…` tree, not a shortened copy.
- [ ] **K98 leftover K95 labels:** tool must not "fix" labels unless the sample-derived map says to write them; golden is the approved file.
- [ ] **MATCH/VLOOKUP misses:** never stored as 0 without an explicit miss record.

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Wrong scale already in Excel | HIGH | Do not patch cells. Re-run from immutable sources with confirmed scale; replace output files only |
| openpyxl stripped VBA | MEDIUM | Discard output; copy template again; switch to Excel COM |
| IFERROR zeros from bad keys | MEDIUM | Diff engine miss-log vs Tong hop keys; rebuild `l#c#` / `D#L#COC#` |
| Invalid rings silent-repaired | HIGH | Recompute from raw polylines; quarantine affected stations |
| Wrong đợt column | HIGH | Payment risk; restore from source template; remap periods; regenerate PDF |
| Source DWG overwritten | HIGH | Restore from backup/VCS; add write-guard; treat as incident |
| Golden mismatch 0.01 | LOW | Check rounding stage first, then L, then SUM range, then left/right |
| MAX_PATH failure | LOW | Enable long paths or shorten output root; do not rename source hồ sơ |

---

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Locale / Unicode / station parsing | 1 Ingest & identity | Fixture table of every sample station string; path open from real tree |
| Source overwrite | 1 Ingest & identity | Hash before/after; write only under output root |
| Units / H-V scale / OCS / INSUNITS | 2 Geometry ingest | Known-dimension check; mm/m fixture must fail closed |
| PDF/OCR uncertainty | 2 Geometry ingest | Raster path cannot compute without confirm tokens |
| DWG/ODA/paperspace | 2 Geometry ingest | AC1021 sample loads; layout geometry not mixed into MC |
| Grouping / order / duplicates | 2–3 Geometry + semantics | Monotone stations; user-confirmed set |
| Line semantics (đen/TK/HC/K) | 3 Semantics checkpoint | Mapping file + confirm; K98-not-K95 label trap |
| Topology / bulge / overlap | 4 Area engine | Invalid fixtures block; bulge vs chord golden |
| Area SUM-range conflict | 4 Area + 7 Fill | Dual report: engine total vs template SUM |
| Partial range / irregular L / string `"0"` | 5 Volume & chainage | `30763.93` L=3.93; gap 30220–30260 flagged |
| AEA formula / first-row half area | 5 Volume & chainage | `data_only` 14170.5 style equalities |
| Rounding timing | 5 Volume + 8 Golden | Unrounded vs ROUND 2 at Muc luc |
| Cumulative vs current / đợt | 6 Quantity kinds + 7 Fill | DAP/DAO column map; lũy kế ≠ this period |
| K95/K98 rules | 6 Layer rules (sample-derived) | Layer keys match Tong hop; no invented TCVN |
| XLSM VBA / WMF / print_area | 7 KCS fill | Inventory vs template; macros run |
| PDF export print set | 7 KCS PDF | Page count / print areas |
| Audit reproducibility | 8 Golden & audit (also 5–7) | Reconstruct row from JSON; second run identical |

**Phase ordering rationale:** identity and scale before geometry; geometry and roles before area; area before volume; sample-derived K rules before drawing lớp; Excel fill last so a wrong number never lands in a macro workbook. Golden tests bind to the sample as soon as the volume engine exists, not after PDF.

**Research flags for later phases:**
- Phase 2: DWG layer/color census of `BVHC dao dap dot 13.dwg` (ODA/COM spike) — **needs deeper research**.
- Phase 6: meaning of `5000/1.13`, layer 60-down vs 1–2, thickness — **sample-derived only**.
- Phase 7: which sheets the VBA actually prints (`code in` / `Danh mục In`) — **read macros in Excel**, not guess.
- Phase 5: whether range bounds off-cọc interpolate in the approved method — **not observed; do not assume**.

---

## Sources

### Sample-derived (HIGH — direct inspection 2026-08-27)

- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/02 Dap nen K95/04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` — sheets DATA, Tong hop, Lýtrinh, dtich, In HS, Muc luc, BIA1, PYC, NT, KT, KL; AEA formulas; `ROUND` only on Muc luc; `dtichtt`; print areas; VBA present; WMF drop warning.
- `…/03 Dap K98/04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm` — same structure plus BIAN; In HS multi-range; leftover K95 formats; `#REF!` on Muc luc Q9; SUM range skip layers 1–2 on first dtich row.
- `…/02 Ban ve hoan cong/Chi tiet KL DAP NEN theo MC.xlsx` — đợt 5/7/12 vs còn lại vs Tổng NT; sheet names `Km30103-Km30200`, `31620-31760`.
- `…/02 Ban ve hoan cong/Chi tiet KL DAO NEN theo MC.xlsx` — `Km30+763,93`, `(thay đất)`, inconsistent `SUM(E:K)` vs `SUM(E:J)`; units m2.
- `…/02 Ban ve hoan cong/plot.log` — PDF reDirect v2, A3, mixed `1:0.213993` / `1:0.19538`.
- `…/02 Ban ve hoan cong/BVHC dao dap dot 13.csv` — leading space header, `+elevation`.
- `…/02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` — AC1021, 16.1 MB (binary; not used as a layer legend).
- `.planning/PROJECT.md` — immutable sources, checkpoint on PDF, golden after rounding, CLI+MCP one core.

### Official / library (MEDIUM — docs fetched; GSD webfetch/websearch MEDIUM when verified)

- [ezdxf ODA File Converter](https://ezdxf.mozman.at/docs/addons/odafc.html)
- [ezdxf units / $INSUNITS](https://ezdxf.mozman.at/docs/concepts/units.html)
- [ezdxf LWPOLYLINE bulge](https://ezdxf.mozman.at/docs/dxfentities/lwpolyline.html)
- [Shapely manual — validity, make_valid, buffer(0), area](https://shapely.readthedocs.io/en/stable/manual.html)
- [Shapely make_valid](https://shapely.readthedocs.io/en/latest/reference/shapely.make_valid.html)
- [openpyxl drawings reader — WMF dropped](https://openpyxl.readthedocs.io/en/stable/_modules/openpyxl/reader/drawings.html)
- [Microsoft MAX_PATH / long paths](https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation) (updated 2025-04-15)
- Autodesk: blocks/xrefs/images scaled on insert when INSUNITS differ
- FHWA/USACE/DOT practice: AEA `V=(A1+A2)L/2`, extra sections at breaks, round at report stage (cross-checked web; not a VN regulation)

### Do not treat as facts

- Vietnamese legal definitions of K95/K98 geometry, lift thickness, and `1.13`.
- That the template's inconsistent `SUM` ranges are "correct" engineering — they are **approved artifacts** to match or flag, not physics.

---

*Pitfalls research for: KCS Tool — automated MC earthwork quantities and K95/K98 dossiers*
*Researched: 2026-08-27*
