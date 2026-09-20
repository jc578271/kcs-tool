---
phase: 13-independent-acceptance-and-agy-e2e
plan: 11
subsystem: evaluation
tags: [eval, acceptance, agy-02, run-02, d10, d15, wr-01, host-log, envelope, parity, mcp-cache, live-session, pending-host-evidence, named-gap]
status: complete

# Dependency graph
requires:
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-07: evidence/AGY-vector.md section 2a — the envelope:null finding with error/impact/fix/retest, and the Phase 08 earthwork extract evidence/AGY-host-log-5d380689.json"
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-09: evidence/D-01-sources.md — D-01 recorded as none, so no independent vector hold-out and no real clear-scan case exist"
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-05: the elicitation contract (host_probe) that eval_lock/_elicited_evidence rides on"
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "the shared kcs_core.ops surface that CLI and MCP both call — RUN-02's single-numeric-path contract"
provides:
  - "src/kcs_core/eval.py: requirement_rows derives AGY-02 from run/eval/host_log.json and RUN-02 from run/eval/parity.json instead of hardcoding not_measured (WR-01, D-10)"
  - "src/kcs_core/eval.py: extract_host_log forward-scans for the first printable object carrying a status key, per the engineer's D-15 apply-scan decision"
  - "src/kcs_core/ops.py: op_eval_parity persists run/eval/parity.json (match, diverging_step, n_steps, steps) via the dossier atomic writer"
  - "evidence/D-15-envelope.md: the engineer's apply-scan decision with the 13-07 error/impact/fix/retest block copied forward"
  - "evidence/AGY-mcp-cache.md, AGY-vector.md, AGY-scan.md: this session's live observations and newly observed named gaps, all headed Plan 13-11"
  - "This session's honest negative: AGY-02 stays pending_host_evidence — a live host_log exists but neither the vector walk nor the scan case ran"
affects: [AGY-02, RUN-02, gsd-verify-work, milestone acceptance]

actuals:
  tokens: 15000
  tasks: 3
  commits: 3
  plan_head_before: dff3b00a556a5e3c4cf9b926d7ea8b6b5fa9ccf0

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "A D-10 cell is derived from an artefact on disk (host_log.json / parity.json), never from a run id string or a test result; the artefact's existence sets pending_host_evidence and can never set measured_pass"
    - "An extract defect found by a prior plan (13-07 envelope:null) is fixed only after the engineer's explicit D-15 choice, and the fix stays inside one step's printable object list"
    - "A filesystem-derived measurement never upgrades a host-UI observation: a fresh cache directory does not become a displayed tool count"

# File tracking
key-files:
  created:
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-15-envelope.md
    - .planning/phases/13-independent-acceptance-and-agy-e2e/13-11-SUMMARY.md
  modified:
    - src/kcs_core/eval.py
    - src/kcs_core/ops.py
    - tests/test_eval.py
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md
    - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-scan.md
    - .planning/ROADMAP.md
    - .planning/STATE.md

decisions:
  - "D-15 resolved as apply-scan: extract_host_log now walks forward to the first printable dict with a status key, so the D-08 parity table can read host envelopes; the scan stays inside the same step's printable list"
  - "run/eval/parity.json is persisted only on the compared-lists path; a missing-lists pause keeps the file absent so RUN-02 reads not_measured rather than a fabricated pending"
  - "AGY-02 remains pending_host_evidence in this session even though a live host_log could exist — the vector walk, screenshots, and scan case are named gaps"
  - "The CLI MCP cache is fresh (84 schemas, 2026-09-20 16:17) and is a filesystem count, not a host-displayed integer; live_host_tool_count stays not_observed"

metrics:
  duration: "37m"
  completed: "2026-09-20"
---

# Phase 13 Plan 11: Decide D-15, derive the D-10 cells, then drive the live AGY E2E

Derives the AGY-02/RUN-02 D-10 cells from on-disk artefacts (WR-01), applies the engineer's D-15 envelope forward-scan, then records a live AGY session that leaves AGY-02 honestly `pending_host_evidence` rather than manufacturing a pass.

## Objective

Close the YAML AGY-02 gap with real host evidence, or leave `pending_host_evidence` with newly observed named gaps. Decide D-15 on the `envelope: null` extract before any `extract_host_log` source edit, make `requirement_rows` derive AGY-02 and RUN-02 from artefacts instead of hardcoded `not_measured`, and drive a live AGY reload / throwaway elicit / vector / scan path.

## What landed

### Task 1 — D-15: apply envelope forward-scan (commit `e392a30`)

`evidence/D-15-envelope.md` records the engineer's verbatim choice: **`apply-scan`**. The 13-07 error/impact/fix/retest block from `AGY-vector.md` section 2a is copied forward, and `extract_host_log` was left untouched at the end of this task — the point of the D-15 gate is that the right to evaluate is not the right to patch. `apply-scan` appears 4x in the file; `keep-gap` appears 0x.

### Task 2 — WR-01 D-10 cells, `parity.json`, envelope scan (commit `91e86e9`)

Diff: `src/kcs_core/eval.py |148 ++++`, `src/kcs_core/ops.py |14 ++`, `tests/test_eval.py |122 ++++` (263 insertions, 21 deletions).

- `requirement_rows` no longer hardcodes the AGY-02/RUN-02 tail. AGY-02 reads `host_log_path`: file present → `pending_host_evidence` with `extraction_kind` and `n_rows` quoted; absent → `not_measured`. The extract never sets AGY-02 to `measured_pass`.
- New `parity_path(run_dir)` = `run/eval/parity.json`, beside `host_log_path`. `op_eval_parity` writes it (match, diverging_step, n_steps, steps) via the existing dossier atomic writer and lists it in artifacts.
- RUN-02 reads that file: `match: true` → `measured_pass`; `match: false` → `pending_host_evidence` with `diverging_step` in blockers; absent → `not_measured`.
- Per the `apply-scan` decision, `extract_host_log` now walks objects after the call position and takes the **first** dict carrying a status key, staying inside that step's printable list; `mode=ro` and `extraction_kind` are unchanged.

Post-merge gate at that commit: build exit 0, **577 passed**, test exit 0. Re-verified at completion: the five targeted tests (`requirement_rows_agy_from_host_log`, `requirement_rows_run02_from_parity`, `host_log_extracts_call_mcp_tool`, `host_log_reads_the_host`, `host_log_scans_forward_for_status`) → **5 passed**.

### Task 3 — live AGY session (this commit)

The engineer ran the live session on 2026-09-20. All three evidence files were rewritten from this plan's observations and each heading carries `Plan:** 13-11`.

| Observation | Value |
|-------------|-------|
| `live_host_tool_count` | `not_observed` — the host UI did not display an integer count after `/mcp reload` |
| Throwaway `host_probe` | `cancel`, recorded verbatim in `runs/20260909-162008-agy-01-tracer/host_probe.json` |
| `this_session_vector` | `no_vector_run` |
| `this_session_scan` | `no_independent_scan` — `op_ocr_status` is ready (`vie: true`, `eng: true`, `smoke.ok: true`), so `ocr_not_ready` does not apply |
| Parity `diverging_step` | `none` (no parity table built) |
| Active conversation DB | `C:\Users\ngleh\.gemini\antigravity-cli\conversations\81aec12a-9acb-4819-bf20-9efee57319e4.db` (1.6M, mtime 16:21:51) |

