---
phase: "11"
slug: "culvert-takeoff"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-16"
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded from `11-RESEARCH.md` § Validation Architecture. Task IDs filled by planner.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 |
| **Config file** | `pyproject.toml` (`pythonpath = ["src"]`, `--import-mode=importlib`, markers `requires_excel` / `requires_tessdata`) |
| **Quick run command** | `uv run pytest tests/test_culvert_takeoff.py -q` |
| **Full suite command** | `uv run pytest -q` |
| **Estimated runtime** | ~90 seconds (full suite; 444 tests collected at research; Phase 11 tests need neither Excel nor tessdata) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_culvert_takeoff.py -q`
- **After every plan wave:** Run `uv run pytest -q`
- **Before `/gsd-verify-work`:** Full suite must be green **and** `tests/golden/` shows zero phase commits
- **Max feedback latency:** 90 seconds

---

## Per-Task Verification Map

Planner must assign Task IDs / Plan / Wave. Rows below are the Wave-0 contract from RESEARCH.md — every CUL-ID has an automated command.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 11-01-T1 | 01 | 1 | CUL-01 | T-11-01 | Named formula + role-bearing operands; cached workbook total refused as formula | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul01_named_formula_roles -x` | ❌ W0 | ⬜ pending |
| 11-02-T1 | 02 | 2 | CUL-01 | — | Identical đốt group to one line × count; geometry split (D-02) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul01_dot_grouping_splits_on_geometry -x` | ❌ W0 | ⬜ pending |
| 11-02-T1 | 02 | 2 | CUL-01 | — | Explanation parts not summed a second time (D-03) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul01_parts_not_double_counted -x` | ❌ W0 | ⬜ pending |
| 11-02-T2 | 02 | 2 | CUL-02 | T-11-05 | "cả 2 đầu" is a note, not a multiplier; thượng/hạ lưu separate (D-04) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul02_both_ends_note_is_not_a_factor -x` | ❌ W0 | ⬜ pending |
| 11-02-T2 | 02 | 2 | CUL-02 | T-11-06 | One-end-approved C25 leaves other end pending, not doubled, not 0 | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul02_one_end_missing_stays_pending -x` | ❌ W0 | ⬜ pending |
| 11-02-T2 | 02 | 2 | CUL-03 | T-11-06 | C8 lót and đá dăm are separate material lines with m³ formulas | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul03_materials_separate_by_identity -x` | ❌ W0 | ⬜ pending |
| 11-03-T1 | 03 | 3 | CUL-04 | — | Steel length = count × cutting_length × n_ck; multi-variant splits (D-05/D-06) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul04_steel_length_and_variant_split -x` | ❌ W0 | ⬜ pending |
| 11-03-T2 | 03 | 3 | CUL-04 | — | No laps/hooks/waste/stock added | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul04_no_lap_or_waste_inference -x` | ❌ W0 | ⬜ pending |
| 11-03-T2 | 03 | 3 | CUL-05 | — | Approved kg/m table: kg = length × kg/m; tấn at summary | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul05_mass_with_approved_table -x` | ❌ W0 | ⬜ pending |
| 11-03-T2 | 03 | 3 | CUL-05 | T-11-06 | Missing table → `missing_mass`, length only, no kg, no 0 | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul05_missing_table_reports_missing_mass -x` | ❌ W0 | ⬜ pending |
| 11-04-T1 | 04 | 4 | CUL-06 | T-11-05 | Joint lines keep source unit; conversion only with approved rule (D-10/D-11) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul06_joint_native_units_and_conversion -x` | ❌ W0 | ⬜ pending |
| 11-04-T2 | 04 | 4 | CUL-06 | T-11-01 | Missing conversion approve, multi-match conflict, unit_native total buckets (D-10/D-12) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul06_conversion_conflict_and_native_buckets -x` | ❌ W0 | ⬜ pending |
| 11-04-T3 | 04 | 4 | CUL-06 | — | Purchase/stock qty never replaces takeoff qty | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul06_purchase_qty_is_not_takeoff -x` | ❌ W0 | ⬜ pending |
| 11-05-T2 | 05 | 5 | CUL-07 | T-11-04 | Per-unit rounding; Decimal JSON strings preserved | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul07_per_unit_rounding_rules -x` | ❌ W0 | ⬜ pending |
| 11-01-T2 | 01 | 1 | CUL-07 | — | Unapproved rule ⇒ `preview_unrounded` (D-14) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul07_preview_unrounded_when_rule_pending -x` | ❌ W0 | ⬜ pending |
| 11-01-T2 | 01 | 1 | CUL-07 | T-11-04 | Rounding survey emits candidate {unit, step, basis, examples} without places/mode; empty survey stays checkpoint (D-13) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul07_rounding_survey_proposes_candidates -x` | ❌ W0 | ⬜ pending |
| 11-05-T2 | 05 | 5 | CUL-07 | — | Two totals + difference, `effective` named (D-15) | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul07_two_totals_and_difference -x` | ❌ W0 | ⬜ pending |
| 11-02-T2 | 02 | 2 | CUL-08 | T-11-06 | M100 / móng giật cấp / foreign identity are `observed_out_of_scope`, never summed | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul08_exclusions_are_not_zero_and_not_summed -x` | ❌ W0 | ⬜ pending |
| 11-02-T2 | 02 | 2 | CUL-08 | T-11-06 | Workbook adjustment literal is a locator note, never geometry, never 0 | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul08_adjustment_note_not_geometry -x` | ❌ W0 | ⬜ pending |
| 11-05-T3 | 05 | 5 | MAP-06 | T-11-02 | Operand/rule edit invalidates dependent line-group approval | integration | `uv run pytest tests/test_culvert_takeoff.py::test_stale_token_invalidates_dependent_lines -x` | ❌ W0 | ⬜ pending |
| 11-01-T2 | 01 | 1 | MAP-06 | T-11-02 | New gates classify `effective`/`stale` in `audit-classify_decisions`, not `areas:confirm` | integration | `uv run pytest tests/test_culvert_takeoff.py::test_new_gates_classify_in_audit -x` | ❌ W0 | ⬜ pending |
| 11-01-T3 | 01 | 1 | RUN-02 | — | CLI and MCP return the same envelope for each new op | parity | `uv run pytest tests/test_kcs_mcp.py::test_parity_culvert_takeoff -x` | ❌ W0 | ⬜ pending |
| 11-01-T3 | 01 | 1 | RUN-02 | — | Tool surface exactly equals `INTEGRATE_TOOLS` after extension | contract | `uv run pytest tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher -x` | ✅ (extend the sets) | ⬜ pending |
| 11-05-T3 | 05 | 5 | BASE-01 | T-11-07 | Golden K95/K98 regression untouched | regression | `uv run pytest -q` | ✅ | ⬜ pending |
| 11-01-T2 | 01 | 1 | CUL-07 | — | op_pending lists culvert_rule and culvert_takeoff until approved | integration | `uv run pytest tests/test_culvert_takeoff.py::test_pending_lists_rule_and_takeoff_gates -x` | ❌ W0 | ⬜ pending |
| 11-05-T1 | 05 | 5 | MAP-06 | T-11-02 | Convention unit rewrite stale-dates convention/operand/takeoff tokens | integration | `uv run pytest tests/test_culvert_takeoff.py::test_convention_units_rewrites_and_stales -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_culvert_takeoff.py` — all CUL-01..08 + MAP-06 + audit-classification tests above; imports of `kcs_core.takeoff` and new `op_*` live **inside test bodies** so collection succeeds while the module is RED (Phase 09/10 Wave 0 convention)
- [ ] In-test synthetic fixtures only. Build run dirs with `kcs_core.run.start_run` and write evidence JSON directly; **never** use `templates/` as expected answers
- [ ] Extend `tests/test_kcs_mcp.py` `INTEGRATE_TOOLS` and `PROPOSAL_APPROVE_NAMES`
- [ ] Optional one small helper in `tests/conftest.py` for a synthetic culvert run — no fixture framework
- [ ] Framework install: none — pytest 9.1.1 already installed

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Rounding-rule table proposal is a legitimate basis, not cell format | CUL-07 / D-13 | D-13: cell format proves display only, not rounding place/mode | Engineer reviews proposed rules + source citation at the checkpoint; tests only prove the gate, not the chosen numbers |
| Observed KM122 workbook numbers match engineering judgment | CUL-01..08 | CONTEXT: KM122 is development/reference, not golden; `accuracy_not_demonstrated` | Do not pin templates/ values as expected answers; EVAL/hold-out remains Phase 13 |
| Human sign-off of line groups / kg/m / conversion / rounding | MAP-07 / D-01 | Reviewer string is not proof of a person | Live CLI/MCP elicitation on a real run; tests mock confirm and assert `official_provenance` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 90s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
