# Phase 3: Confirmed DWG Geometry - Research

**Researched:** 2026-08-30 (force re-research, overwrites any prior file)
**Domain:** DWG→DXF geometry ingest, per-project mapping profiles, per-section line-role and topology confirmation, honest per-station K95/K98 areas with invalid geometry excluded
**Confidence:** MEDIUM overall — HIGH for the ezdxf/shapely APIs and inherited run/station/Decimal contracts (official docs + in-repo reads this session); MEDIUM for the AutoCAD MCP orchestration (thin dispatch verified, host behavior not run); LOW for the DWG census facts ($INSUNITS, layers, roles) which require running AutoCAD MCP / a one-time DXF extraction that this research session could not perform.

## User Constraints (from CONTEXT.md)

### Locked Decisions

**Section discovery**
- **D-01:** One discovery operation is bounded by a CAD region selected by the user. Do not inventory the whole drawing or rely only on a requested station range.
- **D-02:** Within that region, the tool proposes an ordered cross-section list from station text and nearby geometry, then requires confirmation before any section is approved. If a section lacks one unique parseable label, the tool may suggest the nearest plausible label, but it must be visibly low-confidence and explicitly confirmed; it is never accepted silently.
- **D-03:** If an entity belongs to two proposed section regions, block both sections until the user adjusts the regions or explicitly assigns the entity. The same source entity must not be counted in both sections.

**Mapping profile and role confirmation**
- **D-04:** A per-project layer/color/linetype profile proposes candidate entities only. A profile match never approves an existing, design, as-built, or K-boundary role automatically.
- **D-05:** Review one complete section summary that lists every proposed role, exact source entity IDs, and visual/geometric evidence. One approval confirms that complete summary; changing any selected entity, role, closure, or repair invalidates the approval and requires review again.
- **D-06:** A correction made during section review is a run-local override by default. It changes the reusable profile only when the user explicitly promotes the correction into a new profile version. The run records an immutable snapshot/version of the profile actually used.
- **D-07:** A genuinely absent role may be confirmed as `not applicable` with a reason. Area kinds that depend on that role remain unavailable, but independently complete role pairs in the same section may still be computed.

**Repair outcomes and paused runs**
- **D-08:** The tool may propose only minimal local repairs: bridging a small endpoint gap or trimming/extending to one unambiguous intersection. Each proposal shows exact before/after coordinates. It must not reconstruct or reshape a longer boundary.
- **D-09:** The maximum small-gap tolerance is a project-profile value with explicit drawing units. A run may override it before scanning; the exact profile value or override is persisted with the geometry result.
- **D-10:** Rejecting a repair leaves two explicit paths: re-pick replacement entities, or exclude the affected area/section with a named reason. Rejection never triggers an automatic fallback or invented geometry.
- **D-11:** Confirmed valid sections may expose clearly labeled provisional per-section areas while another section has an unanswered checkpoint. The run remains paused, and no final aggregate or CAD/Excel write is allowed until required checkpoints are resolved.

**Area construction and grouping**
- **D-12:** When one area kind has multiple disconnected valid regions, return their sum as the section total while retaining every component polygon, stable component ID, and individual full-precision area.
- **D-13:** When confirmed role lines cross, split them at the intersections into simple lobes, present every lobe for confirmation, and sum the approved components. Never use signed netting that allows opposite lobes to cancel.
- **D-14:** If paired role lines do not meet at the left or right end, propose exact tie points or short closure segments and require confirmation. Do not close automatically against the section-region edge or silently connect nearest endpoints.
- **D-15:** Every K-layer region has a user-confirmed K95/K98 class and stable region ID. The tool may suggest bottom-to-top order, but order and class are not authoritative until confirmed; nearby CAD text is preserved as provenance rather than used as the sole identity.
- **D-16:** Only simple, valid polygons produced from confirmed entities, closures, lobes, and approved repairs enter approved areas. Invalid components remain named exceptions; they are never repaired with a silent `make_valid`, dropped as slivers, or included partially.

### Claude's Discretion
- Exact CLI command names, JSON filenames/schema details, and preview rendering, provided the states and approvals above are explicit, persisted, replayable, and inspectable.
- Exact section-proposal scoring, stable ID syntax, and profile file format. Candidate confidence must remain advisory and must never bypass confirmation.
- Numeric geometry epsilon and initial sample-profile tolerance after the sample DWG census, provided units and the effective value are visible and recorded and no positive-area component is silently discarded.
- The smallest AutoCAD MCP orchestration needed to create the working DXF, provided the source DWG is never QSAVE'd and the core never opens DWG directly.

### Deferred Ideas (OUT OF SCOPE)
- None — discussion stayed within phase scope. (New K95/K98 lift boundaries, hatch/label DWG output, remaining-vs-prior-lot quantities, XLSM fill, and PDF/image ingest are Phases 4, 5, 7 — out of this phase by ROADMAP, not by a CONTEXT deferral.)

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-03 | User can ingest 2D cross-sections from a DWG via AutoCAD MCP into a working DXF copy without QSAVE of the source | AutoCAD MCP tools verified: `drawing_open(path)` (read-only dispatch, never QSAVE), `drawing_save_as_dxf(path)` to a new run `work/` copy, `drawing_get_variables(["INSUNITS","MEASUREMENT"])` for the unit census (D-01, D-09, D-13 of the canonical sample). Core reads only the DXF file. |
| MAP-01 | User can store a per-project mapping profile for existing/design/as-built/K-layer CAD layers, colors, and linetypes | New `profile.json` (mapping_profile/v1) persisted under the run; profile proposes candidate roles only and never auto-approves (D-04); run records the immutable profile version actually used (D-06). ezdxf exposes `entity.dxf.layer`, `entity.dxf.color` (ACI), `entity.rgb` for census. |
| MAP-02 | User must confirm existing, design, as-built, and K-boundary lines on every cross-section before that section is computed | Per-section confirmation state machine: one complete section summary is approved as a unit; any change to entity/role/closure/repair invalidates the approval and re-requires review (D-02, D-05); absent roles confirmed `not applicable` (D-07); entity-in-two-regions blocks both (D-03). |
| MAP-03 | User can review proposed CAD gap/topology repairs and apply them only after per-location approval | Minimal-repair proposals only — bridge small endpoint gap or trim/extend to one unambiguous intersection with exact before/after coordinates (D-08); small-gap tolerance is a profile value with explicit units (D-09); reject → re-pick or named exclude, never auto-fallback (D-10). |
| MAP-04 | User sees the run pause, not complete, when a required checkpoint is unanswered; CLI and MCP refuse CAD/Excel writes without the same approval tokens | Paused-run state: provisional labeled areas allowed (D-11) but no aggregate or CAD/Excel write until required checkpoints resolve; CLI refuses writes without persisted approval tokens (Phase 3 has no write surface beyond area artifacts, so the guard is enforced on `areas.json` promotion + preview). |
| GEO-01 | User can obtain per-station areas for existing–design, existing–as-built, design–as-built, and each K layer | Area kinds built from confirmed role pairs; crossing role lines split into lobes + confirmed + summed (D-13); disconnected valid regions summed with per-component areas (D-12); end closures proposed + confirmed, never auto-closed (D-14); K-region class + stable ID confirmed (D-15). |
| GEO-02 | User does not see unclosed or self-intersecting polygons included in approved totals; those stations stay on a named exception list | `shapely.is_valid`/`is_valid_reason` gate: only simple valid polygons from confirmed entities/closures/lobes/repairs enter approved areas (D-16); unclosed/self-intersecting/ambiguous/excluded geometry stays on a named exception list and never enters approved totals. |
</phase_requirements>

