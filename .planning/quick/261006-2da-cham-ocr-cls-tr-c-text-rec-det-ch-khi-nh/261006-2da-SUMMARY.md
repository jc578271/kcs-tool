---
phase: 261006-2da
plan: 01
subsystem: kcs_cli.cham
tags: [ocr, rapidocr, time-mark, cham]
requires: []
provides:
  - "recognize_pngs classifies every crop with one engine.text_cls before the batched text_rec"
  - "text_det runs only for a photo the existing _one_time clock rule rejects; only its det boxes are re-recognized"
affects:
  - kcs cham run: bands how join, raw how join, _recover how each
tech-stack:
  added: []
  patterns:
    - "one RapidOCR engine serves cls, both text_rec calls and det"
key-files:
  created: []
  modified:
    - src/kcs_cli/cham.py
    - tests/test_cham.py
decisions:
  - "det is a miss path, not a per-crop path: a group whose slice already reads one time never reaches text_det"
  - "the second text_rec is box images only; hit crops and parent crops stay in the first call"
  - "_recover passes how each (any string with one time is a hit); bands and raw pass how join"
metrics:
  duration: "~12 min"
  completed: "2026-10-06"
  tasks: 2
  commits: 2
actuals:
  tokens: 3125
  tasks: 2
  commits: 2
plan_head_before: bed9544
plan_head_after: 3fb91a2
status: complete
---

# Phase 261006-2da Plan 01: Classify before rec, detect only a missed photo

Put the installed angle classifier in front of the batched recognizer and made
detection the miss path only.

The 261006-1pa run skipped both det and cls (324 trips / 0 fallback -> 295 trips
/ 30 fallback). `recognize_pngs` now calls `engine.text_cls` once on the full
crop list, feeds the returned `img_list` (180-degree-rotated copies) to one
batched `text_rec`, and only for a photo whose group still reads no single time
does `text_det` run — on that crop's cls image, one image per call. Only the det
box images go through a second `text_rec`; a hit crop or a parent crop is never
in that call.

## Tasks

| Task | Name | Commit | Files |
| ---- | ---- | ------ | ----- |
| 1 | Classify every crop, detect only a missed group | b2c88f2 | src/kcs_cli/cham.py, tests/test_cham.py |
| 2 | Lock hit versus miss on the fake engine | 3fb91a2 | tests/test_cham.py |

## What changed

- `recognize_pngs(crops, groups=None, how="join")`. Empty crops and str/Path
  still short-circuit before the rapidocr import. One engine serves cls, both
  rec calls and det. `Rec.rec_batch_num` stays 16; the CUDA-or-CPU rebuild,
  `_win_cuda_bins` and the two stderr lines are untouched.
- `groups` is one crop count per photo (sum == crop count, zero allowed);
  `how` is `join` (`_one_time` of the whole slice) or `each` (no string in the
  slice satisfies `_one_time`). Other shapes raise `OcrError`. No new parser.
- A miss crop's string becomes the fast text, `" | "`, and the joined box texts,
  stripped the same way notes already strip a leading separator. A miss crop
  with no boxes keeps its fast text; hit crops keep the fast text unchanged.
- Call sites only: bands `how="join"` with each made list's length, raw one
  group of length 1 per row `how="join"`, `_recover` each pending photo's made
  length `how="each"`. The zip loops in `run` and `_recover` are unchanged.
- `_fake_rapidocr` serves `text_cls`, `text_det` (AssertionError on the fast
  path) and, only when given, `crop_text_regions`.

## Deviations from Plan

**1. [Rule 3 - Blocking] `_recover` stub raises only on pending work, not unconditionally**
- **Found during:** Task 2, run test case 2
- **Issue:** The plan says "Monkeypatch `_raw_crop` and `_recover` to raise
  AssertionError", but `run` calls `_recover(rows)` unconditionally, so an
  always-raising stub fails the run instead of proving recover added no OCR.
- **Fix:** The `_recover` stub asserts no row is still pending (no time, not
  skipped) — the same guarantee, expressed where `_recover` actually early-returns.
- **Files modified:** tests/test_cham.py
- **Commit:** 3fb91a2

## Verification

`uv run --extra dev pytest tests/test_cham.py -q` -> **23 passed** (20 before,
3 new), from the repo root. `ruff check` clean on both files. No photo folder
was read and `kcs cham` was not run.

- Task 1 state (cham.py + fake): 20 passed.
- Task 2 state (3 new tests): 23 passed.

## Self-Check: PASSED

- `src/kcs_cli/cham.py` exists and contains `text_cls`.
- `tests/test_cham.py` contains `text_det`.
- Commits b2c88f2 and 3fb91a2 exist in `git log`.
