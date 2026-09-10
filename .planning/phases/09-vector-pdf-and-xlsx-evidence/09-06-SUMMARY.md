---
phase: 09-vector-pdf-and-xlsx-evidence
plan: 06
subsystem: evidence
tags: [culvert, conventions, operand, conflict-groups, batch-edit, field-lists, mcp, cli, tdd]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence (plans 01-05)
    provides: start_run recorded sources + sha256 tamper lock, culvert.py
      load/edit primitives (load_proposal/edit_fields/edit_grid + _find_cell/
      _apply_cell_patch from 09-05), propose_region/propose_grid, the
      culvert_extract token machinery + token_valid/summary_hash/
      official_provenance (profile.py), op envelopes + op_pending walk +
      _decision_key with the culvert:extract/culvert:operand/culvert:convention
      key space, the Wave 0 pdf06 pinned red
      (test_pdf06_convention_required_before_operand_approve, 5f41fc8 RED) and
      the _grid_pdf/_issue_xlsx/_culvert_cells fixtures
provides:
  - culvert.propose_conventions(run_dir, region_id) ->
      run/culvert/conventions/{region_id}.json: one column per table column
      with unit in {mm, m, unknown} (grid kind reads the unit row), decimal
      mark, grouping marks, diameter symbol, count flag and up to 6 raw ->
      PROPOSED interpretation examples; status proposed, exceptions []
      (PDF-06, D-13, D-11)
  - culvert.approve_conventions(run_dir, region_id, reviewer, driver): writes
      ONLY a culvert_convention approval row hashing the STORED table
      (summary_hash(conv)); the convention JSON is never rewritten on approve,
      so token_valid over current content works (MAP-06 approve != content
      change); no extract and no operand row (PDF-06, D-13, T-09-01)
  - extract/operand approves both take an EXPLICIT field_ids list riding the
      ledger row: an omitted field is not covered and later approvals never
      widen an earlier operand license (D-14)
  - D-16 conflict groups via op_culvert_edit / apply_batch_edits
      set_conflict_group: both sides stay extract-approvable, operand approve
      is refused while the group's values disagree, and both values stay
      stored — no winner is chosen (D-16); read_xlsx_evidence carries a prior
      cell conflict_group forward on re-read
  - ops.op_culvert_convention_propose / op_culvert_convention_approve /
      op_culvert_operand_approve (reviewer gate, verify_sources, token_valid
      culvert_convention precondition, extract-confirmed precondition,
      conflict_state refusal) + conventions items in op_pending (gate
      culvert_convention, action approve)
  - D-15 batch edits: op_culvert_edit accepts a JSON LIST of
      {id, op: set_value|set_raw|drop|set_conflict_group, payload} — every id
      validated BEFORE anything is applied (refusal applies nothing, names
      candidates), then one before/after preview entry per patch, the
      artifact is rewritten (new_hash; prior tokens go stale) and no ledger
      row is appended (D-15, D-16, MAP-06)
  - audit _current_hashes emits culvert:extract:{id},
      culvert:convention:{region_id} and culvert:operand:{evidence_id}
      (recomputed operand views under run/culvert/operands/ with the stored
      field list) so classify_decisions marks all three gates effective
      (T-09-07)
  - CLI `kcs culvert --batch-edit / --propose-convention /
      --approve-convention / --approve-operand` and MCP
      culvert_convention_propose / culvert_convention_approve /
      culvert_operand_approve (driver=mcp); culvert_edit patches accept dict
      | list[dict]
affects: [09-07-approve-close, 11-culvert-takeoff]

# Actuals (#2632)
actuals:
  tokens: 16365
  tasks: 2
  commits: 4
  plan_head_before: 1da2030216d7598dec490c7840d55824ccd085cb

