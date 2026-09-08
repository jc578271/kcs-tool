---
phase: 03-confirmed-dwg-geometry
plan: 01
subsystem: geometry
tags: [ezdxf, shapely, dxf, dwg, area, cad]

# Dependency graph
requires:
  - phase: 01-immutable-kcs-run
    provides: start_run, verify_sources, run.json manifest, Station/parse_station
  - phase: 02-golden-aea-quantities
    provides: Decimal-as-string JSON, result.py _to_dict/_dump conventions
provides:
  - parse_dxf / require_working_dxf / DxfModel / CadEntity (ING-03)
  - MappingProfile / propose_candidates / confirm_section / ApprovalToken (MAP-02)
  - Region / SectionProposal / discover (D-01, D-02)
  - compute_section_areas / StationArea / assert_writable (GEO-01)
  - CLI discover / confirm / areas subcommands
affects: [03-03, 03-04, 03-05, phase-4, phase-6]

# Actuals (#2632) — pairs with the plan's `estimate` (62000 tokens, low confidence).
actuals:
  tokens: 21000
  tasks: 4
  commits: 4

# Tech tracking
tech-stack:
  added: [ezdxf 1.4.4, shapely 2.1.2]
  patterns:
    - "parse_dxf reads dollar-INSUNITS from doc.header, never msp.units"
    - "LWPOLYLINE bulges densified via virtual_entities so arcs are not stored as chords"
    - "confirm_section writes full summary then ApprovalToken bound to summary_hash"
    - "compute_section_areas loads summaries/{section_id}.json, refuses hash mismatch and duplicate handles"
    - "unavailable kinds carry total None + unavailable_reason, never Decimal 0"

key-files:
  created:
    - src/kcs_core/cad.py
    - src/kcs_core/profile.py
    - src/kcs_core/geometry.py
    - src/kcs_core/area.py
    - tests/conftest.py
    - tests/test_cad.py
    - tests/test_area.py
    - tests/test_confirm.py
    - tests/fixtures/tracer_section.dxf
    - tests/fixtures/dummy_source.dwg
    - tests/fixtures/bvhc_dot13_excerpt.dxf
    - tests/fixtures/census.json
  modified:
    - src/kcs_core/result.py
    - src/kcs_cli/main.py
    - pyproject.toml
    - uv.lock

key-decisions:
  - "parse_dxf reads dollar-INSUNITS from doc.header (never the modelspace units property), per T-03-03"
  - "LWPOLYLINE bulge arcs densified via virtual_entities so arcs are not stored as chords"
  - "confirm_section persists the full summary then an ApprovalToken bound to its content hash (D-05)"
  - "compute_section_areas loads summaries/{section_id}.json (not proposal.entities) and refuses hash mismatch (D-05) and a handle on two confirmed summaries (D-03)"
  - "unavailable kinds (existing-asbuilt, design-asbuilt, k95, k98) carry total None + unavailable_reason, never Decimal 0 (D-07)"
  - "CLI --region uses the --region= form for negative coordinates (argparse cannot parse a value starting with '-')"

patterns-established:
  - "validate-everything-first errors list, then raise typed error (CadError/ProfileError/AreaError)"
  - "Decimal-as-string + ensure_ascii=False JSON under the run tree"
  - "hash-guard (verify_sources) before any DXF parse"

requirements-completed: [ING-03, MAP-02, GEO-01]

