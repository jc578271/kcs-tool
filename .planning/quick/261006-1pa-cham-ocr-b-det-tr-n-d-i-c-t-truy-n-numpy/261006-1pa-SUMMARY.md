---
phase: 261006-1pa
plan: 01
subsystem: kcs_cli.cham (TimeMark OCR — crop path)
tags: [ocr, rapidocr, text-rec, batch, numpy, quick-task]
status: complete
requires:
  - rapidocr>=3.9.2,<3.10 (installed: engine.text_rec, rapidocr.ch_ppocr_rec.TextRecInput)
  - numpy
  - pymupdf
provides:
  - "recognize_pngs takes a list of BGR uint8 arrays and returns one string per array, index aligned"
  - "PP-OCRv6_det is never run on cham crops; the engine object is never called"
  - "one engine.text_rec call per pass, chunked by the installed recognizer at Rec.rec_batch_num 16"
  - "crop helpers (_save_crop/_band_crops/_render/_raw_crop) return in-memory BGR arrays; no crop PNG and no temp directory"
affects:
  - src/kcs_cli/cham.py (recognize_pngs, _bgr, _save_crop, _band_crops, _render, _raw_crop, _recover, run)
  - tests/test_cham.py
tech-stack:
  added: []
  patterns:
    - "TextRecInput(img=[...ndarray], return_word_box=False) -> engine.text_rec -> result.txts in input order"
    - "PyMuPDF samples are RGB; _bgr copies to an owned contiguous (h, w, 3) BGR array before the document closes"
key-files:
  created: []
  modified:
    - src/kcs_cli/cham.py
    - tests/test_cham.py
decisions:
  - "Skip det and cls entirely on the crop path: the crops are already bands, so text_rec is called directly. The 180-degree cls rotation is dropped; the plan accepts that."
  - "Batch size is set on the engine construct params (Rec.rec_batch_num: 16), so the installed TextRecognizer does the chunking. No second batch loop was written."
  - "recognize_pngs keeps its name (the existing monkeypatch in run's tests binds to it) but changes contract from path -> dict to array list -> string list."
  - "str and Path are rejected with OcrError before text_rec (T-261006-01); only ndarray crops reach the recognizer, whose loader never fetches a URL."
metrics:
  duration: "~25 min"
  completed: "2026-10-06"
  tasks_completed: 2
  tasks_total: 2
  commits: 2
  plan_head_before: 791ab4341dbd8343ed72975fbc15c8e6027f527a
  plan_head_after: e2db9ba1e763fc60c2140f657adb399fc08432f7
actuals:
  tokens: 4303
  tasks: 2
  commits: 2
---

# Quick Task 261006-1pa: chạm OCR — bỏ det, trả ndarray, truyền NumPy — Summary

`kcs cham` no longer writes a PNG per crop nor runs detection on each one: the band, raw and recover crops stay in RAM as BGR NumPy arrays and reach RapidOCR through a single `engine.text_rec` call, which the installed recognizer chunks at 16.

## Tasks

| # | Task | Status | Commit |
|---|------|--------|--------|
| 1 | Pass BGR crops to one text_rec call (tracer) | done | `5f262bf` |
| 2 | Lock batch order on the fake recognizer | done | `e2db9ba` |

## Task 1 — in-memory crops, one text_rec (done)

`src/kcs_cli/cham.py`:

- `recognize_pngs(crops) -> list`. The empty-list return is still the first thing after the input scan and still precedes every rapidocr import, so `recognize_pngs([]) == []` never imports the package. `str`/`Path` entries raise `OcrError` before anything else; the URL branch and the per-path loop are gone.
- `from rapidocr.ch_ppocr_rec import TextRecInput` sits next to the `RapidOCR` import, inside the function.
- Model paths, `use_cuda = "CUDAExecutionProvider" in onnxruntime.get_available_providers()`, `_win_cuda_bins()`, the CPU rebuild and the exact same two stderr lines are unchanged. `Det.model_path` and `Cls.model_path` stay in params (the constructor still builds those modules; nothing calls them).
- `"Rec.rec_batch_num": 16` is added to the construct params, so the recognizer that the installed package builds slices the batch itself.
- One call: `engine.text_rec(TextRecInput(img=crops, return_word_box=False))`, wrapped in `OcrError` exactly like the old per-path call. `result.txts` is returned as a list, index aligned; a missing/empty `txts` yields one empty string per input. No join at this level.
- New `_bgr(pix)`: `np.frombuffer(pix.samples).reshape(h, w, n)` then `np.ascontiguousarray(rgb[:, :, 2::-1])` — an owned contiguous BGR copy, taken before the document closes. No cv2 import.
- `_save_crop(pix, x0, y0, x1, y1)` dropped `dest`; the too-small branch still returns `None`, otherwise the rendered BGR array. `_band_crops(jpg)` dropped `work`/`stem` and returns arrays. `_render(pix, height, pad=28)` and `_raw_crop(jpg)` dropped `dest` and return arrays. Scale, pad and clip numbers are unchanged.
- `run` and `_recover` no longer create a directory: `tempfile` and `shutil` imports were removed with them. Band crops are flattened in row order into one `recognize_pngs` call and zipped back by an offset; same for the raw strip and for `_recover`'s up-to-six crops. The `break` inside `_recover` is still after recognition, on the first crop whose text parses as exactly one time — later crops and later photos are still recognized.
- `_clock_pixmap`, `_mask_pixmap`, `_bands`, `_unique_times`, `_one_time`, `_win_cuda_bins`, the provider prints and the CSV writers are untouched.

