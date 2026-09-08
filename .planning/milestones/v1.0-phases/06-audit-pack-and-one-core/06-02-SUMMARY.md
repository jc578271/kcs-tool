---
phase: "06"
plan: "02"
subsystem: "core"
tags: [golden-gate, audit-pack, ops, mcp, cli]
requires:
  - "Phase 2 golden fixtures (tests/golden/k95_km30620_km30800.json, k98_km30087_km30220.json)"
  - "06-01 Wave 0 tests + mcp pin + src/kcs_mcp package"
provides:
  - "kcs_core.golden_gate: GoldenGateError, collect_fixture_mismatches, verify_golden, assert_official_writable"
  - "kcs_core.audit: AuditError, build_audit (draft-only this plan)"
  - "kcs_core.ops: D-10 envelope, resolve_run, op_verify_golden, op_audit_export, op_volume"
  - "CLI kcs verify --run / kcs audit --run over the same ops"
  - "FastMCP('kcs') tools verify_golden + audit_export; python -m kcs_mcp stdio entry"
  - "Run artifacts golden_report.json, golden_state.json, audit-DRAFT.json"
affects:
  - "06-03 adds write_audit/classify_decisions/geometry+workbook+lift audit fields on kcs_core.audit"
  - "06-04 adds remaining op_* handlers beside op_verify_golden/op_audit_export/op_volume"
  - "06-05 extends kcs_mcp.server typed tools + parity over the same ops"
tech-stack:
  added: []
  patterns:
    - "One ops layer: CLI renders envelopes, MCP json.dumps the same dict, neither recomputes (RUN-01, D-10)"
    - "Collecting comparator reports every mismatch; compare_to_fixture stays first-divergence for Phase 2 (D-06)"
    - "golden_state.json appends on result transitions only; last row is the gate state (D-08)"
    - "Lazy dossier._write_json_atomic import in golden_gate/audit to break the gate<->dossier import cycle"
key-files:
  created:
    - src/kcs_core/golden_gate.py
    - src/kcs_core/audit.py
    - src/kcs_core/ops.py
    - src/kcs_mcp/server.py
    - src/kcs_mcp/__main__.py
  modified:
    - src/kcs_cli/main.py
    - src/kcs_core/lift.py
    - src/kcs_core/dossier.py
key-decisions:
  - "verify_golden computes from the run's persisted tabular.json (load_tabular), not fixture tables — the tamper tests require the run data to be the compare source; the plan's duplicate _table_from_fixture helper would be dead code and was skipped"
  - "golden_state.json appends a row only on a result/fingerprint transition — test_fresh_pass_reopens_run pins the exact row sequence [fail, pass] across three gate evaluations"
  - "assert_official_writable re-raises AreaError unchanged (existing caller mapping stays) and raises GoldenGateError only for a golden fail"
  - "op_volume added to ops.py in this plan because the plan's own verify command runs tests/test_ops.py::test_envelope_keys, which imports op_volume"
patterns-established:
  - "Envelope status -> CLI exit: 0 ok, 1 error, 2 paused/blocked (D-10)"
  - "Golden report rows: GoldenMismatch field set + domain + locators list (aea/lift/workbook) (D-07)"
requirements-completed: [AUD-01, AUD-02, RUN-01]
coverage:
  - deliverable: "Collecting golden gate over both fixtures (K98 no displayed_intervals, no KeyError)"
    verification: [{kind: pytest, ref: "tests/test_golden_gate.py::test_collect_k98_without_displayed_intervals + test_collect_all_mismatches + test_both_fixtures_always_run", status: pass}]
    human_judgment: false
  - deliverable: "golden_report.json + typed locators + recoverable golden_state.json (run.json never locked)"
    verification: [{kind: pytest, ref: "test_golden_report_persisted + test_typed_locators_aea + test_recoverable_golden_state", status: pass}]
    human_judgment: false
  - deliverable: "D-10 envelope ops shared by CLI and MCP"
    verification: [{kind: pytest, ref: "tests/test_ops.py::test_envelope_keys + test_verify_golden_blocked_status; tests/test_kcs_mcp.py::test_mcp_verify_golden_envelope + test_mcp_audit_export", status: pass}]
    human_judgment: false
  - deliverable: "kcs verify prints first mismatch + mismatch_count + report path; kcs audit writes audit-DRAFT.json only"
    verification: [{kind: pytest, ref: "tests/test_ops.py::test_cli_verify_first_mismatch_and_count + test_cli_audit_draft", status: pass}]
    human_judgment: false
  - deliverable: "Draft audit from persisted artifacts only (no compute_aea, no source bytes)"
    verification: [{kind: pytest, ref: "tests/test_audit.py::test_draft_while_unresolved", status: pass}]
    human_judgment: false
  - deliverable: "Official lift/dossier writes refuse on golden fail and reopen after a fresh pass"
    verification: [{kind: pytest, ref: "test_official_write_blocked_on_mismatch + test_fresh_pass_reopens_run", status: pass}]
    human_judgment: false
  - deliverable: "python -m kcs_mcp stdio entry"
    human_judgment: true
    rationale: "Verified by import smoke (main callable) + in-process memory-transport MCP tests; a live stdio client session against python -m kcs_mcp is exercised at 06-05 integration."
duration: "4 min"
completed: "2026-09-05"
status: complete
---

