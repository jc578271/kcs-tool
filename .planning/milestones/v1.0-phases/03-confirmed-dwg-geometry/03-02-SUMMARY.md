---
phase: 03-confirmed-dwg-geometry
plan: 02
subsystem: geometry
tags: [profile, mapping, approval, token, gap-tolerance, override]

# Dependency graph
requires:
  - phase: 03-confirmed-dwg-geometry
    plan: 01
    provides: MappingProfile, RoleRule, propose_candidates, confirm_section, ApprovalToken, summary_hash, write_profile
provides:
  - load_profile / write_profile round-trip for mapping_profile/v1 (MAP-01)
  - apply_run_override (run-local, no version bump) and promote_profile (new version) (D-06)
  - profile_snapshot.json of the effective profile used at confirm time (D-06)
  - token_valid gate wired into compute_section_areas and assert_writable (D-05)
  - set_run_gap_tolerance / effective_gap_tolerance with units metres (D-09)
affects: [03-03, 03-04, 03-05, phase-4, phase-6]

# Actuals (#2632) — pairs with the plan's `estimate` (42000 tokens, low confidence).
actuals:
  tokens: 2745
  tasks: 3
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "load_profile rebuilds MappingProfile with Decimal gap_tolerance from UTF-8 profile.json"
    - "run-local corrections live in run_dir/overrides.json; promote bumps the integer version and writes a new profile.json"
    - "confirm_section snapshots the effective profile (version, gap_tolerance, units, rules) so a later promote cannot rewrite history"
    - "token_valid(summary_hash == token.summary_hash) is the single D-05 gate used by compute_section_areas and assert_writable"

key-files:
  created:
    - tests/test_profile.py
  modified:
    - src/kcs_core/profile.py
    - src/kcs_core/area.py

key-decisions:
  - "load_profile accepts a run directory or a profile.json path and restores gap_tolerance as Decimal (MAP-01)"
  - "apply_run_override writes run_dir/overrides.json and never touches MappingProfile.version or the reusable rules (D-06)"
  - "promote_profile reads overrides.json, ensures each overridden role is represented, bumps version 1 -> 2, and writes profile.json (D-06)"
  - "confirm_section writes profile_snapshot.json of the effective profile used; a later promote cannot rewrite that snapshot (D-06)"
  - "token_valid is exported and wired into compute_section_areas and assert_writable as the D-05 hash gate"
  - "gap_tolerance default is Decimal 0.010 metres; a run override lives only in overrides.json and is persisted on the snapshot (D-09)"

patterns-established:
  - "overrides.json holds both role handle overrides and the gap_tolerance/units override in one run-local file"
  - "profile snapshot is written at confirm time, not at promote time, so history is immutable"

requirements-completed: [MAP-01, MAP-02]

coverage:
  - id: D1
    description: "write_profile then load_profile round-trips schema_version 1, version, units metres, Decimal gap_tolerance 0.010, and the same role rules (MAP-01)"
    requirement: MAP-01
    verification:
      - kind: unit
        ref: "tests/test_profile.py#test_write_load_roundtrip"
        status: pass
    human_judgment: false
  - id: D2
    description: "propose_candidates is idempotent and never sets an approved flag; as-built and k-boundary rules still only propose (MAP-01, MAP-02, D-04)"
    requirement: MAP-02
    verification:
      - kind: unit
        ref: "tests/test_profile.py#test_propose_idempotent"
        status: pass
      - kind: unit
        ref: "tests/test_profile.py#test_propose_never_approves"
        status: pass
      - kind: unit
        ref: "tests/test_profile.py#test_asbuilt_and_k_rules"
        status: pass
    human_judgment: false
  - id: D3
    description: "apply_run_override keeps MappingProfile.version at 1 and leaves the reusable profile.json rules unchanged; promote_profile writes version 2 (D-06)"
    requirement: MAP-01
    verification:
      - kind: unit
        ref: "tests/test_profile.py#test_run_local_override_does_not_bump_version"
        status: pass
      - kind: unit
        ref: "tests/test_profile.py#test_promote_creates_new_version"
        status: pass
    human_judgment: false
  - id: D4
    description: "confirm_section snapshots the effective profile; a later promote does not rewrite the snapshot (D-06)"
    requirement: MAP-01
    verification:
      - kind: unit
        ref: "tests/test_profile.py#test_run_records_snapshot"
        status: pass
    human_judgment: false
  - id: D5
    description: "changing a handle in a confirmed summary makes token_valid False and compute_section_areas raises AreaError (D-05, T-03-07)"
    requirement: MAP-02
    verification:
      - kind: unit
        ref: "tests/test_profile.py#test_change_invalidates_token"
        status: pass
    human_judgment: false
  - id: D6
    description: "gap_tolerance defaults to Decimal 0.010 metres; a run override of 0.005 is the effective value in overrides.json while profile.json stays 0.010, and the snapshot persists the effective value with units (D-09)"
    requirement: MAP-01
    verification:
      - kind: unit
        ref: "tests/test_profile.py#test_gap_tolerance_default"
        status: pass
      - kind: unit
        ref: "tests/test_profile.py#test_run_override_tolerance"
        status: pass
      - kind: unit
        ref: "tests/test_profile.py#test_effective_value_persisted"
        status: pass
    human_judgment: false

