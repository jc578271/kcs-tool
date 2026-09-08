---
phase: 07-confirmed-pdf-image-ingest
verified: 2026-09-07T04:01:39Z
status: human_needed
score: 27/27 must-haves verified
behavior_unverified: 0
overrides_applied: 0
requirement_ids:
  - ING-05
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: human_needed
  previous_score: 24/24
  gaps_closed:
    - "A 90-degree-rotated title-block range whose three words share one pymupdf (block, line) is dropped even when a (y0,x0) sort interleaves other title-block words (G-07-7 condition A)"
    - "Leftover title-block numerals 1, 13, and 2025 are not word-proposed as section identity after the range is dropped (G-07-7 condition B)"
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "D-16 paired work-copy plot of BVHC dao dap dot 13.dwg (07-USER-SETUP.md still Incomplete)"
    expected: "Engineer copies the sample DWG to a work path, plots 1-2 sections to a new PDF under the run, optionally renders a PNG twin, runs kcs pdf pages → region → station → calibration with real anchors → picks or drafts → geometry approve with an explicit human reviewer, compares available kinds to the confirmed DWG path, and confirms the templates/ source DWG sha256 is unchanged. Station proposal without --station on this title block must be original None (G-07-7); the user supplies --station."
    why_human: "D-16 forbids invented fixture measurements of the sample DWG. 07-UAT.md is still diagnosed from a pre-07-09 auto-run (reviewer jc578271, not a human sign-off; kinds vs DWG were inconclusive). This pass observed propose_station original=None on the recorded plot+rect, but that is not a human sign-off of calibration, geometry, or kinds comparison."
---

# Phase 7: Confirmed PDF/Image Ingest Verification Report

**Phase Goal:** User can ingest PDF or image cross-sections only after confirming scale, tim, elevation, and picked lines
**Verified:** 2026-09-07T04:01:39Z
**Status:** human_needed
**Re-verification:** Yes — after 07-09 gap closure for UAT G-07-7
**Mode:** mvp

ROADMAP.md goal is capability-form, not `As a …, I want to …, so that …` (`user-story.validate` → `valid: false`). PLAN 07-01..07-09 goals are valid user stories (`valid: true`) and are used for User Flow Coverage. Implementation is verified against ROADMAP success criteria plus PLAN must_haves. Align ROADMAP with `/gsd mvp-phase 7` if the stored goal must match the regex; that is a planning-text issue, not a code gap.

PLAN user story used for flow coverage: *As a KCS nền-đường engineer, I want to ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, so that the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.*

Prior report (2026-09-07T02:37:54Z) scored 24/24 `human_needed` with no code `gaps:`. UAT then diagnosed G-07-7: on the D-16 90-degree-rotated title block, `propose_station` still returned `original=kM30+087` because `_range_endpoints` ran on a flat `(y0,x0)` list, and leftover `1`/`13`/`2025` would have been the next `parse_station` hit. 07-09 closed both conditions. Named tests this pass: `test_station_proposal_skips_rotated_title_block_range`, `test_station_proposal_skips_title_block_numerals`, horizontal G-07-1 names, Km-label names, `test_station.py` bare-int/NamedPeg/compact, plus SC regressions (`test_unconfirmed_section_uncomputed`, `test_raster_draft_not_compute`, `test_gapped_fragments_no_billed_edge`, `test_pdf_asbuilt_and_k_kinds_compute`, `test_kinds_via_compute_section_areas`) — 15 + 6 collected node-ids passed via `.venv/Scripts/python.exe -m pytest`. Direct observation: `propose_station` on `runs/run-d16-uat/work/plot-30620.pdf` with UAT rect `(32, 42.1, 198.2, 271.3)` now returns `original=None`, `provenance=none`.

`07-REVIEW.md` (1 critical / 7 warning / 5 info, 2026-09-07T03:52:07Z) was weighed against the goal, not copied as the verdict. CR-01 (`derive_calibration` persists `s_v="None"` for distinct V anchors that share `y`) is still present. It does **not** fail a written must-have: paid quantities are not invented (`Decimal("None")` dies at normalize), pixels are still not metres, and ROADMAP SC1 is the confirmation gate. See Anti-Patterns. G-07-7 itself is reviewed as correct.

`station.py`, `ops.py`, `kcs_cli/main.py`, `kcs_mcp/server.py`, and `tests/test_golden.py` have empty `git diff 9e5f96f..HEAD` — 07-09 touched only `pdfimg.py` and `test_pdf_ingest.py`.