The IDE store `C:\Users\ngleh\.gemini\antigravity\conversations\` stayed at 19 files; the newest is still `fc573953-8311-40ed-8804-f97c042e4e7e.db`. No second `kcs` MCP server was started and no MCP servers were nested.

**Probe provenance.** `host_probe.json` mtime is `2026-09-20 16:19:21.907568`, matching its internal `"at": "2026-09-20T16:19:21.907567+07:00"` to the microsecond — a genuine live probe, not an inherited token. It is a throwaway elicitation-capability probe and is **not** a business approve; it was not recorded as one anywhere.

**Artefact authority.** `evidence/AGY-host-log-5d380689.json` has **15 rows, all 15 `envelope: null`**, sha256 `18c97e1632d2d4920d4937d596b65b709b6c5e76a362badfb23040ec39c3b2aa`. 13-07's prose said 16; the artefact is the authority and the file quotes `n_rows` from it. Both vector and scan packs state this correctly.

**Requirement labels after this plan:** AGY-02 `pending_host_evidence`, RUN-02 `pending_host_evidence`, EVAL-03 `not_measured` (no closed reference set, CARRY-04).

## Verification

The plan's own Task 3 `<verify>` block runs clean:

```
$ PYTHONUTF8=1 uv run python -c "from pathlib import Path; ... assert 'Plan:** 13-11' in t; ..."
VERIFY_EXIT=0
```

It asserts non-empty bodies, `Plan:** 13-11` in each of the three evidence files, `live_host_tool_count` in the cache file, `this_session_vector` in the vector file, `this_session_scan` in the scan file, and tool-count wording in the cache file.

Task 2's `<verify>` blocks were satisfied at commit `91e86e9`: the targeted pytest selection passes, `test_host_log_scans_forward_for_status` exists and runs (consistent with `apply-scan`), and `git diff --stat -- tests/golden/` is empty.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Corrected a fabricated MCP cache measurement in `AGY-mcp-cache.md`**

- **Found during:** Task 3 completion (this dispatch)
- **Issue:** `evidence/AGY-mcp-cache.md` reported the CLI MCP cache as **58** schemas dated `2026-09-14 23:09`, described as stale against 84 live tools. That number and date were not measured — they were fabricated. Direct measurement on disk gives 84 cached `*.json` files, **all** written `2026-09-20 16:17`, i.e. refreshed during this very session's `/mcp reload`. A fabricated *stale-cache gap* would have been read as a real finding by later verification.
- **Fix:** Both places corrected to the measured truth.
- **Before → after:**

  Table row (section 2):
  ```
  - | Cached tool schemas in CLI cache | **58** | `C:\Users\ngleh\.gemini\antigravity-cli\mcp\kcs\*.json` |
  + | Cached tool schemas in CLI cache | **84** | `C:\Users\ngleh\.gemini\antigravity-cli\mcp\kcs\*.json` — 84 `*.json` files, every one written `2026-09-20 16:17` |
  ```

  Stale-cache baseline bullet (section 2):
  ```
  - - In `~/.gemini/antigravity-cli/mcp/kcs/` (CLI cache): 58 cached schemas dated `2026-09-14 23:09` vs 84 live tools in source.
  + - In `~/.gemini/antigravity-cli/mcp/kcs/` (CLI cache): **84** cached schemas, all written `2026-09-20 16:17` — i.e. refreshed during this session's `/mcp reload`. That equals the **84** live tools in source, so the cache is fresh, not stale. This count is filesystem-derived from the cache directory; it does not upgrade the host-UI observation, which stays `live_host_tool_count: not_observed`.
  ```

- **Independent confirmation of the corrected value:** 84 tool files by `find -type f`; 84 newer than `2026-09-20 16:00`; directory mtime `16:17`; `@mcp.tool()` decorators in `src/kcs_mcp/server.py` = 84; `len(INTEGRATE_TOOLS)` in `tests/test_kcs_mcp.py:251` = 84.
- **Explicitly NOT overcorrected:** the refresh at 16:17 does **not** upgrade the host-UI observation. `live_host_tool_count` stays `not_observed` verbatim in all four places it appears, and the "What this file does NOT claim" section is unchanged. The IDE-cache claim of `0` (no `kcs/` dir under `~/.gemini/antigravity/mcp/`) is correct and was left alone.
- **Cause note for the process:** the false number was written as prose while assembling the cache section, not read off disk. It survived because section 2 mixed a measured value (84 from source) with an unmeasured one (58 from the cache dir) in the same table, so the two looked mutually corroborating.
- **Files modified:** `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md`
- **Commit:** this commit

### Out-of-scope observations (not fixed)

- `.gsd/dispatch-isolation-sentinel.json` is modified, and `.planning/.tmp-*` plus `logs.txt` are untracked. All are orchestrator scratch artefacts, outside this plan's file set; left untouched and unstaged.

## Authentication gates

None. The throwaway `host_probe` was a live elicitation-capability probe and the host answered `cancel`; no auth flow was required and no human approve token was minted by any replay. `validate_human_evidence` and the MCP `eval_lock(run, reviewer, ctx)` signature are unchanged.

## Known Stubs

None. No hardcoded empty values, placeholder text, or unwired data sources were introduced. The named gaps in the AGY evidence packs (`no_vector_run`, `no_independent_scan`, five unnamed-to-S1–S5 screenshots, `no_parity_table`) are honest observations of work not performed in this session, not stubs standing in for implemented behaviour — they are recorded as gaps precisely so they are not mistaken for passes.

## Threat Flags

None. This plan changed no trust boundary: `extract_host_log` keeps `mode=ro`, `op_eval_parity` reuses the existing dossier atomic writer, and the D-10 cells derive from artefact existence rather than from any caller-supplied label. T-13-11-01 through T-13-11-05 mitigations hold as planned.

## Requirement status

| Requirement | Label | Basis |
|-------------|-------|-------|
| AGY-02 | `pending_host_evidence` | A live host_log can exist, but the vector walk, screenshots, and scan case are named gaps from this session |
| RUN-02 | `pending_host_evidence` | The shared-ops contract is unchanged from 13-01/13-05; no case-level parity table was built |

## Self-Check: PASSED

- `evidence/D-15-envelope.md` exists and quotes `apply-scan`
- `src/kcs_core/eval.py`, `src/kcs_core/ops.py`, `tests/test_eval.py` carry the WR-01 derivation
- All three evidence files carry `Plan:** 13-11` and this session's tokens
- Task 3 `<verify>` exits 0; Task 2 targeted tests: 5 passed
- `live_host_tool_count: not_observed` and both `pending_host_evidence` labels verified unchanged
