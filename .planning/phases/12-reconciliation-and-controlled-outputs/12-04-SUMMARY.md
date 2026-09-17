---
phase: 12-reconciliation-and-controlled-outputs
plan: 04
subsystem: culvert-reference
tags:
  - decimal
  - culvert
  - reference-set
  - golden
  - gate
  - cli
  - mcp

requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "rows.json row model + group_slices, the culvert:reconcile audit key (12-01/12-02), the culvert_reconcile group token"
  - phase: 11-culvert-takeoff
    provides: "RULE_KINDS, rule_path / _token_valid_rule, takeoff/results.json qty_native + per-line status/rollup/roles"
  - phase: 09-culvert-evidence
    provides: "bound cell artefacts (xlsx/ + grids/) with locator + source_sha256 + conflict_group + issue, SCOPE_COMPONENTS, scope.json confirmed flags"

provides:
  - "culvert_reconcile.reference_path / prepare_reference / close_reference / verify_reference over the D-13 mandatory scope"
  - "run/culvert/reference.json: status preparing until the WHOLE scope can close, then one versioned closed payload (sources, rows, rules, mandatory_scope)"
  - "op_culvert_reference_close (official reviewer gate) + op_culvert_reference_verify; CLI --reference-close/--reference-verify; MCP culvert_reference_close/culvert_reference_verify"
  - "gate culvert_reference keyed culvert:reference, hashed over the closed payload, and the audit blocker that keeps the culvert domain unaccepted until it is closed AND current"

affects:
  - 12-05
  - 12-06
  - 13

actuals:
  tokens: 10430
  tasks: 3
  commits: 3

plan_head_before: e64a91021c0842f345ce931441ff50fb803b62cd

tech-stack:
  added: []
  patterns:
    - "a golden is one versioned artefact over the WHOLE mandatory scope: anything missing rewrites the set as preparing with the blockers instead of closing a part"
    - "an expected value carries the side it came from, a locator and the source sha256 it was read from; a filename, a purchase count and an unresolved conflict are never authority"
    - "the step-1 gate gets its own content key registered before the areas:confirm fall-through, and closing it writes no release token"
    - "a version is derived from the content, so re-closing an unchanged set is the same artefact and its token stays current"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert_reconcile.py
    - src/kcs_core/ops.py
    - src/kcs_core/audit.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_reconcile.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "the reference set is ONE unit: a mandatory row that is pending or conflict, or lacks an effective decision, a locator-bearing expected or a rule table token, keeps the whole set preparing — the keep-with-null arm of plan condition (a) is deliberately NOT implemented because the same plan's truth 1 and condition (b) require data and no pending row (D-13: 'còn thiếu thì giữ đang chuẩn bị')"
  - "the expected side is picked, never inferred from a name: the approved BVTC design value, or the after-adjustment column when that row's decision declares role reference_expected (D-03); REFERENCE_ROLES is the refusal vocabulary that keeps a purchase/stock/order count out of the golden"
  - "a mandatory row needs a CURRENTLY effective culvert_reconcile decision: _effective_tokens reuses audit._current_hashes, so 'effective' means exactly what the audit classifier reports, and a stale or superseded group token closes nothing"
  - "verify_reference compares the closed set with what the run displays now and re-checks the pinned source sha256, raising on the FIRST divergence with row, expected, displayed and locator; a set that is not closed RETURNS a preparing report (the Wave-0 body's contract) instead of raising"
  - "the version is content-addressed (preparing-<hash12> / closed-<hash12>), not a counter: an idempotent re-close rewrites one identical artefact, so the step-1 token stays current instead of stale-dating itself"
  - "closing the reference is D-15 STEP 1 only: gate culvert_reference, no culvert_release row, no file promotion, and _culvert_blockers keeps the culvert domain unaccepted until the set is closed AND the token still hashes it"

metrics:
  duration: 15m
  completed: 2026-09-17
  tasks: 3
  files: 7

status: complete

requirements-completed:
  - REC-03

