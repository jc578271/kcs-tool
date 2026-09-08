# Architecture Research

**Domain:** Windows-local KCS quantities — v1 earthwork K95/K98 plus v1.1 culvert takeoff (concrete / rebar / crushed stone / joint material) with verified PDF evidence and real AGY (Antigravity) host use
**Researched:** 2026-09-08
**Confidence:** HIGH for as-built core/CLI/MCP paths (read the source). MEDIUM for PyMuPDF table-finder quality on the KM122+000 BVTC drawing PDF (docs + one local probe). LOW that any stdio/unit test substitutes for AGY host evidence.

This file replaces the 2026-08-27 pre-code sketch in place. That sketch assumed `model.py` / `pipeline.py` / `store.py` and `odafc` DWG. The tree that shipped is `kcs_core.ops` + domain modules. Cite the code, not the sketch.

v1 Phase 7 D-16 UAT is still `human_needed`. Do not treat auto-run reviewer `jc578271` as engineer sign-off. Culvert workbooks under `templates/betong-cong-km122+000/` are reference inputs with contradictions, not approved golden truth.

## Standard Architecture

One local Python process. CLI and MCP are thin drivers over `kcs_core.ops`. Every `op_*` returns the same five-key envelope. Quantity formulas live in domain modules; drivers do not recompute. Official files are new copies under the run directory. Sources are hash-guarded and never rewritten.

Cockburn’s test, still true for earthwork: AutoCAD closed, Excel closed, MCP not running, `pytest` still computes K95/K98 volumes from fixture IR and matches committed golden strings after `GoldenProfile`. Culvert v1.1 must keep that test green. Culvert numbers use a **separate** IR, ledger, rounding contract, and audit completeness rule — they do not enter AEA, `tabular.json`, or `sections.json`.

Do not build a plugin registry, a general formula engine, Protocol/port interfaces, nested MCP, or a Civil 3D quantity kernel.

### System Overview (as-built + v1.1 parallel pipeline)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ Drivers (no formulas)                                                    │
│  CLI argparse (kcs_cli.main)     MCP FastMCP stdio (kcs_mcp.server)      │
│  pytest (in-process / memory)    AGY host (tools/list + call_tool)       │
│         └──────────────┬─────────────────────┬─────────────┘             │
│                        ▼                     ▼                           │
│                 kcs_core.ops  (envelope: status/data/artifacts/          │
│                                checkpoints/errors)                       │
├──────────────────────────────────────────────────────────────────────────┤
│ Shared run policy (reuse)                                                │
│  run.start_run / verify_sources / sha256_file                            │
│  profile.summary_hash / official_provenance / token_valid                │
│  ops.envelope, _proposal_triple, _official_reviewer_error                │
├─────────────────────────────┬────────────────────────────────────────────┤
│ Earthwork pipeline (v1)     │ Culvert pipeline (v1.1, NEW)               │
│ ingest tabular.json         │ PDF words/region evidence (no tim/datum)   │
│ CAD DXF → sections.json     │ Excel dual-open locators (not tabular.json)│
│ PDF cross-section → AEA     │ Prism / rebar / joint Decimal arithmetic   │
│ lifts → dossier XLSM+PDF    │ Discrepancy rows (never auto-pick winner)  │
│ GoldenProfile v1 2dp        │ Quantity XLSX ≠ order XLSX                 │
│ verify_golden K95+K98       │ Own rounding profile after engineer approve│
│ calc.compute_aea            │ NEVER compute_aea / pdf_areas_table        │
├─────────────────────────────┴────────────────────────────────────────────┤
│ Hosts (Antigravity orchestrates; core never nests MCP)                   │
│  AutoCAD MCP: DWG→DXF / plot_pdf work copy / lift DWG copy               │
│  Excel COM (office.py): K95/K98 XLSM fill+PDF; optional xlsx→PDF later   │
│  AGY: discover kcs tools, pause on checkpoints, human resume             │
└──────────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities (as-built)

