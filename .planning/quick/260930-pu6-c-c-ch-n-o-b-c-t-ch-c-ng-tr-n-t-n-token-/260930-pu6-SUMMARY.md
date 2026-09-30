---
phase: 260930-pu6
plan: 01
subsystem: culvert-pdf-census
tags: [pymupdf, culvert, raster, token-budget, page-classification, measurement]
requires: []
provides:
  - "pageclass.json — measured text/image/drawing census of the 233-page culvert PDF plus the one cheapest-path sentence"
  - "scratch/cong_tron_pageclass.py — the gitignored probe that recomputes the census in one read-only pass"
affects: [agy routing for templates/cong_tron, any future cống tròn extraction plan]
tech-stack:
  added: []
  patterns:
    - "A PDF is measured before it is visioned: get_text('words') + get_images(full=True) on every page, get_drawings() on four sampled indexes only"
    - "full_raster is an image bbox covering >= 80% of page.rect area, compared as Decimal(str(...)), never a float"
key-files:
  created:
    - .planning/quick/260930-pu6-c-c-ch-n-o-b-c-t-ch-c-ng-tr-n-t-n-token-/pageclass.json
    - scratch/cong_tron_pageclass.py
  modified: []
key-decisions:
  - "The named culvert PDF has no text layer and no vectors on the sampled pages, so the only read is vision and the cheap path is not to export the file at all"
  - "pipe --catalog returns 0 rows for this file because no page is a short title sheet (word_count_max 0), so it must not be offered as the cheap look-at-the-index route here"
  - "get_drawings is called on 4 indexes (0, 50, 116, 232) and never on all 233; no page is rendered and no image bytes leave the file"
patterns-established:
  - "Census before cost: counts decide the route, and pixels_are_metres stays false beside the counts so no page point is ever read as a metre"
requirements-completed: []

actuals:
  tokens: 2092
  tasks: 1
  commits: 0

coverage:
  - id: D1
    description: "The 233-page culvert PDF is censused without rendering it, and the template bytes are unchanged"
    verification:
      - kind: integration
        ref: "PYTHONUTF8=1 uv run python scratch/cong_tron_pageclass.py (exit 0)"
        status: pass
      - kind: integration
        ref: "sha256 of the named PDF before and after = 32fbe3879be12aeeb75dc9420b5a72d446cef8b4f0e61b28d56f40c80aab597f"
        status: pass
      - kind: unit
        ref: "the plan's verify body: JSON assertions + banned-identifier scan of the probe"
        status: pass
    human_judgment: false
    rationale: "Verify passed on its first run with zero mismatch against the plan's asserted counts; no count had to be re-baselined."
  - id: D2
    description: "The cheapest agy path for this file is written down as one sentence and no rendering, OCR or subprocess path was added"
    verification:
      - kind: unit
        ref: "assert j['cheapest_path'] == the raster-only sentence (plan verify)"
        status: pass
      - kind: unit
        ref: "'get_pixmap' / 'get_textpage_ocr' / 'extract_image' / 'tesseract' absent from the probe source (plan verify)"
        status: pass
    human_judgment: false

duration: ~12 min
completed: 2026-09-30
status: complete
---

# Phase 260930-pu6 Plan 01: Page-class census of the 233-page culvert PDF

**Every one of the 233 pages is a single full-page embedded image with no text layer, no words at all (word_count_max 0), and no vectors on pages 1 / 51 / 117 / 233 — so reading this file means vision on the sheets, and the cheapest path is not to export the file, not to `pipe --scan`, and not to expect `pipe --catalog` to see it.**

## Performance

- **Duration:** ~12 min
- **Tasks:** 1 executed (tracer)
- **Files created:** 2 (1 tracked doc + 1 gitignored probe)
- **Commits:** 0 (per task constraint — docs only, orchestrator commits)

## Accomplishments

- `.planning/quick/260930-pu6-.../pageclass.json` — the measured census, `ensure_ascii false`, Vietnamese kept as-is.
- `scratch/cong_tron_pageclass.py` — one read-only pass (`get_text("words")`, `get_images(full=True)`, `get_image_info()` per page; `get_drawings()` only on indexes 0, 50, 116, 232), hashed before and after, `finally`-closed, never saved, gitignored via `.gitignore:9:scratch/`.
- The plan's full automated verify passed on its **first** run — every hardcoded assert matched the measurement, so the plan's "do not fake the JSON" escape clause was never needed.

## The measurement

| key | value |
|-----|-------|
| `source_sha256` | `32fbe3879be12aeeb75dc9420b5a72d446cef8b4f0e61b28d56f40c80aab597f` |
| `pages` | 233 |
| `text_pages` | 0 |
| `image_pages` | 233 |
| `silent_pages` | 0 |
| `full_raster_pages` | 233 |
| `short_pages` / `long_pages` | 0 / 0 |
| `word_count_max` | 0 |
| `title_rows` / `title_examples` | 0 / `[]` |
| `pixels_are_metres` | `false` |

Sample (1-based pages 1, 51, 117, 233 — four spread points, not the whole file): each is `words 0`, `images 1`, `drawings 0`, `full_raster true`, `text_prefix ""`, first image `1169 x 1653` px covers the whole page.

