---
phase: 05-kcs-dossier-export
plan: 10
subsystem: dossier
tags: [xlsx, xlsm, excel-com, station-band, chainage-clip, cell-diff, dossier]

requires:
  - phase: 05-kcs-dossier-export (05-04 mapped projection / 05-09 gap closure)
    provides: mapped_projection + fill_dossier writable/derived cell projection, committed K95/K98 cell maps, reconcile_run whole-table remaining.json producer
provides:
  - "_official_station_rows: closed-interval [start, end] clip + chainage sort + empty/endpoint/unparseable-row refusals — the single official station band every fill consumer walks"
  - "mapped_projection / fill_dossier write only filtered rows; _derived_expected, writable shortfall, and select_template station_count share that same list, so cell_diff can see range misalignment"
  - "Derived per_station_area band guard: filtered count above the derived cell count refuses naming both counts (K95 11 vs 29 writable asymmetry gate)"
  - "WR-01: unparseable --start/--end refuse from mapped_projection before any ClearContents; WR-02: null station rows and null cell_diff.json raise named DossierError"
  - "CLI _dossier_counts(start, end) counts official rows so --select and --fill agree after the clip"
affects: [phase-6 audit, kcs-mcp driver, any later fill/promotion consumer of remaining.json]

actuals:
  tokens: 6286
  tasks: 3
  commits: 3

tech-stack:
  added: [none]
  patterns: [clip/validate at the consumer (producer keeps the whole ingested table), one filtered row list drives writes + expectations + capacity + diff, fail-closed endpoint identity (cover and band must describe one range)]

key-files:
  created: []
  modified:
    - src/kcs_core/dossier.py
    - src/kcs_cli/main.py
    - tests/test_dossier.py
    - tests/test_office.py

key-decisions:
  - "Clip/validate at the fill consumer only — reconcile_run still writes every table.rows row; no second remaining.json format (assumption-delta no-change)"
  - "Closed interval [start, end]: endpoint stations are included, and first/last filtered metres must equal the requested metres or fill refuses (D-03)"
  - "Refuse beyond the derived per_station_area band instead of inventing extra dtich cells; extra writable N/O refs beyond the filtered count still clear to None (D-04)"
  - "Unparseable --start/--end raise DossierError from _official_station_rows before any projection, so the explicit --template path can never ClearContents identity cells (WR-01)"

patterns-established:
  - "Clip at consumer: remaining.json stays the whole ingested table; every fill-side consumer clips through _official_station_rows"
  - "One official list (official) feeds writes, _derived_expected, shortfall guards, and select_template station_count — the diff cannot stay blind to range misalignment"

requirements-completed: [DOC-01, DOC-02]

coverage:
  - id: D1
    description: "Official XLSM station band equals the closed [start, end] on a whole-table remaining.json; out-of-range stations never enter writes while identity cells claim the requested metres"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_official_band_clips_wider_table"
        status: pass
      - kind: e2e
        ref: "tests/test_office.py::test_fill_dossier_golden (wider seed, Lýtrinh N4 == range start, live Excel both arms)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Empty filtered set, endpoint mismatch, unparseable labels, and derived-band overflow refuse with named DossierError before COM"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_empty_filtered_range_refuses / test_range_endpoint_mismatch_refuses / test_unparseable_range_labels_refuse / test_derived_band_shortfall_refuses"
        status: pass
    human_judgment: false
  - id: D3
    description: "Endpoint adjacency: stations whose metres equal --start/--end are inside the official band; --select counts the same filtered rows --fill writes"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_closed_interval_includes_bounds / test_cli_select / test_dossier_counts_agreement"
        status: pass
    human_judgment: false
  - id: D4
    description: "Null station rows and null cell_diff.json surface as named DossierError (or quiet reason list + DRAFT for checking), never AttributeError"
    requirement: DOC-02
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_null_station_checking_blocked / test_null_cell_diff_refuses / test_pdf_export_requires_cell_diff"
        status: pass
    human_judgment: false

duration: 6min
completed: 2026-09-04
status: complete
---

# Phase 05 Plan 10: Range-Clipped Official Station Band Summary

**Official K95/K98 fill now clips remaining.json to the closed [start, end] chainage band — out-of-range stations can never ship in the dossier, and empty/misaligned/unparseable/over-derived fills refuse with named DossierError before any COM.**

