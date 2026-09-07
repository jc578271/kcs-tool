---
status: testing
phase: 07-confirmed-pdf-image-ingest
source: [07-VERIFICATION.md]
started: 2026-09-07T04:15:00Z
updated: 2026-09-07T04:15:00Z
---

## Current Test

number: 1
name: D-16 paired work-copy plot of BVHC dao dap dot 13.dwg (07-USER-SETUP.md still Incomplete)
expected: |
  Engineer copies the sample DWG to a work path, plots 1-2 sections to a new PDF under the run, optionally renders a PNG twin, runs kcs pdf pages → region → station → calibration with real anchors → picks or drafts → geometry approve with an explicit human reviewer, compares available kinds to the confirmed DWG path, and confirms the templates/ source DWG sha256 is unchanged. Station proposal without --station on this title block must be original None (G-07-7); the user supplies --station.
awaiting: user response
auto_run: 2026-09-07T14:22Z completed end-to-end under the user's "auto test all checkpoints" instruction (see Auto-Run below). This is NOT a human sign-off; the D-16 paired exercise still needs the engineer's own pass with an explicit human reviewer.

## Tests

### 1. D-16 paired work-copy plot of BVHC dao dap dot 13.dwg (07-USER-SETUP.md still Incomplete)
expected: Engineer copies the sample DWG to a work path, plots 1-2 sections to a new PDF under the run, optionally renders a PNG twin, runs kcs pdf pages → region → station → calibration with real anchors → picks or drafts → geometry approve with an explicit human reviewer, compares available kinds to the confirmed DWG path, and confirms the templates/ source DWG sha256 is unchanged. Station proposal without --station on this title block must be original None (G-07-7); the user supplies --station.
result: pending

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps

G-07-7 closed in code by 07-09 (see Previous Cycle). No open UAT gaps.

## Auto-Run (2026-09-07 post-07-09 — agent-driven, NOT a human sign-off)

AUTO-DRIVEN DISCLOSURE: every approval (--approve-calibration, --approve-geometry --lobes) was
executed by the agent with reviewer id "jc578271" under the user's "auto test all checkpoints"
instruction. This is NOT a human UAT sign-off. 07-USER-SETUP.md stays Incomplete.

Run: `runs/20260907-142247-d16-uat-20260907-post0709/`. Same work copy + plot reused
(`runs/run-d16-uat/work/plot-30620.pdf`, sha 6c5dad9e…; source DWG never re-saved). PNG twin
re-rendered with pymupdf 2× into the run's `work/plot-30620.png` (347,340 bytes, 1224×1584).

| Step | Result |
|------|--------|
| pages | `pdf/pages.json` written from the recorded PDF source |
| calibrate WITHOUT --station (G-07-7 live) | `pdf/calibration/pdf-p0-30660.json` with **station = None** — the title-block range `kM30+087 / - / km32+000` is no longer proposed (pre-07-09 this returned original=`kM30+087`); D-03 fallback normalized `--section 30660` → `pdf-p0-30660` |
| calibrate WITH --station Km30+660 | same derived id `pdf-p0-30660` (G-07-4); s_h/s_v identical Decimal strings to prior cycles |
| approve-calibration | reviewer jc578271, gate pdf_calibration |
| paths | `pdf/paths/page-0.json`; prior ids d1779/d1884/d1893 all present |
| geometry (confidence "high") | summary + `pdf/overlays/pdf-p0-30660-overlay.png`; `lobe_candidates` ids **lob-30660-0c454056 / 396a4a11 / 0d4eef5e** — byte-identical centroid-hash ids to prior cycles (G-07-2 stable across runs) |
| approve-geometry --lobes lob-30660-396a4a11 | units_confirmed True; both approvals recorded in approvals.json |
| areas | existing-design approved total **28.02107690792315**; two unconfirmed-lobe exceptions (0c454056, 0d4eef5e); as-built/k95/k98 unavailable (not picked) |
| kcs check | active |
| source DWG sha256 | 5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859 identical before and after |

Gate behavior observed: numeric confidences (0.95) block the summary — D-13 requires the literal
`"high"` per pick before `--approve-geometry` will run; the first approve attempt was correctly
refused ("blocked by low-confidence picks"), the re-pick with `"high"` passed. This is the gate
working as designed.

Kinds comparison unchanged from prior cycles: PDF existing-design 28.021 m² vs template/DWG k95
608.26 m² at sec-30660 — same documented scale/coverage limit (unreviewed auto-calibration must
not enter paid quantities; D-06 human scale confirmation needed for full-sheet ingest). Not a
code gap.

## Previous Cycle (2026-09-07 pre-07-09 — diagnosed G-07-7)

AUTO-DRIVEN DISCLOSURE: every approval (--approve-calibration, --approve-geometry --lobes) was executed by the agent with reviewer id "jc578271" under the user's "auto test all checkpoints" instruction. This is NOT a human UAT sign-off. 07-USER-SETUP.md stays Incomplete.

Work copy + plot reused from the 2026-09-06 cycle (source DWG was not re-saved): `runs/run-d16-uat/work/BVHC_work.dwg` and `plot-30620.pdf` (693,072 bytes, 1 page 612×792 pt). Fresh PNG twin rendered with pymupdf 2× into `runs/20260907-095206-d16-uat-20260907/work/plot-30620.png` (347,340 bytes, 1224×1584).

| Step | Result |
|------|--------|
| pages | 1 page, word_count 1078 |
| region | `--rect 32,42.1,198.2,271.3` → `pdf/regions/p0-r1-preview.png` |
| station (no --station) | `propose_station` → original=`kM30+087` canonical 30087 (FAIL vs G-07-1; later G-07-7) |
| calibrate | `--section 30660 --station Km30+660` → `pdf/calibration/pdf-p0-30660.json` (G-07-4 PASS); s_h/s_v same Decimal strings as 2026-09-06 |
| approve-calibration | reviewer jc578271, gate pdf_calibration |
| paths | 1998 candidates; previous d1779/d1884/d1893 ids still present |
| geometry | overlay `pdf/overlays/pdf-p0-30660-overlay.png`; units_confirmed False until approve; lobe_candidates centroid-hash ids (G-07-2 PASS) |
| approve-geometry | `--lobes lob-30660-396a4a11`; units_confirmed True |
| areas | existing-design approved total 28.02107690792315; two unconfirmed-lobe exceptions; as-built/k95/k98 unavailable (not picked) |
| source DWG sha256 | identical before and after |
| kcs check | active |

Honest kinds comparison vs DWG path `runs/run-kcs-k95-km30620-km30800/` sec-30660: template/DWG k95 area 608.26 m²; PDF existing-design 28.021 m². Same scale/coverage limit as 2026-09-06 Gap 3 (not re-opened as a code gap): unreviewed auto-calibration must not enter paid quantities.

G-07-7 (closed by 07-09): title-block range `kM30+087 / - / km32+000` was proposed as the section station because `_range_endpoints` ran on a flat `(y0,x0)` list (condition A) and leftover numerals `1`/`13`/`2025` would still hit `_BARE_INT` if only A were fixed (condition B). 07-09 grouped adjacency by pymupdf `(block, line)` / `word_no` and restricted word-proposal identity to Km-prefixed and compact grammars. Post-07-09 observation on the same plot+rect: `propose_station` original=None, provenance=none. That observation is not a human sign-off.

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
Live re-test 2026-09-07 shows 07-06 did not close the station-proposer miss on this plot
(G-07-7); 07-09 closed that miss in code.

---
*Phase: 07-confirmed-pdf-image-ingest*
