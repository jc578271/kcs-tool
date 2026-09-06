---
phase: 07-confirmed-pdf-image-ingest
plan: 06
subsystem: pdf-ingest
tags: [pymupdf, station-parsing, calibration, section-id, decimal, cli, mcp]

# Dependency graph
requires:
  - phase: 07-confirmed-pdf-image-ingest (07-01..07-05)
    provides: pdfimg calibration/geometry/two-step-token ops, envelope ops layer, CLI pdf subcommand, MCP pdf_* typed tools, UAT gap register (G-07-1, G-07-4)
provides:
  - propose_station skips title-block chainage ranges (hyphen/en-dash/em-dash, separate words or one span) and only proposes words strictly inside the region (G-07-1, D-03)
  - normalize_pdf_section_id — the one derived pdf-p{page}-{canonical} id shared by calibrate, approve-calibration and geometry (G-07-4, D-14)
  - resolve_calibration_path — bare canonical resolves a unique pdf-p*-{section}.json, ambiguity/absence fail closed (D-14)
  - op_pdf_calibration_propose --station (CLI + MCP) — user correction over the words proposal, file written only as pdf/calibration/{sid}.json
  - calibration approval tokens the STORED derived section id so --approve-calibration --section 30620 matches a later pdf-p0-30620 gate (T-07-15)
affects: [07-07 (final UAT closure), pdf-volume parity, audit pdf chain]

# Actuals (#2632) — same scale as the plan's estimate (chars/4 over the realized diff).
actuals:
  tokens: 6019     # 24077 diff chars / 4; estimate was 45000
  tasks: 2
  commits: 4

# Tech tracking
tech-stack:
  added: []        # no new dependency; pymupdf pin unchanged (T-07-SC)
  patterns:
    - "range-token skipping: drop both Station endpoints (or the whole dash-joined span) before candidate parsing, so parse_station never blesses a range start"
    - "one normalize choke point (normalize_pdf_section_id) turning every --section spelling into the derived id before any calibration write/load"
    - "strict-containment word filter (inclusive Decimal edges) replaces AABB overlap for station proposals"

key-files:
  created: []
  modified:
    - src/kcs_core/pdfimg.py (propose_station strict+range skip, _range_endpoints, normalize_pdf_section_id, resolve_calibration_path, _valid_section_name)
    - src/kcs_core/ops.py (op_pdf_calibration_propose station/sid write, op_pdf_calibration_approve resolve+stored token, op_pdf_geometry_propose normalize)
    - src/kcs_cli/main.py (_cmd_pdf --calibrate passes args.station)
    - src/kcs_mcp/server.py (pdf_calibration_propose optional station)
    - tests/test_pdf_ingest.py, tests/test_pdf_calibration.py (named G-07-1/G-07-4 tests)
    - tests/test_pdf_geometry.py, tests/test_pdf_volume.py, tests/test_kcs_mcp.py (tracer fixture y alignment)

key-decisions:
  - "Words are proposals only: a title-block range is dropped whole before parse_station sees any candidate, and border-clipping words are no longer candidates (strict containment, G-07-1)"
  - "Identity original = explicit --station (D-03 user correction) else strictly-inside proposal; nothing inside + no --section spelling fix stays an error demanding the user's station"
  - "Calibrate writes ONLY pdf/calibration/{sid}.json with the derived section id — no bare-canonical twin; approve resolves a bare canonical through a unique glob and tokens the STORED derived id (G-07-4, T-07-15)"
  - "Geometry reloads the calibration from pdf/calibration/{sid}.json whenever the normalized id differs from --section, so a derived file outranks a legacy bare-named file"
  - "Section ids refused path separators/traversal before any write or load (Rule 2, T-07-14)"
  - "G-07-3 stays a design confirmation: no code, test or doc change; units_confirmed + named reviewer keep unreviewed auto-calibration out of quantities"

patterns-established:
  - "Range-skip identity: two Station tokens joined by -, – or — (separate words or one span) are never a section station"
  - "Derived-id normalization at the ops boundary: bare canonical in, pdf-p{page}-{canonical} out, with a warning surfaced in the D-11 triple summary"

requirements-completed: [ING-05]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "A title-block chainage range inside the marked region is not proposed as the section station; a real section label strictly inside is still proposed with its original display string"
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
  - id: D2
    description: "--calibrate --section 30620 writes pdf/calibration/pdf-p0-30620.json (no bare twin); --approve-calibration --section 30620 tokens the stored derived id; --geometry loads that same file; a different canonical errors naming both ids"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_calibration.py#test_calibrate_normalizes_bare_section_id"
        status: pass
      - kind: unit
        ref: "tests/test_pdf_calibration.py#test_calibrate_rejects_mismatched_section_station"
        status: pass
    human_judgment: false
  - id: D3
    description: "CLI kcs pdf --calibrate and MCP pdf_calibration_propose both accept an optional station forwarded into op_pdf_calibration_propose; tool set and five-key envelope unchanged"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_pdf_calibration.py#test_calibrate_cli_station_overrides_proposal"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_pdf_proposal_approve_not_combined"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false