coverage:
  - id: D1
    description: "The reference set stays `preparing` while any mandatory row lacks data, a decision or a rule, and closes as ONE versioned artefact with sources, rows and rule hashes"
    requirement: REC-03
    verification:
      - kind: unit
        ref: "tests/test_culvert_reconcile.py#test_rec03_reference_preparing"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_reconcile.py#test_rec03_reference_verify_synthetic"
        status: pass
    human_judgment: false
  - id: D2
    description: "Expected values carry role + locator + source sha256 and never come from a workbook stem that claims to be the standard"
    requirement: REC-03
    verification:
      - kind: unit
        ref: "tests/test_culvert_reconcile.py#test_rec03_not_filename_authority"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_reconcile.py#test_rec03_reference_filename_not_authority"
        status: pass
    human_judgment: false
  - id: D3
    description: "An unresolved conflict (WR-04 conflict_group), a missing side and a procurement count can never become an expected value; the close names the reason instead"
    requirement: REC-03
    verification:
      - kind: unit
        ref: "tests/test_culvert_reconcile.py#test_rec03_reference_conflict_cannot_close"
        status: pass
    human_judgment: false
  - id: D4
    description: "verify_reference compares displayed vs expected on a synthetic labelled set and fails closed on the first divergent row (expected 10 vs displayed 12) or a pinned source sha that moved"
    requirement: REC-03
    verification:
      - kind: unit
        ref: "tests/test_culvert_reconcile.py#test_rec03_reference_verify_synthetic"
        status: pass
    human_judgment: false
  - id: D5
    description: "Close/verify are reachable from CLI and MCP, the token is its own audit key (never areas:confirm, never culvert_release), and closing writes no release token"
    requirement: REC-03
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_culvert_reference"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D6
    description: "The reference set is a decision artifact an engineer must judge: is the whole scope really closed as one golden, and is a step-1 close clearly not a release?"
    requirement: REC-03
    verification: []
    human_judgment: true
    rationale: "D-13/D-15 is a judgment about what the golden MEANS for the handover — a closed set that the engineer does not accept as the culvert's reference is a process failure no automated comparison can see."
---

# Phase 12 Plan 04: Versioned Culvert Reference Set Summary

The culvert golden became one versioned artefact over the whole mandatory scope — preparing until every row has both sides, an effective group decision and a locator-bearing expected, and closed as a step-1 token that licenses no file.

## Performance

- **Duration:** 15 min (base `e64a910` 17:52 → `8ef7ac6` 18:07, +07:00)
- **Tasks:** 3/3
- **Commits:** 3 (measured `git rev-list --count e64a910..HEAD`)
- **Files:** 7 changed, 775 insertions, 9 deletions

## Task Commits

| # | Task | Commit | Files |
| - | ---- | ------ | ----- |
| 1 | Preparing vs closed reference | `b43416c` | src/kcs_core/culvert_reconcile.py, src/kcs_core/ops.py |
| 2 | Filename is not authority; verify synthetic | `c91bf2d` | src/kcs_core/culvert_reconcile.py, src/kcs_core/ops.py, tests/test_culvert_reconcile.py |
| 3 | CLI/MCP close and verify; register culvert_reference | `8ef7ac6` | src/kcs_core/audit.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_kcs_mcp.py |

## What Landed

**One mandatory scope, derived from what the run recorded (D-13, RESEARCH open question 3).**
`_mandatory_scope` takes the confirmed `culvert.SCOPE_COMPONENTS` from `scope.json` plus every
reconcile row `group_slices` still carries (a row deselected by a group approve has left the
group). It is never derived from what happens to be complete: a run whose scope is empty is
refused outright, because an empty set is never called the whole culvert's golden.

**Preparing is the resting state (`test_rec03_reference_preparing`).** `op_culvert_reference_close`
on the Wave-0 fixture (BVTC 10 vs takeoff 12, one mismatch row, no approvals) rewrites
`run/culvert/reference.json` with `status: preparing`, a version and the blocker list, appends no
`approvals.json` row, and reports `paused`. A close that cannot close leaves a readable statement
of exactly what is missing instead of a partial set.