| Component | Responsibility | Implementation |
|-----------|----------------|----------------|
| `kcs_core.ops` | Single orchestration layer. One `op_*` per capability. Envelope + proposal triple + reviewer gate. | `src/kcs_core/ops.py` |
| `kcs_cli.main` | argparse → `op_*` → `render_envelope`. Exit 0 ok, 1 error, 2 paused/blocked. UTF-8 stdout. | `src/kcs_cli/main.py` |
| `kcs_mcp.server` | FastMCP `"kcs"`, one `@mcp.tool` per op, `json.dumps(envelope)`, `mcp.run(transport="stdio")`. | `src/kcs_mcp/server.py` |
| `kcs_core.run` | Immutable run dir + `run.json` sources (path/size/sha256). `verify_sources` locks on mismatch; never re-baselines. | `src/kcs_core/run.py` |
| `kcs_core.pdfimg` | PDF/image pages, regions, station words, **cross-section** calibration (tim/datum required), vector paths, geometry summaries, two-step tokens, `pdf_areas_table` AEA bridge. | `src/kcs_core/pdfimg.py` |
| `kcs_core.tabular` | CSV/XLSX **station + area series** ingest into `tabular.json`. Dual-open xlsx for formula+cached. | `src/kcs_core/tabular.py` |
| `kcs_core.calc` | AEA `V = L*(A1+A2)/2` over station metres. `GoldenProfile` only at report cells. | `src/kcs_core/calc.py` |
| `kcs_core.area` | Shapely polygon areas from confirmed section summaries. `units_confirmed` + last-wins `_token`. | `src/kcs_core/area.py` |
| `kcs_core.golden` / `golden_gate` | K95/K98 2 dp `ROUND_HALF_UP`. `verify_golden` evaluates **both** committed fixtures against `tabular.json`. `assert_official_writable` blocks lift/dossier. | `src/kcs_core/golden.py`, `golden_gate.py` |
| `kcs_core.audit` | Reconstruct from persisted JSON only. Completeness today assumes earthwork golden + areas + lift/dossier. | `src/kcs_core/audit.py` |
| `kcs_core.dossier` / `template_map` / `office` | Checking **new** xlsx via openpyxl. K95/K98 XLSM clone+fill+PDF via Excel COM. Fingerprint-gated templates. | `dossier.py`, `template_map.py`, `office.py` |
| `kcs_core.profile` | MappingProfile, `summary_hash`, `token_valid`, CAD `confirm_section` (hardcoded reviewer `"human"`). | `src/kcs_core/profile.py` |

There is **no** culvert module. Grep of `src/` for culvert/cống/rebar/bê tông is empty. That is the gap, not a hidden plugin.

## Recommended Project Structure

Keep the as-built tree. Add the smallest sibling that does not infect AEA.

```
src/kcs_core/
├── ops.py              # EXISTING + op_culvert_* (orchestration only)
├── run.py              # EXISTING; register PDF/XLSX sources as today
├── pdfimg.py           # EXISTING earthwork PDF; reuse pages/region/words/hash guards
├── culvert.py          # NEW: IR, prism/rebar/joint math, discrepancy rows, tokens
├── calc.py             # DO NOT teach AEA about m³ solids or kg steel
├── area.py             # DO NOT polygonize rebar tables
├── tabular.py          # DO NOT coerce culvert sheets into station/area series
├── golden.py           # K95/K98 only
├── golden_gate.py      # K95/K98 only; must not gate culvert official xlsx
├── audit.py            # EXTEND: domain-aware completeness OR culvert pack
├── dossier.py          # K95/K98 checking+XLSM; do not call for culvert
├── office.py           # XLSM COM stays; optional thin xlsx→PDF later
└── ...
src/kcs_cli/main.py     # ADD kcs culvert subparser (not extra kcs pdf --volume flags)
src/kcs_mcp/server.py   # ADD typed culvert_* tools; no dispatcher
tests/
├── test_kcs_mcp.py     # UPDATE INTEGRATE_TOOLS frozen set when tools are added
├── test_culvert.py     # NEW arithmetic + envelope + ledger isolation
└── golden/             # K95/K98 fixtures UNCHANGED; culvert golden only after engineer
```

### Structure rationale

- **`ops.py` stays the only orchestration home.** Module docstring: drivers must not duplicate handler logic (`ops.py:1-7`). New culvert ops follow `op_pdf_*` / `op_dossier_*` shape.
- **`culvert.py` is a new domain module, not a flag on `pdfimg.normalize_to_engineering`.** That function requires station + tim/datum + roles `existing`/`design`/`k-boundary` and writes `summaries/` + `sections.json` (`pdfimg.py:859-1107`). A rebar table is not a cross-section.
- **Do not add `adapters/`, `plugins/`, or a formula DSL.** Culvert arithmetic observed in the reference books is a handful of explicit formulas (`L*H*W`, `count*length_mm/1000*pieces`, `design - takeoff`). Hard-code those with Decimal, named in the audit row.
- **Separate run directory for v1.1 culvert work.** Mixing earthwork `sections.json` with culvert evidence would pause `compute_areas` and trip `assert_official_writable`. YAGNI to support mixed runs in v1.1.

## Canonical as-built contracts to reuse

### Envelope (CLI = MCP numbers)

```92:106:src/kcs_core/ops.py
def envelope(
    status: str,
    data=None,
    artifacts=None,
    checkpoints=None,
    errors=None,
) -> dict:
    """The D-10 envelope: exactly five keys, list fields never None."""
    return {
        "status": status,
        "data": data,
        "artifacts": list(artifacts or []),
        "checkpoints": list(checkpoints or []),
        "errors": list(errors or []),
    }
```

Status: `ok` / `error` / `paused` / `blocked`. CLI exit 0/1/2 (`ops.py:109-112`). MCP returns `json.dumps(envelope, ensure_ascii=False)` (`server.py:22-24`) so Decimal strings survive.

Proposal ops return the D-11 triple via `_proposal_triple` (`ops.py:144-151`): `summary`, `canonical_payload`, `payload_hash` (`summary_hash`). They **do not** append an approval ledger. Official approve ops require `_official_reviewer_error`: missing/blank/`"human"` refused (`ops.py:128-141`). CAD `confirm_section` still hardcodes reviewer `"human"` (`profile.py:264-269`) — that identity is banned on official PDF/lift/dossier gates. Culvert official gates must use the PDF/lift pattern, not `confirm_section`.