## Summary

Phase 3 moves the quantity pipeline from tabulated areas (Phase 2) to geometry: Antigravity drives AutoCAD MCP to open the recorded, still hash-valid source DWG read-only (never QSAVE) and export a working DXF copy beneath the run; the core `kcs_core` then parses that DXF with `ezdxf`, discovers cross-sections inside a user-selected CAD region, proposes per-project line roles from a mapping profile, and requires explicit one-summary-per-section confirmation before any section is computed. Confirmed geometry yields per-station areas for existing–design, existing–as-built, design–as-built, and each confirmed K95/K98 region, with unclosed, self-intersecting, ambiguous, or explicitly excluded geometry kept on a named exception list and never in approved totals. The phase is a paused run: provisional labeled areas may show, but no aggregate or CAD/Excel write happens until required checkpoints are resolved.

The decisive architectural fact is the host/core split already locked in `.claude/CLAUDE.md` and `ARCHITECTURE.md`: **AutoCAD MCP is an external host orchestrated by Antigravity, not a core dependency.** The core's `cad.py` (new) reads a DXF file path only — it never opens `.dwg`. So the "smallest AutoCAD MCP orchestration" is a documented three-step host sequence — `drawing_open(source)` → `drawing_get_variables(["INSUNITS","MEASUREMENT"])` → `drawing_save_as_dxf(<run>/work/….dxf)` — and the core begins at that DXF plus the recorded run identity. The DWG layer/color/linetype census, `$INSUNITS`, and known-dimension checks are a Wave-0 implementation task requiring that host (or one controlled DXF extraction committed as a fixture), not something this research session could run headless. Phase 3 adds exactly two runtime dependencies beyond openpyxl: the already-approved `ezdxf>=1.4.4,<2` and exact `shapely==2.1.2`.

