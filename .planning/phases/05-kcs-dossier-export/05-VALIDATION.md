---
phase: 05
slug: kcs-dossier-export
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-09-02
---

# Phase 05 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_dossier.py -x` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | ~25 seconds (Excel-marked tests skipped unless `requires_excel`) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_dossier.py -x`
- **After every plan wave:** Run `uv run pytest`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 25 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 05-W0-01 | 00 | 0 | DOC-01 | T-05-01 | Auto-select exact K-class/range template; never silently pick nearest | unit | `uv run pytest tests/test_dossier.py::test_template_selection -x` | ❌ W0 | ⬜ pending |
| 05-W0-02 | 00 | 0 | DOC-01 | T-05-02 | Structural fingerprint fail-closed (sheets, mappings, VBA/control parts, capacity) | unit | `uv run pytest tests/test_dossier.py::test_fingerprint_fail_closed -x` | ❌ W0 | ⬜ pending |
| 05-W0-03 | 00 | 0 | DOC-01 | T-05-03 | Cell-diff reports first mapped difference plus remaining mapped diffs; totals-only is insufficient | unit | `uv run pytest tests/test_dossier.py::test_cell_diff -x` | ❌ W0 | ⬜ pending |
| 05-W0-04 | 00 | 0 | DOC-02 | T-05-04 | Print manifest lists `BIA1 → DM → PYC → NT → KT → KL` with print areas; approval is content-bound | unit | `uv run pytest tests/test_dossier.py::test_manifest -x` | ❌ W0 | ⬜ pending |
| 05-W0-05 | 00 | 0 | DOC-03 | T-05-05 | Checking XLSX has `Theo lý trình`, `Khoảng AEA`, `Lớp K`; core values not formula-fed | unit | `uv run pytest tests/test_dossier.py::test_checking_workbook -x` | ❌ W0 | ⬜ pending |
| 05-W0-06 | 00 | 0 | DOC-03 | T-05-05 | DRAFT workbook includes unresolved rows and withholds accepted totals | unit | `uv run pytest tests/test_dossier.py::test_draft -x` | ❌ W0 | ⬜ pending |
| 05-W0-07 | 00 | 0 | DOC-01 / DOC-02 | T-05-01 / T-05-04 | Excel COM fill/recalc/PDF; `UpdateLinks=0`; `IgnorePrintAreas=False`; skipped without Excel | integration (`requires_excel`) | `uv run pytest tests/test_office.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_dossier.py` — template selection, fingerprint, cell-diff, print manifest, checking XLSX sheets/rows, DRAFT totals (no Excel needed)
- [ ] `tests/test_office.py` — Excel COM fill/recalc/PDF, marked `requires_excel` (skipped when Excel/pywin32 absent)
- [ ] `tests/fixtures/` — extracted template fingerprint + expected checking XLSX JSON from the K95/K98 samples
- [ ] Framework install: `uv add "pywin32>=312"` — required before `test_office.py` can run live
- [ ] Reuse existing `tests/conftest.py`; fixtures-only additions beyond pywin32

*Existing pytest infrastructure covers the framework. Wave 0 is new test files + golden fixtures + one dependency.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Compact PDF preview and final user approval of the combined print-set PDF | DOC-02 / D-11 / D-13 | Manifest hash is automated; visual page quality and final accept are operator-judged | After Wave 0 manifest test is green, review the compact PDF preview against `BIA1 → DM → PYC → NT → KT → KL` and approve only if page count/order match |
| Official XLSM/PDF promotion vs diagnostic clone | DOC-01 / D-05 | Staging vs promotion is a human checkpoint; cell-diff is automated | Confirm a mapped core-versus-Excel mismatch leaves only a non-final diagnostic clone and does not produce an official PDF |
| Live Excel COM fill of the sample K95/K98 XLSM | DOC-01 / DOC-02 | Requires installed Excel + pywin32; CI skips `requires_excel` | On the host machine, run `uv run pytest tests/test_office.py -m requires_excel`; confirm source templates are unchanged and output paths are new |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 25s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
