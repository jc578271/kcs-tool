# AGY MCP cache freshness and the throwaway elicitation

**Plan:** 13-07 Task 1 (phase 13-independent-acceptance-and-agy-e2e)
**Recorded:** 2026-09-20
**Gate:** blocking-human
**Requirement:** AGY-02

This file records what was measured on this machine for the MCP cache question and
what was **not** obtainable. Every unmeasured input is a NAMED GAP with the exact
missing input and what would unblock it. Nothing here is reconstructed and nothing
is inferred from a screenshot that does not exist.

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
`kcs` server entry exists in the registry, and no `kcs_mcp` process was started by
this plan.

---

## 2. Cache freshness — STALE, and by exactly 26 tools

| Measurement | Count | Source |
|-------------|-------|--------|
| Cached tool schemas on disk | **58** | `C:\Users\ngleh\.gemini\antigravity-cli\mcp\kcs\*.json` |
| `@mcp.tool()` functions in `src/kcs_mcp/server.py` | **84** | AST walk over the decorator list |
| `len(INTEGRATE_TOOLS)` in `tests/test_kcs_mcp.py` | **84** | AST literal length |
| Server tool set == `INTEGRATE_TOOLS` | **True** | set comparison |

**The cache is stale: 58 cached against 84 live.** Every cache file carries the same
mtime — `2026-09-14 23:09` — so the host last refreshed this server's tool list on
2026-09-14 and has not refreshed it since. This is RESEARCH Pitfall 4, now measured
rather than predicted, and the missing set is exact:

```
culvert_convention_units   culvert_output_build       culvert_output_export
culvert_output_release     culvert_purchase_compute   culvert_reconcile_adjust
culvert_reconcile_approve  culvert_reconcile_propose  culvert_reference_close
culvert_reference_verify   culvert_rule_approve       culvert_rule_discover_kgm
culvert_rule_propose       culvert_takeoff_approve    culvert_takeoff_compute
culvert_takeoff_edit       culvert_takeoff_exclusions culvert_takeoff_propose
eval_catalog               eval_designate             eval_gold_sheet
eval_host_log              eval_lock                  eval_parity
eval_report                eval_score
```

Nothing is cached that no longer exists (`cached - source` is empty), so the cache is
purely behind, not polluted. An AGY session that reuses this cache cannot see any
Phase 11, 12 or 13 tool — including `culvert_reference_verify`, which the EVAL-03 leg
of Task 2 needs, and `eval_host_log` / `eval_parity`, which the D-08 parity leg needs.

### Named gap — the LIVE host tool count was not obtained

**Missing input:** the tool count the AGY host itself displays after an MCP reload.
**Why it is missing:** no AGY session was driven from this environment. The plan's
Task 1 asks a human to reload MCP in AGY and read the count off the host; that
human/host action did not happen, and counting the cache or the source is **not** the
same measurement.
**What was measured instead (and is labelled as such):** the 58 cached schemas on
disk and the 84 source-derived tools. Both are file facts, not host observations.
**What would unblock it:** open AGY, run the `/mcp` reload (S1 of
`08-carryover-gates-and-agy-tracer/evidence/AGY-session-checklist.md`), and record the
live tool count the host shows. A count of 58 confirms the stale cache is what the
host is still serving; a count of 84 confirms the reload took.

A stale cache is the named gap here. It was **not** hidden by starting a second `kcs`
MCP server, and no reload was attempted from this checkout.

---

## 3. Throwaway elicitation — NAMED GAP

**Missing input:** one throwaway `host_probe` (or throwaway pending checkpoint) run
live in AGY with the engineer responding, so the host's real action can be read off.
**Why it is missing:** the same absent session. An elicitation result is a host fact;
it cannot be produced, replayed or simulated from here.
**Unblock:** run one throwaway `host_probe` in AGY (S4 of the Phase 08 checklist) and
record the form the host renders — or its absence — verbatim.

### The historical observation, kept separate

`runs/20260909-162008-agy-01-tracer/host_probe.json` records, from **2026-09-09**:

```json
{
  "at": "2026-09-09T16:21:16.179278+07:00",
  "elicitation": "cancel",
  "client": { "declared_by_client": true }
}
```

This is quoted as **history, never as this plan's observation**. It says the host
declared elicitation support and the probe round-trip ended in `cancel`. Per the
inherited contract and Phase 13 D-05 that `cancel` is **not** an `accept`, and a probe
`cancel` is **not** a business approve. This plan did not re-run the probe, so the
2026-09-20 action is unknown.

