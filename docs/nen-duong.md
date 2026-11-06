# Nền đường K95/K98 — confirmed sections, quantities, and dossiers

The shared calculation path is `kcs_core`, used by both the CLI and MCP. Keep source geometry, numeric rules, human decisions, and dossier writes traceable to the selected workspace.

## Confirm geometry before calculating

- Keep source drawings and workbooks read-only. For native DWG, use the approved AutoCAD MCP path to export a work copy to DXF; do not ask `ezdxf` to read DWG or save over the source.
- Treat PDF/vector/raster extraction as a proposal. A person must confirm scale, stationing, elevations, selected lines, layer boundaries, and which design/as-built/ground geometry is authoritative before it is used for quantities.
- Validate polygon geometry before area operations. Surface invalidity and ambiguous or crossing boundaries for review; do not silently repair or choose a candidate as engineering truth.
- Record the source file and entity/sheet/page locator, selected geometry, units, configuration version, and every human confirmation.

## Area, volume, and layer decisions

Use the shared geometry and quantity implementation; do not build a second calculation path in a spreadsheet or throwaway script. Keep quantity arithmetic in `Decimal`, preserve the established rounding mode/precision, and compare against committed golden results after the same quantization.

For confirmed adjacent sections, use the approved average-end-area method and the measured station interval. Record both section areas, interval, formula, units, rounding, and resulting volume so each total can be recomputed. Do not substitute a corridor/surface volume engine or infer a section where source geometry is missing.

K95 and K98 layer cuts depend on the confirmed boundary and approved layer rules. Present a preview and the source geometry/areas before cutting a lift. A proposed cut is not an approval: require the recorded human lift decision before promoting or exporting it. Preserve the reason and evidence for overrides, holds, and rejected proposals.

## Audit and dossier output

Each result should identify its inputs, selected lines, formula, interpolation or interval, rounding, configuration, and approval decision. Keep intermediate results and per-section differences so a mismatch is localized rather than hidden in a final total.

For a KCS `.xlsm` dossier, copy the workspace's approved template to a new run-owned output. Use Excel COM to write only mapped values, recalculate, save as `.xlsm`, and export using the template's print settings. `openpyxl` may inspect a KCS template but must not save it. Verify mapped-cell differences, required macro/ActiveX/template parts, and source immutability; preserve the audit and approval artifacts with the run.
