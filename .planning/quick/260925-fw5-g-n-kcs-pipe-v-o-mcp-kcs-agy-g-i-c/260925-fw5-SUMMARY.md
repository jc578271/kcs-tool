---
phase: 260925-fw5-pipe-mcp
plan: 01
subsystem: mcp
tags: [fastmcp, culvert, raster, ops, agy]

# Dependency graph
requires:
  - phase: 260925-f9a-pipe-scan
    provides: op_pipe_scan / op_pipe_rows / op_pipe_volume (kcs_core.ops) and the kcs pipe CLI
  - phase: 06-audit-pack-and-one-core
    provides: the typed FastMCP surface, _dumps, INTEGRATE_TOOLS contract
provides:
  - "kcs MCP tools pipe_scan, pipe_rows and pipe_volume forwarding to the existing pipe ops"
  - "INTEGRATE_TOOLS (and the typed-tool set test) covering the circular-culvert path"
affects: [culvert, mcp, agy]

# Actuals (#2632)
actuals:
  tokens: 1077
  tasks: 1
  commits: 1
  plan_head_before: e3c91858f182997179fe6bc861062d03e6d2c851

tech-stack:
  added: []
  patterns:
    - "One @mcp.tool per INTEGRATE capability: each body is one _dumps(ops.op_*) and recomputes nothing"
    - "A JSON string argument stays data: the op parses it, the tool never opens it"

key-files:
  created: []
  modified:
    - src/kcs_mcp/server.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "pipe_rows takes rows as a JSON list STRING and passes it straight to op_pipe_rows; the tool does no json.loads, Path() or open()"
  - "The K95/K98 AEA volume tool is untouched and still named volume; pipe_volume keeps its separate name"

requirements: []

# Evidence graph
evidence:
  - id: D1
    description: "The kcs server lists pipe_scan, pipe_rows and pipe_volume; list_tools() equals INTEGRATE_TOOLS and no dispatcher name appears"
    verification:
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D2
    description: "An in-process MCP client gets the five-key envelope: pipe_scan on a recorded image-only PDF reports image_or_scan with metres null and pixels_are_metres false; pipe_rows accepts the JSON string; pipe_volume returns the confirmed row's Decimal annulus, excludes the unconfirmed row as not_confirmed, and total_m3 matches str(PIPE_PI * Decimal('0.44') / Decimal(4) * Decimal(10))"
    verification:
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_pipe_tools_envelope"
        status: pass
    human_judgment: false

duration: 12min
completed: 2026-09-25
status: complete
---

# Quick 260925-fw5: kcs MCP pipe_scan, pipe_rows, pipe_volume

**Antigravity can now call the circular-culvert path: three thin MCP tools forward to the existing pipe ops, so the kcs server exposes the same one core the CLI already used.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-09-25T00:00:00Z
- **Completed:** 2026-09-25
- **Tasks:** 1
- **Files modified:** 2

## Accomplishments

- `pipe_scan(run, source)` → `_dumps(ops.op_pipe_scan(run, source))`. Run and source pass straight through; the recorded-source guard and the page classification stay in `pdfimg` / `culvert`, so the tool is not a second quantity path (T-fw5-01, T-fw5-02).
- `pipe_rows(run, rows)` → `_dumps(ops.op_pipe_rows(run, rows))` with `rows: str`. The tool does no `json.loads`, `Path()` or `open()`: `op_pipe_rows` already parses the string as JSON data, and a second load would have broken the envelope test (T-fw5-03).
- `pipe_volume(run)` → `_dumps(ops.op_pipe_volume(run))`, no chainage and no series argument. It is the confirmed-row pipe quantity, distinct from the K95/K98 AEA `volume` tool, which was not touched.
- `INTEGRATE_TOOLS` gained the three names, so `test_typed_tools_not_dispatcher` still asserts exact set equality with `list_tools()` and `operation` / `dispatch` / `run_operation` stay absent.
- `test_pipe_tools_envelope` drives an in-process client over a synthetic image-only PDF built inside the test (gray pixmap, no words, no drawings): five-key envelope, `metres` null, `pixels_are_metres` false, the JSON row string stored, then the confirmed-row annulus only.

