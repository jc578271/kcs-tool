# AGY MCP cache freshness and the throwaway elicitation

**Plan:** 13-11 Task 3 (phase 13-independent-acceptance-and-agy-e2e)
**Recorded:** 2026-09-20
**Gate:** blocking-human
**Requirement:** AGY-02

This file records what was measured on this machine for the MCP cache question and
what was observed or named as a gap in this session. Every unmeasured input is a
NAMED GAP with the exact missing input and what would unblock it. Nothing here is
reconstructed and nothing is inferred from a screenshot that does not exist.

---

## 1. The host and its MCP configuration

| Fact | Value | How it was read |
|------|-------|-----------------|
| agy CLI binary | `C:/Users/ngleh/AppData/Local/agy/bin/agy` | `which agy` |
| agy version | `1.2.2` | `agy --version` |
| Live MCP server registry | 5 servers, `kcs` **enabled**, type `stdio` | `agy mcp list` |
| `kcs` launch command | `D:\cty566\kcs-tool\.venv\Scripts\python.exe -m kcs_mcp` | `agy mcp list` |
| Config file | `C:\Users\ngleh\.gemini\config\mcp_config.json` | read directly |

The `kcs` entry the host resolves matches `GEMINI.md` "Expected `mcpServers`"
**character for character** — same venv `python.exe`, same `-m kcs_mcp`. No second
`kcs` server entry exists in the registry, and no second `kcs_mcp` process was started.

---

## 2. Cache freshness and tool counts

| Measurement | Count | Source |
|-------------|-------|--------|
| Expected live tool count | **84** | `len(INTEGRATE_TOOLS)` in `tests/test_kcs_mcp.py:251` |
| `@mcp.tool()` functions in `src/kcs_mcp/server.py` | **84** | AST walk over the decorator list |
| Server tool set == `INTEGRATE_TOOLS` | **True** | set comparison |
| Cached tool schemas in CLI cache | **84** | `C:\Users\ngleh\.gemini\antigravity-cli\mcp\kcs\*.json` — 84 `*.json` files, every one written `2026-09-20 16:17` |
| Cached tool schemas in IDE cache | **0** | `C:\Users\ngleh\.gemini\antigravity\mcp\` (no `kcs/` dir) |
| Live host tool count displayed | **not_observed** | host UI count not displayed as integer |

`live_host_tool_count: not_observed`

### Stale-cache baseline
- In `~/.gemini/antigravity/mcp/` (IDE cache baseline): holds `autocad-mcp/`, `civil3d-mcp/`, `excel-mcp/`, `word-mcp/` — no `kcs/` directory exists at all. Nothing `kcs` is cached in the IDE cache, so any `kcs` tool list seen in an IDE session is either live or a named gap. Never a second `kcs` server.
- In `~/.gemini/antigravity-cli/mcp/kcs/` (CLI cache): **84** cached schemas, all written `2026-09-20 16:17` — i.e. refreshed during this session's `/mcp reload`. That equals the **84** live tools in source, so the cache is fresh, not stale. This count is filesystem-derived from the cache directory; it does not upgrade the host-UI observation, which stays `live_host_tool_count: not_observed`.
- The live host tool count displayed after reload was `not_observed` (literal).

---

## 3. Throwaway elicitation — live host probe observation

In this live session on 2026-09-20T16:19:21, a throwaway `host_probe` was called via MCP on `runs/20260909-162008-agy-01-tracer`.

Recorded verbatim in `runs/20260909-162008-agy-01-tracer/host_probe.json`:
```json
{
  "at": "2026-09-20T16:19:21.907567+07:00",
  "elicitation": "cancel",
  "client": {
    "declared_by_client": true
  }
}
```

- **Throwaway host_probe outcome:** `cancel`
- **Host returned:** `cancel` (with `client.declared_by_client: true`)
- **Important constraint:** This is a throwaway elicitation probe only; it is **not** a business approve and must not be recorded as one.

---

## 4. Conversation store paths and baselines

Two separate stores exist:

| Store | Path | `*.db` count | Status |
|-------|------|--------------|--------|
| IDE host baseline | `C:\Users\ngleh\.gemini\antigravity\conversations\` | 19 | Newest is `fc573953-8311-40ed-8804-f97c042e4e7e.db` (4.4M) as of 16:06. No 20th file in IDE store. |
| CLI host active | `C:\Users\ngleh\.gemini\antigravity-cli\conversations\` | 32 | Active conversation DB: `81aec12a-9acb-4819-bf20-9efee57319e4.db` (this session). |

---

## 5. RESEARCH A1 / A2 observations

- **A1 (permissions):** Observed in earlier scan: IDE store steps carry `mcp <server>/<tool>` grant strings on `call_mcp_tool`; CLI store steps recorded zero-length permission blobs.
- **A2 (screenshots):** No automated screenshot capture exists in the tool vocabulary. Host screenshots require human action at the host UI. Missing screenshots are named, not reconstructed.

---

## 6. What this file does NOT claim

- It does not claim an integer live host tool count was observed; `live_host_tool_count: not_observed`.
- It does not treat the throwaway `cancel` as a business approval.
- It does not cite unit tests or stdio mocks as AGY-02 host evidence.
