---
phase: 02-golden-aea-quantities
verified: 2026-08-29T10:51:20Z
status: passed
score: 33/34 must-haves verified
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: gaps_found
  previous_score: 31/34
  gaps_closed:

    - "Blank rows are ignored; valid rows sort by canonical metres; duplicate canonical stations coalesce only when every selected area agrees, retaining provenance from every source row (D-04, QTY-01 ordering)"
    - "Conflicting duplicate stations or any invalid required value fail the whole import with all detected row errors and write no tabular.json (D-04)"
  gaps_remaining: []
  regressions: []
insufficient_spec_items:

  - truth: "A single local operator runs kcs ingest and kcs volume sequentially; this phase does not define a parallel-run or interruption contract"
    reason: insufficient_spec
    test: "Held-out concurrency/interruption test (or explicit human sign-off that sequential CLI is the whole contract)"
    expected: "No silent corruption under overlapping ingest/volume, or a documented refusal to support that case"
    why_human: "Tagged verification: backstop. Presence of sequential CLI handlers is not evidence about parallel/interruption behavior."
flagged_prohibitions:

  - statement: "Do not write source CSV or XLSX bytes; ingest and volume write only under the run directory"
    verdict: honored_llm_judge
    flagged: true

  - statement: "Do not use builtin banker's rounding or float equality for station, area, length, volume, or golden comparison"
    verdict: honored_llm_judge
    flagged: true

  - statement: "Do not treat templates BVHC dao dap dot 13.csv (offset/elev stub) as an area table"
    verdict: honored_llm_judge
    flagged: true

  - statement: "Do not compare golden totals to the raw cached IEEE design-total artifact from dtich G77"
    verdict: honored_llm_judge
    flagged: true

  - statement: "Do not mix prismoidal or TIN volume into the Phase 2 kernel"
    verdict: honored_llm_judge
    flagged: true

  - statement: "Do not treat off-coc bound interpolation as a golden-workbook value; no golden cell demonstrates it"
    verdict: honored_llm_judge
    flagged: true

  - statement: "Do not call Workbook.save on a KCS xlsm template"
    verdict: honored_llm_judge
    flagged: true
human_verification:

  - test: "Held-out overlapping ingest/volume, or explicit accept that one local sequential operator is the whole contract"
    expected: "No silent corruption, or a documented refusal"
    why_human: "Tagged verification: backstop. Sequential CLI presence is not a concurrency proof. unverified — held-out test recommended"
---

# Phase 2: Golden AEA Quantities Verification Report

**Phase Goal:** User can obtain AEA volumes for an arbitrary chainage range from tabulated areas that match golden cells after documented rounding
**Verified:** 2026-08-29T10:51:20Z
**Status:** human_needed
**Re-verification:** Yes — after gap closure (plan 02-05)
**MVP note:** ROADMAP goal is not in user-story form (`user-story.validate` → false). User Flow Coverage uses the PLAN story, which validates. Reformat the ROADMAP goal with `/gsd mvp-phase 2` if that contract must be literal.

## User Flow Coverage

User story: As a KCS engineer, I want to obtain AEA volumes for an arbitrary chainage range from tabulated areas, so that printed totals match golden workbook cells after documented rounding.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Start a run on a tabulated source | Source recorded; bytes unchanged | `kcs start` → `start_run`; `tests/test_golden.py::test_cli_ingest_volume`; `tests/test_tabular.py::test_source_bytes_unchanged_after_ingest` | ✓ |
| Ingest with explicit station/area mapping | `tabular.json` under the run dir; invalid rows fail closed | `kcs ingest` → `ingest_tabular`; CSV fixture + XLSX dual-open; CR-01/02/03 raise `IngestError` and write no `tabular.json` | ✓ |
| Request a closed chainage range | Intervals from actual metre differences, extra pegs kept | `kcs volume` → `compute_aea`; extra peg 30763.93 splits 3.93/16.07; off-coc 30635 interpolates | ✓ |
| Outcome | Printed totals match golden cells after documented rounding | `volume.json` `totals_displayed.design` = `"73484.24"`; K98 displayed `"0.00"`; `GoldenProfile` v1 ROUND_HALF_UP 2 dp | ✓ |