## User Flow Coverage

User story: As a KCS nền-đường engineer, I want to ingest a vector PDF or raster image of a cross-section only after I confirm scale, tim, elevation datum, and picked lines, so that the same Shapely/Decimal area and AEA volume kinds as the DWG path can be produced without treating unconfirmed pixels as paid m³.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Start run | PDF/PNG/JPEG/TIFF register with sha256; source bytes stay identical | `run.py` image suffixes; `test_png_source_registers_with_hash`, `test_source_bytes_unchanged_after_pages` | ✓ |
| Pages | Page list + thumbnails; no full-document `get_drawings` | `list_pages` uses words + pixmap only; `test_pages_skips_path_extraction` | ✓ |
| Region + station | User rectangle drawn back; words are a proposal; title-block range (including rotated `(block, line)` and leftover numerals) is not the station | `mark_region`; `propose_station` groups by `(block, line)` / `word_no` then `_word_identity`; `test_station_proposal_skips_title_block_range`, `test_station_proposal_skips_rotated_title_block_range`, `test_station_proposal_skips_title_block_numerals` (this pass); live D-16 plot+rect → `original=None` (this pass) | ✓ |
| Calibration | Independent Decimal H/V scales, required tim/datum; derived `pdf-p{page}-{canonical}` id | `derive_calibration`; `test_hv_scales_independent_decimal`, `test_pixels_not_metres`, `test_calibrate_normalizes_bare_section_id`. Residual: same-y V anchors persist `s_v="None"` (CR-01 warning) | ✓ |
| Confirm picks (vector PDF) | Two-step tokens; blocked/low-confidence cannot approve; existing-design through `compute_section_areas` | `op_pdf_calibration_approve` / `op_pdf_geometry_approve`; `test_unconfirmed_section_uncomputed`, `test_kinds_via_compute_section_areas` (this pass) | ✓ |
| Confirm picks (image / raster draft) | Host drafts become overlay geometry after geometry approval | `_draft_candidates` + `normalize_to_engineering`; `test_raster_draft_geometry_approve_computes` | ✓ |
| Same-page multi-section | Two regions on one page both compute after confirm | Namespaced ids; `test_same_page_regions_distinct_handles_compute` | ✓ |
| Areas / AEA | Same kinds/kernel as DWG; unconfirmed stays paused | `pdf_areas_table` + `op_pdf_volume` → `compute_aea`; `test_pdf_asbuilt_and_k_kinds_compute` (this pass: existing-asbuilt 10, design-asbuilt 10, k95 4, k98 4) | ✓ |
| Fragment join | Meeting fragments concatenate; gapped joins fail closed | `test_fragments_one_line_no_bridge`, `test_gapped_fragments_no_billed_edge` (this pass) | ✓ |
| Lobes | Stable centroid-hash candidates; `--lobes` confirms a subset; unlisted unpaid | `preview_lobe_candidates`; `test_pdf_lobe_candidates_and_lobes_flag`, `test_crossing_lobes_no_netting` | ✓ |
| Outcome | Unconfirmed pixels are not paid m³; confirmed PDF yields the same kinds as DWG | Token + `units_confirmed` + sticky `blocked` gates hold. Kind parity holds for picked as-built / k-boundary. G-07-7 no longer licenses the title-block range as chainage | ✓ |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines | ✓ VERIFIED | Vector: `test_kinds_via_compute_section_areas`. Image: `test_raster_draft_geometry_approve_computes`. Same-page: `test_same_page_regions_distinct_handles_compute`. Approve ops still refuse missing/generic reviewer and `blocked` summaries. CR-01 does not bypass this gate. |
| 2 | User sees a PDF/image section stay uncomputed when scale, tim, elevation, or line picks are unconfirmed or low-confidence | ✓ VERIFIED | `test_unconfirmed_section_uncomputed`, `test_low_confidence_uncomputed`, `test_unconfirmed_volume_refused`, `test_raster_draft_not_compute` (this pass). `units_confirmed` stays False until `geometry_token`. |
| 3 | User can obtain the same area and volume kinds from a confirmed PDF/image section as from the DWG path; this path is not required for the first DWG golden match | ✓ VERIFIED | `normalize_to_engineering` writes `not_applicable` only for empty as-built/k-boundary roles and emits `k_regions`. `test_pdf_asbuilt_and_k_kinds_compute` (this pass): existing-design 20, existing-asbuilt 10, design-asbuilt 10, k95 4, k98 4. No-pick path still unavailable. `tests/test_golden.py` unmodified in 07-09. |
| 4 | `pyproject.toml` `[project] dependencies` pins `pymupdf>=1.28.2,<2` and the installed distribution starts with 1.28 | ✓ VERIFIED | Pin present. `importlib.metadata.version('pymupdf')` = `1.28.2` (this pass). |
| 5 | Wave 0 named tests exist in `test_pdf_ingest.py`, `test_pdf_calibration.py`, `test_pdf_geometry.py`, `test_pdf_volume.py`, and `test_kcs_mcp.py` | ✓ VERIFIED | All 07-01 function names still present and unskipped. 07-06..07-09 added names; none of the Wave 0 names were deleted. |
| 6 | ING-05 edge-probe row was unclassified; acceptance is CONTEXT D-01..D-16 plus ROADMAP criteria rather than a guessed extra classifier | ✓ VERIFIED | Backstop with explicit evidence: Wave 0 names and production ops still map to D-01..D-16; no extra classifier module. D-16 remains a human exercise. |
| 7 | User can start a run whose source PDF or PNG/JPEG/TIFF stays byte-identical while thumbnails, region previews, overlays, and JSON land under the run directory | ✓ VERIFIED | `test_source_bytes_unchanged_after_pages` (this pass). Rotated/numeral tests assert `sha256_file(src) == run.json` hash after `propose_station`. |
| 8 | User sees a page list plus thumbnail PNGs and must pick pages before any `get_drawings` extraction | ✓ VERIFIED | `list_pages` still uses words + pixmap only. `propose_paths` is a later op. |
| 9 | User marks an explicit section rectangle, sees it drawn back on a preview, and confirms or corrects a `parse_station` proposal that keeps the original display string | ✓ VERIFIED | `mark_region` / `propose_station`. `test_station_proposal_from_words` still `Km30+620`. CLI `--station` still forwarded (`station=args.station` in `_cmd_pdf`). |
| 10 | User confirms independent horizontal and vertical scales from marked anchors plus tim and datum; pixels/PDF points/DPI are not metres | ✓ VERIFIED | `test_pixels_not_metres`, `test_hv_scales_independent_decimal`, `test_tim_mark_required`, `test_section_local_calibration`. Residual CR-01: distinct V anchors that share `y` persist `s_v="None"` with no `PdfImgError`. |
| 11 | User approves calibration then geometry as two tokens; a line-only edit stale-dates only geometry; a calibration edit stale-dates both; missing reviewer or the `confirm_section` hardcoded identity is refused | ✓ VERIFIED | `test_geometry_stale_after_line_edit`, `test_calibration_change_invalidates_geometry`, `test_reviewer_required_non_generic`. Propose still does not append a geometry token. |
| 12 | CLI `kcs pdf` and MCP `pdf_*` tools call the same `op_pdf_*` functions and return the five-key envelope; propose and approve stay separate tools | ✓ VERIFIED | `_cmd_pdf` routes to the ops; 11 typed `pdf_*` tools in `server.py` (`pdf_pages` through `pdf_select_primary`). `test_pdf_proposal_approve_not_combined`, `test_typed_tools_not_dispatcher` (this pass). 07-09 added no tool. `pdf_calibration_propose` still has optional `station`. |
| 13 | User can register Antigravity-proposed raster point sequences as untrusted drafts; those drafts never authorize compute until geometry approval on the overlay | ✓ VERIFIED | `test_raster_draft_not_compute` (this pass). Positive path: `test_raster_draft_geometry_approve_computes`. No tesseract/cv2/PIL import in `pdfimg.py`. |
| 14 | User can select several vector path ids as one logical line in explicit order; fragments that do not meet fail closed and are not filled with invented vertices | ✓ VERIFIED | `join_path_fragments` returns empty `points` when `gaps` is non-empty (pdfimg.py:822-825). `test_gapped_fragments_no_billed_edge` (this pass). |
| 15 | When two pages or images share a canonical station, the user picks one primary; the other remains an excluded reference and does not contribute area or volume | ✓ VERIFIED | `test_competing_station_primary`. Unchanged in 07-09. |
| 16 | Two regions on the same page each carry their own anchors, `s_h`, `s_v`, tim, and datum | ✓ VERIFIED | `test_section_local_calibration`. Compute of both regions: `test_same_page_regions_distinct_handles_compute`. |
| 17 | An unreadable dimension number may come from another hashed source with a page/cell locator, but the anchor still has to be marked on the image | ✓ VERIFIED | `test_external_value_needs_image_anchor`. |
| 18 | User can inspect `audit-DRAFT.json` (and `audit.json` when other gates pass) that includes PDF page, region, calibration anchors, H/V scales, tim/datum, effective transform, path/point ids, and raster-draft provenance | ✓ VERIFIED | `test_pdf_calibration_in_geometry_chain`. Residual: nested `official_provenance` so `classify_decisions` marks PDF tokens `provenance: "legacy"` (WR-01). |
| 19 | PDF calibration and geometry ledger rows classify as effective, superseded, rejected, or stale using gate-specific current hashes | ✓ VERIFIED | `_decision_key` still `pdf:calibration:{sid}` / `pdf:geometry:{sid}`; `test_pdf_decision_keys`. |
| 20 | A PDF/image-only run does not become accepted `audit.json` just because PDF sections computed; `verify_golden` still requires `tabular.json` and both K95/K98 fixtures | ✓ VERIFIED | `test_pdf_only_run_stays_draft`. |
| 21 | `HOST_SEQUENCE` documents AutoCAD `plot_pdf` of a work copy and forbids in-place save of the sample DWG; the D-16 paired exercise is a human UAT item | ✓ VERIFIED | `test_pdf_host_sequence_documents_work_copy`. D-16 itself is still human (`07-USER-SETUP.md` Incomplete). |
| 22 | A title-block chainage range inside the marked region is not proposed as the section station; the user must supply `--station` | ✓ VERIFIED | Horizontal: `test_station_proposal_skips_title_block_range` (hyphen-minus / en-dash / em-dash). Rotated: truth 25. Numerals: truth 26. Live recorded plot+rect: `original is None` (this pass). `op_pdf_calibration_propose` still prefers explicit `--station` then proposal original. |
| 23 | `kcs pdf --calibrate --section 30620` writes `pdf/calibration/pdf-p{page}-{canonical}.json` (not a bare-canonical filename) and the calibration token uses that derived id so `--geometry` loads the same file | ✓ VERIFIED | `test_calibrate_normalizes_bare_section_id`. Residual: `op_pdf_geometry_propose` still interpolates `{section}.json` first (WR-03). |
| 24 | The geometry proposal lists `lobe_candidates` with stable centroid-hash ids; `--lobes` confirms a subset before `geometry_token`; unlisted lobes stay unpaid; reversing handle order keeps the same ids; a single closed polygon is not a lobe | ✓ VERIFIED | `test_pdf_lobe_candidates_and_lobes_flag`, `test_crossing_lobes_no_netting`. |
| 25 | A 90-degree-rotated range whose three words share one pymupdf `(block, line)` is dropped even when a `(y0,x0)` sort interleaves other title-block words between them (G-07-7 condition A) | ✓ VERIFIED | `propose_station` groups strictly-inside words by `(w[5], w[6])`, orders each group by `word_no` (`w[7]`), runs `_range_endpoints` per group (pdfimg.py:290-297). `test_station_proposal_skips_rotated_title_block_range` (this pass) asserts fixture health (one `(block, line)`, word_no 0/1/2, dash not ±1 of both endpoints in the flat sort) and `original is None`. Live plot: range tokens `kM30+087` / `-` / `km32+000` share `(block, line)=(125, 0)` word_no 0/1/2; proposal `None`. |
| 26 | Leftover title-block numerals 1, 13, and 2025 are not word-proposed as section identity after the range is dropped (G-07-7 condition B) | ✓ VERIFIED | `_word_identity` keeps only `^Km\s*\d` (case-insensitive) or `^\d{5,6}([.,]\d+)?$` (pdfimg.py:357-362). `test_station_proposal_skips_title_block_numerals` (this pass): proposal None; `parse_station("1")` still a Station. Live plot inside-rect includes `1` / `13` / `2025` and still proposes None. |
| 27 | `parse_station` still accepts `--station 1`, NamedPeg, and compact metres; `station.py` is unmodified (D-03, ING-02) | ✓ VERIFIED | `git diff 9e5f96f..HEAD -- src/kcs_core/station.py` empty. Last `station.py` commit `224ddb47` predates 07-09. `test_bare_integer_is_metres`, `test_named_peg_requires_value`, `test_30763_93`, `test_km30087` (this pass). Keep-filter is local to `pdfimg`; `_BARE_INT` untouched. |

