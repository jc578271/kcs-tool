---
phase: 07-confirmed-pdf-image-ingest
verified: 2026-09-06T02:18:00Z
status: gaps_found
score: 19/21 must-haves verified
behavior_unverified: 0
overrides_applied: 0
requirement_ids:
  - ING-05
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
gaps:
  - truth: "User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines"
    status: failed
    reason: "Vector PDF confirmation works for one region per page. Image/raster drafts cannot become confirmed geometry. Two confirmed regions on the same PDF page share path ids p{page}-d{index} and compute_section_areas raises AreaError on duplicate handles."
    artifacts:
      - path: src/kcs_core/pdfimg.py
        issue: "normalize_to_engineering looks up picks only in propose_paths (get_drawings) candidates. A PNG has zero drawings, so draft line_ids raise PdfImgError and never become entities."
      - path: src/kcs_core/pdfimg.py
        issue: "propose_paths assigns id f\"p{page}-d{idx}\" per clipped call. Two regions on page 0 both own p0-d0. area.compute_section_areas refuses a handle owned by two confirmed summaries."
    missing:
      - "Feed registered raster-draft points into normalize_to_engineering / op_pdf_geometry_propose as confirmable picks, still gated on geometry_token"
      - "Namespace path ids by source and region (stable across propose_paths / normalize / overlay) so same-page multi-section sheets can compute"
  - truth: "User can register Antigravity-proposed raster point sequences as untrusted drafts; those drafts never authorize compute until geometry approval on the overlay"
    status: failed
    reason: "The negative gate holds (register_raster_draft writes trusted=False and appends no token). The positive path does not: there is no way to geometry-approve those points. Probe: normalize_to_engineering(..., picks=[{path_id: L1, ...}]) on a PNG raises PdfImgError ['picked path L1 is not a candidate on page 0 (D-09)']."
    artifacts:
      - path: src/kcs_core/pdfimg.py
        issue: "register_raster_draft persists pdf/drafts/{sid}.json and copies raster_draft provenance onto an existing summary. Points never enter entities. Geometry propose cannot create a raster summary from drafts alone."
      - path: src/kcs_core/ops.py
        issue: "op_pdf_geometry_propose calls normalize_to_engineering with path_id picks only; no draft-points branch."
    missing:
      - "Geometry propose/approve must consume confirmed draft points as engineering entities (D-10), then render_overlay on those points"
human_verification:
  - test: "D-16 paired exercise on a work copy of BVHC dao dap dot 13.dwg (see 07-USER-SETUP.md)"
    expected: "Plotted PDF (and PNG twin) flow through kcs pdf pages → region → station → calibration with real anchors → path picks or drafts → geometry approve with an explicit reviewer; compared stations yield the same area kinds as the confirmed DWG path; templates/ source DWG sha256 is unchanged."
    why_human: "Requires AutoCAD on the sample DWG. Unit tests synthesize PDFs in-process and must not invent sample-DWG measurements (07-04 PLAN human-check)."
---

# Phase 7: Confirmed PDF/Image Ingest Verification Report

**Phase Goal:** User can ingest PDF or image cross-sections only after confirming scale, tim, elevation, and picked lines
**Verified:** 2026-09-06T02:18:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification
**Mode:** mvp

ROADMAP.md goal is capability-form, not `As a …, I want to …, so that …`. PLAN 07-01..07-04 goals are valid user stories and were used for User Flow Coverage. Implementation is verified against ROADMAP success criteria plus PLAN must_haves. Align ROADMAP with `/gsd mvp-phase 7` if the stored goal must match the regex; that is a planning-text issue, not the cause of the gaps below.

PLAN user story used for flow coverage: *As a KCS nền-đường engineer, I want to ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, so that the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.*

`07-REVIEW.md` (advisory, `issues_found`) named CR-01..CR-04. This report independently reproduced CR-01 (handle collision), CR-02 (`s_v="None"`), and the D-10 hole (raster drafts never become entities). Those that break a must-have are gaps; the rest are warnings.

## User Flow Coverage