### Source hash and locators

`start_run` records each source `path`, `file_type`, `role`, `size`, `sha256` (`run.py:153-168`). Supported suffixes already include `pdf`/`xlsx`/`csv`/`png`/`jpg`/`tif` (`run.py:16-29`). `verify_sources` locks the run on missing path or digest mismatch and **never** re-baselines (`run.py:186-219`).

`pdfimg.require_run_artifact` hash-guards then insists the artifact path is under the run dir (`pdfimg.py:58-71`). Culvert writers must call this (or the CAD equivalent) before every write.

Locator vocabulary already exists in three shapes — reuse, do not invent a fourth generic engine:

| Kind | Where | Shape |
|------|-------|--------|
| Spreadsheet cell | `tabular._cell_ref` / provenance `{ref, formula, cached}` | `tabular.py:59-66`, `154-157` |
| PDF page/cell string | `attach_external_measure` evidence `{path, sha256, locator, kind}` | `pdfimg.py:599-671` |
| Typed mismatch | `golden_gate._locators` domains `aea` / `lift` / `workbook` | `golden_gate.py:46-66` |

Culvert locators should be **typed rows** (`domain: "culvert_pdf"` or `"culvert_xlsx"`) with `source_sha256`, `page`, `rect`, `sheet`, `ref`. Do not require `from_m`/`to_m` or `tim` on a rebar cell.

### Token invalidation

`summary_hash` is sha256 of canonical JSON (`profile.py:86-90`). `token_valid` requires `approved is True` and hash match (`profile.py:118-124`). Ledgers are append-only (`result.write_approvals` `result.py:211-222`). Audit classifies last-wins per **gate key** (`audit._decision_key` `audit.py:344-371`): CAD confirm, `pdf_calibration`, `pdf_geometry` are already distinct.

**Do not put culvert tokens on `approvals.json` without a new `_decision_key` branch.** Unknown gates fall through to `areas:confirm:{sid}` (`audit.py:364`). Prefer a fifth ledger `culvert_approvals.json` on the same pattern as `remaining_approvals` / `lift_approvals` / `dossier_approvals` (`audit.py:20`).

Earthwork `area._token` is last approved row for `section_id` **with no gate filter** (`area.py:324-336`). If a culvert token reused that section id, `compute_section_areas` would hash-mismatch or worse. Hard rule: culvert ids never enter `sections.json` / `summaries/*.json`.

### Units and rounding ownership

| Contract | Owner | Do not apply to |
|----------|-------|-----------------|
| `GoldenProfile` v1: 2 dp, `ROUND_HALF_UP` | `golden.py:13-24`; AEA report cells only | Steel kg, bar counts, order quantities |
| `units_confirmed` + INSUNITS snapshot | `area.compute_section_areas` `area.py:376-381` | A rebar schedule in mm |
| PDF `s_h`/`s_v` from marked anchors + **required tim and datum** | `pdfimg.derive_calibration` `pdfimg.py:463-523`, `_mark_point` `555-567` | Table/dimension takeoff that is already in drawing text (mm) or Excel |
| Excel displayed vs cached IEEE | Observed Chuan `G12` cached `886.0759999999999`, `H16` cached `83.19000000000001` vs note `83.20 m³` | Treating `_Chuan.xlsx` as golden |

Culvert rounding is **not specified by v1 GoldenProfile**. Reverse-engineer from engineer-approved numbers later. Until then, persist full-precision Decimal strings and the exact Excel formula text; quantize only at a named culvert profile, never via builtin `round()` or AEA 2 dp by default.

## Architectural Patterns

### Pattern 1: One core, two thin drivers

**What:** CLI and MCP call the same `op_*`. MCP adds `driver="mcp"` on official tokens (`server.py:186-190`, `277-280`, `391-394`).
**When:** Every new capability, including culvert.
**Trade-off:** Frozen `INTEGRATE_TOOLS` in `tests/test_kcs_mcp.py:251-287` (35 names) must be updated when tools are added. That is cheaper than a dispatcher (`server.py:3-4` forbids one).

### Pattern 2: Propose ≠ approve

**What:** Separate tools/ops. Proposal writes a JSON artifact + checkpoint triple. Approve hashes that artifact, records reviewer, never re-derives.
**When:** Anything that can enter paid numbers (PDF calibration/geometry, lift preview, dossier manifest/PDF, culvert table/dimension/workbook rows).
**Example:** `op_pdf_calibration_propose` vs `op_pdf_calibration_approve` (`ops.py:900-1031`). Raster drafts are untrusted until geometry approve (`ops.py:1333-1361`).

### Pattern 3: Work-copy host sequence, not nested MCP

**What:** `HOST_SEQUENCE` constants document Antigravity steps. Core is not an MCP client.

```15:19:src/kcs_core/cad.py
HOST_SEQUENCE = (
    "drawing/open (source DWG, read-only)",
    "drawing/get_variables INSUNITS and MEASUREMENT",
    "drawing/save_as_dxf to run/work (new file)",
)
```

PDF earthwork: plot_pdf to `run/work`, pymupdf on that copy (`pdfimg.py:28-34`). Culvert BVTC PDF is already a file; `kcs start --source` registers it. No AutoCAD required for v1.1 culvert PDF.

