---
status: partial
phase: 08-carryover-gates-and-agy-tracer
source: [08-VERIFICATION.md]
started: 2026-09-09T11:47:00Z
updated: 2026-09-09T12:39:39Z
---

## Current Test

number: 1
name: UAT D-16 completion — human confirm on displayed content (D-06 preview persisted)
expected: |
  D-06 preview persisted at evidence/D-16-UAT-D06-preview.md (panels A–D + parameter
  table + geometry-pick candidates + hash table). Engineer confirms scale/tim/datum on
  displayed content AND the color→role mapping for geometry picks; then picks → overlay →
  --approve-geometry (agent_param, supporting evidence under Branch A) → đối chiếu saved.
awaiting: user response

## Tests

### 1. UAT D-16 completion (UAT-01 / ROADMAP SC3)
expected: |
  Resume runs/20260909-162008-agy-01-tracer (or name a new run). Present DWG work copy +
  PDF page 0 + raster twin with the parameter table (D-06). Confirm scale/tim/datum AND
  geometry. Persist the preview (the claimed D-16-UAT-D06-preview.md is NOT on disk).
  Save đối chiếu numbers as path+sha256 (the 28.021 vs 608.26 m² note is transcript-only).
  Keep source hashes 6c5dad9e… / 5d928826….
result: issue
reported: "Auto-sweep confirms the walk does not exist on disk: no summaries/ dir, no geometry token (0 pdf_geometry rows in approvals.json), D-16-UAT-D06-preview.md absent, evidence/screenshots/ empty, đối chiếu 28.021 vs 608.26 m² appears only in PLAN/CONTEXT/SUMMARY prose (no path+sha256 artifact). approvals.json holds exactly one calibration-only row: gate pdf_calibration, reviewer jc578271, driver mcp, human_evidence agent_param / human_confirmed false; kcs pending → status ok, pending_count 0. Auto-verified intact: source PDF sha256 6c5dad9e… and DWG 5d928826… (both work copies byte-identical to the read-only template), run.json source binding, calibration pdf-p0-30660.json (station Km30+660/30660, positive s_h/s_v, tim/datum present), host_probe.json elicitation cancel + declared_by_client true. D-16 is NOT completed; per ROADMAP SC3 it stays human_needed."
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
  reason: "User requested auto-test; sweep found the walk absent — geometry never proposed (no summaries/, no geometry token), D-16-UAT-D06-preview.md missing, đối chiếu transcript-only; only a calibration-only agent_param row (human_confirmed: false) with pending_count 0 exists. Source hashes and calibration JSON verified intact."
  severity: major
  test: 1
  root_cause: "Human D-16 walkthrough was never performed; the session approved calibration only and its outcome file claims signed-off contrary to D-02/ROADMAP SC3. Not a code defect — verifier holds PDF-01/BASE-01 verified at HEAD 468b132 and names no code gap."
  artifacts:
    - path: "runs/20260909-162008-agy-01-tracer/approvals.json"
      issue: "single calibration-only row, human_confirmed: false"
    - path: "evidence/UAT-01-outcome.md"
      issue: "verdict signed-off while ledger says agent_param / human_confirmed false"
  missing:
    - "geometry proposal + confirm on displayed content (D-06 side-by-side preview persisted)"
    - "đối chiếu numbers saved as a run/repo artifact with path+sha256"
    - "screenshots S1–S5 or the named gap kept"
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