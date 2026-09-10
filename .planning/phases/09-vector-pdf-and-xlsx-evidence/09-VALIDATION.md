---
phase: "09"
slug: "vector-pdf-and-xlsx-evidence"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-10"
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 |
| **Config file** | `pyproject.toml` (`pythonpath = ["src"]`, `--import-mode=importlib`) |
| **Quick run command** | `uv run pytest --ignore=tests/test_culvert_evidence.py -q` |
| **Full suite command** | `uv run pytest -q` |
| **Estimated runtime** | ~90 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_culvert_evidence.py -q -k "<owned requirement>"`
- **After every plan wave:** Run `uv run pytest -q` (post-merge gate used `--ignore=tests/test_culvert_evidence.py` while Wave-0 pins were intentionally RED; from 09-06 onward the full suite runs)
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 90 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 09-01 (tracer core) | 01 | 1 | ING-07 | — | run records PDF/XLSX hashes; tamper locks run | unit | `uv run pytest tests/test_culvert_evidence.py -k ing07` | ✅ | ✅ green |
| 09-01 (Wave 0 pins) | 01 | 1 | PDF-02..06, MAP-05/06 | — | 25 pinned RED tests define contracts before impl | unit | `uv run pytest tests/test_culvert_evidence.py -q` | ✅ | ✅ green |
| 09-02 (scope gate) | 02 | 2 | PDF-03 | — | foreign identity listed and awaited; filename never confirms scope | unit | `uv run pytest tests/test_culvert_evidence.py -k pdf03` | ✅ | ✅ green |
| 09-02 (inventory + tokens) | 02 | 2 | PDF-02 | — | vector/text/image/table/mixed classes; text page never reports image-table read | unit | `uv run pytest tests/test_culvert_evidence.py -k pdf02` | ✅ | ✅ green |
| 09-03 (derotated locators) | 03 | 3 | PDF-04 | — | locators correct on rotation-270 pages; rotation+space recorded | unit | `uv run pytest tests/test_culvert_evidence.py -k pdf04` | ✅ | ✅ green |
| 09-03 (region propose/decide) | 03 | 3 | PDF-04 | — | preview PNG beside source; keep required before extract | unit | `uv run pytest tests/test_culvert_evidence.py -k "region_preview or region_keep"` | ✅ | ✅ green |
| 09-04 (grid proposals) | 04 | 4 | PDF-05 | — | clipped grid keeps row/col/title/unit links; unclear grid stays pending | unit | `uv run pytest tests/test_culvert_evidence.py -k pdf05` | ✅ | ✅ green |
| 09-04 (structure edits) | 04 | 4 | PDF-05, MAP-06 | — | grid structure edits stale prior tokens | unit | `uv run pytest tests/test_culvert_evidence.py -k "grid_edit or map06_edit"` | ✅ | ✅ green |
| 09-05 (per-cell XLSX) | 05 | 5 | ING-08 | — | per-cell formula/cached evidence; missing cache is an issue, not bulk failure; locked run refuses xlsx read | unit | `uv run pytest tests/test_culvert_evidence.py -k ing08` | ✅ | ✅ green |
| 09-05 (roles/issues) | 05 | 5 | ING-08 | — | roles not inferred from filename; issues never bulk-approve; supplements require recorded hash | unit | `uv run pytest tests/test_culvert_evidence.py -k "roles or issue_group or supplement"` | ✅ | ✅ green |
| 09-06 (convention gate) | 06 | 6 | PDF-06 | — | convention confirmed before operand approve; table numbers never forced through tim | unit | `uv run pytest tests/test_culvert_evidence.py -k pdf06` | ✅ | ✅ green |
| 09-06 (field lists + batch) | 06 | 6 | MAP-05, MAP-06 | — | field-list approve; batch edits with before/after preview; conflict groups store both values | unit | `uv run pytest tests/test_culvert_evidence.py -k "field or batch or conflict"` | ✅ | ✅ green |
| 09-07 (MAP approve history) | 07 | 7 | MAP-05, MAP-06 | — | propose/approve/reject lifecycle; append-only history; tokens not areas-confirm | unit | `uv run pytest tests/test_culvert_evidence.py -k map0` | ✅ | ✅ green |
| 09-07 (golden regression) | 07 | 7 | MAP-05, MAP-06 | — | K95/K98 goldens byte-identical after phase changes | integration | `uv run pytest -q` + `git diff --stat tests/golden/` | ✅ | ✅ green |
| 09-07 (MCP envelopes) | 01–07 | 1–7 | ING-07, ING-08 | — | typed MCP tools route culvert ops | unit | `uv run pytest tests/test_kcs_mcp.py -k culvert` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_culvert_evidence.py` — 25 Wave-0 tests pinned RED by plan 09-01; all flipped green by plans 09-02..09-06 (each plan owned its pins)
- [x] `tests/conftest.py` — shared fixtures (pre-existing)
- [x] pytest via `pyproject.toml` — pre-existing

*Existing infrastructure covers all phase requirements; Wave 0 was executed inside 09-01 as the pinned-RED contract.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Region/cluster preview PNG visual correctness | PDF-04 | Pixel-level plausibility of the proposed region against the source page is a human judgment | Open `run/culvert/regions/<id>/preview.png` beside the source PDF page; confirm the rect covers the intended region |
| Vector-PDF table numbers match template dossier values | PDF-05, ING-08 | Cross-document numeric agreement needs the approved sample for judgment | Compare a filled dossier cell value with the grid cell evidence token path recorded in audit JSON |
| EVAL accuracy status | — (DEV-SET/HOLD-OUT-PLAN) | Held out by design; `accuracy_not_demonstrated` until an eval run is performed | Do not infer accuracy from tests; EVAL phase owns it |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 90s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-09-10