User story: As a KCS nền-đường engineer, I want to ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, so that the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Start run | PDF/PNG/JPEG/TIFF register with sha256; source bytes stay identical | `run.py` `_SUPPORTED_SUFFIXES`; `test_png_source_registers_with_hash`, `test_source_bytes_unchanged_after_pages` | ✓ |
| Pages | Page list + thumbnails; no full-document `get_drawings` | `pdfimg.list_pages`; `test_pdf_pages_list_and_thumbnails`, `test_pages_skips_path_extraction` | ✓ |
| Region + station | User rectangle drawn back; words are a proposal, scans get user station | `mark_region`, `propose_station`; `test_region_preview_png_under_run`, `test_station_proposal_from_words`, `test_scan_without_words_user_station` | ✓ |
| Calibration | Independent Decimal H/V scales, required tim/datum; pixels are not metres | `derive_calibration`; `test_hv_scales_independent_decimal`, `test_pixels_not_metres`, `test_tim_mark_required` | ✓ (see CR-02 warning) |
| Confirm picks (vector PDF) | Two-step tokens; blocked/low-confidence cannot approve; then existing-design through `compute_section_areas` | `op_pdf_calibration_approve` / `op_pdf_geometry_approve`; `test_unconfirmed_section_uncomputed`, `test_kinds_via_compute_section_areas` | ✓ |
| Confirm picks (image / raster draft) | Host drafts become overlay geometry after geometry approval | `register_raster_draft` stores points; `normalize_to_engineering` rejects non-`get_drawings` ids. Probe A: PNG + draft `L1` → `PdfImgError` | ✗ |
| Same-page multi-section compute | Two regions on one page both compute after confirm | Probe C: ids `p0-d0` collide; `AreaError: source handle p0-d0 appears in multiple confirmed summaries` | ✗ |
| Areas / AEA | Same kinds/kernel as DWG; unconfirmed stays paused | `pdf_areas_table` + `ops.op_pdf_volume` → `compute_aea`; `test_bridge_compute_aea`, `test_unconfirmed_volume_refused` | ✓ vector tracer; as-built/K hardcoded N/A (warning) |
| Outcome | Unconfirmed pixels are not paid m³ | Token + `units_confirmed` + sticky `blocked` gates | ✓ for the refuse path; image confirm path missing |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines | ✗ FAILED | Vector PDF tracer confirms via two tokens then computes 20 m² existing-design (`test_kinds_via_compute_section_areas`). Image: drafts cannot enter `normalize_to_engineering` (probe A). Same-page two-region compute dies on duplicate handles (probe C). |
| 2 | User sees a PDF/image section stay uncomputed when scale, tim, elevation, or line picks are unconfirmed or low-confidence | ✓ VERIFIED | `compute_areas` pauses without totals; `compute_section_areas` raises `AreaError`. Named tests passed: `test_unconfirmed_section_uncomputed`, `test_low_confidence_uncomputed`, `test_unconfirmed_volume_refused`, `test_raster_draft_not_compute`. `op_pdf_geometry_approve` refuses `blocked` summaries. |
| 3 | User can obtain the same area and volume kinds from a confirmed PDF/image section as from the DWG path; this path is not required for the first DWG golden match | ✓ VERIFIED | Unchanged `compute_section_areas` + `compute_aea` via `pdf_areas_table`. `test_kinds_via_compute_section_areas` (existing-design 20), `test_bridge_compute_aea` (`V = L*(A1+A2)/2`, displayed `400.00`), `test_two_station_aea_interval`. Golden gate untouched. Residual: `not_applicable` always sets as-built and k-boundary even when those roles are picked (probe D) — warning, not this SC's tracer. |
| 4 | `pyproject.toml` `[project] dependencies` pins `pymupdf>=1.28.2,<2` and the installed distribution starts with 1.28 | ✓ VERIFIED | Pin present; `[dependency-groups]` gone. `importlib.metadata.version('pymupdf')` = `1.28.2`. Human already accepted the blocking-human legitimacy checkpoint. |
| 5 | Wave 0 named tests exist in `test_pdf_ingest.py`, `test_pdf_calibration.py`, `test_pdf_geometry.py`, `test_pdf_volume.py`, and `test_kcs_mcp.py` | ✓ VERIFIED | All 07-01 function names present. Named tests run in this pass are green (see spot-checks). No `pytest.skip` in those modules. |
| 6 | ING-05 edge-probe row was unclassified; acceptance is CONTEXT D-01..D-16 plus ROADMAP criteria rather than a guessed extra classifier | ✓ VERIFIED | Backstop with explicit evidence: Wave 0 names and production ops map to D-01..D-16; no extra classifier module. D-16 remains human UAT, not an invented numeric fixture. |
| 7 | User can start a run whose source PDF or PNG/JPEG/TIFF stays byte-identical while thumbnails, region previews, overlays, and JSON land under the run directory | ✓ VERIFIED | `test_source_bytes_unchanged_after_pages`, `test_overlay_keeps_original`. `_work_page` never saves the source. `require_run_artifact` uses `is_relative_to(run_dir)`. |
| 8 | User sees a page list plus thumbnail PNGs and must pick pages before any `get_drawings` extraction | ✓ VERIFIED | `list_pages` uses `get_text("words")` + pixmap only. `test_pages_skips_path_extraction` asserts pages.json has no path/candidate keys. `propose_paths` is a later op. |
| 9 | User marks an explicit section rectangle, sees it drawn back on a preview, and confirms or corrects a `parse_station` proposal that keeps the original display string | ✓ VERIFIED | `mark_region` writes preview PNG; `propose_station` preserves `original`. Tests: `test_region_preview_png_under_run`, `test_station_proposal_from_words`, `test_scan_without_words_user_station`. |
| 10 | User confirms independent horizontal and vertical scales from marked anchors plus tim and datum; pixels/PDF points/DPI are not metres | ✓ VERIFIED | `s_h`/`s_v` from Decimal anchors; `test_hv_scales_independent_decimal`, `test_transform_y_flip`, `test_pixels_not_metres`, `test_tim_mark_required`, fail-closed coincident/outside-region tests. Residual: distinct V anchors that share `y` persist `s_v="None"` (probe B / CR-02). |
| 11 | User approves calibration then geometry as two tokens; a line-only edit stale-dates only geometry; a calibration edit stale-dates both; missing reviewer or the `confirm_section` hardcoded identity is refused | ✓ VERIFIED | `test_geometry_stale_after_line_edit`, `test_calibration_change_invalidates_geometry`, `test_reviewer_required_non_generic`. Approve ops call `_official_reviewer_error`. |
| 12 | CLI `kcs pdf` and MCP `pdf_*` tools call the same `op_pdf_*` functions and return the five-key envelope; propose and approve stay separate tools | ✓ VERIFIED | `_cmd_pdf` routes to ops; 11 typed tools in `server.py` (`pdf_pages` … `pdf_select_primary`). `test_mcp_pdf_pages_envelope`, `test_pdf_proposal_approve_not_combined`. `--help` lists `--draft/--edit/--join/--primary/--external/--locator/--kind`. Imports: json/logging/sys/FastMCP/`kcs_core` only (no nested AutoCAD/Excel MCP). |
| 13 | User can register Antigravity-proposed raster point sequences as untrusted drafts; those drafts never authorize compute until geometry approval on the overlay | ✗ FAILED | Negative half: `test_raster_draft_not_compute` (trusted False, paused, no token). Positive half missing: draft points never become overlay entities; geometry propose cannot confirm them (probe A). |
| 14 | User can select several vector path ids as one logical line in explicit order; missing gaps still go through the existing repair propose/approve flow and are not filled with invented vertices | ✓ VERIFIED | `test_fragments_one_line_no_bridge`: vertex count equals the sum of parts. Residual: gapped joins still `extend` points into one polyline; Shapely will treat the gap as an edge; PDF has no working-DXF repair op (CR-04 warning). |
| 15 | When two pages or images share a canonical station, the user picks one primary; the other remains an excluded reference and does not contribute area or volume | ✓ VERIFIED | `test_competing_station_primary` (two pages, same `Km30+620`): later row `excluded True` until `select_primary_station`; totals stay 20 not 40. |
| 16 | Two regions on the same page each carry their own anchors, `s_h`, `s_v`, tim, and datum | ✓ VERIFIED | `test_section_local_calibration`: distinct `s_h` / tim / datum_elev. This test does not compute both regions (see gap 1 / CR-01). |
| 17 | An unreadable dimension number may come from another hashed source with a page/cell locator, but the anchor still has to be marked on the image | ✓ VERIFIED | `test_external_value_needs_image_anchor`. `attach_external_measure` requires recorded `run.json` source + two page-space anchors. |
| 18 | User can inspect `audit-DRAFT.json` (and `audit.json` when other gates pass) that includes PDF page, region, calibration anchors, H/V scales, tim/datum, effective transform, path/point ids, and raster-draft provenance | ✓ VERIFIED | `audit._geometry` copies named keys when present. `test_pdf_calibration_in_geometry_chain` passed. |
| 19 | PDF calibration and geometry ledger rows classify as effective, superseded, rejected, or stale using gate-specific current hashes | ✓ VERIFIED | `_decision_key` → `pdf:calibration:{sid}` / `pdf:geometry:{sid}`. `test_pdf_decision_keys`. Residual: production tokens nest `official_provenance`, so `classify_decisions` marks them `provenance: "legacy"` (WR-01). Decision effective/stale still follows the hash. |
| 20 | A PDF/image-only run does not become accepted `audit.json` just because PDF sections computed; `verify_golden` still requires `tabular.json` and both K95/K98 fixtures | ✓ VERIFIED | `test_pdf_only_run_stays_draft`. `golden_gate.py` unmodified in this phase. |
| 21 | `HOST_SEQUENCE` documents AutoCAD `plot_pdf` of a work copy and forbids in-place save of the sample DWG; the D-16 paired exercise is a human UAT item | ✓ VERIFIED | `test_pdf_host_sequence_documents_work_copy`. D-16 itself is human (07-USER-SETUP.md still Incomplete). |