### What this answers

1. **The sheets are rasters.** There is no text to read and no vector to read: `get_text("words")` returns nothing on any of the 233 pages, so PyMuPDF's text and drawing readers have no material here. A page's only content is one embedded image.
2. **`pipe --catalog` is the wrong tool for this file.** `_TITLE` needs a page of 1–12 words; this file has zero words anywhere, so `index_titles` would return an empty list and `write_catalog` would write a header-only workbook. Measured, not assumed (`title_rows` 0).
3. **`pipe --scan` is the expensive path.** It calls `get_pixmap` once per `image_or_scan` page — for this file that is 233 PNGs written to `run/culvert/pipe_scan/pages/`, i.e. exactly the "export every page" shape to avoid.
4. **Drawing counts were sampled, not assumed.** `get_drawings()` ran on 4 of 233 indexes and returned 0 on all four. That is a sample, and `pageclass.json` records it as `sample`, not as a whole-file claim; the `text_pages 0` row is whole-file and is what actually rules out a text route.

`cheapest_path` therefore selects the plan's raster-only sentence:

> Chỉ ảnh: PyMuPDF đọc được cả chữ lẫn nét khi chúng là lớp PDF, nhưng file này không có lớp chữ và trang mẫu không có nét. Mỗi trang là một ảnh nhúng. Vision là cách đọc bản vẽ duy nhất và tốn token. Đừng xuất cả file, đừng gọi pipe --scan, đừng render lại. pipe --catalog không thấy các trang này. Điểm trang không phải mét. Không chạy OCR.

## Task Commits

No commits were made. The plan's constraint forbids committing here (docs + a gitignored probe, no product code), so `pageclass.json` and this SUMMARY are left unstaged for the orchestrator. `commits: 0` above is the measured count, not an omission — there is no code change to commit.

## Files Created/Modified

- `.planning/quick/260930-pu6-c-c-ch-n-o-b-c-t-ch-c-ng-tr-n-t-n-token-/pageclass.json` — the census (created, untracked)
- `scratch/cong_tron_pageclass.py` — the probe (created, gitignored, so it never appears in `git status`)
- `src/`, `GEMINI.md`, `templates/`, `pyproject.toml` — **untouched** (`git diff --stat -- src/ GEMINI.md templates/` is empty)

## Deviations from Plan

None — the plan was executed exactly as written. Notable non-deviations worth recording:

- The plan's precondition was checked before any page work (file present, sha256 equal, `page_count` 233, `needs_pass` 0) and held.
- The script imports `decimal.Decimal` in addition to the four the action names, because the action itself requires the 80%-of-page comparison `as Decimal(str(...))`. No other import was added; `kcs_core` is not imported (the title regex is copied, per the read_first rule).
- `GEMINI.md` forbids throwaway page-flipping scripts for cống tròn and reserves `pipe_catalog` for one index call. This probe is neither: the plan mandates it, it flips no pages for a human to read, it renders nothing, and it is gitignored.

## Issues Encountered

None. Verify passed first run; no fix attempt was needed and no count had to be re-baselined.

## Threat Flags

None found. The probe reads one named file, writes exactly one JSON under the quick-task directory, opens no subprocess, adds no dependency, and writes nothing under `templates/`. No new network, auth, or trust-boundary surface was introduced.

## Known Stubs

None. No hardcoded empty value flows to a UI, and the probe is a complete measurement rather than a placeholder.

## Next Phase Readiness

The measurement is in `pageclass.json` and is reproducible with one command. What is **not** established and would need its own decision:

- Only 4 of 233 pages were checked for vectors. If a `CỐNG TRÒN ...` title sheet with a real text layer exists anywhere in the file, `word_count_max 0` says it does not — but a per-page drawing count over all 233 has not been paid for and was deliberately not paid for here.
- No page was rendered and no metre conversion was attempted, so this file still cannot yield a quantity: the sheets need a confirmed scale and the four metre dimensions before any `kcs pipe` row becomes m3.
- The routing sentence says what **not** to do. It does not identify which sheets a vision read should start with; picking them needs a human, since there is no text index to sort by.

`STATE.md` and `ROADMAP.md` were left to the orchestrator (the constraint puts `STATE.md` with the docs it commits, and the quick-task table row needs the commit hash, which does not exist yet).

---

*Phase: 260930-pu6*
*Completed: 2026-09-30*

## Self-Check: PASSED

- `.planning/quick/260930-pu6-c-c-ch-n-o-b-c-t-ch-c-ng-tr-n-t-n-token-/pageclass.json`: found
- `scratch/cong_tron_pageclass.py`: found (and gitignored — `git check-ignore` exit 0)
- Plan verify body re-run end to end: exit 0, `VERIFY OK`
- `sha256` of the named PDF unchanged: `32fbe3879be12aeeb75dc9420b5a72d446cef8b4f0e61b28d56f40c80aab597f`
- `git diff --stat -- src/ GEMINI.md templates/`: empty
- Commits: 0 by constraint (no commit made); SUMMARY and `pageclass.json` left unstaged for the orchestrator
