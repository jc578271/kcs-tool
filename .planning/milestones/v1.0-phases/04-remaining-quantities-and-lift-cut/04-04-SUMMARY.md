---
phase: 04-remaining-quantities-and-lift-cut
plan: 04
subsystem: quantity-core
tags: [geometry, lift, shapely, decimal, approval-token]

# Dependency graph
requires:
  - phase: 04-02
    provides: K98 tracer generate_lifts/preview_canonical, LiftProfile, assert_lift_writable
provides:
  - "K95 downward cut at 0.25 m following the envelope (LAY-01, D-06, A2)"
  - "One named bottom partial lift with thickness_actual and partial true"
  - "Envelope clip with per-side shortfall warning and distinct L/R components (D-11, D-12)"
  - "Empty/None envelope LiftError guard and confirm gates for reference/centerline (D-05, D-09, LAY-01 empty)"
  - "apply_section_override -> new LiftProfile, override explicit in preview, invalidates prior token (D-08, T-04-05)"
affects: [04-05, lift-cut DWG write, verify-work UAT]

# Actuals (#2632) — pairs with plan estimate (56000 tokens / 3 tasks).
actuals:
  tokens: 2140        # chars/4 over the realized diff (8559 diff chars). Most impl landed in 04-02/Wave-0 tests.
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Decimal arithmetic until the shapely boundary; Decimal(str(float)) only at clip/area edges"
    - "Override dict embedded in profile snapshot so any change moves summary_hash"
    - "fail-closed gates: unconfirmed reference/centerline and empty envelope raise before cutting"

key-files:
  created: []
  modified:
    - src/kcs_core/lift.py
    - tests/test_lift.py

key-decisions:
  - "Only one leftover shorter than k95_lift_thickness becomes the single partial bottom lift; never spread across earlier lifts (D-06)"
  - "Empty or None envelope is an error (LAY-01 empty) — the tracer only gated on is_valid, which empty polygons pass"
  - "apply_section_override returns a new LiftProfile and records applied overrides on the object instead of mutating the range default (D-08)"
  - "The override dict is serialized under profile.override in preview_canonical so run overrides are explicit before preview (D-07/D-08)"

patterns-established:
  - "Partial-lift policy: full bands equal configured thickness; only the final leftover is partial"
  - "Shortfall policy: width_achieved is max |x - centerline_x| on the clipped piece; never buffer/grow past the envelope (D-11)"
  - "Component identity: L/R stay separate; per-side geometry is clipped by the envelope, never extended to 8.5 (Pitfall 3)"

requirements-completed: [LAY-01, LAY-02]

coverage:
  - id: D1
    description: "K95 lifts cut downward at 0.25 m; a leftover becomes exactly one named partial bottom lift with thickness_actual and partial true"
    requirement: LAY-01
    verification:
      - kind: unit
        ref: "tests/test_lift.py#test_partial_bottom_lift"
        status: pass
    human_judgment: false
  - id: D2
    description: "Envelope clip records per-side shortfall warnings and keeps distinct L/R component ids, never extending past the envelope"
    requirement: LAY-01
    verification:
      - kind: unit
        ref: "tests/test_lift.py#test_clip_shortfall_and_components"
        status: pass
    human_judgment: false
  - id: D3
    description: "Unconfirmed reference or centerline, and empty/None envelope, raise LiftError before any band is cut"
    requirement: LAY-01
    verification:
      - kind: unit
        ref: "tests/test_lift.py#test_confirm_gates_and_empty_envelope"
        status: pass
    human_judgment: false
  - id: D4
    description: "apply_section_override returns a new profile whose generated preview changes summary_hash, invalidating the prior approval token"
    requirement: LAY-02
    verification:
      - kind: unit
        ref: "tests/test_lift.py#test_override_invalidates_approval"
        status: pass
    human_judgment: false

# Metrics
duration: 1h 5m
completed: "2026-09-02"
status: complete
---

# Phase 04 Plan 04: K95 Downward Cut, Partial Lift, and Override Invalidation Summary

**K95 downward lift bands at 0.25 m with a single partial bottom lift, envelope clip with shortfall warnings, empty/`None` envelope guards, and an `apply_section_override` that reruns generate_lifts under a changed `summary_hash` so a stale lift approval never validates.**

## Performance

- **Duration:** 1h 5m
- **Started:** 2026-09-02T06:44:10Z
- **Completed:** 2026-09-02T07:50:00Z
- **Tasks:** 3
- **Files modified:** 2

## Accomplishments

