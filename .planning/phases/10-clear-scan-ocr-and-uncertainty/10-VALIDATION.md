---
phase: "10"
slug: "clear-scan-ocr-and-uncertainty"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-13"
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded from `10-RESEARCH.md` § Validation Architecture. Task IDs filled by planner.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x, `pythonpath=["src"]`, `--import-mode=importlib` |
| **Config file** | `pyproject.toml` (existing `requires_excel`; add `requires_tessdata`) |
| **Quick run command** | `uv run pytest tests/test_ocr_runtime.py -x` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | ~90 seconds (full suite; tessdata tests extra when language packs present) |

---

## Sampling Rate

- **After every task commit:** Run the task's owned pytest file/k-filter
- **After every plan wave:** Run `uv run pytest`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 90 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 10-01-T1 | 10-01 | 1 | PDF-08 | T-10-01 | Wave 0 names collected (missing/guard/no_install/mapping/setup) | collect | `uv run pytest --collect-only tests/test_ocr_runtime.py tests/test_culvert_evidence.py -q` | ❌ W0 | ⬜ pending |
| 10-01-T2 | 10-01 | 1 | PDF-08 | T-10-01 | Diagnostic names missing tessdata; require_ocr blocks scan; vector unblocked | unit | `uv run pytest tests/test_ocr_runtime.py::test_ocr_missing_names_component tests/test_ocr_runtime.py::test_ocr_guard_blocks_scan_ops tests/test_ocr_runtime.py::test_ocr_guard_leaves_vector_unblocked -q` | ❌ W0 | ⬜ pending |
| 10-01-T2 | 10-01 | 1 | PDF-08 | T-10-02 | Scan op does not auto-install | unit | `uv run pytest tests/test_ocr_runtime.py::test_ocr_scan_op_no_install -q` | ❌ W0 | ⬜ pending |
| 10-01-T2 | 10-01 | 1 | PDF-07 | T-10-04 | OCR proposal keeps extractor_original + method=ocr; edit/approve reuse existing gate | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_proposal_method_extractor_original tests/test_culvert_evidence.py::test_ocr_manual_edit_not_extractor_success tests/test_culvert_evidence.py::test_ocr_extract_approve_existing_gate -q` | ❌ W0 | ⬜ pending |
| 10-01-T2 | 10-01 | 1 | PDF-07 | T-10-03 | OCR bbox maps to unrotated space (rotation-270) | unit (`requires_tessdata`) | `uv run pytest tests/test_ocr_runtime.py::test_ocr_mapping_unrotated_rotation270 -q` | ❌ W0 | ⬜ pending |
| 10-01-T3 | 10-01 | 1 | PDF-08 | — | CLI/MCP parity for ocr_status | unit | `uv run pytest tests/test_kcs_mcp.py::test_parity_ocr_status tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher -q` | ❌ W0 | ⬜ pending |
| 10-02-T1 | 10-02 | 2 | PDF-09 | T-10-05 | Pass disagreement / empty / no confidence / side-by-side PNGs | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_uncertainty_no_zero_no_neighbor tests/test_culvert_evidence.py::test_ocr_light_pass_once tests/test_culvert_evidence.py::test_ocr_no_confidence_key tests/test_culvert_evidence.py::test_ocr_side_by_side_artifacts -q` | ❌ W0 | ⬜ pending |
| 10-02-T2 | 10-02 | 2 | PDF-09 | T-10-D04 | Vector U+FFFD asks before OCR | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_d04_switch_asks_first -q` | ❌ W0 | ⬜ pending |
| 10-03-T1 | 10-03 | 3 | PDF-07 | T-10-04 | OCR grid extractor_original; empty cells stay empty | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_grid_extractor_original tests/test_culvert_evidence.py::test_ocr_grid_empty_stays_empty -q` | ❌ W0 | ⬜ pending |
| 10-03-T2 | 10-03 | 3 | PDF-09 | T-10-05 | group_issues clusters raster issues by cause; inventory bbox recorded | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_group_issues_raster_causes tests/test_culvert_evidence.py::test_ocr_inventory_image_bbox -q` | ❌ W0 | ⬜ pending |
| 10-04-T1 | 10-04 | 4 | PDF-08 | T-10-08 | Setup dry-run has no network; mocked confirm writes provenance; no setx | unit | `uv run pytest tests/test_ocr_runtime.py::test_ocr_setup_dry_run_no_network tests/test_ocr_runtime.py::test_ocr_setup_confirm_mocked tests/test_ocr_runtime.py::test_ocr_no_setx -q` | ❌ W0 | ⬜ pending |
| 10-04-T1 | 10-04 | 4 | BASE-01 | — | K95/K98 + existing vector evidence stay green | regression | `uv run pytest -q` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_ocr_runtime.py` — diagnostic/guard/mapping contracts (PDF-08 + locator chain)
- [ ] marker `requires_tessdata` in `pyproject.toml` + skip when language data missing
- [ ] Fixture PDF with table image using `arial.ttf` (RESEARCH pitfall 3)
- [ ] pytest already installed — no new framework

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Real-scan OCR quality vs. template dossier | PDF-07 | Live scan quality needs D-10 tessdata + human judgment | After tessdata install, OCR a real BOQ image page; engineer confirms/edits proposals |
| Uncertainty flags match what a KCS engineer would flag | PDF-09 | Ambiguous units/blur are domain judgment | Review issue queue on a real scan; confirm no silent fill |
| EVAL accuracy | — | Held out; `accuracy_not_demonstrated` until eval run | Do not infer accuracy from unit tests |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 90s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
