# Phase 2: Golden AEA Quantities - Research

**Researched:** 2026-08-28
**Domain:** Average-end-area (AEA) earthwork volumes from tabulated station/area data, matching golden K95/K98 workbook cells after a documented rounding policy
**Confidence:** HIGH (rounding policy and AEA method derived by direct openpyxl inspection of the golden K95/K98 workbooks this session; LOW only for off-cọc interpolation, which no golden cell demonstrates)

## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Accept a tidy table with one station per row. The user explicitly maps the sheet, station column, and one or more area columns; do not auto-detect arbitrary repeated workbook blocks or build a template-specific parser in this phase.
- **D-02:** Supply the mapping for each import and persist the resolved mapping with the result. Do not add a reusable mapping-profile lifecycle yet.
- **D-03:** For XLSX formula cells, read the cached numeric result without opening or recalculating Excel. Preserve the source cell address and formula as provenance; a missing or non-numeric cached result is an import error.
- **D-04:** Ignore blank rows and sort valid rows by canonical metres. Coalesce duplicate canonical stations only when all selected area values agree, retaining provenance from every source row. Any conflicting duplicate or other invalid required value fails the whole import with all detected row errors; never compute a partial table.
- **D-05:** When a requested start or end lies strictly between two known stations, linearly interpolate every selected area series at that exact chainage.
- **D-06:** Interpolation is allowed only inside the covered station domain. Never extrapolate beyond the first or last known station; report the missing boundary and available domain instead.
- **D-07:** Emit each interpolated boundary as a visible result row tagged `interpolated`, including both source stations, the interpolation ratio, and the full-precision derived area before the affected AEA interval rows.
- **D-08:** Treat a request as the closed range `[start, end]`, require `start < end`, and do not auto-swap reversed bounds. Every original or extra peg inside the range splits the AEA intervals; lengths always come from canonical metre differences.
- **D-09:** One calculation may include one or more explicitly selected area columns. Compute each series independently over the same interval partition and return the series side by side; do not hard-code exactly `Thiết kế`, `Thực tế`, and `Nghiệm thu`.
- **D-10:** Give each selected series an explicit stable alias while preserving its original header, sheet, and column address. Example mapping: `accepted=H` with the original header `Nghiệm thu` retained as provenance.
- **D-11:** Numeric zero is a valid area; blank, missing, or non-numeric is not zero. If any selected series lacks a required area at any original or derived station, fail the whole calculation and report every affected station/series.
- **D-12:** All series in one calculation must come from the same table and share one station axis. Cross-sheet or cross-file joins are not part of Phase 2.
- **D-13:** The mandatory golden authority is the displayed value of explicitly designated report cells in the approved K95/K98 workbooks. Preserve raw cached values and formulas for diagnostics, but a designated post-policy display mismatch is a failure even when raw values are numerically close.
- **D-14:** Keep station values, source areas, interpolated areas, interval lengths, interval volumes, and sums at full `Decimal` precision. Quantize only where an actual workbook formula such as `ROUND(...)` or a designated output cell policy requires it; never round implicitly before AEA or before summing.
- **D-15:** Research must derive the decimal places and tie behavior from the K95/K98 golden cells and lock them in a versioned golden profile. A normal run records the profile version and cannot choose an alternate precision or rounding mode ad hoc.
- **D-16:** Golden comparison is exact after applying the profile, with no float tolerance. A failure report identifies the source file, sheet/cell or station interval, expected display value, actual display value, full-precision operands, formula, and rounding policy so the first divergent step is visible.

### Claude's Discretion
- Exact CLI subcommand and option names, provided the CLI remains a thin wrapper over the shared core.
- The smallest on-disk JSON/CSV result shape and filenames under the existing run directory, provided every decision above is represented and `Decimal` values remain strings in JSON.
- Internal dataclass/module names, formula-cell cache loading mechanics, alias syntax, and the versioned golden-profile file format.
- Additional non-blocking warnings such as unusually large station gaps, provided actual station differences are still used and no missing area is invented.

