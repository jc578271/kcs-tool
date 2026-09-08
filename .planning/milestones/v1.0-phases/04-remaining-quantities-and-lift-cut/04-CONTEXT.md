# Phase 4: Remaining Quantities and Lift Cut - Context

**Gathered:** 2026-09-02
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 4 starts from a Phase 3 run whose source hashes, section summaries, units, role picks, topology, K-region identities, and approval tokens are valid. It reconciles per-station **nền** quantities against BVTC and prior nền lots, identifies the explicitly selected K-regions belonging to the current lot, and exposes the balance before the current lot, the current-lot quantity, and the balance after it. Approved per-station series continue through the existing full-precision AEA path for the requested range.

The phase also generates K95/K98 lift geometry from a user-confirmed upper reference, a sample-derived approved lift profile, a confirmed centerline, and a confirmed fill envelope. It produces an inspectable preview and, only after section approvals plus a final range approval, allows AutoCAD to write one new annotated DWG copy.

This phase does not mix shoulder (lề) quantities into nền, fill XLSM/PDF dossiers, build the Phase 6 audit/MCP pack, ingest PDF/images, process other earthwork categories, or alter any source file.

</domain>

<decisions>
## Implementation Decisions

### Remaining nền quantities
- **D-01:** At each station, recompute the pre-current balance as `BVTC nền - sum(prior nền lots)`. Independently compare the reconstructed result with the workbook's `Tổng NT` / `Còn lại` evidence. Any mismatch pauses at a named checkpoint; the workbook total is not silently trusted. Shoulder/lề columns are excluded from every operand and comparison.
- **D-02:** Results must show three distinct values rather than one ambiguous “còn lại”: `remaining_before_current`, `current_lot`, and `remaining_after_current`.
- **D-03:** The current-lot quantity comes only from the explicit set of already-approved `k_region` IDs that the user assigns to this lot. Do not treat every confirmed K-region in a section as current-lot work. The matching workbook current-lot column is corroboration and a reconciliation check, not an implicit selector.
- **D-04:** If `remaining_after_current` is negative, preserve the signed value and overrun magnitude, pause at that station, and require an explicit overrun approval before finalizing. Never clamp the balance to zero.

### Vertical lift partition
- **D-05:** The user confirms the upper reference line for each affected section (design or as-built as appropriate). Generate lifts from that line downward: K98 occupies the approved upper zone and K95 continues below it. Never infer the reference line from a CAD layer name alone.
- **D-06:** Keep full configured lift thicknesses while cutting downward. A non-divisible remainder becomes one separately identified bottom partial lift with its actual thickness shown; that partial lift requires approval before DWG write. Do not redistribute the remainder silently across all lifts.
- **D-07:** The K98-to-K95 transition is defined by an approved profile as either the approved K98 total depth or lift count from the upper reference; the remainder below is K95. Research must derive the actual sample rule before planning locks the profile values. Any run override is displayed explicitly before preview.
- **D-08:** One approved lift profile applies across the requested range. A section may have an explicit exception/override; an override changes the preview hash and invalidates that section's prior lift approval.

### Horizontal extent and components
- **D-09:** Every section needs a user-confirmed centerline/offset-zero reference before lateral limits are applied. Missing centerline data pauses the section; do not infer it from the midpoint of design endpoints.
- **D-10:** Store independent left and right distances from the confirmed centerline. They may share the same sample-derived default (the research evidence currently hints at `8.5`) but remain independently overridable for asymmetric sections.
- **D-11:** Left/right distances are maximum extents. Clip generated lift geometry to the confirmed valid fill envelope, record the actual achieved width on each side, and flag any shortfall for section approval. Never extend a lift outside the confirmed envelope merely to satisfy the configured width.
- **D-12:** If clipping produces disconnected left/right pieces, retain each as a stable component with side, area, and provenance. Sum only approved components and never bridge an empty gap to create one polygon.

### Preview, approval, and DWG commit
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and inherited contracts
- `.planning/ROADMAP.md` § "Phase 4: Remaining Quantities and Lift Cut" — Fixed goal, requirements, dependency, and success criteria.
- `.planning/REQUIREMENTS.md` § `QTY-04`, `LAY-01`, `LAY-02` — Nền-only reconciliation, configurable sample-derived lift geometry, preview/approval, and new-DWG-copy requirements.
- `.planning/PROJECT.md` § "Constraints" and "Key Decisions" — Source immutability, auditability, shared calculation core, Windows/AutoCAD host boundary, and K95/K98-only v1 scope.
- `.planning/phases/01-immutable-kcs-run/01-CONTEXT.md` — Run directory, source identity/hash guard, canonical station identity, and no-source-write contracts.
- `.planning/phases/02-golden-aea-quantities/02-CONTEXT.md` — Explicit area-series mapping, full-precision Decimal arithmetic, actual station spacing, interpolation, AEA, and report rounding contracts.
- `.planning/phases/03-confirmed-dwg-geometry/03-CONTEXT.md` — Confirmed source entities, stable K-region IDs, per-section approvals, component retention, exception behavior, and write gating inherited by this phase.
- `.claude/CLAUDE.md` — Authoritative stack and host/core split: pure Python/Shapely/Decimal core, AutoCAD MCP for native DWG output, and source files always read-only.

