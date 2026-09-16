---
phase: 11-culvert-takeoff
plan: 02
subsystem: culvert-takeoff core
tags:
  - decimal
  - culvert
  - takeoff
  - dot-grouping
  - exclusions
  - batch-edit
  - cli
  - mcp

requires:
  - phase: 11-culvert-takeoff
    plan: 01
    provides: "takeoff.FORMULAS/LINE_STATUS/propose_lines/compute, the lines.json + results.json artifact layout, the culvert_takeoff and culvert_rule gates, five CLI verbs and five MCP tools"
  - phase: 09-culvert-evidence
    provides: "operand/convention approval chain, conflict_group state, pdfimg path guards"

provides:
  - "propose_lines D-02 collapse: identical đốt rows become one group_count line with every mã in dot_ids, collapsed_from and the member formula"
  - "rollup=part marking for lines named in another group's parts array; compute sums only the parent (D-03)"
  - "sum_parts unit inheritance from its parts (and a mixed-unit refusal)"
  - "edit_lines D-15 batch edit (set_role/set_formula/set_note/set_dot_ids/drop) with a validate-first rewrite"
  - "propose_exclusions + exclusions.json (identity/status/locator/note) and the compute omission rule (CUL-08)"
  - "C25 headwall and C16 gia cố end scoping: end thuong|ha plus the token inside scope_id (D-04)"
  - "op_culvert_takeoff_edit / op_culvert_takeoff_exclusions on CLI (--takeoff-edit, --takeoff-exclusions) and MCP"

affects:
  - 11-03
  - 11-04
  - 11-05
  - 12

actuals:
  tokens: 15478
  tasks: 3
  commits: 6

plan_head_before: b4e79231a947fbaa9d55610e36707ab29859aa91

tech-stack:
  added: []
  patterns:
    - "A rollup is one line with a mã list: the count is the collapsed cardinality, never a re-multiplied đốt number"
    - "A state line (observed_out_of_scope / adjustment_note) renders identity, locator and reason and never a raw, a displayed value or a 0"
    - "Validate-first batch edits: an invalid patch refuses the whole list so the artifact the engineer approves is never half-rewritten"

key-files:
  created: []
  modified:
    - src/kcs_core/takeoff.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_takeoff.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "The D-02 collapse key is the operand SOURCE of every role (evidence_id/field_id/unit), not a re-resolved number: two rows reading the same source with a different value are one đốt, two rows reading different sources never merge"
  - "A row whose formula already carries a count role (rect_lwh_n/member_count, tri_lwh_n/corner_count) or that names no đốt mã refuses the whole proposal instead of collapsing — group_count stays the only count multiplier"
  - "The collapsed survivor keeps the first row's scope_id, so an existing parts reference still resolves and the per-đốt identity stays readable in dot_ids + collapsed_from"
  - "Exclusion identity is the line scope_id (or a free identity for an item that never became a line) and only {identity, status, locator, note} is persisted, so no exclusion can ever be read as a quantity"
  - "A caller may set status observed_out_of_scope or adjustment_note on a binding but never 'ok': a status is a state, never a computed quantity"
  - "A part row keeps status ok and a real raw value — it is excluded from the TOTAL by rollup=part, not by being blanked, so its own arithmetic stays inspectable"

patterns-established:
  - "Grouping identity is content, not naming: the display name (scope_id, note) never merges two rows and never splits them either"
  - "Every listed identity carries its source locator; an out-of-scope item without one is refused"

requirements-completed:
  - CUL-01
  - CUL-02
  - CUL-03
  - CUL-08

