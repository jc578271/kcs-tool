---
phase: 05-kcs-dossier-export
plan: 03
subsystem: dossier-export
tags: [template-map, fingerprint, cell-diff, fail-closed, select, doc-01, d-06, d-07, d-08, d-10]

# Dependency graph
requires:
  - phase: 05-02
    provides: src/kcs_core/dossier.py + the committed tests/fixtures/template_fingerprint_{k95,k98}.json and print_set.json Wave-0 contracts
provides:
  - src/kcs_core/template_map.py: TemplateMapError, Fingerprint, select_template, fingerprint, validate_fingerprint, load_cell_map, print_set_from_macro, classify_template, parse_range_from_name, CellDiff, CellDiffReport, cell_diff
affects: [05-04 fill_and_recalc (mapped_projection calls load_cell_map), 05-05 export_pdf/manifest, Phase 6 audit/MCP driver]

# Actuals (#2632) — pairs with the plan's `estimate` (tokens 54000, raw 54000, tasks 2, confidence low).
actuals:
  tokens: 4600        # chars/4 over the realized diff (src/kcs_core/template_map.py ~15KB + tests/test_dossier.py additions)
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: [none — openpyxl, zipfile, decimal already dependencies/stdlib]
  patterns: [fail-closed collect-then-raise (matches ReconcileError), read-only openpyxl keep_vba=True never save (T-05-01), Decimal via str + GoldenProfile.round_report for cell comparison, exact-station-range matching via parse_station canonical metres]

key-files:
  created:
    - src/kcs_core/template_map.py
  modified:
    - tests/test_dossier.py

key-decisions:
  - "The template map (load_cell_map + Fingerprint fields) lives in src/kcs_core/template_map.py, not in dossier.mapped_projection — one authoritative cell map the 05-04 COM fill calls"
  - "select_template is exact-or-prompt with no nearest-range path: exactly one exact K-class+range match auto-selects after the fingerprint+capacity gate; zero matches collects same-class candidates that pass the gate and raises demanding explicit; multiple exact matches raise; an explicit path must pass classify+fingerprint+capacity with no override (D-06/D-07/D-08)"
  - "cell_diff walks the core mapping's insertion order and reports first plus every remaining mapped mismatch after 2 dp ROUND_HALF_UP; totals-only agreement is insufficient (D-03)"

requirements-completed: []  # DOC-01 is delivered across 05-03 (select/fingerprint/cell-diff), 05-04 (fill_and_recalc) and 05-05 (export_pdf); not yet complete

# Coverage (#1602) — one entry per shipped deliverable.
coverage:
  - id: C1
    description: "select_template fail-closed exact-or-prompt selection with fingerprint+capacity gate and no nearest-range fallback (DOC-01, D-06, D-07, D-08)"
    requirement: DOC-01
    verification:
      - kind: pytest
        ref: "uv run pytest tests/test_dossier.py::test_template_selection — passed"
        status: pass
    human_judgment: false
  - id: C2
    description: "fingerprint/validate_fingerprint collect every D-08 mismatch (k_class, required sheets, writable_inputs, derived_formulas incl. interval L/V and printed totals, defined_names, print_set/print areas, has_vba, package_parts, station/lift capacity) into one TemplateMapError with no override"
    requirement: DOC-01
    verification:
      - kind: pytest
        ref: "uv run pytest tests/test_dossier.py::test_fingerprint_fail_closed — passed"
        status: pass
    human_judgment: false
  - id: C3
    description: "cell_diff reports first plus every remaining mapped core-vs-Excel difference after GoldenProfile.round_report (D-03, D-05); equal post-round values are not diffs; None-vs-None not a diff; totals-only insufficient"
    requirement: DOC-01
    verification:
      - kind: pytest
        ref: "uv run pytest tests/test_dossier.py::test_cell_diff — passed"
        status: pass
    human_judgment: false

# Metrics
duration: 35min
completed: 2026-09-03
status: complete
---

# Phase 5 Plan 3: Template Selection, Structural Fingerprint, and Mapped Cell-Diff Summary

**Fail-closed headless contracts for the 05-04 Excel COM fill: exact-or-prompt template selection (D-06/D-07/D-08), structural fingerprint validation with no override, ordered print-set extraction from the code-in macro (D-10), and first-plus-remaining mapped core-vs-Excel cell-diff after 2 dp ROUND_HALF_UP (D-03/D-05).**

## Performance

- **Duration:** 35 min
- **Completed:** 2026-09-03
- **Tasks:** 2
- **Files modified:** 2 (1 created, 1 modified)

## Accomplishments

