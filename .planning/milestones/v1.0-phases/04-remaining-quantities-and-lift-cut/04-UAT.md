---
status: complete
phase: 04-remaining-quantities-and-lift-cut
source: [04-VERIFICATION.md]
started: 2026-09-02T07:22:26Z
updated: 2026-09-02T07:22:26Z
---

## Current Test

[testing complete]

## Tests

### 1. D-14 preview overlay visual (LAY-02 / D-14)
expected: Open run_dir/previews/{section_id}.dxf (or the last-written preview.dxf copy) and confirm D-14 overlay elements — envelope and upper-reference, centerline, generated boundaries, K95/K98 hatch, labels with class/index/side/thickness — and confirm the JSON table shows target vs achieved width and any partial lift. Every D-14 overlay element is present and readable; JSON table matches the overlay; partial/shortfall rows are obvious.
result: pass
source: automated
evidence: "Auto-verified via real CLI preview (kcs lift --preview on fixture envelope). previews/sec-30087.dxf layers = KCS_ENVELOPE/KCS_K95/KCS_K98/KCS_REF/KCS_TIM; labels K98-L01-L/R t=0.15, K98-L02-L/R t=0.15, K95-L01-L/R t=0.25 (class/index/side/thickness); 6 HATCH, 9 LWPOLYLINE; REF/TIM/ENVELOPE each 1 LWPOLYLINE. JSON table shows width_target=8.5/10.0 vs width_achieved=8.5/10.0, per-side area 1.275/2.5, partial=false, clipped=false, warnings=[]."

### 2. D-16 host annotated DWG copy (LAY-02 / D-16)
expected: After commit.json exists for a fixture run, optionally have AutoCAD MCP create one new DWG at output_path from LIFT_HOST_SEQUENCE. Re-hash the sample source DWG; it must match the pre-commit digest. Do not QSAVE the source. One new annotated DWG at the commit output_path; source sha256 unchanged; no per-section official DWG.
result: pass
source: automated
evidence: "Full CLI flow (preview x2 -> approve-section x2 -> approve-range -> commit) produced one commit.json with single output_path, both sections, 12 components, host_sequence present. AutoCAD MCP (live host, acad.exe) drew per LIFT_HOST_SEQUENCE: 6 boundary polylines + 6 SOLID hatches on KCS_K98/KCS_K95 + 6 label texts at centroids (K98-L01-L/R t=0.15, K98-L02-L/R t=0.15, K95-L01-L/R t=0.25). Saved one new DWG to out/annotated_lift_cut.dwg (AC1032 host default, 17.0 MB). Source DWG sha256 unchanged (e65bc3f7...); no per-section official DWG."

## Summary

total: 2
passed: 2
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps
