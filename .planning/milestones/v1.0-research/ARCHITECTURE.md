# Architecture Research

**Domain:** Windows-local road cross-section / KCS quantity automation (K95/K98 fill)
**Researched:** 2026-08-27
**Confidence:** MEDIUM (HIGH for IR and gates taken from `templates/` and PROJECT.md; MEDIUM for hexagonal/CLI+MCP split; LOW per research-plan seam for individual webfetch pages of ezdxf/Shapely/openpyxl/PROV/Win32)

## Standard Architecture

One local Python process. Geometry and AEA live in a domain core that never imports AutoCAD, Excel, or MCP. CLI and MCP call the same pipeline functions. DWG, PDF/image, and workbooks are adapters that emit or consume a versioned JSON IR. Official files are written once, into a new output tree, after named review gates.

Cockburn’s test, applied literally: if AutoCAD is closed, Excel is closed, and MCP is not running, `pytest` still computes K95/K98 volumes from fixture IR and matches the golden KL sheet after rounding. If that is false, CAD leaked into the core.

Do not build Protocol/port interfaces, a plugin host, a database, or an in-process AutoCAD plugin. Each adapter has one implementation. A module is enough.

### System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│  Drivers (no formulas)                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │ CLI          │  │ MCP server   │  │ pytest       │           │
│  │ kcs ...      │  │ FastMCP tools│  │ golden JSON  │           │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘           │
│         └────────────┬────┴─────────────────┘                   │
├──────────────────────┴──────────────────────────────────────────┤
│  Pipeline  (gates + use cases, still no CAD/Office APIs)        │
│  ingest → confirm geometry → label lines → compute              │
│        → preview layers → preview dossier → commit              │
├─────────────────────────────────────────────────────────────────┤
│  Domain core  (pure; Decimal + Shapely; testable)               │
│  Station · Polyline · Section · LayerGeom · EndArea · Interval  │
│  AEA V=L*(A1+A2)/2 · rounding · provenance records · Gate enum  │
├─────────────┬──────────────┬──────────────┬─────────────────────┤
│  cad.py     │  office.py   │  pdf.py      │  store.py           │
│  ezdxf DXF  │  CSV/XLSX in │  vector/OCR  │  hashes, staging,   │
│  ODA DWG    │  XLSM copy-  │  drafts only │  atomic promote,    │
│  COM preview│  fill + PDF  │  never truth │  audit.json         │
│  (optional) │  via Excel   │              │                     │
└─────────────┴──────────────┴──────────────┴─────────────────────┘
         ▲ sources read-only          ▼ writes only under run/out/
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| `model.py` | Canonical IR dataclasses: station, polyline, section, layer, quantity, provenance, approval, run state | `dataclasses` + `Decimal`; JSON serde; no I/O |
| `calc.py` | Close linework, area, boolean faces, K95/K98 offsets, AEA intervals, rounding policy | Shapely inside this module only; floats never leave as the stored quantity |
| `pipeline.py` | Ordered use cases and gate checks; builds provenance for every derived value | Plain functions taking `Run` + returning new `Run` (immutable-ish) |
| `cad.py` | DWG/DXF → polylines; approved `LayerGeom` → **new** DXF/DWG; optional live AutoCAD display | ezdxf native DXF; `odafc` for DWG; COM only after `LAYERS_REVIEWED` |
| `office.py` | CSV/XLSX station/area ingest; copy `.xlsm`, fill mapped cells, ask Excel to recalc/export PDF | `openpyxl` `keep_vba=True`; Excel COM for calculate + PDF |
| `pdf.py` | PDF/image → draft sections with confidence flags | Always `needs_review=True`; no quantities from this path until confirmed |
| `store.py` | Run directory, SHA-256 of sources, refuse writes to source paths, staging → `out/` | Filesystem only; no DB |
| `cli.py` | argparse/typer mapping onto `pipeline` | Thin |
| `mcp_server.py` | FastMCP `@tool` wrappers around the same `pipeline` functions; `run_id` handle | Thin; no `write_file` / `send_command` tools |

