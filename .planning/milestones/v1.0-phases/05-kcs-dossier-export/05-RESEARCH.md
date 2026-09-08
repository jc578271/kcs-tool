# Phase 5: KCS Dossier Export - Research

**Researched:** 2026-09-02
**Domain:** Excel COM workbook clone/fill/PDF + openpyxl checking workbook, driven by the Phase 1–4 kcs_core run tree
**Confidence:** HIGH for stack and template structure (direct inspection this session); MEDIUM for exact cell-map reverse-engineering (an implementation task, not fully enumerated here)

## Summary

Phase 5 turns an approved Phase 4 run (known K95/K98 class, chainage range, source hashes, quantity inputs, section/lift approvals) into three workbook-hosted artifacts: a per-station checking `.xlsx` (DOC-03), a cloned-and-filled KCS `.xlsm` (DOC-01), and one combined PDF of the template-defined official print set (DOC-02). The host/core split is authoritative: `kcs_core` owns every accepted value and every gate; Excel COM owns native workbook open/write/recalculate/save and `ExportAsFixedFormat`; openpyxl is used **only** to create the new plain checking `.xlsx`, never to save a KCS `.xlsm`.

The single most important discovery is the **authoritative print set**. Both the K95 and K98 sample templates store a VBA macro in the `code in` sheet (`Sub lnloc()`), and it prints exactly `BIA1 → DM → PYC → NT → KT → KL` in that order, looping over layers via `PYC!O3/O4/M9`. This is the template's own print-control list that D-10 requires — not all visible sheets, and not a guessed universal list. `Danh mục In` is a table-of-contents header sheet, not the print list. The `In HS` sheet carries the range identity (`B2`/`D2` = start/end metres, `E2` = layer count).

The second key finding is that **no Excel-COM module exists yet** in `src/kcs_core` (no `office.py`), and **pywin32 is not installed in the kcs-tool venv** (it lives only in the autocad-mcp venv). Phase 5 must add `pywin32>=312` to `pyproject.toml` and create the Excel COM boundary module plus the template-map/fingerprint/manifest/cell-diff machinery. The existing `assert_writable(run_dir, range_id)` gate, `verify_sources`, `summary_hash`/`token_valid`, and the `result.py` JSON writers are the reusable integration points.

**Primary recommendation:** Build a new `src/kcs_core/dossier.py` (or `office.py`) module that owns the Excel COM boundary, plus a `src/kcs_core/template_map.py` for the reverse-engineered cell map / structural fingerprint / print manifest / cell-diff report. Reuse `assert_writable` as the write gate for XLSM/PDF, and generate the checking XLSX with openpyxl from the persisted `run.json`, `areas.json`, `remaining.json`, `remaining_volume.json`, and `previews/*.json` — never re-reading geometry or recomputing AEA.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Cell authority and fill behavior
- **D-01:** `kcs_core` is the authority for final area and volume values. The XLSM is a presentation and independent cross-check projection, not a second calculation authority.
- **D-02:** Write only explicitly mapped writable input/identity cells in the cloned XLSM. Preserve all mapped derived formulas, VBA, names, controls, styles, and print metadata, then run a full Excel recalculation.
- **D-03:** Compare every mapped derived result after recalculation, including per-station areas, interval lengths/volumes, and printed totals. Apply the documented precision/rounding policy for each mapped cell and report the first difference plus all remaining mapped differences. Totals-only comparison is insufficient.
- **D-04:** Before filling a repurposed template, clear only mapped writable input cells outside the requested station/lift rows. Never clear formula/style regions. After recalculation, verify that no stale sample row remains in mapped results or the print set.
- **D-05:** Any mapped core-versus-Excel difference blocks the accepted XLSM and PDF. Keep a clearly non-final diagnostic clone in staging plus a cell-by-cell difference report; do not promote that workbook or create an official PDF from it.

#### Template selection and compatibility
- **D-06:** If exactly one template matches the requested K class and range, select it automatically. If no exact match or multiple candidates exist, present only compatible same-class templates and require an explicit selection; never silently choose the nearest range.
- **D-07:** A same-class template may be repurposed for an arbitrary range only when it passes structural validation and has enough station/lift capacity. Rewrite only mapped range/project identity and mapped inputs.
- **D-08:** Template compatibility is fail-closed. Validate the expected K95/K98 class, required sheets, writable mappings, mapped formulas, defined names, print areas, VBA/control package parts, and row/lift capacity. Report every detected mismatch and require another template; there is no human override for a structurally incompatible workbook.
- **D-09:** Name the accepted XLSM/PDF pair using the selected template's dossier/đợt-style prefix with its range replaced by the requested original station labels. The pair uses the same stem and never overwrites an existing path.

