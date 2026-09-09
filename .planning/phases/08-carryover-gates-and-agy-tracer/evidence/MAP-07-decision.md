# MAP-07 Close Decision — Branch A (recorded 2026-09-09)

Decided by the engineer (jc578271) during the phase 08 UAT session (`/gsd-verify-work 8`),
answering the verification test "MAP-07 close rule".

## Decision

**Branch A — keep MAP-07/UAT-01 open with the named missing capability.**

- No new elicitation-accept wiring is planned right now.
- MAP-07/UAT-01 stay open until a host-mediated elicitation accept is wired **and used** in
  a real AGY session.
- Until then, approve rows recorded through CLI/MCP remain `agent_param` /
  `human_confirmed: false` — supporting evidence only, never the binding sign-off (D-02).
- Evidence walks are still performed and persisted (D-06 preview, overlay, đối chiếu), but
  none of them closes MAP-07 by itself.

## Why not Branch B

Branch B (wire elicitation accept → human click in AGY closes MAP-07 with verifiable
evidence) remains the eventual path (ROADMAP keeps AGY-02 in scope), but is not scheduled
in this phase.

## State after the decision

- `approvals.json` in `runs/20260909-162008-agy-01-tracer` — one calibration row,
  `agent_param`, `human_confirmed: false` — stays the honest ledger.
- `.planning/REQUIREMENTS.md` — UAT-01 / AGY-01 / MAP-07 unchecked, traceability table
  `Human Needed` (commit `837255f`).
- `08-VERIFICATION.md` human_needed status stands; fail-closed behavior verified
  (`test_human_evidence_refuses_unbacked_confirmation`, no fallback UI).
- The 08-05 judgment-tier prohibition (agent-typed reviewer ≠ human confirmation) is
  resolved by this human decision, not by the verifier report.