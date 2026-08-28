---
phase: 01-immutable-kcs-run
plan: 02
subsystem: core
tags: [kcs_core, run.json, hash-guard, station-resolution, verify_sources, check]

requires: [01-01]
provides:
  - verify_sources hash-guard locking a run on path/content change
  - --resolve-station ORIG=METRES for Ambiguous/NamedPeg confirmation
  - collect-all source validation, path-dedup, Vietnamese round-trip, empty-label preservation
affects: [phase-2-quantities, phase-6-audit]

actuals:
  tokens: 2963    # chars/4 over realized diff (~11.9k chars src+tests)
  tasks: 3
  commits: 6

tech-stack:
  added: []
  patterns:
    - Explicit resolution dict (original -> metres string), never a prompt (D-10)
    - NamedPeg metres come only from --resolve-station, never from label/neighbours (D-11)
    - verify_sources locks without ever re-baselining sources[].sha256 (D-14)
    - Lock write is the only allowed mutation of an existing run

key-files:
  created: []
  modified:
    - src/kcs_core/run.py
    - src/kcs_cli/main.py
    - tests/test_run.py

key-decisions:
  - "resolve_station dict maps the exact stripped original string to a metres string; Ambiguous accepts only a value equal to one interpretation's str(metres); NamedPeg accepts any explicit Decimal"
  - "verify_sources writes lock{reason,path[,expected,actual]} and status locked; sha256 stays as first recorded"
  - "kcs check --run accepts a dir path or a run_id under cwd/runs/; exits 0 active, 2 locked"
  - "role applies to every source record; empty label stays empty (cwd.name only when label is None)"

requirements-completed: [ING-01, ING-02, ING-06]

coverage:
  - id: D7
    description: "collect-all validation and empty-source failure create no run"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_validation_reports_all_and_no_run, test_empty_sources_no_run"
        status: pass
    human_judgment: false
  - id: D8
    description: "path-dedup by normcase abspath; same-hash distinct paths kept"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_dedup_by_resolved_path, test_distinct_paths_same_hash_kept"
        status: pass
    human_judgment: false
  - id: D10
    description: "Ambiguous resolved only with matching --resolve-station; metres not auto-picked"
    requirement: ING-02
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_resolve_ambiguous_30_087, test_resolve_must_match_an_interpretation"
        status: pass
    human_judgment: false
  - id: D11
    description: "NamedPeg metres come only from --resolve-station, never the label"
    requirement: ING-02
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_named_peg_with_explicit_metres"
        status: pass
    human_judgment: false
  - id: D12
    description: "different spellings share canonical_id; originals preserved"
    requirement: ING-02
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_shared_canonical_two_spellings"
        status: pass
    human_judgment: false
  - id: D13
    description: "verify_sources recomputes sha256 per recorded path before deciding active"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_hash_guard_locks_run_on_change"
        status: pass
    human_judgment: false
  - id: D14
    description: "content change locks run; sha256 never re-baselined"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_hash_guard_locks_run_on_change"
        status: pass
    human_judgment: false
  - id: D15
    description: "renamed/missing source locks run; no hash-search relink"
    requirement: ING-01
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_renamed_source_requires_new_run"
        status: pass
    human_judgment: false
  - id: ING06-encoding
    description: "Vietnamese path/label round-trip; ensure_ascii False; empty label stays empty"
    requirement: ING-06
    verification:
      - kind: unit
        ref: "tests/test_run.py::test_vietnamese_preserved, test_empty_label_stays_empty"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-08-28
status: complete
---

# Phase 01: Immutable KCS Run — Plan 02 Summary

**Station resolution via --resolve-station, a verify_sources hash-guard that locks a run on path/content change, and collect-all source validation with Vietnamese identity preserved**

## Performance

- **Duration:** ~25 min
- **Started:** 2026-08-28T09:16:24Z
- **Completed:** 2026-08-28
- **Tasks:** 3
- **Commits:** 6
- **Files modified:** 3

