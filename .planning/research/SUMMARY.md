# Project Research Summary

**Project:** KCS Tool
**Domain:** Windows-local road cross-section earthwork quantities and Vietnamese K95/K98 KCS acceptance dossiers
**Researched:** 2026-08-27
**Confidence:** HIGH for v1 approach (stack, golden-package features, immutability, AEA); MEDIUM for K-layer thickness, rounding-tie policy, and DWG layer census

## Executive Summary

KCS Tool is a one-user Windows workstation product: Antigravity drives a shared Python calculation core through CLI and MCP so a KCS engineer can ingest 2D mặt cắt, confirm line roles, compute verifiable K95/K98 areas and average-end-area volumes, preview lift cuts, and emit a cloned `.xlsm` dossier plus PDF without ever overwriting approved sources. Experts in this niche do not rebuild Civil 3D corridors or generic form engines — they extract geometry, apply the payment method already in the signed workbook (`V = L × (A₁ + A₂) / 2`), and fill the existing MOT-style KCS package (PYC, NT, KL, dtich, bìa). v1 is that vertical slice only, proven against one golden K95 range (`Km30+620–Km30+800`) and one golden K98 range (`Km30+087–Km30+220`) in `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/`.

Recommended approach: Python 3.12 `kcs_core` (shapely + `Decimal` + pydantic IR) behind thin `kcs_cli` and `kcs_mcp`. AutoCAD MCP is the only DWG host — open source read-only, export a work DXF, draw/save only on a new copy. Excel COM (`pywin32`) is the only XLSM/PDF host — byte-copy template, write mapped cells, `CalculateFull`, `ExportAsFixedFormat` with print areas on. ezdxf and openpyxl never open `.dwg` or `save()` a KCS `.xlsm`. Human checkpoints (CP-01…CP-09) are product behavior: CLI and MCP must refuse CAD/Excel writes without the same approval tokens. Cockburn test: with AutoCAD and Excel closed, `pytest` still matches golden KL after rounding from committed JSON/DXF fixtures.

Key risks are not missing features — they are silent wrong pay quantities: unconfirmed H/V scale, guessed đen/TK/HC/K lines, invalid rings auto-repaired, 20 m station grids, rounding every intermediate, openpyxl destroying VBA, and inventing K95/K98 thickness from TCVN folklore. Mitigate by failing closed at named gates, matching approved templates after documented rounding, writing only under `runs/<run_id>/out/`, and treating leftover workbook junk (`RANDBETWEEN`, `#REF!`, K95 labels inside a K98 file) as artifacts to preserve or flag — not as physics to fix.

## Key Findings

### Recommended Stack

See [STACK.md](STACK.md). One local CPython 3.12 venv (`uv`). Do not share AutoCAD MCP's 3.11 venv. Do not add a web app, Docker, Civil 3D plugin, Node kernel, ODA File Converter, mcp 2.x, Prefect FastMCP, pandas, xlwings, or OCR libraries in v1.

**Core technologies:**
- **Python 3.12.10** (`>=3.10,<3.14`): shared domain core, CLI, KCS MCP — already on this machine; wheels for shapely/ezdxf/pywin32/pymupdf.
- **AutoCAD + AutoCAD MCP v3.0.0** (`D:\projects\autocad-mcp`): in-process DWG open / `save_as_dxf` / draw / SaveAs copy / plot. Sample DWG is AC1021 16.8 MB; ezdxf cannot read DWG. Never QSAVE the source.
- **Excel + pywin32 312 COM**: XLSM copy/fill/`CalculateFull`/PDF. K95/K98 templates contain VBA and/or ActiveX, OLE, VML, printerSettings, externalLinks. openpyxl `save()` will corrupt them. `Workbooks.Open(..., UpdateLinks=0)`.
- **mcp Python SDK 1.x** (pin `mcp[cli]>=1.17,<2`; local 1.27.2): KCS FastMCP stdio server, same style as autocad-mcp. Do not nest MCP servers — Antigravity orchestrates AutoCAD MCP and kcs MCP as siblings.
- **ezdxf 1.4.4**: parse/write DXF only, after AutoCAD export or from committed fixtures.
- **shapely 2.1.2 (pin exact)**: 2D polygon area, boolean, `offset_curve`. GEOS orientation is wheel-dependent.
- **openpyxl 3.1.5**: read xlsx/xlsm/csv-adjacent; write **new** quantity `.xlsx`. Never `Workbook.save` on KCS `.xlsm`.
- **pydantic 2.13 + `decimal.Decimal`**: IR, audit JSON; Decimal serializes as strings. No builtin `round()`, no float `==`.
- **PyMuPDF 1.28.2**: vector PDF paths + pixmap for the later PDF/image path. Not a quantity source until CP-02.
- **pytest 9.x + ruff + `PYTHONUTF8=1`**: golden JSON compare; Vietnamese paths/sheet names.

