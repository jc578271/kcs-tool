---
phase: 05-kcs-dossier-export
verified: 2026-09-03T22:50:00Z
status: gaps_found
score: "22/26 plan must-have truths verified hermetically or live; 2 live-broken (template selection / same-class reuse); 2 live-unverified (manifest COM layout, PDF page-count agreement)"
success_criteria:
  doc01_clone_fill_xlsm: not_met_end_to_end
  doc02_print_set_pdf: met_at_boundary_with_caveats
  doc03_checking_xlsx: met
requirement_ids:
  - DOC-01
  - DOC-02
  - DOC-03
new_critical_beyond_review:
  - "template_map.fingerprint live writable_inputs/derived_formulas are structurally empty on every workbook (`ref not in ws` is always True on openpyxl Worksheet) so validate_fingerprint fails on every real template; select_template has no path — auto or explicit — to select any real K95/K98 file"
headless_suite: "215 passed (rtk proxy uv run python -m pytest -q --ignore=tests/test_office.py)"
live_excel_suite: "3 passed in 55.20s (tests/test_office.py against real K95/K98 samples)"
human_verification_required: true
---

# Phase 5: KCS Dossier Export — Verification Report

**Phase Goal (ROADMAP.md):** User can receive a cloned K95/K98 XLSM, print-set PDF, and per-station quantity workbook for a chainage range
**Mode:** mvp | **Requirements:** DOC-01, DOC-02, DOC-03 | **Verified:** 2026-09-03

## Verification Method

- Read all 5 PLANs, all 5 SUMMARYs, 05-REVIEW.md (3 Critical / 6 Warning / 9 Info, status `review`, no fixes committed since), 05-VALIDATION.md, REQUIREMENTS.md, ROADMAP.md.
- Ran the headless suite: `rtk proxy uv run python -m pytest -q --ignore=tests/test_office.py` → **215 passed** (matches 05-05 claim exactly).
- Ran the live Excel suite: `rtk proxy uv run python -m pytest -q tests/test_office.py` → **3 passed in 55.20s** (test_fill_and_recalc, test_clone_package_parts, test_export_pdf against the real gitignored K95/K98 samples).
- Read every phase-05 source file in full (`dossier.py`, `template_map.py`, `office.py`, `kcs_cli/main.py`, both test modules, all four fixtures).
- **Live empirical spot-checks against the real templates tree** (52 sample XLSMs present, read-only openpyxl/zipfile — no source was written):
  1. `fingerprint()` + `validate_fingerprint()` on the golden K95 sample `04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` and golden K98 sample `04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm`.
  2. `select_template()` on the real `templates/` root for both golden ranges, plus the zero-exact-match candidate list.
  3. `print_set_from_macro()` on both real samples.
  4. Cell-type/value census of every mapped cell in the real K95 sample (`Lýtrinh N4..N14`, `In HS B2/D2/E2`, `Muc luc D2/E2`, `DATA B2:B5`, `PYC O3/O4/M9`, `KL F13/E14/I14/D13/Q13/A11`, `dtich G60/G77`).
  5. L-column row counts of all six real K95 samples.
  6. End-to-end CLI runs on a seeded temp run tree: `kcs dossier --checking` and `kcs dossier --select` (real templates root).
- `ruff check` on the four phase-05 source files → clean. `pyproject.toml` confirmed: `pywin32>=312`, `requires_excel` marker, `pymupdf>=1.28.2,<2` dev-only.
- RTK note honored: all pytest/uv invocations used `rtk proxy uv run python -m pytest ...`.

## Success Criteria Verdicts

### SC-1 (DOC-01): clone the matching K95/K98 .xlsm for a range, fill mapped cells, keep VBA, formulas, named ranges, print areas — **NOT MET end-to-end**

