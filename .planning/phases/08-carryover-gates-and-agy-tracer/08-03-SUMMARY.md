---
phase: 08-carryover-gates-and-agy-tracer
plan: 03
subsystem: provenance
tags: [pydantic, provenance, approval-tokens, fail-closed, mcp, cli, audit]

# Dependency graph
requires:
  - phase: 08-carryover-gates-and-agy-tracer (08-01/08-02)
    provides: BASE-01 green baseline; official_provenance row-splat on PDF tokens; recorded-source guard; resolve_calibration_path and the pdf-p derived section namespace
  - phase: 06
    provides: D-10 envelope ops layer, classify_decisions with pdf gate keys, _official_reviewer_error gate
provides:
  - human_evidence block on every new official token (honest agent_param default; unbacked human_confirmed=True unrepresentable at the core)
  - op_pdf_reject — rejection as an append-only content-hash-bound approvals.json decision row (D-04)
  - op_pending — decision-gate lister read from persisted artifacts only, locked runs report the lock (D-12/D-13)
  - op_host_probe — verbatim host elicitation-probe recording into runs/<run>/host_probe.json (D-02/T-08-01)
  - CLI parity: kcs pdf --reject-calibration --reason and kcs pending --run over the same core ops
  - pydantic>=2.13,<3 declared as a direct dependency; single mcp[cli]>=1.17,<2 pin (IN-01)
affects: [08-04 MCP tool wiring, 08-05 UAT and AGY tracer evidence, MAP-07]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
actuals:
  tokens: 6784    # 27136 diff chars / 4 over the files actually changed
  tasks: 3
  commits: 4      # MEASURED: git rev-list --count 677322b..HEAD after the docs + self-check commits

# Tech tracking
tech-stack:
  added:
    - pydantic>=2.13,<3 (promoted from transitive mcp dependency after approved blocking-human checkpoint)
  patterns:
    - "fail-closed human_evidence: mechanism=agent_param/human_confirmed=False default; human_confirmed=True only via an elicitation accept block binding message_hash + at"
    - "artifact-only pending lister: no state store, gate list derived from proposals vs approvals.json tokens"
    - "observation-only probe op: records what the caller observed, never derives human_confirmed"

key-files:
  created: []
  modified:
    - pyproject.toml (pydantic declaration, duplicate mcp pin removed)
    - uv.lock (pydantic promoted to direct dependency, versions unchanged)
    - src/kcs_core/profile.py (official_provenance human_evidence kwarg + validation)
    - src/kcs_core/ops.py (op_pdf_reject, op_pending, op_host_probe)
    - src/kcs_cli/main.py (pdf --reject-calibration/--reason, pending subcommand)
    - tests/test_profile.py, tests/test_ops.py, tests/test_cli.py

key-decisions:
  - "Task 1 pydantic package-legitimacy checkpoint: the human user approved the pydantic>=2.13,<3 declaration (blocking-human gate; decided by a human, not an agent)"
  - "human_confirmed=True is accepted only with mechanism 'elicitation' AND an elicitation block whose action is 'accept' with non-empty message_hash and at (D-01/D-02 fail closed)"
  - "op_host_probe stays MCP-only: the probe measures an MCP host capability; a CLI driver has no host to probe (documented in the op docstring)"
  - "op_pending reads pdf/calibration/*.json and pdf-p*-summaries only — CAD confirm summaries never carry a pdf_geometry gate"

patterns-established:
  - "Pattern: every official token honestly records how the decision was made; agent-typed reviewers can never claim human confirmation"
  - "Pattern: decision ops fail closed — locked runs report the lock before any pending list; invalid elicitation values are refused before any write"

requirements-completed: []  # MAP-07 is declared by more than one plan in this phase (shared with 08-04) — left open per the shared-ID gate; not marked complete here.