Ownership rule: quantity formulas exist in `calc.py` and nowhere else. Adapters may not call Shapely or invent rounding.

## Recommended Project Structure

```
src/kcs/
├── model.py            # IR types, station parse/format, Gate enum
├── calc.py             # area, AEA, layer construction, rounding
├── pipeline.py         # ingest/confirm/compute/preview/commit
├── cad.py              # ezdxf + odafc + optional COM
├── office.py           # csv/xlsx ingest, xlsm fill
├── pdf.py              # PDF/image drafts (add when that phase starts)
├── store.py            # run tree, hashes, atomic promote, audit.json
├── cli.py              # driver
└── mcp_server.py       # driver
tests/
├── test_station.py
├── test_aea.py         # no CAD; golden areas → volumes
├── test_geom.py        # synthetic closed sections
├── test_store.py       # path escape + crash-before-promote
└── golden/
    ├── k95_km30620_km30800.json
    └── k98_km30087_km30220.json
```

Ponytail: eight runtime modules plus tests. Do not add `ports.py`, `services/`, `repositories/`, or an `adapters/` package until a second CAD backend exists.

### Structure Rationale

- **`model.py` / `calc.py`:** Isolated so golden AEA tests run with no files and no AutoCAD. This is the product.
- **`pipeline.py`:** The only place that knows gate order. CLI and MCP stay copy-paste thin.
- **`cad.py` / `office.py` / `pdf.py`:** Format knowledge. Each maps to/from IR. PDF is a separate module because it is a later phase and must never be imported by `calc`.
- **`store.py`:** Source immutability and dossier atomicity are file policy, not domain math.
- **`tests/golden/`:** `templates/` is gitignored and binary-heavy (DWG ~16 MB, XLSM ~2 MB). Commit extracted station/area/volume snapshots, not the workbooks.

## Canonical Intermediate Model

Persist as versioned JSON (`kcs-ir/1`) after every successful gate. CAD and Excel are projections of this document. If they disagree, IR + `audit.json` win.

### Identity

| Field | Notes |
|-------|--------|
| `case_id` | Human project/dot (e.g. đợt 13 Km30+087–Km32+000) |
| `run_id` | Opaque id; MCP handle; never implicit connection state |
| `sources[]` | `path`, `role` (`dwg`/`xlsm_template`/`xlsx`/`csv`/`pdf`/`config`), `sha256`, `size`, `mtime` |
| `config_hash` | Layer-name map, K thickness/width, rounding policy |

Sources are recorded, never rewritten. `store.py` refuses any write whose resolved path is a source or lives under a source root.

### Station

Vietnamese chainage is many spellings: `Km30+087`, `Km30087`, `30+087.00`, `30-ND27`, `30763.93`.

```python
@dataclass(frozen=True)
class Station:
    raw: str                 # original text for dossier export
    meters: Decimal          # 30087.00
    peg: str | None          # "30-ND27", "30-31"
```

Parser normalizes; formatter can emit `Km30+087` **and** the compact `30087` used in K98 filenames. Round-trip `raw` when filling the workbook.

Observed in K95 `Lýtrinh`: N=`30620`, M=`30-31`, O=area `734.55`, plus extra peg `30-NC27` at `30763.93`. Extra stations at discontinuities are first-class, not interpolated away.

### Polyline / Section / Layer

Section plane is 2D: x = offset from tim (m), y = elevation (m). Shapely z is ignored — do not store 3D CAD z as a substitute for chainage.

