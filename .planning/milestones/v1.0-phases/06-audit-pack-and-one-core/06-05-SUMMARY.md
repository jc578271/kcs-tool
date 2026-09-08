---
phase: 06
plan: 06-05
subsystem: kcs_mcp
tags: [mcp, fastmcp, typed-tools, d-09, d-11, d-12, d-14, run-01, map-04, parity]
requires:
  - 06-02 MCP envelope core (verify_golden/audit_export tools, _dumps, stdio logging)
  - 06-04 kcs_core.ops full op_* surface (D-11 proposal triple, driver param, official reviewer)
provides:
  - 24 typed FastMCP tools covering every INTEGRATE capability in COVERAGE.md, each wrapping exactly one op_*
  - D-11 triple (summary/canonical_payload/payload_hash) surfaced by MCP lift_preview, dossier_manifest, repair_propose
  - driver="mcp" provenance on all official approval tools with reviewer: str, no default
  - normalize_payload D-12 parity harness + three-driver parity proof for volume and verify_golden
affects:
  - Antigravity consumption contract (tool names in COVERAGE.md are the wire names)
  - 06 human-check: kcs server registration in mcp_config.json
tech-stack:
  added: []
  patterns:
    - "typed @mcp.tool per op_* — pydantic-typed params mirroring the op signature, JSON-string returns (GP-5)"
    - "in-process MCP client tests via create_connected_server_and_client_session over memory streams"
key-files:
  created: []
  modified:
    - src/kcs_mcp/server.py
    - tests/test_kcs_mcp.py
key-decisions:
  - "lift_commit carries no reviewer param: op_lift_commit (06-04) takes only driver; commit.json provenance is the range approval token + driver=mcp, so the plan's reviewer requirement is carried by lift_approve_range"
  - "Wave 0 test_proposal_returns_summary_payload_hash was adapted to a _proposal_run fixture (test_ops parity): ops cannot return ok for dossier_manifest without a staged xlsm+template or repair_propose without a section"
  - "MCP tool arg names mirror op_* params exactly (template, section, output); unknown extra args are ignored by the mcp 1.x pydantic arg model, so the Wave 0 lift_commit call keeps passing output_path"
patterns-established:
  - "one tool == one op_* == one envelope; no dispatcher, no nested host MCP"
requirements-completed: [RUN-01]
coverage:
  - deliverable: "24 typed FastMCP tools over ops (Task 1)"
    verification: [{ kind: test, ref: "tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher", status: pass }]
    human_judgment: false
  - deliverable: "proposal/approve split on the MCP surface (Task 1)"
    verification: [{ kind: test, ref: "tests/test_kcs_mcp.py::test_proposal_approve_not_combined", status: pass }]
    human_judgment: false
  - deliverable: "D-11 triple on MCP proposal tools (Task 1)"
    verification: [{ kind: test, ref: "tests/test_kcs_mcp.py::test_proposal_returns_summary_payload_hash", status: pass }]
    human_judgment: false
  - deliverable: "lift_commit refuses without tokens (Task 1)"
    verification: [{ kind: test, ref: "tests/test_kcs_mcp.py::test_mcp_lift_commit_refuses_without_tokens", status: pass }]
    human_judgment: false
  - deliverable: "three-driver parity volume + verify_golden (Task 2)"
    verification:
      - { kind: test, ref: "tests/test_kcs_mcp.py::test_parity_volume", status: pass }
      - { kind: test, ref: "tests/test_kcs_mcp.py::test_parity_verify_golden", status: pass }
    human_judgment: false
  - deliverable: "Antigravity round-trip of the envelope keys from the registered kcs server"
    verification: []
    human_judgment: true
    rationale: "Requires the user to register the server in C:/Users/ngleh/.gemini/config/mcp_config.json (host file outside the repo) and call verify_golden/audit_export from Antigravity — plan <human-check>"
actuals:
  tokens: 14850
  tasks: 2
  commits: 2
duration: 21 min
completed: 2026-09-05
status: complete
---

# Phase 6 Plan 05: Typed MCP Surface + Three-Driver Parity Summary

All 24 INTEGRATE capabilities are now typed FastMCP tools wrapping `kcs_core.ops` one-to-one, proposal tools surface the D-11 triple, official approvals require an explicit reviewer with driver="mcp", and ops/CLI/MCP agree on volume and verify_golden after the D-12 exclusions.

## Coverage

