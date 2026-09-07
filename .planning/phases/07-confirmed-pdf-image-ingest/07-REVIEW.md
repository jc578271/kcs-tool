---
phase: 07-confirmed-pdf-image-ingest
reviewed: 2026-09-07T02:30:10Z
depth: standard
files_reviewed: 16
files_reviewed_list:
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/area.py
  - src/kcs_core/audit.py
  - src/kcs_core/ops.py
  - src/kcs_core/pdfimg.py
  - src/kcs_core/run.py
  - src/kcs_mcp/server.py
  - tests/test_area.py
  - tests/test_audit.py
  - tests/test_kcs_mcp.py
  - tests/test_pdf_calibration.py
  - tests/test_pdf_geometry.py
  - tests/test_pdf_ingest.py
  - tests/test_pdf_volume.py
  - uv.lock
findings:
  critical: 1
  warning: 6
  info: 4
  total: 11
status: issues_found
---

# Phase 07: Code Review Report

**Reviewed:** 2026-09-07T02:30:10Z
**Depth:** standard
**Files Reviewed:** 16
**Status:** issues_found

## Summary

Final-scope re-review of ING-05 (all 8 plans). Decimal calibration, two-step tokens, `trusted=False` drafts, source-byte immutability, namespaced path ids, title-block range skip, centroid-hash lobes, and CLI/MCP envelope parity are in the right shape.

Two Critical items from the prior report are **fixed and not re-filed**: gapped fragment joins now return no polyline and fail closed in `normalize_to_engineering` / `op_pdf_join` (`test_gapped_fragments_no_billed_edge`); picked as-built / k-boundary roles now compute through `k_regions` (`test_pdf_asbuilt_and_k_kinds_compute`). The prior glob claim that `--section 20` uniquely matches `pdf-p0-30620.json` is **disproven** (`pdf-p*-20.json` only matches `pdf-p0-20.json`).

What remains: `derive_calibration` still persists and will approve `s_v="None"` for distinct V anchors that share `y`; PDF tokens still nest D-14 provenance so audit marks them legacy; PDF ingest still opens files that are not recorded run sources; G-07-4 resolve is still calibration-approve-only; compute last-wins any `approvals.json` row including `pdf_calibration`; `_compute_k_region` still strips lobe ids; D-11 edit overlays write the wrong filename.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: `derive_calibration` does not fail closed when vertical page-delta is zero

**File:** `src/kcs_core/pdfimg.py:462-487`
**Issue:** D-05 requires fail-closed on zero-distance anchors and non-positive scales. Horizontal coincident points are caught (`pts[0] == pts[1]`). Vertical scale uses only `|y2 - y1|`. Distinct V anchors that share `y` (a horizontal pair marked as the vertical bar — easy user error) produce `page_dy == 0`, skip the `s_v` assignment, add **no** error, and serialize `"s_v": "None"`.

`op_pdf_calibration_propose` then hashes and persists that block; `op_pdf_calibration_approve` will issue an official `pdf_calibration` token for it. Geometry later dies on `Decimal("None")`, so paid quantities are not invented — but the calibration gate already accepted an invalid scale. `attach_external_measure` already treats `page_dy == 0` as an error; `derive_calibration` does not. Tests only cover fully coincident V points (`test_fail_closed_coincident_anchors`), not same-`y` distinct-`x`. Unfixed from the prior review.

**Fix:** After computing scales, require both to be strictly positive Decimals before returning; treat zero page distance as an error even when the two marks are not coincident:

```python
if h and rd is not None:
    page_dist = _distance(h[0], h[1])
    if page_dist == 0:
        errors.append("horizontal page distance is zero; no scale may be invented (D-05)")
    else:
        s_h = rd / page_dist
if v and rdl is not None:
    page_dy = abs(v[1][1] - v[0][1])
    if page_dy == 0:
        errors.append("vertical page delta is zero; no scale may be invented (D-05)")
    else:
        s_v = rdl / page_dy
if s_h is None or s_v is None or s_h <= 0 or s_v <= 0:
    errors.append("s_h and s_v must be positive Decimal scales derived from marked anchors (D-05)")
if errors:
    raise PdfImgError(errors)
```

## Warnings

### WR-01: PDF approval tokens nest `official_provenance`, so audit classifies them as legacy

