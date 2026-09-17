---
phase: 12-reconciliation-and-controlled-outputs
plan: 02
subsystem: culvert-reconcile decisions
tags:
  - decimal
  - culvert
  - reconciliation
  - group-approve
  - adjustment
  - exclusion
  - cli
  - mcp

requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "culvert_reconcile propose_rows / rows_path / group_slices / group_payload; culvert:reconcile audit key; shared group token shape"
  - phase: 11-culvert-takeoff
    provides: "takeoff qty_native lines, status vocabulary (missing_operand), propose_exclusions"
  - phase: 09-culvert-evidence
    provides: "classify_decisions / _current_hashes gate matching, culvert_reconcile checkpoint vocabulary"

provides:
  - "group rows: match_level group with members[] listed by scope_id, takeoff.value the sum of ok non-part members, group_id-keyed"
  - "unmatched exclusions.json identities proposed as their own unresolved rows (WR-05)"
  - "apply_adjustment: adjustment {value, decision_id, note, role, reviewer} plus after_adjustment in its own column"
  - "approve_group: group-slice content hash, row_ids deselect, culvert_reconcile ledger token"
  - "op_culvert_reconcile_approve / op_culvert_reconcile_adjust plus --reconcile-approve / --reconcile-adjust and two MCP typed tools"

affects:
  - 12-03
  - 12-04
  - 12-05
  - 12-06

actuals:
  tokens: 9849
  tasks: 3
  commits: 3

plan_head_before: d7d8f8645b3505793c6f56a827cb5a0210652fdb

tech-stack:
  added: []
  patterns:
    - "one content shape (group_payload {group_id, rows}) hashed by propose, op_pending, approve_group and audit._current_hashes"
    - "deselect = group_selected false: the row stays in rows.json, leaves the group hash, and is re-selectable"
    - "a row is addressed by row_id or scope_id and only when exactly one match exists (T-12-03)"
    - "adjustment decision_id is a content hash over identity + value + note + role + reviewer"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert_reconcile.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_reconcile.py
    - tests/test_kcs_mcp.py

decisions:
  - "after_adjustment = BVTC side + adjustment (both sides required), not takeoff + adjustment — the REC-02 acceptance body pins the BVTC reading (see Deviations)"
  - "the adjustment column is computed into the row only: it replaces no bvtc/takeoff/expected value and no purchase base unless `role` names that use (D-03)"
  - "row_ids selects the group's content by exclusion: a row left out keeps group_selected false and leaves the hash, so selection is reflected in the hashed content"
  - "the adjust path takes no official-reviewer gate because it is an EDIT — no ledger row is appended (D-11); the approve path gates first (T-12-04)"

metrics:
  duration: 21m
  completed: 2026-09-17
  tasks: 3
  files: 6

status: complete
---

# Phase 12 Plan 02: Group Form, Adjustment Column and Group Approve Summary

One BVTC total against N same-scope takeoff details becomes an explicit group row whose members are listed rather than back-allocated, an unmatched exclusion surfaces instead of vanishing behind a total, and an adjustment lives in its own column with its own decision id beside a group approval that hashes exactly the group slice it covers.

## Performance

- **Duration:** 21m (base `d7d8f86` 17:14 → `697d178` 17:35, +07:00)
- **Tasks:** 3/3
- **Commits:** 3 (measured `git rev-list --count d7d8f86..HEAD`)
- **Files:** 6 changed, 722 insertions, 38 deletions

## Task Commits

| # | Task | Commit | Files |
| - | ---- | ------ | ----- |
| 1 | Group form and unmatched exclusions | `026e0e8` | src/kcs_core/culvert_reconcile.py, tests/test_culvert_reconcile.py |
| 2 | Isolated adjustment column | `07d22cc` | src/kcs_core/culvert_reconcile.py, src/kcs_core/ops.py |
| 3 | Group approve plus CLI and MCP | `697d178` | src/kcs_core/culvert_reconcile.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_kcs_mcp.py |

## What Landed

**Group form (D-02).** A BVTC cell whose binding names two or more scopes and that matches
two or more takeoff details of its material+component+unit is ONE `match_level: "group"` row:
`bvtc.value` is the single total, `takeoff.value` is the Decimal sum of the ok non-part
members, `takeoff.scope_id` is `null` with `formula: "group_sum"`, and every member is listed
by its own `scope_id` in `members[]` with its own qty/rollup/status/reason. No member carries
an invented `bvtc` key and the total is never back-allocated. A `rollup: "part"` child is
listed but not summed, so parent+part is never double-counted. A detail that carries its own
BVTC reading is a line pair and is never absorbed into a group.

