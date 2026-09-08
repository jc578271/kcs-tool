---
phase: 04-remaining-quantities-and-lift-cut
plan: 05
subsystem: quantity-core
tags: [lift, preview-dxf, approval-token, commit-gate, ezdxf]

# Dependency graph
requires:
  - phase: 04-02
    provides: "generate_lifts, preview_canonical, LiftProfile, assert_lift_writable, write_preview (previews/{sid}.json)"
  - phase: 04-04
    provides: "K95 downward cut, partial bottom lift, apply_section_override, override-invalidates-token"
provides:
  - "write_preview_dxf -> previews/{section_id}.dxf plus last-written preview.dxf (D-14/D-15)"
  - "D-14 parameter table in preview_canonical: configured/actual thickness, target vs achieved width, partial, clipped, components with geometry, warnings"
  - "assert_writable(run_dir, range_id) hash-bound lift range gate; assert_lift_writable delegates to it"
  - "LIFT_HOST_SEQUENCE, build_commit_instructions, write_commit -> one commit.json for a single new .dwg (LAY-02, D-16)"
  - "kcs lift --approve-section / --approve-range / --commit / --override"
affects: [verify-work UAT LAY-02/D-14/D-16, Phase 6 audit/MCP pack]

# Actuals (#2632) — pairs with plan estimate (58000 tokens / 2 tasks / confidence low).
actuals:
  estimateTokens: 58000
  tokens: 10709    # chars/4 over the 4 commits realized diff (42838 chars)
  tasks: 2         # both plan tasks completed
  commits: 4       # 2 test(RED) + 2 feat(GREEN), one pair per task

# Metrics
duration: 2h 10m
completed: "2026-09-02"
status: complete
---

# Phase 4 Plan 5: Hashed Preview Overlay and One Atomic DWG Commit

## One-Liner

Per-section hashed preview overlay (JSON parameter table + DXF) with D-14 labels,
plus a single atomic commit.json licensed by per-section and range approval tokens,
so K95/K98 lift-boundary output becomes one new DWG copy — never the source.

## Tasks

1. Emit per-section preview JSON parameter table and preview DXF overlay with component labels
2. Range approval, one commit.json, and CLI approve/commit write gate

## What Was Done

### Task 1 — Preview overlay + D-14 table (LAY-02, D-14, D-15)

- Added `write_preview_dxf(run_dir, section, envelope, reference_line, centerline_coords)` in `kcs_core/lift.py`: a fresh `ezdxf.new()` drawing, `$INSUNITS=6`, saved to `previews/{section_id}.dxf` plus a `preview.dxf` copy (mirrors `write_preview` last-written rule). Draws the fill envelope boundary (`KCS_ENVELOPE`), the confirmed upper-reference line (`KCS_REF`), the centerline (`KCS_TIM`), optional Phase 3 source polylines on `KCS_SOURCE`, and per-component boundary + SOLID hatch on `KCS_K98` (ACI 1) / `KCS_K95` (ACI 5) with a centroid label `K98-L01-R t=0.15`. Stores `component_id` as DXF xdata under appid `KCS`. Never touches a `.dwg`, no matplotlib/Pillow (A5).
- Expanded `preview_canonical` to carry the full D-14 table: every component lists configured/actual thickness, left/right target vs achieved width, area, partial flag, `clipped` (true when `width_achieved < width_target`), warnings, and geometry rings. Top-level `clipped`, `partial` (partial component ids), and flat `components` added without removing the existing `lifts`/`profile.override` shape the 04-02/04-04 tests rely on.
- Stored the clipped shapely `geometry` on `LiftComponent` (non-serialized field) so the overlay and commit instructions can draw real boundaries/centroids.
- Empty clip now yields a `no lift components after clip (LAY-02 empty)` section warning and still writes the preview JSON + DXF without raising.

### Task 2 — Range gate, one commit.json, CLI approve/commit (LAY-02, D-13, D-16)

- `assert_writable(run_dir, range_id=None)` in `kcs_core/area.py` keeps the Phase 3 body when `range_id is None` (single-arg calls stay valid); when `range_id` is given it also requires a `gate: range` token in `lift_approvals.json` whose `summary_hash` matches the canonical `{section_id: preview_hash}` for every discovered section (reusing `token_valid`; missing preview is a named section error).
- `assert_lift_writable` now calls `assert_writable(run_dir, range_id=range_id)` for the Phase 3 + range gate, then the source-path/suffix checks (T-04-01, T-04-02). Removed the old ad-hoc range scan.
- Added `LIFT_HOST_SEQUENCE`, `build_commit_instructions(run_dir, section_ids, range_id, output_path)` (loads every listed `previews/{sid}.json`, never the overwrite-only preview.json; calls `assert_lift_writable` first; returns one `output_path` ending `.dwg` under the run plus sections/components/host_sequence), and `write_commit` in `kcs_core/result.py`.
- Added `section_approval_token`, `range_approval_token`, and `write_lift_approvals` (append-only `lift_approvals.json`).
- CLI `kcs lift` gained `--approve-section`, `--approve-range`, `--commit`, `--override`, and `--reviewer`. Approval hash is bound to the section's persisted preview JSON (not preview.json), so any override/re-preview moves the hash and refuses commit (T-04-05). `--commit` never writes a `.dwg` from Python; it only emits commit.json after the gate.

