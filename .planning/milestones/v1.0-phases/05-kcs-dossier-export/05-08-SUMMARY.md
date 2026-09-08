---
phase: 05-kcs-dossier-export
plan: 08
subsystem: dossier-export
tags: [com-error, pywintypes, sha256, fail-closed, promotion, pdf-export]

# Dependency graph
requires:
  - phase: 05-kcs-dossier-export
    provides: "export_dossier_pdf, promote_pair, print_preview.json, assert_dossier_writable, office COM entry points"
provides:
  - "com_error wrapped into one named RuntimeError at all three office COM entry points (gap 7)"
  - "export_dossier_pdf refuses a missing cell_diff.json and a manifest without a non-empty order (gaps 6, DOC-02 ordering edge)"
  - "print_preview.json carries staged_xlsm_sha256; promote_pair re-verifies it and binds the write gate before any copy (gap 8)"
affects: [05-kcs-dossier-export, verify-work, ship]

# Actuals (#2632) — pairs with the plan's `estimate` (40000 tokens, low confidence).
# Same estimateTokens scale (chars/4 over the realized diff), never a harness token count.
actuals:
  tokens: 4600
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: [pywintypes (already a pywin32 dependency, now imported at module top)]
  patterns:
    - "COM boundary: wrap pywintypes.com_error into a named RuntimeError at each entry point so the CLI's (OSError, RuntimeError) arm prints cleanly"
    - "Promotion gate: record staged_xlsm_sha256 at export, re-verify at promote, and bind assert_dossier_writable to the promoted destination before any copy"

key-files:
  created: []
  modified:
    - src/kcs_core/office.py
    - src/kcs_core/dossier.py
    - src/kcs_cli/main.py
    - tests/test_dossier.py

key-decisions:
  - "promote_pair binds assert_dossier_writable to the promoted destination (xlsm_out), not the staged path, so the write gate licenses the actual output"
  - "A missing cell_diff.json is a refusal, never a clean diff (no `or {}` default remains on that load)"
  - "A manifest without a non-empty order key refuses rather than exporting an arbitrary page sequence"

patterns-established:
  - "Fail-closed evidence: absent run artifacts (cell_diff.json, print_preview.json, staged_xlsm_sha256) are refusal conditions, never defaults"
  - "Promotion re-verification: staged bytes are sha256-checked against the export-time record before any copy"

requirements-completed: [DOC-01, DOC-02]

coverage:
  - id: D1
    description: "Fail-closed PDF export — com_error wrapped into named RuntimeError, missing cell_diff.json refusal, manifest order guard, staged_xlsm_sha256 recorded in print_preview.json"
    requirement: DOC-02
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_com_error_wrapped"
        status: pass
      - kind: unit
        ref: "tests/test_dossier.py#test_pdf_export_requires_cell_diff"
        status: pass
      - kind: unit
        ref: "tests/test_dossier.py#test_pdf_export_requires_order"
        status: pass
    human_judgment: false
  - id: D2
    description: "Hardened promotion — staged-sha re-verification, write-gate binding, empty-PDF refusal, promoted pair byte-identical to staged pair"
    requirement: DOC-02
    verification:
      - kind: unit
        ref: "tests/test_dossier.py#test_pdf_gates"
        status: pass
    human_judgment: false

# Metrics
duration: 35min
completed: 2026-09-03
status: complete
---

# Phase 5 Plan 8: Fail-Closed PDF Export and Pair Promotion Summary

**com_error wrapped into one named RuntimeError at all three Excel COM entry points; a missing cell_diff.json and a manifest without order refuse PDF export; promote_pair re-verifies the staged XLSM sha256 and binds the write gate before any copy**

## Performance

