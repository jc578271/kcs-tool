---
phase: 11-culvert-takeoff
plan: 03
subsystem: culvert-takeoff core
tags:
  - decimal
  - culvert
  - takeoff
  - steel
  - kgm
  - discovery
  - cli
  - mcp

requires:
  - phase: 11-culvert-takeoff
    plan: 01
    provides: "takeoff.FORMULAS/LINE_STATUS/RULE_KINDS, the closed named-formula registry with explicit roles, the lines.json + rules/{kind}.json artifact layout, the culvert_rule and culvert_takeoff gates, discover_rounding"
  - phase: 11-culvert-takeoff
    plan: 02
    provides: "đốt group collapse and part rollup, propose_lines end-token validation, edit_lines, the exclusions sidecar and the ops/CLI/MCP parity harness"
  - phase: 09-culvert-evidence
    provides: "the persisted run/culvert/xlsx/{sha8}-{sheet}.json cell records, operand/convention approval chain, pdfimg path guards"

provides:
  - "FORMULAS steel_len(bar_count, cutting_length, member_count) as the sixth named formula, unit m, with member_count a count role so a steel row can never collapse into a group_count parent"
  - "steel mark and diameter as line IDENTITY on lines.json groups and on every computed line, never a formula factor"
  - "one mark with two approved cutting lengths is two child lines, each with its own bar count; a missing bar_count/cutting_length is missing_operand"
  - "discover_kgm(run_dir) writing run/culvert/rules/kgm.json as a proposal from persisted xlsx cell records, with per-row source locators and a conflict note"
  - "op_culvert_rule_discover_kgm / CLI --rule-discover-kgm / MCP culvert_rule_discover_kgm"
  - "results.json mass: kg plus tấn (a display of the same kg) and by_diameter; line status missing_mass and missing_rule kgm when no approved row matches"

affects:
  - 11-04
  - 11-05
  - 12

actuals:
  tokens: 7897
  tasks: 3
  commits: 7

plan_head_before: 7c7622aa347840226829539fb5a0f13e359afcf1

tech-stack:
  added: []
  patterns:
    - "A discovery op proposes a table from the persisted evidence store and never approves it: presence in the dossier is a candidate, approval is a separate gate"
    - "Steel length is geometry first: the mass is bound by an approved in-run kg/m row and its absence is a named state, never a substituted standard weight"
    - "A count role inside a formula (member_count) disqualifies the row from the group_count collapse, so no formula counts twice"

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
  - "steel_len joined FORMULAS with exactly the three roles the plan named and a pure Decimal product; the mark and the diameter ride the group and the line as IDENTITY, so a ký hiệu can never multiply a length (D-05)"
  - "Two approved cutting lengths for one mark split on the operand SOURCE of every role — the collapse key already carries material/component/end/mark/diameter/formula/source, so no averaging ever arises and no split code was needed"
  - "steel_len carries member_count as a count role, so _collapse_blocker refuses to fold a steel row into a group_count parent: group_count stays the only count multiplier (T-11-01)"
  - "Discover_kgm points each rule's locator at the kg/m cell (address) and names the diameter cell (diameter_address) beside it, so the engineer can check the pairing itself, not just the number"
  - "A discovered kgm table is never usable for mass until culvert_rule kind=kgm is token_valid: the discovery test computes missing_mass on a discovered-but-unapproved table"
  - "mass precedence over rounding: a steel line with no matching kg/m row is missing_mass even when the rounding table is pending, and results.missing_rule reports kgm rather than rounding"
  - "tấn is derived at the summary from the same kg (÷1000) and never stored as a line quantity, so one displayed unit never becomes a second addend (D-08)"
  - "An empty discovery scan writes rules [] and the existing generic op_pending scan lists the table as a pending culvert_rule checkpoint — no per-kind pending code was added"

patterns-established:
  - "Discovery reads the persisted evidence store only; a source workbook is never opened at compute or discovery time (A6, T-11-10)"
  - "Missing mass is length-only: no kg key at all, no 0, and no empty mass summary that could be read as zero"

requirements-completed:
  - CUL-04
  - CUL-05