**Primary recommendation:** Build the phase as a small extension of the existing `kcs_core` + `kcs_cli` + pytest shape: add `cad.py` (ezdxf DXF→geometry IR), a `profile.py` (per-project mapping profile + confirmation state), `geometry.py` (discovery, region bounds, proposal, split-lobes, area construction, exceptions), and `area.py` (per-station per-kind results). Reuse `verify_sources()`, `parse_station()`/`Station` canonical metres, and `result.py` UTF-8/Decimal-as-string JSON. Expose thin CLI subcommands (`kcs discover`, `kcs confirm`, `kcs repair`, `kcs areas`) that call the same core functions a future MCP driver wraps. Every approval is a persisted, typed token whose hash/identity is recorded; changing any confirmed element invalidates it (D-05), and areas are promoted to `areas.json` only when all required checkpoints for the affected stations are approved.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| DWG→working DXF export | AutoCAD MCP (Antigravity orchestration) | — | CLAUDE.md host/core contract: AutoCAD opens the source, exports a DXF copy; core never opens `.dwg`. Minimal sequence `drawing_open` → `get_variables` → `save_as_dxf` (discretion). |
| DXF geometry parse + census | Core (`kcs_core.cad`) | — | ezdxf reads the DXF headless; filters by `dxf.layer`/`dxf.color`, honors `closed` flag and bulge via `virtual_entities`; testable without AutoCAD. |
| Region-bounded section discovery | Core (`kcs_core.geometry`) | — | D-01: user-selected CAD region bounds one discovery operation; proposal list from station text (reusing `parse_station`) + nearby geometry. |
| Mapping profile (per-project) | Core (`kcs_core.profile`) | — | D-04 profile proposes candidates only; D-06 run-local override vs profile promotion; persisted snapshot of the version actually used. |
| Per-section role/topology confirmation | Core (`kcs_core.profile`) + persisted `approvals.json` | — | D-05 one-summary approval, invalidation on any change; D-07 not-applicable roles; D-03 entity-in-two-regions blocks both. |
| Repair proposal (min gap / trim / extend) | Core (`kcs_core.geometry`) | — | D-08 minimal local repairs with before/after coords; D-09 tolerance is profile value; D-10 reject→re-pick or exclude. |
| Area construction (roles, lobes, closures) | Core (`kcs_core.calc` / new `area.py`) | — | One formula owner; splits crossing lines with shapely node+polygonize (D-13); sums disconnected regions (D-12); proposes end closures (D-14). |
| Invalid-geometry exception list | Core | — | D-16: `is_valid`/`is_valid_reason` gate; invalid components are named exceptions, never `make_valid`. |
| Per-station area results + paused-run guard | Core (`kcs_core.area`, `result.py`) | — | D-11 provisional labels vs approved; no aggregate/write until required checkpoints approved. |
| CLI driver | `kcs_cli.main` | — | Thin argparse over core functions, mirrors existing `build_parser()`/`args.func`; same functions future MCP wraps. |
| Source hash guard | Core (`kcs_core.run.verify_sources`) | — | Inherited Phase 1 contract: re-hash before each source read; mismatch locks the run. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `ezdxf` | **1.4.4** (`>=1.4.4,<2`) | Offline DXF parse: modelspace iteration, layer/color filter, LWPOLYLINE `closed`/bulge, `$INSUNITS` | Directly quoted from official ezdxf docs (`[CITED: ezdxf units concepts]`, `[CITED: ezdxf LWPOLYLINE]`, `[CITED: ezdxf dxfgfx]`). Already the project's locked stack (CLAUDE.md pins 1.4.4). DXF-only; DWG handled by AutoCAD MCP. |
| `shapely` | **==2.1.2** | 2D polygon area, validity gate, node/polygonize for crossing lobes, union of disconnected regions | Directly quoted from official shapely docs (`[CITED: shapely polygonize reference]`, `[CITED: shapely is_valid reference]`). Pin exact (CLAUDE.md) — `offset_curve`/GEOS behavior is version-sensitive; do not let GEOS float. |
| Python stdlib `decimal.Decimal` | 3.12 | All area/L/volume arithmetic, full precision | PROJECT.md forbids `float`/`round()`. Reuse Phase 2 `GoldenProfile` for any report-cell quantization; areas keep full precision (D-12, D-14). |
| `kcs_core.run.verify_sources` (Phase 1, in-repo) | — | Mandatory hash guard before opening the recorded DWG/DXF | `[VERIFIED: src/kcs_core/run.py:173-206]` — re-hash each source, lock on mismatch, never re-baseline. |
| `kcs_core.station.parse_station` (Phase 1, in-repo) | — | Canonical station identity for every confirmed/suggested section label | `[VERIFIED: src/kcs_core/station.py:56-95]` — `Station`/`Ambiguous`/`NamedPeg` with canonical `Decimal` metres; do NOT build a CAD-specific parser. |
| `kcs_core.result` (Phase 2, in-repo) | — | UTF-8 JSON + Decimal-as-string writers | `[VERIFIED: src/kcs_core/result.py:79-95]` — extend for geometry/component/exception/approval records. |
| `kcs_core.calc` / `GoldenProfile` (Phase 2, in-repo) | — | AEA kernel + report-cell quantization | `[VERIFIED: src/kcs_core/calc.py:60-204]`, `[VERIFIED: src/kcs_core/golden.py:13-24]` — Phase 3 areas feed this one numeric path rather than a second volume implementation. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pydantic` | **2.13.4** (`>=2.13,<3`) | Optional typed result/approval models with `Decimal`→string JSON | Only if a structured model is preferred over dataclasses; Phase 1/2 used plain dataclasses + dict — match that style to stay consistent. |
| `pytest` | **9.x** (`>=8,<10`) | Unit + DXF/JSON golden-file tests | Already configured (`--import-mode=importlib`, `pythonpath=["src"]`); geometry tests must run without AutoCAD after one committed fixture. |
| AutoCAD MCP (host, not a pip dep) | local `D:\projects\autocad-mcp` | DWG open / DXF export / INSUNITS read | `[VERIFIED: src/autocad_mcp/backends/file_ipc.py:262-287]` — `drawing_open(path)` dispatch, `drawing_save_as_dxf(path)`, `drawing_get_variables(names)` strip `$`. Orchestrated by Antigravity, not imported by the core. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `ezdxf` on an AutoCAD-exported working DXF | `ezdxf` `odafc` / ODA File Converter | CLI-automated DWG with no AutoCAD, but external exec + documented ezdxf security warning; CLAUDE.md says not v1. AutoCAD is already installed here. |
| `shapely` validity gate | Python float shoelace + string checks | Shapely `is_valid`/`is_valid_reason`/`unary_union`/`polygonize` handle noding, self-intersection, and area exactly; hand-rolling topology is the documented failure mode (PITFALLS Pitfall 5). |
| `shapely` `make_valid` to rescue invalid rings | Reject-and-name-exceptions | D-16 explicitly forbids silent `make_valid`; making invalid polygons valid changes area meaning. Never for pay quantities. |
| Second station parser for CAD text | Reuse `kcs_core.station.parse_station` | `[VERIFIED: src/kcs_core/station.py]` already returns canonical metres + original text; a second parser forks identity (D-02 nearest-label suggestion still resolves through `parse_station` + explicit confirm). |

**Installation:** Phase 2 left runtime deps at `openpyxl` only (`[VERIFIED: pyproject.toml:7-9]`). Phase 3 adds the two approved geometry deps:
```bash
uv add "ezdxf>=1.4.4,<2" "shapely==2.1.2"
```
No other new runtime dependency. Both were verified on PyPI this session (`ezdxf` 1.4.4, `shapely` 2.1.2 — exactly the CLAUDE.md pins). `ezdxf`, `shapely` are **not yet installed** in the local venv (`[VERIFIED: python3 import failed for both]`) — a Wave-0 install task.

**Version verification:** PyPI JSON queried this session: `ezdxf` 1.4.4, `shapely` 2.1.2, matching CLAUDE.md. Python 3.12.10, `openpyxl` 3.1.5 already present. No version in this section comes from training memory.

## Package Legitimacy Audit

> This phase adds **two** packages to runtime deps: `ezdxf` and `shapely`, both already-locked CLAUDE.md standards, both verified on PyPI at the exact pins this session.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| ezdxf | PyPI | ~8 yrs | unknown offline | github.com/mozman/ezdxf | SUS (telemetry gap) | Approved — project-mandated, pinned 1.4.4 in CLAUDE.md, verified on PyPI |
| shapely | PyPI | ~10 yrs | unknown offline | github.com/shapely/shapely | SUS (telemetry gap) | Approved — project-mandated, pinned ==2.1.2 in CLAUDE.md, verified on PyPI |

**Seam note:** the `package-legitimacy` seam returned `SUS` for both, citing `unknown-downloads` and `no-repository` — the same offline telemetry gap that flagged `openpyxl` in Phase 2 (where it was recorded as a data-availability gap, not a real risk). Both are mature, widely used libraries that are **already the project's locked standard** (CLAUDE.md pins exact versions, both verified on PyPI at those pins this session, no `postinstall`, no security advisory, real public source repos). Neither is a newly discovered package, so no `checkpoint:human-verify` install gate is needed beyond the existing approved-stack vetting.

**Packages removed due to [SLOP] verdict:** none.
**Packages flagged as suspicious [SUS]:** ezdxf and shapely only under the `unknown-downloads`/`no-repository` telemetry gap — treated as approved per the project standard (same disposition as openpyxl in Phase 2).

## Architecture Patterns

### System Architecture Diagram

```
Antigravity (orchestrator — no CAD/Office inside kcs_core)
  │  AutoCAD MCP (external host, never QSAVE of source):
  │    1. drawing_open(<recorded source DWG>)          # read-only [CITED]
  │    2. drawing_get_variables(["INSUNITS","MEASUREMENT"])
  │    3. drawing_save_as_dxf(<run>/work/<slug>.dxf)   # new working copy
  ▼                                │
kcs_core.cad.parse_dxf(dxf_path)   │  core NEVER opens .dwg
  - doc.header['$INSUNITS']        │
  - modelspace iterate, filter by dxf.layer/dxf.color
  - LWPOLYLINE: closed + virtual_entities() (honor bulge)
  - emit section-polylines IR (source_handle, role?, confidence)
  ▼
kcs_core.geometry.discover(run, dxf_ir, region)
  - station text near region -> parse_station() (reuse)
  - propose ordered section list + per-role candidates (profile, D-04)
  - D-03: entity in two regions -> block both
  ▼   (proposal only — never auto-approve)
kcs_core.profile  /  approvals.json (approval tokens)
  - one section summary approval as a unit (D-05)
  - any change invalidates token; re-review required
  - run-local override vs promote to new profile version (D-06)
  - not-applicable roles (D-07)
  ▼   (required tokens present?)
kcs_core.calc.area (one numeric kernel, Phase 2 reuse)
  - role pair existing-design / existing-asbuilt / design-asbuilt / K-region
  - crossing role lines -> shapely node + polygonize -> lobes, confirm, sum (D-13)
  - disconnected regions summed w/ component areas (D-12)
  - end closures proposed + confirmed (D-14); K class + stable ID confirmed (D-15)
  - validity gate is_valid / is_valid_reason (D-16)
  ▼
kcs_core.geometry.repair (proposals only, D-08..D-10)
  ▼
result.py: geometry.json, areas.json, profile.json, approvals.json   (Decimal as str)
  ▼
