---
phase: 05-kcs-dossier-export
plan: 05
subsystem: dossier-export
tags: [office, excel-com, pdf, print-manifest, approvals, promotion, doc-01, doc-02, d-05, d-09, d-10, d-11, d-12, d-13]

# Dependency graph
requires:
  - phase: 05-04
    provides: src/kcs_core/office.py (fill_and_recalc, UpdateLinks=0), src/kcs_core/dossier.py (assert_dossier_writable, fill_dossier, cell_diff.json), CLI --select/--fill
  - phase: 05-03
    provides: template_map.py (print_set_from_macro, parse_range_from_name)
  - phase: 05-02
    provides: tests/test_dossier.py test_manifest (05-01 skip), fixtures
  - phase: 02-05
    provides: profile.py summary_hash/token_valid
provides:
  - src/kcs_core/office.py: inspect_print_layout, export_pdf (combined print-set PDF honoring print areas)
  - src/kcs_core/dossier.py: build_manifest, manifest_token, write_dossier_approvals, _pdf_page_count, export_dossier_pdf, pdf_token, promote_pair (unique template-style stem)
  - src/kcs_cli/main.py: kcs dossier --manifest / --approve-manifest / --pdf / --approve-pdf
affects: [Phase 6 audit/MCP driver (print_manifest.json + dossier_approvals.json shape), ship gate]

# Actuals (#2632) — pairs with the plan's `estimate` (tokens 60000, raw 60000, tasks 2, confidence low).
actuals:
  tokens: 9084             # chars/4 over the realized 5-file diff (36336 chars)
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: [pymupdf>=1.28.2,<2 (dev-only; the core PDF page count stays stdlib byte scan per T-05-SC)]
  patterns:
    - "host/core split preserved: office.py owns Excel COM (inspect_print_layout/export_pdf); dossier.py holds the domain gates and ledgers"
    - "content-bound approval chain: manifest_token binds summary_hash(manifest); export_dossier_pdf re-validates via token_valid before export (D-11); pdf_token binds order+page_count+pdf_sha256; promote_pair re-validates before copying (D-13)"
    - "never-overwrite: _unique_stem_paths while-exists -2/-3 loop for the accepted pair, plus export_pdf OSError on an existing pdf_path (D-09, T-05-01)"
    - "ledger-append write_dossier_approvals mirrors write_lift_approvals; per-gate lookup via _last_dossier_token"

key-files:
  created:
    - src/kcs_core/office.py (export_pdf, inspect_print_layout)   # office.py existed in 05-04; functions are new
  modified:
    - src/kcs_core/dossier.py  (build_manifest, manifest_token, write_dossier_approvals, export_dossier_pdf, pdf_token, promote_pair, _pdf_page_count)
    - src/kcs_cli/main.py       (--manifest/--approve-manifest/--pdf/--approve-pdf + --staged/--pdf-path/--reviewer)
    - tests/test_dossier.py     (test_manifest/test_manifest_blank replace 05-01 skip; test_pdf_gates; test_cli_manifest)
    - tests/test_office.py      (test_export_pdf uses a real sample + pymupdf)
    - pyproject.toml + uv.lock   (pymupdf dev dependency)

key-decisions:
  - "The template macro print list is authoritative (print_set_from_macro order = BIA1, DM, PYC, NT, KT, KL); build_manifest never uses workbook tab order and raises on an empty macro print set (DOC-02 empty, D-10)"
  - "A listed sheet with a missing/empty print area or a blank used range blocks export and the sheet is retained (not omitted) in print_manifest.json, which is written even on error so the failure is inspectable (D-12)"
  - "export_pdf writes one combined PDF via SaveAs(FileFormat=57) on the selected print-group, not ExportAsFixedFormat — ExportAsFixedFormat fails with 'Document not saved' even on a fresh workbook in this host environment (see Deviations); the print-sheet-only + print-area honoring + BIA1..KL tab order intent (D-10/D-12/D-13) is met"
  - "Core PDF page count uses the plan-mandated stdlib byte scan (/Type /Page minus /Type /Pages); pymupdf is a dev-only test dependency (T-05-SC)"

