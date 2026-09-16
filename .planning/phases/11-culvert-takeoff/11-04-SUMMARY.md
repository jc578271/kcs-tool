---
phase: 11-culvert-takeoff
plan: 04
subsystem: culvert-takeoff core
tags:
  - decimal
  - culvert
  - takeoff
  - joints
  - unit-conversion
  - purchase-refusal
  - d-09
  - d-10
  - d-11
  - d-12

requires:
  - phase: 11-culvert-takeoff
    plan: 01
    provides: "takeoff.FORMULAS/LINE_STATUS/RULE_KINDS with 'conversion' in RULE_KINDS, propose_rule/approve_rule kind=conversion, the rules/{kind}.json layout and the culvert_rule gate"
  - phase: 11-culvert-takeoff
    plan: 02
    provides: "the D-02 collapse key and _collapse_groups, the group shape (locator/status/rollup), edit_lines and the exclusions sidecar"
  - phase: 11-culvert-takeoff
    plan: 03
    provides: "steel_len's m unit and the _bind_mass unit guard, the _kgm_rows/_token_valid_rule pattern reused for conversion"
  - phase: 09-culvert-evidence
    provides: "operand/convention approval chain, evidence locators, pdfimg path guards"

provides:
  - "joint_type and quy_cach as line IDENTITY: they join the D-02 collapse key, so two quy cách of one diameter are two lines (CUL-06, D-09, D-10)"
  - "a caller-authored group_count row (unit_volume x count) is a first-class line: member_ids lists the joints and the unit is copied verbatim off the unit_volume operand (D-09, D-11)"
  - "qty_native / unit_native on every computed line, with totals bucketed on the NATIVE unit and summed from the native quantity (D-10, D-11)"
  - "_conversion_rows + _apply_conversion: an approved culvert_rule kind=conversion row whose from_unit matches and whose applies_to names the scope_id or the quy cách is shown as qty_converted/unit_converted/conversion_rule on the SAME row — never a second addend"
  - "conversion_conflict: no row, an applies_to that omits the line, two matching rows, or a matching row with no source basis all leave the native quantity standing and name the reason"
  - "_PURCHASE_ROLES refusal in propose_lines: purchase_qty / stock_qty / order_qty raise TakeoffError (CUL-06, T-11-06)"

affects:
  - 11-05
  - 12

actuals:
  tokens: 7700
  tasks: 3
  commits: 6

plan_head_before: ad18a83e252727838321e2501ca5b0075cf6f456

tech-stack:
  added: []
  patterns:
    - "A conversion is a second DISPLAY of the same row: the bucket is the native unit and the addend is the native quantity, so a converted figure has no path into a total"
    - "An approved factor with no source locator is not applied — a row the engineer cannot check against its source is not a rule"
    - "Identity in the collapse key, not split logic: adding joint_type and quy cach to the D-02 key made the quy cách split fall out with no new code"

key-files:
  created: []
  modified:
    - src/kcs_core/takeoff.py
    - tests/test_culvert_takeoff.py

key-decisions:
  - "joint_type and quy_cach were added to _collapse_key rather than to a split rule: the key is the identity, so a different makeup or quy cách splits and a shared one still refuses as a duplicate — one decision point, not two"
  - "A caller-authored group_count group (unit_volume x count) needed no new formula: group_count already multiplies those two roles, so the joint line is the existing named formula with the count bound to an APPROVED operand instead of dot_ids"
  - "The line unit comes off the unit_volume operand ref and is persisted on the group, so a joint line reports its source unit verbatim ('m', 'kg', 'tấm') instead of _FORMULA_UNITS' m3 — the collapsed đốt path is untouched because it carries no unit_volume ref"
  - "Totals key on unit_native and sum the native quantity, which makes D-10's 'unlike units are never added' structural rather than a coincidence of line['unit']"
  - "A conversion row with a matching from_unit/applies_to but no basis is not applied and names the missing source: refusing a factor no one can check is the D-11/T-11-01 contract, and silently ignoring it would be the quiet failure the project forbids"
  - "The purchase refusal message deliberately avoids the source workbook's own rounding token: test_cul04_no_lap_or_waste_inference pins that the takeoff core contains neither the function nor its name, and rewording beat weakening 11-03's pinned contract"

patterns-established:
  - "A procurement quantity is a DIFFERENT quantity: it is refused at propose time, so a commercial bar count can never reach a line at all"
  - "Conversion reuse scope is stated by the row (scope_id or quy cách), checked per line, and any ambiguity is surfaced on the row rather than resolved by the tool"

