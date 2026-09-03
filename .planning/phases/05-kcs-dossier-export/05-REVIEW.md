---
status: review
critical: 3
warning: 6
info: 9
total: 18
---

# Phase 05 Code Review — KCS Dossier Export

Reviewed at standard depth: `src/kcs_core/dossier.py`, `src/kcs_core/template_map.py`,
`src/kcs_core/office.py`, `src/kcs_cli/main.py`, `tests/test_dossier.py`,
`tests/test_office.py`, the four fixtures, `pyproject.toml`, `uv.lock`.

Method notes (what was actually verified, not just read):

- `uv run python -m pytest tests/test_dossier.py -q` → **15 passed** (headless suite is green).
- Cross-module contracts checked against `kcs_core/run.py`, `profile.py`, `area.py`,
  `result.py`, `reconcile.py`, `station.py`, `golden.py`.
- **The real K95 sample template was inspected** (`templates/.../02 Dap nen K95/04-1 KCS K95
  Km30+620 - Km30+800 dot 13 ok.xlsm`): `Lýtrinh` N column holds numeric metres
  (N4=30620 … N14=30800, 11 filled sample rows), `In HS` B2/D2 = 30620/30800 (numbers),
  `Muc luc` D2/E2 = 30620/30800, `DATA` B2:B5 = work title / project name / scope /
  province, `PYC` O3/O4/M9 = 1/19/1 (M9 feeds the KL Tong-hop lookup key
  `"D1L"&PYC!M9&"COC"&…`), `KL` F13 = `=Q13+R13` (Tong hop VLOOKUPs), defined name
  `lytrinh1 = Lýtrinh!$A$4:$E$86`. This grounds the three Critical findings.
- Boundary discipline confirmed: `win32com` appears only in `office.py`; `office.py` does
  not import openpyxl; no builtin `round()` in any phase-05 file (`geometry.py`'s is a
  pre-existing phase-03 intersection helper); `uv.lock` matches `pyproject.toml`
  (pywin32 312, openpyxl, shapely==2.1.2, pymupdf in dev group).

The gate architecture is genuinely good: fail-closed selection, content-bound tokens,
staging-with-DIAGNOSTIC-prefix, never-overwrite promotion, and the
`SaveAs(FileFormat=57)` deviation is documented in 05-05-SUMMARY.md. The Critical
findings are all in one theme: **the committed cell map's values do not match the real
template's semantics, so the official fill cannot succeed on the real samples — and
where it could succeed, it can silently ship stale sample rows.**

---

## Critical

### C1. `mapped_projection` writes station *labels* into the template's numeric *metres* cells

- **Where:** `src/kcs_core/dossier.py:362-372` (`_fill_station_inputs` writes
  `rem_rows[i]["station"]["original"]`), fixture `tests/fixtures/template_fingerprint_k95.json:90`
  (the only `station_input` cell is `Lýtrinh!N4`).
- **Issue:** In the real template, `Lýtrinh!N` is the numeric station-metres column and the
  VLOOKUP key for both the metres pull (`Lýtrinh!C4 = VLOOKUP($A4,$L$4:$P$191,3,0)`) and the
  per-station area pull (`Lýtrinh!E4 = VLOOKUP(C4,$N$4:$O$68,2,0)`). The projection writes
  the *original label string* (e.g. `"Km30+620"`). Excel stores that as text, so `C4` becomes
  text, `E4` IFERROR-collapses to `""`, `KL!D13` (VLOOKUP col 3 of `lytrinh1`) becomes text,
  and `KL!E14 = D14-D13` / `I14 = E14*(F14+F13)/2` yield `#VALUE!`.
- **Failure scenario:** `kcs dossier --fill --k-class K95 --start Km30+620 --end Km30+800` on a
  real run: the staging clone's formula chain breaks, every mapped interval L/V derived cell
  returns an error string, `cell_diff` reports core-vs-`#VALUE!`, and `fill_dossier` raises
  `DossierError` (D-05). The official fill — the phase's DOC-01 deliverable — can never
  succeed on the real templates with the conventional `Km30+620` spelling. It only works by
  accident if the run's stations were ingested as bare numerics (`"30620"` → COM coerces to
  30620). `tests/test_office.py:89` itself writes `{"Lýtrinh": {"N4": 30620}}` — a number —
  confirming the intended value is metres, not the label.
