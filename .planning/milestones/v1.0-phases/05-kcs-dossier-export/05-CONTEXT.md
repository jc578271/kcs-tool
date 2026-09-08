# Phase 5: KCS Dossier Export - Context

**Gathered:** 2026-09-02
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 5 starts from a Phase 4 run whose source hashes, quantity inputs, section/lift approvals, and requested K95 or K98 chainage range are known. It produces three new workbook-hosted artifacts for that one class/range: a per-station checking `.xlsx`, a cloned and filled KCS `.xlsm`, and one combined PDF of the template-defined official print set.

The checking workbook may be emitted early as a clearly marked draft so the user can resolve quantity or geometry issues. The official XLSM/PDF pair is produced only after template validation, mapped-cell fill, Excel recalculation, core-versus-workbook comparison, print-manifest approval, PDF checks, and final user approval. Source templates are never modified or overwritten.

This phase does not add the reconstructable audit pack or MCP/Antigravity driver parity from Phase 6, ingest PDF/images, create a generic form designer, combine the full Km30–Km32 package into one dossier, or support lề and other earthwork categories.

</domain>

<decisions>
## Implementation Decisions

### Cell authority and fill behavior
- **D-01:** `kcs_core` is the authority for final area and volume values. The XLSM is a presentation and independent cross-check projection, not a second calculation authority.
- **D-02:** Write only explicitly mapped writable input/identity cells in the cloned XLSM. Preserve all mapped derived formulas, VBA, names, controls, styles, and print metadata, then run a full Excel recalculation.
- **D-03:** Compare every mapped derived result after recalculation, including per-station areas, interval lengths/volumes, and printed totals. Apply the documented precision/rounding policy for each mapped cell and report the first difference plus all remaining mapped differences. Totals-only comparison is insufficient.
- **D-04:** Before filling a repurposed template, clear only mapped writable input cells outside the requested station/lift rows. Never clear formula/style regions. After recalculation, verify that no stale sample row remains in mapped results or the print set.
- **D-05:** Any mapped core-versus-Excel difference blocks the accepted XLSM and PDF. Keep a clearly non-final diagnostic clone in staging plus a cell-by-cell difference report; do not promote that workbook or create an official PDF from it.

### Template selection and compatibility
- **D-06:** If exactly one template matches the requested K class and range, select it automatically. If no exact match or multiple candidates exist, present only compatible same-class templates and require an explicit selection; never silently choose the nearest range.
- **D-07:** A same-class template may be repurposed for an arbitrary range only when it passes structural validation and has enough station/lift capacity. Rewrite only mapped range/project identity and mapped inputs.
- **D-08:** Template compatibility is fail-closed. Validate the expected K95/K98 class, required sheets, writable mappings, mapped formulas, defined names, print areas, VBA/control package parts, and row/lift capacity. Report every detected mismatch and require another template; there is no human override for a structurally incompatible workbook.
- **D-09:** Name the accepted XLSM/PDF pair using the selected template's dossier/đợt-style prefix with its range replaced by the requested original station labels. The pair uses the same stem and never overwrites an existing path.

### PDF print set
- **D-10:** The selected template's own print-control list and order (`Danh mục In`, `In HS`, `code in`, or the sample-derived equivalent) is authoritative. Do not print all visible sheets and do not maintain a guessed universal K95/K98 sheet list.
- **D-11:** Before PDF creation, present one page manifest containing ordered sheet names, effective print areas, expected page counts, paper/orientation settings, and warnings. A user approval bound to that manifest is required before export.
- **D-12:** A listed sheet with a missing/invalid print area or an unexpectedly blank rendered page blocks export. Retain the staged XLSM, identify the exact sheet/problem, and require correction plus a new manifest approval; never silently omit the sheet.
- **D-13:** Produce one combined PDF. Before promotion, verify its page count/order against the approved manifest and reject empty pages, then show a compact PDF preview and require final user approval.