kcs_cli: discover | confirm | repair | areas   (thin argparse)
```

**Data flow:** hash-guard (`verify_sources`) → AutoCAD MCP exports working DXF → `cad.parse_dxf` builds section-polyline IR → region-bounded discovery proposes sections + roles (never approves) → one-summary confirmation writes approval tokens → approved geometry → area construction (lobes/closure/validity) → `areas.json` + exception list → paused until all required tokens. Every `Decimal` survives as a string in JSON (`result.py`).

### Recommended Project Structure
```
src/kcs_core/
├── __init__.py
├── station.py        # Phase 1 — REUSE (parse_station canonical metres)
├── run.py            # Phase 1 — REUSE verify_sources / run.json
├── tabular.py        # Phase 2 — REUSE (unchanged)
├── calc.py           # Phase 2 — REUSE AEA kernel; area kinds feed it
├── golden.py         # Phase 2 — REUSE GoldenProfile for report cells
├── result.py         # Phase 2 — REUSE; extend for geometry/approval/area records
├── cad.py            # NEW — ezdxf DXF parse -> section-polyline IR    (ING-03)
├── profile.py        # NEW — per-project mapping profile + confirmation state (MAP-01, MAP-02, MAP-04)
├── geometry.py       # NEW — region discovery, proposal, repair, split-lobes, exceptions (MAP-03, GEO-01, GEO-02)
└── area.py           # NEW — per-station per-kind areas, component sums, exception list (GEO-01, GEO-02)
src/kcs_cli/
└── main.py           # add discover | confirm | repair | areas (discretion), thin wrappers
tests/
├── fixtures/         # committed .dxf (or geometry.json) extracted once from the golden DWG
├── test_cad.py       # DXF parse, INSUNITS, closed flag, bulge vs chord, layer/color filter
├── test_profile.py   # proposal-not-approve, override vs promote, version snapshot
├── test_confirm.py   # approval tokens, invalidation on change, paused-run write refusal
├── test_geometry.py  # region bounds, entity-in-two-regions, repair proposals, split lobes
└── test_area.py      # per-kind areas, disconnected sums, exception list, no make_valid
```

### Pattern 1: ezdxf DXF parse into a section-polyline IR, never as the calculator
**What:** `cad.parse_dxf(dxf_path)` iterates modelspace, filters entities by `dxf.layer`/`dxf.color`, reads the `$INSUNITS` header, and flattens LWPOLYLINE (honoring `closed` and bulge via `virtual_entities()`) into `Polyline` records `(points, role?, source_layer, source_handle, confidence)`. No areas are computed here.
**When to use:** Every DXF ingest. Shapely owns 2D geometry; ezdxf only reads CAD structure.
**Example:**
```python
# Source: [CITED: ezdxf LWPOLYLINE + dxfgfx + units official docs]
import ezdxf
doc = ezdxf.readfile(dxf_path)                 # DXF only; DWG comes via AutoCAD MCP
units = doc.header['$INSUNITS']                # InsertUnits enum; 6 = meters
msp = doc.modelspace()
for e in msp:
    if e.dxftype() == 'LWPOLYLINE':
        layer, aci = e.dxf.layer, e.dxf.color  # layer name str, ACI index (256=BYLAYER)
        closed = e.closed                       # .closed / .is_closed: last->first segment
        pts = [(p[0], p[1]) for p in e.get_points('xyb')]   # (x,y,bulge); bulge honored later
        # for arc-accurate geometry:
        #  for sub in e.virtual_entities(): ... # yields LINE/ARC honoring bulges
```
**Key API facts:** `modelspace.units` is always 0 (unitless) — use `doc.header['$INSUNITS']`/`doc.units`, never `msp.units` (`[CITED: ezdxf units concepts]`). Bulge arcs start at the vertex holding the bulge and end at the next vertex; positive = counter-clockwise, `1` = semicircle (`[CITED: ezdxf LWPOLYLINE]`). Layer/color are `entity.dxf.layer` / `entity.dxf.color`, true color via `entity.rgb` (`[CITED: ezdxf dxfgfx]`).

### Pattern 2: Node-then-polygonize for crossing lobes; validity gate keeps invalid out
**What:** To split confirmed crossing role lines into simple lobes (D-13), node the linework first (`shapely.ops.unary_union` or `shapely.node`) so intersections become vertices, then `polygonize` to recover the lobes. Every polygon passes `is_valid`/`is_valid_reason` before entering area; invalid rings become named exceptions (D-16) — never `make_valid`.
**When to use:** D-13 lobe construction and D-16 validity gate. `polygonize` expects an already-noded planar graph and returns an empty collection when lines do not close (so D-14 closures must be confirmed first).
**Example:**
```python
# Source: [CITED: shapely polygonize reference], [CITED: shapely is_valid reference]
from shapely import is_valid, is_valid_reason, polygonize, area as shp_area
import shapely.ops as ops

split = ops.unary_union(list_of_role_linestrings)      # node crossing lines at intersections
lobes = [p for p in polygonize(split)]                  # simple polygons; [] if lines don't close
approved = []
for lobe in lobes:
    if not is_valid(lobe):
        exceptions.append({"id": comp_id, "reason": is_valid_reason(lobe)})  # D-16, never make_valid
        continue
    approved.append(lobe)