### Pattern 4: New xlsx via openpyxl; XLSM only via COM copy

`write_checking` builds a **new** `.xlsx`, refuses `.xlsm`, never overwrites (`dossier.py:155-199`). `office.fill_and_recalc` byte-copies XLSM, `UpdateLinks=0`, `CalculateFull`, save copy (`office.py:22-65`). Excel MCP is not used for writes.

Culvert quantity and order books are `.xlsx` (the KM122+000 set has no `vbaProject.bin`). Follow `write_checking`, not `fill_dossier`.

### Pattern 5: Fail closed with `.errors: list[str]`

`StartRunError`, `PdfImgError`, `VolumeError`, `DossierError`, … all expose `.errors` for `_error_envelope`. Culvert gets `CulvertError` in that shape. Missing confirmation is `paused` + checkpoint, not a traceback (`op_pdf_volume` `ops.py:1306-1320`).

## Data Flow

### Earthwork (keep unchanged)

```
kcs start --source DWG/PDF/XLSX/CSV
    → run.json (sha256)
kcs ingest → tabular.json → kcs volume → compute_aea → volume.json
kcs discover DXF → sections.json → confirm_section → summaries/ + approvals.json
kcs areas → compute_areas (units_confirmed + token_valid)
kcs pdf --calibrate (tim/datum) → --geometry → --volume
    → pdf_areas_table → compute_aea   # AEA bridge; not solids
kcs lift / remaining / dossier XLSM+PDF
kcs verify → BOTH K95 and K98 fixtures
kcs audit → draft until earthwork completeness
```

`op_pdf_volume` is explicit: “AEA volume over CONFIRMED PDF sections through the **unchanged kernel**” (`ops.py:1306-1309`). `pdf_areas_table` packs approved kind totals into `TabularTable` so `compute_aea` owns interval math (`pdfimg.py:1585-1621`).

### Culvert v1.1 (new; do not join the AEA arrow)

```
AGY or CLI:
  start(sources=[BVTC.pdf, Chuan.xlsx, KL.xlsx, Don.xlsx])
      → run.json hashes
  pdf_pages / pdf_regions          # REUSE (no get_drawings required at pages)
  culvert_evidence_propose         # NEW: words/grid in user rect; NO tim/datum
      → checkpoint, paused until human
  culvert_evidence_approve         # NEW ledger; reviewer required
  culvert_xlsx_read                # NEW: openpyxl dual-open, locators, contradictions
  culvert_compute                  # NEW: prism/rebar/joint; Decimal strings
  culvert_reconcile                # NEW: BVTC vs takeoff vs note; no auto-fix
  culvert_export_qty / _order      # NEW xlsx (+ optional PDF); separate artifacts
  audit_export                     # EXTEND completeness so culvert-only is not
                                   # stuck on K95/K98 golden forever
```

Same numbers: CLI `kcs culvert …` and MCP `culvert_*` call the same `op_culvert_*`.

### Request flow (every driver)

```
User / AGY tool call
    → CLI argv or FastMCP tool args
    → op_* (resolve_run, verify_sources)
    → domain function (pure-ish Decimal)
    → JSON artifact under run/
    → envelope
CLI: render_envelope (paths stdout, errors stderr)
MCP: json.dumps(envelope) on stdio JSON-RPC
AGY: must display checkpoints and wait for a real human; then call approve
```

## What already exists for PDF evidence — and what must not be reused

### Reuse as-is

| Helper | Why it fits culvert PDF |
|--------|-------------------------|
| `list_pages` | Page index, `page.rect`, word counts, thumbnails; **no** `get_drawings` (`pdfimg.py:169-204`). BVTC PDF is 57 A3 pages (~11.9 MB). |
| `mark_region` | User rectangle + preview PNG; source never saved (`pdfimg.py:212-244`). |
| `page.get_text("words")` inside a rect | Same inclusive Decimal bbox test as `propose_station` (`pdfimg.py:274-281`). Enough to propose dimension/table cells. |
| `sha256_file` + `require_run_artifact` + `verify_sources` | Source immutability. |
| Overlay PNG on a work page | Visual checkpoint; do not require tim marks on a schedule. |

### Do not reuse for a rebar/quantity table

| Helper | Why it is earthwork-only |
|--------|--------------------------|
| `derive_calibration` | Requires two H anchors, two V anchors, **tim**, **datum**, `datum_elev` (`pdfimg.py:487-491`). Missing tim is a hard error (`_mark_point` `555-567`). A steel table does not have a chainage tim. |
| `normalize_to_engineering` | Transforms page xy → offset/elevation metres with y-flip; roles are existing/design/as-built/k-boundary; writes `summaries/{sid}.json` and `sections.json` (`pdfimg.py:859-1107`). |
| `op_pdf_volume` / `pdf_areas_table` | Feeds `compute_aea`. Solids and kg are not end-area volumes. |
| `propose_paths` / `get_drawings` as default | KM122 page 1 has **68642** drawings. Using drawings as the table extractor will drown the operator. Words + user rect first; drawings only if a dimension is graphics-only. |
| `Page.find_tables()` as truth | Installed PyMuPDF exposes it (`pymupdf/__init__.py:11570`). Official docs: default `"lines"` strategy, TableFinder dies with the page. Local probe on this BVTC: page 0 → 0 tables; page 12 → 6 “tables”, including a near-full-page bbox that concatenates rebar notes and the title block into one cell. Proposal aid at most, never a quantity source without human confirm. |

