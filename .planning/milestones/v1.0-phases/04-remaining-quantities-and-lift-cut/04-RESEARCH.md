# Phase 4: Remaining Quantities and Lift Cut — Research

**Researched:** 2026-09-02
**Domain:** Nền-only remaining-quantity reconciliation (QTY-04) and sample-derived K95/K98 lift-cut geometry with preview/approval and new-DWG-copy commit (LAY-01, LAY-02)
**Confidence:** HIGH

## Summary

Phase 4 has two independent halves. **QTY-04** reconciles this-period remaining nền quantities against BVTC and prior nền lots, keeping shoulder (lề) strictly separate. **LAY-01/LAY-02** generate K95/K98 lift boundaries from *sample-derived, configurable* thickness and lateral extent, preview them with a parameter table, and write one approved annotated DWG **copy** only after per-section approvals plus a final range approval — never modifying the source drawing.

The decisive research contribution here is the reverse-engineering of the golden `Tong hop` sheets, which the discussion left as an open clue (`8.5` and `~1.275`). Reading the actual workbooks this session produced the sample rule definitively:

- **K98 = 2 lifts** per station, each **0.15 m** thick (total **0.30 m** from the upper reference), at a **8.5 m** half-width per side (left/right independent). The `1.275` figure is the **per-side AREA** of one K98 lift (`width × thickness = 8.5 × 0.15 = 1.275`), not a depth/thickness. Layer 3 rows exist as placeholders and may carry a small **bottom partial lift** (D-06).
- **K95 = lift thickness 0.25 m**, applied downward from below the K98 zone to the fill base; the lift **count varies** with embankment depth (e.g., 30620 has ~25 filled layers out of a 73-row slot). K95 lift width is **not** a fixed 8.5 — it widens with depth following the fill envelope geometry.
- **The workbook's own `Còn lại` column K mixes lề**: `K = D − (E+F+G+H)` where `H` is the current-lot lề. A clean nền-only `remaining_after` differs from `K` by exactly the lề amount, so a direct recompute **must** mismatch `K` and pause at a checkpoint — exactly D-01's design, not a bug.

No new external packages are required. Phase 4 reuses the already-pinned stack (shapely 2.1.2 for lift polygon clipping, ezdxf 1.4.4 for preview/commit geometry, openpyxl 3.1.5 for read-only workbook mapping, Decimal for all lift arithmetic) and the established phase 3 patterns (append-only hash-bound approval ledger, component retention, `assert_writable()` write gating).

**Primary recommendation:** Treat K98 as a configured **lift count (default 2) × thickness (default 0.15 m)** with independent left/right configured half-width (default 8.5 m) clipped to the confirmed fill envelope; treat K95 as a configured **lift thickness (default 0.25 m)** cut from the K98 zone bottom down to the envelope base. Reconcile nền remaining using only nền-only operands (`BVTC − Σ(prior nền lots)`) and reconcile the three values (`remaining_before_current`, `current_lot`, `remaining_after_current`) against the workbook only as a named-checkpoint corroboration.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** At each station, recompute the pre-current balance as `BVTC nền - sum(prior nền lots)`. Independently compare the reconstructed result with the workbook's `Tổng NT` / `Còn lại` evidence. Any mismatch pauses at a named checkpoint; the workbook total is not silently trusted. Shoulder/lề columns are excluded from every operand and comparison.
- **D-02:** Results must show three distinct values rather than one ambiguous "còn lại": `remaining_before_current`, `current_lot`, and `remaining_after_current`.
- **D-03:** The current-lot quantity comes only from the explicit set of already-approved `k_region` IDs that the user assigns to this lot. Do not treat every confirmed K-region in a section as current-lot work. The matching workbook current-lot column is corroboration and a reconciliation check, not an implicit selector.
- **D-04:** If `remaining_after_current` is negative, preserve the signed value and overrun magnitude, pause at that station, and require an explicit overrun approval before finalizing. Never clamp the balance to zero.
- **D-05:** The user confirms the upper reference line for each affected section (design or as-built as appropriate). Generate lifts from that line downward: K98 occupies the approved upper zone and K95 continues below it. Never infer the reference line from a CAD layer name alone.
- **D-06:** Keep full configured lift thicknesses while cutting downward. A non-divisible remainder becomes one separately identified bottom partial lift with its actual thickness shown; that partial lift requires approval before DWG write. Do not redistribute the remainder silently across all lifts.
- **D-07:** The K98-to-K95 transition is defined by an approved profile as either the approved K98 total depth or lift count from the upper reference; the remainder below is K95. Research must derive the actual sample rule before planning locks the profile values. Any run override is displayed explicitly before preview.
- **D-08:** One approved lift profile applies across the requested range. A section may have an explicit exception/override; an override changes the preview hash and invalidates that section's prior lift approval.
- **D-09:** Every section needs a user-confirmed centerline/offset-zero reference before lateral limits are applied. Missing centerline data pauses the section; do not infer it from the midpoint of design endpoints.
- **D-10:** Store independent left and right distances from the confirmed centerline. They may share the same sample-derived default (the research evidence currently hints at `8.5`) but remain independently overridable for asymmetric sections.
- **D-11:** Left/right distances are maximum extents. Clip generated lift geometry to the confirmed valid fill envelope, record the actual achieved width on each side, and flag any shortfall for section approval. Never extend a lift outside the confirmed envelope merely to satisfy the configured width.
- **D-12:** If clipping produces disconnected left/right pieces, retain each as a stable component with side, area, and provenance. Sum only approved components and never bridge an empty gap to create one polygon.
- **D-13:** Review and approve lift output per section so corrections remain local. A separate final approval covers the complete requested range and is the only approval that licenses the DWG write.
- **D-14:** The mandatory preview contains both a visual overlay and a parameter table. The overlay shows source/reference lines, confirmed centerline, fill envelope, generated boundaries, K95/K98 hatch, and labels. The table shows configured and actual thicknesses, left/right target and achieved widths, bottom partial lifts, clipped portions, components, and all warnings.
- **D-15:** Every generated component receives its own DWG label containing K95/K98 class, lift index, left/right side, and actual thickness. Its stable ID must link the drawing entity back to the preview/result record.
- **D-16:** Do not create an official annotated DWG while any target section is unapproved. Preserve previews and prior valid section approvals during correction, then write one atomic new DWG copy only after all target sections and the final range gate are approved. No partial official DWG and no one-file-per-section output.