#### PDF print set
- **D-10:** The selected template's own print-control list and order (`Danh mục In`, `In HS`, `code in`, or the sample-derived equivalent) is authoritative. Do not print all visible sheets and do not maintain a guessed universal K95/K98 sheet list.
- **D-11:** Before PDF creation, present one page manifest containing ordered sheet names, effective print areas, expected page counts, paper/orientation settings, and warnings. A user approval bound to that manifest is required before export.
- **D-12:** A listed sheet with a missing/invalid print area or an unexpectedly blank rendered page blocks export. Retain the staged XLSM, identify the exact sheet/problem, and require correction plus a new manifest approval; never silently omit the sheet.
- **D-13:** Produce one combined PDF. Before promotion, verify its page count/order against the approved manifest and reject empty pages, then show a compact PDF preview and require final user approval.

#### Per-station checking workbook
- **D-14:** Generate a plain `.xlsx` with separate tidy sheets: `Theo lý trình` for one row per station and `Khoảng AEA` for from/to station, actual interval length, A1, A2, and interval volume. Put concise range/class totals at the top rather than mixing station and interval grain in one row shape.
- **D-15:** Add a `Lớp K` sheet with one row per station/lift/component. Include K class, lift index, side, configured and actual thickness, target and achieved width, area, partial/clipped flags, warnings, and the approval/component identity needed to trace the row back to Phase 4.
- **D-16:** Core-produced values are authoritative in the checking workbook. Add adjacent, clearly labeled Excel check formulas for simple AEA and difference checks; those formulas must not feed the accepted values or become another calculation path.
- **D-17:** The checking workbook may be generated while the run is paused. Mark it visibly as `DRAFT`, include every requested station/component plus status, warning, mismatch, and exclusion rows, and leave accepted totals unavailable. Unresolved rows continue to block official XLSM/PDF export.

### Claude's Discretion
- Exact CLI subcommand/option names and internal module/function names, provided the CLI remains a thin wrapper over the shared core and Excel COM boundary.
- Exact schema and filename for the template map, structural fingerprint, print manifest, approval token, and cell-difference report, provided they are persisted, inspectable, and content-bound where approval is required.
- Exact styling of the generated checking workbook and compact PDF preview. Keep it simple, readable, filterable, and visibly distinguish `DRAFT`, warnings, exclusions, core values, and check-formula deltas.
- Exact staging directory names and promotion mechanics, provided source paths and existing outputs are never overwritten and non-final artifacts cannot be mistaken for accepted dossiers.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DOC-01 | User can clone the matching K95 or K98 `.xlsm` template for a chainage range, fill mapped cells, and keep VBA, formulas, named ranges, and print areas | Byte-copy + Excel COM path (STACK.md, PITFALLS 13); template structure verified this session (K95 no VBA / K98 has vbaProject.bin; both have ctrlProps/OLE/externalLinks/printerSettings); `assert_writable` gate; D-01..D-09 |
| DOC-02 | User can export a PDF of the KCS print set with print areas honored | `code in` macro print set `BIA1→DM→PYC→NT→KT→KL` verified this session; `ExportAsFixedFormat` with `IgnorePrintAreas=False`; D-10..D-13 manifest/approval flow |
| DOC-03 | User can export a working quantity workbook (xlsx) at per-station grain for checking before opening the XLSM | openpyxl new-workbook path; consumes `run.json`/`areas.json`/`remaining.json`/`remaining_volume.json`/`previews/*.json`; D-14..D-17 tidy sheets `Theo lý trình`/`Khoảng AEA`/`Lớp K` |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Accepted area/volume values | kcs_core (domain) | — | D-01: core is the only numeric authority; XLSM is a projection |
| XLSM clone + mapped-cell fill | Excel COM (host) | kcs_core (values + map) | Byte-copy then COM write preserves VBA/ActiveX/OLE/print (PITFALLS 13); core decides what values are permitted |
| Excel recalculation | Excel COM (host) | — | `Application.CalculateFull`; core never recalculates |
| Core-vs-Excel cell diff | kcs_core (domain) | — | D-03/D-05: compare every mapped derived result after recalc |
| PDF print-set export | Excel COM (host) | kcs_core (manifest) | `ExportAsFixedFormat` honors print areas; core owns the manifest/approval |
| Checking `.xlsx` generation | kcs_core (openpyxl) | — | New plain workbook; openpyxl is safe here, never on `.xlsm` |
| Template selection + structural validation | kcs_core (domain) | — | D-06..D-08 fail-closed fingerprint |
| Write gate (XLSM/PDF) | kcs_core (domain) | — | Reuse `assert_writable(run_dir, range_id)`; MAP-04 same tokens on every driver |
| Staging/promotion | kcs_core (store policy) | — | Source immutability; never overwrite existing paths (D-09) |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pywin32 | **312** (`>=312`) | Excel COM: `Workbooks.Open`, cell write, `CalculateFull`, `Save`, `ExportAsFixedFormat` | The only way to fill/recalc/PDF a KCS `.xlsm` without corrupting VBA/ActiveX/OLE/print settings. Verified on PyPI this session; already in autocad-mcp venv. **NEW dependency — not yet in kcs-tool pyproject.toml.** |
| openpyxl | **3.1.5** (`>=3.1.5,<4`) | Create the new checking `.xlsx`; read-only inspection of templates | Already in venv. Safe for new plain workbooks; **never** `save()` a KCS `.xlsm` (PITFALLS 13). |
| kcs_core (existing) | in-repo | `assert_writable`, `verify_sources`, `summary_hash`/`token_valid`, `result.py` writers, `calc.VolumeResult`, `reconcile.ReconcileRow`, `lift` previews | Reuse the Phase 1–4 gates and JSON IR; no second calculation path. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pydantic | 2.13.4 (`>=2.13,<3`) | Template map / fingerprint / manifest / cell-diff models; `Decimal` as strings | If persisted schemas are modeled; optional — plain dataclasses + JSON also fit the existing `result.py` pattern |
| stdlib `shutil` | — | `shutil.copy2` byte-copy of the template | Every XLSM clone (D-02) |
| stdlib `zipfile` | — | Inspect OOXML parts (vbaProject.bin, ctrlProps, externalLinks, printerSettings) for the structural fingerprint (D-08) | Template validation |
| stdlib `json` + `pathlib` + `hashlib` | — | Persist map/fingerprint/manifest/diff; content-bound approvals | Everywhere |
| stdlib `decimal.Decimal` | — | Quantity arithmetic; `GoldenProfile.round_report` (2 dp ROUND_HALF_UP) | All accepted values (D-03) |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Excel COM (pywin32) | openpyxl `keep_vba=True` save | openpyxl drops VBA/ActiveX/OLE/print areas; corrupts KCS (PITFALLS 13). Never. |
| Excel COM (pywin32) | Excel MCP write tools | Excel MCP is openpyxl-backed; same corruption risk. Use COM from `kcs_core`. |
| Excel COM (pywin32) | xlwings | Same COM, extra wrapper. Add only if COM boilerplate becomes painful. |
| `ExportAsFixedFormat` | ReportLab / WeasyPrint / Word PDF | Would redraw the KCS print layout; templates already have print areas. |
| openpyxl for checking XLSX | pandas | Ragged Vietnamese forms; float contamination. openpyxl + Decimal. |

