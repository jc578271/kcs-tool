# Phase 7: User Setup Required

**Generated:** 2026-09-06
**Phase:** 07-confirmed-pdf-image-ingest
**Status:** Incomplete

One human UAT exercise remains for ING-05/D-16. No environment variables or
accounts are needed; unit tests do not require AutoCAD.

## Manual Steps (D-16 paired exercise, end-of-phase UAT)

- [ ] **Copy the sample DWG to a work path and open the copy only**
  - Source: `templates/13 Nghiem thu dot 13/BVHC dao dap dot 13.dwg` (never save in place)
  - Open via AutoCAD MCP `drawing.open` on the copy
- [ ] **Plot/export 1-2 confirmed cross-section pages** to a new PDF under a
  KCS run directory (e.g. `runs/<run>/work/`)
- [ ] **Render a PNG raster twin** from that PDF with pymupdf (new file)
- [ ] **Run the confirmed PDF flow on the plot:**
  `kcs pdf pages` → region → station → calibration with real anchors on the
  plot → path picks or raster drafts → geometry approve with an explicit
  reviewer name
- [ ] **Compare kinds** (existing-design and other available kinds) against the
  already-confirmed DWG geometry for the same stations; record honest coverage
  limits (this is not proof for arbitrary scans)
- [ ] **Confirm the templates/ source DWG sha256 is unchanged**
  - `python -c "import hashlib,sys;print(hashlib.sha256(open(r'templates/13 Nghiem thu dot 13/BVHC dao dap dot 13.dwg','rb').read()).hexdigest())"`
  - Compare against the recorded `run.json` source sha256 of the original DWG run

## Verification

Expected results:
- The plotted PDF flows through the same `kcs pdf` steps and produces the same
  area kinds as the DWG path for the compared stations.
- The source DWG hash is identical before and after the exercise.
- No section chainage, anchor distance or expected square metre was invented —
  these are marked during UAT.

---

**Once complete:** Mark status as "Complete" at top of file.