coverage:
  - id: D1
    description: "Identical đốt collapse to one group_count line (one member volume × the counted mã) with every mã in dot_ids and collapsed_from; a differing operand source splits, a shared display name alone never merges, and a second implicit count is refused"
    requirement: CUL-01
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_dot_grouping_splits_on_geometry"
        status: pass
    human_judgment: false
  - id: D2
    description: "A sum_parts parent is the only rollup into the material total: the parts stay inspectable but are never added a second time (66.000, never 132.000)"
    requirement: CUL-01
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_parts_not_double_counted"
        status: pass
    human_judgment: false
  - id: D3
    description: "edit_lines validates every patch before writing, rewrites lines.json with a before/after preview, re-hashes the edited group and appends no ledger row"
    requirement: CUL-01
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_edit_lines_validates_then_rewrites"
        status: pass
    human_judgment: false
  - id: D4
    description: "C25 đầu cống and C16 gia cố are two end-scoped items: end thuong|ha plus the token inside scope_id; a note (even one reading 'cả 2 đầu (x2)') is storage and never a factor"
    requirement: CUL-02
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul02_both_ends_note_is_not_a_factor"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul02_one_end_missing_stays_pending"
        status: pass
    human_judgment: false
  - id: D5
    description: "C16 gia cố / C8 lót / đá dăm đệm sharing the lining evidence bucket stay three material lines with their own m³ formula; the bucket is never the material identity"
    requirement: CUL-03
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul03_materials_separate_by_identity"
        status: pass
    human_judgment: false
  - id: D6
    description: "M100 / móng giật cấp / a foreign identity are listed on exclusions.json as observed_out_of_scope with a locator, omitted from every total and never stored as a 0; a workbook adjustment literal stays adjustment_note with its locator"
    requirement: CUL-08
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul08_exclusions_are_not_zero_and_not_summed"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul08_adjustment_note_not_geometry"
        status: pass
    human_judgment: false
  - id: D7
    description: "The edit and exclusion ops are reachable from both drivers over the same core: byte-equal artifacts and normalized envelopes, exact MCP tool set, no approval row from either"
    requirement: CUL-08
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_culvert_takeoff_edit"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_culvert_takeoff"
        status: pass
    human_judgment: false

duration: 18min
completed: 2026-09-16
status: complete
---

# Phase 11 Plan 02: Đốt grouping, end-scoped items and sourced exclusions Summary

**Đốt-identical rows collapse into one group_count line whose mã list is the only count, C25/C16 are two end items with a note that is never a factor, C8 and đá dăm keep their own m³ identity, and out-of-scope identities land on a locator-bearing exclusions sidecar that no total can read**

## Performance

- **Duration:** ~18 min
- **Started:** 2026-09-16T11:22:00Z
- **Completed:** 2026-09-16T11:40:35Z
- **Tasks:** 3 (each TDD: RED test commit then GREEN implementation commit)
- **Files modified:** 6 (0 created, 6 modified)
- **Commits:** 6

## Accomplishments

- `propose_lines` now collapses rows that share the D-02 đốt identity into **one** `group_count` line: the survivor keeps the first `scope_id`, every counted mã in `dot_ids`, the absorbed row ids in `collapsed_from` and the member formula in `member_formula`. The identity is the operand **source** of every role (material, component, end, named formula, evidence/field/unit per role) — a shared display name alone neither merges nor splits, and a different height source splits (CUL-01, D-02).
- A second implicit count is **refused**, not silently produced: a pair whose formula already carries a count role (`rect_lwh_n`/`member_count`, `tri_lwh_n`/`corner_count`) or that names no đốt mã refuses the whole proposal, so `group_count` stays the only count multiplier (T-11-01).
- Parts are no longer double counted: a `scope_id` listed in another group's `parts` is marked `rollup: part`, `compute` adds only the parent into the material total, and the part keeps its own `raw` so its arithmetic stays inspectable. `sum_parts` now inherits its unit from its parts (it could never reach a total before) and refuses mixed-unit parts rather than adding unlike units (CUL-01, D-03).
- C25 đầu cống and C16 gia cố must name `end: thuong|ha` **and** carry that token in the `scope_id`; a note — including one reading "cả 2 đầu (x2)" — is stored with its locator and never changes a quantity. With the rounding table approved, the complete end totals `66.000`, never `132.000`, and the pending end stays `missing_operand` with no 0 (CUL-02, D-04, T-11-05, T-11-06).
- C16 gia cố, C8 lót and đá dăm đệm sharing the `lining` evidence bucket remain three m³ lines; `takeoff.py` still imports no `SCOPE_COMPONENTS` (CUL-03).
- `propose_exclusions` writes `run/culvert/takeoff/exclusions.json` with exactly `{identity, status, locator, note}` per item: a status outside the closed pair, an empty identity or a listing with no source refuses the whole list, and `compute` emits each listed identity as its state with the exclusion locator while omitting it from every total (CUL-08, T-11-06).
- `edit_lines` and the two new ops are reachable from both drivers: `--takeoff-edit` / `--takeoff-exclusions` on the CLI, `culvert_takeoff_edit` / `culvert_takeoff_exclusions` on MCP, exact `INTEGRATE_TOOLS`, and a parity test proving byte-equal artifacts and normalized envelopes with no approval row from either driver.

## Task Commits

Each task was committed atomically, RED before GREEN:

1. **Task 1 RED: pin CUL-01 grouping, rollup and edit_lines contracts** - `1a9e56c` (test)
2. **Task 1 GREEN: đốt group collapse, part rollup and line edits** - `a1316e6` (feat)
3. **Task 2 RED: pin CUL-02 end scoping, CUL-03 material identity, CUL-08 exclusions** - `c14537f` (test)
4. **Task 2 GREEN: end-scoped items and sourced exclusions** - `3910c70` (feat)
5. **Task 3 RED: pin the takeoff edit and exclusion tool parity** - `21fe940` (test)
6. **Task 3 GREEN: edit and exclusion ops on CLI and MCP** - `6b0d9d8` (feat)

