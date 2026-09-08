---
phase: 01-immutable-kcs-run
plan: 01
subsystem: core
tags: [kcs_core, run.json, station-parser, decimal, sha256, argparse]

requires: []
provides:
  - uv package with `kcs` console script (start, parse-station) and zero runtime deps
  - parse_station discriminated parser (Station/Ambiguous/NamedPeg/Unparseable)
  - start_run writes schema_version 1 run.json under cwd/runs, sources byte-identical
affects: [02-02, phase-2-quantities, phase-6-audit]

actuals:
  tokens: 3767    # chars/4 over realized diff (~15k chars of hand-written source/config)
  tasks: 2
  commits: 2

tech-stack:
  added: [pytest 9.1.1 (dev), ruff 0.16.5 (dev), hatchling build backend, uv]
  patterns:
    - Discriminated result types so callers never silently coerce ambiguous input
    - Decimal, not float, for all station metres
    - UTF-8 JSON with ensure_ascii=False to preserve Vietnamese
    - Sources opened rb only; writes land only under cwd/runs

key-files:
  created:
    - pyproject.toml
    - src/kcs_core/station.py
    - src/kcs_core/run.py
    - src/kcs_cli/main.py
    - tests/test_station.py
    - tests/test_run.py
    - tests/fixtures/tiny.csv
  modified:
    - .gitignore

key-decisions:
  - "run.json schema_version 1: one manifest per run dir (option-a), keys schema_version/run_id/created_at/cwd/label/status/sources[]/stations[]"
  - "start_run validates ALL sources + stations first; raises StartRunError on any problem and creates no run dir"
  - "Station canonical_id = str(metres) so Km30+087 and Km30087 share identity 30087"

patterns-established:
  - "Thin argparse driver over kcs_core so the MCP driver wraps the same functions later"
  - "Unique run dir YYYYMMDD-HHMMSS-slug with smallest -2/-3 collision suffix"
  - "sha256_file reads in 1 MiB chunks; open rb only"

requirements-completed: [ING-01, ING-02, ING-06]

coverage:
  - id: D1
    description: "uv package with kcs console script, pytest/ruff dev deps, zero runtime deps"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "uv run pytest tests/test_station.py tests/test_run.py -x"
        status: pass
    human_judgment: false
  - id: D2
    description: "parse_station handles Km30+087/Km30087/30763.93/comma-dot decimals, named pegs, preserves original, empty is Unparseable"
    requirement: ING-02
    verification:
      - kind: unit
        ref: "tests/test_station.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "parse_station('30.087') returns Ambiguous with 30.087 m and 30087 m; never auto-resolved"
    requirement: ING-02
    verification:
      - kind: unit
        ref: "tests/test_station.py::test_ambiguous_30_087_flagged"
        status: pass
    human_judgment: false
  - id: D4
    description: "start_run creates a unique dir under cwd/runs on every start; second start never writes into the first"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_start_creates_unique_run_dir"
        status: pass
    human_judgment: false
  - id: D5
    description: "sources stay byte-identical after start (hash and size unchanged)"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_sources_byte_identical_after_start"
        status: pass
    human_judgment: false
  - id: D6
    description: "run.json records schema_version 1, source path/size/sha256/file_type/role, and run dir contains only run.json"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_manifest_records_path_size_sha256"
        status: pass
    human_judgment: false
  - id: D7
    description: "default run label is cwd dir name; --label overrides it in the manifest"
    requirement: ING-06
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_default_label_is_cwd_name"
        status: pass
    human_judgment: false
  - id: D8
    description: "start_run refuses an ambiguous station (30.087), raises StartRunError, creates no run dir"
    requirement: ING-02
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_start_rejects_ambiguous_station"
        status: pass
    human_judgment: false
  - id: D9
    description: "unambiguous station Km30+087 recorded as original + metres string 30087 + canonical_id"
    requirement: ING-02
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_start_records_unambiguous_station"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-08-28
status: complete
---

# Phase 01: Immutable KCS Run — Plan 01 Summary

**uv package + kcs CLI (start, parse-station) writing a single schema_version 1 run.json manifest, with a Decimal-based discriminated station parser and byte-identical sources**

## Performance

- **Duration:** ~15 min
- **Started:** 2026-08-28T09:09:53Z
- **Completed:** 2026-08-28T09:25:00Z
- **Tasks:** 2
- **Files modified:** 11

## Accomplishments
- Locked the on-disk manifest to **single run.json schema_version 1** (decision option-a).
- `uv run kcs start --source <csv> --station Km30+087` from a temp cwd writes `runs/<timestamp>-<slug>/run.json` and leaves the source byte-identical.
- `parse_station` handles the full sample station grammar with Decimal metres and preserves original Unicode; `30.087` is `Ambiguous`, `30-NC27`/`30-31` are `NamedPeg`, empty input is `Unparseable`.
- `start_run` validates all sources and stations first; any problem raises `StartRunError` with no run directory created.
- CLI stays a thin argparse driver over `kcs_core` so Phase 6's MCP wrap reuses the same functions.

