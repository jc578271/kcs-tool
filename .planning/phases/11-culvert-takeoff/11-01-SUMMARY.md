---
phase: 11-culvert-takeoff
plan: 01
subsystem: culvert-takeoff core
tags:
  - decimal
  - culvert
  - takeoff
  - formula-registry
  - approval-gate
  - audit
  - cli
  - mcp

requires:
  - phase: 09-culvert-evidence
    provides: "culvert evidence store, operand/convention approval gates, pdfimg path guards, audit gate vocabulary"
  - phase: 10-pdf-plan-ingest
    provides: "run artifact helpers, five-key envelope, ops/CLI/MCP parity harness"

provides:
  - "kcs_core.takeoff: closed FORMULAS registry with explicit parameter roles and LINE_STATUS vocabulary"
  - "results.json D-14 preview branch (preview_unrounded, chua_chot, missing_rule=rounding, full-precision Decimal strings, totals None)"
  - "discover_rounding D-13 candidate survey over persisted run/culvert/xlsx JSON only"
  - "culvert_rule and culvert_takeoff approval gates with per-kind / per-scope_id audit keys"
  - "five CLI verbs and five MCP tools over the same ops"

affects:
  - 11-02
  - 11-03
  - 11-04
  - 11-05

actuals:
  tokens: 20360
  tasks: 3
  commits: 3

plan_head_before: f4e02fdb4642a455e56a87590284d0441a262a4a

tech-stack:
  added: []
  patterns:
    - "Named-formula registry: a formula is a name from a closed set plus explicit role bindings, never a field_id guess"
    - "Approval gate key composition: <family>:<key> audit keys resolved before the areas:confirm fall-through"
    - "Not-yet-chot results carry full-precision Decimal strings plus a named missing rule and no final total"
    - "Candidate-only surveys: emit evidence, never places/mode"

key-files:
  created:
    - src/kcs_core/takeoff.py
    - tests/test_culvert_takeoff.py
  modified:
    - src/kcs_core/ops.py
    - src/kcs_core/audit.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "Line unit comes from _FORMULA_UNITS (m3 for the four volumetric formulas) rather than an extra unit key, keeping the pinned lines.json group shape exact"
  - "Preview branches still return the raw Decimal so sum_parts can resolve its children; only ok lines accumulate into totals"
  - "A rounding table is usable only with a token_valid culvert_rule kind=rounding row AND at least one row carrying both places and mode; two disagreeing rows for one (unit, step) raise TakeoffError instead of picking a winner"
  - "MCP approve tools pass driver=mcp so the official-reviewer gate can distinguish driver provenance"
  - "Test helpers strip the module docstring before source-text assertions: a docstring may NAME what the code must not do, the code may not do it"

patterns-established:
  - "Takeoff lines are proposed and approved per scope_id; one approve never completes the culvert"
  - "Rule tables are approved per kind, so editing kg/m never stale-dates the rounding approval"

requirements-completed:
  - CUL-01
  - CUL-07

coverage:
  - id: D1
    description: "C30 takeoff line carries a named formula from the closed set with one explicit role binding per parameter, each backed by a token-valid operand field"
    requirement: CUL-01
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_named_formula_roles"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_formula_registry_is_closed"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_cached_total_is_not_a_formula"
        status: pass
    human_judgment: false
  - id: D2
    description: "Pending rounding rule yields results.status preview_unrounded with chua_chot true, missing_rule rounding, full-precision Decimal strings, totals null, and no culvert_takeoff approval row"
    requirement: CUL-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul07_preview_unrounded_when_rule_pending"
        status: pass
    human_judgment: false
  - id: D3
    description: "discover_rounding surveys persisted run/culvert/xlsx JSON and emits candidate {unit, step, basis, examples} rows with no places and no mode; conflicts keep both candidates"
    requirement: CUL-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul07_rounding_survey_proposes_candidates"
        status: pass
    human_judgment: false
  - id: D4
    description: "NEW culvert_rule and culvert_takeoff gates classify their own audit decisions and never fall through to areas:confirm; pending lists them"
    requirement: CUL-01
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_new_gates_classify_in_audit"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_pending_lists_rule_and_takeoff_gates"
        status: pass
    human_judgment: false
  - id: D5
    description: "CLI and MCP expose the five takeoff/rule verbs over the same ops and return the five-key envelope with byte-equal normalized parity"
    requirement: CUL-01
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_culvert_takeoff"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false

duration: 28min
completed: 2026-09-16
status: complete
---

# Phase 11 Plan 01: Culvert Takeoff Foundation Summary

**Named-formula takeoff core with explicit role bindings, the D-14 preview_unrounded branch, the D-13 rounding survey, and two new per-scope approval gates wired through CLI and MCP**

## Performance

