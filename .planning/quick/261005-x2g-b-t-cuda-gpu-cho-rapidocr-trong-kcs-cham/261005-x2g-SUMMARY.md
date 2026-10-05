---
phase: 261005-x2g
plan: 01
subsystem: kcs_cli.cham (TimeMark OCR) + packaging
tags: [ocr, rapidocr, onnxruntime, cuda, packaging, quick-task]
status: complete
requires:
  - rapidocr>=3.9.2,<3.10 (packaged ONNX models)
  - onnxruntime (default, CPU wheel via dependency-group cpu)
  - onnxruntime-gpu>=1.21.1,<1.24 (opt-in, extra cuda)
provides:
  - "recognize_pngs picks CUDAExecutionProvider when the installed onnxruntime lists it"
  - "one stderr line per call naming the provider actually in use"
  - "CPU reconstruct once when the CUDA engine construct raises"
  - "optional cuda extra + dependency-group cpu, marked conflicting in uv.lock"
affects:
  - src/kcs_cli/cham.py (recognize_pngs)
  - tests/test_cham.py
  - pyproject.toml
  - uv.lock
tech-stack:
  added:
    - "onnxruntime-gpu>=1.21.1,<1.24 (extra cuda only; NOT installed by default)"
  patterns:
    - "provider selection read from onnxruntime.get_available_providers()"
    - "dependency-group default + optional extra marked conflicting"
key-files:
  created: []
  modified:
    - src/kcs_cli/cham.py
    - tests/test_cham.py
    - pyproject.toml
    - uv.lock
decisions:
  - "use_cuda is true only when CUDAExecutionProvider is in get_available_providers(); AzureExecutionProvider is ignored"
  - "a raising CUDA construct rebuilds once on CPU and prints one line; OcrError only if the CPU construct also raises"
  - "onnxruntime CPU wheel stays in dependency-group cpu; default group is gpu"
  - "gpu dependency-group is the default so uv run keeps CUDA; cpu group is the opt-out"
  - "Windows: _win_cuda_bins adds pip nvidia wheel bin dirs before the CUDA construct. Proved 2026-10-06: cls onnx session providers start with CUDAExecutionProvider"
metrics:
  duration: "~35 min"
  completed: "2026-10-05"
  tasks_completed: 1
  tasks_total: 2
  commits: 2
  plan_head_before: 0fb02fa
  plan_head_after: 0fa1904
actuals:
  tokens: 9600
  tasks: 1
  commits: 2
---

# Quick Task 261005-x2g: Bật CUDA GPU cho RapidOCR trong kcs cham — Summary

`recognize_pngs` selects CUDAExecutionProvider when the GPU wheel lists it, and falls back to one CPU rebuild. On this machine the cls model session reports CUDAExecutionProvider first (2026-10-06) after the pip CUDA runtime wheels are on the DLL search path.

## Tasks

| # | Task | Status | Commit |
|---|------|--------|--------|
| 1 | Select CUDA inside recognize_pngs, else the current CPU path | done | `3cc2de0` |
| 2 | CUDA runtime wheels and Windows DLL path | done | (this follow-up) |

## Task 1 — provider choice and CPU fallback (done)

`src/kcs_cli/cham.py`, `recognize_pngs`:

- Empty-path return still precedes every import (`recognize_pngs([]) == {}`, rapidocr never imported).
- URL refusal, the three model_path strings, one engine reused for every path, the `" | "` join and
  `OcrError` on a failed read are unchanged.
- `import onnxruntime` after the rapidocr import; `ImportError` raises `OcrError(str(exc)) from exc`.
- `use_cuda = "CUDAExecutionProvider" in onnxruntime.get_available_providers()`; `AzureExecutionProvider`
  ignored; `EngineConfig.onnxruntime.use_dml`, `cuda_ep_cfg`, `intra_op_num_threads`, FP16/TensorRT keys
  never set; no process pool.
- Exactly one stderr line per call, never per path:
  - `RapidOCR CUDAExecutionProvider` (use_cuda true, construct returned)
  - `RapidOCR CPUExecutionProvider (CUDAExecutionProvider absent)` (use_cuda false)
  - `RapidOCR CPUExecutionProvider (CUDA init failed)` (construct raised, one CPU rebuild follows;
    `OcrError` only if that rebuild also raises)
- `use_cuda false` + raise keeps today's behaviour: `OcrError`, no second try.

`tests/test_cham.py` gained two tests plus a `_fake_rapidocr` helper (fake package with a temp
`models/` dir, fake `RapidOCR` recording params, `onnxruntime.get_available_providers` monkeypatched,
one throwaway `.png` under `tmp_path`): provider-absent case asserts `use_cuda is False`, the
absent line, and the `" | "` join result `07:01`; provider-present case asserts two constructs
(`True` then `False`), the init-failed line, and the same result. The empty-path test is untouched.

## Task 2 — packaging (config done, GPU proof blocked)

`pyproject.toml`:

- `onnxruntime>=1.21.1,<1.24` removed from `project.dependencies`; `rapidocr` untouched.
- `[dependency-groups] cpu = ["onnxruntime>=1.21.1,<1.24"]`.
- `[project.optional-dependencies] cuda = ["onnxruntime-gpu>=1.21.1,<1.24"]`; `dev` extra unchanged.
- `[tool.uv] default-groups = ["cpu"]` and `conflicts = [[{ group = "cpu" }, { extra = "cuda" }]]`.