coverage:
  - id: D1
    description: "parse_dxf ingests a working DXF: refuses a .dwg suffix without calling ezdxf.readfile, reads INSUNITS 6 from doc.header, and densifies bulged LWPOLYLINE arcs"
    requirement: ING-03
    verification:
      - kind: unit
        ref: "tests/test_cad.py#test_parse_dxf_refuses_dwg"
        status: pass
      - kind: unit
        ref: "tests/test_cad.py#test_parse_dxf_insunits"
        status: pass
      - kind: unit
        ref: "tests/test_cad.py#test_lwpolyline_keeps_bulge"
        status: pass
    human_judgment: false
  - id: D2
    description: "require_working_dxf hash-guards the recorded DWG source and refuses a locked run before any DXF parse"
    requirement: ING-03
    verification:
      - kind: unit
        ref: "tests/test_cad.py#test_require_working_dxf_hash_guard"
        status: pass
    human_judgment: false
  - id: D3
    description: "discover proposes one section per unique parseable station label inside a user-selected region, ordered by metres, and returns empty for a disjoint region"
    requirement: MAP-02
    verification:
      - kind: unit
        ref: "tests/test_confirm.py#test_discover_region_only"
        status: pass
    human_judgment: false
  - id: D4
    description: "propose_candidates maps HT to existing and TK to design without ever setting an approved flag (D-04)"
    requirement: MAP-02
    verification:
      - kind: unit
        ref: "tests/test_confirm.py#test_profile_proposes_not_approves"
        status: pass
    human_judgment: false
  - id: D5
    description: "confirm_section persists one complete summary and an ApprovalToken bound to its content hash; refuses a blocked section with unassigned contested handles"
    requirement: MAP-02
    verification:
      - kind: unit
        ref: "tests/test_confirm.py#test_confirm_one_summary"
        status: pass
      - kind: unit
        ref: "tests/test_confirm.py#test_confirm_summary_roundtrip"
        status: pass
      - kind: unit
        ref: "tests/test_confirm.py#test_confirm_refuses_blocked"
        status: pass
    human_judgment: false
  - id: D6
    description: "compute_section_areas returns existing-design total Decimal 20 with one component and empty exceptions; unavailable kinds carry a reason and total None; refuses a handle on two confirmed summaries"
    requirement: GEO-01
    verification:
      - kind: unit
        ref: "tests/test_area.py#test_existing_design_area_20"
        status: pass
      - kind: unit
        ref: "tests/test_area.py#test_na_kinds_unavailable"
        status: pass
      - kind: unit
        ref: "tests/test_area.py#test_compute_refuses_duplicate_handle"
        status: pass
      - kind: unit
        ref: "tests/test_area.py#test_compute_unique_handle_after_assignment"
        status: pass
    human_judgment: false
  - id: D7
    description: "CLI discover -> confirm -> areas end-to-end writes areas.json with existing-design total 20 and leaves the recorded DWG source byte-identical"
    requirement: ING-03
    verification:
      - kind: integration
        ref: "tests/test_confirm.py#test_cli_discover_confirm_areas"
        status: pass
    human_judgment: false

# Metrics
duration: 45min
completed: 2026-08-30
status: complete
---

# Phase 3 Plan 1: Confirmed DWG Geometry Tracer Summary

**Working-DXF ingest to confirmed existing-design area 20: parse_dxf (INSUNITS 6, dwg-suffix guard, bulge densification), region-bounded discover, one-summary confirm with hash-bound approval token, and shapely polygonize area with unavailable kinds labelled**

## Performance

- **Duration:** 45 min
- **Started:** 2026-08-30
- **Completed:** 2026-08-30
- **Tasks:** 4
- **Files modified:** 16

## Accomplishments
- `parse_dxf` reads a working DXF (never a DWG in-process), reads `$INSUNITS` from `doc.header`, and densifies bulged LWPOLYLINE arcs via `virtual_entities` so arcs are not stored as chords.
- `require_working_dxf` hash-guards the recorded DWG source and refuses a locked run before any parse (ING-03, T-03-01).
- `discover` proposes one section per unique parseable station label inside a user-selected region, ordered by metres, attaching only in-region entities (D-01, D-02).
- `propose_candidates` maps HT→existing, TK→design, CLOSE→closure without ever approving (D-04).
- `confirm_section` persists one complete summary and an `ApprovalToken` bound to its content hash; refuses a blocked section with unassigned contested handles (D-05, D-07, D-03).
- `compute_section_areas` builds shapely LineStrings from confirmed handles, polygonizes to existing-design area Decimal 20, labels as-built/K kinds unavailable with reasons, and refuses a handle on two confirmed summaries (GEO-01, D-16, D-03).
- CLI `kcs discover|confirm|areas` runs end-to-end on the tracer and leaves the recorded DWG source byte-identical.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add ezdxf and shapely pins** - `81e7f1e` (chore)
2. **Task 2: Export working DXF via AutoCAD (blocking-human)** - operator (no commit; source DWG unchanged)
3. **Task 3: Commit sample census excerpt and census.json** - `b2413d0` (chore)
4. **Task 4: End-to-end working DXF to confirmed existing-design area 20** (tracer, TDD)
   - `d56cbc6` (test: RED)
   - `34c08e2` (feat: GREEN)

**Plan metadata:** `3d818cd` (docs: create phase plan)

## Files Created/Modified
- `src/kcs_core/cad.py` - CadError, Vertex, CadEntity, DxfModel, parse_dxf, require_working_dxf, HOST_SEQUENCE
- `src/kcs_core/profile.py` - MappingProfile, RoleRule, ApprovalToken, propose_candidates, summary_hash, confirm_section
- `src/kcs_core/geometry.py` - Region, SectionProposal, discover
- `src/kcs_core/area.py` - StationArea, compute_section_areas, assert_writable
- `src/kcs_core/result.py` - _to_dict branches + write_sections/profile/approvals/areas/summary
- `src/kcs_cli/main.py` - discover/confirm/areas subcommands
- `tests/conftest.py` - shared tracer model/summary fixtures
- `tests/test_cad.py`, `tests/test_area.py`, `tests/test_confirm.py` - 14 tests
- `tests/fixtures/tracer_section.dxf`, `dummy_source.dwg`, `bvhc_dot13_excerpt.dxf`, `census.json`
- `pyproject.toml`, `uv.lock` - ezdxf>=1.4.4,<2 and shapely==2.1.2