- **Fix:** write `station.metres` (or `canonical_id`, `str(metres)`, which COM coerces to the
  number) into `station_input` cells, not `original`.

### C2. `_identity_values` writes values that contradict the real template's identity cells, and no gate can see them

- **Where:** `src/kcs_core/dossier.py:320-346` (the `lookup` dict at 326-339); fixture
  identity cells (`In HS` B2/D2/E2, `DATA` B2:B5, `Muc luc` D2/E2, `PYC` O3/O4/M9).
- **Issue (checked against the real K95 sample):**
  - `In HS!B2` and `D2` hold **30620 / 30800 (numbers)**; the projection writes the start/end
    *labels* (same label-vs-metres defect as C1).
  - `DATA!B2` is the work title `'Đắp đất nền đường K95'`, `B3` the project name, `B4` the
    scope text, `B5` the province `'Tỉnh Lạng Sơn'`; the projection writes run label /
    start label / end label / `"start - end"` there. The run label defaults to the cwd name
    (`run.py:134` → e.g. `"kcs-tool"`).
  - `PYC!M9` is `1` and is a **live formula input**: `KL!Q13 =
    VLOOKUP("D1L"&$A$11&"COC"&$A13, kthuoctt, …)` where `KL!A11 = PYC!M9`. Writing the run
    label there changes the lookup key to `"D1Lkcs-toolCOC…"`, the IFERROR collapses Q/R to 0,
    and `KL!F13` (the mapped `per_station_area`) becomes 0.
- **Failure scenario:** same as C1 — the derived diff refuses, so the fill fails closed.
  But note the fail-open edge: identity cells are `writable_inputs`, never `derived_formulas`,
  so **no cell_diff covers them**. If a user works around C1/C3 (numeric spellings +
  `--label 1`), the promoted dossier carries a cover sheet whose work title is a directory
  name and whose DATA B3/B5 are station labels in place of project name/province — with every
  gate green. The 05-04 plan said identity values come "from run.json / parse_station
  start-end", but 05-04 invented the *value semantics* without grounding them in the real
  workbook (the 05-01 fixture only pinned the *cells*).
- **Fix:** ground each identity cell against the sample (metres for `In HS` B2/D2 and
  `Muc luc` D2/E2; drop or re-source `DATA` B3/B4/B5 and `PYC` O3/O4/M9 — they are project
  constants / formula keys, not run data), and consider adding identity cells to the
  post-recalc diff (read-back comparison) so wrong-text cover sheets can't slip through.

### C3. The committed map under-covers the station band: stations beyond the first are never written and never diffed — stale sample rows survive into a promoted dossier

- **Where:** `src/kcs_core/dossier.py:362-372` and `402-432` (row-indexed by *mapped* cells
  only), `tests/fixtures/template_fingerprint_k95.json:90-105` (exactly one `station_input`
  cell `N4`, one `per_station_area` cell `KL!F13`, one `interval_length` `E14`), while
  `capacity_rows` is 82 (`:110`) and the real template has 11 filled sample stations
  (`Lýtrinh` N5..N14 = 30640..30800 with sample areas in O, matching `KL` and `dtich` rows).
- **Issue:** `_fill_station_inputs` fills rem_rows[0] into N4 and stops — there are no more
  mapped cells. `_derived_expected` likewise only expects values for the mapped refs.
  D-04's stale-row rule clears *mapped cells beyond the data*, but nothing handles
  *data beyond the mapped cells*: for any run with >1 station, stations 2..N are neither
  written into the clone nor expected by `cell_diff`. The template's own sample rows (from the
  dot-13 dossier) remain in `Lýtrinh`, `KL`, and `dtich`.