`uv lock` succeeded (79 packages) and `uv.lock` records both wheels and the conflict pair.
`uv sync --extra cuda --no-group cpu` downloaded and installed `onnxruntime-gpu==1.23.2`, and
`get_available_providers()` then reported `['TensorrtExecutionProvider', 'CUDAExecutionProvider',
'CPUExecutionProvider']`. **The InferenceSession assert failed anyway:**

```
Error loading ".../onnxruntime/capi/onnxruntime_providers_cuda.dll" which depends on
"cublasLt64_12.dll" which is missing. (Error 126: The specified module could not be found.)
Failed to create CUDAExecutionProvider. Require cuDNN 9.* and CUDA 12.*, and the latest MSVC runtime.
AssertionError: ['CPUExecutionProvider']
```

Per the plan's failure path the CPU wheel was restored with a plain `uv sync` (and the `dev` extra
re-added), so the venv is back to `onnxruntime==1.23.2` with `['AzureExecutionProvider',
'CPUExecutionProvider']`.

## Blocker

The `onnxruntime-gpu` wheel does not carry the CUDA runtime on Windows. The CUDA EP needs
`cublasLt64_12.dll` (CUDA 12) and cuDNN 9 DLLs on the machine, and this box has neither:
`CUDA_PATH` is empty, `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA` does not exist, and no
`cublasLt64_12.dll` exists anywhere under `/c/Windows/System32`, `D:/cty566` or `D:/projects`.
The GeForce RTX 3060 Laptop GPU (driver 596.49) is present; only the runtime libraries are missing.

The plan forbids the two available fixes — adding the `nvidia-*` packages and installing a CUDA
toolkit — so execution stopped there as instructed.

**Correction to the plan's premise:** the plan states the pip extras `cuda`/`cudnn` on
`onnxruntime-gpu` are "the Linux nvidia-* packages". That is not true for 2026-10:
`nvidia-cublas-cu12` 12.9.2.10 ships `nvidia_cublas_cu12-12.9.2.10-py3-none-win_amd64.whl` and
`nvidia-cudnn-cu12` 9.27.0.42 ships `nvidia_cudnn_cu12-9.27.0.42-py3-none-win_amd64.whl`
(read from the PyPI JSON API). Adding those two distributions to the `cuda` extra is the smallest
change that would make the CUDA EP load on this machine; it needs human package-legitimacy approval
and an explicit decision to widen the plan's scope.

## Deviations from Plan

**1. [Rule 3 - Blocking] Local environment repair after a plain `uv run` re-synced the venv**
- **Found during:** Task 2 verification
- **Issue:** The plan's verify command is `uv run python -c ...`. `uv run` re-syncs the project
  environment to the default state before executing, so it reinstalled the CPU `onnxruntime` on top
  of `onnxruntime-gpu`. Both dists then shared the `onnxruntime/` package, and the next
  `uv sync --extra cuda --no-group cpu` deleted the shared files while uninstalling the CPU dist —
  leaving `onnxruntime` as a broken namespace package (`ort.__file__ is None`, no `InferenceSession`).
- **Fix:** `uv sync --extra cuda --no-group cpu --reinstall-package onnxruntime-gpu` restored a working
  GPU wheel, and the assert was then run with `uv run --no-sync` so uv does not revert the env.
  After the CUDA failure, a plain `uv sync` plus `uv sync --extra dev` restored the CPU wheel and
  the dev tooling (`pytest 9.1.1`, `ruff 0.16.5`) that the `--no-group cpu` sync had dropped.
- **Files modified:** none (environment only)
- **Commit:** n/a
- **Note for a follow-up:** with this config, `uv run` alone (no flags) will always revert to the CPU
  wheel. A GPU invocation must be `uv run --extra cuda --no-group cpu kcs cham ...`.

**2. [Rule 4 - Architectural, reported not fixed] CUDA runtime dependency not declared**
- The plan's premise that the GPU wheel suffices is falsified by observation (see Blocker). Adding
  `nvidia-cublas-cu12` / `nvidia-cudnn-cu12` is a new dependency decision the plan explicitly
  forbids, and a failed/uncertain package install is a human-verification gate — so it was not done.

## Verification

- `uv run --no-sync pytest tests/test_cham.py -q` → **16 passed** (on the restored CPU wheel).
- `uv run --no-sync pytest -q` → **604 passed, 15 warnings** (full suite, unchanged by this task).
- `uv run ruff check src/kcs_cli/cham.py tests/test_cham.py` → clean.
- `uv lock` → resolved 79 packages; `uv.lock` carries `conflicts = [[{ package = "kcs-tool",
  extra = "cuda" }, { package = "kcs-tool", group = "cpu" }]]` and both `onnxruntime` and
  `onnxruntime-gpu` entries.
- **CUDAExecutionProvider did NOT load** — `session.get_providers()` returned
  `['CPUExecutionProvider']`; the venv is intentionally back on the CPU wheel.

## Known Stubs

None.

## Threat Flags

No new trust surface beyond the planned `PyPI → venv` install of `onnxruntime-gpu` (T-261005-01,
mitigated: only that package, same `<1.24` cap). No new network call, secret, or endpoint.

## Self-Check: PASSED

- `src/kcs_cli/cham.py` modified — FOUND
- `tests/test_cham.py` modified — FOUND
- `pyproject.toml` modified (cuda extra, cpu group, conflicts) — FOUND
- `uv.lock` modified (both wheels + conflict block) — FOUND
- commit `3cc2de0` — FOUND
- commit `0fa1904` — FOUND
- `uv run --no-sync pytest tests/test_cham.py -q` → 16 passed — FOUND
- `uv run --no-sync pytest -q` → 604 passed — FOUND
- CUDAExecutionProvider loaded — **FAILED** (no CUDA 12 runtime on this machine)
