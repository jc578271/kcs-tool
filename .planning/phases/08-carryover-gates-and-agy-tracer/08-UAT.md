---
status: testing
phase: 08-carryover-gates-and-agy-tracer
source: [08-VERIFICATION.md]
started: 2026-09-09T11:47:00Z
updated: 2026-09-09T11:47:00Z
---

## Current Test

number: 1
name: Complete UAT D-16 on Km30+660 (scale/tim/datum AND geometry, preview persisted, đối chiếu hashed)
expected: |
  Calibration and geometry are confirmed on displayed content, or each missing piece is named.
  A calibration-only agent_param row with pending_count 0 because geometry was never proposed
  does not complete D-16. Until that walk exists, UAT-01 and Phase 08 stay human_needed (ROADMAP SC3).
awaiting: user response

## Tests

### 1. UAT D-16 completion (UAT-01 / ROADMAP SC3)
expected: |
  Resume runs/20260909-162008-agy-01-tracer (or name a new run). Present DWG work copy +
  PDF page 0 + raster twin with the parameter table (D-06). Confirm scale/tim/datum AND
  geometry. Persist the preview (the claimed D-16-UAT-D06-preview.md is NOT on disk).
  Save đối chiếu numbers as path+sha256 (the 28.021 vs 608.26 m² note is transcript-only).
  Keep source hashes 6c5dad9e… / 5d928826….
result: [pending]

### 2. AGY-01 host session confirmation (AGY-01)
expected: |
  In Antigravity, /mcp shows kcs connected, 38 tools including host_probe/pdf_reject/pending,
  Vietnamese request drove start→check→pdf_pages→pdf_regions→pdf_calibration_propose to a
  checkpoint with next actions, Km30+660 intact; host_probe.json elicitation cancel +
  declared_by_client true matches what you saw. Screenshots S1–S5 captured or the empty
  evidence/screenshots/ gap stays named. Stdio smoke (tool_count 38) is not host evidence.
result: [pending]

### 3. MAP-07 close rule (MAP-07 / ROADMAP SC5 / D-02)
expected: |
  Decide: leave MAP-07/UAT-01 open until a host-mediated elicitation accept is wired and
  used, or keep them open with that named missing capability. Do not treat
  reviewer: jc578271 + driver: mcp + mechanism: agent_param (human_confirmed: false) as
  human confirmation. REQUIREMENTS.md checkboxes must match the ledger; official_provenance
  still raises on unbacked human_confirmed=true; no fallback UI. 08-05 judgment-tier
  prohibition resolved by a human.
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps

No code `gaps:` for /gsd-plan-phase --gaps (verifier: 26/29 must-haves verified, PDF-01 and
BASE-01 hold at HEAD 468b132). The phase goal's human half is open: D-16 did not confirm
geometry or persist preview/đối chiếu; AGY screenshots were not saved; MAP-07 is fail-closed
but not human-proof.