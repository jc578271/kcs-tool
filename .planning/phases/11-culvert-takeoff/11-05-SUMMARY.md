---
phase: 11-culvert-takeoff
plan: 05
subsystem: culvert-takeoff core
tags:
  - decimal
  - culvert
  - takeoff
  - convention-units
  - rounding
  - two-totals
  - audit
  - cli
  - mcp
  - d-13
  - d-15
  - map-06

requires:
  - phase: 11-culvert-takeoff
    plan: 01
    provides: "FORMULAS/LINE_STATUS/RULE_KINDS, the rules/{kind}.json layout, the culvert_rule and culvert_takeoff gates, discover_rounding and the preview_unrounded branch"
  - phase: 11-culvert-takeoff
    plan: 02
    provides: "edit_lines, the exclusions sidecar and the group shape"
  - phase: 11-culvert-takeoff
    plan: 03
    provides: "_kgm_rows/_token_valid_rule and the qty_native/unit_native columns"
  - phase: 11-culvert-takeoff
    plan: 04
    provides: "native-unit totals buckets and the conversion display"
  - phase: 09-culvert-evidence
    provides: "load_convention/approve_conventions, operand_view, the culvert_convention gate and pdfimg path guards"
  - phase: 10-pdf-plan-ingest
    provides: "the five-key envelope, ops/CLI/MCP parity harness and the classify_decisions audit path"

provides:
  - "kcs_core.culvert.CONVENTION_UNITS (closed unit set) and set_convention_units (validated rewrite with a before/after preview, no ledger row)"
  - "op_culvert_convention_units plus CLI --convention-units/--units and the MCP culvert_convention_units tool"
  - "results.json D-15 pair: total_by_rule, total_of_displayed, difference, effective (per native unit) beside the untouched native buckets"
  - "missing_total_rule naming every unit with no approved (unit, step total) row"
  - "classify_decisions coverage proving a group edit stale-dates its culvert_takeoff row and a re-approve restores effective"

affects:
  - 12-bvtc-reconcile
  - 13-dossier

actuals:
  tokens: 7341
  tasks: 3
  commits: 3
plan_head_before: 32cd8084bfa6596432ad25ccf83e59ba719b6724

tech-stack:
  added: []
  patterns:
    - "A widening write path validates the whole list FIRST and writes nothing on any unknown name (the batch-edit shape applied to a unit table)"
    - "A rounding pair is reported per native unit: the two totals are never collapsed into one number and a missing total row is NAMED rather than borrowed"
    - "An audit key's staleness is proven against the artifact it hashes: the takeoff row follows the group, the rule row follows the table"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert.py
    - src/kcs_core/takeoff.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_takeoff.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "set_convention_units accepts a list of {column_id, unit} or ONE bare unit name, and a bare name refuses a multi-column table by naming its columns instead of stamping every column with one unit — the table has no way to know the engineer meant all of them"
  - "The D-15 pair rides INSIDE results['totals'] as four named keys, each keyed per native unit (m3 and m must never be added into one number); the native unit buckets are left exactly as 11-04 wrote them, so the pair is additive and Phase 12 prints keys it already knows"
  - "A unit with no approved (unit, step total) row gets NO rule total and is listed in missing_total_rule: borrowing another unit's row or quietly showing only the full-precision sum would hide exactly what D-15 forbids hiding"
  - "total_of_displayed is always computed (it needs no rule — it is the sum of the per-line displays), while total_by_rule and difference need the approved total row"
  - "difference keeps the exact Decimal result of the subtraction (66.00 - 66.000 shows '0.000'), never re-quantized to one of the two rows: re-rounding the difference would be a third rounding policy nobody approved"
  - "effective lives on the rounding table itself and defaults to total_by_rule; a third name is a named TakeoffError rather than a silent pick (T-11-04)"
  - "The prior-wave exact-dict totals assertions now filter the D-15 keys through a _buckets() helper: the native buckets stay pinned EXACTLY and a new key in the block fails the assertion instead of being absorbed as a unit"

patterns-established:
  - "One validated write path for a stored unit table: CONVENTION_UNITS is the closed vocabulary, every column_id is checked against the stored table, and any unknown value means nothing is written"
  - "A D-15 total pair is per native unit and its missing-row case is a named list, so 'no approved rule' and 'no quantity' can never look alike"

requirements-completed:
  - CUL-07