**An expected value is a locator plus a decision, never a name (D-13, A7).**
`_expected_of` picks the row's approved BVTC design value, or the after-adjustment column when
that row's decision declares `role: reference_expected` (D-03 — the vocabulary 12-02 already
built). Each expected carries `role`, the side's own `locator` (kind/sheet/address/page/rect/
evidence_id) with the `source_sha256` it was read from, and the `decision_id` of the currently
effective group token. `REFERENCE_ROLES = ("bvtc", "takeoff", "after_adjustment")` is the refusal
vocabulary: a purchase/stock/order count is never in it. Nothing in the module reads a filename —
the Wave-0 body asserts the module source never carries the standard-workbook stem, and
`test_rec03_reference_filename_not_authority` closes the stronger half of the contract: a source
whose stem claims to be the standard, holding the same bytes and the same sha256, produces
byte-identical expected values.

**A decision must be CURRENT to close anything (D-15 step 1).** `_effective_tokens` reuses
`audit._current_hashes`, so `effective` here means exactly what the audit classifier reports: an
approved `culvert_reconcile` row whose hash still equals its group's content now. A stale,
superseded or rejected group token closes nothing, which is why an edit to `rows.json` cannot be
closed over.

**Fail-closed on everything the milestone forbids.** WR-04 (a disagreeing `conflict_group`),
WR-08 (a recorded `issue`), a missing side and a procurement role all leave the row `pending` or
`conflict` in the 12-01 row model, and the ONE `pending/conflict` branch refuses the whole set
while printing the row's own reason — which is where the conflict group id, the issue text or the
procurement role is named. No second guard duplicates what the row model already decided, and no
0 is ever substituted for a missing side.

**Verify compares the closed set with the run as it stands (REC-03).**
`verify_reference` re-reads each pinned row's side and the source sha256 its locator names, and
raises on the FIRST divergence with the row id, the expected value, the displayed value and the
locator. Two divergences are covered on the synthetic labelled set: the run now displays `12`
against a pinned expected `10`, and the located evidence artefact now carries a different sha256
than the locator pinned (T-12-02). A set that is not closed is reported `preparing` with its rows
and blockers — not compared, because there is no golden yet.

**The step-1 gate is its own key and its own gate (`test_parity_culvert_reference`).**
`audit._decision_key` maps `gate == "culvert_reference"` to `culvert:reference` BEFORE the
`areas:confirm` fall-through (Pitfall 6), `_current_hashes` hashes `reference.json`, and the token
classifies `effective` on the closed payload. `_culvert_blockers` keeps the culvert domain
unaccepted until the set is closed AND its token still hashes it, so a closed-but-stale step-1
token is not a closed reference. The ledger after a close carries no `culvert_release` row and the
op promotes no file: closing is step 1 of D-15 and licenses nothing.

## Acceptance

| Check | Result |
| ----- | ------ |
| `test_rec03_reference_preparing` | **pass** |
| `test_rec03_not_filename_authority` | **pass** |
| `test_rec03_reference_filename_not_authority` (new) | pass |
| `test_rec03_reference_verify_synthetic` (new) | pass |
| `test_rec03_reference_conflict_cannot_close` (new) | pass |
| `test_kcs_mcp.py::test_typed_tools_not_dispatcher` | pass |
| `test_kcs_mcp.py::test_parity_culvert_reference` (new) | pass |
| CLI `--reference-close --reviewer` / `--reference-verify` | exit 0 each |
| `_culvert_blockers(run_dir) == []` after close with the token current | pass |
| `git diff --stat -- tests/golden/` | empty (0 lines) |
| Full suite | **501 passed, 3 failed** |

The three remaining failures are exactly the bodies owned by later plans — `test_doc04_quantity_workbook`
(12-05) and `test_doc07_whole_set` / `test_doc07_two_step` (12-06). None was touched, and the suite
went from 495 passed / 5 failed to 501 passed / 3 failed.

## Coverage

