---
status: testing
phase: 10-clear-scan-ocr-and-uncertainty
source: [10-VERIFICATION.md]
started: 2026-09-14T10:30:03Z
updated: 2026-09-14T10:30:03Z
---

## Current Test

number: 1
name: D-04 U+FFFD switch.json write
expected: |
  Keep a region whose vector get_text("words") includes U+FFFD; run kcs culvert
  --ocr-switch. run/culvert/ocr/{region_id}.switch.json is written with
  method_from=vector, method_to=ocr, offending words kept; checkpoint action
  contains --ocr-propose; no method=ocr proposal from the switch op. Inventory
  and propose_fields still do not OCR.
awaiting: user response

## Tests

### 1. D-04 U+FFFD switch.json write
expected: Keep a region whose vector `get_text("words")` includes U+FFFD; run `kcs culvert --ocr-switch`; then inventory / propose_fields still do not OCR. `run/culvert/ocr/{region_id}.switch.json` written with `method_from=vector`, `method_to=ocr`, offending words kept; checkpoint action contains `--ocr-propose`; no `method=ocr` proposal from the switch op.
result: [pending]

### 2. OCR-grid empty hole and >=90% pending
expected: OCR-grid a kept region whose grouped words leave a blank slot, and a second region whose grouped bbox covers >=90% of the page. Hole cell `raw=''`, `value` null, `status=empty`, `issue=empty_cell` — never `'0'` or a neighbour value. Oversized grouping `status=pending` with a basis and re-propose action.
result: [pending]

## Summary

total: 2
passed: 0
issues: 0
pending: 2
skipped: 0
blocked: 0

## Gaps