```python
class Role(enum.StrEnum):
    EXISTING = "existing"    # đường đen / hiện trạng
    DESIGN = "design"
    ASBUILT = "asbuilt"      # hoàn công
    K95 = "k95"
    K98 = "k98"
    OTHER = "other"

@dataclass(frozen=True)
class Polyline:
    points: tuple[tuple[Decimal, Decimal], ...]  # (offset, elev)
    role: Role
    source_layer: str
    source_handle: str | None
    confidence: str          # exact | inferred | human
    source_ref: str          # source sha + entity id

@dataclass(frozen=True)
class Section:
    station: Station
    polylines: tuple[Polyline, ...]
    scale: Decimal | None    # PDF/image only, after confirm
    cl_confirmed: bool
```

Generated K95/K98 geometry is **not** a CAD entity:

```python
@dataclass(frozen=True)
class LayerGeom:
    station: Station
    role: Role               # K95 or K98
    rings: tuple[tuple[tuple[Decimal, Decimal], ...], ...]
    rule_id: str             # thickness/width/envelope version
    parents: tuple[str, ...] # polyline ids
```

K98 `Tong hop` on the golden file carries half-width `8.5` and thickness `~1.275` per row. Those are config, confirmed at the line-identity gate, not guessed from CAD layer names (names vary by project).

### Quantity

Volumes live on **intervals**, not stations. The K95 `KL` sheet matches Civil 3D AEA and the template:

- Station row 1: area only; volume formula is the degenerate `L * A / 2` with `L` empty/0.
- Station row n>1: `L = D_n - D_{n-1}`, `V = L * (A_n + A_{n-1}) / 2`.

`dtich` uses the same `(D_i + D_{i-1}) / 2 * C_i`.

```python
@dataclass(frozen=True)
class EndArea:
    station: Station
    pair: str                # existing-design | existing-asbuilt | design-asbuilt | k95 | k98
    area_raw: Decimal        # full precision
    area_rounded: Decimal    # after RoundingPolicy
    operands: dict           # polygon ids, boolean steps
    formula_id: str          # "shoelace" / "polygonize+area"

@dataclass(frozen=True)
class IntervalVolume:
    sta_from: Station
    sta_to: Station
    length: Decimal          # L
    a1: Decimal
    a2: Decimal
    volume_raw: Decimal      # L * (a1+a2) / 2
    volume_rounded: Decimal
    method: str              # "average_end_area" only in v1
```

Carry full precision internally. Sum unrounded. Round only at the documented report stage (to be reverse-engineered from the golden KL cells — not assumed here).

Do not silently use prismoidal. Civil 3D documents it as a different method; the XLSM does not.

### Provenance

W3C PROV vocabulary as JSON fields, not RDF.

Every derived number is an **entity** generated by an **activity** that **used** inputs and followed a **plan** (formula id + rounding policy + software version). `wasDerivedFrom` lists parent entities.

```json
{
  "entity": "qty:area:k95:sta:30620",
  "wasGeneratedBy": "act:area:polygonize",
  "wasDerivedFrom": ["curve:existing:…", "curve:k95:…"],
  "used": {
    "formula_id": "polygonize+area",
    "operands": {},
    "unrounded": "734.55123",
    "rounded": "734.55",
    "rounding": "policy:v1"
  },
  "agent": {"software": "kcs-tool", "version": "0.1.0", "user": "…"},
  "startedAt": "2026-08-27T10:00:00+07:00"
}
```

`audit.json` is the append-only list of these records plus gate decisions. It is written in staging and promoted with the dossier. A final number with no provenance record is a bug.

### Approval / gates

```python
class Gate(enum.StrEnum):
    INGESTED = "ingested"
    GEOMETRY_CONFIRMED = "geometry_confirmed"
    LINES_IDENTIFIED = "lines_identified"
    QUANTITIES_PREVIEWED = "quantities_previewed"
    LAYERS_PREVIEWED = "layers_previewed"
    DOSSIER_PREVIEWED = "dossier_previewed"
    COMMITTED = "committed"

@dataclass(frozen=True)
class Approval:
    gate: Gate
    decision: str            # approved | rejected
    reviewer: str
    time: str
    ir_hash: str
    preview_hashes: tuple[str, ...]
    note: str
```

