---
phase: 13-independent-acceptance-and-agy-e2e
plan: 05
subsystem: mcp
tags: [agy-02, run-02, d-05, elicitation, human-evidence, official-provenance, mcp, cli, parity, tdd]

requires:
  - phase: 13-01
    provides: the closed D-10 label set, the 13-01 elicitation test names and the official_provenance guard this plan had to keep intact
  - phase: 13-04
    provides: extract_host_log / parity_table and the eval_host_log / eval_parity drivers the host evidence and the parity comparison ride
  - phase: 12
    provides: close_reference, release_payload/export_manifest and the culvert_release gate the release decision is written over
  - phase: 11
    provides: the culvert_takeoff / culvert_rule / culvert_operand tokens and the per-scope approve path
provides:
  - "_elicited_evidence(ctx, message): the ONE mapping from an MCP elicitation round-trip to the human_evidence block profile.official_provenance certifies — SDK accept becomes mechanism elicitation with the message hash and the round-trip time; decline, cancel, no session and any raise stay agent_param with the outcome recorded"
  - "human_evidence threaded through every E2E official_provenance site: _culvert_token, _scope_token, approve_conventions, _operand_token, takeoff.approve_rule/approve_group, culvert_reconcile.close_reference/approve_group, op_culvert_output_release and op_eval_lock"
  - "profile.validate_human_evidence: the D-01/D-02 guard as ONE reusable implementation, still refusing an unbacked human_confirmed=true"
  - "the EVAL-01 catalogue lock records the round-trip outcome on run/eval/catalog.json as an audit key outside the hashed identity body"
  - "every E2E approve/close/release/lock MCP tool is async, takes ctx and runs the round-trip itself; CLI keeps the honest default and grows no flag"
affects: [13-06, 13-07]

actuals:
  tokens: 15258
  tasks: 3
  commits: 6
  plan_head_before: bd4b1f8eec73b7679f8c44dffb68b154d3c582ce

tech-stack:
  added: []
  patterns:
    - "Only the host's own elicit result may set human_confirmed true: the mapping reads the installed SDK result types (AcceptedElicitation/DeclinedElicitation/CancelledElicitation) and never synthesizes an outcome (D-05, T-13-01)"
    - "One guard, two recorders: profile.validate_human_evidence is called by official_provenance and by the EVAL-01 catalogue lock, so no second weaker copy of the rule can drift"
    - "A recorded mechanism is an AUDIT key on the artefact, never a datum of the envelope — the CLI can never produce one, so echoing it would make the two drivers differ forever on an identical decision (D-08)"
    - "An optional human_evidence kwarg defaults to None everywhere, so every CLI and core-driver call path keeps the pre-existing agent_param block byte-for-byte"

key-files:
  modified:
    - src/kcs_mcp/server.py
    - src/kcs_core/culvert.py
    - src/kcs_core/ops.py
    - src/kcs_core/takeoff.py
    - src/kcs_core/culvert_reconcile.py
    - src/kcs_core/profile.py
    - src/kcs_core/eval.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "_elicited_evidence reuses the existing Probe schema rather than adding a second elicitation model, and copies host_probe's round-trip; host_probe itself is untouched, so ok still means recorded and never that a human confirmed anything"
  - "decline, cancel, no session and an exception all stay agent_param WITH the outcome recorded (elicitation.action = decline/cancel/error + detail) instead of collapsing back to the bare two-key default: the outcome is what makes a cancel readable as a cancel later (RESEARCH Pitfall 5)"
  - "profile.validate_human_evidence was extracted verbatim out of official_provenance so the EVAL-01 catalogue lock could reuse the SAME guard; the guard is not relaxed in any branch, and tests/test_profile.py#test_human_evidence_refuses_unbacked_confirmation still pins it"
  - "lock_catalog records the block on catalog.json as an audit-only key outside the hashed identity body, exactly like the recheck: the lock version still derives from the identity body alone, so adding the mechanism never re-versions a lock (D-01)"
  - "op_eval_lock filters human_evidence out of the returned envelope data: the CLI never observes a host round-trip, so echoing the key made the op and MCP envelopes differ on an identical lock and broke test_parity_eval_lock (RUN-02). The block is read back from catalog.json"
  - "culvert_scope_approve and culvert_reject were wired too, though the plan's must_have list does not name them: both already stamp official_provenance on the E2E path, and leaving them out would make the scope gate and the refusal the only uncertifiable decisions on the path. lift, dossier and pdfimg were deliberately NOT touched"
  - "no test asserts the acceptance path through an agent-built dict: the accept tests feed a real SDK AcceptedElicitation through a fake ctx (Task 1) or a hand-built block straight into the op (Tasks 2-3), so no path exists that could mint human_confirmed true without a host result"