total = sum((Decimal(str(shp_area(l))) for l in approved), Decimal(0))  # D-12 sum regions
```
**Note on shapely API:** in shapely 2.x, the validity reason is `shapely.is_valid_reason` (functional API, what the `is_valid` "See also" points to) or the legacy `shapely.validation.explain_validity` (`[CITED: shapely is_valid reference]`). `shapely.polygonize` is the functional API; `shapely.ops.polygonize` is the legacy equivalent.

### Anti-Patterns to Avoid
- **Let the core open the `.dwg`:** ezdxf cannot read DWG; core never opens DWG. AutoCAD MCP exports the working DXF first (ING-03, CLAUDE.md). `ezdxf.readfile("*.dwg")` fails or no-ops.
- **Use `msp.units` as metres:** always 0/unitless; read `doc.header['$INSUNITS']` and confirm a known dimension (`[CITED: ezdxf units concepts]`, PITFALLS Pitfall 1). A 1000x unit error is a 1,000,000x area error.
- **`make_valid` on invalid rings:** D-16 forbids it; a bow-tie or spike becomes "area" with a different meaning. Reject and name the exception.
- **Auto-approve a role on a profile match:** D-04 — the profile proposes candidates only; every section's roles are confirmed before compute.
- **Sum already-rounded component areas:** D-12 keeps each component and the total at full `Decimal` precision; only a report cell rounds (Phase 2 `GoldenProfile`).
- **Signed netting of opposite crossing lobes:** D-13 forbids cancellation; split into lobes, confirm, sum positive components only.
- **Auto-close a gap against the region edge or nearest endpoint:** D-14 requires a proposed, confirmed tie-point/closure segment.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| DXF geometry parsing (entities, layer/color, closed, bulge) | A custom DXF tokenizer | `ezdxf` 1.4.4 | `[CITED: ezdxf docs]` — mature, handles AC1015+/R2004 true color, `virtual_entities()`, header vars. DWG is out of scope (AutoCAD MCP). |
| Polygon validity gate | Manual ring checking / string heuristics | `shapely.is_valid` + `is_valid_reason` | `[CITED: shapely is_valid reference]` — a repeated/self-intersecting vertex makes a ring invalid; exact reason for the exception list (D-16). |
| Splitting crossing lines into simple lobes | Signed-area netting / custom intersect loop | `shapely.ops.unary_union` (noding) then `shapely.polygonize` | `[CITED: shapely polygonize reference]` — noding then polygonize recovers simple lobes; D-13 forbids netting. |
| Union / area of disconnected valid regions | Accumulate by hand | `polygonize` lobes + Decimal sum of `.area` per component | D-12 requires per-component areas + a summed total at full precision; shapely gives `.area`, Decimal sums exactly. |
| Station identity from section labels | A CAD-specific parser | `kcs_core.station.parse_station` | `[VERIFIED: src/kcs_core/station.py:56-95]` — already returns canonical `Decimal` metres + original text; a second parser forks identity (D-02 nearest-label still resolves through it + explicit confirm). |
| Source immutability guard | Re-check hashes in Phase 3 | `kcs_core.run.verify_sources` | `[VERIFIED: src/kcs_core/run.py:173-206]` — re-hash before any source read; mismatch locks the run (Phase 1 contract). |
| JSON with Decimal-as-string + UTF-8 | A new serializer | `kcs_core.result` | `[VERIFIED: src/kcs_core/result.py:79-95]` — established `_to_dict`/`_dump` pattern (ensure_ascii=False, Decimal→str); extend it. |
| AEA volumes from confirmed areas | A second volume path | `kcs_core.calc.compute_aea` + `GoldenProfile` | `[VERIFIED: src/kcs_core/calc.py:60-204]` — Phase 3 areas feed this one numeric path; no second volume kernel (RUN-01 later). |

**Key insight:** Phase 3's hard problems are not geometry parsing (ezdxf + shapely own those) but the **confirmation state machine**: every proposal stays advisory until a typed, persisted one-summary approval token exists, any change invalidates it (D-05), correction is run-local unless promoted (D-06), and no CAD/Excel write or aggregate happens with an unanswered required checkpoint (D-11, MAP-04). Do not hand-roll the state; model it as an explicit, replayable approval ledger.

## Common Pitfalls

### Pitfall 1: Treating DXF units as metres without a census
**What goes wrong:** `modelspace.units` is always 0/unitless; `$INSUNITS` may be 4 (mm), 1 (in), 6 (m), or 0 (unspecified). A 1000x unit error becomes a 1,000,000x area error. `plot.log` shows `1:0.213993` (paperspace), unrelated to modelspace geometry.
**Why it happens:** DXF coordinates are unitless; CAD XREF/INSERT scaling and OCS extrusion move geometry without changing how it looks.
**How to avoid:** Read `doc.header['$INSUNITS']` and `$MEASUREMENT`, then do a known-dimension check (a labeled 2 m shoulder or grid) before any area. Refuse compute until the user confirms units and independent H/V scale (this is a checkpoint). Store the effective units + the confirmed profile value with the geometry result (D-09, D-14).
**Warning signs:** Areas ~10^6 too big/small; offsets 8500 vs 8.5; `$INSUNITS` 0 or 4 on a meters-labeled drawing.

### Pitfall 2: `get_points("xy")` silently drops bulge arcs
**What goes wrong:** A LWPOLYLINE with an arc segment (positive/negative bulge) is treated as a straight chord, changing area on sloped/rounded ground — visually plausible, numerically wrong.
**Why it happens:** CAD closes by eye; bulges are invisible in a `(x,y)` extraction.
**How to avoid:** Use `get_points("xyb")` and/or `virtual_entities()` (yields LINE/ARC primitives that honor bulges) before building polygon rings. Honor the `closed` flag / `is_closed` (last→first segment); a closed flag missing but first≈last is not enough — still check `is_valid` (D-16).
**Warning signs:** Chord vs arc area differences on a golden ring test; `closed` flag unset on a visually-closed outline.

### Pitfall 3: Invalid rings silently repaired via `make_valid`
**What goes wrong:** A self-intersecting/bow-tie ring passes visually; `shapely` returns `.area` on invalid geometry; `make_valid` splits the bow-tie into polygons whose areas **add** or drops spikes to area-0.
**Why it happens:** "Get a number" instinct; D-16 explicitly forbids it.
**How to avoid:** Gate every polygon with `is_valid`/`is_valid_reason`; invalid components go to a **named exception list** (D-16), never into approved totals. The exception list is a first-class output, not a warning.
**Warning signs:** `is_valid_reason` contains "Self-intersection"; area changes after `make_valid`; left+right ≠ total.

### Pitfall 4: Treating section roles as auto-approved on a profile match
**What goes wrong:** The layer/color/linetype profile "matches" the design line and the tool computes; a leftover layer or color-by-entity plots the wrong pair (PITFALLS Pitfall 4).
**Why it happens:** CAD layer names/colors vary per project; plot styles (CTB) flatten colors.
**How to avoid:** D-04: the profile proposes candidates only; one complete section summary (roles + exact source handles + evidence) must be approved as a unit (D-05). Any change invalidates the token. The K98-leftover-K95-label trap (PITFALLS) must also be handled: do not treat CAD text as the sole class identity — D-15 keeps original labels as provenance but requires a confirmed class.
**Warning signs:** A profile "match" alone drives area; entity handle set differs from what was shown at approval; role confirmed with no evidence attached.

### Pitfall 5: Same entity counted in two sections
**What goes wrong:** Two proposed section regions share an entity; without a guard it contributes to both sections' areas (double count).
**Why it happens:** Sections tile in modelspace; bounding regions overlap.
**How to avoid:** D-03: if an entity belongs to two proposed regions, block **both** sections until the user adjusts the regions or explicitly assigns the entity. Enforce this at discovery time (`geometry.py`).
**Warning signs:** An entity handle appears in two section summaries; a section area includes a shared polygon.

### Pitfall 6: Approval token staleness
**What goes wrong:** The user approves a section, then re-picks an entity or accepts a repair, and the old approval silently licenses a compute over new geometry.
**Why it happens:** Approval recorded as a boolean, not bound to a content hash of the confirmed summary.
**How to avoid:** D-05 — bind each approval token to a content hash of the exact confirmed summary (roles, entity handles, closure points, lobes, repairs, K-region IDs). Recompute the hash before compute; a change invalidates the token and requires re-review. Persist tokens in `approvals.json` (dictating the whole ledger is replayable for Phase 6 audit).
**Warning signs:** Compute succeeds after any confirmed element changed; approvals.json lacks a content hash or the changed-field set.

### Pitfall 7: No check that a repair proposal is "minimal"
**What goes wrong:** A gap-bridge or trim/extend logic reconstructs a longer boundary or reshapes a slope (D-08 forbids this), turning tool-invented geometry into m³.
**Why it happens:** Nearest-endpoint auto-connection looks convenient (D-14 also forbids it).
**How to avoid:** Restrict repair to exactly two proposals: bridge-a-small-endpoint-gap and trim/extend-to-one-unambiguous-intersection, each showing exact before/after coordinates; the small-gap tolerance is a profile value (D-09); reject → re-pick or named exclude (D-10), never an automatic fallback.
**Warning signs:** Repair changes more than a short closure; no before/after coordinates recorded; a rejected repair silently falls back.

## Code Examples

### Read INSUNITS + enumerate LWPOLYLINE with layer/color and closed flag (ING-03, MAP-01)
```python
# Source: [CITED: ezdxf LWPOLYLINE + dxfgfx + units official docs]
import ezdxf

