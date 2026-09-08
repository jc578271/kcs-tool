---
phase: "07"
slug: "confirmed-pdf-image-ingest"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-05"
---

# Phase 07 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x (`>=8,<10`), `--import-mode=importlib`, `pythonpath=["src"]` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_pdf_ingest.py tests/test_pdf_calibration.py tests/test_pdf_geometry.py tests/test_pdf_volume.py -q` |
| **Full suite command** | `uv run pytest -q` |
| **Estimated runtime** | ~30 seconds (unit fixtures synthesized with PyMuPDF; no AutoCAD/Excel required) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_pdf_ingest.py tests/test_pdf_calibration.py tests/test_pdf_geometry.py tests/test_pdf_volume.py -q`
- **After every plan wave:** Run `uv run pytest -q`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 07-W0-01 | 00 | 0 | ING-05 | T-07-01 | PDF/image sources register with hashes; images accepted after allowlist extension | unit | `uv run pytest tests/test_pdf_ingest.py -x -q` | ✅ (13 tests) | ✅ green |
| 07-W0-02 | 00 | 0 | ING-05 | T-07-02 | Page list + thumbnails; region proposal stored; station label proposal via words (user confirms) | unit | `uv run pytest tests/test_pdf_ingest.py -x -q` | ✅ (13 tests) | ✅ green |
| 07-W0-03 | 00 | 0 | ING-05 | T-07-03 | Calibration: anchors+scales derive in Decimal; H/V independent; fail-closed on bad anchors; section-local | unit | `uv run pytest tests/test_pdf_calibration.py -x -q` | ✅ (12 tests) | ✅ green |
| 07-W0-04 | 00 | 0 | ING-05 | T-07-04 | Two-step approval: geometry token stale after line edit, calibration kept; calibration change invalidates both | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ✅ (14 tests) | ✅ green |
| 07-W0-05 | 00 | 0 | ING-05 | T-07-05 | Vector picks + fragments-as-one-line; raster drafts registered as untrusted, never computed unconfirmed | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ✅ (14 tests) | ✅ green |
| 07-W0-06 | 00 | 0 | ING-05 | T-07-06 | Unconfirmed/low-confidence section stays uncomputed (paused, no totals) | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ✅ (14 tests) | ✅ green |
| 07-W0-07 | 00 | 0 | ING-05 | T-07-07 | Confirmed section areas → `compute_section_areas` kinds → bridge → `compute_aea` intervals/totals | unit | `uv run pytest tests/test_pdf_volume.py -x -q` | ✅ (4 tests) | ✅ green |
| 07-W0-08 | 00 | 0 | RUN-01 | T-07-08 | Same numbers via core/CLI/MCP (envelope parity pattern) | unit (async) | `uv run pytest tests/test_kcs_mcp.py -q` | ✅ (11 tests) | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

*Verified 2026-09-07: full suite `uv run pytest -q` → 336 passed, exit 0 (includes UAT gap-closure tests from 07-06/07-07: title-block range skip, derived `pdf-p{page}-{canonical}` id, centroid-hash lobe ids, `--lobes`).*

---

## Wave 0 Requirements

- [x] `tests/test_pdf_ingest.py` — source registration (images), pages/regions/station proposals
- [x] `tests/test_pdf_calibration.py` — anchors → scales → transform, Decimal, fail-closed
- [x] `tests/test_pdf_geometry.py` — picks/fragments/edits, tokens, unconfirmed-stays-uncomputed
- [x] `tests/test_pdf_volume.py` — confirmed-area → TabularTable → compute_aea parity
- [x] `pyproject.toml` — move `pymupdf` from dev-group to runtime dependencies; verify by importing pymupdf
- [x] Existing pytest infrastructure covers the framework. Wave 0 is new test files + the pymupdf dependency move.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| D-16 paired vector-PDF/raster exercise vs confirmed reference geometry | ING-05 | Requires AutoCAD work-copy plot of the sample DWG; not a unit fixture | Generate vector PDF + raster twin from a work copy of `BVHC dao dap dot 13.dwg`; confirm selected sections against existing DWG geometry; record honest coverage limits (not proof for arbitrary scans). **Status: exercised in UAT 2026-09-06 — result recorded in 07-UAT.md.** |
| Antigravity raster proposals remain untrusted drafts until human confirm | ING-05 / D-10 | Host-generated proposals live outside pytest | Submit a raster draft via MCP/CLI without geometry approval and confirm compute is refused. **Status: refusal behavior is unit-tested (`tests/test_pdf_geometry.py`, 07-05 raster confirm path); the host-driven submission remains a manual spot-check.** |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved — validate-phase audit 2026-09-07 (state A, no gaps)

## Validation Audit 2026-09-07

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

*All 8 Wave-0 rows covered by existing green tests (13+13+12+14+14+4+11 automated commands); pymupdf confirmed as runtime dependency in `pyproject.toml` line 13. UAT code gaps G-07-1/G-07-4 (07-06) and G-07-2 (07-07) closed with named green tests; G-07-3 is the documented D-06 human-in-the-loop design confirmation (no code change).*