coverage:
  - id: D1
    description: "pyproject.toml declares pydantic>=2.13,<3 and contains exactly one mcp[cli]>=1.17,<2 line; uv.lock still resolves pydantic 2.13.5 / mcp 1.29.1"
    verification:
      - kind: other
        ref: "uv run python -c \"pyproject.toml mcp pin count == 1\"; uv lock (resolved 57 packages); uv sync --extra dev (pydantic 2.13.5, mcp 1.29.1)"
        status: pass
    human_judgment: false
  - id: D2
    description: "official_provenance emits human_evidence defaulting to agent_param/human_confirmed=False; unbacked human_confirmed=True raises ValueError (MAP-07, D-01/D-02)"
    requirement: MAP-07
    verification:
      - kind: unit
        ref: "tests/test_profile.py::test_human_evidence_refuses_unbacked_confirmation"
        status: pass
      - kind: unit
        ref: "tests/test_ops.py::test_official_token_provenance (extended: human_evidence default on a real lift range token)"
        status: pass
    human_judgment: false
  - id: D3
    description: "op_pdf_reject appends a content-hash-bound approvals.json row (approved=False + reason + D-14 provenance); classify_decisions renders 'rejected' with audit.py untouched (D-04)"
    verification:
      - kind: unit
        ref: "tests/test_ops.py::test_pdf_reject_records_decision"
        status: pass
    human_judgment: false
  - id: D4
    description: "op_pending lists awaiting gates from persisted artifacts only (count + per-gate items) and reports a locked run's lock first (D-12/D-13)"
    verification:
      - kind: unit
        ref: "tests/test_ops.py::test_op_pending_lists_awaiting_gates + tests/test_ops.py::test_op_pending_locked_run_reports_lock"
        status: pass
    human_judgment: false
  - id: D5
    description: "op_host_probe records the caller's honest observation into runs/<run>/host_probe.json and never derives human_confirmed; invalid elicitation values are refused (D-02, T-08-01)"
    verification:
      - kind: unit
        ref: "tests/test_ops.py::test_op_host_probe_writes_artifact"
        status: pass
    human_judgment: false
  - id: D6
    description: "CLI parity: kcs pdf --reject-calibration --reason and kcs pending --run call the same core ops; pending exits 0/1/2 per the check contract"
    verification:
      - kind: unit
        ref: "tests/test_cli.py::test_cli_accepts_reject_calibration_and_pending_args + tests/test_cli.py::test_cli_pending_missing_run_exits_nonzero_without_traceback"
        status: pass
    human_judgment: false
  - id: D7
    description: "Regression safety: audit.py and tests/golden/ untouched (PROVENANCE_FIELDS unchanged); full suite green"
    verification:
      - kind: unit
        ref: "uv run pytest -q (359 passed, 0 failed); git diff --stat src/kcs_core/audit.py tests/golden/ empty"
        status: pass
    human_judgment: false

# Metrics
duration: 10min
completed: 2026-09-09
status: complete
---

# Phase 08 Plan 03: Decision Ops Summary

**Fail-closed human_evidence on every official token plus the reject, pending and host-probe decision ops at the shared core, with CLI parity and the human-approved pydantic declaration.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-09-09T08:40:57Z
- **Completed:** 2026-09-09T08:51:16Z
- **Tasks:** 3 (Task 1 was a blocking-human gate with no code; Tasks 2-3 implemented)
- **Files modified:** 8

## Accomplishments

- Every new official approval token now carries an honest `human_evidence` block; `human_confirmed=True` is impossible at the core without a host-mediated elicitation accept binding the message hash and time — the machine-enforced honest default (MAP-07, D-01/D-02, T-08-01).
- Rejections are recorded decision rows: `op_pdf_reject` appends a content-hash-bound approvals.json row that `classify_decisions` already renders "rejected" — audit.py untouched (D-04).
- Pending checkpoints survive any interruption: `op_pending` lists awaiting gates (count + per-gate next action) from persisted artifacts only, and a locked run reports the lock before any pending list (D-12/D-13).
- `op_host_probe` records MCP host elicitation-probe observations verbatim into `runs/<run>/host_probe.json`, never deriving human confirmation (D-02, T-08-01) — the artifact 08-04's MCP tool will feed.
- CLI parity on the one core: `kcs pdf --reject-calibration --reason` and `kcs pending --run`; host_probe is deliberately MCP-only.
- pydantic>=2.13,<3 declared after the approved blocking-human package-legitimacy checkpoint; the duplicate mcp pin is gone (IN-01) and the lock still resolves pydantic 2.13.5 / mcp 1.29.1.

## Task Commits

1. **Task 1: Confirm pydantic package legitimacy (blocking-human checkpoint)** — no code; satisfied by the human user's explicit "approved" resume signal. No pyproject edit or uv lock ran before the decision (acceptance criterion held).
2. **Task 2: pyproject declaration + human_evidence on official_provenance** - `d04c238` (feat)
3. **Task 3: Decision ops op_pdf_reject / op_pending / op_host_probe + CLI wiring** - `6c32df4` (feat)

**Plan metadata:** docs(08-03) commit (created together with this SUMMARY)

## Files Created/Modified

- `pyproject.toml` - pydantic>=2.13,<3 declared in [project] dependencies; duplicate `"mcp[cli]>=1.17,<2"` line removed (exactly one remains)
- `uv.lock` - pydantic promoted to a direct dependency; resolved versions unchanged (pydantic 2.13.5, mcp 1.29.1)
- `src/kcs_core/profile.py` - `official_provenance` gained the trailing `human_evidence` kwarg: honest default, ValueError on any unbacked `human_confirmed=True` (naming D-01/D-02); summary_hash, token_valid and the legacy CAD confirm path untouched
- `src/kcs_core/ops.py` - three new ops after `op_pdf_calibration_approve`; `op_pending` calls `verify_sources` first; host_probe.json written via `require_run_artifact`
- `src/kcs_cli/main.py` - `--reject-calibration` in the pdf action group, `--reason`, the `pending` subcommand printing the envelope JSON, `_cmd_pending` with the check exit contract
- `tests/test_profile.py` - `test_human_evidence_refuses_unbacked_confirmation` (RED first, then GREEN)
- `tests/test_ops.py` - extended `test_official_token_provenance`; new `test_pdf_reject_records_decision`, `test_op_pending_lists_awaiting_gates`, `test_op_pending_locked_run_reports_lock`, `test_op_host_probe_writes_artifact` + mirrored PDF calibration helpers
- `tests/test_cli.py` - parser acceptance smoke for `pdf --reject-calibration` and `pending`, plus the missing-run no-traceback check

