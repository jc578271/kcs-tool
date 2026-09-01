---
phase: 03-confirmed-dwg-geometry
plan: 07
subsystem: geometry
tags: [kcs_core, cad, ezdxf, densify, bulge, lwpolyline, polyline, CR-04, ING-03]

# Dependency graph
requires:
  - phase: 03-confirmed-dwg-geometry
    provides: "03-06 working linework/approval contract; this plan only rewrites cad.py IR densify"
provides:
  - "Bulged LWPOLYLINE segments replaced by ordered flattened arc samples via ARC_SAGITTA metres, storing the samples in place of the bulged chord pair (ING-03, CR-04)"
  - "Old-style POLYLINE vertex bulge densified identically via virtual_entities, honoring VERTEX bulge instead of coercing it to Decimal 0 (CR-04, ING-03)"
affects: [04-*-volume, 05-*, execute-phase verification]

# Actuals (#2632) — pairs with the plan's estimate (28000 token estimate).
actuals:
  tokens: 1342    # chars/4 over the realized diff across cad.py + test_cad.py
  tasks: 2        # tasks completed
  commits: 4      # commits made (2 TDD RED + 2 TDD GREEN)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "_densify_virtual walks ezdxf virtual_entities() LINE/ARC sub-entities; ARC flattened at ARC_SAGITTA metres (float() only at the ezdxf seam)"
    - "Both LWPOLYLINE and POLYLINE densify through one shared helper that omits duplicated joints, preserves segment start/end, and stores the flattened samples in place of the bulged chord pair"

key-files:
  created: []
  modified:
    - src/kcs_core/cad.py
    - tests/test_cad.py

key-decisions:
  - "ARC_SAGITTA is a named Decimal metres constant shared by LWPOLYLINE and POLYLINE densify; passed as float() at the ezdxf flattening seam, never a bare 0.1 literal (D-09, CR-04)."
  - "Densify walks e.virtual_entities() rather than get_points('xyb') concatenated with samples, so bulged chord vertices are never retained as a tail in front of the arc samples."

patterns-established:
  - "A single _densify_virtual helper owns the LINE/ARC joint walk for both polyline flavours; a straight segment emits its start (end only when last), an ARC emits its flattened samples, and a sample duplicating the previously emitted joint is omitted."

requirements-completed: [ING-03]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "Bulged LWPOLYLINE segments are stored as ordered flattened arc samples off the chord with preserved start/end, and straight (bulge 0) segments keep exactly their two vertices"
    requirement: ING-03
    verification:
      - kind: unit
        ref: "tests/test_cad.py#test_lwpolyline_densify_off_chord"
        status: pass
      - kind: unit
        ref: "tests/test_cad.py#test_lwpolyline_chord_when_bulge_zero"
        status: pass
    human_judgment: false
  - id: D2
    description: "Old-style POLYLINE vertex bulge densifies identically to LWPOLYLINE via virtual_entities, honoring VERTEX bulge instead of coercing it to Decimal 0"
    requirement: ING-03
    verification:
      - kind: unit
        ref: "tests/test_cad.py#test_polyline_densify_off_chord"
        status: pass
    human_judgment: false

# Metrics
duration: 13min
completed: 2026-09-01
status: complete
---

# Phase 3 Plan 7: Bulge Densify for LWPOLYLINE and POLYLINE Summary

**Bulged LWPOLYLINE and old-style POLYLINE arcs are now stored as ordered flattened samples (via a shared `ARC_SAGITTA` metres walk of ezdxf `virtual_entities()`), replacing the chord-plus-arc-tail IR and the bulge-collapsed POLYLINE chord (ING-03, CR-04)**

## Objective

Close CR-04 / ING-03: `_lwpolyline_vertices` kept the original bulged chord vertices and *concatenated* `virtual_entities()` ARC flattening samples (self-overlap/sliver IR), and `_polyline_vertices` dropped bulged POLYLINE vertices to `Decimal(0)` so arcs silently flattened to chords. Both must densify to ordered flattened samples off the chord with the original start/end, using a documented sagitta in metres.

## Performance

- **Duration:** 13 min
- **Started:** 2026-09-01T07:06:00Z
- **Completed:** 2026-09-01T07:19:08Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- `ARC_SAGITTA = Decimal("0.1")` added to `src/kcs_core/cad.py`, documented as metres (same unit `MappingProfile.units` uses), passed as `float()` at the ezdxf `flattening()` seam — no bare `0.1`.
- `_densify_virtual(subentities)` walks ezdxf `virtual_entities()` in order: a straight `LINE` emits its start (end only when it is the last sub-entity); an `ARC` emits its flattened samples. A sample duplicating the previously emitted joint is omitted. Segment start and end order are preserved; the original bulged chord pair is not retained as a tail.
- `_lwpolyline_vertices` is now `_densify_virtual(e.virtual_entities())`; chord-only polylines (every bulge 0) still emit exactly their original vertices in order.
- `_polyline_vertices` now densifies the same way, honoring old-style VERTEX bulge via `virtual_entities()` (including the last-to-first bulged segment when closed); vertex bulge is never coerced to `Decimal(0)` before densify.
- TDD RED→GREEN per task. The old `test_lwpolyline_keeps_bulge` (`len>2` + first bulge==1) was the exact escape CR-04 called out; it is replaced by `test_lwpolyline_densify_off_chord` which asserts no stored vertex retains bulge 1.