- **Failure scenario:** a new project reuses this template family (same structure, different
  sample numbers). The fill writes station 1, `cell_diff` verifies exactly one station
  area / one interval L/V / one total, everything "clean", the user approves the manifest and
  PDF — and the promoted official XLSM/PDF carries **10 stale sample stations** that no gate
  ever looked at. This is the fail-open direction of the phase: for the golden sample
  (exact-range template whose sample rows happen to equal the recomputed values) it is
  invisible; for any other run it ships wrong quantities. The 05-01 SUMMARY records the small
  derived set as a "Wave 0 seed" with the full address list "deferred to 05-03"; 05-03 never
  expanded it, and nothing in code, fixtures, or error messages surfaces the under-coverage
  ("N stations present, 1 verified").
- **Fix (one of):** expand the committed map to the full station band (writable N/O rows +
  per-station derived refs), or add an explicit guard that refuses the fill when
  `len(rem_rows) > len(mapped station_input cells)` / `len(intervals) > len(mapped
  interval refs)` with a message naming the shortfall. A capacity check that compares data
  rows against *mapped* cells (not against the 82-row formula band) is the minimal fix.

---

## Warning

### W1. `checking_blocked`'s status vocabulary doesn't match `area.py` — "not approved" is dead, "unavailable" slips through

- **Where:** `src/kcs_core/dossier.py:59` (`UNRESOLVED_SECTION_STATUSES = {"excluded", "not approved"}`),
  `:105-111` (the kind-status scan); `src/kcs_core/area.py:202/216/221/311` — area kinds are
  only ever `"approved"`, `"unavailable"`, or `"excluded"`.
- **Issue:** `"not approved"` never occurs in `areas.json`, so half the gate is dead. The
  actual unresolved state, `"unavailable"` (area could not be computed —
  `area.py:221`), is *not* blocked: such a run passes `checking_blocked`, and only the
  indirect `assert_writable` summary-token check might catch it.
- **Failure scenario:** a run where one section kind is `unavailable` (unconfirmed /
  incomplete geometry but with a confirmed summary for other reasons) proceeds to an official
  XLSM fill even though a quantity the dossier reports could not be computed. The D-17 gate
  the phase claims ("excluded/not-approved block") is inoperative in its not-approved half.
- **Fix:** block on `"unavailable"` (and keep `"excluded"` per D-17); drop the dead token.

### W2. COM errors are not converted to the documented `OSError`/`RuntimeError` — raw `com_error` tracebacks escape the CLI