**Plan metadata:** (this commit) (docs: complete plan)

_Note: every task carried tdd="true", so each has a RED test commit and a GREEN implementation commit (Phase 09/10 Wave 0 convention)._

## Files Created/Modified

- `src/kcs_core/takeoff.py` (modified, +466/-26) - `exclusions_path`, `_collapse_key`, `_collapse_blocker`, `_collapse_groups`, `propose_exclusions`, `_exclusions`, `edit_lines`, `_resolve_roles`, `_state_line`; `propose_lines` group shape (locator, status, rollup, member_formula, collapsed_from) and end-token validation; `compute` threads units and reads the exclusion list
- `src/kcs_core/ops.py` (modified) - `op_culvert_takeoff_edit` and `op_culvert_takeoff_exclusions` in the Phase-11 banner, both `resolve_run` + `verify_sources` + `_proposal_triple` + five-key envelope, propose-only
- `src/kcs_cli/main.py` (modified) - `--takeoff-edit` (reuses `--patches`) and `--takeoff-exclusions` (new `--items`) in `culvert_action`, two `_cmd_culvert` branches, updated `p_culvert` help
- `src/kcs_mcp/server.py` (modified) - `culvert_takeoff_edit` and `culvert_takeoff_exclusions` immediately before `host_probe`
- `tests/test_culvert_takeoff.py` (modified) - the CUL-01 grouping/parts/edit, CUL-02, CUL-03 and CUL-08 bodies strengthened from forward declarations into real contracts; `_lines_json`, `PER_DOT_ROLES`, `BODY_NOTE` helpers
- `tests/test_kcs_mcp.py` (modified) - `INTEGRATE_TOOLS` exact set plus `test_parity_culvert_takeoff_edit`

## Decisions Made

- **Collapse identity is the operand source, not the number.** `_collapse_key` canonicalises each role's `{evidence_id, field_id, unit}`. Resolving the value at propose time would merge two rows that read different sources and happen to agree numerically — a silent identity loss the audit trail exists to prevent.
- **The survivor is the first row.** Keeping the first `scope_id` means an existing `parts` reference still resolves and the D-16 approval key stays stable for the row the engineer already saw; the absorbed ids stay in `collapsed_from` and every mã in `dot_ids`.
- **A part is excluded by `rollup`, not by blanking.** Leaving the part's `raw` in place keeps its own arithmetic checkable while `compute` sums only the parent; a "part" is a display role, not a missing number.
- **`sum_parts` inherits its parts' unit.** Without it a rollup could never be `ok` and could never reach a total — D-03's "parent is the only rollup into the material total" was unachievable. Mixed-unit parts now raise a named `conflict` instead of adding unlike units (CUL-06, D-10).
- **Only four keys are persisted per exclusion.** Validating that the item's only keys are `identity/status/locator/note` makes "an exclusion is never a quantity" a property of the file rather than a convention.
- **The end token must appear in the `scope_id`.** A group could otherwise claim `end: ha` while its identity said nothing, so the end a quantity belongs to would be a label alone (D-04).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `sum_parts` could never reach a material total**
- **Found during:** Task 1 (đốt grouping and part rollup)
- **Issue:** `_FORMULA_UNITS["sum_parts"] = None` made `_line_unit` return `"unknown"` for every rollup line. `_rule_for(rows, "unknown", "line", ...)` then never matched an approved per-unit row, so a `sum_parts` parent was permanently `preview_unrounded`, `chua_chot` stayed true and `totals` stayed `None`. D-03's "a sum_parts parent is the only rollup into the material total" was unreachable, and the new test could not show parts-not-double-counted in a total at all.
- **Fix:** `compute` tracks each line's unit and passes it to `_compute_line`; the `sum_parts` branch sets `line["unit"]` from its parts before the rounding lookup, and refuses a rollup whose parts carry more than one unit with a named `conflict` (unlike units are never added together, CUL-06/D-10).
- **Files modified:** `src/kcs_core/takeoff.py`
- **Verification:** `test_cul01_parts_not_double_counted` asserts `rollup_line["unit"] == "m3"`, `rollup_line["status"] == "ok"` and `results["totals"]["m3"] == "66.000"`; the full suite stayed at 3 failures (the 11-03/11-05 forward declarations only).
- **Committed in:** `a1316e6` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1)
**Impact on plan:** The single deviation was a correctness defect inside the code this plan owns — no scope creep, no architectural change, no new package. Everything else executed as written. The three `must_haves` backstop probes (CUL-02 two ends + note, CUL-03 material on the line, CUL-08 sidecar + adjustment state) were authored exactly as the plan specified them.

