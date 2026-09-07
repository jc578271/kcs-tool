---
status: diagnosed
phase: 07-confirmed-pdf-image-ingest
source: [07-VERIFICATION.md]
started: 2026-09-07T03:05:00Z
updated: 2026-09-07T02:59:33Z
---

## Current Test

[testing complete]

## Tests

### 1. D-16 paired exercise on a work copy of BVHC dao dap dot 13.dwg (see 07-USER-SETUP.md)
expected: Plotted PDF (and PNG twin) flow through kcs pdf pages → region → station → calibration with real anchors → path picks or drafts → geometry approve with an explicit reviewer; compared stations yield the same area kinds as the confirmed DWG path; templates/ source DWG sha256 is unchanged.
result: issue
reported: "Auto-tested 2026-09-07. Flow pages→region→calibrate→approve-calibration→paths→geometry→approve-geometry --lobes→areas works under runs/20260907-095206-d16-uat-20260907/; G-07-4 closed live (--calibrate --section 30660 wrote pdf/calibration/pdf-p0-30660.json); G-07-2 closed live (lobe_candidates lob-30660-0c454056/396a4a11/0d4eef5e, --lobes lob-30660-396a4a11 paid 28.021 m²); source DWG sha256 5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859 unchanged; kcs check active. Station proposal without --station still returns original=kM30+087 (title-block range start) so G-07-1 is not closed on this rotated title block. Compared kinds do not match the DWG path: PDF existing-design 28.021 m² vs DWG/template k95 608.26 m² at sec-30660; as-built/K unavailable because those lines were not picked. Approvals reviewer jc578271 were agent-driven, not a human sign-off."
severity: major

## Summary

total: 1
passed: 0
issues: 1
pending: 0
skipped: 0
blocked: 0

## Gaps

- gap_id: G-07-7
  truth: "A title-block chainage range inside the marked region is not proposed as the section station; the user must supply --station"
  status: failed
  reason: "User reported: Auto-tested 2026-09-07. Station proposal without --station still returns original=kM30+087 (title-block range start) so G-07-1 is not closed on this rotated title block."
  severity: major
  test: 1
  root_cause: "Two conditions. (A) propose_station flattens get_text('words') to texts=[w[4] for w in sorted(inside,(y0,x0))] and discards pymupdf block/line/word_no; _range_endpoints rule B tests dash adjacency only at ±1/±2 in that flat list. On the D-16 90°-rotated title block the range kM30+087 / - / km32+000 is one extracted line (block 125 line 0 word_no 0/1/2) but the sort interleaves other title lines so the dash sits at index 108 vs endpoints 104/111 — never adjacent — and kM30+087 is the first kept Station. (B) parse_station _BARE_INT accepts any integer, so leftover '1'/'13'/'2025' would still become the proposal if (A) were fixed alone. The 07-06 test only covers a horizontal range in an otherwise empty region."
  artifacts:
    - path: src/kcs_core/pdfimg.py
      issue: "propose_station discards block/line/word_no (line 276); _range_endpoints rule B is positional in the flat (y0,x0) sort (lines 309-327)"
    - path: src/kcs_core/station.py
      issue: "_BARE_INT makes any bare integer a station candidate, so title-block numerals remain proposals after the range is dropped"
    - path: tests/test_pdf_ingest.py
      issue: "test_station_proposal_skips_title_block_range is horizontal-only with no leftover numerals"
  missing:
    - "Evaluate dash adjacency within pymupdf (block, line) grouping, not flat (y0,x0) sort position"
    - "Do not accept bare-int numerals as word-proposed section identity (Km-prefixed/compact grammars only, or equivalent)"
    - "Add a rotated-text fixture and a numeral-contamination fixture"
  debug_session: .planning/debug/title-block-range-proposed-as-station.md

## Evidence (2026-09-07 auto-run)

AUTO-DRIVEN DISCLOSURE: every approval (--approve-calibration, --approve-geometry --lobes) was executed by the agent with reviewer id "jc578271" under the user's "auto test all checkpoints" instruction. This is NOT a human UAT sign-off. 07-USER-SETUP.md stays Incomplete.

Work copy + plot reused from the 2026-09-06 cycle (source DWG was not re-saved): `runs/run-d16-uat/work/BVHC_work.dwg` and `plot-30620.pdf` (693,072 bytes, 1 page 612×792 pt). Fresh PNG twin rendered with pymupdf 2× into `runs/20260907-095206-d16-uat-20260907/work/plot-30620.png` (347,340 bytes, 1224×1584).

| Step | Result |
|------|--------|
| pages | 1 page, word_count 1078 |
| region | `--rect 32,42.1,198.2,271.3` → `pdf/regions/p0-r1-preview.png` |
| station (no --station) | `propose_station` → original=`kM30+087` canonical 30087 (FAIL vs G-07-1) |
| calibrate | `--section 30660 --station Km30+660` → `pdf/calibration/pdf-p0-30660.json` (G-07-4 PASS); s_h/s_v same Decimal strings as 2026-09-06 |
| approve-calibration | reviewer jc578271, gate pdf_calibration |
| paths | 1998 candidates; previous d1779/d1884/d1893 ids still present |
| geometry | overlay `pdf/overlays/pdf-p0-30660-overlay.png`; units_confirmed False until approve; lobe_candidates centroid-hash ids (G-07-2 PASS) |
| approve-geometry | `--lobes lob-30660-396a4a11`; units_confirmed True |
| areas | existing-design approved total 28.02107690792315; two unconfirmed-lobe exceptions; as-built/k95/k98 unavailable (not picked) |
| source DWG sha256 | identical before and after |
| kcs check | active |

Honest kinds comparison vs DWG path `runs/run-kcs-k95-km30620-km30800/` sec-30660: template/DWG k95 area 608.26 m²; PDF existing-design 28.021 m². Same scale/coverage limit as 2026-09-06 Gap 3 (not re-opened as a code gap): unreviewed auto-calibration must not enter paid quantities.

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
(G-07-7).

---
*Phase: 07-confirmed-pdf-image-ingest*