| Deliverable | Status | Evidence |
|---|---|---|
| 24 typed tools = INTEGRATE set (Task 1) | done | commit f630b6c; `list_tools` names == INTEGRATE_TOOLS exactly, no operation/dispatch tool |
| Proposal/approval split preserved (Task 1) | done | test_proposal_approve_not_combined (11 proposal+approve names distinct) |
| D-11 triple on MCP proposal tools (Task 1) | done | test_proposal_returns_summary_payload_hash — lift_preview/dossier_manifest/repair_propose all ok with triple on data or checkpoints |
| lift_commit refuses without tokens (Task 1) | done | test_mcp_lift_commit_refuses_without_tokens — status != ok (range/output required, MAP-04) |
| Official approvals: reviewer required, driver=mcp (Task 1) | done | lift_approve_section/range + dossier_approve_manifest/approve_pdf signatures take `reviewer: str` (no default) and pass driver="mcp" |
| No nested host MCP (Task 1) | done | server.py imports only json/logging/sys/mcp/kcs_core (T-06-12) |
| Parity volume (Task 2) | done | commit a1e5e1b; test_parity_volume — op/MCP totals_displayed == {"design": "73484.24"}, volume.json bytes identical across CLI→op→MCP |
| Parity verify_golden (Task 2) | done | test_parity_verify_golden — status/passed/mismatch_count/mismatches equal after normalize_payload |
| normalize_payload D-12 exclusions | done | drops driver/timestamp/created_at/generated_at/at, rewrites run-dir absolute paths to run-relative |
| Plan verification: 8 test files | done | 97 passed, 0 failed (1 pre-existing ZipFile GC warning in test_dossier::test_template_selection, out of scope) |

## Deviations from Plan

### Auto-fixed Issues (Rule 1 — bugs / plan-code mismatches)

**1. lift_commit cannot require a reviewer (ops.py carries none)**
- **Found during:** Task 1
- **Issue:** plan behavior listed lift_commit among official tools taking `reviewer: str` with no default, but `op_lift_commit(run, section_ids, range_id, output, driver)` (06-04) accepts no reviewer and ops.py is unmodifiable in this plan
- **Fix:** MCP lift_commit takes (run, range_id, section_ids, output) and passes driver="mcp"; reviewer provenance stays on the licensing lift_approve_range token (commit.json persists driver only)
- **Files modified:** src/kcs_mcp/server.py
- **Verification:** test_mcp_lift_commit_refuses_without_tokens + test_proposal_approve_not_combined
- **Commit:** f630b6c

**2. Wave 0 test_proposal_returns_summary_payload_hash could never return ok against real ops**
- **Found during:** Task 1
- **Issue:** it called dossier_manifest with only `run` (op needs a staged .xlsm + template) and repair_propose without `section` (op errors "—section is required"); _section_run had no work DXF/profile/staging either
- **Fix:** replaced _section_run with a `_proposal_run` fixture mirroring test_ops._proposal_run (tracer DXF + discover + confirm + staged xlsm + fake template with macro/print-inspection monkeypatched) and added template/section args to the calls; test name and D-11 assertions kept
- **Files modified:** tests/test_kcs_mcp.py
- **Verification:** test passes with all three envelopes status ok and carrying the triple
- **Commit:** f630b6c

**3. test_typed_tools_not_dispatcher list/set operand mismatch**
- **Found during:** Task 1
- **Issue:** `names & {...set}` on a list raised TypeError after expanding the assertion to the full set
- **Fix:** wrap `_tool_names()` in `set(...)`
- **Files modified:** tests/test_kcs_mcp.py
- **Verification:** test passes
- **Commit:** f630b6c

**Total deviations:** 3 auto-fixed (1 bug in new test code, 2 plan-code mismatches resolved in the plan's favor without touching ops.py). **Impact:** none on scope — all plan behaviors hold; the lift_commit reviewer requirement is carried by lift_approve_range by design of 06-04.

## Authentication Gates

None.

## Known Stubs

None. (dossier_manifest/dossier_fill MCP tools call the real ops; the manifest test monkeypatches only the template-macro/print-inspection seams, same as test_ops.)

## Verification

- `uv run pytest tests/test_kcs_mcp.py tests/test_ops.py tests/test_golden.py tests/test_golden_gate.py tests/test_audit.py tests/test_cli.py tests/test_dossier.py tests/test_lift.py -q` → **97 passed** (plan <verification>)
- Full suite `uv run pytest -q` → **276 passed, 0 failed** (the 4 Wave 0 RED MCP tests are green)
- human-check (host file outside repo, RUN-01): register the kcs server in `C:/Users/ngleh/.gemini/config/mcp_config.json` — command `<repo>/.venv/Scripts/python.exe`, args `["-m", "kcs_mcp"]` — then call verify_golden and audit_export once from Antigravity and confirm the envelope keys status/data/artifacts/checkpoints/errors round-trip. Left to the user; not automatable from the repo.

## Self-Check: PASSED

- Commits found: f630b6c (feat 06-05), a1e5e1b (test 06-05) via git log
- Key files exist: src/kcs_mcp/server.py (24 @mcp.tool), tests/test_kcs_mcp.py (normalize_payload + 8 passing tests)
- Task acceptance criteria re-run: all Task 1 and Task 2 criteria pass
- Plan <verification> re-run: 97 passed, 0 failed
- requirements frontmatter copied verbatim from 06-05-PLAN.md: [RUN-01]