---
phase: 07-confirmed-pdf-image-ingest
reviewed: 2026-09-06T17:49:40Z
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
  critical: 3
  warning: 6
  info: 4
  total: 13
status: issues_found
---

# Phase 07: Code Review Report

**Reviewed:** 2026-09-06T17:49:40Z
**Depth:** standard
**Files Reviewed:** 16
**Status:** issues_found

## Summary

Re-review after 07-06 / 07-07 (title-block range skip, derived `pdf-p{page}-{canonical}` ids, centroid-hash lobe ids, `--lobes`). Decimal calibration math, two-step approve split, `trusted=False` drafts, source-byte immutability, namespaced path ids, `require_run_artifact` on the calibration write, and the geometry-propose overlay are in the right shape. Range skip and `--lobes` match the gap-closure tests.

Three quantity / fail-closed defects remain from the prior review and are still live: `derive_calibration` will persist and approve `s_v="None"`; gapped fragment joins still become paid polyline edges with no PDF repair path; confirmed as-built / k-boundary picks are hardcoded `not_applicable` and never enter totals. New G-07-4 holes: geometry propose does not use `resolve_calibration_path`, and the glob resolver can bind a short id onto a longer station's file.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: `derive_calibration` does not fail closed when vertical page-delta is zero

**File:** `src/kcs_core/pdfimg.py:462-487`
**Issue:** D-05 requires fail-closed on zero-distance anchors and non-positive scales. Horizontal coincident points are caught (`pts[0] == pts[1]`). Vertical scale uses only `|y2 - y1|`. Distinct V anchors that share `y` (a horizontal pair marked as the vertical bar) produce `page_dy == 0`, skip the `s_v` assignment, add **no** error, and serialize `"s_v": "None"`.

`op_pdf_calibration_propose` then hashes and persists that block; `op_pdf_calibration_approve` will approve it. Geometry later dies on `Decimal("None")`, but the calibration gate already accepted an invalid scale. Same hole if `s_h`/`s_v` remain `None` for any other reason — `str(None)` is not a Decimal scale. Unfixed from the prior review.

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

### CR-02: Gapped fragment joins become paid polyline edges; PDF has no repair path

**File:** `src/kcs_core/pdfimg.py:780-787` and `src/kcs_core/pdfimg.py:891`
**Issue:** D-12 / T-07-06: do not invent connecting geometry; gaps stay open and go through repair. `join_path_fragments` reports `gaps` but still `extend`s every fragment's points into one list. `normalize_to_engineering` accepts `path_id` as a list, joins, and stores that list as one entity polyline. Shapely `LineString` then treats adjacent endpoints as a real segment — an invented edge through the gap, which `polygonize` will bill.

`op_pdf_join` only checkpoints the gap. The promised bridge is `kcs repair propose/accept`, which requires a working DXF (`src/kcs_core/ops.py:358-360`). PDF ingest never writes one. Gaps cannot be repaired; they can only be silently closed by picking a fragment list. `test_fragments_one_line_no_bridge` only joins fragments that already meet. Unfixed from the prior review.

**Fix:** Fail closed in `normalize_to_engineering` when a joined pick has `gaps`; do not write a summary. Keep `join_path_fragments` as inspection. Do not concatenate gapped points into `entities`:

```python
cand = frags[0] if len(frags) == 1 else join_path_fragments(frags, frag_ids)
if cand.get("gaps"):
    raise PdfImgError(
        ["fragment gaps stay open; do not pick them as one line until repaired (D-12): "
         + "; ".join(cand["gaps"])]
    )
```

If PDF repair is required, add a PDF-specific repair op; do not point users at the DXF repair flow.

### CR-03: `not_applicable` is hardcoded, so confirmed as-built / k-boundary picks never compute

**File:** `src/kcs_core/pdfimg.py:945-948`
**Issue:** `normalize_to_engineering` always writes `not_applicable` for `as-built` and `k-boundary`, even when `roles["as-built"]` or `roles["k-boundary"]` is filled. The same hardcoded dict is passed into `preview_lobe_candidates`, so those kinds never emit lobe candidates either. `compute_section_areas` treats a truthy `not_applicable` entry as unavailable and never builds those kinds (D-09 allows the user to assign those roles). Picked as-built lines are silently omitted; the D-13 status table lies ("no as-built line picked"). `k_regions` is never populated, so a k-boundary pick cannot produce K95/K98 areas even after the flag is fixed. ING-05 kind parity with the DWG path fails for those roles. Unfixed from the prior review.

