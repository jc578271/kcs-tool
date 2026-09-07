# Roadmap: KCS Tool

## Overview

v1 takes a KCS engineer from an immutable local run to verifiable K95/K98 quantities that match the approved sample after documented rounding. First the user can start a job that never mutates sources and keeps station/Vietnamese identity. Then tabulated Excel/CSV areas prove average-end-area volumes against golden cells — the core value — before any CAD write. Next the user ingests a DWG copy, confirms line roles and topology, and obtains per-station areas. Remaining nền quantities and configurable K95/K98 lift cuts write only to an approved DWG copy. The matching XLSM is cloned and filled, then printed to PDF. Audit JSON, golden fail-closed, and one calculation core behind Antigravity/CLI/MCP close the DWG path. PDF/image ingest comes last so it cannot block the first DWG golden match.

## Phases

**Phase Numbering:**

- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Immutable KCS Run** - Start a job that never mutates sources and preserves station and Vietnamese identity (completed 2026-08-28)
- [x] **Phase 2: Golden AEA Quantities** - Tabulated areas in, AEA volumes out, matching golden cells after rounding (completed 2026-08-30)
- [x] **Phase 3: Confirmed DWG Geometry** - DWG copy ingest, mapping, line/topology confirmation, honest per-station areas (completed 2026-09-01)
- [x] **Phase 4: Remaining Quantities and Lift Cut** - This-period nền remaining plus approved K95/K98 lift-cut DWG copy (completed 2026-09-02)
- [x] **Phase 5: KCS Dossier Export** - Cloned XLSM, print-set PDF, and per-station quantity workbook (completed 2026-09-04)
- [ ] **Phase 6: Audit Pack and One Core** - Reconstructable audit, golden fail-closed, same numbers from CLI/MCP/Antigravity
- [ ] **Phase 7: Confirmed PDF/Image Ingest** - PDF/image sections only after scale, tim, elevation, and line confirmation

## Phase Details

### Phase 1: Immutable KCS Run

**Goal**: User can start a KCS run that never writes sources and preserves station strings plus Vietnamese labels
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: ING-01, ING-02, ING-06
**Success Criteria** (what must be TRUE):

  1. User can start a job whose source DWG, XLSM, PDF, XLSX, and CSV stay byte-identical; all writes land in a new run output folder with source hashes recorded
  2. User can enter mixed station strings (`Km30+087`, `Km30087`, `30763.93`, comma or dot decimals) and see the original display string preserved in outputs
  3. User can keep Vietnamese labels and diacritics through ingest so later dossier export still shows the original hạng mục names

**Plans:** 2/2 plans complete

Plans:
**Wave 1**

- [x] 01-01-PLAN.md — Walking skeleton: kcs start writes run.json without mutating sources

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01-02-PLAN.md — Station resolve, hash-guard lock, source-list validation, Vietnamese identity

### Phase 2: Golden AEA Quantities

**Goal**: User can obtain AEA volumes for an arbitrary chainage range from tabulated areas that match golden cells after documented rounding
**Mode:** mvp
**Depends on**: Phase 1
**Requirements**: ING-04, QTY-01, QTY-02, QTY-03
**Success Criteria** (what must be TRUE):

  1. User can ingest tabulated stations and areas from Excel/CSV as corroborating quantity data without modifying those files
  2. User can request an arbitrary chainage range, including unequal station spacing and extra cọc, and receive interval lengths from actual station differences
  3. User can obtain volumes using average-end-area `V = L × (A₁ + A₂) / 2` matching the approved sample method
  4. User can obtain printed totals that match golden workbook cells after the documented rounding policy; intermediate values keep full precision

**Plans:** 5/5 plans complete

Plans:
**Wave 1**

- [x] 02-01-PLAN.md — Tracer: CSV ingest to AEA displayed total 73484.24

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 02-02-PLAN.md — XLSX cached ingest, mapping, duplicates, hash-guard
- [x] 02-03-PLAN.md — Off-coc interpolation and range fail-closed
- [x] 02-04-PLAN.md — Golden K95/K98 fixtures and mismatch report

**Wave 3** *(gap closure; blocked on Wave 2)*

- [x] 02-05-PLAN.md — D-04 ingest fail-closed: ragged CSV, partial XLSX, metres coalesce

### Phase 3: Confirmed DWG Geometry

