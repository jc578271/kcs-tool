---
phase: 05-kcs-dossier-export
plan: 04
subsystem: dossier-export
tags: [office, excel-com, fill, cell-diff, write-gate, staging, doc-01, d-01..d-09]

# Dependency graph
requires:
  - phase: 05-03
    provides: src/kcs_core/template_map.py (select_template, fingerprint, validate_fingerprint, load_cell_map, cell_diff)
  - phase: 05-02
    provides: src/kcs_core/dossier.py (DossierError, write_checking, checking_blocked), tests/test_dossier.py + fixtures
provides:
  - src/kcs_core/office.py: fill_and_recalc Excel COM boundary (byte-copy, UpdateLinks=0, CalculateFull, Save .xlsm)
  - src/kcs_core/dossier.py: assert_dossier_writable, mapped_projection, lift_components, fill_dossier
  - src/kcs_cli/main.py: kcs dossier --select and --fill
affects: [05-05 export_pdf/manifest/promotion, Phase 6 audit/MCP driver]

# Actuals (#2632) — pairs with the plan's `estimate` (tokens 72000, raw 72000, tasks 3, confidence low).
actuals:
  tokens: 5292        # chars/4 over the realized 3-task diff (21168 chars)
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: [none — pywin32 was already a pyproject dependency from a prior plan]
  patterns: [Excel COM boundary isolated in office.py (host/core split), write-gate reuses assert_writable + lift.py output-path guard, DIAGNOSTIC-prefixed staging clone that is never mistaken for an accepted dossier, cell_diff.json written from dossier.py with json.dumps ensure_ascii False indent 2]

key-files:
  created:
    - src/kcs_core/office.py
  modified:
    - src/kcs_core/dossier.py
    - src/kcs_cli/main.py
    - tests/test_office.py
    - tests/test_dossier.py

key-decisions:
  - "office.py is the ONLY module importing win32com.client (D-02 host/core split); it never imports openpyxl and raises OSError/RuntimeError on COM failure, which the CLI catches"
  - "fill_and_recalc byte-copies with shutil.copy2, opens Workbooks.Open(UpdateLinks=0), writes None as ClearContents to drop stale writable inputs (D-04), CalculateFull, Save, Close/Quit in finally (T-05-04)"
  - "mapped_projection builds writes ONLY from writable_inputs (identity + station/lift inputs; stale rows None) and derived_expected from every derived_formulas ref with GoldenProfile.round_report (None for out-of-range rows); derived refs are never writable keys (D-03/D-04)"
  - "fill_dossier gates on verify_sources active, checking_blocked empty, assert_writable(range_id), fingerprint/validate, and a clean cell_diff; any mapped diff keeps a DIAGNOSTIC staging clone + cell_diff.json and raises DossierError (D-05/D-08/D-09/D-17). A clean diff returns the staging .xlsm; promotion (accepted stem + PDF) is 05-05"

patterns-established:
  - "Pattern: host-boundary module (office.py) — single COM seam; core never calls Excel, host never contains domain rules"
  - "Pattern: fail-closed mapped projection — core is authority, Excel is a cross-check; a leftover sample number on a cleared derived row is a mapped diff, not a silent pass"
  - "Pattern: DIAGNOSTIC staging naming + cell_diff.json sidecar so a failed workbook can never be promoted"

requirements-completed: []  # DOC-01 is delivered across 05-03/05-04/05-05; not yet complete