- **Duration:** ~28 min
- **Started:** 2026-09-16T10:45:00Z
- **Completed:** 2026-09-16T11:13:36Z
- **Tasks:** 3
- **Files modified:** 7 (2 created, 5 modified)

## Accomplishments

- `kcs_core/takeoff.py` landed with the closed `FORMULAS` registry (`rect_lwh_n`, `tri_lwh_n`, `len_area`, `group_count`, `sum_parts`), each parameter role bound explicitly by the caller — a cached workbook total can never stand in for a formula (CUL-01, D-01).
- The C30 tracer proves the full slice end to end: 5.5 x 2.0 x 2.0 x 3 resolves to `66.000` at full Decimal precision with `results.status == "preview_unrounded"`, `chua_chot: true`, `missing_rule: "rounding"`, `totals: null`, and no `culvert_takeoff` ledger row (CUL-07, D-14).
- `discover_rounding` reads only persisted `run/culvert/xlsx/*.json` and proposes `{unit, step, basis, examples}` candidates with no `places`/`mode`; conflicting formats for one `(unit, step)` keep both candidates rather than silently choosing (D-13, A6).
- Both new gates classify their own audit decisions under `culvert:rule:{kind}` and `culvert:takeoff:{scope_id}`, registered ahead of the `areas:confirm` fall-through (Pitfall 9), and `op_pending` now lists rule and takeoff gates that still lack a `token_valid` row.
- Five CLI flags and five MCP tools call the same ops; `tests/test_kcs_mcp.py#test_parity_culvert_takeoff` proves the envelopes normalize byte-equal.

## Task Commits

Each task was committed atomically:

1. **Task 1: Pin Wave 0 culvert takeoff test names** - `bab978a` (test)
2. **Task 2: C30 named-formula takeoff tracer** - `dce6158` (feat)
3. **Task 3: CLI and MCP wiring for takeoff and rule ops** - `1fe036e` (feat)

**Plan metadata:** (this commit) (docs: complete plan)

_Note: TDD tasks may have multiple commits (test → feat → refactor)_

## Files Created/Modified

- `src/kcs_core/takeoff.py` (created, 737 lines) - `FORMULAS`/`LINE_STATUS`/`RULE_KINDS`, `resolve_operand`, `propose_lines`, `discover_rounding`, `propose_rule`, `compute`, `approve_rule`, `approve_group`, plus the path-guarded `lines_path`/`results_path`/`rule_path` helpers
- `tests/test_culvert_takeoff.py` (created, 771 lines) - 23 named Wave 0 defs plus the synthetic-run helpers; the five tracer names are green
- `src/kcs_core/ops.py` (modified) - five `op_culvert_takeoff_*` / `op_culvert_rule_*` ops with the `_takeoff_json` `(value, error_envelope)` helper, and `op_pending` extended to walk `culvert/rules/*.json` and `takeoff/lines.json`
- `src/kcs_core/audit.py` (modified) - `culvert:rule:{kind}` and `culvert:takeoff:{scope_id}` decision keys plus their `_current_hashes` entries
- `src/kcs_cli/main.py` (modified) - five `culvert_action` flags, shared `--bindings`/`--scope-id`/`--kind`/`--rules`, five `_cmd_culvert` branches, updated `p_culvert` help
- `src/kcs_mcp/server.py` (modified) - five `@mcp.tool` functions immediately before `host_probe`; approve tools pass `driver="mcp"`
- `tests/test_kcs_mcp.py` (modified) - `test_parity_culvert_takeoff`, `INTEGRATE_TOOLS` exact-set, `PROPOSAL_APPROVE_NAMES`

## Decisions Made

- **Line unit derived from `_FORMULA_UNITS`, not stored in the group.** Keeps the pinned `lines.json` group shape exact (no extra key) while still giving D-13's per-unit rounding lookup a unit to match on.
- **Preview branches return the raw Decimal.** `_compute_line` returns `(line, raw)` in every branch; only `ok` lines accumulate into `totals`, so `sum_parts` can resolve children while the total stays `null` (D-14).
- **Rounding readiness is explicit.** A table is usable only with a `token_valid` `culvert_rule` kind=rounding row AND at least one row carrying both `places` and `mode`; two disagreeing rows for one `(unit, step)` raise `TakeoffError` rather than silently picking a winner (D-12/D-13).
- **Docstring-stripping test helpers.** `_takeoff_code` removes the module docstring before source-text assertions, and `_takeoff_imports` inspects only `import`/`from` lines: a docstring may NAME what the code must not do, the code may not do it.
- **No `pytest.mark.xfail` anywhere.** Later-plan tests are forward-declared RED bodies, matching the Phase 09/10 Wave 0 convention; production imports live inside test bodies so collection succeeds while modules are unwritten.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Preview branch dropped the raw Decimal**
- **Found during:** Task 2 (C30 tracer)
- **Issue:** `_compute_line` returned `None` as the raw value in both `preview_unrounded` branches, so `test_cul01_parts_not_double_counted` failed with `assert None == '66.000'` — a `sum_parts` rollup could not resolve its children.
- **Fix:** Both preview branches now return the raw `Decimal`; `compute` accumulates into `totals` only when `line["status"] == "ok"`.
- **Files modified:** `src/kcs_core/takeoff.py`
- **Verification:** `test_cul01_parts_not_double_counted` passes; full suite 465 passed / 3 expected forward-declared failures
- **Committed in:** `dce6158` (Task 2 commit)

