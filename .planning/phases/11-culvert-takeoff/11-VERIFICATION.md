---
phase: 11-culvert-takeoff
verified: 2026-09-17T01:25:51Z
status: passed
score: 18/18 must-haves verified
covered_files:
  - .planning/REQUIREMENTS.md
  - .planning/ROADMAP.md
  - .planning/phases/11-culvert-takeoff/11-01-PLAN.md
  - .planning/phases/11-culvert-takeoff/11-01-SUMMARY.md
  - .planning/phases/11-culvert-takeoff/11-02-PLAN.md
  - .planning/phases/11-culvert-takeoff/11-02-SUMMARY.md
  - .planning/phases/11-culvert-takeoff/11-03-PLAN.md
  - .planning/phases/11-culvert-takeoff/11-03-SUMMARY.md
  - .planning/phases/11-culvert-takeoff/11-04-PLAN.md
  - .planning/phases/11-culvert-takeoff/11-04-SUMMARY.md
  - .planning/phases/11-culvert-takeoff/11-05-PLAN.md
  - .planning/phases/11-culvert-takeoff/11-05-SUMMARY.md
  - .planning/phases/11-culvert-takeoff/11-06-PLAN.md
  - .planning/phases/11-culvert-takeoff/11-06-SUMMARY.md
  - .planning/phases/11-culvert-takeoff/11-CONTEXT.md
  - .planning/phases/11-culvert-takeoff/11-PATTERNS.md
  - .planning/phases/11-culvert-takeoff/11-RESEARCH.md
  - .planning/phases/11-culvert-takeoff/11-REVIEW.md
  - .planning/phases/11-culvert-takeoff/11-VALIDATION.md
  - .planning/phases/11-culvert-takeoff/COVERAGE.md
  - src/kcs_cli/main.py
  - src/kcs_core/audit.py
  - src/kcs_core/culvert.py
  - src/kcs_core/ops.py
  - src/kcs_core/takeoff.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_takeoff.py
  - tests/test_kcs_mcp.py
covered_digest: "v1:sha256:df2e7dfb64f6e4f03b8ebab7e6000c85bca95ca2daf8122349dc230330ba1caa"
behavior_unverified: 0
overrides_applied: 0
requirement_ids:
  - CUL-01
  - CUL-02
  - CUL-03
  - CUL-04
  - CUL-05
  - CUL-06
  - CUL-07
  - CUL-08
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: gaps_found
  previous_score: 17/18
  gaps_closed:
    - "Each formula parameter is bound to a token-valid culvert_operand field, including the Phase 09/10 multi-field D-14 license (CUL-01, D-01, D-14) — CR-01"
  gaps_remaining: []
  regressions: []
advisory: []
coincidental_reliance_items:
  - truth: "M100, móng giật cấp C25 and foreign identity land on exclusions.json as observed_out_of_scope and are omitted from every total (CUL-08)"
    reason: fixture-only
    harden: "Match exclusions by documented identity (not only group['scope_id']), or refuse an identity that is not a takeoff scope_id at propose_exclusions time. The CUL-08 test only passes because identity == scope_id == 'm100-mortar'."
  - truth: "A sum_parts parent is the only rollup into the material total (CUL-01, D-03)"
    reason: incidental-ordering
    harden: "Topologically sort groups so every parts id is computed first (or iterate until computed stops growing, refuse cycles). compute currently walks lines.json once; the named test lists the detail before the parent."
