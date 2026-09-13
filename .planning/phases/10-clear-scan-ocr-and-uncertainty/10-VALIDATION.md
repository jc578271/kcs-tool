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
| TBD | TBD | 0 | PDF-08 | T-10-01 | Diagnostic names missing tessdata component | unit | `uv run pytest tests/test_ocr_runtime.py -k missing -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 0 | PDF-08 | T-10-01 | require_ocr blocks scan ops; vector ops unblocked | unit | `uv run pytest tests/test_ocr_runtime.py -k guard -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 0 | PDF-08 | T-10-02 | Scan op does not auto-install (no network, no extra writes) | unit | `uv run pytest tests/test_ocr_runtime.py -k no_install -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | PDF-07 | T-10-03 | OCR bbox maps to unrotated space (rotation-270, known glyph) | unit (`requires_tessdata`) | `uv run pytest tests/test_ocr_runtime.py -k mapping -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | PDF-07 | T-10-04 | OCR proposal keeps extractor_original + method=ocr + observed readings | unit (`requires_tessdata`) | `uv run pytest tests/test_culvert_evidence.py -k ocr -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | PDF-07 | T-10-04 | Manual edit/unapproved is not extractor success; approve uses existing gate | unit | `uv run pytest tests/test_culvert_evidence.py -k extract_approve -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | PDF-09 | T-10-05 | Pass disagreement / U+FFFD / empty cell / missing unit → issue, never fill 0 or neighbor | unit | `uv run pytest tests/test_culvert_evidence.py -k uncertainty -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | PDF-09 | T-10-05 | group_issues clusters raster issues by cause | unit | `uv run pytest tests/test_culvert_evidence.py -k issues -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | RUN-02 | — | CLI/MCP envelope parity for new OCR ops | unit | `uv run pytest tests/test_kcs_mcp.py -k ocr -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | n | BASE-01 | — | K95/K98 + existing vector evidence stay green | regression | `uv run pytest` | ✅ | ⬜ pending |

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
