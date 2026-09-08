---
phase: 05-kcs-dossier-export
reviewed: 2026-09-04T06:04:08Z
depth: standard
files_reviewed: 13
files_reviewed_list:
  - .gitignore
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/dossier.py
  - src/kcs_core/office.py
  - src/kcs_core/template_map.py
  - tests/fixtures/checking_xlsx_expected.json
  - tests/fixtures/print_set.json
  - tests/fixtures/template_fingerprint_k95.json
  - tests/fixtures/template_fingerprint_k98.json
  - tests/test_dossier.py
  - tests/test_office.py
  - uv.lock
findings:
  critical: 0
  warning: 3
  info: 8
  total: 11
status: issues_found
---

# Phase 5: Code Review Report

**Reviewed:** 2026-09-04T06:04:08Z
**Depth:** standard
**Files Reviewed:** 13
**Status:** issues_found

## Narrative Findings (AI reviewer)

## Summary

Re-review of the current tree after the CR-01 clip (`_official_station_rows`) and the WR-01/WR-02 named-error work. Station fill is now the closed `[start, end]` band: unparseable labels refuse before any identity write, unreadable row metres refuse, an empty band refuses, first/last kept metres must equal the requested endpoints, and `--select` / `--fill` share that filtered count. `_seed_golden_run` now prepends out-of-range rows, so the live golden fill actually exercises the producer shape.

Prior CR-01, WR-01, and WR-02 are **fixed**. No new blocker in the clip itself: live Excel `cell_diff` still compares derived `dtich` formulas (which recompute from the clipped Lýtrinh band) against core expectations, so a `remaining_volume.json` from a different AEA range fails closed rather than promoting mismatched volumes.

Three warnings remain at the legal-document boundary: promotion still does not re-bind the staged PDF to the page-count gate (prior WR-04), unmapped template regions still ship sample data on the D-07 explicit-template path (prior WR-03), and non-numeric / non-object run JSON still escapes the CLI except ladder as `InvalidOperation` / `AttributeError`.

## Warnings

### WR-01: Failed PDF export is auto-selected and promotable — page-count gate is export-only

**File:** `src/kcs_core/dossier.py:950-969`, `src/kcs_core/dossier.py:983-1040`, `src/kcs_cli/main.py:313-323`, `src/kcs_cli/main.py:366-392`

**Issue:** `export_dossier_pdf` writes the staged PDF *before* `_pdf_page_count`, and on mismatch it raises while leaving that file on disk and **not** updating `print_preview.json`. `print_preview.json` records `staged_xlsm_sha256` but no `staged_pdf_sha256`. `--approve-pdf` then picks `_latest_staging(..., ".pdf")` by mtime, hashes *that* file into a fresh `pdf` token, and `promote_pair` only re-checks the XLSM sha plus `token_valid` against the just-written token. Sequence: successful `--pdf` (preview P1, DIAGNOSTIC.pdf) → `--pdf` again, page-count fails, DIAGNOSTIC-2.pdf left behind → `--approve-pdf` promotes the failed PDF next to the good XLSM. D-12/D-13 holds only at export time.

**Fix:** Record `staged_pdf_sha256` (and the counted `page_count`) in `print_preview.json` on success. In `export_dossier_pdf`, delete the new PDF on page-count failure. In `promote_pair` (and `--approve-pdf` before writing the token), refuse unless `sha256(staged_pdf) == preview["staged_pdf_sha256"]` and `_pdf_page_count(staged_pdf) == preview["page_count"]`.

```python
# export_dossier_pdf, on mismatch:
if count == 0 or count != expected:
    pdf.unlink(missing_ok=True)
    raise DossierError([...])

preview = {
    "page_count": count,
    "order": order,
    "staged_xlsm_sha256": hashlib.sha256(Path(staged_xlsm).read_bytes()).hexdigest(),
    "staged_pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
}

# promote_pair, before token_valid:
if hashlib.sha256(pdf_path.read_bytes()).hexdigest() != preview.get("staged_pdf_sha256"):
    raise DossierError(["staged PDF is not the one recorded in print_preview.json (D-13)"])
if _pdf_page_count(pdf_path) != preview.get("page_count"):
    raise DossierError(["staged PDF page count no longer matches print_preview.json (D-12)"])
```