unverified_prohibitions:
  - statement: "MUST NOT treat a workbook cached SUM or total cell as the culvert formula"
    verification: judgment
    flagged: true
    reason: "Named test test_cul01_named_formula_roles refuses formula cell_cached_total. Judgment-tier — not a silent pass."
  - statement: "MUST NOT compute culvert quantities via AEA, earthwork report-cell profile, or ReconcileRow"
    verification: judgment
    flagged: true
    reason: "takeoff.py does not import GoldenProfile/compute_aea/ReconcileRow (asserted in test_cul01_named_formula_roles). Judgment-tier."
  - statement: "MUST NOT apply earthwork 2-dp rounding as the culvert default"
    verification: judgment
    flagged: true
    reason: "discover_rounding emits no places/mode; empty survey stays preview_unrounded (test_cul07_rounding_survey_proposes_candidates). Judgment-tier."
  - statement: "MUST NOT serialize takeoff quantities as JSON numbers or floats"
    verification: judgment
    flagged: true
    reason: "compute writes str(Decimal); tests assert isinstance(raw, str). Judgment-tier."
  - statement: "MUST NOT treat a caller-typed reviewer, driver flag, or agent_param as proof of a human action"
    verification: judgment
    flagged: true
    reason: "Approve ops call _official_reviewer_error first and splat official_provenance. Judgment-tier — same MAP-07 residual as Phases 08–10."
  - statement: "MUST NOT hard-code a diameter-to-kg/m table or a steel density constant in takeoff.py"
    verification: judgment
    flagged: true
    reason: "discover_kgm reads persisted xlsx JSON only; missing table is missing_mass (test_cul05_*). Judgment-tier."
  - statement: "MUST NOT add lap, waste, hook, or stock rounding to length"
    verification: judgment
    flagged: true
    reason: "test_cul04_no_lap_or_waste_inference scans takeoff.py source and the computed line keys. Judgment-tier."
  - statement: "MUST NOT infer joint count from đốt count or from the type name"
    verification: judgment
    flagged: true
    reason: "Joint count is an approved group_count role, not n_dot-1 (test_cul06_joint_native_units_and_conversion). Judgment-tier."
  - statement: "MUST NOT replace takeoff qty with a purchase or stock ROUNDUP"
    verification: judgment
    flagged: true
    reason: "propose_lines refuses purchase_qty/stock_qty/order_qty (test_cul06_purchase_qty_is_not_takeoff). edit_lines set_role does not repeat that guard (11-REVIEW WR-02)."
  - statement: "MUST NOT hide a rounding difference or add a compensating line"
    verification: judgment
    flagged: true
    reason: "test_cul07_two_totals_and_difference asserts both totals, difference, and named effective. Judgment-tier."
  - statement: "MUST NOT rebuild operand_view from a singleton of the bound field"
    verification: judgment
    flagged: true
    reason: "resolve_operand calls operand_view(run_dir, eid) with field_ids omitted; rg field_ids=[fid] in takeoff.py is empty. test_cul01_multifield_grid_license is the enforcement. Judgment-tier."
  - statement: "MUST NOT skip membership of the bound field_id on the licensed list before token_valid"
    verification: judgment
    flagged: true
    reason: "Membership on view['field_ids'] returns operand_not_approved before the token_valid any() loop. cell-X in test_cul01_multifield_grid_license. Judgment-tier."
  - statement: "MUST NOT treat extract-confirmed as operand-approved"
    verification: judgment
    flagged: true
    reason: "cell-X is on the culvert_extract token and off the culvert_operand list; resolve_state is operand_not_approved, never a number. Judgment-tier."
---

# Phase 11: Culvert Takeoff Verification Report

**Phase Goal:** Kỹ sư tính khối lượng bê tông C30/C25/C16/C8, đá dăm đệm, cốt thép và vật liệu mối nối theo cấu kiện và vật liệu, từ các toán hạng đã được duyệt ở Phase 09/10, với công thức có tên và toán hạng hiển thị trên từng dòng — không dùng AEA nền, không tự suy kg/m, không tự nhân đôi phạm vi.
**Verified:** 2026-09-17T01:25:51Z
**Status:** passed
**Re-verification:** Yes — after gap closure (plan 11-06)

Must-haves reused from the 2026-09-16T13:52:00Z report (18 truths). Failed item CR-01 / truth 6 was re-verified at all three levels plus a named behavioral test. Previously passed items got a regression check (existence, wiring sanity, takeoff suite 26 passed, full suite 473 passed). `STATE.md` `current_plan: 2` is counter drift, not a must-have failure. `11-REVIEW.md` is a separate code-quality review.

## Goal Achievement