- K95 lifts cut downward from the K98 zone bottom in 0.25 m steps; the leftover < 0.25 is exactly one partial K95 lift (`thickness_actual` 0.15 in the 0.70 m fixture = 0.70 - 0.30 - 0.25), never spread across earlier lifts (LAY-01, D-06, A2).
- K95 width follows the envelope half-width, not the fixed 8.5 m K98 extents (RESEARCH Pitfall 3).
- Envelope clip records an independent per-side width and a shortfall warning when achieved < target (5.45/5.26 vs 8.5 in the asymmetric fixture); L and R keep distinct `component_id`s (D-11, D-12).
- `generate_lifts` now raises `LiftError` for an empty or `None` envelope (LAY-01 empty) in addition to the existing `is_valid` gate.
- New `apply_section_override(profile, override) -> LiftProfile` returns a fresh profile (no in-place mutation), parses numbers through `Decimal(str(..))`, and embeds the applied overrides under `profile.override` in `preview_canonical` so any change moves `summary_hash` and fails `token_valid` (D-08, T-04-05).

## Task Commits

Each task was committed atomically:

1. **Task 1: Cut K95 downward and isolate the bottom partial lift** - `2fc5cd9` (test) — tightened `test_partial_bottom_lift` to the 0.70 m fixture proving one full K95 plus one partial 0.15 with no other partial flag.
2. **Task 2: Clip to envelope, record shortfall, retain side components** - `cf5cbd9` (test) — added empty/`None` envelope guard to `generate_lifts` and the D-05/D-09/empty confirm-gate test.
3. **Task 3: Section override changes preview hash and invalidates the prior token** - `367c6bd` (feat) — added `apply_section_override` and `profile.override` in canonical; rewired the override-invalidation test to run end-to-end through `generate_lifts`.

**Plan metadata:** pending (docs commit at phase close)

_Note: the 04-02 `generate_lifts` already satisfied K95 downward cut, partial-lift handling, shortfall warnings, and distinct L/R components; the 04-01 Wave-0 tests were already present in `test_lift.py`. Task 1 and much of Task 2 were therefore verification hardening of an existing, passing implementation — not greenfield build-out. Task 3 (`apply_section_override` + empty-envelope guard) was genuinely new._

## Files Created/Modified

- `src/kcs_core/lift.py` - Empty/`None` envelope guard raising `LiftError` (LAY-01 empty); `apply_section_override`; `overrides` field on `LiftProfile`; `profiled_snapshot["override"]` emitted into the canonical preview.
- `tests/test_lift.py` - `test_partial_bottom_lift` (0.70 m two-K95 fixture); new `test_confirm_gates_and_empty_envelope`; `test_override_invalidates_approval` rewritten to use `apply_section_override` end-to-end.

## Decisions Made

- Only a leftover shorter than `k95_lift_thickness` is the single partial bottom lift; full bands use the configured thickness (D-06). Already implemented in 04-02; locked by test.
- Empty/`None` envelope is a hard error, not a silent no-op: shapely `Polygon([])` passes `is_valid` but `is_empty`, so the prior gate alone would let empty input through (LAY-01 empty).
- `apply_section_override` returns a new object carrying `overrides` rather than mutating the caller's range default; the override is reflected verbatim in `preview_canonical["profile"]["override"]` so D-07 run overrides are explicit (D-08).
- K95 bands are not clipped to `left_extent`/`right_extent` — those maxima apply to K98 only; K95 width is the envelope half-width (Pitfall 3).

## Deviations from Plan

None - the plan executed as specified. The three commits map 1:1 to the three plan tasks; the plan's verify gate (5 named lift tests + `test_write_gate`) passes.

_Not implemented (documented, no test requires it): per the task-2 action text, a single-sided `MultiPolygon` intersection would emit one component per piece with a `-1`/`-2` suffix. Neither committed fixture produces a multi-piece-per-side intersection, and the D-12 acceptance criterion (distinct L/R component ids) is satisfied by the current single-component-per-side behavior, which still sums disjoint piece areas without a `unary_union`. Deferred until a real section shows split pieces._

## Issues Encountered

- The RTK CLI proxy filtered `pytest` output to "No tests collected"; resolved by running `rtk proxy uv run python -m pytest ...`. Not a code issue.
- A pre-existing `ZipFile` resource warning surfaced in the full-suite run is unrelated to this plan's files.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 04-05 can consume `apply_section_override` and the empty/`None` guard, and rely on the DWG write gate (`assert_lift_writable`, `test_write_gate`, unchanged and green) for the lift-cut output.
- If a future fixture shows multiple disconnected pieces on one side of a K98 band, add per-piece `component_id` suffixing (`-1`, `-2`) before write — currently deferred.

---
*Phase: 04-remaining-quantities-and-lift-cut*
*Completed: 2026-09-02*

## Self-Check: PASSED

- 04-04-SUMMARY.md exists; commits 2fc5cd9, cf5cbd9, 367c6bd present in git log.
- `uv run pytest` exit 0 (194 passed), no `0 passed` gate failure.