The three possible recorded actions are therefore: `accept` (not observed), `cancel`
(observed 2026-09-09 only), `error` (not observed). This plan adds no new observation
to any of them.

**Gap token: `elicitation_not_observed`.** The task's acceptance criterion "throwaway
elicit action is one of accept, cancel, error" is therefore **not met**, and this
token is what a verifier should read instead of a fabricated action. What would
satisfy it: one throwaway `host_probe` in AGY with the engineer responding, recorded
verbatim. Until then the honest value is that the host's 2026-09-20 action is unknown.

---

## 4. Conversation store paths and what they hold

Two separate stores exist. They are different hosts and must not be conflated.

| Store | Path | `*.db` count |
|-------|------|--------------|
| CLI host | `C:\Users\ngleh\.gemini\antigravity-cli\conversations\` | 30 |
| IDE host | `C:\Users\ngleh\.gemini\antigravity\conversations\` | 19 |

A read-only scan of every `steps.step_payload` in both stores for the
`call_mcp_tool` marker plus `"ServerName":"kcs"` found **exactly three** CLI-store
conversations holding `kcs` MCP calls, and none in the IDE store:

| Conversation DB | kcs call rows | Tools recorded |
|-----------------|---------------|----------------|
| `5d380689-e1e5-48b9-9725-9130101c5668.db` | 16 | `pending`, `start`, `check`, `pdf_pages`, `pdf_regions`, `pdf_calibration_propose`, `host_probe` |
| `27bc83a9-fff8-4a8a-b506-ccd50b9ae7f4.db` | 8 | `start`, `lift_preview`, `lift_approve_section`, `lift_approve_range` |
| `1d0e09f3-6ccc-4ca5-927f-6a61aedbfd34.db` | 2 | `pdf_calibration_approve` |

All three are **earthwork tracer / D-16 UAT sessions from 2026-09-06..09**. None is a
Phase 13 vector run and none is a culvert run. They are cited here only as the reachable
host-store paths and as the input the Task 2 extract was run against.

---

## 5. RESEARCH A1, refined by direct observation (surfaced, not dropped)

RESEARCH A1 claimed AGY does not record an Ask-mode permission grant for an MCP
`call_mcp_tool` step. A read-only scan of the `steps.permissions` blob in both stores
splits that claim:

- **CLI host — A1 holds in the observed sample.** The `kcs` call steps of
  `5d380689` (`idx` 64, 65, 70, 71, 74, 75, 90, 91, 103, 117, 120, 121, 126, 127,
  `step_type` 15 and 132) all carry a **zero-length** `permissions` blob. Across all
  30 CLI-store conversations, every non-empty `permissions` blob names only `command`,
  `read_file` or `write_file` — never `mcp`.
- **IDE host — A1 is falsified.** Six IDE-store steps that **are** `call_mcp_tool`
  steps (`step_type` 38, `call_mcp_tool` present in the payload) carry a permission
  string of the form `mcp <server>/<tool>`:
  `excel-mcp/get_workbook_metadata`, `word-mcp/get_document_text`,
  `excel-mcp/read_data_from_excel`, `autocad-mcp/drawing`, `autocad-mcp/system`,
  `civil3d-mcp/civil3d_health`.

So the host **can** persist an MCP tool grant alongside the call, and the IDE host
store is where it does. That does not make the CLI host's `kcs` approvals evidenced —
no `kcs` grant was found in either store — but it changes A1 from "the host has no such
record" to "the CLI host wrote none in the observed sample; the IDE host does". It is a
capability finding with a real unblock path: an E2E driven in the **IDE** host could
yield a host-originated permission record, which the CLI host has not produced.

No causality is claimed for why the CLI store is empty; only the observation is
recorded.

---

## 6. RESEARCH A2 — screenshot capability

Unchanged and still an assumption. No capture tool was observed in either host's
recorded tool vocabulary, and no screenshot exists for this plan. The screenshot half
of D-07 remains a human action, and Task 2's S-marks are named gaps, not images.

---

## 7. What this file does NOT claim

- It does not claim an AGY reload happened. The cache on disk is still the
  2026-09-14 one.
- It does not claim the host answered anything on 2026-09-20.
- It does not claim AGY-02 is evidenced. AGY-02 stays **pending_host_evidence**.
- It does not cite a unit test, an in-process MCP client or an stdio smoke as AGY-02
  evidence. The counts in section 2 are file facts and are labelled as such.
