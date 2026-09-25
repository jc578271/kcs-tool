---
phase: 260925-f9a-pipe-scan
plan: 01
subsystem: pdf-ingest
tags: [pymupdf, decimal, culvert, raster, cli, ops]

# Dependency graph
requires:
  - phase: 07-pdf-image-ingest
    provides: pdfimg.require_recorded_source / require_run_artifact, run.start_run
  - phase: 09-culvert-evidence
    provides: culvert.classify_page (PDF-02 page classification)
provides:
  - "kcs_core.pipe_scan: recorded-PDF page classification with run-local image_or_scan previews and the Decimal annulus of human-confirmed rows"
  - "op_pipe_scan / op_pipe_rows / op_pipe_volume ops envelope"
  - "kcs pipe --scan | --rows | --volume CLI subcommand"
affects: [culvert, pdf-ingest, cli]

# Actuals (#2632)
actuals:
  tokens: 5310
  tasks: 2
  commits: 2
  plan_head_before: 668a057754ff573fd9400c65e0258ae067827185

tech-stack:
  added: []
  patterns:
    - "Raster evidence stays evidence: page points and pixels are stored, metres stays null, pixels_are_metres is false"
    - "A row becomes a quantity only through the confirmed -> scale -> four positive Decimals gate, checked in that order"

key-files:
  created:
    - src/kcs_core/pipe_scan.py
    - tests/test_pipe_scan.py
  modified:
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py

key-decisions:
  - "The volume expression is PIPE_PI * (outer^2 - inner^2) / 4 * length * count in that order: a divide-by-4-first ordering is numerically equal but serializes with trailing zeros, and the pinned string form is the contract"
  - "row_id reuses pdfimg._valid_section_name plus an explicit '..' substring check, so a row identity can never become a path"
  - "scan_raster passes the three counts to culvert.classify_page (the existing PDF-02 classifier) instead of restating the rules, and imports no OCR"

patterns-established:
  - "A new feature area gets three thin ops in ops.py and one routing subcommand — no business logic in kcs_cli"

requirements-completed: []

coverage:
  - id: D1
    description: "A recorded image-only PDF scans as image_or_scan and exports p0.png under run/culvert/pipe_scan/pages/ with pdf point size, pixel size, metres null and pixels_are_metres false; the source sha256 is unchanged"
    verification:
      - kind: unit
        ref: "tests/test_pipe_scan.py#test_scan_then_volume_uses_only_confirmed_row"
        status: pass
    human_judgment: false
  - id: D2
    description: "Only confirmed rows with a non-empty scale and four positive Decimals become volume: the unconfirmed twin is excluded with reason not_confirmed and a lone unconfirmed row leaves total_m3 null"
    verification:
      - kind: unit
        ref: "tests/test_pipe_scan.py#test_scan_then_volume_uses_only_confirmed_row"
        status: pass
      - kind: unit
        ref: "tests/test_pipe_scan.py#test_lone_unconfirmed_row_leaves_total_null"
        status: pass
    human_judgment: false
  - id: D3
    description: "Unrecorded sources, text-only pages and path-like row ids produce no quantity file"
    verification:
      - kind: unit
        ref: "tests/test_pipe_scan.py#test_unrecorded_source_is_refused_and_writes_nothing"
        status: pass
      - kind: unit
        ref: "tests/test_pipe_scan.py#test_text_only_page_is_not_image_or_scan"
        status: pass
      - kind: unit
        ref: "tests/test_pipe_scan.py#test_row_id_with_separator_writes_no_rows"
        status: pass
    human_judgment: false
  - id: D4
    description: "kcs pipe --scan / --rows / --volume drive the same core and return 0; an unrecorded --source returns 1"
    verification:
      - kind: e2e
        ref: "tests/test_pipe_scan.py#test_cli_pipe_scan_rows_volume_round_trip"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-09-25
status: complete
---

# Quick 260925-f9a: Circular-culvert raster scan and confirmed-pipe volume

