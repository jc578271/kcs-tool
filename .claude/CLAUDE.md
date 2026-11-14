<!-- GSD:project-start source:PROJECT.md -->

## Project

**KCS Tool**

KCS Tool is a local Windows workflow for KCS engineers. The CLI (`kcs_cli`) and MCP adapter (`kcs_mcp`) call the shared `kcs_core` for path policy, quantities, audit records, and approvals. A workspace under `workspaces/<job>/` represents one job/project/batch; existing source and domain subfolders stay in place. `workspaces/_legacy/` is historical and is never selected as an active workspace.

The K95/K98 road-embankment workflow must produce verifiable areas and quantities that agree with approved samples after the established rounding rules. Preserve sources, inputs, and approved workbooks read-only. Keep source locators, selected geometry, formulas, interpolation, rounding, configuration, and human decisions in the audit trail.

### Constraints

- **Platform:** Local Windows with Antigravity, AutoCAD, and Microsoft Office; use the existing Windows Python environment for host integrations.
- **Integration:** CLI and MCP share one calculation core; do not add a second quantity engine or nest MCP servers.
- **Data safety:** New DWG/XLSM/PDF outputs are copies under the selected workspace/run. Never save over a source or approved deliverable.
- **Accuracy:** Preserve `Decimal` arithmetic and the committed golden-test rounding behavior; report differences by section and calculation step.
- **Workbook safety:** Use Excel COM to fill/recalculate/export KCS `.xlsm` files. `openpyxl` may inspect them but must not save them.
- **Geometry:** PDF/image extraction is only a proposal. Confirm scale, stationing, elevations, selected lines, and layer boundaries before quantity use.
- **Approvals:** Geometry, layer/lift, and dossier decisions remain explicit human gates.
- **Scope:** K95/K98 first; other earthwork types follow only after the vertical workflow is validated.

<!-- GSD:project-end -->

<!-- GSD:stack-start source:pyproject.toml -->

## Technology Stack

`pyproject.toml` is the dependency and supported-Python source of truth. The project requires Python `>=3.10,<3.14` and defines the `kcs` CLI entry point. Its current stack includes `ezdxf`, Shapely, PyMuPDF, `openpyxl`, Pydantic, RapidOCR, the Python MCP SDK, and `pywin32`; test/lint tools are pytest and Ruff. CPU/GPU runtime groups are declared there—do not install or switch groups as part of an unrelated task.

### Runtime boundaries

| Work | Use | Guardrail |
|---|---|---|
| Workspace selection, runs, quantities, audits, approvals | `kcs_core` through `kcs` CLI or `kcs_mcp` | Workspace is one job; no implicit first-job or cross-workspace fallback. |
| DWG input and native drawing output | AutoCAD MCP; export/read a work copy as DXF for the core | Never overwrite or QSAVE the source DWG. |
| Geometry parsing and quantities | `ezdxf` and Shapely in the shared core; `Decimal` for quantities | Confirm extracted scale/geometry before calculation; preserve golden rounding. |
| KCS `.xlsm` fill and PDF | Byte-copy the template, then Excel COM | Do not save a KCS `.xlsm` with `openpyxl` or Excel MCP. |
| Ordinary workbook inspection | `openpyxl` or Excel MCP read operations | Keep source workbooks read-only. |
| Tests and lint | pytest and Ruff using the existing project environment | Host-dependent tests must remain marked; offline checks must not start CAD/Office. |

Use UTF-8 paths/text, including Vietnamese names. Do not use builtin `round()` or float equality for engineering quantities. Do not treat unreviewed OCR or PDF pixels as authoritative values. `.venv/`, `.gitnexus/`, and `.planning/` are development state at the checkout root; job outputs and runtime artifacts belong inside the effective workspace.

<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->

## Conventions

- Prefer the existing `pathlib`/`argparse`/operation-envelope patterns and standard library before adding dependencies.
- Keep workspace path resolution in the shared helper; adapters must not maintain an ambient selected workspace.
- Preserve auditability, approval gates, input immutability, and exact numeric tests when changing path or document behavior.

<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->

## Architecture

- `src/kcs_core/`: shared workspace policy, calculations, audits, and business operations.
- `src/kcs_cli/`: local command-line adapter.
- `src/kcs_mcp/`: MCP adapter over the shared core.
- `tests/`: offline unit/golden coverage plus explicitly marked host-dependent tests.
- `workspaces/<job>/`: ignored local job data; `workspaces/_legacy/` is preserved historical material.
- `docs/`: reusable domain guides. Unique job evidence belongs in its owning workspace/history, not shared defaults.

`GEMINI.md` is the canonical Antigravity routing table. Shared domain guides are `docs/cham-chuyen.md`, `docs/cong-tron.md`, `docs/cong-hop-hcds.md`, and `docs/nen-duong.md`.

<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->

## Project Skills

GitNexus helper skills are available under `.claude/skills/`: `gitnexus-cli`, `gitnexus-debugging`, `gitnexus-exploring`, `gitnexus-guide`, `gitnexus-impact-analysis`, and `gitnexus-refactoring`. Read the relevant `SKILL.md` before graph or refactoring work.

Before editing an existing function, run GitNexus upstream impact and inspect callers/processes; treat HIGH/CRITICAL as a warning and UNKNOWN as unresolved until literal references are checked. Before committing, run a complete `detect-changes --scope all`; partial/truncated output is not a pass. Never regenerate unrelated instructions or discard user-owned working-tree/index state.

<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->

## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:

- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

## AutoLISP rules (including /gsd-fast)

Before any AutoLISP change, including work through `/gsd-fast`, read and follow repo-root `docs/autolisp.md`. In particular, DAP's fixed peer-search bounds must include its actual mandatory Taluy/bottom sources, not just the ray pocket; never recursively enlarge those bounds through peers or print frames. This is a project-scoped requirement; it does not modify the globally installed GSD workflow.

## Workspace locality

The effective workspace is the current task's selected directory, including nested domain folders, not automatically the first level under `workspaces/`. Keep `input/`, `scratch/`, `out/` (or `output/`), `runs/`, `logs/`, and `screenshots/` inside that exact directory. For example, work in `workspaces/4. tra_linh/cong_tron/` uses `workspaces/4. tra_linh/cong_tron/scratch/`, never `workspaces/4. tra_linh/scratch/`. Pass the full selection to CLI `--workspace` or MCP `root`; never fall back to parent/sibling folders. If a tool cannot honor that selection, stop and report the limitation. Preserve existing sources read-only and in place; an input outside this scope requires an explicit scope decision or an approved copy.

## Antigravity / agy

The Antigravity CLI agent loads repo-root `GEMINI.md` for routing. Keep the tool-routing table there; do not duplicate it in this file.

<!-- GSD:profile-start -->

## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
