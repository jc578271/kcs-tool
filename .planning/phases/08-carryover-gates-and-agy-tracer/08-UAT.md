---
status: partial
phase: 08-carryover-gates-and-agy-tracer
source: [08-VERIFICATION.md]
started: 2026-09-09T11:47:00Z
updated: 2026-09-09T13:16:37Z
---

## Current Test

[testing paused — 2 items outstanding: 1 issue + 1 blocked]

## Tests

### 1. UAT D-16 completion (UAT-01 / ROADMAP SC3)
expected: |
  Resume runs/20260909-162008-agy-01-tracer (or name a new run). Present DWG work copy +
  PDF page 0 + raster twin with the parameter table (D-06). Confirm scale/tim/datum AND
  geometry. Persist the preview (the claimed D-16-UAT-D06-preview.md is NOT on disk).
  Save đối chiếu numbers as path+sha256 (the 28.021 vs 608.26 m² note is transcript-only).
  Keep source hashes 6c5dad9e… / 5d928826….
result: issue
reported: "User delegated station/role decision to the agent. Agent HOLD 2026-09-09 (evidence/D-16-agent-HOLD.md, sha256 f1e987cf947ffda79e35ed10e1ad9d30495a197d1680df4a70e69f14708763b5): do not propose/approve geometry, do not compute areas. Named missing: (1) station Km30+660 is agent-supplied with no stamp↔handle binding; lbl_r1c1.png reads Cọc:31-4 / Km:31+080.00 as a conflicting lead not assigned as alternate; (2) page rotated 90°, H far-anchor historically assumed isotropic; (3) color-longest candidates retracted (unsupported concatenations); (4) 28.021 vs 608.26 is Pitfall-5, not a match. D-06 preview persisted then guesses retracted. Ledger unchanged: one pdf_calibration row, agent_param / human_confirmed false. Source hashes 6c5dad9e… / 5d928826… intact. This HOLD is not human geometry confirmation (MAP-07 Branch A). UAT-01 stays human_needed."
severity: major

### 2. AGY-01 host session confirmation (AGY-01)
expected: |
  In Antigravity, /mcp shows kcs connected, 38 tools including host_probe/pdf_reject/pending,
  Vietnamese request drove start→check→pdf_pages→pdf_regions→pdf_calibration_propose to a
  checkpoint with next actions, Km30+660 intact; host_probe.json elicitation cancel +
  declared_by_client true matches what you saw. Screenshots S1–S5 captured or the empty
  evidence/screenshots/ gap stays named. Stdio smoke (tool_count 38) is not host evidence.
result: blocked
blocked_by: other
reason: "Auto-test re-ran the transport layer only: stdio smoke → tool_count 38 including host_probe/pdf_reject/pending (server kcs 1.29.1), and host_probe.json (elicitation cancel, declared_by_client true) matches the on-disk record. The confirmation itself requires the engineer's live Antigravity host session (/mcp, Vietnamese-driven flow, Km30+660 checkpoint) and screenshots S1–S5, which no automated run can produce — stdio smoke is explicitly not host evidence."

### 3. MAP-07 close rule (MAP-07 / ROADMAP SC5 / D-02)
expected: |
  Decide: leave MAP-07/UAT-01 open until a host-mediated elicitation accept is wired and
  used, or keep them open with that named missing capability. Do not treat
  reviewer: jc578271 + driver: mcp + mechanism: agent_param (human_confirmed: false) as
  human confirmation. REQUIREMENTS.md checkboxes must match the ledger; official_provenance
  still raises on unbacked human_confirmed=true; no fallback UI. 08-05 judgment-tier
  prohibition resolved by a human.
result: pass
note: "Human decision recorded 2026-09-09 (evidence/MAP-07-decision.md): Branch A — keep MAP-07/UAT-01 open until a host-mediated elicitation accept is wired and used; agent_param rows stay supporting evidence only. REQUIREMENTS.md aligned to the ledger (commit 837255f); official_provenance raises on unbacked human_confirmed=true (test passed); no fallback UI in src/."

## Summary

total: 3
passed: 1
issues: 1
pending: 0
skipped: 0
blocked: 1

## Gaps

- gap_id: G-08-1
  truth: "D-16 walk exists: calibration and geometry confirmed on displayed content, preview persisted, đối chiếu saved as path+sha256, source hashes unchanged"
  status: failed
  reason: "User delegated the decision; agent HOLD named the missing pieces instead of inventing geometry. Station identity unproven, calibration axes mismatch rotated page, line-role candidates retracted, no area computed."
  severity: major
  test: 1
  root_cause: "No independent stamp↔viewport↔station-handle binding; historical Km30+660 was agent --station; H-anchor constructed from assumed isotropy; get_drawings longest-by-color concatenates unsupported bridges. Not a code defect in PDF-01/BASE-01. Closing UAT-01 needs a correctly identified stamp, oriented anchors, and entity picks — then a host-mediated elicitation accept (MAP-07 Branch A)."
  artifacts:
    - path: "runs/20260909-162008-agy-01-tracer/approvals.json"
      issue: "single calibration-only row, human_confirmed: false"
    - path: "evidence/UAT-01-outcome.md"
      issue: "verdict signed-off while ledger says agent_param / human_confirmed false"
    - path: "evidence/D-16-agent-HOLD.md"
      issue: "agent HOLD documenting named gaps; sha256 f1e987cf947ffda79e35ed10e1ad9d30495a197d1680df4a70e69f14708763b5"
  missing:
    - "independent stamp to CAD station-handle binding (not agent --station, not filename)"
    - "calibration with offset along page Y / elevation along page X, measured (not isotropic) anchors"
    - "geometry picks from unbridged source segments with CAD-layer evidence, then host elicitation accept"
  debug_session: ""
- gap_id: G-08-3
  truth: "REQUIREMENTS.md checkboxes match the ledger (human_confirmed: false), agent approve never counts as human confirmation"
  status: resolved
  resolved_by: "inline doc fix + human decision (verify-work session, no gap plan)"
  resolved_at: 2026-09-09
  reason: "Auto-test: REQUIREMENTS.md marks UAT-01/MAP-07 [x] Complete while approvals.json says agent_param / human_confirmed false. Fail-closed tests pass; no fallback UI."
  severity: major
  test: 3
  root_cause: "Executor wrote Complete checkboxes ahead of verification; VERIFICATION.md explicitly does not accept them. MAP-07 close rule (elicitation-accept wiring vs named open capability) awaited a human decision."
  artifacts:
    - path: ".planning/REQUIREMENTS.md"
      issue: "UAT-01/MAP-07 checkboxes and traceability table say Complete, ahead of the ledger"
  missing:
    - "human MAP-07 branch decision; then align REQUIREMENTS.md checkboxes to the ledger"
  debug_session: ""
  resolution: "Branch A decided (evidence/MAP-07-decision.md); REQUIREMENTS.md unchecked for UAT-01/AGY-01/MAP-07, traceability Human Needed (commit 837255f)."