`pdfimg.py:585-586` already documents the v1 ponytail: external measure reads CSV label/value rows only; xlsx/cell-locator readers are deferred. Culvert **does** need xlsx locators — implement them next to `tabular._read_xlsx` (dual-open), not by stretching `attach_external_measure`.

## Culvert workbook facts (reference, not golden)

Files (byte sizes from disk 2026-09-08):

| File | Role |
|------|------|
| `01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` | 57-page vector drawing. Cover words decode poorly; inner pages have TIM/scale text and rebar annotations. |
| `02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` | Sheets: `TH.KL Bê tông`, `KL.BT C30/C25/C16/C8 …`, `Đơn đặt hàng Bê tông`. |
| `02 Khoi luong CH KM122+000 (1).xlsx` | `KL thép theo FS`, `KL mối nối`, `KL BT.C30 thân cống`. |
| `Don_dat_hang_KM122+000_1_sheet.xlsx` | `ĐƠN ĐẶT HÀNG` — order units (`kg` / `thanh`) plus a reference-tonne column. |

Observed arithmetic (formulas in the books, not a new engine):

- Concrete prism: `=C5*D5*E5` then `=F5*G5` (L × H × W × count) on `KL.BT C8 Lót móng`.
- Design vs takeoff: `TH.KL Bê tông` F12 `=SUM(F7:F11)` cached **1043.15**; G12 `=SUM(G7:G11)` cached **886.0759999999999**; H12 `=G12-F12`. Comment on F12/G12: `BVTC Trang 20 mục A.I.2`.
- Crushed stone: C8 H16 `=F16*G16` cached **83.19000000000001**; I16 text claims `83.20 m³` “khớp chính xác”. These two values disagree. Architecture: emit a discrepancy row; do not pick 83.19 or 83.20.
- Rebar: `=E4*F4/1000*H4` (count × length_mm / 1000 × pieces) and `=RIGHT(D4,2)*1` for diameter. Units mm → m, then kg elsewhere. Not AEA.
- Order sheet stores **purchase units** (`thanh`) beside **design tonnes**. Quantity vs order are already separate files/columns. Keep them as separate export artifacts.

`ingest_tabular` cannot ingest these sheets: it requires `station_col` and area aliases (`ops.py:252-267`, `tabular.py:40-43`). Forcing KM122 into `tabular.json` would also make `verify_golden` try K95 `Km30+620–Km30+800` against culvert rows and fail closed (`golden_gate.py:233-274`).

## Boundaries that must change (and those that must not)

### Must change for v1.1

1. **Audit completeness is earthwork-shaped.** `_accepted_blockers` requires a passing both-fixture `golden_state` fingerprint (`audit.py:327-336`). A culvert-only run calling `op_audit_export` today is **permanently draft**. Gate completeness by domain: earthwork blockers iff `tabular.json` / `areas.json` / lift/dossier artifacts exist; culvert blockers iff culvert artifacts exist. Do not require K95/K98 golden to accept a culvert pack.

2. **Official write gates call `assert_official_writable` → `verify_golden`.** `lift.py` and `dossier.assert_dossier_writable` (`dossier.py:315-318`) refuse without both K95 and K98 fixtures covering `tabular.json`. Culvert xlsx export must **not** call this. Checking-style xlsx is already allowed on a paused earthwork run (`write_checking` `dossier.py:164-166`); still do not reuse its AEA sheets.

3. **`INTEGRATE_TOOLS` exact set.** `test_typed_tools_not_dispatcher` asserts `names == INTEGRATE_TOOLS` (`test_kcs_mcp.py:317-323`). New MCP tools are additive and must update that set. Phase 6 UAT listed 24 tools over stdio; current set is 35 including PDF. AGY must rediscover after the add — tests will not.

4. **`kcs pdf` CLI is an earthwork ingest verb.** `--volume` always AEA (`main.py:598-600`, `_cmd_pdf` fall-through `main.py:298`). Add `kcs culvert`, not `kcs pdf --tables` that can fall through to `op_pdf_volume`.

### Must not change

- `calc.compute_aea`, `GoldenProfile`, committed `tests/golden/k95_*.json` / `k98_*.json`, `compare_to_fixture` exact strings.
- `area.compute_section_areas` kinds (`existing-design`, k95/k98 lobes).
- `template_map` K95/K98 fingerprints and XLSM fill.
- `office.fill_and_recalc` / `export_pdf` print-set behavior for KCS dossiers.
- Source immutability and `verify_sources` lock semantics.
- mcp pin `<2` (`pyproject.toml:8-10`). Server: `from mcp.server.fastmcp import FastMCP` (`server.py:16-19`).
- No nested MCP. No Civil 3D volume API. No openpyxl `save()` of K95/K98 `.xlsm`.
- D-16 UAT status stays pending until a human engineer (not `jc578271`) signs calibration/geometry on the earthwork plot.

## Minimum new vs changed components

