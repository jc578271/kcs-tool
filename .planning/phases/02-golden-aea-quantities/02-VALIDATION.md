---
phase: 02
slug: golden-aea-quantities
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-08-28
---

# Phase 02 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_calc.py -x` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_calc.py -x`
- **After every plan wave:** Run `uv run pytest`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-W0-01 | 00 | 0 | ING-04 | T-02-01 | Reject non-numeric/blank areas; never coerce to 0 | unit | `uv run pytest tests/test_tabular.py -x` | ❌ W0 | ⬜ pending |
| 02-W0-02 | 00 | 0 | QTY-01 | T-02-02 | L from actual station differences; start < end | unit | `uv run pytest tests/test_calc.py -x` | ❌ W0 | ⬜ pending |
| 02-W0-03 | 00 | 0 | QTY-02 | T-02-04 | AEA `V=L*(A1+A2)/2` vs golden displayed values | unit + golden | `uv run pytest tests/test_golden.py -x` | ❌ W0 | ⬜ pending |
| 02-W0-04 | 00 | 0 | QTY-03 | T-02-04 | Printed totals match golden after profile v1; intermediates full precision | golden | `uv run pytest tests/test_golden.py::test_k95_total -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/golden/k95_km30620_km30800.json` — areas (Lýtrinh O), interval vols (dtich G, displayed), total (G77 displayed `73484.24`)
- [ ] `tests/golden/k98_km30087_km30220.json` — station list incl. `30103.11` extra peg, interval lengths `13/3.11/16.89`
- [ ] `tests/test_calc.py` — AEA method, unequal spacing, extra cọc, off-cọc interpolation, first-row-zero
- [ ] `tests/test_tabular.py` — CSV + XLSX ingest, mapping, blank/dup/conflict, cached-value errors
- [ ] `tests/test_golden.py` — profile v1 quantization vs golden displayed values

*Fixtures are generated once via openpyxl from the golden workbooks and committed as JSON; tests must not require Excel at runtime.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Exact `.xx5` tie behavior vs Excel ROUND | QTY-03 | No golden tie cell exists; profile v1 uses ROUND_HALF_UP | After synthetic tie unit test is green, user confirms displayed Excel ROUND on a `.xx5` cell if a later golden workbook exposes one |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
