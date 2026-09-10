# API Coverage — Phase 9

No external API integration: phase 9 extracts evidence from local PDF/XLSX files with pinned pymupdf 1.28.2 and openpyxl 3.1.5 in `kcs_core`; extends the project's own local KCS MCP stdio server (`src/kcs_mcp`).

No third-party HTTP/cloud service, remote SDK, OAuth, or webhook is consumed. MCP stays on the existing `mcp[cli]>=1.17,<2` pin. This phase installs no packages.