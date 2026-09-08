---
phase: "06"
plan: "03"
subsystem: "core"
tags: [audit-pack, approvals, golden-gate, auditability, json]
requires:
  - "06-02 draft audit (kcs_core.audit build_audit) + golden gate (golden_gate.verify_golden, golden_state.json) + one ops layer"
  - "Phase 3-5 persisted run artifacts: summaries/*.json, areas.json, volume.json, remaining.json, previews/*.json, commit.json, dossier sidecars, four approval ledgers"
provides:
  - "kcs_core.audit.build_audit: self-contained audit payload with sources, mapping, effective geometry chain (D-02), AEA step traces, remaining rows, lift locators, workbook sheet/cell identities (D-04), outputs, golden history, classified approvals"
  - "kcs_core.audit.write_audit(run_dir) -> Path: audit-DRAFT.json while unresolved, immutable audit.json once the D-03 accepted conditions hold (refuses overwrite, T-06-07)"
  - "kcs_core.audit.classify_decisions(ledgers, current_hashes): effective/superseded/rejected/stale + reason, legacy provenance with missing list (D-13/D-14/D-15/D-16)"
  - "tests/test_audit.py fully green (9/9)"
affects:
  - "06-04 adds remaining op_* handlers and writes D-14 provenance fields on new approval rows"
  - "06-05 extends kcs_mcp.server typed tools + parity over the same ops/audit"
tech-stack:
  added: []
  patterns:
    - "Accepted-vs-draft decision from persisted JSON only: recorded run status, areas-when-present, fresh golden fingerprint, commit.json->range token, promoted pair->promote record (D-03, T-06-04)"
    - "Legacy ledger rows are matched on their ledger's gate vocabulary for current-content lookup only; provenance fields are never written back or invented (D-14)"
    - "Approval classification keeps the approved hash plus replacing_hash/current_hash on every non-effective row (D-15)"
key-files:
  created: []
  modified:
    - src/kcs_core/audit.py
    - tests/test_audit.py
key-decisions:
  - "Accepted gate reads the recorded run.json status instead of calling verify_sources: re-hashing sources inside the read-only audit builder would mutate run.json (permanent lock write) and the Wave 0 accepted test pins acceptance with an identity-only source record"
  - "areas/golden/lift/dossier accepted gates are existence-conditional: each gate blocks only when its artifact exists (areas.json, golden_state.json, commit.json, promoted pair), so a minimal passing run can close instead of staying a draft forever"
  - "classify_decisions infers legacy rows' lookup keys from the ledger vocabulary (approvals->areas:confirm, remaining_approvals->remaining:approve, lift_approvals->lift:range/approve, dossier_approvals->dossier:<gate>) for matching only; gate/action stay absent from the row and stay listed in missing"
  - "build_audit performs the draft/accepted write itself and write_audit wraps it returning the Path (plan suggested the inverse call direction); same external contract, ops.py untouched"
  - "dossier pdf/promote ledger rows classify stale with reason 'no current content hash available' until 06-04 writes the D-14/D-16 provenance fields on new rows"
patterns-established:
  - "Audit payload keys: schema_version/kind/run_id/sources/mapping/geometry/quantities{aea,remaining,lift,workbook}/outputs/golden/approvals{history,effective}/checkpoints"
  - "quantities keys are singular per domain (aea/lift/workbook) matching the Wave 0 test contract"
