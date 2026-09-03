---
phase: 05-kcs-dossier-export
plan: 06
subsystem: dossier-export
tags: [openpyxl, fingerprint, template-selection, cli, lift-capacity, fail-closed]

# Dependency graph
requires:
  - phase: 05-05
    provides: print-set manifest (print_set_from_macro) and the committed K95/K98 fingerprint fixtures
provides:
  - bounds-checked live fingerprint (row/column test replaces the always-False Worksheet membership gate)
  - single-load print-set read (_print_set_from_workbook) so fingerprint loads each workbook once
  - lift-capacity gate decision: lift capacity demanded only from maps that declare lift_input cells
  - CLI lift-count agreement between --select and --fill via dossier.lift_components
  - --select templates-root None guard (named stderr message, exit 1)
  - no-monkeypatch regression tests pinning the live inspection path
affects: [05-07 (capacity contract re-extraction), 05-08, 05-09]

# Actuals (#2632) — pairs with the plan's estimate (50000) to calibrate future estimates.
actuals:
  tokens: 4451    # chars/4 over the realized diff (17804 chars)
  tasks: 2
  commits: 4

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "bounds test (coordinate_to_tuple row/column vs ws.max_row/max_column) over Worksheet membership for live cell inspection"
    - "single-load helper (_print_set_from_workbook) so one fingerprint call performs one openpyxl load"
    - "lift capacity is a property of lift-bearing maps only (has_lift_inputs gate)"

key-files:
  created: []
  modified:
    - src/kcs_core/template_map.py
    - src/kcs_cli/main.py
    - tests/test_dossier.py

key-decisions:
  - "Lift capacity (D-07) is demanded only from maps that declare lift_input cells; a station-grain map never fails selection/fill for lift_count (review W5)"
  - "kcs dossier --select and --fill count lifts identically via dossier.lift_components (only matching k_class components)"
  - "kcs dossier --select with no templates root exits 1 with a named-root message before any call that could receive None (gap 13 I7)"
  - "fingerprint() loads each template workbook once; the print-set read reuses the already-open workbook (gap 13 I5)"

patterns-established:
  - "Live cell inspection uses a row/column bounds test, never `ref in ws` (openpyxl Worksheet has no __contains__ and the membership expression is always False)"
  - "Regression tests run the real fingerprint/select_template against synthetic-but-valid workbooks; only load_cell_map (the map source) is monkeypatched, never fingerprint/validate_fingerprint"

requirements-completed: [DOC-01]

coverage:
  - id: D1
    description: "Bounds-checked live fingerprint: writable_inputs/derived_formulas are non-empty on a real template (gap 1, DOC-01)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_fingerprint_live_regression"
        status: pass
    human_judgment: false
  - id: D2
    description: "No-monkeypatch regression tests pin the live inspection path (gap 1, DOC-01)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_fingerprint_live_regression"
        status: pass
      - kind: unit
        ref: "tests/test_dossier.py#test_select_template_live_map"
        status: pass
    human_judgment: false
  - id: D3
    description: "Station-grain maps never demand lift capacity; CLI lift counting agrees between --select and --fill (gap 5, review W5)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_template_selection"
        status: pass
      - kind: unit
        ref: "tests/test_dossier.py#test_dossier_counts_agreement"
        status: pass
    human_judgment: false
  - id: D4
    description: "--select with no templates root exits 1 with a named error; fingerprint loads each workbook once (gap 13 I7/I5)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_cli_select_no_templates_root"
        status: pass
      - kind: unit
        ref: "tests/test_dossier.py#test_fingerprint_live_regression"
        status: pass
    human_judgment: false

# Metrics
duration: 35min
completed: 2026-09-03
status: complete
---

# Phase 05 Plan 06: Bounds-Checked Live Fingerprint, Lift-Gate Decision, and CLI Count Agreement Summary

**Bounds-checked live fingerprint (row/column test replaces the always-False Worksheet membership gate) so the fail-closed selection gate can pass on a real template, a lift-capacity gate that only demands lift capacity from lift-bearing maps, and CLI --select/--fill lift-count agreement via dossier.lift_components**

## Performance

- **Duration:** 35 min
- **Started:** 2026-09-03T16:30:00Z
- **Completed:** 2026-09-03T17:05:00Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments

- Replaced the structurally-empty live fingerprint sets: the writable_inputs and derived_formulas loops now use a row/column bounds test (`coordinate_to_tuple` vs `ws.max_row`/`ws.max_column`) instead of the always-False `ref not in ws` membership gate, so a real template's mapped cells are actually inspected (gap 1, DOC-01).
- Extracted `_print_set_from_workbook(wb)` so `fingerprint()` reuses its one openpyxl load instead of re-opening the file; `print_set_from_macro` is a thin wrapper with unchanged public behavior (gap 13 I5).
- Decided the lift-capacity contract: `_fingerprint_gate` demands lift capacity only when the expected map declares a `lift_input` writable cell; a station-grain map never fails selection/fill for `lift_count` (review W5, D-07).
- Made CLI lift counting agree: `_dossier_counts(run_dir, k_class)` counts via `dossier.lift_components` so `--select` and `--fill` count the same matching-k_class components (gap 5).
- Guarded `--select` against a None templates root with a named stderr message and exit 1, never a `Path(None)` TypeError (gap 13 I7).
- Added no-monkeypatch regression tests (`test_fingerprint_live_regression`, `test_select_template_live_map`) that run the real fingerprint/select_template against synthetic-but-valid workbooks; only `load_cell_map` (the map source) is monkeypatched, never fingerprint/validate_fingerprint.

## Task Commits

Each task was committed atomically (TDD: test then feat):

1. **Task 1: Bounds-checked live fingerprint + single-load print-set read + no-monkeypatch regression**
   - `c5f51da` (test: add failing live fingerprint regression)
   - `98f049b` (feat: bounds-checked live fingerprint + single-load print-set)
2. **Task 2: Lift-capacity gate decision, CLI count agreement, and --select root guard**
   - `4116fce` (test: add lift-gate, live select, CLI root-guard, count-agreement tests)
   - `add0b56` (feat: lift-gate decision, CLI count agreement, --select root guard)

## Files Created/Modified

- `src/kcs_core/template_map.py` - `_in_bounds(ws, ref)` bounds helper; `_print_set_from_workbook(wb)` single-load helper; `print_set_from_macro` thin wrapper; `_fingerprint_gate` `has_lift_inputs` gate; `select_template` `expected` param resolved once via `load_cell_map`
- `src/kcs_cli/main.py` - `_dossier_counts(run_dir, k_class)` via `lift_components`; `--select` templates-root None guard
- `tests/test_dossier.py` - `test_fingerprint_live_regression`, `test_select_template_live_map`, `test_cli_select_no_templates_root`, `test_dossier_counts_agreement`; updated `test_template_selection` (lift-bearing vs station-grain) and `test_cli_select` (passes `--templates`)

## Decisions Made

- Lift capacity (D-07) is a property of lift-bearing maps only; a station-grain map (no `lift_input` cells) never demands lift capacity (review W5).
- `--select` and `--fill` count lifts identically via `dossier.lift_components` (only matching k_class components).
- `--select` with no templates root exits 1 with a named-root message before any call that could receive None (gap 13 I7).
- `fingerprint()` loads each template workbook once; the print-set read reuses the already-open workbook (gap 13 I5).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- The synthetic workbook builder initially created duplicate `PYC1`/`KL1` sheets because the print-set loop and the cell-setting code both called `create_sheet`; fixed by setting cells on the existing print-set sheets in place.
- `fingerprint()` internally loads the committed fixture via `load_cell_map`, so the synthetic tests needed `load_cell_map` pointed at the synthetic map (allowed — it is the map source, not the live inspection path; fingerprint/validate_fingerprint stay real).
- The existing `test_cli_select` hit the new root guard in the worktree (no `templates/` dir); updated it to pass `--templates` so it reaches the intended `_dossier_counts`/`select_template` paths.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The fail-closed selection gate can now pass on a real template; the real golden K95 arm of `test_fingerprint_live_regression` asserts 13 writable inputs and all four derived roles when the templates tree is present (it skips in this worktree, which has no `templates/` dir).
- 05-07 owns the capacity contract re-extraction (capacity_lifts measurement and the full station/interval/total address list); remaining live errors on the real golden K95 are capacity-only until then.
- Full headless suite green: 218 passed, 1 skipped.

---
*Phase: 05-kcs-dossier-export*
*Completed: 2026-09-03*

## Self-Check: PASSED

- SUMMARY.md exists at `.planning/phases/05-kcs-dossier-export/05-06-SUMMARY.md`
- Commits present: `c5f51da`, `98f049b`, `4116fce`, `add0b56`
- `uv run pytest tests/test_dossier.py -x` exits 0 (18 passed, 1 skipped)
- `uv run python -m pytest -q --ignore=tests/test_office.py` exits 0 (218 passed, 1 skipped)
