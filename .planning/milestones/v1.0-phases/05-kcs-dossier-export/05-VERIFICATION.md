---
phase: 05-kcs-dossier-export
verified: 2026-09-04T06:14:09Z
status: passed
score: 35/35 must-haves verified
behavior_unverified: 0
overrides_applied: 0
requirement_ids:

  - DOC-01
  - DOC-02
  - DOC-03

success_criteria:
  doc01_clone_fill_xlsm: met_end_to_end_live_on_real_producer_shape
  doc02_print_set_pdf: met_end_to_end_live_with_deferred_promotion_caveats
  doc03_checking_xlsx: met
re_verification:
  previous_status: gaps_found
  previous_score: 26/26 plan truths (1 goal-level gap remaining)
  gaps_closed:
    - "CR-01: fill never clipped remaining.json to --start/--end — FIXED. _official_station_rows closed-interval clip/validate; mapped_projection, fill_dossier shortfall/derived guards, _derived_expected, select_template station_count, and CLI --select all walk the filtered list. Headless clip/refuse tests 12/12; live test_fill_dossier_golden 1 passed on both K95/K98 with remaining.json one station wider each side and Lýtrinh N4 pinned to range start."
    - "WR-01 (05-10): unparseable --start/--end ClearContents identity — FIXED. test_unparseable_range_labels_refuse."
    - "WR-02 (05-10): null station / null cell_diff AttributeError — FIXED. test_null_station_checking_blocked, test_null_cell_diff_refuses."
  gaps_remaining: []
  regressions: []
human_verification:

  - test: "Open a promoted K95 or K98 XLSM in Excel with VBA enabled"
    expected: "Macros run, named ranges intact, six print-set print areas unchanged, ActiveX controls render, In HS/Muc luc cover metres equal the requested range, Lýtrinh N/O band is that range only"
    why_human: "Host rendering, macro execution, and ActiveX cannot be asserted from openpyxl/COM read-back"
  - test: "Eyeball the promoted PDF (harvested 05-05 human-check)"
    expected: "Page order BIA1 then DM then PYC then NT then KT then KL; no DATA/Tong hop/code-in/ĐO CHAT pages; print areas honored visually; no blank pages; a DIAGNOSTIC clone is not the promoted pair when cell_diff still has diffs"
    why_human: "Suite asserts page count and non-emptiness, not visual order or leaked sheets"
  - test: "Confirm staging-vs-promotion discipline"
    expected: "A mapped diff leaves only a DIAGNOSTIC clone under dossier/staging/ and no official pair; a clean fill plus approved manifest/PDF promotes one shared-stem XLSM/PDF pair under run_dir/dossier/ and never overwrites the source template"
    why_human: "VALIDATION.md marks this as manual-only host discipline"
  - test: "Open checking.xlsx in Excel"
    expected: "Sheets Theo lý trình, Khoảng AEA, Lớp K; V_check/delta formulas compute; V_core stored numbers match the core; DRAFT title/filename when the run is blocked"
    why_human: "D-16 check formulas are Excel-only; formula evaluation is not in the headless suite"
---

# Phase 5: KCS Dossier Export — Re-Verification Report (after 05-10 CR-01 closure)

**Phase Goal (ROADMAP.md):** User can receive a cloned K95/K98 XLSM, print-set PDF, and per-station quantity workbook for a chainage range
**Mode:** mvp | **Requirements:** DOC-01, DOC-02, DOC-03 | **Verified:** 2026-09-04T06:14:09Z
**Re-verification:** Yes — after gap-closure plan 05-10 (`2ffc07d` / `b5b043c` / `21c2a77`) closed the remaining CR-01 blocker. Prior gaps 1–13 were already closed in 05-06..05-09.

ROADMAP goal is capability-form, not `As a …, I want to …, so that …`. Plans 05-06..05-10 carry the valid user story used for User Flow Coverage below. Verification proceeds against that story plus the ROADMAP success criteria (the contract).

