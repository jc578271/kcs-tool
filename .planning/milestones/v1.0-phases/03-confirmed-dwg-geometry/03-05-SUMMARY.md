---
phase: 03-confirmed-dwg-geometry
plan: 05
subsystem: geometry
tags: [area, shapely, decimal, paused-run, assert-writable, geo-01, geo-02, map-04]

# Dependency graph
requires:
  - phase: 03-confirmed-dwg-geometry
    plan: 01
    provides: StationArea, compute_section_areas, assert_writable, AreaError, confirm_section, token_valid
  - phase: 03-confirmed-dwg-geometry
    plan: 04
    provides: confirmed closures / repairs that feed summaries/{section_id}.json
provides:
  - remaining GEO-01 kinds (existing-asbuilt, design-asbuilt, k95, k98) from confirmed role pairs
  - disconnected component sums and unary_union+polygonize lobe split without signed netting
  - named invalid-geometry exception list ordered by station metres then component_id
  - compute_areas payload with run_status paused|complete, provisional section rows, totals omitted while paused
  - assert_writable CAD/Excel write guard (unanswered sections, stale token, duplicate handle)
  - kcs areas writes areas.json even when paused and returns 2
affects: [phase-4, phase-6]

# Actuals (#2632) — pairs with the plan's `estimate` (52000 tokens, low confidence).
actuals:
  tokens: 7840    # chars/4 over the realized diff (31363 chars)
  tasks: 3
  commits: 7

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "kinds from confirmed role pairs only; CAD text is provenance_text, never K identity (D-15)"
    - "unary_union then polygonize; is_valid / is_valid_reason gate; no make_valid (D-13, D-16)"
    - "unavailable kinds keep total None + unavailable_reason, never Decimal 0 (D-07)"
    - "compute_areas walks sections.json; paused omits totals; complete totals are Decimal strings"
    - "kcs areas writes areas.json before the CAD/Excel guard; assert_writable is not the areas-json gate"

key-files:
  created: []
  modified:
    - src/kcs_core/area.py
    - src/kcs_cli/main.py
    - src/kcs_core/result.py
    - tests/test_area.py
    - tests/test_confirm.py

key-decisions:
  - "compute_areas does not raise just because the run is paused; confirmed sections stay in the payload labelled provisional"
  - "write_areas persists the compute_areas dict (run_status/sections/optional totals) instead of wrapping StationArea lists"
  - "CLI areas never calls assert_writable; that function remains the later CAD/Excel write guard"
  - "complete totals serialize via Decimal.normalize() so 20+20 is the string 40, not 40.0"

patterns-established:
  - "paused run: per-section provisional rows, no totals key, CLI exit 2"
  - "areas.json persist is allowed while paused; CAD/Excel write is not"

requirements-completed: [GEO-01, GEO-02, MAP-04]