`commit` is illegal while any required gate is not `approved`. Reject returns to the earliest dirty gate; do not keep quantities computed from stale geometry.

## Architectural Patterns

### Pattern 1: Shared functions, two thin drivers

**What:** `pipeline.compute(run)` is a Python function. CLI calls it. MCP `@tool` calls it. Tests call it.
**When to use:** Always. PROJECT.md requires one core for CLI and MCP.
**Trade-offs:** MCP cannot invent extra tools that write arbitrary files. That is the point.

```python
# pipeline.py — no FastMCP, no argparse
def compute(run: Run) -> Run:
    require(run, Gate.LINES_IDENTIFIED)
    areas = [calc.end_area(s) for s in run.sections]
    vols = calc.aea(areas, policy=run.rounding)
    return run.with_quantities(areas, vols).with_provenance(...)

# mcp_server.py
@mcp.tool
def compute_quantities(run_id: str) -> dict:
    run = store.load(run_id)
    return store.save(compute(run)).summary()
```

MCP spec: tools are model-controlled; clients SHOULD confirm sensitive ops; state is an explicit `run_id` handle, not connection memory.

### Pattern 2: File-first CAD adapter

**What:** Read DWG via ODA → temporary DXF → ezdxf `modelspace()` → `Polyline` IR. Write a **new** DXF/DWG from `LayerGeom`. AutoCAD COM is optional display of already-approved geometry.
**When to use:** v1. Live CAD is last, not first.
**Trade-offs:** ODA File Converter is an external exec (ezdxf documents this as a security issue — pin the executable path, do not take it from the DWG). COM is far slower than in-process ObjectARX and is the wrong pipe for bulk vertices.

ezdxf does **not** read DWG natively. Do not pretend it does. Do not build ObjectARX.

### Pattern 3: Copy-fill workbook, never edit VBA

**What:** `shutil.copyfile(template, staging/out.xlsm)` then `load_workbook(..., keep_vba=True, data_only=False)`, write only mapped cells, save the copy. Recalc and PDF via Excel COM.
**When to use:** Every KCS export.
**Trade-offs:** openpyxl does not run macros, can drop shapes, and will not open in Excel if `keep_vba` is omitted. Golden tests therefore compare mapped cells + extracted quantities, not the whole OLE package.

Observed sheets to map (K95/K98): `DATA`, `Lýtrinh`, `dtich`, `KL`, `KT`, `Tong hop`. `Tong hop` keys areas as `"l"&layer&"c"&cọc`. Fill values; leave formulas in `KL`/`dtich` if the template already computes AEA — **or** write both area and volume cells but then golden-test that Excel’s formula still matches `calc.aea`. Pick one in the XLSM phase; do not double-compute silently.

### Pattern 4: Staging directory, then rename

**What:** All outputs land in `runs/<run_id>/staging/`. After the write manifest hashes, rename the directory to `out/` on the same volume.
**When to use:** `commit` only.
**Trade-offs:** `ReplaceFileW` is a file API, not a directory API. Python `os.rename` on Windows will not overwrite an existing `out/`. Sequence: write complete `staging/` (including `audit.json` + `MANIFEST.json`) → if `out/` exists, rename it to `out.prev` → rename `staging` → `out` → delete `out.prev`. Crash between the two renames is recoverable (`out.prev` + `staging`). Never write into `out/` in place. Close Excel/ezdxf handles before rename.

## Data Flow

### Request Flow

```
User (Antigravity / CLI)
    ↓  run_id
CLI or MCP tool
    ↓
pipeline.<use_case>(run)
    ↓              ↓                    ↓
cad/office/pdf   calc.py              store.py
(read sources)   (areas, AEA, layers) (IR json, previews)
    ↓
Gate check — stop with a concrete question if confidence low
    ↓
commit: staging → out/  (DWG copy, XLSM copy, PDF, audit.json)
```