requirements-completed:
  - CUL-06

coverage:
  - id: D1
    description: "One joint type is one catalog entry x the APPROVED joint count in the source unit, with the joints listed by member_ids; a second joint type is a second line; the count is the approved operand and its locator is that operand, never n_đốt-1 and never the type name"
    requirement: CUL-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul06_joint_native_units_and_conversion"
        status: pass
    human_judgment: false
  - id: D2
    description: "One diameter with two quy cách stays two lines; totals bucket per native unit; an unapproved table, an applies_to that omits the line, two matching rows and a matching row with no source basis all leave the native quantity standing with the reason named"
    requirement: CUL-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul06_conversion_conflict_and_native_buckets"
        status: pass
    human_judgment: false
  - id: D3
    description: "A purchase_qty / stock_qty / order_qty role refuses the whole proposal, a formula outside FORMULAS is refused the same way, nothing is written on refusal, and the joint line keeps the native group_count quantity"
    requirement: CUL-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul06_purchase_qty_is_not_takeoff"
        status: pass
    human_judgment: false

duration: 26min
completed: 2026-09-16
status: complete
---

# Phase 11 Plan 04: Joint native units and the approved conversion table Summary

**A joint line is one catalog entry × the approved joint count in the unit the source used, with member ids listed and the count provably not derived from the đốt count; a conversion appears beside the native quantity only from an approved run-scoped row that names the line and carries its own source — otherwise the native quantity stands and the reason is named**

## Performance

- **Duration:** ~26 min
- **Started:** 2026-09-16T12:21:07Z
- **Completed:** 2026-09-16T12:47:00Z
- **Tasks:** 3 (each TDD: RED test commit then GREEN implementation commit)
- **Files modified:** 2 (0 created, 2 modified)
- **Commits:** 6

## Accomplishments

- **joint_type and quy cách became identity, not split code.** `_collapse_key` now carries `joint_type` and `quy_cach` beside material/component/end/mark/diameter/formula/role-source, so one diameter with two cutting lengths (`D42x6.0` / `D42x3.2`) is provably two lines and a different makeup splits — with no second decision point about "same line or not" (CUL-06, D-09, D-10).
- **A caller-authored `group_count` row is a first-class line.** `propose_lines` persists `joint_type`, `quy_cach`, `member_ids` and the unit copied verbatim off the `unit_volume` operand; `group_count(unit_volume, count)` was already the named formula, so the joint line reuses it with the count bound to an **APPROVED operand** rather than to `dot_ids`. The test proves the count is that operand (`value == "6"`, `evidence_id == "cul-count"`) and that it is not `n_đốt-1` (3 đốt → 2 would be the inferred value) (CUL-06, D-09, T-11-05).
- **Native quantities and native buckets.** Every computed line now carries `qty_native`/`unit_native`, and `totals` keys on `unit_native` and sums `qty_native`, so unlike units (`m3`, `m`, `kg`) stay separate lists and a converted figure has no path into a total at all (CUL-06, D-10, D-11).
- **The conversion is a second display on the same row.** `_conversion_rows` reads `rules/conversion.json` only through a `token_valid` `culvert_rule` row, and `_apply_conversion` requires `from_unit == line unit` **and** `applies_to` naming the line's `scope_id` or `quy_cách`. The tracer shows `qty_native == "7.2"` surviving beside `qty_converted == "7200.0"` with `conversion_rule.factor == "1000"` and `conversion_rule.locator.address == "K6"` (CUL-06, D-11, D-12).
- **Ambiguity is surfaced, never resolved by the tool.** No approval, an `applies_to` that omits the line, two matching rows, and a matching row with **no source basis** all leave the native quantity standing; the last three name the reason on `conversion_conflict`. The no-source case is genuinely new: before this plan a factor with a `null` locator was applied silently (D-11, D-12, T-11-01).
- **A procurement quantity cannot enter a takeoff line.** `propose_lines` refuses `purchase_qty`, `stock_qty` and `order_qty` with a `TakeoffError` naming the roles, and writes nothing. A formula outside `FORMULAS` is refused the same way, and the joint line still reports the native `group_count` quantity (CUL-06, D-10, T-11-06, Pitfall 7).

## Task Commits

Each task was committed atomically, RED before GREEN:

1. **Task 1 RED: pin joint native units and the same-row conversion contract** - `ec8084f` (test)
2. **Task 1 GREEN: joint group_count in native units with a same-row conversion** - `c48e295` (feat)
3. **Task 2 RED: pin quy cach split, native buckets and conversion conflicts** - `a13094a` (test)
4. **Task 2 GREEN: native-unit totals and a conversion factor that must have a source** - `9859f9a` (feat)
5. **Task 3 RED: pin purchase and stock quantities out of the takeoff** - `0aabfb7` (test)
6. **Task 3 GREEN: refuse a procurement or order role in propose_lines** - `93bbc6e` (feat)

**Plan metadata:** (this commit) (docs: complete plan)

_Note: every task carried `tdd="true"`, so each has a RED test commit and a GREEN implementation commit (Phase 09/10 Wave 0 convention). `workflow.tdd_mode` is false, so the plan-level RED gate was not enforced; the per-task procedure was still followed._

## TDD Gate Compliance

| Task | RED | GREEN | REFACTOR | RED evidence |
|------|-----|-------|----------|--------------|
| 1 | `ec8084f` | `c48e295` | — | `KeyError: 'joint_type'` on the group — the planned identity contract, not a load error |
| 2 | `a13094a` | `9859f9a` | — | `assert 'qty_converted' not in {...}` — the no-source row was applied when it must not be |
| 3 | `0aabfb7` | `93bbc6e` | — | `assert env["status"] == "error"` — a `purchase_qty` role proposed successfully |

Task 2's RED was **unexpectedly green on its first two assertions** (the quy cách split, the native buckets, the unapproved-table branch and the multi-match branch all already held after `c48e295`). Per the TDD fail-fast rule this was investigated rather than waved through — see deviation 3.

## Files Created/Modified

- `src/kcs_core/takeoff.py` (modified, +174/-31) - `_PURCHASE_ROLES`; `joint_type`/`quy_cach`/`member_ids`/`unit` on the proposed group and on `_state_line` and the computed line; the two new keys in `_collapse_key`; `_group_unit`; `_conversion_rows`; `_apply_conversion`; `qty_native`/`unit_native` and the conversion call in `_compute_line`; the purchase refusal in `propose_lines`; totals keyed on `unit_native`
- `tests/test_culvert_takeoff.py` (modified, +312/-13) - `_JOINT_VALUES`, `_JOINT_MEMBERS`, `_joint_binding`, `_conversion_row`, `_JOINT_CONVERSION`, `_rounding_rows`, and the three CUL-06 bodies rewritten from stubs into real contracts

**Not touched, as the plan required:** `src/kcs_core/ops.py`, `src/kcs_cli/main.py`, `src/kcs_mcp/server.py`, `tests/golden/` — the conversion table reuses 11-01's existing `op_culvert_rule_propose` / `op_culvert_rule_approve` with `kind="conversion"`, so no new MCP tool, CLI flag or gate name was added. `git diff --stat -- tests/golden/` is empty.

## Decisions Made