The user-story outcome holds on the tidy golden path. D-04 fail-closed ingest (the prior gaps) now holds on the three reproduced holes.

## Goal Achievement

### Observable Truths

Roadmap success criteria first, then unique PLAN truths (roadmap wording kept where a PLAN item restates an SC). Failed items from the prior report received full re-check; previously verified items received regression (existence + full suite).

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | User can ingest tabulated stations and areas from Excel/CSV as corroborating quantity data without modifying those files | ✓ VERIFIED | CSV: `test_ingest_csv_k95_design`, `test_source_bytes_unchanged_after_ingest`. XLSX: `test_xlsx_numeric_cells`, `test_source_unchanged_after_xlsx_ingest`. `verify_sources` before open. |
| 2 | User can request an arbitrary chainage range, including unequal station spacing and extra cọc, and receive interval lengths from actual station differences | ✓ VERIFIED | `test_extra_peg_splits` L 3.93 and 16.07; `test_k98_unequal_lengths` / `test_k98_lengths_and_zero_design` L 13, 3.11, 16.89 then 20s. `L = m2 - m1` in `calc.py`. |
| 3 | User can obtain volumes using average-end-area `V = L × (A₁ + A₂) / 2` matching the approved sample method | ✓ VERIFIED | `test_aea_g27` interval 30620-30640 volume Decimal 14170.5. Formula string `"V = L * (A1 + A2) / 2"`. No prismoidal/TIN in `src/`. |
| 4 | User can obtain printed totals that match golden workbook cells after the documented rounding policy; intermediate values keep full precision | ✓ VERIFIED | Displayed 73484.24 after `round_report`; interval 30760-30763.93 stays Decimal 2254.89645. Fixture authority is displayed dtich G77, not the IEEE cache. |
| 5 | K95 tidy CSV Km30+620–Km30+800 displayed design total 73484.24 after GoldenProfile round_report | ✓ VERIFIED | `test_cli_ingest_volume` writes `volume.json` with `totals_displayed.design == "73484.24"`. `test_round_report_73484_23815`. Re-ran this named test: pass. |
| 6 | Interval lengths include 20, 3.93, and 16.07; extra peg 30763.93 is a first-class station | ✓ VERIFIED | `test_extra_peg_splits`; fixture row `30763.93,579.23`. |
| 7 | Each IntervalResult volume is L*(A1+A2)/2 at full precision; first station is not an IntervalResult; design sum 73484.23815 | ✓ VERIFIED | `test_full_precision_sum`; `test_first_station_volume_zero` (no interval `to_m == 30620`). |
| 8 | Km30+800 design area 0 is a valid numeric zero and participates in the last interval | ✓ VERIFIED | `test_ingest_csv_k95_design` last area Decimal 0; last interval volume 373.9. |
| 9 | verify_sources returns active before the source is opened; source bytes/size unchanged; result files only under the run directory | ✓ VERIFIED | `ingest_tabular` calls `verify_sources` then dispatches `_read_csv`/`_read_xlsx`. Locked run raises before body read. Writers use `run_dir / tabular.json` and `run_dir / volume.json`. |
| 10 | volume.json records mapping (alias + original header), profile_version v1, formula, full-precision and displayed totals as strings | ✓ VERIFIED | `result.py` `_to_dict(VolumeResult)` serializes mapping, `"v1"`, formula, `str(Decimal)` totals. CLI test asserts displayed total, version, formula. |
| 11 | Closed range [start, end] with start strictly less than end; stations ordered by canonical metres | ✓ VERIFIED | `start_st.metres >= end_st.metres` → VolumeError, no swap. Ingest sorts by `station.metres`. |
| 12 | Empty table, missing mapped columns, or start >= end fail closed with aggregated errors and write no result JSON | ✓ VERIFIED | `test_empty_table_fails`, `test_missing_station_or_area_column_fails`, `test_start_equals_end_fails`, `test_reversed_bounds_not_swapped`, `test_aggregated_errors`. Broader D-04 is #17. |
| 13 | A single local operator runs kcs ingest and kcs volume sequentially; this phase does not define a parallel-run or interruption contract | ⚠️ insufficient_spec | Tagged `verification: backstop`. No held-out concurrency/interruption test in `tests/`. Sequential CLI exists; that is not evidence. Plan 02-05 explicitly left this as backstop. |
| 14 | User can ingest a tidy XLSX by mapping sheet, station column letter, and area columns without opening Excel or recalculating | ✓ VERIFIED | Dual `load_workbook(data_only=True/False)`; `test_xlsx_numeric_cells`, `test_cli_sheet_flag`. Tests build tmp workbooks, never `templates/`. |
| 15 | XLSX formula cells use the cached numeric result; provenance stores address, formula text, and cached Decimal; missing/non-numeric cache is an ingest error, never a coerced zero | ✓ VERIFIED | `test_xlsx_formula_provenance_kept`, `test_xlsx_missing_cached_formula_is_error`, `test_xlsx_non_numeric_cached_is_error`. |
| 16 | Blank rows ignored; valid rows sort by canonical metres; duplicate canonical stations coalesce only when every selected area agrees, retaining provenance from every source row | ✓ VERIFIED | Prior gap CR-03. `_coalesce` groups on `r.station.metres` (Decimal equality), not `canonical_id`. `test_cr03_agreeing_equal_metres_coalesce`: `Km30+087` + `Km30+087.00` + `Km30+100` → 2 rows, design 100, provenance length 2. `test_blank_rows_ignored_and_sorted` and `test_duplicate_agreeing_coalesced` still pass. Named tests re-run: pass. |
| 17 | Conflicting duplicate stations or any invalid required value fail the whole import with all detected row errors and write no tabular.json | ✓ VERIFIED | Prior gaps CR-01/02/03. `_field()` treats out-of-range CSV index as `""` then blank-area/unparseable paths. XLSX skips only fully empty mapped rows; empty station + filled area appends IngestError. `_coalesce` conflicts on metres. `test_cr01_ragged_csv_missing_field_is_ingest_error`, `test_cr02_xlsx_empty_station_nonempty_row_fails`, `test_cr03_conflicting_equal_metres_fails` all raise `IngestError` and assert `tabular.json` absent. Named tests re-run: pass. `write_tabular` is after `if errors: raise`. |
| 18 | One ingest may select several area columns from the same sheet and station axis; each series has alias plus original header, sheet, and column address | ✓ VERIFIED | `test_multi_series_aliases` retains header `Nghiệm thu` on alias `accepted`. |
| 19 | Numeric zero is a valid area; blank, missing, or non-numeric is not zero; every affected station/series is reported | ✓ VERIFIED | `test_numeric_zero_valid`, `test_blank_area_not_zero` (names station and alias). Missing CSV field reuses the blank-area path (CR-01). |
| 20 | Resolved mapping is persisted on the result; there is no reusable mapping-profile lifecycle | ✓ VERIFIED | Mapping stored on `TabularTable` / JSON. No profile store in `src/`. |
| 21 | All series in one calculation come from the same table; cross-sheet and cross-file joins are rejected | ✓ VERIFIED | `test_same_table_station_axis` raises on a series naming a second sheet. |
| 22 | Off-coc start/end interpolates every selected series at full-precision t = (bound-left)/(right-left) | ✓ VERIFIED | `test_interpolate_km30635`: t 0.75, design 695.5125. `test_interpolate_all_selected_series`. |
| 23 | Each interpolated bound is a visible result row tagged interpolated, written under volume.json interpolated | ✓ VERIFIED | `test_volume_json_interpolated`: kind, left/right stations, ratio `"0.75"`, area `"695.5125"`. |
| 24 | A bound that lands exactly on a known station uses that station's area; no interpolated row | ✓ VERIFIED | `test_exact_on_coc_not_interpolated`: interpolated `[]`, a1 734.55. |
| 25 | Interpolation is refused outside the covered station domain; error names the missing bound and available domain | ✓ VERIFIED | `test_no_extrapolation_below_domain`, `test_no_extrapolation_above_domain`. |
| 26 | K98-like lengths 13, 3.11, and 16.89 appear when stations 30087, 30100, 30103.11, 30120 are present | ✓ VERIFIED | `test_k98_unequal_lengths`; golden fixture lengths list. |
| 27 | Selected series compute independently over the same interval partition and return side by side | ✓ VERIFIED | `test_multi_series_same_partition`; `test_missing_series_area_fails_all`. |
| 28 | Committed K95 golden JSON stores design areas, ten full-precision interval volumes, displayed total 73484.24; pytest compares after round_report with exact string equality | ✓ VERIFIED | `tests/golden/k95_km30620_km30800.json` `displayed_total` `"73484.24"`; `test_k95_total` re-run: pass. |
| 29 | Per-interval displayed values are round_report of full-precision volumes; VolumeResult intermediates stay full precision | ✓ VERIFIED | `test_k95_per_interval_displayed`. |
| 30 | Committed K98 golden JSON stores stations 30087..30220, lengths 13/3.11/16.89 then 20s, design areas 0, displayed 0.00 | ✓ VERIFIED | `tests/golden/k98_km30087_km30220.json` `displayed_total` `"0.00"`; `test_k98_lengths_and_zero_design` re-run: pass. |
| 31 | Golden comparison is exact after the profile; a mismatch names source, interval or total, expected/actual display, operands, formula, and rounding policy | ✓ VERIFIED | `test_mismatch_names_first_interval`, `test_mismatch_total`. Warning: `zip` in `compare_to_fixture` does not fail on interval-count mismatch (WR-03); current tests plant a wrong display, not a count miss. |
| 32 | Synthetic half-up tie: round_report of a value ending in 5 at the third decimal place rounds away from zero | ✓ VERIFIED | `test_round_half_up_tie`: `1.225` → `1.23`. Comment documents no golden .xx5 cell. |
| 33 | A normal run records profile_version identifier v1 and cannot choose an alternate precision or rounding mode ad hoc | ✓ VERIFIED | `GoldenProfile.version == "v1"`; `round_report` has no places/precision argument (`test_profile_locked`). |
| 34 | Tests load only committed JSON; they do not open Excel, AutoCAD, or the binary K95/K98 workbooks at runtime | ✓ VERIFIED | In-memory `_table_from_fixture`; no `win32com` / `templates/` imports in phase tests. |