**Score:** 19/21 truths verified (0 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `pyproject.toml` | pymupdf runtime pin | ✓ VERIFIED | `pymupdf>=1.28.2,<2` in `[project] dependencies`; installed 1.28.2 |
| `tests/test_pdf_ingest.py` | ING-05 ingest tests | ✓ VERIFIED | 11 named tests; not stubs |
| `tests/test_pdf_calibration.py` | calibration tests | ✓ VERIFIED | 9 named tests |
| `tests/test_pdf_geometry.py` | geometry/token tests | ✓ VERIFIED | 10 names (reviewer parametrized) |
| `tests/test_pdf_volume.py` | area/AEA tests | ✓ VERIFIED | 4 named tests |
| `tests/test_kcs_mcp.py` | PDF MCP/parity names | ✓ VERIFIED | `test_mcp_pdf_pages_envelope`, `test_parity_pdf_volume`, `test_pdf_proposal_approve_not_combined` |
| `src/kcs_core/pdfimg.py` | PdfImgError, HOST_SEQUENCE, BEZIER_STEPS, list/mark/propose/derive/normalize/overlay/tokens/drafts/join/primary/external | ✓ VERIFIED (vector); ⚠️ HOLLOW (raster drafts) | All listed exports exist. Raster draft points do not flow into entities. |
| `src/kcs_core/run.py` | image suffixes | ✓ VERIFIED | png/jpg/jpeg/tif/tiff on `_SUPPORTED_SUFFIXES` |
| `src/kcs_core/ops.py` | op_pdf_* including raster/join/primary | ✓ VERIFIED | 11 `op_pdf_*` functions; volume uses `compute_areas` + `pdf_areas_table` + `compute_aea` |
| `src/kcs_cli/main.py` | `kcs pdf` | ✓ VERIFIED | Mutually exclusive actions; `_cmd_pdf` only calls ops + `render_envelope` |
| `src/kcs_mcp/server.py` | typed pdf_* tools | ✓ VERIFIED | 11 tools; approve tools pass `driver="mcp"`; no dispatcher |
| `src/kcs_core/audit.py` | PDF projection + two gate keys | ✓ VERIFIED | `_geometry` copies 7 named keys; `_decision_key` / `_current_hashes` branch on pdf gates |
| `tests/test_audit.py` | four new PDF audit tests | ✓ VERIFIED | All four names present; three run in this pass |

gsd `verify.artifacts` on 07-01..07-04: 17/17 existence passed. Level-4 hollowness is this report, not that query.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `kcs_cli/main.py` | `ops.py` | `_cmd_pdf` → `op_pdf_*` | ✓ WIRED | Imports and calls all 11 ops |
| `kcs_mcp/server.py` | `ops.py` | one `@mcp.tool` per op | ✓ WIRED | Approve tools set `driver="mcp"` |
| `pdfimg.py` | `result.py` | `write_summary` / transform keys | ✓ WIRED | `normalize_to_engineering` writes transform + calibration_hash |
| `ops.py` | `calc.py` | `pdf_areas_table` then `compute_aea` | ✓ WIRED | `op_pdf_volume` line 1258-1259 |
| `pdfimg.py` | `run.py` | `require_run_artifact` → `verify_sources` | ✓ WIRED | Calibration JSON write is the exception (CR-03) |
| `audit.py` | `pdfimg` summaries | copy calibration/transform/raster_draft | ✓ WIRED | Projection-only |
| `register_raster_draft` | `normalize_to_engineering` | draft points as picks | ✗ NOT_WIRED | Drafts stay sidecar JSON; picks must be get_drawings ids |
| `op_pdf_geometry_propose` | `render_overlay` | D-13 overlay on propose | ✗ NOT_WIRED | Overlay runs only from `edit_line_points` |

gsd `verify.key-links` reported all pattern matches found. Pattern match is not data-flow: the two NOT_WIRED rows above are the real holes.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `derive_calibration` | `s_h`, `s_v` | marked anchors + real distance/delta (Decimal) | Yes | ✓ FLOWING |
| `normalize_to_engineering` | entity `x`,`y` | `s_h*(x-x_tim)`, `datum_elev+s_v*(y_datum-y)` from vector picks | Yes (vector) | ✓ FLOWING |
| `register_raster_draft` | draft `points` | host JSON | Stored; never mapped to entities | ⚠️ HOLLOW |
| `pdf_areas_table` | kind totals | `areas.json` from `compute_section_areas` | Yes after confirm | ✓ FLOWING |
| `op_pdf_volume` | AEA V | `compute_aea` on that table | Yes | ✓ FLOWING |
| `audit._geometry` | calibration/transform/raster_draft | copy from summary | Yes when keys exist | ✓ FLOWING |
| `op_pdf_geometry_propose` artifacts | overlay PNG | `render_overlay` | Not called on propose | ✗ DISCONNECTED |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| pymupdf 1.28 runtime | `importlib.metadata.version('pymupdf')` | 1.28.2 | ✓ PASS |
| Unconfirmed stays paused | `pytest …::test_unconfirmed_section_uncomputed` | passed | ✓ PASS |
| Low-confidence blocked | `…::test_low_confidence_uncomputed` | passed | ✓ PASS |
| Raster draft does not compute | `…::test_raster_draft_not_compute` | passed | ✓ PASS |
| Confirmed PDF existing-design 20 | `…::test_kinds_via_compute_section_areas` | passed | ✓ PASS |
| Unconfirmed volume refused | `…::test_unconfirmed_volume_refused` | passed | ✓ PASS |
| PDF-only stays draft | `…::test_pdf_only_run_stays_draft` | passed | ✓ PASS |
| Stale geometry after edit | `…::test_geometry_stale_after_line_edit` | passed | ✓ PASS |
| Competing primary | `…::test_competing_station_primary` | passed | ✓ PASS |
| MCP envelope / propose-approve split | `test_mcp_pdf_pages_envelope`, `test_pdf_proposal_approve_not_combined` | passed | ✓ PASS |
| Audit projection / keys / HOST_SEQUENCE | three `test_audit.py::test_pdf_*` | passed | ✓ PASS |
| Raster draft → normalize | in-process probe A | `PdfImgError: picked path 'L1' is not a candidate` | ✗ FAIL |
| V anchors same y | probe B | `s_v == "None"` persisted | ✗ FAIL (fail-closed hole) |
| Two regions same page compute | probe C | `AreaError: source handle p0-d0 appears in multiple confirmed summaries` | ✗ FAIL |
| As-built pick | probe D | `not_applicable['as-built']` still set while `roles['as-built']` filled | ⚠️ WARNING |

Full-suite claim of 325 passed is consistent with the named tests run here. Probes A–C are the extra checks that the green suite does not cover.

### Probe Execution

No `scripts/*/tests/probe-*.sh` and no phase-declared probe scripts. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| ING-05 | 07-01..07-04 | Ingest vector PDF or image cross-sections only after confirming scale, tim, elevation datum, and picked lines; may trail first DWG golden match | ✗ BLOCKED | Vector PDF tracer + two-step tokens + AEA bridge exist. Image confirm path unwired. Same-page multi-section compute broken. REQUIREMENTS.md already marks ING-05 complete — that is a summary write, not evidence. |

No orphaned requirement IDs for Phase 7. ING-05 is the only ID claimed.

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts (16/16, non-blocking). Substring honor is not the same as the D-10 positive path or CR-01 compute: D-10/D-07 strings exist in code and tests, but raster confirm and same-page compute still fail. Status impact: none (warning-only gate).

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_pdf_ingest.py | ING-05 | 11 | 0 | no | value / hash | OK |
| tests/test_pdf_calibration.py | ING-05 | 9 | 0 | no | Decimal value | OK; does not cover same-y V anchors |
| tests/test_pdf_geometry.py | ING-05 | 12 items | 0 | no | behavioral (pause, tokens, join) | OK; raster test is negative-only; fragments meet at endpoints |
| tests/test_pdf_volume.py | ING-05 | 4 | 0 | no | value (20 m², 400.00) | OK; as-built/K expected unavailable |
| tests/test_kcs_mcp.py (pdf names) | ING-05 / RUN-01 | 3 | 0 | no | envelope / parity | OK |
| tests/test_audit.py (pdf names) | ING-05 / AUD-01 | 4 | 0 | no | key presence / classify | OK; `test_pdf_decision_keys` uses hand-built rows, not `geometry_token()` |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 1 warning — `test_pdf_host_sequence_documents_work_copy` is a string check on a constant (as planned; D-16 is human).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/pdfimg.py` | 542 | Path id `p{page}-d{idx}` per clip | 🛑 Blocker | Two confirmed regions on one page cannot compute (probe C). CR-01. |
| `src/kcs_core/pdfimg.py` | 715-726 | Draft points never become candidates | 🛑 Blocker | Image ingest cannot confirm picked lines (probe A). D-10. |
| `src/kcs_core/pdfimg.py` | 334-357 | `s_v` stays None when V anchors share y | ⚠️ Warning | Calibration propose/approve can persist `s_v="None"` (probe B). CR-02. |
| `src/kcs_core/ops.py` | 935-950 | `{section}.json` write without `require_run_artifact` | ⚠️ Warning | `--section` with `..` can write outside the run dir. CR-03. |
| `src/kcs_core/pdfimg.py` | 637-645 | Gapped join concatenates into one polyline | ⚠️ Warning | Invented paid edge; PDF has no DXF repair path. CR-04. |
| `src/kcs_core/pdfimg.py` | 787-790 | Hardcoded `not_applicable` for as-built and k-boundary | ⚠️ Warning | Picked as-built never computes (probe D). WR-03. |
| `src/kcs_core/pdfimg.py` | 1227-1241 | Nested `official_provenance` | ⚠️ Warning | Audit marks PDF tokens `provenance: legacy`. WR-01. |
| `src/kcs_core/ops.py` | 1084-1111 | Geometry propose does not call `render_overlay` | ⚠️ Warning | D-13 overlay missing at the geometry gate (edit path does render). WR-04. |
| `src/kcs_core/pdfimg.py` | — | TBD/FIXME/XXX | none | No debt-marker blockers in phase files. |

### Human Verification Required

Harvested from 07-04 PLAN `<human-check>` and `07-USER-SETUP.md` (status Incomplete). 07-01 pymupdf legitimacy already has resume signal `approved` — not re-listed.

### 1. D-16 paired work-copy plot

**Test:** Copy `BVHC dao dap dot 13.dwg` to a work path; open the copy via AutoCAD MCP (do not QSAVE `templates/`); plot 1–2 confirmed cross-section pages to a new PDF under a KCS run; render a PNG twin with pymupdf; run `kcs pdf` pages → region → station → calibration with real anchors → path picks or drafts → geometry approve with an explicit reviewer name; compare existing-design (and other available kinds) to already-confirmed DWG geometry for those stations; confirm the templates/ source DWG sha256 is unchanged.
**Expected:** Same area kinds as the DWG path for the compared stations; source hash identical; no invented chainage/anchor/m² fixtures.
**Why human:** Needs AutoCAD and the sample DWG. Unit tests are synthetic and must not invent those measurements.

Do not treat D-16 as a substitute for gap 1: a same-page multi-section plot will hit CR-01 before UAT can compare kinds.

### Gaps Summary

The vector-PDF tracer (one region per page, existing+design+closures, two-step tokens, unchanged area/AEA kernel, CLI/MCP envelope) is real and tested. That is not the phase goal.

Two production paths the goal names are broken in code, not just untested:

1. **Image / raster drafts (D-10).** Host point sequences persist as untrusted JSON and correctly refuse compute. They cannot be confirmed. `normalize_to_engineering` only accepts `get_drawings` path ids. A scan has none. ING-05's image half is not delivered.
2. **Same-page multi-section PDF (CR-01).** Path ids reset per region clip. Two confirmed sections on page 0 both own `p0-d0`. `compute_section_areas` refuses the run. Typical plotted sheets put several stations on one page; the two-page synthetic tracer never hits this.

Related warnings (not scored as failed truths): `s_v="None"` on horizontal V-marks; `--section` path traversal; gapped fragment joins becoming LineString edges; hardcoded as-built/K `not_applicable`; nested provenance; overlay missing on geometry propose.

No later v1 phase covers these. `PDF-01` is a v2 requirement, not a Phase 8. Do not defer.

---

_Verified: 2026-09-06T02:18:00Z_
_Verifier: Claude (gsd-verifier)_
