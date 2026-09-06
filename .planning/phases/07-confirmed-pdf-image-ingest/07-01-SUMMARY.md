---
phase: 07-confirmed-pdf-image-ingest
plan: 01
subsystem: [pdf-ingest, testing]
tags: [pymupdf, pdf, raster, wave-0, nyquist, calibration, approval-tokens, uv]

requires:
  - phase: 06-audit-pack-and-one-core
    provides: shared op_* envelope, proposal/approve separation, explicit reviewer provenance, driver parity patterns the op_pdf_* Wave 0 names extend
  - phase: 03-confirmed-dwg-geometry
    provides: confirmed-summary shape, summary_hash/token_valid content-hash contract, compute_section_areas kinds
provides:
  - "pymupdf>=1.28.2,<2 promoted from [dependency-groups] dev to [project] dependencies (runtime importable, T-07-SC)"
  - "37 Wave 0 named tests locking the 07-02/07-03 API contracts (D-01..D-15): tests/test_pdf_ingest.py, tests/test_pdf_calibration.py, tests/test_pdf_geometry.py, tests/test_pdf_volume.py plus three new names in tests/test_kcs_mcp.py"
  - "Recorded human approval of the pymupdf 1.28.x package-legitimacy checkpoint (T-07-SC)"
affects: [07-02, 07-03, 07-04]

actuals:
  tokens: 15340
  tasks: 3
  commits: 2

tech-stack:
  added: ["pymupdf>=1.28.2,<2 promoted from dev dependency-group to runtime [project] dependencies (human-approved)"]
  patterns:
    - "Wave 0 Nyquist seeding: production imports (kcs_core.pdfimg, op_pdf_*, kcs_mcp.server) live inside test bodies so pytest collection succeeds while modules are RED; assertions are real"
    - "Synthetic PDF/PNG fixtures built in-test with pymupdf (new_page/new_shape/insert_text/save, get_pixmap().tobytes) — no binary fixtures, no sample-DWG numbers (D-16)"
    - "Path-id selection by endpoint geometry (_pick) so tests never depend on get_drawings stream order"
    - "Two-step token contract pinned in tests: calibration_token hashes the calibration block (gate pdf_calibration); geometry_token hashes the full summary (gate pdf_geometry)"

key-files:
  created:
    - tests/test_pdf_ingest.py
    - tests/test_pdf_calibration.py
    - tests/test_pdf_geometry.py
    - tests/test_pdf_volume.py
  modified:
    - pyproject.toml
    - uv.lock
    - tests/test_kcs_mcp.py

key-decisions:
  - "Human approved the blocking-human package-legitimacy checkpoint: pin pymupdf>=1.28.2,<2 promoted to runtime (T-07-SC, ING-05)"
  - "[dependency-groups] table deleted entirely (dev group held only pymupdf); optional-dependencies dev (pytest, ruff) untouched; duplicate mcp line untouched per plan"
  - "Wave 0 signatures concretized as the 07-02/07-03 contract: list_pages(run_dir, source), mark_region(run_dir, source, page, rect), propose_station(run_dir, source, page, region), derive_calibration(run_dir, source, page=, region=, h_anchors=, real_distance=, v_anchors=, real_delta=, tim=, datum=, datum_elev=), propose_paths(run_dir, source, page, rect), normalize_to_engineering(run_dir, source, page, rect, calibration, picks, station), render_overlay(...), edit_line_points(run_dir, section_id, role, points), register_raster_draft(run_dir, section_id, drafts, proposer), join_path_fragments(path_dicts, ordered_ids), select_primary_station(run_dir, canonical_id, section_id), attach_external_measure(run_dir, calibration, source_path, locator, kind), pdf_areas_table(run_dir), calibration_token/geometry_token(section, payload, reviewer=, driver=)"
  - "normalize_to_engineering persists the sections.json row (excluded False; a competing same-canonical section row is written excluded True until select_primary_station) so D-04 never merges competing geometry and area.py stays untouched"
  - "Raster page-space evidence contract: calibration page_space carries page_rect, pixel dims and the px/pt factor; s_h/s_v derive only from marked anchors (D-05)"

patterns-established:
  - "Wave 0 RED seeding with in-function production imports (06 precedent, reused for the PDF/image family)"
  - "Endpoint-geometry path picking instead of index-order dependence in PDF path tests"

requirements-completed: [ING-05]

