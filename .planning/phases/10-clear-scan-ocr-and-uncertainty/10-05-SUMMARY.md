---
phase: 10-clear-scan-ocr-and-uncertainty
plan: 05
subsystem: ocr
tags: [pymupdf, tesseract, ocr, envelope-artifacts, cli, mcp, pdf07, pdf09, d03]

# Dependency graph
requires:
  - phase: 10-clear-scan-ocr-and-uncertainty (10-02)
    provides: write_region_previews writing run/culvert/ocr/{rid}.original.pass1.png /
      {rid}.processed.pass2.png / {rid}.json, _ocr_region_artifacts plain prefix scan,
      op_culvert_ocr_propose (light=True, D-01 single light pass)
  - phase: 10-clear-scan-ocr-and-uncertainty (10-03)
    provides: op_culvert_ocr_grid_propose + propose_grid_ocr with the same D-03
      write_region_previews call
provides:
  - First-success op_culvert_ocr_propose ok envelope lists the D-03 original clip,
    processed clip and ops sidecar on artifacts[] beside the proposal JSONs (empty-records
    ok included) — no propose_fields_ocr pre-call needed (PDF-07, D-03)
  - First-success op_culvert_ocr_grid_propose ok envelope lists the same three
    culvert/ocr/ paths beside grids/{grid_id}.json (PDF-09, D-03)
  - Two producer-free first-success tests pinning the envelope contract
affects: [phase 11 culvert takeoff (checking sheet envelope), phase 13 AGY E2E]

# Actuals (#2632) — pairs with the plan's estimate (25000 tokens, 2 tasks, low confidence)
actuals:
  tokens: 1075    # chars/4 over the realized src/ + tests/ diff (4300 diff bytes)
  tasks: 2
  commits: 4      # MEASURED: git rev-list --count 489944d..HEAD (plan_head_before 489944d)

# Tech tracking
tech-stack:
  added: []   # zero new packages, zero new symbols/flags/tools/filename changes
  patterns:
    - "Producer-then-recollect: the before-producer _ocr_region_artifacts assignment stays
       on the except branches only; the ok envelope re-collects the plain prefix scan
       AFTER the producer returns and concatenates that fresh list"

key-files:
  created: []
  modified:
    - src/kcs_core/ops.py
    - tests/test_culvert_evidence.py

key-decisions:
  - "Re-collect after the producer rather than pre-collect: write_region_previews runs
     inside propose_fields_ocr / propose_grid_ocr, so the ok envelope must scan
     run/culvert/ocr/ after the producer returns — the before-producer list stays on
     the except branches only (named-error envelopes keep pre-existing clips; no paths
     are invented, T-10-G01/T-10-G03)."
  - "No shared wrapper invented: both ops carry the same 4-line re-collect + comment
     exactly as the plan's Task-2 instruction allows ('copy the Task 1 field-op shape;
     do not invent a shared wrapper unless both sites would otherwise drift')."
  - "First-success tests call ONLY the op (tessdata_dir=tess so require_ocr stays
     hermetic): a pre-call of propose_fields_ocr/propose_grid_ocr would mask the stale
     collection that D-03 forbids on the ok envelope."

patterns-established:
  - "First-success envelope test: the op is the only producer in its run — the before
     state (empty culvert/ocr/) is the cold path the envelope must survive"

requirements-completed: [PDF-07, PDF-09]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: First-success op_culvert_ocr_propose ok envelope lists
      {region_id}.original.pass1.png, {region_id}.processed.pass2.png and
      culvert/ocr/{region_id}.json on artifacts[] (slash-normalized) with no
      propose_fields_ocr pre-call (D-03, PDF-07)
    requirement: PDF-07
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_side_by_side_artifacts
        status: pass
    human_judgment: false
  - id: D2
    description: First-success op_culvert_ocr_grid_propose ok envelope lists the same
      three culvert/ocr/ paths beside the grids/{grid_id}.json path, with the op as the
      only producer in its run (D-03, PDF-09)
    requirement: PDF-09
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_grid_first_success_artifacts
        status: pass
    human_judgment: false
  - id: D3
    description: Error-path preservation — the except branches of both ops still
      return the before-producer _ocr_region_artifacts list, and no clip path is
      fabricated when write_region_previews did not run (T-10-G03)
    verification: []
    human_judgment: true
    rationale: "Verified by code inspection (both except chains unchanged, env['artifacts']
      = previews) plus the named-error suite passing (test_ocr_empty_runtime_is_error_not_ok,
      test_ocr_grid_missing_runtime_is_error), but no test asserts artifacts[] content on a
      named-error envelope — the verifier must confirm the error-path listing intent."

# Metrics
duration: 7min
completed: 2026-09-14
status: complete
---

# Phase 10 Plan 05: D-03 First-Success OCR Envelope Artifacts Summary