## User Flow Coverage

User story: As a KCS engineer, I want to receive a cloned K95/K98 XLSM, print-set PDF, and per-station checking workbook for one chainage range, so that I can check quantities and produce the official dossier without corrupting source templates.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Checking workbook | `kcs dossier --checking` writes a three-sheet `.xlsx` from persisted Phase 4 JSON, never recomputing AEA | `src/kcs_cli/main.py:393-398` → `write_checking`; sheets in `dossier.py` `_fill_theo` / `_fill_aea` / `_fill_lop_k`; `test_checking_workbook` / `test_draft` | ✓ |
| Select + fill for a range | `--select` / `--fill` clip remaining.json to closed `[start, end]`, clone via `shutil.copy2`, write mapped cells, `CalculateFull`, refuse a dirty cell_diff | `_official_station_rows` `dossier.py:402-464`; `mapped_projection:574`; `fill_dossier:646-733`; `office.fill_and_recalc` copy2 + `UpdateLinks=0`; live `test_fill_dossier_golden` | ✓ |
| Manifest + PDF + promote | Macro print-set order, content-bound tokens, page-count gate, unique shared stem, source template never written | `build_manifest` / `export_dossier_pdf` / `promote_pair`; `print_set.json` BIA1,DM,PYC,NT,KT,KL; `test_pdf_gates` / `test_page_count_agreement` | ✓ |
| Outcome | Official XLSM + PDF + checking xlsx describe one requested chainage range; source templates byte-identical | Live golden: N4 = range start not the extra out-of-range station; source sha unchanged; K98 `xl/vbaProject.bin` kept | ✓ |

## Goal Achievement

CR-01 is closed on the real producer shape. The previous blocker — `fill_dossier` projecting every remaining.json row with no clip against `--start/--end` — is implemented, wired, and exercised by headless clip/refuse tests plus the live golden fill seeded wider than the range.

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | User can clone the matching K95 or K98 `.xlsm` template for a chainage range, fill mapped cells, and keep VBA, formulas, named ranges, and print areas | ✓ VERIFIED | Live `test_fill_dossier_golden` 1 passed / 66.88s, both arms: DIAGNOSTIC `.xlsm`, cell_diff count 0, source sha unchanged, six print areas present, K98 `vbaProject.bin` kept, Lýtrinh N4 = 30620 / 30087 (range start, not the prepended extra station) |
| 2 | User can export a PDF of the KCS print set with print areas honored | ✓ VERIFIED | `office.export_pdf` hides non-print sheets, `Move`s tabs to macro order, `SaveAs` FileFormat 57 (xlTypePDF; ExportAsFixedFormat broken on this host — 05-05 documented alternative); `export_dossier_pdf` page-count gate + missing-diff refusal; prior live 8==8 + integrated `--pdf` chain. Residual: page-count not re-checked at promotion (05-10 deferred WR-04) |
| 3 | User can export a working quantity workbook (xlsx) at per-station grain for checking before opening the XLSM | ✓ VERIFIED | `write_checking` three sheets; V_core stored, V_check/delta formulas; DRAFT on blocked; `--checking` prints the path; `test_checking_workbook` / `test_draft` / `test_null_station_checking_blocked` |
| 4 | A remaining.json table wider than `--start/--end` still fills: official Lýtrinh writes are exactly closed `[start, end]`; out-of-range rows never enter the mapped band (CR-01) | ✓ VERIFIED | `test_official_band_clips_wider_table`: N4/N5/N6 = 30620/30700/30800; 30500 and 31000 absent; identity B2/D2 = 30620/30800; derived D26..D28 match filtered areas; `select_template` station_count == 3 |
| 5 | A station whose metres equal `--start` or `--end` is included (closed interval) | ✓ VERIFIED | `test_closed_interval_includes_bounds` |
| 6 | Empty filtered set raises `DossierError` and does not stage a cover over an empty band | ✓ VERIFIED | `test_empty_filtered_range_refuses`: no `DIAGNOSTIC*.xlsm` |
| 7 | First/last filtered metres ≠ identity metres → `DossierError` (cover vs band) | ✓ VERIFIED | `test_range_endpoint_mismatch_refuses` ("does not span") |
| 8 | Shortfall, derived expectations, and `--select` counts use the FILTERED row count | ✓ VERIFIED | `fill_dossier:652-694`; `_derived_expected(cell_map, official, intervals)`; `_dossier_counts` → `_official_station_rows`; `test_dossier_counts_agreement` station_count == 2 on a 3-row table; `test_cli_select` captures station_count == 3 |
| 9 | Filtered count above derived `per_station_area` cells raises `DossierError` naming both counts | ✓ VERIFIED | `fill_dossier:675-681`; `test_derived_band_shortfall_refuses` "3 stations" / "2" / "per_station_area"; no staged xlsm |
| 10 | Unparseable `--start/--end` raises `DossierError` from `mapped_projection` (WR-01) | ✓ VERIFIED | `_official_station_rows:420-432` before any identity write; `test_unparseable_range_labels_refuse` names `abc` and `def` |
| 11 | Null station row / null `cell_diff.json` raise named `DossierError` (or DRAFT), never `AttributeError` (WR-02) | ✓ VERIFIED | `checking_blocked:132,146` uses `or {}`; `export_dossier_pdf:914-921` `isinstance(diff, dict)`; `test_null_station_checking_blocked`; `test_null_cell_diff_refuses` |
| 12 | Live golden remaining.json is the real whole-table shape; fill still writes the in-range band | ✓ VERIFIED | `_seed_golden_run` prepends metres-100 and appends metres+100; `test_fill_dossier_golden` asserts N4 == fixture first metres. Ran this pass: **1 passed** |