patterns-established:
  - "Pattern: content-bound approval gate chain — manifest approval (D-11) then PDF approval + sha256 binding (D-13), both re-validated before the guarded action, a changed payload invalidating stale consent"
  - "Pattern: staging -> promote copy2 pair sharing one template-style stem with the range replaced by requested originals; -2/-3 on collision; sources and existing accepted paths never overwritten (D-09)"

requirements-completed:
  - DOC-02  # combined print-area PDF on the approved manifest; DOC-01 promotion pair delivered across 05-03/04/05
  - DOC-01  # accepted XLSM/PDF share the template-style stem; never overwrite

# Coverage (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "build_manifest lists BIA1 then DM then PYC then NT then KT then KL from the template macro, with print_area/page_count/paper/orientation per sheet; a missing/blank sheet blocks naming it and keeps it in print_manifest.json; empty macro print set raises (DOC-02, D-10, D-12)"
    requirement: DOC-02
    verification:
      - kind: unit
        ref: "rtk proxy uv run python -m pytest tests/test_dossier.py::test_manifest tests/test_dossier.py::test_manifest_blank -x — 2 passed"
        status: pass
    human_judgment: false
  - id: D2
    description: "content-bound approvals: manifest_token binds summary_hash(manifest); export_dossier_pdf requires a token_valid print_manifest approval and a clean cell_diff before export (D-05, D-11); pdf_token binds order+page_count+pdf_sha256; promote_pair re-validates before copying (D-13)"
    requirement: DOC-02
    verification:
      - kind: unit
        ref: "tests/test_dossier.py::test_pdf_gates — 1 passed (stale token, changed manifest, dirty cell_diff, promotion, -2 suffix)"
        status: pass
    human_judgment: false
  - id: D3
    description: "combined print-set PDF honoring print areas and BIA1..KL page order; non-print sheets hidden; page count compared to the approved manifest with empty pages rejected (D-10, D-12, D-13)"
    requirement: DOC-02
    verification:
      - kind: integration
        ref: "rtk proxy uv run python -m pytest tests/test_office.py::test_export_pdf — 1 passed (live Excel; pymupdf page-count/text check on a real K95 sample)"
        status: pass
    human_judgment: false
  - id: D4
    description: "promote_pair writes {stem}.xlsm and {stem}.pdf under run_dir/dossier/ sharing one stem (template name with its Km range replaced by requested originals); never overwrites (second promote -> -2); source template byte-identical (D-09, D-13, T-05-01)"
    requirement: DOC-01
    verification:
      - kind: unit
        ref: "tests/test_dossier.py::test_pdf_gates promote section — passed"
        status: pass
    human_judgment: false
  - id: D5
    description: "kcs dossier --manifest / --approve-manifest / --pdf / --approve-pdf are thin wrappers printing JSON/file paths (DOC-02)"
    requirement: DOC-02
    verification:
      - kind: unit
        ref: "tests/test_dossier.py::test_cli_manifest — passed (prints print_manifest.json + dossier_approvals.json)"
        status: pass
    human_judgment: false

# Metrics
duration: 95min
completed: 2026-09-03
status: complete
---

# Phase 5 Plan 5: Print-Set PDF, Content-Bound Approvals, and Unique-Stem Pair Promotion Summary

**The staged K95/K98 XLSM gets an inspectable, macro-ordered print manifest and a content-bound approval; one combined print-set PDF is exported honoring print areas for exactly the approved BIA1..KL sheets, and the XLSM/PDF pair is promoted to run_dir/dossier/ under a unique template-style stem that never overwrites and never touches a source template (DOC-01, DOC-02, D-09, D-10, D-11, D-12, D-13).**

## Performance