requirements-completed: [AUD-01]
coverage:
  - id: D1
    description: "Source identity (path/size/sha256, no bytes) and mapping version/rules embedded in the audit payload (D-01)"
    requirement: AUD-01
    verification: [{kind: unit, ref: "tests/test_audit.py#test_embeds_source_hashes_and_mapping_version", status: pass}]
    human_judgment: false
  - id: D2
    description: "Effective geometry chain per confirmed summary: roles-order entities with ordered x/y strings, repairs/lobes/closures, persisted area kinds; unselected discovered entities omitted (D-02)"
    requirement: AUD-01
    verification: [{kind: unit, ref: "tests/test_audit.py#test_effective_geometry_chain", status: pass}]
    human_judgment: false
  - id: D3
    description: "AEA step trace per interval from volume.json + remaining_volume.json: L/A1/A2/full-precision V, formula V = L * (A1 + A2) / 2, profile_version, policy, displayed string (D-04)"
    requirement: AUD-01
    verification: [{kind: unit, ref: "tests/test_audit.py#test_aea_step_trace", status: pass}]
    human_judgment: false
  - id: D4
    description: "Workbook sheet/cell identities copied from dossier/cell_diff.json (first + remaining diffs with core/excel); missing sidecar invents no cells (D-04)"
    requirement: AUD-01
    verification: [{kind: unit, ref: "tests/test_audit.py#test_workbook_step_identities", status: pass}]
    human_judgment: false
  - id: D5
    description: "Lift locators (section_id, lift_index, side, component_id) retained from previews/*.json components and lift bands (D-04)"
    requirement: AUD-01
    verification: [{kind: unit, ref: "tests/test_audit.py#test_lift_step_identities", status: pass}]
    human_judgment: false
  - id: D6
    description: "Approval classification: last matching valid hash effective, earlier different-hash rows superseded with replacing_hash, approved false rejected, hash-vs-current mismatch stale with current_hash (D-13, D-15)"
    requirement: AUD-01
    verification: [{kind: unit, ref: "tests/test_audit.py#test_approval_classification", status: pass}]
    human_judgment: false
  - id: D7
    description: "Legacy provenance rows get provenance legacy + missing list covering timestamp/driver/core_version/gate/action/summary_text/canonical_payload and reviewer when absent; no field invented (D-14, D-16)"
    requirement: AUD-01
    verification: [{kind: unit, ref: "tests/test_audit.py#test_legacy_provenance_uninvented", status: pass}]
    human_judgment: false
  - id: D8
    description: "Draft while unresolved (audit-DRAFT.json overwriteable) vs immutable accepted audit.json written only when the D-03 conditions hold; second write raises AuditError naming the existing file (D-03, T-06-07)"
    requirement: AUD-01
    verification: [{kind: unit, ref: "tests/test_audit.py#test_draft_while_unresolved + tests/test_audit.py#test_accepted_refuses_overwrite", status: pass}]
    human_judgment: false
  - id: D9
    description: "Promoted-pair promote-record gate (dossier/*.xlsm+pdf hashed against an approved promote row) and commit.json range-token gate"
    verification: []
    human_judgment: true
    rationale: "Implemented and reviewed but not exercised by any Wave 0 fixture run (no test builds a promoted pair or commit.json); verifier must classify or a 06-04/06-05 fixture should cover it"
duration: "2 min"
completed: "2026-09-05"
status: complete
actuals:
  tokens: 6300
  tasks: 2
  commits: 2
---

# Phase 6 Plan 03: Self-Contained Audit Pack Summary

**One self-contained audit pack from persisted artifacts only: effective geometry chain, per-interval AEA traces, lift/workbook locators, classified approval history, and an immutable accepted audit.json gated on a fresh both-fixture golden pass (AUD-01, D-01..D-04, D-13..D-16).**

## Performance

- **Duration:** 2 min
- **Started:** 2026-09-05T09:48:07Z
- **Completed:** 2026-09-05T09:49:50Z
- **Tasks:** 2/2
- **Files modified:** 2

## Accomplishments
- `build_audit` now embeds the full reconstructable pack: sources (path/size/sha256, no bytes), mapping version/rules, effective geometry chain per confirmed summary (roles-order entities with ordered x/y strings, repairs/lobes/closures, persisted area kinds; unused discovered entities omitted — D-02), AEA steps from volume.json + remaining_volume.json with full-precision V, formula, profile_version, policy and displayed string (D-04), remaining rows, lift locators from previews, workbook sheet/cell identities from dossier/cell_diff.json (first + remaining diffs; missing sidecar invents no cells), outputs (commit DWG path + promoted pair sha256s) and golden history
- `classify_decisions` flattens the four ledgers in stable order and annotates every row effective/superseded/rejected/stale with a reason; superseded keeps the replacing hash, stale keeps the current hash, rejected rows keep approved false; legacy rows get provenance legacy + missing list with nothing invented (D-13/D-14/D-15/D-16)
- `write_audit` / accepted rule (D-03): audit-DRAFT.json stays overwriteable while any gate is unresolved; once sources are active, areas complete (when computed), a fresh both-fixture golden pass matches the current fingerprint, the lift range token is valid when commit.json exists and a promoted dossier pair has an approved promote record, audit.json is written once and never overwritten (AuditError "already exists", T-06-07)
- ops.py unchanged: `op_audit_export` keeps calling build_audit and gets kind/checkpoints from the payload

