---
phase: 04-remaining-quantities-and-lift-cut
verified: 2026-09-02T07:19:40Z
status: passed
score: 21/21 must-haves verified
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
  note: "Heuristic substring coverage only. Behavioral honor of D-01..D-16 is independently confirmed by named tests plus source wiring below."
human_verification:

  - test: "Open run_dir/previews/{section_id}.dxf (or the last-written preview.dxf copy) and confirm D-14 overlay elements: envelope and upper-reference as the source/reference identity, centerline, generated boundaries, K95/K98 hatch, labels with class/index/side/thickness. Confirm the parameter table in previews/{section_id}.json shows target vs achieved width and any partial lift."
    expected: "Every D-14 overlay element is present and readable; JSON table matches the overlay; partial/shortfall rows are obvious."
    why_human: "Harvested from 04-05-PLAN.md <human-check>. PNG/DXF is hashed but visual correctness is operator-judged (LAY-02 / D-14)."
  - test: "After commit.json exists for a fixture run, optionally have AutoCAD MCP create one new DWG at output_path from LIFT_HOST_SEQUENCE. Re-hash the sample source DWG; it must match the pre-commit digest. Do not QSAVE the source."
    expected: "One new annotated DWG at the commit output_path; source sha256 unchanged; no per-section official DWG."
    why_human: "Harvested from 04-05-PLAN.md <human-check>. Requires live AutoCAD host; source-DWG immutability cannot be proven headless (LAY-02 / D-16)."
---

# Phase 4: Remaining Quantities and Lift Cut Verification Report

**Phase Goal:** User can obtain this-period remaining nền quantities and write an approved K95/K98 lift-cut DWG copy without changing the source drawing
**Verified:** 2026-09-02T07:19:40Z
**Status:** human_needed
**Re-verification:** No — initial verification
**Mode:** mvp

PLAN user story used for flow coverage: *As a KCS engineer, I want to obtain this-period nền remaining quantities and write an approved K95/K98 lift-cut DWG copy, so that nền-only balances and lift boundaries are inspectable without mixing lề or changing the source drawing.*

Note: ROADMAP.md goal wording is not `As a …, I want to …, so that ….`. `gsd_run query user-story.validate` on the ROADMAP goal returns `valid=false`. PLAN 01–05 goals are valid user stories and were used below. Implementation is verified against ROADMAP success criteria plus PLAN must_haves. Align ROADMAP with `/gsd-mvp-phase 4` if the stored goal must match the regex; that is a planning-text issue, not a missing deliverable.

SUMMARY.md claims were not treated as evidence. Checks used source, fixtures, `gsd_run query verify.artifacts` / `verify.key-links`, and `uv run pytest tests/test_reconcile.py tests/test_lift.py` (26 passed).

## User Flow Coverage

