---
phase: "9"
slug: "vector-pdf-and-xlsx-evidence"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-09"
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x (`>=8,<10`), `pythonpath = ["src"]`, `--import-mode=importlib` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` (existing — no Wave 0 install) |
| **Quick run command** | `PYTHONUTF8=1 uv run pytest tests/test_culvert_evidence.py -x -q` |
| **Full suite command** | `PYTHONUTF8=1 uv run pytest -q` |
| **Estimated runtime** | ~20 s quick (new file) / ~90 s full (~370 tests; Phase 08 ended 360 passed) |

---

## Sampling Rate

- **After every task commit:** Run the task's named `<automated>` tests; if `src/kcs_core/` was touched, also the quick run command
- **After every plan wave:** Run `PYTHONUTF8=1 uv run pytest -q`
- **Before `/gsd-verify-work`:** Full suite green + `git log --oneline <baseline>..HEAD -- tests/golden/` empty
- **Max feedback latency:** ~90 seconds (full suite); named-test verifies <20 s

---

## Per-Task Verification Map

Plan/wave/task IDs are filled by the planner. Seed rows are the phase requirements from RESEARCH Validation Architecture.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | TBD | ING-07 | T-09-02 | Culvert run over recorded PDF+XLSX; tamper/missing source locks dependents, never re-baselines | unit | `uv run pytest tests/test_culvert_evidence.py -k ing07 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | PDF-02 | T-09-05 | Inventory classes vector_text / vector_path / image_table / mixed / image_or_scan; a page with text is never reported as a successfully-read image table | unit (synthetic PDF w/ embedded image) | `uv run pytest tests/test_culvert_evidence.py -k pdf02 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | PDF-03 | T-09-03 | Scope proposals name foreign sheets/mixed identity; confirmed scope is a gate, not a filename default | unit | `uv run pytest tests/test_culvert_evidence.py -k pdf03 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | PDF-04 | T-09-05 | Rendered-view rect maps through derotation before containment; raw string + normalized value + rotation/CropBox locator | unit (rotated synthetic PDF) | `uv run pytest tests/test_culvert_evidence.py -k pdf04 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | PDF-05 | T-09-05 | Grid proposal keeps row/col/title/unit links + per-cell locator; unclear structure stays pending | unit | `uv run pytest tests/test_culvert_evidence.py -k pdf05 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | ING-08 | T-09-05 | Per-cell value/formula/cached + issues (missing cache, ArrayFormula, unverified external ref); fixture copies, not live workbooks as answers | unit | `uv run pytest tests/test_culvert_evidence.py -k ing08 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | PDF-06 | T-09-05 | Convention table per region confirmed before value approvals; table numbers never forced through tim/AEA | unit | `uv run pytest tests/test_culvert_evidence.py -k pdf06 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | MAP-05 | T-09-01 | Edit/reject/confirm ops; per-field approval list; agent param never self-certifies | unit | `uv run pytest tests/test_culvert_evidence.py -k map05 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | MAP-06 | T-09-01, T-09-02 | Edit → stale token; source change → lock; append-only history | unit | `uv run pytest tests/test_culvert_evidence.py -k map06 -x -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | MCP parity | T-09-04 | New tools in `INTEGRATE_TOOLS`; envelope parity; no traceback | unit | `uv run pytest tests/test_kcs_mcp.py -x -q` | ✅ extend | ⬜ pending |
| TBD | TBD | TBD | Regression | T-09-02 | K95/K98 goldens untouched | suite | `PYTHONUTF8=1 uv run pytest -q` + golden git-log empty | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_culvert_evidence.py` — stubs for ING-07, PDF-02..06, MAP-05/06; synthetic rotated PDF with embedded-image fixture (copy `_synthetic_pdf` scaffold from `tests/test_pdf_calibration.py`)
- [ ] In-test XLSX fixture: missing-cache formula, ArrayFormula, sheet-qualified ref — do **not** read live `templates/` as expected answers
- [ ] Extend `tests/test_kcs_mcp.py` `INTEGRATE_TOOLS` list for new culvert tools
- [ ] Framework install: none — pytest already configured

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Confirm page/sheet set for KM122+000 vs mixed-identity pages (DG122 marks, leftover sheets) | PDF-03, D-01 | Scope confirmation is a human decision; tool only proposes evidence | After inventory exists: engineer confirms/rejects proposed pages/sheets; pending list remains visible |
| Confirm region convention table (mm/m, decimal, diameter, counts) with raw→interpretation examples | PDF-06, D-13 | Number interpretation is a human convention, not an extractor default | After convention proposal: engineer confirms per region/column; unconfirmed values stay blocked |
| Dual confirmation: extracted-correctly vs fit-as-operand when PDF/XLSX contradict | MAP-05, D-16 | Choosing a winner is out of Phase 09; both sides stay with locators | After both sources are extracted: confirm each source independently; conflicting operands stay pending |
| Evaluation prep artifacts (dev set, matching rules, hold-out plan) without assigning approved answers | ROADMAP eval prep | Assigning KM122 as golden/hold-out is forbidden | Artifacts exist and say `accuracy_not_demonstrated`; no approved-answer files |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 90s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
