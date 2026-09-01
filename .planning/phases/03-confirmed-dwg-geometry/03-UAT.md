---
status: testing
phase: 03-confirmed-dwg-geometry
source: [03-VERIFICATION.md]
started: 2026-09-01T07:57:36Z
updated: 2026-09-01T07:57:36Z
---

## Current Test

number: 1
name: AutoCAD MCP live DWG export leaves source immutable
expected: |
  After AutoCAD MCP drawing/open + save_as_dxf of the sample DWG, re-hash the source
  and confirm the working DXF is at a different path. Source sha256 unchanged; DXF
  suffix; not the DWG path.
awaiting: user response

## Tests

### 1. AutoCAD MCP live DWG export leaves source immutable
expected: Source sha256 unchanged; DXF suffix; not the DWG path
result: [pending]

### 2. Overlapping sequential discover/confirm/areas on one run
expected: No silent corruption, or a documented refusal
result: [pending]

## Summary

total: 2
passed: 0
issues: 0
pending: 2
skipped: 0
blocked: 0

## Gaps
