---
phase: 03-confirmed-dwg-geometry
plan: 04
subsystem: geometry
tags: [repair, bridge, trim-extend, closure, d08, d09, d10, d14]

# Dependency graph
requires:
  - phase: 03-confirmed-dwg-geometry
    plan: 01
    provides: Region, SectionProposal, discover, confirm_section, summary_hash, token_valid
  - phase: 03-confirmed-dwg-geometry
    plan: 02
    provides: MappingProfile.gap_tolerance, MappingProfile.units, effective_gap_tolerance
  - phase: 03-confirmed-dwg-geometry
    plan: 03
    provides: region-bounded discover, D-03 dual-region block, assignments.json
provides:
  - RepairProposal(proposal_id, kind, handles, before, after, tolerance, units, role)
  - propose_repairs: bridge within tolerance, trim/extend to one unambiguous intersection, end closures (D-08, D-09, D-14)
  - apply_repair: records after coordinates on the summary and invalidates the prior token (D-05)
  - reject_repair: exclude (named exception) or repick (drop role handles), never invents fallback (D-10)
  - CLI kcs repair --run --proposal-id --accept|--reject --reason [--path]
affects: [03-05, phase-4, phase-6]

# Actuals (#2632) — pairs with the plan's `estimate` (45000 tokens, low confidence).
actuals:
  tokens: 2848    # chars/4 over the realized diff (11393 chars)
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "propose_repairs uses Decimal distance arithmetic (never binary float) and a stable proposal_id = sha256(kind + sorted handles + before/after)"
    - "bridge vs closure is distance-based: within effective_tolerance -> bridge, else -> closure (D-08, D-14)"
    - "trim-extend only fires when a role line has exactly one intersection with all other confirmed lines and an endpoint is within tolerance (D-08 unambiguous)"
    - "float intersection noise is rounded to 6 dp and -0.0 normalized before Decimal conversion"
    - "apply_repair records the after coordinates on the summary's repairs list, changing summary_hash so the old token fails (D-05)"
    - "reject_repair requires a reason; exclude appends {id, reason, proposal_id} to exceptions.json, repick drops the role's handles to repick.json (D-10)"

key-files:
  created: []
  modified:
    - src/kcs_core/geometry.py
    - src/kcs_cli/main.py
    - tests/test_geometry.py

key-decisions:
  - "propose_repairs takes run_dir first (plan signature omitted it) so it can persist repairs.json under the run; the write stays in geometry.py with ensure_ascii False, not result.py (per plan)"
  - "bridge vs closure is decided by distance: <= effective_tolerance is a bridge, otherwise a closure (D-08, D-14)"
  - "trim-extend requires exactly one intersection total with all other confirmed lines; two crossings refuse (D-08 unambiguous)"
  - "RepairProposal carries a role field (default design) so a repick rejection knows which role's handles to drop (D-10)"
  - "apply_repair records the after coordinates on the summary's repairs list and does not call confirm_section; the changed content invalidates the prior token (D-05)"

patterns-established:
  - "minimal local repair proposals with exact before/after coordinates, never a longer reshape"
  - "reject paths (exclude / repick) that never invent fallback geometry"
  - "applied repairs change the summary hash so stale approval tokens fail"

requirements-completed: [MAP-03]

coverage:
  - id: D1
    description: "propose_repairs proposes a small-gap bridge within effective_tolerance with exact before/after Decimal strings and a stable proposal_id across calls; a gap over tolerance yields no bridge (D-08, D-09, MAP-03 idempotency)"
    requirement: MAP-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_bridge_within_tolerance"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_no_bridge_over_tolerance"
        status: pass
    human_judgment: false
  - id: D2
    description: "propose_repairs proposes a trim/extend to one unambiguous intersection with before/after endpoint, and refuses when a role line has two crossings (D-08)"
    requirement: MAP-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_trim_extend_one_intersection"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_two_intersections_refused"
        status: pass
    human_judgment: false
  - id: D3
    description: "open role-pair ends yield closure proposals at the exact line endpoints, not the region edge (D-14)"
    requirement: MAP-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_closure_proposal_open_ends"
        status: pass
    human_judgment: false
  - id: D4
    description: "apply_repair attaches the after coordinates to the section summary and invalidates the prior approval token; reject_repair requires a reason, exclude appends a named exception without adding geometry, repick drops the role's handles and leaves the section unconfirmed (D-05, D-10)"
    requirement: MAP-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_apply_repair_updates_summary"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_reject_requires_reason"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_reject_exclude"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_reject_repick"
        status: pass
    human_judgment: false
  - id: D5
    description: "CLI kcs repair accepts or rejects a proposal by id; reject requires a reason and never invents after-geometry"
    requirement: MAP-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_cli_repair"
        status: pass
    human_judgment: false

# Metrics
duration: 25min
completed: 2026-08-30
status: complete
---

# Phase 3 Plan 4: Reviewable CAD Gap/Topology Repairs Summary

**propose_repairs emits minimal local repairs (small-gap bridge, single-intersection trim/extend, end closures) with exact before/after Decimal coordinates and a stable proposal_id; apply_repair records the after coordinates on the summary and invalidates the prior token, while reject_repair requires a reason and routes to named-exclude or re-pick without ever inventing fallback geometry (D-08, D-09, D-10, D-14, MAP-03)**

## Performance