## Accomplishments
- `start_run` now takes `resolve_station: dict[str, str]` (original -> metres string). `Ambiguous` stations (e.g. `30.087`) complete a run only when the metres string equals one interpretation (`30.087` or `30087`); `NamedPeg` stations (e.g. `30-NC27`) only with an explicit metres value that never comes from the peg label or a neighbouring station (D-10, D-11, D-12).
- `kcs start --resolve-station ORIG=METRES` (repeatable, split on first `=`) and `--role` added; no second parser in the driver.
- `verify_sources(run_dir) -> 'active'|'locked'` recomputes SHA-256 per recorded path. A missing path locks with `reason: source_missing`; a digest change locks with `reason: source_hash_mismatch`. `sources[].sha256` is never re-baselined (D-13, D-14, D-15). `kcs check --run <dir|run_id>` reports the status (0 active / 2 locked).
- Empty source list now raises `StartRunError` (was creating an empty run); path-dedup and same-hash-distinct-paths behavior confirmed. Vietnamese paths/labels round-trip with `ensure_ascii=False`; an empty label stays empty (`cwd.name` only when `label is None`); `role` applies to every source record.

## Task Commits

1. **Task 1: Persist explicit station resolution on start** - `fc0e4ed` (test) + `6238988` (feat)
2. **Task 2: Hash-guard locks a run on content or path change** - `e5fd2c7` (test) + `484ce85` (feat)
3. **Task 3: Validate the whole source list and keep Vietnamese identity** - `9eed928` (test) + `c85b00b` (feat)

_All three tasks followed TDD (test → feat)._

## Files Modified
- `src/kcs_core/run.py` - `resolve_station`/`role` params on `start_run`; `_collect_stations` resolution logic; `verify_sources`; empty-source guard; `_metres` Decimal helper
- `src/kcs_cli/main.py` - `--resolve-station`, `--role` on `start`; `check` subcommand; AMBIGUOUS uppercase in `parse-station`
- `tests/test_run.py` - 17 new tests (resolution, hash-guard, validation, Vietnamese)

## Decisions Made
- `resolve_station` keys on the exact stripped original string; Ambiguous accepts only an interpretation-matching value (no default pick), NamedPeg accepts an explicit Decimal. The chosen metres is stored in the station record (`original` + `metres` + `canonical_id`), making the resolution replayable without a separate audit field.
- `verify_sources` lock record: `status: locked` plus `lock: {reason, path[, expected, actual]}`. Sources stay byte-identical; no relink or hash-search function exists.
- `kcs check --run` accepts a run directory path or a run_id resolved under `cwd/runs/` (D-13). Exit code 2 for locked so scripts can branch.

## Deviations from Plan
None - plan executed exactly as written.

## Issues Encountered
- `uv run pytest` output is truncated by the local `rtk` proxy; the full log was read directly via `~/AppData/Local/rtk/tee/`. Not a code issue.
- One test initially passed a `Path` object into `main(["check", "--run", run_dir])`, which argparse cannot index (`WindowsPath` is not subscriptable). Fixed the test to pass `str(run_dir)`.

## User Setup Required
None - no external service configuration. Local command: `uv run kcs start --source <csv> --station 30.087 --resolve-station 30.087=30087`, `uv run kcs check --run <run_id>` (PYTHONUTF8=1 for Vietnamese paths).

## Next Phase Readiness
- `verify_sources` is the hash-guard Phase 2 must call before reading recorded sources.
- `resolve_station` gives a replayable, auditable station identity for quantity work.
- No blockers for the next plan.

---
*Phase: 01-immutable-kcs-run*
*Completed: 2026-08-28*

## Self-Check: PASSED

All plan files exist and all commits are present in git history.

**Files found:** src/kcs_core/run.py, src/kcs_cli/main.py, tests/test_run.py, 01-02-SUMMARY.md
**Commits found:** `fc0e4ed`, `6238988`, `e5fd2c7`, `484ce85`, `9eed928`, `c85b00b`