**File:** `src/kcs_core/pdfimg.py:1527-1542`
**Issue:** Lift and dossier tokens splat D-14 fields onto the ledger row (`**official_provenance(...)`). `_pdf_token` nests them under `official_provenance`. `classify_decisions` looks for `timestamp` / `driver` / `core_version` / `action` / `summary_text` / `canonical_payload` on the row (`src/kcs_core/audit.py:460-463`). Every PDF calibration/geometry approval therefore gets `provenance: "legacy"` plus a `missing` list, even when the reviewer and driver were recorded. Unfixed from the prior review.

**Fix:** Match the lift/dossier shape:

```python
return {
    "section": section,
    "summary_hash": summary_hash(payload),
    "approved": True,
    "gate": gate,
    "reviewer": reviewer,
    **official_provenance(
        gate, f"{gate}_approve",
        f"{gate} approval for section {section}",
        payload, reviewer, driver=driver,
    ),
}
```

`gate` / `reviewer` from the provenance block overwrite the duplicates. Add a test that a real `geometry_token(...)` row classifies as `provenance == "current"`.

### WR-02: PDF ingest ops do not require the file to be a recorded run source

**File:** `src/kcs_core/pdfimg.py:169-203` (and `mark_region` / `derive_calibration` / `propose_paths` / `normalize_to_engineering`)
**Issue:** `attach_external_measure` refuses a path not listed in `run.json` and hash-guards it first. Page list, region mark, calibration, path extract, and geometry normalize accept any filesystem path. `verify_sources` only re-hashes recorded sources, so a PDF that actually produced quantities can change without locking the run. Audit `sources[]` then does not identify the file behind the summary `source` key (often a non-resolved `str(source)`). Unfixed from the prior review.

**Fix:** Share the recorded-source check from `attach_external_measure` (normcase + `resolve()` vs `run.json` paths) as `require_recorded_source(run_dir, src)` and call it from every `op_pdf_*` that opens a document. Store `str(src.resolve())` on artifacts so identity matches `run.json`.

### WR-03: G-07-4 id resolve is not used on geometry propose / approve / draft / edit

**File:** `src/kcs_core/ops.py:1084-1108`
**Issue:** Calibrate writes `pdf/calibration/pdf-p0-30620.json` and stores the station inside it. `op_pdf_geometry_propose` loads `pdf/calibration/{section}.json` first and only then reads the station. A bare `--section 30620` without repeating `--station` therefore misses the file, treats original as missing, and returns the scan-has-no-words error even though the calibration artifact has the station. The later reload of `{sid}.json` never runs. `test_calibrate_normalizes_bare_section_id` exercises geometry with the already-derived id plus an explicit `--station`, so the hole is untested.

`resolve_calibration_path` exists for `--approve-calibration` only. `--approve-geometry`, `--edit`, and `--draft` still interpolate the raw `--section` as `summaries/{section}.json` / `pdf/drafts/{section}.json`. Drafts registered under `30620` are invisible to `normalize_to_engineering`, which looks up `_load_raster_draft(run_dir, "pdf-p0-30620")`.

`op_pdf_geometry_approve` also skips `_valid_section_name` / `require_run_artifact` and calls `write_summary(run_dir, section, approved)` (`src/kcs_core/result.py:310-316`). A `--section` containing `..` can read/write a JSON path outside the run directory. Calibrate/draft/edit guard this; approve-geometry does not (T-07-14).

**Fix:** Load the calibration proposal through `resolve_calibration_path` before reading `station`, then call `normalize_pdf_section_id`. Reuse that resolved id (or a small `resolve_pdf_section_id`) on draft / edit / geometry-approve so the same bare canonical hits the same artifacts. Call `_valid_section_name` + `require_run_artifact` before `write_summary` on the approve path.

### WR-04: `compute_section_areas` last-wins any approved row, including `pdf_calibration`

**File:** `src/kcs_core/area.py:324-336`
**Issue:** `_token` returns the last `approved` ledger row whose `section` matches, ignoring `gate`. PDF writes both `pdf_calibration` (hash of the calibration block) and `pdf_geometry` (hash of the full summary) into the same `approvals.json`. After a successful geometry approve, re-running `--approve-calibration` (same content is legal) makes the last row a calibration token. `token_valid` then compares that hash to the full summary and compute fails with "summary hash mismatch" even though a valid `pdf_geometry` row still stands. CAD confirm rows have no gate and keep working; the two-gate PDF ledger does not. Unfixed from the prior review.

