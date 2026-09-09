# API Coverage — Phase 9

No external API integration: this phase extracts evidence from local PDF/XLSX files using already-installed pymupdf 1.28.2 and openpyxl 3.1.5 inside `kcs_core`. It extends the project's OWN local KCS MCP stdio server (`src/kcs_mcp`) with typed tools over shared `op_culvert_*` operations. No third-party HTTP/cloud service, remote SDK, OAuth, or webhook is consumed.

pymupdf/openpyxl are pinned `[project]` dependencies (human-approved in earlier phases). MCP stays on the existing `mcp[cli]>=1.17,<2` pin. This phase installs no packages.