coverage:
  - id: D1
    description: "pymupdf>=1.28.2,<2 is a runtime dependency; installed distribution 1.28.2 imports under uv run (ING-05, T-07-SC)"
    requirement: ING-05
    verification:
      - kind: other
        ref: "uv run python -c \"... assert v.startswith('1.28') ... assert 'pymupdf>=1.28.2' in [project] dependencies slice ... import pymupdf\" (plan Task 2 automated verify) -> VERIFY-OK 1.28.2 1.28.2"
        status: pass
    human_judgment: false
  - id: D2
    description: "Human acceptance of the pymupdf 1.28.x runtime pin (blocking-human package-legitimacy checkpoint, Task 1)"
    requirement: ING-05
    verification: []
    human_judgment: true
    rationale: "User answered 'approved' after reviewing PyPI author Artifex / github.com/pymupdf/pymupdf, 1.28.2 published on the 1.28 line, and uv.lock agreement — a human decision by design, not automatable"
  - id: D3
    description: "Wave 0 ingest test names exist and the suite still collects (tests/test_pdf_ingest.py, 11 names)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "uv run python -c name-presence check (plan Task 3 automated verify) -> NAMES-OK; uv run pytest tests/test_pdf_ingest.py --collect-only -> collected"
        status: pass
    human_judgment: false
  - id: D4
    description: "Wave 0 calibration test names exist (tests/test_pdf_calibration.py, 9 names)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "name-presence check -> NAMES-OK; pytest --collect-only -> collected"
        status: pass
    human_judgment: false
  - id: D5
    description: "Wave 0 geometry/token test names exist (tests/test_pdf_geometry.py, 10 names incl. 3 parametrized reviewer cases)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "name-presence check -> NAMES-OK; pytest --collect-only -> collected"
        status: pass
    human_judgment: false
  - id: D6
    description: "Wave 0 area/AEA test names exist (tests/test_pdf_volume.py, 4 names)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "name-presence check -> NAMES-OK; pytest --collect-only -> collected"
        status: pass
    human_judgment: false
  - id: D7
    description: "MCP Wave 0 names appended without renaming existing tests (test_mcp_pdf_pages_envelope, test_parity_pdf_volume, test_pdf_proposal_approve_not_combined)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "name-presence check -> NAMES-OK; uv run pytest tests/test_kcs_mcp.py -q -> 8 passed (existing) + 3 failed RED"
        status: pass
    human_judgment: false
  - id: D8
    description: "Wave 0 RED semantics: every pdfimg/op_pdf_* dependent test fails at runtime (not at collection) with real assertions until 07-02..07-03"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "uv run pytest -q -> 37 failed (all 37 in the five PDF test files: pdfimg/op_pdf_ ImportError, image-suffix StartRunError, missing MCP tools), 284 passed"
        status: pass
    human_judgment: false
  - id: D9
    description: "Golden regression intact after the dependency move and test additions"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "uv run pytest tests/test_golden.py -x -> 12 passed"
        status: pass
    human_judgment: false

duration: 19min
completed: 2026-09-06
status: complete
---

# Phase 07 Plan 01: ING-05 Wave 0 Seed + pymupdf Runtime Pin Summary

Promoted `pymupdf>=1.28.2,<2` to a runtime dependency after the approved blocking-human legitimacy gate, and seeded 37 named Wave 0 tests that lock the 07-02/07-03 PDF/image API contracts before any implementation exists.

## Performance
- **Duration:** 19 min
- **Started:** 2026-09-06T00:30:42Z
- **Completed:** 2026-09-06T00:50:21Z
- **Tasks:** 3 (1 checkpoint + 2 auto)
- **Files modified:** 7 (4 created, 3 modified)

## Accomplishments
- Task 1 (checkpoint, `gate="blocking-human"`): pymupdf 1.28.x package legitimacy verified by the human — PyPI project is Artifex's official distribution (github.com/pymupdf/pymupdf), 1.28.2 is a published 1.28 release matching uv.lock, and the pin `pymupdf>=1.28.2,<2` was accepted. Resume signal: **approved**. No pyproject edit or uv lock ran before the checkpoint (verified by the prior agent).
- Task 2: `pymupdf>=1.28.2,<2` moved into `[project] dependencies`; the now-empty `[dependency-groups]` table deleted; `uv lock && uv sync` re-resolved with pymupdf still at 1.28.2; `import pymupdf` succeeds under `uv run` (T-07-SC mitigated, ING-05).
- Task 3 (tdd, RED by design): 35 new test functions across four modules + 3 appended MCP names — 37 pytest items — locking D-01..D-15 behavior: image suffix registration with hashes, page list/thumbnails without `get_drawings` (D-01), region marks + previews under the run (D-02), word-based station proposals that never approve themselves (D-03), independent Decimal H/V calibration with fail-closed aggregation (D-05..D-08), stable vector ids with color-as-evidence-only (D-09), raster drafts that cannot license compute (D-10), line-edit/calibration token staleness (D-11, D-14), fragment joins without invented vertices (D-12), competing-station primary selection (D-04), overlay drawn on a copy (D-13), explicit reviewer refusal (D-15).
- Pre-existing suite stays green: 282 passed without the new PDF tests; full run 37 failed / 284 passed where all 37 failures are the designed Wave 0 RED set inside the five PDF test files; `tests/test_golden.py` 12 passed.