patterns-established:
  - "Elicitation mapping contract: {mechanism, human_confirmed, elicitation:{action, message_hash, at|detail}} — accepted is the only shape with mechanism elicitation"
  - "Wired-tool surface assertion: test_elicitation_e2e_surface_takes_ctx_and_human_evidence pins that each E2E tool is a coroutine taking ctx and each matching op takes human_evidence, with the tool names unchanged"

requirements-completed: []  # AGY-02 and RUN-02 stay Pending: both are declared by sibling plans (13-06/13-07) with no SUMMARY yet, so the #2388 shared-ID gate blocks them (0/2 ready)

coverage:
  - id: D1
    description: "_elicited_evidence maps the installed SDK's accept into mechanism elicitation with the message hash and round-trip time, and maps decline, cancel, no session and any raise to agent_param with the outcome recorded"
    requirement: AGY-02
    verification:
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_helper_accept_is_certifiable"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_helper_decline_stays_agent_param"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_helper_cancel_is_not_accept"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_helper_error_stays_agent_param"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_helper_without_session_stays_agent_param"
        status: pass
    human_judgment: false
  - id: D2
    description: "An accepted block rides the extract, operand, convention, scope, refusal, takeoff, rule, reconcile and STEP-1 reference-close tokens verbatim, and the CLI keeps the honest agent_param default"
    requirement: AGY-02
    verification:
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_block_rides_extract_convention_and_operand_tokens"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_block_rides_the_takeoff_and_rule_tokens"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_block_rides_the_reconcile_and_reference_tokens"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_absent_keeps_the_honest_default_on_cli"
        status: pass
    human_judgment: false
  - id: D3
    description: "The release gate stores a cancelled round-trip as a cancel with human_confirmed false, and an unbacked human_confirmed=true is refused with no row written — the official_provenance guard is unchanged"
    requirement: AGY-02
    verification:
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_cancel_on_release_is_not_an_accept"
        status: pass
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_unbacked_confirmation_is_refused_on_the_e2e_path"
        status: pass
      - kind: unit
        ref: "tests/test_profile.py#test_human_evidence_refuses_unbacked_confirmation"
        status: pass
    human_judgment: false
  - id: D4
    description: "The EVAL-01 catalogue lock records the round-trip outcome on catalog.json (accept verbatim, unbacked claim refused with the catalogue still unlocked) and eval_lock over MCP runs the round-trip itself"
    requirement: AGY-02
    verification:
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_accept_and_unbacked_claim_on_eval_lock"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_elicitation_outcome_rides_the_eval_lock_mcp_tool"
        status: pass
    human_judgment: false
  - id: D5
    description: "Every E2E tool of the approve/close/release/lock path is an async MCP tool taking ctx with a matching op that accepts human_evidence, tool names unchanged, and the three drivers still agree (RUN-02)"
    requirement: RUN-02
    verification:
      - kind: unit
        ref: "tests/test_kcs_mcp.py#test_elicitation_e2e_surface_takes_ctx_and_human_evidence"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher and tests/test_kcs_mcp.py -k 'elicitation or parity' (37 passed)"
        status: pass
    human_judgment: false
  - id: D6
    description: "A REAL AGY session's accept on these tools (the plan's flagged assumption: what the live host returns on an approve round-trip)"
    requirement: AGY-02
    verification: []
    human_judgment: true
    rationale: "This plan proves the mapping against the installed SDK types and the whole wiring in-process; RESEARCH open Q3 (what AGY actually returns on a real business-checkpoint elicitation) is 13-07's throwaway probe plus its screenshots, and the D-07 host-evidence half cannot be automated here."