The named-formula kernel, CLI/MCP adapters, Decimal strings, per-unit rounding, steel/kgm, joints/conversion, and exclusions remain in place. The goal clause "từ các toán hạng đã được duyệt ở Phase 09/10" now also holds for the Phase 09 D-14 multi-field (grid) license: `resolve_operand` hashes the stored licensed `field_ids` list (same recompute as `audit._current_hashes`) and refuses a bound field that is extract-confirmed but absent from that list.

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | C30 body + C25 đầu cống + C16 gia cố use named formulas with displayed roles; "cả 2 đầu" is a note not a ×2; Excel cached total / AEA is never the formula (ROADMAP SC1, CUL-01, CUL-02) | ✓ VERIFIED | `FORMULAS` closed set in `src/kcs_core/takeoff.py` (`rect_lwh_n`, `tri_lwh_n`, `len_area`, `group_count`, `sum_parts`, `steel_len`). `test_cul01_named_formula_roles` refuses `cell_cached_total`, asserts `rect_lwh_n` product `66.0` as a string, and forbids `GoldenProfile`/`compute_aea`/`ReconcileRow` imports. `test_cul02_both_ends_note_is_not_a_factor` / `test_cul02_one_end_missing_stays_pending` still pass in the 26-test suite. Prior coincidental-reliance on one-evidence-per-role is no longer the production hash path (see truth 6). |
| 2 | C8 lót and đá dăm đệm are separate m³ material lines even when they share the lining bucket (ROADMAP SC2, CUL-03) | ✓ VERIFIED | `test_cul03_materials_separate_by_identity` still collected and green. |
| 3 | Steel length is `steel_len(bar_count, cutting_length, member_count)` per mark; kg/tấn only from an approved kg/m table; missing table is `missing_mass` with length only, no kg 0, no TCVN table (ROADMAP SC3, CUL-04, CUL-05) | ✓ VERIFIED | `test_cul04_*` / `test_cul05_*` green. `discover_kgm` still reads `run/culvert/xlsx/*.json` only. No `lap_length`/`waste`/`11.7`/`stock_length` in `takeoff.py`. |
| 4 | Joint materials keep native units; conversion is same-row display from an approved `culvert_rule kind=conversion` row; purchase/stock is not takeoff (ROADMAP SC4, CUL-06) | ✓ VERIFIED | `test_cul06_joint_native_units_and_conversion`, `test_cul06_conversion_conflict_and_native_buckets`, `test_cul06_purchase_qty_is_not_takeoff` green. `_PURCHASE_ROLES` still refused at `propose_lines`. |
| 5 | Per-unit rounding from an approved table (Decimal strings, not earthwork 2-dp); M100 / móng giật cấp / foreign identity listed `observed_out_of_scope` with locator, not a computed 0 (ROADMAP SC5, CUL-07, CUL-08) | ✓ VERIFIED (coincidental-reliance) | `test_cul07_*` and `test_cul08_*` green. **Fixture-only on exclusions:** `_exclusions` keys by `identity`; `compute` looks up `excluded.get(scope_id)` (`takeoff.py:1524`). The CUL-08 test uses `identity == scope_id == "m100-mortar"`. |
| 6 | Each formula parameter is bound to a **token-valid** `culvert_operand` field, including the Phase 09/10 multi-field D-14 license (CUL-01, D-01, D-14) | ✓ VERIFIED | **CR-01 closed.** `resolve_operand` (`takeoff.py:249-277`) calls `culvert.operand_view(run_dir, eid)` with `field_ids` omitted (re-reads the stored licensed list, same recompute as `audit._current_hashes` at `audit.py:466-468`). Bound `fid` must be in `view["field_ids"]` **before** `token_valid`; the matching `culvert_operand` row must itself list `fid`. `rg field_ids=\[fid\]` in `takeoff.py` is empty. `test_cul01_multifield_grid_license` (commit `3489beb` RED → `9d83469` GREEN) licenses `cell-L`+`cell-W` on one grid token, binds only `cell-L` into `len_area`, asserts raw `"11.00"` (`Decimal("5.5")*Decimal("2.0")`), roles keys `{length, area}` never `cell-L`, `resolve_operand(cell-L)` state `ok` value `"5.5"`, `resolve_operand(cell-X)` state `operand_not_approved` naming `cell-X`, the license, and `D-14`. Inverse hole: `cell-X` is extract-confirmed (all three cells on the `culvert_extract` token) and absent from the licensed list — it never enters the formula. Compute has a single call site (`takeoff.py:1311`). Named test this pass: 1 passed. |
| 7 | Operands+formula confirmed but rounding pending → `preview_unrounded`, full-precision Decimal strings, `chua_chot`, no `culvert_takeoff` row (CUL-07, D-14) | ✓ VERIFIED | `test_cul07_preview_unrounded_when_rule_pending` green. |
| 8 | `discover_rounding` emits `{unit, step, basis, examples}` without selecting places/mode; caller `--rules` is an override (CUL-07, D-13) | ✓ VERIFIED | `test_cul07_rounding_survey_proposes_candidates` green. |
| 9 | Approving one `scope_id` writes `culvert_takeoff` for that group only; new gates classify under `culvert:rule:{kind}` / `culvert:takeoff:{scope_id}`, never `areas:confirm` (D-16) | ✓ VERIFIED | `test_pending_lists_rule_and_takeoff_gates`, `test_new_gates_classify_in_audit` green. `audit.py` still branches `culvert_rule` / `culvert_takeoff` before the areas fall-through. |
| 10 | CLI and MCP call the same `op_culvert_takeoff_*` / `op_culvert_rule_*` / `op_culvert_convention_units` and return the five-key envelope | ✓ VERIFIED | MCP tools wrap one op each with `driver="mcp"` on approve. `test_typed_tools_not_dispatcher` + `test_parity_culvert_takeoff` + `test_parity_culvert_takeoff_edit` → 3 passed. `INTEGRATE_TOOLS` includes the nine takeoff/rule/convention-units names. CLI flags in `src/kcs_cli/main.py` unchanged. 11-06 added no op/flag/tool. |
| 11 | Identical đốt collapse to one `group_count` line with `dot_ids`; geometry/scope difference splits (CUL-01, D-02) | ✓ VERIFIED | `test_cul01_dot_grouping_splits_on_geometry` green. |
| 12 | `sum_parts` parent is the only rollup into the material total (CUL-01, D-03) | ✓ VERIFIED (coincidental-reliance) | `test_cul01_parts_not_double_counted` green. **Incidental-ordering:** `compute` walks `lines.json` once (`takeoff.py:1523`) and `_compute_line` looks up `computed.get(p)` (`takeoff.py:1394`); parent-first payload is fail-closed `missing_operand` (11-REVIEW WR-01). |
| 13 | `discover_kgm` reads persisted xlsx JSON only; no diameter→kg/m table in `takeoff.py` (CUL-05, D-07) | ✓ VERIFIED | `def discover_kgm` still present; `op_culvert_rule_discover_kgm` / `--rule-discover-kgm` / MCP `culvert_rule_discover_kgm`. `test_cul05_discover_kgm_from_persisted_cells` green. |
| 14 | Purchase/stock/order roles cannot enter a takeoff line (CUL-06) | ✓ VERIFIED | `test_cul06_purchase_qty_is_not_takeoff` green. Caveat unchanged: `edit_lines` `set_role` (`takeoff.py:637-644`) does not re-apply `_PURCHASE_ROLES` (WR-02, warning). |
| 15 | `set_convention_units` rewrites from `CONVENTION_UNITS`, previews before/after, writes no ledger row, stale-dates the convention token (CUL-07, MAP-06) | ✓ VERIFIED | `def set_convention_units` at `culvert.py:2720`. `test_convention_units_rewrites_and_stales` green. |
| 16 | When sum-then-round differs from sum-of-rounded-lines, `results.json` shows `total_by_rule`, `total_of_displayed`, `difference`, `effective` (CUL-07, D-15) | ✓ VERIFIED | `_TOTAL_KEYS` / `_two_totals` still in `takeoff.py`. `test_cul07_two_totals_and_difference` green. |
| 17 | Editing an approved operand view, rule table, or line group stale-dates the dependent `culvert_takeoff` / `culvert_rule` token (MAP-06, D-12) | ✓ VERIFIED | `test_stale_token_invalidates_dependent_lines` green. |
| 18 | K95/K98 goldens are byte-identical; Phase 11 tests green (BASE-01 regression) | ✓ VERIFIED | `git diff --stat -- tests/golden/` empty. `uv run python -m pytest tests/test_culvert_takeoff.py -q` → 26 passed. Full suite this pass: `473 passed`. |

