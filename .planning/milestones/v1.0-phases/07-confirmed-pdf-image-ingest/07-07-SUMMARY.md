---
phase: 07-confirmed-pdf-image-ingest
plan: 07
subsystem: ingest
tags: [pdf, pymupdf, shapely, polygonize, lobes, centroid-hash, approval-tokens, cli, mcp]

# Dependency graph
requires:
  - phase: 07-confirmed-pdf-image-ingest (07-01..07-06)
    provides: PDF/image ingest flow — pages, regions, station proposals, Decimal calibration, candidate paths, engineering normalization, overlays, and the D-14 two-step calibration/geometry tokens; the G-07-2 UAT gap naming unstable positional lobe ids
provides:
  - lobe_id / preview_lobe_candidates in kcs_core.area: stable quantized-centroid sha256 lobe ids shared by geometry proposal and compute
  - lobe_candidates + confirmed lobes on the PDF summary and the D-13 status_table
  - --lobes (CLI) and lobes= (MCP) on op_pdf_geometry_propose / op_pdf_geometry_approve, validated against lobe_candidates before geometry_token
  - unconfirmed-lobe exceptions stay out of paid totals (GEO-02 gate preserved)
affects: [audit-pack projection consumers, verifier UAT, future reconcile lobe component_id mapping]

# Actuals (#2632) — pairs with the plan's estimate (50000) to calibrate future estimates.
actuals:
  tokens: 8463 # chars/4 over the realized diff (33852 diff chars)
  tasks: 2
  commits: 5

# Tech tracking
tech-stack:
  added: [] # hashlib + decimal.ROUND_HALF_UP only — both stdlib, no new dependency
  patterns:
    - "Geometry-derived ids: quantize Decimal(str(centroid)) to 0.000001 ROUND_HALF_UP, sha256 'qx,qy' utf-8, hex[:8], suffix -2/-3 on collisions"
    - "One shared polygonize path (_polygonize_lines) so preview and compute see identical polygons"
    - "Input splitter in ops (_lobe_ids) so CLI and MCP parse identically (RUN-01)"

key-files:
  created:
    - tests/test_pdf_geometry.py::test_pdf_lobe_candidates_and_lobes_flag (in-file)
    - tests/test_pdf_geometry.py::test_pdf_geometry_cli_lobes (in-file)
  modified:
    - src/kcs_core/area.py
    - src/kcs_core/pdfimg.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_area.py
    - tests/test_pdf_geometry.py

key-decisions:
  - "Lobe ids are geometry-derived: Decimal centroid quantized to 0.000001 ROUND_HALF_UP then sha256 (lob-{canonical}-{digest8}); polygonize order can never rename a lobe (G-07-2, T-07-16)"
  - "preview_lobe_candidates walks the same role pairs compute_section_areas uses and emits rows only for kinds polygonizing to more than one polygon — a single polygon stays a plain component (D-12)"
  - "Confirmed lobes are applied BEFORE geometry_token so the D-14 token hashes the summary that lists them; unknown ids error with no new ledger row (D-14, T-07-17)"
  - "Candidates are never auto-confirmed: a no-lobes approve keeps every lobe an unconfirmed-lobe exception out of totals (GEO-02, T-07-01)"

patterns-established:
  - "Pattern: stable geometry-hash entity ids (centroid quantize + sha256) wherever enumerate order previously named a confirmable region"
  - "Pattern: comma-separated id list args are parsed once in ops, not per driver"

requirements-completed: [ING-05]

# Coverage metadata (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "Stable centroid-hash lobe ids (lobe_id + preview_lobe_candidates) shared by proposal and compute; multi-polygon branch no longer uses enumerate idx"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_crossing_lobes_no_netting"
        status: pass
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_pdf_lobe_candidates_and_lobes_flag"
        status: pass
    human_judgment: false
  - id: D2
    description: "PDF geometry proposal writes lobe_candidates and names candidates + confirmed lobes on the D-13 status_table; lobes stays empty until confirmed"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_pdf_lobe_candidates_and_lobes_flag"
        status: pass
    human_judgment: false
  - id: D3
    description: "op_pdf_geometry_propose/approve accept lobes, validate against lobe_candidates, write the confirmed list before geometry_token, and refuse unknown ids with no new ledger row"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_pdf_lobe_candidates_and_lobes_flag"
        status: pass
    human_judgment: false
  - id: D4
    description: "CLI --lobes on kcs pdf --geometry/--approve-geometry passes the comma-separated ids into the shared ops"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_geometry.py#test_pdf_geometry_cli_lobes"
        status: pass
    human_judgment: false
  - id: D5
    description: "MCP pdf_geometry_propose/pdf_geometry_approve gain optional lobes while INTEGRATE_TOOLS stays unchanged (no combined propose+approve tool)"
    requirement: ING-05
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_pdf_proposal_approve_not_combined"
        status: pass
    human_judgment: false

# Metrics
duration: 14 min
completed: 2026-09-06
status: complete
---

# Phase 07 Plan 07: Lobe Candidates And --lobes Confirmation Summary