**Host vs core (do not mix):**

```
Antigravity
  ├─ kcs CLI / kcs MCP  →  kcs_core (shapely, Decimal, pydantic)
  ├─ AutoCAD MCP        →  AutoCAD  (DWG I/O only)
  └─ Excel COM          →  Excel    (from kcs_core.office; not Excel MCP writes)
```

Civil 3D MCP stays unconnected. Corridor/surface volumes are a different method than the golden AEA appendix.

### Expected Features

See [FEATURES.md](FEATURES.md). Traceability, source immutability, station normalization, rounding parity, and golden compare are user-visible behavior.

**Must have (table stakes) — v1 launch:**
- Source files immutable; writes only to a new output tree with hashes (TS-01)
- Station canon + original display strings (`Km30+087` / `Km30087` / `30763.93` / comma decimals) (TS-02)
- Per-project mapping + human confirm of đen / thiết kế / hoàn công / K bounds on every section (TS-03, TS-04)
- DWG ingest (primary) and Excel/CSV ingest; never edit source (TS-05, TS-06)
- Areas đen–TK, đen–HC, TK–HC, each K layer; geometry gate before totals (TS-08, TS-09)
- Arbitrary chainage range, unequal L, extra cọc, AEA only (TS-10, TS-11, TS-12)
- Rounding parity with golden cells; remaining vs BVTC/prior lots, nền only — do not swallow lề (TS-13, TS-14)
- Configurable K95/K98 lift cut, preview, DWG **copy** after approve (TS-15, TS-16)
- Clone matching K95/K98 `.xlsm` per range, fill print set, keep VBA/formulas/print areas, PDF (TS-17–TS-20)
- Audit JSON; golden K95 `Km30+620–Km30+800` and K98 `Km30+087–Km30+220`; stop on ambiguity (TS-21–TS-23)
- One core behind Antigravity, CLI, MCP; Vietnamese I/O; working quantity workbook (TS-24–TS-26)
- Checkpoints CP-01…CP-09 as features, not optional UX

**Should have (after one range is trusted):**
- Batch all 6 K95 + 11 K98 ranges in the đợt (DF-05)
- Hardened PDF/image path (TS-07 / DF-04) — v1 contract, but **do not block first golden match**
- Prior-lot ledger UI (DF-06); Muc luc/NKTC date fill from existing lists only (DF-07)

**Defer (v2+). Do not invent extra platforms or categories:**
- Đắp lề K95, thay đất, đào nền, đào khuôn (DF-08)
- Civil 3D alignments / sample lines / surfaces / corridors (DF-09)
- THKL / IPC / giá trị fill (DF-10)
- Lab compaction into KT, mass-haul, cost, web app (DF-11, DF-12, AF-12)

**Do not build:** silent OCR to quantities, overwrite sources, generic KCS form designer, prismoidal default, Precision as displayed, one XLSM for the whole Km30–32 package, mix lề into nền, auto-close gaps, treat `RANDBETWEEN` / leftover `TĐ` as project data.

### Architecture Approach

See [ARCHITECTURE.md](ARCHITECTURE.md). Resolve the one stack conflict now: **v1 DWG path is AutoCAD MCP → work DXF → ezdxf, not ODA `odafc`.** Architecture's hexagonal idea stands; its ODA adapter does not. No Protocol forest, no plugin host, no database, no in-process AutoCAD plugin.

**Prescribed layout:**

```
src/kcs_core/     model, calc, pipeline, store, cad (DXF only), office (COM fill)
src/kcs_cli/      argparse → pipeline
src/kcs_mcp/      FastMCP tools → pipeline (run_id handle; no write_file / send_command)
tests/golden/     extracted station/area/volume JSON — not the 16 MB DWG / 2 MB XLSM
```

