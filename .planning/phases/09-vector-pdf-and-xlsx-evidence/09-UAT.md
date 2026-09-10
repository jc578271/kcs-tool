---
status: complete
phase: 09-vector-pdf-and-xlsx-evidence
source: [09-VERIFICATION.md]
started: 2026-09-10T07:45:00Z
updated: 2026-09-10T08:20:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Judgment-tier must-NOT review — PLAN prohibitions (ADR-550)
expected: No prohibited behavior is silently `passed` anywhere in the shipped CLI/MCP flow (tim/datum/AEA routing, winner-picking on conflict, EVAL accuracy inference, agent-param approvals). Decide on CR-01: fix or accept as documented residual risk.
result: pass
auto_tested: |
  Verified by automated check instead of manual confirmation (user delegated: "auto test all checkpoints").
  - conflict_group never picks a winner: `ops.py:1905` refuses the approve while
    group members still disagree (D-16); `culvert.py:42-45` documents it as an
    engineer-written grouping key, never an approval.
  - human evidence defaults honest: `profile.py:118` defaults
    `{"mechanism": "agent_param", "human_confirmed": False}`
    (test_map05_agent_param_not_human_confirmed passes).
  - EVAL accuracy stays honest: ROADMAP.md/STATE.md/HOLD-OUT-PLAN.md keep
    `accuracy_not_demonstrated` while no locked hold-out exists; EVAL-01/02/03
    do not close.
  - tim/datum/AEA isolation: culvert.py docstring (PDF-06/D-13) — proposals and
    convention-table numbers never route through the tim/datum/AEA helpers.
  - Full suite: 415 passed.
  CR-01 decision: PATCHED (not accepted as residual risk). Confirmed real —
  `edit_fields` loaded whatever file a traversed id resolved to
  (`../../approvals` → `run/approvals.json`, the approve ledger), patched it and
  rewrote it in place. Fix: `_proposal_path` in `src/kcs_core/culvert.py` now
  refuses path separators and `.`/`..` via the existing
  `pdfimg._valid_section_name` before any read or write (T-09-06). Regression
  test `test_cr01_evidence_id_traversal_refused` asserts the refusal and a
  byte-identical approvals ledger.

## Summary

total: 1
passed: 1
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none — CR-01 was fixed inline during this verification rather than accepted]