# Quick 261115-gik — locked task decisions

## User request

Add reusable code under `src/` to generate round-culvert takeoff/ordering workbooks in the form of the supplied reference, following `docs/cong-tron.md`.

## Explicit user decision

The user selected **“Dùng dữ liệu mẫu trước”** when asked how to handle the scan-only PDF. This first implementation reads rows and source locators from the existing reference XLSX, calculates/reconciles under the guide, and exports a NEW DRAFT workbook. It must explicitly state that the rows were imported from a reference workbook, NOT independently extracted or verified against the PDF. No OCR/vision PDF extraction is in scope.

## Boundaries

- Effective workspace is exactly `D:/projects/kcs-tool/workspaces/4. tra_linh/cong_tron`; no parent/sibling fallback.
- PDF and reference XLSX remain read-only. Existing reference output name is not an overwrite authorization. New output belongs under this workspace's `out/` or a workspace-owned run.
- Task-specific evidence and discrepancies belong under this selected workspace's `scratch/quick-261115-gik/`, not shared engineering defaults.
- Treat reference rows, rules, PDF page claims, and manual quantity overrides as proposals with source locators; never auto-confirm, invent reviewer identity, infer missing counts as zero, or release official quantities.
- Preserve Decimal calculations, Excel-compatible stepwise rounding, separation of design/procurement/material/valuation, and explicit applicability of any reference rates.
- Discrepancies in reference headers, cached values, notes, duplicate sheets and unsupported gasket/bitumen conversions must be reported, not silently promoted as standards.
- Planner: Sonnet. Executor: Haiku. Existing checkout only; `workflow.use_worktrees=false`; file-writing agents sequential.
- No commits, staging, pushes, dependency changes, host configuration changes, CAD/Office/AGY/Gemini calls, or cloud upload of job documents.