### Sample-derived guidance and failure modes
- `.planning/research/FEATURES.md` § `TS-14`–`TS-16` and `CP-05`–`CP-07` — Remaining-vs-BVTC/prior-lot behavior, configurable lift cut, preview, and approval checkpoints.
- `.planning/research/PITFALLS.md` § "Units", "Line semantics", "Topology", "Partial chainage ranges", and "Area sign, left/right, and overlap" — Required fail-closed geometry and quantity safeguards.
- `.planning/research/ARCHITECTURE.md` § "Polyline / Section / Layer" and "Layer generation" — `LayerGeom` provenance concept, current `Tong hop` clues, and preview-before-host-write sequence. Where this older research conflicts with `.claude/CLAUDE.md`, the project instruction wins.

### Canonical sample artifacts
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/Chi tiet KL DAP NEN theo MC.xlsx` — Per-station BVTC, prior-lot/current-lot, nền/lề, `Tổng NT`, and `Còn lại` evidence for QTY-04 reverse engineering.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/02 Dap nen K95/04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` — Representative K95 station/layer/quantity formulas and approved range behavior.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/03 Dap K98/04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm` — `Tong hop` evidence for K98 layer width/depth and representative K98 range behavior.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` — Native source drawing for verifying the sample's actual lift geometry and the final annotated-copy behavior; never modify this file.

No separate Phase 4 `SPEC.md` or ADR exists. The phase scope, decisions above, and verified sample artifacts are the authority.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/kcs_core/tabular.py`: explicit same-table station/series mapping can represent BVTC, each prior nền lot, current-lot corroboration, totals, and lề columns without a new spreadsheet parser; QTY-04 must add business-role validation rather than a second ingest path.
- `src/kcs_core/calc.py`: `compute_aea()` already owns actual station differences, off-cọc interpolation, full-precision interval math, and report rounding. Reconciled per-station series should feed this path instead of implementing another volume formula.
- `src/kcs_core/area.py`: `StationArea`, `compute_section_areas()`, `compute_areas()`, and `assert_writable()` already expose approved K-regions/components, omit excluded geometry, distinguish provisional results, and block writes when section approvals are incomplete.
- `src/kcs_core/profile.py`: `MappingProfile`, `confirm_section()`, and hash-based `token_valid()` provide the profile/approval pattern to reuse for lift-profile snapshots, per-section preview hashes, and invalidation after overrides.
- `src/kcs_core/cad.py`: `DxfModel`, stable CAD handles, `require_working_dxf()`, and `HOST_SEQUENCE` preserve the core/AutoCAD boundary. The core should emit approved geometry instructions; Antigravity/AutoCAD writes the native DWG copy.
- `src/kcs_core/result.py`: UTF-8 JSON writers, Decimal-as-string serialization, approval ledger behavior, and run-local artifact placement can be extended for reconciliation, lift profile, preview, and commit records.

### Established Patterns
- Validate the complete request, aggregate named errors, and never turn blank/missing/invalid data into zero or a partial approved total.
- Every source read starts with the existing hash guard; every generated artifact lives under the run tree; native DWG output is always a new path.
- Business rules stay in `kcs_core`; `src/kcs_cli/main.py` remains a thin `argparse` wrapper, and AutoCAD MCP remains externally orchestrated rather than nested.
- Approvals bind to content hashes. Any change to selected region IDs, reference lines, profile values, overrides, extents, clipping, or components must invalidate the affected downstream preview approval.
- Components and exceptions remain explicit. Disconnected geometry is retained and identified; no silent `make_valid`, gap bridge, clamp, or fallback is acceptable.

### Integration Points
- QTY-04 consumes `tabular.json`-style mapped workbook rows plus the explicit current-lot selection of approved K-region IDs from `summaries/*.json` / `areas.json`.
- Lift generation consumes the confirmed section summary, upper reference, centerline, valid fill envelope, profile snapshot, and section override; its output should remain a plain testable geometry/result model before any CAD host call.
- Section-level lift approvals should extend the existing append-only/hash-bound approval pattern; the final range approval should extend `assert_writable()` rather than create an independent write gate.
- Preview/result writers extend `src/kcs_core/result.py`; CLI commands extend the existing `_resolve_run()` and command-handler pattern in `src/kcs_cli/main.py`.
- The approved output package gives Phase 5 per-station/lift quantities and the annotated DWG copy, while Phase 6 later adds the full audit pack and MCP surface.

</code_context>

<specifics>
## Specific Ideas

- Treat the observed K98 `Tong hop` values (`8.5` half-width and approximately `1.275` depth/thickness per row) as research clues only. Verify units, formulas, row meaning, K98 count/depth, and whether values vary by station before turning them into profile defaults.
- A useful reconciliation row is: `station | BVTC nền | prior nền total | remaining before | selected current k_region IDs | current lot | remaining after | workbook expected | status`.
- A useful component label shape is `K98-L03-R t=<actual>` or `K95-L07-L t=<actual>`, with the complete stable component ID retained in metadata/result JSON.
- The preview should make target-versus-achieved left/right width and the bottom partial lift visually obvious, not bury them only in warnings.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 4-Remaining Quantities and Lift Cut*
*Context gathered: 2026-09-02*