**Score:** 27/27 truths verified (0 present, behavior-unverified)

### CR-01 weighing (confirmation gate)

`derive_calibration` (pdfimg.py:497-520) still skips `s_v` assignment when `|y2-y1|==0` even if the two V marks are distinct in `x`, adds no error, and serializes `"s_v": "None"`. Unchanged by 07-09. Same weighing as the prior report: not a must-have FAIL (pixels are not metres; geometry later dies on `Decimal("None")`). D-05 hygiene hole. Not deferred — no later v1 phase (`PDF-01` is v2).

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `pyproject.toml` | pymupdf runtime pin | ✓ VERIFIED | `pymupdf>=1.28.2,<2`; installed 1.28.2 |
| `tests/test_pdf_ingest.py` | ING-05 ingest tests including G-07-7 | ✓ VERIFIED | 15 named defs; +`test_station_proposal_skips_rotated_title_block_range`, `test_station_proposal_skips_title_block_numerals` |
| `tests/test_pdf_calibration.py` | calibration tests | ✓ VERIFIED | 12 named tests |
| `tests/test_pdf_geometry.py` | geometry/token/lobe tests | ✓ VERIFIED | 15 named defs including raster confirm, same-page, lobes, gapped join |
| `tests/test_pdf_volume.py` | area/AEA tests | ✓ VERIFIED | 5 named tests including `test_pdf_asbuilt_and_k_kinds_compute` |
| `tests/test_kcs_mcp.py` | PDF MCP/parity names | ✓ VERIFIED | envelope / parity / propose-approve split (this pass) |
| `src/kcs_core/pdfimg.py` | PdfImgError, HOST_SEQUENCE, drafts, namespaced ids, range skip, (block, line) grouping, `_word_identity`, derived sid, lobe_candidates, conditional not_applicable, k_regions, fail-closed join | ✓ VERIFIED | Substantive and wired. gsd `verify.artifacts` on 07-09-PLAN.md: 2/2 passed |
| `src/kcs_core/run.py` | image suffixes | ✓ VERIFIED | png/jpg/jpeg/tif/tiff |
| `src/kcs_core/ops.py` | `op_pdf_*` including raster/join/primary/lobes | ✓ VERIFIED | Unmodified in 07-09; `op_pdf_calibration_propose` still calls `propose_station` (ops.py:947) |
| `src/kcs_cli/main.py` | `kcs pdf` | ✓ VERIFIED | Unmodified in 07-09; `_cmd_pdf` still passes `station=args.station` |
| `src/kcs_mcp/server.py` | typed pdf_* tools | ✓ VERIFIED | 11 tools; `pdf_calibration_propose(station=None)`; no nested MCP |
| `src/kcs_core/audit.py` | PDF projection + two gate keys | ✓ VERIFIED | Projection-only |
| `src/kcs_core/area.py` | centroid-hash `lobe_id` / `preview_lobe_candidates`; k_regions walk | ✓ VERIFIED | Unmodified in 07-09 |
| `src/kcs_core/station.py` | parse_station grammars including bare-int | ✓ VERIFIED | Unmodified in 07-09 (07-09 contract) |
| `tests/test_audit.py` | four PDF audit tests | ✓ VERIFIED | All four names present |
| `tests/test_area.py` | `test_crossing_lobes_no_netting` | ✓ VERIFIED | Present |