| Item | New or change | Notes |
|------|----------------|-------|
| `kcs_core/culvert.py` | **New** | IR rows (component, material, formula, operands, unit, locator, source_sha256). Prism / rebar length / joint. Discrepancy `{left, right, delta, status: unresolved\|explained}`. Tokens via `summary_hash` + `official_provenance`. |
| `op_culvert_evidence_propose/approve` | **New ops** | Words/grid in a marked region. Checkpoint. No `derive_calibration`. |
| `op_culvert_xlsx_read` | **New op** | Dual-open like `_read_xlsx`; persist evidence JSON; do not write `tabular.json`. |
| `op_culvert_compute` / `op_culvert_reconcile` | **New ops** | Compute only after evidence tokens. Reconcile reports; never rewrite inputs to match a total. |
| `op_culvert_export_qty` / `op_culvert_export_order` | **New ops** | New `.xlsx` via `Workbook().save` (same safety argument as `write_checking` `dossier.py:18-20`). Separate paths. Refuse if quantity/order would share one totals file. Optional PDF later via a **thin** Excel SaveAs; do not call `export_dossier_pdf`. |
| `culvert_approvals.json` | **New ledger** | Extend `audit.LEDGERS` + `_current_hashes` + `_decision_key`. |
| `audit._accepted_blockers` | **Change** | Domain-aware; culvert-only must not demand K95/K98 golden. |
| `kcs_cli.main` / `kcs_mcp.server` | **Change** | Thin wrappers. `driver="mcp"` on approve. |
| `tests/test_kcs_mcp.py` `INTEGRATE_TOOLS` | **Change** | Exact-set assertion. |
| `tests/test_culvert.py` | **New** | Formula rows from fixtures **copied into tests**, not live `_Chuan.xlsx` as expected totals. |
| `pdfimg.py` | **Mostly untouched** | Optionally extract “words in rect” if duplication hurts; do not add table qty there. |
| `calc.py` / `area.py` / `golden_gate.py` fixtures | **Untouched** | Regression lock. |

Skipped (YAGNI): plugin registry, formula parser, `find_tables` production path, ODA/DWG for culvert, Word cover, nested AutoCAD calls from kcs MCP, mixed earthwork+culvert run object.

## AGY: thin tracer then full host E2E

AGY is Antigravity, the **host**. It is not a second kernel. Core never imports AGY.

### What existing tests actually prove

`tests/test_kcs_mcp.py` uses `mcp.shared.memory.create_connected_server_and_client_session` (`test_kcs_mcp.py:7-8`, `308-314`). That is an in-process memory transport. It proves tool names, envelope keys, and CLI/MCP/ops numeric parity for earthwork. It does **not** prove AGY loaded `python -m kcs_mcp`, listed tools, or paused for a human.

Phase 6 UAT (`v1.0-phases/06-audit-pack-and-one-core/06-UAT.md`) marked pass for a **client script over stdio** (24 tools, start→ingest→verify_golden→audit_export). CARRY-02: that is protocol evidence, not an AGY session. `06-VERIFICATION.md` YAML header says `passed` while the body still records `human_needed` because the Antigravity round-trip cannot be proven from the repo. Do not rewrite that history.

Entry point AGY should launch: `python -m kcs_mcp` (`src/kcs_mcp/__main__.py:1-10`). Logging on stderr; stdout is JSON-RPC (`server.py:478-485`). Registration recipe lives in that UAT (venv python + `["-m","kcs_mcp"]`). Do not dump host `mcp_config.json` here.

### Early thin tracer (do this first, small)

Goal: evidence that **this** AGY instance discovers the real kcs server and can pause/resume without inventing numbers.

1. In AGY: tools/list includes `start`, `check`, `pdf_pages` (and later culvert tools). Capture the host listing, not pytest’s memory listing.
2. `start` with the culvert PDF (and optionally the xlsx files) as sources → envelope `ok`, `run.json` sha256.
3. `pdf_pages` on that source → `pdf/pages.json` + thumbs; confirm `kcs check` still `active` (source bytes unchanged).
4. A **proposal** tool that returns `status=ok` with a checkpoint (existing `pdf_regions` is enough for the tracer; culvert evidence propose when it exists).
5. **Stop.** Human in AGY reviews the preview PNG. Resume with an approve tool and a real reviewer name (not `"human"`, not the Phase 7 auto-run id).
6. CLI `kcs check` / `kcs pdf --pages` on the same run dir produces the same artifact hashes.

Persist AGY logs/screenshots under the run or a designated evidence folder. Pytest cannot close this item.

Do not add a speculative `health` tool. `check` after `start` is the health probe.

### Full host E2E (later; cannot replace the tracer)

PDF/xlsx → evidence propose → human pause → approve → compute → reconcile (unresolved discrepancies visible) → quantity xlsx + order xlsx + audit. CLI and AGY envelopes agree on displayed strings. Earthwork `kcs verify` on a **K95/K98 run** still matches golden; a culvert run never calls `verify_golden` as a success criterion.

D-16 earthwork UAT remains a **separate** human item on the BVHC plot (`07-UAT.md` pending). Culvert E2E does not close D-16.

## Scaling Considerations

This is a single-user Windows tool, not a service.

