---
gsd_state_version: 1.0
current_phase: 07
current_phase_name: Confirmed PDF/Image Ingest
status: executing
stopped_at: Completed 07-09-PLAN.md
last_updated: "2026-09-07T03:35:05.350Z"
last_activity: 2026-09-07
last_activity_desc: Phase 07 execution started
state_head: 5c982a3a5c2f78110ed05e89732e9c79ff8ecaae
progress:
  total_phases: 7
  completed_phases: 6
  total_plans: 44
  completed_plans: 44
  percent: 86
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-09-04)

**Core value:** Tạo ra số liệu diện tích và khối lượng K95/K98 có thể kiểm chứng, khớp hồ sơ mẫu đã duyệt sau cùng quy tắc làm tròn.
**Current focus:** Phase 07 — Confirmed PDF/Image Ingest

## Current Position

Phase: 07 (Confirmed PDF/Image Ingest) — EXECUTING
Plan: 2 of 9
Status: Ready to execute
Last activity: 2026-09-07 — Phase 07 execution started

Progress: [█████████░] 86%

## Performance Metrics

**Velocity:**

- Total plans completed: 30
- Average duration: —
- Total execution time: 0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 1 | 2 | - | - |
| 02 | 5 | - | - |
| 03 | 8 | - | - |
| 04 | 5 | - | - |
| 05 | 10 | - | - |

**Recent Trend:**

- Last 5 plans: —
- Trend: —