### Claude's Discretion
- Exact CLI subcommand names, result/profile filenames, JSON schema details, stable ID syntax, and output-copy naming, provided all decisions and provenance above are explicit and replayable.
- The smallest preview implementation (for example JSON plus a generated DXF/GeoJSON/PNG view) that presents every element required by D-14 and can be hashed for approval.
- CAD layer names, hatch patterns, colors, text height, and label placement rules, provided they are configurable host-output details and every component remains traceable.
- Exact workbook column-mapping syntax for BVTC, prior nền lots, current nền lot, `Tổng NT`, `Còn lại`, and lề exclusion. Mapping must stay explicit and fail closed on missing or ambiguous columns.
- Exact profile representation of K98 upper depth versus K98 lift count. Research must first establish which interpretation the golden sample actually encodes; do not treat the current `8.5` / `~1.275` hints as locked values.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.

</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| QTY-04 | User can obtain this-period remaining quantities versus BVTC and prior lots for nền only, without mixing shoulder (lề) into nền K95 | Column semantics of `Chi tiet KL DAP NEN theo MC.xlsx` reverse-engineered: D=BVTC, E/F=prior nền lots, G=current-lot nền, H=lề (excluded), M=Σ prior nền, P=nền-only Còn lại. Clean three-value reconstruction (`remaining_before_current`, `current_lot`, `remaining_after_current`) computed in core; workbook K/`Còn lại` mixes lề so reconciliation mismatches are expected and gated (D-01). Reuse `tabular.py` SeriesMapping + `calc.py compute_aea`. |
| LAY-01 | User can generate K95/K98 lift boundaries from sample-derived, configurable thickness and lateral extent — not from the K-label string or invented TCVN folklore | Golden `Tong hop` reverse-engineered: K98 = 2 lifts × 0.15 m (area 1.275 per side) @ 8.5 m half-width; K95 = 0.25 m lifts cut downward; lift count variable with depth. Configurable defaults plus per-section override (D-07, D-08). Lift generation = horizontal cuts of the confirmed fill envelope via shapely. |
| LAY-02 | User can preview hatch and labels, then write a new annotated DWG copy only after approval; the source DWG stays unchanged | Reuse phase 3 `assert_writable()`, append-only hash-bound approval ledger (`token_valid`/`summary_hash`), component retention and exceptions (D-12, D-13). Preview = JSON parameter table + DXF/GeoJSON overlay (D-14). DWG commit is one atomic copy via AutoCAD MCP after all section approvals + final range gate (D-16); source never written (ING-01). |

