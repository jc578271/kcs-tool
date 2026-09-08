---
phase: 03-confirmed-dwg-geometry
plan: 08
subsystem: geometry
tags: [cli, profile, areas, reject-repair, unit-provenance, CR-03, CR-05, WR-04, IN-01]

# Dependency graph
requires:
  - phase: 03-confirmed-dwg-geometry
    provides: "03-06 final-token recovery / apply-to-linework contract; this plan wires reject sidecars into compute/confirm and the propose path onto the CLI"
provides:
  - "reject_repair exclude records kind + section_id; compute_section_areas omits that kind from approved totals (status excluded, total None, named reason) — never an approved zero (D-10, GEO-02, CR-03)"
  - "confirm_section reads repick.json and refuses any summary that still lists a dropped handle; a replacement summary is accepted (D-10, CR-03)"
  - "CLI kcs repair --propose --section persists repairs.json via propose_repairs so a later --accept has a proposal_id (IN-01, MAP-03)"
  - "kcs discover loads profile.json when present and writes the hardcoded default only on first discover, so a promoted version-2 profile survives rediscover (MAP-01, D-06, CR-05)"
  - "discover writes cad_meta.json (insunits, measurement); compute_areas copies insunits/measurement/profile_version/gap_tolerance/units onto areas.json; compute_section_areas refuses unless units_confirmed is True (D-06, D-09, WR-04)"
affects: [04-*-volume, 05-*, execute-phase verification]

# Actuals (#2632) — pairs with the 45000-token estimate.
actuals:
  tokens: 6498    # chars/4 over the realized diff (25994 chars across 6 files)
  tasks: 3        # tasks completed
  commits: 6      # commits made (3 TDD RED + 3 TDD GREEN; no refactor step needed)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "reject_repair resolve the owning summary and record the affected key (section_id, kind) on the sidecar so the quantity path and confirm can act on a rejection"
    - "compute_section_areas loads exceptions.json into (section_id, kind) -> reason and rewrites matching kinds to status 'excluded' with total None, preserving independently complete kinds (D-07)"
    - "discover writes cad_meta.json and compute_areas copies unit provenance from cad_meta.json / profile_snapshot.json onto areas.json; _write_profile_snapshot records units_confirmed True at confirm"

key-files:
  created: []
  modified:
    - src/kcs_cli/main.py
    - src/kcs_core/geometry.py
    - src/kcs_core/area.py
    - src/kcs_core/profile.py
    - tests/test_geometry.py
    - tests/test_confirm.py

key-decisions:
  - "An excluded repair is represented on compute as status 'excluded' with total None and the named reason, never as an approved Decimal 0, matching the D-07 unavailable shape."
  - "The area kind an exclusion removes is the existing-design pair for every bridge/closure proposal and for a trim-extend on the existing/design role (role-aware, via _excluded_kind)."
  - "kcs discover writes the default profile only when profile.json is absent; a present profile is loaded and left untouched (CR-05, MAP-01)."
  - "_cmd_repair --propose resolves the run's first .dxf under run/work through require_working_dxf and calls the same propose_repairs used by the Python API, so the CLI never re-derives business math."

patterns-established:
  - "Rejection sidecars are made actionable at the boundary they gate: exceptions.json is consumed by compute_section_areas, repick.json by confirm_section, and repairs.json is produced by the CLI driver."
  - "Unit provenance flows only after the units checkpoint: confirm stores units_confirmed True on profile_snapshot.json, and compute refuses a summary whose units_confirmed is not True before it can emit a units basis."