What is genuinely built and live-proven:
- `office.fill_and_recalc` (src/kcs_core/office.py): byte-copy (`shutil.copy2`), `Workbooks.Open(UpdateLinks=0)`, `DisplayAlerts=False`, mapped-cell writes (None → `ClearContents`), `CalculateFull`, Save (stays `.xlsm`). Live tests prove the **source sha256 is unchanged**, the clone keeps **`xl/vbaProject.bin` membership parity** and **all six print areas** (BIA1/DM/PYC/NT/KT/KL) — test_fill_and_recalc + test_clone_package_parts passed live against the real samples. The COM clone mechanics, write gate (`assert_dossier_writable`), DIAGNOSTIC staging, never-overwrite, and cell-diff block are real and headlessly tested.

What is broken — verified empirically this pass (fail-closed, no wrong dossier ships, but no dossier can be produced):

1. **NEW Critical (not in 05-REVIEW.md): the live fingerprint is structurally empty, so the D-08 gate rejects every real template.**
   - `template_map.fingerprint()` filters live cells with `if ws is None or ref not in ws: continue` (template_map.py, writable_inputs and derived_formulas loops). openpyxl `Worksheet` has **no `__contains__`**, so `"B2" in ws` falls back to iteration over row tuples/cells and is **always False**. Result on the real golden K95: `live writable_inputs = 0` (fixture expects 13), all four `derived_formulas` roles empty (fixture expects 5 refs), and `validate_fingerprint` returns **19 errors**. Golden K98: **18 errors** (live capacity_rows 106 matches the fixture, but the writable/derived sets are still empty).
   - Consequence: `select_template` raises for the golden K95 range **and** golden K98 range; the zero-exact-match path reports **zero compatible candidates** (`"candidates:  — pass explicit"`), and the explicit path runs the same broken gate. **No path — auto or explicit — can select any real template.** Confirmed at CLI level: `kcs dossier --select --start Km30+620 --end Km30+800 --k-class K95` on the real templates tree → **rc=1, 19 errors**.
   - This never surfaced because every selection/fingerprint test monkeypatches `fingerprint`/`validate_fingerprint` (test_template_selection) or builds `Fingerprint.from_expected` from the fixture (test_fingerprint_fail_closed). No committed test runs `fingerprint()` or `select_template()` against the real templates tree.
2. **Fixture/real mismatch independent of the bug:** committed K95 `capacity_rows: 82` matches **no real K95 sample** — all six have 29 L-column rows (golden has 11 filled station rows, N4..N14). Even with the `in` bug fixed, the golden K95 fails capacity (29 < 82). The K98 fixture (106) does match its live count.
3. **Review C1 confirmed by cell census:** `Lýtrinh!N4 = 30620` (int, the numeric VLOOKUP column of `L4:P191`), `In HS!B2/D2 = 30620/30800` (ints), `Muc luc!D2/E2 = 30620/30800` (ints). `_identity_values`/`_fill_station_inputs` write the station **label strings** (`"Km30+620"`) and the run label into these cells. The committed live office test itself writes `{"Lýtrinh": {"N4": 30620}}` — a number — confirming metres is the intended value. With conventional `Km30+620` spellings the formula chain breaks and the fill fails closed at cell_diff (D-05).
4. **Review C2 confirmed:** `DATA!B2 = 'Đắp đất nền đường K95'` (work title), B3 = project name, B4 = scope, B5 = `'Tỉnh Lạng Sơn'` (province); `PYC!M9 = 1` feeds `KL!A11 (=PYC!M9)` into the `KL!Q13` VLOOKUP key `"D1L"&$A$11&"COC"&...`. The projection writes the **run label** (default `cwd.name`, run.py:134 — e.g. `"kcs-tool"`) into DATA B2..B5 and PYC O3/O4/M9. Identity cells are `writable_inputs` only, so **no cell_diff covers them** — a fail-open edge once gaps 1-2 are fixed.
5. **Review C3 confirmed:** the committed map has exactly **one** `station_input` cell (N4), one `per_station_area` (KL!F13), one `interval_length`/`interval_volume` pair, one `printed_total` — while the golden sample itself carries 11 station rows and any real run has N stations. `_fill_station_inputs`/`_derived_expected` are indexed by mapped cells only: stations 2..N are **neither written nor diffed**, so stale sample rows survive toward promotion. D-04's second sentence ("verify that no stale sample row remains") is honored only in the mapped-beyond-data direction, not data-beyond-mapped.
6. **Review W5 confirmed:** `_station_capacity` initializes `lifts = 0` and never increments → live `capacity_lifts` is always 0 → `_fingerprint_gate` raises `lift_count exceeds capacity_lifts 0` for any lift-bearing run (every real K95/K98 run with previews). Also `_dossier_counts` (CLI --select) counts all preview components regardless of k_class while `lift_components` (--fill) filters by k_class.

**Verdict:** the clone/fill machinery and its gates exist and are live-proven at the COM boundary, but the pipeline cannot take a user from "chainage range" to "filled official XLSM" on any real template today. SC-1 is not met.

### SC-2 (DOC-02): export a PDF of the KCS print set with print areas honored — **MET at the boundary, with caveats**

- `export_pdf` (office.py) is **live-proven** on the real K95 sample: PDF written, ≥6 non-empty pages, non-print-set sheets hidden, visible tabs reordered to macro order, one combined PDF honoring print areas via `SaveAs(FileFormat=57)` (documented deviation: `ExportAsFixedFormat` is broken on this host — 05-05-SUMMARY; the deviation is accepted and visible in the docstring).
- `print_set_from_macro` on **both real samples** returns exactly `BIA1, DM, PYC, NT, KT, KL` — D-10 live-confirmed; the manifest order is the macro list, never tab order.
- Manifest machinery verified headlessly: `build_manifest` writes `print_manifest.json`, a missing print area or blank sheet blocks **naming the sheet and retaining it** (test_manifest_blank), empty print set raises (DOC-02 empty), `manifest_token`/`pdf_token` are content-bound and revalidated before export and promotion, `promote_pair` writes a unique template-style stem pair with -2 suffix on collision and never overwrites (test_pdf_gates).
- Caveats:
  - The integrated CLI chain (`--manifest → --approve-manifest → --pdf → --approve-pdf`) is gated behind a staged clean XLSM from `--fill`, so a user **cannot currently complete the gated flow on a real run** — blocked upstream by SC-1.
  - A **missing `cell_diff.json` reads as `{}`** in `export_dossier_pdf`, so the D-05 gate passes without a fill ever having run (narrow: `assert_dossier_writable` must still pass and a staged XLSM must exist) — new small finding.
  - Page-count gate (review W3): compares `HPageBreaks.Count+1` per sheet (printer-driver dependent, ignores VPageBreaks) with a stdlib `/Type /Page` byte scan (0 for object-stream PDFs). They agreed during 05-05 dev (6 sheets → 8 pages, per SUMMARY "Inspect") but no committed test asserts the live agreement — `_pdf_page_count` is monkeypatched in test_pdf_gates.
  - `inspect_print_layout`'s COM reads (PrintArea/PaperSize/Orientation/HPageBreaks/UsedRange) are exercised only via monkeypatch; the live evidence is the 05-05 dev inspect, not a committed test.
  - Review W2 confirmed: `pywintypes.com_error` is not converted to `OSError`/`RuntimeError` (docstring promises it); the CLI handler cannot catch it.

**Verdict:** the capability the criterion names — one print-set PDF with print areas honored — exists and works live at the office boundary. Marked met-at-boundary; the integrated user flow is blocked by SC-1.

### SC-3 (DOC-03): export a working quantity workbook (xlsx) at per-station grain — **MET**