**Score:** 18/18 truths verified (0 present, behavior-unverified)

Backstop PLAN truths (`verification: backstop`) for CUL-01..08 have named tests that pass, including 11-06's CUL-01 grid-license backstop (`test_cul01_multifield_grid_license`). None abstained.

### Advisory (New Scope, Unevidenced)

New-scope findings from Step 7 with no deterministic evidence — reported, not blocking, do not revert a completed must-have.

None. Pre-existing 11-REVIEW warnings (WR-01 sum_parts order, WR-02 `edit_lines set_role` purchase roles, WR-05 exclusion identity, WR-06 `_UNIT_TOKENS`, WR-07 `_bind_mass` InvalidOperation) remain warnings, not blockers. They were not in the prior `gaps:` list. Only `takeoff.py` and `tests/test_culvert_takeoff.py` were git-modified since `verified: 2026-09-16T13:52:00Z`; those diffs are the CR-01 hash/membership alignment plus the named test.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `tests/test_culvert_takeoff.py` | Wave 0 named CUL-01..08 tests + `test_cul01_multifield_grid_license` | ✓ VERIFIED | 26 collected defs; 26 passed. No skip/xfail. New test licenses two grid cells, binds one, refuses the extract-confirmed unlicensed cell. |
| `src/kcs_core/takeoff.py` | TakeoffError, FORMULAS, propose/compute/rules/exclusions, stored-list `resolve_operand` | ✓ VERIFIED | Substantive. Closed `FORMULAS` (6 names). CR-01 fix is inside `resolve_operand` only: omit `field_ids`, membership, then `token_valid`. Not a stub. |
| `src/kcs_core/ops.py` | `op_culvert_takeoff_*`, `op_culvert_rule_*`, `op_culvert_convention_units` | ✓ VERIFIED | Unchanged this gap round; all ten ops still present. |
| `src/kcs_core/audit.py` | `culvert:rule:{kind}`, `culvert:takeoff:{scope_id}` | ✓ VERIFIED | Unchanged this gap round. `_current_hashes` still recomputes `operand_view(..., field_ids=list(stored["field_ids"] or []))`. |
| `src/kcs_core/culvert.py` | `set_convention_units`, `CONVENTION_UNITS`, `operand_view(field_ids=None)` stored list | ✓ VERIFIED | Unchanged this gap round. `operand_view` default re-reads stored `field_ids` (`culvert.py:2824-2831`). |
| `src/kcs_mcp/server.py` | typed takeoff/rule/convention-units tools | ✓ VERIFIED | Unchanged this gap round. Tools wrap one op; approve tools pass `driver="mcp"`. |
| `src/kcs_cli/main.py` | matching CLI flags | ✓ VERIFIED | Unchanged this gap round. `--takeoff-propose/compute/approve/edit/exclusions`, `--rule-propose/approve/discover-kgm`, `--convention-units`. |

