---
phase: 03-confirmed-dwg-geometry
plan: 03
subsystem: geometry
tags: [ezdxf, dxf, discover, region, assignment, d03]

# Dependency graph
requires:
  - phase: 03-confirmed-dwg-geometry
    plan: 01
    provides: Region, SectionProposal, discover, confirm_section, compute_section_areas, parse_station
provides:
  - region-bounded discover with midpoint-split section local regions (D-01, D-02)
  - low-confidence nearest-label suggestions with evidence, never auto-confirmed (D-02)
  - D-03 dual-region block at discover, confirm, and compute with persisted assignments.json
  - CLI discover --assign Path
affects: [03-04, 03-05, phase-4, phase-6]

# Actuals (#2632) — pairs with the plan's `estimate` (45000 tokens, low confidence).
actuals:
  tokens: 2465    # chars/4 over the realized diff (9859 chars)
  tasks: 3
  commits: 5

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "discover splits the user region at midpoints between sorted parseable Station TEXT inserts into section local regions"
    - "a slice with geometry but no unique parseable label is confidence low with evidence {nearest_text, distance, handle}"
    - "an entity in two section local regions blocks both until an explicit assignment places it in exactly one"
    - "discover(assign=) reads the kwarg or run_dir/assignments.json and persists a non-empty mapping"

key-files:
  created:
    - tests/test_geometry.py
  modified:
    - src/kcs_core/geometry.py
    - src/kcs_cli/main.py

key-decisions:
  - "discover splits the region at midpoints between sorted parseable Station TEXT inserts; each slice is a section local region (D-02)"
  - "a slice with geometry but no unique parseable label is confidence low with evidence {nearest_text, distance, handle}; station is the nearest parseable Station or None; never auto-confirmed (D-02)"
  - "Ambiguous/NamedPeg/Unparseable labels stay in evidence, not silent identity (D-02)"
  - "a degenerate zero-area region returns [] (MAP-02 empty)"
  - "an unassigned contested handle is omitted from every counted entity list and blocks both sections until assigned (D-03)"
  - "discover(assign=) reads the kwarg or run_dir/assignments.json and persists a non-empty mapping so ownership survives the process (D-03)"
  - "tests use a tmp_path run_dir so assignments.json never leaks into the repo cwd"

patterns-established:
  - "region-bounded discovery with midpoint-split section local regions"
  - "low-confidence nearest-label suggestion with evidence, never auto-confirmed"
  - "D-03 dual-region block enforced at discover, confirm, and compute"

requirements-completed: [ING-03, MAP-02]

coverage:
  - id: D1
    description: "discover is bounded by the user region: disjoint entities are omitted, exact edges are included, one step outside is excluded, and a zero-area or empty bbox returns [] (D-01, MAP-02)"
    requirement: ING-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_outside_region_ignored"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_on_boundary_included"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_one_unit_outside_excluded"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_empty_region"
        status: pass
    human_judgment: false
  - id: D2
    description: "discover returns an ordered list of SectionProposal by canonical metres; a slice with no unique parseable label is confidence low with evidence and is never auto-confirmed (D-02)"
    requirement: MAP-02
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_ordered_by_metres"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_unique_confidence"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_low_confidence_nearest"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_ambiguous_text_not_silent"
        status: pass
    human_judgment: false
  - id: D3
    description: "an entity in two section local regions blocks both at discover; confirm refuses a blocked section without assignment; compute refuses a handle on two confirmed summaries; assignment persists on the run and the confirmed summary (D-03)"
    requirement: MAP-02
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_entity_in_two_regions_blocks_both"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_explicit_assignment_clears_one"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_assignment_persisted"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_no_double_count"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_confirm_refuses_blocked"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_compute_refuses_shared_handle"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_assign_then_unique_compute"
        status: pass
    human_judgment: false

# Metrics
duration: 40min
completed: 2026-08-30
status: complete
---

# Phase 3 Plan 3: Region-Bounded Discovery, Low-Confidence Labels, and D-03 Dual-Region Block Summary

**discover splits the user region into section local regions at midpoints between parseable station labels, emits low-confidence nearest-label suggestions with evidence that are never auto-confirmed, and blocks both sections when an entity sits in two local regions until an explicit assignment persists on the run and the confirmed summary**

## Performance

- **Duration:** 40 min
- **Started:** 2026-08-30
- **Completed:** 2026-08-30
- **Tasks:** 3
- **Files modified:** 3

## Accomplishments
- `discover` is bounded by the user region (D-01): disjoint entities are omitted, exact edges are included, one step outside is excluded, and a zero-area or empty bbox returns `[]` (MAP-02 empty).
- `discover` splits the region at midpoints between sorted parseable Station TEXT inserts into section local regions; each slice yields an ordered `SectionProposal` by canonical metres (D-02).
- A slice with geometry but no unique parseable label is `confidence low` with evidence `{nearest_text, distance, handle}`; the station is the nearest parseable Station or `None`, and it is never auto-confirmed (D-02). Ambiguous/NamedPeg/Unparseable labels stay in evidence, not silent identity.
- D-03 dual-region block: an entity in two section local regions sets `blocked True` on both proposals with a `block_reason` naming the handle; the unassigned contested handle is omitted from every counted entity list. `confirm_section` refuses a blocked section without assignment; `compute_section_areas` refuses a handle on two confirmed summaries.
- `discover(assign=)` reads the kwarg or `run_dir/assignments.json` and persists a non-empty mapping so ownership survives the process; after assignment the chosen section is unblocked and owns the handle, the other omits it, and no nearer section is auto-picked.
- CLI `kcs discover --assign Path` copies a JSON `handle->section_id` into `run_dir/assignments.json` then calls discover.