coverage:
  - id: D1
    description: "existing-asbuilt and design-asbuilt compute with positive Decimal totals when all three roles are confirmed (GEO-01 kinds)"
    requirement: GEO-01
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_existing_asbuilt_and_design_asbuilt"
        status: pass
    human_judgment: false
  - id: D2
    description: "not-applicable as-built leaves existing-asbuilt and design-asbuilt unavailable with reason no-hc and total None, never Decimal 0; existing-design still computes (D-07)"
    requirement: GEO-01
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_na_asbuilt_unavailable"
        status: pass
    human_judgment: false
  - id: D3
    description: "two valid 2-by-2 squares for existing-design yield two components each Decimal 4 and total Decimal 8 with distinct component_id values (D-12)"
    requirement: GEO-01
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_disconnected_sum"
        status: pass
    human_judgment: false
  - id: D4
    description: "crossing confirmed role lines split into simple lobes; each lobe is positive and the total is the sum, not a signed difference (D-13)"
    requirement: GEO-01
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_crossing_lobes_no_netting"
        status: pass
    human_judgment: false
  - id: D5
    description: "confirmed K polygon keeps class k95 and region_id k95-30620-a even if nearby CAD text says K98 leftover; suggested_order is stored but is not identity (D-15)"
    requirement: GEO-01
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_k_region_confirmed_class"
        status: pass
      - kind: unit
        ref: "tests/test_area.py#test_k_suggested_order_not_identity"
        status: pass
    human_judgment: false
  - id: D6
    description: "self-intersecting and unclosed components stay on a named exception list, omitted from approved totals, ordered by station metres then component_id; no make_valid (D-16, GEO-02)"
    requirement: GEO-02
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_self_intersection_exception"
        status: pass
      - kind: unit
        ref: "tests/test_area.py#test_unclosed_exception"
        status: pass
      - kind: unit
        ref: "tests/test_area.py#test_exception_order"
        status: pass
    human_judgment: false
  - id: D7
    description: "two discovered sections with only one confirmed yield run_status paused, no totals key, and the confirmed section labelled provisional; confirming the second yields complete and totals existing-design 40 (D-11)"
    requirement: MAP-04
    verification:
      - kind: unit
        ref: "tests/test_confirm.py#test_paused_two_sections"
        status: pass
      - kind: unit
        ref: "tests/test_confirm.py#test_complete_when_all_confirmed"
        status: pass
    human_judgment: false
  - id: D8
    description: "assert_writable raises AreaError while paused, on stale summary hash, and when a source handle appears on two confirmed summaries (MAP-04, D-03, T-03-07)"
    requirement: MAP-04
    verification:
      - kind: unit
        ref: "tests/test_confirm.py#test_assert_writable_paused"
        status: pass
      - kind: unit
        ref: "tests/test_confirm.py#test_assert_writable_stale_token"
        status: pass
      - kind: unit
        ref: "tests/test_confirm.py#test_assert_writable_duplicate_handle"
        status: pass
    human_judgment: false
  - id: D9
    description: "kcs areas writes areas.json with provisional rows and returns 2 when the run is paused (MAP-04)"
    requirement: MAP-04
    verification:
      - kind: unit
        ref: "tests/test_confirm.py#test_cli_areas_exit_2_when_paused"
        status: pass
    human_judgment: false

# Metrics
duration: 21min
completed: 2026-08-30
status: complete
---

# Phase 03 Plan 05: Confirmed Section Areas Summary

**Per-station GEO-01 kinds with lobe split, named invalid exceptions, and a paused run that omits totals and fails assert_writable until every section has a matching token**

## Performance

- **Duration:** 21 min (tasks 1-2 plus task-3 RED already on HEAD; this resume implemented task-3 GREEN after a 429 crash)
- **Started:** 2026-08-30T13:16:19Z
- **Completed:** 2026-08-30T13:37:00Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- Remaining GEO-01 kinds (existing-asbuilt, design-asbuilt, k95, k98) compute from confirmed role pairs; not-applicable roles stay labelled gaps with total None
- Disconnected valid regions sum; crossing lobes split via unary_union then polygonize without signed netting; invalid rings stay on a named exception list
- `compute_areas` walks `sections.json`, labels confirmed rows `provisional` while any required checkpoint is unanswered, and omits the `totals` key until complete
- `kcs areas` always writes `areas.json` and returns 2 when paused; `assert_writable` remains the CAD/Excel guard (paused / stale token / duplicate handle)

## Task Commits

Each task was committed atomically:

1. **Task 1 RED: remaining kinds / NA / K regions** - `da92ecc` (test)
2. **Task 1 GREEN: remaining kinds / NA / K regions** - `3a5b464` (feat)
3. **Task 2 RED: disconnected sums, lobes, invalid exceptions** - `07ceaf2` (test)
4. **Task 2 GREEN: disconnected sums, lobe split, named exceptions** - `7232b5f` (feat)
5. **Task 3 RED: paused run and write guard** - `17f7263` (test)
6. **Task 3 GREEN: pause the run and refuse writes without matching tokens** - `3f8cffd` (feat)