# Tech tracking
tech-stack:
  added: []  # no new packages (T-09-SC accepted)
  patterns:
    - "Convention approve rewrites NOTHING: the token hashes the stored table
       with summary_hash, so a later table edit stale-dates it by content
       alone (same MAP-06 shape as dossier/region approvals)"
    - "Operand license scope is persisted, not inferred: the operand view
       artifact run/culvert/operands/{eid}.json stores field_ids and
       evidence/convention hashes; audit recomputes the hashes over CURRENT
       content with the STORED field list, so edits and re-proposals
       stale-date the token without ledger circularity (D-14, T-09-07)"
    - "Evidence ids resolve by scanning run artifacts (load_evidence walks
       proposals/grids/xlsx cells under _valid_section_name-guarded paths),
       never by parsing the id — a convention or operand on any of the three
       record kinds works through one path (T-09-03)"
    - "Batch edits validate every id first, then apply in order with a
       before/after preview captured BEFORE mutation; the xlsx cell branch
       rewrites the whole containing evidence file, not just the cell dict"

key-files:
  created:
    - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-06-red-task1.json
    - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-06-red-task2.json
  modified:
    - src/kcs_core/culvert.py
    - src/kcs_core/ops.py
    - src/kcs_core/audit.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_evidence.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "Approving a convention table approves NO value and writes no
     extract/operand row: units are confirmed, numbers are not (PDF-06,
     D-13); the operand gate refuses with an error naming the convention
     before any token_valid culvert_convention row exists"
  - "The convention table is re-derived on every propose (never mutated by
     approve); conflicts between two sources are stored as a conflict_group
     id where both values stay raw until a human resolves them — operand
     approve is refused while the group disagrees (D-16)"
  - "extract/operand tokens record field_ids ON THE ROW (never inside the
     hashed payload), so the license scope is auditable in approvals.json
     while the content hash still covers the evidence record (D-14)"
  - "op_culvert_edit list branch returns the batch preview in
     canonical_payload; the triple payload_hash covers the batch dict and
     payload.new_hash covers the rewritten artifact"
  - "op_pending surfaces every unapproved convention as gate
     culvert_convention action approve beside the existing extract/reject
     items, so the agent sees the convention gate in the standard queue"

patterns-established:
  - "Culvert convention loop: propose_conventions -> op_pending
     culvert_convention approve -> approve_conventions (token only) ->
     op_culvert_operand_approve (extract-confirmed fields only, disagreement
     refuses); batch edits via op_culvert_edit list never approve (D-13,
     D-15, D-16, MAP-05, MAP-06)"

requirements-completed: [PDF-06]

# Coverage metadata (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "Per-region/column convention gate: propose_conventions
      writes run/culvert/conventions/{region_id}.json (unit in {mm, m,
      unknown}, decimal mark, grouping marks, diameter symbol, count flag,
      raw -> PROPOSED examples, status proposed); approving writes only a
      culvert_convention approval row hashing the stored table — no value is
      approved, no extract/operand row written, and the operand gate refuses
      until the row exists (PDF-06, D-13, T-09-01)"
    requirement: PDF-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf06_convention_required_before_operand_approve"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf06_table_numbers_not_forced_through_tim"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_culvert_operand_requires_convention_envelope"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-14 explicit field lists: extract and operand approves
      both record exactly the named field_ids on the ledger row, an omitted
      field is not covered, a later extract of that field is a NEW list and
      the earlier operand license is never widened (operand view field_ids
      stay fixed)"
    requirement: PDF-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_d14_partial_field_list"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-16 conflict groups: a conflict_group id written through
      op_culvert_edit keeps both sides extract-approvable while operand
      approve is refused with a reasons list naming the disagreement and
      both values stay stored; a refusal appends nothing (D-16)"
    requirement: PDF-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_d16_extract_not_operand_on_conflict"
        status: pass
    human_judgment: false
  - id: D4
    description: "D-15 batch edits with preview: one unknown id applies
      nothing and names candidates; a batch of known ids applies in order
      with one before/after entry per patch, rewrites the artifact
      (payload.new_hash == summary_hash(after), != summary_hash(before)),
      appends no ledger row and stale-dates a prior extract token
      (D-15, MAP-06)"
    requirement: MAP-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_d15_batch_unknown_id_refused"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_d15_batch_preview_stales_token"
        status: pass
    human_judgment: false
  - id: D5
    description: "CLI and MCP surface: kcs culvert --batch-edit /
      --propose-convention / --approve-convention / --approve-operand and
      MCP culvert_convention_propose / culvert_convention_approve /
      culvert_operand_approve; INTEGRATE_TOOLS carries the three new tool
      names; the operand tool returns the five-key D-10 envelope, refuses
      without the convention row and grants with driver=mcp + agent_param
      human_evidence after (PDF-06, D-13, MAP-05)"
    requirement: MAP-05
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_culvert_operand_requires_convention_envelope"
        status: pass
    human_judgment: false
  - id: D6
    description: "Audit projection: _current_hashes emits
      culvert:extract:{id}, culvert:convention:{region_id} and
      culvert:operand:{evidence_id} (operand views recomputed from
      run/culvert/operands/ with the stored field list) and
      classify_decisions marks the convention and operand rows effective
      (T-09-07)"
    requirement: PDF-06
    verification:
      - kind: unit
        ref: "ad-hoc audit projection check: full pdf06 flow through _current_hashes + classify_decisions marks culvert_convention/culvert_operand effective"
        status: pass
    human_judgment: false