**Major components:**
1. **`kcs_core.model`** — versioned IR (`kcs-ir/1`): Station (raw + meters), Polyline, Section, LayerGeom, EndArea, IntervalVolume, Gate, Approval, provenance
2. **`kcs_core.calc`** — the only place formulas live: close rings, area, K offsets, AEA `V=L*(A1+A2)/2`, rounding policy. Shapely stays here. Floats never stored as the quantity.
3. **`kcs_core.pipeline`** — ordered use cases + gate checks; CLI and MCP are copy-paste thin
4. **`kcs_core.cad`** — ezdxf on DXF/fixtures; does not open `.dwg`; does not call AutoCAD
5. **`kcs_core.office`** — CSV/XLSX ingest; `shutil.copy2` + Excel COM for XLSM/PDF
6. **`kcs_core.store`** — run tree, SHA-256 sources, refuse writes to source paths, staging → `out/` atomic promote
7. **Drivers** — CLI, FastMCP, pytest all call `pipeline.*`

Gates: `INGESTED → GEOMETRY_CONFIRMED → LINES_IDENTIFIED → QUANTITIES_PREVIEWED → LAYERS_PREVIEWED → DOSSIER_PREVIEWED → COMMITTED`. `commit` is illegal until every required gate is approved. Reject returns to the earliest dirty gate.

Pick one AEA ownership in the XLSM phase and record it in IR: either fill volumes from `calc.aea` and freeze Excel formulas, or fill areas only and golden-test Excel's `L*(A1+A2)/2` against `calc.aea`. Never both silently.

### Critical Pitfalls

See [PITFALLS.md](PITFALLS.md). These must shape phases — not get a later hardening pass.

1. **Unconfirmed scale / units / paperspace** — 1000× linear becomes 1e6× area; sample `plot.log` already has `1:0.213993`. Measure a known dimension; confirm independent H and V scale before any area. Never treat plot scale as geometry scale.
2. **Wrong line roles and silent topology repair** — guessed đen/TK/HC/K or `make_valid`/`abs(area)` on invalid rings ships a pay quantity. Mapping file + CP-03; refuse `is_valid=False`; expand bulges (`xyb`); halt, do not auto-close.
3. **Station identity and irregular L** — sample mixes `Km30+087`, `Km30087`, `30763.93`, comma decimals, cọc `30-NC27`. Never snap to 20 m. Never `LEFT/RIGHT` or `IFERROR(VLOOKUP,0)` as engine behavior.
4. **Rounding too early / two AEA cores** — Excel formats `0.00`; only `Muc luc` was observed using `ROUND(...,2)`. Carry full precision; round at documented report cells with Excel-compatible ROUND (not Python bankers). One kernel.
5. **openpyxl save on KCS `.xlsm` / overwrite sources** — strips VBA/ActiveX/print areas; legal record destroyed. Byte-copy + Excel COM; output dir only; hash sources after the job.
6. **Invented K95/K98 rules and wrong quantity kind** — TCVN Table 2 is compaction vs depth, not 20 cm lifts. `thực tế` is this đợt remaining, not lifetime as-built. Extract thickness/width and cell maps from golden Tong hop / DAP columns; do not swallow lề.

## Implications for Roadmap

v1 = one K95 + one K98 range matching golden after rounding, with checkpoints and immutable outputs. PDF/image ingest trails DWG. No other hạng mục, no Civil 3D objects, no THKL, no web.

### Phase 1: Identity, IR, immutable store, CLI skeleton
**Rationale:** Every later table keys on station identity, Decimal, and never-write-sources. Cheap, unblocks everything. Numbers before CAD.
**Delivers:** `kcs_core.model` + `store` + argparse CLI that can start a run, hash sources, refuse source-path writes, persist `kcs-ir/1` JSON. Station parser round-trip. `PYTHONUTF8=1`. No AutoCAD, no Excel COM yet.
**Addresses:** TS-01, TS-02, TS-25; CP-01 lock; TS-24 skeleton
**Avoids:** Pitfall 3 (station grammar), 16 (locale/Unicode/MAX_PATH), 12/13 source overwrite
**Stack:** Python 3.12, uv, pydantic, pytest, ruff

### Phase 2: Golden AEA kernel (no CAD)
**Rationale:** Product value is matching approved m³. Prove it from extracted golden areas before touching DWG.
**Delivers:** `calc.aea` + rounding policy tests against committed JSON from K95 `Km30+620–Km30+800` and K98 `Km30+087–Km30+220`. Unequal L (`30763.93` → 3.93 then 16.07). First-row area-only / degenerate volume. Gap flag (e.g. 30220–30260) — do not auto-fill. Quantity kinds: design / actual / accepted_this_period / remaining.
**Addresses:** TS-10, TS-11, TS-12, TS-13, TS-14 (ledger fields, not UI), TS-22 partial
**Avoids:** Pitfall 6 (20 m grid, string `"0"`), 8 (early ROUND), 9 (lũy kế vs đợt), AF-07 prismoidal
**Research during planning:** lock rounding/tie from cached KL/`Muc luc` cells — do not assume 2 d.p. everywhere.

