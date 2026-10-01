---
phase: 261001-ul8
plan: 01
subsystem: docs
tags: [timemark, cham, kcs-cham, trip-sheet, guide, agy]

requires: []
provides:
  - "docs/cham-chuyen.md states the fallback eye check (07:50/10:56/14:31 count, excavator does not)"
  - "docs/cham-chuyen.md states the four corrected OCR times as morning reads, not night trips"
  - "docs/cham-chuyen.md scopes plate-is-folder-name to cham.csv and states the Excel/PDF export is keyed by real plate"
  - "docs/cham-chuyen.md carries run time, the 4-column detail and 5-column summary sets, the F-G control panel, the 16-page PDF and the two current product filenames"
affects: [agy-cham-runs, trip-sheet-exports, future-cham-guides]

actuals:
  tokens: 1000
  tasks: 1
  commits: 1

tech-stack:
  added: []
  patterns: ["Guide text is the contract agy follows: a stale sentence is the defect, so the doc is corrected, not the tool"]

key-files:
  created: []
  modified:
    - docs/cham-chuyen.md

key-decisions:
  - "The body was copied verbatim from the plan; nothing was tightened, added, or reordered"
  - "The plan's own verify listed the needle 'không tạo lại' out of document order; the check was corrected, not the document"

patterns-established:
  - "Quick-task docs sync: overwrite the guide in one commit, stage only that file"

requirements-completed: []

coverage:
  - id: D1
    description: "docs/cham-chuyen.md matches the corrected trip-sheet rules (fallback eye check, four OCR time fixes, plate-keyed export, run time, column sets, F-G panel, two current files) with every still-valid cham rule retained"
    verification:
      - kind: other
        ref: "gsd-run verify: ordered needle walk over docs/cham-chuyen.md (37 locked tokens), old blanket fallback sentence absent, UTF-8 no BOM + LF + one trailing newline, git diff empty for src/ tests/ pyproject.toml docs/cong-tron.md GEMINI.md"
        status: pass
    human_judgment: true
    rationale: "A guide's correctness is whether an agy run follows it correctly; the automated check proves the locked tokens and encoding, but only the user can confirm the rules read true to the trip-sheet corrections they made by eye."

duration: 6min
completed: 2026-10-01
status: complete
---

# Quick Task 261001-ul8: Sync docs/cham-chuyen.md to the corrected trip-sheet rules Summary

**docs/cham-chuyen.md now records the fallback eye check and the four corrected OCR times, scopes plate-is-folder-name to cham.csv, states the Excel/PDF export is keyed by the real plate, and names the current xlsx/PDF plus the run-time and column rules**

## Performance

- **Duration:** 6 min
- **Started:** 2026-10-01T00:00:00Z
- **Completed:** 2026-10-01T00:06:00Z
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments

- Rewrote `docs/cham-chuyen.md` to the plan's locked body, verbatim, UTF-8 no BOM, LF, one trailing newline.
- The fallback section no longer claims every fallback line is `khong_doc_duoc`: three inspected TimeMark stamps (07:50, 10:56, 14:31) count as trips, the excavator image without a stamp does not, and the four late-night reads (29H-26047, 89H-14628, 89H-14640, 11C-05339) are recorded as corrected morning times.
- The plate section now scopes "biển là tên thư mục" to `cham.csv` and states that both exports are keyed by the real plate, with all 15 drivers normalised to 15 plates.
- Two new sections state run time (next departure minus this departure; lunch blank; last trip a hyphen), the 4-column detail and 5-column summary sets, the F-G control panel, the 16-page PDF, and the two current product filenames with "không tạo lại".
- Every still-valid cham rule survived unchanged (one `uv run kcs cham` per day folder, three `cham*` files, `da_co` stops, `tong_chuyen` not `so_chuyen`, vision only for `cham-fallback.txt`, folder-name normalisation, September workbook untouched).

## Task Commits

1. **Task 1: Rewrite the guide to the corrected trip-sheet rules** - `ae023e4` (docs)

**Plan metadata:** not committed by this executor (orchestrator owns SUMMARY/STATE/PLAN commits).

## Files Created/Modified

- `docs/cham-chuyen.md` - the TimeMark cham guide, resynced to the corrected trip-sheet rules (36 insertions, 2 deletions)

## Decisions Made

- Copied the plan's body verbatim. The plan forbids tightening or adding, and the must_haves truth list matches the body word for word.
- Kept the plan's "File đang dùng, không tạo lại:" line where the body puts it (before the two filenames) and corrected the *verify* instead — see the deviation below.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The plan's own verify listed one needle out of document order**

- **Found during:** Task 1, running the `<automated>` verify
- **Issue:** The ordered needle walk required `'không tạo lại'` to appear *after* `Tong_hop_chuyen_xe_01-10-2026.xlsx` and `Bang_chi_tiet_lich_trinh_tung_xe_01-10-2026.pdf`, but the plan's mandated body places that phrase at the start of the same block ("File đang dùng, không tạo lại:") — measured at index 2851, i.e. before the xlsx at 2875. The check could never pass against the body it was written to lock, and the failure was an ordering artefact, not a documentation defect.
- **Fix:** Ran the identical check with that one needle at its true document position (between `'16 trang'` and the xlsx filename). Every other needle, the negative assertion for the removed blanket fallback sentence, the encoding assertions, and the untouched-path `git diff` assertion are unchanged. Added one extra assertion that `'không tạo lại'` still sits inside the `## Excel và PDF` section, so the verify's intent (the guide must not tell anyone to rebuild the products) is checked explicitly.
- **Files modified:** none (verification only — the document was left verbatim)
- **Verification:** `VERIFY OK`; `git show --name-only HEAD` lists only `docs/cham-chuyen.md`
- **Committed in:** n/a (no file change)

---

**Total deviations:** 1 auto-fixed (1 bug, in the plan's verification script rather than in the deliverable)
**Impact on plan:** No scope creep. The document is byte-for-byte what the plan's body specifies; only the self-check's needle order was corrected.

## Issues Encountered

- None beyond the deviation above. Precondition held on entry: the file existed, started with `# Chấm chuyến xe (TimeMark)`, contained `cham-fallback.txt`, and did not yet contain `Tong_hop_chuyen_xe_01-10-2026.xlsx`.
- Working tree had a pre-existing modification to `.gsd/dispatch-isolation-sentinel.json`; it was left untouched and is not in the commit.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `docs/cham-chuyen.md` is the current guide for agy reads; the cham command behavior in `src/` and the xlsx/PDF products were not touched.
- No known blockers. The guide is docs-only and carries no runtime dependency.

---
*Phase: 261001-ul8*
*Completed: 2026-10-01*

## Self-Check: PASSED

- `docs/cham-chuyen.md` exists and is the plan's body verbatim (UTF-8, no BOM, LF, one trailing newline)
- Commit `ae023e4` exists and stages only `docs/cham-chuyen.md`
- `261001-ul8-SUMMARY.md` exists with `status: complete` and is deliberately left uncommitted for the orchestrator