**Artifacts:** 7/7 exist + substantive + wired. `gsd_run query verify.artifacts` on 11-01-PLAN.md and 11-06-PLAN.md: valid.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `src/kcs_core/takeoff.py` | `src/kcs_core/culvert.py` | `resolve_operand` → `load_evidence` / `extract_confirmed_fields` / `operand_view` / `token_valid` | ✓ WIRED | Prior pass: hashed `field_ids=[fid]`. Now: `operand_view(run_dir, eid)` stored list + `fid in view["field_ids"]` + row membership + `token_valid(row, view)`. `gsd_run query verify.key-links` on 11-06-PLAN.md: valid. Named test proves a two-cell token licenses one listed cell. |
| `src/kcs_core/takeoff.py` | `src/kcs_core/audit.py` | view hashed for `token_valid` is the stored-list recompute `_current_hashes` already uses | ✓ WIRED | Audit passes `stored["field_ids"]` explicitly; takeoff omits `field_ids` so `operand_view` re-reads that same list and sorts it. One hash, two readers. |
| `src/kcs_core/audit.py` | `src/kcs_core/ops.py` | `_decision_key` `culvert_rule`/`culvert_takeoff` match op gate names | ✓ WIRED | Unchanged. |
| `src/kcs_mcp/server.py` | `src/kcs_core/ops.py` | one typed tool per op; approve `driver=mcp` | ✓ WIRED | Unchanged. |
| `src/kcs_core/ops.py` | `src/kcs_core/takeoff.py` | `op_culvert_takeoff_edit` → `edit_lines` then `_proposal_triple` | ✓ WIRED | Unchanged. |
| `src/kcs_core/takeoff.py` | `src/kcs_core/takeoff.py` | `group_count` only multiplier; `note` never feeds FORMULAS | ✓ WIRED | FORMULAS lambdas do not read `note`. |
| `src/kcs_core/takeoff.py` | persisted xlsx JSON | `discover_kgm` / `discover_rounding` | ✓ WIRED | Unchanged. |
| `src/kcs_core/takeoff.py` | `rules/conversion.json` | unique `applies_to` match | ✓ WIRED | Unchanged. |
| `src/kcs_core/culvert.py` | `src/kcs_core/profile.py` | `set_convention_units` changes `summary_hash` | ✓ WIRED | Unchanged. |