doc = ezdxf.readfile(work_dxf)          # the AutoCAD-MCP-exported working copy
insunits = doc.header['$INSUNITS']      # InsertUnits: 6 = meters; never msp.units (always 0)
for e in doc.modelspace():
    if e.dxftype() not in ("LWPOLYLINE", "POLYLINE", "LINE"):
        continue
    rec = {
        "handle": e.dxf.handle,
        "layer": e.dxf.layer,           # layer name str, default "0"
        "aci": e.dxf.color,             # 256 = BYLAYER, 0 = BYBLOCK, 257 = BYOBJECT
        "closed": getattr(e, "closed", None),
    }
    if e.dxftype() == "LWPOLYLINE":
        # bulge honored: (x, y, bulge) per vertex; virtual_entities() gives LINE/ARC
        rec["xyb"] = [tuple(p[:3]) for p in e.get_points("xyb")]
```

### Validity gate + node-then-polygonize for crossing role lines into lobes (GEO-01, GEO-02, D-13, D-16)
```python
# Source: [CITED: shapely is_valid + polygonize reference]
import shapely.ops as ops
from shapely import is_valid, is_valid_reason, polygonize

noded = ops.unary_union([existing_line, design_line])  # split crossing lines at intersections
lobes = list(polygonize(noded))                        # simple lobes; [] if lines don't close
exceptions, approved = [], []
for lobe in lobes:
    if not is_valid(lobe):
        exceptions.append({"reason": is_valid_reason(lobe), "id": stable_comp_id})
        continue                                       # D-16: never make_valid, never partial
    approved.append(lobe)
```

### Disconnected-region summed area with per-component full precision (GEO-01, D-12)
```python
from decimal import Decimal
from shapely import area as shp_area

total = Decimal(0)
components = []
for idx, poly in enumerate(approved):                  # approved = valid simple polygons
    a = Decimal(str(shp_area(poly)))                   # full Decimal precision
    components.append({"component_id": f"k95-{canonical_id}-{idx}", "area": a})
    total += a                                         # sum, never signed netting (D-13)
```

### Approval token bound to the confirmed summary (MAP-02, D-05)
```python
import hashlib, json

def summary_hash(summary: dict) -> str:                # D-05: token bound to exact content
    return hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

token = {"section": canonical_id,
         "summary_hash": summary_hash(confirmed_section),
         "approved": True, "reviewer": "human"}
# any later change to confirmed_section -> summary_hash differs -> token invalid
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual CAD AREA/hatch per section | Headless ezdxf parse → shapely areas, golden-testable offline | This phase | The m² comes from one reproducible kernel behind CLI/MCP/tests; no two-CAD-numbers problem. |
| Layer-name-is-role assumptions | Per-project mapping profile that proposes candidates only (D-04) | This phase | Correct line pairs are confirmed per section, not guessed (MAP-02). |
| Silent auto-close / auto-repair of gaps | Minimal, confirmed repair proposals with exact coordinates (D-08, D-14) | This phase | Invented geometry never becomes pay m³ (AF-13). |
| Invalid polygons absorbed via `make_valid` | Named exception list; invalid never in approved totals (D-16) | This phase | A bow-tie or self-intersection is surfaced, not silently re-priced. |
| One approval unlocks everything | One summary per section; any change invalidates the token (D-05) | This phase | Replayable, inspectable approval ledger (feeds Phase 6 audit). |

**Deprecated/outdated:**
- **`odafc`/ODA File Converter as the DWG path:** keep with AutoCAD MCP (CLAUDE.md); ODA is not v1.
- **`get_points("xy")` without bulge handling:** use `xyb` / `virtual_entities()`.
- **Relying on `msp.units`:** it is always 0; read `$INSUNITS`.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The sample DWG census (`$INSUNITS`, layers/colors/linetypes, known-dimension) **could not be run this session** — it needs AutoCAD MCP or a one-time DXF extraction. The initial mapping-profile layer/color/linetype entries and small-gap tolerance are therefore NOT verified and must be derived as a Wave-0 census task (per CONTEXT discretion: "initial sample-profile tolerance after the sample DWG census"). | Summary / Standard Stack / Package Audit | If the census is skipped, the first profile and tolerance are guessed; units errors or wrong role pairs flow into areas. The plan MUST gate profile creation behind the census. |
| A2 | AutoCAD MCP `drawing_open` opens the source without QSAVE (read-only). The `file_ipc` thin dispatch is verified, but the AutoCAD-side LISP behavior was not executed this session. | Architectural Map / Standard Stack | If `drawing_open` can mutate, the source hash-guard (`verify_sources`, called before/after) will catch drift — but never rely on an open that saves the source. The host sequence must never QSAVE. |
| A3 | `ezdxf`'s `InsertUnits` enum value for meters is 6; `$INSUNITS` may be 0/1/4/etc. on the actual sample. | Code Examples / Pitfall 1 | The units are confirmed by census + known-dimension, not assumed as 6. Low risk provided the known-dimension checkpoint runs (D-09). |
| A4 | `shapely.is_valid_reason` (functional API) and legacy `shapely.validation.explain_validity` both exist in 2.1.2. Only `is_valid`/`is_valid_reason` are directly cited this session. | Code Examples / Pitfall 3 | The exception reason string is cosmetic on the named exception list; if `is_valid_reason` were absent, `explain_validity` is the documented fallback. Low risk. |
| A5 | Stable ID syntax and section-proposal scoring are discretion items. Proposal: `sec-<canonical_id>` sections, components `k95-<canonical_id>-<n>` / lobes `lob-<canonical_id>-<n>`, entities by `#<handle>`. | Architectural Map / Discretion | These are advisory; the planner/executor may pick a different syntax as long as it is stable, replayable, and recorded. Medium — Phase 4/6 consumers depend on stable region IDs (D-15). |

## Open Questions (RESOLVED)