### Per-station checking workbook
- **D-14:** Generate a plain `.xlsx` with separate tidy sheets: `Theo lý trình` for one row per station and `Khoảng AEA` for from/to station, actual interval length, A1, A2, and interval volume. Put concise range/class totals at the top rather than mixing station and interval grain in one row shape.
- **D-15:** Add a `Lớp K` sheet with one row per station/lift/component. Include K class, lift index, side, configured and actual thickness, target and achieved width, area, partial/clipped flags, warnings, and the approval/component identity needed to trace the row back to Phase 4.
- **D-16:** Core-produced values are authoritative in the checking workbook. Add adjacent, clearly labeled Excel check formulas for simple AEA and difference checks; those formulas must not feed the accepted values or become another calculation path.
- **D-17:** The checking workbook may be generated while the run is paused. Mark it visibly as `DRAFT`, include every requested station/component plus status, warning, mismatch, and exclusion rows, and leave accepted totals unavailable. Unresolved rows continue to block official XLSM/PDF export.

### Claude's Discretion
- Exact CLI subcommand/option names and internal module/function names, provided the CLI remains a thin wrapper over the shared core and Excel COM boundary.
- Exact schema and filename for the template map, structural fingerprint, print manifest, approval token, and cell-difference report, provided they are persisted, inspectable, and content-bound where approval is required.
- Exact styling of the generated checking workbook and compact PDF preview. Keep it simple, readable, filterable, and visibly distinguish `DRAFT`, warnings, exclusions, core values, and check-formula deltas.
- Exact staging directory names and promotion mechanics, provided source paths and existing outputs are never overwritten and non-final artifacts cannot be mistaken for accepted dossiers.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and inherited contracts
- `.planning/ROADMAP.md` § "Phase 5: KCS Dossier Export" — Fixed goal, dependency, requirements, success criteria, and one-range output boundary.
- `.planning/REQUIREMENTS.md` § `DOC-01`, `DOC-02`, `DOC-03` — Required XLSM clone/fill preservation, print-area PDF, and per-station checking workbook.
- `.planning/PROJECT.md` § "Constraints" and "Key Decisions" — Source immutability, auditability, Excel compatibility, K95/K98-only scope, and same-core requirement.
- `.planning/phases/02-golden-aea-quantities/02-CONTEXT.md` — Inherited full-precision Decimal, actual station spacing, AEA, interpolation, report rounding, and exact golden-comparison contracts.
- `.planning/phases/03-confirmed-dwg-geometry/03-CONTEXT.md` — Inherited approved/excluded section semantics, stable geometry/component identities, and hash-bound review behavior.
- `.planning/phases/04-remaining-quantities-and-lift-cut/04-CONTEXT.md` — Immediate inputs: nền-only remaining rows, current-lot K-region selection, per-lift components, preview hashes, and final range gate.
- `.claude/CLAUDE.md` — Authoritative host/core split: byte-copy XLSM, use Excel COM for fill/recalc/PDF, openpyxl only for the new checking XLSX, preserve macros/ActiveX/OLE/print settings, and never update external links.

### Sample-derived guidance and failure modes
- `.planning/research/FEATURES.md` § `TS-17`–`TS-20`, `TS-26`, `CP-08`, `CP-09` — One dossier per range, live print-set shape, package preservation, PDF gate, and checking-workbook grain.
- `.planning/research/PITFALLS.md` § "Pitfall 8", "Pitfall 13", and "Pitfall 14" — Rounding-stage traps, XLSM package corruption, stale/random template data, and incorrect whole-workbook PDF export.
- `.planning/research/STACK.md` § "If filling K95/K98 XLSM" — Required `shutil.copy2` plus Excel COM `CalculateFull`/`ExportAsFixedFormat` path and prohibition on openpyxl XLSM saves.
- `.planning/research/ARCHITECTURE.md` § "Pattern 3: Copy-fill workbook" and "Dossier" flow — Mapped-cell projection from core artifacts, formula ownership, and preview-before-commit gate.