duration: 24 min
completed: 2026-09-20
status: complete
---

# Phase 13 Plan 05: Independent Acceptance and AGY E2E Summary

**Every E2E approve/close/release/lock gate can now carry a host-observed human decision: `_elicited_evidence` turns an MCP elicitation `accept` into the one `human_evidence` block `official_provenance` certifies, the block rides ten token writers and the EVAL-01 catalogue lock, and decline/cancel/error/CLI stay honestly `agent_param` — with the guard itself unchanged and shared instead of duplicated.**

## Performance

- **Duration:** 24 min
- **Started:** 2026-09-20T00:14:51+07:00 (ledger base commit `bd4b1f8`)
- **Completed:** 2026-09-19T17:38:00Z
- **Tasks:** 3 (each RED → GREEN, 6 commits)
- **Files modified:** 8

## Accomplishments

- `_elicited_evidence(ctx, message)` in `src/kcs_mcp/server.py` is the single mapping from a host round-trip to a certifiable decision. It copies `host_probe`'s round-trip over the **installed SDK** result types (`mcp/server/elicitation.py:17-36` — `AcceptedElicitation.action == "accept"`, `DeclinedElicitation`, `CancelledElicitation`) and produces exactly one shape per outcome: `accept` → `{mechanism: elicitation, human_confirmed: true, elicitation: {action, message_hash: summary_hash({"message": message}), at}}`; `decline`/`cancel`/no-session/raise → `{mechanism: agent_param, human_confirmed: false, elicitation: {action, detail}}`. Nothing is coerced: a `cancel` is stored as a cancel, and ack-only data with no `accept` action never sets `human_confirmed` (AGY-02, D-05, T-13-01).
- Ten `official_provenance` call sites on the E2E path gained a defaulted `human_evidence` kwarg: `_culvert_token`, `_scope_token`, `approve_conventions`, `_operand_token`, `takeoff.approve_rule`, `takeoff.approve_group`, `culvert_reconcile.close_reference`, `culvert_reconcile.approve_group`, `op_culvert_output_release` and `op_eval_lock`. Their ops (`op_culvert_extract_approve`, `op_culvert_reject`, `op_culvert_scope_approve`, `op_culvert_convention_approve`, `op_culvert_operand_approve`, `op_culvert_takeoff_approve`, `op_culvert_rule_approve`, `op_culvert_reconcile_approve`, `op_culvert_reference_close`, `op_culvert_output_release`, `op_eval_lock`) accept and forward it; `lift.py`, `dossier.py` and `pdfimg.py` were deliberately not touched, and **no CLI command grew a flag** (AGY-02, D-05).
- The eleven matching MCP tools are now `async` with `ctx` and call `_elicited_evidence` themselves, so the round-trip happens at the gate and the observed outcome is what gets stored. `INTEGRATE_TOOLS` names are unchanged — `test_typed_tools_not_dispatcher` and the new surface assertion both pin that (D-09).
- The guard did not get a second implementation. `profile.validate_human_evidence` was extracted **verbatim** from `official_provenance` (same three conditions, same error text) and is now called by both `official_provenance` and `kcs_core.eval.lock_catalog`, so an unbacked `human_confirmed=true` is refused identically on an approvals row and at the EVAL-01 catalogue lock (AGY-02, T-13-01).
- The EVAL-01 catalogue lock keeps the mechanism as an **audit key outside the hashed identity body** — like the recheck, the block is recorded on `run/eval/catalog.json` but is not part of `_catalog_body`, so recording how the lock was made never re-versions it. `op_eval_lock` filters the key out of the envelope `data`, because the CLI can never observe a round-trip and echoing it made the op and MCP envelopes differ permanently on an identical lock (`RUN-02`).