### WR-02: Unmapped template regions still ship sample data; lifts never enter the official XLSM

**File:** `src/kcs_core/dossier.py:625-733` (`fill_dossier`), `tests/fixtures/template_fingerprint_k95.json` / `template_fingerprint_k98.json` (`writable_inputs`, `capacity_lifts: 0`), `src/kcs_core/dossier.py:983-1058` (`promote_pair`)

**Issue:** Committed maps write only the four identity cells plus the Lýtrinh N/O station band. `capacity_lifts` is 0 and no `lift_input` cells exist, so `_fill_lift_inputs` is a no-op and the D-07 lift-capacity gate is vacuous. KL lift quantities, PYC O3/O4/M9 (VLOOKUP keys), DATA B2:B5, Tong hop, and KT keep the *source template's* sample values. `cell_diff` cannot see them. On the exact-match golden path those leftovers are that template's own range. On the designed D-07 path (`--template` a same-class different-range file) the promoted dossier is a legal acceptance document whose cover/stations claim the requested range while lift/title/key bands still belong to the donor template. `promote_pair` never compares `parse_range_from_name(template)` to `--start/--end`.

**Fix:** Either map the KL lift band as `lift_input` (and clear unused lift rows) so run data overwrites sample lifts, or refuse promotion when the template filename range differs from the requested originals unless those extra bands are explicitly cleared and included in `cell_diff`.

### WR-03: Non-numeric remaining fields and non-object run JSON still traceback out of the CLI ladder

**File:** `src/kcs_core/dossier.py:81-89` (`_num`), `src/kcs_core/dossier.py:533-539` (`_derived_expected`), `src/kcs_cli/main.py:307`, `src/kcs_cli/main.py:453-459`

**Issue:** WR-02's two named shapes (`station: null`, `cell_diff.json` = `null`) now raise `DossierError`. Adjacent trust-boundary inputs still do not:

- `_num` and `_derived_expected` call `Decimal(str(v))` with no guard. `"remaining_after_current": "x"` or `"NaN"` raises `decimal.InvalidOperation` (`ArithmeticError`, not `ValueError`). `--fill` therefore traceback instead of a named `DossierError`. `"NaN"` in particular is a valid Decimal and would write a non-finite number into the official XLSM if it reached COM.
- `_dossier_counts` / `mapped_projection` assume remaining JSON is an object: a top-level array makes `.get("rows")` an `AttributeError`, which is still absent from `_cmd_dossier`'s except ladder.
- Interval dicts missing `"length"` / `"volume"` raise `KeyError` (caught, but as a raw `KeyError` string, not a domain error).

**Fix:** Parse remaining numerics through a helper that raises `DossierError` on missing/non-numeric/non-finite values; treat a non-dict remaining payload as `DossierError`. Optionally add `AttributeError` and `ArithmeticError` to the CLI ladder as a backstop, not as the primary contract.

```python
def _num(value) -> float | None:
    if value is None:
        return None
    try:
        d = Decimal(str(value))
    except (ArithmeticError, ValueError) as e:
        raise DossierError([f"non-numeric quantity {value!r}"]) from e
    if not d.is_finite():
        raise DossierError([f"non-finite quantity {value!r}"])
    return float(str(d))
```

## Info

### IN-01: `fingerprint` `station_table` / `identity` are copied from the fixture, never read from the workbook

**File:** `src/kcs_core/template_map.py:360-362`, `src/kcs_core/template_map.py:420-421`

**Issue:** `Fingerprint.station_table` and `identity` are taken from `expected`, then `validate_fingerprint` checks `if not fp.station_table`. That only catches a fixture missing the key — never a template whose L4:P191 band actually differs. `identity` is never compared.

**Fix:** Read the station band live, or drop the vacuous check and document both keys as fixture metadata.

### IN-02: Wheel cannot load cell maps; first `_fixture_path` candidate is dead

