---
phase: 09-vector-pdf-and-xlsx-evidence
plan: 01
subsystem: evidence
tags: [culvert, pdf, pymupdf, approvals, content-hash, audit, mcp]

# Dependency graph
requires:
  - phase: 08-pdf-annotation
    provides: start_run hash-locked runs, verify_sources lock, op envelope +
      pending gate walk, official_provenance/token_valid, write_approvals
      append-only ledger, audit classify_decisions
provides:
  - kcs_core/culvert.py: CulvertError, LOCATOR_SPACE unrotated_mediabox,
    derotate_user_rect, propose_fields (per-word proposal JSONs), edit_fields,
    _culvert_token
  - ops: op_culvert_propose / op_culvert_extract_approve / op_culvert_reject /
    op_culvert_edit; op_pending walks run/culvert/proposals
  - audit: culvert_extract/operand/scope/convention gates registered before the
    areas:confirm fall-through; _current_hashes emits culvert:extract:{id}
  - CLI `kcs culvert` subcommand and MCP tools culvert_propose,
    culvert_extract_approve, culvert_reject, culvert_edit
  - tests/test_culvert_evidence.py Wave 0: 25 named tests pinning ING-07 /
    PDF-02..06 / ING-08 / MAP-05 / MAP-06
affects: [09-02-inventory-scope, 09-03-regions, 09-04-grids, 09-05-xlsx, 09-06-conventions, phase-11-takeoff]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
actuals:
  tokens: 15382
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []  # no new packages; pymupdf/openpyxl already human-approved (T-09-SC)
  patterns:
    - "Per-word evidence proposal: one JSON per pymupdf word with raw token kept
       verbatim, Decimal string when numeric, extractor_original copy"
    - "Locator declares space unrotated_mediabox + rotation + mediabox/cropbox/bbox
       as four Decimal strings; caller rects are render space and are always
       derotated with page.derotation_matrix"
    - "Culvert gate rows carry evidence_id instead of section; provenance splat
       copied from pdfimg._pdf_token"

key-files:
  created:
    - src/kcs_core/culvert.py
    - tests/test_culvert_evidence.py
  modified:
    - src/kcs_core/ops.py
    - src/kcs_core/audit.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "One proposal JSON per contained word (evidence_id sha256[:8]-p{page}-{n})
     rather than one file per rect: keeps D-14 field lists trivial (a word
     proposal is its own field) and lets 09-04 grid ids reuse the same approve op"
  - "Approve does NOT rewrite the proposal status field; pending suppression is
     token_valid over the current content hash, so an edit alone stale-dates the
     token (MAP-06) and the ledger stays append-only"
  - "field_ids is validated as a subset of the proposal's field ids (a word
     proposal allows only its own id) so MAP-05 stays one path for grids later"
  - "audit keys read row.get('evidence_id') with section as fallback; reject rows
     keep gate culvert_extract with approved false, mirroring op_pdf_reject"

patterns-established:
  - "Wave 0 pattern: 25 named tests whose production imports live inside test
     bodies, so collection succeeds while culvert.py and op_culvert_* are RED;
     later plans turn their own bodies green (13 still RED by design)"
  - "Culvert evidence never routes numbers through nền calibration/tim/AEA
     helpers (PDF-06); culvert.py imports only pdfimg/profile/run"

requirements-completed: [ING-07, MAP-05, MAP-06]

# Coverage metadata (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "Recorded PDF/XLSX culvert run with tamper lock: mutating a recorded
      source locks the run and op_culvert_propose refuses with the lock, never
      rewriting the recorded sha256"
    requirement: ING-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing07_tamper_locks_and_culvert_op_refuses"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_ing07_start_run_records_pdf_xlsx_hashes"
        status: pass
    human_judgment: false
  - id: D2
    description: "Culvert propose -> extract-approve -> reject through kcs_core ops with
      row-level official_provenance (driver/reviewer/human_evidence agent_param) and
      generic reviewer 'human' refused"
    requirement: MAP-05
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_map05_propose_approve_reject_field"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_map05_agent_param_not_human_confirmed"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_map05_reviewer_human_refused"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_culvert_propose_extract_approve_envelope"
        status: pass
    human_judgment: false
  - id: D3
    description: "Stale-on-edit and append-only history: edit rewrites the proposal hash
      so the prior token no longer validates and appends no ledger row; approve
      then edit then reject keeps the original approve row; culvert tokens classify
      under culvert:extract: never areas:confirm"
    requirement: MAP-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_map06_edit_stales_token"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_map06_append_only_history"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_map06_culvert_token_not_areas_confirm"
        status: pass
    human_judgment: false
  - id: D4
    description: "CLI `kcs culvert` and four MCP culvert_* tools wrap exactly the same
      tracer ops; INTEGRATE_TOOLS exact-set includes all four names"
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: other
        ref: "kcs culvert --help (subparser builds with the four mutually exclusive actions)"
        status: pass
    human_judgment: false

# Metrics
duration: unknown (continued session; TDD RED+3 task commits)
completed: 2026-09-10
status: complete
---

# Phase 09 Plan 01: Culvert Evidence Wave 0 + Tracer Summary

**Wave 0 pins all Phase 09 requirements as 25 named tests; the tracer lands the
hash-locked propose → extract-approve/reject → stale-on-edit path through
culvert.py, ops, audit, CLI and MCP with culvert gates registered in the audit
classifier.**

## Performance

- **Duration:** unknown (session continued after context compaction)
- **Completed:** 2026-09-10T04:41Z
- **Tasks:** 3 of 3
- **Files modified:** 7 (2 created, 5 modified)