| Deliverable | Verified by | Judgment |
| ----------- | ----------- | -------- |
| the set stays preparing until the whole scope can close | `tests/test_culvert_reconcile.py#test_rec03_reference_preparing` | automated |
| the closed set is one artefact with sources, rows and rule hashes | `tests/test_culvert_reconcile.py#test_rec03_reference_verify_synthetic` | automated |
| a workbook stem is not authority | `tests/test_culvert_reconcile.py#test_rec03_not_filename_authority`, `#test_rec03_reference_filename_not_authority` | automated |
| an unresolved conflict cannot become an expected | `tests/test_culvert_reconcile.py#test_rec03_reference_conflict_cannot_close` | automated |
| verify fails closed on the first divergent row and on a moved source sha | `tests/test_culvert_reconcile.py#test_rec03_reference_verify_synthetic` | automated |
| both drivers reach the same op; the token is its own key and writes no release | `tests/test_kcs_mcp.py#test_parity_culvert_reference` | automated |
| the golden is what the engineer accepts as the culvert's reference | — | human (D-13 judgment) |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The second `ReconcileError` class in `ops.py` swallowed every culvert refusal**

- **Found during:** Task 1 (first run of `test_rec03_reference_preparing`)
- **Issue:** `ops.py` imported `ReconcileError` twice — from `kcs_core.culvert_reconcile` (line 33)
  and then from `kcs_core.reconcile` (line 84). The second binding won, so every
  `except ReconcileError` in the Phase-12 culvert ops was catching the EARTHWORK class. A
  `culvert_reconcile.ReconcileError` therefore escaped the op as an unhandled exception instead of
  reaching its envelope — my new close op failed outright, and `--reconcile-adjust` (12-02) had the
  same latent escape for a refused adjustment.
- **Fix:** the earthwork handler now reads `except reconcile.ReconcileError` (module alias added to
  the `kcs_core` import block) and the bare name belongs to the culvert class alone, so all four
  Phase-12 culvert handlers catch what they raise. No behaviour change for the earthwork path.
- **Files modified:** src/kcs_core/ops.py
- **Verification:** `test_rec03_reference_preparing` passes; the full suite is unchanged apart from
  the planned RED bodies; logged to `.planning/WINDOWS.md`.
- **Committed in:** `b43416c` (Task 1)

### Plan-compliance notes (no commit boundary of their own)

1. **Both ops landed in Tasks 1–2, not Task 3.** Task 1's acceptance body imports
   `op_culvert_reference_close` from `kcs_core.ops` and Task 2's imports nothing but calls
   `verify_reference`, so the close op had to exist for Task 1's `<verify>` to pass and the verify
   op for Task 2's CLI/MCP symmetry. Task 3's acceptance ("ops defines both") still holds; only the
   file list moved, and `audit.py` / the two drivers stayed in Task 3 as planned.
2. **The "explicit keep-with-null decision" arm of close condition (a) is deliberately not
   implemented.** The plan's truth 1 ("preparing until every mandatory-scope row has DATA") and
   condition (b) ("no mandatory row status pending or conflict") both forbid what (a)'s escape
   hatch would allow, and D-13 itself says a set that is still missing stays preparing. A row with
   a missing side therefore always keeps the whole set preparing, with its own reason printed.
3. **`verify_reference` returns a preparing report instead of raising.** The interfaces text ends
   "A preparing set raises ReconcileError", but the 12-01 Wave-0 acceptance body calls
   `verify_reference` on a set that was never closed and asserts `report["status"] == "preparing"`
   and a non-empty `report["rows"]`; the body is this plan's contract and wins. Only a CLOSED set
   that diverges raises, and `op_culvert_reference_verify` maps preparing to a `paused` envelope
   (exit 2) rather than the "ok or error" the interfaces text named — the state is "no golden yet",
   which is what exit 2 means in this CLI (the DRAFT build and the pending purchase compute do the
   same). Logged to `.planning/WINDOWS.md`.
4. **The version is content-addressed, not a counter.** `preparing-<hash12>` / `closed-<hash12>`
   over the payload body means an unchanged re-close writes one identical artefact: the step-1
   token stays current, and any real content change does bump the version.
