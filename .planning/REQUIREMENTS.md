# Requirements: KCS Tool

**Defined:** 2026-08-27
**Core Value:** Tạo ra số liệu diện tích và khối lượng K95/K98 có thể kiểm chứng, khớp hồ sơ mẫu đã duyệt sau cùng quy tắc làm tròn.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Ingest

- [x] **ING-01**: User can run a job without modifying source DWG, XLSM, PDF, XLSX, or CSV; all writes go to a new run output folder and source hashes are recorded
- [x] **ING-02**: User can enter mixed station strings (`Km30+087`, `Km30087`, `30763.93`, comma or dot decimals) and see the original display string preserved in outputs
- [x] **ING-03**: User can ingest 2D cross-sections from a DWG via AutoCAD MCP into a working DXF copy without QSAVE of the source drawing
- [x] **ING-04**: User can ingest tabulated stations and areas from Excel/CSV as corroborating quantity data
- [ ] **ING-05**: User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines; this path may trail the first DWG golden match
- [x] **ING-06**: User can keep Vietnamese labels and diacritics through ingest and dossier export

### Mapping and review

- [x] **MAP-01**: User can store a per-project mapping profile for existing/design/as-built/K-layer CAD layers, colors, and linetypes
- [x] **MAP-02**: User must confirm existing, design, as-built, and K-boundary lines on every cross-section before that section is computed
- [x] **MAP-03**: User can review proposed CAD gap/topology repairs and apply them only after per-location approval
- [x] **MAP-04**: User sees the run pause, not complete, when a required checkpoint is unanswered; CLI and MCP refuse CAD/Excel writes without the same approval tokens

### Geometry and quantities

- [x] **GEO-01**: User can obtain per-station areas for existing–design, existing–as-built, design–as-built, and each K layer
- [x] **GEO-02**: User does not see unclosed or self-intersecting polygons included in approved totals; those stations stay on a named exception list
- [x] **QTY-01**: User can request an arbitrary chainage range, including unequal station spacing and extra cọc, and receive interval lengths from actual station differences
- [x] **QTY-02**: User can obtain volumes using average-end-area `V = L × (A₁ + A₂) / 2` matching the approved sample method
- [x] **QTY-03**: User can obtain printed totals that match golden workbook cells after the documented rounding policy; intermediate values keep full precision
- [x] **QTY-04**: User can obtain this-period remaining quantities versus BVTC and prior lots for nền only, without mixing shoulder (lề) into nền K95

### Layer cut

- [x] **LAY-01**: User can generate K95/K98 lift boundaries from sample-derived, configurable thickness and lateral extent — not from the K-label string or invented TCVN folklore
- [x] **LAY-02**: User can preview hatch and labels, then write a new annotated DWG copy only after approval; the source DWG stays unchanged

### Dossier and audit

- [x] **DOC-01**: User can clone the matching K95 or K98 `.xlsm` template for a chainage range, fill mapped cells, and keep VBA, formulas, named ranges, and print areas
- [x] **DOC-02**: User can export a PDF of the KCS print set with print areas honored
- [x] **DOC-03**: User can export a working quantity workbook (xlsx) at per-station grain for checking before opening the XLSM
- [x] **AUD-01**: User can inspect an audit JSON that records source hashes, mapping version, chosen entity ids, polygons, areas, lengths, AEA formula, rounding stage, and approval decisions
- [x] **AUD-02**: User can fail a run when golden K95 `Km30+620–Km30+800` or K98 `Km30+087–Km30+220` differs after documented rounding, with station/lift/cell coordinates
- [x] **RUN-01**: User can drive the same calculation core from Antigravity, CLI, and MCP so chat, tests, and CAD produce the same numbers

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap until promoted.

### After DWG path is trusted (v1.x)

- **C3D-01**: User can ingest Civil 3D alignment, sample line, and surface/section objects as an alternative geometry source
- **PDF-01**: User can rely on a hardened PDF/image path (same CP-02 confirms) without blocking DWG golden tests
- **BAT-01**: User can batch all sample-package K95 and K98 ranges in one đợt after a single range matches golden

### After KCS numbers are trusted (v1.x)

- **PAY-01**: User can fill THKL / IPC payment workbooks from accepted KCS quantities
- **IDX-01**: User can fill Muc luc / NKTC dates from existing lists only, without inventing a calendar

### Later categories (v2+)

- **CAT-01**: User can process đắp lề K95, K95 thay đất, đào nền, and đào khuôn with their own templates
- **LAB-01**: User can import real compaction/lab results into KT sheets
- **HAUL-01**: User can produce mass-haul or cost outputs

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Silent OCR/vision to paid quantities | Digit/scale errors become payment errors; CP-02 is mandatory |
| Overwrite source DWG/XLSM/PDF | Approved records are legal artifacts |
| Auto-close CAD gaps without approval | Invented geometry would become m³ |
| Prismoidal / TIN volume as default | Golden KL/dtich use AEA; changing method breaks signed appendices |
| Excel “Precision as displayed” | Permanent workbook-wide data loss |
| One XLSM for entire Km30–32 package | Sample splits by range and category |
| Mix lề into nền K95 | Quantity sheet and folders already split them |
| Generic KCS form designer | v1 clones existing K95/K98 workbooks |
| Treat `RANDBETWEEN` / leftover `TĐ` sheets as survey truth | Template junk, not field data |
| Web app, accounts, realtime collab | v1 is one Windows workstation beside AutoCAD/Excel |
| openpyxl `save()` of KCS `.xlsm` | Drops VBA/ActiveX/print settings |
| Nested MCP / two calculation kernels | Same number must come from CLI, MCP, and Antigravity |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| ING-01 | Phase 1 | Complete |
| ING-02 | Phase 1 | Complete |
| ING-03 | Phase 3 | Complete |
| ING-04 | Phase 2 | Complete |
| ING-05 | Phase 7 | Gaps Found |
| ING-06 | Phase 1 | Complete |
| MAP-01 | Phase 3 | Complete |
| MAP-02 | Phase 3 | Complete |
| MAP-03 | Phase 3 | Complete |
| MAP-04 | Phase 3 | Complete |
| GEO-01 | Phase 3 | Complete |
| GEO-02 | Phase 3 | Complete |
| QTY-01 | Phase 2 | Complete |
| QTY-02 | Phase 2 | Complete |
| QTY-03 | Phase 2 | Complete |
| QTY-04 | Phase 4 | Complete |
| LAY-01 | Phase 4 | Complete |
| LAY-02 | Phase 4 | Complete |
| DOC-01 | Phase 5 | Complete |
| DOC-02 | Phase 5 | Complete |
| DOC-03 | Phase 5 | Complete |
| AUD-01 | Phase 6 | Complete |
| AUD-02 | Phase 6 | Complete |
| RUN-01 | Phase 6 | Complete |

**Coverage:**

- v1 requirements: 24 total
- Mapped to phases: 24
- Unmapped: 0

---
*Requirements defined: 2026-08-27*
*Last updated: 2026-08-27 after roadmap mapping*
