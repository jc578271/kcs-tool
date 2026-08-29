---
phase: 02-golden-aea-quantities
verified: 2026-08-29T05:30:00Z
status: gaps_found
score: 31/34 must-haves verified
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
gaps:
  - truth: "Conflicting duplicate stations or any invalid required value fail the whole import with all detected row errors and write no tabular.json (D-04)"
    status: failed
    reason: "Fail-closed does not hold off the tidy golden path. Ragged CSV raises IndexError instead of IngestError. XLSX treats an empty station cell as a blank row even when areas are filled, writes tabular.json, and drops the area. Conflicting areas at Decimal-equal metres with different canonical_id strings ingest and produce the wrong AEA total."
    artifacts:
      - path: src/kcs_core/tabular.py
        issue: "_read_csv indexes row[station_idx] and row[area_idx[alias]] with no length check (lines 108-118). csv.reader does not pad short rows."
      - path: src/kcs_core/tabular.py
        issue: "_read_xlsx continues when station_cell.value is None (lines 193-195) even if other cells in the row have values."
      - path: src/kcs_core/tabular.py
        issue: "_coalesce groups on Station.canonical_id (str(metres)); Decimal('30087') and Decimal('30087.00') do not collide."
    missing:
      - "Treat a missing CSV field as blank, then reuse blank/unparseable IngestError paths"
      - "Skip only fully empty XLSX rows; a missing station on a non-empty row must be an ingest error"
      - "Group duplicates by Station.metres (Decimal equality), not canonical_id string spelling"
  - truth: "Blank rows are ignored; valid rows sort by canonical metres; duplicate canonical stations coalesce only when every selected area agrees, retaining provenance from every source row (D-04, QTY-01 ordering)"
    status: partial
    reason: "Blank-row skip and metre sort work on tested fixtures. Coalesce misses Decimal-equal chainage whose str() differs (30087 vs 30087.00), so agreeing/conflicting duplicates are not detected."
    artifacts:
      - path: src/kcs_core/tabular.py
        issue: "_coalesce key is canonical_id, not metres (lines 227-232). Reproduced: Km30+087 area 100 + Km30+087.00 area 200 + Km30+100 area 300 ingests three rows; compute_aea volume is 2600 using 100 not 200."
    missing:
      - "Group by r.station.metres so trailing-zero spellings share one canonical station"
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
---

# Phase 2: Golden AEA Quantities Verification Report

**Phase Goal:** User can obtain AEA volumes for an arbitrary chainage range from tabulated areas that match golden cells after documented rounding
**Verified:** 2026-08-29T05:30:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification
**MVP note:** ROADMAP goal is not in user-story form (`user-story.validate` → false). User Flow Coverage uses the PLAN story, which validates. Reformat the ROADMAP goal with `/gsd mvp-phase 2` if that contract must be literal.

## User Flow Coverage

User story: As a KCS engineer, I want to obtain AEA volumes for an arbitrary chainage range from tabulated areas, so that printed totals match golden workbook cells after documented rounding.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Start a run on a tabulated source | Source recorded; bytes unchanged | `kcs start` → `start_run`; `tests/test_golden.py::test_cli_ingest_volume`; `tests/test_tabular.py::test_source_bytes_unchanged_after_ingest` | ✓ |
| Ingest with explicit station/area mapping | `tabular.json` under the run dir | `kcs ingest` → `ingest_tabular`; CSV fixture + XLSX dual-open | ✓ |
| Request a closed chainage range | Intervals from actual metre differences, extra pegs kept | `kcs volume` → `compute_aea`; extra peg 30763.93 splits 3.93/16.07; off-coc 30635 interpolates | ✓ |
| Outcome | Printed totals match golden cells after documented rounding | `volume.json` `totals_displayed.design` = `"73484.24"`; K98 displayed `"0.00"`; `GoldenProfile` v1 ROUND_HALF_UP 2 dp | ✓ |

The user-story outcome holds on the tidy golden path. Fail-closed ingest holes below are PLAN must-haves, not this outcome clause.

## Goal Achievement

### Observable Truths