## Task Commits

1. **Task 1: Lock run.json schema_version 1** - resolved by user to option-a (no commit; decision recorded in run.py)
2. **Task 2: End-to-end kcs start writes run.json** - `15fbc3a` (test, RED) + `224ddb4` (feat, GREEN)

**Plan metadata:** `223f656` (docs: complete plan)

_Note: Task 2 followed TDD (test → feat)._

## Files Created/Modified
- `pyproject.toml` - uv package, `kcs` console script, pytest/ruff dev deps, ruff lint select pinned to stable defaults
- `uv.lock` - locked pytest 9.1.1, ruff 0.16.5, hatchling
- `.gitignore` - ignores runs/, .venv/, caches, *.pyc (kept templates)
- `src/kcs_core/station.py` - `parse_station` + frozen `Station`/`Ambiguous`/`NamedPeg`/`Unparseable`
- `src/kcs_core/run.py` - `start_run`, `sha256_file`, `unique_run_dir`, `slugify`, `StartRunError`
- `src/kcs_cli/main.py` - argparse `kcs start` and `kcs parse-station`
- `src/kcs_core/__init__.py`, `src/kcs_cli/__init__.py` - empty package markers
- `tests/test_station.py`, `tests/test_run.py` - 18 unit tests
- `tests/fixtures/tiny.csv` - small committed UTF-8 CSV for hashing

## Decisions Made
- **run.json schema_version 1** (option-a): one manifest per run dir with `schema_version`/`run_id`/`created_at`/`cwd`/`label`/`status`/`sources[]`/`stations[]`; sources carry path/size/sha256/file_type/role; stations carry original/metres-string/canonical_id/provenance. Locked by the user.
- `start_run` requires an explicit source list (D-05) and validates everything before creating the run dir (D-07, D-10).
- `canonical_id = str(metres)` so different spellings of the same station share one identity (D-12).
- Local aware `created_at` via `datetime.now().astimezone().isoformat()` (A5).

## Deviations from Plan

### Auto-fixed Issues

**1. [Pattern reference bug - compact ambiguous interpretation]**
- **Found during:** Task 2 (station.py implementation)
- **Issue:** PATTERNS.md reproduced a compact-interpretation expression `_dec(digits)*1000 + _dec(dec)` that for `30.087` yields `30087.087`, contradicting the plan's must-have truth ("interpretations 30.087 m and 30087 m").
- **Fix:** Interpreted the fractional tail as the metre segment after the separator: `_dec(digits)*1000 + _dec(dec[1:])` so `30.087` → 30087 m, matching the authoritative plan text.
- **Files modified:** src/kcs_core/station.py
- **Verification:** `tests/test_station.py::test_ambiguous_30_087_flagged`
- **Committed in:** 224ddb4

**2. [Rule 1 - Ruff default rule noise]**
- **Found during:** Task 2 (ruff check)
- **Issue:** ruff 0.16's default set flags intentional choices (`datetime.now()` DTZ005, `re.I` FURB167, verbose `Decimal` FURB157).
- **Fix:** Pinned `[tool.ruff.lint] select = ["E4","E7","E9","F"]` (stable classic defaults) and removed an unused `Unparseable` import (genuine F401).
- **Files modified:** pyproject.toml, src/kcs_cli/main.py
- **Verification:** `uv run ruff check src tests` clean, `ruff format --check` clean
- **Committed in:** 224ddb4

---

**Total deviations:** 2 auto-fixed (1 pattern-reference correction, 1 lint config)
**Impact on plan:** Both confined to correctness/cleanliness; no scope creep. Sources remain byte-identical; the locked schema matches option-a.

## Issues Encountered
- `uv run pytest` output was truncated by the local `rtk` proxy; the full log was read directly to confirm RED (import error) and GREEN (18 passed). Not a code issue.
- pytest resolved to 9.1.1 and ruff to 0.16.5 (CLAUDE.md locked 0.16.4; 0.16.5 satisfies `>=0.16`, same patch line). No package-legitimacy concern.

## User Setup Required
None - no external service configuration required. Local command: `uv run kcs start --source <csv> --station Km30+087` (PYTHONUTF8=1 on Windows console for Vietnamese paths).

## Next Phase Readiness
- `run.json` schema_version 1 and station identity are in place; Phase 2 can read the manifest and reuse `parse_station` for tabulated quantity work.
- Sources remain immutable; later phases must call the same hash-guard before reading recorded sources.
- No blockers for the next plan (01-02, `kcs check` / hash-guard).

---
*Phase: 01-immutable-kcs-run*
*Completed: 2026-08-28*

## Self-Check: PASSED

All plan files exist and all commits are present in git history.

**Files found:** pyproject.toml, src/kcs_core/station.py, src/kcs_core/run.py, src/kcs_cli/main.py, tests/test_station.py, tests/test_run.py, tests/fixtures/tiny.csv, 01-01-SUMMARY.md
**Commits found:** `15fbc3a` (RED test), `224ddb4` (GREEN feat), `223f656` (docs plan complete)