**Installation:**
```bash
uv add "pywin32>=312"
```

**Version verification (this session):**
- `pywin32` **312**, `requires-python >=3.9`, source `github.com/mhammond/pywin32` — [VERIFIED: pypi.org/pypi/pywin32/json]
- `openpyxl` **3.1.5**, `requires-python >=3.8` — [VERIFIED: pypi.org/pypi/openpyxl/json]
- Both already documented in `.claude/CLAUDE.md` as the recommended stack.

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pywin32 | PyPI | ~25 yrs (mhammond/pywin32) | Very high (canonical Windows extensions) | github.com/mhammond/pywin32 | OK | Approved — add to pyproject.toml |
| openpyxl | PyPI | ~14 yrs | Very high | openpyxl.readthedocs.io | OK | Approved (already in venv) |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

*Note: the gsd-tools `package-legitimacy` seam was unavailable in this environment; both packages were verified directly against the PyPI JSON API this session and are the long-established, canonical packages already named in `.claude/CLAUDE.md`. pywin32 is the only new dependency Phase 5 introduces.*

## Architecture Patterns

### System Architecture Diagram

```
Phase 4 approved run (run.json, areas.json, remaining.json,
remaining_volume.json, previews/*.json, approvals, lift_approvals)
        │
        ▼
┌────────────────────────────── kcs_core (domain, no Excel/CAD) ─────────────────────────────┐
│  dossier.check(run, range)  →  build checking .xlsx (openpyxl)  →  DOC-03  (D-14..D-17)   │
│  dossier.select_template(run, class, range)  →  template map + fingerprint  (D-06..D-08)  │
│  dossier.manifest(run, template)  →  print manifest  →  approval token  (D-10..D-11)      │
│  dossier.fill(run, template, map)  →  cell-diff report  →  approval  (D-01..D-05)          │
│  dossier.export_pdf(run, staged_xlsm, manifest)  →  page checks  →  approval  (D-12..D-13) │
│  assert_writable(run, range_id)  gates every official write                               │
└──────────────────────────────────────────┬────────────────────────────────────────────────┘
                                           │ byte-copy + COM instructions
                                           ▼
┌────────────────────────────── Excel COM boundary (office.py) ──────────────────────────────┐
│  shutil.copy2(template, staging) → Workbooks.Open(UpdateLinks=0) → write mapped cells     │
│  → CalculateFull → read mapped results → Save .xlsm → ExportAsFixedFormat PDF             │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

### Recommended Project Structure
```
src/kcs_core/
├── dossier.py        # NEW: orchestration + gates (check/select/fill/export), no Excel API
├── office.py         # NEW: Excel COM boundary (open/write/recalc/read/save/PDF) + byte-copy
├── template_map.py   # NEW: cell map schema, structural fingerprint, print manifest, cell-diff
├── result.py         # existing: add write_checking / write_manifest / write_cell_diff writers
├── calc.py           # existing: VolumeResult (intervals, totals) consumed by checking XLSX
├── reconcile.py      # existing: ReconcileRow (bvtc/prior/current/remaining/status)
├── lift.py           # existing: preview_canonical LiftComponent rows for Lớp K sheet
├── area.py           # existing: assert_writable gate
└── run.py            # existing: verify_sources
src/kcs_cli/main.py   # add thin handlers: kcs check / kcs dossier / kcs export
tests/
├── test_dossier.py   # NEW: checking XLSX content, template selection, cell-diff (no Excel)
├── test_office.py    # NEW: Excel COM tests, marked requires_excel
└── fixtures/         # extracted template fingerprint + expected checking XLSX JSON
```

### Pattern 1: Copy-fill workbook, never edit VBA (D-02)
**What:** `shutil.copy2(template, staging/out.xlsm)` then Excel COM writes only mapped writable input/identity cells, `CalculateFull`, reads mapped derived results, saves the copy. Never openpyxl-save the `.xlsm`.
**When to use:** Every KCS XLSM export.
**Example (Excel COM boundary):**
```python
# office.py — the ONLY module that touches Excel COM
import shutil, win32com.client
from pathlib import Path

