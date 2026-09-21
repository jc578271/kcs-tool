# AGY MCP reload — live host-UI tool count versus the 84-tool source set

**Plan:** 13-16 Task 1 (phase 13-independent-acceptance-and-agy-e2e)
**Recorded:** 2026-09-21
**Gate:** blocking-human
**Requirement:** AGY-02
**Decisions executed:** D-07
**Resume of:** 13-11 Task 3 (which was itself a live session)

This file records this plan's own observation of the AGY MCP reload question. Every
unmeasured input is a NAMED GAP with the exact missing input and what would unblock
it. Nothing is reconstructed, nothing is inferred from a screenshot that does not
exist, and no filesystem count is upgraded into a host-UI observation.

---

## 1. The engineer's resume signal, verbatim

The engineer's complete reply to this resume of the Task 1 checkpoint was:

```
done not_observed

Xác nhận: không mở thêm process kcs thứ hai (chỉ có duy nhất 1 process kcs_mcp đang chạy dưới agy.exe PID 51140).
```

The decision token is `not_observed`. It is recorded here as typed — it is not the
integer `84`, not an approximation of one, and not a "count looks fine". No
paraphrase of it is used anywhere in this plan. The engineer also states that no
second `kcs` process was opened, and that the single `kcs_mcp` process runs under
`agy.exe` PID 51140.

## 2. Decision — the selector this plan reads

```
live_host_tool_count: not_observed
```

That line is the **only** selector this plan reads for the host-UI count. After the
`/mcp` reload the host UI did not present the tool list as an integer counter, so
this session's observation is `not_observed` — the same literal the engineer typed.

### Expected count, named beside it — NOT copied into the selector

| Measurement | Value | Source |
|-------------|-------|--------|
| `len(INTEGRATE_TOOLS)` — expected live tool count | **84** | `tests/test_kcs_mcp.py` |
| `@mcp.tool()` functions in `src/kcs_mcp/server.py` | **84** | AST walk over the decorator list |
| Server tool set == `INTEGRATE_TOOLS` | **True** | set comparison |
| Live host-UI tool count displayed | **not_observed** | the engineer's typed token, this session |

`INTEGRATE_TOOLS` is the **expectation**, not the observation. The 84 above is what
the source set says the host *should* show; `live_host_tool_count` is what the host
*actually showed*. They are recorded side by side precisely so the expectation is
never mistaken for the observation.

## 3. Prior-answer history (NOT the selector — nothing is inherited)

- `prior_answer_history:` 13-11 (2026-09-20) answered `not_observed` for
  `live_host_tool_count`. That is a history line, not this resume's decision.

The two answers agree, but agreement is **not** inheritance. This plan asked the
question separately, in its own checkpoint, and recorded only the answer it actually
received. `live_host_tool_count` is deliberately this plan's own key, and the prior
answer lives under `prior_answer_history` — a different key — so a stale
`not_observed` left in an old file can never be read as this session's answer.

Also history, not this session's business accept: the 13-11 throwaway `host_probe`
elicitation probe answered `cancel`. A `cancel` on a capability probe is **not** a
business approve and is not recorded as one here.

## 4. No second kcs MCP server

Independently re-verified read-only in this session (`Get-CimInstance Win32_Process`,
no writes, no server started, no MCP nested):

| Fact | Value |
|------|-------|
| `python.exe -m kcs_mcp` processes | **1** — PID `50360` |
| Parent process | PID `51140` = `agy.exe` (started 2026-09-20 16:17:52) |
| Launch command | `D:\cty566\kcs-tool\.venv\Scripts\python.exe -m kcs_mcp` |

This matches the engineer's statement character for character: exactly one `kcs_mcp`
process, under `agy.exe` PID 51140. No second `kcs` server was started for this
resume, and no second `kcs` server entry exists.

This is a **process fact**, not a tool count. It confirms the reload happened in the
one live server; it does not turn `not_observed` into an integer.

## 5. Cache freshness — a filesystem fact, not the live count

| Measurement | Count | Source |
|-------------|-------|--------|
| Cached tool schemas in CLI cache | **84** | `~/.gemini/antigravity-cli/mcp/kcs/*.json` — 84 `*.json` files, directory mtime `2026-09-20 16:17` |
| Cached tool schemas in IDE cache | **0** | `~/.gemini/antigravity/mcp/` has no `kcs/` directory at all |

The CLI cache holds one schema file per tool and is fresh against the 84-tool source
set. A cache directory of 84 json files is **not** the integer the host UI displays,
so it is not copied into `live_host_tool_count` — that key stays `not_observed`. A
cache count and a host-UI count are different measurements of different things; only
the second is AGY-02 evidence.

## 6. Conversation store paths

| Store | Path | `*.db` count | Newest |
|-------|------|--------------|--------|
| CLI host active | `C:\Users\ngleh\.gemini\antigravity-cli\conversations\` | 32 | `81aec12a-9acb-4819-bf20-9efee57319e4.db` (2.0M, `2026-09-21 10:52`) |
| IDE host baseline | `C:\Users\ngleh\.gemini\antigravity\conversations\` | 19 | `fc573953-8311-40ed-8804-f97c042e4e7e.db` (4.4M, `2026-07-28 14:31`) |

No conversation DB was copied, hashed, or committed in this task. Task 2 owns the
vector run's DB copy.

## 7. RESEARCH A1 / A2 — still named gaps

- **A1 (permissions):** unchanged from prior sessions; IDE-store steps carry
  `mcp <server>/<tool>` grant strings on `call_mcp_tool`, CLI-store steps recorded
  zero-length permission blobs. Not re-measured in this task.
- **A2 (screenshots):** no automated screenshot capture exists in the tool
  vocabulary. Host screenshots require human action at the host UI. Missing
  screenshots are named, not reconstructed.

## 8. What this file does NOT claim

- It does not claim an integer live host tool count was observed;
  `live_host_tool_count: not_observed`.
- It does not copy the filesystem cache count of 84 into `live_host_tool_count`.
- It does not treat the 13-11 throwaway `cancel` as a business approval.
- It does not cite unit tests or an independent MCP stdio client as AGY-02 host
  evidence.
- It does not close AGY-02: the vector walk and the scan case are Task 2 and Task 3,
  and remain open.