## Task Commits

Each task was one RED commit followed by one GREEN commit:

1. **Task 1: Elicitation helper maps accept, decline, cancel**
   - `20be411` (test) — five failing helper contracts over a fake ctx and the real SDK result types
   - `6c6c2aa` (feat) — `_agent_param` + `async def _elicited_evidence` beside `host_probe`
2. **Task 2: human_evidence through `_culvert_token` and the extract/operand/convention ops**
   - `f0d69d0` (test) — failing block-riding, CLI-default, refusal and MCP-outcome contracts
   - `83d2235` (feat) — token writers and five ops/tools wired (culvert.py, ops.py, server.py)
3. **Task 3: The remaining E2E gates — takeoff, rule, reconcile, reference close, release, eval_lock**
   - `282288c` (test) — failing contracts for the six gates, the release cancel case and the tool surface
   - `86dc956` (feat) — takeoff/reconcile writers, `validate_human_evidence`, the catalogue recording, six tools (AGY-02, D-05)

**Plan metadata:** the SUMMARY commit plus the STATE/ROADMAP/REQUIREMENTS/WINDOWS commit that follows it.

## Files Created/Modified

- `src/kcs_mcp/server.py` — `_agent_param`, `async def _elicited_evidence`, and eleven tools converted to `async ... ctx` that pass `human_evidence=await _elicited_evidence(ctx, <Vietnamese/English message>)`: `culvert_scope_approve`, `culvert_extract_approve`, `culvert_reject`, `culvert_convention_approve`, `culvert_operand_approve`, `culvert_takeoff_approve`, `culvert_rule_approve`, `culvert_reconcile_approve`, `culvert_reference_close`, `culvert_output_release`, `eval_lock`
- `src/kcs_core/culvert.py` — `human_evidence` on `_culvert_token`, `_scope_token`, `approve_scope_component`, `approve_conventions` and `_operand_token`, forwarded to `official_provenance`
- `src/kcs_core/ops.py` — the eleven ops accept and pass `human_evidence`; `op_eval_lock` filters the audit key out of its envelope data
- `src/kcs_core/takeoff.py` — `approve_rule` / `approve_group` take the kwarg
- `src/kcs_core/culvert_reconcile.py` — `close_reference` / `approve_group` take the kwarg
- `src/kcs_core/profile.py` — `validate_human_evidence` extracted from `official_provenance` (one guard, two callers)
- `src/kcs_core/eval.py` — `lock_catalog(run_dir, reviewer, human_evidence=None)` validates through the shared guard and records the block on the locked payload
- `tests/test_kcs_mcp.py` — `_FakeElicitCtx`, `_elicitation_result`, `_accepted_evidence_block`, `_run_json`, `_culvert_evidence_id`, `_releasable_blockers` and 15 new tests (all named `test_elicitation_*`), plus the pinned extract-approve assertion updated to the recorded outcome
- `.planning/phases/13-independent-acceptance-and-agy-e2e/deferred-items.md` — the two pre-existing E741 findings in files this plan touched, and the repo-wide `ruff` baseline

## Decisions Made