**Score:** 33/34 truths verified (0 present, behavior-unverified; 1 insufficient_spec; 0 failed)

### Required Artifacts

gsd-tools `verify.artifacts` on all five plans: 19/19 passed existence checks. Level 2–4 below is manual.

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/tabular.py` | IngestError, mapping, CSV+XLSX ingest, verify_sources, coalesce on metres | ✓ VERIFIED | 325 lines. `_field()` ragged-CSV guard; XLSX skip only fully empty mapped rows; `_coalesce` keys `Station.metres`. `canonical_id` grouping gone. |
| `src/kcs_core/calc.py` | VolumeError, compute_aea, interpolation | ✓ VERIFIED | AEA + off-coc partition. Wired from CLI. |
| `src/kcs_core/golden.py` | GoldenProfile v1, round_report, GoldenMismatch, compare_to_fixture | ✓ VERIFIED | ROUND_HALF_UP 2 dp. |
| `src/kcs_core/result.py` | IntervalResult/VolumeResult JSON writers, Decimal as strings | ✓ VERIFIED | `ensure_ascii=False`, indent 2. `write_tabular` only after ingest error check. |
| `src/kcs_cli/main.py` | kcs ingest and kcs volume thin wrappers | ✓ VERIFIED | argparse → core; catches IngestError/VolumeError. |
| `tests/fixtures/k95_design.csv` | tidy 11-row K95 design table | ✓ VERIFIED | header `station,design`; peg 30763.93; last area 0. |
| `tests/golden/k95_km30620_km30800.json` | areas, 10 interval volumes, displayed 73484.24 | ✓ VERIFIED | authority note present; no `73484.23815000006`. |
| `tests/golden/k98_km30087_km30220.json` | K98 axis and unequal lengths | ✓ VERIFIED | extra peg 30103.11; displayed `"0.00"`. |
| `tests/test_tabular.py` | D-03..D-04 plus CR-01/02/03 | ✓ VERIFIED | 31 tests. Named CR tests assert `IngestError` and absent `tabular.json`. |
| `tests/test_calc.py` / `tests/test_golden.py` | D-05..D-16 cases | ✓ VERIFIED | 19 + 12 tests. |
| `pyproject.toml` | openpyxl>=3.1.5,<4 | ✓ VERIFIED | sole runtime dependency. |

All five plans have SUMMARY.md (02-01 through 02-05). 02-05 commits `ad56861` `db1e0fb` `03a86fe` `efa8ad6` `e792db8` `11136aa` all valid.

### Key Link Verification

gsd-tools `verify.key-links` on all five plans: 13/13 pattern-found. Manual wiring agrees.

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `tabular.py` | `run.py` | `verify_sources` before open | ✓ WIRED | Raise if not `active`, then suffix dispatch. |
| `tabular.py` | `station.py` | `parse_station` per station cell | ✓ WIRED | Non-Station → row error. |
| `tabular.py` | `station.py` | `_coalesce` groups on `Station.metres` | ✓ WIRED | `groups.setdefault(r.station.metres, [])` (line 251). Not `canonical_id`. |
| `tabular.py` | `result.py` | `IngestError` before `write_tabular` | ✓ WIRED | Lines 316-323: raise, then import/write. |
| `calc.py` | `golden.py` | `round_report` on full-precision sum | ✓ WIRED | `totals_displayed`. |
| `main.py` | `tabular.py` | ingest → `ingest_tabular` | ✓ WIRED | |
| `main.py` | `calc.py` | volume → `compute_aea` then `write_volume` | ✓ WIRED | |
| `tabular.py` | openpyxl | `data_only=True` and `False` | ✓ WIRED | never `save` in `src/`. |
| `calc.py` | `result.py` | interpolated list serialized | ✓ WIRED | `test_volume_json_interpolated`. |
| `test_golden.py` | K95 JSON | load + round_report compare | ✓ WIRED | |
| `golden.py` | VolumeResult | `compare_to_fixture` | ✓ WIRED | uses intervals + totals_displayed. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `tabular.py` | `TableRow.areas` | CSV cells / openpyxl cached `cell.value` via `Decimal` | Yes — fixture and tmp workbooks | ✓ FLOWING |
| `tabular.py` | coalesce groups | `Station.metres` Decimal equality | Yes — CR-03 agreeing path merges provenance | ✓ FLOWING |
| `calc.py` | `IntervalResult.volume` | `L * (a1 + a2) / 2` from table Decimals | Yes | ✓ FLOWING |
| `calc.py` | `totals_displayed` | `GoldenProfile.round_report(sum)` | Yes | ✓ FLOWING |
| `volume.json` | `totals_displayed.design` | same, serialized `str(Decimal)` | Yes (`"73484.24"` in CLI test) | ✓ FLOWING |
| `volume.json` | `interpolated[].areas` | off-coc Decimal t | Yes (`"695.5125"`) | ✓ FLOWING |

CR-02 no longer drops a filled-area row: that path now appends an ingest error and never reaches `write_tabular`.

### Behavioral Spot-Checks

Full workspace suite run once: `uv run pytest tests/ -q` → **98 passed**.

Named CR/golden tests run first: 10 passed.

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Full suite (phase 1+2) | `uv run pytest tests/ -q` | 98 passed | ✓ PASS |
| CR-01 ragged CSV | `test_cr01_ragged_csv_missing_field_is_ingest_error` | `IngestError`; no `tabular.json` | ✓ PASS |
| CR-02 XLSX empty station | `test_cr02_xlsx_empty_station_nonempty_row_fails` | `IngestError`; no `tabular.json` | ✓ PASS |
| CR-02 fully empty XLSX row | `test_xlsx_fully_empty_row_still_skipped` | 1 row at 30640 | ✓ PASS |
| CR-03 conflict on metres | `test_cr03_conflicting_equal_metres_fails` | `IngestError` names 100 and 200; no `tabular.json` | ✓ PASS |
| CR-03 agreeing coalesce | `test_cr03_agreeing_equal_metres_coalesce` | 2 rows; provenance length 2 | ✓ PASS |
| K95 displayed total | `test_k95_total` / `test_cli_ingest_volume` | `"73484.24"` | ✓ PASS |
| K98 displayed total | `test_k98_lengths_and_zero_design` | `"0.00"` | ✓ PASS |
| Parallel ingest/volume | — | no held-out test | ? SKIP (backstop) |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | — | No PLAN/SUMMARY probes and no `scripts/*/tests/probe-*.sh` | SKIPPED |

### Requirements Coverage

All PLAN requirement IDs (`ING-04`, `QTY-01`, `QTY-02`, `QTY-03`) appear in REQUIREMENTS.md and are mapped to Phase 2. No orphaned Phase 2 IDs. Plans 02-01 through 02-05 all declare a subset of this set; none subtract roadmap SCs.

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| ING-04 | 02-01, 02-02, 02-05 | Ingest tabulated stations/areas from Excel/CSV | ✓ SATISFIED | Tidy CSV/XLSX ingest does not mutate sources. D-04 fail-closed now covers ragged CSV, partial XLSX, and metre-identity conflicts. |
| QTY-01 | 02-01, 02-03, 02-05 | Arbitrary range, unequal spacing, extra cọc, actual lengths | ✓ SATISFIED | Extra pegs and K98 13/3.11/16.89; off-coc interpolation; no extrapolation. Coalesce identity is `Station.metres`. |
| QTY-02 | 02-01, 02-04 | AEA `V = L*(A1+A2)/2` matching sample method | ✓ SATISFIED | 14170.5 on 30620-30640; formula recorded. |
| QTY-03 | 02-01, 02-04 | Printed totals match golden after documented rounding; intermediates full precision | ✓ SATISFIED | 73484.24 / 0.00 still exact after 02-05; 2254.89645 preserved. |

### Decision Coverage

CONTEXT.md has 16 trackable decisions. `check.decision-coverage-verify` reports **16/16 honored** (non-blocking substring gate).

Behavioral check now agrees on **D-04**: CR-01/02/03 are closed in `tabular.py` and named tests. The prior warning that the gate count was not proof of D-04 is withdrawn for those three holes.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_tabular.py` | ING-04, QTY-01 | 31 | 0 | no | value (Decimal, IngestError, hash, provenance length) | OK. CR-01/02/03 now covered |
| `tests/test_calc.py` | QTY-01, QTY-02 | 19 | 0 | no | value (lengths, 695.5125, 14170.5) | OK |
| `tests/test_golden.py` | QTY-02, QTY-03 | 12 | 0 | no | value (exact display strings) | OK. Fixtures sourced from workbook displayed cells + hand AEA, not SUT capture |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0 — K95 displayed `73484.24` is the workbook report cell, not an engine dump (`test_k95_not_cached_float` forbids `73484.23815000006` in the fixture)
**Insufficient assertions:** 0 on the locked golden path and the three CR cases
**Coverage hole (non-blocking):** judgment-tier remaining edges (UTF-8 BOM, `UnicodeDecodeError`, bool-as-int XLSX cells, `zip` interval-count mismatch) still have no named test

### Anti-Patterns Found

Prior 🛑 blockers in `tabular.py` (ragged CSV `IndexError`, XLSX empty-station skip, `canonical_id` coalesce) are gone.

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/tabular.py` | 77 | `encoding="utf-8"` not `utf-8-sig` | Warning | Excel UTF-8 CSV BOM → missing station column (fail-closed as missing column, but noisy) |
| `src/kcs_core/tabular.py` | 77 | `UnicodeDecodeError` not wrapped | Warning | ANSI/cp1258 CSV crashes past `IngestError` |
| `src/kcs_core/golden.py` | 70 | `zip(intervals, displayed)` | Warning | Interval-count mismatch never raises `GoldenMismatch` |
| `src/kcs_core/calc.py` | 99-114 | Domain min/max = first/last row, no re-sort | Warning | `load_tabular` does not re-sort; reversed rows invert domain |
| `src/kcs_cli/main.py` | 96-104 | `load_tabular` FileNotFoundError uncaught | Warning | Missing `tabular.json` is a traceback, not exit 1 |
| `src/kcs_core/tabular.py` | 228 | `bool` is `int`; `Decimal(str(True))` | Warning | Checkbox cells crash with `InvalidOperation` instead of aggregated `IngestError` |

No `TBD`/`FIXME`/`XXX` debt markers in `src/` or `tests/`. No builtin `round()` / `math.isclose` / `Workbook.save` in `src/`. No `canonical_id` left in `tabular.py`.

These warnings are not D-04 must-have failures and are not covered by a later phase's success criteria (do not defer). They do not reopen the closed gaps.

### Prohibitions (judgment-tier, `verification: null`)

Interactive verify: LLM-judge only, **not** a silent pass. Human review recommended.

| Prohibition | Evidence | Flag |
| ----------- | -------- | ---- |
| Do not write source CSV/XLSX; write only under run dir | Ingest opens read-only; XLSX never `save`; writers take `run_dir`; `test_source_bytes_unchanged_after_ingest` | unverified-prohibition — human review recommended |
| Do not use banker's `round()` or float equality | `quantize(..., ROUND_HALF_UP)`; comments forbid `float()`/`isclose`; no `round(` in `src/` | same |
| Do not treat BVHC offset/elev CSV as an area table | `test_offset_elev_csv_is_not_an_area_table` | same |
| Do not compare golden totals to dtich G77 IEEE cache | fixture `displayed_total` 73484.24; `test_k95_not_cached_float` | same |
| Do not mix prismoidal/TIN | AEA-only `calc.py`; grep of `src/` empty | same |
| Do not treat off-coc interpolation as a golden-workbook value | unit expectation 695.5125; no golden interp fixture | same |
| Do not `Workbook.save` a KCS xlsm template | no `save` in `src/`; tests never open `templates/` | same |

### Human Verification Required

1. **Sequential-only contract (backstop / insufficient_spec)**
   - **Test:** Held-out overlapping ingest/volume, or explicit accept that one local sequential operator is the whole contract.
   - **Expected:** No silent corruption, or a documented refusal.
   - **Why human:** Spec is non-inferable; CLI presence is not a concurrency proof. unverified — held-out test recommended.

Live CLI walkthrough is not invented here: `test_cli_ingest_volume` already drives `main(["start"…])`, `main(["ingest"…])`, `main(["volume"…])`.

Judgment-tier prohibitions are flagged above; they are not additional UAT walkthroughs.

### Gaps Summary

**No remaining code gaps from the prior report.** Plan 02-05 closed CR-01, CR-02, and CR-03 in `src/kcs_core/tabular.py` with named tests that pass:

1. **CR-01 closed** — short CSV row `Km30+620` under header `station,design` raises `IngestError`, not `IndexError`; no `tabular.json`.
2. **CR-02 closed** — XLSX `(empty), 734.55` then a valid row raises `IngestError`; fully empty mapped rows still skip.
3. **CR-03 closed** — `Km30+087` vs `Km30+087.00` collide on `Station.metres`; conflict 100 vs 200 fails the import; agreeing 100+100 coalesces with provenance length 2.

Tidy golden displayed totals still hold exactly: K95 `73484.24`, K98 `0.00`. Full suite 98 passed. Phase 1 tests remain green (no regression).

Overall status is `human_needed` solely because of the tagged backstop (truth #13) plus flagged judgment-tier prohibitions — not because D-04 is still open. Do not treat this as a code-gap replan; it is the end-of-phase human checkpoint.

---

_Verified: 2026-08-29T10:51:20Z_
_Verifier: Claude (gsd-verifier)_
