---
phase: 04
slug: remaining-quantities-and-lift-cut
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-09-02
---

# Phase 04 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_lift.py tests/test_reconcile.py -x` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | ~20 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_lift.py tests/test_reconcile.py -x`
- **After every plan wave:** Run `uv run pytest`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 20 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 04-W0-01 | 00 | 0 | QTY-04 | T-04-04 | nền-only remaining reconstruction; lề excluded from every operand | unit (golden row) | `uv run pytest tests/test_reconcile.py::test_nen_only_remaining -x` | ❌ W0 | ⬜ pending |
| 04-W0-02 | 00 | 0 | QTY-04 | T-04-04 | workbook `Còn lại`/`Tổng NT` mismatch pauses at a named checkpoint; never auto-fixed | unit | `uv run pytest tests/test_reconcile.py::test_mismatch_checkpoint -x` | ❌ W0 | ⬜ pending |
| 04-W0-03 | 00 | 0 | QTY-04 | T-04-04 | negative `remaining_after` preserved signed; overrun approval required; never clamped | unit | `uv run pytest tests/test_reconcile.py::test_overrun_negative -x` | ❌ W0 | ⬜ pending |
| 04-W0-04 | 00 | 0 | LAY-01 | T-04-03 | K98 = 2 lifts × 0.15 @ 8.5 half-width from sample-excerpt fixture | unit (golden) | `uv run pytest tests/test_lift.py::test_k98_lift_geometry -x` | ❌ W0 | ⬜ pending |
| 04-W0-05 | 00 | 0 | LAY-01 | T-04-03 | K95 = 0.25 m lifts; bottom partial lift identified with actual thickness | unit | `uv run pytest tests/test_lift.py::test_partial_bottom_lift -x` | ❌ W0 | ⬜ pending |
| 04-W0-06 | 00 | 0 | LAY-01 | T-04-03 | clip to envelope; shortfall flagged; disconnected components retained; never bridged | unit | `uv run pytest tests/test_lift.py::test_clip_shortfall_and_components -x` | ❌ W0 | ⬜ pending |
| 04-W0-07 | 00 | 0 | LAY-02 | T-04-05 | override changes preview hash and invalidates prior lift approval | unit | `uv run pytest tests/test_lift.py::test_override_invalidates_approval -x` | ❌ W0 | ⬜ pending |
| 04-W0-08 | 00 | 0 | LAY-02 | T-04-01 / T-04-02 | `assert_writable` + range gate refuse DWG write while any target section or the range is unapproved; source DWG never written | unit + CLI | `uv run pytest tests/test_lift.py::test_write_gate -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_reconcile.py` — nền-only reconstruction, mismatch checkpoint, negative overrun (QTY-04)
- [ ] `tests/test_lift.py` — K98/K95 lift geometry, partial bottom lift, clip shortfall/components, override invalidation, write gate (LAY-01/LAY-02)
- [ ] `tests/fixtures/tonghop_k98_excerpt.json` + `tonghop_k95_excerpt.json` + `tests/fixtures/lift_envelope.dxf` (symmetric tracer) + `tests/fixtures/lift_envelope_asymmetric.dxf` (30700, W 5.45/5.26) — sample-derived golden data for LAY-01
- [ ] `tests/fixtures/reconcile_nen_row.json` — golden per-station nền reconciliation row (from `Chi tiet KL DAP NEN theo MC.xlsx`)
- [ ] Reuse existing `tests/fixtures/` and `tests/conftest.py` shared helpers; fixtures-only additions, no new framework install

*Existing pytest infrastructure covers the framework. Wave 0 is new test files + golden fixtures only.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Visual overlay of source/reference lines, confirmed centerline, fill envelope, generated boundaries, K95/K98 hatch, and labels | LAY-02 / D-14 | Preview overlay is a human checkpoint; PNG/DXF is hashed but visual correctness is operator-judged | Review one complete section preview against the sample envelope; confirm every D-14 overlay element is present before approving |
| Final annotated DWG copy via AutoCAD MCP after range approval | LAY-02 / D-16 | Requires live AutoCAD host; source-DWG immutability cannot be proven headless | After Wave 0 write-gate is green, operator runs the approved commit path; confirm a new DWG path is created and the source hash is unchanged |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 20s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
