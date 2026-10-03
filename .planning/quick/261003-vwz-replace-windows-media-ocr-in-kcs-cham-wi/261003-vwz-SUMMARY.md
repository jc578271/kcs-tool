---
phase: 261003-vwz
plan: 01
subsystem: cham-ocr
tags: [rapidocr, onnxruntime, cham, ocr]

requires: []
provides:
  - "recognize_pngs on one local RapidOCR engine pointed at the three packaged ONNX files"
  - "pinned rapidocr>=3.9.2,<3.10 and onnxruntime>=1.21.1,<1.24"
affects: [kcs cham stamp reading]

actuals:
  tokens: 25980
  tasks: 1
  commits: 1

tech-stack:
  added: [rapidocr 3.9.2, onnxruntime 1.23.2]
  patterns:
    - "Lazy-import RapidOCR after the empty-path check"
    - "Det/Rec/Cls model_path set to the wheel's ONNX files so the download branch does not run"

key-files:
  created: []
  modified:
    - pyproject.toml
    - uv.lock
    - src/kcs_cli/cham.py
    - tests/test_cham.py

key-decisions:
  - "One RapidOCR per recognize_pngs call, reused for every path"
  - "Lines joined with ' | '; empty read is an empty string; failure raises OcrError"
  - "http(s) inputs are refused and never passed to the loader"

patterns-established:
  - "Cham OCR stays inside recognize_pngs; callers, time parsing, crops, Excel, and PDF are unchanged"

requirements-completed: []

coverage:
  - id: D1
    description: "recognize_pngs([]) returns {} and does not import rapidocr"
    verification:
      - kind: unit
        ref: "tests/test_cham.py#test_recognize_pngs_empty_does_not_import_rapidocr"
        status: pass
    human_judgment: false
  - id: D2
    description: "Existing cham unit tests still pass without a live engine"
    verification:
      - kind: unit
        ref: "uv run pytest tests/test_cham.py -q"
        status: pass
    human_judgment: false

duration: 9min
completed: 2026-10-03
status: complete
plan_head_before: 0cc4de2e92c8797dc7214f3855da7b26bfa1cabd
plan_head_after: ffdc2d373b727e80176a910cf716151dde492ac3
---

# Phase 261003-vwz Plan 01: Local RapidOCR for cham Summary

**`kcs cham` reads stamp crops with one local RapidOCR engine and the ONNX weights already inside the wheel, instead of a Windows OCR shell batch.**

## Performance

- **Duration:** 9 min
- **Started:** 2026-10-03T16:16:59Z
- **Completed:** 2026-10-03T16:25:45Z
- **Tasks:** 1
- **Files modified:** 4

## Accomplishments

- Replaced the PowerShell `Windows.Media.Ocr` batch in `recognize_pngs` with one `RapidOCR` engine. `Det.model_path`, `Rec.model_path`, and `Cls.model_path` point at `PP-OCRv6_det_small.onnx`, `PP-OCRv6_rec_small.onnx`, and `ch_ppocr_mobile_v2.0_cls_mobile.onnx` inside the installed package.
- Pinned `rapidocr>=3.9.2,<3.10` and `onnxruntime>=1.21.1,<1.24`. `uv lock` recorded rapidocr 3.9.2 and onnxruntime 1.23.2.
- Empty input returns `{}` before the import. Recognition lines are joined with ` | `. Import, constructor, and call failures raise the existing `OcrError`. An http(s) path is refused and is never passed to the loader.

## Task Commits

Each task was committed atomically:

1. **Task 1: Swap cham OCR to local RapidOCR** - `ffdc2d3` (feat)

**Plan metadata:** not committed. This task's constraints say not to commit the summary or STATE.md, and not to update ROADMAP.md.

## Files Created/Modified

- `pyproject.toml` - direct dependencies `rapidocr>=3.9.2,<3.10` and `onnxruntime>=1.21.1,<1.24`
- `uv.lock` - lock from `uv lock`, not hand-edited
- `src/kcs_cli/cham.py` - `recognize_pngs` on local RapidOCR; shell script, `_BATCH`, and `subprocess` removed
- `tests/test_cham.py` - empty-batch test that blocks a `rapidocr` import

## Decisions Made

None - followed plan as specified. `docs/cham-chuyen.md`, Excel, PDF, and the time-parse helpers were not edited.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None. `uv run pytest tests/test_cham.py -q` — 14 passed.

## User Setup Required

None - no external service configuration required. Weights ship inside the rapidocr wheel. Do not download models.

## Next Phase Readiness

`recognize_pngs` still returns path → text. Callers in `run` and `_recover` are unchanged. A live photo batch was not run; the plan forbids a test that constructs the engine or opens an image.

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: pyproject.toml
- FOUND: uv.lock
- FOUND: src/kcs_cli/cham.py
- FOUND: tests/test_cham.py
- FOUND: ffdc2d3
- Pytest: 14 passed (`uv run pytest tests/test_cham.py -q`)