**Wiring:** 9/9 connections hold. The operand-license hash contract is the closed gap.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `takeoff.compute` line `raw`/`displayed` | `resolve_operand` → FORMULAS → optional quantize | token_valid `culvert_operand` field `value` as `Decimal(str)` | Yes on one-field evidence **and** on multi-field grid license (`"11.00"` from `cell-L` × `cul-height`). Unlicensed extract-confirmed cell returns `operand_not_approved`, no value. | ✓ FLOWING |
| `results.json` totals | sum of `ok` native qty | computed lines, not a cached Excel SUM | Yes; excluded/non-ok statuses omitted | ✓ FLOWING |
| `results.json` kg | `length × kg_per_m` from approved `rules/kgm.json` | persisted xlsx discovery then approve | Yes when table approved; absent (not 0) when missing | ✓ FLOWING |
| `qty_converted` | native × approved conversion factor | `rules/conversion.json` `applies_to` | Yes when unique match; absent on miss/conflict | ✓ FLOWING |
| MCP/CLI envelopes | `op_*` return | same `kcs_core.ops` | Yes | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------- |
| CR-01 multi-field license (named) | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_takeoff.py::test_cul01_multifield_grid_license -q` | `1 passed` | ✓ PASS |
| All Phase 11 takeoff tests | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_takeoff.py -q` | `26 passed` | ✓ PASS |
| MCP tool set + propose/edit parity | `... pytest tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher tests/test_kcs_mcp.py::test_parity_culvert_takeoff tests/test_kcs_mcp.py::test_parity_culvert_takeoff_edit -q` | `3 passed` | ✓ PASS |
| Golden files unchanged | `git diff --stat -- tests/golden/` | empty | ✓ PASS |
| Full suite (once) | `PYTHONUTF8=1 uv run python -m pytest -q` | `473 passed` | ✓ PASS |
| No singleton rebuild left | `rg 'field_ids=\[fid\]' src/kcs_core/takeoff.py` | 0 matches | ✓ PASS |
| No builtin `round()` / AEA imports in takeoff | grep `takeoff.py` | no `round(`, no `GoldenProfile`/`compute_aea`/`ReconcileRow`/`openpyxl` (comment-only mention) | ✓ PASS |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | — | Phase 11 declares no `scripts/*/tests/probe-*.sh` | SKIP |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| CUL-01 | 11-01, 11-02, 11-06 | C30 named formula from confirmed dimensions; no Excel/AEA formula; D-14 grid license | ✓ SATISFIED | Formula registry, grouping, parts, both-ends, **and** `test_cul01_multifield_grid_license`. REQUIREMENTS.md `[x]` is not evidence; the named tests are. |
| CUL-02 | 11-02 | C25/C16 end-scoped; "cả 2 đầu" not a factor | ✓ SATISFIED | `test_cul02_*`. Shares `resolve_operand` (grid path now valid). |
| CUL-03 | 11-02 | C8 vs đá dăm separate m³ | ✓ SATISFIED | `test_cul03_materials_separate_by_identity` |
| CUL-04 | 11-03 | Steel length per mark/variant; no lap/waste | ✓ SATISFIED | `test_cul04_*` |
| CUL-05 | 11-03 | kg only from approved discovered table; else `missing_mass` | ✓ SATISFIED | `test_cul05_*` |
| CUL-06 | 11-04 | Joint native units + optional conversion; purchase refused | ✓ SATISFIED | `test_cul06_*` |
| CUL-07 | 11-01, 11-05 | Per-unit rounding, preview, two totals, convention units | ✓ SATISFIED | `test_cul07_*`, `test_convention_units_rewrites_and_stales` |
| CUL-08 | 11-02 | Exclusions `observed_out_of_scope`, not 0, not summed | ✓ SATISFIED | `test_cul08_*`. Warning: sidecar match is `scope_id` vs identity key (WR-05). |