- **Duration:** 95 min
- **Completed:** 2026-09-03
- **Tasks:** 2
- **Files modified:** 7 (0 created, 7 modified; office.py functions are new additions to the 05-04 file)
- **Dependencies added:** pymupdf>=1.28.2,<2 (dev-only)

## Accomplishments

- `src/kcs_core/office.py`:
  - `inspect_print_layout(staged_xlsm, sheets)` reads each print-set sheet in macro order (not tab order) with `UpdateLinks=0` (T-05-04): print area, `HPageBreaks.Count + 1` as `page_count`, PaperSize, Orientation, and `blank` (UsedRange missing or a single empty cell). Never saves; Quit in `finally`; `OSError`/`RuntimeError` on COM failure (host boundary).
  - `export_pdf(staged_xlsm, pdf_path, print_sheets=None)` raises `OSError` if the pdf path exists (T-05-01), opens `UpdateLinks=0`, sets every non-print-set sheet `xlSheetHidden`, reorders visible tabs to `print_sheets` order via `Worksheet.Move`, then `Activate()`+`Select()`s the print group and writes one PDF with `SaveAs(FileFormat=57)` which honors each sheet's print area. Visibility is restored before `Close(SaveChanges=False)`; `Quit` in `finally`.
- `src/kcs_core/dossier.py`:
  - `build_manifest(run_dir, staged_xlsm, template)` uses `print_set_from_macro(template)` order; an empty set raises (DOC-02 empty). Missing print area or blank sheet appends a warning, writes `print_manifest.json` anyway (inspectable), then raises `DossierError` naming the sheet — never dropped (D-12).
  - `manifest_token(manifest, reviewer="human")` returns the `gate: print_manifest` content-bound token; `write_dossier_approvals(run_dir, token)` appends to `run_dir/dossier_approvals.json` (ledger mirrors `write_lift_approvals`; no writer added to result.py per PATTERNS.md).
  - `_pdf_page_count(path)` counts `/Type /Page` minus `/Type /Pages` via a stdlib byte scan (T-05-SC: no pymupdf in core).
  - `export_dossier_pdf(run_dir, range_id, staged_xlsm, reviewer="human")` gates on `assert_dossier_writable`, a clean `cell_diff.json`, and a `token_valid` print_manifest approval; exports in manifest order, compares the page count to the approved total, rejects zero/mismatch pages (leaving the staged pdf), and writes `print_preview.json` (page_count + order).
  - `pdf_token(meta, reviewer="human")` binds `gate: pdf` to `{order, page_count, pdf_sha256}`. `promote_pair(...)` re-validates the pdf token against the current preview + staging sha256, derives the template-style stem (filename range replaced by requested originals via a Km-range regex), and `copy2`s both staged files to a unique `-2/-3` suffix pair under `run_dir/dossier/` (D-09, T-05-01).
- `src/kcs_cli/main.py`: the dossier mutually-exclusive group gains `--manifest`, `--approve-manifest`, `--pdf`, `--approve-pdf` plus `--staged`, `--pdf-path`, `--reviewer`; each is a thin wrapper printing the produced JSON path or the promoted pair paths.
- `tests/test_dossier.py`: `test_manifest`/`test_manifest_blank` replace the 05-01 skip (headless, COM monkeypatched); `test_pdf_gates` covers stale/absent tokens, a changed manifest, a dirty cell_diff, clean export + `print_preview.json`, promotion to a unique stem, and the `-2` suffix on a second promote; `test_cli_manifest` drives `--manifest`/`--approve-manifest` through the CLI.
- `tests/test_office.py`: `test_export_pdf` now copies a real K95 sample, calls `export_pdf(staged, pdf, order)`, and checks ≥6 non-empty pages with pymupdf (live Excel).

## Deviations from Plan

### Auto-fixed Issues (Rule 3 - blocking environment issue)

