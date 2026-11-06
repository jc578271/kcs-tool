# Quick Task 261106-eju: Workspace cleanup and shared domain docs - Context

**Gathered:** 2026-11-06
**Status:** Ready for planning

<domain>
## Task Boundary

DATA_START
User request: clean the cluttered kcs-tool repository, remove things demonstrably unnecessary, reorganize structure; rename templates/ to workspaces/; keep every job's output, scratch and runtime artifacts inside its workspace, never at repository root. Rewrite current documentation and GEMINI.md as reusable multi-workspace guidance, retaining domain categories such as cham-chuyen, cong-tron, cong-hop, hcds and road embankment.
Requested workflow: /gsd-quick --discuss --planner sonnet --executer haiku.
DATA_END

No new quantity engine, GUI, dependency, host automation or speculative workspace framework is requested.
</domain>

<decisions>
## Implementation Decisions

### Workspace identity (user selected)
- A workspace is one project/job/acceptance batch, not a domain category.
- Rename templates/ to workspaces/ and keep the existing child names and source directory contents intact, including 1. chi_lang, 2. that_khe, 3. quang_uyen, 4. tra_linh, HSNL_566, CCCD, cong_no, kmz and slides. Do not guess ownership or regroup these into shared data.
- Do not move/rename source files within their existing project trees unnecessarily. New output, runs, scratch and logs belong to the selected workspace. Existing nested domain layouts remain valid.

### Selecting a workspace (user selected)
- Support --workspace <path> from the CLI, or infer the containing workspace when the current directory is inside one.
- Running a file-producing job from repository root without selecting a workspace must fail clearly before any write. Never auto-pick the first/only project and never search all projects for a matching template/run.
- CLI and MCP must retain a common core path policy; explicit run paths and existing root arguments need deliberate compatibility handling, not a process-global chdir in a long-running MCP server.
- Data-free commands such as --help and parse-station remain usable without a workspace; distinguish per-user tool/model setup from job output.
- Relative job paths have a documented, consistent base. Prevent traversal/symlink paths from putting artifacts in repository root or another workspace, and do not silently fall back after an invalid explicit selection.

### Cleanup depth (user selected)
- Clean old history as well as obvious cache/temp clutter: archive obsolete task-specific docs/reports when justified, and verify that code/scripts are unnecessary before removing them.
- Preserve source data, unique deliverables, audit evidence, tests, current code, needed development environment and graph index. Do not blanket-delete out/, runs/, scratch/, screenshots/, *.bak, Office lock files, or archives merely because of names.
- No host touching (CAD/Office/PLD), no user-source mutation, no private-data uploads, no git reset/clean or wholesale staging.
- Do not delete/move active .planning files or rewrite historical evidence merely to remove the word templates; retain GSD history and links, use existing archival conventions where appropriate.

### Unassigned old artifacts (user selected)
- Move existing repository-root job artifacts (out/, runs/, scratch/, screenshots/ and any other inspected job evidence that cannot safely be assigned) intact into workspaces/_legacy/.
- Write a concise old -> new migration record. _legacy is historical storage, not an automatically selected active workspace.
- Preserve old run manifests byte-for-byte; do not rewrite hashes, approvals, absolute source paths or recorded quantities to pretend the move was an approved rerun. Document stale-path historical runs and start fresh workspace runs when execution is needed.
- Keep named current sources and outputs; move rather than duplicate multi-GB data.

### Shared documentation
- Shared docs describe workflows, input contracts, validation/approval gates, calculations, output conventions and tool routing, not fixed contractors, dates, counts, stations, filenames, measured totals or corrections from one job.
- Put job-specific findings/history with that workspace (or _legacy when not safely assignable), preserving unique information before replacing a document.
- Retain domain classification; distinguish cong-hop and hcds clearly (separate guides if useful).
- GEMINI.md is the canonical Antigravity routing source, not a copy of the routing table in CLAUDE.md. Point to shared domain docs and explicit workspace paths.
- Keep project safety rules: Decimal/audit trail, human approvals, source read-only, Excel COM for XLSM, no AutoCAD GUI/DWG work in this session.