coverage:
  - id: D1
    description: "An engineer-widened convention unit is written from the closed CONVENTION_UNITS set with a before/after preview and no ledger row; an unknown unit or column_id refuses the whole call and leaves the file byte-identical; the rewrite makes the culvert_convention row and the operand gate stale until re-approve"
    requirement: CUL-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_convention_units_rewrites_and_stales"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf06_convention_required_before_operand_approve"
        status: pass
      - kind: manual_procedural
        ref: "uv run kcs culvert --run DIR --convention-units --region-id cul-length --units '[{\"column_id\":\"col-1\",\"unit\":\"m3\"}]' -> artefact path; --units 'sào' -> exit 1 naming the closed set"
        status: pass
    human_judgment: false
  - id: D2
    description: "Two lines in different units take their own (unit, step line) places row from the approved table, and results.json carries total_by_rule, total_of_displayed, difference and the named effective total per native unit, with native buckets unchanged and no compensating line"
    requirement: CUL-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul07_per_unit_rounding_rules"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul07_two_totals_and_difference"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul07_preview_unrounded_when_rule_pending"
        status: pass
    human_judgment: false
  - id: D3
    description: "CLI --convention-units and the MCP culvert_convention_units tool wrap the same op and are registered as typed tools; a group edit makes classify_decisions report the culvert_takeoff row stale and a re-approve restores effective; a rewritten rounding table stale-dates its own rule row"
    requirement: CUL-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_stale_token_invalidates_dependent_lines"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_parity_culvert_takeoff"
        status: pass
      - kind: e2e
        ref: "uv run pytest -q -> 472 passed; git diff --stat -- tests/golden/ -> empty"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-09-16
status: complete
---

# Phase 11 Plan 05: Convention units, per-unit rounding and the two D-15 totals Summary

**A culvert convention unit can now be widened only from a closed set (validated whole, previewed before/after, no approval recorded) and that rewrite demonstrably stale-dates the convention token and closes the operand gate; the takeoff reports the rule total beside the sum of displayed lines per native unit with their difference and the named effective key, and never borrows another unit's rounding row**

## Performance

- **Duration:** ~15 min
- **Started:** 2026-09-16T12:55:21Z
- **Completed:** 2026-09-16T13:09:46Z
- **Tasks:** 3
- **Files modified:** 7 (0 created, 7 modified)
- **Commits:** 3
- **Measured diff:** 463 insertions / 10 deletions over 7 files (`actuals.tokens` = 7341 = chars/4)

## Accomplishments

- **The unit vocabulary became a closed, validated write path.** `culvert.CONVENTION_UNITS` holds the units a source can print (`mm … m3, kg, tấn, lít, Tấm, Thanh, bộ`, plus the ASCII foldings the OCR/xlsx token helpers already use), and `set_convention_units` validates every `column_id` against the stored table and every unit against that set **before** writing anything. Any unknown name raises a `CulvertError` naming the candidates and the file stays byte-identical — proven in the test by reading the file back after three refused calls (D-13, T-11-04).
- **The rewrite is proven to stale-date its dependents, not assumed to.** The test shows the row that was `token_valid` over the pre-edit table no longer matches today's content, and then shows the *consequence*: `op_culvert_operand_approve` is refused with a named `convention` error until the engineer re-approves. That is Pitfall 4 closed by an observable gate rather than by a hash comparison alone (MAP-06, T-11-02).
- **Two totals, per native unit, with the missing case named.** `results.json` now carries `total_by_rule` (the approved `(unit, step total)` row applied to the full-precision sum), `total_of_displayed` (the sum of the per-line displays), `difference`, and `effective` — each of the value-bearing keys keyed by unit, so `m3` and `m` are never added into one number. A unit with no approved total row is listed in `missing_total_rule` instead of borrowing another unit's row, and the native buckets 11-04 pinned are untouched: no compensating line is appended to make the two agree (D-15, T-11-04).
- **Per-unit places are exercised on two units, not one.** `test_cul07_per_unit_rounding_rules` now runs an `m3` line and an `m` line against a table with different places for each, proving the `m3` row's 3 places never stand in for `m`'s 2, that both displays are Decimal **strings**, and that neither unit silently inherits the other's total row (D-13).
- **Staleness now has an audit-level witness per key.** `test_stale_token_invalidates_dependent_lines` walks `classify_decisions`: the takeoff row is `effective`, a `set_note` through `edit_lines` makes it `stale`, a re-approve restores `effective`, and rewriting `rules/rounding.json` makes the **rule** row `stale` while the takeoff row stays effective (the group holds operand refs, not the rule) — with compute falling back to `preview_unrounded` in the same run (MAP-06, D-12, D-15).
- **Adapters are thin and typed.** `kcs culvert --convention-units --region-id ID --units JSON` routes to `op_culvert_convention_units`, and the MCP `culvert_convention_units` tool wraps the same op with `driver="mcp"`; it joined `INTEGRATE_TOOLS` and deliberately not `PROPOSAL_APPROVE_NAMES` (an edit, not an approve). A live CLI run confirmed both the ok path (stored unit became `m3`) and the refusal path (`--units 'sào'` → exit 1 naming the closed set).
- **CUL-07 is closed with no golden movement.** The full suite is green (472 passed) and `tests/golden/` shows no diff — the K95/K98 earthwork goldens never see the culvert path.