# Phase 6 Plan 02: Golden Gate, Draft Audit, and One Ops Core Summary

**One-liner:** One verify path (collecting both committed golden fixtures, blocking official DWG/XLSM writes on any mismatch) plus a draft audit from persisted artifacts, exposed identically through `kcs verify`/`kcs audit` and FastMCP tools over the same `kcs_core.ops` envelopes.

- **Duration:** 4 min (2026-09-05T09:40Z - 09:44Z)
- **Tasks:** 2/2 (tracer + guard wiring)
- **Files:** 5 created, 3 modified
- **Commits:** b776110, 380d429
- **Actuals:** ~4.8k tokens realized diff (chars/4 over 618 insertions) vs 80k estimate; 2 tasks; 2 commits

## Verification Results

Plan-level verification: `uv run pytest tests/test_golden.py tests/test_golden_gate.py tests/test_ops.py tests/test_audit.py::test_draft_while_unresolved tests/test_kcs_mcp.py::test_mcp_verify_golden_envelope tests/test_kcs_mcp.py::test_mcp_audit_export -x -k "not test_proposal_returns_summary_payload_hash"` — **27 passed, 1 deselected**.

Tracer `<verify>` re-run post-commit — **25 passed** (tracer feedback gate satisfied; end-of-phase mode + automated-only verify).

| Check | Result |
|-------|--------|
| tests/test_golden.py (Phase 2 contract, compare_to_fixture untouched) | PASS (12) |
| golden_gate collecting tests (K98 shape, all mismatches, report, locators, state, both fixtures) | PASS (6) |
| ops envelope + verify blocked + CLI verify/audit | PASS (4) |
| tests/test_audit.py::test_draft_while_unresolved | PASS |
| MCP verify_golden/audit_export envelopes | PASS (2) |
| test_official_write_blocked_on_mismatch, test_fresh_pass_reopens_run | PASS |
| `python -c "import kcs_mcp.__main__"` entry smoke | PASS |
| ruff check on all changed files | PASS |

Remaining audit/MCP tests (write_audit, classify_decisions, geometry/workbook/lift audit fields, remaining ops, MCP proposal/parity tools) stay RED until 06-03..06-05 as planned.

## Deviations from Plan

**1. [Rule 1 - Bug] verify_golden sorts tabular rows by metres before computing**
- **Found during:** Task 1
- **Issue:** The gate trusted persisted row order; a tabular.json with the K95 block before the K98 block made compute_aea read the covered domain as 30620..30220 and raise VolumeError (caught live in test_golden_report_persisted).
- **Fix:** Sort rows ascending in golden_gate.verify_golden after load_tabular (ingest_tabular already sorts; this hardens hand-built tables).
- **Files modified:** src/kcs_core/golden_gate.py
- **Verification:** tests/test_golden_gate.py green
- **Commit:** b776110

**2. [Plan-text omission] Skipped duplicating the 15-line _table_from_fixture helper in golden_gate**
- **Found during:** Task 1
- **Issue:** The action text said to duplicate the helper, but verify_golden computes from the run's tabular.json (the tamper tests prove the run data is the compare source), so a fixture-table builder is dead code in this design.
- **Fix:** Not written; no behavior gap.
- **Files modified:** none
- **Verification:** test_recoverable_golden_state + test_golden_report_persisted prove run-data sourcing
- **Commit:** n/a (intentional)

**3. [Behavior refinement] golden_state.json appends on result transitions only**
- **Found during:** Task 1
- **Issue:** The plan text says verify_golden "appends golden_state.json"; the Wave 0 test test_fresh_pass_reopens_run pins the exact row sequence ["fail", "pass"] across three gate evaluations (fail, fresh pass, re-verify pass) — an unconditional append would produce three rows.
- **Fix:** Append only when result or fingerprint differs from the last row; the last row is always the current gate state, rows are never erased (D-08 holds).
- **Files modified:** src/kcs_core/golden_gate.py
- **Verification:** test_fresh_pass_reopens_run passes
- **Commit:** b776110

**4. [Rule 3 - Blocker] op_volume added to ops.py in this plan**
- **Found during:** Task 1
- **Issue:** The task text names only envelope/op_verify_golden/op_audit_export, but the plan's own `<verify>` command runs tests/test_ops.py::test_envelope_keys which imports and calls `op_volume`.
- **Fix:** Implemented op_volume (orchestration lifted verbatim from _cmd_volume per 06-PATTERNS.md).
- **Files modified:** src/kcs_core/ops.py, src/kcs_cli/main.py (import wiring only)
- **Verification:** test_envelope_keys passes
- **Commit:** b776110

**Total deviations:** 4 auto-handled (1 bug fix, 1 plan-text omission, 1 behavior refinement pinned by tests, 1 blocker fix). **Impact:** none on scope — all four are inside the task's file list or required by the plan's own verification command.

## Authentication Gates

None.

## Known Stubs

None. (The accepted `audit.json` write is deliberately absent — the plan states "Do not write audit.json in this plan"; `write_audit`/`classify_decisions` are 06-03 scope, and the draft path is fully functional.)

## Self-Check: PASSED

- key-files.created exist on disk (5/5)
- `git log --oneline --all --grep="06-02"` returns the plan's 2 commits (b776110, 380d429)
- All task acceptance criteria re-run: PASS (27 passed, 1 deselected by the plan's own -k filter)
- Plan-level verification re-run: PASS (table above)