requirements-completed: [MAP-01, MAP-03, GEO-02]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "reject_repair path=exclude omits the affected kind (existing-design) from approved totals as status excluded with total None and the named reason, while independently complete kinds still compute"
    requirement: GEO-02
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_cr03_exclude_omits_kind"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_reject_exclude"
        status: pass
    human_judgment: false
  - id: D2
    description: "reject_repair path=repick makes confirm_section refuse a summary that still lists a dropped handle and accept one that replaces it"
    requirement: MAP-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_cr03_repick_refuses_confirm"
        status: pass
      - kind: unit
        ref: "tests/test_geometry.py#test_reject_repick"
        status: pass
    human_judgment: false
  - id: D3
    description: "CLI kcs repair --propose --section persists repairs.json with a bridge/closure proposal carrying a proposal_id through propose_repairs"
    requirement: MAP-03
    verification:
      - kind: unit
        ref: "tests/test_geometry.py#test_cli_repair_propose"
        status: pass
    human_judgment: false
  - id: D4
    description: "kcs discover loads a promoted version-2 profile (existing SAMPLE-HT) and does not clobber it back to the hardcoded default across repeated rediscovery"
    requirement: MAP-01
    verification:
      - kind: unit
        ref: "tests/test_confirm.py#test_cr05_discover_does_not_clobber_profile"
        status: pass
    human_judgment: false
  - id: D5
    description: "areas.json carries insunits, measurement, profile_version, gap_tolerance, units copied from cad_meta.json / profile_snapshot.json, and compute_section_areas refuses a summary whose units_confirmed is not True"
    requirement: MAP-01
    verification:
      - kind: unit
        ref: "tests/test_confirm.py#test_wr04_areas_json_copies_units"
        status: pass
      - kind: unit
        ref: "tests/test_confirm.py#test_units_unconfirmed_refuses_compute"
        status: pass
    human_judgment: false

# Metrics
duration: 8min
completed: 2026-09-01
status: complete
---

# Phase 03 Plan 8: Exclude/repick act on totals and confirm; CLI propose; units provenance Summary

**reject_repair exclude now drops the affected kind from approved totals (as `excluded`, total `None`) and repick makes `confirm_section` refuse dropped handles, `kcs repair --propose` persists `repairs.json`, and `kcs discover` preserves a promoted profile while `areas.json` carries insunits / profile-version / gap_tolerance provenance behind the `units_confirmed` gate (CR-03, CR-05, WR-04, IN-01)**

## Objective

Close MAP-01 CLI persist, MAP-03 exclude/repick plus CLI propose, and D-06/D-09 areas.json units (CR-05, CR-03, IN-01, WR-04). Previously: `kcs discover` overwrote a promoted profile; `reject_repair` sidecars were unread by compute/confirm; `propose_repairs` had no CLI; `areas.json` lacked insunits/profile version/gap_tolerance; compute ran without a `units_confirmed` gate.

## Performance

- **Duration:** 8 min
- **Started:** 2026-09-01T07:25:45Z
- **Completed:** 2026-09-01T07:33:18Z
- **Tasks:** 3
- **Files modified:** 6

## Accomplishments

- `reject_repair` exclude resolves the owning summary and records `kind` + `section_id` on each `exceptions.json` row; `compute_section_areas` loads them and rewrites a matching kind to status `excluded` with `total None` and the named reason (never an approved Decimal 0). Independently complete kinds still compute (D-07). (D-10, GEO-02, CR-03)
- `confirm_section` reads `repick.json`, collects the dropped handles across roles, and raises `ProfileError` when a summary still lists one in a role or closure; a replacement summary is accepted. (D-10, CR-03)
- `kcs repair --propose --section` walks `run/work` for the working DXF, parses it, loads the profile and effective gap_tolerance, maps the section's CadEntity handles, and calls `propose_repairs` to persist `repairs.json` with stable `proposal_id`s. `--proposal-id` remains required only for `--accept`/`--reject`. (IN-01, MAP-03)
- `kcs discover` now loads `profile.json` when present and writes the hardcoded default only on first discover — a promoted version-2 profile with custom rules survives `kcs discover`. (MAP-01, D-06, CR-05)
- `discover()` writes `cad_meta.json` (`insunits`, `measurement`); `_write_profile_snapshot` records `units_confirmed: True` at confirm; `compute_section_areas` raises `AreaError` unless the summary's `units_confirmed` is True; `compute_areas` copies insunits/measurement/profile_version/gap_tolerance/units onto `areas.json`. (D-06, D-09, WR-04)

## Task Commits

Each task was committed atomically (TDD test → feat):

1. **Task 1: Exclude omits the kind; repick refuses confirm handles**
   - `7993638` (test): add failing CR-03 exclude omits kind / repick refuses confirm tests
   - `ed8ce6d` (feat): exclude omits the kind from approved totals; repick refuses confirm handles
2. **Task 2: CLI kcs repair --propose persists repairs.json**
   - `c656fe3` (test): add failing CLI kcs repair --propose test
   - `bbf072a` (feat): CLI kcs repair --propose persists repairs.json