User story: As a KCS engineer, I want to obtain this-period nền remaining quantities and write an approved K95/K98 lift-cut DWG copy, so that nền-only balances and lift boundaries are inspectable without mixing lề or changing the source drawing.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Reconstruct this-period nền remaining | `kcs remaining` writes `remaining.json` with three Decimal-string fields; lề is not an operand | `src/kcs_cli/main.py` `_cmd_remaining` → `reconcile_run`; `tests/test_reconcile.py::test_nen_only_remaining` 70/15/55; `test_cli_remaining`; `test_mapping_rejects_le_as_operand` | ✓ |
| Pause on workbook disagreement or overrun | Named checkpoint; computed fields stay reconstructed; negative remaining stays signed; finalize needs a hash-bound token | `test_mismatch_checkpoint`; `test_overrun_negative`; `test_overrun_refuses_finalize`; CLI exit 2 on mismatch/overrun in `_cmd_remaining` | ✓ |
| Cut K95/K98 lifts from a sample-derived profile | Two K98 × 0.15 m @ 8.5 m (area 1.275); K95 0.25 m follows envelope; one named partial remainder | `LiftProfile` defaults; `test_k98_lift_geometry`; `test_partial_bottom_lift`; verifier spot-check K95 `width_target=10` not 8.5 | ✓ |
| Preview before approve | `kcs lift --preview` writes `previews/{sid}.json` + `.dxf` (plus last-written copies) with D-14 table and D-15 labels | `test_cli_lift_preview`; `test_preview_overlay`; `write_preview` / `write_preview_dxf` | ✓ core (visual overlay still human) |
| Approve then license one new DWG path | `--approve-section` / `--approve-range` append `lift_approvals.json`; `--commit` writes one `commit.json`; refuses unapproved / source path; core never writes `.dwg` | `test_write_gate_source_and_range`; `test_commit_one_file`; `test_cli_lift_commit_refused`; `test_cli_lift_commit_ok`; `LIFT_HOST_SEQUENCE` | ✓ core (live AutoCAD copy still human) |
| Outcome | Nền-only balances and lift boundaries inspectable; lề excluded; source drawing unchanged | Operands omit `le`; output path cannot equal `run.json` sources; `ezdxf.new()` preview only; commit is instructions not a DWG | ✓ |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | User can obtain this-period remaining quantities versus BVTC and prior lots for nền only, without mixing shoulder (lề) into nền K95 | ✓ VERIFIED | `reconcile_station`: `remaining_before = bvtc - sum(prior_nen)`, `current_lot = sum(selected k_region ids)`, `remaining_after = before - current`. `_validate_roles` refuses a `le` alias as BVTC/prior/current. `test_nen_only_remaining` asserts `"70"/"15"/"55"` and `"le" not in row.operands`. `test_mapping_rejects_le_as_operand`. |
| 2 | Three distinct Decimal-string fields `remaining_before_current`, `current_lot`, `remaining_after_current` | ✓ VERIFIED | `ReconcileRow` fields; `result._to_dict` serializes each as `str`; `test_cli_remaining` reads those keys as `"70"/"15"/"55"` in `remaining.json`. |
| 3 | Named mismatch checkpoint when reconstructed remaining disagrees with mapped workbook Còn lại / Tổng NT; workbook cell is not copied into computed fields | ✓ VERIFIED | `con_lai` disagreement appends `workbook_con_lai_mismatch` and sets `status=mismatch` without assigning `con_lai` into `remaining_after_current`. `test_mismatch_checkpoint`: remaining_after stays `"55"` against workbook_k `"50"`. |
| 4 | `current_lot` sums only user-selected approved k_region IDs; unselected omitted; missing selected id is ReconcileError | ✓ VERIFIED | `test_selected_k_regions_only`: two approved regions 15 and 9, selected `[first]` → current_lot `"15"` not `"24"`. Missing id → `ReconcileError` (`"missing k_region area"`). `load_k_region_areas` skips non-`approved` kinds, so an unapproved selected id is missing. |
| 5 | Negative `remaining_after_current` is preserved signed with `overrun_magnitude`; finalize without an overrun token raises; never clamped to 0 | ✓ VERIFIED | `test_overrun_negative` / `test_overrun_negative_reconcile_run`: `"-10"` and magnitude `"10"`. `test_overrun_refuses_finalize`: `finalize=True` raises until `remaining_approvals.json` hash matches. No `remaining_after_current = 0` assignment. |
| 6 | Empty prior-lot list sums to 0; missing/blank BVTC is ReconcileError, never a computed 0; ambiguous mapping fails closed | ✓ VERIFIED | Backstop with wired tests: `test_empty_prior_nen_total` (`prior_nen_total "0"`, remaining_before `"70"`); `test_mapping_missing_bvtc`; `test_mapping_empty_bvtc_fails_closed`; `test_mapping_duplicate_alias_across_roles`. |
| 7 | Approved remaining series feed `compute_aea` as TabularTable aliases without a second volume formula | ✓ VERIFIED | `reconcile_run` builds `_remaining_table` and calls `kcs_core.calc.compute_aea`; writes `remaining_volume.json` via `write_remaining_volume` (does not clobber `volume.json`). `test_remaining_aea`: length `"20"`, full `"1100"`, displayed `"1100.00"`. No `round()` in reconcile/lift. |
| 8 | Quantity/thickness equality is Decimal string equality over UTF-8 JSON (`ensure_ascii=False`); station originals are not NFC-normalized | ✓ VERIFIED | Backstop with explicit evidence: remaining/preview/commit writers use `json.dumps(..., ensure_ascii=False)` and `str(Decimal)`. Tests assert string equality (`"70"`, `"1.275"`, `"0.15"`). `_to_dict(Station)` writes `original` as stored. No `unicodedata` / NFC in `src/`. |
| 9 | Wave 0 reconcile tests and `reconcile_nen_row.json` exist with Decimal-string algebra and lề as an excluded alias | ✓ VERIFIED | `def test_nen_only_remaining` / `test_mismatch_checkpoint` / `test_overrun_negative` present. Fixture `aliases.le == "5"`, `expected.remaining_before_current == "70"`, all quantities JSON strings. |
| 10 | User can generate K95/K98 lift boundaries from sample-derived, configurable thickness and lateral extent — not from the K-label string | ✓ VERIFIED | `LiftProfile` holds count/thickness/extents as numbers (`k98_lift_count=2`, thicknesses `0.15`/`0.25`, independent `8.5`). `generate_lifts` assigns class by cut order, never by parsing `"K95"`/`"K98"` as a thickness. `apply_section_override` is the configure path. |
| 11 | Two K98 lifts of thickness 0.15 m with independent left/right extents defaulting to 8.5 m and per-side area 1.275 | ✓ VERIFIED | `test_k98_lift_geometry`. Verifier spot-check: profile `left_extent=5.0` / `right_extent=8.5` yields L area `0.75` and R `1.275`. |
| 12 | K95 lifts cut downward at 0.25 m taking width from the envelope, not the 8.5 m K98 cap; a non-divisible remainder is exactly one bottom partial lift | ✓ VERIFIED | `test_partial_bottom_lift`: 0.70 envelope → one full K95 0.25 + one partial 0.15, only one `partial=True`. Spot-check: K95 `width_target`/`width_achieved` are `10.0`, not `8.5`. K98 extents are not applied to K95. |
| 13 | Unconfirmed upper reference or centerline raises LiftError; missing/empty envelope raises and emits no bands | ✓ VERIFIED | Backstop with tests: `test_confirm_gates_and_empty_envelope` (match `reference`, `centerline`, `empty` for `Polygon([])` and `None`). Raise happens before the cut loops. |
| 14 | left_extent and right_extent are independent maxima; achieved width below target appends a shortfall warning; geometry is not extended past the envelope; L/R keep distinct component_id | ✓ VERIFIED | `test_clip_shortfall_and_components` loads `lift_envelope_asymmetric.dxf` via `parse_dxf` (ENV 5.45/5.26), asserts `"shortfall"` and distinct L/R ids. `_clip_side` intersects envelope; no buffer/offset grow. |
| 15 | A section override of extents or thicknesses changes `preview_canonical` so `token_valid` against the prior hash is false | ✓ VERIFIED | `test_override_invalidates_approval`: `apply_section_override` returns a new profile; `profile.override` in canonical; old token fails `token_valid`. Input profile is not mutated. |
| 16 | Wave 0 lift tests define the five VALIDATION.md names | ✓ VERIFIED | `test_k98_lift_geometry`, `test_write_gate`, `test_partial_bottom_lift`, `test_clip_shortfall_and_components`, `test_override_invalidates_approval` all collected and passing. |
| 17 | `kcs remaining` writes `remaining.json` and `kcs lift --preview` writes `run_dir/previews/{section_id}.json` (plus last-written `preview.json`); Decimals as strings | ✓ VERIFIED | `test_cli_remaining`; `test_cli_lift_preview` (per-section file equals last-written copy; K98 areas `"1.275"`). CLI `--help` exposes both subcommands. |
| 18 | Preview JSON lists D-14 table fields; preview DXF draws envelope/REF/TIM, K95/K98 hatch, and labels with class/index/side/thickness; `component_id` on the DXF entity matches JSON | ✓ VERIFIED | `preview_canonical` keys: `configured_thickness`, `actual_thickness`, `width_target`, `width_achieved`, `partial`, `clipped`, `components`, `warnings`. `test_preview_overlay`: TEXT contains `K98` + `L01`/`L02` + `t=0.15`; layers `KCS_K98/K95/ENVELOPE/REF/TIM`; xdata appid `KCS` holds `component_id`. |
| 19 | `kcs lift --approve-section` and `--approve-range` append `lift_approvals.json` tokens bound to `preview_canonical` hashes | ✓ VERIFIED | `section_approval_token` / `range_approval_token` hash `previews/{sid}.json` (not the overwrite copy). `test_cli_lift_commit_ok` runs both approve flags then commit. `write_lift_approvals` is append-only. |
| 20 | `assert_writable(run_dir, range_id=...)` plus `assert_lift_writable` refuse commit while any target section or the range is unapproved; one `commit.json` describes a single new DWG path under the run; recorded source is never the output; core does not open a DWG | ✓ VERIFIED | `test_write_gate_source_and_range` (missing section token, missing range, source path, then `None` when all pass). `test_commit_one_file`: two sequential previews survive; one `output_path` ending `.dwg`; both section component_id sets. `test_cli_lift_commit_refused` exit 1, no `commit.json`. `write_preview_dxf` uses `ezdxf.new()`; `.dwg` appears only as a suffix/source-path guard. `LIFT_HOST_SEQUENCE` documents host SaveAs to a new path. Live AutoCAD copy remains a harvested human check. |
| 21 | Zero components after clip still writes `previews/{section_id}.json` with warnings and does not skip the commit write gate | ✓ VERIFIED | Backstop: `test_preview_empty_components` — empty lifts, warning `"no lift components after clip"`, preview JSON written, `write_preview_dxf` does not raise. Unapproved `--commit` still refused (`test_cli_lift_commit_refused`). There is no extra empty-only refuse beyond the approval gate; after an operator approves an empty preview, commit.json can carry zero components. |

