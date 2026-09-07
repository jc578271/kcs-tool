---
phase: 07-confirmed-pdf-image-ingest
plan: 09
subsystem: pdf-ingest
tags: [pymupdf, station-parsing, title-block, gap-closure, g-07-7]

# Dependency graph
requires:
  - phase: 07-confirmed-pdf-image-ingest (07-06)
    provides: propose_station range drop (G-07-1) and the _range_pdf/_synthetic_pdf fixtures this plan extends
  - phase: 07-confirmed-pdf-image-ingest (07-01..07-08)
    provides: op_pdf_calibration_propose envelope (RUN-01), --station flag on CLI/MCP, D-16 host contract
provides:
  - propose_station evaluates title-block range dash adjacency per pymupdf (block, line) group in word_no order, not the flat (y0,x0) list
  - split-label concat stays inside the same (block, line) group in word_no order
  - _word_identity keep-filter: word-proposed Stations must be Km-prefixed or compact 5-6 digit chainage; leftover bare-int numerals are never section identity
  - two named regression tests (rotated range, numeral contamination) plus fixture-health assertions on pymupdf word grouping
affects: [pdf-calibration, verify-work (G-07-7 UAT re-check), phase-07 verification]

# Actuals (#2632) — chars/4 over the realized diff vs the plan's 40000 estimate.
actuals:
  tokens: 2351 # 9404 diff chars / 4 over pdfimg.py + test_pdf_ingest.py
  tasks: 2
  commits: 4

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "(block, line) grouping before adjacency rules; word_no ordering inside a pymupdf line"

key-files:
  created: []
  modified:
    - src/kcs_core/pdfimg.py
    - tests/test_pdf_ingest.py

key-decisions:
  - "Range dash adjacency and split-label concat are evaluated per pymupdf (block, line) group in word_no order; the (y0,x0) flat list remains only the display/candidate order (G-07-7 condition A)"
  - "Word-proposal identity keep-filter lives locally in pdfimg (_word_identity): Km-prefixed or 5-6 digit compact only; parse_station's bare-int grammar is untouched so --station 1 / NamedPeg / compact metres keep working (G-07-7 condition B, ING-02)"

patterns-established:
  - "Never test word adjacency on a (y0,x0)-sorted flat list; restore pymupdf's own line grouping (block/line/word_no) first"

requirements-completed: [ING-05]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "A 90-degree-rotated title-block range whose three words share one pymupdf (block, line) is not proposed as the section station even when a (y0,x0) sort interleaves other title-block words between them (G-07-7 condition A)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_ingest.py#test_station_proposal_skips_rotated_title_block_range"
        status: pass
    human_judgment: false
  - id: D2
    description: "After the range is dropped, leftover title-block numerals 1/13/2025 are not word-proposed as section identity, while parse_station('1') stays a Station so --station keeps accepting bare-int/NamedPeg/compact (G-07-7 condition B, ING-02)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_ingest.py#test_station_proposal_skips_title_block_numerals"
        status: pass
      - kind: unit
        ref: "tests/test_station.py#test_bare_integer_is_metres"
        status: pass
      - kind: unit
        ref: "tests/test_station.py#test_named_peg_requires_value"
        status: pass
      - kind: unit
        ref: "tests/test_station.py#test_30763_93"
        status: pass
      - kind: unit
        ref: "tests/test_station.py#test_km30087"
        status: pass
    human_judgment: false
  - id: D3
    description: "Horizontal G-07-1 range drop and real Km-prefixed label proposals stay green; source PDF bytes unchanged after propose_station (D-01)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_ingest.py#test_station_proposal_skips_title_block_range"
        status: pass
      - kind: unit
        ref: "tests/test_pdf_ingest.py#test_station_proposal_prefers_inside_label_over_range"
        status: pass
      - kind: unit
        ref: "tests/test_pdf_ingest.py#test_station_proposal_from_words"
        status: pass
      - kind: unit
        ref: "tests/test_pdf_ingest.py#test_scan_without_words_user_station"
        status: pass
    human_judgment: false
  - id: D4
    description: "CLI kcs pdf --calibrate and MCP pdf_calibration_propose still share op_pdf_calibration_propose with the five-key envelope; no new CLI flag or FastMCP tool; station.py/ops.py/CLI/MCP/test_golden.py unmodified"
    verification:
      - kind: other
        ref: "git status --short src/kcs_core/station.py src/kcs_core/ops.py src/kcs_cli/main.py src/kcs_mcp/server.py tests/test_golden.py (empty)"
        status: pass
    human_judgment: false
  - id: D5
    description: "On the live D-16 plotted PDF title block, propose_station returns original None so the user must supply --station (the UAT G-07-7 truth on the real plot)"
    requirement: ING-05
    verification: []
    human_judgment: true
    rationale: "Plan forbids opening runs/plot-30620.pdf in tests (D-16); the live-plot confirmation is the existing UAT probe re-run by a human, not an automated test"

