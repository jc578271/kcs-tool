---
phase: 261006-0vu
plan: 01
subsystem: kcs_cli/cham
tags: [cham, numpy, pixmap, perf]
key-files:
  created: []
  modified:
    - src/kcs_cli/cham.py
    - tests/test_cham.py
decisions:
  - "int16 r/g/b view before any subtract or sum; a uint8 sum/subtract would wrap and change a kept pixel (T-261006-01)"
  - "_clock_pixmap keeps the row-span while-loop, the min/max column crop, pad 36 and every reject threshold; only the per-pixel Python loops became masks"
  - "_mask_pixmap keeps the pill-band merge byte-for-byte and paints ink inside the window before the <=150 px white runs outside it"
  - "The tests' oracles are nested Python loops that call _core/_orange/_card/_white/_ink, never the NumPy masks"
metrics:
  duration: 11 min
  tasks: 2
  commits: 2
  files: 2
  completed: 2026-10-06
status: complete
actuals:
  tokens: 3937
  tasks: 2
  commits: 2
plan_head_before: 85177390de3d0022f05089572b7cf4db40c4773e
plan_head_after: b837d358a5f30a61044e4e8da2a0553ea8b7b366
---

# Quick Task 261006-0vu: Vectorize the cham stamp-pixmap builders

Both stamp-pixmap builders in `kcs_cli/cham.py` now read the pixmap samples
once into an `int16` r/g/b view and decide with NumPy masks instead of walking
every sample in Python; one synthetic test pins their bytes to the predicate
oracles.

## What changed

**`src/kcs_cli/cham.py`** — `import numpy as np`; no other module touched.

- `_clock_pixmap`: the same open/clip (0.42/0.55/0.86)/`Matrix(2, 2)`/`alpha=False`,
  then one `frombuffer` reshape to `(height, width, channels)` with channels 0/1/2
  cast to `int16`. The mask keeps the five `_core` legs (`r > 246`, `g > 246`,
  `b > 240`, `abs(r - g) < 14`, `abs(g - b) < 18`). Row counts are
  `mask.sum(axis=1)` fed to the unchanged span while-loop (start at 12, continue at
  8, strict `>`, reject under 18, pad y by 4). The padded slice is rejected when its
  True count is under 40; `x0`/`x1` are the min/max True column padded by 6 and
  clipped, rejected under 20x16 and when `black * 5 > cw * ch`. The canvas is
  `np.full((ch + 72, cw + 72, 3), 255, uint8)` painted through
  `np.nonzero(crop)` indices, returned as `Pixmap(csRGB, own, ch + 72, dst.tobytes(), False)`.
- `_mask_pixmap`: the same open/clip (0.40 down, 0.78 wide, full bottom)/
  `Matrix(3, 3)`, then four masks with the identical legs (`_orange`, `_card`,
  `_white`, `_ink` blue-or-black). Per row: `flatnonzero` orange columns (skip under
  25), longest card run from mask edge pairs (skip when it is under 80 **and** the
  orange count is under 80), the same leading-prefix `x1` advance over
  card-or-orange-or-ink, `spans[y] = (x0, x1 + 1)`, `windows[y] = (x0, min(width, x0 + 860))`.
  The band-merge block (gap 18, rewrite `a - 6` inclusive to `b + 8` exclusive) is
  byte-for-byte unchanged. Painting: ink columns inside the region first, then every
  white run of at most 150 px, skipping columns inside the half-open region.
- Left in place: `_core`, `_orange`, `_card`, `_white`, `_ink`, `TEMPLATE_LABELS`,
  `_glyphs`, `_read_clock`, the template-label scan, OCR/crop/time/Excel code.
  `pyproject.toml` and `uv.lock` untouched (numpy 2.5.2 already in the venv via shapely).

**`tests/test_cham.py`** — one test, `test_pixmap_masks_match_the_predicate_oracles`,
with two stub pixmaps injected by monkeypatching `cham.pymupdf.open` (real
`pymupdf.Rect`, synthetic `.w/.h/.n/.samples`).

- Clock buffer 80x40 on black: rows 8-29 at 12 clock columns of `(250, 255, 248)`,
  and four row-8 pixels that each miss exactly one leg (`220` blue, `230` green,
  `200` red, `230` blue).
- Mask buffer 1200x40 on `(0, 128, 0)`, row 20 only: a 25-orange run (the exact
  under-25 boundary), the `(89, 89, 119)` sum-297 pixel, two ink pixels, the 90-px
  card run, a 1-px white run inside the window, a 151-px white run, a 10-px white
  run outside the window, and a `(255, 230, 220)` tail.
- Oracles are nested Python loops calling `cham._core` and the four predicates,
  including the same band merge.

## Verification

- `uv run --extra dev pytest tests/test_cham.py -q` → 17 passed (both tasks).
- Full suite `uv run --extra dev pytest -q` → 605 passed, 0 failed, 15 pre-existing warnings.
- `uv run --extra dev ruff check` on both files → clean.
- Sensitivity check (throwaway script, not committed): a deliberately-uint8
  variant of `_mask_pixmap` (no int16 cast) returns different bytes from the
  oracle on this buffer — `abs(240 - 250)` wraps to 246, so the 10-px white run
  outside the window would not be painted (12 black pixels oracle vs 2). The
  clock buffer's `250/255` pair fails the same way. The oracle is non-vacuous.
- `_mask_pixmap`/`_clock_pixmap` have no callers outside `cham.py`.
- No photo folder was read and `kcs cham` was not run.

## Deviations from Plan

None - plan executed exactly as written (no Rule 1-4 deviations, no auth gates).

Process note: the first commit attempt staged both tasks' `cham.py` changes at
once. It was split before continuing — a `git reset --soft` (no `--hard`, no
`clean`, no `stash`) plus a reverted `_mask_pixmap` block produced task 1 as
clock-only, and the mask change was restored for task 2. Each task's commit
matches its own done criteria; both commit hashes above are the final ones.

## Notes for the verifier

- The plan's done criterion "the sum-297 pixel stays white" does not hold for
  the specified buffer: `(89, 89, 119)` satisfies `_ink`'s blue leg
  (`b > 60`, `b > r + 20`, `r < 130`, `g < 170`), so the Python predicate paints
  it too — both implementations agree, and the sum-297 concern is covered by the
  black leg only. The buffer itself was used exactly as planned; the assertion is
  byte-equality with the oracle, which is the authority.
- The int16 requirement is what the test actually locks, through the white leg
  (`abs(r - g)`, `abs(g - b)`) on `(240, 250, 245)`.

## Known Stubs

None — no placeholder, TODO, or unwired data was introduced. No skipped test and
no unrun `<verify>`.

## Threat Flags

None — local pixel math on samples already in the process; no new network, file,
or package surface.

## Self-Check: PASSED

- `src/kcs_cli/cham.py`, `tests/test_cham.py`, this SUMMARY: found.
- Commits `00bc07d`, `b837d35`: found.
- `import numpy as np` present once; `np.frombuffer` twice (one per function).
- `pyproject.toml` and `uv.lock`: unchanged between `8517739` and `b837d35`.