**Score:** 21/21 truths verified (0 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/reconcile.py` | ReconcileError, mapping, row, reconcile_station/run, load_k_region_areas | ✓ VERIFIED | 323 lines. Exports all PLAN symbols. Fail-closed roles, signed overrun, AEA handoff. |
| `src/kcs_core/lift.py` | Lift types, generate_lifts, preview, write gate, overlay, commit instructions | ✓ VERIFIED | 681 lines. `LIFT_HOST_SEQUENCE`, `write_preview_dxf` via `ezdxf.new()`, `build_commit_instructions`. |
| `src/kcs_core/result.py` | write_remaining, write_preview, write_lift_profile, write_commit | ✓ VERIFIED | Decimal-as-string `_to_dict`; `write_remaining_volume`; append-only remaining/lift approval ledgers. |
| `src/kcs_core/area.py` | `assert_writable(run_dir, range_id=None)` | ✓ VERIFIED | Default `range_id=None` preserves Phase 3; range gate hashes `previews/{sid}.json`. |
| `src/kcs_cli/main.py` | `kcs remaining` and `kcs lift --preview/--approve-section/--approve-range/--commit/--override` | ✓ VERIFIED | Wired to `reconcile_run` / `generate_lifts` / `write_preview` / `write_preview_dxf` / `build_commit_instructions` / `write_commit`. |
| `tests/test_reconcile.py` | QTY-04 Wave 0 + expansion tests | ✓ VERIFIED | 13 tests, all passing. |
| `tests/test_lift.py` | LAY Wave 0 + overlay/commit tests | ✓ VERIFIED | 13 tests, all passing. |
| `tests/fixtures/reconcile_nen_row.json` | Golden nền row algebra | ✓ VERIFIED | Decimal strings; `le` excluded alias; 70/15/55 expected. |
| `tests/fixtures/tonghop_k98_excerpt.json` | K98 2 × 0.15 at 8.5; 1.275 is per-side area | ✓ VERIFIED | `k98_lift_count=2`, thickness `"0.15"`, `per_side_area="1.275"`. |
| `tests/fixtures/tonghop_k95_excerpt.json` | K95 0.25 m excerpt | ✓ VERIFIED | Thickness `"0.25"`; note width follows envelope. |
| `tests/fixtures/lift_envelope.dxf` | Synthetic fill envelope | ✓ VERIFIED | New R2013 (`AC1027`) ~18 KB, not the AC1021 sample DWG. |
| `tests/fixtures/lift_envelope_asymmetric.dxf` | 30700 shortfall envelope 5.45/5.26 | ✓ VERIFIED | Loaded by `test_clip_shortfall_and_components` via `parse_dxf`. |

**Artifacts:** 12/12 verified (gsd `verify.artifacts` all_passed on plans 01–05; L2/L3/L4 checked in source).

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `tests/test_reconcile.py` | `reconcile_nen_row.json` | `test_nen_only_remaining` loads fixture | ✓ WIRED | Pattern + test pass |
| `tests/test_lift.py` | `tonghop_k98_excerpt.json` | `test_k98_lift_geometry` | ✓ WIRED | Count 2 / thickness 0.15 / area 1.275 |
| `tests/test_lift.py` | `lift_envelope_asymmetric.dxf` | `test_clip_shortfall_and_components` | ✓ WIRED | `parse_dxf(ASYMMETRIC)`, not an inline Polygon |
| `src/kcs_core/reconcile.py` | `src/kcs_core/run.py` | `verify_sources` before reconcile | ✓ WIRED | `reconcile_run` raises if status is not `active` |
| `src/kcs_cli/main.py` | `src/kcs_core/reconcile.py` | `_cmd_remaining` → `reconcile_run` → `write_remaining` | ✓ WIRED | Exit 2 on mismatch/overrun |
| `src/kcs_core/reconcile.py` | `src/kcs_core/calc.py` | `compute_aea` on three series | ✓ WIRED | Result to `remaining_volume.json` (not `volume.json`) |
| `src/kcs_core/lift.py` | `src/kcs_core/profile.py` | `summary_hash` / `token_valid` | ✓ WIRED | Preview and range canonicals |
| `src/kcs_core/lift.py` | `src/kcs_core/area.py` | `assert_lift_writable` → `assert_writable(..., range_id=)` | ✓ WIRED | Then source-path / suffix checks |
| `src/kcs_core/lift.py` | shapely | envelope intersection / split / clip / `is_valid` | ✓ WIRED | Decimal(str(area)) at the boundary |
| `src/kcs_core/lift.py` | ezdxf | `write_preview_dxf` → `ezdxf.new()` | ✓ WIRED | Never `readfile` on a DWG |
| `src/kcs_core/result.py` | `src/kcs_core/lift.py` | `write_preview` → `previews/{sid}.json` | ✓ WIRED | Last-written `preview.json` is a copy only |
| `src/kcs_cli/main.py` | `src/kcs_core/lift.py` | `--commit` → `build_commit_instructions` → `write_commit` | ✓ WIRED | `test_cli_lift_commit_ok` |

**Wiring:** 12/12 connections verified (gsd `verify.key-links` all_verified on plans 01–05; manual L3 confirmed `reconcile_run` rather than a direct CLI `reconcile_station` call).

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `remaining.json` | remaining_before/current/after | tabular aliases + selected `k_region_areas` via `reconcile_station` | Yes — fixture 70/15/55 and CLI JSON | ✓ FLOWING |
| `remaining_volume.json` | AEA totals | `compute_aea` on reconstructed series | Yes — 1100 over 20 m | ✓ FLOWING |
| `previews/{sid}.json` | components/areas/widths | `generate_lifts` shapely clip → `preview_canonical` | Yes — `"1.275"` strings | ✓ FLOWING |
| `previews/{sid}.dxf` | hatch/label geometry | same `LiftComponent.geometry` | Yes — parsed TEXT/HATCH/xdata | ✓ FLOWING |
| `commit.json` | components + output_path | loads every listed `previews/{sid}.json` | Yes — two-section component_id sets | ✓ FLOWING |
| `lift_approvals.json` | summary_hash | `summary_hash` of persisted preview / range canonical | Yes — override changes hash | ✓ FLOWING |

No static fallback, hardcoded empty payload, or mock terminating a user-visible chain.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Phase 4 test modules | `uv run pytest tests/test_reconcile.py tests/test_lift.py -q` | 26 passed in 0.47s | ✓ PASS |
| K95 width from envelope not 8.5 | `uv run python` generate_lifts 0.70×20 m envelope | K95 width_target 10.0, areas 2.5/1.5 | ✓ PASS |
| Independent L/R extents | same, left 5.0 / right 8.5 | L area 0.75, R 1.275 | ✓ PASS |
| CLI subcommands exist | `uv run kcs --help` / `kcs remaining --help` / `kcs lift --help` | `remaining` and `lift` with preview/approve/commit | ✓ PASS |
| Named remaining reconstruction | collected as `test_nen_only_remaining` in the 26-pass run | 70/15/55 + le excluded | ✓ PASS |
| Named write gate | `test_write_gate_source_and_range` in the 26-pass run | token / range / source / success | ✓ PASS |

Full workspace suite was not re-run (one command budget used on the phase modules). Orchestrator narrative of 200 passing tests is not evidence.

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | — | No `scripts/*/tests/probe-*.sh` and no PLAN/SUMMARY probe paths | SKIP (none declared) |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| QTY-04 | 04-01, 04-02, 04-03 | This-period remaining vs BVTC/prior lots, nền only, no lề | ✓ SATISFIED | Truths 1–9; `tests/test_reconcile.py` |
| LAY-01 | 04-01, 04-02, 04-04 | K95/K98 lifts from sample-derived configurable thickness/extent, not K-label | ✓ SATISFIED | Truths 10–16; `tests/test_lift.py` geometry/partial/clip/override |
| LAY-02 | 04-01, 04-02, 04-05 | Preview hatch/labels; new annotated DWG copy only after approval; source unchanged | ✓ SATISFIED (core) | Truths 17–21. Core licenses via `commit.json` + host sequence; live DWG copy is human. |

REQUIREMENTS.md maps QTY-04, LAY-01, LAY-02 to Phase 4 only. No orphaned Phase 4 IDs. ING-01 (source immutability) is inherited and gated here (`assert_lift_writable` source-path refuse). QTY-02 reuse is `compute_aea`. MAP-04 reuse is `assert_writable`.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_reconcile.py` | QTY-04 | 13 | 0 | 0 | Value (Decimal strings, status, checkpoints, AEA 1100) | PASS |
| `tests/test_lift.py` | LAY-01, LAY-02 | 13 | 0 | 0 | Value + behavioral (geometry, hash invalidation, CLI commit) | PASS |
| `tests/test_lift.py::test_write_gate` | LAY-02 | 1 | 0 | 0 | Status (`pytest.raises(LiftError)` with no match) | INSUFFICIENT (covered by `test_write_gate_source_and_range`) |
| `tests/fixtures/tonghop_k98_excerpt.json` | LAY-01 | n/a | n/a | no | 1.275 = 8.5×0.15 from Tong hop excerpt, not captured from SUT | VALID provenance |
| `tests/fixtures/reconcile_nen_row.json` | QTY-04 | n/a | n/a | no | Synthetic 70/15/55 oracle; `sample_row` cached from template xlsx (read-only) | VALID |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 1 (Wave 0 `test_write_gate` is unspecific; not a blocker because the named expansion test asserts token/range/source)

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts. (gsd `check.decision-coverage-verify`: honored 16 / total 16, `not_honored: []`, blocking false.)

D-01..D-04 remaining reconstruction, D-05/D-09 confirm gates, D-06 partial lift, D-07/D-10 sample-derived independent extents, D-08 override hash, D-11/D-12 clip + distinct components, D-13..D-16 preview/approve/one commit.json — each has a named test or a verifier spot-check above.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `tests/test_lift.py` | `test_write_gate` | Bare `pytest.raises(LiftError)` on a run without `sections.json` | ⚠️ Warning | Can pass for the wrong reason. Real gate is `test_write_gate_source_and_range`. |
| `src/kcs_core/lift.py` | `_clip_side` / `build_band` | Same-side MultiPolygon summed into one `LiftComponent` (no `-1`/`-2` suffix) | ⚠️ Warning | PLAN 04 action asked per-piece components. Must-have wording is L/R distinct, which is tested. Geometry is not `unary_union`'d into one Polygon. |
| `src/kcs_core/lift.py` | `component_id` uses global `band_seq` | First K95 id is `K95-L03-…` after two K98 bands; labels use class-local `lift_index` (`K95-L01`) | ℹ️ Info | Labels match D-15; ids are unique and stored on DXF+JSON. Not a goal miss. |
| `src/kcs_cli/main.py` | `_cmd_remaining` exit 2 | Mismatch/overrun exit 2 is unwired to a CLI test | ⚠️ Warning | Core mismatch/overrun tests pass; CLI branch is present (`return 2`) but not named-tested. |

No `TBD` / `FIXME` / `XXX` in phase-modified source or tests. No placeholder returns on remaining/lift paths. No builtin `round()`.

### Human Verification Required

### 1. Preview overlay visual (LAY-02 / D-14)

**Test:** Open `run_dir/previews/{section_id}.dxf` (or last-written `preview.dxf`) and `previews/{section_id}.json`.
**Expected:** Envelope, upper-reference, centerline, generated boundaries, K95/K98 hatch, labels with class/index/side/thickness; JSON table shows target vs achieved width and any partial lift.
**Why human:** Hashed DXF/JSON cannot prove visual readability or hatch/label placement.

### 2. Host annotated DWG copy (LAY-02 / D-16)

**Test:** After `commit.json` exists, run AutoCAD MCP per `LIFT_HOST_SEQUENCE` to one new DWG at `output_path`. Re-hash the sample source DWG. Do not QSAVE the source.
**Expected:** One new annotated DWG; source digest unchanged; no per-section official DWG.
**Why human:** Core is forbidden to open or write `.dwg`; live host is the only path that produces the native copy.

### Gaps Summary

None that block the phase goal. Core remaining reconstruction, lift geometry, preview artifacts, approval tokens, and the single-file commit license are present, substantive, wired, and covered by passing named tests. Two harvested end-of-phase human checks remain (visual overlay and live AutoCAD copy). ROADMAP goal text is not in user-story regex form; PLAN stories are.

---

_Verified: 2026-09-02T07:19:40Z_
_Verifier: Claude (gsd-verifier)_
