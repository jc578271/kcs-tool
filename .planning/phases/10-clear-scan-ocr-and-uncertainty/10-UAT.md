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
result: issue
reported: "auto-test (real U+FFFD vector PDF, word bbox (80,486,92,497) fully inside kept region rect (70,380,260,520)): op returned ok with needed=false, words=[], status=none and NO switch.json. The switch filter uses `rect[3] <= w[3]` where `propose_fields` uses `w[3] <= rect[3]`, so only a word reaching at/below the region bottom qualifies. Positive control (word bbox (80,536,92,547)) writes switch.json correctly, so the write branch is fine and the y1 comparison is the defect. checkpoint action/gate, no-OCR and no-approvals assertions all passed."
severity: major
evidence: 6/31 auto-test checks failed (1.4-1.9); 25/31 passed. Repro: `%TEMP%\uat10\autotest.py` (checks 1.0, 1.0b, 1.14-1.16 isolate the defect).

### 2. OCR-grid empty hole and >=90% pending
expected: OCR-grid a kept region whose grouped words leave a blank slot, and a second region whose grouped bbox covers >=90% of the page. Hole cell `raw=''`, `value` null, `status=empty`, `issue=empty_cell` — never `'0'` or a neighbour value. Oversized grouping `status=pending` with a basis and re-propose action.
result: pass
evidence: 12/12 auto-test checks passed (2.0-2.11). Two-band grouping left 2 holes with `raw=''` / `value=None` / `status=empty` / `issue=empty_cell` / no uncertainty; no cell value was `'0'` or a copied neighbour; grouped bbox at 100% of the mediabox gave `status=pending` with basis naming the >=90 percent page-frame rule; a small grouping stayed `proposed` (the guard is not a default).

## Summary

total: 2
passed: 1
issues: 1
pending: 0
skipped: 0
blocked: 0

## Gaps

- gap_id: G-10-1
  truth: "A kept region whose vector get_text('words') carries U+FFFD gets run/culvert/ocr/{region_id}.switch.json written with method_from=vector, method_to=ocr and the offending words kept, so the engineer is asked (checkpoint --ocr-propose) before any OCR runs (D-04)."
  status: failed
  reason: "auto-test: the switch op returns ok/needed=false with no switch.json for a U+FFFD word that is fully inside the kept region rect."
  severity: major
  test: 1
  root_cause: "src/kcs_core/culvert.py:488 uses `Decimal(str(rect[3])) <= Decimal(str(w[3]))` (region bottom at or above the word bottom) where propose_fields at src/kcs_core/culvert.py:206 uses `Decimal(str(w[3])) <= Decimal(str(unrot[3]))`. Both rects are the same unrotated word space, and propose_ocr_switch's own docstring claims 'the same full-containment rule as propose_fields'. The inverted y1 comparison only admits words that reach at or below the region bottom, so an ordinary in-region mojibake word is dropped: status 'none', words [], needed false, no ask."
  artifacts:
    - path: "src/kcs_core/culvert.py"
      issue: "line 488 — inverted y1 containment in propose_ocr_switch (compare with line 206 in propose_fields)"
    - path: "tests/test_culvert_evidence.py"
      issue: "test_ocr_d04_switch_asks_first uses an ASCII PDF and asserts only a non-empty checkpoint (always emitted), so the write branch and the containment were both unexercised"
  missing:
    - "Flip culvert.py:488 to `Decimal(str(w[3])) <= Decimal(str(rect[3]))` so the switch filter matches propose_fields"
    - "Tighten test_ocr_d04_switch_asks_first to assert on a real U+FFFD word fully inside the region: switch.json exists with method_from=vector/method_to=ocr and the offending word, and needed is true"
  debug_session: "inline (verify-work auto-test) — repro + positive control, no separate debug session needed"

## Deferred Follow-Ups

[none]