**Stable centroid-hash lobe ids on the PDF geometry proposal with `--lobes` (CLI) and `lobes=` (MCP) confirmation on propose/approve, hashed into the D-14 geometry token before any lobe is paid (G-07-2, D-13, D-14).**

## Performance
- **Duration:** 14 min
- **Started:** 2026-09-06T17:17:03Z
- **Completed:** 2026-09-06T17:30:49Z
- **Tasks:** 2 (both TDD: RED then GREEN)
- **Files modified:** 7

## Accomplishments
- G-07-2 closed: the polygonized lobes of a PDF section now surface on the geometry proposal as `lobe_candidates` with stable, geometry-derived ids (`lob-{canonical}-{sha256[:8]}` of the centroid quantized to 0.000001 ROUND_HALF_UP), so a reviewer can name a lobe without depending on polygonize order (D-13, T-07-16).
- `kcs pdf --geometry/--approve-geometry --lobes` and MCP `lobes=` confirm a subset of the candidates; ops validate every id against the candidate set (unknown id → error envelope, no ledger row) and write the confirmed list BEFORE `geometry_token`, so the token always covers what was confirmed (D-14, T-07-17).
- Unlisted lobes stay named `unconfirmed lobe` exceptions and are never paid totals; a single closed polygon still computes without any `--lobes` (D-12, GEO-02).
- Positional `lob-{canonical}-{idx}` is gone from `_build_kind_geometry`; the same open-line geometry yields the same id set under reversed handle order (asserted).
- Full suite green: 336 passed (was 335 before this plan).

## Task Commits

Each task was committed atomically (RED → GREEN per TDD task):

1. **Task 1 (tracer): End-to-end lobe candidates plus --lobes into paid total** — `d8acfdd` (test RED), `e621d4f` (feat GREEN)
2. **Task 2: Wire --lobes on CLI and MCP geometry propose/approve** — `bec5fff` (test RED), `44317e5` (feat GREEN)

Tracer feedback gate: the task-1 `<verify>` was re-run end-to-end after GREEN (4/4 passed, full suite 335/335) before expanding to task 2 — no checkpoint synthesized (automated-only verify, end-of-phase mode).

## Files Created/Modified
- `src/kcs_core/area.py` — `lobe_id`, `_lobe_ids` (collision suffix -2/-3), `_polygonize_lines` (one shared polygonize path), `preview_lobe_candidates`; multi-polygon branch now uses lobe ids
- `src/kcs_core/pdfimg.py` — `normalize_to_engineering(…, lobes=None)` writes `lobe_candidates` + confirmed `lobes`, raises `PdfImgError` on unknown ids; `_pdf_status_table` names both (D-13); edit path carries stored lobe fields
- `src/kcs_core/ops.py` — `_lobe_ids` splitter (None/list/comma-string) shared by CLI and MCP; propose threads lobes into normalize; approve validates then writes before the token
- `src/kcs_cli/main.py` — `--lobes` argument (outside the mutually-exclusive action group) passed to both geometry ops
- `src/kcs_mcp/server.py` — optional `lobes: str | None = None` on `pdf_geometry_propose`/`pdf_geometry_approve`; `INTEGRATE_TOOLS` unchanged (D-11)
- `tests/test_area.py` — `test_crossing_lobes_no_netting` now confirms via `preview_lobe_candidates` and asserts id-set stability under reversed handle order
- `tests/test_pdf_geometry.py` — `_lobe_pdf` two-lobe fixture (design crosses existing at (150,500)), `test_pdf_lobe_candidates_and_lobes_flag`, `test_pdf_geometry_cli_lobes`, D-12 empty-candidates assertion on the raster test

## Decisions Made
See `key-decisions` frontmatter; the four were also added to STATE.md accumulated context.

## Deviations from Plan

None - plan executed exactly as written. (Two in-test corrections during the TDD cycle — selecting the ledger's LAST pdf_geometry token to mirror compute's last-wins resolution, and a missing in-function `pdfimg` import — were test bugs fixed before GREEN passed; they changed no shipped behavior and no plan step.)

## Issues Encountered
None blocking. Note: `ruff check` reports 4 pre-existing warnings in `tests/test_area.py` (F401 `json`) and `tests/test_pdf_geometry.py` (2x F401 `write_summary`, 1x E741 `l`) that pre-date this plan (verified identical on the pre-plan tree); left untouched per the scope-boundary rule.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
Phase complete, ready for next step. This was the last plan of Phase 07 (Confirmed PDF/Image Ingest); ING-05 is marked complete (the shared-ID gate waited for this final declaring plan). G-07-2 is observable end-to-end: proposal names stable lobe ids, `--lobes` confirms a subset, the rest stay exceptions. No new blockers; source-file immutability and the D-14 two-token contract are unchanged.

## Self-Check: PASSED

All 7 modified source/test files exist on disk; all 5 commits (`d8acfdd`, `e621d4f`, `bec5fff`, `44317e5`, `13a6ade`) found in git log; both named deliverable tests present and passing (full suite 336 passed).

---
*Phase: 07-confirmed-pdf-image-ingest*
*Completed: 2026-09-06*