**Plan metadata:** pending `docs(03-05): complete plan`

_Note: TDD tasks have RED then GREEN commits. Tasks 1-2 and task-3 RED were already on HEAD when this executor resumed after the 429 crash._

## Files Created/Modified

- `src/kcs_core/area.py` - remaining kinds, lobe split, exceptions, `compute_areas`, paused `run_status`
- `src/kcs_cli/main.py` - `kcs areas` writes even when paused and returns 2
- `src/kcs_core/result.py` - `write_areas` persists the `compute_areas` payload
- `tests/test_area.py` - kinds, D-07, D-12, D-13, D-15, D-16, exception order
- `tests/test_confirm.py` - paused run, `assert_writable`, CLI exit 2

## Decisions Made

- `compute_areas` computes every section with a valid token even while the run is paused; unanswered sections are omitted from `sections` rather than raising
- When paused, the payload has no `totals` key (not null)
- `write_areas` dumps that payload so `areas.json` carries `run_status` / `provisional` / optional `totals`
- CLI `areas` does not call `assert_writable`; provisional rows are not a write license for CAD/Excel
- Complete kind totals use `format(Decimal.normalize(), "f")` so integer sums serialize as `"40"` not `"40.0"`

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] write_areas now accepts the compute_areas payload**
- **Found during:** Task 3 (Pause the run and refuse writes without matching tokens)
- **Issue:** `write_areas` wrapped `sid -> list[StationArea]` and could not persist `run_status` / `provisional` / optional `totals`
- **Fix:** `write_areas` dumps the JSON-safe `compute_areas` dict; `compute_areas` serializes Decimals as strings
- **Files modified:** `src/kcs_core/result.py`, `src/kcs_core/area.py`, `src/kcs_cli/main.py`
- **Verification:** `test_cli_areas_exit_2_when_paused` and `test_cli_discover_confirm_areas` read `areas.json`
- **Committed in:** `3f8cffd` (Task 3 GREEN)

**2. [Rule 1 - Bug] complete totals serialized as "40.0"**
- **Found during:** Task 3 GREEN (`test_complete_when_all_confirmed`)
- **Issue:** `str(Decimal("20.0") + Decimal("20.0"))` is `"40.0"`; the test expects `"40"`
- **Fix:** serialize complete totals with `format(v.normalize(), "f")`
- **Files modified:** `src/kcs_core/area.py`
- **Verification:** `tests/test_confirm.py#test_complete_when_all_confirmed`
- **Committed in:** `3f8cffd` (Task 3 GREEN)

### Resume / test placement

**3. 429 crash resume**
- Tasks 1-2 GREEN and task-3 RED were already on HEAD (`da92ecc` .. `17f7263`). This executor implemented task-3 GREEN only and did not redo tasks 1-2 or rewrite `area.py` from scratch.

**4. test_exception_order landed in RED commit `17f7263`**
- The D-16 ordering test was committed with the task-3 RED batch rather than task-2 GREEN. Behavior was already implemented in `7232b5f`; the test passes against that code.

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 bug) plus resume/test-placement notes
**Impact on plan:** `result.py` was out of `files_modified` but required for the payload shape the tests read. No scope creep.

## Issues Encountered

- Executor resumed after a 429 crash; task-3 RED already imported `compute_areas`, so collection failed until GREEN landed
- Fresh worktree venv lacked the `dev` extra; `uv sync --extra dev` installed the already-declared pytest/ruff extras (not a new package)

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Per-station areas, paused `run_status`, and `assert_writable` are ready for AEA volumes and CAD/Excel writers
- Later writers must call `assert_writable` before drawing or filling; `areas.json` alone is not a write license
- No `make_valid` in `area.py`

---
*Phase: 03-confirmed-dwg-geometry*
*Completed: 2026-08-30*

## Self-Check: PASSED
