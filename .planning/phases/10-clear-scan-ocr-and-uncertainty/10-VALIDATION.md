---
phase: "10"
slug: "clear-scan-ocr-and-uncertainty"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-13"
validated: "2026-09-14"
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded from `10-RESEARCH.md` § Validation Architecture. Task IDs filled by planner.
> Audited 2026-09-14 after UAT close (G-10-1, a6bd4fd) — all statuses re-checked against the live suite.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x, `pythonpath=["src"]`, `--import-mode=importlib` |
| **Config file** | `pyproject.toml` (`requires_excel`, `requires_tessdata` markers) |
| **Quick run command** | `uv run pytest tests/test_ocr_runtime.py -x` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | ~90 seconds (full suite); measured 182s on 2026-09-14 with live tessdata present |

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
| 10-01-T1 | 10-01 | 1 | PDF-08 | T-10-01 | Wave 0 names collected (missing/guard/no_install/mapping/setup) | collect | `uv run pytest --collect-only tests/test_ocr_runtime.py tests/test_culvert_evidence.py -q` | ✅ | ✅ green |
| 10-01-T2 | 10-01 | 1 | PDF-08 | T-10-01 | Diagnostic names missing tessdata; require_ocr blocks scan; vector unblocked | unit | `uv run pytest tests/test_ocr_runtime.py::test_ocr_missing_names_component tests/test_ocr_runtime.py::test_ocr_guard_blocks_scan_ops tests/test_ocr_runtime.py::test_ocr_guard_leaves_vector_unblocked -q` | ✅ | ✅ green |
| 10-01-T2 | 10-01 | 1 | PDF-08 | T-10-02 | Scan op does not auto-install | unit | `uv run pytest tests/test_ocr_runtime.py::test_ocr_scan_op_no_install -q` | ✅ | ✅ green |
| 10-01-T2 | 10-01 | 1 | PDF-07 | T-10-04 | OCR proposal keeps extractor_original + method=ocr; edit/approve reuse existing gate | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_proposal_method_extractor_original tests/test_culvert_evidence.py::test_ocr_manual_edit_not_extractor_success tests/test_culvert_evidence.py::test_ocr_extract_approve_existing_gate -q` | ✅ | ✅ green |
| 10-01-T2 | 10-01 | 1 | PDF-07 | T-10-03 | OCR bbox maps to unrotated space (rotation-270) | unit (`requires_tessdata`) | `uv run pytest tests/test_ocr_runtime.py::test_ocr_mapping_unrotated_rotation270 -q` | ✅ | ✅ green |
| 10-01-T3 | 10-01 | 1 | PDF-08 | — | CLI/MCP parity for ocr_status | unit | `uv run pytest tests/test_kcs_mcp.py::test_parity_ocr_status tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher -q` | ✅ | ✅ green |
| 10-02-T1 | 10-02 | 2 | PDF-09 | T-10-05 | Pass disagreement / empty / no confidence / side-by-side PNGs | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_uncertainty_no_zero_no_neighbor tests/test_culvert_evidence.py::test_ocr_light_pass_once tests/test_culvert_evidence.py::test_ocr_no_confidence_key tests/test_culvert_evidence.py::test_ocr_side_by_side_artifacts -q` | ✅ | ✅ green |
| 10-02-T2 | 10-02 | 2 | PDF-09 | T-10-D04 | Vector U+FFFD asks before OCR | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_d04_switch_asks_first -q` | ✅ | ✅ green |
| 10-03-T1 | 10-03 | 3 | PDF-07 | T-10-04 | OCR grid extractor_original; empty cells stay empty | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_grid_extractor_original tests/test_culvert_evidence.py::test_ocr_grid_empty_stays_empty -q` | ✅ | ✅ green |
| 10-03-T2 | 10-03 | 3 | PDF-09 | T-10-05 | group_issues clusters raster issues by cause; inventory bbox recorded | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_group_issues_raster_causes tests/test_culvert_evidence.py::test_ocr_inventory_image_bbox -q` | ✅ | ✅ green |
| 10-04-T1 | 10-04 | 4 | PDF-08 | T-10-08 | Setup dry-run has no network; mocked confirm writes provenance; no setx | unit | `uv run pytest tests/test_ocr_runtime.py::test_ocr_setup_dry_run_no_network tests/test_ocr_runtime.py::test_ocr_setup_confirm_mocked tests/test_ocr_runtime.py::test_ocr_no_setx -q` | ✅ | ✅ green |
| 10-04-T2 | 10-04 | 4 | PDF-08 | T-10-08 | Permissioned fetch is a separate op; unwritable dest stops without elevation | unit + human gate | `uv run pytest tests/test_ocr_runtime.py::test_ocr_setup_unwritable_dest_stops tests/test_ocr_runtime.py::test_ocr_setup_dry_run_no_network -q` | ✅ | ✅ green (gate approved; live tessdata resolved at `%LOCALAPPDATA%\kcs-tool\tessdata`) |
| 10-05-T1 | 10-05 | 5 | PDF-07 | — | First-success field envelope re-lists D-03 clips on `artifacts[]` | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_side_by_side_artifacts -q` | ✅ | ✅ green |
| 10-05-T2 | 10-05 | 5 | PDF-09 | — | First-success grid envelope re-lists D-03 clips on `artifacts[]` | unit | `uv run pytest tests/test_culvert_evidence.py::test_ocr_grid_first_success_artifacts -q` | ✅ | ✅ green |
| BASE-01 | 10-04 | 4 | BASE-01 | — | K95/K98 + existing vector evidence stay green | regression | `uv run pytest -q` | ✅ | ✅ green (444 passed, 0 failed, 0 skipped) |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_ocr_runtime.py` — diagnostic/guard/mapping contracts (PDF-08 + locator chain)
- [x] marker `requires_tessdata` in `pyproject.toml` + skip when language data missing
- [x] Fixture PDF with table image using `arial.ttf` (RESEARCH pitfall 3)
- [x] pytest already installed — no new framework

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Real-scan OCR quality vs. template dossier | PDF-07 | Live scan quality is human judgment, not a threshold unit tests can pin | tessdata is installed (vie+eng, smoke ok). OCR a real BOQ image page; engineer confirms/edits proposals |
| Uncertainty flags match what a KCS engineer would flag | PDF-09 | Ambiguous units/blur are domain judgment | Review issue queue on a real scan; confirm no silent fill |
| Judgment-tier must-NOTs (11 flagged, 2 confirmed) in `10-VERIFICATION.md` | PDF-07/PDF-08/PDF-09 | Adversarial "what should the tool refuse to do" checks | Walk the must-NOT list in `10-VERIFICATION.md` § Judgment-tier against a live run |
| EVAL accuracy | — | Held out; `accuracy_not_demonstrated` until eval run | Do not infer accuracy from unit tests |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 90s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-09-14

---

## Validation Audit 2026-09-14

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

Audited in State A after UAT close (G-10-1 fixed in `a6bd4fd`). Every requirement in
scope (PDF-07, PDF-08, PDF-09, BASE-01) maps to at least one named test that exists and
runs green; `uv run pytest -q` → 444 passed, 0 failed, 0 skipped. Three map rows
(10-04-T2, 10-05-T1, 10-05-T2) were added during this audit — the tests existed and were
green, but the seeded map had never been reconciled with them. No gap rows remained, so
no Nyquist auditor was spawned and no tests were generated.

Not covered by design: real-scan OCR accuracy and the judgment-tier must-NOT walk —
both listed under Manual-Only. `10-VERIFICATION.md` § Advisory WR-01 (a failure after
`write_region_previews` omits on-disk clips from `artifacts[]`) stays advisory: no
failing test, not a carried-forward gap.