## Task Commits
1. **Task 1: Confirm pymupdf 1.28.x package legitimacy** — no commit (blocking-human checkpoint; no files touched; approval recorded here and in STATE.md)
2. **Task 2: Move pymupdf from the uv dev group to runtime dependencies** - `8b62be1` (chore)
3. **Task 3: Write ING-05 Wave 0 tests** - `dec9eee` (test)

## Files Created/Modified
- `pyproject.toml` - pymupdf pin added to `[project] dependencies`; empty `[dependency-groups]` table removed
- `uv.lock` - re-resolved; pymupdf 1.28.2 now a main dependency, not a dev group entry
- `tests/test_pdf_ingest.py` - source registration (png/jpg/jpeg/tif/tiff + refusal), pages/thumbnails, region previews, station proposals, source-hash guard, runtime import check
- `tests/test_pdf_calibration.py` - H/V independent Decimal scales, y-flip transform, fail-closed aggregation, section-local calibration, pixels-not-metres evidence, tim-required, external measure (D-08)
- `tests/test_pdf_geometry.py` - vector ids/roles, token staleness after edits and calibration changes, unconfirmed/low-confidence stay uncomputed, raster drafts, fragments, competing stations, reviewer refusal, overlay read-only
- `tests/test_pdf_volume.py` - kinds through unchanged `compute_section_areas`, bridge via `pdf_areas_table` + `compute_aea`, two-station interval, unconfirmed volume refused
- `tests/test_kcs_mcp.py` - three appended MCP/parity tests + PDF tracer helpers (07-02 must extend INTEGRATE_TOOLS/PROPOSAL_APPROVE_NAMES with the pdf_* tools — noted in the file)

## Decisions Made
- **Checkpoint approval recorded (Task 1):** human accepted `pymupdf>=1.28.2,<2` as a runtime dependency after reviewing PyPI legitimacy evidence; this is the T-07-SC mitigation. No dependency-group move happened before the checkpoint.
- **Wave 0 API signatures pinned by the tests** (listed in key-decisions): the plan's `<behavior>` lines named tests but not signatures; the tests now fix the smallest implementable contracts for 07-02/07-03, including `normalize_to_engineering(run_dir, src, page, rect, calibration, picks, station)` and `calibration_token/geometry_token(section, payload, reviewer=, driver=)`.
- **D-04 competing-station enforcement point:** `normalize_to_engineering` persists the `sections.json` row and writes a competing same-canonical section as `excluded True` until `select_primary_station` — keeps `area.py` unmodified while making "the other is excluded/reference and does not enter compute" testable.
- **`uv sync` extras restoration:** plain `uv sync` pruned the `[project.optional-dependencies] dev` extras (pytest/ruff) the project workflow installs; restored with `uv sync --all-extras` so `uv run pytest` keeps working (environment handling only, no tracked file change).

## Deviations from Plan

**1. [Rule 3 - Blocking] Restored pytest/ruff extras pruned by plain `uv sync`**
- **Found during:** Task 2
- **Issue:** the plan's `uv sync` ran exact-mode and uninstalled pytest/ruff/packaging/pluggy (installed in prior phases as `[project.optional-dependencies] dev` extras, retained until now by uv's inexact syncs), which would break `uv run pytest`
- **Fix:** re-ran `uv sync --all-extras`; pytest 9.1.1 / ruff 0.16.5 restored; no tracked file changed
- **Files modified:** none (venv only)
- **Verification:** `uv run pytest tests/test_golden.py -x` -> 12 passed; full suite runs normally
- **Commit:** n/a (no file change)

**Total deviations:** 1 auto-fixed (blocking environment issue)
**Impact on plan:** none on artifacts; uv.lock/pyproject match the plan's contract.

## Issues Encountered
- One teardown noise line (`ValueError: I/O operation on closed file`) appears in full-suite runs and traces to the intentionally-failing RED MCP tests (missing `pdf_pages` tool closes the in-process client session mid-call). It does not fail any test and disappears when the new PDF tests are excluded (282 passed); it should vanish once 07-02 wires the tools. Tracked here for the 07-02 executor.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Ready for **07-02**: pymupdf is importable from a runtime install, the Wave 0 names are locked, and the synthetic tracer geometry contract (842x595 page, anchors, 20 m2 existing-design) is encoded in the tests 07-02 must turn green.
- 07-02 must extend `INTEGRATE_TOOLS`/`PROPOSAL_APPROVE_NAMES` in `tests/test_kcs_mcp.py` when adding the eight pdf_* tools (exact-set assertions).
- 07-03 leaves `test_section_local_calibration`, `test_external_value_needs_image_anchor`, `test_geometry_stale_after_line_edit`, `test_raster_draft_not_compute`, `test_low_confidence_uncomputed`, `test_fragments_one_line_no_bridge`, `test_competing_station_primary` RED until its tasks land (per 07-02 verification note).

---
*Phase: 07-confirmed-pdf-image-ingest*
*Completed: 2026-09-06*