1. **RESOLVED: 03-01** (AutoCAD checkpoint + post-checkpoint census fixture task). **What does the sample DWG census actually yield ($INSUNITS, layers/colors/linetypes, roles)?**
   - What we know: the sample is `BVHC dao dap dot 13.dwg`, AC1021; `plot.log` shows paperspace scale `1:0.213993` (not geometry); the CSV is a 3-point stub, not a role legend (PITFALLS). ezdxf reads `$INSUNITS` and `dxf.layer`/`dxf.color` (`[CITED: ezdxf docs]`).
   - What's unclear: the concrete roles-per-layer mapping and the metre-unit confirmation — not verifiable headless.
   - Recommendation: Wave 0 runs the AutoCAD MCP sequence once (open → get_variables → save_as_dxf) and commits one fixture DXF/geometry JSON. The profile census entry is derived from that, never guessed. Planner must make this a Wave-0 task (it gates A1). Locked in 03-01 checkpoint plus the census excerpt/`census.json` task.

2. **RESOLVED: 03-01 + 03-05**. **Which exact area kinds are mandatory for GEO-01 per section, and what does each role pair yield when a role is `not applicable` (D-07)?**
   - What we know: D-07 — absent roles confirmed `not applicable` with a reason; area kinds that depend on that role stay unavailable, but independently complete pairs still compute. GEO-01 lists existing–design, existing–as-built, design–as-built, and each K layer; MAP-02 requires confirming existing/design/as-built/K-boundary on every section.
   - What's unclear: whether as-built (hoàn công) is present on every section or often missing (driving many `not applicable`).
   - Recommendation: implement all four kinds plus per-K-layer, keyed by confirmed role pairs; `not applicable` emits a labelled gap, not a zero, and never invents as-built. Locked: 03-01 tracer writes NA kinds unavailable (not Decimal 0); 03-05 builds remaining kinds.

3. **RESOLVED: 03-02 + 03-04**. **What is the initial small-gap tolerance value (D-09)?**
   - What we know: it is a project-profile value with explicit drawing units, run-overridable, persisted with the result. The discretion says "after the sample DWG census."
   - What's unclear: the actual metre/unit value on the sample (unit errors dominate).
   - Recommendation: derive from the census + known-dimension check; a reasonable engineering default is 0.010 m (10 mm) in metres, but lock it only after confirming units. Planner: parameterise, do not hard-code, and record the effective value in `areas.json`. Locked: 03-02 default Decimal 0.010 metres with run override in `overrides.json` only; 03-04 `propose_repairs` reads `effective_tolerance`.

4. **RESOLVED: 03-05**. **How does Phase 3 emit provisional areas while other sections are unresolved (D-11)?**
   - What we know: provisional per-section areas may be clearly labeled; the run stays paused; no final aggregate or CAD/Excel write until required checkpoints resolve (MAP-04).
   - What's unclear: whether the CLI should expose a separate `--provisional` result writer vs. a `status: provisional|approved` on `areas.json`.
   - Recommendation: a single `areas.json` where each section row carries `status` (`provisional`/`approved`) and the totals section is absent or labeled until every station in scope is approved. Write-refusal is a guard on the promotion step, not a separate artifact. Locked: 03-05 `run_status` paused, missing `totals` key, `assert_writable` raises, `kcs areas` exits 2.

## Environment Availability

> Phase 3 has one external-host dependency (AutoCAD MCP for the DWG) and two new Python deps. The core computation runs headless after the working DXF exists.

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Core + tests | ✓ | 3.12.10 | — |
| ezdxf | DXF parse | ✗ (not installed) | 1.4.4 (PyPI verified) | Wave-0 `uv add`; no fallback — the planned dep |
| shapely | 2D geometry | ✗ (not installed) | 2.1.2 (PyPI verified) | Wave-0 `uv add`; no fallback — the planned dep |
| openpyxl | inherited Phase 2 | ✓ | 3.1.5 | — |
| pytest / uv / ruff | tests/deps/lint | ✓ | — | — |
| AutoCAD MCP (host) | DWG→working DXF (ING-03) | ✓ present at `D:\projects\autocad-mcp` | local | none — AutoCAD is licensed here; not available headless (tests use committed DXF fixture) |
| Source DWG `BVHC dao dap dot 13.dwg` | canonical sample | ✓ present (16.1 MB) | AC1021 | — |
| Committed DXF/geometry fixture | offline golden tests | ✗ (none exists yet) | — | Wave-0: extract once via AutoCAD MCP, commit to `tests/fixtures/` |

**Missing dependencies with no fallback:** `ezdxf` and `shapely` are not yet installed — Wave-0 must `uv add` them (both already-locked CLAUDE.md pins). No committed DXF fixture exists yet — Wave-0 must create one via the AutoCAD MCP sequence (open → save_as_dxf → commit a trimmed fixture). Without the fixture, geometry tests require AutoCAD and are skipped.

**Missing dependencies with fallback:** AutoCAD MCP is present; when it is unavailable (CI/pytest), the core runs headlessly off the committed DXF/JSON fixture — the Cockburn test holds (no AutoCAD at test time). Unit-error and role assumptions are resolved by the census checkpoint, not by a fallback library.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` (exists in `pyproject.toml`) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/test_area.py -x` |
| Full suite command | `uv run pytest` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ING-03 | DXF fixture golden parse: entity count, layer/color census, `$INSUNITS`, closed flag, bulge-vs-chord | unit + golden | `uv run pytest tests/test_cad.py -x` | ❌ Wave 0 (fixture + test) |
| MAP-01 | Mapping profile persists per-project layer/color/linetype → role; proposes candidates only | unit | `uv run pytest tests/test_profile.py -x` | ❌ Wave 0 |
| MAP-02 | Confirmation token gates: one-summary approval; changing entity/role/closure invalidates; not-applicable roles | unit | `uv run pytest tests/test_confirm.py -x` | ❌ Wave 0 |
| MAP-03 | Repair proposals: min-gap bridge / trim-extend with before-after coords; reject→re-pick or exclude; never auto-fallback | unit | `uv run pytest tests/test_geometry.py -x` | ❌ Wave 0 |
| MAP-04 | Paused-run write refusal: unanswered checkpoint blocks aggregate + any CAD/Excel write; token hash mismatch refuses | unit | `uv run pytest tests/test_confirm.py::test_write_refusal -x` | ❌ Wave 0 |
| GEO-01 | Per-station per-kind areas (existing-design/asbuilt/design-asbuilt/K), disconnected-component sums, lobe sums | unit | `uv run pytest tests/test_area.py -x` | ❌ Wave 0 |
| GEO-02 | Invalid-geometry exception list: unclosed/self-intersecting stay named, never in approved totals; no `make_valid` | unit | `uv run pytest tests/test_area.py::test_exception_list -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_area.py -x`
- **Per wave merge:** `uv run pytest`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `uv add "ezdxf>=1.4.4,<2" "shapely==2.1.2"` — add the two approved runtime deps (not installed)
- [ ] `tests/fixtures/` DXF (or geometry.json) — extracted once via AutoCAD MCP from `BVHC dao dap dot 13.dwg`; committed so tests need no AutoCAD
- [ ] `tests/test_cad.py` — DXF parse, $INSUNITS read, layer/color filter, closed flag, bulge-vs-chord fixture
- [ ] `tests/test_profile.py` — profile proposal-not-approve, run-local override vs promote, version snapshot
- [ ] `tests/test_confirm.py` — approval tokens, invalidation-on-change, not-applicable, paused-run write refusal
- [ ] `tests/test_geometry.py` — region-bound discovery, entity-in-two-regions (D-03), repair proposals (D-08..D-10), split-lobes
- [ ] `tests/test_area.py` — per-kind areas, disconnected sums (D-12), exception list + no `make_valid` (D-16)