### State Management

The `Run` JSON **is** the state store. No Redux, no SQLite.

```
NEW → INGESTED → GEOMETRY_CONFIRMED → LINES_IDENTIFIED
    → QUANTITIES_PREVIEWED → LAYERS_PREVIEWED → DOSSIER_PREVIEWED
    → COMMITTED
```

| Gate | Required when | Human confirms | Machine already checked |
|------|---------------|----------------|-------------------------|
| `INGESTED` | always | source paths | hashes, read-only lock |
| `GEOMETRY_CONFIRMED` | PDF/image always; DWG if scale/tim unclear | scale, tim, cao độ, section box | monotonic stations, units |
| `LINES_IDENTIFIED` | always | đen / TK / HC / K bounds | closed rings or listed dangles |
| `QUANTITIES_PREVIEWED` | always | area/volume table | AEA formula, non-negative L |
| `LAYERS_PREVIEWED` | before any CAD write | K95/K98 overlay | rule_id, parent ids |
| `DOSSIER_PREVIEWED` | before XLSM/PDF | cell diff | mapped cells present |
| `COMMITTED` | export | — | all previous approved; path not a source |

PDF/image cannot skip geometry or line gates. Low-confidence OCR stops; it does not guess.

### Key Data Flows

1. **DWG ingest:** source DWG hashed → ODA DXF temp (not beside the source) → ezdxf entities → `Section` drafts → line-identity gate → `calc` faces/areas.
2. **PDF/image ingest:** raster/vector draft + detected scale (plot.log on the sample set shows `1:0.213993` — treat as a hint, not truth) → mandatory confirm → same IR as DWG.
3. **Excel/CSV ingest:** `Chi tiet KL DAP NEN theo MC.xlsx` is per-station remaining K95 **areas** by payment đợt, not AEA. CSV in the sample tree is three points and is **not** the drawing. Use tables as corroboration / golden numbers, not as geometry.
4. **Compute:** labeled polylines → `polygonize` → faces by role pair → `EndArea` → consecutive stations → `IntervalVolume`. Extra pegs (e.g. `30763.93`) stay in the station list; do not resample onto a 20 m grid unless the approved method says so.
5. **Layer generation:** config thickness/width + confirmed base polylines → `LayerGeom` in IR → preview SVG/DXF in `preview/` → after approval, `cad.py` writes a **new** drawing under staging.
6. **Dossier:** copy golden-shaped `.xlsm` → fill mapped cells from IR (keep `raw` station strings) → Excel recalc → PDF from print areas → `audit.json` → atomic promote of the whole set.

## Scaling Considerations

This is a one-user Windows desktop tool. User-count scaling is irrelevant.

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 1 user, 1 đợt (~2 km, tens of sections) | Current design. In-memory IR. |
| 1 user, many đợt | Same process; one `run_id` per export. No server. |
| Huge DWG | Stream entities in `cad.py`; still not a DB. |

### Scaling Priorities

1. **First bottleneck:** Excel COM recalc/PDF of 2 MB `.xlsm` with 80k+ formulas on `Tong hop`. Mitigation: fill only mapped cells; do not rebuild the workbook.
2. **Second bottleneck:** ODA DWG conversion of a 16 MB drawing. Mitigation: convert once per ingest, cache DXF under the run dir (not beside the source).
3. **Non-bottleneck:** MCP JSON-RPC, Shapely on tens of polygons.

## Anti-Patterns

### Anti-Pattern 1: AutoCAD as the calculator

**What people do:** AREA command / REGION / Civil 3D sample lines inside MCP tools; store only the number.
**Why it's wrong:** Untestable without AutoCAD; two cores; no provenance.
**Do this instead:** File → IR → `calc.py`. Optional COM may draw approved `LayerGeom` in a **new** copy.

### Anti-Pattern 2: Protocol forest / hexagonal theater