</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Nền remaining reconciliation (QTY-04) | API / Backend (`kcs_core`) | — | Pure Python. Compute BVTC − Σ prior nền, three-value reconstruction, reconciliation checkpoint. Feeds existing `compute_aea`. |
| Lift geometry generation (LAY-01) | API / Backend (`kcs_core`) | — | shapely polygon clipping of the confirmed fill envelope into K95/K98 horizontal lifts. Plain, testable, no CAD host. |
| Preview model + parameter table (LAY-02, D-14) | API / Backend (`kcs_core`) | AutoCAD MCP / Antigravity (visual overlay) | Core emits JSON (parameters) + DXF/GeoJSON (overlay geometry) that can be hashed for approval. The visual hatch/label overlay is rendered by the AutoCAD host. |
| DWG annotated-copy commit (LAY-02, D-16) | AutoCAD MCP (host) | `kcs_core` (approved geometry instructions + `assert_writable()`) | Core produces geometry instructions and the write gate; the host writes one atomic new DWG copy. Source DWG stays readonly. |
| Workbook column mapping (QTY-04) | API / Backend (`kcs_core` + openpyxl read) | — | Reuse `tabular.py` SeriesMapping semantics; business-role validation for nền/lề. |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| shapely | **2.1.2** (`==2.1.2`, pinned) | Lift-band polygon clipping: envelope `.intersection`, `.difference`, `offset_curve` for boundary offsets; `make_valid`/`is_valid` gate | 2D section polygons, not GIS/3D. Pin exact (GEOS in-wheel; `offset_curve` orientation changed at GEOS 3.11). CLAUDE.md-required. |
| ezdxf | **1.4.4** (`>=1.4.4,<2`) | Emit preview DXF (overlay) and approved geometry instructions the host DWG copy consumes | DXF-native; core never opens DWG (ING-03 host/core split). |
| openpyxl | **3.1.5** (`>=3.1.5,<4`) | Read-only workbook ingest for QTY-04 mapped columns; `data_only` cached values | Already the ingest path (`tabular.py`). Never `save()` a `.xlsm` / `.xlsx` (VBA/OLE destruction). |
| decimal `Decimal` | stdlib | All lift thickness/width, station spacing, and remaining-quantity arithmetic | Never float equality or `round()`; workbook already shows `438.18999999999994` residue. Golden profile 2 dp ROUND_HALF_UP at report cells only. |
| pytest | 9.x (`>=8,<10`) | Unit + golden tests against extracted Tong hop / reconciled-row fixtures | Committed JSON comparison (exact post-round strings), not numpy isclose. |
| pydantic | 2.13 (`>=2.13,<3`) | Optional result/config models; `Decimal` as string | JSON-mode Decimal-as-string keeps diffable golden fixtures. Reuse only if it earns its place over the existing dataclass pattern. |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `kcs_core.result` writers | in-repo | UTF-8 JSON writers, append-only `approvals.json` ledger, `write_*` under run tree | Reuse/extend for reconcile, lift-profile snapshot, preview, and commit records. |
| `kcs_core.profile` | in-repo | `summary_hash()`/`token_valid()` hash-bound approval pattern | Every lift-profile snapshot, per-section preview approval, and invalidation after override (D-08). Reuse — do not build a second approval mechanism. |
| `kcs_core.area` | in-repo | `StationArea`, `compute_areas`, `assert_writable()` | QTY-04 current-lot operands come from approved K-region components; DWG commit gate extends `assert_writable()`. |
| `kcs_core.calc.compute_aea` | in-repo | Full-precision interval math over actual station differences | Approved per-station nền quantities feed this one AEA path — no second volume formula. |
| `kcs_core.tabular.SeriesMapping` | in-repo | Explicit same-table station/series mapping | Represent BVTC, each prior nền lot, current-lot corroboration, totals, and lề columns without a new spreadsheet parser. Add business-role validation. |
| Python `shutil.copy2` / `zipfile` | stdlib | Byte-copy and inspect OOXML parts | Source/host immutability discipline; not a fill path in this phase. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| shapely lift-band clipping | Custom polygon slice + offset code | Custom would break on slivers/self-intersection and isn't validatable. shapely is the one geometry engine (CLAUDE.md). |
| Emitting DXF geometry to host | ezdxf `odafc` to spawn ODA converter | ODA is an external-exec security issue; source DWG already read through AutoCAD MCP. Keep host AutoCAD MCP. |
| Auto-assigning K98 count/thickness from K-label string | TCVN 9436 Table 2 / folklore | AF-06: K label is compaction class, not geometry. Sample-derived defaults + user config only. |
| openpyxl to fill/recalc a quantity workbook | Excel COM | This phase does not fill XLSM — only reads workbook evidence. Phase 5 owns Excel COM fill. No change now. |

**Installation:** No new packages. All required libraries are already pinned in `pyproject.toml` and installed in the project `.venv` (verified this session: openpyxl 3.1.5, shapely 2.1.2, ezdxf 1.4.4).

**Version verification:** Confirmed present in `.venv/Scripts/python.exe`: openpyxl 3.1.5, shapely 2.1.2, ezdxf 1.4.4 (queried this session). Python interpreter 3.12.10. No package added in this phase, so no registry legitimacy gate for new deps applies.

## Package Legitimacy Audit

> Phase 4 installs **no new external packages** — it reuses the already-approved, already-pinned stack from `.claude/CLAUDE.md` and `pyproject.toml` (ezdxf 1.4.4, shapely 2.1.2, openpyxl 3.1.5). All three are present in the venv and were approved in earlier phases. No `[SLOP]` or `[SUS]` packages are recommended. If the planner adds *any* new dependency (e.g., a plotting/PNG library for the preview overlay, or a validation library), it must be gated behind a `checkpoint:human-verify` and run the package-legitimacy seam first.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none
**New-package additions:** none recommended — the core should emit DXF/GeoJSON/JSON that the AutoCAD host renders, not pull in a PNG charting library.

*Packages carried from earlier phases are not re-flagged `[ASSUMED]`; their versions were verified (2026-08-27 CLAUDE.md, HIGH) and cross-confirmed present in the venv this session.*

## Architecture Patterns

### System Architecture Diagram

```
                       ┌─────────────────────────────────────────────┐
                       │           kcs_core (pure Python)             │
                       │                                             │
 run_dir (Phase 1-3)   │  QTY-04 reconcile                           │
  ├ run.json (sources) │   BVTC(D) − Σ prior nền (E,F)  = remaining_before
  ├ summaries/*.json   │   approved current k_region IDs  → current_lot
  ├ areas.json         │   remaining_after = before − current
  ├ approvals.json     │        │ mismatch vs workbook K/P → CP (pause)
  ├ tabular.json       │        ▼
                       │  (feed reconciled nền series → compute_aea)
                       │
                       │  LAY-01 lift generation
                       │   upper reference (user conf, D-05)
                       │   centerline (user conf, D-09)
                       │   fill envelope (confirmed roles; D-11)
                       │   profile: K98 count×0.15@8.5, K95 0.25
                       │   → horizontal lift bands (shapely clip)
                       │   → components, partial bottom lift, achieved widths
                       │        │
                       │        ▼
                       │  LAY-02 preview (D-14)
                       │   preview.json (param table) + preview.dxf/geojson
                       │   hash-bound per-section approval (D-13)
                       │   final range approval
                       │        ▼
                       │  write gate: assert_writable() + range token(D-16)
                       └───────────────┬─────────────────────────────┘
                                       │ approved geometry instructions
                                       ▼
                        AutoCAD MCP (host) — one NEW .dwg copy, source untouched
```

Data flows: workbook/geometry evidence → reconcile/lift geometry → preview → per-section approval → range approval → single atomic DWG copy. Every generated component carries a stable ID that links preview, result JSON, and the DWG entity (D-15).