## Task Commits

Each task was committed atomically. The two CUL-07 bodies were **forward-declared RED** in the tree by earlier plans and stayed red until this plan, so RED was *observed* (pytest failure output captured per task) rather than committed as its own step; `workflow.tdd_mode` is false, so there is no plan-level RED-commit gate (`type: execute`).

1. **Task 1 (tracer): End-to-end convention unit rewrite that stale-dates approvals** - `3745d32` (feat)
   - RED observed first: `AttributeError: module 'kcs_core.ops' has no attribute 'op_culvert_convention_units'`
2. **Task 2: Per-unit rounding and two totals** - `1325abc` (feat)
   - RED observed first: `assert {'total_by_rule', 'total_of_displayed', …} <= {'m3'}` (AssertionError)
3. **Task 3: Convention-units adapters, stale-token, golden regression** - `23cf442` (feat)

## Files Created/Modified

- `src/kcs_core/culvert.py` - `CONVENTION_UNITS`, `_unit_list`, `set_convention_units` (validated rewrite, before/after preview, `new`/`new_hash`/`artifact`); `approve_conventions` untouched
- `src/kcs_core/takeoff.py` - `_TOTAL_KEYS`, `_effective_total`, `_two_totals`, and the `compute` totals branch that merges the D-15 pair beside the native buckets
- `src/kcs_core/ops.py` - `op_culvert_convention_units` in the Phase-11 banner: resolve/verify, core call, `_proposal_triple` plus `new`/`preview` on `data`, no ledger row
- `src/kcs_cli/main.py` - `op_culvert_convention_units` import, the `--convention-units` action, the `--units` argument and the `_cmd_culvert` branch before the fallback
- `src/kcs_mcp/server.py` - `culvert_convention_units` tool placed immediately before `host_probe`
- `tests/test_culvert_takeoff.py` - the convention-units body, the two-lines/two-units rounding body, the two-totals arithmetic, the classify_decisions staleness walk, `_D15_KEYS`/`_buckets`
- `tests/test_kcs_mcp.py` - `culvert_convention_units` in `INTEGRATE_TOOLS` only

## Decisions Made

- A **bare unit name** is accepted for a single-column table and refuses a multi-column one by naming its columns. The alternative — stamping every column — would have guessed an engineer's intent the table cannot confirm.
- The D-15 pair is **per native unit** and lives inside `results["totals"]`, the key the contract names. Collapsing the pair into one number would repeat the unlike-units bug 11-04 fixed one plan earlier.
- `total_of_displayed` needs no rule and is always computed; `total_by_rule`/`difference` need the approved `(unit, step total)` row, and its absence is a **named list** (`missing_total_rule`), never a silent skip.
- `difference` is the exact Decimal difference (`66.00 - 66.000` → `"0.000"`), not re-quantized: re-rounding it would be a third rounding policy nobody approved.
- `effective` defaults to `total_by_rule` when the approved table names none, and a third name is a named error (the table is the engineer's decision surface, not the code's).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] The plan's task-3 wording asserted a false staleness contract; implemented the true one instead**

- **Found during:** Task 3 (adapters and stale-token)
- **Issue:** The plan's behavior bullet said that rewriting the operand view or `rules/kgm.json` or `rules/rounding.json` makes `classify_decisions` report the **culvert_takeoff** row stale. It does not, and it must not: `audit._current_hashes` keys `culvert:takeoff:{scope}` on `summary_hash(group)` from `lines.json`, while rule tables and operands carry their own keys (`culvert:rule:{kind}`, `culvert:operand:{id}`). Asserting the plan's version verbatim would have required inventing a takeoff-rule dependency that the hash design deliberately does not have.
- **Fix:** The test proves the true chain — a group rewrite via `edit_lines` stale-dates the takeoff row and a re-approve restores `effective`; a rewritten `rounding.json` stale-dates its **own** rule row (and makes compute fall back to `preview_unrounded`). The convention-edit → operand-gate staleness is proven in Task 1's test, where it actually happens.
- **Files modified:** `tests/test_culvert_takeoff.py`
- **Verification:** `tests/test_culvert_takeoff.py` green (25 tests), full suite 472 passed
- **Committed in:** `23cf442` (Task 3 commit)