**What people do:** `ICadReader`, `IVolumeEngine`, factories, DI container, one implementation each.
**Why it's wrong:** YAGNI. Delays the golden AEA test.
**Do this instead:** Modules. Add a Protocol the day a second CAD backend exists.

### Anti-Pattern 3: In-place Save

**What people do:** `doc.save()`, `wb.save(original.xlsm)`, AutoCAD `Save` on the user’s DWG.
**Why it's wrong:** PROJECT.md: sources immutable. openpyxl can strip shapes/VBA. Partial writes corrupt the only approved copy.
**Do this instead:** Copy into `staging/`, write there, rename the directory to `out/`.

### Anti-Pattern 4: Silent PDF quantities

**What people do:** OCR → area → KL sheet.
**Why it's wrong:** Scale and line identity are the whole risk (sample plot scale is not 1:1).
**Do this instead:** Draft + `GEOMETRY_CONFIRMED` + `LINES_IDENTIFIED` or no compute.

### Anti-Pattern 5: Bit-compare the XLSM as golden

**What people do:** hash the whole `.xlsm` against the template.
**Why it's wrong:** VBA binary, drawings, cached values, defined-name junk (the samples have thousands of `#REF!` names).
**Do this instead:** Extract station/area/volume cells into `tests/golden/*.json`. Compare after the documented rounding policy.

### Anti-Pattern 6: Two AEA implementations

**What people do:** Python computes V; Excel `KL` also computes V from filled areas; they drift.
**Why it's wrong:** Two cores.
**Do this instead:** Either fill volumes from `calc.aea` and freeze Excel formulas to values, or fill areas only and golden-test Excel’s `L*(A1+A2)/2` against `calc.aea`. Choose in the workbook phase; record the choice in IR `plan`.

## Integration Points

### External Services

None. No network product dependency.

| Tool | Integration Pattern | Notes |
|------|---------------------|-------|
| ODA File Converter | subprocess from `cad.py` | Pin executable path; ezdxf warns this is a security issue |
| Microsoft Excel | COM after XLSM fill | Recalc + PDF; do not use openpyxl `data_only` as the engine |
| AutoCAD / Civil 3D | Optional COM for preview/write of **new** files | Not for AREA/volume; no Civil 3D alignments/corridors in v1 |
| Antigravity | MCP client + CLI | Same `pipeline` functions |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| drivers ↔ pipeline | Direct function call + `run_id` | No bus |
| pipeline ↔ calc | IR objects in memory | calc has zero I/O |
| pipeline ↔ cad/office/pdf | Functions returning IR fragments | Adapters do not call calc |
| pipeline ↔ store | Read/write `Run` JSON, previews, staging | Store enforces path policy |
| tests ↔ calc | Fixtures / golden JSON | Must not import cad/office |

## Build Order

Vertical slice: **numbers match golden KL before CAD exists.**

1. **Station + Decimal rounding** — Vietnamese chainage fixtures. Unlocks every later table.
2. **AEA from already-known areas** — feed `Lýtrinh`/`KL` areas from golden JSON; assert volumes. Proves the product with no DWG.
3. **Polygonize/area on synthetic sections** — bowties and dangles fail closed; do not auto-repair.
4. **K95/K98 `LayerGeom` from labeled faces + thickness/width config** — snapshot WKT/JSON.
5. **`store.py` path policy + staging rename** — kill-process test: `out/` is absent or complete.
6. **XLSM copy-fill** — `keep_vba=True`; compare mapped cells to golden; Excel open as a manual gate.
7. **ezdxf DXF read** — then ODA DWG. Layer-name map is config + human gate.
8. **CLI gates** — cannot `commit` early.
9. **DXF/DWG write of generated layers to staging only.**
10. **MCP wrappers** — same functions; `commit` still gated.
11. **PDF/image drafts** — always blocked on geometry confirm.
12. **Optional live AutoCAD preview** — last, and only of approved geometry.

