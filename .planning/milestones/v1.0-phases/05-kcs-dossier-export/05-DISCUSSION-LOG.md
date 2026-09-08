# Phase 5: KCS Dossier Export - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-02
**Phase:** 5-KCS Dossier Export
**Areas discussed:** Cell authority, Template choice, PDF print set, Check workbook

---

## Cell authority

### Final numeric authority

| Option | Description | Selected |
|--------|-------------|----------|
| Core + cross-check | Write only mapped input cells, preserve derived formulas, recalculate in Excel, and block if mapped formula results differ from `kcs_core` after the documented rounding policy. | ✓ |
| Excel formulas | Write inputs and trust recalculated template outputs without comparing to the core. | |
| Core derived cells | Write core areas/volumes into derived cells and replace formulas there. | |

**User's choice:** Core + cross-check
**Notes:** The core controls accepted numbers while the intact template formulas provide an independent check.

### Cross-check depth

| Option | Description | Selected |
|--------|-------------|----------|
| Every mapped result | Check mapped per-station areas, interval lengths/volumes, and printed totals using each cell's documented precision; report the first and all remaining differences. | ✓ |
| Printed cells only | Check cells appearing in the official PDF but ignore hidden/intermediate formula cells. | |
| Totals only | Check final printed totals only. | |

**User's choice:** Every mapped result
**Notes:** A compensating row error must not be hidden by a matching final total.

### Leftover template data

| Option | Description | Selected |
|--------|-------------|----------|
| Clear mapped inputs | Clear only designated writable cells outside the requested rows, preserve formulas/styles, recalculate, and verify no stale mapped/printed result remains. | ✓ |
| Exact-shape only | Refuse unless the selected template already has exactly the required station/lift shape. | |
| Leave template tail | Overwrite requested rows and retain leftover sample values. | |

**User's choice:** Clear mapped inputs
**Notes:** Cleanup is confined to the explicit writable map.

### Mismatch artifact

| Option | Description | Selected |
|--------|-------------|----------|
| Diagnostic clone + diff | Retain a clearly non-final staged clone plus a cell-by-cell difference report; do not promote XLSM or create official PDF. | ✓ |
| Diff report only | Discard the workbook clone and retain only the mismatch report. | |
| XLSM without PDF | Publish the recalculated XLSM but suppress the PDF. | |

**User's choice:** Diagnostic clone + diff
**Notes:** The failed clone remains inspectable but cannot be mistaken for an accepted dossier.

---

## Template choice

### Selection behavior

| Option | Description | Selected |
|--------|-------------|----------|
| Auto exact, ask otherwise | Use a unique exact class/range match automatically; otherwise present only compatible templates for explicit selection. | ✓ |
| Always explicit | Require a template path every time and validate it. | |
| Automatic nearest | Pick the nearest same-class range if no exact match exists. | |

**User's choice:** Auto exact, ask otherwise
**Notes:** The tool never silently chooses a merely nearby range.

### Arbitrary-range reuse

| Option | Description | Selected |
|--------|-------------|----------|
| Reuse if compatible | Permit a selected same-class template when required structure and station/lift capacity validate; rewrite mapped range identity and inputs. | ✓ |
| Exact range only | Refuse export without an exact-range template. | |
| Nearest template | Reuse the nearest range with light validation. | |

**User's choice:** Reuse if compatible
**Notes:** This preserves arbitrary-range export without accepting structurally different workbooks.

### Compatibility strictness

| Option | Description | Selected |
|--------|-------------|----------|
| Fail on required structure | Require expected class, sheets, mappings, formulas, names, print areas, VBA/control parts, and sufficient capacity; list all mismatches. | ✓ |
| Core structure only | Require only sheets, mapped cells, and capacity; warn on other package differences. | |
| Allow reviewed override | Permit a human approval token to bypass structural mismatches. | |

**User's choice:** Fail on required structure
**Notes:** No override may turn an incompatible workbook into an official dossier.

### Accepted filenames

| Option | Description | Selected |
|--------|-------------|----------|
| Template-style range | Preserve the template dossier/đợt prefix, replace range text with requested original station labels, pair XLSM/PDF stems, and refuse collisions. | ✓ |
| Canonical generated | Use a uniform `KCS-K95-Km...` style stem. | |
| User-supplied stem | Require a basename for every export. | |