**2. [Rule 3 - Blocking] Prior-wave exact-dict `totals` assertions had to admit the D-15 keys**

- **Found during:** Task 2 (two totals)
- **Issue:** Five assertions from 11-04/11-03 compared `results["totals"]` to an exact dict of native buckets. Adding the D-15 keys to that dict (which is what the 11-05 contract and `test_cul07_two_totals_and_difference` require) made them fail — not because a bucket changed, but because the block grew.
- **Fix:** A `_buckets()` helper filters the named D-15 keys and each assertion compares the buckets exactly as before; `test_cul07_two_totals_and_difference` additionally asserts the buckets are exactly `{"m3": "66.000"}`. The filter is fail-closed: any new key that is not in `_D15_KEYS` lands in `_buckets` and breaks the assertion loudly.
- **Files modified:** `tests/test_culvert_takeoff.py`
- **Verification:** `tests/test_culvert_takeoff.py` + `tests/test_culvert_evidence.py` (78 tests) green
- **Committed in:** `1325abc` (Task 2 commit)

**3. [Rule 3 - Blocking] The core returns `new`, not only `{preview, new_hash, artifact}`**

- **Found during:** Task 1 (tracer)
- **Issue:** The plan's interfaces listed `set_convention_units` returning `{preview, new_hash, artifact}`, but the forward-declared test reads `env["data"]["new"]["columns"][0]["unit"]` — the rewritten table must be reachable from the envelope.
- **Fix:** the core result adds `region_id` and `new` (the rewritten table), and the op lays `new`/`preview` beside the D-11 triple on `data`. The triple contract is intact; nothing was removed.
- **Files modified:** `src/kcs_core/culvert.py`, `src/kcs_core/ops.py`
- **Verification:** `test_convention_units_rewrites_and_stales` green
- **Committed in:** `3745d32` (Task 1 commit)

---

**Total deviations:** 3 auto-fixed (1 missing critical, 2 blocking)
**Impact on plan:** No scope creep. Deviation 1 replaces a contract the hash design cannot honour with the one it actually implements; 2 and 3 are additive shape changes forced by the forward-declared tests.

## Issues Encountered

- The `m`-unit line needed for the per-unit test cannot come from a caller-supplied `unit` key: `propose_lines` copies the unit off the `unit_volume` **operand** (D-11), so a group without that role falls back to the formula's own unit. The test therefore uses a `group_count` line whose `unit_volume` operand is a metre length (5.5 m × the approved count 3 → `16.50` at 2 places) rather than inventing a second unit path.
- `Decimal("66.00") - Decimal("66.000")` is `Decimal("0.000")`, not `Decimal("0.00")`: subtraction takes the finer exponent. Left as the true difference and asserted as such rather than quantized.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **Phase 11 is complete.** All five plans have landed; the two forward-declared CUL-07 bodies that earlier plans deliberately left red are green, and the full suite reports **472 passed / 0 failed** with `tests/golden/` untouched.
- **Phase 12 (BVTC↔takeoff reconciliation) inherits a stated contract:** `results["totals"][unit]` is the full-precision native sum, `total_by_rule[unit]["value"]` is that sum under the approved total row, `total_of_displayed[unit]["value"]` is the sum of the displayed lines, `difference[unit]` is their exact difference, `effective` names which of the two the engineer's table chose, and `missing_total_rule` lists the units where no total row exists. D-15 is explicit that this pair explains rounding — it is **not** a substitute for Phase 12's reconciliation.
- **Auditability:** every number still traces to an approved artifact (`culvert_rule`, `culvert_takeoff`, `culvert_convention`, `culvert_operand`), and each key's staleness is proven by `classify_decisions` rather than implied.
- **No blockers.** No new dependencies, no new surface at a trust boundary, no Excel/AutoCAD requirement added.

---
*Phase: 11-culvert-takeoff*
*Completed: 2026-09-16*

## Self-Check: PASSED

- Files: all 7 modified files present (`src/kcs_core/culvert.py`, `src/kcs_core/takeoff.py`, `src/kcs_core/ops.py`, `src/kcs_cli/main.py`, `src/kcs_mcp/server.py`, `tests/test_culvert_takeoff.py`, `tests/test_kcs_mcp.py`) plus this SUMMARY
- Commits: `3745d32`, `1325abc`, `23cf442` all present in `git log --oneline --all`
- Suite: `uv run pytest -q` → 472 passed, 0 failed (fresh run on the committed tree)
- Goldens: `git diff --stat -- tests/golden/` printed nothing

