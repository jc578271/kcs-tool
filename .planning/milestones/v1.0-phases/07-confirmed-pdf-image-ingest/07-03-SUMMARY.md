---
phase: 07-confirmed-pdf-image-ingest
plan: 03
subsystem: [pdf-ingest, ops, cli, mcp]
tags: [pymupdf, raster, decimal, fragments, approval-tokens, evidence, driver-parity]

requires:
  - phase: 07-confirmed-pdf-image-ingest
    plan: 02
    provides: kcs_core.pdfimg core (derive_calibration, propose_paths, normalize_to_engineering, render_overlay, two-step tokens) and the 8 op_pdf_* driver functions
provides:
  - "kcs_core.pdfimg: register_raster_draft (untrusted host drafts, D-10), edit_line_points + edit_target (per-line edits that stale-date geometry only, D-11/D-14), join_path_fragments (user-ordered concat, no invented vertices, D-12), select_primary_station (explicit D-04 primary), attach_external_measure (hash-guarded external evidence, D-08)"
  - "kcs_core.ops: op_pdf_raster_draft, op_pdf_join, op_pdf_select_primary; op_pdf_geometry_propose edit-payload path and fragment picks; op_pdf_calibration_propose external/locator/kind params"
  - "kcs pdf --draft/--edit/--join/--primary actions plus --calibrate --external/--locator/--kind; MCP pdf_raster_draft, pdf_join, pdf_select_primary tools and optional edit/evidence params (11 typed pdf_* tools)"
affects: [07-04]