*Updated after each plan completion*
**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 01-immutable-kcs-run P01 | 15 | 2 tasks | 11 files |
| Phase 01 P02 | 25min | 3 tasks | 3 files |
| Phase 02-golden-aea-quantities P01 | 12 | 2 tasks | 9 files |
| Phase 02-golden-aea-quantities P02 | 18 | 3 tasks | 5 files |
| Phase 02-golden-aea-quantities P03 | 12 | 2 tasks | 3 files |
| Phase 02-golden-aea-quantities P04 | 18 | 3 tasks | 4 files |
| Phase 02 P05 | 2min | 3 tasks | 2 files |
| Phase 03 P06 | 35min | 2 tasks | 4 files |
| Phase 03-confirmed-dwg-geometry P07 | 13 | 2 tasks | 2 files |
| Phase 03-confirmed-dwg-geometry P08 | 8 | 3 tasks | 6 files |
| Phase 04-remaining-quantities-and-lift-cut P01 | 12 | 2 tasks | 7 files |
| Phase 04 P04-02 | 22min | 2 tasks | 6 files |
| Phase 04-remaining-quantities-and-lift-cut P03 | 25 | 2 tasks | 4 files |
| Phase 04-remaining-quantities-and-lift-cut P04 | 65 | 3 tasks | 2 files |
| Phase 04-remaining-quantities-and-lift-cut P05 | 130 | 2 tasks | 5 files |
| Phase 05-kcs-dossier-export P01 | 4 min | 2 tasks | 8 files |
| Phase 05 P10 | 6 | 3 tasks | 4 files |
| Phase 06 P06-01 | 14 | 3 tasks | 8 files |
| Phase 06 P06-02 | 4 | 2 tasks | 8 files |
| Phase 06 P06-03 | 2 min | 2 tasks | 2 files |
| Phase 06 P06-04 | 15m | 3 tasks | 9 files |
| Phase 06 P06-05 | 21 min | 2 tasks | 2 files |
| Phase 07 P01 | 19 | 3 tasks | 7 files |
| Phase 07 P02 | 12 min | 2 tasks | 7 files |
| Phase 07 P03 | 10 | 3 tasks | 5 files |
| Phase 07 P04 | 8 | 2 tasks | 2 files |
| Phase 07 P05 | 8 min | 2 tasks | 3 files |
| Phase 07 P06 | 10min | 2 tasks | 9 files |
| Phase 07 P07 | 14 min | 2 tasks | 7 files |
| Phase 07 P08 | 17 min | 2 tasks | 5 files |
| Phase 07 P09 | 8 | 2 tasks | 2 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- v1 is K95/K98 only; C3D-01, PAY-01, BAT-01, CAT-* stay out of this roadmap
- One `kcs_core` behind CLI and MCP; AutoCAD MCP is the DWG host (not ODA)
- Excel COM clone-fill for `.xlsm`; never openpyxl `save()` on KCS templates
- ING-05 (PDF/image) is v1 but sequenced last so it cannot block the first DWG golden match
- Human checkpoints are product behavior; writes require the same approval tokens on every driver
- [Phase 1]: Locked run.json schema_version 1: one manifest per run dir (option-a); sources path/size/sha256/file_type/role; stations original/metres-string/canonical_id/provenance
- [Phase 1]: start_run validates all sources+stations first; StartRunError on any problem and no run dir created (D-07, D-10)
- [Phase 1]: Station canonical_id = str(metres) so Km30+087 and Km30087 share identity 30087 (D-12)
- [Phase 1]: resolve_station dict maps exact stripped original to metres string; Ambiguous accepts only an interpretation-matching value, NamedPeg accepts explicit Decimal (never label/neighbours)
- [Phase 1]: verify_sources locks with lock{reason,path[,expected,actual]}; sha256 never re-baselined; kcs check --run exits 0 active / 2 locked
- [Phase 02]: GoldenProfile v1 locks 2 dp + ROUND_HALF_UP (Excel ROUND half-away-from-zero) as the only report-cell quantization; intervals and sums stay full precision (D-14, D-15)
- [Phase 02]: Interval length is always the canonical-metre difference; extra peg 30763.93 is a first-class station splitting 3.93/16.07, never a 20 m grid (QTY-01, D-08)
- [Phase 02]: First station in range contributes volume 0 as a station row, not an IntervalResult (QTY-02)
- [Phase 02]: SeriesMapping gains an optional sheet field; a series naming a different sheet than the mapping sheet is rejected (D-12)
- [Phase 02]: Row provenance is alias -> list of dicts {ref, formula, cached}; coalesced duplicates merge the lists (D-04, D-03)
- [Phase 02]: Blank/non-numeric area errors name both the station text and the alias so every affected station/series is reported (D-11)
- [Phase 02]: Off-coc bounds interpolate at full Decimal precision as tagged InterpolatedRow; exact-on-coc stays original; extrapolation and reversed/equal bounds refused (D-05..D-08)
- [Phase 02]: Golden fixtures store displayed authority and full-precision volumes as JSON strings; the dtich G77 cached IEEE artifact is never the expected total (D-13)
- [Phase 02]: compare_to_fixture walks intervals in order then the total, raising GoldenMismatch at the first divergent step with operands/formula/policy (D-16)
- [Phase 02]: GoldenMismatch policy names 2 dp and ROUND_HALF_UP; synthetic 1.225 -> 1.23 inferred from Excel ROUND, no golden .xx5 cell (A2, D-15)
- [Phase 03]: Applied repairs mutate working linework (repair: closure entities; trim-extend endpoint replacement) and compute resolves the last approved approvals.json row (last-wins), so re-confirm after apply restores compute_section_areas (CR-01/CR-02, D-05). — Ledger stays append-only; a stale first token can never license new geometry; token_valid requires approved True and matching summary_hash.
- [Phase 03-confirmed-dwg-geometry]: ARC_SAGITTA is a named Decimal metres constant; a single _densify_virtual helper (shared by LWPOLYLINE and POLYLINE) densifies bulged segments to ordered flattened samples via ezdxf virtual_entities(), never retaining the original bulged chord pair as a tail (ING-03, CR-04). — CR-04 showed get_points('xyb') concatenated with virtual_entities ARC samples kept the bulged chord plus a tail (self-overlap/sliver), and POLYLINE vertex bulge was coerced to Decimal 0 so arcs silently collapsed to chords. Densifying both from the same LINE/ARC walk is fewer lines and keeps the CR-04 off-chord/ordered/start-end contract in one place.
- [Phase 03]: [Phase 03-08]: reject_repair exclude records kind+section_id and compute_section_areas omits that kind from approved totals (status excluded, total None, never an approved 0); repick makes confirm_section refuse dropped handles. kcs discover loads profile.json when present (writes the default only on first discover), so a promoted version 2 survives rediscover. kcs repair --propose persists repairs.json via propose_repairs. discover writes cad_meta.json; compute_areas copies insunits/measurement/profile_version/gap_tolerance/units onto areas.json; compute_section_areas refuses unless units_confirmed is True.
- [Phase 04]: K98 1.275 is per-side AREA (8.5 x 0.15), never a depth/thickness; stored as per_side_area in the fixture
- [Phase 04]: reconcile_nen_row.json names lề as an excluded alias (le), never a nền operand
- [Phase 04]: A1-A5 locked option-a (count x thickness): k98_lift_count 2, k98_lift_thickness 0.15, k95_lift_thickness 0.25, left_extent/right_extent independent 8.5; derived K98 total depth 0.30 shown in preview; defaults overridable per D-08/D-10 (D-07)
- [Phase 04]: QTY-04 workbook roles per RESEARCH A4: D=BVTC nen, E/F=prior nen lots, G=current-lot corroboration, H=le excluded, K mixes le, P=nen-only Con lai; le aliases rejected as any nen operand (T-04-04)
- [Phase 04]: remaining.json payload is {remaining_payload_hash, rows:[...]}; the hash pins the exact rows an overrun token may approve (D-04, QTY-04)
- [Phase 04]: remaining_approvals.json is a separate overrun ledger so approvals.json confirm tokens stay valid (T-04-05)
- [Phase 04]: A le alias, an empty BVTC role, or an alias reused across roles fails closed into one ReconcileError (A4, T-04-04)
- [Phase 04]: Tong NT corroborates remaining_before_current; Còn lại corroborates remaining_after_current (D-01)
- [Phase 04]: Only a leftover shorter than k95_lift_thickness is the single partial bottom lift with thickness_actual; full K95 bands use the configured thickness (D-06, A2)
- [Phase 04]: Empty or None envelope raises LiftError because shapely Polygon([]) passes is_valid but is_empty; the prior is_valid-only gate let empty input through (LAY-01 empty)
- [Phase 04]: apply_section_override returns a new LiftProfile carrying the applied overrides; preview_canonical emits them under profile.override so any override changes summary_hash and invalidates the prior token (D-08, T-04-05)
- [Phase 04]: Preview overlay DXF is the D-14 source/reference identity (envelope + upper reference); component_id stored as appid-KCS xdata and in the hashed preview JSON (D-15)
- [Phase 04]: Range gate is the only commit license, bound to the canonical {section_id: preview_hash}; sequential --preview never cross-invalidates; commit.json is one output_path .dwg, core never writes a DWG (D-16, T-04-01)
- [Phase 05-kcs-dossier-export]: Fingerprint fixtures (template_fingerprint_k95/k98.json) extracted from the live sample XLSMs read-only (zipfile + openpyxl, never Workbook.save) so package_parts counts, sheets, print areas and capacity are real; mitigates T-05-01/T-05-02. — Wave 0 seed only: derived_formulas holds the five live D-03 refs (KL!F13, KL!E14, KL!I14, dtich!G60, dtich!G77); the full station/interval/total address list is deferred to 05-03 per RESEARCH A2 and the plan's "do not invent a guessed full list". capacity_lifts 0 for both classes (station-grain data band only); defined_names limited to lytrinh1 (intersects mapped refs), excluding the ~599-name junk dump.
- [Phase 06]: Pin mcp[cli]>=1.17,<2 (resolved 1.29.1) after human package-legitimacy approval; never 2.x — PyPI author is the Linux Foundation MCP project (github.com/modelcontextprotocol/python-sdk); 59 releases in the 1.x line; 1.27.2 already runs in autocad-mcp and excel-mcp-server venvs; read-only uv pip compile resolves 1.29.1; user approved the blocking-human checkpoint
- [Phase 06]: Wave 0 tests fix the 06-02..06-05 API contracts (collect_fixture_mismatches, verify_golden(run_dir), assert_official_writable, build_audit/write_audit/classify_decisions, op_* envelopes, typed FastMCP tools) — Nyquist seeding: named tests exist before implementation; production imports live inside test bodies so pytest collection succeeds while modules are RED
- [Phase 06]: 06-03: accepted audit gate reads the recorded run.json status (verify_sources would mutate run.json from the read-only builder) and gates areas/lift/dossier only when their artifacts exist
- [Phase 06]: 06-03: classify_decisions infers legacy ledger rows' lookup keys from the ledger vocabulary for matching only; gate/action are never written back or invented (D-14)
- [Phase 06]: 06-03: audit payload embeds effective geometry chain, AEA step traces, lift locators and workbook sheet/cell identities; quantities keys singular per domain per the Wave 0 contract
- [Phase 06]: 06-03: build_audit writes draft/accepted itself and write_audit wraps it returning the Path; ops.py unchanged
- [Phase 06]: 06-03: dossier pdf/promote rows classify stale with 'no current content hash available' until 06-04 writes D-14/D-16 provenance fields
- [Phase 06]: 06-04: token gate/action vocabulary keeps audit classifier keys effective (lift:approve:{sid}, lift:range, dossier:print_manifest); pdf/promote classify stale like legacy
- [Phase 06]: 06-04: reviewer enforcement in ops (_official_reviewer_error), core token builders keep 'human' default for direct-core compatibility
- [Phase 06]: 06-04: verify_golden fails closed with GoldenGateError on missing tabular.json (D-05)
- [Phase 07]: Human approved the blocking-human package-legitimacy checkpoint: pymupdf>=1.28.2,<2 promoted from dev group to [project] dependencies, uv.lock still 1.28.2 (T-07-SC, ING-05)
- [Phase 07]: 07-01 Wave 0 pins the 07-02/07-03 PDF/image API as named tests (normalize_to_engineering/run flow, calibration_token/geometry_token two-step gates, D-04 excluded-row primary rule); tests are RED by design until 07-02/07-03 land
- [Phase 07]: 07-02: PDF/image ops derive calibration proposals only from marked anchors (fail closed, tim/datum required); approve gates refuse empty/'human' reviewers and validate calibration-token hash before units_confirmed (D-14/D-15)
- [Phase 07]: 07-02: pdfimg blocked flag is sticky (any non-high confidence pick blocks the section); geometry proposal pre-checks derived section id before writing (D-03/D-13)
- [Phase 07]: Fragment lists ride the existing picks JSON as path_id arrays (one logical line in user order, role/confidence kept per line) - no op signature change (D-12)
- [Phase 07]: pdf_select_primary is a separate small op/tool (a sections.json operation), the plan's sanctioned alternative to overloading op_pdf_geometry_propose (D-04)
- [Phase 07]: edit payload applies change then delete (descending) then add (append-only); attach_external_measure v1 parses label/value CSV rows only (D-08/D-11)
- [Phase 07]: 07-04: audit projection is copy-only - _geometry copies the seven named summary keys verbatim when present, invents nothing for CAD sections (T-07-02, T-07-06)
- [Phase 07]: 07-04: pdf:geometry:{sid} hashes the full summary (same content geometry_token hashes) and pdf:calibration:{sid} the calibration block, so the D-14 two-token contract and the D-15 classifier agree on current content
- [Phase 07]: Raster drafts promote into the single pick-row confirm path (one candidate map keyed by host line_id); no second confirm API — assumption-delta scan returned detected:false; the existing pick row (path_id plus optional points) already carries vector ids, fragment lists and D-11 edits
- [Phase 07]: propose_paths ids namespaced {sha256[:8]}-p{page}-x..y..x..y..-d{idx}; draft entity keys {sid}:{line_id} keep two sections from sharing a handle — two regions on one PDF page previously both owned p0-d0 and compute_section_areas refused the run (CR-01, D-09)
- [Phase 07]: Lobe ids are geometry-derived: Decimal centroid quantized to 0.000001 ROUND_HALF_UP then sha256 (lob-{canonical}-{digest8}); preview_lobe_candidates and _build_kind_geometry share one polygonize path so proposal and compute never disagree on ids (G-07-2, T-07-16)
- [Phase 07]: Lobe candidates are never auto-confirmed: a no-lobes approve keeps every lobe an unconfirmed-lobe exception out of totals, and a single closed polygon is a plain component needing no --lobes (GEO-02, D-12, T-07-01)
- [Phase 07]: Range dash adjacency and split-label concat are evaluated per pymupdf (block, line) group in word_no order, not the flat (y0,x0) list (G-07-7 condition A) — A rotated range sharing one extracted line drops even when the sort interleaves other title-block words, because the flat sort destroyed dash adjacency on the live D-16 title block
- [Phase 07]: Word-proposal identity keep-filter is local to pdfimg (_word_identity): Km-prefixed or compact 5-6 digits only; parse_station bare-int untouched so --station 1/NamedPeg/compact keep working (G-07-7 condition B, ING-02) — The plan forbids modifying station.py and --station must keep accepting bare-int/NamedPeg/compact metres, so the bare-int rejection cannot live in parse_station

### Pending Todos

None yet.

### Blockers/Concerns

- ⚠️ [Phase 5, deferred] 05-REVIEW warnings: failed `--pdf` leaves staged PDF and `--approve-pdf` picks newest by mtime (WR-04); D-07 `--template` explicit path keeps donor data in unmapped regions (WR-03); non-numeric remaining fields raise raw exceptions. Documented as accepted risks in 05-SECURITY.md.

## Deferred Items

Items acknowledged and deferred at milestone close, most recent first:

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-09-07T03:34:42.609Z
Stopped at: Completed 07-09-PLAN.md
Resume file: None
