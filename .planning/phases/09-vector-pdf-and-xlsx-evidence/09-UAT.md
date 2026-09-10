---
status: testing
phase: 09-vector-pdf-and-xlsx-evidence
source: [09-VERIFICATION.md]
started: 2026-09-10T07:45:00Z
updated: 2026-09-10T07:45:00Z
---

## Current Test

number: 1
name: Judgment-tier must-NOT review — confirm the 12 deduplicated PLAN prohibitions (ADR-550: never a silent `passed`)
expected: |
  The intended CLI/MCP path never silently converts a prohibited action into a `passed` state: tim/datum/AEA stays unrouted on the culvert path; contradicting values are stored under conflict_group without a winner being chosen; EVAL accuracy stays `accuracy_not_demonstrated`; region/operand approvals require human evidence. The LLM-judge pass found no violation on the intended path.
  Decision to record: either patch CR-01 from 09-REVIEW.md (`_proposal_path` lacks `_valid_section_name`, so an `evidence_id` like `../../approvals` can overwrite `run/approvals.json`) or explicitly accept that residual risk.
awaiting: user response

## Tests

### 1. Judgment-tier must-NOT review — PLAN prohibitions (ADR-550)
expected: No prohibited behavior is silently `passed` anywhere in the shipped CLI/MCP flow (tim/datum/AEA routing, winner-picking on conflict, EVAL accuracy inference, agent-param approvals). Decide on CR-01: fix or accept as documented residual risk.
result: [pending]

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps