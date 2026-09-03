---
phase: 05-kcs-dossier-export
reviewed: 2026-09-04T00:00:00Z
depth: deep
files_reviewed: 11
files_reviewed_list:
  - src/kcs_core/dossier.py
  - src/kcs_core/office.py
  - src/kcs_core/template_map.py
  - src/kcs_cli/main.py
  - tests/test_dossier.py
  - tests/test_office.py
  - tests/fixtures/checking_xlsx_expected.json
  - tests/fixtures/print_set.json
  - tests/fixtures/template_fingerprint_k95.json
  - tests/fixtures/template_fingerprint_k98.json
  - pyproject.toml
findings:
  critical: 1
  warning: 5
  info: 9
  total: 15
status: issues_found
---

# Phase 5: Code Review Report (gap-closure wave, plans 05-06..05-09)

**Reviewed:** 2026-09-04
**Depth:** deep (cross-file call-chain tracing into reconcile.py, run.py, area.py, calc.py, result.py, golden.py, profile.py, station.py)
**Files Reviewed:** 11
**Status:** issues_found

## Summary

The gap-closure wave did fix what it set out to fix, and the fixes are verified: the live fingerprint is no longer structurally empty (`_in_bounds` replaces the always-False `ref not in ws` gate, `template_map.py:235-246`), the re-extracted K95/K98 fixtures validate clean against the real golden samples, `fill_dossier` now writes numeric metres/areas with a read-back diff plus shortfall guards, `com_error` is wrapped into named `RuntimeError` at all three COM entry points, missing evidence (cell_diff.json, manifest order, staged sha) refuses instead of defaulting, the checking gate blocks every non-`approved` kind, `_pdf_page_count` tolerates both `/Type /Page` spellings, and all four dossier JSON writers are atomic. Evidence this pass: headless suite **229 passed**; live Excel suite **5 passed in 170s** (including `test_fill_dossier_golden` on both the real K95 and K98 samples and `test_page_count_agreement` 8==8); `ruff check` clean.

One BLOCKER remains, and it is in the newly written fill semantics, not the old bugs: `fill_dossier` projects **every** `remaining.json` row into the template band without ever clipping to, or validating against, the requested `--start/--end` range. Real `kcs remaining` output spans the whole ingested table (reconcile.py loops `for row in table.rows`, no range filter), so the station band, the interval band and the identity cells can describe three different station sets in one promoted dossier — with a clean cell_diff, because the diff compares the core's own projection against the workbook's recomputation of the same projection; it is structurally blind to range misalignment. The live golden test escapes this only because `_seed_golden_run` hand-writes a remaining.json clipped to exactly the range.

The remaining Warnings are fail-open edges at the same trust boundary: unparseable `--start/--end` clears identity cells instead of refusing; malformed run artifacts crash with `AttributeError` outside the CLI except ladder; unmapped template regions (the KL lift band, PYC VLOOKUP keys, DATA title cells) ship stale sample data on the D-07 same-class repurpose path; the page-count gate is not re-checked at promotion; and the per-sheet diff merge still shadows derived expectations on a writable/derived ref collision.

## Critical Issues

### CR-01: `fill_dossier` writes all `remaining.json` rows into the template band with no clipping or validation against the requested range — a misaligned official dossier passes every gate

**File:** `src/kcs_core/dossier.py:402-429` (`_fill_station_inputs`, `_fill_station_areas`), `dossier.py:493-519` (`mapped_projection`), `dossier.py:579-605` (loads + shortfall guards), `dossier.py:556-648` (`fill_dossier`); producer at `src/kcs_core/reconcile.py:295-308`

**Issue:** `_fill_station_inputs`/`_fill_station_areas` map `rem_rows[i]` positionally onto the mapped band (`for i, wi in enumerate(sorted(cells, key=_cell_key))`), and `_identity_values` writes `start_m`/`end_m` from the CLI `--start/--end` — but nothing anywhere requires `rem_rows` to be the stations of `[start, end]`:

1. `kcs remaining` (the only real producer) writes **every** ingested table row: `reconcile_run` iterates `for row in table.rows` with no range filter; `start`/`end` only drive the AEA computation. So a normal run's `remaining.json` spans the full table, not the dossier range.
2. The two shortfall guards (`dossier.py:586-605`) check `len(rem_rows) > 29` and `len(intervals) > 10` **independently**. The interval count covers only `[start, end]` (with interpolated bounds), so a 12-row table over a 10-station subrange passes both guards (12 ≤ 29 stations, 10 ≤ 10 intervals) — and the fill then writes **12 station rows into Lýtrinh N/O, including stations outside the requested range**, while `dtich` C27..C36/G27..G36 carry the in-range intervals and In HS/Muc luc B2/D2/E2 claim `start..end`. The station band, the interval band and the cover identity describe different station sets in one workbook.
3. The cell_diff cannot catch this: `_derived_expected` builds `areas` from `rem_rows` in the same order the writes used, so core and Excel agree by construction. The gate is internally consistent and externally wrong.
4. Band asymmetry compounds it: the committed K95 map's writable station band is 29 rows (`Lýtrinh N4..N32`, `O4..O32`) but its derived per-station band is only 11 cells (`dtich D26..D36`) — so with more than 11 rows, stations 12+ are placed (read-back verified) but their workbook-derived per-station areas are never compared; the workbook recomputation check stops at `D36`.
5. `test_fill_dossier_golden` never exercises the real producer shape: `_seed_golden_run` (`tests/test_office.py:274-288`) hand-writes a `remaining.json` containing exactly the range's stations. This is precisely why the misalignment was not caught.

The positional mapping also silently assumes `remaining.json` rows are in ascending chainage order (reconcile preserves the ingested workbook order); nothing validates that either.

**Fix:** In `fill_dossier` (or `mapped_projection`), before any projection: parse `start`/`end` to metres and filter `rem_rows` to stations with `start_m <= canonical_metres <= end_m`; refuse (`DossierError`) when the filtered set is empty, when the first/last rows do not match the range endpoints (the same metres written into the identity cells), or when the unfiltered table extends beyond the range. Then apply the existing shortfall guards to the **filtered** rows, and make the derived per-station band cover (or refuse beyond) the mapped writable station band. Finally, make `test_fill_dossier_golden` seed remaining.json via the real writer shape (a table wider than the range) to pin the clipping contract.

## Warnings

### WR-01: Unparseable `--start`/`--end` silently clears the identity cells instead of refusing

**File:** `src/kcs_core/dossier.py:349-352` (`_station_metres`), `dossier.py:355-380` (`_identity_values`), `src/kcs_cli/main.py:424-441`

**Issue:** `_station_metres` returns `None` for a label that does not parse; `_num(None)` returns `None`; `fill_and_recalc` turns `None` into `ClearContents()`. With `--fill --template <path>` (the D-07 explicit path), no range-match step rejects a garbage label, so `kcs dossier --fill --template X --start abc --end def` clears `In HS!B2/D2` and `Muc luc!D2/E2`, the read-back diff compares `None` vs `None` (clean), and a dossier with a blank cover range reaches staging and promotion. (Without `--template`, `select_template`'s zero-exact-match path refuses first — so only the explicit path is exposed.) The `_identity_values` docstring claims "a mapped identity cell with no grounded value raises (fail-closed)", but the raise covers unmapped *cells*, not ungrounded *values*.

**Fix:** In `_identity_values`, raise `DossierError` when `_station_metres(start)` or `_station_metres(end)` is `None` (mirror the `_fill_identity_unmapped_raises` test with an unparseable-label arm).

### WR-02: `AttributeError` from malformed run artifacts escapes the CLI except ladder

**File:** `src/kcs_core/dossier.py:146` (`checking_blocked`), `dossier.py:829-830` (`export_dossier_pdf`), `src/kcs_cli/main.py:452`

**Issue:** 05-08 added `ValueError`/`KeyError` to `_cmd_dossier`'s ladder so "malformed run artifacts print instead of tracebacking", but two malformed shapes still produce `AttributeError`, which is not caught:

- `checking_blocked`: `have = {r.get("station", {}).get("canonical_id") for r in rem_rows}` — a row with `"station": null` yields `None.get(...)`. Note `_fill_theo` (`dossier.py:210`) already uses the safe `row.get("station") or {}` form; the two are inconsistent.
- `export_dossier_pdf`: `diff = _load_json(diff_path)` then `diff.get("diffs")` — a `cell_diff.json` containing valid `null` JSON yields `None.get(...)`.

**Fix:** Use `r.get("station") or {}` at `dossier.py:146` (and guard `diff` for `None` at `dossier.py:829`), and/or add `AttributeError` to the ladder at `main.py:452`.

### WR-03: Promoted dossiers retain the source template's unmapped sample regions — stale foreign-range data ships on the D-07 same-class repurpose path

**File:** `src/kcs_core/dossier.py:556-648` (`fill_dossier`), `tests/fixtures/template_fingerprint_k95.json` / `template_fingerprint_k98.json` (writable_inputs), `dossier.py:891-966` (`promote_pair`)

**Issue:** The committed maps' writable cells are only the `Lýtrinh N/O` band plus 4 identity cells; the derived checks cover only `dtich D26..D36/C27..C36/G27..G36/G77`. Everything else in the workbook — the K95 `KL F13..F23/I14..I23` **lift** band, `PYC O3/O4/M9` (the Q13 VLOOKUP key chain), `DATA B2:B5` (work title/project/scope/province), `Tong hop`, `KT` — keeps the source template's own sample values, and `cell_diff` cannot see any of them. Two consequences:

1. On the designed same-class repurpose (zero exact match → pick a same-class candidate → `--template` explicit, different range), the promoted dossier carries the *old* range's lift quantities, VLOOKUP keys and title data with a clean diff. The 05-07 decision re-mapped derived bands to the design series but left the writable side with no lift cells at all, so **lift quantities never reach the official XLSM under any map** (`capacity_lifts: 0`, no `lift_input` cells — the lift-capacity gate is vacuous for both committed fixtures).
2. `promote_pair` verifies only mapped-cell evidence; it never compares the template's own filename range to the requested range.

**Fix:** Either extend the committed maps with the lift band (`KL F/I`) as `lift_input` cells so run lift data overwrites the sample band, or refuse promotion when the selected template's parsed range differs from the requested `--start/--end` unless the extra bands are explicitly cleared and diffed.

### WR-04: The page-count gate is not re-checked at promotion; after a failed re-export, `--approve-pdf` auto-selects the bad PDF and binds a valid token against the stale preview

**File:** `src/kcs_core/dossier.py:891-966` (`promote_pair`), `dossier.py:804-877` (`export_dossier_pdf`), `src/kcs_cli/main.py:371-389` (`--approve-pdf`), `main.py:310-320` (`_latest_staging`)

**Issue:** `export_dossier_pdf` checks `_pdf_page_count(pdf) == expected` and raises on mismatch — but on that failure it keeps the new staged PDF on disk and does **not** update `print_preview.json` (correct), while `_latest_staging(run_dir, ".pdf")` (mtime, newest first) later selects that bad PDF. Sequence: successful `--pdf` (preview P1 bound to staged XLSM S1) → re-run `--pdf` after a layout change; export fails on page count, leaving DIAGNOSTIC-2.pdf → `--approve-pdf` picks DIAGNOSTIC-2.pdf, builds `meta = {**P1, pdf_sha256: sha(DIAGNOSTIC-2.pdf)}`, writes a valid `pdf` token for it → `promote_pair` re-verifies only the staged XLSM sha (S1 unchanged, matches P1) and `token_valid` (the token was just written for exactly this meta) → the mismatched-page-count PDF is promoted as the official pair. The D-12/D-13 invariant ("a mismatch or zero pages raises... never promote") holds only at export time; nothing re-derives the page count at promotion, and `print_preview.json` is never keyed to the PDF it describes.

**Fix:** In `promote_pair`, re-run `_pdf_page_count(pdf_path)` and refuse when it differs from `preview["page_count"]`; better, record `staged_pdf_sha256` in `print_preview.json` at export and refuse `--approve-pdf` when the selected staged PDF's sha is not the one the preview describes.

### WR-05: The per-sheet diff merge still shadows derived expectations on a writable/derived ref collision; no gate enforces disjointness

**File:** `src/kcs_core/dossier.py:633-635` (`fill_dossier` merged diff), `template_map.py:375-447` (`validate_fingerprint`)

**Issue:** 05-07 correctly fixed the flat `{**derived_expected, **writes}` sheet-level overwrite, but the per-sheet merge `merged[sheet] = {**derived_expected.get(sheet, {}), **writes.get(sheet, {})}` still lets a `writes` ref silently replace the derived expectation for the same sheet+ref. On a map where a ref is declared both `writable_inputs` and `derived_formulas` (the invariant "Formula refs are never writable inputs" is documented in `_derived_expected`'s docstring but enforced nowhere), the write value would be compared against its own read-back — a tautology — and the derived check for that ref would vanish. `validate_fingerprint` never checks writable/derived disjointness, so such a malformed map passes the gate. Latent on the committed maps (write sheets `Lýtrinh`/`In HS`/`Muc luc` never collide with derived sheets `dtich`), but this is the same bug class the phase already fixed once.

**Fix:** In `validate_fingerprint`, error on any `(sheet, ref)` present in both `expected["writable_inputs"]` and `expected["derived_formulas"]` (D-08), or compare derived expectations and write read-backs as two separate diff passes.

## Info

### IN-01: `fingerprint`'s `station_table`/`identity` are copied from the expected map, never read from the workbook — the "missing station table (D-08)" check is circular

**File:** `src/kcs_core/template_map.py:360-362` (assignment), `template_map.py:420-421` (check)

**Issue:** `Fingerprint.station_table = expected.get("station_table", "")` and `identity = dict(expected.get("identity", {}))` come from the fixture, then `validate_fingerprint` checks `if not fp.station_table`. The check can only catch a fixture missing the key — never a template whose L4:P191 band actually differs. `identity` is never compared at all. Same self-referential shape as the old `ref not in ws` bug, but soft: the gate's station-table/identity lines validate the map against itself.

**Fix:** Either read the station band live (e.g., verify `Lýtrinh` rows/shape in the workbook) or drop the vacuous check and document that `station_table`/`identity` are fixture metadata.

### IN-02: `_fixture_path`'s first candidate never exists; the wheel cannot load cell maps

**File:** `src/kcs_core/template_map.py:125-138`, `pyproject.toml:23-24`

**Issue:** The first candidate `src/kcs_core/tests/fixtures` is a dead branch (the tree is `repo/tests/fixtures`). Since `[tool.hatch.build.targets.wheel] packages` only ships `src/kcs_core` and `src/kcs_cli`, an installed `kcs-tool` raises `TemplateMapError: missing template fingerprint fixture` on every `load_cell_map` call. Documented checkout-relative (I4), but the first candidate misleads and the packaging gap is worth an explicit decision (ship the fixtures, or refuse import outside a checkout with a named error).

### IN-03: Duplicated, divergent Km-token regexes

**File:** `src/kcs_core/dossier.py:781-783` (`_KM_PART`: compact form `{3,6}` digits, no decimals) vs `src/kcs_core/template_map.py:47` (`_KM_TOKEN`: `{5,6}` digits, decimals allowed)

**Issue:** Two hand-rolled near-copies of the station-name grammar with different semantics; a compact token like `Km3009.5` parses in one and not the other, and future fixes to one will not reach the other. Extract one shared constant (e.g., into `station.py` next to `parse_station`).

### IN-04: Unused parameters in `_identity_values`

**File:** `src/kcs_core/dossier.py:355-380`

**Issue:** `run_dir` and `station_count` are accepted and never used (the docstring still talks about run labels, which the 05-07 grounding removed). Drop them and update the docstring.

### IN-05: Stale docstrings contradicting the code

**File:** `src/kcs_core/office.py:12`, `tests/test_office.py:9-10`

**Issue:** office.py's module docstring says "The PDF export path (export_pdf) belongs to 05-05, not here" while `export_pdf` is defined in this module at line 136. test_office.py's docstring still says "the module-level skipif avoids running..." although 05-09 replaced it with the per-test `_require_excel` probe. Both mislead a reader navigating the host boundary.

### IN-06: `_write_json_atomic` has no flush/fsync before `os.replace`; temp name is pid-only

**File:** `src/kcs_core/dossier.py:92-114`

**Issue:** The atomic-replace pattern guarantees process-crash safety, but without `f.flush()` + `os.fsync()` a power-loss can still leave a truncated target, so "a crash mid-write can never truncate the target" overstates slightly. The `.{name}.{pid}.tmp` name also collides between same-process concurrent writers to one path (fine for the single-threaded CLI today). Add fsync if the ledger must survive power loss.

### IN-07: The fill/promote audit trail never records the template's identity or the cell-map version

**File:** `src/kcs_core/dossier.py:871-877` (preview), `dossier.py:956-965` (promote ledger), `main.py:424-441`

**Issue:** CLAUDE.md's auditability constraint records "đường đã chọn" (the chosen path) among required inputs, but the promoted pair's provenance is only the output sha256s plus a stem derived from the template *name*; the template's path/sha256 and the committed cell-map version are never persisted in the run (`cell_diff.json` holds diffs, not inputs). A later auditor cannot tell which template bytes and which map version produced the accepted dossier. Record `template_path` + `template_sha256` + a cell-map fingerprint hash in `print_preview.json` or the promote token.

### IN-08: `export_pdf` raises an unwrapped `IndexError` on an empty print list

**File:** `src/kcs_core/office.py:171-174`

**Issue:** With an empty `print_sheets`, `wb.Sheets(print_sheets[0]).Activate()` raises `IndexError` — not a `com_error`, so it escapes the entry point's wrap and the CLI ladder (`main.py:452` has no `IndexError`). Unreachable via the CLI today because `export_dossier_pdf` guards `order` non-empty, but the module contract promises only `OSError`/`RuntimeError`. Guard `if not print_sheets: raise ...` or let the caller's contract be the only defense and note it.

### IN-09: The headless suite emits 9 unraisable-exception warnings from GC'd openpyxl ZipFiles

**File:** `tests/test_dossier.py` (e.g., `test_template_selection`), `tests/test_tabular.py` (pre-existing)

**Issue:** `ValueError: I/O operation on closed file` inside `ZipFile.__del__` surfaces as `PytestUnraisableExceptionWarning` (under `-W error::pytest.PytestUnraisableExceptionWarning`, `test_template_selection` plus three tabular tests fail). Not introduced by this phase (test_tabular shows the same), but phase-5's `load_workbook(..., keep_vba=True)` paths (`print_set_from_macro`, `fingerprint`) are current triggers worth a look — likely an archive whose lifetime outlives its `wb.close()`.

---

## Verification Evidence (this pass)

- `uv run python -m pytest -q --ignore=tests/test_office.py` → **229 passed** (9 warnings, see IN-09).
- `uv run python -m pytest tests/test_office.py` → **5 passed in 170.31s** on this host (real K95/K98 samples; `test_fill_dossier_golden` and `test_page_count_agreement` both ran — templates tree present in this checkout).
- `uv run ruff check` on the four source files + two test modules → clean.
- Cross-file tracing performed: `dossier.py`/`template_map.py`/`main.py` call chains into `reconcile.py` (remaining.json producer), `area.py` (`compute_areas` payload shape — confirmed `sections → sec_id → kinds → kind → status` matches `checking_blocked`'s reader, so the gate is not vacuous), `calc.py` (`compute_aea` range semantics), `run.py` (`verify_sources`, run.json stations shape), `golden.py` (`round_report`), `profile.py` (`summary_hash`/`token_valid`).

## Gap-closure acceptance (plans 05-06..05-09)

| Gap (05-VERIFICATION) | Verdict | Evidence |
|---|---|---|
| 1. fingerprint `ref not in ws` always-False gate | **Fixed** — `_in_bounds` row/column test; no-monkeypatch regression `test_fingerprint_live_regression`/`test_select_template_live_map`; live arm validates both committed maps clean on the real samples | template_map.py:235-246, 320-347 |
| 2. K95 fixture capacity 82 matched no sample | **Fixed** — re-extracted; capacity_rows = distinct mapped band rows (29/106), live-validated | template_map.py:249-272, fixtures |
| 3. C1/C2 value semantics (labels into metres cells, run label into constants) | **Fixed for mapped cells** — numeric metres/areas, grounded 4-cell identity, no DATA/PYC writes; residual: unmapped regions (WR-03) and unparseable-label clearing (WR-01) | dossier.py:355-457 |
| 4. C3 station-band under-coverage | **Partially fixed** — full band written + shortfall guards; but no range clipping (CR-01) and derived band shorter than writable band | dossier.py:584-605 |
| 5. W5 capacity_lifts always 0 / count disagreement | **Decided, not measured** — capacity_lifts now counts mapped lift rows, but no committed map declares lift cells, so the gate is vacuous and lifts never enter the dossier (WR-03); CLI counts do agree (`_dossier_counts` → `lift_components`) | template_map.py:249-272, 469-476 |
| 6. missing cell_diff.json read as clean | **Fixed** — refusal, no `or {}` | dossier.py:821-836 |
| 7. W2 com_error escapes | **Fixed** — named RuntimeError at all three entry points | office.py:71-72, 118-119, 182-183 |
| 8. W4 promote_pair weakest gate | **Mostly fixed** — staged-sha re-verify, destination-bound write gate, empty-PDF refusal, promoted shas recorded; residual: page count not re-checked (WR-04), file-identity binding only at export | dossier.py:891-966 |
| 9. W1 checking_blocked vocabulary | **Fixed** — only `approved` resolves; `unavailable` and `excluded` both block | dossier.py:59-63, 117-151 |
| 10. W3 page-count fragility | **Partially fixed** — both spellings counted, live agreement pinned (8==8); H-only deviation documented and empirically justified | dossier.py:741-755, test_office.py:374-397 |
| 11. W6 Decimal strings through COM | **Fixed** — all numeric writes cross via `_num` | dossier.py:81-89 |
| 12. from_m/to_m text cells | **Fixed** — `_num` on both | dossier.py:240-255 |
| 13. I1-I9 Info items | Fixed: I1 (dead params dropped), I3/I4 (honest docstrings), I5 (single load), I6 (lazy probe), I7 (--select root guard), I8 (no fallback), I9 (atomic writes). Open/partial: I2 (fixtures outside the wheel, IN-02) | main.py:397-411, dossier.py:92-114 |

---

_Reviewed: 2026-09-04_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: deep_