**User's choice:** Template-style range
**Notes:** Existing files are never overwritten.

---

## PDF print set

### Membership and order

| Option | Description | Selected |
|--------|-------------|----------|
| Template print list | Reverse and use the template's own print-control list/order (`Danh mục In`, `In HS`, `code in`, or equivalent), validating every referenced sheet and print area. | ✓ |
| Fixed class list | Maintain a hard-coded list for K95 and another for K98. | |
| Choose every time | Manually select and order all printable sheets on every export. | |

**User's choice:** Template print list
**Notes:** Working/data sheets do not print merely because they are visible.

### Pre-export review

| Option | Description | Selected |
|--------|-------------|----------|
| Approve page manifest | Show ordered sheets, effective print areas, expected page counts, paper/orientation settings, and warnings; require one manifest approval. | ✓ |
| Automatic after checks | Export immediately after workbook/print metadata checks. | |
| Choose sheets manually | Replace the template list with manual sheet selection each run. | |

**User's choice:** Approve page manifest
**Notes:** The approval binds to the exact manifest being exported.

### Invalid or blank listed sheet

| Option | Description | Selected |
|--------|-------------|----------|
| Block and diagnose | Retain the staged XLSM, identify the sheet/print-area problem, require correction and a new manifest approval, and do not publish a blank/partial PDF. | ✓ |
| Omit with warning | Drop the affected sheet and continue. | |
| Print as defined | Accept whatever Excel currently emits. | |

**User's choice:** Block and diagnose
**Notes:** Listed pages are never silently omitted.

### Post-render acceptance

| Option | Description | Selected |
|--------|-------------|----------|
| Checks + final approval | Check page count/order against the approved manifest, reject empty pages, show a compact preview, and require final user approval. | ✓ |
| Machine checks only | Accept automatically after page checks. | |
| Manual review only | Rely solely on opening and visually approving the PDF. | |

**User's choice:** Checks + final approval
**Notes:** The official output is one combined PDF.

---

## Check workbook

### Row grain and layout

| Option | Description | Selected |
|--------|-------------|----------|
| Separate tidy sheets | Use `Theo lý trình` for station rows and `Khoảng AEA` for from/to, length, A1, A2, and volume; put concise totals at the top. | ✓ |
| One flat sheet | Put interval values on the ending-station row beside station data. | |
| Mirror source book | Copy the ragged layout of `Chi tiet KL DAP NEN theo MC.xlsx`. | |

**User's choice:** Separate tidy sheets
**Notes:** Station and interval quantities keep distinct row semantics.

### Lift detail

| Option | Description | Selected |
|--------|-------------|----------|
| Component rows | Add `Lớp K`, one row per station/lift/component with class, index, side, thicknesses, widths, area, flags, warnings, and approval identity. | ✓ |
| Lift totals | Use one summed row per station/lift. | |
| Class totals only | Show only total K95 and K98 area per station. | |

**User's choice:** Component rows
**Notes:** The workbook exposes the same component detail used by layer-specific dossier rows.

### Formula role

| Option | Description | Selected |
|--------|-------------|----------|
| Values + check formulas | Keep core values authoritative and add adjacent labeled formulas for simple AEA/delta checks. | ✓ |
| Core values only | Write fixed values and status/provenance columns with no formulas. | |
| Excel-calculated values | Use workbook formulas as the primary quantity values. | |

**User's choice:** Values + check formulas
**Notes:** Checking formulas never feed accepted quantities.

### Paused-run behavior

| Option | Description | Selected |
|--------|-------------|----------|
| Draft with all rows | Generate a visibly marked DRAFT workbook with every requested row, status, warning, mismatch, and exclusion while blocking accepted totals and XLSM/PDF. | ✓ |
| Only after approval | Generate only after all gates pass. | |
| Approved rows only | Generate early but omit unresolved/excluded rows. | |

**User's choice:** Draft with all rows
**Notes:** The checking workbook helps resolve blockers without licensing official dossier output.

---

## Claude's Discretion

- Exact CLI and internal symbol names.
- Exact persisted schemas/names for template maps, fingerprints, manifests, approval tokens, and cell-difference reports.
- Simple styling and filtering details for the checking workbook and compact PDF preview.
- Staging directory naming and atomic promotion mechanics within the source/output safety constraints.

## Deferred Ideas

None — discussion stayed within Phase 5 scope.