- **Where:** `src/kcs_core/office.py:10-12` (docstring: "OSError / RuntimeError are raised on
  COM failure") with no such conversion anywhere in the module; `src/kcs_cli/main.py:453-459`
  (`_cmd_dossier` catches only `DossierError`, `TemplateMapError`, `OSError`, `RuntimeError`).
- **Issue:** pywin32 raises `pywintypes.com_error` (a plain `Exception` subclass) for every
  realistic COM failure — workbook locked by another Excel instance, a print-set sheet name
  missing from the clone, Protected View, Excel not installed. None of office.py's three
  entry points wrap it, and the CLI handler can't catch it. Same for `JSONDecodeError`
  (a `ValueError`) from a truncated `dossier_approvals.json` (`dossier.py:630/643`) and
  `KeyError` from a hand-edited manifest (`dossier.py:752` `manifest["order"]`).
- **Failure scenario:** `kcs dossier --pdf` while the staging XLSM is open in Excel → the
  user gets a raw `com_error` traceback instead of a domain error, and the 05-04 plan's
  documented contract ("COM failures raise OSError or RuntimeError") is violated.
- **Fix (root cause, one place):** in `office.py`, wrap each COM body in
  `except pywintypes.com_error as e: raise RuntimeError(str(e)) from e`. Optionally add
  `ValueError`/`KeyError` to the CLI dossier handler.

### W3. The PDF page-count gate compares two independently fragile counts

- **Where:** `src/kcs_core/office.py:95` (`page_count = HPageBreaks.Count + 1` — ignores
  `VPageBreaks` and `FitToPagesWide` scaling; automatic break counts depend on the host's
  active printer driver), `src/kcs_core/dossier.py:656-664` (`_pdf_page_count` byte-scans
  `b"/Type /Page"` — returns 0 for object-stream-compressed PDFs (PDF 1.5+) and for
  `/Type/Page` spellings without the space), compared for exact equality at
  `dossier.py:755-763`.
- **Failure scenario:** on this host the two agreed (05-05-SUMMARY: 6 sheets → 8 pages), so
  the mechanism works today. But a different default printer between the `inspect_print_layout`
  process and the `export_pdf` process, or a wider print area that splits vertically
  (`NT` is `A1:S$51`, `KT` is `F1:$P$332` — plausibly multi-page-wide), or a newer Excel that
  compresses PDF objects, makes `count != expected` → `export_dossier_pdf` refuses with
  "fix print areas and re-approve the manifest", which names the wrong cause and dead-ends
  the export.
- **Fix:** count vertical breaks too (`(HPageBreaks.Count+1) * (VPageBreaks.Count+1)` when a
  print area is set), or better, drop the manifest-side estimate and validate only
  `count >= 1` plus `count == sum(page_count)` tolerance, or read the emitted page count from
  the PDF's `/Count` in the page-tree root instead of raw byte scanning.

### W4. `promote_pair` has the weakest gate in the chain: no `assert_dossier_writable`, and the accepted XLSM is never content-bound

- **Where:** `src/kcs_core/dossier.py:783-820`; the pdf token binds only
  `{order, page_count, pdf_sha256}` (`:806-812`); `shutil.copy2(staged_xlsm, xlsm_path)`
  at `:818`.
- **Issue:** `fill_dossier` and `export_dossier_pdf` both re-run `assert_dossier_writable`,
  but the promotion — the moment the *official* dossier is created — does not. Worse, the
  staged XLSM's sha256 is never recorded anywhere: if the staging copy is edited after the
  clean `cell_diff.json` (it sits under `run_dir/dossier/staging/` and nothing prevents the
  user from opening it in Excel and saving), `export_pdf` re-exports from the tampered file,
  the PDF's hash is what gets approved, and `promote_pair` then byte-copies the tampered XLSM
  into the accepted pair with zero re-verification. The phase's own bar is "số cuối không
  được là hộp đen" (no black-box numbers); the accepted .xlsm currently is one. The stem's
  start/end also come from fresh `--approve-pdf` CLI args rather than being bound to the fill.
- **Failure scenario:** run `--fill` (clean diff) → user "fixes" a cell in
  `staging/DIAGNOSTIC.xlsm` → `--pdf`, `--approve-pdf` → the promoted pair contains an
  unverified XLSM alongside a verified PDF, and nothing in the audit trail records the
  divergence.
- **Fix:** record `staged_xlsm` sha256 in `print_preview.json` at export time and verify it
  in `promote_pair` (the PDF token already carries `pdf_sha256`; add the xlsm side), and call
  `assert_dossier_writable` (or at least `verify_sources == "active"`) before promotion.

### W5. `capacity_lifts` is never measured (dead variable) and the gate then blocks every lift-bearing run; `--select` and `--fill` count lifts differently

- **Where:** `src/kcs_core/template_map.py:218-236` — `lifts = 0` at `:224` is never
  incremented; the docstring claims "distinct lift rows". `:428-432`
  (`_fingerprint_gate`: `lift_count > fp.capacity_lifts` raises). Also
  `src/kcs_cli/main.py:296-311` (`_dossier_counts` counts **all** preview components
  regardless of k_class) vs `src/kcs_core/dossier.py:524` (`fill_dossier` counts only
  matching-k_class components).
- **Issue:** live `capacity_lifts` is structurally always 0 (the committed fixtures also say
  0; 05-01-SUMMARY calls the template band "station-grain only"). Therefore any run whose
  `previews/*.json` contain a matching-k_class component — i.e. every real K95/K98 lift run,
  which is the project's core value — fails template selection with
  "requested lift_count N exceeds capacity_lifts 0". If lifts are genuinely not a template
  input, the gate should not demand capacity for them; if they are, `_station_capacity`
  must actually measure them and the map needs `lift_input` cells (the role exists at
  `dossier.py:390-399` and in `test_clear_stale_mapped_inputs`, but no committed fixture
  maps any).
- **Failure scenario:** phase-4 previews exist in the run (normal flow) →
  `kcs dossier --fill` raises before COM for every lift-bearing run; `--select` can even
  disagree with `--fill` because `--select` counts other-k_class components too.
- **Fix:** either measure lifts in `_station_capacity` (and commit fixtures with real cells),
  or exclude `lift_count` from the gate for station-grain templates; make
  `_dossier_counts` filter by `--k-class` like `lift_components` does.

### W6. Lift areas are written into Excel as Decimal *strings* — locale-dependent COM coercion

- **Where:** `src/kcs_core/dossier.py:397` (`value = lift_comps[i].get("area")` — the raw
  JSON Decimal-string, e.g. `"12.50"`) → `office.py:57` `rng.Value = value`.
- **Issue:** `Range.Value = "12.50"` makes Excel parse the string with the host locale. On a
  Vietnamese-locale Excel (`.` is the *thousands* separator, `,` the decimal), `"12.50"` can
  land as 1250 or as text; text-stored numbers are ignored by SUM-family formulas. The
  checking path already has the sanctioned conversion (`_num`, `dossier.py:77-85` —
  "float(str(d)) is the plan-sanctioned form") but the official-fill path doesn't use it.
  `test_office.py:89` writes an int, so the live test never exercises a string number.
- **Failure scenario:** on a VN-locale host, a lift area 12.50 is stored as 1250 → the
  derived totals shift → the diff either refuses (fail-closed, wrong diagnosis) or, if the
  cell feeds nothing mapped, silently corrupts an unverified cell.
- **Fix:** convert lift areas (any numeric writable) through `_num()` before the COM
  boundary; keep labels as strings.

---

## Info

### I1. `write_checking` ignores `k_class`/`start`/`end` while the CLI requires them

- **Where:** `src/kcs_core/dossier.py:124-171` (parameters never used in the body);
  `src/kcs_cli/main.py:394-409` (`--checking` demands `--start/--end/--k-class`).
- A user passing `--checking --start Km30+087 --end Km30+200` gets the *entire*
  `remaining.json` dump, unfiltered, with nothing signaling the range was ignored. Either
  filter or stop requiring the flags.

### I2. `export_dossier_pdf(..., reviewer="human")` parameter is dead

- **Where:** `src/kcs_core/dossier.py:717` — never read; no token is written by export.
  Remove it or use it in a log/audit line to avoid implying an approval happens here.

### I3. `classify_template`'s ASCII substring exclusions are brittle and diacritic-blind

- **Where:** `src/kcs_core/template_map.py:148-159` — K95 excluded when the folder name
  contains `"le"`, `"thay"`, or `"Dao"`.
- The committed tree is ASCII-folded ("Dao nen", "thay dat", "Dap le") so it works today,
  but: any K95/K98 folder whose name merely *contains* "le" (e.g. "Dap nen K95 final")
  silently unclassifies; a diacritic folder ("Dap lề K98") evades `"le"` and misclassifies
  as K98 (lề is explicitly out of scope, T-05-02). Prefer word-boundary/diacritic-folded
  matching, or document the ASCII-only contract.

### I4. Runtime fixtures/templates live outside the installed package

- **Where:** `src/kcs_core/template_map.py:121-134` (`_fixture_path` falls back to
  `Path(__file__).parents[2]/tests/fixtures`), `src/kcs_core/dossier.py:516-517`
  (templates default `parents[2]/templates`), `pyproject.toml:23-24` (wheel packages only
  `src/`).
- The `kcs` console script from a wheel install raises "missing template fingerprint
  fixture" / finds no templates. Fine for a checkout-run local tool; worth a note in the
  README or packaging the fixtures as package data.

### I5. Double workbook load per fingerprint; zero-exact selection gates every same-class template

- **Where:** `src/kcs_core/template_map.py:264` and `:270` (`fingerprint` opens the workbook,
  then `print_set_from_macro` opens it again), `:485-495` (on zero exact matches the gate
  runs over every same-class candidate).
- With 52 `.xlsm` files in the real tree (multi-MB each), a range miss costs dozens of full
  openpyxl loads (twice each). Pass the already-open `wb` into the print-set reader and/or
  pre-classify before gating. Also `fill_dossier` runs the full fingerprint *before*
  `assert_dossier_writable` (`dossier.py:530-538`), so a locked/blocked run still pays it and
  leaves an empty `dossier/staging/` dir behind.

### I6. `_excel_available()` spawns a real Excel instance at test collection time

- **Where:** `tests/test_office.py:43-59` — the module-level `pytestmark` evaluates the
  skipif by launching and quitting Excel, on every pytest run of the suite (even when
  collecting unrelated tests). Consider caching behind an env var or a session fixture.

### I7. `kcs dossier --select` crashes with `TypeError` when no templates root exists

- **Where:** `src/kcs_cli/main.py:290-293` (`_repo_templates_root()` returns `None`) →
  `main.py:419` passes it to `select_template` → `template_map.py:458` `Path(None)` raises
  `TypeError`, uncaught by the dossier handler. Guard with a clean domain error.

### I8. `_remaining_intervals`/`_fill_aea` silently fall back to an arbitrary first series

- **Where:** `src/kcs_core/dossier.py:206-210` and `:349-359` — when the
  `"remaining_after_current"` alias is missing, `next(iter(intervals))` projects whatever
  series happens to be first into both the checking "Khoảng AEA" sheet and the official
  derived expectations. Reconcile always writes the alias today, so it is latent, but a
  refusal (or at least a marker) would be fail-closed where this is fail-open.

### I9. Ledger writes are read-modify-write with no atomicity

- **Where:** `src/kcs_core/dossier.py:621-635` (`write_dossier_approvals`) and the other
  `write_text` JSON dumps (`:477-496`, `:566-573`, `:766-768`). A crash mid-write truncates
  the audit ledger (and `_last_dossier_token` then raises `JSONDecodeError`, see W2). This
  mirrors `result.py` conventions, so it's consistent — but the approvals ledger is the one
  file whose integrity the gates depend on; a temp-file rename would make it crash-safe.

---

## Verified strengths (for the record)

- Fail-closed selection (`select_template`), never-overwrite staging/promotion
  (`_unique_staging`, `_unique_stem_paths`), content-bound tokens (`manifest_token`,
  `pdf_token` re-validated at each guarded action), and the D-04 stale-row clearing are all
  implemented and tested (`test_pdf_gates`, `test_clear_stale_mapped_inputs`).
- `Decimal` + `GoldenProfile.round_report` is the only quantization path; no builtin
  `round()` in phase files; `cell_diff`'s None-handling and post-round adjacency are tested.
- Host/core split holds: `win32com` only in `office.py`, `office.py` never imports openpyxl,
  openpyxl only *creates* a brand-new `.xlsx` (never saves a template clone);
  `UpdateLinks=0` on every open; `Quit()` in `finally` everywhere.
- The `SaveAs(FileFormat=57)` deviation is real (ExportAsFixedFormat broken on this host),
  documented in 05-05-SUMMARY.md, and the tab reorder + hide/restore logic in
  `export_pdf` is correct for emitting pages in macro order.
- `assert_dossier_writable`'s output-path guard (recorded source, run-dir escape, `.xlsm`
  suffix) matches T-05-01/T-05-03 and is tested.

## Recommended fix order

1. **C1 + C2** (value semantics vs the real template) — one fixture/`_identity_values`
   revision grounded in the sample workbook; blocks every real fill today.
2. **C3** (mapped-cells-vs-data guard) — smallest fail-closed fix is the shortfall refusal.
3. **W5** (lift gate contradiction) — decide station-grain vs lift-mapped; unblocks real runs.
4. **W1** (blocked vocabulary), **W2** (com_error wrapping), **W4** (promotion binding).
5. W3, W6 and the Info items as touch-ups.