# Metrics
duration: 10min
completed: 2026-09-06
status: complete
---

# Phase 07 Plan 06: UAT Gap Closure — Station Range Skip and Derived Calibration ID Summary

**propose_station no longer mistakes a title-block chainage range for the section station, and --calibrate/--approve-calibration/--geometry now share one derived pdf-p{page}-{canonical} section id through normalize_pdf_section_id (closes UAT G-07-1 and G-07-4).**

## Performance
- **Duration:** 10 min
- **Started:** 2026-09-06T17:00:39Z
- **Completed:** 2026-09-06T17:10:40Z
- **Tasks:** 2 (both tdd: RED then GREEN)
- **Files modified:** 9

## Accomplishments
- G-07-1 closed: a title-block range ("Km30+087 - Km32+000" as separate words or one dash-joined span) is dropped whole from identity candidates; only words strictly contained in the region (inclusive Decimal edges) are candidates; the first remaining strictly-inside Station is the proposal with its original display string. When nothing remains, original/station/provenance stay none and the user must supply --station (D-03).
- G-07-4 closed: `normalize_pdf_section_id(page, section, station)` is the one id derivation — bare canonical `30620` is rewritten to `pdf-p0-30620` with a warning surfaced in the D-11 triple summary; a different canonical or pdf-p page raises the existing mismatch wording naming both ids. `op_pdf_calibration_propose` writes ONLY `pdf/calibration/{sid}.json`; `op_pdf_calibration_approve` resolves a bare canonical through `resolve_calibration_path` (unique glob; multiple/none fail closed) and tokens the STORED derived section id, so `--approve-calibration --section 30620` matches a later `pdf-p0-30620` gate (D-14, T-07-15).
- CLI and MCP calibrate both accept an optional station forwarded into the shared op (RUN-01): `kcs pdf --calibrate --station` now reaches `op_pdf_calibration_propose`; `pdf_calibration_propose` gained the parameter with no new tool name and propose/approve still separate (D-11, D-14).
- TDD held: 4 named tests written RED against current code (range-only proposing Km30+087; calibrate writing bare 30620.json; mismatch returning status ok) then GREEN; full suite 334 passed.

## Task Commits

1. **Task 1 (tracer, tdd): End-to-end range skip and derived calibration id**
   - RED `58f145f` (test: failing G-07-1/G-07-4 tests)
   - GREEN `8d4902b` (feat: range-skipping propose_station + shared derived calibration id)
   - Tracer `<verify>` re-run end-to-end after commit: exit 0 — tracer verified, expansion continued (no checkpoint; end-of-phase + automated-only).
2. **Task 2 (auto, tdd): Pass --station into calibrate on CLI and MCP**
   - RED `83c12d2` (test: CLI --station pass-through)
   - GREEN `f7a5e6f` (feat: CLI + MCP pass-through)

## Files Created/Modified
- `src/kcs_core/pdfimg.py` — strict-containment + range-skip propose_station; `_range_endpoints`; `normalize_pdf_section_id`; `resolve_calibration_path`; `_valid_section_name` (path-separator guard, T-07-14)
- `src/kcs_core/ops.py` — op_pdf_calibration_propose (optional station, derived-id write, require_run_artifact on the json path, sid in triple/checkpoint), op_pdf_calibration_approve (resolve + stored token), op_pdf_geometry_propose (normalize replaces the inline equality; calibration loads from `{sid}.json`)
- `src/kcs_cli/main.py` — `_cmd_pdf --calibrate` forwards `args.station`
- `src/kcs_mcp/server.py` — `pdf_calibration_propose` optional `station`, forwarded; INTEGRATE tool set unchanged
- `tests/test_pdf_ingest.py` — `_range_pdf` helper + `test_station_proposal_skips_title_block_range` (3 parametrized forms) + `test_station_proposal_prefers_inside_label_over_range`; fixture text y390→395
- `tests/test_pdf_calibration.py` — `test_calibrate_normalizes_bare_section_id`, `test_calibrate_rejects_mismatched_section_station`, `test_calibrate_cli_station_overrides_proposal`, `_wordless_pdf`, `_ops_anchors`; fixture text y390→395
- `tests/test_pdf_geometry.py`, `tests/test_pdf_volume.py`, `tests/test_kcs_mcp.py` — tracer fixture text y390→395 (strict containment alignment)