**2. [Rule 1 - Bug] `_takeoff_json` conflated a parsed value with an error envelope**
- **Found during:** Task 2 (before commit)
- **Issue:** The helper returned a parsed `dict` that callers then treated as a parse error (or vice versa), so a malformed `--bindings` string could be reported as success and a valid one as an error.
- **Fix:** The helper returns a `(value, error_envelope)` tuple; both `op_culvert_takeoff_propose` and `op_culvert_rule_propose` unpack and return `parse_error` when it is not `None`.
- **Files modified:** `src/kcs_core/ops.py`
- **Verification:** `ruff check` clean; the parity and tracer tests pass; the `--bindings` CLI path exercised via `uv run kcs culvert --help`
- **Committed in:** `dce6158` (Task 2 commit)

**3. [Rule 1 - Bug] Survey test never proposed its bindings**
- **Found during:** Task 2 (tracer verification)
- **Issue:** `test_cul07_rounding_survey_proposes_candidates` failed with `TypeError: 'NoneType' object is not subscriptable` — it computed before any `op_culvert_takeoff_propose`, so the op returned an error envelope with `data=None`.
- **Fix:** Added the missing `op_culvert_takeoff_propose` call right after the run fixture is built.
- **Files modified:** `tests/test_culvert_takeoff.py`
- **Verification:** The survey test passes; all five tracer names green
- **Committed in:** `dce6158` (Task 2 commit)

---

**Total deviations:** 3 auto-fixed (3 Rule 1)
**Impact on plan:** All three were correctness defects in code written by this plan; no scope creep, no architectural change. The plan otherwise executed exactly as written.

## Issues Encountered

- `ruff check` reports `E741 ambiguous variable name 'l'` at `tests/test_kcs_mcp.py:717` (line 708 before this plan's insertion). Verified **pre-existing** by inspecting `git show HEAD:tests/test_kcs_mcp.py` against an isolated `ruff` run — left untouched per the scope boundary. The one E741 this plan did introduce (`tests/test_culvert_takeoff.py`) was fixed to `next(line for line in results["lines"] ...)`.
- `ruff format --check` would reformat pre-existing code (e.g. `tests/test_kcs_mcp.py:1254`), so the repo is not format-enforced; only `ruff check` was run.

## Known Stubs

Three Wave 0 test bodies are intentionally RED and are owned by later plans in this phase — they are forward declarations, not stubs in shipped code, and no production path is wired to fake data:

| Test | Owning plan |
|------|-------------|
| `test_cul05_mass_with_approved_table` | 11-03 |
| `test_cul07_two_totals_and_difference` | 11-05 |
| `test_convention_units_rewrites_and_stales` | 11-05 |

No placeholder text, hardcoded empty UI values, or mock-data components were introduced by this plan.

## Threat Flags

None — every file touched stays inside the plan's `<threat_model>` surface. The new gate keys add no new trust boundary beyond the persisted-artifact reads already covered by T-11-10 (`discover_rounding` opens only `run/culvert/xlsx/*.json`, never openpyxl and never the source). T-11-SC was `accept` (no new pip packages) and no package was added.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 11-02, 11-03, 11-04 and 11-05 can build directly on `kcs_core.takeoff`: the `FORMULAS`/`LINE_STATUS`/`RULE_KINDS` vocabularies, the `lines.json` / `results.json` / `rules/{kind}.json` artifact layout, and the two gate keys are all pinned by tests.
- 11-05 owns the two totals keys (`total_by_rule`, `total_of_displayed`, `difference`, `effective`) and the convention-unit rewrite/stale path — both already asserted RED, so the contracts are locked before implementation.
- No blockers.

---

## Self-Check: PASSED

- `src/kcs_core/takeoff.py` FOUND
- `tests/test_culvert_takeoff.py` FOUND
- `bab978a` FOUND, `dce6158` FOUND, `1fe036e` FOUND
- Measured plan commits: 3 (`git rev-list --count f4e02fdb4642a455e56a87590284d0441a262a4a..HEAD`)
- Full suite: 465 passed, 3 failed (all three forward-declared for 11-03 / 11-05)
- `git diff --stat -- tests/golden/` empty

---
*Phase: 11-culvert-takeoff*
*Completed: 2026-09-16*