## Authentication Gates

None - no authentication was required by this plan.

## Issues Encountered

- **A test expectation was wrong, not the code.** `test_cul01_dot_grouping_splits_on_geometry` first expected the collapsed raw as `"22.000"`; `Decimal("11.00") * Decimal("2")` is `"22.00"` (the scale follows the operands). The expectation was corrected in `1a9e56c`'s follow-up, and the value is asserted at the exact scale the Decimal arithmetic produces rather than being rounded to look tidy.
- **The parity test needed a guard for a run with no ledger.** `test_parity_culvert_takeoff_edit` reads `approvals.json` to prove neither driver wrote an approval row; a run that has never been approved has no such file. The assertion now reads the file only when it exists (the takeoff test file's synthetic helper writes one up front, which is why the older parity test never hit this).
- `ruff check` reports `E741 ambiguous variable name 'l'` at `tests/test_kcs_mcp.py:823` (line 717 before this plan's insertion). Verified pre-existing by inspecting `git show HEAD:tests/test_kcs_mcp.py` against an isolated run — left untouched per the scope boundary and recorded in `.planning/WINDOWS.md`.
- `ruff format --check` would reformat pre-existing code, so the repo is not format-enforced; only `ruff check` was run (same finding as 11-01).

## Known Stubs

Three Wave 0 test bodies remain intentionally RED and are owned by later plans in this phase — they are forward declarations, not stubs in shipped code, and no production path is wired to fake data:

| Test | Owning plan |
|------|-------------|
| `test_cul05_mass_with_approved_table` | 11-03 |
| `test_cul07_two_totals_and_difference` | 11-05 |
| `test_convention_units_rewrites_and_stales` | 11-05 |

No placeholder text, hardcoded empty UI values, or mock-data components were introduced by this plan. The `exclusions.json` sidecar is a real artifact written by a real op, not a stand-in.

## Threat Flags

None - every file touched stays inside the plan's `<threat_model>` surface. The new reads (`exclusions.json`) go through the same `pdfimg.require_run_artifact` containment helper as `lines.json`/`rules/*.json` (T-11-03), the exclusion identity is never built into a path, and the new ops call `verify_sources` before any write. T-11-SC was `accept` (no new pip packages) and no package was added.

## Next Phase Readiness

- 11-03 can build the steel/kgm work on the same `FORMULAS` registry and `lines.json` shape; the `rollup`/`status`/`locator` keys are additive and never required by a caller.
- 11-04 reuses the D-02 collapse key as planned: extending `_collapse_key` with `joint_type` and `quy_cach` (and persisting them on the group) is the only change its joint identity needs, and `group_count` with `roles {unit_volume, count}` is already the shape it expects.
- 11-05 owns the two totals keys and the convention-unit rewrite. `edit_lines` is in place and the audit layer already hashes `culvert:takeoff:{scope_id}` per group, so a rewritten group stale-dates exactly its own token.
- Phase 12 owns how to treat `adjustment_note`; this plan only guarantees it is a listed state with a locator that never enters a total.
- No blockers. `git diff --stat -- tests/golden/` is empty and `.claude/CLAUDE.md` constraints held (Decimal only, no new packages, no source workbook opened, no `templates/` read as an answer).

---

## Self-Check: PASSED

- `src/kcs_core/takeoff.py` FOUND (`propose_lines`, `_collapse_groups`, `sum_parts` rollup, `propose_exclusions`, `edit_lines`)
- `src/kcs_core/ops.py` FOUND (`op_culvert_takeoff_edit`, `op_culvert_takeoff_exclusions`)
- `src/kcs_mcp/server.py` FOUND (`culvert_takeoff_edit`, `culvert_takeoff_exclusions`)
- `tests/test_kcs_mcp.py` FOUND (`culvert_takeoff_edit`, `culvert_takeoff_exclusions` in `INTEGRATE_TOOLS`)
- `1a9e56c` FOUND, `a1316e6` FOUND, `c14537f` FOUND, `3910c70` FOUND, `21fe940` FOUND, `6b0d9d8` FOUND
- Measured plan commits: 6 (`git rev-list --count b4e79231a947fbaa9d55610e36707ab29859aa91..HEAD`)
- Full suite: 467 passed, 3 failed (all three forward-declared for 11-03 / 11-05)
- `git diff --stat -- tests/golden/` empty

---
*Phase: 11-culvert-takeoff*
*Completed: 2026-09-16*