# Metrics
duration: 26min
completed: 2026-09-10
status: complete
---

# Phase 9 Plan 06: PDF-06 Convention Gate + Dual Confirm + Batch Edits Summary

**Per-region/column convention tables gate operand approvals (units confirmed,
values never), extract/operand confirms carry explicit field lists, a
conflict_group keeps both contradicting sources stored without a winner, and
batch edits preview before/after while stale-dating tokens
(PDF-06, D-13, D-14, D-15, D-16).**

## Performance

- **Duration:** ~26 min (commit window 06:39:52Z-06:55:32Z plus test-authoring
  before the first commit)
- **Completed:** 2026-09-10
- **Tasks:** 2 of 2
- **Files modified:** 7 source/test files + 2 RED evidence records created

## Accomplishments
- Task 1 (PDF-06, D-13, D-14, D-16): `culvert.propose_conventions` /
  `approve_conventions` (per-column unit/decimal/grouping/diameter/count with
  raw -> PROPOSED examples; approve writes ONLY a culvert_convention token over
  the stored table), `extract_confirmed_fields` + explicit `field_ids` on
  extract and operand tokens (omitted fields stay unapproved, licenses never
  widen), conflict groups via op_culvert_edit with `conflict_state` refusal on
  operand while values differ (both values stay stored),
  `ops.op_culvert_convention_propose/_approve/op_culvert_operand_approve` +
  conventions items in op_pending, audit `_current_hashes` emits
  culvert:extract/convention/operand keys and classify_decisions marks them
  effective; the pinned Wave 0 pdf06 red (the plan's own
  test_pdf06_convention_required_before_operand_approve) flipped green
- Task 2 (D-15, MAP-05, MAP-06): `apply_batch_edits` with validate-all-ids-first
  (refusal applies nothing and names candidates), one before/after preview per
  patch, artifact rewrite + new_hash and NO ledger row (edit is not an
  approve); op_culvert_edit accepts a JSON list beside the single-patch dict;
  CLI --batch-edit/--propose-convention/--approve-convention/--approve-operand;
  MCP culvert_convention_propose/culvert_convention_approve/culvert_operand_approve
  typed tools (driver=mcp); INTEGRATE_TOOLS + PROPOSAL_APPROVE_NAMES updated
- Verification: Task 1 four tests pass, full suite 411 passed at Task 1 close
  and 414 passed after Task 2; `git diff --stat tests/golden/` empty; ad-hoc
  audit projection check marks culvert_convention and culvert_operand rows
  effective in classify_decisions

## Task Commits

Each task was committed atomically (RED before GREEN per task):

1. **Task 1: Convention gate + dual extract/operand confirm (PDF-06, D-13,
   D-14, D-16)** - `5f41fc8` (test RED) + `df8ae50` (feat GREEN)
2. **Task 2: Batch edits with preview + CLI/MCP (D-15)** - `a4ba230` (test
   RED) + `2366a1b` (feat GREEN)

**Plan metadata:** `docs(09-06)` — committed together with STATE/ROADMAP/
REQUIREMENTS below.