**Prior 26 plan truths (05-01..05-09):** ✓ VERIFIED, no regressions. `tests/test_dossier.py` **37 passed in 8.60s**. `src/kcs_core/reconcile.py` untouched (`git diff HEAD -- src/kcs_core/reconcile.py` empty; last commit still `34d5d64` Phase 4). Producer still writes every `table.rows` row (`reconcile.py:302`).

**Score:** 35/35 truths verified (26 carried + 9 from 05-10). 0 present, behavior-unverified.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/dossier.py` | `_official_station_rows`; fill/projection consume filtered rows; derived shortfall; WR-01/WR-02 | ✓ VERIFIED | 1058 lines. Helper at 402-464; `mapped_projection:574`; `fill_dossier:652-681`; `_derived_expected:588` |
| `src/kcs_cli/main.py` | `_dossier_counts(run_dir, k_class, start, end)` official count | ✓ VERIFIED | 298-310 calls `_official_station_rows`; `--select` 415-416 |
| `tests/test_dossier.py` | Clip/refuse/null tests; honest `_seed_remaining` | ✓ VERIFIED | 1878 lines; 8 new tests collected and green |
| `tests/test_office.py` | Wider `_seed_golden_run`; N4 pin | ✓ VERIFIED | 421 lines; live arm green this pass |
| `src/kcs_core/office.py` | COM fill/PDF; no openpyxl | ✓ VERIFIED | 183 lines; `copy2` + `UpdateLinks=0`; never imports openpyxl |
| `src/kcs_core/template_map.py` | Fingerprint, select, cell_diff | ✓ VERIFIED | 588 lines; `round_report` compare |
| `tests/fixtures/template_fingerprint_k95.json` | Writable roles + derived bands + capacity | ✓ VERIFIED | capacity_rows 29, capacity_lifts 0, 62 writable, 11 per_station_area |
| `tests/fixtures/template_fingerprint_k98.json` | Same shape, own extents | ✓ VERIFIED | capacity_rows 106, capacity_lifts 0 |
| `tests/fixtures/checking_xlsx_expected.json` | Three sheets | ✓ VERIFIED | Theo lý trình, Khoảng AEA, Lớp K |
| `tests/fixtures/print_set.json` | BIA1, DM, PYC, NT, KT, KL | ✓ VERIFIED | order list matches D-10 |
| `pyproject.toml` | pywin32>=312, requires_excel | ✓ VERIFIED | dep + marker present |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `reconcile.py` remaining.json (whole table) | `dossier._official_station_rows` | producer unchanged; fill is the clip consumer | ✓ WIRED | `reconcile_run:302` still `for row in table.rows`; fill never asks the producer to clip |
| `_official_station_rows` | `mapped_projection` / `fill_dossier` / `_derived_expected` / `select_template` | one filtered list | ✓ WIRED | `official = _official_station_rows(...)` then `_fill_station_inputs(cell_map, official)`, `_fill_station_areas`, `_derived_expected(cell_map, official, intervals)`, `station_count=len(official)` |
| `_dossier_counts` | `_official_station_rows` | `--select` station_count == fill | ✓ WIRED | `main.py:308`; `test_cli_select` / `test_dossier_counts_agreement` |
| `write_checking` | remaining.json / remaining_volume.json / previews | no `compute_aea` | ✓ WIRED | `dossier.py` never calls `compute_aea`; I8 refuses missing `remaining_after_current` |
| `fill_and_recalc` | Excel COM | `copy2` then `Workbooks.Open(..., UpdateLinks=0)` | ✓ WIRED | `office.py:39-50`; COM `wb.Save()` is the clone, not openpyxl on the source |
| `export_dossier_pdf` | `office.export_pdf` | manifest order + page-count gate | ✓ WIRED | missing/non-dict cell_diff refuses before COM |
| `promote_pair` | staged XLSM sha + write gate | `staged_xlsm_sha256` re-verify; `assert_dossier_writable` before copy | ✓ WIRED | PDF sha recorded after promotion; page-count not re-derived (deferred WR-04) |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| Official Lýtrinh N/O | `official` rows | `remaining.json` rows via `_official_station_rows` (closed `[start,end]`, sort by metres) | Yes — live N4 is range start, not the extra station | ✓ FLOWING |
| Identity In HS / Muc luc | `_num(start_m/end_m)` | CLI `--start/--end` parsed by `parse_station` | Yes — unparseable refuses; live identity metres match range | ✓ FLOWING |
| Derived dtich / KL | `_derived_expected` from the same `official` list + `remaining_volume.json` intervals | Phase 4 JSON; Excel formulas left intact and `CalculateFull`'d | Yes — cell_diff count 0 on both golden samples | ✓ FLOWING |
| Checking V_core | `_num(interval["volume"])` stored | `remaining_volume.json` `remaining_after_current` | Yes — no AEA recompute | ✓ FLOWING |
| Checking V_check / delta | Excel formulas `=C{r}*(D{r}+E{r})/2` and `=G{r}-F{r}` | adjacent check-only (D-16) | Formulas present; evaluation is human | ✓ FLOWING (values human) |
| Lift inputs | `_fill_lift_inputs` | `previews/*.json` matching k_class | Committed maps declare **no** `lift_input` cells (`capacity_lifts: 0`) — no-op by design (05-10 deferred WR-03) | ✓ FLOWING (vacuous map) |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Clip/refuse/null/count contract | `rtk proxy uv run python -m pytest tests/test_dossier.py::test_official_band_clips_wider_table …::test_data_beyond_mapped_refuses …::test_pdf_export_requires_cell_diff -q` | 12 passed in 0.46s | ✓ PASS |
| Full headless dossier suite | `rtk proxy uv run python -m pytest tests/test_dossier.py -q` | **37 passed in 8.60s** | ✓ PASS |
| Live golden fill, real producer shape | `rtk proxy uv run python -m pytest tests/test_office.py::test_fill_dossier_golden -x` | **1 passed in 66.88s** (K95+K98). Windows `0x80010108` (RPC_E_DISCONNECTED) printed during Excel Quit; pytest still green | ✓ PASS |
| Producer unchanged | `git diff HEAD -- src/kcs_core/reconcile.py` | empty | ✓ PASS |

### Probe Execution

No `scripts/**/tests/probe-*.sh` and no phase-declared probes. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| DOC-01 | 05-01, 05-03, 05-04, 05-05, 05-06, 05-07, 05-08, 05-10 | Clone matching K95/K98 XLSM for a chainage range, fill mapped cells, keep VBA/formulas/names/print areas | ✓ SATISFIED | CR-01 clip now binds the official band to `[start, end]` on the whole-table producer; live golden both samples; source sha protected |
| DOC-02 | 05-01, 05-05, 05-08, 05-09, 05-10 | Export PDF of the KCS print set with print areas honored | ✓ SATISFIED | Gated chain present and previously live-proven; null cell_diff now named `DossierError`; print-set order is the macro list |
| DOC-03 | 05-01, 05-02, 05-09 | Working per-station checking `.xlsx` before opening the XLSM | ✓ SATISFIED | Three-sheet workbook, DRAFT withholding, approved-only official gate. REQUIREMENTS.md checklist/traceability still say Pending — tracking lag, not a code gap |

No orphaned Phase 5 IDs. REQUIREMENTS.md maps only DOC-01/02/03 to this phase.

### Decision Coverage

All 17 trackable CONTEXT.md decisions are honored by shipped artifacts (`gsd_run query check.decision-coverage-verify` → `honored: 17, total: 17, not_honored: []`). Non-blocking. D-13 page-count/order check runs at **export** (`export_dossier_pdf:953-961`); promotion does not re-derive page count (05-10 deferred WR-04 / 05-REVIEW WR-01).

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_dossier.py` | DOC-01/02/03 | 37 | 0 | no | value (metres, counts, error strings) | OK |
| `tests/test_office.py` | DOC-01/02 | 5 (requires_excel, probe at test time not collection) | skip only if Excel/samples absent; this host ran golden fill | no — golden expected values are the approved sample, not SUT output | value (N4 metres, sha, print_area, vbaProject.bin, cell_diff count) | OK |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0 — `_seed_golden_run` hand-writes remaining.json in the `write_remaining` dict shape (station original/metres/canonical_id + remaining_after_current) plus extra out-of-range rows; expected cells come from `tests/golden/*.json` (approved sample), not from capturing fill output
**Insufficient assertions:** 0 on the CR-01 contract