**A cold first-success `op_culvert_ocr_propose` / `op_culvert_ocr_grid_propose` now lists the D-03 `{region_id}.original.pass1.png` / `{region_id}.processed.pass2.png` / `{region_id}.json` clips on artifacts[] beside the proposal/grid JSON — the before-producer collection is demoted to the except branches, pinned by two producer-free tests.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-09-14T09:57Z
- **Completed:** 2026-09-14T10:04Z
- **Tasks:** 2/2
- **Files modified:** 2

## Accomplishments
- `op_culvert_ocr_propose`: after `propose_fields_ocr` returns, `_ocr_region_artifacts` runs again and that fresh list is concatenated onto the proposal JSON paths for the ok envelope (including the empty-records ok) — the first CLI/MCP envelope an engineer/AGY reads now shows the checking-sheet clips instead of proposals JSON only (PDF-07, D-03).
- `op_culvert_ocr_grid_propose`: the same producer-then-recollect order after `propose_grid_ocr`; the ok envelope carries the three `culvert/ocr/` paths beside `grids/{grid_id}.json` (PDF-09, D-03).
- Except branches of both ops untouched: named-error envelopes still list only pre-existing clips collected before the producer — success is never claimed by fabricating clip paths.
- Tests rewritten/added without any producer pre-call (`test_ocr_side_by_side_artifacts` rewritten; `test_ocr_grid_first_success_artifacts` new), each in its own `_ocr_run`.

## Task Commits

Each TDD task produced its RED/GREEN pair:

1. **Task 1 RED: rewrite field first-success envelope test** - `9944e20` (test)
2. **Task 1 GREEN: field op re-collects after the producer** - `3c6dd8d` (feat)
3. **Task 2 RED: add grid first-success envelope test** - `26ace89` (test)
4. **Task 2 GREEN: grid op re-collects after the producer** - `f2a0dba` (feat)

## Files Created/Modified
- `src/kcs_core/ops.py` — 4-line re-collect + D-03 comment in each op's ok path; except branches byte-unchanged
- `tests/test_culvert_evidence.py` — `test_ocr_side_by_side_artifacts` rewritten (no `propose_fields_ocr` pre-call, three D-03 suffix asserts, slash-normalized); `test_ocr_grid_first_success_artifacts` added

## Decisions Made
- Re-collect on the ok path instead of moving the single collection after the producer: the except branches need the pre-producer list (D-03 named-error behavior from 10-02), so both collections stay — before on errors, after on success.
- No CLI/MCP wrapper, `_ocr_region_artifacts`, `write_region_previews`, filename, `propose_grid_ocr`, `group_issues`, inventory or tessdata-setup change: the gap was envelope listing order only (assumption-delta scan 10: detected false).
- Flagged assumptions honored: PDF-07/PDF-08/PDF-09 unclassified probe rows stay owned by plans 10-01..10-04 (backstop, not re-derived); CR-02/CR-03/CR-04 and grid-grouping work were not touched.

## Deviations from Plan

None - plan executed exactly as written. (The Task 2 `<verify>` command's `tests/test_culvert_evidence.py::test_ocr_*` glob arg is not a valid pytest node id — it collects nothing — so the named suite ran as the whole `tests/test_culvert_evidence.py` + `tests/test_ocr_runtime.py` + the five named MCP tests, a strict superset: 68 passed. Same coverage, stronger scope.)

---

**Total deviations:** 0 auto-fixed. **Impact on plan:** none — both first-success behaviors and all acceptance criteria verified green.

## Issues Encountered
- None beyond the verify-command shape note above. Full regression after both fixes: 444 passed / 0 failed / 0 skipped; `git diff 489944d..HEAD -- tests/golden/` empty.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Phase 10 gap closure complete: the D-03 first-success envelope listing (10-VERIFICATION truth 10 / key_link NOT_WIRED) is closed on both the field and grid ops.
- Still deferred by earlier plans, unchanged here: live OCR quality on a real scanned BOQ and the >=90% mediabox grouping (Phase 13); U+FFFD switch.json behavior-unverified truth 11.
- Blockers: none. tests/golden/ byte-untouched across all four commits.

## Self-Check: PASSED

- All 3 key files exist on disk; SUMMARY committed (e227fbe)
- All 6 commits found in git log (9944e20, 3c6dd8d, 26ace89, f2a0dba, e227fbe, 32198ff)
- Acceptance greps: both ops re-collect `_ocr_region_artifacts` after the producer; both except chains unchanged; `test_ocr_side_by_side_artifacts` body has no `propose_fields_ocr`; `test_ocr_grid_first_success_artifacts` defined with no producer call
- `git diff 489944d..HEAD -- tests/golden/` empty; full suite 444 passed / 0 failed

---
*Phase: 10-clear-scan-ocr-and-uncertainty*
*Completed: 2026-09-14*