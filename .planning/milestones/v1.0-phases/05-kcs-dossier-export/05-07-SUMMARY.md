---
phase: 05-kcs-dossier-export
plan: 07
subsystem: dossier-export
tags: [openpyxl, fingerprint, cell-map, fill-dossier, golden-fill, excel-com, fail-closed]

# Dependency graph
requires:
  - phase: 05-06
    provides: bounds-checked live fingerprint, committed K95/K98 fingerprint fixtures, lift-capacity gate decision
provides:
  - re-extracted K95/K98 fingerprint fixtures grounded in the real golden samples (station_input N-band + station_area O-band roles, trimmed identity, full dtich derived bands, capacity_rows = mapped band row count)
  - _station_capacity redefined as distinct mapped-row counts from the live-filtered writable set (L-column heuristic removed)
  - grounded fill semantics: numeric metres into metres cells, trimmed identity with no label fallback, _fill_station_areas role, _num at the COM boundary, read-back diff over every written cell, station/interval shortfall guards
  - live golden-fill acceptance test (test_fill_dossier_golden) proving K95 and K98 fill end-to-end against the real samples with a clean cell_diff
affects: [05-08, 05-09]

# Actuals (#2632) — pairs with the plan's estimate (80000) to calibrate future estimates.
actuals:
  tokens: 4990    # chars/4 over the realized diff (19960 chars)
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "capacity_rows is the distinct mapped-row count among live-present station_input/station_area writable cells, never a sample-data row scan"
    - "read-back diff merges derived expectations and written-cell read-backs per-sheet (union), so an incorrect or unwritten cell cannot pass a clean diff"
    - "live golden-fill test seeds the run exactly the way the write gate reads it (sections + confirmed summary + preview + range token + remaining/volume JSON)"

key-files:
  created: []
  modified:
    - tests/fixtures/template_fingerprint_k95.json
    - tests/fixtures/template_fingerprint_k98.json
    - src/kcs_core/template_map.py
    - src/kcs_core/dossier.py
    - tests/test_dossier.py
    - tests/test_office.py
    - .gitignore

key-decisions:
  - "The derived_formulas bands map to the dtich D/C/G design series (D26..D36, C27..C36, G27..G36, G77), NOT the KL F/I lift series — the KL bands compute the K95 LIFT totals (5.79/115.11) while the golden fixture is the DESIGN series (734.55/14170.5); the plan's own cross-check requirement is authoritative"
  - "capacity_rows is the distinct mapped-row count among station_input/station_area writable cells (K95 29, K98 106), replacing the old conflated sample-data-row heuristic that matched no real sample"
  - "DATA B2:B5 and PYC O3/O4/M9 are no longer writable (project constants / VLOOKUP keys); identity is grounded per cell with no label fallback, raising on an ungrounded identity cell"
  - "The read-back diff merges derived expectations and written-cell read-backs per-sheet (union), not a flat {**derived_expected, **writes} which would drop derived refs from the comparison"

patterns-established:
  - "Station input cells receive numeric metres (canonical_id through _num), never a station label string — Lýtrinh!N is the numeric VLOOKUP key column"
  - "All numeric writes (metres, station areas, lift areas) cross the COM boundary as floats via _num, never Decimal strings (review W6)"
  - "Data beyond the mapped station/interval band refuses before COM with a DossierError naming both counts (review C3, gap 4)"

requirements-completed: [DOC-01]

coverage:
  - id: D1
    description: "Re-extracted K95/K98 fingerprint maps grounded in the real golden samples; both validate clean (zero errors) against the live templates (gap 2, DOC-01)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_fingerprint_live_regression"
        status: pass
    human_judgment: false
  - id: D2
    description: "Grounded fill semantics: numeric metres into metres cells, trimmed identity with no fallback, station areas as numbers, read-back diff, shortfall guards (gaps 3/4/11, DOC-01)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_fill_projection_metres"
        status: pass
      - kind: unit
        ref: "tests/test_dossier.py#test_fill_identity_unmapped_raises"
        status: pass
      - kind: unit
        ref: "tests/test_dossier.py#test_data_beyond_mapped_refuses"
        status: pass
    human_judgment: false
  - id: D3
    description: "Live golden-fill acceptance: K95 and K98 fill end-to-end against the real samples with a clean cell_diff, sources untouched, VBA and print areas preserved (SC-1 acceptance, DOC-01)"
    requirement: DOC-01
    verification:
      - kind: integration
        ref: "tests/test_office.py#test_fill_dossier_golden"
        status: pass
    human_judgment: false