gsd `verify.artifacts` / `verify.key-links` on 07-09-PLAN.md: `all_passed` / `all_verified`.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `kcs_cli/main.py` | `ops.py` | `_cmd_pdf` → `op_pdf_*` | ✓ WIRED | Imports and calls the ops; `--station` into calibrate |
| `kcs_mcp/server.py` | `ops.py` | one `@mcp.tool` per op | ✓ WIRED | Approve tools set `driver="mcp"`; `pdf_calibration_propose` forwards `station` |
| `pdfimg.py` | `result.py` | `write_summary` / transform keys | ✓ WIRED | `normalize_to_engineering` writes transform + calibration_hash + `k_regions` |
| `ops.py` | `calc.py` | `pdf_areas_table` then `compute_aea` | ✓ WIRED | `op_pdf_volume` |
| `pdfimg.py` | `run.py` | `require_run_artifact` → `verify_sources` | ✓ WIRED | Overlay and calibration JSON both use `require_run_artifact` |
| `audit.py` | `pdfimg` summaries | copy calibration/transform/raster_draft | ✓ WIRED | Projection-only |
| `register_raster_draft` | `normalize_to_engineering` | `_load_raster_draft` + `_draft_candidates` | ✓ WIRED | `units_confirmed` stays False until `geometry_token` |
| `op_pdf_geometry_propose` | `render_overlay` | D-13 overlay on propose | ✓ WIRED | Non-edit path calls `render_overlay` |
| `pdfimg.py` | `ops.py` | `normalize_pdf_section_id` on calibrate and geometry | ✓ WIRED | 07-06; 07-09 did not split the id |
| `area.py` | `pdfimg.py` | `preview_lobe_candidates` from `normalize_to_engineering` | ✓ WIRED | 07-07 |
| `pdfimg.py` | `area.py` | `k_regions` + conditional `not_applicable` → `compute_section_areas` | ✓ WIRED | 07-08 |
| `join_path_fragments` | `normalize_to_engineering` / `op_pdf_join` | fail-closed on gaps | ✓ WIRED | 07-08 |
| `propose_station` | `_range_endpoints` | one `(block, line)` group at a time, `word_no` order | ✓ WIRED | 07-09; gsd key-link verified; not the flat `(y0,x0)` list |
| `propose_station` | `parse_station` | word-proposal keep-filter local to pdfimg | ✓ WIRED | 07-09; `_word_identity` after `parse_station`; `_BARE_INT` unchanged |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `derive_calibration` | `s_h`, `s_v` | marked anchors + real distance/delta (Decimal) | Yes when page delta ≠ 0; `s_v` can serialize `"None"` | ✓ FLOWING (hole on same-y V) |
| `normalize_to_engineering` | entity `x`,`y` | `s_h*(x-x_tim)`, `datum_elev+s_v*(y_datum-y)` from vector picks or draft points | Yes | ✓ FLOWING |
| `register_raster_draft` | draft `points` | host JSON → `_draft_candidates` → pick map → entities after geometry token | Yes after approve; refused before | ✓ FLOWING |
| `pdf_areas_table` | kind totals | `areas.json` from `compute_section_areas` | Yes for approved kinds after confirm | ✓ FLOWING |
| `op_pdf_volume` | AEA V | `compute_aea` on that table | Yes | ✓ FLOWING |
| `audit._geometry` | calibration/transform/raster_draft | copy from summary | Yes when keys exist | ✓ FLOWING |
| `op_pdf_geometry_propose` artifacts | overlay PNG | `render_overlay` on summary picks | Yes | ✓ FLOWING |
| `normalize_to_engineering` | as-built / k-boundary kinds | roles from picks; `not_applicable` only if empty; `k_regions` from `_k_regions_from_boundary` | Yes | ✓ FLOWING |
| `join_path_fragments` | entity polyline | concatenated fragment points only when adjacent endpoints meet; empty `points` + `gaps` otherwise | Meeting: real vertices. Gapped: no polyline | ✓ FLOWING |
| `propose_station` | `original` / `station` | pymupdf `get_text("words")` strictly inside rect → per-line range drop → Km/compact keep-filter → `parse_station` | Yes as a proposal only; None when only a range/numerals remain | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| pymupdf 1.28 runtime | `importlib.metadata.version('pymupdf')` | 1.28.2 | ✓ PASS |
| Rotated (block, line) range skipped | `test_station_proposal_skips_rotated_title_block_range` | passed | ✓ PASS |
| Leftover numerals skipped | `test_station_proposal_skips_title_block_numerals` | passed | ✓ PASS |
| Horizontal range skip regression | `test_station_proposal_skips_title_block_range` | passed (3 spellings) | ✓ PASS |
| Km label still proposed | `test_station_proposal_from_words`, `test_station_proposal_prefers_inside_label_over_range` | passed; original `Km30+620` | ✓ PASS |
| Scan with zero words | `test_scan_without_words_user_station` | passed | ✓ PASS |
| parse_station bare-int / NamedPeg / compact | `test_bare_integer_is_metres`, `test_named_peg_requires_value`, `test_30763_93`, `test_km30087` | passed | ✓ PASS |
| Source bytes after pages | `test_source_bytes_unchanged_after_pages` | passed | ✓ PASS |
| MCP envelope / typed tools | `test_pdf_proposal_approve_not_combined`, `test_typed_tools_not_dispatcher` | passed | ✓ PASS |
| Unconfirmed stays paused | `test_unconfirmed_section_uncomputed` | passed | ✓ PASS |
| Raster draft does not compute | `test_raster_draft_not_compute` | passed | ✓ PASS |
| Gapped fragment join fail-closed | `test_gapped_fragments_no_billed_edge` | passed | ✓ PASS |
| Picked as-built + k-boundary kinds | `test_pdf_asbuilt_and_k_kinds_compute` | passed | ✓ PASS |
| Unpicked as-built/K stay unavailable | `test_kinds_via_compute_section_areas` | passed | ✓ PASS |
| Live D-16 plot station proposal | `propose_station(run-d16-uat, plot-30620.pdf, page=0, rect=32,42.1,198.2,271.3)` | `original=None`, `provenance=none`; range tokens share `(125,0)`; leftover `1`/`13`/`2025` present | ✓ PASS |
| Same-y V anchors (CR-01) | not re-derived this pass; code at pdfimg.py:502-505 unchanged | residual | ⚠️ residual (not a failed must-have) |