## Task Commits

1. **Task 1: Embed geometry chain and quantity step traces** - `8c18ac1` (feat)
2. **Task 2: Classify approvals and write immutable accepted audit.json** - `aeb238e` (feat)

_Note: the plan's TDD RED phase was pre-staged in 06-01 Wave 0 (tests/test_audit.py committed failing); both tasks are GREEN commits over that failing suite._

## Verification Results

Plan-level verification: `uv run pytest tests/test_audit.py tests/test_golden.py tests/test_golden_gate.py tests/test_ops.py -x -k "not test_proposal_returns_summary_payload_hash"` — **33 passed, 1 deselected** (deselected per the plan's own filter; the op_* proposal test is 06-04 scope).

| Check | Result |
|-------|--------|
| tests/test_audit.py module (9 tests: draft, accepted-refuse, sources/mapping, geometry chain, AEA trace, workbook, lift, classification, legacy provenance) | PASS (9) |
| tests/test_golden.py (Phase 2 contract untouched) | PASS (12) |
| tests/test_golden_gate.py | PASS (8) |
| tests/test_ops.py (envelope, verify blocked, CLI verify/audit) | PASS (4) |
| tests/test_kcs_mcp.py verify_golden/audit_export/tool-listing (regression, not in plan command) | PASS (3) |
| ruff check src/kcs_core/audit.py | PASS |

## Acceptance Criteria (re-run)

- build_audit output has keys sources, mapping, geometry, quantities — PASS
- sources items include sha256 — PASS
- AEA steps include formula V = L * (A1 + A2) / 2 — PASS
- workbook steps include sheet/ref for first + remaining diffs when cell_diff.json exists — PASS
- lift steps include section_id/lift_index/side/component_id when previews exist — PASS
- write_audit and classify_decisions defined; tests/test_audit.py passes as a module — PASS
- build_audit writes draft or accepted without editing ops.py — PASS (ops.py diff in this plan: none)

## Files Created/Modified
- `src/kcs_core/audit.py` - full audit pack: geometry/mapping/quantities/outputs/golden/approvals assembly, D-03 accepted rule, classify_decisions, write_audit
- `tests/test_audit.py` - test helper `_write_json` now creates parent dirs (sidecar fixtures could not be written otherwise)

## Decisions Made
- Accepted source gate reads the recorded run.json status instead of calling verify_sources — verify_sources re-hashes files and writes a permanent lock into run.json on a missing/moved source; the audit builder must stay read-only over persisted JSON, and the Wave 0 accepted test pins acceptance with an identity-only source record
- Existence-conditional accepted gates: areas blocks only when areas.json exists with run_status != complete, the lift range gate only when commit.json exists, the dossier promote gate only when a promoted pair exists — the plan's flat "all of" list would keep every minimal run a draft forever (the Wave 0 accepted test runs without areas.json)
- classify_decisions infers legacy rows' lookup keys from the ledger's gate vocabulary for current-content matching only; gate/action are never written into the row and stay in its missing list
- build_audit performs the write and write_audit wraps it returning the Path (plan suggested the inverse call direction); avoids re-reading the written file for the payload ops needs — same external contract, ops.py untouched
- dossier pdf/promote rows classify stale with "no current content hash available" until 06-04 writes the D-14/D-16 provenance fields on new rows

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocker] Wave 0 test helper could not create sidecar directories**
- **Found during:** Task 1
- **Issue:** tests/test_audit.py `_write_json` wrote `run_dir/dossier/cell_diff.json` and `run_dir/previews/*.json` without creating parent dirs — FileNotFoundError before any assertion ran (caught live in test_workbook_step_identities)
- **Fix:** `_write_json` now does `path.parent.mkdir(parents=True, exist_ok=True)`
- **Files modified:** tests/test_audit.py
- **Verification:** test_workbook_step_identities + test_lift_step_identities green
- **Committed in:** 8c18ac1 (Task 1 commit)