def fill_and_recalc(template: Path, staging: Path, writes: dict[str, dict[str, object]]) -> dict:
    """Byte-copy template, write mapped cells via COM, CalculateFull, return mapped results."""
    shutil.copy2(template, staging)  # D-02: byte-copy preserves VBA/ActiveX/OLE/print
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    try:
        wb = excel.Workbooks.Open(str(staging), UpdateLinks=0)  # never update external links
        for sheet, cells in writes.items():
            ws = wb.Sheets(sheet)
            for ref, value in cells.items():
                ws.Range(ref).Value = value
        excel.CalculateFull()  # D-02: full recalc, not per-cell
        results = {sheet: {ref: ws.Range(ref).Value for ref in refs}
                   for sheet, refs in _mapped_derived.items()}
        wb.Save()  # stays .xlsm
        wb.Close(SaveChanges=False)
        return results
    finally:
        excel.Quit()
```
*Source: pattern from `.claude/CLAUDE.md` host/core split + STACK.md "If filling K95/K98 XLSM"; COM calls are the documented pywin32/Excel VBA API surface.*

### Pattern 2: Content-bound approval tokens (D-11, D-13)
**What:** Every approval binds to a canonical content hash of the exact manifest/payload being approved, mirroring the existing `summary_hash`/`token_valid` in `profile.py`. A changed manifest or mapped payload invalidates the prior approval.
**When to use:** Print-manifest approval (D-11), final PDF approval (D-13), and the cell-diff acceptance (D-05).
**Example:**
```python
# template_map.py — reuse profile.summary_hash
from kcs_core.profile import summary_hash, token_valid

def manifest_token(run_dir, manifest: dict, reviewer="human") -> dict:
    return {"gate": "print_manifest", "summary_hash": summary_hash(manifest),
            "approved": True, "reviewer": reviewer}
# token_valid(token, manifest) re-checks the hash before export (D-11)
```

### Pattern 3: Staging directory, then promote (D-09, D-05)
**What:** All outputs land under the run tree in a clearly non-final staging dir. Only after all gates pass (cell diff clean, manifest approved, PDF page checks pass, final approval) are the XLSM/PDF pair promoted to their final template-style stem. A failed workbook stays as a non-final staged diagnostic clone + cell-diff report (D-05).
**When to use:** Every official XLSM/PDF promotion.
**Example:**
```python
# dossier.py — never overwrite an existing path (D-09)
def _unique_stem(out_dir: Path, stem: str) -> Path:
    candidate, n = out_dir / f"{stem}.xlsm", 2
    while candidate.exists():
        candidate = out_dir / f"{stem}-{n}.xlsm"; n += 1
    return candidate