coverage:
  - id: D1
    description: "Steel length is steel_len(bar_count, cutting_length, member_count) as a Decimal product per mark per component, with the mark and diameter as line identity; two approved cutting lengths for one mark are two child lines each with its own length and bar count, and a missing cutting length stays missing_operand"
    requirement: CUL-04
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul04_steel_length_and_variant_split"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_named_formula_roles"
        status: pass
    human_judgment: false
  - id: D2
    description: "No lap, hook, waste, stock-bar or purchase quantity enters a steel length: the computed line carries none of those fields and takeoff.py has no inference helper or stock-length literal"
    requirement: CUL-04
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul04_no_lap_or_waste_inference"
        status: pass
    human_judgment: false
  - id: D3
    description: "discover_kgm pairs a diameter token with the numeric cell beside it in the persisted run/culvert/xlsx records only, writes rules/kgm.json as proposed with source locators, keeps conflicting rows with a conflict note, invents no row on an empty scan and appends no approval row"
    requirement: CUL-05
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul05_discover_kgm_from_persisted_cells"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_culvert_rule_discover_kgm"
        status: pass
    human_judgment: false
  - id: D4
    description: "With a token_valid kgm row for the line diameter kg = length × kg_per_m and the diameter summary shows kg with tấn as a display of the same kg; without a matching approved row the line is missing_mass with the length alone, no kg key and no fabricated 0"
    requirement: CUL-05
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul05_mass_with_approved_table"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul05_missing_table_reports_missing_mass"
        status: pass
    human_judgment: false
  - id: D5
    description: "Discovery is reachable from both drivers over the same core: byte-equal rules/kgm.json, normalized envelopes equal across op, CLI and MCP, the exact typed-tool set includes culvert_rule_discover_kgm and no driver writes a culvert_rule row"
    requirement: CUL-05
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_culvert_rule_discover_kgm"
        status: pass
    human_judgment: false

duration: 16min
completed: 2026-09-16
status: complete
---

# Phase 11 Plan 03: Steel length, kg/m discovery and mass Summary

**steel_len joins the closed formula registry as the sixth named formula with the mark and diameter as identity, two approved cutting lengths for one mark stay two child lines, and a steel line carries kg only from a kg/m table discovered in the persisted evidence store and approved by the engineer — otherwise it is missing_mass with its length alone**

## Performance

- **Duration:** ~16 min
- **Started:** 2026-09-16T11:56:12Z
- **Completed:** 2026-09-16T12:12:01Z
- **Tasks:** 3 (each TDD: RED test commit then GREEN implementation commit)
- **Files modified:** 6 (0 created, 6 modified)
- **Commits:** 7

## Accomplishments

- `FORMULAS` now carries **`steel_len`** over exactly the three roles D-05 names — `bar_count`, `cutting_length`, `member_count` — as a pure `Decimal` product with unit `m`. The steel **mark and diameter** are stored on the `lines.json` group and on every computed line as *identity*: they select and label a line and never multiply one. `member_count` is registered as a count role, so `_collapse_blocker` refuses to fold a steel row into a `group_count` parent — `group_count` stays the only count multiplier (CUL-04, D-05, T-11-01).
- D-06 needed **no splitting code**: the D-02 collapse key already carries material, component, end, mark, diameter, the named formula and the operand *source* of every role, so two approved cutting lengths for one mark are two lines each with its own length and bar count, an average can never arise, and a cutting length with no approved operand stays `missing_operand` with no `raw` and no `displayed` (CUL-04, D-06).
- CUL-04's no-inference contract is pinned on both sides: the module source (stripped of its docstring) contains no lap/waste helper, no `11.7` stock length and no `ROUNDUP`, and the *computed line* carries no lap/hook/waste/stock/purchase field — its `roles` are exactly the three approved `steel_len` roles (CUL-04, T-11-06).
- `discover_kgm` reads the **persisted** `run/culvert/xlsx/*.json` cell records only (through the same `pdfimg.require_run_artifact` containment guard as the rest of the store), pairs a cell whose raw is a diameter token (`D16`, `Ø16`, `16`) with the numeric cell beside it in the same row, and writes `rules/kgm.json` as a **proposal** with a `{sheet, address, file_sha}` locator per paired cell. Two kg/m values for one diameter stay two rows plus a conflict note — no winner is picked; an empty scan writes `rules: []` (CUL-05, D-07, T-11-10).
- A `kgm` line is a **length first**: `_bind_mass` attaches `kg`/`kg_per_m`/`kg_locator` only from a `token_valid` `culvert_rule` kind=kgm row matching the line's diameter, and otherwise returns the line as `missing_mass` with the length present, **no `kg` key at all** and no 0. A discovered-but-unapproved table is proven insufficient by test (CUL-05, D-07, T-11-06).
- `results.json` gained a `mass` summary: `kg`, `tan` derived from that same kg (÷1000) and `by_diameter` rows carrying `length_m`, `kg_per_m` and `kg`. `tấn` is never a line quantity, so one displayed unit never becomes a second amount to add (CUL-05, D-08). `missing_rule` now reports `kgm` when no line could be massed, and `results.status` says `missing_mass` instead of claiming `ok`.
- Discovery is on all three drivers over the same core: `op_culvert_rule_discover_kgm` (propose-only, no ledger row), CLI `--rule-discover-kgm` in the existing mutually exclusive `culvert_action` group, and the MCP `culvert_rule_discover_kgm` tool, with `INTEGRATE_TOOLS` extended and a parity test proving byte-equal artifacts and equal normalized envelopes (CUL-05, RUN-02, D-11).