### Canonical sample artifacts
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/02 Dap nen K95/04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` — Representative K95 package structure, formula/defined-name/print-list mapping, and accepted range output.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/03 Dap K98/04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm` — Representative macro-bearing K98 package and its K98-specific sheet/print structure.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/Chi tiet KL DAP NEN theo MC.xlsx` — Familiar per-station checking grain and nền/prior/current/remaining corroboration fields; do not copy its ragged layout blindly.

No separate Phase 5 `SPEC.md` or ADR exists. The phase scope, decisions above, inherited contexts, and verified sample artifacts are the authority.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/kcs_core/result.py`: existing UTF-8 JSON writers and loaders expose `areas.json`, `remaining.json`, `remaining_volume.json`, lift profiles/previews, approval ledgers, and Decimal-as-string conventions that the dossier projection can consume.
- `src/kcs_core/reconcile.py`: `ReconcileRow` and the existing three-series AEA reuse provide station-grain BVTC/prior/current/remaining values without another quantity formula.
- `src/kcs_core/lift.py`: canonical preview components already contain class, lift index, side, thicknesses, widths, area, partial/clipped status, warnings, geometry, and stable component IDs for the `Lớp K` sheet.
- `src/kcs_core/tabular.py`: established workbook-reading and explicit mapping patterns can inform cell maps; openpyxl remains suitable only for creating the new plain `.xlsx`, never for saving the dossier `.xlsm`.
- `src/kcs_cli/main.py`: existing `_resolve_run()` plus thin `argparse` handlers are the integration pattern for dossier/check/export commands.

### Established Patterns
- Every source read starts with `verify_sources()`; generated artifacts stay under the run tree and existing/source paths are never overwritten.
- Business and validation rules live in `kcs_core`; CLI handlers only parse arguments, call core functions, and print result paths/errors.
- Quantities retain full Decimal precision and only use the locked Excel-compatible report policy at designated output cells.
- Approval tokens bind to canonical content hashes. A changed mapped payload or print manifest must invalidate the corresponding approval rather than reuse stale consent.
- Failures remain explicit and inspectable: missing data never becomes zero, excluded geometry never enters approved totals, and paused runs cannot license official writes.

### Integration Points
- The checking workbook consumes `run.json`, `areas.json`, `remaining.json`, `remaining_volume.json`, and `previews/*.json`; it should not re-read geometry or recompute AEA independently.
- XLSM fill consumes the same approved core projection plus a validated template/cell map. Excel COM owns native workbook open/write/recalculate/save and `ExportAsFixedFormat`; the core owns what values are permitted and how results are compared.
- Existing Phase 3/4 approval ledgers and range gate remain prerequisites for accepted dossier output. Draft checking XLSX generation is the deliberate exception defined by D-17.
- Phase 6 can later incorporate the template fingerprint, cell diff, manifest approvals, and accepted output hashes into the full audit pack and expose the same core operations over MCP.

</code_context>

<specifics>
## Specific Ideas

- The sample K95 workbook has 19 sheets and the K98 workbook has 20; both include working/data sheets that must not leak into the PDF merely because they are visible.
- Print-control clues to reverse-engineer include `Danh mục In`, `In HS`, and `code in`; K95/K98 differ (`BIA1` versus the additional `BIAN` in K98), so the template list wins over a guessed universal list.
- The checking workbook's intended visible sheets are `Theo lý trình`, `Khoảng AEA`, and `Lớp K`; it is a clean generated workbook, not a clone of the ragged source quantity book.
- A failed workbook is retained only as a clearly non-final staged diagnostic alongside a mapped cell-difference report.
- Accepted XLSM and PDF share a template-style stem carrying the requested original station labels and preserve the selected template's dossier/đợt naming convention.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 5-KCS Dossier Export*
*Context gathered: 2026-09-02*
