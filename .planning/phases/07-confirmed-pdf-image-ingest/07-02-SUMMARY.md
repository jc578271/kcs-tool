---
phase: 07-confirmed-pdf-image-ingest
plan: 02
subsystem: [pdf-ingest, ops, cli, mcp]
tags: [pymupdf, pdf, raster, decimal, calibration, approval-tokens, envelope, driver-parity]

requires:
  - phase: 07-confirmed-pdf-image-ingest
    plan: 01
    provides: pymupdf runtime dependency, 37 Wave 0 tests pinning the D-01..D-15 contracts, token/signature conventions
  - phase: 06-audit-pack-and-one-core
    provides: shared op_* envelope, _proposal_triple, _official_reviewer_error, driver-parity patterns op_pdf_* extends
  - phase: 03-confirmed-dwg-geometry
    provides: confirmed-summary shape, summary_hash/token_valid content-hash contract, compute_areas/compute_aea kernel
provides:
  - "kcs_core.pdfimg: list_pages, mark_region, propose_station, derive_calibration, propose_paths, normalize_to_engineering, render_overlay, require_run_artifact, pdf_areas_table, calibration_token, geometry_token — the full 07-02 PDF/image core"
  - "kcs_core.ops: op_pdf_pages / op_pdf_regions / op_pdf_calibration_propose / op_pdf_calibration_approve / op_pdf_paths / op_pdf_geometry_propose / op_pdf_geometry_approve / op_pdf_volume — one op per D-01..D-14 step behind the D-10 envelope"
  - "kcs pdf CLI subcommand and 8 typed MCP pdf_* tools calling the SAME op_pdf_* functions (RUN-01, D-09, D-12); approvals pass driver=cli|mcp (D-14)"
  - "png/jpg/jpeg/tif/tiff registered on run.py _SUPPORTED_SUFFIXES — raster scans are run sources whose pixels are never metres (D-05)"
affects: [07-03, 07-04]

actuals:
  tokens: 21500
  tokens_note: chars/4 over the realized 07-02 diff (7 files, 1505 insertions, 58 deletions)
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "Page coordinates are Decimal(str(x)) end to end; every stored/calibrated value is a Decimal string so JSON round-trips without float contamination (D-05)"
    - "Two-step content-hash approval: calibration_token hashes the calibration block, geometry_token hashes the full summary; approve ops validate the persisted proposal hash before writing (D-14)"
    - "Geometry proposal derives section id pdf-p{page}-{canonical_id} and pre-checks it against --section BEFORE any write, so a mismatch leaves no partial artifacts (D-03)"
    - "op_pdf_volume reuses compute_areas gating + pdf_areas_table + calc.compute_aea — no second area/volume kernel; paused run_status is envelope status paused with no volume.json (D-09, D-11)"
    - "_work_page contextmanager opens a fresh copy per draw (in-memory convert_to_pdf for raster docs); source bytes are never saved (D-13)"

key-files:
  created:
    - src/kcs_core/pdfimg.py
  modified:
    - src/kcs_core/run.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_kcs_mcp.py
    - tests/test_pdf_volume.py

key-decisions:
  - "Region ids p{page}-r{N}, path ids p{page}-d{idx} dense over the returned candidate list; stroke color/style kept as evidence, never mapped to a role (D-09)"
  - "Calibration proposal persisted at run/pdf/calibration/{section}.json including the propose_station result, so op_pdf_geometry_propose can resolve the station for word-bearing pages and fails closed with --station required when a scan has none (D-03)"
  - "geometry approve requires an approved pdf_calibration ledger row matching the summary's calibration block via profile.token_valid — a calibration-only last row can never license compute (D-14 last-wins)"
  - "blocked flag in normalize_to_engineering is sticky: ANY non-high confidence pick blocks the section and lands in unresolved (Rule 1 fix; D-13)"
  - "Bézier 'c' items flatten deterministically to BEZIER_STEPS=16 Decimal samples; 're'/'qu' become corner rings; nothing is smoothed (D-09, RESEARCH Pitfall 4)"

metrics:
  duration: ~12 min
  completed: 2026-09-06
  tasks_completed: 2
  commits: 2

requirements-completed: []
---

# Phase 07 Plan 02: PDF/Image Ingest Core + Driver Wiring Summary

