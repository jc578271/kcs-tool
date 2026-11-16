---
phase: quick-261115-gik
plan: "01"
subsystem: pipe-ordering
tags: [python, openpyxl, decimal, cli, mcp, workspace]
status: complete
completed: 2026-11-15
actuals:
  tokens: null
  tasks: 3
  commits: 0
plan_head_before: bf93d40d1c821a21551b2e062ff1aa4dc94adde5
plan_head_after: bf93d40d1c821a21551b2e062ff1aa4dc94adde5
requirements-completed: [QUICK-261115-gik]
key-files:
  created:
    - src/kcs_core/pipe_ordering.py
    - tests/test_pipe_ordering.py
  modified:
    - src/kcs_core/workspace.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_workspaces.py
    - tests/test_kcs_mcp.py
    - docs/cong-tron.md
---

# Quick 261115-gik — shared round-culvert reference ordering DRAFT

## Delivered scope

The real user selected **Dùng dữ liệu mẫu trước**. A single core implementation imports the reference XLSX and its source assertions, calculates explicitly selected conditional proposals with Decimal, reconciles values and exports a NEW DRAFT workbook. The PDF is used for identity/hash/page-count metadata only. This is not independent PDF extraction, OCR, dimensional verification, engineering approval or official release.

- Explicit nested workspace selection and nested run ownership are supported by the shared workspace helper; parent/sibling, legacy, link/junction and escape guards remain.
- CLI: `pipe --order-from-reference --reference ... --source ... --xlsx ... --profile cong-tron-guide-conditional`, with explicit `--workspace`.
- MCP: typed `pipe_ordering(reference, source, xlsx, root, profile=None)` delegates to the same `op_pipe_ordering` operation.
- Export has eight sheets, 25 main detail columns, dynamic detail/route preview totals, calculation explanation, source claims and `Doi_Soat` evidence. Numbers are calculated by Decimal; imported formulas remain literal text, not executable formulas.
- Imported values, manual overrides, page claims and profile calculations remain unconfirmed. Approved totals are null; successful draft publication returns `paused` / CLI exit 2.
- No implicit procurement/material profile, inferred design counts, gasket ordering, support-volume conversion, bitumen kg/drum conversion or valuation is introduced.
- Ordinary fresh XLSX outputs use installed openpyxl; inputs are never saved or overwritten. No dependency, Office/CAD/AGY/Gemini or model configuration change.

## Corrective functional acceptance

The first draft was not accepted for handoff. Main verification found real-data route and reporting defects despite passing initial tests. The same Haiku executor corrected shared core behavior and added regressions for:

1. Vietnamese `đ` normalization and safe missing/unknown routes.
2. Explicit-profile procurement gating and pending unprofiled calculations.
3. Literal Vietnamese `Trang` page/range claims, still unverified assertions.
4. Dynamic design/procurement/material preview totals and integer count formatting.
5. Structured issue locators, manual-override alternatives/deltas, calculation operands/rates/rounding and unverified source-note evidence.
6. Invalid manual foundation values remain pending, without silently substituting a rate.

The original draft and evidence are preserved. **The v2 workbook is the delivered draft and supersedes v1.** It was generated once through the CLI and was not patched afterward.

## Workspace-local artifacts

- Delivered workbook: `workspaces/4. tra_linh/cong_tron/out/boc_tach_dat_hang_cong_tron.draft-261115-gik-v2.xlsx`
- Actual CLI invocation capture: `workspaces/4. tra_linh/cong_tron/scratch/quick-261115-gik/ordering-response-v2.json`
- Detailed acceptance, hashes, source-row comparison and remaining gates: `workspaces/4. tra_linh/cong_tron/scratch/quick-261115-gik/draft-functional-acceptance-v2.json`
- Original inspection evidence: `workspaces/4. tra_linh/cong_tron/scratch/quick-261115-gik/reference-inspection.md`

Job-specific counts/quantities and hashes remain in that workspace's evidence rather than reusable engineering defaults. The source XLSX and PDF hashes still match the original inspection. Main independently verified the row import and all checked detail numeric inputs/calculations against the reference at two decimal places, with unsupported gasket quantities intentionally excluded. All intended route rows are present; no active spreadsheet formulas remain. Imported page claims are in range, which does not establish that their stated dimensions were verified against the PDF.

## Verified results

- Main rerun of ordering and workspace suites: **40 passed**, 1 existing WMF-support warning, 10.02 seconds.
- Main full offline rerun: **645 passed, 9 deselected, 9 warnings**, 37.88 seconds. Warnings concern existing openpyxl/ZipFile cleanup and unsupported WMF inspection; host-marked checks were excluded.
- Planned changed-file Ruff checks: **passed**.
- Additional MCP inventory test change is a one-line registration expectation. Unrestricted Ruff on that pre-existing file still reports unrelated E741 at line 1134; this task did not change that code.
- `git diff --check`: **passed**.
- Actual v2 CLI capture records **exit code 2**, expected for a published unapproved draft; independent read-only workbook inspection and immutable-input checks passed.

## Graph impact and limitations

Repository: kcs-tool, existing checkout, HEAD bf93d40. Pre-edit workspace-helper impact was explicitly warned as CRITICAL. Final CLI detection reports CRITICAL overall, 13 changed tracked symbols and 54 affected processes. Its printed flow list is truncated, and untracked new module/test additions are not represented by that tracked-diff listing. This is NOT an exhaustive clean graph check. No commit is authorized or performed.

`.planning/STATE.md` is outside the symbol graph (UNKNOWN); its bookkeeping is handled by the existing schema-backed GSD append command, preserving prior records. No approval is inferred from test or tool success.

## Remaining human gates

Confirm current drawings, dimensions, units, counts, scope, profile applicability, manual foundation bases, K2 rule/header conflict, imported source claims and joint/gasket basis. The delivered draft and preview totals are not approved engineering quantities. Direct scan-PDF extraction remains outside this first implementation.

## Historical capture limitation

The v1 wrapper invoked the CLI but failed to propagate its return code/save its response because of an inline control-flow mistake. V1 acceptance was reconstructed from read-only inspection and is superseded. V2 uses proper multiline capture, preserves the actual return code and produces an independently checked new workbook; v1 was not overwritten.

No staging, commits, pushes, worktrees, dependency changes or host calls were performed. Orchestrator-only GSD completion bookkeeping is separate from the executor's source changes.