- **The non-accept outcomes record which outcome they were.** The alternative — collapsing every failure back to the bare `{"mechanism": "agent_param", "human_confirmed": False}` — is exactly what made a cancelled probe indistinguishable from an ordinary agent parameter in Phase 08's `host_probe.json` (RESEARCH Pitfall 5). Recording `action: cancel` / `action: error` + `detail` is what lets 13-07 show the host returned a cancel rather than an accept.
- **`validate_human_evidence` was extracted rather than copied.** The EVAL-01 catalogue lock needed to refuse an unbacked claim too. Inlining the three conditions a second time would create the only thing that can drift from the guard; the extraction moves the identical code and error text to a named function that `official_provenance` now calls, and the existing `test_profile.py` guard test still pins it.
- **The catalogue mechanism is an audit key, not part of the lock identity.** `_catalog_body` is unchanged, so `version` still derives from sources/regions/rules/extractor/config/reviewer/gold alone — a lock made through AGY and one made through the CLI have the same version for the same content, and the difference between them lives beside the recheck where a reader can see it.
- **`op_eval_lock` keeps the mechanism out of the envelope.** The op and the MCP tool must agree step by step (RUN-02, D-08). The CLI never observes a round-trip, so any echoed mechanism diverges forever — and `human_evidence` is an authority field, so the right fix is not to hide it in `normalize_payload` but to keep it out of the compared surface. Per D-08's own rule, an authority difference must not be dropped to make two results look alike; the honest reading is that both drivers report the same lock and the mechanism is read from the artefact.
- **`culvert_scope_approve` and `culvert_reject` were wired too.** The plan lists them as "may take the same wiring" and both already stamp `official_provenance` on the E2E path. Leaving them out would make the scope confirmation and the refusal the only two decisions on the path that can never be certified as human. Four lines each, same defaulted-kwarg pattern, no new surface.
- **No test can mint an accept from an agent-built dict.** Task 1's tests feed a real `AcceptedElicitation` through a fake `ctx`; Tasks 2-3 feed a hand-built accepted block straight into the op, which is the only place a block can enter. The refusal cases run the same entry points, so the mapping is the single door.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Echoing the mechanism on the lock envelope made the two drivers permanently disagree**
- **Found during:** Task 3 (GREEN phase)
- **Issue:** `op_eval_lock` returns the whole catalogue as its envelope `data`. With `lock_catalog` recording `human_evidence`, the op (CLI) and the MCP tool produced different `data` for an **identical** lock decision — `test_parity_eval_lock` failed on `normalize_payload(op_env) == normalize_payload(mcp_env)`, and it would have stayed failed for every real AGY lock. Dropping the key in `normalize_payload` was not an option: D-08 forbids removing a value/permission/source difference to make two results look alike, and `human_evidence` is an authority field.
- **Fix:** `op_eval_lock` filters `human_evidence` out of its envelope `data` (the artefact keeps it, in `run/eval/catalog.json`). The two drivers report the same lock and the same hash; the mechanism is read back from the artefact.
- **Files modified:** src/kcs_core/ops.py
- **Verification:** `tests/test_kcs_mcp.py -k "elicitation or parity"` → 37 passed, including `test_parity_eval_lock` and `test_parity_table_op_reads_the_recorded_step_lists`; logged to `.planning/WINDOWS.md` as an open `deviation`.
- **Committed in:** `86dc956`

**2. [Rule 3 - Blocking] The guard had to move out of `official_provenance` for the lock to reuse it**
- **Found during:** Task 3 (RED phase design)
- **Issue:** `op_eval_lock` has no `official_provenance` call site — it writes `run/eval/catalog.json` — so "accept `human_evidence` and pass it through" needed a recorder. `profile.py` and `eval.py` are not in the plan's `files_modified`, and writing the block without validating it would have let a hand-built `human_confirmed=true` be stored as certified.
- **Fix:** extracted the guard into `profile.validate_human_evidence` (identical conditions, identical error text) and had `lock_catalog` call it before recording. The guard is not relaxed: the extracted function is the same code, and `test_profile.py#test_human_evidence_refuses_unbacked_confirmation` plus the two new refusal tests pin it.
- **Files modified:** src/kcs_core/profile.py, src/kcs_core/eval.py
- **Verification:** `tests/test_kcs_mcp.py#test_elicitation_accept_and_unbacked_claim_on_eval_lock` and `#test_elicitation_unbacked_confirmation_is_refused_on_the_e2e_path` pass; the pre-existing guard test still passes.
- **Committed in:** `86dc956`