# Coverage (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "fill_and_recalc byte-copies the template, opens with UpdateLinks=0, writes mapped cells, CalculateFull, saves the .xlsm copy, leaves the source hash unchanged (DOC-01, D-02)"
    requirement: DOC-01
    verification:
      - kind: integration
        ref: "rtk proxy uv run python -m pytest tests/test_office.py::test_fill_and_recalc — 1 passed (live Excel)"
        status: pass
      - kind: integration
        ref: "rtk proxy uv run python -m pytest tests/test_office.py::test_clone_package_parts — 1 passed (live Excel; vbaProject.bin membership + 6 print areas preserved)"
        status: pass
    human_judgment: false
  - id: D2
    description: "fill_dossier staging/clone with stale-row clear, cell-diff block, and write gate (D-03/D-04/D-05/D-08/D-09/D-17)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py::test_fill_blocks_on_diff, test_fill_clean_diff, test_clear_stale_mapped_inputs, test_write_gate_dossier — 4 passed"
        status: pass
    human_judgment: false
  - id: D3
    description: "kcs dossier --select and --fill thin CLI wrappers over select_template/fill_dossier (D-06)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py::test_cli_select — passed (station/lift counts forwarded, selected path printed, missing remaining -> rc 1)"
        status: pass
    human_judgment: false

# Metrics
duration: 55min
completed: 2026-09-03
status: complete
---

# Phase 5 Plan 4: Excel COM Fill with Mapped Cell-Diff Gate Summary

**The matching K95/K98 XLSM is cloned by byte-copy, filled only through mapped writable cells via Excel COM (never openpyxl), recalculated with CalculateFull (UpdateLinks=0), and every committed derived cell is cross-checked with cell_diff — a mapped mismatch keeps only a DIAGNOSTIC staging clone plus cell_diff.json and blocks promotion (DOC-01, D-01..D-09, D-17).**

## Performance

- **Duration:** 55 min
- **Completed:** 2026-09-03
- **Tasks:** 3
- **Files modified:** 5 (1 created, 4 modified)

## Accomplishments

- `src/kcs_core/office.py` (new) is the single Excel COM boundary: `fill_and_recalc` raises OSError if staging exists, `shutil.copy2` byte-copies the template, `Workbooks.Open(..., UpdateLinks=0)` with `Visible=False`/`DisplayAlerts=False`, writes each mapped cell (`None` → `ClearContents`, D-04), `CalculateFull`, reads the derived cells, `Save` (stays `.xlsm`), then `Close`/`Quit` in `finally` (D-02, T-05-04). It imports only `win32com.client`, `shutil`, and `pathlib` — never openpyxl. `export_pdf` is intentionally absent (05-05).
- `src/kcs_core/dossier.py`:
  - `assert_dossier_writable(run_dir, range_id, output_path=None)` refuses locked/not-active sources, any `checking_blocked` reason (D-17), missing approvals via `assert_writable(range_id)` (wrapped `AreaError`), and an output path that is a recorded source, escapes the run, or is not `.xlsm` (D-09, T-05-01, T-05-03).
  - `mapped_projection(run_dir, k_class, start, end)` loads the committed cell map via `load_cell_map` (no Lýtrinh discovery), fills identity cells from run.json/start-end/layer count, fills station/lift inputs row-by-row ascending (out-of-range rows → `None`, D-04), never writes a `derived_formulas` ref, and returns `derived_expected` covering every derived ref (`per_station_area`, `interval_length`, `interval_volume`, `printed_total`) with `GoldenProfile.round_report` values — `None` for out-of-range rows so a leftover sample number is a mapped diff.
  - `fill_dossier(...)` computes station/lift counts, `select_template` (fingerprint+capacity), re-validates `validate_fingerprint`, creates a unique `DIAGNOSTIC`-prefixed staging path under `dossier/staging`, gates the write, runs the COM fill, `cell_diff`s the full derived set, writes `run_dir/dossier/cell_diff.json` (ensure_ascii False indent 2) with first + remaining diffs, raises `DossierError` on any diff (keeping the DIAGNOSTIC clone), and returns the staging `.xlsm` on a clean diff (promotion is 05-05).
- `src/kcs_cli/main.py`: the dossier mutually-exclusive group gains `--select` and `--fill`; adds `--templates` (default repo `templates/`), `--template` (explicit), `--range-id` (required with `--fill`). `--select` forwards `station_count`/`lift_count` to `select_template`; `--fill` calls `fill_dossier`. `DossierError`/`TemplateMapError` print each errors item and return 1; COM `OSError`/`RuntimeError` print `str(e)` and return 1 (D-06).
- `tests/test_office.py`: `test_fill_and_recalc` and `test_clone_package_parts` (both `requires_excel`) copy a real sample K95/K98 `.xlsm` from the local `templates/` tree (skipping when absent) — verifying source-hash preservation, `.xlsm` suffix, `vbaProject.bin` membership parity, and six print areas on the clone (DOC-01, D-02). `test_export_pdf` remains red/absent until 05-05.
- `tests/test_dossier.py`: `test_fill_blocks_on_diff`, `test_fill_clean_diff`, `test_clear_stale_mapped_inputs`, `test_write_gate_dossier`, and `test_cli_select` exercise the fill gate hermetically (COM monkeypatched) against the committed K95 fixture.

## Deviations from Plan

None — the plan executed as written. The three `type=auto, tdd=true` tasks landed as one feat commit each (office boundary, then dossier fill/gate, then CLI wiring) because each task's test and code together form the deliverable and the plan is `type: execute` (no plan-level TDD RED/GREEN gate; each task carries its own `type: auto` verification which is green).

## Issues Encountered

- Live `tests/test_office.py` runs take ~21–33 s and occasionally emit a benign `PytestUnraisableExceptionWarning` at interpreter shutdown (win32com/Excel COM object garbage-collection artifact). Non-fatal: all tests pass (RC=0). This is the same warning category already documented in 05-02/05-03 SUMMARYs.
- The repo-wide `uv run pytest` console script is rewritten by the RTK hook into `rtk pytest` (hides output, "No tests collected", RC=0). All verification used `rtk proxy uv run python -m pytest …` for real output. Not a code issue.

## Known Stubs

None. `fill_dossier` returns the staged `.xlsm` on a clean diff and does not yet write an accepted stem or the print-set PDF — that is deliberately deferred to 05-05 (promotion + `export_pdf`), not a stub in this plan's scope.

## Broken Windows

- `tests/test_office.py::test_export_pdf` remains failing/skipped-absent until 05-05 implements `export_pdf` — the pre-planned Wave-0 contract, not a 05-04 regression (same note as 05-02/05-03).
- `tests/test_dossier.py::test_manifest` remains skipped until 05-05 implements print-manifest extraction + approval.

## Threat Flags

None beyond the plan's threat register. The only new surface is the COM fill of untrusted macro templates; every T-05-01..T-05-04 `mitigate` disposition is implemented (shutil.copy2 to staging + assert_dossier_writable, fingerprint gate before copy, output path traversal guard, UpdateLinks=0 + DisplayAlerts False). No endpoint, auth path, or trust-boundary schema was added.

## Self-Check: PASSED (05-04 scope)

- All five target files exist on disk: `src/kcs_core/office.py`, `src/kcs_core/dossier.py`, `src/kcs_cli/main.py`, `tests/test_office.py`, `tests/test_dossier.py`.
- Commits present: `27be5cc` (task 1), `61917bc` (task 2), `d938304` (task 3) — `git log` verified.
- Plan verification command 1 (`tests/test_dossier.py::{test_cell_diff, test_fill_blocks_on_diff, test_fill_clean_diff, test_clear_stale_mapped_inputs, test_write_gate_dossier, test_cli_select}`) → 6 passed, exit 0.
- Plan verification command 2 (`tests/test_office.py::{test_fill_and_recalc, test_clone_package_parts}`) → 2 passed, exit 0 (live Excel).
- Full suite excluding `tests/test_office.py` → 211 passed, 1 skipped, exit 0. `tests/test_dossier.py` → 11 passed, 1 skipped.
- `ruff check` on all five modified files → clean.

---
*Phase: 05-kcs-dossier-export*
*Completed: 2026-09-03*
