# KCS Tool

KCS Tool is a local workflow for KCS engineers. `kcs_core` is shared by the CLI (`kcs_cli`) and MCP adapter (`kcs_mcp`), keeping path validation, quantity calculations, audit records, and approval rules on one implementation.

## Workspace model

A workspace represents one job, project, or acceptance batch. Existing source and domain subfolders stay in their current layout under `workspaces/<job>/`; a domain category is not a workspace. `_legacy/` contains historical material and is never selected automatically. Unique job-specific guide originals and evidence remain in the owning workspace's `docs/` and source folders; unassigned historical shared-guide copies remain under `workspaces/_legacy/docs/`. Use local history only for its matching job, not as a shared default.

Shared domain guidance:

- [Chấm chuyến xe](docs/cham-chuyen.md)
- [Cống tròn](docs/cong-tron.md)
- [Cống hộp và HCDS](docs/cong-hop-hcds.md)
- [Nền đường K95/K98](docs/nen-duong.md)

The checkout root holds development state such as `.venv/`, `.gitnexus/`, and `.planning/`. New job outputs and runtime artifacts belong inside the effective workspace, including `out/`, `runs/`, `scratch/`, `logs/`, and `screenshots/`. Do not create job artifacts at repository root.

## Select a workspace

From repository root, put `--workspace` before the subcommand:

```powershell
kcs --workspace "workspaces/<job>" start --source "input/source.csv"
kcs --workspace "workspaces/<job>" ingest --run "<run-id>" --source "input/source.csv" --station-col "station" --area "design=area"
kcs --workspace "workspaces/<job>" check --run "<run-id>"
```

From a directory inside a workspace, the CLI may infer that containing workspace:

```powershell
Set-Location "workspaces/<job>"
kcs start --source "input/source.csv"
```

The repository root never chooses the first or only workspace. File-producing operations there require an explicit selection. Invalid selections fail without falling back to another job. Help, station parsing, and per-user OCR setup/status remain data-free or user-scoped.

An explicitly selected existing directory outside this checkout remains supported for callers that intentionally use an external workspace; an arbitrary current directory is not inferred as one.

## Path bases and run lifecycle

- Relative source and input paths resolve from the selected workspace. Absolute read-only source paths remain explicit.
- A bare run ID resolves only inside `<workspace>/runs/`. Explicit run paths must belong to the selected workspace; a conflicting workspace/run pair is refused.
- New runs and run-owned artifacts stay inside the selected workspace and run. Custom run output paths remain run-relative and contained.
- Non-run job outputs, such as a catalog workbook, resolve from the workspace and remain contained there.
- MCP has no server-wide selected workspace. Start with `root=<workspace path>`, retain the returned run path, and pass that explicit path to later run-bearing tools. Each call identifies its own workspace/run.
- `workspaces/_legacy/` preserves historical runs and artifacts, including their original manifests. Recorded absolute paths, approvals, and quantities are not rewritten; paths may now be stale. Start a fresh run for current work.

Use a fresh run for new calculations, keep original inputs read-only, and retain source locators and audit trails. Never overwrite an approved source drawing or workbook. K95/K98 quantity operations use the shared core and `Decimal`; preserve the documented rounding and golden-test behavior. Geometry, lift, and dossier approvals remain explicit human decisions.

For KCS `.xlsm` dossiers, copy the template and use Excel COM for mapped writes, recalculation, and PDF export. `openpyxl` may inspect these workbooks but must not save them.

## Setup with Antigravity (`agy`)

For first-time setup on any machine after cloning this repository (`.venv` via `uv sync`, `kcs` + `autocad-mcp` / `excel-mcp` / `word-mcp` registration in AGY CLI/IDE, `/mcp` verification, and optional OCR tessdata), see [Cài đặt trên máy mới với AGY](docs/setup-agy.md).

## Tool routing

[`GEMINI.md`](GEMINI.md) is the canonical Antigravity routing guide. It describes how to use the shared CLI/MCP core, workbook inspection, approved native CAD operations, and the domain guides. Do not nest MCP servers or introduce a second quantity implementation.
