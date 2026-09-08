---
phase: 03
slug: confirmed-dwg-geometry
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-08-30
---

# Phase 03 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_area.py -x` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | ~20 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_area.py -x`
- **After every plan wave:** Run `uv run pytest`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 20 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 03-W0-01 | 00 | 0 | ING-03 | T-03-01 / T-03-03 | Parse committed DXF only; `$INSUNITS` + known-dimension; never QSAVE / never `msp.units` | unit + golden | `uv run pytest tests/test_cad.py -x` | ❌ W0 | ⬜ pending |
| 03-W0-02 | 00 | 0 | MAP-01 | T-03-02 | Profile proposes candidates only; never auto-approves a role | unit | `uv run pytest tests/test_profile.py -x` | ❌ W0 | ⬜ pending |
| 03-W0-03 | 00 | 0 | MAP-02 | T-03-02 / T-03-07 | One-summary approval bound to content hash; change invalidates; not-applicable roles | unit | `uv run pytest tests/test_confirm.py -x` | ❌ W0 | ⬜ pending |
| 03-W0-04 | 00 | 0 | MAP-03 | T-03-05 | Repair proposals show before/after coords; reject → re-pick or named exclude; never auto-fallback | unit | `uv run pytest tests/test_geometry.py -x` | ❌ W0 | ⬜ pending |
| 03-W0-05 | 00 | 0 | MAP-04 | T-03-01 / T-03-07 | Unanswered checkpoint / token mismatch refuses aggregate and CAD/Excel writes | unit | `uv run pytest tests/test_confirm.py::test_write_refusal -x` | ❌ W0 | ⬜ pending |
| 03-W0-06 | 00 | 0 | GEO-01 | T-03-02 | Per-kind areas; disconnected-component sums; confirmed lobe sums; no signed netting | unit | `uv run pytest tests/test_area.py -x` | ❌ W0 | ⬜ pending |
| 03-W0-07 | 00 | 0 | GEO-02 | T-03-04 | Unclosed/self-intersecting stay named exceptions; never in approved totals; no `make_valid` | unit | `uv run pytest tests/test_area.py::test_exception_list -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `uv add "ezdxf>=1.4.4,<2" "shapely==2.1.2"` — approved runtime deps (not installed)
- [ ] `tests/fixtures/` DXF (or geometry.json) — extracted once via AutoCAD MCP from `BVHC dao dap dot 13.dwg`; committed so tests need no AutoCAD
- [ ] `tests/test_cad.py` — DXF parse, `$INSUNITS` read, layer/color filter, closed flag, bulge-vs-chord fixture
- [ ] `tests/test_profile.py` — profile proposal-not-approve, run-local override vs promote, version snapshot
- [ ] `tests/test_confirm.py` — approval tokens, invalidation-on-change, not-applicable, paused-run write refusal
- [ ] `tests/test_geometry.py` — region-bound discovery, entity-in-two-regions (D-03), repair proposals (D-08..D-10), split-lobes
- [ ] `tests/test_area.py` — per-kind areas, disconnected sums (D-12), exception list + no `make_valid` (D-16)

*Fixtures are generated once via the AutoCAD MCP sequence and committed; tests must not require AutoCAD at runtime.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| AutoCAD MCP open-without-QSAVE then `save_as_dxf` to run/work | ING-03 | Requires live AutoCAD host; LISP/File IPC not headless | After Wave 0 fixture exists, operator opens sample DWG via AutoCAD MCP, confirms source hash unchanged, working DXF lands under the run |
| Visual section-approval summary (entity handles, roles, closures, repairs) | MAP-02 | Human checkpoint is the product, not a mock | Review one complete section summary against the sample DXF; changing a pick must invalidate the token |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 20s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