## Task Commits

Each task was committed atomically, RED before GREEN:

1. **Task 1 RED: pin CUL-04 steel_len roles and the cutting-length variant split** - `9dd2fd2` (test)
2. **Task 1 GREEN: steel_len as the sixth named formula with mark and variant identity** - `8beecac` (feat)
3. **Task 2 RED: pin CUL-05 mass from an approved kg/m table and its absence** - `4adfea9` (test)
4. **Task 2 GREEN: D-07 kgm discovery and CUL-05 mass from an approved table** - `77afbb2` (feat)
5. **Task 3 RED: pin the kgm-discovery tool and its three-driver parity** - `0973ced` (test)
6. **Task 3 GREEN: kgm discovery op on CLI and MCP** - `37141fc` (feat)
7. **Task 2 test scope correction: keep the discovery test on the core module it owns** - `e06b7d9` (test)

**Plan metadata:** (this commit) (docs: complete plan)

_Note: every task carried `tdd="true"`, so each has a RED test commit and a GREEN implementation commit (Phase 09/10 Wave 0 convention)._

## Files Created/Modified

- `src/kcs_core/takeoff.py` (modified, +281/-6) - `steel_len` in `FORMULAS`/`_FORMULA_UNITS`/`_FORMULA_COUNT_ROLES`, `mark`/`diameter` on the group, the collapse key, `_compute_line` and `_state_line`; `_DIAMETER`; `_diameter_token`, `_kgm_neighbour`, `_column_index`, `_column_name`, `discover_kgm`, `_kgm_rows`, `_bind_mass`, `_mass_summary`; the mass branch and `results.mass` in `compute`
- `src/kcs_core/ops.py` (modified, +48) - `op_culvert_rule_discover_kgm` in the Phase-11 banner: `resolve_run` + `verify_sources` + `_proposal_triple` + the five-key envelope, a `culvert_rule` checkpoint and no ledger row
- `src/kcs_cli/main.py` (modified, +14/-1) - `--rule-discover-kgm` in the mutually exclusive `culvert_action` group, one `_cmd_culvert` branch, updated `p_culvert` help
- `src/kcs_mcp/server.py` (modified, +12) - `culvert_rule_discover_kgm` immediately before `culvert_rule_approve`
- `tests/test_culvert_takeoff.py` (modified, +250/-17) - `_steel_binding`, `_STEEL_VALUES`, the six-name closed-set assertion, the CUL-04 steel/variant/no-inference bodies, both CUL-05 bodies and the new discovery body with its `_KGM_CELLS` fixture
- `tests/test_kcs_mcp.py` (modified, +68) - `INTEGRATE_TOOLS` plus `test_parity_culvert_rule_discover_kgm`

## Decisions Made

