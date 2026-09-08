# Phase 3 API Coverage

No external API integration: AutoCAD MCP is an external host orchestrated by Antigravity; this phase's core reads a working DXF via ezdxf and never opens DWG.

kcs-tool does not import AutoCAD MCP, does not nest MCP servers, and does not call host tools at runtime. The table below is the Antigravity-side host sequence that produces the working DXF `kcs_core.cad.parse_dxf` consumes.

AutoCAD MCP v3.1 exposes eight consolidated tools (`drawing`, `entity`, `layer`, `block`, `annotation`, `pid`, `view`, `system`) with operation dispatch.

## Host sequence (Antigravity only)

| Tool | Operation | Disposition | Reason |
|------|-----------|-------------|--------|
| drawing | open | INTEGRATE | Open the recorded source DWG. Never follow with an in-place save of that path. |
| drawing | get_variables | INTEGRATE | Read `INSUNITS` and `MEASUREMENT` for the unit census (D-09). |
| drawing | save_as_dxf | INTEGRATE | Write a **new** DXF under `<run>/work/`. This is the only CAD write in Phase 3. |
| entity | list | OPT-OUT | Core inventories entities via ezdxf on the working DXF. |
| layer | list | OPT-OUT | Core reads DXF layer/color/linetype tables via ezdxf. |
| drawing | save | OPT-OUT | In-place save of the source is forbidden (ING-03, T-03-01). Phase 4+ may save a **copy**. |
| drawing | create | OPT-OUT | Not ingest. |
| drawing | info | OPT-OUT | Census comes from the DXF header and tables after export. |
| drawing | plot_pdf | OPT-OUT | Not Phase 3; plot scale is not model-space scale. |
| drawing | purge | OPT-OUT | Would mutate the host drawing. |
| drawing | undo | OPT-OUT | Not ingest. |
| drawing | redo | OPT-OUT | Not ingest. |
| entity | create_line, create_circle, create_polyline, create_rectangle, create_arc, create_ellipse, create_mtext, create_hatch | OPT-OUT | Hatch/label output is Phase 4; ingest is read-only. |
| entity | copy, move, rotate, scale, mirror, offset, array, fillet, chamfer, erase | OPT-OUT | Must not mutate source geometry. |
| entity | count, get | OPT-OUT | Core reads the DXF. |
| layer | create, set_current, set_properties, freeze, thaw, lock, unlock | OPT-OUT | Must not mutate the source drawing. |
| block | * | OPT-OUT | Out of Phase 3 ingest scope. |
| annotation | * | OPT-OUT | Out of Phase 3 ingest scope. |
| pid | * | OPT-OUT | Unrelated P&ID surface. |
| view | * | OPT-OUT | Not ingest. |
| system | * | OPT-OUT | Not ingest. |