| Concern | One culvert PDF (57 pages) | Many structures | What breaks first |
|---------|----------------------------|-----------------|-------------------|
| `get_drawings` on CAD PDF | Page 1 ≈ 68k paths | Unusable | Defaulting table extract to drawings |
| `find_tables` | Noisy full-page hits | Worse | Treating extractor output as quantities |
| Run dir JSON | Fine | Fine | Mixing earthwork+culvert in one run |
| Excel COM | One export at a time | Same | Using COM to write quantity xlsx when openpyxl already writes new xlsx |
| AGY context | Tool list ~35+ | Longer list | A dispatcher “to keep the list small” (forbidden) |

## Anti-Patterns

### Anti-pattern 1: Culvert tables into AEA

**What people do:** `pdf_areas_table` + `compute_aea` because “volume already exists”.
**Why it's wrong:** AEA is `L*(A1+A2)/2` over chainage (`calc.py:1-4`, `60-70`). Concrete is `L*H*W*count`. Rebar is `n * L_mm / 1000 * pieces`. GoldenProfile 2 dp is the K95/K98 report contract, not steel.
**Instead:** `culvert.py` functions with the formula string on every result row.

### Anti-pattern 2: Requiring tim/elevation for a rebar table

**What people do:** Call `op_pdf_calibration_propose` because PDF ingest “always calibrates”.
**Why it's wrong:** Calibration fails closed without tim/datum (`pdfimg.py:487-491`). CARRY-03 still notes `s_v="None"` when V anchors share y — another reason not to drag tables through that gate.
**Instead:** Region + words (already millimetres in the drawing text) + human confirm. Optional local scale only when a dimension is a measured page distance, as a **culvert** evidence kind, not `derive_calibration`.

### Anti-pattern 3: `tabular.json` + `verify_golden` as the universal gate

**What people do:** Ingest Chuan as areas so official writes unlock.
**Why it's wrong:** `verify_golden` always walks **both** K95 and K98 fixtures (`golden_gate.py:30`, `259-276`). Culvert rows cannot cover `Km30+620`. `assert_official_writable` would block or, worse, someone could copy earthwork tabular into the culvert run to fake a pass.
**Instead:** Culvert exports do not call `assert_official_writable`. Keep `verify_golden` earthwork-only.

### Anti-pattern 4: Treating `_Chuan.xlsx` or “khớp chính xác” as golden

**What people do:** Snapshot G12/H16 as expected.
**Why it's wrong:** F12 vs G12 is an explicit design/takeoff split (1043.15 vs 886.076). H16 vs I16 is 83.190 vs 83.20. Filename `_Chuan` is not authority (`PROJECT.md`, `v1.0-CARRYOVER.md` CARRY-04).
**Instead:** Discrepancy objects with locators; engineer decision recorded on the culvert ledger.

### Anti-pattern 5: Quantity mixed into the order book

**What people do:** One xlsx “for convenience”.
**Why it's wrong:** Order uses `thanh` / kg purchase; design uses m³ / kg theoretical. Templates already split files.
**Instead:** `export_qty` and `export_order` artifacts; audit lists both hashes; no single “total” that feeds both.

### Anti-pattern 6: Stdio pytest as AGY acceptance

**What people do:** `create_connected_server_and_client_session` + rename the report “AGY”.
**Why it's wrong:** CARRY-02; Phase 6 UAT client script ≠ host session; Phase 7 auto-run reviewer is not a human.
**Instead:** Tracer + E2E evidence produced inside AGY.

### Anti-pattern 7: openpyxl save of KCS XLSM; Civil 3D kernel

Already forbidden. Culvert xlsx is the `write_checking` path. Civil 3D objects remain out of scope (`PROJECT.md` Out of Scope).

### Anti-pattern 8: Writing culvert rows into `sections.json`

`compute_areas` walks every non-excluded discovered section (`area.py:419-446`). Incomplete culvert “sections” would pause earthwork compute. `_upsert_section_row` is for PDF **cross-sections** (`pdfimg.py:1153-1171`). Culvert evidence lives under `run/culvert/`.

## Integration Points

### External services / hosts

| Service | Pattern | Notes |
|---------|---------|-------|
| Antigravity | stdio MCP client; tools/list; call_tool; human checkpoint UX | Evidence must come from this host. Config lives outside the repo; do not commit secrets. |
| AutoCAD MCP | Earthwork DWG/DXF/plot only | Not required to read the culvert BVTC PDF. Do not nest from kcs MCP. |
| Excel COM | `office.py` for XLSM dossier | New culvert xlsx: openpyxl. PDF of that xlsx: optional later COM SaveAs, not `export_dossier_pdf` print-set. |
| PyMuPDF | `list_pages`, words, optional pixmap | `find_tables` is not the quantity kernel. |

### Internal boundaries

| Boundary | Communication | Rule |
|----------|---------------|------|
| CLI/MCP ↔ ops | envelope dict | No math in drivers |
| ops ↔ culvert.py | functions + run_dir | Same as ops ↔ pdfimg |
| culvert.py ↔ calc.py | **none** | No AEA import |
| culvert.py ↔ area.py | **none** | No polygonize |
| culvert evidence ↔ sections.json | **none** | Separate tree |
| culvert export ↔ `assert_official_writable` | **none** | Separate official gate |
| audit ↔ golden_gate | only for earthwork artifacts | Domain-aware blockers |
| quantity xlsx ↔ order xlsx | both listed in audit; no shared total | Separate tokens if independently approved |