05-10 test-tier prohibitions all have wired tests: producer untouched; `_seed_golden_run` is no longer range-clipped-only; out-of-range stations absent from writes; `_derived_expected` walks `official` so cell_diff can see misalignment.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/dossier.py` | 950-969, 983-1040 | Failed `--pdf` leaves the staged PDF on disk; `--approve-pdf` picks newest by mtime; `print_preview.json` has no `staged_pdf_sha256`; `promote_pair` does not re-check page count (05-REVIEW WR-01, 05-10 deferred WR-04) | Warning | Happy path still gated; a failed re-export then `--approve-pdf` can pair a good XLSM with a bad PDF. Explicitly deferred in 05-10. Not a must-have fail |
| `tests/fixtures/template_fingerprint_k95.json` / k98 | `capacity_lifts: 0` | Unmapped KL/PYC/DATA/KT regions keep donor sample data on the D-07 `--template` path; lifts never enter the official XLSM (05-REVIEW WR-02, 05-10 deferred WR-03) | Warning | Exact-match golden path is unaffected (sample data == that template's range). D-07 residual |
| `src/kcs_core/dossier.py` | 81-89 `_num`; 533-535 `_derived_expected` | Non-numeric / non-finite remaining fields still raise `InvalidOperation` (ArithmeticError), not `DossierError`; top-level remaining array still `AttributeError` (05-REVIEW WR-03) | Warning | Adjacent to the two null shapes 05-10 named. Not in must_haves. Malformed run JSON, not the mainline producer |
| `src/kcs_core/office.py` | 12 | Stale docstring "PDF export path belongs to 05-05, not here" while `export_pdf` lives here (IN-05) | Info | Comment only |
| live Excel host | — | `Windows fatal exception: code 0x80010108` (RPC_E_DISCONNECTED) during Excel Quit in `test_fill_dossier_golden` | Info | Test still passed; known COM teardown noise |

No `TBD` / `FIXME` / `XXX` in phase source. No stub returns on user-visible paths. `_fill_lift_inputs` is a real implementation that is a no-op on committed maps (no `lift_input` cells) — not a stub.

### 05-REVIEW.md (post-05-10) vs this pass

| ID | Review claim | This pass |
|----|--------------|-----------|
| (prior) CR-01 | no range clipping | **CLOSED** — code + 12 headless tests + live golden wider seed |
| (prior) WR-01 unparseable labels | identity ClearContents | **CLOSED** |
| (prior) WR-02 null dicts | AttributeError | **CLOSED** |
| WR-01 failed-PDF mtime | promotion can pick a failed PDF | **CONFIRMED, deferred** (05-10 WR-04) |
| WR-02 unmapped regions / lifts | D-07 sample leftovers | **CONFIRMED, deferred** (05-10 WR-03) |
| WR-03 non-numeric remaining | traceback / NaN | **CONFIRMED, not a must-have** |
| IN-01..IN-08 | fixture identity copy, wheel maps, Km regex, unused params, stale docs, no fsync, no template sha, empty print list IndexError | **CONFIRMED open as info.** IN-07 (template/map provenance) belongs in Phase 6 AUD-01 |

### Human Verification Required

### 1. Open the promoted XLSM in Excel

**Test:** Open a promoted K95 or K98 `.xlsm` from `run_dir/dossier/` with macros enabled.
**Expected:** Macros run, named ranges intact, six print-set print areas unchanged, ActiveX renders, cover metres equal the requested range, Lýtrinh band is that range only.
**Why human:** Host rendering and VBA execution are outside pytest.

### 2. Eyeball the promoted PDF

**Test:** Open the promoted PDF (and `print_preview.json`).
**Expected:** Page order BIA1 → DM → PYC → NT → KT → KL; no DATA/Tong hop/code-in leak; print areas look right; no blank pages; DIAGNOSTIC is not the promoted pair when diffs remain.
**Why human:** Suite asserts count (8==8) and non-emptiness, not visual order. Harvested from 05-05 `<human-check>`.

### 3. Staging-vs-promotion discipline

**Test:** Drive a dirty fill, then a clean fill + `--manifest` / `--approve-manifest` / `--pdf` / `--approve-pdf`.
**Expected:** Dirty fill → DIAGNOSTIC only. Clean approved chain → one unique shared-stem pair under `dossier/`; source template sha unchanged.
**Why human:** VALIDATION.md marks this host discipline as manual-only.

### 4. Open checking.xlsx in Excel

**Test:** Open `dossier/checking.xlsx` (and a DRAFT from a blocked run).
**Expected:** Three sheets; V_check/delta compute; V_core matches core; DRAFT title/filename when blocked.
**Why human:** D-16 formulas evaluate only in Excel.

### Gaps Summary

None blocking. The previous goal-level CR-01 gap is closed: official XLSM station band, interval band, and cover identity are bound to the requested closed `[start, end]` on the only remaining.json shape `kcs remaining` produces. WR-01/WR-02 from plan 05-10 are closed. Remaining 05-REVIEW warnings (failed-PDF mtime, unmapped D-07 regions, non-numeric remaining traceback) are explicitly deferred or out of must_haves — they do not fail the phase goal.

Human verification remains because the deliverables are host documents (Excel/PDF rendering, macro execution, visual print-set order). Automated checks cannot close those items.

---

_Verified: 2026-09-04T06:14:09Z_
_Verifier: Claude (gsd-verifier)_
