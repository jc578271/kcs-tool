---
phase: 260914-vmf-fix-antigravity-agy-does-not-run-tools-i
plan: 01
subsystem: agent-tooling
tags: [antigravity, agy, mcp, gemini-md, routing, excel-mcp, autocad-mcp, kcs-mcp]
status: complete
requires:
  - "C:/Users/ngleh/.gemini/config/mcp_config.json (global agy CLI MCP registration: kcs, excel-mcp, autocad-mcp)"
provides:
  - "repo-root GEMINI.md: always-on agy routing to project MCP servers and uv run kcs"
  - ".claude/CLAUDE.md pointer so Claude Code knows agy routing lives in GEMINI.md"
affects:
  - "any future agy session whose cwd is this repo"
tech-stack:
  added: []
  patterns:
    - "GEMINI.md/AGENTS.md directory rules (agy walks cwd -> repo root, always active, no frontmatter)"
    - "single source of routing truth per agent surface (GEMINI.md for agy, CLAUDE.md for Claude Code)"
key-files:
  created:
    - GEMINI.md
  modified:
    - .claude/CLAUDE.md
decisions:
  - "Ship GEMINI.md only, not a duplicate AGENTS.md: agy loads either name and one always-on file is enough"
  - "Do not add a project plugin / copy servers into the IDE mcp_config.json: global agy CLI servers already cover the repo and a plugin would double-spawn CAD/Excel"
  - "Name the real excel-mcp tool ids (get_workbook_metadata, read_data_from_excel, write_data_to_excel, create_workbook) rather than Claude Code @negokaz names, since they are different servers"
metrics:
  duration: "~15m"
  completed: 2026-09-14
actuals:
  tokens: 775
  tasks: 2
  commits: 2
  plan_head_before: 276a2587aa4788007a5ed0ababe8a01d79003a1c
---

# Phase 260914-vmf Plan 01: Fix agy not running tools Summary

Repo-root `GEMINI.md` now routes an agy session (cwd = this repo) to the already-registered
`excel-mcp` / `kcs` / `autocad-mcp` MCP servers and `uv run kcs`, and sends any unavoidable
throwaway script under repo `scratch/` run with `uv run python` — instead of the previous
behaviour of writing inspect/export Python into the conversation home scratch folder and
never calling an MCP tool.

## What Was Built

**Task 1 — `GEMINI.md` (tracer).** A short always-on routing file at the exact path agy walks
(`~/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/rules.md` documents
directory rules as `GEMINI.md`/`AGENTS.md` discovered from cwd up to repo root, no
frontmatter). Contents:

- First-choice table in the plan's order: xlsx inspect/export -> `excel-mcp`; KCS
  compute/approvals/dossier -> `kcs` MCP or `uv run kcs`; DWG -> `autocad-mcp` (source
  read-only, writes only `SaveAs` copies under `out/`/`runs/`, never QSAVE); KCS `.xlsm`
  fill -> `uv run kcs` / `kcs` MCP Excel COM path.
- Real excel-mcp tool ids with an explicit warning that `@negokaz` excel names are a
  different server.
- Missing-tools rule: point the user at `/mcp` and
  `C:\Users\ngleh\.gemini\config\mcp_config.json`; no silent ad-hoc Python fallback.
- Both config files named and separated (agy CLI global vs Antigravity IDE gitnexus-only).
- `scratch/` elsewhere rule.
- Do-not-nest-MCP rule.
- An `Expected mcpServers` JSON block with `command`/`args` copied verbatim for only
  `kcs`, `excel-mcp`, `autocad-mcp`.

**Task 2 — `.claude/CLAUDE.md` pointer.** A four-line unmanaged `## Antigravity / agy`
section inserted immediately after the `GSD:workflow-end` marker (outside every
`GSD:*-start/end` block): agy loads repo-root `GEMINI.md`, Claude Code keeps `CLAUDE.md`,
routing table must not be duplicated. `Host vs core` and all GSD-managed regions untouched.

The live agy CLI config already contained all three required servers, so it was **not**
edited; the embedded block matches its `command`/`args` exactly.

## Verification

| Check | Result |
|-------|--------|
| Task 1 automated `<verify>` | PASS — `GEMINI.md` has excel-mcp/autocad-mcp, the four real excel-mcp tool ids, no `excel_describe_sheets`, `uv run kcs`, `mcp_config.json`, `scratch/`, `-m`+`kcs_mcp` |
| Task 2 automated `<verify>` | PASS — `GEMINI.md` cited after `GSD:workflow-end`, `Antigravity / agy` present there, all three ids present in both `GEMINI.md` and live config, `kcs` command is a python exe with `-m kcs_mcp`, `excel-mcp` args contain `excel_mcp` |
| Tracer feedback gate | Verify re-run end-to-end: PASS (automated-only verify, `human_verify_mode=end-of-phase`, auto mode off) — expanded, no checkpoint |
| `.agents/plugins` created | No |
| `kcs_core` / `src/` touched | No |
| Live agy CLI config edited | No (all three servers already present) |

## Deviations from Plan

None - plan executed exactly as written.

## Threat Model Disposition

| Threat | Disposition | How addressed |
|--------|-------------|---------------|
| T-agy-01 source DWG / KCS .xlsm tampering | mitigate | GEMINI.md forbids QSAVE of the source DWG and forbids `excel-mcp`/openpyxl saving a KCS `.xlsm`; fill stays on `kcs` Excel COM copies |
| T-agy-02 home-scratch ad-hoc Python | mitigate | First-choice is the named MCP servers / `uv run kcs`; throwaway scripts only under repo `scratch/` via `uv run python` |
| T-agy-03 elevation via blanket `mcp(*)` grants or double-spawning plugin | mitigate | No permission grants added, no project plugin, no server copy into the IDE config; live config left untouched |
| T-agy-04 disclosure of local absolute MCP paths | accept | Paths already present on this machine in `mcp_config.json` and `CLAUDE.md`; no secrets |
| T-agy-SC package installs | accept | No packages installed |

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: `GEMINI.md`
- FOUND: commit `ee226ae` (task 1)
- FOUND: commit `db3451c` (task 2)