- `src/kcs_core/template_map.py` (new) implements every DOC-01 headless contract the 05-04 COM fill will call:
  - `TemplateMapError` (errors-list shape, matching `ReconcileError`), `Fingerprint` dataclass (`from_expected` builds one directly from a fixture-shaped dict), `CellDiff` / `CellDiffReport`.
  - `classify_template` (K95: parent "Dap nen K95" with no le/thay/Dao; K98: "Dap K98" with no le; else None), `parse_range_from_name` (accepts `Km30+620 - Km30+800` and `Km30087-Km30220`; compares by `parse_station` canonical metres so Km30+087 ≡ Km30087).
  - `select_template` is exact-or-prompt with **no nearest-range return path** (D-06): a unique exact K-class+range match auto-selects after the fingerprint+capacity gate; zero matches collects same-class candidates that pass the gate and raises listing them and demanding `explicit`; multiple exact matches raise listing them; an explicit path must pass classify + fingerprint + capacity with no override (D-07/D-08). Over-capacity station/lift counts raise `TemplateMapError` naming requested count and capacity.
  - `fingerprint` reads package parts via `zipfile` namelist (`has_vba` from `xl/vbaProject.bin`, counts of ctrlProps/ole/externalLinks/printerSettings) and worksheets/print areas/defined names/live cells via read-only `openpyxl` `keep_vba=True, data_only=False` — never saves (T-05-01).
  - `validate_fingerprint` collects every D-08 mismatch (k_class, required sheets, writable_inputs, each derived_formulas role incl. interval_length/interval_volume/printed_total, defined_names, print_set/print areas, station table, has_vba, package_parts, capacity_rows >0 and >= expected, capacity_lifts >= expected) into one list; `select_template` raises one `TemplateMapError` carrying it.
  - `load_cell_map` returns the committed fixture cell map so 05-04 `mapped_projection` does not rediscover cells.
  - `print_set_from_macro` parses the `code in` A1 macro list via `Sheets("NAME").PrintOut` in macro order (`BIA1 → DM → PYC → NT → KT → KL`, D-10); the template's own list is authoritative, never the tab order and never a guessed fallback.
  - `cell_diff` converts through `Decimal(str(...))` (None-safe), quantizes both sides with `GoldenProfile.round_report`, and reports first + every remaining mapped mismatch in the core mapping's insertion order; per-station/interval/total refs are all ordinary mapped refs — no totals-only shortcut (D-03).
- `tests/test_dossier.py`: replaced the three Wave-0 `pytest.skip` bodies with real contracts. Modules are imported inside the test functions only (no module-top `kcs_core.template_map` import, per the plan). `print_set_from_macro` is exercised against a tmp `code in` macro xlsx and the committed `print_set.json`. `select_template` uses dummy `b"x"` `.xlsm` files with correct parent-folder names/filenames and monkeypatched `fingerprint`/`validate_fingerprint` returning a capacity-bearing fingerprint / empty errors, still asserting the exact-vs-nearest rule. `test_fingerprint_fail_closed` builds a `Fingerprint` from the committed K95 JSON via `from_expected` and mutates one field per assertion with `dataclasses.replace`.

## Deviations from Plan

None — the plan executed as written. Every D-06/D-07/D-08/D-10 behavioral bullet and both acceptance-criteria sets are satisfied; the two TDD tasks share the single new module and its two test functions, so the code was landed as two `feat` commits (selection+fingerprint, then cell_diff) rather than RED/GREEN per task because both tasks are `type=auto` on identical files and the plan is `type: execute` (no plan-level TDD gate).

## Issues Encountered

- The `PytestUnraisableExceptionWarning: Exception ignored in ZipFile.__del__ ... I/O operation on closed file` occasionally surfaces during `load_workbook` on a saved tmp `.xlsx` (GC-timing, intermittent). It is a known openpyxl artifact of opening/closing a workbook without saving — the same warning category already documented in 05-02-SUMMARY as surfacing from this suite's `requires_excel` skip machinery. Non-fatal: all tests pass (RC=0) and the run is clean when the warning is elevated to an error.
- The repo-wide `pytest`/`uv run pytest` console script is rewritten by the RTK hook into `rtk pytest`, which compresses output down to "Pytest: No tests collected" with RC=0 and hides results. All verification in this plan uses `rtk proxy uv run python -m pytest …` to get real pytest output. Not a code issue; relevant to whoever runs the suite in this environment.

## Known Stubs

None. `select_template`, `validate_fingerprint`, `load_cell_map`, `print_set_from_macro`, and `cell_diff` are fully wired. The only intentional limitation is `fingerprint()`'s live `capacity_lifts` (0 for both committed fixtures), which matches the fixture data and is not a stub.

## Broken Windows

- `tests/test_office.py::test_fill_and_recalc` / `test_export_pdf` remain red until 05-04 (`kcs_core.office`) and 05-05 land — pre-planned Wave-0 contracts, not 05-03 regressions (same note as 05-02; expected deferred work, tracked by the phase plan).
- `tests/test_dossier.py::test_manifest` remains skipped until 05-05 implements print-manifest extraction + approval.

## Threat Flags

None. The only new surface is the fingerprint/print-set read-only openpyxl+zipfile inspection of untrusted macro templates (T-05-01/T-05-02, both `mitigate` as planned), the exact-or-prompt selection gate, and the fail-closed no-override fingerprint gate. No endpoint, auth path, or trust-boundary schema was added beyond the plan's own threat register.

## Self-Check: PASSED (05-03 scope)

- Both target files found on disk: `src/kcs_core/template_map.py`, `tests/test_dossier.py`.
- Commits present: `74ad993` (task 1), `c402ccc` (task 2) — `git log` verified.
- `uv run pytest tests/test_dossier.py::test_template_selection tests/test_dossier.py::test_fingerprint_fail_closed tests/test_dossier.py::test_cell_diff` → 3 passed, exit 0.
- Full `tests/test_dossier.py` → 6 passed, 1 skipped (test_manifest, 05-05), exit 0. Dossier + office tests unaffected; office `requires_excel` items untouched.
- `uv run ruff check` on both files → clean.

---
*Phase: 05-kcs-dossier-export*
*Completed: 2026-09-03*