**Fix:** Set `not_applicable` only for roles with no picks, and either document k-boundary as out of PDF v1 or emit `k_regions` from the picked k-boundary line:

```python
na = {}
if not roles["as-built"]:
    na["as-built"] = "no as-built line picked on this PDF section"
if not roles["k-boundary"]:
    na["k-boundary"] = "no K boundary picked on this PDF section"
```

Pass that `na` into `preview_lobe_candidates` and onto the written summary.

## Warnings

### WR-01: PDF approval tokens nest `official_provenance`, so audit classifies them as legacy

**File:** `src/kcs_core/pdfimg.py:1492-1507`
**Issue:** Lift and dossier tokens splat D-14 fields onto the ledger row (`**official_provenance(...)`). `_pdf_token` nests them under `official_provenance`. `classify_decisions` looks for `timestamp` / `driver` / `core_version` / `action` / `summary_text` / `canonical_payload` on the row (`src/kcs_core/audit.py:460-463`). Every PDF calibration/geometry approval therefore gets `provenance: "legacy"` plus a `missing` list, even when the reviewer and driver were recorded. Unfixed from the prior review.

**Fix:** Match the lift/dossier shape:

```python
return {
    "section": section,
    "summary_hash": summary_hash(payload),
    "approved": True,
    "gate": gate,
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
**Issue:** `attach_external_measure` refuses a path not listed in `run.json` and hash-guards it first. Page list, region mark, calibration, path extract, and geometry normalize accept any filesystem path. `verify_sources` only re-hashes recorded sources, so a PDF that actually produced quantities can change without locking the run. Audit `sources[]` then does not identify the file behind the summary `source` key. Unfixed from the prior review.

**Fix:** Share the recorded-source check from `attach_external_measure` (normcase + `resolve()` vs `run.json` paths) as `require_recorded_source(run_dir, src)` and call it from every `op_pdf_*` that opens a document. Store `str(src.resolve())` on artifacts so identity matches `run.json`.

### WR-03: G-07-4 id resolve is not used on geometry propose / approve / draft / edit

**File:** `src/kcs_core/ops.py:1084-1108`
**Issue:** Calibrate writes `pdf/calibration/pdf-p0-30620.json` and stores the station inside it. `op_pdf_geometry_propose` loads `pdf/calibration/{section}.json` first and only then reads the station. A bare `--section 30620` without repeating `--station` therefore misses the file, treats original as missing, and returns the scan-has-no-words error even though the calibration artifact has the station. The later reload of `{sid}.json` never runs.

`resolve_calibration_path` exists for `--approve-calibration` only. `--approve-geometry`, `--edit`, and `--draft` still interpolate the raw `--section` as `summaries/{section}.json` / `pdf/drafts/{section}.json`. Drafts registered under `30620` are invisible to `normalize_to_engineering`, which looks up `_load_raster_draft(run_dir, "pdf-p0-30620")`. Tests only exercise geometry with the already-derived id plus an explicit `--station`.

**Fix:** Load the calibration proposal through `resolve_calibration_path` before reading `station`, then call `normalize_pdf_section_id`. Reuse that resolved id (or a small `resolve_pdf_section_id`) on draft / edit / geometry-approve so the same bare canonical hits the same artifacts.

### WR-04: `resolve_calibration_path` glob matches a longer station id as a suffix

**File:** `src/kcs_core/pdfimg.py:407`
**Issue:** After the exact filename miss, a bare canonical globs `pdf-p*-{section}.json`. `*` is greedy, so `--section 20` uniquely matches `pdf-p0-30620.json` (`*` = `0-306`). A unique match returns that file and `op_pdf_calibration_approve` stamps an official `pdf_calibration` token for station 30620. Glob metacharacters in `--section` (`*`, `?`, `[`) are also not rejected by `_valid_section_name`.

**Fix:** Match the derived name exactly, not as a suffix:

```python
pat = re.compile(rf"^pdf-p\d+-{re.escape(section)}\.json$")
matches = sorted(p for p in cal_dir.glob("pdf-p*.json") if pat.match(p.name))
```

### WR-05: `compute_section_areas` last-wins any approved row, including `pdf_calibration`

**File:** `src/kcs_core/area.py:324-336`
**Issue:** `_token` returns the last `approved` ledger row whose `section` matches, ignoring `gate`. PDF writes both `pdf_calibration` (hash of the calibration block) and `pdf_geometry` (hash of the full summary) into the same `approvals.json`. After a successful geometry approve, re-running `--approve-calibration` (same content is legal) makes the last row a calibration token. `token_valid` then compares that hash to the full summary and compute fails with "summary hash mismatch" even though a valid `pdf_geometry` row still stands. CAD confirm rows have no gate and keep working; the two-gate PDF ledger does not.

**Fix:** For compute, take the last approved row that is not `gate == "pdf_calibration"` (i.e. last `pdf_geometry` or gateless CAD confirm):

```python
if token.get("section") == section_id and token.get("approved") is True:
    if token.get("gate") != "pdf_calibration":
        match = token
```

### WR-06: `_compute_k_region` overwrites centroid-hash lobe ids

**File:** `src/kcs_core/area.py:304-315`
**Issue:** G-07-2 `_build_kind_geometry` now ids multi-polygon open lines as `lob-{canonical}-{digest}` and gates them on `summary["lobes"]`. `_compute_k_region` then rewrites every paid `component_id` to `region_id` / `region_id-{i}`. Preview / `--lobes` names and `areas.json` component ids diverge for any k-region that polygonizes to more than one polygon. Totals still exclude unconfirmed lobes (the check runs before the rewrite), but the audit component identity is no longer the confirmed lobe id. PDF never emits `k_regions` today (CR-03); this is the CAD path that 07-07 still changed.

**Fix:** Keep the hash id on each component; attach `region_id` as a separate field:

```python
for c in components:
    c["region_id"] = region_id
    c["provenance_text"] = region.get("provenance_text")
    c["suggested_order"] = region.get("suggested_order")
```

## Info

### IN-01: Duplicate `mcp[cli]` runtime pin

**File:** `pyproject.toml:8-10`
**Issue:** `"mcp[cli]>=1.17,<2"` appears twice in `dependencies`. Harmless (lockfile has one `mcp` row) but noisy. `uv.lock` otherwise only carries the intended `pymupdf>=1.28.2,<2` runtime pin.
**Fix:** Delete the duplicate line.

### IN-02: Overlay axes are hardcoded to A4 landscape points

**File:** `src/kcs_core/pdfimg.py:1184-1195`
**Issue:** Offset axis is `(20, ty)`–`(822, ty)` and elevation axis `(dx, 20)`–`(dx, 575)`, i.e. the tracer 842×595 page. A different page size gets axes that do not span the sheet (or run off it). Cosmetic, not a quantity bug.
**Fix:** Use `pg.rect` (`x0+20` / `x1-20` / `y0+20` / `y1-20`) instead of magic numbers.

### IN-03: `test_calibration_change_invalidates_geometry` does not re-read the summary on disk

**File:** `tests/test_pdf_geometry.py:301-303`
**Issue:** The test comments that "nothing was written over the confirmed summary; on disk it still validates", then calls `token_valid` against the in-memory `data` loaded **before** `normalize_to_engineering`. That helper calls `write_summary` for the same `pdf-p{page}-{canonical_id}`, so disk **is** overwritten. The asserts would still pass if on-disk state were clobbered. Re-proposal staling is fail-closed in production; the test does not prove the comment.
**Fix:** Re-load `summaries/{sid}.json` after the second normalize, or assert the on-disk file hash changed and tokens no longer match that file.

### IN-04: `_lines_from_handles` is dead; edit overlay drops `section_id`

**File:** `src/kcs_core/area.py:57-65` and `src/kcs_core/pdfimg.py:1458-1465`
**Issue:** `_lines_from_handles` is never called. `edit_line_points` calls `render_overlay` without `section_id`, so the PNG is `page-{page}-overlay.png` and can clobber another section on the same page; propose writes `{section_id}-overlay.png`.
**Fix:** Delete `_lines_from_handles`. Pass `section_id=section_id` into the edit overlay call.

---

_Reviewed: 2026-09-06T17:49:40Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