**Exclusions (WR-05).** `_exclusions(run_dir)` reads `run/culvert/takeoff/exclusions.json`
directly (no new import) and every identity that matched no group becomes its own
`match_level: "exclusion"` row with both sides null, status pending and a reason naming the
identity — an out-of-scope item can no longer disappear behind a total.

**Adjustment column (D-03).** `apply_adjustment(run_dir, row_id, value, note="", role="display_only", reviewer=None)`
writes exactly one row of `rows.json`: `adjustment {value, decision_id, note, role, reviewer}`
where `decision_id` is a content hash over the row identity plus value/note/role/reviewer, and
`after_adjustment` beside it. `difference` keeps the pre-adjustment exact subtraction.
`results.json` and `lines.json` are handed to no writer, no ledger row is appended, and
`takeoff.compute` is never called.

**Group approve (D-04).** `approve_group(run_dir, group_id, reviewer, driver="cli", row_ids=None)`
hashes `group_payload(group_id, members)` — the same content shape `op_pending` and
`audit._current_hashes` use — and appends one `culvert_reconcile` ledger token. `row_ids`
deselects the rows the engineer did not keep: a deselected row keeps `group_selected: false`,
stays in `rows.json` with its own status (it stays pending and is listed on the DRAFT sheet),
leaves the group hash, and a later call re-selects it. An unknown `row_id` refuses the whole
call; a group with no selected row refuses too.

**Drivers.** `op_culvert_reconcile_approve` (official reviewer gate first, then
`write_approvals`) and `op_culvert_reconcile_adjust` (edit path, `--row-id` + `--value`
required). CLI: `--reconcile-approve/--group-id/--row-ids` and
`--reconcile-adjust/--row-id/--value/--role/--note`. MCP: `culvert_reconcile_approve`
(driver mcp) and `culvert_reconcile_adjust`, both immediately before `host_probe`, with
`INTEGRATE_TOOLS` gaining both names and `PROPOSAL_APPROVE_NAMES` gaining the approve name only.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The adjust op had to land with the core function, not one task later**

- **Found during:** Task 2
- **Issue:** Task 2's `<verify>` runs `test_rec02_adjustment_isolated`, whose body imports
  `op_culvert_reconcile_adjust` from `kcs_core.ops` — but Task 2's action says "Product
  op/CLI/MCP is Task 3" and its `files_modified` list omits `src/kcs_core/ops.py`. The task's
  own success criterion is unreachable without the op.
- **Fix:** `op_culvert_reconcile_adjust` was written in Task 2 and committed with `07d22cc`;
  the CLI and MCP halves stayed in Task 3 as the plan says.
- **Files modified:** src/kcs_core/ops.py
- **Commit:** `07d22cc`

### Plan-compliance corrections (no commit boundary of their own)

The plan text and the 12-01 Wave 0 acceptance bodies disagree on three points. The bodies are
this plan's acceptance contract and were left byte-for-byte untouched, so the code follows the
bodies and each difference is recorded here.

1. **`after_adjustment` is BVTC-based, not takeoff-based.** The plan states
   `after_adjustment = takeoff.value + adjustment.value` in three places (the interfaces
   block, the Task 2 action, and the Task 2 behaviour note). `test_rec02_adjustment_isolated`
   pins a run with BVTC `10` and takeoff `12`, applies adjustment `0`, and asserts
   `after_adjustment == "10"` — the BVTC reading, never the takeoff one. The formula
   implemented is therefore `bvtc.value + adjustment.value`, and it is named in the
   `_after_adjustment` docstring. The plan's co-requirement that a missing takeoff side leaves
   the column JSON `null` is preserved: `_after_adjustment` returns `None` unless **both**
   sides are present, so "missing takeoff → null" still holds and the digit zero is still
   never substituted. Flagged for `/gsd-verify-work`: if the takeoff-based formula is the
   intended contract, the acceptance body — not the implementation — is what has to change,
   and that is a 12-01/12-02 test edit, not an executor decision.
2. **`role: "design"` is accepted.** The plan's stated role set is
   `display_only / purchase_base / reference_expected`; the acceptance body passes
   `role="design"` and asserts `env["status"] == "ok"`, so `ADJUSTMENT_ROLES` is the closed
   4-tuple `("display_only", "design", "purchase_base", "reference_expected")`. The default
   stays `display_only` (D-03): the after-adjustment column is not a purchase base or the
   reference expected value unless `role` says so.
3. **The op's fourth positional parameter is `reviewer`.** The plan's interfaces sentence
   names it `note`, which is unimplementable: the body calls
   `op(..., "Tran Thi Lan", note="basis", role="design")`, and a positional `note` would raise
   `TypeError: got multiple values for argument 'note'`. `op_culvert_reconcile_adjust` is
   `(run, row_id, value, reviewer=None, note="", role="display_only")`; the core
   `apply_adjustment` keeps the plan's literal `note` in fourth position and `reviewer` last.