## Task Commits

Each task was committed atomically (TDD: test then feat):

1. **Task 1: Bound discovery to the user region** - `01fff0c` (test; region bounds already implemented by 03-01, locked in test_geometry.py)
2. **Task 2: Ordered proposals and low-confidence nearest labels**
   - `55d1ca6` (test: RED)
   - `7afc09d` (feat: GREEN)
3. **Task 3: Block both sections when an entity sits in two local regions**
   - `2d437f9` (test: RED)
   - `ce522a2` (feat: GREEN)

**Plan metadata:** `3d818cd` (docs: create phase plan)

## Files Created/Modified
- `src/kcs_core/geometry.py` - midpoint-split section local regions, low-confidence evidence, D-03 dual-region block, `_load_assignment` persistence, `assign` kwarg
- `src/kcs_cli/main.py` - `discover --assign Path` option
- `tests/test_geometry.py` - 15 tests covering region bounds, ordering, low-confidence labels, and D-03 block/assignment/confirm/compute

## Decisions Made
- `discover` splits the region at midpoints between sorted parseable Station TEXT inserts; each slice is a section local region (D-02).
- A slice with geometry but no unique parseable label is `confidence low` with evidence `{nearest_text, distance, handle}`; station is the nearest parseable Station or `None`; never auto-confirmed (D-02).
- Ambiguous/NamedPeg/Unparseable labels stay in evidence, not silent identity (D-02).
- A degenerate zero-area region returns `[]` (MAP-02 empty).
- An unassigned contested handle is omitted from every counted entity list and blocks both sections until assigned (D-03).
- `discover(assign=)` reads the kwarg or `run_dir/assignments.json` and persists a non-empty mapping so ownership survives the process (D-03).
- Tests use a `tmp_path` run_dir so `assignments.json` never leaks into the repo cwd.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Zero-area region emitted a low-confidence proposal**
- **Found during:** Task 2 (GREEN)
- **Issue:** With the tracer geometry, a zero-area region `0,0,0,0` contained a vertex at `(0,0)`, so the low-confidence slice logic emitted a proposal instead of returning `[]` (MAP-02 empty).
- **Fix:** Added a degenerate-region guard at the top of `discover`: if `xmin == xmax` or `ymin == ymax`, return `[]`.
- **Files modified:** src/kcs_core/geometry.py
- **Verification:** test_empty_region passes.
- **Committed in:** 7afc09d (Task 2 GREEN)

**2. [Rule 1 - Bug] Tests wrote assignments.json into the repo cwd**
- **Found during:** Task 3 (GREEN)
- **Issue:** `test_explicit_assignment_clears_one` called `discover(Path("."), ...)` with `assign=`, so `_load_assignment` persisted `assignments.json` into the repo root. A stale file then polluted `test_no_double_count` (which reads `run_dir/assignments.json` from cwd), making the contested handle appear assigned.
- **Fix:** Switched every discover test to pass `tmp_path` as the run_dir so `assignments.json` lands in a temp directory, never the repo cwd. Removed the stale file.
- **Files modified:** tests/test_geometry.py
- **Verification:** test_no_double_count and the full suite pass.
- **Committed in:** ce522a2 (Task 3 GREEN)

---

**Total deviations:** 2 auto-fixed (2 Rule 1 bugs)
**Impact on plan:** Both auto-fixes were necessary for correctness (empty-region semantics and test isolation). No scope creep.

## Issues Encountered
- `conftest.build_tracer_summary` is not importable under `--import-mode=importlib`; the summary builder was mirrored locally in test_geometry.py (a small duplication, consistent with the existing test files which also define their own helpers).
- The full suite emits pre-existing `PytestUnraisableExceptionWarning` resource warnings (unrelated to this plan).

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Region-bounded discovery, ordered proposals, low-confidence nearest-label suggestions, and the D-03 dual-region block (discover/confirm/compute) are proven on the tracer.
- Ready for 03-04 (repair proposals, profile promote) and 03-05 (remaining area kinds).
- Phase 4 can consume confirmed K-region IDs, polygons, role picks, and the profile snapshot.

## Self-Check: PASSED

- All 3 files exist (geometry.py, main.py, test_geometry.py).
- All 5 commits present: 01fff0c, 55d1ca6, 7afc09d, 2d437f9, ce522a2.
- `uv run --extra dev pytest tests/test_geometry.py tests/test_cad.py tests/test_area.py -x` → 23 passed.
- Full suite `uv run --extra dev pytest` → 127 passed.
- `grep confirm_section src/kcs_core/geometry.py` → 0 (geometry.py never calls confirm_section, T-03-07).

---
*Phase: 03-confirmed-dwg-geometry*
*Completed: 2026-08-30*