Roadmap success criteria first, then unique PLAN truths (roadmap wording kept where a PLAN item restates an SC).

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | User can ingest tabulated stations and areas from Excel/CSV as corroborating quantity data without modifying those files | ✓ VERIFIED | CSV: `test_ingest_csv_k95_design`, `test_source_bytes_unchanged_after_ingest`. XLSX: `test_xlsx_numeric_cells`, `test_source_unchanged_after_xlsx_ingest`. `verify_sources` before open. |
| 2 | User can request an arbitrary chainage range, including unequal station spacing and extra cọc, and receive interval lengths from actual station differences | ✓ VERIFIED | `test_extra_peg_splits` L 3.93 and 16.07; `test_k98_unequal_lengths` / `test_k98_lengths_and_zero_design` L 13, 3.11, 16.89 then 20s. `L = m2 - m1` in `calc.py`. |
| 3 | User can obtain volumes using average-end-area `V = L × (A₁ + A₂) / 2` matching the approved sample method | ✓ VERIFIED | `test_aea_g27` interval 30620-30640 volume Decimal 14170.5. Formula string `"V = L * (A1 + A2) / 2"`. No prismoidal/TIN in `src/`. |
| 4 | User can obtain printed totals that match golden workbook cells after the documented rounding policy; intermediate values keep full precision | ✓ VERIFIED | Displayed 73484.24 after `round_report`; interval 30760-30763.93 stays Decimal 2254.89645. Fixture authority is displayed dtich G77, not the IEEE cache. |
| 5 | K95 tidy CSV Km30+620–Km30+800 displayed design total 73484.24 after GoldenProfile round_report | ✓ VERIFIED | `test_cli_ingest_volume` writes `volume.json` with `totals_displayed.design == "73484.24"`. `test_round_report_73484_23815`. |
| 6 | Interval lengths include 20, 3.93, and 16.07; extra peg 30763.93 is a first-class station | ✓ VERIFIED | `test_extra_peg_splits`; fixture row `30763.93,579.23`. |
| 7 | Each IntervalResult volume is L*(A1+A2)/2 at full precision; first station is not an IntervalResult; design sum 73484.23815 | ✓ VERIFIED | `test_full_precision_sum`; `test_first_station_volume_zero` (no interval `to_m == 30620`). |
| 8 | Km30+800 design area 0 is a valid numeric zero and participates in the last interval | ✓ VERIFIED | `test_ingest_csv_k95_design` last area Decimal 0; last interval volume 373.9. |
| 9 | verify_sources returns active before the source is opened; source bytes/size unchanged; result files only under the run directory | ✓ VERIFIED | `ingest_tabular` calls `verify_sources` then dispatches `_read_csv`/`_read_xlsx`. Locked run raises before body read. Writers use `run_dir / tabular.json` and `run_dir / volume.json`. |
| 10 | volume.json records mapping (alias + original header), profile_version v1, formula, full-precision and displayed totals as strings | ✓ VERIFIED | `result.py` `_to_dict(VolumeResult)` serializes mapping, `"v1"`, formula, `str(Decimal)` totals. CLI test asserts displayed total, version, formula. |
| 11 | Closed range [start, end] with start strictly less than end; stations ordered by canonical metres | ✓ VERIFIED | `start_st.metres >= end_st.metres` → VolumeError, no swap. Ingest sorts by `station.metres`. |
| 12 | Empty table, missing mapped columns, or start >= end fail closed with aggregated errors and write no result JSON | ✓ VERIFIED | `test_empty_table_fails`, `test_missing_station_or_area_column_fails`, `test_start_equals_end_fails`, `test_reversed_bounds_not_swapped`, `test_aggregated_errors`. These named cases hold. Broader D-04 is #17. |
| 13 | A single local operator runs kcs ingest and kcs volume sequentially; this phase does not define a parallel-run or interruption contract | ⚠️ insufficient_spec | Tagged `verification: backstop`. No held-out concurrency/interruption test. Sequential CLI exists; that is not evidence. |
| 14 | User can ingest a tidy XLSX by mapping sheet, station column letter, and area columns without opening Excel or recalculating | ✓ VERIFIED | Dual `load_workbook(data_only=True/False)`; `test_xlsx_numeric_cells`, `test_cli_sheet_flag`. Tests build tmp workbooks, never `templates/`. |
| 15 | XLSX formula cells use the cached numeric result; provenance stores address, formula text, and cached Decimal; missing/non-numeric cache is an ingest error, never a coerced zero | ✓ VERIFIED | `test_xlsx_formula_provenance_kept`, `test_xlsx_missing_cached_formula_is_error`, `test_xlsx_non_numeric_cached_is_error`. |
| 16 | Blank rows ignored; valid rows sort by canonical metres; duplicate canonical stations coalesce only when every selected area agrees, retaining provenance from every source row | ✗ FAILED | `test_blank_rows_ignored_and_sorted` and `test_duplicate_agreeing_coalesced` (Km30+087 vs Km30087) pass. Reproduced: `Km30+087` canonical_id `"30087"` and `Km30+087.00` canonical_id `"30087.00"` do not coalesce despite `Decimal` equality. |
| 17 | Conflicting duplicate stations or any invalid required value fail the whole import with all detected row errors and write no tabular.json | ✗ FAILED | Named conflict test (same canonical_id) passes. Reproduced three holes: (CR-01) short CSV row `Km30+620` with header `station,design` → `IndexError`, not `IngestError`; (CR-02) XLSX `(empty), 734.55` then `Km30+640, 682.5` → 1 row, `tabular.json` written, 734.55 dropped; (CR-03) conflicting 100 vs 200 at equal metres ingests 3 rows, AEA total 2600. |
| 18 | One ingest may select several area columns from the same sheet and station axis; each series has alias plus original header, sheet, and column address | ✓ VERIFIED | `test_multi_series_aliases` retains header `Nghiệm thu` on alias `accepted`. |
| 19 | Numeric zero is a valid area; blank, missing, or non-numeric is not zero; every affected station/series is reported | ✓ VERIFIED | `test_numeric_zero_valid`, `test_blank_area_not_zero` (names station and alias). Blank *station* on a non-empty XLSX row is #17, not this area rule. |
| 20 | Resolved mapping is persisted on the result; there is no reusable mapping-profile lifecycle | ✓ VERIFIED | Mapping stored on `TabularTable` / JSON. No profile store in `src/`. |
| 21 | All series in one calculation come from the same table; cross-sheet and cross-file joins are rejected | ✓ VERIFIED | `test_same_table_station_axis` raises on a series naming a second sheet. |
| 22 | Off-coc start/end interpolates every selected series at full-precision t = (bound-left)/(right-left) | ✓ VERIFIED | `test_interpolate_km30635`: t 0.75, design 695.5125. `test_interpolate_all_selected_series`. |
| 23 | Each interpolated bound is a visible result row tagged interpolated, written under volume.json interpolated | ✓ VERIFIED | `test_volume_json_interpolated`: kind, left/right stations, ratio `"0.75"`, area `"695.5125"`. |
| 24 | A bound that lands exactly on a known station uses that station's area; no interpolated row | ✓ VERIFIED | `test_exact_on_coc_not_interpolated`: interpolated `[]`, a1 734.55. |
| 25 | Interpolation is refused outside the covered station domain; error names the missing bound and available domain | ✓ VERIFIED | `test_no_extrapolation_below_domain`, `test_no_extrapolation_above_domain`. |
| 26 | K98-like lengths 13, 3.11, and 16.89 appear when stations 30087, 30100, 30103.11, 30120 are present | ✓ VERIFIED | `test_k98_unequal_lengths`; golden fixture lengths list. |
| 27 | Selected series compute independently over the same interval partition and return side by side | ✓ VERIFIED | `test_multi_series_same_partition`; `test_missing_series_area_fails_all`. |
| 28 | Committed K95 golden JSON stores design areas, ten full-precision interval volumes, displayed total 73484.24; pytest compares after round_report with exact string equality | ✓ VERIFIED | `tests/golden/k95_km30620_km30800.json`; `test_k95_total`, `test_k95_not_cached_float`. |
| 29 | Per-interval displayed values are round_report of full-precision volumes; VolumeResult intermediates stay full precision | ✓ VERIFIED | `test_k95_per_interval_displayed`. |
| 30 | Committed K98 golden JSON stores stations 30087..30220, lengths 13/3.11/16.89 then 20s, design areas 0, displayed 0.00 | ✓ VERIFIED | `tests/golden/k98_km30087_km30220.json`; `test_k98_lengths_and_zero_design`, `test_k98_excludes_later_pegs`. |
| 31 | Golden comparison is exact after the profile; a mismatch names source, interval or total, expected/actual display, operands, formula, and rounding policy | ✓ VERIFIED | `test_mismatch_names_first_interval`, `test_mismatch_total`. Warning: `zip` in `compare_to_fixture` does not fail on interval-count mismatch (WR-03); current tests plant a wrong display, not a count miss. |
| 32 | Synthetic half-up tie: round_report of a value ending in 5 at the third decimal place rounds away from zero | ✓ VERIFIED | `test_round_half_up_tie`: `1.225` → `1.23`. Comment documents no golden .xx5 cell. |
| 33 | A normal run records profile_version identifier v1 and cannot choose an alternate precision or rounding mode ad hoc | ✓ VERIFIED | `GoldenProfile.version == "v1"`; `round_report` has no places/precision argument (`test_profile_locked`). |
| 34 | Tests load only committed JSON; they do not open Excel, AutoCAD, or the binary K95/K98 workbooks at runtime | ✓ VERIFIED | In-memory `_table_from_fixture`; no `win32com` / `templates/` imports in phase tests. |