- **Duration:** 25 min
- **Started:** 2026-08-30
- **Completed:** 2026-08-30
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- `RepairProposal(proposal_id, kind, handles, before, after, tolerance, units, role)` with a stable `proposal_id` = sha256 of kind + sorted handles + before/after strings, so the same inputs always yield the same id (MAP-03 idempotency).
- `propose_repairs` proposes a **bridge** when two role-pair endpoints are within `effective_tolerance` (Decimal distance, never binary float), a **trim-extend** when a role line has exactly one intersection with all other confirmed lines and an endpoint is within tolerance, and an **end closure** for open role-pair ends at the exact line endpoints (never the region bbox). Over-tolerance gaps and two-crossing lines produce no reshape (D-08, D-09, D-14).
- `apply_repair` loads `repairs.json`, finds the summary owning the proposal's handles, records the after coordinates on the summary's `repairs` list, and writes it back — changing `summary_hash` so the prior approval token fails (D-05). It does not call `confirm_section`.
- `reject_repair` requires a reason; `exclude` appends `{id, reason, proposal_id}` to `exceptions.json` without adding geometry, and `repick` drops the affected role's candidate handles to `repick.json` so the next confirm must supply replacements. Neither path re-proposes or invents a fallback (D-10).
- CLI `kcs repair --run --proposal-id --accept|--reject --reason [--path exclude|repick]` wraps the same core functions; `--reason` is required with `--reject`.

## Task Commits

Each task was committed atomically (TDD: test then feat):

1. **Task 1: Propose small-gap bridge and single-intersection trim/extend**
   - `db8334e` (feat: GREEN; tests added in the same commit)
2. **Task 2: Accept or reject repairs without fallback geometry**
   - `998934b` (feat: GREEN; tests added in the same commit)

**Plan metadata:** `3d818cd` (docs: create phase plan)

## Files Created/Modified
- `src/kcs_core/geometry.py` - `RepairProposal`, `propose_repairs`, `apply_repair`, `reject_repair`, `_load_repairs`, Decimal distance + stable proposal_id + float-intersection rounding
- `src/kcs_cli/main.py` - `kcs repair` subcommand (`--accept`/`--reject`, `--reason`, `--path`)
- `tests/test_geometry.py` - 10 new tests covering bridge, over-tolerance refuse, trim/extend, two-crossing refuse, end closures, apply/reject paths, and the CLI

## Decisions Made
- `propose_repairs` takes `run_dir` first (the plan's signature omitted it) so it can persist `repairs.json` under the run; the write stays in geometry.py with `ensure_ascii False`, not result.py (per plan).
- Bridge vs closure is decided by distance: `<= effective_tolerance` is a bridge, otherwise a closure (D-08, D-14).
- Trim-extend requires exactly one intersection total with all other confirmed lines; two crossings refuse (D-08 unambiguous).
- `RepairProposal` carries a `role` field (default `design`) so a repick rejection knows which role's handles to drop (D-10).
- `apply_repair` records the after coordinates on the summary's `repairs` list and does not call `confirm_section`; the changed content invalidates the prior token (D-05).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Float intersection noise produced non-clean before/after strings**
- **Found during:** Task 1 (GREEN)
- **Issue:** The analytic line-intersection used float arithmetic, so a trim/extend to `(3,0)` came back as `(2.9999999999999996, -0.0)`, breaking the exact `after == [{"x": "3", "y": "0"}]` assertion.
- **Fix:** Round the intersection to 6 dp and normalize `-0.0` to `0.0` before Decimal conversion; `_fmt` strips trailing zeros so `3.0` renders as `3`.
- **Files modified:** src/kcs_core/geometry.py
- **Verification:** test_trim_extend_one_intersection passes.
- **Committed in:** db8334e (Task 1 GREEN)

**2. [Rule 3 - Blocking] `propose_repairs` needed a run_dir to persist repairs.json**
- **Found during:** Task 1 (GREEN)
- **Issue:** The plan's stated signature `propose_repairs(model, section, profile, effective_tolerance)` had no run_dir, but the plan also required persisting proposals under the run (`repairs.json`) that `apply_repair` later loads.
- **Fix:** Added `run_dir` as the first parameter, matching the `discover(run_dir, ...)` convention; the write stays in geometry.py with `ensure_ascii False`.
- **Files modified:** src/kcs_core/geometry.py
- **Verification:** apply_repair loads repairs.json written by propose_repairs.
- **Committed in:** db8334e (Task 1 GREEN)

---

**Total deviations:** 2 auto-fixed (1 Rule 1 bug, 1 Rule 3 blocking)
**Impact on plan:** Both auto-fixes were necessary for correctness (clean coordinate strings) and to satisfy the plan's own persistence requirement. No scope creep.

## Issues Encountered
- The full suite emits pre-existing `PytestUnraisableExceptionWarning` resource warnings (unrelated to this plan).

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Reviewable repair proposals (bridge / trim-extend / closure) with exact before/after coordinates, accept/reject paths, and the `kcs repair` CLI are proven on the tracer.
- Ready for 03-05 (remaining area kinds, paused-run write refusal) and Phase 4 (K-region boundaries, annotated DWG copy).
- Phase 6 can consume `repairs.json`, `exceptions.json`, `repick.json`, and the approval ledger for the reconstructable audit.

## Self-Check: PASSED

- All 3 files exist (geometry.py, main.py, test_geometry.py).
- Both commits present: db8334e, 998934b.
- `uv run pytest tests/test_geometry.py tests/test_confirm.py -x` → 31 passed.
- Full suite `uv run pytest` → 148 passed.
- `grep confirm_section src/kcs_core/geometry.py` → 1, only in a docstring (apply_repair never calls confirm_section, D-05).

---
*Phase: 03-confirmed-dwg-geometry*
*Completed: 2026-08-30*