## Files Created/Modified
- `src/kcs_core/culvert.py` - load_evidence, evidence_field_ids,
  extract_confirmed_fields, conflict_state, _convention_json_path,
  propose_conventions, approve_conventions, _operand_view_path, operand_view,
  write_operand_view, _operand_token, _BATCH_OPS, apply_batch_edits,
  _culvert_token field_ids param, _PATCH_KEYS conflict_group, read_xlsx_evidence
  conflict_group carry-forward, _GROUPING_MARK/_DIAMETER_SYMBOLS/
  _propose_column/_convention_columns
- `src/kcs_core/ops.py` - op_culvert_convention_propose,
  op_culvert_convention_approve, op_culvert_operand_approve, op_culvert_edit
  list routing, op_pending conventions items, extract approve field_ids
- `src/kcs_core/audit.py` - _current_hashes emits culvert:extract:{cid},
  culvert:convention:{rid} and culvert:operand:{eid}
- `src/kcs_cli/main.py` - --batch-edit/--propose-convention/
  --approve-convention/--approve-operand routing + imports
- `src/kcs_mcp/server.py` - culvert_convention_propose,
  culvert_convention_approve, culvert_operand_approve; culvert_edit patches
  dict | list[dict]
- `tests/test_culvert_evidence.py` - test_d14_partial_field_list,
  test_d16_extract_not_operand_on_conflict, test_d15_batch_unknown_id_refused,
  test_d15_batch_preview_stales_token
- `tests/test_kcs_mcp.py` - INTEGRATE_TOOLS/PROPOSAL_APPROVE_NAMES + three
  new names; test_culvert_operand_requires_convention_envelope

## Decisions Made
- Approving a convention table rewrites nothing: the token hashes the STORED
  table, so any later table edit (re-proposal) stale-dates the operand gate by
  content alone — same MAP-06 shape as dossier/region approvals.
- The convention table stays a per-region/column PROPOSAL: units are confirmed
  by approve, numbers are never touched by it, and the operand approve refuses
  with an error naming the convention until a token_valid culvert_convention
  row exists (PDF-06, D-13).
- The operand license scope is persisted in run/culvert/operands/{eid}.json
  (field_ids + hashes): audit recomputes hashes over CURRENT content with the
  STORED field list, so edits/re-proposals stale-date the token and the field
  list is auditable in approvals.json without ledger circularity (D-14,
  T-09-07).
- conflict_group rides the SAME evidence records on both sides of a
  contradiction (pdf proposal raw "12.5" vs xlsx cell 1043.15): both sides can
  extract-approve independently, operand approve is refused while the values
  differ, and a refusal writes nothing to the ledger (D-16).
- op_culvert_edit's list branch keeps the single-patch dict working, so the
  D-09 supplement path and the D-16 conflict_group patch stay untouched.
- apply_batch_edits refuses set_value/set_raw on xlsx CELL records (a cell
  number change is a D-09 human_supplement with its own citation) while grids
  and pdf fields accept them.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] apply_batch_edits never wrote the artifact for grid/field
kinds**
- **Found during:** Task 2 RED
- **Issue:** the Task 1 batch path set the container path only for xlsx cell
  records; grid and pdf-field batches crashed with `AttributeError: 'NoneType'
  object has no attribute 'write_text'` at culvert.py:2233 — exactly the
  D-15 target test's planned behaviour, exposed by the Task 2 RED.
- **Fix:** a single `artifact` variable (cell container for kind cell, the
  loaded evidence path otherwise) is used for the write and the returned path.
- **Files modified:** src/kcs_core/culvert.py
- **Committed in:** 2366a1b

**Total deviations:** 1 auto-fixed (1 x Rule 1). One test-side correction
inside the GREEN step: the D-15 preview assertion initially read
`data.payload_hash` (the batch-dict hash) where the contract key is
`canonical_payload.new_hash` (the artifact hash) — corrected to assert
`payload["new_hash"] == summary_hash(after)` before the verify command went
green.
**Impact on plan:** none on the contract — every artifact the plan names
exists with the planned behaviour.