## Task Commits

1. **Task 1: MCP pipe_scan, pipe_rows, and pipe_volume forward to the existing ops** - `a132e6c` (feat) — RED observed before GREEN in the same working tree, committed atomically per the dispatch constraint.

## TDD Gate Compliance

`workflow.tdd_mode` is false, so no `test(...)` / `feat(...)` commit split was required. The cycle was still run in the working tree:

- **RED:** `pytest tests/test_kcs_mcp.py::test_pipe_tools_envelope tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher -q` → 0 passed, 2 failed. `test_typed_tools_not_dispatcher` failed on `assert names == INTEGRATE_TOOLS` (the three names were added to the constant, the server had no tools); `test_pipe_tools_envelope` failed because `pipe_scan` was not a registered tool. Both failed on the planned behavior, not on imports or fixtures.
- **GREEN:** the same command after the three tools landed → 2 passed.
- **REFACTOR:** none needed.

## Files Created/Modified

- `src/kcs_mcp/server.py` — three sync `@mcp.tool()` functions before `main()`, under a new "circular culvert (cống tròn) raster scan" section. No import of `pipe_scan`, `culvert` or `ocrimg`; no new module; no new dependency.
- `tests/test_kcs_mcp.py` — `"pipe_scan"`, `"pipe_rows"`, `"pipe_volume"` added to `INTEGRATE_TOOLS`; one appended `test_pipe_tools_envelope`.

## Decisions Made

- **The thin wrapper is the whole design.** Each body is a single `_dumps(ops.op_pipe_*)` return; no area, Decimal formula or geometry lives in the server, so the tool cannot drift from the CLI's core (T-fw5-01).
- **`rows: str` keeps the trust boundary where it already was.** The type is `str` and the string is passed to the op as `rows_json`; the tool never treats it as a path (T-fw5-03).
- **`PROPOSAL_APPROVE_NAMES` unchanged.** None of the three is a proposal/approve pair, so the D-11 list was left alone.
- **No second test.** The empty-included null total and the unrecorded-source refusal already live in `tests/test_pipe_scan.py`; duplicating them over MCP would add no coverage.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- **`ruff check` reports one pre-existing E741** (`l` as an ambiguous name) in `tests/test_kcs_mcp.py`, at HEAD line 1129 — untouched by this task and outside the two-file scope, so it was left alone. No other lint or format finding on either changed file. Full suite after the change: 587 passed, 0 failed.

## Threat Surface Scan

Nothing beyond the plan's `<threat_model>`. T-fw5-01 (each body is only `_dumps(ops.op_pipe_*)`), T-fw5-02 (run/source passed through, `resolve_run` + `require_recorded_source` unchanged) and T-fw5-03 (`rows` typed `str`, never opened) are each structural in the diff. No new network listener, no auth change (T-fw5-04 accept), no package installed (T-fw5-SC accept).

## Known Stubs

None. The tools return the existing op envelopes unchanged; `metres: null` on a raster page is a recorded fact, not a placeholder.

## User Setup Required

None. An AGY session must reload MCP before the three new names show up in the host tool list — the previously observed AGY cache was stale against `INTEGRATE_TOOLS` (Phase 13 finding), and this task adds three more names to that gap.

## Next Phase Readiness

- The circular-pipe path is callable from both drivers again: `kcs pipe` (CLI, 260925-f9a) and the kcs MCP server (this task).
- `COVERAGE.md`, `ops.py`, `pipe_scan.py`, the CLI and `GEMINI.md` were deliberately not touched, so their INTEGRATE counts and routing tables may need a separate doc pass if the project keeps those in sync.

---

*Quick task: 260925-fw5*
*Completed: 2026-09-25*

## Self-Check: PASSED

- `src/kcs_mcp/server.py` — FOUND
- `tests/test_kcs_mcp.py` — FOUND
- `a132e6c` — FOUND
