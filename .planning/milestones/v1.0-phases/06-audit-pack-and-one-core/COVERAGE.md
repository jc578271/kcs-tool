# Phase 6 API coverage — KCS MCP typed tools

No remote HTTP API. The detector may fire on "MCP"; this matrix is the FastMCP 1.x stdio tool surface (D-09). Each tool calls one `kcs_core.ops.op_*` and returns the D-10 envelope as a JSON string. Antigravity orchestrates AutoCAD MCP and Excel COM separately.

## Coverage matrix

| Capability | Decision | Reason |
|------------|----------|--------|
| `start` | INTEGRATE | Existing `kcs start` (RUN-01, D-09) |
| `check` | INTEGRATE | Existing `kcs check` |
| `ingest` | INTEGRATE | Existing `kcs ingest` |
| `volume` | INTEGRATE | Existing `kcs volume` |
| `discover` | INTEGRATE | Existing `kcs discover` |
| `confirm` | INTEGRATE | Existing `kcs confirm` |
| `repair_propose` | INTEGRATE | D-11 split from `kcs repair --propose` |
| `repair_accept` | INTEGRATE | D-11 split from `kcs repair --accept` |
| `repair_reject` | INTEGRATE | D-11 split from `kcs repair --reject` |
| `areas` | INTEGRATE | Existing `kcs areas` |
| `remaining` | INTEGRATE | Existing `kcs remaining` |
| `lift_preview` | INTEGRATE | D-11 proposal; `kcs lift --preview` |
| `lift_approve_section` | INTEGRATE | D-11 approval; `kcs lift --approve-section` |
| `lift_approve_range` | INTEGRATE | D-11 approval; `kcs lift --approve-range` |
| `lift_commit` | INTEGRATE | Official DWG instruction; `kcs lift --commit` |
| `dossier_checking` | INTEGRATE | `kcs dossier --checking` |
| `dossier_select` | INTEGRATE | `kcs dossier --select` |
| `dossier_fill` | INTEGRATE | Staging fill; `kcs dossier --fill` |
| `dossier_manifest` | INTEGRATE | D-11 proposal; `kcs dossier --manifest` |
| `dossier_approve_manifest` | INTEGRATE | D-11 approval |
| `dossier_pdf` | INTEGRATE | Staging PDF; `kcs dossier --pdf` |
| `dossier_approve_pdf` | INTEGRATE | D-11 approval + pair promotion |
| `verify_golden` | INTEGRATE | AUD-02 / D-05 explicit verification |
| `audit_export` | INTEGRATE | AUD-01 draft or accepted pack |
| Nested AutoCAD MCP calls | OPT-OUT | CLAUDE.md: Antigravity orchestrates hosts; KCS MCP must not nest |
| Nested Excel MCP / COM-from-MCP | OPT-OUT | Same host split; Excel COM stays in `kcs_core.office` |
| Generic `operation` + payload dispatcher | OPT-OUT | Forbidden by D-09 |
| `parse_station` as an MCP tool | OPT-OUT | CLI utility only; not in D-09 business operations |
| mcp 2.x `MCPServer` | OPT-OUT | Pin `mcp[cli]>=1.17,<2` (GP-7) |

## Notes

- Tool names follow CLI vocabulary (CONTEXT discretion / RESEARCH A4).
- Return type is `str` (`json.dumps(envelope, ensure_ascii=False)`) to avoid FastMCP/pydantic coercion of Decimal dicts (GP-5).
- Stdio owns stdout; logging goes to stderr (GP-6).