**Coverage:** 8/8 requirements satisfied. No orphaned REQUIREMENTS.md IDs for Phase 11: CUL-01..08 are exactly the mapped set. MAP-06 / RUN-02 / BASE-01 appear in VALIDATION.md and PLAN 11-05 truths but are not Phase 11 ROADMAP requirement IDs (MAP-06 is Phase 09; RUN-02 is Phase 13; BASE-01 is Phase 08). They were still verified as PLAN must-haves (truths 10, 17, 18).

### Decision Coverage

All trackable CONTEXT.md decisions (D-01..D-16) are honored by shipped artifacts (`honored 16 / total 16`, `not_honored: []`). Non-blocking. D-01/D-14's intent (consume a token-valid operand field, role stays caller-supplied) is now hashed against the stored licensed list.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_culvert_takeoff.py` | CUL-01..08 | 26 | 0 | no | value / behavioral | OK |
| `tests/test_kcs_mcp.py` (`test_parity_culvert_takeoff`, `test_typed_tools_not_dispatcher`, `test_parity_culvert_takeoff_edit`) | RUN-02 | 3 | 0 | no | value (envelope equality) | OK |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0 — expected `"11.00"` is the independent Decimal product `5.5 * 2.0`, not captured SUT output. If membership were skipped, `cell-X` (`9.9`) would have produced a different number and the test would fail.
**Insufficient assertions:** 0 on the named CUL tests. Prior gap (no multi-field grid token test) is closed.
**Misleading fixture:** `_culvert_run` one-evidence-per-role remains for other tests (valid one-field production shape). `_grid_operand_license` writes the view through `culvert.operand_view(..., field_ids=licensed)` + `write_operand_view`, matching the Phase 09 approve path.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/takeoff.py` | 249-277 | stored-list `operand_view` + fid membership before `token_valid` | (closed) | Prior 🛑 CR-01 blocker. Carried-forward gap; named test now green. |
| `src/kcs_core/takeoff.py` | 1392-1399, 1523 | `sum_parts` single pass, children must already be in `computed` | ⚠️ Warning | Parent-first payload is `missing_operand` (WR-01). Fail-closed, not a silent 0. |
| `src/kcs_core/takeoff.py` | 637-644 vs 387-393 | `edit_lines` `set_role` does not refuse `_PURCHASE_ROLES` | ⚠️ Warning | WR-02: a refused commercial role can be attached after propose. Extra roles are ignored by FORMULAS lambdas (not multiplied) but are hashed into the takeoff token. |
| `src/kcs_core/takeoff.py` | 581-588, 1524 | exclusions keyed by `identity`, applied by `scope_id` | ⚠️ Warning | WR-05: identity `vữa M100` that is not a scope_id is listed and never applied. Binding-level `observed_out_of_scope` still works. |
| `src/kcs_core/culvert.py` | (unchanged this round) | `_UNIT_TOKENS` rebound | ⚠️ Warning | WR-06: not on a file modified this gap round. Convention writes go through `CONVENTION_UNITS`. |
| `src/kcs_core/takeoff.py` | (unchanged this round) | `_bind_mass` `_dec(None)` can raise `InvalidOperation` | ⚠️ Warning | WR-07: not converted to `TakeoffError`. |
| modified Phase 11 files | — | `TBD`/`FIXME`/`XXX` | none | No unreferenced debt markers in `takeoff.py` or `test_culvert_takeoff.py`. |

### Human Verification Required

None — all verifiable items checked programmatically. No `<human-check>` blocks in PLAN files. Judgment-tier prohibitions stay flagged in frontmatter (never a silent pass) with named-test enforcement cited; they do not open a UAT list. Live KM122 numbers remain `accuracy_not_demonstrated` (Phase 13).

### Gaps Summary

**No gaps found.** Phase goal achieved. Ready to proceed.

CR-01 is closed at the shared function every formula parameter goes through. A token-valid two-field grid license binds one listed cell; an extract-confirmed field off that list is `operand_not_approved` and never a computed number. Role stays the caller key (D-01). One-field field/XLSX evidence still works (25 pre-existing tests green). Goldens untouched.

Not deferred: nothing remaining that this phase owns. WR-01/WR-02/WR-05 stay warnings. CARRY-04 (KM122 culvert reference set is not engineer-approved) remains a milestone-level item for Phase 13, not a Phase 11 takeoff-kernel gap.

---

_Verified: 2026-09-17T01:25:51Z_
_Verifier: Claude (gsd-verifier)_
