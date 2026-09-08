---
status: complete
phase: 05-kcs-dossier-export
source: [05-VERIFICATION.md]
started: 2026-09-04T06:20:00Z
updated: 2026-09-04T07:34:31Z
---

## Current Test

[testing complete]

## Tests

### 1. Open a promoted K95 or K98 XLSM in Excel with VBA enabled
expected: Macros run, named ranges intact, six print-set print areas unchanged, ActiveX controls render, In HS/Muc luc cover metres equal the requested range, Lýtrinh N/O band is that range only
result: pass
evidence: Automated live (uat_auto_report.json, both arms). Excel COM opened each promoted XLSM read-only and CalculateFull succeeded; live recalc dtich!D26 == core (K95 734.55, K98 0.0). Defined names template==promoted (599 K95 / 600 K98). All six print areas byte-equal the template (BIA1/DM/PYC/NT/KT/KL). ActiveX ctrlProps 74/75 parts + OLE embeddings + VML preserved; K98 xl/vbaProject.bin kept. In HS!B2/Muc luc!D2 = 30620/30087 and In HS!D2/Muc luc!E2 = 30800/30220 == requested range. Lýtrinh N band = closed [start,end] only (first 30620/30087, last 30800/30220), row after band cleared, full mapped re-projection on the promoted file: 0 diffs. Residual human-only: clicking an ActiveX button and watching a macro execute on screen.

### 2. Eyeball the promoted PDF (harvested 05-05 human-check)
expected: Page order BIA1 then DM then PYC then NT then KT then KL; no DATA/Tong hop/code-in/ĐO CHAT pages; print areas honored visually; no blank pages; a DIAGNOSTIC clone is not the promoted pair when cell_diff still has diffs
result: pass
evidence: Automated (pymupdf + manifest, both arms). Page count 8 == manifest expected per-sheet blocks BIA1:1 DM:1 PYC:1 NT:2 KT:2 KL:1; every page block matched distinctive in-sheet strings from the promoted XLSM (order BIA1→DM→PYC→NT→KT→KL). No blank pages. No TONG HOP / DO CHAT leak tokens on any page. Promoted filenames carry no DIAGNOSTIC prefix; staging retains the DIAGNOSTIC pair. Residual human-only: pixel-level print aesthetics.

### 3. Confirm staging-vs-promotion discipline
expected: A mapped diff leaves only a DIAGNOSTIC clone under dossier/staging/ and no official pair; a clean fill plus approved manifest/PDF promotes one shared-stem XLSM/PDF pair under run_dir/dossier/ and never overwrites the source template
result: pass
evidence: Automated live on a tampered template copy (formula dtich!D26 -> =D25+1 edited via COM on our own copy). Dirty fill: DossierError "mapped core-vs-Excel diff at dtich!D26 (core 734.55 vs excel -2146826273.00)", cell_diff.json first=D26 count=3, DIAGNOSTIC.xlsm staged only, --pdf refused ("3 mapped cell diff(s) remain"), no staged PDF, no official pair. Clean chain: fill (cell_diff 0) -> manifest -> approve -> PDF (8 pages) -> approve -> promote_pair produced one shared-stem pair (e.g. 04-1 KCS K95Km30+620-Km30+800dot 13 ok.xlsm/.pdf), promoted XLSM byte-identical to staged, staging retained DIAGNOSTIC xlsm+pdf, source template sha256 unchanged after fill, export, and promote.

### 4. Open checking.xlsx in Excel
expected: Sheets Theo lý trình, Khoảng AEA, Lớp K; V_check/delta formulas compute; V_core stored numbers match the core; DRAFT title/filename when the run is blocked
result: pass
evidence: Automated (both arms). checking.xlsx: sheets exactly [Theo lý trình, Khoảng AEA, Lớp K]; =C{r}*(D{r}+E{r})/2 and =G{r}-F{r} present on all interval rows (K95 10, K98 8); V_core stored == remaining_volume.json volumes on every row. Excel COM CalculateFull: V_check == V_core on all rows, max |delta| = 0.0. Blocked run (mismatch row injected) produced checking-DRAFT.xlsx titled "Theo lý trình (DRAFT)".

## Summary

total: 4
passed: 4
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none]