### Hash / locator / units / approval ownership (for downstream planning)

| Concern | Owner | Invalidation |
|---------|-------|--------------|
| Source bytes | `run.json` `sources[].sha256` via `start_run` / `verify_sources` | Lock run; do not re-hash to the new file |
| Derived evidence JSON | `summary_hash` on canonical payload | New propose; old approve token stale (`token_valid` false) |
| PDF locator | `{source_sha256, page, rect, word_bbox?}` | Region or source change |
| XLSX locator | `{source_sha256, sheet, ref, formula, cached}` | Source hash change (lock) |
| Units | Per-row `unit` string (`m³`, `kg`, `thanh`, `mm`) | Never inherit section `units_confirmed` |
| Reviewer | Explicit string on approve; refuse `"human"` | Token records driver `cli`\|`mcp` |
| Quantity vs order | Two artifacts, two hashes | Approving quantity does not license order text |
| Checkpoint resume | Envelope `checkpoints[]` + persisted proposal file | Content hash mismatch → approve errors; user re-proposes |

## Build order (roadmap implication)

1. **Carryover, do not fake pass:** D-16 human earthwork PDF UAT; AGY thin tracer (`start`/`check`/`pdf_pages` + host tools/list). Keep K95/K98 tests green.
2. **Evidence propose/approve** for PDF words-in-region and xlsx dual-open locators. No compute yet. No tim.
3. **Culvert arithmetic** on confirmed operands (prism, rebar, joints) with formula strings; tests use committed numeric fixtures, not `_Chuan` as authority.
4. **Reconcile** design vs takeoff vs notes; unresolved is a first-class status.
5. **Export** quantity xlsx and order xlsx separately; audit domain-aware completeness.
6. **Full AGY E2E** on KM122+000 with a real human reviewer. Only then consider a culvert golden set.

## Confidence Assessment

| Area | Level | Reason |
|------|-------|--------|
| As-built CLI/MCP/ops/PDF/AEA/dossier | HIGH | Read current modules and tests |
| Culvert must not enter AEA / `tabular.json` / `sections.json` | HIGH | `op_pdf_volume`, `verify_golden`, `compute_areas` contracts |
| `find_tables` as proposal aid only | MEDIUM | Official docs + one 57-page probe; CAD drawing noise |
| AGY host behavior | MEDIUM/LOW | Documented registration; no host session captured in this research pass |
| Culvert rounding profile | LOW until engineer-approved numbers exist | Excel IEEE vs notes already disagree |
| mcp 1.x FastMCP stdio | HIGH in-repo (`server.py`); MEDIUM vs upstream README (v2 current on main) | Pin remains `<2` |

## Gaps to Address Later (phase research, not this file)

- Exact culvert Decimal quantize per unit (m³ vs kg vs bar count) after engineer decisions.
- Whether any BVTC page is a true grid that `find_tables` can help **propose** (still confirm).
- Thin xlsx→PDF via Excel COM without print-set reordering.
- CR-01 `s_v="None"` on earthwork calibration (CARRY-03) — fix on the earthwork path; do not couple to culvert.

## Sources

- As-built code: `src/kcs_core/{ops,run,pdfimg,tabular,calc,area,golden,golden_gate,audit,dossier,office,template_map,profile,result}.py`, `src/kcs_cli/main.py`, `src/kcs_mcp/server.py`, `tests/test_kcs_mcp.py`. Confidence: HIGH.
- Milestone context: `.planning/PROJECT.md`, `.planning/milestones/v1.0-CARRYOVER.md`, `v1.0-phases/06-UAT.md`, `06-VERIFICATION.md`, `07-UAT.md`, `07-VERIFICATION.md`. Confidence: HIGH for status labels.
- Templates probe 2026-09-08: `templates/betong-cong-km122+000/` PDF page/word/drawing counts; Chuan F12/G12/H16/I16 formulas and cached values. Confidence: HIGH for those cells; LOW that they are correct engineering totals.
- PyMuPDF `Page.find_tables` docs: https://pymupdf.readthedocs.io/en/latest/page.html and recipes-text. Confidence: MEDIUM (webfetch; local wheel `pymupdf` 1.27.2.3 while `pyproject.toml` requests `>=1.28.2` — API present either way).
- mcp SDK: v1 FastMCP in-repo; upstream main is v2 `MCPServer` with “keep a `<2` upper bound”. https://github.com/modelcontextprotocol/python-sdk . Confidence: MEDIUM for upstream, HIGH for local pin.
- openpyxl tutorial: new `Workbook.save` for xlsx; `keep_vba` does not make VBA editable. https://openpyxl.readthedocs.io/en/stable/tutorial.html . Matches `write_checking` vs `office.fill_and_recalc`. Confidence: HIGH in combination with local code.

---
*Architecture research for: KCS Tool v1.1 culvert quantities + verified PDF + AGY host*
*Researched: 2026-09-08*
