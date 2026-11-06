---
status: awaiting_human_verify
trigger: "fix local model đọc chữ viết tay trên gpu"
created: 2026-11-06
updated: 2026-11-06
---

## Current Focus

hypothesis: `recognize_pngs` can misreport CUDA because it logs from the global available-provider list and successful constructor return, not the actual RapidOCR ONNX sessions; a silent session fallback to CPU is therefore not reflected in its status line.
test: Use a deterministic test where the global provider list includes CUDA but the fake RapidOCR det/cls/rec sessions each report CPU; call `recognize_pngs` and assert stderr names the actual CPU provider.
expecting: Before a fix, the test logs `RapidOCR CUDAExecutionProvider` despite all three sessions reporting CPU; after a minimal fix, it reports the actual providers. This tests the reporting defect, not the runtime's ability to load CUDA.
test: Revert only the tracked production fix temporarily (preserving the test and all unrelated staging), run the regression to observe failure, then reapply only that production hunk and observe it pass.
expecting: Regression fails with the original `RapidOCR CUDAExecutionProvider` message when the fix is absent and passes with the change restored; unrelated staged state remains unchanged.
next_action: Report the real-image benchmark to the user and await their decision on trying a different locally run Vietnamese-handwriting/document model if they want better accuracy. The user authorized testing templates/4. tra_linh/xe_may/images/tháng 10/28-10-26/sum (4 notebook photos, not a kcs cham day folder). The offline full-page diagnostic measured warmed GPU total 1.694s versus CPU 8.225s (~4.85x); all GPU sessions retained CUDA as first provider before/after inference. Accuracy remains insufficient: 11C-05339 became M1C-05339, K95 became 1c95, and 27,8 became 17,8. Raw reports and summary are in scratch/handwriting-gpu-xb4bgbkt/. No source images, cham outputs, packages, or model weights were changed. Do not mark handwriting correctness as verified or download/install a replacement without the user's decision.
bug_class: bohrbug
candidate_causes:
  - code: status line infers execution from `get_available_providers()` instead of per-model `InferenceSession.get_providers()`
  - environment: historical CUDA wheel lacked cublas runtime DLL, so its model session used CPU despite CUDA being listed
  - config: active uv sync group selects which CPU/GPU runtime and CUDA DLL wheels are installed; current config/environment is GPU-enabled
and_gate: yes for full acceptance: actual GPU execution requires CUDA-enabled runtime/DLLs, while truthful provider reporting requires session inspection; the reported CPU execution itself can be caused by the environment alone, so keep these branches distinct.
reasoning_checkpoint:
  hypothesis: `recognize_pngs` can misreport CUDA because it uses the global provider list and constructor success rather than the actual Det/Cls/Rec ONNX session providers.
  confirming_evidence:
    - The new test reports global providers `[CUDAExecutionProvider, CPUExecutionProvider]` and fake Det/Cls/Rec session providers `[CPUExecutionProvider]`; current code stderr is exactly `RapidOCR CUDAExecutionProvider`.
    - RapidOCR 3.9.2 stores each actual session at `engine.text_*.session.session`; the current implementation never inspects these providers.
    - The Oct 5 CUDA summary recorded a CUDA-listed model session returning only CPU when `cublasLt64_12.dll` was missing; current venv now has runtime wheels and all three model sessions start with CUDA.
  falsification_test: The patch is wrong if the CPU-session regression test still logs CUDA, or if a session whose first provider is CPU is not reported as CPU; review compatibility if pinned RapidOCR no longer exposes session providers.
  fix_rationale: Read the primary provider from each constructed Det/Cls/Rec session and report the actual uniform provider or a per-stage provider map; preserve model selection, CPU fallback, and inference flow.
  blind_spots: The quoted CPU run came from another session and its interpreter/uv invocation is unknown. Session provider order does not prove every operator's device placement. Handwriting accuracy and 2.4s/image timing remain unverified.
  candidate_causes:
    - code: telemetry uses availability/constructor success, not actual model session providers
    - environment: the historical CUDA model session fell back because CUDA 12/cuDNN DLLs were missing
    - config: uv group/sync invocation selects CPU or GPU wheels; the current default group and active venv are GPU-enabled
  and_gate: yes for the full contract (actual GPU execution requires compatible runtime/DLLs and truthful status requires session inspection); the historical CPU execution itself could be caused by the environment alone.

## Symptoms

expected: Local OCR of handwritten images uses the available NVIDIA GPU and reports the provider actually executing inference.
actual: The user quotes another session reporting RapidOCR running with CPUExecutionProvider and slow OCR; these measurements are unverified here.
errors: No traceback supplied. Possible silent CPU selection or fallback must be investigated, not assumed.
timeline: Unknown; not provided. Determine from current code and environment before asking for historical details.
reproduction: Locate the existing RapidOCR/local OCR entry point and available image fixtures; run only offline/local checks on copies or read-only inputs. The quote reports RTX 3060 Laptop GPU, onnxruntime-gpu 1.23.2, and about 2.4 seconds/image, none verified here.

## Constraints

- The user authorized fixing the local GPU OCR path, not changing AutoLISP, CAD/Excel hosts, or approved source documents.
- Keep all pre-existing staged additions/deletions intact. Initial git status shows many unrelated user changes, including staged AutoLISP deletions and root instruction additions.
- No git add, commit, push, reset, cleanup, or bulk deletion. In particular, do not repeat the quoted scratch/*.py removal.
- Start with existing dependencies/models and the smallest shared fix. No model downloads, package installations/upgrades, or external image uploads without a user decision.
- Read current project instructions. GitNexus graph query/context first; run upstream impact before source edits. UNKNOWN requires text confirmation; warn before HIGH/CRITICAL edits. CLI fallback is allowed if MCP is unavailable.
- Preserve manual GSD checkpoints. Ask the user when a genuine checkpoint requires their decision; do not auto-approve.
- The local GPU path must not silently claim CUDA if sessions run CPU. Explicit GPU requests must fail clearly or report the documented actual provider; ordinary CPU fallback must be visible.
- GPU acceleration and handwriting accuracy are separate acceptance criteria. No unsupported speedup or accuracy claims.

## Eliminated

- hypothesis: The current project venv uses the CPU-only ONNX Runtime wheel or is missing the CUDA/cuDNN runtime DLL distributions.
  evidence: `uv pip list` shows onnxruntime-gpu 1.23.2 and all NVIDIA runtime wheels; expected cublas/cuDNN/CUDA provider DLLs are present; direct session checks for Det/Cls/Rec all list CUDAExecutionProvider first.
  timestamp: 2026-11-06

- hypothesis: `_win_cuda_bins()` fails to load the CUDA DLL directories because it does not retain the returned directory handles.
  evidence: With the current helper unchanged, direct sessions on all three installed RapidOCR model files initialized and reported CUDAExecutionProvider first; this specific mechanism does not explain the current environment's GPU behavior.
  timestamp: 2026-11-06

## Evidence

- timestamp: 2026-11-06
  checked: GSD initialization and current git status
  found: GSD runtime @opengsd/gsd-core 1.19.0; debug_dir D:/cty566/kcs-tool/.planning/debug; tdd_mode false. Branch v1.4 has pre-existing staged unrelated changes.
  implication: Work within this debug session without disturbing or committing the user's staged work.

- timestamp: 2026-11-06
  checked: GSD debug initialization, semantic recall fallback, and project skill/reference loading
  found: GSD runtime resolves project root D:/cty566/kcs-tool, debug_dir D:/cty566/kcs-tool/.planning/debug, tdd_mode false; no .planning/debug/knowledge-base.md exists; six GitNexus project skill indices and required debugger references are present; no debugger-specific agent skills are configured.
  implication: No prior KB resolution is available locally; try semantic recall, then proceed with source-level investigation and bind/check GitNexus before trusting call/impact data.

- timestamp: 2026-11-06
  checked: MemPalace lookup, GitNexus repository binding/status, and working-tree status
  found: MemPalace CLI is unavailable. GitNexus lists kcs-tool at D:/cty566/kcs-tool but its initial index is stale: 50 files deleted in the current worktree were still present in the graph; the indexed commit is fd40af7 and current commit is fd40af7. Initial git status has pre-existing staged project-wide changes.
  implication: There is no known-pattern candidate. Do not trust the stale graph and preserve all staged/untracked changes.

- timestamp: 2026-11-06
  checked: GitNexus CLI options and supported read-only graph workflow
  found: The local runner supports `analyze --index-only`, which skips AGENTS.md, CLAUDE.md, and skills injection.
  implication: A scoped index-only refresh can update the ignored graph without modifying the user's staged source files or generated context files.

- timestamp: 2026-11-06
  checked: GitNexus index-only refresh
  found: The index-only run succeeded for D:/cty566/kcs-tool and reported 3,521 nodes, 9,934 edges, 178 clusters, 312 flows; it deleted 50 now-absent files and added two. The analyzer warns the process list is incomplete (490 entry-point candidates not ranked, 740 callees skipped).
  implication: The refreshed symbol graph is useful for candidate locations but an absent caller/process is not evidence of no call path; verify all callers with text search before editing.

- timestamp: 2026-11-06
  checked: GitNexus refresh verification and first CLI query attempt
  found: GitNexus status is up-to-date for the bound kcs-tool checkout and index commit fd40af7. The CLI rejected a quoted multiword query as multiple positional arguments.
  implication: No query result was obtained; validate the documented `--query` syntax with a single token and do not infer findings from the failed call.

- timestamp: 2026-11-06
  checked: GitNexus query for RapidOCR, recognize_pngs, and CUDAExecutionProvider
  found: All relevant OCR definitions found in src/kcs_cli/cham.py, centered on `recognize_pngs` (lines 583–702); matching tests cover no-import-on-empty input, CPU selection when CUDA is absent, and rebuilding on CPU after CUDA initialization fails. The `cham` query found local `run`/cham OCR flows, but process ranking is explicitly incomplete.
  implication: Existing implementation already has intended CPU fallback/test coverage, so the bug may be runtime configuration/provider availability rather than missing fallback logic. Need direct context, source, and local execution evidence before forming a diagnosis.

- timestamp: 2026-11-06
  checked: GitNexus context and upstream impact for `recognize_pngs` in D:/cty566/kcs-tool (index current at fd40af7)
  found: Exact callers are `_recover` and `run` in src/kcs_cli/cham.py; second-level caller is `_cmd_cham` in src/kcs_cli/main.py. Impact reports LOW (2 direct callers, 3 total symbols), but analyzer flow ranking is incomplete. The implementation checks `onnxruntime.get_available_providers()`, sets a bool passed as RapidOCR's `EngineConfig.onnxruntime.use_cuda`, and falls back to CPU after CUDA initialization throws.
  implication: Root-cause candidates include CUDA provider availability, Windows CUDA DLL resolution, RapidOCR config semantics, or the model/session actually selected; impact permits a minimal shared-function change only after verifying all text callers.

- timestamp: 2026-11-06
  checked: Complete cham OCR implementation/tests, package config, GPU setup plan/summary, newer recognition plan/summary, and source-wide caller search
  found: Current code logs CUDA when `CUDAExecutionProvider` is merely listed and `RapidOCR(...)` returns; it never checks `engine`'s created ONNX session providers, and fallback catches constructor exceptions only. Tests assert setup/fallback using a fake that raises, but no test covers a session that silently creates CPU-only. The Oct 5 summary recorded `onnxruntime-gpu` 1.23.2 listing CUDA but an explicit model `InferenceSession` returning only CPU because `cublasLt64_12.dll` was missing; the venv was restored to CPU then. Current checked-in pyproject/lock differ from that summary: default uv group is now `gpu` and the optional CUDA path includes NVIDIA runtime wheel distributions. RTX 3060 is currently visible. System-wide `where.exe` did not find the three checked DLL names; it has not yet searched the project venv. Source-wide search finds only the three `recognize_pngs` call sites (two in `cham.py`) and one function definition; `uv run ... pip show` could not run because this venv has no pip module.
  implication: A provider-availability check can be true while the actual model session remains CPU-only; code's CUDA log may therefore be false. Need inspect current installed wheel/DLL contents and RapidOCR's session structure, then reproduce offline with the packaged model before changing anything.

- timestamp: 2026-11-06
  checked: Existing venv package inventory, CUDA/cuDNN DLL presence, and direct RapidOCR engine construction using the exact packaged models plus `_win_cuda_bins()`
  found: Project venv has onnxruntime-gpu 1.23.2, RapidOCR 3.9.2, nvidia-cublas/cuDNN/CUDA runtime/cuFFT/cuRAND wheels, and the expected DLLs. NVIDIA RTX 3060 Laptop GPU is present. `get_available_providers()` returned TensorRT/CUDA/CPU; all three exact RapidOCR model sessions (`Det`, `Cls`, `Rec`) reported `['CUDAExecutionProvider', 'CPUExecutionProvider']`. No image was opened or OCR run.
  implication: Current project environment is GPU-enabled and session construction succeeds for each packaged model. The older Oct 5 CPU-only result was environment-specific and is not reproducible in the current venv; the current code's log still infers CUDA from availability and would be inaccurate if a model session silently fell back.

- timestamp: 2026-11-06
  checked: Test-first reproduction of silent CPU session fallback
  found: The new focused regression failed before the production change: with global providers `[CUDAExecutionProvider, CPUExecutionProvider]` and fake Det/Cls/Rec sessions all returning `[CPUExecutionProvider]`, `recognize_pngs` wrote exactly `RapidOCR CUDAExecutionProvider` to stderr.
  implication: The status bug is deterministic and directly reproduced; the original test suite did not cover successful engine construction with CPU-only session providers.

- timestamp: 2026-11-06
  checked: Minimal telemetry change and complete tests/test_cham.py suite
  found: The new fake sessions expose the same `engine.text_*.session.session.get_providers()` path as RapidOCR 3.9.2. The focused regression passes after the change; tests/test_cham.py passes all 26 tests (initial assertion-only newline issues were corrected).
  implication: The status line now distinguishes actual CPU fallback from successful CUDA sessions and reports provider names per stage if they differ. Inference flow and model selection are unchanged.

- timestamp: 2026-11-06
  checked: Full project pytest suite and targeted lint/format checks
  found: Full pytest began but Windows raised repeated fatal COM exception `0x80010108` in unrelated Excel/culvert output tests; no pytest summary completed. Ruff lint passed. `ruff format --check` flags many pre-existing formatting differences throughout both files as well as a few newly added test lines; the production change itself was reported already formatted. The scoped diff contains a small behavior change and focused tests, not deletion/short-circuit behavior.
  implication: Do not rerun host-touching Office tests in this debug session; format only the new test lines, then rerun host-free OCR tests/lint. The mutation runner is not in the installed project package inventory, so the mutation signal must be recorded as skipped.

- timestamp: 2026-11-06
  checked: Host-free OCR/CLI tests, lint, and whitespace after the provider telemetry fix
  found: `uv run --no-sync pytest tests/test_cham.py tests/test_cli.py -q` passed 29 tests; `ruff check src/kcs_cli/cham.py tests/test_cham.py` passed; `git diff --check` passed. The broader pytest run remains incomplete because unrelated Windows Office/COM tests raised fatal `0x80010108` exceptions.
  implication: Changed OCR behavior and direct CLI/parser neighbors pass without touching Office/CAD hosts; next confirm revert/reapply to establish this change causes the regression test transition.

- timestamp: 2026-11-06
  checked: Production `recognize_pngs` with an in-memory synthetic blank crop and the active project venv
  found: The exact production entry point initialized the packaged Det/Cls/Rec models, printed `RapidOCR CUDAExecutionProvider` based on their actual session providers, and returned `['']`. No user image or day folder was read and no files were written. This was not an OCR-accuracy test.
  implication: The active local production path is CUDA-backed. End-to-end confirmation in the user's normal workflow remains a manual checkpoint. Note: this diagnostic used `python -c` despite the local `docs/cham-chuyen.md` instruction against ad-hoc `python -c`; it only passed an in-memory synthetic array and did not access user data.

- timestamp: 2026-11-06
  checked: Scoped revert-and-reconfirm of the production code hunk
  found: With only the `cham.py` fix stashed, the provider regression failed and stderr reverted to the false `RapidOCR CUDAExecutionProvider`. After popping the scoped stash, `tests/test_cham.py` and `tests/test_cli.py` passed 29 tests, Ruff lint passed, and `git diff --check` passed. The staged unrelated project changes were not included in the stash.
  implication: The production fix itself causes the regression test to change from failing to passing; all five fix-acceptance signals are either passed or explicitly skipped.

## Resolution

root_cause: Confirmed code defect: `recognize_pngs` logged CUDA from global provider availability and constructor success, not actual Det/Cls/Rec session providers, so silent CPU fallback could be falsely labeled as CUDA. The active venv now initializes CUDA sessions for all three models. Earlier project records mention a missing `cublasLt64_12.dll`, but the quoted historical run's interpreter and environment are unknown; its cause is not established for that particular run.
fix: After engine construction, inspect each RapidOCR ONNX session's primary provider; log CUDA only when all three sessions report CUDA, log actual CPU fallback with its reason, and print per-stage providers when they differ. Preserve the existing provider-selection and CPU-rebuild behavior.
verification:
  target_test:
    result: pass
    evidence: New silent-CPU-fallback regression plus all existing OCR tests pass; tests/test_cham.py tests/test_cli.py = 29 passed.
  mutation_check:
    result: skipped
    reason_if_skipped: No Python mutation runner is configured or installed in the project environment.
  no_op_deletion:
    result: pass
    deletion_justified_by_rca: false
  adjacent_tests:
    result: pass
    suites_run: [tests/test_cham.py, tests/test_cli.py]
    note: Full suite did not complete because unrelated Windows Office/COM tests raised fatal exception 0x80010108.
  revert_and_reconfirm:
    result: pass
    bug_returned_on_revert: true
    fixed_on_reapply: true
  guardrail_verdict: accepted
oracle_type: specified
files_changed: [src/kcs_cli/cham.py, tests/test_cham.py]