actuals:
  tokens: 6000
  tokens_note: chars/4 over the realized 07-03 diff (5 files, 739 insertions, 27 deletions = 24,009 diff bytes)
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Fragment lists ride the existing picks JSON as path_id arrays (one logical line in the user's explicit order, role/confidence kept per line) — no op signature change (D-12)"
    - "Edit payloads resolve change -> delete (descending) -> add (append-only) against current pick points, then the core replaces the line wholesale (D-11)"
    - "A line edit rewrites the summary with units_confirmed reset to False: on-disk content can never look confirmed while its geometry token is stale (D-11, D-14)"
    - "External evidence fail-closes: verify_sources before hashing, source must be a recorded run.json path, the matching anchor pair stays mandatory (D-08, T-07-02)"
    - "raster_draft provenance (proposer, trusted false, draft ids) is copied onto every written summary so 07-04 can project it into the audit pack (D-10)"

key-files:
  created: []
  modified:
    - src/kcs_core/pdfimg.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "pdf_select_primary is a separate small op/tool (a sections.json operation) — the plan's sanctioned alternative to overloading op_pdf_geometry_propose (D-04)"
  - "join_path_fragments reports open gaps in its result and op_pdf_join surfaces them as a checkpoint; bridging stays in the existing repair propose/accept flow, never an inserted vertex (D-12, T-07-06)"
  - "attach_external_measure v1 parses label/value CSV rows from the external source; xlsx/cell-locator readers deferred until a real dossier needs one (D-08)"

patterns-established:
  - "Pattern: draft/fragment/evidence features extend EXISTING ops and payloads rather than adding dispatchers — one new op only where the operation owns a different artifact (sections.json, drafts)"

requirements-completed: []
coverage:
  - id: D1
    description: "Raster drafts register untrusted with proposer provenance and cannot compute without geometry approval (D-10, T-07-01)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py::test_raster_draft_not_compute"
        status: pass
    human_judgment: false
  - id: D2
    description: "Line-point edit rewrites the summary, keeps calibration_hash, stale-dates only the geometry token, appends no token, and compute stays paused (D-11, D-14)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py::test_geometry_stale_after_line_edit"
        status: pass
    human_judgment: false
  - id: D3
    description: "Low-confidence/blocked picks and sections stay uncomputed (ING-05 criterion 2)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py::test_low_confidence_uncomputed"
        status: pass
    human_judgment: false
  - id: D4
    description: "Fragment joins concatenate in user order with vertex count equal to the parts and no invented bridge (D-12, T-07-06)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py::test_fragments_one_line_no_bridge"
        status: pass
    human_judgment: false
  - id: D5
    description: "Two regions on one page keep distinct s_h/s_v/tim/datum; no page-level calibration cache (D-07)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_calibration.py::test_section_local_calibration"
        status: pass
    human_judgment: false
  - id: D6
    description: "Competing canonical stations stay uncomputed until select_primary_station names the primary; excluded references stay traceable (D-04, T-07-03)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py::test_competing_station_primary"
        status: pass
    human_judgment: false
  - id: D7
    description: "External measure evidence stores path/sha256/locator/kind beside mandatory anchors; missing anchors fail closed (D-08, T-07-02)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_calibration.py::test_external_value_needs_image_anchor"
        status: pass
    human_judgment: false
  - id: D8
    description: "MCP driver parity: pdf_raster_draft/pdf_join/pdf_select_primary typed tools and edit/evidence params on existing pdf tools"
    verification:
      - kind: unit
        ref: "tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py::test_pdf_proposal_approve_not_combined"
        status: pass
    human_judgment: false
  - id: D9
    description: "CLI driver flags: kcs pdf --draft/--edit/--join/--primary and --calibrate --external/--locator/--kind route to the shared ops (D-10/D-11/D-12/D-04/D-08)"
    verification: []
    human_judgment: true
    rationale: "Verified by parser --help smoke run and code inspection of _cmd_pdf forwarding; no dedicated automated CLI test exists for these flags (CLI surface tested only via MCP-parity and core tests in this plan)"
  - id: D10
    description: "Golden quantity parity untouched: tests/test_golden.py still passes over the unchanged kernel"
    verification:
      - kind: unit
        ref: "tests/test_golden.py"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-09-06
status: complete
---

# Phase 07 Plan 03: Raster Drafts, Line Edits, Fragments, Primary Selection, External Evidence Summary

**Untrusted Antigravity raster drafts (D-10), line-only edits that stale-date geometry while calibration stays valid (D-11/D-14), user-ordered fragment joins with zero invented vertices (D-12), explicit competing-station primary selection (D-04), section-local calibration confirmed (D-07), and hash-guarded external measure evidence (D-08) — all through the same op_pdf_* functions behind `kcs pdf` and 11 typed MCP tools.**

## Performance
- **Duration:** 10 min
- **Started:** 2026-09-06T01:21:54Z
- **Completed:** 2026-09-06T01:32:11Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments
- The last 5 RED Wave-0 tests (raster_draft, geometry_stale, fragments, competing_station, external_value) are GREEN; full suite is now 321 passed / 0 failed (was 316/5).
- `register_raster_draft` persists host-proposed point sequences under `pdf/drafts/{sid}.json` with proposer + `trusted: false`, and copies the provenance onto the section summary (`raster_draft` key) — including on later rewrites by `normalize_to_engineering`/`edit_line_points` so 07-04 can project it into the audit.
- `edit_line_points` replaces one named line's page-space points, renormalizes through the UNCHANGED calibration, re-renders the overlay, and leaves the old geometry token in the append-only ledger but invalid; compute stays paused until a fresh geometry approval.
- `join_path_fragments` concatenates fragments strictly in the user's id order (vertex count = sum of parts) and reports open gaps for the existing repair propose/accept flow; `normalize_to_engineering` accepts fragment lists as one logical line.
- `select_primary_station` records the explicit primary per canonical station, writes every competitor `excluded: true` in sections.json, and keeps both summaries on disk as traceable references; never merges or averages.
- `attach_external_measure` copies a kind-labelled value from a verify_sources-guarded recorded run source into the calibration block with `evidence.external {path, sha256, locator, kind}`; the matching anchor pair stays mandatory — fail closed (D-08).
- Driver wiring: `op_pdf_raster_draft`, `op_pdf_join`, `op_pdf_select_primary`; `op_pdf_geometry_propose` edit path; `op_pdf_calibration_propose` evidence params — behind `kcs pdf --draft/--edit/--join/--primary`, `--calibrate --external/--locator/--kind`, and MCP `pdf_raster_draft`/`pdf_join`/`pdf_select_primary` plus optional edit/evidence params.

## Task Commits
1. **Task 1: Register raster drafts and line-point edits** - `c8b6dae` (feat)
2. **Task 2: Join fragments, pick primary station, keep calibration section-local** - `7780929` (feat)
3. **Task 3: Attach external measure evidence without guessing anchors** - `60d4df5` (feat)

**Plan metadata:** docs commit "docs(07-03): complete raster drafts, line edits, fragments, primary, external evidence plan" (final close-out commit on this plan)

## Files Created/Modified
- `src/kcs_core/pdfimg.py` - register_raster_draft, edit_target/edit_line_points, join_path_fragments, select_primary_station, attach_external_measure; fragment-list picks; raster_draft provenance on summaries; overlay draws carried pick points
- `src/kcs_core/ops.py` - op_pdf_raster_draft, op_pdf_join, op_pdf_select_primary; op_pdf_geometry_propose edit path (_pdf_geometry_edit); op_pdf_calibration_propose external/locator/kind
- `src/kcs_cli/main.py` - kcs pdf --draft/--edit/--join/--primary actions, --drafts/--proposer/--ids, --calibrate --external/--locator/--kind
- `src/kcs_mcp/server.py` - pdf_raster_draft, pdf_join, pdf_select_primary tools; optional edit/evidence params on pdf_geometry_propose/pdf_calibration_propose
- `tests/test_kcs_mcp.py` - INTEGRATE_TOOLS extended with the 3 new typed tool names

## Decisions Made
- Fragment lists ride the existing picks JSON as `path_id` arrays (role/confidence kept per line) instead of changing the op signature — a bare id list could not carry roles (D-12).
- `pdf_select_primary` is a separate small op/tool (a sections.json operation) — the plan's sanctioned alternative to overloading `op_pdf_geometry_propose` (D-04).
- Edit payload index semantics: change first, then delete (descending), then add (append-only); empty-result edits refused (D-11).
- `attach_external_measure` v1 reads label/value CSV rows from the external document; richer document readers deferred (D-08).
- `test_section_local_calibration` needed no code change: `derive_calibration` is already per-region with no page-level cache (verified by code inspection).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] render_overlay now draws carried pick points**
- **Found during:** Task 1
- **Issue:** render_overlay resolved picks against fresh `propose_paths` candidates only, so a line edited via D-11 (or joined via D-12) would re-render from the ORIGINAL candidate points — the regenerated overlay would not show the user's correction, defeating the D-11 "regenerate the overlay" requirement.
- **Fix:** prefer `pick["points"]` (carried by edited/joined pick rows) and fall back to candidate lookup for plain picks; unedited flows unchanged.
- **Files modified:** src/kcs_core/pdfimg.py
- **Verification:** test_geometry_stale_after_line_edit + test_fragments_one_line_no_bridge green; overlay keeps original bytes (test_overlay_keeps_original still green)
- **Commit:** c8b6dae