# Metrics
duration: 20min
completed: 2026-08-30
status: complete
---

# Phase 3 Plan 2: Persisted Mapping Profile, Run-Local Override vs Promote, Token Invalidation, and gap_tolerance Summary

**Persisted mapping_profile/v1 with load_profile round-trip, propose-only candidates, run-local overrides that stay off the reusable profile until promote, a confirm-time profile snapshot, a token_valid gate wired into area compute, and a units-metres gap_tolerance override**

## Performance

- **Duration:** 20 min
- **Started:** 2026-08-30
- **Completed:** 2026-08-30
- **Tasks:** 3
- **Files modified:** 3

## Accomplishments
- `load_profile` rebuilds a `MappingProfile` from UTF-8 `profile.json`, restoring `gap_tolerance` as `Decimal` (MAP-01).
- `propose_candidates` is idempotent and never sets an approved flag; as-built and k-boundary rules still only propose (MAP-01, MAP-02, D-04).
- `apply_run_override` records a run-local role correction in `run_dir/overrides.json` without bumping `MappingProfile.version` or touching the reusable rules (D-06).
- `promote_profile` reads those overrides, ensures each overridden role is represented, bumps the integer version (1 -> 2), writes a new `profile.json`, and returns the new profile (D-06).
- `confirm_section` now writes `profile_snapshot.json` capturing the effective profile (version, gap_tolerance, units, rules) actually used, so a later promote cannot rewrite history (D-06).
- `token_valid` is exported and wired into `compute_section_areas` and `assert_writable` as the single D-05 hash gate; a changed handle invalidates the token and compute raises `AreaError` (D-05, T-03-07).
- `set_run_gap_tolerance` / `effective_gap_tolerance` record a units-metres override in `overrides.json` while `profile.json` keeps the 0.010 default; the effective value is persisted on the confirm-time snapshot (D-09).

## Task Commits

Each task was committed atomically:

1. **Task 1: Persist mapping_profile/v1 and propose without approving** - `6a742bf` (test: RED)
2. **Task 2: Run-local override versus promote, plus token invalidation** - `c74885b` (feat: GREEN)
3. **Task 3: Record gap_tolerance units and run override** - `c74885b` (feat: GREEN)

**Plan metadata:** `20eb2a6` (docs: revise plans based on checker feedback)

_Note: The three TDD tasks share one test file and one interdependent implementation (all functions live in `profile.py` and share `overrides.json`), so the RED was a single collection-blocking import error and the GREEN was committed as one coherent `feat` covering all three tasks' functions._

