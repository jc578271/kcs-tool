---
phase: "06"
slug: "audit-pack-and-one-core"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-05"
---

# Phase 06 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_golden.py tests/test_golden_gate.py tests/test_audit.py tests/test_ops.py tests/test_kcs_mcp.py -x` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | ~30 seconds (no AutoCAD/Excel required for Phase 6 core tests) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_golden.py tests/test_golden_gate.py tests/test_audit.py tests/test_ops.py tests/test_kcs_mcp.py -x`
- **After every plan wave:** Run `uv run pytest`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 06-W0-01 | 00 | 0 | RUN-01 | T-06-01 | `mcp[cli]>=1.17,<2` pinned; hatch includes `src/kcs_mcp`; no mcp 2.x | unit | `uv run python -c "from importlib.metadata import version; v=version('mcp'); assert v.startswith('1.'), v"` | ❌ W0 | ⬜ pending |
| 06-W0-02 | 00 | 0 | AUD-02 | T-06-02 | Collecting comparator over both golden fixtures; K98 fixture without `displayed_intervals` does not KeyError; all mismatches collected | unit | `uv run pytest tests/test_golden_gate.py -x` | ❌ W0 | ⬜ pending |
| 06-W0-03 | 00 | 0 | AUD-01 | T-06-03 | audit.json self-contained; never overwrites accepted; draft while unresolved | unit | `uv run pytest tests/test_audit.py -x` | ❌ W0 | ⬜ pending |
| 06-W0-04 | 00 | 0 | RUN-01 | T-06-04 | Envelope keys exact; one typed tool per op; proposal/approve split; three-driver parity | unit + in-process MCP | `uv run pytest tests/test_ops.py tests/test_kcs_mcp.py -x` | ❌ W0 | ⬜ pending |
| 06-W0-05 | 00 | 0 | AUD-02 | T-06-05 | Official DWG/XLSM/PDF writes refuse on golden fail; later fresh pass reopens without erasing history; never the source-tamper lock | unit | `uv run pytest tests/test_golden_gate.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `uv add "mcp[cli]>=1.17,<2"` + `uv sync` — only new external dependency (`checkpoint:human-verify`; seam verdict SUS)
- [ ] `tests/test_golden_gate.py` — collecting comparator, both fixtures, typed locators, recoverable block, official-write guard (AUD-02)
- [ ] `tests/test_audit.py` — self-contained audit.json / audit-DRAFT.json, no overwrite of accepted, provenance classification (AUD-01)
- [ ] `tests/test_ops.py` — shared envelope `{status, data, artifacts, checkpoints, errors}` (RUN-01)
- [ ] `tests/test_kcs_mcp.py` — FastMCP typed tools + in-process client parity vs ops/CLI (RUN-01)
- [ ] `tests/conftest.py` — `anyio_backend` fixture if MCP client tests need it; reuse existing run-fixture helpers
- [ ] `pyproject.toml` — add `src/kcs_mcp` to hatch wheel packages
- [ ] Existing `uv run pytest tests/test_golden.py` must stay green (Phase 2 contract)

*Existing pytest infrastructure covers the framework. Wave 0 is new test files + one pinned dependency.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Antigravity registers and calls the KCS MCP stdio server | RUN-01 | Host `mcp_config.json` lives outside the repo; cannot be asserted in pytest | After Wave 0 MCP tests are green, add the server entry to Antigravity MCP config and confirm one `verify` and one `audit` tool call round-trip |
| Official reviewer identity is typed by a human, not inferred | AUD-01 / D-14 | Windows account and default `human` are explicitly forbidden | On a live CLI/MCP approve call, omit `--reviewer` and confirm refusal; pass an explicit identity and confirm it is persisted |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