## Decisions Made
- Range detection covers both shapes the D-16 sheet produces: one span split on hyphen-minus/en-dash/em-dash into ≥2 Station parses, and word i Station + neighbour stripping to a dash mark + far neighbour Station; both endpoints and the span are dropped (never fall back to border words, never take a range start).
- Strict containment (inclusive Decimal edges) replaces AABB overlap for station candidates per the plan; border/title-block text that merely clips the rect is never a candidate.
- Explicit `--station` (a D-03 user correction) outranks the words proposal; otherwise the proposal original; otherwise normalize requires a usable section id and prefixes `pdf-p{page}-` with a warning.
- Geometry keeps loading the calibration from `pdf/calibration/{sid}.json` and prefers that derived file whenever the normalized id differs from the given `--section` (a legacy bare-named file loses priority).
- Section ids are validated against path separators/`..` before any filename is built or globbed (Rule 2, T-07-14).
- G-07-3 intentionally NOT implemented as code (design confirmation; D-06 human marking stays human-in-the-loop).

## Deviations from Plan

### Auto-fixed Issues
**1. [Rule 3 - Blocking] Tracer fixture text was not strictly inside RECT under the new containment rule**
- **Found during:** Task 1 (GREEN)
- **Issue:** The plan states `_synthetic_pdf` inserts the station label at (80, 390) with RECT=(70,380,260,520) and that `test_station_proposal_from_words` must stay green — but the word bbox is (80.00, 379.25, 128.64, 392.99): y0 379.25 is above rect ymin 380, so strict containment excluded it and 8+ existing tests across five test files lost their station proposal.
- **Fix:** Moved the tracer station text from y=390 to y=395 (bbox y0 384.25, strictly inside) in the six fixture insert sites; verified all previously green tests stayed green.
- **Files modified:** tests/test_pdf_ingest.py, tests/test_pdf_calibration.py, tests/test_pdf_geometry.py, tests/test_pdf_volume.py, tests/test_kcs_mcp.py
- **Verification:** full suite 334 passed
- **Committed in:** 8d4902b

**2. [Rule 2 - Missing validation] Section id used as a filename component without path-traversal refusal**
- **Found during:** Task 1 (implementation)
- **Issue:** `--section` is an operator string that becomes `pdf/calibration/{section}.json` (and a glob operand in resolve); the plan's threat model flags this boundary (T-07-14) but no validation existed, so `/`, `\` or `..` could aim a write/load outside pdf/calibration while staying inside the run.
- **Fix:** `_valid_section_name` refuses empty ids, path separators and traversal in `normalize_pdf_section_id` (prefix/keep branch) and `resolve_calibration_path` before any filename is built; glob metacharacters already fail closed via the unique-match rule.
- **Files modified:** src/kcs_core/pdfimg.py
- **Verification:** suite green; mismatch/normalization tests still pass
- **Committed in:** 8d4902b

**Total deviations:** 2 auto-fixed (1 Rule 3 blocking fixture alignment, 1 Rule 2 security validation). **Impact on plan:** none on behavior contracts — both changes keep every plan-specified observable true; the fixture shift is test-only and the guard is additive fail-closed validation.

Note: the two one-span parametrized variants of `test_station_proposal_skips_title_block_range` passed already in RED (the old code found them unparseable and proposed none), so they act as regression guards rather than red gates; the separate-words variant and the three ops tests were genuinely red first.

## Issues Encountered
None beyond the two deviations above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Ready for 07-07 (last plan of the phase): both UAT code gaps G-07-1 and G-07-4 are closed with named green tests; G-07-3 remains the documented human-in-the-loop design confirmation.
- The D-16 real-sheet behavior now expected: a region whose only text is the border range proposes no station, and `--calibrate` requires `--station` (or a usable section id) — the operator footgun of a wrong derived id is gone.
- Full suite 334 passed; area.py, golden fixtures and derive_calibration math untouched (D-16: no invented sample-DWG measurements).

## TDD Gate Compliance
- RED: `58f145f` (task 1), `83c12d2` (task 2) — both precede their GREEN commits and failed on current code.
- GREEN: `8d4902b`, `f7a5e6f` — all named tests plus the existing guards pass.
- REFACTOR: not needed (no post-green cleanup).

## Self-Check: PASSED
- SUMMARY.md exists on disk; commits 58f145f, 8d4902b, 83c12d2, f7a5e6f, 0f0d6eb all found in git log.

---
*Phase: 07-confirmed-pdf-image-ingest*
*Completed: 2026-09-06*