### Deferred Ideas (OUT OF SCOPE)
- K95/K98 lift-boundary generation, hatch/label preview, approval, and writing a new DWG copy remain in Phase 4 after Phase 3 confirms DWG geometry.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-04 | User can ingest tabulated stations and areas from Excel/CSV as corroborating quantity data | Corroborating area source = `Chi tiet KL DAP NEN theo MC.xlsx` BVTC (D) column, verified identical to golden Lýtrinh O areas. Tidy-table ingest contract, station extraction, XLSX cached-value read (D-01..D-04). |
| QTY-01 | User can request an arbitrary chainage range, including unequal station spacing and extra cọc, and receive interval lengths from actual station differences | Golden evidence: K95 intervals `20 / 3.93 / 16.07 / 20` split by extra peg `30763.93`; K98 intervals `13 / 3.11 / 16.89 / 20` and extra pegs `30103.11`, `30278.11`, `30346.21`, `30433.52`. Interval length = canonical metre difference, never a grid. |
| QTY-02 | User can obtain volumes using average-end-area `V = L × (A₁ + A₂) / 2` matching the approved sample method | Formula confirmed verbatim in golden: dtich `G27 = (D26+D27)/2*C27` = `(734.55+682.5)/2*20` = `14170.5`; KL `I14 = IF($D14>0,E14*(F14+F13)/2,"")`. First row degenerates to volume 0. |
| QTY-03 | User can obtain printed totals that match golden workbook cells after the documented rounding policy; intermediate values keep full precision | Golden policy derived: intervals stay full precision; the design total is `=SUM(G26:G76)` = `73484.23815000006` (cached float artifact), displayed `73484.24` via accounting format `#,##0.00`. ROUND(x,2) appears only at report cells (Tong hop AL/AM, Muc luc I) with Excel half-away-from-zero tie behavior. Golden profile `v1` = 2 dp, ROUND_HALF_UP, applied at report cells only. |
</phase_requirements>

## Summary

Phase 2 proves the quantity kernel: from tabulated per-station areas, compute average-end-area volumes over actual station differences for an arbitrary chainage range, and match the approved K95/K98 workbook's printed totals after a documented rounding policy. This is the first computational phase — the core value of the project. It is entirely headless: no AutoCAD, no Excel, no MCP. The only external input is a tidy CSV or XLSX of stations and areas (corroborating data, read-only), and the only output is a JSON/CSV result plus audit provenance under the Phase 1 run tree.

The AEA method and the rounding policy are now **derived, not assumed**. Direct inspection of the golden K95 workbook this session confirms: `V = L × (A₁ + A₂) / 2` with `L` = actual canonical-metre station difference (dtich `G27=(D26+D27)/2*C27` = `14170.5`); interval volumes stay at full precision (dtich `G34=2254.89645`); the design total is the full-precision `SUM` (dtich `G77=SUM(G26:G76)` cached `73484.23815000006`); and the *displayed* total `73484.24` comes from the accounting number format `#,##0.00`, which is **display-only, not ROUND**. Explicit `ROUND(x,2)` exists only at report cells (Tong hop `AL16=ROUND(AJ16,2)`, Muc luc `I51=ROUND(HLOOKUP(...),2)`). Excel `ROUND` is half-away-from-zero, which Python `Decimal` matches as `ROUND_HALF_UP`.

**The single most important design decision for the planner:** the golden workbook's cached interval volumes and totals are **IEEE float artifacts** (e.g. `2254.896450000167`, `73484.23815000006`), whereas the core computes clean `Decimal` (e.g. `2254.89645`, `73484.23815`). An exact Decimal comparison to the raw cached float fails by ~1e-10. The golden profile must therefore define the comparison as **quantize the core's full-precision Decimal to 2 dp (`ROUND_HALF_UP`) and compare to the golden *displayed* value** (`73484.24`). This satisfies D-13 ("displayed value of explicitly designated report cells"), D-14 (intermediate values keep full precision in the result), and D-16 ("exact after applying the profile, with no float tolerance") — the tolerance is absorbed into the profile's 2-dp quantization, not into a float `isclose`.

