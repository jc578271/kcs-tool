---
phase: quick-261106-eju
plan: "01"
subsystem: workspaces
tags: [workspace-isolation, cli-mcp-parity, migration, shared-docs]
status: complete
completed: 2026-11-06
requested_planner: sonnet
requested_executor: haiku
actuals:
  tasks: 3
  implementation_commits: 4
provides:
  - Shared CLI/core/MCP workspace selection and contained runtime paths
  - Byte-preserving relocation of project data and legacy artifacts
  - Reusable domain guides and canonical Antigravity workspace routing
key-files:
  created: [src/kcs_core/workspace.py, tests/test_workspaces.py, README.md, docs/nen-duong.md]
  modified: [src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, src/kcs_core/dossier.py, src/kcs_core/template_map.py, GEMINI.md, .claude/CLAUDE.md, .gitignore]
key-decisions:
  - A workspace is a project/job/batch, not a domain category.
  - Select explicitly or infer the containing workspace; never choose a global default project.
  - Preserve historical manifests unchanged and keep _legacy inactive.
  - Preserve non-conflicting supplemental files separately from the original inventory.
requirements-completed: []
---

# Quick 261106-eju — Workspace migration and shared documentation

## Delivered

1. One shared workspace policy for CLI, core and MCP. CLI accepts `--workspace` before the subcommand or infers the containing job from nested cwd. Missing/invalid/conflicting selection fails before job writes. Explicit external workspaces remain supported. No process-global MCP workspace or chdir.
2. Runs and their artifacts stay in their owning workspace; relative inputs have a shared workspace base, while existing custom run outputs remain run-relative. Dossier select/fill use the run-owned template search root, not a global project search. CLI cham sidecars and non-run catalog output are checked without changing OCR/GPU or calculation logic.
3. Real project trees now live under `workspaces/`, with original child names/layouts retained. Old root outputs/runs/scratch/screenshots/logs are preserved under `_legacy/`. Current README, GEMINI, project instructions and domain guides are workspace-independent.

Shared guides: `docs/cham-chuyen.md`, `docs/cong-tron.md`, `docs/cong-hop-hcds.md` (separate cống hộp/HCDS sections), `docs/nen-duong.md`. GEMINI remains the canonical routing table. The README/GEMINI ingest examples include the required station-column and area mapping options; their parser arguments were checked.

## Commits

| Commit | Scope |
|---|---|
| `a147963` | Red workspace-selection test |
| `6ad7ba0` | Workspace-owned run lifecycle and shared CLI/MCP path policy |
| `ad8f4de` | Contained non-run destinations and workspace-owned dossier defaults |
| `d6f95f5` | Data migration integration, generic guides, local sample lookups and explicit-run test fixtures |

Final tracking/docs integration is recorded by the orchestrator after this summary. No push, milestone completion or native-host acceptance is claimed.

## Migration and preservation

Local receipt: `workspaces/_legacy/migration-261106-eju.json` (private/ignored).
Original before-image: `migration-before.json` in this quick directory; it was not replaced by a new baseline.

| Original | Current |
|---|---|
| `templates/` | `workspaces/` — user-performed rename, verified against original hashes |
| `out/` | `workspaces/_legacy/out/` |
| `runs/` | `workspaces/_legacy/runs/` |
| `scratch/` | `workspaces/_legacy/scratch/` |
| `screenshots/` | `workspaces/_legacy/screenshots/` |
| `logs.txt`, `plot.log` | `workspaces/_legacy/logs/` — separately hashed supplemental archival |

Final preservation check: **5,163 original files, 5,819,402,255 bytes**. The 15 historical `run.json` manifests and eight screenshots retain their original bytes. Historical paths, approvals, quantities and hashes were not rebased. Start a new workspace run rather than trying to continue a stale-path archived run.

Five original guides were preserved byte-identically before replacement: domain guides in their owning job's `docs/`, prior GEMINI/project-instruction grounding in `_legacy/docs/shared-guides-before-261106-eju/`. The extra workbook reported after preflight was preserved with separate supplemental metadata, not merged into the original inventory.

The initial failed rename journal remains intact. The user explicitly confirmed the manual rename and authorized preservation of non-conflicting additions before execution continued.

Only inspected generated caches were deleted: tagged pytest/Ruff caches, an empty Playwright output directory, and `.pyc`-only `__pycache__` directories under source/tests. `.venv`, `.gitnexus`, useful `.planning`, sources, backups and Office lock files were retained. `%SystemDrive%/ProgramData/Microsoft/Windows/Caches` remains untouched because its provenance is unresolved.

## Verification

- Full offline suite independently rerun by orchestrator: **627 passed, 9 deselected, 12 warnings**, exit 0, 40.22s.
- Exclusions: `requires_excel` and `requires_tessdata`; no CAD/Office/PLD/GUI operation, model installation, dependency installation or live OCR/photo processing.
- Warnings: two unsupported WMF image-read warnings from openpyxl; ten ZipFile destructor/closed-file cleanup warnings. These are reported, not suppressed or relabeled as failures.
- Final focused shared-guide/local-sample/live-fingerprint checks after docs integration: **3 passed, 2 WMF warnings**. Both local K95/K98 golden XLSM lookups ran without skips.
- One-shot migration `--check` independently rerun after supplementary log archival: original file/byte preservation passed.
- `git diff --check`: passed.
- Two-workspace lifecycle, missing/conflicting/escaping paths, non-run output checks, MCP parity, dossier isolation and hermetic migration refusal/journaling checks are covered by the offline suite.

## Protected existing work

The outside commit `8230cf4` absorbed the original 58 staged instruction/skill additions and AutoLISP deletions while planning ran; it was neither amended nor reverted. This task did not restore deleted AutoLISP files.

The existing GPU-diagnostic edits remain unstaged and byte-identical:
- `src/kcs_cli/cham.py`: `ee80f074284d8aed92ae71a736ed417039eacb44bcda5c5f1b66918af765235e`
- `tests/test_cham.py`: `6b39bb86f031a2411526da8f8278a835e0d77e9defd76f596ba61b90c5a31cfd`

The unrelated debug note and GSD runtime sentinel are not included in task commits. Private workspace data and raw local migration inventories/journals/script are not staged. ROADMAP/milestone history is not rewritten.

## Graph caveat

Pre-edit `resolve_run` impact was **CRITICAL** (84 direct callers, 185 impacted symbols, 27 process entries), and its error-envelope fan-out was handled/tested. Executor ran pre-commit graph checks; index-only analysis warned of process-index truncation. This remains a graph-coverage limitation, not an all-clear.

Orchestrator's post-implementation `detect_changes(scope=all)` metadata names only the still-uncommitted GPU diagnostic function/test symbols as changed (12 symbols), with a CRITICAL risk summary. That result has no `partial`/`truncated` top-level flags, but it does not erase the analyzer's process-index limitation. Only summary/changed-symbol/flag metadata was inspected from the oversized result, not all affected-flow bodies. No claim of exhaustive graph safety is made, and protected OCR changes were not committed to make the graph report empty.

## Deviations

- Manual rename was accepted only after real-user confirmation and original-hash comparison; two additional manual checkpoints preserved rather than discarded supplemental data.
- Nine existing CLI test fixtures now pass explicit synthetic run paths under the new workspace contract; numeric assertions were retained.
- No optional research, code review or full GSD verifier phase was added (`--discuss` only). Offline tests and preservation checks are actual executed checks, not native-host acceptance.
