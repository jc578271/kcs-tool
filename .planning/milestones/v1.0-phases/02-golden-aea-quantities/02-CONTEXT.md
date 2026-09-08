# Phase 2: Golden AEA Quantities - Context

**Gathered:** 2026-08-28
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 2 reads user-mapped station/area columns from immutable CSV or XLSX sources already recorded in a Phase 1 run, normalizes those rows onto the existing canonical station identity, and computes average-end-area volumes for a requested chainage range using actual station differences.

It proves the quantity kernel against the representative K95 and K98 golden workbooks after the documented report-cell rounding policy. It does not read CAD geometry, infer areas from drawings, calculate prior-lot remaining quantities, cut K95/K98 lifts, write a DWG, or fill an XLSM dossier. Lift cutting remains Phase 4 after confirmed DWG geometry in Phase 3.

</domain>

<decisions>
## Implementation Decisions

### Tabular input contract
- **D-01:** Accept a tidy table with one station per row. The user explicitly maps the sheet, station column, and one or more area columns; do not auto-detect arbitrary repeated workbook blocks or build a template-specific parser in this phase.
- **D-02:** Supply the mapping for each import and persist the resolved mapping with the result. Do not add a reusable mapping-profile lifecycle yet.
- **D-03:** For XLSX formula cells, read the cached numeric result without opening or recalculating Excel. Preserve the source cell address and formula as provenance; a missing or non-numeric cached result is an import error.
- **D-04:** Ignore blank rows and sort valid rows by canonical metres. Coalesce duplicate canonical stations only when all selected area values agree, retaining provenance from every source row. Any conflicting duplicate or other invalid required value fails the whole import with all detected row errors; never compute a partial table.

### Requested range and interpolated boundaries
- **D-05:** When a requested start or end lies strictly between two known stations, linearly interpolate every selected area series at that exact chainage.
- **D-06:** Interpolation is allowed only inside the covered station domain. Never extrapolate beyond the first or last known station; report the missing boundary and available domain instead.
- **D-07:** Emit each interpolated boundary as a visible result row tagged `interpolated`, including both source stations, the interpolation ratio, and the full-precision derived area before the affected AEA interval rows.
- **D-08:** Treat a request as the closed range `[start, end]`, require `start < end`, and do not auto-swap reversed bounds. Every original or extra peg inside the range splits the AEA intervals; lengths always come from canonical metre differences.

### Area series
- **D-09:** One calculation may include one or more explicitly selected area columns. Compute each series independently over the same interval partition and return the series side by side; do not hard-code exactly `Thiết kế`, `Thực tế`, and `Nghiệm thu`.
- **D-10:** Give each selected series an explicit stable alias while preserving its original header, sheet, and column address. Example mapping: `accepted=H` with the original header `Nghiệm thu` retained as provenance.
- **D-11:** Numeric zero is a valid area; blank, missing, or non-numeric is not zero. If any selected series lacks a required area at any original or derived station, fail the whole calculation and report every affected station/series.
- **D-12:** All series in one calculation must come from the same table and share one station axis. Cross-sheet or cross-file joins are not part of Phase 2.

### Golden authority and rounding
- **D-13:** The mandatory golden authority is the displayed value of explicitly designated report cells in the approved K95/K98 workbooks. Preserve raw cached values and formulas for diagnostics, but a designated post-policy display mismatch is a failure even when raw values are numerically close.
- **D-14:** Keep station values, source areas, interpolated areas, interval lengths, interval volumes, and sums at full `Decimal` precision. Quantize only where an actual workbook formula such as `ROUND(...)` or a designated output cell policy requires it; never round implicitly before AEA or before summing.
- **D-15:** Research must derive the decimal places and tie behavior from the K95/K98 golden cells and lock them in a versioned golden profile. A normal run records the profile version and cannot choose an alternate precision or rounding mode ad hoc.
- **D-16:** Golden comparison is exact after applying the profile, with no float tolerance. A failure report identifies the source file, sheet/cell or station interval, expected display value, actual display value, full-precision operands, formula, and rounding policy so the first divergent step is visible.