Named pytest this pass: 15 ingest/station node-ids + 6 SC regressions, all passed, via venv python. Full suite was not re-run here; 07-09 SUMMARY claims 340 passed on HEAD. No `scripts/*/tests/probe-*.sh`.

### Probe Execution

No `scripts/*/tests/probe-*.sh` and no phase-declared probe scripts. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| ING-05 | 07-01..07-09 | Ingest vector PDF or image cross-sections only after confirming scale, tim, elevation datum, and picked lines; may trail first DWG golden match | ✓ SATISFIED | Confirmation gates hold (SC1/SC2). Kind parity holds (SC3). G-07-7 closed: rotated title-block range and leftover numerals are not the station proposal (unit tests + live plot observation). D-16 remains a human UAT item, not a code blocker. |

No orphaned requirement IDs for Phase 7. ING-05 is the only ID claimed. REQUIREMENTS.md already marks ING-05 complete. D-16 is CONTEXT, not a second requirement ID.

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts (16/16, non-blocking substring gate).

D-03 is now honored for the diagnosed live shape: words remain a proposal; a rotated title-block range sharing one pymupdf line is dropped; leftover bare-int numerals are not identity; `--station` still uses unmodified `parse_station`. D-16 remains the human paired exercise.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_pdf_ingest.py | ING-05 | 15 defs (range skip parametrized ×3) | 0 | no | value / hash / fixture-health | OK; G-07-7 tests assert pymupdf grouping **and** `original is None` |
| tests/test_pdf_calibration.py | ING-05 | 12 | 0 | no | Decimal value | OK; still does not cover same-y V anchors (CR-01) |
| tests/test_pdf_geometry.py | ING-05 | 15 defs | 0 | no | behavioral + value | OK |
| tests/test_pdf_volume.py | ING-05 | 5 | 0 | no | value (20/10/10/4/4 m²) | OK |
| tests/test_kcs_mcp.py (pdf names) | ING-05 / RUN-01 | 3 | 0 | no | envelope / parity | OK |
| tests/test_audit.py (pdf names) | ING-05 / AUD-01 | 4 | 0 | no | key presence / classify | OK |
| tests/test_area.py (`test_crossing_lobes_no_netting`) | ING-05 / GEO-02 | 1 | 0 | no | value + set equality | OK |
| tests/test_station.py (named 07-09 verify) | ING-02 / D-03 | 4 | 0 | no | value | OK; proves keep-filter did not shrink `parse_station` |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 0 on G-07-7. Rotated test includes fixture-health so a non-reproducing PDF cannot silently pass. Numeral test asserts `parse_station("1")` is still a Station (independent of propose_station). Live plot observation used the UAT-recorded rect, not a new invented measurement.