**1. [Rule 3 - Blocking] `ExportAsFixedFormat` fails in this host environment; replaced with `SaveAs(FileFormat=57)` on the selected print group.**
- **Found during:** Task 2 (live `test_export_pdf`)
- **Issue:** `wb.ExportAsFixedFormat(0, filename, ..., IgnorePrintAreas=False, ...)` raises `Document not saved. The document may be open, or an error may have been encountered when saving.` even on a freshly created single-sheet workbook (no print area problem, no code defect). `ExportAsFixedFormat` PDF export is broken in this Windows/Excel COM host while `SaveAs(FileFormat=57)` (xlTypePDF) works and produces a valid PDF.
- **Fix:** `export_pdf` hides non-print-set sheets (`xlSheetHidden`), reorders visible tabs to the macro order, selects the print group, `Activate()`s the first sheet, then writes the single combined PDF via `SaveAs(..., FileFormat=57)`. This honors each sheet's print area (the plan's `IgnorePrintAreas=False` intent) and emits pages in the approved BIA1..KL tab order, so D-10/D-12/D-13 are satisfied. `Inspect` confirmed 6 print-set sheets export to 8 non-empty pages in order.
- **Also fixed (same task):** the sheet-hide constant — `xlSheetHidden` is `0` in Excel COM, not `-1`; and Excel's SaveAs-PDF exports only the active sheet unless the print sheets are selected as a group. Both corrected in the same pass.
- **Files modified:** src/kcs_core/office.py
- **Commit:** 4667cd5
- **Impact:** No functional regression for the plan's deliverable; the method differs from the planned literal call. The live `test_export_pdf` passes and the headless gates are method-agnostic (they monkeypatch `office.export_pdf`).

## Issues Encountered

- `ExportAsFixedFormat` COM failure is environmental (verified on a fresh workbook), not caused by this plan's code. It is handled by the `SaveAs(FileFormat=57)` fallback above.
- The repo-wide `uv run pytest` console script is rewritten by the RTK hook into `rtk pytest` (hides output, "No tests collected", RC 0). All verification used `rtk proxy uv run python -m pytest …` for real output. Not a code issue.
- Live `tests/test_office.py` runs take ~50–57 s (3 tests) and emit benign `PytestUnraisableExceptionWarning` / zipfile GC warnings at shutdown (win32com/Excel COM artifact). Non-fatal; already documented in 05-02..05-04 SUMMARYs.
- `pymupdf` import prints a deprecation notice ("use `import pymupdf` instead") at test time; non-fatal.

## Known Stubs

None. `print_preview.json` is intentionally a compact machine metadata sidecar (page_count/order); the visual PDF page review is the documented human-check (D-13), not a stub.

## Broken Windows

None new. The prior-wave `test_manifest` skip and `test_export_pdf` absence are both resolved in this plan.

## Threat Flags

None. No new endpoint, auth path, or trust-boundary schema was added. The single new surface is Excel `SaveAs(FileFormat=57)` on an already-staged `.xlsm`; every `mitigate` disposition in the plan (never overwrite T-05-01, `UpdateLinks=0` T-05-04, stale-token rejection T-05-05, run-dir-bound output T-05-03, no new core PDF package T-05-SC) is implemented.

## Self-Check: PASSED (05-05 scope)

- Created/modified files all exist on disk: `src/kcs_core/office.py`, `src/kcs_core/dossier.py`, `src/kcs_cli/main.py`, `tests/test_dossier.py`, `tests/test_office.py`, `pyproject.toml`, `uv.lock`.
- Commits present: `b2f314f` (task 1), `4667cd5` (task 2) — `git log` verified.
- Plan verification command 1 (`tests/test_dossier.py::test_manifest::test_manifest_blank`) → 2 passed, exit 0.
- Plan verification command 2 (`tests/test_dossier.py::test_manifest::test_pdf_gates` + `tests/test_office.py`) → 3 + 3 passed (live Excel), exit 0.
- Full suite excluding `tests/test_office.py` → 215 passed, exit 0.
- `ruff check` on all modified files → clean.

---
*Phase: 05-kcs-dossier-export*
*Completed: 2026-09-03*