### Recommended Project Structure
```
src/kcs_core/
├── reconcile.py        # NEW: nền-only remaining reconciliation (QTY-04, D-01..D-04)
├── lift.py             # NEW: K95/K98 lift-band geometry generation (LAY-01, D-05..D-12)
├── preview.py          # NEW: preview model + param table + hash (LAY-02, D-13..D-15) [may fold into lift/result]
├── profile.py          # reuse: summary_hash/token_valid, approvals ledger
├── area.py             # reuse: StationArea, assert_writable (extend for range gate)
├── calc.py             # reuse: compute_aea for reconciled nền series
├── tabular.py          # reuse: SeriesMapping for column mapping
├── result.py           # extend: writers for reconcile/lift/preview/commit JSON
└── cad.py              # reuse: emit DXF geometry instructions (no DWG open)
src/kcs_cli/main.py     # extend: thin argparse handlers + _resolve_run()
tests/                  # pytest (--import-mode=importlib)
├── test_reconcile.py   # NEW
├── test_lift.py        # NEW
├── fixtures/           # golden Tong-hop rows + envelope section fixtures
└── golden/             # committed expected reconcile/commit JSON
```

### Pattern 1: Lift generation from a fill envelope (LAY-01, D-11/D-12)
**What:** For each confirmed section, take the confirmed fill envelope polygon (the nền region bounded by confirmed design/as-built lines and closures), verify `is_valid`/`make_valid`, then cut horizontal lift bands downward from the confirmed upper reference. K98 = top `count`×`thickness` (default 2×0.15) clipped to the configured half-width; K95 = remaining 0.25 m bands down to the envelope base. Clip each band to the envelope and the lateral half-widths; record actual achieved width per side and shortfall.
**When to use:** Any LAY-01 section preview.
**Example (algorithm, not code):**
```python
from shapely.geometry import Polygon
from shapely import is_valid, make_valid, intersection

envelope = make_valid(load_confirmed_envelope(section))   # nền region
assert is_valid(envelope)                                  # D-16 gate; never silent repair for pay area
top = confirmed_upper_reference(section)                   # D-05, never from layer name
lifts: list[LiftBand] = []
y = top
for i in range(profile.k98_count):                         # default 2
    band = _horizontal_band(envelope, top=y - (i+1)*profile.k98_thickness, top_thickness=profile.k98_thickness)
    clipped = clip_to_extent(band, section.centerline, profile.left_extent, profile.right_extent)  # D-10/D-11
    y = y - profile.k98_thickness
# then K95 0.25 m bands downward; remainder becomes one bottom partial lift (D-06)
```
(Skeleton only — planner/executor implement against the real shapely API; the authoritative geometry contract is D-05..D-12.)

### Pattern 2: Hash-bound per-section preview approval (LAY-02, D-08/D-13)
**What:** Reuse `profile.summary_hash()`/`token_valid()`: a lift preview for a section is a canonical JSON (profile snapshot + reference/centerline/extents/clip config + components + warnings); approving binds a token to its sha256. Any override changes the JSON → hash changes → the prior approval invalidates and the section must be approved again. The final range approval licenses the single DWG write; otherwise `assert_writable()` (extended) refuses.
**When to use:** Every LAY-02 approval gate.

### Anti-Patterns to Avoid
- **Adding a PNG/plotting library for the preview overlay:** The core should emit DXF/GeoJSON + JSON; the AutoCAD host/Antigravity renders the visual overlay. Adding matplotlib/Pillow/chart.js contradicts the deps-light CLAUDE.md stance and duplicates what the host already does.
- **Trusting the workbook's `Còn lại` (K) as truth:** It mixes lề (`K=D−(E+F+G+H)`). Must be corroboration under a checkpoint, never a silent operand (D-01).
- **A single "lateral extent" for both classes:** K98 uses configurable half-width (8.5); K95 width follows the envelope and widens with depth. Do not apply one width everywhere.
- **Redistributing a non-divisible remainder across lifts:** D-06 requires one identified bottom partial lift with its actual thickness shown and approved.
- **Writing any DWG before the range gate:** No partial official DWG, no one-file-per-section (D-16). Only one atomic copy after all target sections + final range approval.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Clipping lift bands to the fill envelope | Custom polygon slicing | shapely `.intersection` / `.difference` / `offset_curve` | Envelope boundaries are arbitrary polylines; hand-clipping silently produces slivers and self-intersections (PITFALLS topo). |
| Boundary offset for lateral extent | Manual perpendicular-offset math | shapely `offset_curve`/buffer with exact GEOS pin | orientation changed at GEOS 3.11; must match the pinned wheel. |
| Approval ledger / preview hash | A second approval mechanism | `profile.summary_hash()`/`token_valid()` + `result.write_approvals()` | One append-only hash-bound pattern across phases; consistent invalidation semantics. |
| Write gating | A new write gate | Extend `area.assert_writable()` with the final range token | Same fail-closed refusal for CAD/Excel; provisional rows never license writes. |
| Workbook column mapping for QTY-04 | A new spreadsheet parser | `tabular.SeriesMapping` + business-role validation (openpyxl read-only) | Explicit, fails closed on missing/ambiguous columns; reuses proven ingest. |
| Hatching/labels in DWG | Custom hatch/annotate geometry | AutoCAD MCP entity/layer/annotation primitives on the copy | Host owns true DWG (SHX/TTF, Vietnamese text, layer/hatch). Core emits instructions. |
| AEA volume for reconciled series | A new volume formula | `calc.compute_aea` | Same `V = L×(A1+A2)/2` golden method, full precision, one numeric path. |