**Score:** 31/34 truths verified (0 present, behavior-unverified; 1 insufficient_spec; 2 failed)

### Required Artifacts

gsd-tools `verify.artifacts` on all four plans: 17/17 passed existence checks. Level 2–4 below is manual.

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/tabular.py` | IngestError, mapping, CSV+XLSX ingest, verify_sources, coalesce | ✓ VERIFIED (behavior holes in #16/#17) | 306 lines; real parser, not a stub. Fail-closed incomplete. |
| `src/kcs_core/calc.py` | VolumeError, compute_aea, interpolation | ✓ VERIFIED | AEA + off-coc partition. Wired from CLI. |
| `src/kcs_core/golden.py` | GoldenProfile v1, round_report, GoldenMismatch, compare_to_fixture | ✓ VERIFIED | ROUND_HALF_UP 2 dp. |
| `src/kcs_core/result.py` | IntervalResult/VolumeResult JSON writers, Decimal as strings | ✓ VERIFIED | `ensure_ascii=False`, indent 2. |
| `src/kcs_cli/main.py` | kcs ingest and kcs volume thin wrappers | ✓ VERIFIED | argparse → core; catches IngestError/VolumeError. |
| `tests/fixtures/k95_design.csv` | tidy 11-row K95 design table | ✓ VERIFIED | header `station,design`; peg 30763.93; last area 0. |
| `tests/golden/k95_km30620_km30800.json` | areas, 10 interval volumes, displayed 73484.24 | ✓ VERIFIED | authority note present; no `73484.23815000006`. |
| `tests/golden/k98_km30087_km30220.json` | K98 axis and unequal lengths | ✓ VERIFIED | extra peg 30103.11; excluded later pegs listed. |
| `tests/test_tabular.py` / `test_calc.py` / `test_golden.py` | D-03..D-16 cases | ✓ VERIFIED | 57 tests, all passing. Do not cover CR-01/02/03. |
| `pyproject.toml` | openpyxl>=3.1.5,<4 | ✓ VERIFIED | sole runtime dependency. |

### Key Link Verification

gsd-tools `verify.key-links`: 11/11 pattern-found. Manual wiring agrees.

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `tabular.py` | `run.py` | `verify_sources` before open | ✓ WIRED | Raise if not `active`, then suffix dispatch. |
| `tabular.py` | `station.py` | `parse_station` per station cell | ✓ WIRED | Non-Station → row error. |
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
| `calc.py` | `IntervalResult.volume` | `L * (a1 + a2) / 2` from table Decimals | Yes | ✓ FLOWING |
| `calc.py` | `totals_displayed` | `GoldenProfile.round_report(sum)` | Yes | ✓ FLOWING |
| `volume.json` | `totals_displayed.design` | same, serialized `str(Decimal)` | Yes (`"73484.24"` in CLI test) | ✓ FLOWING |
| `volume.json` | `interpolated[].areas` | off-coc Decimal t | Yes (`"695.5125"`) | ✓ FLOWING |

CR-02 is a disconnected *row* (dropped before the table), not a hollow writer. The writer still persists whatever ingest kept.

### Behavioral Spot-Checks

Full phase suite run once: `uv run pytest tests/test_tabular.py tests/test_calc.py tests/test_golden.py -q --tb=no` → **57 passed**.

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Golden + ingest + AEA suite | `uv run pytest tests/test_tabular.py tests/test_calc.py tests/test_golden.py -q` | 57 passed | ✓ PASS |
| CLI K95 displayed total | `test_cli_ingest_volume` (inside suite) | `totals_displayed.design == "73484.24"` | ✓ PASS |
| CR-01 ragged CSV | ingest CSV `station,design` + row `Km30+620` (no area field) | `IndexError: list index out of range`; no `IngestError` | ✗ FAIL |
| CR-02 XLSX empty station | ingest row `(None, 734.55)` then `Km30+640, 682.5` | 1 row kept; `tabular.json` written; 734.55 dropped | ✗ FAIL |
| CR-03 canonical_id spelling | CSV `Km30+087,100` / `Km30+087.00,200` / `Km30+100,300` then volume 087–100 | 3 rows ingested; interval 13*(100+300)/2 = 2600 | ✗ FAIL |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | — | No PLAN/SUMMARY probes and no `scripts/*/tests/probe-*.sh` | SKIPPED |

### Requirements Coverage

All PLAN requirement IDs (`ING-04`, `QTY-01`, `QTY-02`, `QTY-03`) appear in REQUIREMENTS.md and are mapped to Phase 2. No orphaned Phase 2 IDs.

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| ING-04 | 02-01, 02-02 | Ingest tabulated stations/areas from Excel/CSV | ✓ SATISFIED | Tidy CSV/XLSX ingest works and does not mutate sources. Fail-closed holes are D-04, not absence of ingest. |
| QTY-01 | 02-01, 02-03 | Arbitrary range, unequal spacing, extra cọc, actual lengths | ✓ SATISFIED | Extra pegs and K98 13/3.11/16.89; off-coc interpolation; no extrapolation. |
| QTY-02 | 02-01, 02-04 | AEA `V = L*(A1+A2)/2` matching sample method | ✓ SATISFIED | 14170.5 on 30620-30640; formula recorded. |
| QTY-03 | 02-01, 02-04 | Printed totals match golden after documented rounding; intermediates full precision | ✓ SATISFIED | 73484.24 / 0.00; 2254.89645 preserved. |

### Decision Coverage

CONTEXT.md has 16 trackable decisions. `check.decision-coverage-verify` reports **16/16 honored** (non-blocking substring gate).

Behavioral check disagrees on **D-04**: shipped artifacts mention coalesce/fail-closed, and the happy-path tests pass, but CR-01/02/03 show D-04 is not actually enforced for ragged CSV, partial XLSX rows, or Decimal-equal metres with different `str(Decimal)` ids. Treat the gate count as a warning, not proof D-04 is done.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_tabular.py` | ING-04 | 27 | 0 | no | value (Decimal, error type, hash) | OK on tidy path; missing ragged/empty-station/trailing-zero cases |
| `tests/test_calc.py` | QTY-01, QTY-02 | 20 | 0 | no | value (lengths, 695.5125, 14170.5) | OK |
| `tests/test_golden.py` | QTY-02, QTY-03 | 12 | 0 | no | value (exact display strings) | OK. Fixtures sourced from workbook displayed cells + hand AEA, not SUT capture |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0 — K95 displayed `73484.24` is the workbook report cell, not an engine dump
**Insufficient assertions:** 0 on the locked golden path
**Coverage hole:** D-04 “any invalid required value” is only tested for tidy missing columns, fully blank rows, unparseable stations, and same-`canonical_id` conflicts

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/tabular.py` | 108-118 | Ragged CSV `IndexError` instead of aggregated `IngestError` | 🛑 Blocker | D-04 fail-closed; CLI traceback | 
| `src/kcs_core/tabular.py` | 193-195 | Empty XLSX station skipped while area present | 🛑 Blocker | Silent row loss → wrong AEA |
| `src/kcs_core/tabular.py` | 227-232 | Coalesce on `canonical_id` string | 🛑 Blocker | Conflicting equal-metre rows ingest; reproduced total 2600 |
| `src/kcs_core/tabular.py` | 71 | `encoding="utf-8"` not `utf-8-sig` | ⚠️ Warning | Excel UTF-8 CSV BOM → missing station column |
| `src/kcs_core/tabular.py` | 71 | `UnicodeDecodeError` not wrapped | ⚠️ Warning | ANSI/cp1258 CSV crashes past `IngestError` |
| `src/kcs_core/golden.py` | 70 | `zip(intervals, displayed)` | ⚠️ Warning | Interval-count mismatch never raises `GoldenMismatch` |
| `src/kcs_core/calc.py` | 99-114 | Domain min/max = first/last row, no re-sort | ⚠️ Warning | `load_tabular` does not re-sort; reversed rows invert domain |
| `src/kcs_cli/main.py` | 95-104 | `load_tabular` FileNotFoundError uncaught | ⚠️ Warning | Missing `tabular.json` is a traceback, not exit 1 |
| `src/kcs_core/tabular.py` | 210-216 | `bool` is `int`; `Decimal(str(True))` | ⚠️ Warning | Checkbox cells crash with `InvalidOperation` |

No `TBD`/`FIXME`/`XXX` debt markers in `src/`. No builtin `round()` / `math.isclose` / `Workbook.save` in `src/`.

### Prohibitions (judgment-tier, `verification: null`)

Interactive verify: LLM-judge only, **not** a silent pass. Human review recommended.

| Prohibition | Evidence | Flag |
| ----------- | -------- | ---- |
| Do not write source CSV/XLSX; write only under run dir | Ingest opens read-only; XLSX never `save`; writers take `run_dir` | unverified-prohibition — human review recommended |
| Do not use banker's `round()` or float equality | `quantize(..., ROUND_HALF_UP)`; comments forbid `float()`/`isclose` | same |
| Do not treat BVHC offset/elev CSV as an area table | `test_offset_elev_csv_is_not_an_area_table` | same |
| Do not compare golden totals to dtich G77 IEEE cache | fixture `displayed_total` 73484.24; `test_k95_not_cached_float` | same |
| Do not mix prismoidal/TIN | AEA-only `calc.py` | same |
| Do not treat off-coc interpolation as a golden-workbook value | unit expectation 695.5125; no golden interp fixture | same |
| Do not `Workbook.save` a KCS xlsm template | no `save` in `src/`; tests never open `templates/` | same |

### Human Verification Required

Not status-driving (gaps_found takes precedence). Recorded so the backstop is not dropped.

1. **Sequential-only contract (backstop / insufficient_spec)**
   - **Test:** Held-out overlapping ingest/volume, or explicit accept that one local sequential operator is the whole contract.
   - **Expected:** No silent corruption, or a documented refusal.
   - **Why human:** Spec is non-inferable; CLI presence is not a concurrency proof.

Live CLI walkthrough is not invented here: `test_cli_ingest_volume` already drives `main(["start"…])`, `main(["ingest"…])`, `main(["volume"…])`.

### Gaps Summary

The phase **goal** is true on the locked K95/K98 path: a KCS engineer can ingest a tidy tabulated source and get AEA volumes whose displayed totals match golden cells after GoldenProfile v1 (73484.24 / 0.00), with extra pegs splitting real lengths and intermediates at full Decimal precision.

The PLAN **fail-closed must-haves** are not true. D-04 required every invalid required value and every conflicting canonical station to fail the whole import with aggregated `IngestError` and no `tabular.json`. Independently reproduced:

1. **CR-01** — short CSV rows crash with `IndexError`.
2. **CR-02** — XLSX empty station + filled area is dropped; ingest succeeds.
3. **CR-03** — `canonical_id` string split (`"30087"` vs `"30087.00"`) skips conflict detection; AEA uses the first bound’s area (100) and reports 2600.

These are not deferred: later phases (3 DWG, 6 audit golden-mismatch) do not own ingest D-04. Do not proceed to Phase 3 until ingest fail-closed and metre-identity coalesce hold, or an explicit override accepts the tidy-path-only contract.

No override suggested — these are bugs, not intentional deviations.

---

_Verified: 2026-08-29T05:30:00Z_
_Verifier: Claude (gsd-verifier)_