**Goal**: User can ingest a DWG copy, confirm line roles and topology, and obtain per-station K95/K98 areas with invalid geometry excluded
**Mode:** mvp
**Depends on**: Phase 2
**Requirements**: ING-03, MAP-01, MAP-02, MAP-03, MAP-04, GEO-01, GEO-02
**Success Criteria** (what must be TRUE):

  1. User can ingest 2D cross-sections from a DWG via AutoCAD MCP into a working DXF copy without QSAVE of the source drawing
  2. User can store a per-project mapping profile and must confirm existing, design, as-built, and K-boundary lines on every cross-section before that section is computed
  3. User can review proposed CAD gap/topology repairs and apply them only after per-location approval
  4. User can obtain per-station areas for existing–design, existing–as-built, design–as-built, and each K layer; unclosed or self-intersecting polygons stay on a named exception list and are not included in approved totals
  5. User sees the run pause, not complete, when a required checkpoint is unanswered; CLI refuses CAD/Excel writes without the same approval tokens

**Plans:** 8/8 plans complete

Plans:
**Wave 1**

- [x] 03-01-PLAN.md — Tracer: working DXF ingest, one-summary confirm, existing-design area 20; sample census excerpt

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 03-02-PLAN.md — Mapping profile persist, propose-not-approve, override vs promote, gap_tolerance
- [x] 03-03-PLAN.md — Region-bounded discovery, low-confidence labels, entity-in-two-regions confirm/compute gate

**Wave 3** *(blocked on Wave 2)*

- [x] 03-04-PLAN.md — Repair proposals (bridge/trim/closure), accept or reject without invented fallback

**Wave 4** *(blocked on Wave 3)*

- [x] 03-05-PLAN.md — Remaining area kinds, lobes, exceptions, paused-run write refusal

**Wave 5** *(gap closure; blocked on Wave 4)*

- [x] 03-06-PLAN.md — Last-token compute and apply_repair mutates working linework
- [x] 03-07-PLAN.md — LWPOLYLINE/POLYLINE bulge densify off-chord

**Wave 6** *(gap closure; blocked on Wave 5 03-06)*

- [x] 03-08-PLAN.md — Profile persist, exclude/repick, CLI --propose, areas.json units

### Phase 4: Remaining Quantities and Lift Cut

**Goal**: User can obtain this-period remaining nền quantities and write an approved K95/K98 lift-cut DWG copy without changing the source drawing
**Mode:** mvp
**Depends on**: Phase 3
**Requirements**: QTY-04, LAY-01, LAY-02
**Success Criteria** (what must be TRUE):

  1. User can obtain this-period remaining quantities versus BVTC and prior lots for nền only, without mixing shoulder (lề) into nền K95
  2. User can generate K95/K98 lift boundaries from sample-derived, configurable thickness and lateral extent — not from the K-label string
  3. User can preview hatch and labels, then write a new annotated DWG copy only after approval; the source DWG stays unchanged

**Plans:** 5/5 plans complete

Plans:
**Wave 1**

- [x] 04-01-PLAN.md — Wave 0 QTY-04/LAY tests and Tong hop / nền fixtures

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 04-02-PLAN.md — A1-A5 lock, nền remaining plus K98 lift tracer, CLI preview

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 04-03-PLAN.md — QTY-04 mismatch, overrun, k_region current-lot, AEA
- [x] 04-04-PLAN.md — K95 cut, partial lift, clip/components, override hash

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 04-05-PLAN.md — Preview overlay, range gate, one commit.json

### Phase 5: KCS Dossier Export

**Goal**: User can receive a cloned K95/K98 XLSM, print-set PDF, and per-station quantity workbook for a chainage range
**Mode:** mvp
**Depends on**: Phase 4
**Requirements**: DOC-01, DOC-02, DOC-03
**Success Criteria** (what must be TRUE):

  1. User can clone the matching K95 or K98 `.xlsm` template for a chainage range, fill mapped cells, and keep VBA, formulas, named ranges, and print areas
  2. User can export a PDF of the KCS print set with print areas honored
  3. User can export a working quantity workbook (xlsx) at per-station grain for checking before opening the XLSM

**Plans:** 10/10 plans complete

Plans:
**Wave 1**

- [x] 05-01-PLAN.md — Wave 0 tests, fingerprint fixtures, pywin32

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 05-02-PLAN.md — Tracer: checking XLSX from Phase 4 JSON

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 05-03-PLAN.md — Template selection, fingerprint, cell-diff

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 05-04-PLAN.md — XLSM clone-fill, staging, write gate

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 05-05-PLAN.md — Print manifest, PDF print-set, pair promotion