# Metrics
duration: 2h 10min
completed: 2026-09-04
status: complete
---

# Phase 05 Plan 07: Re-Grounded Cell Map and Live Golden-Fill Acceptance Summary

**Re-extracted the K95/K98 cell maps from the real golden workbooks (capacity_rows now the mapped band row count, derived bands on the dtich design series), grounded the fill value semantics (numeric metres, trimmed identity, read-back diff, shortfall guards), and proved the golden K95 and K98 ranges fill end-to-end against the real samples with a clean cell_diff**

## Performance

- **Duration:** 2h 10min
- **Started:** 2026-09-03T17:05:00Z
- **Completed:** 2026-09-04T00:15:00Z
- **Tasks:** 3
- **Files modified:** 7

## Accomplishments

- Re-extracted both fingerprint fixtures from the real golden samples: the K95 map now carries 62 writable cells (4 trimmed identity + 29 station_input N4..N32 + 29 station_area O4..O32) and the K98 map 216 (4 identity + 106 station_input N4..N109 + 106 station_area O4..O109); DATA B2:B5 and PYC O3/O4/M9 are gone (project constants / VLOOKUP keys, review C2).
- Redefined `_station_capacity` to count distinct mapped rows from the live-filtered writable set (station_input/station_area rows for capacity_rows, lift_input rows for capacity_lifts), removing the L-column heuristic that matched no real sample (gap 2).
- Mapped the derived_formulas bands to the dtich D/C/G design series (per_station_area D26..D36, interval_length C27..C36, interval_volume G27..G36, printed_total G77) which cross-check exactly against the golden fixture (734.55 areas, 14170.5 volumes, 73484.24 total) — the KL F/I bands compute the K95 LIFT series, not the design series.
- Grounded the fill semantics in dossier.py: `_fill_station_inputs` writes numeric metres (canonical_id through `_num`), `_fill_station_areas` (new role) writes numeric remaining areas, `_identity_values` is a grounded lookup with no label fallback (raises on an ungrounded identity cell), and `_fill_lift_inputs` passes areas through `_num` (review W6).
- Added the read-back diff: every written writable cell is read back after CalculateFull and merged per-sheet with the derived expectations into ONE cell_diff, so an incorrect or unwritten cell cannot pass a clean diff (review C2).
- Added shortfall guards: a run with more stations than mapped station rows, or more intervals than mapped interval refs, refuses before COM with a DossierError naming both counts (review C3, gap 4).
- Added the live golden-fill acceptance test `test_fill_dossier_golden`: seeds a golden-range run (sections, confirmed summary, preview, lift range token, remaining.json, remaining_volume.json via compute_aea) and fills the real K95 (Km30+620–Km30+800) and K98 (Km30+087–Km30+220) samples end-to-end, asserting a staged DIAGNOSTIC .xlsm, clean cell_diff.json (count 0), source sha256 unchanged, print areas preserved, and K98 vbaProject.bin retained.

## Task Commits

Each task was committed atomically:

1. **Task 1: Enumerate the real station/interval bands and re-extract both fingerprint fixtures**
   - `9d68686` (feat: re-extract K95/K98 fingerprint maps from real golden samples)
2. **Task 2: Grounded fill semantics: metres values, trimmed identity, read-back diff, shortfall guards**
   - `b23410d` (feat: ground fill semantics — metres values, trimmed identity, read-back diff, shortfall guards)
3. **Task 3: Live golden-fill acceptance: K95 and K98 end-to-end against the real samples**
   - `a98784b` (test: add live golden-fill acceptance for K95 and K98)

## Files Created/Modified

- `tests/fixtures/template_fingerprint_k95.json` - re-extracted: 62 writable (4 identity + 29 station_input + 29 station_area), dtich D/C/G derived bands, capacity_rows 29
- `tests/fixtures/template_fingerprint_k98.json` - re-extracted: 216 writable (4 identity + 106 station_input + 106 station_area), dtich D/C/G derived bands, capacity_rows 106
- `src/kcs_core/template_map.py` - `_station_capacity` redefined as distinct mapped-row counts from the live-filtered writable set
- `src/kcs_core/dossier.py` - `_station_metres`, `_fill_station_areas`, grounded `_identity_values`, `_fill_station_inputs` metres semantics, `_fill_lift_inputs` `_num`, read-back diff merge, shortfall guards
- `tests/test_dossier.py` - `test_fill_projection_metres`, `test_fill_identity_unmapped_raises`, `test_data_beyond_mapped_refuses`; updated fill/stale tests on the new map
- `tests/test_office.py` - `test_fill_dossier_golden` (live K95 + K98 golden-range fills)
- `.gitignore` - added `out/`