3. **Task 3: Discover loads the stored profile; areas.json copies units**
   - `1be4ea2` (test): add failing CR-05 profile persistence / WR-04 areas.json units tests
   - `2cc4a3d` (feat): discover loads the stored profile; areas.json copies units provenance

**Plan metadata:** (docs: complete plan — final commit)

## Files Created/Modified

- `src/kcs_core/geometry.py` - `_summary_owning_handles` / `_excluded_kind` helpers; `reject_repair` exclude records `kind` + `section_id`; `discover` writes `cad_meta.json` after a successful scan.
- `src/kcs_core/area.py` - `_load_excluded_kinds`; `compute_section_areas` honors exclusions and the `units_confirmed` gate; `compute_areas` copies unit provenance onto the payload.
- `src/kcs_core/profile.py` - `_repicked_handles` + `confirm_section` refusal; `_write_profile_snapshot` stores `units_confirmed: True`.
- `src/kcs_cli/main.py` - `_cmd_discover` load-or-default profile; `_propose_repair` + parser `--propose`/`--section`/optional `--proposal-id`.
- `tests/test_geometry.py` - CR-03 exclude/repick tests, enhanced `test_reject_exclude`/`test_reject_repick`, `test_cli_repair_propose`.
- `tests/test_confirm.py` - CR-05 profile persistence, WR-04 areas.json units, units_unconfirmed gate tests.

## Decisions Made

- **Excluded kind is `excluded` + total None, not an approved numeric zero.** Matches the D-07 `unavailable` shape, so a complete run never adds a phantom `existing-design: 0` into `kind_totals`.
- **One `_excluded_kind` rule.** Every bridge/closure proposal pairs existing+design, and a trim-extend on the design/existing role affects that same pair, so the affected kind is the `existing-design` pair; `_excluded_kind` encodes that rule once.
- **`kcs discover` load-or-write profile.** The hardcoded default is written only when `profile.json` is absent; present files are loaded and never rewritten (CR-05).
- **CLI propose reuses the core API.** `_cmd_repair --propose` calls `propose_repairs` with the same inputs as the Python API (no business math re-implemented in the driver).

## Deviations from Plan

None - plan executed exactly as written. All three tasks were TDD (RED→GREEN), and no refactor step was required.

## Issues Encountered

- **`StationArea` positional/keyword overlap (Rule 1).** My first `compute_section_areas` exclusion expression passed the original exceptions list as the 7th positional arg and `unavailable_reason` as a keyword, duplicating the parameter (`TypeError`). Fixed by constructing the excluded `StationArea` explicitly with `status="excluded"`, empty components/exceptions, `total=None`, and the named reason. Caught by `test_cr03_exclude_omits_kind` / `test_reject_exclude`; resolved in the Task 1 GREEN commit.
- **Pre-existing ruff F401 in `tests/test_area.py`** (`import json` unused, present since 03-05). Out of scope for this plan's changes; logged to `deferred-items.md` and `.planning/WINDOWS.md`.

## User Setup Required

None - no external services or manual configuration.

## Next Phase Readiness

- The quantity path now respects repair rejections: an excluded kind is kept off approved totals and a repicked handle is blocked at re-confirm, so Phase 4 AEA inputs rest on geometry that survived the confirmed review loop.
- `areas.json` now carries units provenance (`insunits`, `measurement`, `profile_version`, `gap_tolerance`, `units`) behind the `units_confirmed` gate, giving Phase 4/5 quantity consumers an auditable units basis instead of unitless coordinates.
- `kcs repair --propose` gives operators a CLI path to persist `repairs.json`, closing the tests-only gap for the accept/reject loop.
- Out of scope, unchanged: WR-02 (MTEXT/INSERT/HATCH skips) and WR-03 (Decimal quantize of shapely areas) remain open findings for later plans.

---
*Phase: 03-confirmed-dwg-geometry*
*Completed: 2026-09-01*

## Self-Check

PASSED - all six task commits present in git log (7993638, ed8ce6d, c656fe3, bbf072a, 1be4ea2, 2cc4a3d); full test suite 174 passed; ruff clean on all files changed by this plan (the single remaining repo lint error, unused `import json` in test_area.py, predates this plan and is logged as out-of-scope).