# Metrics
duration: 8min
completed: 2026-09-07
status: complete
---

# Phase 07 Plan 09: Gap Closure G-07-7 Summary

**propose_station now drops a rotated title-block chainage range grouped by pymupdf (block, line) and never proposes leftover bare-int numerals — the user must supply --station**

## Performance

- **Duration:** 8 min
- **Started:** 2026-09-07T03:26:18Z
- **Completed:** 2026-09-07T03:33:49Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- Range dash adjacency (`_range_endpoints`) now runs once per pymupdf `(block, line)` group in `word_no` order instead of the flat `(y0,x0)` word list, so a 90-degree-rotated range sharing one extracted line is dropped whole even when other staggered title-block words interleave between its words in the sort (G-07-7 condition A, D-03, D-16)
- Split-label concat (`Km30` + `+620`) also stays inside the same `(block, line)` group in `word_no` order — never across interleaved title lines
- Word-proposal identity keeps a `parse_station` Station only when the stripped candidate is Km-prefixed (Km-plus/Km-compact, case-insensitive) or a compact 5-6 digit chainage with optional decimal; leftover title-block numerals 1/13/2025 are never proposed (G-07-7 condition B). `parse_station` itself is unmodified so `--station 1`, `NamedPeg` and compact metres keep working (ING-02)
- `test_station_proposal_skips_rotated_title_block_range` and `test_station_proposal_skips_title_block_numerals` added red-then-green with fixture-health assertions (strictly-inside, one `(block, line)`, word_no 0/1/2, dash not +/-1 of both endpoints in the flat sort)

## Task Commits

Each task was committed atomically (TDD: RED then GREEN per task):

1. **Task 1 RED: failing rotated-range test** - `48507f9` (test) — RED failed with original `km32+000` as predicted
2. **Task 1: Group range dash adjacency by pymupdf (block, line)** - `40f4791` (feat)
3. **Task 2 RED: failing numeral-contamination test** - `d44e782` (test) — RED failed with original `1` as predicted
4. **Task 2: Restrict word-proposal identity to Km-prefixed and compact** - `d5bc196` (feat)

_Plan metadata: see the docs(07-09) commit (SUMMARY + STATE + ROADMAP + REQUIREMENTS tracking)._

## Files Created/Modified

- `src/kcs_core/pdfimg.py` - `propose_station` groups strictly-inside words by `(block, line)` for range detection and split-label concat; local `_word_identity` keep-filter (with `_IDENTITY_KM`/`_IDENTITY_COMPACT` regexes) next to `propose_station`; `_range_endpoints` rules A/B and `_RANGE_MARKS`/`_RANGE_SPLIT` unchanged
- `tests/test_pdf_ingest.py` - `_range_pdf` gains an optional `rotated_words` parameter (90-degree title-block text, D-16 shape); two new named tests with pymupdf fixture-health assertions

## Decisions Made

- Range adjacency is evaluated per `(block, line)` group in `word_no` order; the `(y0,x0)` flat list remains only the display/candidate order — the flat sort is exactly what destroyed dash adjacency on the live rotated title block (G-07-7 condition A)
- The bare-int rejection is a local word-proposal keep-filter in `pdfimg`, not a `parse_station` change: the plan forbids touching `station.py`, and `--station` must keep accepting bare-int/NamedPeg/compact metres (ING-02, D-03)
- No new public API, no new CLI flag, no new FastMCP tool; `ops.py`/`main.py`/`server.py`/`station.py`/`test_golden.py` verified unmodified (RUN-01)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Out-of-scope lint observations (pre-existing at dispatch HEAD `9e5f96f`, not caused by this plan, left unfixed per the scope boundary): ruff F401 `import pymupdf` in `test_pymupdf_runtime_import` (intentional import-availability check), and ruff-format drift in untouched regions of `pdfimg.py` (`_valid_section_name`, `render_overlay`) and `test_region_preview_png_under_run`. Full suite: 340 passed.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- G-07-7 condition A and B are closed at the unit level with synthetic pymupdf fixtures; the live D-16 plot probe (UAT test 1) should return original None on re-run — flagged as coverage D5 (human judgment) for verify-work
- Phase 07 has no remaining plans (09 of 09); ready for phase verification / `/gsd-verify-work 07`

---

*Phase: 07-confirmed-pdf-image-ingest*
*Completed: 2026-09-07*

## Self-Check: PASSED

- `src/kcs_core/pdfimg.py` exists on disk (modified, 4 hunks)
- `tests/test_pdf_ingest.py` exists on disk (modified, `_range_pdf` + 2 new tests)
- Commits found in `git log 9e5f96f..HEAD`: `48507f9`, `40f4791`, `d44e782`, `d5bc196`
- Task 1 verify command exited 0 (7 passed); Task 2 verify command exited 0 (12 passed); full suite 340 passed