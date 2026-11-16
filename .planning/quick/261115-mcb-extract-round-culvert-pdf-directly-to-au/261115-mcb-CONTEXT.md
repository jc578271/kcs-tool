# Quick 261115-mcb — direct PDF to Excel

## Current user intent

<DATA_START>
The user clarified that they want Python code under src/ to extract the actual PDF into Excel, NOT re-import the reference workbook. They invoked /gsd-quick --planner sonnet --executor haiku thực hiện cho tôi after a proposal to test the complete direct-PDF pipeline on 1–2 culverts before scaling to the full drawing set.
<DATA_END>

## Scope and acceptance

- Implement a reusable, runnable local Python path that reads PDF text or local OCR, associates extracted tokens with culvert fields/dimensions, and creates a NEW audited DRAFT XLSX. Start with a 1–2 culvert pilot on the actual selected PDF; do not imply full-document completion.
- Effective workspace is exactly D:/projects/kcs-tool/workspaces/4. tra_linh/cong_tron. Primary PDF is II.5 Cống thoát nước khẩu độ nhỏ và công trình trên tuyến (thẩm định).pdf. Confirm current existence/hash before use. Do not substitute the other PDF or parent/sibling data.
- Job artifacts, probes, OCR caches, screenshots, commands, and output records remain under this exact workspace's scratch/quick-261115-mcb/ or out/. Engineering job data is not a reusable default or test fixture.
- No numeric input may come from the reference XLSX or previous DRAFT outputs. Optional comparison is a separate read-only step AFTER independently extracting the PDF. Page pointers in historical notes may guide navigation only; they are unverified and must not become extracted values.
- Preserve a source SHA256, 1-based page number, coordinate space/bbox, raw OCR/text, extractor/runtime config, uncertainty, formulas/operands/rounding, and pending approval for each populated extracted/derived field. Blank/ambiguous fields stay pending; do not guess missing values or substitute zero.
- Reuse existing PDF/OCR, Decimal quantity calculations, shared workspace policy, and workbook rendering where practical; no second quantity engine. Do not fabricate a temporary reference XLSX as the extraction boundary. A small runnable core module entry point is acceptable if it avoids unnecessary adapter churn, but the user must have a real repeatable command.
- Do not install dependencies, download models, switch runtime groups, change host configuration, call external OCR/AI services, upload job documents, or start CAD/Office/Antigravity. Use the existing Windows .venv and local assets only. If OCR is unavailable, report the specific blocker rather than fabricate success.
- Source PDF, source XLSX, approved deliverables, previous DRAFTs and earlier scratch evidence are read-only. New outputs use create-new/no-overwrite semantics and remain DRAFT/paused; no technical approval or official totals.

## Workflow and existing state

- Planner override: sonnet. Executor override: haiku. Use existing checkout only, no worktrees/clones/copies. workflow.use_worktrees is already false. File-writing agents run sequentially.
- Started through /gsd-quick and query init.quick. No discussion/research/validation flags were requested. Existing live HEAD bf93d40; branch v1.4. Existing dirty files from quick 261115-gik are user-owned, not authorization to overwrite/stage/commit them.
- Preserve the prior no-staging/no-commit/no-push boundary for this continuation unless the user explicitly changes it. Document any workflow commit step as skipped for this reason; do not stage the existing untracked module merely to make a new dependency committed.
- Graph-first exploration; upstream GitNexus impact before editing any existing function/class/method, warn HIGH/CRITICAL, confirm UNKNOWN with literal references. New additions still need a file-level/symbol impact attempt and honest UNKNOWN handling. Before any authorized future commit a complete, nonpartial/nontruncated detect_changes is mandatory.
- Graph query returned empty due Windows FTS library loading failure. Symbol context works; literal searches are permitted for empty results. Index kcs-tool timestamp 2026-11-15T07:43:01.313Z, HEAD bf93d40, incomplete_reasons empty. Confirm source against live files.
- Known reusable symbols: culvert.propose_grid (vector tables); culvert.propose_grid_ocr (kept-region local OCR with locators); ocrimg.ocr_region_words; pipe_ordering.build_ordering_draft currently imports reference XLSX and only uses PDF for hash/page count. Do not relabel that reference import as PDF extraction.
- Prior evidence/context: .planning/quick/261115-gik-reusable-round-culvert-ordering-takeoff-/261115-gik-SUMMARY.md and -CONTEXT.md. That task's old no-OCR scope is superseded by the CURRENT direct-PDF request; safety and input immutability remain.

## Live baseline observed before planning

Modified: .gsd/dispatch-isolation-sentinel.json, .planning/STATE.md, docs/cong-tron.md, src/kcs_cli/main.py, src/kcs_core/ops.py, src/kcs_core/workspace.py, src/kcs_mcp/server.py, tests/test_kcs_mcp.py, tests/test_workspaces.py.
Untracked: .planning/quick/261115-gik-reusable-round-culvert-ordering-takeoff-/, src/kcs_core/pipe_ordering.py, tests/test_pipe_ordering.py. Index/staging area was empty.

## Capability contribution snapshot

Planner must read active planner contributions from the existing plan:pre snapshot (do NOT re-render): C:/Users/ngleh/.claude/projects/D--projects-kcs-tool/89bab04a-212d-4c1c-9c0a-9debce1ca8dd/tool-results/bk91ldqei.txt, lines 78–137. Inject/apply fragment.inline verbatim in registry order: ai-integration API Coverage Decision Checkpoint; assumption-delta Architecture Checkpoint; schema-gate Detection Gate; security. Resolved security configValues: security_asvs_level=1, security_block_on=high. No external API, database, or remote LLM integration is requested; skip gates when their detector does not fire and include a concise threat_model for untrusted documents/paths/formula injection/input immutability.