Do not start MCP, COM, or PDF before step 8. They do not reduce quantity risk.

## Golden Tests vs Approved K95/K98

Representative templates (read-only, gitignored):

- K95: `templates/…/02 Dap nen K95/04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm`
- K98: `templates/…/03 Dap K98/04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm`

Commit extracted expected JSON:

```json
{
  "stations": [{"raw": "30-31", "meters": "30620", "area": "734.55"}],
  "intervals": [{"from": "30620", "to": "30640", "L": "20", "A1": "734.55", "A2": "682.5", "V": "…"}],
  "rounding": "to-be-locked-from-cells"
}
```

Compare:

| Object | Match rule |
|--------|------------|
| Station list + peg names | Exact, including extra cọc (`30763.93`, `30103.11`) |
| Areas / volumes | Exact after the locked rounding policy; on mismatch report station + formula + unrounded |
| Generated layer rings | WKT with a documented tolerance; default 0 for quantities |
| Filled XLSM cells | Mapped cells only |
| Whole XLSM / DWG bytes | Do not compare |

`Chi tiet KL DAP NEN theo MC.xlsx` is a useful second check for per-station K95 areas (m² remaining by đợt) but is not the AEA volume table.

## Gaps to Address in Later Phases

- Exact Excel rounding/tie behavior vs Python `Decimal` — reverse-engineer from KL cached values (HIGH need, not done here).
- Whether to fill `KL` volumes or leave template formulas (MEDIUM; pick one, test it).
- K95/K98 offset/thickness rules as a written spec from `Tong hop` (HIGH need).
- ODA install location on the user’s machine (ops, not architecture).
- openpyxl vs Excel COM for files that lose drawings — verify on the real K95 `.xlsm` (2.5 MB, 19 drawings).

## Sources

- Project: `D:/cty566/kcs-tool/.planning/PROJECT.md`
- Templates inspected: K95/K98 `.xlsm` sheets `DATA`, `Lýtrinh`, `dtich`, `KL`, `Tong hop`; `Chi tiet KL DAP NEN theo MC.xlsx`; `BVHC dao dap dot 13.csv` (3 points); `plot.log` scale `1:0.213993`
- [ezdxf document management](https://ezdxf.readthedocs.io/en/stable/drawing/management.html) — DXF load; no native DWG
- [ezdxf odafc](https://ezdxf.readthedocs.io/en/stable/addons/odafc.html) — DWG via ODA File Converter; security warning
- [Shapely manual](https://shapely.readthedocs.io/en/stable/manual.html) — area, boolean ops, validity
- [shapely.polygonize](https://shapely.readthedocs.io/en/stable/reference/shapely.polygonize.html)
- [FastMCP tools](https://gofastmcp.com/servers/tools) — wrap existing functions
- [MCP tools spec](https://modelcontextprotocol.io/docs/concepts/tools) — human-in-the-loop; explicit state handles
- [openpyxl tutorial](https://openpyxl.readthedocs.io/en/stable/tutorial.html) — `keep_vba`, `data_only`, save caveats
- [W3C PROV Primer](https://www.w3.org/TR/2013/NOTE-prov-primer-20130430/) — Entity / Activity / Agent / wasDerivedFrom / Plan
- [Civil 3D sectional volumes](https://help.autodesk.com/cloudhelp/2020/ENU/Civil3D-UserGuide/files/GUID-1E3A9CD9-DFD6-4455-9EB1-D8E46721A0B4.htm) — AEA `V = L*(A1+A2)/2`
- [ReplaceFileW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-replacefilew) — same-volume file replace, not directories
- [Hexagonal architecture (Cockburn)](https://alistaircockburn.us/hexagonal-architecture/) — same app driven by UI, program, or test

---
*Architecture research for: KCS Tool (road cross-section / K95–K98 dossier)*
*Researched: 2026-08-27*