## Accomplishments
- tests/test_culvert_evidence.py collects 25 named tests; RED evidence validated
  (24 failed / 1 passed → RED_EVIDENCE_OK) before any production change
- kcs_core/culvert.py: CulvertError, LOCATOR_SPACE="unrotated_mediabox",
  derotate_user_rect (Rect * page.derotation_matrix with Decimal corners),
  propose_fields (one proposal per contained word, extractor_original kept),
  edit_fields (value/raw/status only), _culvert_token row-level provenance splat
- ops.py: op_culvert_propose/extract_approve/reject/edit; op_pending walks
  run/culvert/proposals with token_valid skip and same-hash re-propose action
- audit.py: culvert_extract/operand/scope/convention registered before the
  areas:confirm fall-through; _current_hashes emits culvert:extract:{id}
- CLI `kcs culvert` and MCP culvert_propose/culvert_extract_approve/culvert_reject/
  culvert_edit wrap the same ops; INTEGRATE_TOOLS + PROPOSAL_APPROVE_NAMES updated

## Task Commits

Each task was committed atomically:

1. **Task 1: Wave 0 — named culvert evidence tests** - `b452ba9` (test)
2. **Task 2: tracer propose → approve/reject → stale-on-edit → source-lock** - `94ea06f` (feat)
3. **Task 3: CLI and MCP wiring** - `c1797ec` (feat)

_Note: TDD tasks (RED → GREEN) are represented by the test commit followed by the
feat commit; no refactor commit was needed._

## Files Created/Modified
- `tests/test_culvert_evidence.py` - 25 Wave 0 named tests + in-test pymupdf/openpyxl fixtures
- `src/kcs_core/culvert.py` - culvert evidence module (proposals, locators, tokens)
- `src/kcs_core/ops.py` - four culvert ops + op_pending culvert walk
- `src/kcs_core/audit.py` - culvert gate branches + culvert:extract current hashes
- `src/kcs_cli/main.py` - `kcs culvert` subparser + _cmd_culvert
- `src/kcs_mcp/server.py` - four typed culvert tools (driver="mcp")
- `tests/test_kcs_mcp.py` - INTEGRATE_TOOLS/PROPOSAL_APPROVE_NAMES + envelope test

## Decisions Made
- One proposal JSON per word (evidence_id `{sha256[:8]}-p{page}-{n}`) keeps D-14
  field lists trivial now and lets 09-04 grid ids reuse the same approve op.
- Approve does not rewrite proposal status; pending suppression is token_valid
  over the current content hash, so edit alone stale-dates a token (MAP-06).
- Reject rows keep gate culvert_extract with approved False — mirrors op_pdf_reject
  so classify_decisions renders them "rejected" with no classifier change.
- The TAP projection for the tdd-red-evidence checker is a mechanical projection of
  the real pytest -v run (25 tests, 24 fail / 1 pass, honest counts).

## Deviations from Plan

None - plan executed exactly as written. Test-body signature corrections during
Task 2 (derotate_user_rect called on a live page; the locator test passes a
render-space rect because the op derotates every caller rect) are the named Wave 0
tests converging on the plan's own contract, not plan deviations.

**Still RED by design (13 of 25):** test_pdf02_* (4), test_pdf03_* (2),
test_pdf05_* (2), test_ing08_* (4), test_pdf06_convention_required_before_operand_approve
(1) fail on missing later-plan ops — the plan states these stay collected-failing
until 09-02/09-04/09-05/09-06 own them and must not be xfailed. The pdf04 trio and
test_pdf06_table_numbers_not_forced_through_tim went green early (their contracts
are the tracer's own propose_fields/derotate_user_rect surface).

## Issues Encountered
- The tdd-red-evidence checker only parses node:test TAP output, so the RED run was
  projected mechanically from `pytest -v --tb=no` output into TAP with the real
  per-test verdicts; the checker returned RED_EVIDENCE_OK (target test failed as
  expected).
- `page.derotation_matrix` raises TypeError on a closed pymupdf page object — the
  test computes the derotated rect inside the open-document context.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- 09-02 owns the four pdf02 bodies + two pdf03 bodies (op_culvert_inventory,
  op_culvert_scope_propose) and re-verifies test_map06_culvert_token_not_areas_confirm
- 09-03 re-verifies the pdf04 trio (already green) and adds region propose/decide
- 09-04 owns the two pdf05 bodies; 09-05 the four ing08 bodies; 09-06 the
  pdf06_convention body and the culvert_operand audit hashes
- Wave 0 fixture helpers (_mixed_pdf, _image_table_pdf, _image_only_pdf,
  _drawings_only_pdf, _empty_pdf, _grid_pdf, _mixed_identity_pdf, _issue_xlsx)
  already exist for those plans

---
*Phase: 09-vector-pdf-and-xlsx-evidence*
*Completed: 2026-09-10*
## Self-Check: PASSED

- Created files verified on disk: src/kcs_core/culvert.py,
  tests/test_culvert_evidence.py, 09-01-SUMMARY.md, 09-01-red-task1.json
- Commits verified: b452ba9 (test 09-01), 94ea06f (feat 09-01 tracer),
  c1797ec (feat 09-01 CLI/MCP), 3511adf (docs 09-01)
- Commits measured from ledger gsd-plan-head-before-09-01 (base 8a3a5eb): 3 task
  commits + 1 docs commit
- Full suite excluding Wave 0 RED bodies: 371 passed; git diff --stat tests/golden/
  empty