**3. [Rule 3 - Blocking] `ruff format` would have rewritten the whole of `server.py` and `test_kcs_mcp.py`**
- **Found during:** Task 1 (GREEN phase)
- **Issue:** running `ruff format` on the two touched files reformatted ~350 lines of pre-existing code, because the project's `line-length` is 100 while both files were written at 88. The churn was whitespace-only and unrelated to this plan, and would have buried the real 46-line diff.
- **Fix:** reverted the format run (`git checkout --` on both files, safe because the RED tests were already committed) and re-applied the two hunks by hand in the file's existing local style. No `ruff format` run in any task; `ruff check` on the changed files reports only pre-existing findings.
- **Files modified:** src/kcs_mcp/server.py (reverted to the committed RED state first, then hand-applied)
- **Verification:** `git diff --stat` after each GREEN step matches only the intended hunks (46 / 148 / 205 insertions); `ruff check` adds no new finding.
- **Committed in:** `6c6c2aa` (the revert was never committed in a broken state)

---

**Total deviations:** 3 auto-fixed (1 bug, 2 blocking)
**Impact on plan:** No scope creep. Deviation 1 is the RUN-02 blocker the plan's own verify would have caught, fixed where it belongs (the adapter, not the comparison); deviation 2 adds two files to `files_modified` to keep ONE guard instead of two; deviation 3 is whitespace-only and prevented.

## Issues Encountered