**Fix:** For compute, take the last approved row that is not `gate == "pdf_calibration"` (i.e. last `pdf_geometry` or gateless CAD confirm):

```python
if token.get("section") == section_id and token.get("approved") is True:
    if token.get("gate") != "pdf_calibration":
        match = token
```

### WR-05: `_compute_k_region` overwrites centroid-hash lobe ids

**File:** `src/kcs_core/area.py:311-315`
**Issue:** G-07-2 `_build_kind_geometry` ids multi-polygon open lines as `lob-{canonical}-{digest}` and gates them on `summary["lobes"]`. `_compute_k_region` then rewrites every paid `component_id` to `region_id` / `region_id-{i}`. Preview / `--lobes` names and `areas.json` component ids diverge for any k-region that polygonizes to more than one polygon. Totals still exclude unconfirmed lobes (the check runs before the rewrite), but the audit component identity is no longer the confirmed lobe id.

This now applies to the PDF path: G-07-5 emits `k_regions` for a picked k-boundary. The current PDF k-kind test uses a single square (one polygon), so the rewrite is hidden.

**Fix:** Keep the hash id on each component; attach `region_id` as a separate field:

```python
for c in components:
    c["region_id"] = region_id
    c["provenance_text"] = region.get("provenance_text")
    c["suggested_order"] = region.get("suggested_order")
```

CAD tests that assert `component_id == region_id` for a single-polygon region need to accept `region_id` as the extra field instead.

### WR-06: D-11 edit overlay drops `section_id` and can clobber another section on the same page

**File:** `src/kcs_core/pdfimg.py:1493-1500`
**Issue:** `op_pdf_geometry_propose` renders `{section_id}-overlay.png` (D-13: reviewer sees picked points on the original image before approving). `edit_line_points` calls `render_overlay` without `section_id`, so the PNG is `page-{page}-overlay.png`. The section-named overlay from propose is left stale. Two sections on one page that both get a D-11 edit write the same `page-N-overlay.png` and clobber each other. `_pdf_geometry_edit` then reports that page-level path as the artifact, so the envelope points at the wrong file.

**Fix:** Pass `section_id=section_id` into the edit overlay call (same as propose). Delete unused `_lines_from_handles` (`src/kcs_core/area.py:57-65`) while touching the area helpers.

## Info

### IN-01: Duplicate `mcp[cli]` runtime pin

**File:** `pyproject.toml:8-10`
**Issue:** `"mcp[cli]>=1.17,<2"` appears twice in `dependencies`. Harmless (`uv.lock` has one `mcp` row) but noisy. The lockfile otherwise carries the intended `pymupdf>=1.28.2,<2` runtime pin.
**Fix:** Delete the duplicate line.

### IN-02: Overlay axes are hardcoded to A4 landscape points

**File:** `src/kcs_core/pdfimg.py:1219-1231`
**Issue:** Offset axis is `(20, ty)`–`(822, ty)` and elevation axis `(dx, 20)`–`(dx, 575)`, i.e. the tracer 842×595 page. A different page size gets axes that do not span the sheet (or run off it). Cosmetic, not a quantity bug.
**Fix:** Use `pg.rect` (`x0+20` / `x1-20` / `y0+20` / `y1-20`) instead of magic numbers.

### IN-03: `test_calibration_change_invalidates_geometry` does not re-read the summary on disk

**File:** `tests/test_pdf_geometry.py:301-303`
**Issue:** The test comments that "nothing was written over the confirmed summary; on disk it still validates", then calls `token_valid` against the in-memory `data` loaded **before** `normalize_to_engineering`. That helper calls `write_summary` for the same `pdf-p{page}-{canonical_id}`, so disk **is** overwritten. The asserts would still pass if on-disk state were clobbered. Re-proposal staling is fail-closed in production; the test does not prove the comment.
**Fix:** Re-load `summaries/{sid}.json` after the second normalize, or assert the on-disk file hash changed and tokens no longer match that file.

### IN-04: `_lines_from_handles` is dead

**File:** `src/kcs_core/area.py:57-65`
**Issue:** `_lines_from_handles` is never called. Overlay filename mismatch is WR-06; this leftover is just unused code.
**Fix:** Delete it.

---

_Reviewed: 2026-09-07T02:30:10Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