**One-liner:** Decimal PDF/image ingest core (pages, regions, station proposals, anchor calibration, candidate paths, engineering transform, overlays, two-step tokens) wired through shared op_pdf_* functions into `kcs pdf` and 8 typed MCP tools.

## What Was Built

**Task 1 (tracer, TDD GREEN) — commit 3458fdc**
- `src/kcs_core/pdfimg.py` (~880 lines): read-only page listing with thumbnails (`list_pages`, no get_drawings, D-01), region marks with drawn-back previews (`mark_region`, D-02), station proposals preserving the original display string (`propose_station`, D-03), fail-closed section-local Decimal calibration from marked anchors with tim/datum required and zero-distance guards (`derive_calibration`, D-05..D-07), candidate vector paths with stable ids and no role inference (`propose_paths`, D-09), engineering normalization into a CAD-shaped summary proposal with transform/calibration/calibration_hash evidence and `units_confirmed=False` (`normalize_to_engineering`, D-13), overlays drawn on a fresh copy (`render_overlay`), the two content-hash tokens (`calibration_token`/`geometry_token`, D-14), and the `pdf_areas_table` bridge feeding the unchanged `compute_aea`.
- `src/kcs_core/run.py`: `_SUPPORTED_SUFFIXES` extended with png/jpg/jpeg/tif/tiff.
- Wave 0 test defects fixed (see Deviations 5).

**Task 2 (auto, TDD GREEN) — commit 31e7d86**
- `src/kcs_core/ops.py`: the 8 `op_pdf_*` functions. Propose ops persist artifacts under the run and return the D-11 triple plus an approval checkpoint but never write ledger rows; approve ops refuse missing/empty/`human` reviewers (D-15), refuse blocked summaries, and validate the matching calibration token before `units_confirmed=True` is written (D-14). `op_pdf_volume` runs the unchanged kernel over confirmed sections only — paused run_status yields envelope status `paused` and no `volume.json`.
- `src/kcs_cli/main.py`: `kcs pdf` subcommand, mutually exclusive action group, routing only to the same `op_pdf_*`.
- `src/kcs_mcp/server.py`: 8 typed `pdf_*` FastMCP tools (no dispatcher, no nested MCP), `driver="mcp"` on approvals.
- `tests/test_kcs_mcp.py`: INTEGRATE_TOOLS and PROPOSAL_APPROVE_NAMES extended with the 8 pdf tool names (4 new proposal/approve pairs).

## Coverage (plan <verify> commands)

| Gate | Result |
| ---- | ------ |
| Task 1 verify (test_pdf_ingest + 7 calibration + 3 volume + 4 geometry node-ids) | EXIT=0, 25 passed |
| Task 2 verify (reviewer_required_non_generic, unconfirmed_volume_refused, mcp_pdf_pages_envelope, parity_pdf_volume, pdf_proposal_approve_not_combined, test_golden) | EXIT=0, 19 passed |
| Full suite | 315 passed, 5 failed — failures are exactly the 07-03-owned RED tests |
| ruff check + format on all touched source files | clean |
| Plan acceptance: `area.py` / `calc.py` unmodified | confirmed via `git diff --stat` (no diff) |

Suite state vs the Wave 0 list: `test_external_value_needs_image_anchor`, `test_geometry_stale_after_line_edit`, `test_raster_draft_not_compute`, `test_fragments_one_line_no_bridge`, `test_competing_station_primary` stay RED (07-03 work; all AttributeError on not-yet-written `pdfimg` functions). No test was skipped, weakened, or deleted. Two named tests are green for legitimate reasons documented below.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Immediate line reversals collapsed in `_drawing_points`**
- **Found during:** Task 1
- **Issue:** pymupdf 1.28 round-trips a stroked `draw_line` as two `'l'` items (forward then reversed), making candidate path points `[A, B, A]` and breaking the endpoint-based path-id contract the Wave 0 tests select by.
- **Fix:** skip emitting a point equal to `out[-2]` — the reversed trace is the same segment, not extra geometry. Comment cites D-09.
- **Files modified:** src/kcs_core/pdfimg.py
- **Commit:** 3458fdc