## Performance
- **Duration:** 6 min
- **Started:** 2026-09-04T05:38:54Z
- **Completed:** 2026-09-04T05:44:27Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments
- Closed the phase's single goal-level blocker CR-01: `_official_station_rows` clips/validates the whole ingested remaining.json to the closed [start, end] interval, and every fill-side consumer (writes, `_derived_expected`, writable shortfall, derived per_station_area guard, `select_template` station_count, CLI `--select` counts) walks that one filtered list.
- Live-proven the real producer shape: the golden K95/K98 fill now runs against a remaining.json one station wider on each side and still writes exactly the in-range band (staged Lýtrinh N4 pinned to 30620 / 30087).

## Task Commits
Each task was committed atomically:
1. **Task 1: End-to-end official band equals [start, end] on a wider remaining.json** - `2ffc07d` (feat)
2. **Task 2: Named errors for null station rows and null cell_diff.json** - `b5b043c` (fix)
3. **Task 3: Live golden remaining.json uses the real whole-table producer shape** - `21c2a77` (test)

## Files Created/Modified
- `src/kcs_core/dossier.py` — `_official_station_rows` (closed-interval clip/validate, chainage sort, empty/endpoint/unparseable refusals); `mapped_projection`/`fill_dossier` consume it; derived per_station_area band guard; `checking_blocked` or-empty-dict station access; `export_dossier_pdf` non-dict cell_diff refusal
- `src/kcs_cli/main.py` — `_dossier_counts(run_dir, k_class, start, end)` counts official rows so `--select` agrees with `--fill` (D-06)
- `tests/test_dossier.py` — `_seed_remaining` metres from `parse_station`; fill seeds span the requested range; 8 new clip/refuse/null tests
- `tests/test_office.py` — `_seed_golden_run` seeds one station below and one above the golden range; `test_fill_dossier_golden` pins Lýtrinh N4 to the range start

## Decisions Made
- Clip/validate at the fill consumer only — `reconcile_run` (producer) untouched; no second remaining.json format (assumption-delta no-change).
- Beyond the derived per_station_area band: refuse naming both counts rather than inventing extra dtich cells; the writable tail beyond the filtered count still clears to None (D-04, CR-01 asymmetry).
- Unparseable `--start/--end` refuse inside `_official_station_rows` before any projection (WR-01) — identity cells are never written `None`.
- Null/missing metres on a remaining row refuses (a skipped endpoint would empty or shift the band); null station on the checking path only yields a named reason plus DRAFT (WR-02).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Pre-existing uncommitted working-tree changes not belonging to this plan (orchestrator `.planning/STATE.md` init lines, `.planning/phases/03-confirmed-dwg-geometry/03-VERIFICATION.md`, untracked `.gsd/`, `screenshots/`, `.planning/state.json`, `.planning/milestone.lock`) were left uncommitted by task commits; STATE.md is included in this plan's metadata commit as prescribed.
- Pre-existing pytest resource warnings (zipfile `__del__` noise) unchanged — out of scope.

## Verification
- `rtk proxy uv run python -m pytest tests/test_dossier.py -x` → **37 passed** (was 29; +8 new clip/refuse/null tests)
- `rtk proxy uv run python -m pytest -q --ignore=tests/test_office.py` → **237 passed** (no headless regressions)
- `rtk proxy uv run python -m pytest tests/test_office.py::test_fill_dossier_golden -x` → **1 passed, live (68.9s)** on both real K95/K98 samples: wider seed, clean cell_diff, source sha unchanged, print areas + K98 VBA kept, N4 = range start
- `src/kcs_core/reconcile.py` untouched — producer still writes every table.rows row.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- DOC-01 "for a chainage range" is now enforced on the real producer shape; the phase goal's blocking gap is closed and 05-VERIFICATION's CR-01 evidence can be re-checked.
- Phase 6 (audit/MCP) inherits the clip contract: any new fill consumer must go through `_official_station_rows`, never raw remaining.json rows.
- Deferred items unchanged: WR-03 (stale unmapped regions), WR-04 (page count at promotion), WR-05 (ref collision), IN-01..IN-09 residuals, IN-07 provenance → Phase 6 AUD-01.

---
*Phase: 05-kcs-dossier-export*
*Completed: 2026-09-04*

## Self-Check: PASSED
- Files exist: `src/kcs_core/dossier.py`, `src/kcs_cli/main.py`, `tests/test_dossier.py`, `tests/test_office.py` — verified on disk (all modified in commits 2ffc07d/b5b043c/21c2a77).
- Commits verified: `git log --oneline --all --grep="05-10"` → 2ffc07d, b5b043c, 21c2a77 (plus this metadata commit).
- Acceptance criteria re-run: tests/test_dossier.py -x → 37 passed; tests/test_office.py::test_fill_dossier_golden -x → 1 passed (live); `_official_station_rows` consumed by `_fill_station_inputs`/`_fill_station_areas`/`_derived_expected`/`select_template` station_count; `reconcile.py` diff empty.