- **`gsd_run check tdd-red-evidence` cannot classify a pytest run.** The verb parses Node/TAP output (`parseNodeTestSummary`/`tapFailedTestNames`) and requires `command`, `targetTest`, `exitCode` and `output`; a pytest record classifies as `invalid_record`/`zero_tests_discovered` in every case, so it can never return `RED_EVIDENCE_OK` for this repo's runner. `workflow.tdd_mode` is also `false` here, so the gate is advisory. The RED phase was therefore proven the substantive way instead: each RED commit's tests were run first and failed for the intended reason — Task 1 on `ImportError: cannot import name '_elicited_evidence'`, Tasks 2-3 on `TypeError: ... got an unexpected keyword argument 'human_evidence'` and the recorded-outcome `KeyError`/`AssertionError` — before any production line was written.
- **The pinned Phase 09 assertion at `tests/test_kcs_mcp.py` had to change.** `test_culvert_propose_extract_approve_envelope` asserted the exact two-key `agent_param` block on an MCP-driven extract approval. Now that the tool runs the round-trip, an in-memory client with no elicitation callback records `action: error` — so the assertion was updated to check mechanism/human_confirmed and the recorded outcome. This does not weaken anything: `human_confirmed` is still `false`, and the accept path still requires a real host result. The change is in RED commit `f0d69d0` and is the only pre-existing assertion this plan modified.
- **`requirements.ready-ids` reports `0/2`** for `AGY-02` and `RUN-02`: both are declared by several plans in Phase 13 (13-06 and 13-07 among them), so the #2388 shared-ID gate keeps REQUIREMENTS.md from flipping either to Complete until the last declaring plan lands its SUMMARY. They stay **Pending** — `requirements mark-complete` was deliberately not run this time (13-04 hit exactly this trap and had to revert the file).
- **The realized diff is ~15.3K tokens against a 65K estimate** (confidence `low`). The estimate assumed three separate adapter layers; the work turned out to be one mapping function plus defaulted kwargs threaded through writers that already existed, and the expensive-looking part (the release/lock gates) was carried by the same kwarg.
- **Full suite: 570 passed, 0 failed** (13-04 left 555 passing; this plan adds 15 tests, all named `test_elicitation_*`). Phase 11/12 culvert suites re-run explicitly as the dispatch required: `test_culvert_evidence.py test_culvert_takeoff.py test_culvert_reconcile.py test_culvert_output.py test_ops.py test_profile.py` → 157 passed.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None. No placeholder value, no skipped test, no unrun `<verify>`: all six task verifies and all three plan-level verifications were executed and passed. The two open gaps are deliberate, tested decisions logged to `.planning/WINDOWS.md` as `deviation` entries (the lock envelope's filtered audit key, and the two extra files needed to keep one guard), not stubs.

## Threat Flags

None - no new network endpoint, auth path or trust-boundary schema. The one new untrusted input is the MCP host's own `elicit` result, which is read through the installed SDK's result types and can only ever make the decision *more* conservative (a non-`accept` action is recorded and leaves `human_confirmed` false). The guard that refuses an unbacked `human_confirmed=true` is the pre-existing one, now reachable from one more recorder (T-13-01, T-13-03, T-13-05).

## Next Phase Readiness

- **13-07** can drive the whole E2E approve path in a real AGY session: eleven typed tools now ask the host before recording, and whatever AGY returns (`accept`, `decline`, `cancel`, or an error) lands on the ledger row or the locked catalogue as the mechanism that actually happened. The live values are RESEARCH open Q3 and remain 13-07's probe — this plan only proves the mapping against the installed SDK.
- **13-06** reads the same artefacts as before: the D-10 EVAL-01 cell still comes from `catalog.status`, `_catalog_body` is unchanged, and the lock version is still content-derived, so nothing downstream has to learn about `human_evidence`.
- **`AGY-02` and `RUN-02` stay Pending in REQUIREMENTS.md** until the last declaring plan (13-06 or 13-07) lands its SUMMARY. This plan proves the wiring, the mapping and parity on the in-process drivers; the real host session, the real screenshots and a real closed OFFICIAL set are theirs.
- No blockers introduced. The accept path has exactly one door (`_elicited_evidence`), the guard has exactly one implementation (`profile.validate_human_evidence`), and `INTEGRATE_TOOLS` is byte-identical to its pre-plan content.

---
*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-20*

## Self-Check: PASSED

- `13-05-SUMMARY.md` exists on disk
- All six task commits exist (`20be411`, `6c6c2aa`, `f0d69d0`, `83d2235`, `282288c`, `86dc956`); `git log --oneline bd4b1f8..HEAD` lists exactly those
- Task verifies re-run after GREEN: `-k elicitation` 19 passed; `test_typed_tools_not_dispatcher` 1 passed; `-k "elicitation or parity"` 37 passed; `test_elicitation_absent_keeps_the_honest_default_on_cli` 1 passed
- Plan-level verification: the `-k elicitation` set passes; the typed-tool name set is unchanged; the CLI extract-approve still records `{"mechanism": "agent_param", "human_confirmed": False}`
- Phase 11/12 regression: `test_culvert_evidence.py test_culvert_takeoff.py test_culvert_reconcile.py test_culvert_output.py test_ops.py test_profile.py` 157 passed; full suite 570 passed
- `commits: 6` measured from the persisted ledger base `bd4b1f8eec73b7679f8c44dffb68b154d3c582ce` (`git rev-list --count bd4b1f8..HEAD` = 3 RED + 3 GREEN). The SUMMARY commit and the metadata commit that follow it are not in this count — re-measure with `git rev-list --count bd4b1f8..HEAD` after the metadata commit
- `actuals.tokens: 15258` = chars/4 over the realized diff (`git diff bd4b1f8..HEAD -- src tests` = 61032 chars)
- No TDD Gate Compliance violation: every task has its RED commit before its GREEN commit, and `workflow.tdd_mode` is `false` (see Issues Encountered for why `check tdd-red-evidence` cannot classify a pytest run)
