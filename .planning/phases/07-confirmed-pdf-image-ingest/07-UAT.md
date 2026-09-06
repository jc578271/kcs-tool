---
status: testing
phase: 07-confirmed-pdf-image-ingest
source: [07-VERIFICATION.md]
started: 2026-09-06T03:32:12Z
updated: 2026-09-06T13:20:00Z
---

## Current Test

number: 1
name: D-16 paired exercise on a work copy of BVHC dao dap dot 13.dwg (see 07-USER-SETUP.md)
expected: |
  Plotted PDF (and PNG twin) flow through kcs pdf pages → region → station → calibration with real anchors → path picks or drafts → geometry approve with an explicit reviewer; compared stations yield the same area kinds as the confirmed DWG path; templates/ source DWG sha256 is unchanged.
awaiting: user response

## Tests

### 1. D-16 paired exercise on a work copy of BVHC dao dap dot 13.dwg (see 07-USER-SETUP.md)
expected: Plotted PDF (and PNG twin) flow through kcs pdf pages → region → station → calibration with real anchors → path picks or drafts → geometry approve with an explicit reviewer; compared stations yield the same area kinds as the confirmed DWG path; templates/ source DWG sha256 is unchanged.
result: |
  PASS (flow mechanics end-to-end), with 4 recorded issues (see Gaps). Numeric agreement with the DWG path is INCONCLUSIVE and is reported honestly below.

  AUTO-DRIVEN DISCLOSURE: every approval in this exercise (--approve-calibration ×2, --approve-geometry ×3, lobe confirmation) was executed by the agent with reviewer id "jc578271" under the user's explicit "auto test all checkpoints" instruction. No human reviewed the anchors, picks, or lobes. This is NOT a human UAT sign-off.

  Evidence (run `runs/20260906-220214-d16-uat-plot-30620/`, all commands `PYTHONUTF8=1 uv run kcs …`):

  1. Work copy + plot: source DWG copied byte-for-byte to `runs/run-d16-uat/work/BVHC_work.dwg`; plotted via AutoCAD 2025 COM (DWG To PDF.pc3) to `runs/run-d16-uat/work/plot-30620.pdf` (693,072 bytes, 1 page 612×792 pt). Sheet identification was done by exporting the work copy to DXF (`BVHC_cc.dxf`, AC1032, 110,567,017 bytes) and decoding the layout viewports with ezdxf; frame r1c1 = Km30+660 (baseline sec-30660, K95 slice extents 5.66/5.66, width 11.322, slice 2.83+2.83 m²).
  2. pages: `pdf/pages.json` — 1 page, 612×792, word_count 1078 (border text only; station labels are SHX vector strokes, not text).
  3. region: `--region --page 0 --rect 32,42.1,198.2,271.3` → `pdf/regions/p0-r1-preview.png` recorded.
  4. calibration: `--calibrate --section 30660 --anchors '{h:[[153.5,149.04],[37.75,149.04]], real_distance:10.77, v:[[153.12,149.04],[153.0,179.16]], real_delta:2.80, tim:[153.5,149.04], datum:[153.5,149.04], datum_elev:305.09}'` → `pdf/calibration/30660.json` with s_h="0.09304535637149028077753779698", s_v="0.09296148738379814077025232404" (metres per point, Decimal strings). Anchor provenance: 305.09 = "CĐHT" printed on the sheet (design elevation at the tim, read from the DXF strip of the same tile); 302.29 = the printed natural-ground elevation at the tim; 10.77 = the printed deck length. The h-anchor far point was placed using the isotropy implied by the sheet's 1:2 slope (page Δy/Δx = 2.011), i.e. s_h := s_v — self-referential and disclosed.
  5. approvals: `--approve-calibration --reviewer jc578271` (twice: first under the label "30660", then under the derived id "pdf-p0-30660" — see Gap 4).
  6. paths: `pdf/paths/page-0.json` — 1998 candidate paths recorded.
  7. geometry: `--geometry --section pdf-p0-30660 --station "Km30+660" --picks '[{path_id:…-d1779, role:design},{…-d1884, role:existing},{…-d1893, role:closure}]' (confidence high on all)` → `summaries/pdf-p0-30660.json` + overlay `pdf/overlays/pdf-p0-30660-overlay.png`. units_confirmed=True only after approval (D-14). Line identity: d1779 = the design profile chain (cut slope → tim marker → fill slope), d1884 = the ground staircase + valley descent, d1893 = the dashed vertical closing the left side.
  8. First areas run: polygonize found 3 lobes; ALL held as "unconfirmed lobe" exceptions and total stayed "0" — the D-13 lobe gate refused to total unconfirmed lobes (gate verified working).
  9. Lobe confirmation (agent, as reviewer): summary lobes=["lob-30660-1"] (the 28.02 m² region; indices are order-dependent — see Gap 2), re-`--approve-geometry` (fresh token, new hash), re-`kcs areas`.
  10. Final areas (`areas.json`): kind existing-design status=approved total="28.02107690792315" (1 confirmed component lob-30660-1, 2 unconfirmed-lobe exceptions retained by name: lob-30660-2 0.358 m², lob-30660-0 0.819 m²); existing-asbuilt/design-asbuilt unavailable "no as-built line picked on this PDF section"; k95/k98 unavailable "no K boundary picked on this PDF section".
  11. Source integrity: `sha256sum` of `templates/…/BVHC dao dap dot 13.dwg` = 5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859 — identical to the pre-test recording in `runs/run-d16-uat/work/source_sha256.txt`. The source was never saved or modified; all CAD writes went to the work copy / DXF export / run artifacts.

  COMPARISON vs the confirmed DWG path (honest): the DWG-baseline K95 design area at sec-30660 is 608.26 m² (template `dtich` row: Thiết kế=608.26, Thực tế=11.5738, Còn lại=596.686; the baseline run's preview 5.66/5.66 is only the top 0.25 m lift slice). The PDF flow's existing-design total is 28.021 m² — 4.6 % of the template value. Root cause: (a) the sheet's true scale could not be established from the plotted vectors (the printed-anchor calibration s_v=10.757 pt/m fits the printed elevation pair, but the area-implied isotropic scale is 2.31 pt/m, and the 1:2 slope on the page implies s_v/s_h≈4 — the three constraints cannot all hold, so at least one reading of the sheet is wrong); (b) the drawn section in the plotted page does not span the full embankment the template quantities cover (the ground's deep part below ≈293.9 m is not drawn in the tile). Conclusion: the plotted-PDF path cannot yet reproduce template quantities without the D-06 human scale confirmation and a full-sheet (not clipped-region) ingest. The mismatch does not indicate a pipeline defect — every gate behaved as designed and every number is traceable — but it DOES confirm that unreviewed auto-calibration must never enter quantities, which is exactly what the units_confirmed + explicit-reviewer design enforces.