### Phase 3: Area / topology engine
**Rationale:** Volumes are only as honest as the polygons. Synthetic fixtures catch bow-ties before a 16 MB DWG exists.
**Delivers:** `calc` polygonize, signed area, left/right/overlap, K-layer rings from labeled faces + thickness/width **config** (values still placeholders until Phase 5). Invalid geometry fails closed. Dual report: engine total vs template SUM ranges (`SUM(K:L)` vs `SUM(K:BZ)` vs K98 skip layers 1–2).
**Addresses:** TS-08, TS-09, TS-23 (geometry)
**Avoids:** Pitfall 5 (gaps, bulge-as-chord, silent `make_valid`), 7 (`abs()`, wrong SUM)
**Implements:** `kcs_core.calc` only; tests must not import cad/office

### Phase 4: DWG ingest via AutoCAD MCP + line-role checkpoints
**Rationale:** Geometry host is AutoCAD, calculation host is Python. Export DXF once per ingest; cache under the run dir. Mapping is per-project, never a hardcoded ACI table.
**Delivers:** Antigravity/CLI path: AutoCAD MCP `drawing.open` (no QSAVE) → `save_as_dxf` work copy → ezdxf → Section drafts. Known-dimension H/V scale confirm. User confirms section set/order and line roles (CP-02 N/A for DWG unless scale/tim unclear; CP-03, CP-04). Excel/CSV ingest of tabulated stations/areas as corroboration (`Chi tiet KL DAP NEN theo MC.xlsx`), not as geometry. Committed DXF/JSON fixtures so pytest stays headless.
**Addresses:** TS-03, TS-04, TS-05, TS-06
**Uses:** AutoCAD MCP, ezdxf, openpyxl/csv reads
**Avoids:** Pitfall 1 (scale), 2 (grouping/order), 4 (line semantics), 12 (ezdxf-as-DWG-reader, in-place save). **Not ODA.**
**Implements:** `kcs_core.cad` (DXF), pipeline ingest; AutoCAD stays a sibling process

### Phase 5: Range freeze, remaining ledger, K-layer preview and DWG copy
**Rationale:** Lift geometry is config + preview, not the string K95. CAD write is the irreversible step in the engineer's mind — gate it.
**Delivers:** CP-05 station list + interpolation record (only if a bound falls between cọc — method must be verified, not assumed). TS-14 remaining vs BVTC/prior lots for nền; keep lề as a leftover column. Sample-derived thickness/half-width from K98/K95 `Tong hop` (observed ~8.5 m half-width, ~1.275 m thickness — **confirm, do not freeze from this summary**). CP-06 preview hatch/labels; AutoCAD MCP writes a **new** DWG under staging only after approve. Source hash unchanged.
**Addresses:** TS-14, TS-15, TS-16, CP-05, CP-06
**Avoids:** Pitfall 10 (invented TCVN lifts), AF-06, AF-10 (mix lề), AF-02 overwrite

### Phase 6: XLSM clone-fill + print-set PDF (Excel COM)
**Rationale:** Practitioners submit that workbook. Filling before the number is trusted would stamp a wrong pay quantity with macros.
**Delivers:** Byte-copy golden-shaped K95/K98 `.xlsm` into staging. Write mapped cells only (`DATA`, `Lýtrinh`, `dtich`, `KL`, identity). Preserve VBA, named ranges `dtichtt`/`lytrinh1`/`kthuoctt`, print areas, hidden sheets. `CalculateFull`. CP-08 cell diff. PDF via `ExportAsFixedFormat` on the macro print set (`IgnorePrintAreas=False`) — not the whole workbook (skip Tong hop 8k rows). Working quantity `.xlsx` (TS-26). Inventory fail if VBA/print_area vanished.
**Addresses:** TS-17–TS-20, TS-26, CP-08, CP-09
**Uses:** pywin32 COM; openpyxl only for reads / new xlsx
**Avoids:** Pitfall 13 (openpyxl save, WMF drop as sole path), 14 (whole-book PDF), 9 (wrong đợt column), AF-16 rewrite VBA
**Decision to lock here:** fill volumes from core vs leave KL/dtich formulas — one path, golden-tested.