**kcs pipe classifies a recorded PDF's pages, exports image_or_scan previews under the run with metres null, and computes one Decimal concrete annulus from human-confirmed metre rows only.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-09-25T04:11:37Z
- **Completed:** 2026-09-25T04:18:54Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- `kcs_core.pipe_scan.scan_raster` opens only a `pdfimg.require_recorded_source` document, never saves it, and passes word/image/drawing counts to the existing `culvert.classify_page` (PDF-02). Page point size and pixel size are stored; `metres` stays null and `pixels_are_metres` is false.
- An image-only page gets exactly one preview at `run/culvert/pipe_scan/pages/p{n}.png` (page index, never a PDF name); a text-only page gets `png: null` and no file at all. Every path passes `require_run_artifact` before a byte is written.
- `save_rows` stores the human fields verbatim and refuses a `row_id` with a slash, a backslash, `..`, or a duplicate — with nothing written.
- `volume` reads only `rows.json`, opens no PDF, and includes a row only for boolean `confirmed: true` + non-empty `scale` + four positive Decimals, keeping the first failure (`not_confirmed`, `scale_missing`, `dimension_missing`, `dimension_not_positive`). Empty included set ⇒ `total_m3` null, never zero.
- `op_pipe_scan` / `op_pipe_rows` / `op_pipe_volume` render the standard five-key envelope and `kcs pipe` routes to them; no MCP tool was registered.

## Task Commits

1. **Task 1: End-to-end image-only scan to one confirmed pipe volume** - `5a0886d` (feat)
2. **Task 2: Path refusals and kcs pipe** - `d5511e7` (feat)

## Files Created/Modified

- `src/kcs_core/pipe_scan.py` (new) — `PIPE_PI`, `PipeScanError`, `scan_raster`, `save_rows`, `volume`
- `tests/test_pipe_scan.py` (new) — 6 tests over synthetic pymupdf fixtures
- `src/kcs_core/ops.py` — `op_pipe_scan`, `op_pipe_rows`, `op_pipe_volume`
- `src/kcs_cli/main.py` — `_cmd_pipe`, the `pipe` subparser, three op imports, the `envelope` import

## Decisions Made

- **Volume operand order is part of the contract.** `PIPE_PI * (outer² − inner²) / Decimal(4) * length * count`; the algebraically identical divide-first ordering is equal under `==` but serializes `3.45575191894877256230600` instead of the pinned `3.4557519189487725623060`. The plan's behavior string pins the order, so it is written in that order with a comment naming why.
- **`row_id` reuses the existing guard.** `pdfimg._valid_section_name` (already the shared path-component check) plus an explicit `".." in row_id`, rather than a second hand-rolled validator.
- **`classify_page` is called, not restated.** The PDF-02 rules stay in `culvert.py`; `pipe_scan` imports no OCR module and calls no OCR function.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Volume serialized with trailing zeros**
- **Found during:** Task 1 (GREEN run)
- **Issue:** The action text's wording ("PIPE_PI divided by 4, times (outer squared minus inner squared)…") computed numerically correctly but produced `3.45575191894877256230600`, while the plan's behavior pins `str(PIPE_PI * Decimal("0.44") / Decimal(4) * Decimal(10))` = `3.4557519189487725623060`. `Decimal` keeps the coefficient and exponent, so equal values print differently.
- **Fix:** Reordered to multiply by the annulus area before dividing by 4.
- **Files modified:** `src/kcs_core/pipe_scan.py`
- **Verification:** `uv run pytest tests/test_pipe_scan.py -q` → 6 passed
- **Committed in:** `5a0886d` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** The behavior string is the pinned contract; the fix makes the serialized quantity match it exactly with no change to the arithmetic.

## Issues Encountered

None beyond the ordering deviation above. Full suite regression after both tasks: 586 passed, 0 failed, 0 skipped.

## Threat Surface Scan

No security-relevant surface beyond the plan's `<threat_model>`. T-pipe-01 (recorded source only), T-pipe-02 (`require_run_artifact` before every write + `row_id` refusals) and T-pipe-03 (confirmed-only gate, no pixel-to-metre factor) are each covered by named tests. No package was installed (T-pipe-SC).

## Known Stubs

None. Every field is either a real reading or an explicit JSON null.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- `templates/cong_tron` was never opened; the 38 MB sample is untested against this code path by design.
- The `kcs pipe` subcommand is not exposed as an MCP tool, matching the plan's instruction to leave `kcs_mcp/server.py` untouched.

---

*Quick task: 260925-f9a*
*Completed: 2026-09-25*

## Self-Check: PASSED

- `src/kcs_core/pipe_scan.py` — FOUND
- `tests/test_pipe_scan.py` — FOUND
- `5a0886d` — FOUND
- `d5511e7` — FOUND