- **Duration:** 35 min
- **Started:** 2026-09-03T17:52:00Z
- **Completed:** 2026-09-03T18:27:18Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- **Gap 7 (review W2):** `office.py` now imports `pywintypes` and wraps the COM body of `fill_and_recalc`, `inspect_print_layout`, and `export_pdf` so a `pywintypes.com_error` surfaces as one named `RuntimeError` (e.g. "Excel COM failure during fill_and_recalc: ...") — never the raw com_error type escaping the CLI's except arms.
- **Gap 6:** `export_dossier_pdf` refuses when `dossier/cell_diff.json` is absent, naming the file and directing to `kcs dossier --fill` — a missing diff is never read as a clean diff (the `or {}` default is gone).
- **DOC-02 ordering edge:** a manifest missing the `order` key, or carrying an empty order list, refuses with a `DossierError` naming the manifest — never a `KeyError`, never an arbitrary-sequence export.
- **Gap 8 (review W4):** `export_dossier_pdf` records `staged_xlsm_sha256` into `print_preview.json`; `promote_pair` re-verifies the staged XLSM against it (refusing on tamper), refuses a missing/empty staged PDF, calls `assert_dossier_writable(run_dir, range_id, output_path=...)` bound to the promoted destination before any copy, and records both promoted shas in the approval ledger. The promoted pair is byte-identical to the staged pair on the happy path.
- **CLI:** `--pdf` stops passing the dead reviewer argument; `--approve-pdf` threads `range_id` into `promote_pair`; the except ladder now also covers `ValueError` and `KeyError` so malformed run artifacts print instead of tracebacking.

## Task Commits

Each task was committed atomically:

1. **Task 1: Fail-closed PDF export (com_error wrap, missing-diff refusal, order guard)** - `7f522ce` (feat)
2. **Task 2: Hardened promotion (staged-sha re-verification and write-gate binding)** - `42dcdcc` (feat)

**Plan metadata:** (final docs commit handled by orchestrator)

## Files Created/Modified

- `src/kcs_core/office.py` - imports `pywintypes`; wraps all three COM entry points so `com_error` becomes a named `RuntimeError`
- `src/kcs_core/dossier.py` - `export_dossier_pdf` refuses missing cell_diff.json and missing/empty order, records `staged_xlsm_sha256`; drops the dead reviewer param; `promote_pair` gains `range_id`, re-verifies staged sha, binds the write gate, refuses empty PDF, records promoted shas
- `src/kcs_cli/main.py` - `--pdf` drops the reviewer arg; `--approve-pdf` passes `range_id`; except ladder covers `ValueError`/`KeyError`
- `tests/test_dossier.py` - adds `test_com_error_wrapped`, `test_pdf_export_requires_cell_diff`, `test_pdf_export_requires_order`; extends `test_pdf_gates` with tamper, locked-run, and happy-path sha256-equality cases

## Decisions Made

- **Write-gate binding target:** `promote_pair` binds `assert_dossier_writable` to the promoted destination (`xlsm_out`), not the staged path, so the same content-bound range token that guards fills also licenses the actual output path. The plan text named `xlsm_path`; the acceptance criteria's `output_path=...` and the "binds the promoted destination" intent are satisfied by the destination binding.
- **Missing evidence is a refusal:** absent `cell_diff.json`, `print_preview.json`, or `staged_xlsm_sha256` are all refusal conditions, never defaults.
- **Promotion ledger:** both promoted shas are appended to `dossier_approvals.json` under a `promote` gate, satisfying T-05-08-02's repudiation mitigation.

## Deviations from Plan

None - plan executed as written. The one judgment call (write-gate bound to the promoted destination rather than the staged path) is documented under Decisions Made and satisfies the plan's stated intent and acceptance criteria.

## Issues Encountered

- The existing `test_pdf_gates` asserted the "no print_manifest approval" gate fired before the cell-diff gate; the new missing-diff refusal changed the gate order, so the test needed a clean `cell_diff.json` seeded before the print_manifest gate check. Resolved by seeding a clean diff in the test.
- Ruff flagged F541 (f-string without placeholders) on two new error messages; converted them to plain strings.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The DOC-02 export/promotion chain is now fail-closed: missing evidence, stale staged bytes, raw COM crashes, and arbitrary page order all refuse loudly with named errors.
- Accepted residual (review W4 aside, outside gap 8's named scope): the promotion stem's start/end labels still come from fresh `--approve-pdf` CLI args rather than being bound to the fill/manifest — recorded rather than changed in this gap-closure wave.
- Gaps 1-5 (fingerprint `in` bug, fixture capacity, value semantics, station-band coverage, lift capacity) remain open and are addressed by sibling gap-closure plans in this wave.

## Self-Check: PASSED

- SUMMARY file exists: `.planning/phases/05-kcs-dossier-export/05-08-SUMMARY.md`
- Commit `7f522ce` (Task 1) exists
- Commit `42dcdcc` (Task 2) exists

---
*Phase: 05-kcs-dossier-export*
*Completed: 2026-09-03*