## Task Commits

Each task was committed atomically (TDD test → feat):

1. **Task 1: Replace bulged LWPOLYLINE chords with ordered arc samples**
   - `20a3844` (test): add failing LWPOLYLINE densify off-chord test
   - `09332e4` (feat): densify bulged LWPOLYLINE arcs via virtual entities
2. **Task 2: Honor POLYLINE vertex bulge the same way**
   - `b3fcf6d` (test): add failing POLYLINE densify off-chord test
   - `f21f370` (feat): densify old-style POLYLINE vertex bulge via virtual entities

**Plan metadata:** (docs: complete plan — final commit)

## Files Created/Modified

- `src/kcs_core/cad.py` - adds `ARC_SAGITTA`, `_densify_virtual` shared helper; rewrites `_lwpolyline_vertices` and `_polyline_vertices` to walk `virtual_entities()`.
- `tests/test_cad.py` - replaces `test_lwpolyline_keeps_bulge` with `test_lwpolyline_densify_off_chord` + `test_lwpolyline_chord_when_bulge_zero`; adds `test_polyline_densify_off_chord`.

## Acceptance Criteria Verification (Task 1)

- tests/test_cad.py contains test_lwpolyline_densify_off_chord - PASS
- `uv run --extra dev pytest tests/test_cad.py::test_lwpolyline_densify_off_chord -x` exits 0 - PASS
- Densified points[0] is (0,0), points[-1] is (10,0), an interior y is not 0, and no point has bulge Decimal 1 - PASS
- src/kcs_core/cad.py defines ARC_SAGITTA as Decimal("0.1") - PASS
- test_parse_dxf_refuses_dwg still patches ezdxf.readfile and expects CadError - PASS

## Acceptance Criteria Verification (Task 2)

- `uv run --extra dev pytest tests/test_cad.py::test_polyline_densify_off_chord tests/test_cad.py -x` exits 0 - PASS
- POLYLINE bulge-1 (0,0)-(10,0) has interior y not 0 and start/end preserved - PASS
- _polyline_vertices no longer always stores bulge Decimal 0 on every input vertex without flattening - PASS

## Verification Results

```
uv run --extra dev pytest tests/test_cad.py -x
6 passed
uv run --extra dev pytest
168 passed, 6 warnings (pre-existing ezdxf resource warnings, unrelated)
uv run --extra dev ruff check src/kcs_core/cad.py tests/test_cad.py
All checks passed!
```

## Decisions Made

- **One `_densify_virtual` helper owns densify for both polylines.** Walking `virtual_entities()` for LWPOLYLINE and POLYLINE is identical; a single helper is fewer lines than two segment walks and keeps the CR-04 semantics (omit duplicated joints, preserve start/end, no chord-plus-tail) in one place.
- **`ARC_SAGITTA` is a documented metres constant.** The sagitta is the same unit `MappingProfile.units` uses (D-09); the ezdxf `flattening()` float conversion happens only at the library seam.
- **`e.virtual_entities()` is the source of truth, not `get_points('xyb')`.** Dropping the raw `xyb` concatenation is what removes the chord-plus-arc-tail IR CR-04 flagged.

## Deviations from Plan

None - plan executed exactly as written. The two resolved `prohibitions` (bulged segment stored as chord-plus-tail; POLYLINE bulge coerced to 0) are both eliminated by the shared `_densify_virtual` implementation.

## Issues Encountered

- **Endpoint y is not exactly 0 after flattening.** ezdxf `flattening()` reconstructs the arc and yields first/last samples like `(0.0, 6.12e-16)` and `(10.0, -1.2e-15)` — floating-point residuals, not clean zeros. The tests therefore assert the preserved start/end on **x** exactly and y within `1e-6`, while proving off-chord densification via an interior sample whose `|y| > 1e-6` (the bulge-1 semicircle interior is ~±5). Resolved in the test design; no code change needed.

## User Setup Required

None - no external services or manual configuration.

## Next Phase Readiness

- The CAD IR now stores bulged arcs (LWPOLYLINE and old-style POLYLINE) as ordered flattened samples, so Phase 4 area/AEA consumers see arc-replaced geometry, not chord-plus-tail or collapsed chords.
- `test_lwpolyline_densify_off_chord` guards that a bulge-1 segment never re-appears as its chord vertex with bulge 1, so CR-04 cannot silently regress via a weaker `len>2` assertion.
- Out of scope for this plan (unchanged): `parse_dxf` suffix guard, `$INSUNITS`, `HOST_SEQUENCE`, and the other phase-3 findings CR-01/CR-02 (closed in 03-06), CR-03/CR-05 (later plans).

---
*Phase: 03-confirmed-dwg-geometry*
*Completed: 2026-09-01*

## Self-Check

PASSED - both modified files exist on disk; all 4 task commits (20a3844, 09332e4, b3fcf6d, f21f370) present in git log; full test suite 168 passed; ruff clean on changed files.