- **Identity in the key, not in a split rule.** `joint_type` and `quy_cach` join `_collapse_key`. Adding split logic would have been a second way to decide "same line or not"; with the key carrying them, the quy cách split and the "a shared display name alone never merges" rule come from one place.
- **No new formula for joints.** `group_count` already multiplies `unit_volume × count`; the joint case differs only in that `count` is an approved operand instead of the collapsed `dot_ids` length. A new `joint_count` formula would have been a second count multiplier (T-11-01).
- **The unit rides the operand ref.** `_group_unit` prefers the persisted group unit (copied off the `unit_volume` ref's `unit`) and falls back to `_FORMULA_UNITS`. The collapsed đốt path is unaffected because it carries no `unit_volume` ref, which is why `test_cul01_parts_not_double_counted` still sees `m3`.
- **Totals are structurally native.** Keying on `unit_native` and summing `qty_native` means the D-10 "unlike units are never added together" property holds by construction rather than by both fields happening to agree.
- **Refusing an unverifiable factor.** A matching conversion row with no `basis` is not applied and names the missing source. T-11-01 is about a factor nobody approved; a factor nobody can *check* is the same failure mode one step earlier, and applying it silently was the pre-existing behaviour.
- **The refusal message is worded around the token.** `test_cul04_no_lap_or_waste_inference` pins that `takeoff.py` contains neither the source workbook's rounding function nor its name. The plan only asks the refusal to name the *roles*, so the message says "a count of commercial bars or pipes" — rewording a comment beat weakening an existing pinned contract.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The Task 2 fixture replaced the C30 operands instead of adding to them**
- **Found during:** Task 2 (RED) — `assert results["totals"] == {"m3": "66.000", "m": "25.2", "kg": "15.0"}` failed with `{'m': '25.2', 'kg': '15.0'}`
- **Issue:** `_culvert_run(tmp_path, dict(_JOINT_VALUES))` built the run from the joint operands only, so the C30 line's `cul-length`/`cul-width`/`cul-height`/`cul-member_count` evidence did not exist. The C30 line was `missing_operand` and never reached a bucket, which looked like a missing `m3` total rather than a fixture bug.
- **Fix:** the run is built from `{**_CULVERT_OPERANDS, **_JOINT_VALUES}`.
- **Files modified:** `tests/test_culvert_takeoff.py`
- **Verification:** `test_cul06_conversion_conflict_and_native_buckets` asserts all three buckets; full suite back to 470 passed
- **Committed in:** `a13094a` (Task 2 RED commit)

**2. [Rule 1 - Bug] The refusal message's literal rounding token broke CUL-04's pinned source contract**
- **Found during:** Task 3 GREEN — the full suite reported 469 passed / **3** failed instead of 470 / 2
- **Issue:** the first draft of the purchase refusal said "a ROUNDUP bar or pipe count does not replace the geometric quantity". `test_cul04_no_lap_or_waste_inference` (11-03) asserts the module source, docstring stripped, contains no `roundup`: the takeoff core must contain neither the function nor its name. A refusal message naming it is not arithmetic, but the pinned contract is deliberately blunt and is not this plan's to weaken.
- **Fix:** the comment and the message were reworded to name the *quantity* ("a count of commercial bars or pipes") without the token. The plan only requires the refusal to name the **roles**, which it does.
- **Files modified:** `src/kcs_core/takeoff.py`
- **Verification:** full suite 470 passed / 2 failed (the two 11-05 forward declarations); `test_cul04_no_lap_or_waste_inference` green
- **Committed in:** `93bbc6e` (Task 3 GREEN commit)

**3. [Rule 3 - Blocking] Task 2's RED was unexpectedly green: its branches shipped in Task 1**
- **Found during:** Task 2 (RED) — the rewritten body passed its quy cách split, native-bucket, unapproved-table and multi-match assertions before any Task 2 implementation existed
- **Issue:** Task 1's `<action>` scoped the multi-match conflict and the "no approval" branch to Task 2 ("Missing-approve, multi-match conflict, and unit_native total buckets wait for Task 2"), but the minimal honest implementation of `_apply_conversion` — pick the matching rows, convert only when there is exactly one — covered them. The TDD fail-fast rule treats an unexpected GREEN as a stop-and-investigate signal, so the branches were probed rather than assumed.
- **Fix:** the investigation found a genuine remaining hole in the same branch chain — a matching row **with no `basis`/`locator`** was applied with `conversion_rule.locator == None`, i.e. a factor the engineer cannot check against any source. That became Task 2's GREEN, together with the plan's explicit "totals bucket by unit_native / sum the native quantity". Teeth were proven by mutation: neutering the multi-match branch and the missing-basis guard makes the node fail (`assert 'qty_converted' not in {...}`), and restoring them makes it pass.
- **Files modified:** `src/kcs_core/takeoff.py`
- **Verification:** `uv run pytest tests/test_culvert_takeoff.py -q` → 23 passed; mutation run → 1 failed on the target assertion; file restored from HEAD and re-run → 1 passed
- **Committed in:** `9859f9a` (Task 2 GREEN commit)

---

**Total deviations:** 3 auto-fixed (2 Rule 1, 1 Rule 3)
**Impact on plan:** No scope creep, no architectural change, no new package, no file beyond `files_modified`. Deviation 3 is the notable one: it is a plan-staging miss (Task 1's tracer delivered Task 2's two branches), resolved by finding the branch that was actually missing rather than by manufacturing a diff. The three `must_haves` backstop probes were authored as specified — CUL-06 as `group_count` native + optional same-row conversion.

## Authentication Gates

None - no authentication was required by this plan.

## Issues Encountered

- **`totals` carries the raw Decimal sum, not the displayed one.** The first draft of the tracer expected `{"m": "7.200", "kg": "15.00"}`; the actual values are `{"m": "7.2", "kg": "15.0"}` — `Decimal("1.2") * Decimal("6")` keeps the operands' scale. Following 11-02's and 11-03's discipline, the expectation was corrected to the exact string the arithmetic produces rather than rounded to look tidy. D-15's `total_by_rule` vs `total_of_displayed` split is 11-05's, and `totals` today is the full-precision raw sum by design.
- **`pytest` output is condensed by the `rtk` proxy**, so a full-suite pass count is only visible from the summary line; the failing test *names* were read from the tee log at `~/AppData/Local/rtk/tee/`. Deviation 2 was caught this way and would have been missed by a takeoff-file-only run.
- `ruff check` reports 18 pre-existing findings across 8 files. Verified pre-existing and left untouched per the scope boundary; `src/kcs_core/takeoff.py` and `tests/test_culvert_takeoff.py` are clean. `ruff format --check` would reformat pre-existing code, so the repo is not format-enforced (same finding as 11-01, 11-02 and 11-03).

## Known Stubs

Two Wave 0 test bodies remain intentionally RED and are owned by plan 11-05 — they are forward declarations, not stubs in shipped code, and no production path is wired to fake data:

| Test | Owning plan |
|------|-------------|
| `test_cul07_two_totals_and_difference` | 11-05 |
| `test_convention_units_rewrites_and_stales` | 11-05 |

Both fail for the documented reason (`totals` carries only the unit buckets; `op_culvert_convention_units` does not exist yet), and both are asserted RED before their implementation exists — the existing phase convention. They are not appended to `.planning/WINDOWS.md` because they are another plan's deliverables inside the same phase, matching how 11-01/11-02/11-03 recorded the same bodies.

No placeholder text, hardcoded empty UI values or mock-data components were introduced: `rules/conversion.json`, `qty_native`/`unit_native`, `member_ids` and `conversion_conflict` are all written by real code from real persisted state, and no factor, stock length or joint count is a module constant.

## Threat Flags

None - every file touched stays inside the plan's `<threat_model>` surface. T-11-05 (joint count tampering) is mitigated by binding the count to an approved operand whose locator is that operand, asserted against `n_đốt-1` and against the type name. T-11-01 (conversion factor) is mitigated by the closed token-valid table, the unique `applies_to` match and the new missing-source refusal — no factor is a module constant. T-11-06 (purchase quantity) is mitigated by the `_PURCHASE_ROLES` refusal at propose time. T-11-07 holds: `git diff --stat -- tests/golden/` is empty. T-11-SC was `accept` (no new pip packages) and no package was added.

## User Setup Required

None - no external service configuration required. No new CLI flag or MCP tool was added, so nothing new has to be reachable from the host.

## Next Phase Readiness

- 11-05 inherits a `results.json` shape that now carries `qty_native`/`unit_native` per line and possibly `qty_converted`/`unit_converted`/`conversion_rule`/`conversion_conflict`. Its two totals keys (`total_by_rule`, `total_of_displayed`, `difference`, `effective`) sit on the **volume** sum: `totals` is bucketed by native unit and a converted display is deliberately outside it, which is the same "one displayed unit never creates a second amount" rule 11-03 applied to kg and tấn.
- Phase 12 owns how a `conversion_conflict` is presented and resolved, and how the reuse scope (`applies_to` naming a `scope_id` or a `quy_cách`) is reviewed. This plan only guarantees that neither case silently applies a factor.
- The `member_ids` / `joint_type` / `quy_cách` identity on the group is stable for Phase 12's material rollup: a material line can be traced back to the joint types that use it, which D-10 requires.
- No blockers. `.claude/CLAUDE.md` constraints held: Decimal only (no builtin `round()`, no float equality), no new packages, no source workbook opened, no `templates/` file read as an answer, `ops.py`/CLI/MCP untouched so there is still exactly one calculation core.

---

## Self-Check: PASSED

- `src/kcs_core/takeoff.py` FOUND (`_group_unit`, `_conversion_rows`, `_apply_conversion`, `_PURCHASE_ROLES`, `joint_type`/`quy_cach` in `_collapse_key`)
- `tests/test_culvert_takeoff.py` FOUND (`_joint_binding`, `_conversion_row`, `_rounding_rows`, the three CUL-06 bodies)
- `ec8084f` FOUND, `c48e295` FOUND, `a13094a` FOUND, `9859f9a` FOUND, `0aabfb7` FOUND, `93bbc6e` FOUND
- Measured plan commits: 6 (`git rev-list --count ad18a83e252727838321e2501ca5b0075cf6f456..HEAD`)
- Full suite: 470 passed, 2 failed (both forward-declared for 11-05)
- All three CUL-06 named tests pass
- `git diff --stat -- tests/golden/` empty
- `ruff check src/kcs_core/takeoff.py tests/test_culvert_takeoff.py` clean

---
*Phase: 11-culvert-takeoff*
*Completed: 2026-09-16*