5. **`sources[].role` is the recorded source's own kind** (`pdf` / `xlsx`), taken from `run.json`'s
   records — the reference set names its sources as what they are, and no file is opened or
   guessed at to decide a role.

## Issues Encountered

None beyond deviation 1. Every task was green on the first run after the fixes above.

## Known Stubs

None. Every key the reference set writes is read: `verify_reference` reads `rows`/`locator`/
`role`/`version`, `audit._current_hashes` hashes the payload, `_culvert_blockers` reads `status`
plus the token, and `mandatory_scope` / `sources` / `rules` are the D-13 provenance a reader (and
Phase 13's classification) needs. No placeholder, empty array or unwired source was introduced, so
nothing beyond deviations 1 and 3 above went to `.planning/WINDOWS.md`.

## Threat Flags

None beyond the plan's `<threat_model>`. T-12-04 holds: the close is fail-closed over the whole
mandatory scope, the reviewer gate runs first through `_official_reviewer_error`, no CLI flag or
MCP tool exposes a skip/force argument, and no release token is written. T-12-02 holds: an expected
requires a locator with a source sha256, and `verify_reference` re-checks that sha; no code path
reads a filename for authority. T-12-03 holds: a disagreeing `conflict_group` leaves the row
`conflict` and the set preparing. T-12-05 holds: `official_provenance` is called with no
`human_evidence`, so the token records `agent_param` / `human_confirmed: false`. T-12-SC: no new
pip package.

## Decisions Made

- The reference set is one unit; a partial golden is not a golden, so a refusal rewrites
  `preparing` with the blockers rather than closing what happens to be done (D-13).
- An expected value is the approved BVTC design value or the after-adjustment column when a
  decision names that use; the role vocabulary refuses a purchase count outright (D-03, D-13).
- "Currently effective" is the audit's own definition of current, reused rather than re-implemented,
  so the close and the audit can never disagree about whether a group is approved (D-15 step 1).
- verify compares what the run displays now against what was pinned, including the source sha the
  locator named — a re-read workbook is a divergence, not a pass (T-12-02).
- The version follows the content, so an idempotent close keeps one artefact and its token valid.
- Closing is step 1 only: its own gate, its own key, and no release token (D-15).

## Next Phase Readiness

- 12-05 (the two workbooks) and 12-06 (whole-set release) build on this: `reference.json` is the
  closed set the DRAFT/OFFICIAL gate reads, and `culvert_release` is still unwritten so the
  two-step contract has a step to add.
- Phase 13's classification gets the on-disk contract it was promised: a versioned closed payload
  whose rows carry role, locator and source sha256.
- No blockers. The three RED bodies owned by 12-05/12-06 are the only failures in the suite.

## Self-Check

Files exist:

- [x] `src/kcs_core/culvert_reconcile.py` (modified: REFERENCE_ROLES, reference_path, _mandatory_scope, _recorded_sources, _approved_rules, _effective_tokens, _expected_of, _reference_rows, _reference_blockers, _reference_facts, _stamp, prepare_reference, close_reference, _evidence_shas, verify_reference)
- [x] `src/kcs_core/ops.py` (modified: op_culvert_reference_close, op_culvert_reference_verify, earthwork exception qualified)
- [x] `src/kcs_core/audit.py` (modified: culvert:reference key, _current_hashes, _reference_token_current, _culvert_blockers)
- [x] `src/kcs_cli/main.py` (modified: --reference-close, --reference-verify + routing)
- [x] `src/kcs_mcp/server.py` (modified: culvert_reference_close, culvert_reference_verify)
- [x] `tests/test_culvert_reconcile.py` (modified: 3 new rec03 bodies, source_name fixture knob)
- [x] `tests/test_kcs_mcp.py` (modified: INTEGRATE_TOOLS, PROPOSAL_APPROVE_NAMES, test_parity_culvert_reference)

Commits exist: `b43416c`, `c91bf2d`, `8ef7ac6` — all three present on `docs/phase-07-context`.

## Self-Check: PASSED
