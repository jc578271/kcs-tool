---
status: testing
phase: 05-kcs-dossier-export
source: [05-VERIFICATION.md]
started: 2026-09-04T06:20:00Z
updated: 2026-09-04T06:20:00Z
---

## Current Test

number: 1
name: Open a promoted K95 or K98 XLSM in Excel with VBA enabled
expected: |
  Macros run, named ranges intact, six print-set print areas unchanged, ActiveX controls render, In HS/Muc luc cover metres equal the requested range, Lýtrinh N/O band is that range only
awaiting: user response

## Tests

### 1. Open a promoted K95 or K98 XLSM in Excel with VBA enabled
expected: Macros run, named ranges intact, six print-set print areas unchanged, ActiveX controls render, In HS/Muc luc cover metres equal the requested range, Lýtrinh N/O band is that range only
result: [pending]

### 2. Eyeball the promoted PDF (harvested 05-05 human-check)
expected: Page order BIA1 then DM then PYC then NT then KT then KL; no DATA/Tong hop/code-in/ĐO CHAT pages; print areas honored visually; no blank pages; a DIAGNOSTIC clone is not the promoted pair when cell_diff still has diffs
result: [pending]

### 3. Confirm staging-vs-promotion discipline
expected: A mapped diff leaves only a DIAGNOSTIC clone under dossier/staging/ and no official pair; a clean fill plus approved manifest/PDF promotes one shared-stem XLSM/PDF pair under run_dir/dossier/ and never overwrites the source template
result: [pending]

### 4. Open checking.xlsx in Excel
expected: Sheets Theo lý trình, Khoảng AEA, Lớp K; V_check/delta formulas compute; V_core stored numbers match the core; DRAFT title/filename when the run is blocked
result: [pending]

## Summary

total: 4
passed: 0
issues: 0
pending: 4
skipped: 0
blocked: 0

## Gaps