## Decisions Made

- The derived_formulas bands map to the dtich D/C/G design series, not the KL F/I lift series — the KL bands compute the K95 LIFT totals while the golden fixture is the DESIGN series; the plan's own cross-check requirement is authoritative.
- capacity_rows is the distinct mapped-row count among station_input/station_area writable cells (K95 29, K98 106), replacing the old conflated sample-data-row heuristic.
- DATA B2:B5 and PYC O3/O4/M9 are no longer writable; identity is grounded per cell with no label fallback, raising on an ungrounded identity cell.
- The read-back diff merges derived expectations and written-cell read-backs per-sheet (union), not a flat merge which would drop derived refs from the comparison.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1/2 - Wrong derived band] The plan's literal "KL F rows" derived band is factually wrong**
- **Found during:** Task 1
- **Issue:** Live enumeration of the ORIGINAL template's cached values showed KL F13..F23 = K95 LIFT areas (5.79, ...) and KL I14..I23 = lift volumes (115.11, ...), while dtich D26..D36 = design areas (734.55, ...) and G27..G36 = design volumes (14170.5, ...). The golden fixture is the DESIGN series. The plan's own cross-check requirement ("a mismatch means the wrong cell was identified") is authoritative.
- **Fix:** Mapped derived_formulas to the dtich D/C/G design bands which match the golden fixture exactly.
- **Files modified:** tests/fixtures/template_fingerprint_k95.json, tests/fixtures/template_fingerprint_k98.json
- **Commit:** 9d68686

**2. [Rule 1 - Bug] Flat merge in the plan's literal cell_diff call drops derived refs**
- **Found during:** Task 2
- **Issue:** The plan's literal `cell_diff({**derived_expected, **writes}, results)` overwrites sheet-level dicts — `writes["KL"]` replaces `derived_expected["KL"]`, dropping derived refs from the comparison. This caused test_clear_stale_mapped_inputs to fail with "DID NOT RAISE DossierError".
- **Fix:** Per-sheet union merge so derived expectations and written-cell read-backs both enter the one diff.
- **Files modified:** src/kcs_core/dossier.py
- **Commit:** b23410d

**3. [Rule 3 - Blocking issue] templates_root absent from the worktree**
- **Found during:** Task 3
- **Issue:** The worktree has no `templates/` (gitignored, lives only in the main checkout), so `fill_dossier`'s default templates_root resolves to a non-existent directory and the live test would skip/fail.
- **Fix:** Added `_main_templates_root()` which walks up to the main repo's templates tree and passes it explicitly as `templates_root`.
- **Files modified:** tests/test_office.py
- **Commit:** a98784b

## Issues Encountered

- The K98 golden fixture carries all-zero areas (a "no K98 layer" range), so the K98 fill writes zero areas and the derived expectations are all 0.00; the real K98 sample's dtich D/C/G bands hold the same zeros, so the diff stays clean.
- The K95 sample's Lýtrinh N band is N4..N14 (11 filled rows) while the committed map covers N4..N32 (29 rows); the fill writes the 11 golden stations and clears the rest to None, which is a no-op on the empty sample rows.
- The existing test_office.py tests skip in the worktree (no templates/), but the new live test uses the main repo's templates and runs (1 passed, 3 skipped).

## User Setup Required

None - Excel and the golden samples are present on this host; the live test runs against the main repo's templates tree.

## Next Phase Readiness

- The committed K95/K98 maps validate clean (zero errors) against the real golden templates, and the golden K95/K98 ranges fill end-to-end with a clean cell_diff — the SC-1 acceptance that was impossible at verification time.
- Full headless suite green: 221 passed, 1 skipped. test_office.py: 1 passed (live golden fill), 3 skipped (existing tests need templates/ in the worktree).

---
*Phase: 05-kcs-dossier-export*
*Completed: 2026-09-04*

## Self-Check: PASSED

- SUMMARY.md exists at `.planning/phases/05-kcs-dossier-export/05-07-SUMMARY.md`
- Commits present: `9d68686`, `b23410d`, `a98784b`
- `uv run pytest tests/test_dossier.py -x` exits 0 (21 passed, 1 skipped)
- `uv run pytest tests/test_office.py::test_fill_dossier_golden -x` exits 0 (1 passed, both K95 and K98 arms ran)
- `uv run python -m pytest -q --ignore=tests/test_office.py` exits 0 (221 passed, 1 skipped)