The rotated/numeral tests call production `propose_station`. Not coincidental-reliance: grouping is enforced in the function (`groups.setdefault((w[5], w[6])`), not by fixture order.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/pdfimg.py` | 497-520 | `s_v` stays None when V anchors share y | Warning | CR-01. Unchanged by 07-09. Pixels are still not metres; geometry later dies on `Decimal("None")`. |
| `src/kcs_core/pdfimg.py` | nested `official_provenance` | Warning | WR-01. Audit marks PDF tokens `provenance: legacy` |
| `src/kcs_core/ops.py` | geometry propose loads `{section}.json` before `resolve_calibration_path` | Warning | WR-03. Bare `--section 30620` without `--station` can miss `pdf-p0-30620.json` |
| `src/kcs_core/area.py` | `_token` last-wins any approved row, ignoring `gate` | Warning | WR-04 |
| `src/kcs_core/area.py` | `_compute_k_region` overwrites centroid-hash lobe ids | Warning | WR-05 |
| `src/kcs_core/pdfimg.py` | edit overlay without `section_id` | Warning | WR-06 |
| `src/kcs_core/ops.py` | geometry-approve empty `preview_lobe_candidates` falls back to stored ids (`[] or stored`) | Warning | New in 07-09 review; not a written must-have |
| `src/kcs_core/pdfimg.py` / `ops.py` | TBD/FIXME/XXX | none | No debt-marker blockers in 07-09 files |
| OCR/vision imports | tesseract/cv2/PIL | none | None in pdfimg |

No later v1 phase covers CR-01 / WR-01..WR-06 (`PDF-01` is v2; roadmap `next_phase` is null). Not deferred. None of them fail a written must-have this pass.

### Prohibitions

| Statement | Plan tier | Status | Evidence |
| --------- | --------- | ------ | -------- |
| Do not send unconfirmed OCR or vision output into paid quantities | test | held | no OCR imports in pdfimg; drafts `trusted=False`; compute requires `geometry_token` |
| Do not treat pixels, PDF points, page size, or DPI as engineering metres | test | held with residual | scales from anchors; same-y V can persist `s_v="None"` (not a pixel-as-metre default) |
| Do not auto-vectorize raster scans inside kcs_core | test | held | drafts only; `get_drawings` never on raster |
| Do not overwrite source DWG, PDF, or image bytes | test | held | hash tests; 07-09 station tests assert source sha256 unchanged |
| Do not nest AutoCAD or Excel MCP inside the KCS server | test | held | `HOST_SEQUENCE` is a tuple; server imports FastMCP + `kcs_core.ops` only; 07-09 did not touch server.py |
| Do not invent connecting geometry when joining path fragments | test | held | `join_path_fragments` returns no polyline on gaps (`test_gapped_fragments_no_billed_edge`, this pass) |

07-09 PLAN lists four of these as `status: unresolved` without `verification: test`. Enforcement is already wired from 07-02..07-08; this pass re-checked OCR imports, source hashes, MCP imports, and the gapped-join test. Not flagged as unverified.

### Human Verification Required

Harvested from 07-04 PLAN `<human-check>` (07-01 pymupdf legitimacy already has resume signal `approved` — not re-listed). 07-09 has no `<human-check>` block; SUMMARY coverage D5 (live plot `original=None`) was observed in this pass and is not re-listed as a separate human item.

### 1. D-16 paired work-copy plot

**Test:** Follow `07-USER-SETUP.md`: copy `templates/13 Nghiem thu dot 13/BVHC dao dap dot 13.dwg` to a work path; open the copy via AutoCAD MCP (never QSAVE the templates/ source); plot 1-2 confirmed cross-section pages to a new PDF under the run; optionally render a PNG twin; run `kcs pdf` pages → region → station (expect `original=None` without `--station`; supply `--station`) → calibration with real anchors on the plot → path picks or raster drafts → geometry approve with an explicit reviewer name; compare available kinds to the confirmed DWG path for those stations; confirm the templates/ source DWG sha256 is unchanged.
**Expected:** The plotted PDF flows through the same `kcs pdf` steps; station proposal is not the title-block range start `kM30+087` and not leftover `1`; kinds comparison is recorded honestly against the DWG path; source DWG hash is identical; no section chainage, anchor distance, or expected square metre was invented.
**Why human:** D-16 forbids invented fixture measurements. Recorded 07-UAT.md is still `diagnosed` from a pre-07-09 auto-run (reviewer `jc578271` — not a human sign-off; numeric agreement with the DWG path was inconclusive). This pass closed the G-07-7 station-proposal remainder in code and observed `original=None` on the recorded plot+rect; that does not replace a human sign-off of calibration, geometry, or kinds. `07-USER-SETUP.md` is still Incomplete.

### Gaps Summary

None as code gaps. G-07-7 condition A (rotated `(block, line)` range) and condition B (leftover bare-int numerals) are closed with named tests that passed this pass, and `propose_station` on the recorded D-16 plot+rect now returns `original=None`. Confirmation-gated ingest of vector PDF and raster drafts remains real; a confirmed PDF section still yields the same area kinds as the DWG path through the unchanged kernel; gapped fragment joins still fail closed. `station.py` was not modified.

D-16 remains the only outstanding human item, so overall status is `human_needed`, not `passed`. CR-01 (`s_v="None"`) stays a warning. 07-UAT.md was not re-run after 07-09; a human D-16 pass should update it.

---

_Verified: 2026-09-07T04:01:39Z_
_Verifier: Claude (gsd-verifier)_