## TDD Gate Compliance
- Task 1 follows the full cycle: RED `test(09-06)` `5f41fc8` (evidence
  09-06-red-task1.json, verdict RED_EVIDENCE_OK, 1 pass / 3 fail — the pinned
  Wave 0 pdf06 red plus the two new d14/d16 tests failing on the missing
  convention/operand ops) precedes GREEN `feat(09-06)` `df8ae50`.
- Task 2 follows the full cycle: RED `test(09-06)` `a4ba230` (evidence
  09-06-red-task2.json, verdict RED_EVIDENCE_OK, 1 pass / 3 fail —
  AttributeError on the broken grid/field artifact write, missing MCP tools,
  names != INTEGRATE_TOOLS) precedes GREEN `feat(09-06)` `2366a1b`.
  test_d15_batch_unknown_id_refused already passed at RED because the
  validate-all-ids-first loop was built in Task 1 for the D-16 routing; the
  record flags it as not a target of that RED.
- Both RED evidence records were validated with `gsd_run check
  tdd-red-evidence` (verdict RED_EVIDENCE_OK) BEFORE their feat commits; the
  TAP outputs are mechanical projections of the real pytest verdicts with
  honest counts (the checker only parses node:test TAP).
- No refactor commit: no post-green cleanup changed behaviour.

## Issues Encountered
- The plan's Task 1 needed the batch machinery early: D-16's conflict_group
  writes route through op_culvert_edit, so apply_batch_edits and the list
  routing were built in Task 1 while their tests stay in Task 2 — the Task 2
  RED then exposed the real defect in that early code (documented as the
  deviation above) instead of a missing function.
- Pre-existing ruff E741 in culvert.py (09-02 scope code, shifted to line
  1114) and tests/test_kcs_mcp.py:534 — out of scope, already logged to
  `deferred-items.md`, not fixed (no pre-commit hooks run ruff, so nothing
  blocked).
- EVAL prep markdown and the full-suite golden regression are plan 09-07; the
  extractor accuracy claim stays accuracy_not_demonstrated (EVAL unchanged).

## Known Stubs

None - no placeholder values, empty data sources or TODO markers were left.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- 09-07 owns MAP-05/MAP-06 close-out (eval prep artifacts, full-suite green,
  goldens byte-identical); the culvert evidence surface this plan adds is
  final: run/culvert/conventions/{region_id}.json (status proposed ->
  approved-by-token), run/culvert/operands/{eid}.json (field_ids license) and
  the culvert:convention/culvert:operand audit keys are the Phase 11 intake
  contract — changing them needs re-approval of every run
- The agent-visible gate queue is complete: op_pending now lists
  culvert_convention items (action approve) beside the extract/reject and
  issue-group items, so a run's remaining human steps are visible in one
  envelope
- Two-source contradictions stay honest: operand approve is refused while a
  conflict_group disagrees and both values stay stored — Phase 11 must not
  consume a disagreeing group without a human resolution

---
*Phase: 09-vector-pdf-and-xlsx-evidence*
*Completed: 2026-09-10*

## Self-Check: PASSED

- Files verified on disk: src/kcs_core/culvert.py, src/kcs_core/ops.py,
  src/kcs_core/audit.py, src/kcs_cli/main.py, src/kcs_mcp/server.py,
  tests/test_culvert_evidence.py, tests/test_kcs_mcp.py,
  09-06-red-task1.json, 09-06-red-task2.json, 09-06-SUMMARY.md
- Commits verified: 5f41fc8 (test RED), df8ae50 (feat convention/dual confirm),
  a4ba230 (test RED), 2366a1b (feat batch/CLI/MCP)
- Commits measured from ledger gsd-plan-head-before-09-06 (base 1da2030): 4
  production commits (2 task commits + 2 RED test commits) — actuals.commits
  records exactly those 4 measured at SUMMARY write; docs commits (RED
  evidence records, this self-check record, plan metadata) ride the same
  ledger afterwards
- Task 1's four tests pass; Task 2 verify command 5 passed (incl.
  test_proposal_approve_not_combined); full suite 414 passed;
  git diff --stat tests/golden/ empty