**2. [Rule 1 - Bug] Raster documents rejected by Shape drawing ("is no PDF")**
- **Found during:** Task 1
- **Issue:** `page.new_shape()` raises on image documents (PNG scans), so `mark_region`/`render_overlay` crashed on registered raster sources.
- **Fix:** `_work_page` contextmanager yields the source page for PDFs and an in-memory `convert_to_pdf()` work copy for raster docs; the source file is never saved (D-13).
- **Files modified:** src/kcs_core/pdfimg.py
- **Commit:** 3458fdc

**3. [Rule 1 - Bug] `decimal.DivisionByZero` escaped `derive_calibration`**
- **Found during:** Task 1
- **Issue:** coincident anchors produced a zero page distance; the error was aggregated but the division still executed, so the named PdfImgError never surfaced.
- **Fix:** guard `page_dist != 0` / `page_dy != 0` before dividing (fail closed with the aggregated errors).
- **Files modified:** src/kcs_core/pdfimg.py
- **Commit:** 3458fdc

**4. [Rule 1 - Bug] `blocked` flag reset by later high-confidence picks**
- **Found during:** Task 2 (full-suite run)
- **Issue:** `normalize_to_engineering` recomputed `blocked_pick` on every pick, so a low-confidence pick followed by high-confidence ones left `blocked=False` while `unresolved` still listed the low pick — a silent hole in the block gate. Empty picks would also have raised NameError.
- **Fix:** sticky `blocked = False` before the loop, set to True by any non-high confidence pick.
- **Note:** this legitimately turns Wave 0's `test_low_confidence_uncomputed` green ahead of 07-03 (which also claims it for its compute-refusal work). The test was neither skipped nor weakened; 07-03 still owns the raster-draft/fragment/stale/external/competing behavior.
- **Files modified:** src/kcs_core/pdfimg.py
- **Commit:** 31e7d86

**5. [Rule 1 - Bug] Wave 0 display-string defects in tests**
- **Found during:** Task 1 (tests were seeded RED and never run green by their author)
- **Issue:** `tests/test_pdf_volume.py::test_bridge_compute_aea` and the MCP parity expectation compared against `"400"`, impossible against the unmodified `calc.py` whose `round_report` quantizes to 2 dp (`Decimal("400.00")`).
- **Fix:** assert `str(result.totals_displayed["existing-design"]) == "400.00"` (and the MCP `op_n` equivalent) — the 2 dp report-cell display convention pinned by tests/test_reconcile.py.
- **Files modified:** tests/test_pdf_volume.py, tests/test_kcs_mcp.py
- **Commit:** 3458fdc

**6. [Rule 3 - Blocking] Missing `write_summary` import in ops.py (ruff F821)**
- **Found during:** Task 2 lint
- **Issue:** `op_pdf_geometry_approve` referenced `write_summary` without importing it; no test exercised the happy path, so pytest missed it.
- **Fix:** added to the `kcs_core.result` import list.
- **Files modified:** src/kcs_core/ops.py
- **Commit:** 31e7d86

**Out-of-scope (logged, not fixed):** pre-existing ruff E741 (`l`) in tests/test_pdf_volume.py and tests/test_kcs_mcp.py `_pdf_pick` — Wave 0 style debt in test helpers, untouched per the scope boundary.

### Test-outcome notes (not deviations in behavior)

- `test_section_local_calibration` is green: it exercises per-region `derive_calibration`, which 07-02 implements by design; it depends on no 07-03 functionality.
- `test_low_confidence_uncomputed` is green after deviation 4 (see above).

## Self-Check: PASSED

- `src/kcs_core/pdfimg.py`, `src/kcs_core/run.py` exist on disk (ls verified).
- Commit 3458fdc (`feat(07-02): PDF/image ingest core (tracer, TDD GREEN)`) exists — `git cat-file -t` = commit.
- Commit 31e7d86 (`feat(07-02): wire op_pdf_* into ops, kcs pdf CLI, and 8 typed MCP tools`) exists — `git cat-file -t` = commit.
- Task 1 verify EXIT=0 (25 passed); Task 2 verify EXIT=0 (19 passed); full suite 315 passed / 5 RED (07-03-owned).

## Requirements

ING-05 was deliberately NOT marked complete in REQUIREMENTS.md: plan 07-03 also claims ING-05 (its raster-draft / line-edit stale-dating / fragment / competing-station truths are still RED), so the requirement stays pending until 07-03 executes. The `requirements.ready-ids` gate reported ready, but the frontmatter fact outranks it; the premature `mark-complete` write was reverted before the metadata commit.