- **Identity, not factor.** `mark` and `diameter` are persisted on the group and echoed on every line. Putting them inside `_collapse_key` also means two ký hiệu can never be merged into one line by an accidental source reuse.
- **The variant split is a property of the existing collapse key.** Adding split logic would have been a second way to decide "same line or not". Because the key names the operand source of every role, two approved cutting lengths are already two rows — the correct behaviour falls out and no averaging path exists to test against.
- **The discovery locator names both cells.** A kg/m row's provenance is the *pair*: `{sheet, address}` points at the number and `diameter_address` names the cell that selected it, so the engineer can check the pairing rather than trusting a number.
- **Mass precedence is explicit.** `missing_mass` outranks `preview_unrounded` on a steel line (the missing table is the harder limitation) and drives `results.missing_rule = "kgm"`; `chua_chot` still tracks rounding only, so the existing D-14 signal keeps its meaning.
- **`tấn` is derived, never stored.** It lives only on the summary as `kg / 1000`; no line carries both, which is the mechanical reason one displayed unit cannot become a second amount.
- **The discovery test targets `takeoff.discover_kgm`.** Task 2 owns `takeoff.py` and the discovery *contract*; the op and its drivers belong to Task 3 and are pinned in `test_kcs_mcp.py`. The empty-scan assertion checks the proposal's shape rather than one basis wording, so it cannot break on a comment change.

## Deviations from Plan

### Auto-fixed Issues

None - no defect in this plan's code needed a rule-1 fix.

### Plan-shape deviations

**1. [Rule 2 - Missing critical functionality] The discovery test was split across the two tasks that own its layers**

- **Found during:** Task 2 (kgm discovery)
- **Issue:** The plan places the discovery test's behaviour in Task 2 (`takeoff.py` + `tests/test_culvert_takeoff.py`) but its op adapter in Task 3 (`ops.py` + `tests/test_kcs_mcp.py`). Calling `ops.op_culvert_rule_discover_kgm` from the Task 2 body would have pulled `ops.py` into Task 2's commit and left the core contract unpinned at its own layer.
- **Fix:** The Task 2 body drives `takeoff.discover_kgm` directly and asserts the proposal's shape; Task 3 pins the op, both drivers, byte-equal artifacts and the typed-tool set in `test_kcs_mcp.py`.
- **Files modified:** `tests/test_culvert_takeoff.py`, `tests/test_kcs_mcp.py`
- **Verification:** Both bodies pass; `test_typed_tools_not_dispatcher` holds with the exact set
- **Committed in:** `e06b7d9` (test scope correction) + `0973ced` / `37141fc` (Task 3)

**2. [Rule 2 - Missing critical functionality] `results.status`/`missing_rule` were extended for the new state**

- **Found during:** Task 2 (mass branch)
- **Issue:** Adding a `missing_mass` line made the pre-existing `"preview_unrounded" if chua_chot else "ok"` line lie: a run whose steel line has no kg/m row would have reported `status: ok` with `totals: null` and no named missing rule.
- **Fix:** `status` reports `missing_mass` and `missing_rule` reports `kgm` when any line is in that state and no rounding rule is pending; `totals` stays `None` (no `ok` line), so no partial total is presented as complete.
- **Files modified:** `src/kcs_core/takeoff.py`
- **Verification:** `test_cul05_missing_table_reports_missing_mass` asserts the state, the null totals and the `kgm` missing rule; `test_cul07_preview_unrounded_when_rule_pending` still sees `missing_rule == "rounding"` and `chua_chot is True`
- **Committed in:** `77afbb2` (Task 2 commit)

---

**Total deviations:** 2 (2 Rule 2)
**Impact on plan:** Both are completeness fixes for paths this plan opened; no scope creep beyond `files_modified`, no architectural change, no new package. The three `must_haves` backstop probes were authored as the plan specified: CUL-04 as a `steel_len` product of three approved roles with no schedule inference, and CUL-05 as discovered-then-approved with absence as `missing_mass`.

## Authentication Gates

None - no authentication was required by this plan.

## Issues Encountered