**Wave 6** *(gap closure; blocked on Wave 5)*

- [x] 05-06-PLAN.md — Bounds-checked fingerprint fix, lift-capacity gate decision, CLI count agreement

**Wave 7** *(gap closure; blocked on Wave 6)*

- [x] 05-07-PLAN.md — Grounded cell map and official fill semantics, live golden fill

**Wave 8** *(gap closure; blocked on Wave 7)*

- [x] 05-08-PLAN.md — Fail-closed PDF export, com_error wrap, hardened pair promotion

**Wave 9** *(gap closure; blocked on Wave 8)*

- [x] 05-09-PLAN.md — Checking vocabulary, page-count agreement, crash-safe dossier writes

**Wave 10** *(gap closure; blocked on Wave 9)*

- [x] 05-10-PLAN.md — Range-clip official fill so the XLSM station band equals --start/--end (CR-01)

### Phase 6: Audit Pack and One Core

**Goal**: User can reconstruct every m³ from audit JSON, fail closed on golden mismatch, and get the same numbers from Antigravity, CLI, and MCP
**Mode:** mvp
**Depends on**: Phase 5
**Requirements**: AUD-01, AUD-02, RUN-01
**Success Criteria** (what must be TRUE):

  1. User can inspect an audit JSON that records source hashes, mapping version, chosen entity ids, polygons, areas, lengths, AEA formula, rounding stage, and approval decisions
  2. User can fail a run when golden K95 `Km30+620–Km30+800` or K98 `Km30+087–Km30+220` differs after documented rounding, with station/lift/cell coordinates
  3. User can drive the same calculation core from Antigravity, CLI, and MCP so chat, tests, and CAD produce the same numbers
  4. User sees CLI and MCP refuse commit without the same checkpoint approval tokens

**Plans:** 5/5 plans executed

Plans:
**Wave 1**

- [x] 06-01-PLAN.md — Wave 0 tests, mcp 1.x pin, package-legitimacy checkpoint

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 06-02-PLAN.md — Tracer: verify + draft audit + official-write golden gate + two MCP tools

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 06-03-PLAN.md — Self-contained audit pack, geometry chain, approval classification
- [x] 06-04-PLAN.md — Remaining ops layer, CLI envelope, official reviewer provenance

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 06-05-PLAN.md — Remaining typed MCP tools and three-driver parity

### Phase 7: Confirmed PDF/Image Ingest

**Goal**: User can ingest PDF or image cross-sections only after confirming scale, tim, elevation, and picked lines
**Mode:** mvp
**Depends on**: Phase 6
**Requirements**: ING-05
**Success Criteria** (what must be TRUE):

  1. User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines
  2. User sees a PDF/image section stay uncomputed when scale, tim, elevation, or line picks are unconfirmed or low-confidence
  3. User can obtain the same area and volume kinds from a confirmed PDF/image section as from the DWG path; this path is not required for the first DWG golden match

**Plans:** 9/9 plans executed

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

**Wave 6** *(UAT gap closure; blocked on Wave 5)*

- [x] 07-06-PLAN.md — Station range skip and derived calibration section id (G-07-1, G-07-4)

**Wave 7** *(UAT gap closure; blocked on Wave 6)*

- [x] 07-07-PLAN.md — Stable lobe ids and --lobes operator surface (G-07-2)

**Wave 8** *(verification gap closure; blocked on Wave 7)*

- [x] 07-08-PLAN.md — Kind parity and fail-closed gapped joins (G-07-5, G-07-6)

**Wave 9** *(UAT gap closure; blocked on Wave 8)*

- [x] 07-09-PLAN.md — Rotated title-block range grouping and Km/compact word-proposal identity (G-07-7)

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Immutable KCS Run | 2/2 | Complete    | 2026-08-28 |
| 2. Golden AEA Quantities | 5/5 | Complete    | 2026-08-30 |
| 3. Confirmed DWG Geometry | 8/8 | Complete    | 2026-09-01 |
| 4. Remaining Quantities and Lift Cut | 5/5 | Complete    | 2026-09-02 |
| 5. KCS Dossier Export | 10/10 | Complete    | 2026-09-04 |
| 6. Audit Pack and One Core | 5/5 | In Progress|  |
| 7. Confirmed PDF/Image Ingest | 9/9 | In Progress|  |
