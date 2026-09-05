---
phase: "06"
plan: "01"
subsystem: "tooling"
tags: [wave-0, mcp, pytest, packaging]
requires:
  - "Phase 2 golden fixtures (tests/golden/*.json)"
  - "uv project with existing pyproject.toml/uv.lock"
provides:
  - "mcp[cli]>=1.17,<2 pinned (resolved 1.29.1) in pyproject.toml + uv.lock"
  - "src/kcs_mcp package included in hatch wheel build"
  - "anyio_backend fixture for in-process MCP client tests"
  - "30 Wave 0 tests in tests/test_golden_gate.py, tests/test_audit.py, tests/test_ops.py, tests/test_kcs_mcp.py"
affects:
  - "06-02 implements kcs_core.golden_gate / ops / audit + kcs_mcp.server against these tests"
  - "06-03 implements audit classification/write against these tests"
  - "06-04/06-05 implement op surface, MCP tools, parity against these tests"
tech-stack:
  added:
    - "mcp[cli]>=1.17,<2 (resolves mcp==1.29.1; anyio/pydantic/etc. transitively)"
  patterns:
    - "Wave 0 RED tests: production-module imports inside test functions so collection succeeds"
    - "In-process MCP client via mcp.shared.memory.create_connected_server_and_client_session"
    - "Combined K95+K98 fixture table/CSV built in-memory from committed golden fixtures"
key-files:
  created:
    - src/kcs_mcp/__init__.py
    - tests/test_golden_gate.py
    - tests/test_audit.py
    - tests/test_ops.py
    - tests/test_kcs_mcp.py
  modified:
    - pyproject.toml
    - uv.lock
    - tests/conftest.py
key-decisions:
  - "mcp[cli]>=1.17,<2 approved by human after package-legitimacy evidence; resolved 1.29.1, never 2.x"
  - "Wave 0 test API contracts fixed here for 06-02..06-05: collect_fixture_mismatches(result, fixture, source), verify_golden(run_dir), assert_official_writable(run_dir), build_audit(run_dir)/write_audit(run_dir)/classify_decisions(ledgers, current_hashes), op_*(run, ...) envelopes, FastMCP typed tools"
  - "test modules self-contain fixture helpers (no cross-test-module imports) under pytest importlib mode"
patterns-established:
  - "Wave 0 RED seeding: tests named by later plans, imports deferred into test bodies"
  - "D-12 normalize_payload in tests: drop driver/timestamp keys, relativize run-dir paths"
requirements-completed: [AUD-01, AUD-02, RUN-01]
coverage:
  - deliverable: "mcp 1.x pin"
    verification: [{kind: command, ref: "uv run python -c importlib.metadata version('mcp') startswith 1.", status: pass}]
    human_judgment: false
  - deliverable: "hatch wheel packages includes src/kcs_mcp + empty package file"
    verification: [{kind: command, ref: "pyproject.toml contains src/kcs_mcp; src/kcs_mcp/__init__.py is_file", status: pass}]
    human_judgment: false
  - deliverable: "anyio_backend fixture in tests/conftest.py"
    verification: [{kind: command, ref: "conftest contains def anyio_backend returning asyncio", status: pass}]
    human_judgment: false
  - deliverable: "30 Wave 0 tests with the exact names later plans cite"
    verification: [{kind: command, ref: "name-presence check over 4 modules", status: pass}, {kind: command, ref: "pytest --collect-only: 30 collected", status: pass}]
    human_judgment: false
  - deliverable: "tests/test_golden.py stays green (Phase 2 contract)"
    verification: [{kind: command, ref: "uv run pytest tests/test_golden.py -q -> 12 passed", status: pass}]
    human_judgment: false
  - deliverable: "Wave 0 tests green at runtime"
    human_judgment: true
    rationale: "Deliberately RED by design: kcs_core.golden_gate/ops/audit and kcs_mcp.server are created in 06-02..06-05 which must make these tests pass."
duration: "14 min"
completed: "2026-09-05"
status: complete
---

# Phase 6 Plan 01: Wave 0 Seed Summary

**One-liner:** Pinned mcp[cli]>=1.17,<2 (resolves 1.29.1) after a human package-legitimacy gate, hatch-included the new kcs_mcp package, and seeded 30 RED Wave 0 tests (golden gate, audit pack, ops envelope, MCP tools/parity) that 06-02..06-05 must turn green.

- **Duration:** 14 min (2026-09-05T09:33Z - 09:47Z)
- **Tasks:** 3/3 (Task 1 = approved checkpoint, Tasks 2-3 executed)
- **Files:** 5 created, 3 modified
- **Commits:** e9c52d0, ae42f1e

## Checkpoint (Task 1)

Task 1 was a `checkpoint:human-verify` with `gate="blocking-human"` on package legitimacy before any `uv add`. The user responded **"approved"** and this continuation run recorded the evidence (orchestrator-verified, read-only):

1. PyPI JSON API: author "Model Context Protocol a Series of LF Projects, LLC" (Linux Foundation); repository https://github.com/modelcontextprotocol/python-sdk — the official SDK, not a squatter.
2. 59 releases in the 1.x line; PyPI overall latest 2.1.1 (the 2.x line research flagged SUS).
3. Local ground truth: D:/projects/autocad-mcp/.venv and D:/projects/excel-mcp-server/.venv both run mcp 1.27.2.
4. Read-only `uv pip compile` of the pin on Python 3.12 resolves mcp==1.29.1.
5. `mcp` was absent from pyproject.toml and uv.lock before this point — no uv add had run before the gate.

Not re-asked per continuation instructions.

## Verification Results

| Check | Result |
|-------|--------|
| `version('mcp')` starts with `1.` | PASS (1.29.1) |
| pyproject dependencies mention mcp; hatch packages include src/kcs_mcp | PASS |
| src/kcs_mcp/__init__.py exists | PASS |
| tests/conftest.py has `def anyio_backend` | PASS |
| All 30 Wave 0 function names present in their files | PASS |
| `pytest --collect-only` over the 4 new modules | PASS (30 collected) |
| `uv run pytest tests/test_golden.py -q` | PASS (12 passed) |

The 30 Wave 0 tests are RED at runtime by design (ModuleNotFoundError inside test bodies) until 06-02..06-05 implement `kcs_core.golden_gate`, `kcs_core.ops`, `kcs_core.audit`, and `kcs_mcp.server`.

## Deviations from Plan

None - plan executed exactly as written.

## Authentication Gates

None.

## Known Stubs

None. (Wave 0 tests intentionally reference not-yet-existing modules; that is the plan's stated purpose, not a stub.)

## Self-Check: PASSED

- key-files.created exist on disk (verified via Read/ls + Task 2 verify command)
- `git log --oneline --all --grep="06-01"` returns 2 commits (e9c52d0, ae42f1e)
- All task acceptance criteria re-run: PASS
- Plan-level verification re-run: PASS (table above)