# Deferred Items — Phase 10

## Deferred Items

- [ ] Pre-existing ruff E741 (ambiguous variable `l`) at `src/kcs_core/culvert.py:1212` (identity_labels join) — surfaced while running lint for 10-01; pre-existing code, out of this plan's scope. Fix opportunistically in a later phase cleanup.
- [ ] Pre-existing ruff E741 (ambiguous variable `l`) at `tests/test_kcs_mcp.py:556` (`_pdf_pick`) — same situation; out of 10-01 scope.
- [ ] Real-scan OCR quality (RESEARCH A3/A4) unmeasured on this machine — no vie/eng tessdata installed yet (D-09..D-11); after the 10-04 setup flow, OCR a real BOQ region and let the engineer judge proposal quality. EVAL thresholds (>=95% exactness / >=70% coverage) remain unmeasured acceptance thresholds, not results.