## Deviations from Plan

### Process deviations (no functional difference)
- **Task 2 core for `lift.py`** (`build_commit_instructions`, approval tokens, `assert_lift_writable` refactor, `LIFT_HOST_SEQUENCE`) landed inside the Task 1 `feat(04-05)` commit `e87d3bd` because `lift.py` was edited once before the first commit. The Task 2 RED/GREEN pair (`ecd3202` tests, `b264705` source for area/result/main) still commits the Task 2 tests and remaining source atomically; end-to-end verify passes.

### Additions driven by execution (Rule 3 / plan intent)
- Added internal `overlay_identity(section, envelope)` so the CLI `--preview` path draws all three D-14 identities (reference + centerline) instead of passing `None`.
- Added `_print_preview_errors` to echo section warnings/shortfalls to stderr on preview, improving D-14 preview visibility before approval.

## Requirements Completed

- LAY-01 (carried forward, exercised): lift boundaries from configurable thickness/extent
- LAY-02: preview then one approved new DWG copy license

## Key Decisions

- The preview overlay IS the D-14 source/reference identity (envelope + upper reference), not an extra invention; Wave 0 passes no separate Phase 3 source polylines.
- Range token binds to `{section_id: preview_hash}` (hash of each per-section preview JSON), not the last-written preview.json copy, so sequential previews never cross-invalidate.
- Component `component_id` lives on the DXF entity as appid-`KCS` xdata and in the preview JSON, keeping drawing entities traceable to the hashed result (D-15).
- Commit output is a single `.dwg` path under the run; the core emits commit.json instructions only — AutoCAD MCP does the actual host write per LIFT_HOST_SEQUENCE.

## Coverage

| id | description | requirement | verification | human_judgment |
|----|-------------|-------------|--------------|----------------|
| D1 | preview DXF labels carry K98/L{idx}/{side}/t=0.15 and layers KCS_K98/KCS_K95; D-14 identity entities present | D-14/D-15 | `tests/test_lift.py#test_preview_overlay` | false |
| D2 | preview_canonical carries configured/actual thickness, target vs achieved, partial, clipped, components, warnings | D-14 | `tests/test_lift.py#test_preview_overlay`, `test_override_invalidates_approval` (imports) | false |
| D3 | empty clip writes preview JSON with warning and overlay without raising | LAY-02 empty | `tests/test_lift.py#test_preview_empty_components` | false |
| D4 | assert_lift_writable refuses missing section token / missing range / source output; returns None when all pass | D-13/D-16/T-04-01 | `tests/test_lift.py#test_write_gate_source_and_range` | false |
| D5 | one commit.json covers two sections' component sets; single output_path .dwg; no per-section DWG | D-16 | `tests/test_lift.py#test_commit_one_file` | false |
| D6 | CLI --commit refused unapproved; writes commit.json after approve-section + approve-range | LAY-02 | `test_cli_lift_commit_refused`, `test_cli_lift_commit_ok` | false |

## Verification Results

- `uv run python -m pytest tests/test_lift.py tests/test_reconcile.py -x` → 26 passed
- Full suite `uv run python -m pytest -q` → 200 passed, 3 pre-existing test_tabular ZipFile resource warnings (unrelated)
- Visual overlay inspection and live AutoCAD one-DWG copy are batched at end-of-phase UAT (LAY-02 / D-14 / D-16), per the plan's `human-check`.

## TDD Gate Compliance

Each task produced a `test(...)` (RED) commit followed by a `feat(...)` (GREEN) commit:
- Task 1: `9e234c9` test → `e87d3bd` feat
- Task 2: `ecd3202` test → `b264705` feat

## Known Stubs / Broken Windows

None. The zero-component overlay is an intentional LAY-02-empty behavior, not a stub.

## Threat Flags

No new security surface beyond the run tree: `write_preview_dxf` writes only under `run_dir/previews/` (`.dxf`), `build_commit_instructions`/`write_commit` write `commit.json` under the run, and the core never opens/writes a `.dwg` (T-04-01, T-04-02, T-04-03 mitigated by existing is_valid gating and new path/suffix guards; T-04-04 accepted by design separation of lift vs remaining approvals).

## Self-Check: PASSED

- `tests/test_lift.py` exists and runs green; `test_preview_overlay`, `test_preview_empty_components`, `test_write_gate_source_and_range`, `test_commit_one_file`, `test_cli_lift_commit_refused`, `test_cli_lift_commit_ok` all present.
- Commits exist: `9e234c9`, `e87d3bd`, `ecd3202`, `b264705`.
- Commits `e87d3bd` and `b264705` include no unintended deletions (`git diff --diff-filter=D` empty between them).
- `.planning/phases/03-confirmed-dwg-geometry/03-VERIFICATION.md` was pre-modified before this plan and left out of scope (not committed).