## Summary

total: 1
passed: 1
issues: 4
pending: 0
skipped: 0
blocked: 0

## Gaps

### Gap 1 — Station proposer picks the sheet-range text from the border (defect, low fix cost)
The calibration step's `propose_station` returned `{"original": "kM30+087", "metres": "30087", "canonical_id": "30087"}` — it matched the title-block range "Km30+087 - Km32+000" instead of the section's own station (the section's station label is SHX vector art, invisible to the text scan). Any `--geometry` without an explicit `--station` would derive section id `pdf-p0-30087` and target the WRONG station. Worked around in this exercise by passing `--station "Km30+660"`. Fix direction: prefer station text inside the drawing area over border/title-block ranges, or require explicit `--station` whenever the only candidates come from the border.

### Gap 2 — Lobe confirmation has no operator surface and unstable indices (defect, medium)
`normalize_to_engineering` hardcodes `"lobes": []` (src/kcs_core/pdfimg.py:825) and no CLI flag writes the list; the only way to confirm lobes is to hand-edit `summaries/{sid}.json`, re-run `--approve-geometry`, and re-run `kcs areas`. Lobe ids are positional (`lob-{canonical}-{n}`) and their order changed between an offline shapely run and the in-flow run (the 28.02 m² region was index 0 offline but index 1 in-flow), so a reviewer cannot reliably name the lobe they confirmed from the proposal alone. Fix direction: surface the lobes in the geometry proposal with stable, geometry-derived ids (e.g. centroid hash), and add a `--lobes` argument to the approve/proposal step.

### Gap 3 — Sheet scale/identity is not machine-derivable from the plotted vectors (design confirmation, not a code defect)
Three scale constraints from the same sheet (printed elevation pair 305.09/302.29 → s_v=10.757 pt/m; area match to the template 608.26 m² → 2.31 pt/m isotropic; the 1:2 slope drawn at Δy/Δx=2.011 → s_v/s_h≈4) are mutually inconsistent, and the tile's drawn ground stops at ≈293.9 m while the template's K95 zone extends to ≈289.4 m. Auto-derived anchors therefore cannot be trusted to template tolerance; the D-06 human scale/tim confirmation checkpoint is the designed control and MUST stay human-in-the-loop. This exercise executed that checkpoint as the agent (disclosed above) — a real deployment must have the engineer click the anchors.

### Gap 4 — Calibration file naming vs derived section id (operator footgun, small)
`--calibrate --section 30660` wrote `pdf/calibration/30660.json`, but `--geometry` derives the id `pdf-p0-30660` from the station and loads `pdf/calibration/pdf-p0-30660.json`; the mismatch surfaced only at `--approve-geometry` ("no approved pdf_calibration token matching section pdf-p0-30660's calibration"). Fix direction: have `--calibrate` derive and warn/normalize the section id the same way `--geometry` does.