**Key insight:** The geometry and quantity primitives (clipping, validity, AEA, hashing, approvals) already exist and are golden-tested from phases 1–3. Phase 4 is predominantly **new business rules** — the nền/lề reconciliation and the lift-cut profile interpretation — bolted onto proven primitives, not new machinery.

## Common Pitfalls

### Pitfall 1: Mixing lề into nền (QTY-04, D-01 / AF-10)
**What goes wrong:** The current-lot nền total or remaining swallows the shoulder area. The sample's own `Còn lại` (`K`) does exactly this: `K = D − (E+F+G+H)` where `H` is the current-lot lề.
**Why it happens:** The workbook `Đợt 13` column is `I = SUM(G:H)` (nền *and* lề), and `J = E+F+I` inherits `H`. A naive reader takes `K` as nền remaining.
**How to avoid:** Use only nền-only operands: `remaining_before = D−(E+F)`, `current_lot = G` (from selected approved `k_region` per D-03), `remaining_after = remaining_before − current_lot`. Treat the workbook `K`/`P` as reconciliation evidence under a named checkpoint; a mismatch is expected and pauses, not auto-fixed.
**Warning signs:** `remaining_after` (computed) differs from workbook `K` by roughly the lề value; lề column (`H`) appears in any operand.

### Pitfall 2: Treating `1.275` as K98 depth/thickness (LAY-01, D-07)
**What goes wrong:** Planning locks a ~1.275 m K98 depth and draws absurdly deep boundaries.
**Why it happens:** The `Tong hop` `Diện tích` cell is `1.2749999985` which reads like a depth but is a **per-side AREA**.
**How to avoid:** Read thickness from the consecutive-layer tim-elevation delta: K98 layer 2 tim `306.96` minus layer 1 tim `307.11` = `0.15` m. Cross-check `area = width × thickness = 8.5 × 0.15 = 1.275`.
**Warning signs:** Profile depth ≥ 1 m; K98 produces more than 3 lift rows.

### Pitfall 3: Applying one lateral extent to both classes (LAY-01)
**What goes wrong:** K95 lifts get a flat 8.5 m half-width like K98 and mis-slice wide embankment bases.
**Why it happens:** The K95 `Tong hop` widths widen with depth (station 30620: l1 W_L=10.87 → l20 W_L=22.94), tracking the envelope side slopes; K98 is a constant 8.5 capping band.
**How to avoid:** K95 width = where the envelope exists at that band (clip to envelope, D-11); only K98 uses the configured 8.5 default half-width.
**Warning signs:** Generated K95 bands are all identical rectangles of one width.

### Pitfall 4: Inferring centerline/reference from geometry (D-05/D-09)
**What goes wrong:** The tool "helps" by taking the midpoint of design endpoints or a CAD layer name as tim/reference.
**Why it happens:** Faster than a checkpoint; looks reasonable on screen.
**How to avoid:** Pause the section with a named checkpoint when centerline or upper reference is missing or unconfirmed. Never derive from layer name or midpoint.
**Warning signs:** No `centerline_confirmed`/`reference_confirmed` flag recorded; geometry derived without a confirmation id.

### Pitfall 5: Bridging or merging disconnected lift pieces (D-12)
**What goes wrong:** Clipping splits an asymmetric/widening lift into left and right components; the tool merges or bridges the gap to "one polygon" and over-counts, or silently `make_valid`s a sliver into area.
**Why it happens:** Engineers want tidy single polygons.
**How to avoid:** Retain each disconnected piece as a stable component with side, area, provenance; sum only approved components; never bridge an empty gap. Same rule as phase 3 (D-12, GEO-02).
**Warning signs:** A lift's component count is collapsed to 1; a `make_valid`/`buffer(0)` call sits in the lift-slice path.

### Pitfall 6: Rounding lift thickness or station arithmetic (QTY-02 / D-06)
**What goes wrong:** `round(0.15/0.25)` or float division produces 0.15000000000000002 or drift, then lift counts or volumes go off-golden by 0.01 m³.
**Why it happens:** IEEE floats; Python `round` is banker's.
**How to avoid:** Decimal for every lift thickness, width, area, and volume. Round only at report cells with GoldenProfile (2 dp ROUND_HALF_UP).
**Warning signs:** Hardcoded `8.5`, `0.15`, `0.25` as floats in module scope instead of Decimal constants; `==` on float values.

## Code Examples