- **Live CLI verification this pass:** seeded a real run tree (`start_run` + `remaining.json` 3 stations + `remaining_volume.json` 2 intervals + totals) and ran `kcs dossier --checking --start Km30+620 --end Km30+800 --k-class K95` → **rc=0**, `dossier/checking.xlsx` written and printed.
- Workbook content verified: three sheets `Theo lý trình / Khoảng AEA / Lớp K`; one row per station with original labels; `V_core` stored numbers (2100, 2300); adjacent `V_check` formula `=C2*(D2+E2)/2` and `delta` `=G2-F2` that never replace V_core (D-16); `Lớp K` carries preview_hash tracing rows to Phase 4.
- DRAFT behavior headlessly tested: `Theo lý trình (DRAFT)` title, no numeric accepted-total cells, allowed on a paused run (D-17); write gate refuses locked runs and `.xlsm` outputs, never overwrites.
- Minor warts (do not break the criterion): `from_m`/`to_m` are written raw from JSON strings → land as **text** in the checking workbook (L/A1/A2/V_core go through `_num` and are numbers); `k_class/start/end` are accepted by the CLI but unused by `write_checking` (review I1); `checking_blocked` vocabulary misses `"unavailable"` and carries a dead `"not approved"` token (review W1 — area.py only ever emits approved/unavailable/excluded); arbitrary-first-series fallback when the `remaining_after_current` alias is absent (review I8).

**Verdict:** met. This is the one deliverable a user can produce end-to-end today on a real run shape.

## Must-Have Truth Accounting (per plan)

