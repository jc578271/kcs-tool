# Walking Skeleton — KCS Tool

**Phase:** 1
**Generated:** 2026-08-27

## Capability Proven End-to-End

A KCS engineer can run `uv run kcs start --source <csv> --station Km30+087` from a working directory and get a new `runs/<timestamp>-<slug>/run.json` that records source path/size/SHA-256 plus the original station string and canonical metres, while the source file bytes stay unchanged.

## Architectural Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Framework | Python 3.12 (`requires-python >=3.10,<3.14`) + `uv` + stdlib `argparse` | Locked in CLAUDE.md; same runtime as later MCP wrap; zero runtime deps this phase |
| Data layer | Filesystem `run.json` under `./runs/` (cwd-relative) | D-01/D-16; later phases read this manifest; no database |
| Auth | None | Local single-user Windows workstation |
| Deployment target | Documented local command `uv run kcs` (PYTHONUTF8=1 on Windows console) | No web, Docker, or cloud; matches PROJECT constraints |
| Directory layout | `src/kcs_core/` (run + station) and thin `src/kcs_cli/` argparse driver; `tests/` | One core behind CLI now and MCP in Phase 6; no adapters/interfaces/factories |

## Stack Touched in Phase 1

- [ ] Project scaffold (`pyproject.toml`, hatchling src layout, pytest, ruff, `uv.lock`)
- [ ] Routing — CLI commands `kcs start`, `kcs check`, `kcs parse-station` (`[project.scripts] kcs = "kcs_cli.main:main"`)
- [ ] Database — real write of `run.json` and real read in `kcs check` / `verify_sources`
- [ ] UI — `kcs start` CLI is the user surface (prints the new run directory path)
- [ ] Deployment — documented local full-stack run: `uv run kcs start --source <file>`

## Out of Scope (Deferred to Later Slices)

- CAD/DWG ingest, AutoCAD MCP, working DXF copies (Phase 3)
- Excel/CSV tabulated areas, AEA volumes, rounding policy (Phase 2)
- XLSM clone-fill, Excel COM, PDF print-set (Phase 5)
- MCP server wrapping `kcs_core` (Phase 6)
- PDF/image ingest (Phase 7)
- pydantic, shapely, ezdxf, pywin32, pymupdf, mcp SDK as runtime deps (later phases)
- Interactive station prompt (explicit `--resolve-station` is the confirmation record)
- Relink/hash-search for moved sources (D-15 forbids it)

## Subsequent Slice Plan

Each later phase adds one vertical slice on top of this skeleton without altering its architectural decisions:

- Phase 2: Tabulated Excel/CSV areas in, AEA volumes out, matching golden cells after documented rounding
- Phase 3: DWG copy ingest, mapping, line/topology confirmation, honest per-station areas
- Phase 4: This-period nền remaining plus approved K95/K98 lift-cut DWG copy
- Phase 5: Cloned XLSM, print-set PDF, per-station quantity workbook
- Phase 6: Reconstructable audit JSON, golden fail-closed, same numbers from CLI/MCP/Antigravity
- Phase 7: PDF/image sections only after scale, tim, elevation, and line confirmation