- **`kg` carries the scale the Decimal arithmetic produces, not a rounded one.** `Decimal("165.0") * Decimal("1.578")` is `260.3700` (the exponent of a product is the sum of the operands'), and the tests assert that exact string rather than a tidier `260.37` — the same discipline 11-02 applied to the collapsed đốt value.
- **The kgm version counter is append-only, so a driver-parity test cannot compare two consecutive writes.** `_next_version` bumps `proposed-N` on every write, so the parity test removes `rules/kgm.json` between drivers and each re-discovers from the same evidence; the three artifacts are then byte-equal, which is the stronger claim.
- `ruff check` reports 18 pre-existing findings across 8 files, one of them in `tests/test_kcs_mcp.py` (`E741` at the `_pdf_pick` helper, line 823 → 893 only because this plan's insertion shifted it). Verified pre-existing by inspecting `git show HEAD~3:tests/test_kcs_mcp.py` against an isolated run — left untouched per the scope boundary. `src/kcs_core/takeoff.py` and `tests/test_culvert_takeoff.py` are clean.
- `ruff format --check` would reformat pre-existing code, so the repo is not format-enforced; only `ruff check` was run (same finding as 11-01 and 11-02).

## Known Stubs

Two Wave 0 test bodies remain intentionally RED and are owned by plan 11-05 — they are forward declarations, not stubs in shipped code, and no production path is wired to fake data:

| Test | Owning plan |
|------|-------------|
| `test_cul07_two_totals_and_difference` | 11-05 |
| `test_convention_units_rewrites_and_stales` | 11-05 |

`test_cul05_mass_with_approved_table`, this plan's own forward declaration, is now green. No placeholder text, hardcoded empty UI values or mock-data components were introduced: `rules/kgm.json`, `exclusions.json` and `results.json#mass` are all written by real ops from real persisted state.

## Threat Flags

None - every file touched stays inside the plan's `<threat_model>` surface. T-11-10 held: `discover_kgm` opens only `run/culvert/xlsx/*.json` through `pdfimg.require_run_artifact`, and `takeoff.py` gained no `openpyxl` call, no `read_xlsx_evidence` call and no workbook path. T-11-06 held: an absent table produces `missing_mass` with no `kg` key, no 0 and a `null` mass summary. T-11-08 held: discovery appends no ledger row and approval still runs through `op_culvert_rule_approve`'s `_official_reviewer_error` gate. T-11-07 held: `git diff --stat -- tests/golden/` is empty. T-11-SC was `accept` (no new pip packages) and no package was added — `_column_index`/`_column_name` are three lines of stdlib arithmetic rather than a new dependency for one address pair.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 11-04 (joints and unit conversion) inherits `steel_len`'s `m` unit and the `_bind_mass` unit guard: a joint line whose native unit is not `m` cannot be massed by a kg/m row, which is exactly the "never apply a steel table to a pipe" contract. Extending `_collapse_key` with `joint_type`/`quy_cach` remains the only change its joint identity needs.
- 11-05 owns `total_by_rule`/`total_of_displayed`/`difference`/`effective` and the convention-unit rewrite. It should note that `results` now carries `mass` alongside `totals`: the two totals are about the *volume* sum, and `mass` is a separate quantity that rounding never touches.
- Phase 12 owns how a discovered-but-unapproved table is presented to the engineer and how a `kgm` conflict is resolved; this plan guarantees the conflict keeps both rows with a note and that no mass is produced while it stands.
- No blockers. `git diff --stat -- tests/golden/` is empty and `.claude/CLAUDE.md` constraints held (Decimal only, no new packages, no source workbook opened, no `templates/` read as an answer).

---

## Self-Check: PASSED

- `src/kcs_core/takeoff.py` FOUND (`steel_len` in `FORMULAS`, `discover_kgm`, `_bind_mass`, `_mass_summary`)
- `src/kcs_core/ops.py` FOUND (`op_culvert_rule_discover_kgm`)
- `src/kcs_mcp/server.py` FOUND (`culvert_rule_discover_kgm`)
- `src/kcs_cli/main.py` FOUND (`--rule-discover-kgm`)
- `tests/test_kcs_mcp.py` FOUND (`culvert_rule_discover_kgm` in `INTEGRATE_TOOLS`)
- `9dd2fd2` FOUND, `8beecac` FOUND, `4adfea9` FOUND, `77afbb2` FOUND, `0973ced` FOUND, `37141fc` FOUND, `e06b7d9` FOUND
- Measured plan commits: 7 (`git rev-list --count 7c7622aa347840226829539fb5a0f13e359afcf1..HEAD`)
- Full suite: 470 passed, 2 failed (both forward-declared for 11-05)
- `git diff --stat -- tests/golden/` empty

---
*Phase: 11-culvert-takeoff*
*Completed: 2026-09-16*