| Plan | Truth | Status | Evidence |
|------|-------|--------|----------|
| 05-01 | Six VALIDATION.md test functions exist in test_dossier.py | ✓ verified | all run green in the 215 |
| 05-01 | test_office.py defines test_fill_and_recalc / test_export_pdf, requires_excel | ✓ verified | pyproject marker; live run 3 passed |
| 05-01 | print_set.json order BIA1..KL | ✓ verified | fixture + real macros agree |
| 05-01 | Fingerprint fixtures carry all D-08 keys | ✓ verified (keys) | values inconsistent with real K95 capacity (82 vs 29) — gap #2 |
| 05-01 | Empty candidate list → TemplateMapError, never auto-picked neighbour | ✓ verified | code + test; live the list is always empty (gap #1) |
| 05-01 | Equal post-round cells not a diff; 0.01 gap is | ✓ verified | test_cell_diff |
| 05-01 | Print-set order is macro list, not tab order | ✓ verified | live macros both samples |
| 05-01 | Missing/invalid print area blocks export, sheet not merged | ✓ verified | test_manifest_blank |
| 05-01 | Empty print set or blank page blocks PDF | ✓ verified | test_manifest, test_manifest_blank |
| 05-01 | PDF page order equals approved manifest order | ✓ verified | export_pdf tab reorder live; gates hermetic |
| 05-01 | Checking grain stays three sheets | ✓ verified | live workbook |
| 05-02 | Checking xlsx from persisted Phase 4 JSON, three tidy sheets | ✓ verified | live CLI run |
| 05-02 | V_core stored numbers; V_check/delta formulas adjacent (D-16) | ✓ verified | live workbook formulas |
| 05-02 | DRAFT title, withheld totals, paused allowed (D-17) | ✓ verified | test_draft (hermetic) |
| 05-02 | kcs dossier --checking writes and prints the xlsx path | ✓ verified | live rc=0 |
| 05-03 | Unique exact match auto-selects; nearest never chosen (D-06) | ✗ **live-broken** | gate rejects every real template (gap #1); hermetic test passes only with monkeypatched fingerprint |
| 05-03 | Same-class repurpose after fingerprint+capacity pass (D-07/D-08) | ✗ **live-broken** | same root cause; no real template passes the gate |
| 05-03 | validate_fingerprint collects every mismatch into one error, no override | ✓ verified (hermetic) | test_fingerprint_fail_closed; live collection polluted by gap #1 |
| 05-03 | cell_diff first + remaining after round_report (D-03/D-05) | ✓ verified | test_cell_diff |
| 05-04 | Core authority into mapped writable cells; derived left intact; CalculateFull (D-01/D-02) | ✓ verified live | fill_and_recalc live; value semantics defects = review C1/C2 |
| 05-04 | Remaining diff keeps DIAGNOSTIC clone + cell_diff.json, no promote (D-05) | ✓ verified | test_fill_blocks_on_diff |
| 05-04 | Out-of-range mapped cells cleared; extra derived refs expect None/0 (D-04) | ✓ verified | test_clear_stale_mapped_inputs (mapped-beyond-data only; data-beyond-mapped = C3) |
| 05-04 | Official fill gate: active sources, assert_writable, blocked empty, path guard (D-09) | ✓ verified | test_write_gate_dossier |
| 05-04 | fill_and_recalc: copy2, UpdateLinks=0, DisplayAlerts False, no openpyxl | ✓ verified live | live tests + module imports |
| 05-05 | Manifest order + content-bound token before PDF (D-10/D-11) | ✓ verified | test_manifest + live macro order |
| 05-05 | Listed sheet with missing area/blank blocks, named, retained (D-12) | ✓ verified | test_manifest_blank |
| 05-05 | One combined PDF, page count matches manifest, unique shared stem, never overwrite (D-09/D-13) | ✓ verified hermetic / live at boundary | test_pdf_gates + live test_export_pdf; live page-count agreement untested in suite |
| 05-05 | --manifest/--approve-manifest/--pdf/--approve-pdf thin wrappers | ✓ verified | test_cli_manifest (manifest pair); --pdf/--approve-pdf wired in _cmd_dossier, not CLI-tested |

**Score:** 22/26 verified; 2 live-broken (selection, same-class reuse); 2 live-unverified in the committed suite (manifest COM layout reads, PDF page-count agreement) with 05-05 dev-inspect evidence.

## Requirements Coverage (every phase ID accounted)

| Requirement | Source Plans | REQUIREMENTS.md mapping | Verdict | Evidence |
|-------------|--------------|------------------------|---------|----------|
| DOC-01 | 05-01 (fixtures/tests), 05-03 (selection/fingerprint/cell-diff), 05-04 (COM fill, gate, CLI), 05-05 (promotion stem) | Phase 5, Pending | **PARTIAL — not met end-to-end** | COM clone+fill live-proven (source hash unchanged, VBA + print areas preserved); selection/fill blocked on every real template by the fingerprint `in` bug + fixture capacity mismatch + C1/C2 value semantics + C3 coverage. Fail-closed today. Traceability row correctly still Pending. |
| DOC-02 | 05-01 (print_set.json, test_office), 05-05 (manifest, PDF, approvals, promotion) | Phase 5, Pending | **MET at boundary, caveats** | export_pdf live-proven honoring print areas and macro order; manifest/blank-block/content-bound approvals/unique-stem promotion hermetically tested; SaveAs(57) deviation documented and accepted; integrated CLI chain blocked upstream by DOC-01; fragile page-count gate (W3), com_error escapes (W2), missing cell_diff.json passes the D-05 read (new). |
| DOC-03 | 05-01 (checking contract + tests), 05-02 (write_checking, CLI --checking) | Phase 5, Pending | **MET** | Live CLI run produced the three-sheet workbook from a realistic run tree; V_core stored numbers with adjacent check formulas; DRAFT withholding hermetic. Minor: from_m/to_m text cells, unused k_class/start/end, "unavailable" not blocked. |

No orphaned IDs; the phase claims exactly DOC-01/02/03 and all three appear in the REQUIREMENTS.md Phase 5 traceability rows. Plan frontmatter requirement lists (05-01: all three; 05-02: DOC-03; 05-03: DOC-01; 05-04: DOC-01; 05-05: DOC-02+DOC-01) account for the union completely.

## 05-REVIEW.md Findings — Independent Re-check (this pass)

| ID | Review claim | This pass |
|----|--------------|-----------|
| C1 | Station labels written into numeric-metres cells | **CONFIRMED** by cell census (N4=30620 int; In HS B2/D2 ints) and `_fill_station_inputs`/`_identity_values` source; live office test itself writes 30620 |
| C2 | Identity values contradict real template; identity cells not diffed | **CONFIRMED** (DATA B2:B5 work-title/project/scope/province; PYC M9=1 is the Q13 VLOOKUP key; run.py:134 label default) |
| C3 | Station band under-covered; stations 2..N never written/diffed; stale rows can ship | **CONFIRMED** (1 station_input cell vs 11 real sample rows; `_derived_expected` covers mapped refs only) |
| W1 | "not approved" dead; "unavailable" not blocked | **CONFIRMED** (area.py emits only approved/unavailable/excluded) |
| W2 | com_error not converted; CLI cannot catch | **CONFIRMED** (no wrapping in office.py; handler catches only OSError/RuntimeError) |
| W3 | Page-count gate compares two fragile counts | **CONFIRMED** (HPageBreaks+1 vs byte scan; only dev-inspect evidence for agreement) |
| W4 | promote_pair weakest gate; staged XLSM sha never bound | **CONFIRMED** (no assert; pdf token binds only order/page_count/pdf_sha256) |
| W5 | capacity_lifts never measured; --select/--fill count lifts differently | **CONFIRMED** (`lifts = 0` never incremented; `_dossier_counts` counts all components) |
| W6 | Lift areas written as Decimal strings through COM | **CONFIRMED** (`value = lift_comps[i].get("area")` raw string → `rng.Value`) |
| I1–I9 | (unused k_class/start/end, dead reviewer, brittle classifier, fixtures outside package, double workbook load, Excel spawn at collection, --select TypeError, first-series fallback, non-atomic ledger) | **ALL CONFIRMED OPEN** by source read |
| — | **NEW (Critical, beyond the review):** `fingerprint()` live writable_inputs/derived_formulas structurally empty → validate_fingerprint fails on every real workbook → select_template has no usable path | **FOUND AND REPRODUCED THIS PASS** (19 errors K95 golden, 18 K98 golden; CLI rc=1; empty candidate list) |

No review fixes have been committed since 05-REVIEW.md (`8d525f9` is HEAD-side; the review findings remain open).

## gaps_found (ordered by impact)

1. **[CRITICAL, new] `template_map.fingerprint()` live cell sets are structurally empty.** `ref not in ws` is always True (openpyxl `Worksheet` has no `__contains__`; `in` iterates row tuples). Every real template fails its own committed gate (K95 golden: 19 errors; K98 golden: 18). `select_template` auto and explicit paths both fail; the "compatible same-class candidates" list is always empty. Root fix: replace the membership test with a bounds/None check (e.g. `ws[ref].value is None` semantics or `max_row/max_column` bounds), and add a committed regression test that runs `fingerprint()`/`select_template()` against a synthetic-but-valid workbook (or the real samples when present) instead of monkeypatching.
2. **[CRITICAL] K95 fixture `capacity_rows: 82` matches no real K95 sample** (all six have 29 L-column rows) — the golden template fails capacity even after gap 1 is fixed. Re-extract or redefine the capacity contract.
3. **[CRITICAL, review C1+C2] Value semantics of the committed cell map contradict the real workbooks** — station labels into numeric-metres cells (Lýtrinh N, In HS B2/D2, Muc luc D2/E2) and the run label into project-identity/VLOOKUP-key cells (DATA B2:B5, PYC O3/O4/M9). A gate-passing fill would fail closed at cell_diff with conventional station spellings, or (numeric spellings) promote a cover sheet carrying a directory name as work title with no identity diff coverage.
4. **[CRITICAL, review C3] Station-band under-coverage** — only 1 station input cell and 1 interval mapped; stations 2..N neither written nor diffed; stale sample rows survive toward promotion (fail-open once gaps 1-3 are fixed).
5. **[HIGH, review W5] `capacity_lifts` never measured (always 0)** — every lift-bearing run fails selection; `--select` and `--fill` also count lifts differently.
6. **[MEDIUM] `export_dossier_pdf` treats a missing `cell_diff.json` as clean** (`_load_json(...) or {}` → no diffs) — a workbook staged without `--fill` can reach PDF export.
7. **[MEDIUM, review W2] COM `com_error` escapes as an uncaught traceback** through the CLI (docstring promises OSError/RuntimeError).
8. **[MEDIUM, review W4] `promote_pair` performs no `assert_dossier_writable` and never binds the staged XLSM sha256** — a staging edit between fill and promote ships unverified bytes in the accepted .xlsm.
9. **[MEDIUM, review W1] `checking_blocked` misses `"unavailable"` and carries a dead `"not approved"` status.**
10. **[LOW, review W3] Page-count gate fragility** — printer-driver-dependent manifest estimate vs byte scan that returns 0 on object-stream PDFs; agreement has no committed test.
11. **[LOW, review W6] Lift areas cross the COM boundary as Decimal strings** — locale-dependent coercion.
12. **[LOW, new] Checking workbook writes `from_m`/`to_m` as text**, not numbers (bypasses `_num`).
13. **[LOW] Review Info items I1–I9 all remain open** (unused --checking flags, dead `reviewer` param on export, brittle ASCII classifier, fixtures/templates outside the installed package, double workbook load per fingerprint, Excel spawned at collection time, `--select` TypeError with no templates root, arbitrary first-series fallback, non-atomic ledger writes).

## human_verification

1. **Open a staged/promoted XLSM in Excel (after gaps 1-4 are fixed):** confirm macros still run with VBA enabled, named ranges intact, the six print areas unchanged, ActiveX controls render, and the cover sheet shows correct work title/project/scope/province (not a directory name). Only a human can confirm host rendering and macro execution.
2. **Eyeball the exported PDF** (per 05-05 human-check and 05-VALIDATION.md manual-only): page order BIA1 → DM → PYC → NT → KT → KL, no DATA/Tong hop/code-in/ĐO CHAT pages leaked, print areas honored visually, no blank pages. The committed suite asserts count/non-emptiness, not visual quality.
3. **Confirm staging-vs-promotion discipline:** a mapped diff leaves only a DIAGNOSTIC clone and produces no official pair; a clean fill + approved manifest/PDF promotes the shared-stem pair under `run_dir/dossier/`. The gates are tested hermetically; the human checkpoint is the VALIDATION.md contract.
4. **Open `checking.xlsx` in Excel:** confirm the V_check/delta formulas compute and that V_core numbers match the core (D-16 intent — formulas are check-only).
5. **Live end-to-end fill on the golden K95 range** (`Km30+620–Km30+800`) once gaps 1-4 are fixed — currently impossible, so this is the follow-up acceptance test for SC-1, not a present gap in evidence.

## Goal Achievement

**Phase goal — "User can receive a cloned K95/K98 XLSM, print-set PDF, and per-station quantity workbook for a chainage range" — is NOT fully achieved.**

- Per-station quantity workbook (DOC-03): **delivered and live-verified end-to-end.**
- Print-set PDF (DOC-02): **machinery delivered; export live-proven at the Excel boundary honoring print areas and macro order; integrated CLI flow blocked upstream.**
- Cloned + filled XLSM (DOC-01): **machinery delivered and live-proven at the COM boundary, but the fail-closed selection/fingerprint gate rejects every real template (new Critical bug + fixture capacity mismatch), and even past the gate the committed cell map's value semantics and single-station coverage prevent a correct official fill.** The system fails closed — it refuses rather than shipping wrong numbers — but the user cannot receive the deliverable.

The gate architecture (fail-closed selection, content-bound tokens, DIAGNOSTIC staging, never-overwrite) is real and tested; the defects are in the fingerprint's live inspection path, the fixture/real consistency, and the cell map's grounding in the real workbooks. All three review Criticals are confirmed, none are fixed, and this pass found one additional Critical that blocks the phase's headline deliverable. Recommend fixing gaps 1-5 (one fingerprint/`in` fix + fixture re-extraction + value-semantics grounding + station-band coverage/lift-capacity decision) before re-verification; the headless and live suites are otherwise green (215 + 3).

---
_Verified: 2026-09-03_
_Verifier: Claude (gsd-verifier)_