## Decisions Made
- parse_dxf reads `$INSUNITS` from `doc.header`, never the modelspace units property (T-03-03).
- LWPOLYLINE bulge arcs densified via `virtual_entities` so arcs are not stored as chords.
- confirm_section persists the full summary then an ApprovalToken bound to its content hash (D-05).
- compute_section_areas loads `summaries/{section_id}.json` (not proposal.entities) and refuses hash mismatch (D-05) and a handle on two confirmed summaries (D-03).
- Unavailable kinds carry `total: None` + `unavailable_reason`, never Decimal 0 (D-07).
- CLI `--region` uses the `--region=` form for negative coordinates (argparse cannot parse a value starting with `-`).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test bulge-setting used an invalid ezdxf API**
- **Found during:** Task 4 (GREEN)
- **Issue:** `lw[0].dxf.bulge = 1` fails because `lw[0]` returns a numpy array, not a vertex; `set_point` does not exist (method is `set_points`).
- **Fix:** Build the LWPOLYLINE with `add_lwpolyline([(0,0,1),(10,0,0)], format="xyb")` to set the bulge directly.
- **Files modified:** tests/test_cad.py
- **Verification:** test_lwpolyline_keeps_bulge passes.
- **Committed in:** 34c08e2 (GREEN)

**2. [Rule 1 - Bug] Assignment-ownership test gave the owner section no geometry**
- **Found during:** Task 4 (GREEN)
- **Issue:** The test built s1 with `design=[]` and `closures=[]`, so the owner's existing-design area was 0, not 20.
- **Fix:** s1 is now the full tracer summary with `assignment={H: "sec-30620"}`; s2 is a minimal summary sharing H but owning no geometry.
- **Files modified:** tests/test_area.py
- **Verification:** test_compute_unique_handle_after_assignment passes.
- **Committed in:** 34c08e2 (GREEN)

**3. [Rule 3 - Blocking] argparse cannot parse a `--region` value starting with `-`**
- **Found during:** Task 4 (GREEN)
- **Issue:** `--region -1,-1,11,4` is parsed by argparse as an option, not a value, raising SystemExit 2.
- **Fix:** Use the `--region=-1,-1,11,4` equals form in the CLI test (standard argparse convention for negative-number values).
- **Files modified:** tests/test_confirm.py
- **Verification:** test_cli_discover_confirm_areas passes.
- **Committed in:** 34c08e2 (GREEN)

**4. [Rule 1 - Bug] shapely 2.x `polygonize` rejects a MultiLineString operand**
- **Found during:** Task 4 (GREEN)
- **Issue:** The functional `shapely.polygonize` requires an array of geometries; passing the `unary_union` MultiLineString raised `ValueError: polygonize: Input operand 0 does not have enough dimensions`.
- **Fix:** Use `shapely.ops.polygonize` over the union's segments (`noded.geoms` for a MultiLineString).
- **Files modified:** src/kcs_core/area.py
- **Verification:** test_existing_design_area_20 passes.
- **Committed in:** 34c08e2 (GREEN)

---

**Total deviations:** 4 auto-fixed (3 Rule 1 bugs, 1 Rule 3 blocking)
**Impact on plan:** All auto-fixes were necessary for correctness (test API misuse, shapely 2.x API, argparse negative-value parsing). No scope creep.

## Issues Encountered
- `uv run pytest` does not include dev extras; tests must run with `uv run --extra dev pytest` (pytest is a dev dependency). This is a project tooling detail, not a plan deviation.

## User Setup Required
None - no external service configuration required. The AutoCAD export (Task 2) was completed by the operator before this continuation.

## Next Phase Readiness
- Working-DXF ingest, region-bounded discovery, one-summary confirmation, and existing-design area computation are proven on the tracer.
- Ready for 03-03 (midpoint-split local regions, discover-time dual-region assignment), 03-04 (repair proposals, profile promote), and 03-05 (remaining area kinds).
- Phase 4 can consume confirmed K-region IDs, polygons, role picks, and the profile snapshot.

## Self-Check: PASSED

- All 9 created files exist (cad.py, profile.py, geometry.py, area.py, tracer_section.dxf, dummy_source.dwg, bvhc_dot13_excerpt.dxf, census.json, 03-01-SUMMARY.md).
- All 4 commits present: 81e7f1e, b2413d0, d56cbc6, 34c08e2.
- `uv run --extra dev pytest tests/test_cad.py tests/test_area.py tests/test_confirm.py -x` → 14 passed.
- Full suite `uv run --extra dev pytest` → 112 passed.

---
*Phase: 03-confirmed-dwg-geometry*
*Completed: 2026-08-30*
