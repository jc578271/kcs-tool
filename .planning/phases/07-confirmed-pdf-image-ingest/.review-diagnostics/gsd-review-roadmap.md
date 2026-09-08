### Phase 7: Confirmed PDF/Image Ingest

**Goal**: User can ingest PDF or image cross-sections only after confirming scale, tim, elevation, and picked lines
**Mode:** mvp
**Depends on**: Phase 6
**Requirements**: ING-05
**Success Criteria** (what must be TRUE):

  1. User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines
  2. User sees a PDF/image section stay uncomputed when scale, tim, elevation, or line picks are unconfirmed or low-confidence
  3. User can obtain the same area and volume kinds from a confirmed PDF/image section as from the DWG path; this path is not required for the first DWG golden match

**Plans:** 5/5 plans executed (4 executed; 1 gap closure)

Plans:
**Wave 1**

- [x] 07-01-PLAN.md — Wave 0 tests and pymupdf runtime pin

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 07-02-PLAN.md — Tracer: confirmed vector PDF through areas and AEA

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 07-03-PLAN.md — Raster drafts, edits, fragments, primary station, external measure

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 07-04-PLAN.md — Audit projection and D-16 paired UAT

**Wave 5** *(gap closure; blocked on Wave 4)*

- [x] 07-05-PLAN.md — Raster-draft geometry confirm and same-page path-id namespace