`tests/test_cham.py`: `_fake_rapidocr` grew a `text_rec` that records the `TextRecInput` it receives, a `FakeResult(txts)` and a registered `rapidocr.ch_ppocr_rec` module (otherwise the in-function import loads the real package). `__call__` on the fake engine raises. `texts` defaults to `("07:01",)`, repeated once per image. The two provider tests now pass one `np.zeros((8, 8, 3), dtype=np.uint8)` instead of a `.png` path and assert `got == ["07:01"]`; the empty test asserts `== []`.

## Task 2 — batch order locked (done)

Three tests added, all on the fake engine, none pointing at a day directory:

- `test_recognize_pngs_batches_once_and_keeps_order` — two arrays of different shapes; asserts `len(rec) == 1`, `rec[0].return_word_box is False`, `len(rec[0].img) == 2`, both entries `ndarray`, `calls[0]["Rec.rec_batch_num"] == 16`, and `got == ["aa", "bb"]`. The fake engine's raising `__call__` covers "the engine object itself was not called".
- `test_bgr_helper_reverses_channels_into_an_owned_array` — `_bgr` on a two-pixel RGB stub is `[[[3,2,1],[6,5,4]]]` and C-contiguous.
- `test_recognize_pngs_refuses_a_str_or_path_before_the_engine` — both `"one.png"` and `Path("one.png")` raise `OcrError`.

## Deviations from Plan

**1. [Rule 2 - Missing critical coverage] Two extra guards on the new code path**
- **Found during:** Task 2
- **Issue:** The plan's task 2 asks for exactly one test (batch order). The fake recognizer never inspects pixel order, so a channel-swap bug in `_bgr` — the one silent failure the plan itself warns about ("the array must already be BGR or the glyphs change") — would pass every test. The `str`/`Path` rejection is the T-261006-01 mitigation and had no lock either.
- **Fix:** Added `test_bgr_helper_reverses_channels_into_an_owned_array` and `test_recognize_pngs_refuses_a_str_or_path_before_the_engine`. No production code changed.
- **Files modified:** tests/test_cham.py
- **Commit:** `e2db9ba`

**2. [Rule 3 - Blocking] `_spy` return type aligned with the new contract**
- **Found during:** Task 1
- **Issue:** `_spy` monkeypatches `recognize_pngs` and returned `{}`. With the contract now `list`, a future test that exercises `run` with rows would slice a dict.
- **Fix:** `return {}` -> `return []`. No test asserted the old value; both `run` tests short-circuit before recognition.
- **Files modified:** tests/test_cham.py
- **Commit:** `5f262bf`

## Verification

- `uv run --extra dev pytest tests/test_cham.py -q` → **20 passed** (was 17; +3 new).
- Mutation check (temporary, reverted with `git checkout -- src/kcs_cli/cham.py`): replacing the single `text_rec` with a per-crop loop makes `test_recognize_pngs_batches_once_and_keeps_order` fail with `assert 2 == 1` — the batch assertion binds.
- `uv run --extra dev ruff check src/kcs_cli/cham.py tests/test_cham.py` → All checks passed.
- `grep -n "tempfile\|shutil\|mkdtemp\|rmtree" src/kcs_cli/cham.py` → no matches.
- No photo folder was opened, `kcs cham` was not run, no process was killed, no rec ONNX session was loaded.

## Known Stubs

None. No placeholder, no hardcoded empty result, no unwired data source was introduced.

## Threat Flags

No new trust surface. The crop arrays are in-process pixels. T-261006-01 is implemented (str/Path rejected before `text_rec`; the engine object, whose `LoadImage` would fetch a URL, is never called) and now locked by a test. T-261006-02 is implemented (arrays returned, no PNG written, no temp directory created). T-261006-SC accepted — no package was installed or changed.

## Self-Check: PASSED

- `src/kcs_cli/cham.py` modified — FOUND
- `tests/test_cham.py` modified — FOUND
- commit `5f262bf` — FOUND
- commit `e2db9ba` — FOUND
- `recognize_pngs` calls `engine.text_rec` once, `Rec.rec_batch_num` 16 — FOUND
- `uv run --extra dev pytest tests/test_cham.py -q` → 20 passed — FOUND
- no crop PNG written, no temp directory — FOUND (no `tempfile`/`shutil` references remain)
