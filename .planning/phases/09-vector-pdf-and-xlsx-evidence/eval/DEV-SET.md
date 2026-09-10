# Development Set — KM122+000 Culvert Sources (Phase 09)

**Written:** 2026-09-10
**Plan:** 09-07 (phase 09-vector-pdf-and-xlsx-evidence)
**Status: development-only.** These files are READ-ONLY development sources —
**not approved answers, not golden, not independent hold-out** (09-CONTEXT:
"Bộ KM122 là nguồn phát triển, không là golden hoặc hold-out độc lập").

## What this set is for

- Building and exercising the Phase 09 evidence pipeline (run manifest,
  page inventory, scope gate, region/grid proposals, per-cell XLSX evidence,
  convention tables, edit/reject/confirm tokens) against real files.
- Phase 10 may benchmark its OCR backend on this development set to prove the
  backend runs; nothing here may be used to claim extractor accuracy.
- Never a scoring set: EVAL-01/02 need an independent locked hold-out that does
  not exist (see HOLD-OUT-PLAN.md).

## Development sources

Hashes below are the sha256 prefixes recorded by the live probes in
`.planning/phases/09-vector-pdf-and-xlsx-evidence/09-RESEARCH.md`
(2026-09-09). Full sha256 values are recorded per run in each run's
`run.json` manifest (`start_run`); a run whose source bytes change is locked,
never re-baselined (ING-07).

| Role | File (under `templates/betong-cong-km122+000/`) | sha256 prefix | Observed shape |
|------|--------------------------------------------------|---------------|----------------|
| Vector PDF (BVTC schedule drawing) | `01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` | `93b1ab86` | 57 pages, rotation 270 on every page; title-block words coexist with an embedded BOQ image table; DG122 marks on some pages stay suspect (PDF-02/03) |
| XLSX — reference quantity book | `02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` | `fc3404cb` | 6 sheets, 220 formulas, 0 missing caches, 0 external links; role columns F/G/H/I/J with "BVTC Trang …" references. The `_Chuan` FILENAME confers no authority (T-09-03, D-11) |
| XLSX — takeoff workbook | `02 Khoi luong CH KM122+000 (1).xlsx` | `7fac5b93` | 3 sheets, 283 formulas (141 str + 1 ArrayFormula), one missing-cache cell (O8), XLOOKUP, a leftover 2x2x2 identity on `KL mối nối`, kg/m table W4:X17 |
| XLSX — order sheet | `Don_dat_hang_KM122+000_1_sheet.xlsx` | `df8acaf1` | 1 sheet, 17 merged ranges, 17 formulas all `cached=None` |

## Not approved answers

- No value, formula, cached result or total in these files is an expected
  answer, golden fixture or approved operand. Extraction is not approval
  (REQUIREMENTS.md § Acceptance contract).
- Where two sources contradict for the same component/scope, both sides stay
  stored with their own role and locator — no winner is chosen in Phase 09
  (D-16); the engineer decides, not the filename and not this document.
- Unresolved totals remain engineer decisions to be reported and decided
  (REQUIREMENTS.md § Output and engineering decisions); they are deliberately
  NOT copied into this set or into HOLD-OUT-PLAN.md as expected values.
- The two nền golden fixtures `tests/golden/k95_km30620_km30800.json` and
  `tests/golden/k98_km30087_km30220.json` are the K95/K98 regression contract,
  never cross-used as culvert gold or hold-out.

## Critical-field types (what a later EVAL would score)

Per REQUIREMENTS.md, "critical field" is a number used to compute, reconcile or
order, or a property that decides how to read it. Development-set critical
fields fall into these types:

1. **number** — the numeric value itself (proposed vs raw source string; exact
   match, no numeric tolerance).
2. **unit** — mm vs m, m³, m², kg/m, purchase units; a correct number with a
   wrong unit is a wrong critical field.
3. **component** — thân cống, đầu cống, gia cố, lớp lót, mối nối; the assignment
   of a value to a component must be right, not merely present.
4. **role** — BVTC vs bóc tách vs đặt hàng; proposed from headers/cells only,
   never from a `_Chuan`-style filename (D-11, T-09-03).
5. **mark** — rebar / steel symbol text on the drawing.
6. **diameter** — diameter symbol + value (rebar/pipe), confirmed per region
   convention (D-13).
7. **quantity/scope** — counts and ranges: số lượng, phạm vi đầu thượng/hạ lưu,
   "cả 2 đầu" notes, sheet/page set identity.

Locator correctness (file/page/bbox or sheet/cell, rotation-aware for PDF) is
scored separately — see MATCHING-RULES.md.