### Phase 7: MCP + audit pack + golden K95/K98 close
**Rationale:** Same functions as CLI. Writes still require CP tokens. v1 is done when both representative dossiers match after rounding and a reviewer can reconstruct every m³ from `audit.json` without the drawing.
**Delivers:** `kcs_mcp` FastMCP tools wrapping `pipeline` with `run_id`. Staging → `out/` atomic promote (DWG copy, XLSM copy, PDF, quantity xlsx, `audit.json`, `MANIFEST.json`). Deterministic second run. Golden compare per station / lift / rounded cell — fail closed with coordinates, not close enough. CLI and MCP refuse `commit` without CP-01…CP-09 tokens.
**Addresses:** TS-21, TS-22, TS-23, TS-24, remaining CPs
**Avoids:** Pitfall 15 (number without provenance), nested MCP, two maths

### v1.x (not a v1 blocker): PDF/image ingest
**Rationale:** PROJECT.md includes PDF/ảnh, but FEATURES is right — OCR must not block the first golden match. DWG-first proves AEA/KCS.
**Delivers:** PyMuPDF drafts; CP-02 mandatory (scale, tim, cao độ, polylines). Low confidence = missing data. No Tesseract as truth.
**Addresses:** TS-07, DF-04, CP-02
**Avoids:** Pitfall 11, AF-01, AF-15

### Phase Ordering Rationale

- **Numbers before CAD before Excel before MCP.** Architecture build order and pitfalls agree: AEA golden tests do not need AutoCAD; a wrong number must never land in a macro workbook; MCP does not reduce quantity risk.
- **Identity → area → volume → sample-derived K rules → dossier.** Station/scale mistakes multiply; layer-cut without confirmed lines is fiction; fill last.
- **One core, two thin drivers, sibling hosts.** CLI from Phase 1 for tests; MCP in Phase 7 once gates exist. Antigravity calls AutoCAD MCP and kcs MCP separately.
- **Human gates are the product.** Any phase that can write DWG/XLSM/PDF must carry the matching CP; best-effort complete is a failed v1.
- **K95/K98 only.** Other templates stay reference so taxonomy is known. Implementing them now splits the golden target.

### Research Flags

Phases likely needing `/gsd-plan-phase --research-phase` during planning:

- **Phase 2:** Exact Excel rounding/tie vs `Decimal.quantize` from cached KL/`Muc luc` cells; whether off-cọc range bounds interpolate in the approved method (not observed — do not assume).
- **Phase 4:** DWG layer/color/linetype census of `BVHC dao dap dot 13.dwg` via AutoCAD MCP (unknown today; mapping is a v1 requirement). Confirm `$INSUNITS` and a known dimension on the sample.
- **Phase 5:** Written RULES.md from golden `Tong hop` only — thickness, half-width, layer count (K95 layers down from 60 vs K98 layers 1–2), meaning of `5000/1.13`. Mark every constant `sample-derived, verify`.
- **Phase 6:** Which sheets VBA actually prints (`code in` / `Danh mục In`); whether to fill KL volumes or leave formulas; confirm openpyxl-vs-COM on the real 2.5 MB K95 `.xlsm` (19 drawings, WMF). DAP/DAO column map for this đợt vs lũy kế.

Phases with standard patterns (skip research-phase):

- **Phase 1:** pydantic IR, argparse, pathlib hashes, pytest src layout
- **Phase 3:** shapely validity fixtures (bow-tie, open ring, overlap)
- **Phase 7:** FastMCP wrapping existing functions; golden JSON `assert expected == actual`

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | PyPI versions + local AutoCAD/Excel MCP venvs + template OOXML/DWG header inspection. ODA rejected for v1 by STACK + this synthesis. |
| Features | HIGH for v1 table stakes; MEDIUM for competitor/legal landscape | Golden package inspected; TCVN/BGTVT used only to avoid inventing lift geometry. |
| Architecture | MEDIUM | IR, gates, and CLI+MCP split are solid. Original ARCHITECTURE.md proposed ODA — overridden here in favor of AutoCAD MCP. Package names follow STACK (`kcs_core` / `kcs_cli` / `kcs_mcp`). |
| Pitfalls | MEDIUM overall; HIGH for workbook failure modes | Direct XLSM/XLSX/`plot.log` inspection. CAD unit/bulge behavior from official docs (MEDIUM). Regulatory K thickness unknown. |