### Claude's Discretion
- Exact CLI subcommand and option names, provided the CLI remains a thin wrapper over the shared core.
- The smallest on-disk JSON/CSV result shape and filenames under the existing run directory, provided every decision above is represented and `Decimal` values remain strings in JSON.
- Internal dataclass/module names, formula-cell cache loading mechanics, alias syntax, and the versioned golden-profile file format.
- Additional non-blocking warnings such as unusually large station gaps, provided actual station differences are still used and no missing area is invented.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and inherited contracts
- `.planning/ROADMAP.md` § "Phase 2: Golden AEA Quantities" — Fixed goal, requirements, success criteria, dependency, and phase boundary.
- `.planning/REQUIREMENTS.md` § `ING-04`, `QTY-01`, `QTY-02`, `QTY-03` — Tabular ingest, arbitrary ranges, actual station spacing, AEA, and post-policy golden parity.
- `.planning/PROJECT.md` § "Constraints" and "Key Decisions" — Source immutability, auditability, one calculation core, Windows locality, and approved-sample authority.
- `.planning/phases/01-immutable-kcs-run/01-CONTEXT.md` — Locked source hash guard, station normalization, original-text preservation, ambiguous-station handling, and run-directory contract inherited by this phase.

### Authoritative technical and sample-derived guidance
- `.claude/CLAUDE.md` — Approved stack and host/core boundaries; mandates `Decimal`, forbids builtin `round()`/float equality, permits openpyxl for read-only XLSX inspection, and forbids saving KCS XLSM with openpyxl.
- `.planning/research/FEATURES.md` § `TS-06`, `TS-10`–`TS-13`, `TS-22` — Tabulated input, end interpolation, unequal spacing, AEA method, rounding parity, and representative golden ranges.
- `.planning/research/PITFALLS.md` § "Pitfall 6" and "Pitfall 8" — Actual odd-length intervals, gap handling, Excel display-versus-ROUND behavior, and early-rounding failure modes.
- `.planning/research/ARCHITECTURE.md` § "Quantity" — Interval-owned volumes, full-precision `Decimal` quantities, one formula owner, and offline golden-test seam.

### Golden sample files
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/02 Dap nen K95/04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` — Representative K95 report cells and unequal intervals, including the `30763.93` extra peg.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/03 Dap K98/04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm` — Representative K98 report cells and odd intervals `13`, `3.11`, and `16.89` metres.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/Chi tiet KL DAP NEN theo MC.xlsx` — Existing per-station corroborating quantity data and evidence that stored source values may carry more precision than displayed values.

No separate Phase 2 `SPEC.md` or ADR exists.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/kcs_core/station.py`: `Station`, `Ambiguous`, `NamedPeg`, and `parse_station()` already provide original text, canonical `Decimal` metres, and fail-explicit station parsing.
- `src/kcs_core/run.py`: `verify_sources()` enforces the Phase 1 hash guard before source reads; `run.json` already records source path/type/hash and canonical station records.
- `src/kcs_cli/main.py`: established thin-`argparse` driver pattern; quantity commands should delegate all parsing and math to `kcs_core`.
- `tests/test_station.py` and the current pytest configuration: exact `Decimal` assertions and a small direct-test style suitable for AEA and golden fixtures.

### Established Patterns
- Validate the complete request before creating result artifacts and aggregate all detected errors instead of failing on the first row.
- Business logic lives in `kcs_core`; CLI code only converts arguments and prints results/errors.
- Preserve Vietnamese text with UTF-8, retain original user/source representations, and serialize quantitative `Decimal` values without float conversion.
- Sources remain read-only and are re-hashed before each later read; generated artifacts belong under the run tree.
- The project currently has no runtime dependencies, quantity abstraction, workbook mapper, or second calculation path to preserve.

### Integration Points
- Tabular ingest must locate the recorded CSV/XLSX source in `run.json` and call `verify_sources()` before opening it.
- The normalized station/series table and interval results become the offline input contract for Phase 3 geometry-derived areas and the numeric source for later dossier/audit phases.
- New CLI surface should follow the existing `build_parser()`/`args.func` pattern while calling the same core functions future MCP wrappers will use.
- Golden fixtures should be committed as compact, quantized JSON/CSV derived from the three canonical sample files; tests must not require Excel, AutoCAD, or the original binary workbooks at runtime.

</code_context>

<specifics>
## Specific Ideas

- Representative off-peg request discussed: `Km30+635–Km30+775`; it creates visible interpolated rows at both bounds and preserves intervening cọc, including `Km30+763.93`.
- Golden K95 evidence includes consecutive lengths `3.93 m` and `16.07 m`; K98 includes `13.00 m`, `3.11 m`, and `16.89 m`. No 20-metre grid assumption is allowed.
- A selected series should be inspectable as an alias/source pair such as `accepted=H` plus original header `Nghiệm thu`.
- Golden failures should lead directly to the first differing cell or interval rather than only reporting a blended total mismatch.

</specifics>

<deferred>
## Deferred Ideas

- K95/K98 lift-boundary generation, hatch/label preview, approval, and writing a new DWG copy remain in Phase 4 after Phase 3 confirms DWG geometry.

</deferred>

---

*Phase: 2-Golden AEA Quantities*
*Context gathered: 2026-08-28*