**2. [Rule 2 - Missing critical] edit_line_points resets units_confirmed to False**
- **Found during:** Task 1
- **Issue:** the plan specifies the edit must not append a geometry token and compute stays paused, but the on-disk summary would otherwise still carry `units_confirmed: true` from the superseded approval — content claiming confirmation that no token backs.
- **Fix:** the rewrite sets `units_confirmed: false` (fresh proposal awaiting geometry approval); calibration block and calibration_hash untouched, so the calibration token stays valid per D-14.
- **Files modified:** src/kcs_core/pdfimg.py
- **Verification:** test_geometry_stale_after_line_edit (paused run, single geometry row, stale token) green
- **Commit:** c8b6dae

**Total deviations:** 2 auto-fixed (2 Rule 2). **Impact on plan:** none on scope; both are fail-safe consistency additions inside pdfimg.py.

**Out-of-scope (logged, not fixed):** pre-existing ruff E741 (`l`) in tests/test_kcs_mcp.py `_pdf_pick` — Wave 0 style debt already noted in 07-02, untouched per the scope boundary.

## Issues Encountered
None

## Authentication Gates
None

## User Setup Required
None - no external service configuration required for this plan (the D-16 AutoCAD work-copy exercise belongs to 07-04's user_setup).

## Known Stubs
None - no placeholder data paths; every drafted function is wired through ops to both drivers.

## Next Phase Readiness
- Ready for 07-04 (audit pack projection): every summary rewrite in this plan carries `raster_draft` provenance (proposer/trusted/draft_ids) and `evidence.external` rides the calibration block, so 07-04 can project PDF/image evidence into audit.py without re-deriving it.
- ING-05 stays pending until 07-04 executes: the `requirements.ready-ids` gate returned 0/1 ready (07-04 shares the requirement ID), so `requirements.mark-complete` was intentionally skipped.
- Phase verification targets all pass: all of tests/test_pdf_geometry.py, test_pdf_calibration.py::test_section_local_calibration + test_external_value_needs_image_anchor, and tests/test_golden.py; full suite 321 passed / 0 failed.

## Self-Check: PASSED
- `src/kcs_core/pdfimg.py`, `src/kcs_core/ops.py`, `src/kcs_cli/main.py`, `src/kcs_mcp/server.py`, `tests/test_kcs_mcp.py` exist on disk (committed in the three task commits).
- Commit c8b6dae (`feat(07-03): raster drafts (D-10) and line-point edits (D-11)`) exists — git log.
- Commit 7780929 (`feat(07-03): fragment joins (D-12) and competing-station primary (D-04)`) exists — git log.
- Commit 60d4df5 (`feat(07-03): external measure evidence beside marked anchors (D-08)`) exists — git log.
- Task 1 verify EXIT=0 (3 passed); Task 2 verify EXIT=0 (3 passed); Task 3 verify EXIT=0 (40 passed); plan verification run EXIT=0 (26 passed); full suite 321 passed / 0 failed.
- ruff check clean on all touched source files (only pre-existing E741 in a Wave-0 test helper remains).

---
*Phase: 07-confirmed-pdf-image-ingest*
*Completed: 2026-09-06*