**Overall confidence:** HIGH that v1 should be the K95/K98 DWG→AEA→clone-XLSM slice on this stack; MEDIUM that specific lift numbers, rounding ties, and DWG layer maps are already known — they are not. Extract them in the flagged phases.

### Gaps to Address

- **K95/K98 lift thickness / half-width / layer schedule:** not in TCVN Table 2. Reverse-engineer from golden Tong hop + DWG offsets in Phase 5; user-confirmed config, never folklore.
- **Rounding policy per sheet:** only `Muc luc` `ROUND(...,2)` observed; dtich cached values are full IEEE (`11.844033177243546`). Lock during Phase 2 against `data_only` cells.
- **Fill KL volumes vs leave template AEA formulas:** pick one in Phase 6; record in IR `plan`.
- **thực tế vs as-built hatch vs `Chi tiet KL DAP NEN` G/I columns:** confirm on the golden K95 range so TS-14 maps the right quantity kind.
- **DWG layer/color legend:** not recovered without opening the DWG. Phase 4 spike via AutoCAD MCP.
- **Off-cọc interpolation:** PROJECT.md requires arbitrary ranges; sample bounds are stored cọc. Do not implement a method until Phase 2/5 research says the approved appendix does this.
- **`5000/1.13` and nghiệm thu = thực tế:** sample-derived unknowns; do not encode as law.
- **VBA print-set membership:** read macros in Excel during Phase 6; do not guess from visible sheets.
- **ODA / headless DWG:** only if AutoCAD is absent. Not a v1 dependency.

## Sources

### Primary (HIGH confidence)

- `.planning/PROJECT.md` — v1 K95/K98, checkpoints, immutability, golden after rounding, CLI+MCP one core
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/` — K95/K98 `.xlsm`, `Chi tiet KL DAP NEN theo MC.xlsx`, `BVHC dao dap dot 13.dwg` (AC1021), `plot.log`, CSV
- Local MCP hosts: `D:\projects\autocad-mcp`, `D:\projects\excel-mcp-server`, `D:\projects\civil3d-mcp` (unused in v1)
- PyPI / installed: ezdxf 1.4.4, shapely 2.1.2, openpyxl 3.1.5, pymupdf 1.28.2, pydantic 2.13.4, mcp 1.27.2 local / 2.1.1 upstream (do not take 2.x), pywin32 312, pytest 9.1.1, ruff 0.16.4
- ezdxf odafc docs — DWG is not native (reason we use AutoCAD MCP instead)
- openpyxl docs — `keep_vba` is not usable VBA; do not save KCS xlsm
- Shapely manual — no validate-on-construct; `make_valid` changes meaning
- Excel VBA: `Workbooks.Open`, `CalculateFull`, `ExportAsFixedFormat`
- Pydantic Decimal JSON as strings
- Observed formulas: `dtich!G27=(D26+D27)/2*C27`; `KL!I14=IF($D14>0,E14*(F14+F13)/2,"")`; `Muc luc!I51=ROUND(HLOOKUP(...),2)`

### Secondary (MEDIUM confidence)

- Civil 3D sectional volumes help — AEA vs prismoidal; first sample line volume 0
- MCP tools spec / FastMCP — wrap functions; explicit `run_id`; human confirm on sensitive ops
- TCVN 9436:2012 Table 2 — K is compaction vs depth/class, **not** lift geometry
- Công văn 6553/BGTVT-CQLXD (2022) — PYC + NT; K95/K98 as separate NT steps
- Microsoft Excel floating-point / ROUND / Precision as displayed
- Microsoft MAX_PATH / long paths
- W3C PROV Primer — field vocabulary for `audit.json`, not RDF
- QLCL GXD market expectation for PYC/NT/KL package shape
- FHWA earthwork practice — AEA, extra stations, round at report stage (not VN regulation)
- Autodesk DWG version codes — AC1021 = 2007–2009 (MEDIUM name mapping; HIGH that the file header is AC1021)

### Tertiary (LOW confidence)

- Individual webfetch pages of ezdxf/Shapely/openpyxl/Win32 as architecture authority — treat library docs as MEDIUM; do not treat scraped pages as design law
- Meaning of `1.13`, legal K95 vs K98 zone geometry, required extra MC at slope breaks — unknown; sample-derived later

---
*Research completed: 2026-08-27*
*Ready for roadmap: yes*