## Files Created/Modified
- `src/kcs_core/profile.py` - `load_profile`, `apply_run_override`, `promote_profile`, `token_valid`, `set_run_gap_tolerance`, `effective_gap_tolerance`, `_write_profile_snapshot`; `confirm_section` now snapshots the effective profile
- `src/kcs_core/area.py` - `compute_section_areas` and `assert_writable` now use `token_valid` (D-05)
- `tests/test_profile.py` - 11 tests covering round-trip, propose-not-approve, override vs promote, snapshot immutability, token invalidation, and gap_tolerance

## Decisions Made
- `load_profile` accepts a run directory or a `profile.json` path and restores `gap_tolerance` as `Decimal` (MAP-01).
- Run-local corrections live in `run_dir/overrides.json`; `promote_profile` bumps the integer version and writes a new `profile.json` (D-06).
- The profile snapshot is written at confirm time, not promote time, so history is immutable (D-06).
- `token_valid` is the single D-05 gate used by both `compute_section_areas` and `assert_writable`.
- `gap_tolerance` default is `Decimal("0.010")` metres; a run override lives only in `overrides.json` and is persisted on the snapshot (D-09).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `write_profile` was not imported in `profile.py`**
- **Found during:** Task 2 (GREEN)
- **Issue:** `promote_profile` called `write_profile` but `profile.py` only imported `write_approvals, write_summary` from `result.py`, raising `NameError`.
- **Fix:** Added `write_profile` to the `from kcs_core.result import ...` line.
- **Files modified:** src/kcs_core/profile.py
- **Verification:** test_promote_creates_new_version and test_run_records_snapshot pass.
- **Committed in:** c74885b (GREEN)

**2. [Rule 3 - Blocking] Test file import referenced `write_profile` from the wrong module**
- **Found during:** Task 1 (GREEN)
- **Issue:** `tests/test_profile.py` imported `write_profile` from `kcs_core.profile`, but it lives in `kcs_core.result`.
- **Fix:** Moved the `write_profile` import to `from kcs_core.result import write_profile`.
- **Files modified:** tests/test_profile.py
- **Verification:** test_write_load_roundtrip passes.
- **Committed in:** c74885b (GREEN)

**3. [Rule 1 - Bug] `summary_hash` became an unused import in `area.py`**
- **Found during:** Task 2 (GREEN)
- **Issue:** After wiring `token_valid` into `compute_section_areas` and `assert_writable`, `summary_hash` was no longer referenced in `area.py`.
- **Fix:** Removed the unused `summary_hash` import (ruff would flag it).
- **Files modified:** src/kcs_core/area.py
- **Verification:** ruff check passes; full suite green.
- **Committed in:** c74885b (GREEN)

---

**Total deviations:** 3 auto-fixed (2 Rule 3 blocking, 1 Rule 1 bug)
**Impact on plan:** All auto-fixes were necessary for correctness (missing import, wrong import module, unused import). No scope creep.

## Issues Encountered
- The initial `Write` of `tests/test_profile.py` was truncated to the first 4 tests; the Task 2 and Task 3 tests were appended via a follow-up `Edit`. This is a tooling artifact, not a plan deviation.
- `uv run pytest` does not include dev extras; tests run with `uv run --extra dev pytest` (project tooling detail, consistent with 03-01).

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- A KCS engineer can store a mapping profile that only proposes roles, keep corrections run-local unless promoted, see a stale approval refuse compute, and inspect the effective gap_tolerance with units.
- Ready for 03-03 (midpoint-split local regions, discover-time dual-region assignment) and 03-04 (repair proposals, profile promote, `effective_tolerance` read from the profile/overrides snapshot).
- Phase 4 can consume the confirmed K-region IDs, polygons, role picks, and the profile snapshot.

## Self-Check: PASSED

- All 3 modified files exist (profile.py, area.py, test_profile.py).
- Both commits present: 6a742bf (RED), c74885b (GREEN).
- `uv run --extra dev pytest tests/test_profile.py tests/test_confirm.py tests/test_area.py -x` → 21 passed.
- Full suite `uv run --extra dev pytest` → 123 passed.
- `ruff check` on modified files → All checks passed.
- geometry.py and main.py untouched (wave-mate 03-03 owns those).

---
*Phase: 03-confirmed-dwg-geometry*
*Completed: 2026-08-30*
