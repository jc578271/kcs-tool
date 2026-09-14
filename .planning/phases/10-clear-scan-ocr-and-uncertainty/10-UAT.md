---
status: complete
phase: 10-clear-scan-ocr-and-uncertainty
source: [10-VERIFICATION.md]
started: 2026-09-14T10:30:03Z
updated: 2026-09-14T17:45:00+07:00
---

## Current Test

[testing complete]

## Tests

### 1. D-04 U+FFFD switch.json write
expected: Keep a region whose vector `get_text("words")` includes U+FFFD; run `kcs culvert --ocr-switch`; then inventory / propose_fields still do not OCR. `run/culvert/ocr/{region_id}.switch.json` written with `method_from=vector`, `method_to=ocr`, offending words kept; checkpoint action contains `--ocr-propose`; no `method=ocr` proposal from the switch op.
result: pass
reverified: "First run FAILED (G-10-1: culvert.py:488 used `rect[3] <= w[3]`, so an in-region U+FFFD word gave status=none, words=[], needed=false and no switch.json — the ask never fired). Fixed in a6bd4fd by flipping the y1 comparison to match propose_fields:206, and test_ocr_d04_switch_asks_first was tightened to assert the write branch on a real U+FFFD word. Re-run: all 14 product checks (1.0-1.13) pass — switch.json written at culvert/ocr/{rid}.switch.json with method_from=vector / method_to=ocr / the offending word kept, needed=true, checkpoint gate culvert_ocr_switch with action `run culvert --ocr-propose`, no method=ocr proposal, no approvals; inventory and propose_fields never call OCR (sentinel). test_culvert_evidence.py::test_ocr_d04_switch_asks_first is red on the pre-fix code and green after."
evidence: 28/31 auto-test checks pass — the 3 failing ones (1.15, 1.16, 1.17) are the positive controls that asserted the OLD buggy predicate and the presence of the buggy line; they are expected to fail now that the defect is fixed. Repro: `%TEMP%\uat10\autotest.py`.

### 2. OCR-grid empty hole and >=90% pending
expected: OCR-grid a kept region whose grouped words leave a blank slot, and a second region whose grouped bbox covers >=90% of the page. Hole cell `raw=''`, `value` null, `status=empty`, `issue=empty_cell` — never `'0'` or a neighbour value. Oversized grouping `status=pending` with a basis and re-propose action.
result: pass
evidence: 12/12 auto-test checks passed (2.0-2.11). Two-band grouping left 2 holes with `raw=''` / `value=None` / `status=empty` / `issue=empty_cell` / no uncertainty; no cell value was `'0'` or a copied neighbour; grouped bbox at 100% of the mediabox gave `status=pending` with basis naming the >=90 percent page-frame rule; a small grouping stayed `proposed` (the guard is not a default).

## Summary

total: 2
passed: 2
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

- gap_id: G-10-1
  truth: "A kept region whose vector get_text('words') carries U+FFFD gets run/culvert/ocr/{region_id}.switch.json written with method_from=vector, method_to=ocr and the offending words kept, so the engineer is asked (checkpoint --ocr-propose) before any OCR runs (D-04)."
  status: resolved
  resolved_by: "direct fix (a6bd4fd) — no gap-closure plan; 1-line defect"
  resolved_at: 2026-09-14
  reason: "auto-test: the switch op returned ok/needed=false with no switch.json for a U+FFFD word fully inside the kept region rect."
  severity: major
  test: 1
  root_cause: "src/kcs_core/culvert.py:488 used `Decimal(str(rect[3])) <= Decimal(str(w[3]))` (region bottom at or above the word bottom) where propose_fields at src/kcs_core/culvert.py:206 uses `Decimal(str(w[3])) <= Decimal(str(unrot[3]))`. Both rects are the same unrotated word space, and propose_ocr_switch's own docstring claims 'the same full-containment rule as propose_fields'. The inverted y1 comparison only admitted words reaching at or below the region bottom, so an ordinary in-region mojibake word was dropped: status 'none', words [], needed false, no ask."
  artifacts:
    - path: "src/kcs_core/culvert.py"
      issue: "line 488 — inverted y1 containment in propose_ocr_switch (compare with line 206 in propose_fields). FIXED in a6bd4fd."
    - path: "tests/test_culvert_evidence.py"
      issue: "test_ocr_d04_switch_asks_first used an ASCII PDF and asserted only a non-empty checkpoint (always emitted), so the write branch and the containment were both unexercised. FIXED in a6bd4fd: new _cid_fffd_pdf fixture + end-to-end write-branch assertions, red on pre-fix code."
  missing: []
  debug_session: "inline (verify-work auto-test) — repro + positive control, no separate debug session needed"

## Deferred Follow-Ups

[none]
