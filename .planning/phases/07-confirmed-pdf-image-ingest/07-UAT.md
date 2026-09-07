---
status: testing
phase: 07-confirmed-pdf-image-ingest
source: [07-VERIFICATION.md]
started: 2026-09-07T03:05:00Z
updated: 2026-09-07T03:05:00Z
---

## Current Test

number: 1
name: D-16 paired work-copy plot of BVHC dao dap dot 13.dwg — human sign-off
expected: |
  Engineer copies the sample DWG to a work path, plots 1–2 sections to a new PDF under the run,
  optionally renders a PNG twin, runs kcs pdf pages → region → station → calibration with real
  anchors → picks or drafts → geometry approve with an explicit reviewer, compares available
  kinds to the confirmed DWG path for those stations, and confirms the templates/ source DWG
  sha256 is unchanged.
  Expected result: same area kinds for compared stations; source DWG hash identical; no invented
  measurements.
awaiting: user response

## Tests

### 1. D-16 paired exercise on a work copy of BVHC dao dap dot 13.dwg (see 07-USER-SETUP.md)
expected: Plotted PDF (and PNG twin) flow through kcs pdf pages → region → station → calibration with real anchors → path picks or drafts → geometry approve with an explicit reviewer; compared stations yield the same area kinds as the confirmed DWG path; templates/ source DWG sha256 is unchanged.
result: [pending]

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps

## Previous Cycle (2026-09-06 — auto-driven, superseded)

The 2026-09-06 UAT cycle ran this same D-16 exercise end-to-end but every approval
(--approve-calibration ×2, --approve-geometry ×3, lobe confirmation) was executed by the agent
with reviewer id "jc578271" under an "auto test all checkpoints" instruction — NOT a human
sign-off. Flow mechanics PASSED (work copy, plot via AutoCAD COM, pages/region/calibration/
paths/geometry/areas all traceable under `runs/run-d16-uat/`); source DWG sha256
(5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859) unchanged. Numeric
agreement with the DWG path was INCONCLUSIVE (PDF existing-design 28.021 m² vs template
Thiết kế 608.26 m² at sec-30660): the sheet's true scale could not be established from plotted
vectors (three constraints disagree) and the drawn tile does not span the full embankment the
template covers — the mismatch confirmed the unreviewed-auto-calibration gate works as
designed, but full-sheet ingest + D-06 human scale confirmation are needed to reproduce
template quantities. Four issues from that cycle (station proposer picks sheet-range text,
lobe operator surface, sheet scale not machine-derivable, calibration file naming) were
subsequently closed by plans 07-06 and 07-07. Full evidence is in git history of this file.

---
*Phase: 07-confirmed-pdf-image-ingest*