### Execution and existing changes
- Planner: sonnet. Executor: haiku.
- Initial HEAD fd40af7f0e53627b26750a8c61f1009a438ea10d on v1.4. While planning ran, HEAD advanced externally to 8230cf4c4d61fbb2f256a0313a7ee69503bb260c (Remove obsolete AutoLISP screen files and related functions). Live git show/diff confirms this commit contains exactly the 58 formerly staged additions/deletions listed below, with no workspace implementation changes. Do not undo or amend it. The index is now clean for those baseline paths; preserve its current entries rather than trying to recreate the old staged diff.
- GSD worktree.base-check returned shouldDegrade=true, fork-ref-unknown (origin/HEAD unresolved), so this task uses sequential execution on the existing non-default branch. Re-record isolation=none immediately before executor dispatch; do not change permanent harness configuration.
- Pre-existing staged additions: CLAUDE.md, AGENTS.md and six .claude/skills/gitnexus-* SKILL.md files. Pre-existing staged deletions: the whole autolisp/ tree and docs/autolisp.md. Do not restore, absorb or alter these staged changes.
- Pre-existing unstaged changes: src/kcs_cli/cham.py and tests/test_cham.py (GPU execution-provider diagnostics and tests); preserve them exactly and do not commit them. Prefer avoiding edits in these two files; if essential, stage only this task's independently isolatable hunks, not their baseline changes.
- Pre-existing untracked .planning/debug/local-handwriting-gpu.md is unrelated; preserve it and do not commit it.
- Run impact before every code/function edit, report HIGH/CRITICAL, confirm UNKNOWN with text search. Run graph detect_changes before every commit and do not treat partial/truncated as clean.

### Discretion delegated
- Exact minimal helper/API layout, output directory naming, domain doc organization and safe cleanup candidates are implementation choices after reading the real paths.
- Preserve .venv, .gitnexus and needed .planning at root: they are developer/tool state, not per-job scratch.
- No speculative registry, manifest schema, template generator or new dependency just for folder selection.
</decisions>

<specifics>
## Live inspection evidence

- templates/ is approximately 5 GB of real project data, not a blank-template library; ignored by Git. Root artifacts: out/ ~24 MB, runs/ ~462 MB (17 named runs), scratch/ ~260 KB, screenshots/ ~280 KB. %SystemDrive%/ exists (~976 KB), origin not yet verified. .venv ~3.2 GB, .gitnexus ~116 MB, .planning ~12 MB.
- No root README.md. Shared domain docs currently docs/cham-chuyen.md, docs/cong-tron.md, docs/cong-hop-hcds.md; all mix rules with task-specific evidence. GEMINI.md contains routing and stale fixed paths.
- Actual example locations are templates/4. tra_linh/cong_tron/, templates/4. tra_linh/xe_may/images/, templates/1. chi_lang/cong_HNCL/in/; do not perpetuate incorrect flattened paths.
- src/kcs_core/run.py:start_run(cwd, ...) creates cwd/runs/. src/kcs_core/ops.py:op_start currently defaults root to cwd. ops.resolve_run accepts an existing path or cwd/runs/<id>.
- ops._repo_templates_root(), CLI dossier selection and dossier.fill_dossier() independently default to repository templates/. Both select and fill must select within the same workspace, not scan all workspaces.
- Most calculation artifacts already live under run_dir; reuse this instead of inventing another execution system.
- cham.run(day) writes three sidecars next to the day folder and refuses overwrite. Keep OCR/GPU logic unchanged; route/check selected day/output location deliberately so it cannot write outside the selected workspace.
- Tests contain real-sample lookup helpers and skips for templates/. Update relevant local-sample paths so migration does not silently disable coverage; do not replace every semantic use of the word templates (glyph templates and workbook template APIs remain valid).
- Graph query via MCP was attempted first but keyword FTS is degraded on Windows (missing native dependency), returning empty. Direct context and impact calls work; literal text fallback was used to locate paths.

## Pre-edit GitNexus impact already performed

| Symbol | Direct callers | Impacted symbols | Processes/modules | Risk |
|---|---:|---:|---|---|
| start_run (run.py) | 1 (op_start) | 3 | MCP start; 1 module | LOW |
| op_start (ops.py) | 2 (CLI/MCP) | 2 | MCP start; 1 module | LOW |
| resolve_run (ops.py) | 84 | 185 | 27 affected process entries, 3 modules (core/CLI/MCP) | CRITICAL |
| _repo_templates_root (ops.py) | 2 (_cmd_dossier, op_dossier_select) | 3 | 0 recorded process entries, 2 modules | LOW |
| fill_dossier (dossier.py) | 1 | 3 | 0 recorded process entries, 2 modules | LOW |
| build_parser (CLI main.py) | 1 | 2 | 0 recorded process entries, 1 module | LOW |

The user has been warned of resolve_run's CRITICAL blast radius (84 direct callers, 27 flows). Read/review its direct callers before modifying behavior; retain explicit-path and error-envelope expectations, and test representative CLI/MCP paths plus two-workspace isolation. These checks are not permission to skip impact on additional changed symbols.
</specifics>
