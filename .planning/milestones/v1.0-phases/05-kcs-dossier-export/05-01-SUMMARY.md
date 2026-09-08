---
phase: 05-kcs-dossier-export
plan: 01
subsystem: testing
tags: [pytest, openpyxl, pywin32, fixtures, nyquist, excel-com, xlsm, fingerprint]

# Dependency graph
requires:
  - phase: 04-remaining-quantities-and-lift-cut
    provides: approved run tree (run.json/areas.json/remaining.json/remaining_volume.json/previews/*.json) the checking workbook consumes
provides:
  - Wave 0 test modules tests/test_dossier.py and tests/test_office.py with the exact 05-VALIDATION.md test function names
  - D-08 template fingerprint fixtures (k95/k98), checking-workbook contract, print-set order
  - pywin32>=312 dependency + requires_excel marker
affects: [05-02 write_checking, 05-03 template_map, 05-04 fill_and_recalc, 05-05 export_pdf]

# Actuals (#2632) — pairs with the plan's `estimate` (tokens 36000, raw 36000).
# Same estimateTokens scale (chars/4 over the realized diff), never a harness token count.
actuals:
  tokens: 3407      # chars/4 over the 8 files the plan actually changed
  tasks: 2
  commits: 3

# Tech tracking
tech-stack:
  added: [pywin32>=312]
  patterns: [Wave-0 Nyquist test scaffold, D-08 structural-fingerprint fixture schema, requires_excel COM-test skipif]

key-files:
  created:
    - tests/test_dossier.py
    - tests/test_office.py
    - tests/fixtures/template_fingerprint_k95.json
    - tests/fixtures/template_fingerprint_k98.json
    - tests/fixtures/checking_xlsx_expected.json
    - tests/fixtures/print_set.json
  modified:
    - pyproject.toml
    - uv.lock

key-decisions:
  - "Fingerprint fixtures extracted from the live sample XLSMs (zipfile + openpyxl read-only, never Workbook.save) so package_parts counts, sheets, print areas and capacity are real, not invented (T-05-01/T-05-02 mitigations)"
  - "derived_formulas uses the four live D-03 cell_diff refs KL!F13 (per_station_area), KL!E14 (interval_length), KL!I14+dtich!G60 (interval_volume), dtich!G77 (printed_total); the full address list stays open for 05-03 per RESEARCH A2"
  - "capacity_lifts is 0 for both K95/K98: the template data band is station-grain (Lýtrinh L4:P191); there is no lift-grain row capacity"
  - "defined_names keeps only names whose destinations intersect writable_inputs/derived_formulas (lytrinh1); the ~599-name junk dump is excluded"

patterns-established:
  - "Wave 0 test module imports the target module (kcs_core.dossier/office) at/inside test functions so collection errors until the implementing plan lands, matching test_reconcile.py/test_lift.py"
  - "Excel COM tests marked pytest.mark.requires_excel + skipif(_excel_available()) so CI without Excel/pywin32 skips them"

requirements-completed: [DOC-01, DOC-02, DOC-03]

# Coverage (#1602) — one entry per shipped deliverable. The deliverables here are
# test/fixture files proven by the plan's `uv run python -c` verify commands (ast/json checks).
coverage:
  - id: D1
    description: "tests/test_dossier.py with all six 05-VALIDATION.md test function names and no module-top kcs_core.template_map import"
    requirement: DOC-01
    verification:
      - kind: other
        ref: "task1 uv run python -c ast/json verify (test_dossier names, no template_map import)"
        status: pass
    human_judgment: false
  - id: D2
    description: "tests/test_office.py with test_fill_and_recalc and test_export_pdf marked requires_excel and no module-top export_pdf import"
    requirement: DOC-02
    verification:
      - kind: other
        ref: "task2 uv run python -c ast verify (test_office names, requires_excel, pyproject pywin32/marker)"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-08 template fingerprint fixtures template_fingerprint_k95.json / k98.json with writable_inputs, derived_formulas (4 roles), defined_names, package_parts, capacity_rows, capacity_lifts"
    requirement: DOC-01
    verification:
      - kind: other
        ref: "task1 uv run python -c json/ast verify (k_class/has_vba, roles, parts, non-empty k95 writable_inputs/derived_formulas/capacity_rows)"
        status: pass
    human_judgment: false
  - id: D4
    description: "checking_xlsx_expected.json naming Theo lý trình / Khoảng AEA / Lớp K"
    requirement: DOC-03
    verification:
      - kind: other
        ref: "task1 uv run python -c json verify (sheets == [Theo lý trình, Khoảng AEA, Lớp K])"
        status: pass
    human_judgment: false
  - id: D5
    description: "print_set.json authoritative order BIA1 → DM → PYC → NT → KT → KL"
    requirement: DOC-02
    verification:
      - kind: other
        ref: "task1 uv run python -c json verify (order == [BIA1, DM, PYC, NT, KT, KL])"
        status: pass
    human_judgment: false

# Metrics
duration: 4min
completed: 2026-09-03
status: complete
---

# Phase 5 Plan 1: KCS Dossier Export Wave 0 Tests and Golden Fixtures Summary

**Nyquist Wave 0 test scaffold for DOC-01/02/03: six 05-VALIDATION.md-named tests in tests/test_dossier.py, two requires_excel COM tests in tests/test_office.py, and D-08 structural fingerprint fixtures extracted from the live K95/K98 sample XLSMs, plus pywin32>=312.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-09-03T13:41:38Z
- **Completed:** 2026-09-03T13:45:28Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments

- `tests/test_dossier.py` defines `test_template_selection`, `test_fingerprint_fail_closed`, `test_cell_diff`, `test_manifest`, `test_checking_workbook`, `test_draft` in the VALIDATION.md order; the first four are pytest.skip naming 05-03/05-05 with no module-top `kcs_core.template_map` import, while `test_checking_workbook` and `test_draft` carry real assertions against `checking_xlsx_expected.json` (the write_checking contract for 05-02).
- `tests/test_office.py` defines `test_fill_and_recalc` and `test_export_pdf` marked `requires_excel` with a module-level `skipif(_excel_available())`; both import `kcs_core.office` inside the function so collection never depends on it, and assert source-sha-unchanged / `.xlsm` suffix and PDF path/size/page-count/order respectively (05-04/05-05 contracts).
- `template_fingerprint_k95.json` / `template_fingerprint_k98.json` extracted from the gitignored sample XLSMs (read-only zipfile + openpyxl, no `Workbook.save`): k_class, 19/20 sheets, print_set, print_areas, has_vba false/true, package_parts counts (74/1/18/19 and 75/1/4/20), identity refs, station_table Lýtrinh L4:P191, required_sheets, writable_inputs, derived_formulas (per_station_area / interval_length / interval_volume / printed_total), defined_names, capacity_rows (82/106), capacity_lifts (0).
- `checking_xlsx_expected.json` locks the three-sheet checking workbook with theo/aea/lop_k header contracts; `print_set.json` locks the authoritative BIA1→DM→PYC→NT→KT→KL print order (D-10).
- `pyproject.toml` now depends on `pywin32>=312` and registers the `requires_excel` marker; `uv.lock` records the pywin32 wheel.

## Task Commits

Each task was committed atomically:

1. **Task 1: Write DOC Wave 0 tests and fingerprint / checking / print-set fixtures** - `a41edc7` (test)
2. **Task 2: Write Excel COM Wave 0 tests and add pywin32** - `804a2d7` (test)

**Plan metadata:** `2379fbc` (docs: complete 05-01 plan)

_Note: both tasks are TDD-RED Wave 0 scaffolds — implementation of kcs_core.dossier/template_map/office is deliberately deferred to 05-02..05-05, so there is no GREEN commit in this plan by design._

## Files Created/Modified

- `tests/test_dossier.py` - Six VALIDATION.md-named Wave 0 tests; checking/draft tests bind to checking_xlsx_expected.json (05-02 contract)
- `tests/test_office.py` - requires_excel COM tests for fill_and_recalc and export_pdf (05-04/05-05 contracts)
- `tests/fixtures/template_fingerprint_k95.json` - K95 D-08 fingerprint + cell-map keys extracted from sample
- `tests/fixtures/template_fingerprint_k98.json` - K98 D-08 fingerprint + cell-map keys extracted from sample
- `tests/fixtures/checking_xlsx_expected.json` - checking workbook sheet/header contract
- `tests/fixtures/print_set.json` - authoritative print-set order BIA1-DM-PYC-NT-KT-KL
- `pyproject.toml` - added `pywin32>=312` and `requires_excel` marker
- `uv.lock` - records pywin32==312 wheel

## Decisions Made

- Extracted fixture data from the live sample XLSMs (read-only) rather than the RESEARCH structural values, so package_parts counts, sheets, print areas, capacity and the derived-formula refs are real. This mitigates T-05-01/T-05-02 (never `Workbook.save` a sample).
- Kept the derived_formulas set small (KL!F13 / KL!E14 / KL!I14 / dtich!G60 / dtich!G77) as the Wave 0 seed; the full address list is explicitly deferred to 05-03 (RESEARCH A2), per the plan's "do not invent a guessed full station/interval/total address list".
- capacity_lifts 0 for both classes: the template data band is station-grain only.
- defined_names limited to `lytrinh1` (destination Lýtrinh A4:E86 intersects station_input Lýtrinh!N4 and KL VLOOKUPs); the ~599-name dump is excluded.

## Deviations from Plan

None - plan executed exactly as written.

**Total deviations:** 0 auto-fixed
**Impact on plan:** No scope creep; all fixtures/tests match the plan's `<action>` and `<acceptance_criteria>`.

## Issues Encountered

- One self-inflicted bug in my first `test_office.py` draft: `pytestmark` referenced the helper `_excel_available` before its definition via a broken `__import__` expression. Fixed by defining the helper before `pytestmark`. No plan deviation; resolved before commit.

## User Setup Required

None - no external service configuration required. The `pywin32==312` wheel installed cleanly into the kcs-tool 3.12 venv.

## Next Phase Readiness

- Ready for 05-02 to implement `kcs_core.dossier.write_checking` / `DossierError`: test_checking_workbook and test_draft will then collect and pass.
- 05-03 consumes the fingerprint fixtures for `validate_fingerprint`/`select_template`/`cell_diff`; 05-04 `fill_and_recalc` and 05-05 `export_pdf` satisfy test_office.py once Excel COM is implemented on the real samples.

## Self-Check: PASSED

- All 6 created files found on disk (test_dossier.py, test_office.py, 4 fixtures, SUMMARY.md).
- Task commits `a41edc7` and `804a2d7` present in git log.

---
*Phase: 05-kcs-dossier-export*
*Completed: 2026-09-03*