### Documented design notes

- **`row_ids` ride the token but are not a separate hash input.** The plan's must-have truth
  says the group hash covers "group_id plus selected row_ids plus each row impact". The shared
  content shape is `group_payload(group_id, rows)` — hashed identically by `propose`,
  `op_pending`, `approve_group` and `audit._current_hashes` — and `audit.py` is not in this
  plan's `files_modified`, so the shape cannot change unilaterally. The selection is still
  reflected in the hash, by exclusion rather than by an extra key: deselecting a row removes it
  from `rows`, which changes the hashed content, so a re-approve after a deselect is a
  different hash and edits to any kept member stale-date the group. The token additionally
  carries the explicit `row_ids` list for the audit trail.
- **`adjustment.reviewer` is an additive key** inside the adjustment block, so the audit pack
  can show who recorded the adjustment. It is inside `decision_id`'s hash input, so a different
  reviewer is a different decision.

## Verification

| Check | Command | Result |
| ----- | ------- | ------ |
| Task 1 `<verify>` | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py::test_rec02_group_form tests/test_culvert_reconcile.py::test_rec02_exclusion_unmatched tests/test_culvert_reconcile.py::test_rec01_two_sides_difference_status -q` | 3 passed |
| Task 2 `<verify>` | `...::test_rec02_adjustment_isolated ...::test_rec01_missing_side_is_none -q` | 2 passed |
| Task 3 `<verify>` | `...::test_rec02_group_approve ...::test_rec02_adjustment_isolated tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher -q` | 4 passed (with `test_proposal_approve_not_combined`) |
| Reconcile file | `tests/test_culvert_reconcile.py -q` | 8 passed, 2 failed (both REC-03, owned by 12-04) |
| Full suite | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` | 490 passed, 7 failed — every failure a body owned by 12-03/12-04/12-05/12-06 |
| Golden fixtures untouched | `git diff --stat -- tests/golden/` | 0 lines |
| Acceptance bodies untouched | `git diff` over the three REC-02 bodies | no change |

### Deliberately RED, owned by later plans

Baseline was 10 RED bodies; 12-02 turned its three green and touched none of the other seven.

| Body | Owner |
| ---- | ----- |
| `test_doc04_quantity_workbook` | 12-05 |
| `test_doc05_purchase_pending_missing_field` | 12-03 |
| `test_doc05_purchase_rule_gate` | 12-03 |
| `test_doc07_whole_set` | 12-06 |
| `test_doc07_two_step` | 12-06 |
| `test_rec03_reference_preparing` | 12-04 |
| `test_rec03_not_filename_authority` | 12-04 |

## Known Stubs

None. Every key written is either read back by an existing consumer (the group hash by
`audit._current_hashes`, `row_ids` and `adjustment` by the later plans' `after_adjustment`
consumers) or is the row's own recorded decision. No placeholder value, empty array or
unwired data source was introduced, and no stub was logged to `.planning/WINDOWS.md`.

## Threat Flags

None beyond the plan's `<threat_model>`. T-12-03 (row-only write) is enforced by `_find_row`
refusing anything but exactly one match and by the adjust path opening `rows.json` alone;
T-12-04 by the reviewer gate running before any write on approve and by the absence of any
skip/force flag on either driver; T-12-06 by `rows_path` continuing to route through
`pdfimg.require_run_artifact` with `_slug` on any id that reaches a filename.

## Decisions Made

- A group SAYS it is a group: `match_level: "group"` with `members[]`, the sum of ok non-part
  members, and no back-allocation of the BVTC total onto members (D-02).
- An exclusion whose identity matched nothing becomes a row that names the unmatched identity
  rather than a silent drop (WR-05).
- The adjustment column is computed into the row only and replaces no other number unless its
  `role` names that use (D-03); the default role is `display_only`.
- Deselect is recorded, not deleted: `group_selected: false` keeps the row visible and pending
  while removing it from the group hash (D-04).
- The adjust path is an EDIT with no ledger row; only the approve path writes a token (D-11).

## Self-Check

Files exist:

- [x] `src/kcs_core/culvert_reconcile.py` (modified: group rows, exclusions, apply_adjustment, approve_group)
- [x] `src/kcs_core/ops.py` (modified: op_culvert_reconcile_adjust, op_culvert_reconcile_approve)
- [x] `src/kcs_cli/main.py` (modified)
- [x] `src/kcs_mcp/server.py` (modified)
- [x] `tests/test_culvert_reconcile.py` (modified: test_rec02_group_form)
- [x] `tests/test_kcs_mcp.py` (modified)

Commits exist: `026e0e8`, `07d22cc`, `697d178` — all three present on `docs/phase-07-context`.

## Self-Check: PASSED