**File:** `src/kcs_core/template_map.py:125-138`, `pyproject.toml:23-24`

**Issue:** First candidate is `src/kcs_core/tests/fixtures/...` (does not exist). Hatch ships only `src/kcs_core` and `src/kcs_cli`, so an installed `kcs-tool` raises `missing template fingerprint fixture` on every `load_cell_map`. Checkout-relative is documented (I4); the dead first candidate still misleads.

**Fix:** Ship `tests/fixtures/template_fingerprint_*.json` with the wheel, or fail with a named “checkout-only” error and delete the nonexistent first candidate.

### IN-03: Divergent Km-token regexes; promotion stem eats surrounding spaces

**File:** `src/kcs_core/dossier.py:866-886`, `src/kcs_core/template_map.py:47`

**Issue:** Dossier `_KM_PART` allows compact `Km` + 3–6 digits and no decimals; template_map `_KM_TOKEN` allows 5–6 digits *with* decimals. `_RANGE_SPAN` wraps the tokens in `\s*`, so `_promotion_stem` replaces including those spaces. Live chain already produced `04-1 KCS K95Km30+620-Km30+800dot 13 ok.xlsm`.

**Fix:** One shared token in `station.py`. Make `_RANGE_SPAN` capture the Km tokens only (not surrounding whitespace), or re-insert spaces in the replacement.

### IN-04: Unused `_identity_values` parameters and unused `_station_original`

**File:** `src/kcs_core/dossier.py:344-346`, `src/kcs_core/dossier.py:355-380`

**Issue:** `run_dir` and `station_count` are accepted and never used. `_station_original` is defined and never called.

**Fix:** Drop the dead parameters and the unused helper.

### IN-05: Stale host-boundary docstrings

**File:** `src/kcs_core/office.py:12`, `tests/test_office.py:9-10`

**Issue:** office.py still says “The PDF export path (export_pdf) belongs to 05-05, not here” while `export_pdf` is defined in this module. test_office.py still mentions a module-level skipif that 05-09 replaced with `_require_excel`.

**Fix:** Delete the stale sentences.

### IN-06: Atomic JSON write has no fsync; temp name is pid-only

**File:** `src/kcs_core/dossier.py:92-114`

**Issue:** Process-crash safety is real; power-loss can still leave a truncated target without `flush`/`fsync`. `.{name}.{pid}.tmp` collides if the same process writes one path concurrently (not the CLI today).

**Fix:** `flush` + `os.fsync` if the ledger must survive power loss.

### IN-07: Promoted pair records output shas but not template bytes or cell-map version

**File:** `src/kcs_core/dossier.py:963-967`, `src/kcs_core/dossier.py:1048-1057`

**Issue:** CLAUDE.md auditability wants the chosen path among required inputs. The promote token stores output sha256s and a stem derived from the template *name*; template path/sha256 and the committed map version are not in the run.

**Fix:** Record `template_path`, `template_sha256`, and a cell-map hash on `print_preview.json` / the promote token. Fits Phase 6 audit pack if not done here.

### IN-08: `export_pdf` IndexError on an empty print list; writable/derived disjointness is still undocumented

**File:** `src/kcs_core/office.py:171-174`, `src/kcs_core/dossier.py:718-720`, `src/kcs_core/template_map.py:375-447`

**Issue:** `wb.Sheets(print_sheets[0]).Activate()` raises `IndexError` (not `com_error`) if `print_sheets` is empty — unreachable from the CLI because `export_dossier_pdf` guards `order`, but the module contract promises only `OSError`/`RuntimeError`. The per-sheet merge `{**derived_expected, **writes}` still shadows a derived expectation on a `(sheet, ref)` collision; `validate_fingerprint` still does not require writable/derived disjointness. Committed maps do not collide (Lýtrinh/In HS/Muc luc vs dtich).

**Fix:** Guard empty `print_sheets` in `export_pdf`. In `validate_fingerprint`, error on any `(sheet, ref)` present in both `writable_inputs` and `derived_formulas`.

---

_Reviewed: 2026-09-04T06:04:08Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