```

### Anti-Patterns to Avoid
- **openpyxl `save()` on a KCS `.xlsm`:** strips VBA/ActiveX/OLE/print areas; corrupts the dossier (PITFALLS 13). Byte-copy + Excel COM only.
- **Printing the whole workbook:** dumps DATA, Tong hop (8348 rows), code-in sheets; skips the actual print set. Use the `code in` macro list (D-10).
- **Two AEA implementations:** never let the XLSM's own `KL`/`dtich` formulas become a second authority. Core is authority; Excel formulas are the cross-check (D-01, D-03).
- **Bit-comparing the XLSM as golden:** VBA binary, cached values, and ~600 junk defined names make whole-file hashing meaningless. Compare mapped cells after the rounding policy (PITFALLS 5).
- **Silently choosing the nearest template range:** D-06 forbids it. Auto-select only on a unique exact match; otherwise present compatible candidates.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Fill/recalc/PDF a KCS `.xlsm` | openpyxl save, or a custom OOXML writer | Excel COM via pywin32 | VBA, ActiveX, OLE, printer settings, external links survive only through Excel (PITFALLS 13) |
| PDF of the print set | ReportLab / WeasyPrint / HTML-to-PDF | `Workbook.ExportAsFixedFormat` with `IgnorePrintAreas=False` | Templates already define print areas; redrawing breaks the signed layout |
| AEA / interval math in the checking XLSX | Recompute in Excel formulas | Read `VolumeResult` from `remaining_volume.json`/`volume.json` | One numeric path; check formulas are labeled and never feed accepted values (D-16) |
| Rounding | builtin `round()` / float `==` | `GoldenProfile.round_report` (2 dp ROUND_HALF_UP) | Banker's rounding and IEEE artifacts break golden parity (PITFALLS 8) |
| External-link updates | Let Excel prompt/update | `Workbooks.Open(..., UpdateLinks=0)` | Templates have `xl/externalLinks/*`; silent number changes (STACK.md) |

**Key insight:** The XLSM is a presentation and independent cross-check, not a second calculation engine. Every accepted number comes from `kcs_core`; Excel only renders and independently verifies. This is what makes the dossier auditable and golden-testable without Excel in CI.

## Common Pitfalls

### Pitfall 1: XLSM package corruption via openpyxl
**What goes wrong:** `load_workbook(keep_vba=True)` warns "WMF image format is not supported so the image is being dropped"; saving strips VBA/ActiveX/OLE/print areas. File size collapses (~2.5 MB → tens of KB).
**Why it happens:** openpyxl is not Excel; DrawingML and control parts are incomplete.
**How to avoid:** `shutil.copy2` then Excel COM for every `.xlsm`. openpyxl only for the new checking `.xlsx`.
**Warning signs:** File size collapse; macros-disabled banner; `#NAME?` on `dtichtt`; print preview missing header/logo.

### Pitfall 2: Wrong PDF print set
**What goes wrong:** Exporting the whole workbook prints DATA, Tong hop, code-in sheets and skips the actual hồ sơ print areas.
**Why it happens:** The print set is defined by the `code in` VBA macro, not by visible sheets.
**How to avoid:** Reverse the macro's list (`BIA1 → DM → PYC → NT → KT → KL`) and export only those, honoring each print area (D-10).
**Warning signs:** PDF page count ≠ sample; Tong hop appears; logos missing.

### Pitfall 3: Stale template data leaking into the dossier
**What goes wrong:** A repurposed template retains sample station/lift rows outside the requested range; they print as "no work" or wrong numbers.
**Why it happens:** Templates carry leftover rows from another project (PITFALLS 10).
**How to avoid:** Clear only mapped writable input cells outside the requested rows (D-04), recalc, and verify no stale mapped/printed result remains.
**Warning signs:** `#REF!` in `dtich!C10`/`Muc luc!Q9`; leftover `Km49+…` text; extra rows in the print set.

### Pitfall 4: Rounding-stage mismatch
**What goes wrong:** Rounding every intermediate area produces a different total than Excel, which stores full IEEE and formats `0.00`.
**Why it happens:** Excel number formats are not `ROUND`; Python `round` is banker's.
**How to avoid:** Carry full Decimal precision; quantize only at mapped report cells with `GoldenProfile.round_report` (2 dp ROUND_HALF_UP); compare post-rounding (D-03).
**Warning signs:** Engine matches 2 dp per row but the total is off by 0.01–0.04 m³.

### Pitfall 5: Vietnamese paths / encoding / MAX_PATH
**What goes wrong:** Sheet names and filenames use `ý`, `Đ`, `+` (`Km30+087`); cp1252 console crashes; long paths hit Win32 MAX_PATH (260).
**Why it happens:** Windows default console encoding; deep `templates/13 Nghiem thu…` tree.
**How to avoid:** `PYTHONUTF8=1` + `_reconfigure_utf8()` (already in `main.py`); open files with opaque OS paths; enable long paths or use `\\?\` for output.
**Warning signs:** `UnicodeEncodeError` on print; `FileNotFoundError` that looks like a bad mapping.

### Pitfall 6: External-link update prompts / silent number changes
**What goes wrong:** Opening the XLSM prompts to update external links or silently changes cached numbers.
**Why it happens:** Templates have `xl/externalLinks/*` (K95: 18, K98: 4).
**How to avoid:** `Workbooks.Open(..., UpdateLinks=0)`; never let Excel update links (STACK.md).
**Warning signs:** Prompt on open; cached values change after open.

## Code Examples

Verified patterns from official sources and this session's template inspection:

### Common Operation 1: Read the authoritative print set from the `code in` macro
```python
# template_map.py — D-10: the template's own print list is authoritative
import re
from openpyxl import load_workbook

def print_set_from_macro(template) -> list[str]:
    """Parse the `code in` sheet's VBA `Sub lnloc()` for the ordered Sheets(...).PrintOut calls."""
    wb = load_workbook(template, keep_vba=True, data_only=False)
    macro = wb["code in"]["A1"].value or ""
    return re.findall(r'Sheets\("([^"]+)"\)\.PrintOut', macro)
# Verified this session: K95 and K98 both return ['BIA1', 'DM', 'PYC', 'NT', 'KT', 'KL']
```

### Common Operation 2: Build the checking workbook (DOC-03, D-14..D-16)
```python
# dossier.py — openpyxl creates a NEW plain .xlsx; never touches the .xlsm
from openpyxl import Workbook
from openpyxl.styles import Font

def write_checking(run_dir, out_path, *, draft: bool) -> Path:
    wb = Workbook()
    ws = wb.active; ws.title = "Theo lý trình"   # D-14: one row per station
    ws.append(["STT", "Lý trình", "Diện tích", "Trạng thái"])
    # ... rows from run.json stations + areas.json / remaining.json
    aea = wb.create_sheet("Khoảng AEA")          # D-14: from/to, L, A1, A2, V
    aea.append(["Từ", "Đến", "L", "A1", "A2", "V"])
    # ... rows from remaining_volume.json intervals (VolumeResult.intervals)
    lift = wb.create_sheet("Lớp K")              # D-15: one row per station/lift/component
    lift.append(["component_id", "K", "Lift", "Side", "t_cfg", "t_act",
                 "w_target", "w_achieved", "area", "partial", "clipped", "warnings"])
    # ... rows from previews/*.json LiftComponent dicts
    if draft:
        ws.title = "Theo lý trình (DRAFT)"       # D-17: visibly marked
    wb.save(out_path)
    return out_path
```
*Source: openpyxl Workbook API (openpyxl.readthedocs.io); sheet names and row grain from D-14/D-15; data sources from CONTEXT.md code_context.*

### Common Operation 3: Export the print-set PDF (DOC-02, D-10..D-13)
```python
# office.py — Excel COM honors print areas
def export_pdf(staged_xlsm: Path, pdf_path: Path) -> None:
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False; excel.DisplayAlerts = False
    try:
        wb = excel.Workbooks.Open(str(staged_xlsm), UpdateLinks=0)
        wb.ExportAsFixedFormat(0, str(pdf_path), IgnorePrintAreas=False, OpenAfterPublish=False)
        wb.Close(SaveChanges=False)
    finally:
        excel.Quit()
```
*Source: Excel VBA `Workbook.ExportAsFixedFormat` (learn.microsoft.com); `IgnorePrintAreas=False` honors print areas (STACK.md).*

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual XLSM fill + print in Excel | `kcs_core` computes, Excel COM fills/recalcs/PDFs, cell-diff cross-check | Phase 5 | One auditable numeric path; golden-testable without Excel in CI |
| Print all visible sheets | Print the `code in` macro's list (`BIA1→DM→PYC→NT→KT→KL`) | Phase 5 (D-10) | Correct print set; no working/data sheets leak |
| openpyxl XLSM save | Byte-copy + Excel COM | Phase 5 (D-02) | VBA/ActiveX/OLE/print areas survive |

**Deprecated/outdated:**
- **openpyxl `save()` on KCS `.xlsm`:** strips VBA/ActiveX/OLE/print settings; corrupts the dossier. Replaced by byte-copy + Excel COM.
- **Whole-workbook PDF export:** dumps working sheets. Replaced by the template's print-control list.

## Assumptions Log

> All claims tagged `[ASSUMED]` in this research. The planner and discuss-phase use this section to identify decisions that need user confirmation before execution.

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The `code in` macro's `Sheets(...).PrintOut` list is the complete authoritative print set for both K95 and K98 | Architecture Patterns / Pitfall 2 | If the real print flow also prints `Danh mục In` or `BIAN` (K98) via a different path, the PDF would omit a page. Mitigation: the manifest (D-11) surfaces the exact list for user approval before export, so a missing page is caught at the manifest gate. |
| A2 | The exact mapped-cell addresses for identity/input/derived cells can be reverse-engineered from the sample templates during implementation | Standard Stack / Open Questions | The cell map is the core of DOC-01; if addresses are wrong, fill lands in the wrong cells. Mitigation: structural fingerprint (D-08) validates mapped formulas/names/print areas before fill; cell-diff (D-03) catches value mismatches. |
| A3 | `Workbooks.Open(..., UpdateLinks=0)` fully suppresses external-link prompts and silent updates on these templates | Pitfall 6 | If a template still prompts, the COM call may hang or alter cached values. Mitigation: `DisplayAlerts=False` + a smoke test on the real K95/K98 templates. |
| A4 | The checking workbook's `Lớp K` sheet can source all required fields from `previews/*.json` LiftComponent dicts | Architecture Patterns | If a field (e.g. approval identity) is not in the preview JSON, the sheet is incomplete. Mitigation: preview_canonical already emits component_id, k_class, lift_index, side, thicknesses, widths, area, partial, clipped, warnings (verified in lift.py this session). |
| A5 | pywin32 312 installs cleanly into the kcs-tool 3.12 venv and coexists with the existing deps | Environment Availability | If the wheel fails, Excel COM is blocked. Mitigation: pywin32 312 is already in the autocad-mcp 3.11 venv; 3.12 wheels exist (CLAUDE.md). |

## Open Questions (RESOLVED)

1. RESOLVED Q1: **Exact cell-map addresses for the K95/K98 templates**
   - Committed fingerprint/map fixtures `tests/fixtures/template_fingerprint_k95.json` and `template_fingerprint_k98.json` are extracted in Wave 0 (05-01), validated in 05-03 by `validate_fingerprint` against every D-08 field, and consumed in 05-04 via `load_cell_map`. Not ad-hoc Lýtrinh L4:P191 discovery.

2. RESOLVED Q2: **How the checking workbook's `Lớp K` approval identity maps to Phase 4 ledgers**
   - Lớp K identity = `component_id` + `section_id` + `preview_hash` as 05-02 implements (`preview_hash` is `summary_hash` of that preview dict).

3. RESOLVED Q3: **Whether `Danh mục In` or `BIAN` (K98) should be in the print set**
   - Print set is the `code in` macro list BIA1 → DM → PYC → NT → KT → KL only; Danh mục In and BIAN are not printed (D-10). Manifest approval (D-11) binds to that list and does not add sheets.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Microsoft Excel | XLSM fill/recalc/PDF (DOC-01, DOC-02) | ✓ | Office16 (EXCEL.EXE at `C:/Program Files/Microsoft Office/root/Office16/EXCEL.EXE`) | — |
| pywin32 | Excel COM boundary | ✗ in kcs-tool venv | — (present in autocad-mcp venv as 312) | Add `pywin32>=312` to pyproject.toml + `uv sync` |
| openpyxl | Checking XLSX (DOC-03) | ✓ | 3.1.5 | — |
| Python | Core | ✓ | 3.12.10 | — |
| uv | venv/lock | ✓ | (per CLAUDE.md 0.11.28) | — |

**Missing dependencies with no fallback:**
- pywin32 in the kcs-tool venv — must be added (`uv add "pywin32>=312"`). Excel COM is the only safe XLSM/PDF path; there is no fallback that preserves VBA/ActiveX/OLE/print.

**Missing dependencies with fallback:**
- None — Excel and openpyxl are present; pywin32 is a one-line install.

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json` — this section is required.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/test_dossier.py -x` |
| Full suite command | `uv run pytest` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DOC-01 | Template selection (auto-exact / explicit candidates, D-06) | unit | `uv run pytest tests/test_dossier.py::test_template_selection -x` | ❌ Wave 0 |
| DOC-01 | Structural fingerprint fail-closed (D-08) | unit | `uv run pytest tests/test_dossier.py::test_fingerprint_fail_closed -x` | ❌ Wave 0 |
| DOC-01 | Cell-diff report (D-03/D-05) | unit | `uv run pytest tests/test_dossier.py::test_cell_diff -x` | ❌ Wave 0 |
| DOC-01 | XLSM fill via Excel COM (D-02) | integration | `uv run pytest tests/test_office.py -x` (mark `requires_excel`) | ❌ Wave 0 |
| DOC-02 | Print manifest + approval (D-11) | unit | `uv run pytest tests/test_dossier.py::test_manifest -x` | ❌ Wave 0 |
| DOC-02 | PDF export + page checks (D-12/D-13) | integration | `uv run pytest tests/test_office.py -x` (mark `requires_excel`) | ❌ Wave 0 |
| DOC-03 | Checking XLSX sheets/rows (D-14/D-15) | unit | `uv run pytest tests/test_dossier.py::test_checking_workbook -x` | ❌ Wave 0 |
| DOC-03 | DRAFT marking + blocked totals (D-17) | unit | `uv run pytest tests/test_dossier.py::test_draft -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_dossier.py -x`
- **Per wave merge:** `uv run pytest`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_dossier.py` — checking XLSX content, template selection, fingerprint, cell-diff, manifest, DRAFT (no Excel needed)
- [ ] `tests/test_office.py` — Excel COM fill/recalc/PDF, marked `requires_excel` (skipped when Excel/pywin32 absent)
- [ ] `tests/fixtures/` — extracted template fingerprint + expected checking XLSX JSON (from the K95/K98 samples)
- [ ] Framework install: `uv add "pywin32>=312"` — required before `test_office.py` can run

## Security Domain

> `workflow.security_enforcement` is `true` in `.planning/config.json` — this section is required.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local single-user tool; no accounts |
| V3 Session Management | no | No sessions |
| V4 Access Control | yes | `assert_writable(run_dir, range_id)` gate; source immutability; never overwrite existing paths (D-09) |
| V5 Input Validation | yes | Template structural fingerprint (D-08); cell-diff (D-03); `verify_sources` hash guard |
| V6 Cryptography | no | No secrets; content-bound approvals use sha256 (`summary_hash`) |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Corrupting a legal KCS dossier (source overwrite) | Tampering | Read-only sources; byte-copy to staging; `assert_writable` gate; never overwrite existing paths (D-09) |
| Macro-enabled output from an untrusted template | Tampering | v1 only copies this project's templates; structural fingerprint validates VBA/control parts (D-08); never execute unknown macros |
| Path traversal in CLI output path | Tampering | Resolve output under the run tree; refuse paths that escape or equal a recorded source (mirror `lift.py` T-04-01/T-04-02) |
| Silent external-link update changing cached numbers | Tampering | `Workbooks.Open(..., UpdateLinks=0)`; `DisplayAlerts=False` |
| Stale approval reused after payload change | Spoofing | Content-bound tokens via `summary_hash`/`token_valid`; a changed manifest/payload invalidates the prior approval (D-11/D-13) |

## Sources

### Primary (HIGH confidence)
- **Template inspection (this session, via openpyxl + zipfile):** K95 `04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` (19 sheets, no vbaProject.bin, 74 ctrlProps, 1 oleObject, 18 externalLinks, 19 printerSettings) and K98 `04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm` (20 sheets incl. BIAN, has vbaProject.bin, 75 ctrlProps, 1 oleObject, 4 externalLinks, 20 printerSettings). Print areas on dtich/BIA1/PYC1/DM/PYC/NT/KT/KL/2/ĐO CHAT (+BIAN for K98). `code in` macro prints `BIA1→DM→PYC→NT→KT→KL`. Identity cells: DATA A2–B5, Muc luc D2/E2, In HS B2/D2/E2, PYC O3/O4/M9. Station/area table Lýtrinh L4:P191. 599 defined names (mostly junk).
- **PyPI JSON (this session):** `pywin32` 312 (`>=3.9`, github.com/mhammond/pywin32), `openpyxl` 3.1.5 (`>=3.8`).
- **Environment (this session):** Excel installed at `C:/Program Files/Microsoft Office/root/Office16/EXCEL.EXE`; pywin32 NOT in kcs-tool venv (present in autocad-mcp venv as 312); openpyxl 3.1.5 in venv.
- **Codebase (read this session):** `src/kcs_core/{run,profile,area,calc,result,tabular,reconcile,lift}.py`, `src/kcs_cli/main.py`, `tests/conftest.py`, `pyproject.toml`, `.planning/config.json`.

### Secondary (MEDIUM confidence)
- `.claude/CLAUDE.md` — authoritative host/core split, pywin32/openpyxl/Excel COM guidance, `ExportAsFixedFormat`/`Workbooks.Open`/`CalculateFull` references.
- `.planning/research/STACK.md`, `ARCHITECTURE.md`, `PITFALLS.md`, `FEATURES.md` — copy-fill pattern, print-set guidance, XLSM/PDF pitfalls, per-station checking grain.
- Excel VBA `Workbook.ExportAsFixedFormat` — https://learn.microsoft.com/en-us/office/vba/api/excel.workbook.exportasfixedformat — print areas honored unless ignored.
- Excel VBA `Workbooks.Open` — https://learn.microsoft.com/en-us/office/vba/api/excel.workbooks.open — `UpdateLinks` 0/3.
- openpyxl tutorial — https://openpyxl.readthedocs.io/en/stable/tutorial.html — `keep_vba` passthrough, `data_only`.

### Tertiary (LOW confidence)
- None — all load-bearing claims are verified this session or cited from official docs.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — pywin32/openpyxl verified on PyPI and in the environment; Excel COM is the documented-only-safe path.
- Architecture: HIGH — host/core split, `assert_writable` gate, and data sources verified in the live codebase this session.
- Pitfalls: HIGH — XLSM corruption, print-set, rounding, encoding, external-link pitfalls grounded in template inspection + PITFALLS.md.

**Research date:** 2026-09-02
**Valid until:** 2026-10-02 (30 days; stack is stable, but re-verify pywin32/openpyxl versions if the plan is delayed)