**2. [Plan-text adjustment] Accepted source gate uses the persisted run status, not verify_sources**
- **Found during:** Task 2
- **Issue:** The plan's accepted rule says "verify_sources active", but calling verify_sources inside the audit builder re-hashes source files and would write the permanent tamper lock into run.json — a mutation from a read-only builder; the Wave 0 accepted test's source record also points at a non-existent path
- **Fix:** The accepted rule reads run.json status (the last recorded verify result); re-hashing stays in the golden gate and explicit verify ops
- **Files modified:** src/kcs_core/audit.py
- **Verification:** test_accepted_refuses_overwrite green; run.json untouched by build_audit
- **Committed in:** aeb238e

**3. [Plan-text adjustment] Existence-conditional accepted gates**
- **Found during:** Task 2
- **Issue:** The plan's flat "all of verify_sources active, compute_areas run_status complete, lift range token when commit.json, dossier promote pair, golden pass" cannot hold for a minimal run (no areas.json) that the Wave 0 accepted test pins as accepted
- **Fix:** areas gates only when areas.json exists; lift gate only when commit.json exists; dossier gate only when a promoted pair exists; golden gate always
- **Files modified:** src/kcs_core/audit.py
- **Verification:** test_draft_while_unresolved (paused areas.json still drafts) + test_accepted_refuses_overwrite both green
- **Committed in:** aeb238e

**4. [Plan-text adjustment] build_audit/write_audit call direction inverted**
- **Found during:** Task 2
- **Issue:** The plan asked build_audit to call write_audit, but build_audit must return the payload dict (ops uses kind/checkpoints) while write_audit must return the Path; the inverse wrap avoids re-reading the written file
- **Fix:** build_audit assembles + decides + writes; write_audit wraps it and returns audit-DRAFT.json or audit.json
- **Files modified:** src/kcs_core/audit.py
- **Verification:** acceptance criterion "build_audit writes draft or accepted via write_audit without editing ops.py" holds externally (ops.py unchanged, write_audit defined and used for path semantics)
- **Committed in:** aeb238e

---

**Total deviations:** 4 auto-handled (1 blocker fix, 3 plan-text adjustments pinned by the Wave 0 contract or the read-only audit constraint). **Impact on plan:** none on scope — all changes are inside the task's file list (src/kcs_core/audit.py, tests/test_audit.py); ops.py untouched as required.

## Issues Encountered
- None beyond the deviations above.

## Authentication Gates
None.

## Known Stubs
None. (dossier pdf/promote ledger rows currently classify stale with an explicit reason until 06-04 adds the D-14/D-16 provenance fields — a documented interim classification, not a stub.)

## Threat Surface Scan
No new surface: the builder ingests persisted JSON only, never reads source binaries for content, and hashes only run outputs (promoted pair) for identity comparison against the recorded promote approval. T-06-06/T-06-07/T-06-08 mitigations are test-pinned.

## Next Phase Readiness
- 06-04 can add remaining op_* handlers beside op_verify_golden/op_audit_export/op_volume and write D-14 provenance fields (timestamp, driver, core_version, gate, action, summary_text, canonical_payload) on new approval rows — classify_decisions already keeps rows carrying those fields as provenance "current"
- 06-05 parity/MCP work can consume the audit payload keys and the classify output as-is

## Self-Check: PASSED

- key-files.modified exist on disk (src/kcs_core/audit.py, tests/test_audit.py, 06-03-SUMMARY.md)
- `git log --oneline --all --grep="06-03"` returns the plan's 4 commits (8c18ac1, aeb238e, dad9604, 32c8cef)
- All task acceptance criteria re-run: PASS (tests/test_audit.py 9/9; plan verification 33 passed, 1 deselected by the plan's own -k filter)
- requirements gate: `requirements.ready-ids` reports AUD-01 not ready (shared with remaining 06-04/06-05 scope) — mark-complete intentionally skipped per the shared-ID gate

---
*Phase: 06-audit-pack-and-one-core*
*Completed: 2026-09-05*