## Decisions Made

- **pydantic declaration approved (Task 1 checkpoint):** The blocking-human package-legitimacy gate for promoting pydantic>=2.13,<3 to a direct dependency was answered **"approved" by the human user** (not by an agent). Evidence available at the gate: pydantic 2.13.5 already installed transitively via mcp 1.29.1, canonical project at https://github.com/pydantic/pydantic, bounded specifier >=2.13,<3. Recorded verbatim; the A5 no-elicitation fallback was not taken.
- **Elicitation accept is the only human_confirmed=True path:** enforced in `official_provenance` with message_hash and at required non-empty, so the confirmation binds content and time (D-01).
- **op_pdf_reject rows reference the calibration block's hash** (the same content `calibration_token` covers), so a reject and a later approve of the same proposal share one content identity; the row stores the resolved derived section id.
- **host_probe has no CLI:** documented in the op docstring — the probe measures an MCP host capability; the op stays in the shared core for the 08-04 MCP tool and RUN-02 parity.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Locked-run test could not be produced with _tamper_tabular**
- **Found during:** Task 3 (test_op_pending_locked_run_reports_lock)
- **Issue:** The plan's hint "(use _tamper_tabular: paused + 'locked', no list)" cannot produce the tested state — `tabular.json` is a run artifact, not a recorded run.json source, so tampering it never trips `verify_sources` and the run never locks.
- **Fix:** The test tampers a recorded source instead (the synthetic PDF registered by `start_run`), which is the only way a run becomes locked; the assertion contract (paused + data "locked" + lock reason in errors, never a pending list) is unchanged.
- **Files modified:** tests/test_ops.py
- **Verification:** test_op_pending_locked_run_reports_lock green; lock reason surfaced in errors
- **Committed in:** 6c32df4 (part of task commit)

**2. [Rule 1 - Bug] op_pdf_reject row content identity resolved to the calibration block**
- **Found during:** Task 3
- **Issue:** The plan named `canonical_payload=proposal payload` and `section {section}` ambiguously; hashing the whole proposal file would break content-hash identity with the approve token, which covers `proposal["calibration"]` (and which op_pending's token_valid check re-derives).
- **Fix:** The reject row stores the resolved derived section id and hashes the calibration block — the same content identity the approve token and the pending gate use; the provenance invariant `summary_hash == summary_hash(canonical_payload)` holds.
- **Files modified:** src/kcs_core/ops.py
- **Verification:** asserted in test_pdf_reject_records_decision
- **Committed in:** 6c32df4 (part of task commit)

---

**Total deviations:** 2 auto-fixed (2x Rule 1 - bug/test-mechanism)
**Impact on plan:** None on behavior contracts; both fixes make the tests exercise the true locked-run and content-hash invariants.

## Issues Encountered

- `uv sync` without `--extra dev` removed pytest/ruff (they live in `[project.optional-dependencies] dev`); re-ran `uv sync --extra dev` to restore the dev extra. No production impact.
- `requirements.ready-ids` reports MAP-07 0/1 ready: the requirement is declared by more than one plan in this phase (08-04 wires the MCP tools), so REQUIREMENTS.md was intentionally NOT marked complete here.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 08-04 can wire the MCP tools directly: `op_host_probe` (the async tool records `{at, elicitation, ...}` verbatim), `op_pdf_reject` and `op_pending` already return the standard five-key envelopes from the shared core, and the CLI dispatch proves the same-ops contract (`op_pdf_reject|op_pending` key links from src/kcs_cli/main.py).
- The `official_provenance(human_evidence=...)` kwarg is the prepared seam for wiring `ctx.elicit` into approve tools if the live probe shows elicitation works (flagged follow-up decision, not built speculatively in this phase).
- MAP-07 stays open until 08-04 completes its shared-ID portion; MAP-07's human-proof classification is expected to remain `human_needed` unless the live AGY probe renders elicitation to a human (D-02 fail closed).
- Full suite green (359 passed) with audit.py and tests/golden/ untouched; golden behavior unchanged.

---
*Phase: 08-carryover-gates-and-agy-tracer*
*Completed: 2026-09-09*

## Self-Check: PASSED

- FOUND: 08-03-SUMMARY.md (this file, committed in ee17b17)
- FOUND: d04c238 (Task 2), 6c32df4 (Task 3), ee17b17 (plan metadata)
- commits measured from plan base 677322b: 4 (2 production + docs + self-check)
- STATE.md position advanced to plan 4 of 5; stopped-at "Completed 08-03-PLAN.md"