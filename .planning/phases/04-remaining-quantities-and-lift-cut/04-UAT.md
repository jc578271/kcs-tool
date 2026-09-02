---
status: testing
phase: 04-remaining-quantities-and-lift-cut
source: [04-VERIFICATION.md]
started: 2026-09-02T07:22:26Z
updated: 2026-09-02T07:22:26Z
---

## Current Test

number: 1
name: D-14 preview overlay visual (LAY-02 / D-14)
expected: |
  Every D-14 overlay element is present and readable: envelope and upper-reference as the source/reference identity, centerline, generated boundaries, K95/K98 hatch, labels with class/index/side/thickness; the parameter table in previews/{section_id}.json shows target vs achieved width and any partial lift.
awaiting: user response

## Tests

### 1. D-14 preview overlay visual (LAY-02 / D-14)
expected: Open run_dir/previews/{section_id}.dxf (or the last-written preview.dxf copy) and confirm D-14 overlay elements — envelope and upper-reference, centerline, generated boundaries, K95/K98 hatch, labels with class/index/side/thickness — and confirm the JSON table shows target vs achieved width and any partial lift. Every D-14 overlay element is present and readable; JSON table matches the overlay; partial/shortfall rows are obvious.
result: [pending]

### 2. D-16 host annotated DWG copy (LAY-02 / D-16)
expected: After commit.json exists for a fixture run, optionally have AutoCAD MCP create one new DWG at output_path from LIFT_HOST_SEQUENCE. Re-hash the sample source DWG; it must match the pre-commit digest. Do not QSAVE the source. One new annotated DWG at the commit output_path; source sha256 unchanged; no per-section official DWG.
result: [pending]

## Summary

total: 2
passed: 0
issues: 0
pending: 2
skipped: 0
blocked: 0

## Gaps