*(Fixtures are generated once via the AutoCAD MCP sequence and committed; tests must not require AutoCAD at runtime.)*

## Security Domain

> `security_enforcement` is enabled (absent = enabled). Phase 3 adds CAD-host orchestration and a confirmed-write surface; the realistic failure remains corrupting or miscomputing legal KCS quantities.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Single local operator; no sessions. |
| V3 Session Management | no | No stateful sessions; approval tokens are persisted files, not sessions. |
| V4 Access Control | **yes** | Sources read-only + `verify_sources` hash guard; writes only under the run tree; CAD/Excel writes refused without persisted approval tokens (MAP-04, D-11). AutoCAD MCP never QSAVEs the source; the working DXF is a new file in `run/work/`. |
| V5 Input Validation | **yes** | Confirm units (`$INSUNITS` + known dimension) before area; parse section labels with `parse_station`; `is_valid`/`is_valid_reason` gates every polygon (D-16); entity-in-two-regions blocks both (D-03); before/after repair coords verified (D-08). |
| V6 Cryptography | partial | SHA-256 source hashing (inherited Phase 1) + SHA-256 approval-token content binding (D-05). No encryption/signing. |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Source DWG mutation / QSAVE | Tampering | Never QSAVE; only `drawing_save_as_dxf` to a new `run/work/` copy; `verify_sources` re-hash before and after; mismatch locks the run. |
| Wrong role pair → wrong area | Tampering | D-04 proposals never auto-approve; MAP-02 one-summary approval per section; D-05 token bound to content hash. |
| Unit/scale error (mm as m, plot scale) | Tampering | `$INSUNITS` + known-dimension checkpoint; never `msp.units`/`plot.log` scale; effective units persisted with the result. |
| Invalid-ring injection into totals | Tampering | `is_valid`/`is_valid_reason` gate (D-16); invalid components are named exceptions, never `make_valid`, never partial. |
| Silent auto-close / auto-repair | Tampering | D-08/D-14 confirm every closure/repair with before/after coords; reject → re-pick or named exclude (D-10). |
| Double-counted entity across sections | Tampering | D-03 blocks both sections until region adjust / explicit assignment. |
| Approval-token staleness | Tampering | D-05 content-hash binding; recompute before compute; changing any confirmed element invalidates. |

## Sources

### Primary (HIGH confidence — official docs cited directly this session)
- [ezdxf units / $INSUNITS](https://ezdxf.readthedocs.io/en/stable/concepts/units.html) — `doc.header['$INSUNITS']` (InsertUnits, 6=meters); `doc.units` validated shortcut; `$MEASUREMENT`; `modelspace.units` always 0/unitless.
- [ezdxf LWPOLYLINE](https://ezdxf.readthedocs.io/en/stable/dxfentities/lwpolyline.html) — `.closed`/`.is_closed`; bulge arcs start at the carrying vertex and end at the next; `virtual_entities()` yields LINE/ARC; `get_points('xyb')`.
- [ezdxf dxfgfx (common attributes)](https://ezdxf.readthedocs.io/en/stable/dxfentities/dxfgfx.html) — `entity.dxf.layer`, `entity.dxf.color` (ACI, 256=BYLAYER), `entity.rgb` / `dxf.true_color`.
- [shapely is_valid](https://shapely.readthedocs.io/en/stable/reference/shapely.is_valid.html) — repeated/self-intersecting vertex → invalid; `is_valid_reason` (functional) / legacy `validation.explain_validity`.
- [shapely polygonize](https://shapely.readthedocs.io/en/stable/reference/shapely.polygonize.html) — input geometry to polygons within a GeometryCollection; empty if lines don't close; expects a noded planar graph (node via `shapely.node`/`unary_union` first).

### Secondary (MEDIUM confidence — in-repo reads / verified paths this session)
- `src/kcs_core/run.py:173-206` — `verify_sources()` signature + lock behavior `[VERIFIED: in-repo]`.
- `src/kcs_core/station.py:56-95` — `parse_station()` + `Station`/`Ambiguous`/`NamedPeg` `[VERIFIED: in-repo]`.
- `src/kcs_core/calc.py:60-204`, `golden.py:13-24`, `result.py:79-95`, `tabular.py` — Phase 2 AEA kernel, GoldenProfile, Decimal-as-string JSON, tabular ingest `[VERIFIED: in-repo]`.
- `D:/projects/autocad-mcp/src/autocad_mcp/backends/file_ipc.py:262-287` — `drawing_open`, `drawing_save_as_dxf`, `drawing_get_variables` thin dispatch; tool names `drawing_open`, `drawing_get_variables`, `drawing_save_as_dxf`, `entity_list`, `layer_list` `[VERIFIED: in-repo]`.
- `pyproject.toml:7-9` — runtime deps currently only `openpyxl` `[VERIFIED: in-repo]`.
- `.claude/CLAUDE.md`, `.planning/research/STACK.md`/`ARCHITECTURE.md`/`PITFALLS.md`/`FEATURES.md`, and Phase 1/2 CONTEXT/RESEARCH — inherited host/core contract, AEA kernel, pitfalls, and Phase 2 research style to match.
- PyPI JSON this session: `ezdxf` 1.4.4, `shapely` 2.1.2 — exact CLAUDE.md/STACK pins.

### Tertiary (LOW confidence — not verified this session)
- A1/A2 — the sample DWG census and the AutoCAD-MCP read-only LISP behavior (see Assumptions Log); requires runtime AutoCAD/DXF extraction, not available headless.
- A3 — exact `$INSUNITS` value on the sample (`InsertUnits` enum mapping is docs-cited; the value is a census result).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — ezdxf/shapely API facts cited directly from official docs; versions verified on PyPI; in-repo run/station/result/calc surfaces read this session. Only the two dep installs and DWG census remain as Wave-0 actions.
- Architecture: HIGH for the host/core split and approval-state machine (locked by CLAUDE.md + CONTEXT D-01..D-16); MEDIUM for the exact AutoCAD-MCP orchestration behavior (thin dispatch verified, host not run).
- Pitfalls: HIGH for the ezdxf/shapely traps cited from official docs and the inherited PITFALLS; MEDIUM for CAD-specifc assumptions bound to the not-yet-run DWG census (A1, A2, A3).

**Research date:** 2026-08-30
**Valid until:** 2026-09-29 (stable; APIs are pinned, host contract is CLAUDE.md-locked; re-verify only if the pinned ezdxf/shapely versions move)