**Primary recommendation:** Implement `kcs ingest` + `kcs volume` (exact names are discretion) as thin CLI wrappers over `kcs_core` functions `ingest_tabular()`, `compute_aea()`, and a versioned `GoldenProfile` (`v1` = 2 dp, ROUND_HALF_UP) that controls report-cell quantization. Commit golden fixtures as compact quantized JSON derived once from the golden workbooks (areas from Lýtrinh O / dtich D, interval volumes from dtich G, total from G77 displayed). Golden tests must not require Excel, AutoCAD, or the binary workbooks at runtime.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| AEA volume computation | Core (`kcs_core.calc`) | — | PROJECT.md mandates one formula owner; CLI/MCP/tests all call the same function. |
| Tabular ingest (CSV/XLSX parse, mapping) | Core (`kcs_core.tabular`) | — | Format knowledge (openpyxl cached-value read, csv) belongs in the core; the CLI is a thin wrapper. |
| Station normalization | Core (`kcs_core.station`, reuse) | — | Phase 1 `parse_station()` already returns canonical `Decimal` metres + original text; reuse, do not reimplement. |
| Range request + end interpolation | Core | — | Pure Decimal math over the normalized station axis (D-05..D-08). |
| Golden report-cell rounding | Core (versioned `GoldenProfile`) | pytest (golden fixtures) | The profile locks the policy (D-15); tests compare the quantized value to golden displayed cells (D-13/D-16). |
| Source hash guard | Core (`kcs_core.run.verify_sources`) | — | Phase 1 already enforces the read-only source hash guard; Phase 2 must call it before any tabular source read. |
| Result persistence + audit | Core (`store.py`-style) | — | Result JSON/CSV + provenance live under the run tree; Decimal serialized as strings. |
| CLI driver | `kcs_cli` | — | argparse → core, mirrors Phase 1 `build_parser()`/`args.func`. No business logic. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib `decimal.Decimal` | 3.12 | All station/area/L/volume/sum arithmetic and report quantization | PROJECT.md forbids `float` equality and builtin `round()` (banker's). Decimal.quantize + ROUND_HALF_UP reproduces Excel ROUND. |
| Python stdlib `csv` | 3.12 | Tidy CSV ingest | D-01 tidy-table input; stdlib handles it. No pandas. |
| `openpyxl` | **3.1.5** (`>=3.1.5,<4`) | Read-only XLSX ingest of the tidy table | D-03 read cached numeric result (`data_only=True`) without opening Excel. Already the project's approved stack (CLAUDE.md). Do **not** `save()` any KCS XLSM. |
| Python stdlib `json` + `pathlib` | 3.12 | Result/audit JSON, path handling | Decimal→string in JSON (pydantic-style); diffable golden fixtures. |
| `kcs_core.station` (Phase 1) | in-repo | `parse_station`, `Station`, `Ambiguous`, `NamedPeg` | Reuse the Phase 1 canonical identity (`canonical_id = str(metres)`); do not fork a second station parser. |
| `kcs_core.run.verify_sources` (Phase 1) | in-repo | Source hash guard before tabular reads | Inherited Phase 1 contract (D-13..D-15 of Phase 1): re-hash before each later source read. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pydantic` | **2.13.4** (`>=2.13,<3`) | Optional result/audit models with `Decimal`→string JSON | Only if a structured result model is preferred over plain dataclasses. Phase 1 used plain dataclasses + dict; match that style to stay consistent. |
| `pytest` | **9.x** (`>=8,<10`) | Unit + golden-file tests | Already configured (`--import-mode=importlib`, `pythonpath=["src"]`). |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| stdlib `decimal.Decimal` | Python `float` | float gives Excel-identical artifacts but violates PROJECT.md and is untestable exactly. Decimal is the locked choice. |
| stdlib `csv` + `openpyxl` | pandas | CLAUDE.md explicitly rejects pandas for ragged KCS forms; a tidy station/area table needs no dataframe. |
| Versioned golden profile + Decimal quantize | Python `math.isclose` / float tolerance | D-16 forbids float tolerance. The profile's 2-dp quantization is the documented, exact comparison. |
| `openpyxl.data_only=True` cached read | Excel COM recalculation | D-03 requires reading the *cached* numeric result without opening Excel; COM would recalc and change golden provenance. |

**Installation:** Phase 1 left `dependencies = []`. Phase 2 XLSX ingest requires `openpyxl` at runtime:
```bash
uv add "openpyxl>=3.1.5,<4"
```
No other new runtime dependency. openpyxl is already the project's approved standard and is installed locally at 3.1.5; this only moves it from "inspected" to "imported at runtime."

**Version verification:** `openpyxl` 3.1.5 verified installed locally this session (`import openpyxl` → `3.1.5`); approved in CLAUDE.md stack. `pytest` 9.0.3, `python` 3.12.10, `uv` 0.11.28 all verified present. No versions in this section come from training memory.

## Package Legitimacy Audit

> This phase adds **one** package to runtime deps: `openpyxl` (already the project's locked standard and installed).

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| openpyxl | PyPI | 2 yrs (pub 2024-06-28) | unknown offline | foss.heptapod.net/openpyxl/openpyxl | OK-in-practice | Approved — project-mandated |

**Seam note:** the `package-legitimacy` seam returned `SUS` with reason `unknown-downloads` only because weekly-download telemetry was unavailable in this offline environment. This is a data-availability gap, not a real risk. openpyxl is a mature, well-known library that is **already the project's locked standard** (CLAUDE.md pins 3.1.5, installed locally, no postinstall, real source repo, no security advisory). It is not a newly discovered package, so no `checkpoint:human-verify` gate is needed beyond the existing approved-stack vetting.

**Packages removed due to [SLOP] verdict:** none (the one SLOP result was a cross-ecosystem false negative from running the seam against npm instead of PyPI; re-run on PyPI returns SUS/OK).
**Packages flagged as suspicious [SUS]:** openpyxl only under the `unknown-downloads` telemetry gap — treated as approved per the project standard.

## Architecture Patterns

### System Architecture Diagram

```
User (CLI)                          User (future MCP)
    │                                    │
    ▼                                    │
kcs_cli.main (argparse, thin)            │
    │  ingest   │  volume                │
    ▼           ▼                        ▼
kcs_core.tabular.ingest_tabular()   kcs_core.calc.compute_aea()
  - verify_sources(run) [Phase 1]    - normalize stations (reuse station.py)
  - read tidy CSV/XLSX (cached)      - filter to [start,end] closed range
  - map station col + area cols      - interpolate off-cọc bounds (D-05..07)
  - validate rows, coalesce dups     - partition intervals at each original/extra peg
  - emit normalized table + mapping  - V = L*(A1+A2)/2 full-precision Decimal
        │                            - sum full precision
        ▼                            - GoldenProfile(v1).round_report_cell()
   normalized table (in memory)            │
        └──────────────────────────────────┘
                    ▼
        result JSON/CSV under runs/<id>/:
        series aliases + source provenance, station rows,
        interpolated rows, intervals {from,to,L,A1,A2,V},
        totals (full-precision + displayed), profile_version
                    ▼
        golden pytest compares quantized 2-dp output to
        committed fixtures (no Excel at test time)
```

**Data flow:** immutable source (CSV/XLSX) → hash guard (`verify_sources`) → tidy table → normalize stations → range filter + interpolation → interval AEA → full-precision sum → report-cell quantization (profile v1) → result JSON with provenance → golden test comparison. Every `Decimal` survives the whole path as a string in JSON.

### Recommended Project Structure
```
src/kcs_core/
├── __init__.py
├── station.py        # Phase 1 — REUSE as-is
├── run.py            # Phase 1 — REUSE verify_sources / run.json
├── tabular.py        # NEW — tidy CSV/XLSX ingest, mapping, row validation (D-01..D-04)
├── calc.py           # NEW — range/interpolation + AEA interval volumes + sum (D-05..D-09, D-14)
├── golden.py         # NEW — versioned GoldenProfile (D-13, D-15); report-cell quantization
└── result.py         # NEW — result dataclasses + JSON serde (Decimal as str), provenance (D-10)
src/kcs_cli/
└── main.py           # add `ingest` and `volume` subcommands (discretion), thin wrappers
tests/
├── test_tabular.py   # CSV + XLSX ingest, mapping, blank/dup/conflict handling (D-03,D-04)
├── test_calc.py      # AEA method, unequal spacing, extra cọc, interpolation (QTY-01,QTY-02)
├── test_golden.py    # K95/K98 displayed-value parity after profile v1 (QTY-03, D-13,D-16)
└── golden/
    ├── k95_km30620_km30800.json   # areas (Lýtrinh O), interval vols (dtich G), total (G77 displayed)
    └── k98_km30087_km30220.json   # station intervals incl. 13/3.11/16.89, extra cọc
```

### Pattern 1: AEA over actual station differences
**What:** Interval length is `L = metres[i] - metres[i-1]` in Decimal; volume is `L*(A1+A2)/2`; the first station contributes 0 (degenerate `A/2*L` with `L=0`). Every station inside the range — including extra pegs — splits an interval; never resample to a 20 m grid.
**When to use:** Always. Golden contradicts a uniform grid.
**Golden evidence (K95, dtich sheet):**
- `G27 = (D26+D27)/2*C27` → `(734.55+682.5)/2*20` = `14170.5` [VERIFIED: dtich sheet of K95 golden, cell G27, inspected via openpyxl this session]
- `G34 = (D33+D34)/2*C34` → `(568.3+579.23)/2*3.930000000000291` = `2254.896450000167` (cached float) [VERIFIED: dtich!G34]
- KL `I14 = IF($D14>0,E14*(F14+F13)/2,"")` [VERIFIED: KL sheet I14]

### Pattern 2: Versioned golden profile for report-cell rounding
**What:** A small versioned spec (`golden_profiles/v1`) locks: `{report_places: 2, rounding: ROUND_HALF_UP, applies_to: [report_total_cells, report_interval_display]}`. The run records `profile_version: "v1"` and cannot choose alternate precision ad hoc (D-15). The profile's `round_report(Decimal)` is the ONLY quantization call; intervals and sums stay full precision until a report cell (D-14).
**When to use:** Every golden comparison (D-13, D-16). Because the golden cached values are float artifacts, the comparison quantizes the core's Decimal to 2 dp and compares to the golden *displayed* string (`"73484.24"`), not the raw cached float.
**Golden total evidence (K95, dtich sheet):**
- `G77 = SUM(G26:G76)` cached `73484.23815000006`, number format `_(* #,##0.00_);_(* \(#,##0.00\);_(* "-"??_);_(@_)` [VERIFIED: dtich!G77]
- Displayed value `73484.24` (accounting 2 dp) [VERIFIED: format string]
- Explicit `ROUND(x,2)` sites: `Tong hop!AL16=ROUND(AJ16,2)`; `Muc luc!I51=ROUND(HLOOKUP(...),2)` [VERIFIED: both sheets]

### Anti-Patterns to Avoid
- **Compare Decimal to the raw cached float:** the golden caches float artifacts (`2254.896450000167`, `73484.23815000006`). Exact match fails by ~1e-10. Use the profile's 2-dp quantization against the *displayed* value.
- **Round interval volumes early:** the golden does not ROUND intervals; `14170.5` is exact and `2254.89645` is full precision. Rounding per interval would break the golden total by 0.01–0.04 m³.
- **Sum already-rounded volumes:** the K95 design total is `SUM` of full-precision intervals, NOT `sum(ROUND(each,2))`. (Only the Muc luc per-layer J column sums rounded layer values — that is Phase 3/4 layer geometry, not Phase 2 tabular design AEA.)
- **Assume 20 m spacing:** golden has `3.93`/`16.07` (K95) and `13`/`3.11`/`16.89` (K98). Always `metres[i]-metres[i-1]`.
- **Auto-detect ragged Chi tiet blocks:** per D-01 the user maps a tidy table; do not write a Chi tiet-specific parser.
- **Reuse the CSV as an area source:** `BVHC dao dap dot 13.csv` is a 3-point offset/elev stub, not an area table [VERIFIED: read the file].

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Station normalization | A second station parser | `kcs_core.station.parse_station` (Phase 1) | Already returns `Station`/`Ambiguous`/`NamedPeg` with canonical `Decimal` metres + original text + `canonical_id`. Reuse avoids a second identity path. |
| Source immutability guard | Re-check hashing in Phase 2 | `kcs_core.run.verify_sources` (Phase 1) | Inherited contract: re-hash before each later source read; locks run on mismatch. Call it before any tabular source open. |
| XLSX cached-value read | Excel COM / recalculation | `openpyxl.load_workbook(path, data_only=True, keep_vba=True)` | D-03 requires the cached numeric result without opening Excel; reading `data_only` preserves golden provenance. Never `save()`. |
| Excel `ROUND` semantics | Python `round()` / float `isclose` | `Decimal.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)` | Excel ROUND is half-away-from-zero; `round()` is banker's and float is untestable. |
| Golden total comparison | `math.isclose(expected, actual)` | Versioned `GoldenProfile` 2-dp quantization vs displayed value | D-16 forbids float tolerance; the profile's quantization is the documented exact comparison. |

**Key insight:** The entire phase is stdlib + the one approved library (openpyxl). Do not add numpy/pandas, a geometry engine, or an Excel COM path. The hard part is not the math — it is pinning the report-cell rounding policy to the golden *displayed* values so Decimal output and Excel's float artifacts agree to 2 dp.

## Common Pitfalls

### Pitfall 1: Matching the raw cached float instead of the displayed value
**What goes wrong:** The golden caches `73484.23815000006` / `2254.896450000167` (float artifacts). Asserting Decimal `73484.23815` == `73484.23815000006` fails, so the developer reaches for `isclose` (violates D-16) or rounds the wrong operand.
**Why it happens:** Excel stores IEEE floats; the accounting format `#,##0.00` is display-only. The number the user sees is 2 dp.
**How to avoid:** Golden fixtures store the *displayed* value (`"73484.24"`); the profile quantizes the core's full-precision Decimal to 2 dp (ROUND_HALF_UP) before comparing. Exact string equality on the quantized value.
**Warning signs:** Golden test fails by 1e-10; "close enough" float tolerance creeping into `test_golden.py`.

### Pitfall 2: Rounding every interval to 2 dp
**What goes wrong:** `round(14170.5,2)` is fine, but rounding `2254.89645→2254.90` and `4954.5417→4954.54` before summing changes the total vs the golden `SUM` of full-precision intervals.
**Why it happens:** "The printed page shows 2 dp, so round each row."
**How to avoid:** Keep intervals and the sum at full Decimal precision (D-14); quantize only at the report cell. Verify the K95 total `73484.24` comes from `sum(full-precision intervals)`.
**Warning signs:** Per-interval values match but the total is off by 0.01–0.04.

### Pitfall 3: Assuming a 20 m grid or ignoring extra cọc
**What goes wrong:** Snapping `30760→30763.93→30780` to 20 m intervals overstates or mis-assigns volume; dropping `30763.93` merges two intervals into a wrong 40 m L.
**Why it happens:** Uniform-grid habits; the extra peg looks like a rounding artifact.
**How to avoid:** `L = metres[i]-metres[i-1]` in Decimal for every consecutive pair in range (D-08). Keep `30763.93` as a first-class station. Golden K95 `L=3.93` then `16.07`; K98 `13`, `3.11`, `16.89`.
**Warning signs:** All L=20 except the ones that aren't; a mid-range section skipped.

### Pitfall 4: First station volume handling
**What goes wrong:** Treating the first station in range as an interval endpoint with volume `L*(A1+A2)/2` instead of the degenerate `A/2*L = 0` when there is no prior station.
**Why it happens:** AEA wants two endpoints; the first row has only one.
**How to avoid:** The first station contributes 0 volume (matches golden `G26=(D26)/2*C26=0`, `KL I13=IF($D13>0,E13*(F13)/2,"")=0`). It still emits a station row.
**Warning signs:** Golden total is too large by exactly the first `L*A1/2`.

### Pitfall 5: Treating blank/non-numeric as zero
**What goes wrong:** A missing area silently becomes 0, understating volume and hiding a bad row.
**Why it happens:** `if not cell: cell=0` habits.
**How to avoid:** D-11: numeric 0 is a valid area; blank/missing/non-numeric is an error that fails the whole calculation and reports every affected station/series. D-03: a missing/non-numeric XLSX cached result is an import error.
**Warning signs:** Golden `30800` area is genuinely `0` (valid) but a `Km30+xxx` row is missing from the source.

## Code Examples

Verified patterns from official sources (formulas verified against the golden workbooks this session):

### Read cached XLSX values without opening Excel (D-03)
```python
# Source: golden K95/K98 workbooks inspected via openpyxl this session
import openpyxl
from decimal import Decimal

wb = openpyxl.load_workbook(path, data_only=True, keep_vba=True)  # cached numbers
ws = wb[sheet]
value = ws.cell(row=r, column=col).value
if value is None or not isinstance(value, (int, float)):
    raise ImportError(f"{sheet}!{cell}: non-numeric cached result")  # D-03, D-11
area = Decimal(str(value))  # never float arithmetic
```

### AEA interval computation (QTY-01, QTY-02)
```python
# Source: golden dtich G27=(D26+D27)/2*C27, G77=SUM(G26:G76) verified this session
from decimal import Decimal

def interval_volumes(stations: list[tuple[Decimal, Decimal]]):
    """stations = sorted (metres, area) pairs. Returns list of (from, to, L, a1, a2, V)."""
    vols = []
    for i in range(1, len(stations)):
        m1, a1 = stations[i - 1]
        m2, a2 = stations[i]
        L = m2 - m1                       # actual station difference (D-08)
        V = L * (a1 + a2) / 2             # full precision (D-14)
        vols.append((m1, m2, L, a1, a2, V))
    return vols
```
The first station row has no prior partner → volume 0 (golden `G26=0`, `I13=0`).

### Golden report-cell quantization (D-13, D-15, QTY-03)
```python
from decimal import Decimal, ROUND_HALF_UP

class GoldenProfile:
    """v1 derived from K95/K98 golden: 2 dp, Excel ROUND (half-away-from-zero)."""
    version = "v1"
    places = Decimal("0.01")

    def round_report(self, value: Decimal) -> Decimal:
        return value.quantize(self.places, rounding=ROUND_HALF_UP)

profile = GoldenProfile()
total = sum(vols)                                # full-precision Decimal sum (D-14)
displayed_total = profile.round_report(total)    # e.g. Decimal("73484.24")
# Compare str(displayed_total) == golden fixture "73484.24" (exact, D-16)
```
**Rationale:** the golden cached total is `73484.23815000006` (float artifact); the *displayed* value is `73484.24`. Quantizing Decimal `73484.23815` → `73484.24` matches the golden displayed cell exactly, with no float tolerance.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Excel-only AEA (dtich/KL formulas) | Headless Decimal core matching golden displayed cells | This phase | The number is reproducible without Excel; same number from CLI/MCP/Antigravity (RUN-01 later). |
| Manual per-đợt area tables in Chi tiet | Tidy-table ingest with user-mapped station/area columns | This phase | Corroborating areas feed the kernel without touching the source XLSX. |
| float cached values as golden truth | Versioned GoldenProfile 2-dp displayed-value comparison | This phase | Absorbs the float artifact at the profile, not via isclose; D-16 satisfied exactly. |

**Deprecated/outdated:**
- **Treating `Chi tiet`'s đợt/remaining columns as the quantity kernel input:** Phase 2 uses the BVTC (design) area column; đợt/remaining (TS-14) is Phase 4.
- **Reading the CSV for areas:** the sample CSV is a 3-point offset/elev stub, not area data.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Off-cọc bound interpolation (D-05..D-08) has **no golden cell** — the approved method never requests a bound between two stations (all golden stations are real cọc), so interpolation is Phase 2's own documented behavior verified by internal-consistency unit tests, not by a golden value. | Architecture Patterns / Pitfall | If a golden file were later found with an off-cọc bound, the interpolation ratio/formula might differ. Low risk — none of the K95/K98 ranges nor `Chi tiet` sheets show one. |
| A2 | Excel `ROUND(n, 2)` tie behavior = half-away-from-zero = Python `ROUND_HALF_UP`. | Standard Stack / Code Examples | The K95 design areas and intervals inspected produced no exact `.xx5` tie, so tie behavior is inferred from Excel documentation, not a golden .xx5 cell. If the real dossiers round a .xx5 the wrong way, the profile would flip. Low practical risk (areas are 2-dp inputs). |
| A3 | The golden fixture set for K95 is the **design** area series (Lýtrinh O / Chi tiet BVTC / dtich D) and the dtich G design AEA total (`73484.24`), not the per-layer Muc luc totals. | Phase Requirements / Code Examples | Muc luc I/J are per-*lift* layer geometry volumes from Phase 3/4, not Phase 2 tabular AEA. If the planner mis-targets Muc luc, the golden test would fail by design. Verified: the dtich D/G design series is the tabulated-area AEA. |
| A4 | Phase 2's tabular corroborating area source is `Chi tiet KL DAP NEN theo MC.xlsx` (BVTC column D); the golden design areas equal those values exactly (734.55, 682.5, …). | Summary / Pitfall | If a run instead ingests a different tidy table with different area values, the AEA volumes differ — but that is expected corroboration, not a kernel bug. |

**If this table is empty:** not applicable — three assumptions (A1–A3) need user confirmation before they become locked decisions; A4 is informational.

## Open Questions (RESOLVED)

1. **Which golden series is the authoritative Phase 2 target — design area (dtich D/G) or a corroborating BVTC series?**
   - RESOLVED (D-13, A3): Phase 2 golden authority is the displayed design AEA series (Lýtrinh O / dtich D/G). Assert both per-interval displayed volumes (2 dp) and the displayed total `73484.24` against committed fixtures. Muc luc per-lift totals are out of this phase. User-mapped BVTC is corroborating ingest, not a second golden target.
   - What we know: dtich D (design area) equals Chi tiet BVTC exactly; the golden design AEA total is `73484.24` displayed. The tabular ingest maps a user-selected area column (D-09), so `design=BVTC` is the natural corroboration.
   - What's unclear: whether the planner should treat the *displayed* dtich G total as the single golden assertion, or also assert per-interval displayed volumes.
   - Recommendation: assert both per-interval displayed volumes (2 dp) and the total (`73484.24`) against committed fixtures derived from dtich; keep full-precision Decimals in the result shape.

2. **Should off-cọc interpolation be verified by a golden value?**
   - RESOLVED (A1, D-05, D-07): no golden cell demonstrates off-coc bounds. Interpolation uses full-precision Decimal `t = (bound - left) / (right - left)` and full-precision derived areas; verified by unit tests (e.g. `Km30+635` → `695.5125`), not a workbook cell.
   - What we know: no golden cell demonstrates it; it is Phase 2's defined behavior (D-05..D-08).
   - What's unclear: the exact interpolation ratio rounding (e.g. `t` precision) that later dossier phases must reproduce.
   - Recommendation: define interpolation with full-precision Decimal `t = (bound - left) / (right - left)` and full-precision interpolated area; verify by unit tests with hand-computed expected values (e.g. `Km30+635` between `30620→30640`). No golden dependency.

3. **Exact tie behavior confirmation.**
   - RESOLVED (D-15, A2): profile identifier v1 locks 2 decimal places and `ROUND_HALF_UP` (Excel ROUND half-away-from-zero). No golden `.xx5` cell exists; a synthetic unit test locks the tie. A normal run cannot choose an alternate precision.
   - What we know: Excel ROUND is half-away-from-zero; no `.xx5` tie exists in the inspected K95 data.
   - What's unclear: a golden `.xx5` value to lock the tie empirically.
   - Recommendation: keep `ROUND_HALF_UP` in profile v1; add a unit test with a synthetic `.xx5` that rounds up (documented as matching Excel ROUND). Flag for user confirm at discuss-phase.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Core + tests | ✓ | 3.12.10 | — |
| openpyxl | XLSX ingest | ✓ | 3.1.5 | stdlib `csv` for CSV-only ingest |
| pytest | Tests | ✓ | 9.0.3 | — |
| uv | Deps/lock/run | ✓ | 0.11.28 | pip |
| ruff | Lint/format | ✓ | — | — |
| Excel/AutoCAD | NOT needed for Phase 2 | n/a | — | Golden fixtures are committed JSON; no host at test time |

**Missing dependencies with no fallback:** none. Phase 2 runs headless (Cockburn test: no Excel, no AutoCAD, no MCP).

**Missing dependencies with fallback:** openpyxl is present; if it were ever absent, CSV-only ingest still works via stdlib `csv`.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.3 (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` (exists) |
| Quick run command | `uv run pytest tests/test_calc.py -x` |
| Full suite command | `uv run pytest` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ING-04 | Ingest tidy CSV/XLSX, map station+area cols, no source mutation | unit | `uv run pytest tests/test_tabular.py -x` | ❌ Wave 0 |
| QTY-01 | Range with unequal spacing + extra cọc; L from actual differences | unit | `uv run pytest tests/test_calc.py -x` | ❌ Wave 0 |
| QTY-02 | AEA `V=L*(A1+A2)/2` matches golden | unit + golden | `uv run pytest tests/test_golden.py -x` | ❌ Wave 0 |
| QTY-03 | Printed totals match golden after profile v1; intermediates full precision | golden | `uv run pytest tests/test_golden.py::test_k95_total -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_calc.py -x`
- **Per wave merge:** `uv run pytest`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/golden/k95_km30620_km30800.json` — areas (Lýtrinh O), interval vols (dtich G, displayed), total (G77 displayed `73484.24`)
- [ ] `tests/golden/k98_km30087_km30220.json` — station list incl. `30103.11` extra peg, interval lengths `13/3.11/16.89`
- [ ] `tests/test_calc.py` — AEA method, unequal spacing, extra cọc, off-cọc interpolation, first-row-zero
- [ ] `tests/test_tabular.py` — CSV + XLSX ingest, mapping, blank/dup/conflict, cached-value errors
- [ ] `tests/test_golden.py` — profile v1 quantization vs golden displayed values

*(Fixtures are generated once via openpyxl from the golden workbooks and committed as JSON; tests must not require Excel at runtime.)*

## Security Domain

> `security_enforcement` is enabled (absent = enabled). Phase 2 is a read-only local computation over the user's own files; there is no network, no auth, no CAD/Excel write.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No users/sessions; single local operator. |
| V3 Session Management | no | No stateful sessions. |
| V4 Access Control | partial | Inherited from Phase 1: writes only under the run tree; sources stay read-only; `verify_sources` guards every read. |
| V5 Input Validation | **yes** | Parse all numbers with `Decimal` (never `float`); reject non-numeric/blank areas as errors (D-03, D-11); validate range `start < end`, no extrapolation (D-06, D-08); aggregate all row errors (D-04). |
| V6 Cryptography | partial | SHA-256 source hashing (already Phase 1). No encryption/signing. |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Malformed / hostile XLSX cell values smuggled as numbers | Tampering | `data_only=True` cached-value read; type-check `(int, float)` before `Decimal`; missing/non-numeric is an import error, never a coerced 0 (D-03, D-11). |
| Reversed/out-of-domain chainage request | Tampering | Require `start < end` (D-08); forbid extrapolation, report the missing boundary and available domain (D-06). |
| Source file drift / corruption | Tampering | `verify_sources` re-hash before every tabular read; mismatch locks the run (Phase 1 contract). |
| Silent rounding into a wrong pay quantity | Tampering | GoldenProfile quantization at report cells only; full-precision intermediates; golden comparison exact after profile (D-13/D-14/D-16). |

The realistic "security" failure is corrupting or miscomputing legal KCS quantities — mitigated by Decimal arithmetic, immutable sources, and golden fail-closed comparison, not by network controls.

## Sources

### Primary (HIGH confidence — direct openpyxl inspection of golden workbooks this session)
- K95 golden `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/02 Dap nen K95/04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm`:
  - Lýtrinh station/area table (cols L/M/N/O) — areas `30620:734.55` … `30800:0`, extra peg `30763.93:579.23`
  - dtich AEA `G27=(D26+D27)/2*C27=14170.5`, `G34=2254.89645…`, total `G77=SUM(G26:G76)=73484.23815000006`, accounting format `#,##0.00`
  - KL `I14=IF($D14>0,E14*(F14+F13)/2,"")`
  - ROUND sites: `Tong hop!AL16=ROUND(AJ16,2)`; `Muc luc!I51=ROUND(HLOOKUP(...),2)`
- K98 golden `templates/.../03 Dap K98/04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm`:
  - Lýtrinh stations incl. extra pegs `30103.11`, `30278.11`, `30346.21`, `30433.52`
  - dtich intervals `C27=13`, `C28=3.110000000000582`, `C29=16.889999999999418`; K98 design area cells empty/0
- `templates/.../02 Ban ve hoan cong/Chi tiet KL DAP NEN theo MC.xlsx`: per-station BVTC (D) design areas `Km30+620:734.55`, `Km30+640:682.5`; ragged title/header/data blocks
- `templates/.../02 Ban ve hoan cong/BVHC dao dap dot 13.csv`: 3-point offset/elev stub (` STT diem,K.cach toi tim (m),Cao do (m)`); **not** an area table

### Secondary (MEDIUM confidence)
- `.planning/research/FEATURES.md` TS-10/TS-11/TS-12/TS-13, TS-22 — range/interpolation, unequal L, AEA method, rounding parity, golden ranges
- `.planning/research/PITFALLS.md` Pitfall 6 (irregular L), Pitfall 8 (rounding timing / display vs ROUND), "Looks Done But Isn't" AEA checklist
- `.planning/research/ARCHITECTURE.md` "Quantity" — interval-owned volumes, full-precision Decimal, one formula owner, offline golden seam
- Excel `ROUND` / floating-point behavior — Microsoft Office troubleshooting (round half away from zero; number format is display-only)

### Tertiary (LOW confidence — flagged for validation)
- A2: exact `.xx5` tie behavior inferred from Excel docs, not a golden tie cell (see Assumptions Log).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries verified installed locally; openpyxl is the project's locked standard.
- Architecture: HIGH — AEA formula, total, and rounding policy derived verbatim from golden cells this session.
- Pitfalls: HIGH for golden/rounding/interval traps (direct inspection); MEDIUM for interpolation (no golden cell) and tie behavior (inferred from docs).

**Research date:** 2026-08-28
**Valid until:** 2026-09-27 (stable; policy derived from immutable golden dossiers)