### Verify shapely envelope validity + clip one lift band
```python
from shapely import is_valid, is_valid_reason, intersection, make_valid
from shapely.geometry import Polygon

# envelope: the confirmed nền region (from approved design/as-built + closures)
if not is_valid(envelope):
    raise ValueError(f"envelope invalid: {is_valid_reason(envelope)}")  # never silent repair (D-16)
envelope = make_valid(envelope)  # ok after user-approved repair path, then re-check

lower = upper_ref - lift_thickness            # Decimal metres; do not round
band = _horizontal_band(envelope, top=upper_ref, bottom=lower)   # envelope ∩ slab
left = intersection(band, side_polygon(envelope.centerline, side="L", extent=left_extent))
```
### Approve a preview bound to its content hash (reuse pattern)
```python
# preview.json is canonical; approve binds a token (D-13)
preview = {"section": "sec-30620", "profile": {...}, "lifts": [...], "warnings": [...]}
token = {"section": "sec-30620", "summary_hash": summary_hash(preview), "approved": True, "reviewer": "human"}
write_approvals(run_dir, token)  # append-only; token_valid() checks hash on write gate
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Read K98 depth/thickness from the `1.275` cell (assumption in CONTEXT clue) | Read K98 thickness from consecutive tim-elevation delta = **0.15 m**; `1.275` is per-side area | This research (2026-09-02) | Locks LAY-01 profile defaults; avoids ~1.2 m wrong boundaries. |
| Assume one `Còn lại` column | Three distinct values (`before`/`current`/`after`), nền-only (D-02) | This phase | Removes ambiguous label; enables overrun handling (D-04). |
| Infer tim/reference from geometry | Mandatory user-confirmed centerline + upper reference (D-05, D-09) | This phase | Guards lateral extent and vertical cut against wrong datum. |
| Write DWG after a single visual pass | Two-level approval (per section + final range) binding DWG write (D-13, D-16) | This phase | One atomic copy; corrections stay local; no partial official DWG. |

**Deprecated/outdated:**
- **Lift thickness from K-label string** (AF-06): K is compaction class, not geometry. Gone.
- **`8.5` as a single symmetric half-width**: independent left/right with clip-to-envelope achieved width (D-10, D-11); 8.5 is the default, not the rule.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | K98 per-lift thickness = 0.15 m, count = 2, half-width 8.5 m, derived from `04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm` Tong hop (station 30087 rows N16=307.11 / N17=306.96; H16=8.5; I16=1.27499…; V=2.55) | Standard Stack / State of the Art | If a different station/file encodes a different lift thickness or count, the sample-derived default misfires. Mitigate: profile defaults are configurable and the sample evidence is reproduced from the source workbook for fixtures. |
| A2 | K95 per-lift thickness = 0.25 m, lift width follows envelope (varies with depth), from `04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` Tong hop (30620 l1 EL=303.24 → l2 EL=302.99, delta 0.25; W_L 10.87 → 22.94 by l20) | Standard Stack / Pitfall 3 | If a different K95 range encodes another thickness (e.g., 0.20), geometry differs. Mitigate: configurable profile + golden fixture from this exact range. |
| A3 | The upper reference is the roadbed/设计 surface top; K98 sits on top and K95 below (D-05 vertical ordering) | LAY-01 | If the sample places K98 differently (e.g., not a contiguous top band), the vertical cut order is wrong. Mitigate: confirm upper reference per section (D-05); the sample K98 (2 top lifts) vs K95 (full-depth below) is consistent with this ordering. |
| A4 | Reconciliation operands map D=BVTC nền, E/F=prior nền lots, G=current-lot nền, H=lề, M=Σ prior nền, P=nền Còn lại in `Chi tiet KL DAP NEN theo MC.xlsx` | QTY-04 | The worksheet repeats a variable column block per station (E/F may be "Đợt 1/Đợt 4" or "Đợt 3/Đợt 4"); column letters drift between stations (F is sometimes an integer "Đợt" label, G/H shift as seen at 30680 where H has fractional lề `1.14`). The mapping must be role-based and fail closed (Claude's Discretion: "explicit and fails closed on missing or ambiguous columns"). |
| A5 | No new third-party package is required for Phase 4 | Package Legitimacy | If the preview must be a raster PNG without AutoCAD/Antigravity present, a plotting lib would be needed; currently out of scope (core emits DXF/GeoJSON/JSON). |

**Table is not empty:** Items A1–A5 require user/planner confirmation before locking profile defaults (`0.15`, `2`, `8.5`, `0.25`) and the workbook mapping into code. The planner should add `checkpoint:human-verify` tasks where these defaults enter the committed profile.

## Open Questions (RESOLVED)

1. **K98 profile representation: total depth vs lift count (D-07).** (RESOLVED)
   - RESOLVED: count×thickness locked at 04-02 checkpoint option-a (`k98_lift_count` 2, `k98_lift_thickness` 0.15; derived K98 total depth 0.30 shown in preview). Option-b total_depth-only is not the locked profile.
   - What we know: sample `Tong hop` has a fixed 3-row-per-station slot (STT lớp 1–3) with real fill in rows 1–2 and negligible/zero row 3 (K98). Consecutive layer tim deltas = 0.15 m. So K98 = **2 lifts × 0.15 m**; the natural profile is `lift_count = 2` + `thickness = 0.15`, with derived total depth 0.30. The "3rd filled" rows (e.g., 30588.93, 30600) carry area ≈ 0.0001–0.0005 — consistent with a **bottom partial lift** (D-06), not a real 3rd full lift.
   - What's unclear: whether the planner models K98 as `count(2) × thickness(0.15)` directly, or `total_depth(0.30)` with partial handling. Both reproduce the sample when defaults hold; they differ only under a user override.
   - Recommendation: model as **`k98_lift_count = 2`, `k98_lift_thickness = 0.15 m`**, `k98_half_width = 8.5 m`, `k95_lift_thickness = 0.25 m`, all Decimal, all configurable, with a bottom partial lift when a section's depth is not divisible. Show derived K98 total depth in the preview.

2. **Which stations/ranges does the golden fixture need to commit?** (RESOLVED)
   - RESOLVED: commit the K98 30087 excerpt (`tonghop_k98_excerpt.json`), the K95 30620 excerpt (`tonghop_k95_excerpt.json`), and the 30700 shortfall envelope (`lift_envelope_asymmetric.dxf`, W 5.45/5.26). Full-range workbooks stay under `templates/`.
   - What we know: the K98 golden range is `Km30+087–Km30+220`; the K95 golden range is `Km30+620–Km30+800`. Both `Tong hop` sheets were inspected.
   - What's unclear: how many stations to lock as fixtures for a trustworthy golden test (the K95 30620 block alone is ~73 rows).
   - Recommendation: commit a small contiguous excerpt per class (e.g., K98 30087–30100, K95 30620–30640) plus one asymmetric/shortfall station (K98 30700: W 5.45/5.26) to exercise D-11 clipping, and one partial-remainder station to exercise D-06.

3. **Preview overlay rendering host.** (RESOLVED)
   - RESOLVED: core emits `preview.json` (parameter table) and `preview.dxf` (overlay); the AutoCAD host/Antigravity renders the visual; the approval hash covers the canonical JSON (D-08, D-14). No raster library.
   - What we know: D-14 requires a visual overlay (hatch + labels) and a parameter table; the core must emit something hashable for approval.
   - What's unclear: whether the visual is rendered by AutoCAD MCP ("preview the hatch then commit"), by a generated DXF the user opens, or by Antigravity from GeoJSON. The core cannot render a raster without a new dependency.
   - Recommendation: core emits `preview.json` (full parameter table + warnings) and a `preview.dxf`/GeoJSON overlay with per-component stable IDs and label text; the AutoCAD host/Antigravity renders the visual. The hash covers the canonical JSON, satisfying D-08/D-14 approval invalidation.

## Environment Availability

> Phase 4 depends on: the already-verified Python venv (present), and the AutoCAD MCP host for the final DWG copy (the established host/core boundary).

| Dependency | Required By | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| Python 3.12 / project `.venv` | Core (reconcile, lift, preview, tests) | ✓ | 3.12.10 | — |
| shapely 2.1.2 | Lift-band clipping | ✓ | 2.1.2 | — |
| ezdxf 1.4.4 | Preview DXF, DWG-commit instructions | ✓ | 1.4.4 | — |
| openpyxl 3.1.5 | Read workbook evidence (QTY-04) | ✓ | 3.1.5 | — |
| pytest 9.x | Test suite | ✓ | (venv dev) | — |
| AutoCAD MCP (host) | Write the approved new DWG copy (LAY-02) | ⚠️ human checkpoint | — | Core emits DXF geometry instructions + `assert_writable()`; DWG commit is Antigravity-orchestrated, not in this automated run |

**Missing dependencies with no fallback:** none for the core computation path.
**Missing dependencies with fallback:** AutoCAD MCP DWG-write is a human-checkpoint, host-orchestrated step (same as phase 3's harvested host check). The core's approved-geometry output is verifiable without it; the actual native DWG copy is written by the host after the human-run approvals.

## Validation Architecture

> `workflow.nyquist_validation` is enabled (true). Included.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`: `pythonpath=["src"]`, `addopts=["--import-mode=importlib"]`, `testpaths=["tests"]`) |
| Quick run command | `uv run pytest tests/test_lift.py -x` and `uv run pytest tests/test_reconcile.py -x` |
| Full suite command | `uv run pytest` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| QTY-04 | nền-only remaining reconstruction: `remaining_before`, `current_lot` (from selected approved k_regions), `remaining_after`; lề excluded from every operand | unit (golden row) | `uv run pytest tests/test_reconcile.py::test_nen_only_remaining -x` | ❌ Wave 0 |
| QTY-04 | reconciliation mismatch against workbook `Còn lại`/`Tổng NT` pauses at a named checkpoint (expected mismatch, D-01) | unit | `uv run pytest tests/test_reconcile.py::test_mismatch_checkpoint -x` | ❌ Wave 0 |
| QTY-04 | negative `remaining_after` preserved signed, overrun magnitude, requires overrun approval, never clamped (D-04) | unit | `uv run pytest tests/test_reconcile.py::test_overrun_negative -x` | ❌ Wave 0 |
| LAY-01 | K98 = 2 lifts × 0.15 @ 8.5 half-width from sample-excerpt fixture | unit (golden DXF/computed polygon) | `uv run pytest tests/test_lift.py::test_k98_lift_geometry -x` | ❌ Wave 0 |
| LAY-01 | K95 = 0.25 m lifts cut downward; bottom partial lift on non-divisible depth, identified w/ actual thickness (D-06) | unit | `uv run pytest tests/test_lift.py::test_partial_bottom_lift -x` | ❌ Wave 0 |
| LAY-01 | clip to envelope, achieved width < target flags shortfall (D-11); disconnected components retained (D-12) | unit | `uv run pytest tests/test_lift.py::test_clip_shortfall_and_components -x` | ❌ Wave 0 |
| LAY-02 | override invalidates prior lift approval via preview hash change (D-08) | unit | `uv run pytest tests/test_lift.py::test_override_invalidates_approval -x` | ❌ Wave 0 |
| LAY-02 | one atomic DWG write refused (assert_writable + range gate) while any target section or the range is unapproved (D-16, MAP-04) | unit + CLI | `uv run pytest tests/test_lift.py::test_write_gate -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_lift.py tests/test_reconcile.py -x`
- **Per wave merge:** `uv run pytest`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_reconcile.py` — nền-only reconstruction, mismatch checkpoint, negative overrun (QTY-04)
- [ ] `tests/test_lift.py` — K98/K95 lift geometry, partial bottom lift, clip shortfall/components, override invalidation, write gate (LAY-01/LAY-02)
- [ ] `tests/fixtures/tonghop_k98_excerpt.json` + `tonghop_k95_excerpt.json` + `lift_envelope.dxf` (symmetric tracer) + `lift_envelope_asymmetric.dxf` (30700, W 5.45/5.26) — sample-derived golden data for LAY-01 (source: the two workbooks inspected this session)
- [ ] `tests/fixtures/reconcile_nen_row.json` — golden per-station nền reconciliation row (from `Chi tiet KL DAP NEN theo MC.xlsx`)
- [ ] Reuse existing `tests/fixtures/` and `tests/conftest.py` shared helpers; add fixtures-only additions, no new framework install.

## Security Domain

> `workflow.security_enforcement` is enabled (true), ASVS level 1.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local single-user CLI/host tool; no accounts (out of scope). |
| V3 Session Management | no | No sessions; approvals are file-bound tokens. |
| V4 Access Control | no | Single workstation; write targets are gated by `assert_writable()` + range approval tokens. |
| V5 Input Validation | yes | `Decimal` parsing of workbook cells and station strings; explicit column mapping that fails closed on missing/ambiguous columns (Claude's Discretion). Never let blank/invalid map to zero or an approved total. |
| V6 Cryptography | no | No secrets; source integrity via existing `sha256` hash guard is retained (verify_sources before any read). |

### Known Threat Patterns for {kcs_core + AutoCAD MCP}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Overwriting the source DWG during commit | Tampering / Integrity | LAY-02/ING-01: the final annotated DWG is always a new path; `require_working_dxf`/hash-guard; source read-only; `assert_writable()` refuses writes on any incomplete approval. |
| Path traversal in the output new-DWG name | Tampering | Output resolved under the run tree; reject non-run-root targets (mirrors `require_working_dxf`). |
| Silent `make_valid`/gap-bridge turning invalid geometry into pay area | Tampering / Financial | D-16: `is_valid` gate; invalid components stay named exceptions; disconnected components retained and never bridged (D-12). |
| Mixing lề into nền as a "silent close-enough" total | Spoofing / Financial | D-01: nền-only operands; workbook mismatch pauses at a checkpoint, never auto-fixed. |
| Trusting a stale preview hash after an override | Tampering | D-08: any override changes the canonical JSON → hash → prior token invalidates via `token_valid`. |

## Sources

### Primary (HIGH confidence)
- **Direct workbook inspection this session (via openpyxl in project venv):**
  - `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/Chi tiet KL DAP NEN theo MC.xlsx` — QTY-04 column semantics (D=BVTC, E/F=prior nền lots, G=current-lot nền, H=lề, I=SUM(G:H), J=E+F+I, K=D−J mixes lề, M=Σ prior nền, P=D−M−O nền). Stations 30620/30640/30660/30680/30700/30720/30740/30760/30763.93/30780.
  - `templates/.../01 Ho so KCS/03 Dap K98/04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm` — Tong hop: K98 = 2 lifts @ 8.5 half-width, per-side area 1.275 ≈ width×0.15, tim delta N16=307.11→N17=306.96=0.15 m. Full station scan 30087–32000 with width variance confirming D-11.
  - `templates/.../01 Ho so KCS/02 Dap nen K95/04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` — Tong hop: K95 lift thickness 0.25 m (l1 EL 303.24 → l2 302.99), width widens with depth (11 → 23 m), variable fill count in a 73-row slot. The `2` sheet is a leftover from a different project (Mai Sơn—Quốc Lộ 45), confirming the leftover-template pitfall.
- `.planning/phases/04-remaining-quantities-and-lift-cut/04-CONTEXT.md` — locked decisions D-01..D-16 and Claude's Discretion.
- `.claude/CLAUDE.md` — authoritative stack and host/core split (shapely 2.1.2 exact, ezdxf, openpyxl, Decimal, approval-gating).

### Secondary (MEDIUM confidence)
- `.planning/research/FEATURES.md` — TS-14 (remaining vs BVTC/prior, nền only), TS-15 (configurable lift cut), TS-16 (preview then DWG copy), CP-06/CP-07; anti-feature AF-10 (mix lề → never).
- `.planning/research/PITFALLS.md` — Units, line semantics, topology, partial ranges, area sign/left-right, K95/K98-rule-from-sample (Pitfall 10: "K98 golden uses layers 2 and 1", "Muc luc numbers layers", no invented TCVN), cumulative-vs-current (Pitfall 9).
- `.planning/research/ARCHITECTURE.md` — `LayerGeom` provenance and `Tong hop` clues, preview-before-host-write (older research; `.claude/CLAUDE.md` wins on conflict).
- `.planning/phases/01-immutable-kcs-run/01-CONTEXT.md`, `02-golden-aea-quantities/02-CONTEXT.md`, `03-confirmed-dwg-geometry/03-CONTEXT.md` — run directory/hash guard, full-precision Decimal + AEA + rounding, K-region IDs/component retention/approval-gating inherited by Phase 4.
- `.planning/REQUIREMENTS.md` — QTY-04, LAY-01, LAY-02 traceability.

### Tertiary (LOW confidence)
- None used as authority. The K98/K95 thickness/count values are **not** from TCVN or folklore — they are directly measured from the golden `Tong hop` workbooks this session (HIGH). No assumption about Vietnamese regulatory lift geometry is introduced.

## Metadata

**Confidence breakdown:**
- Standard stack: **HIGH** — no new packages; reuses pinned, venv-verified shapely/ezdxf/openpyxl/Decimal/pytest from CLAUDE.md. Stack is locked.
- Architecture: **HIGH** — host/core split, approval-gating, and component retention are established phase 1–3 patterns. Lift/reconcile logic is new business rules on proven primitives.
- Pitfalls: **HIGH** — the two decisive findings (K mixes lề; K98 thickness is 0.15 from tim delta, 1.275 is area) are directly measured from the golden workbooks. A1–A5 in the Assumptions Log are the only open items needing user confirmation before locking.

**Research date:** 2026-09-02
**Valid until:** ~2026-09-16 (7 days) — fast-moving because profile defaults are derived from the sample; re-confirm the `0.15/2/8.5/0.25` values against the same workbooks if more than a week passes or the sample set changes.
