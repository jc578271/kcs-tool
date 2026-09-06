---
phase: 07-confirmed-pdf-image-ingest
reviewed: 2026-09-06T02:06:28Z
depth: standard
files_reviewed: 14
files_reviewed_list:
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/audit.py
  - src/kcs_core/ops.py
  - src/kcs_core/pdfimg.py
  - src/kcs_core/run.py
  - src/kcs_mcp/server.py
  - tests/test_audit.py
  - tests/test_kcs_mcp.py
  - tests/test_pdf_calibration.py
  - tests/test_pdf_geometry.py
  - tests/test_pdf_ingest.py
  - tests/test_pdf_volume.py
  - uv.lock
findings:
  critical: 4
  warning: 4
  info: 3
  total: 11
status: issues_found
---

# Phase 07: Code Review Report

**Reviewed:** 2026-09-06T02:06:28Z
**Depth:** standard
**Files Reviewed:** 14
**Status:** issues_found

## Summary

Phase 07 PDF/image ingest was reviewed at standard depth across the listed CLI/ops/core/MCP/test/lockfile paths. Decimal-as-string calibration math, the two-step approve split, raster-draft `trusted=False`, source-byte read-only checks, pymupdf's promotion in `uv.lock`, and audit projection of calibration/draft keys are in the right shape.

The production path still has four fail-closed / quantity defects: candidate path ids collide across regions and files; `derive_calibration` will persist and allow approving `s_v="None"`; `--section` is interpolated into a write path with no `require_run_artifact` guard; and gapped fragment joins become paid polyline edges with no PDF repair path. Those must be fixed before this ships.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Path ids `p{page}-d{index}` collide across regions and source files

**File:** `src/kcs_core/pdfimg.py:542`
**Issue:** `propose_paths` assigns `id = f"p{page}-d{idx}"` from the clipped candidate list. The index resets per call, and the id carries neither source identity nor region. Two confirmed sections on the same page (D-07: multiple regions per page) — or two different PDFs both using page 0 — both own `p0-d0` as a summary handle.

`compute_section_areas` treats those ids like CAD handles and refuses any source handle owned by two confirmed summaries (`src/kcs_core/area.py:261-271`). A typical multi-section PDF sheet therefore cannot compute: `op_pdf_volume` returns `error` instead of areas. Tests never confirm two same-page regions, so this is uncaught.

**Fix:** Namespace ids by source and region (or by the derived section id once known), and keep that id stable across `propose_paths` / `normalize_to_engineering` / overlays:

```python
src_key = sha256_file(src)[:12]
rid = region_id or "r0"
paths.append({"id": f"{src_key}-p{page}-{rid}-d{idx}", ...})
```

Until a section id exists, persist the namespaced id on `pdf/paths/...` and reuse it in picks. Do not reuse CAD's global-handle uniqueness invariant with a per-clip counter.

### CR-02: `derive_calibration` does not fail closed when vertical page-delta is zero

**File:** `src/kcs_core/pdfimg.py:334-357`
**Issue:** D-05 requires fail-closed on coincident / zero-distance anchors and non-positive scales. Horizontal coincident points are caught (`pts[0] == pts[1]`). Vertical scale uses only `|y2 - y1|`. Distinct V anchors that share `y` (a horizontal pair marked as the vertical scale bar) produce `page_dy == 0`, skip the `s_v` assignment, add **no** error, and serialize `"s_v": "None"`.

`op_pdf_calibration_propose` then hashes and persists that block; `op_pdf_calibration_approve` will approve it. Geometry later dies on `Decimal("None")`, but the calibration gate already accepted an invented/invalid scale. Same hole if `s_h`/`s_v` remain `None` for any other reason — `str(None)` is not a Decimal scale.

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

### CR-03: `--section` is written under the run dir without a path-containment guard

**File:** `src/kcs_core/ops.py:935-950`
**Issue:** `op_pdf_calibration_propose` interpolates the caller-supplied `section` string into `run_dir / "pdf" / "calibration" / f"{section}.json"` and writes it. It never calls `pdfimg.require_run_artifact`. CLI/MCP args are a documented trust boundary (T-07-04). `section` values such as `../../../evil` resolve and write outside the run directory (`pathlib` does not normalize `..` until `resolve()`).

Sibling writers (`register_raster_draft`, `edit_line_points`, `list_pages` thumbs) do call `require_run_artifact`. This propose path is the exception.

**Fix:**

```python
target = run_dir / "pdf" / "calibration" / f"{section}.json"
pdfimg.require_run_artifact(run_dir, target)
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(...)
```

Reject `section` values that are not a single path segment (`/` or `\\` or `..`). Move the write inside the existing `try` so `PdfImgError` from the guard becomes an error envelope.

### CR-04: Gapped fragment joins become paid polyline edges; PDF has no repair path

**File:** `src/kcs_core/pdfimg.py:637-645` and `src/kcs_core/pdfimg.py:715-732`
**Issue:** D-12 / T-07-06: do not invent connecting geometry; gaps stay open and go through repair. `join_path_fragments` reports `gaps` but still `extend`s every fragment's points into one list. `normalize_to_engineering` accepts `path_id` as a list, joins, and stores that list as one entity polyline. Shapely `LineString` then treats adjacent endpoints as a real segment — an invented edge through the gap, which `polygonize` will bill.

`op_pdf_join` only checkpoints the gap. The promised bridge is `kcs repair propose/accept`, which requires a working DXF (`src/kcs_core/ops.py:358-360`). PDF ingest never writes one. Gaps cannot be repaired; they can only be silently closed by picking a fragment list.

The green test (`test_fragments_one_line_no_bridge`) only joins fragments that already meet.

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

## Warnings

### WR-01: PDF approval tokens nest `official_provenance`, so audit classifies them as legacy

**File:** `src/kcs_core/pdfimg.py:1227-1241`
**Issue:** Lift and dossier tokens splat D-14 fields onto the ledger row (`**official_provenance(...)`). `_pdf_token` nests them under `official_provenance`. `classify_decisions` looks for `timestamp` / `driver` / `core_version` / `action` / `summary_text` / `canonical_payload` on the row (`src/kcs_core/audit.py:460-463`). Every PDF calibration/geometry approval therefore gets `provenance: "legacy"` plus a `missing` list, even when the reviewer and driver were recorded.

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

**File:** `src/kcs_core/pdfimg.py:167-203` (and `mark_region` / `derive_calibration` / `propose_paths` / `normalize_to_engineering`)
**Issue:** `attach_external_measure` refuses a path not listed in `run.json` and hash-guards it first. Page list, region mark, calibration, path extract, and geometry normalize accept any filesystem path. `verify_sources` only re-hashes recorded sources, so a PDF that actually produced quantities can change without locking the run. Audit `sources[]` then does not identify the file behind the summary `source` key.

**Fix:** Share the recorded-source check from `attach_external_measure` (normcase + `resolve()` vs `run.json` paths) in `require_run_artifact` or a `require_recorded_source(run_dir, src)` called from every `op_pdf_*` that opens a document. Store `str(src.resolve())` on artifacts so identity matches `run.json`.

### WR-03: `not_applicable` is hardcoded, so as-built / K-boundary picks never compute

**File:** `src/kcs_core/pdfimg.py:787-790`
**Issue:** `normalize_to_engineering` always writes `not_applicable` for `as-built` and `k-boundary`, even when `roles["as-built"]` or `roles["k-boundary"]` is filled. `compute_section_areas` treats a truthy `not_applicable` entry as unavailable and never builds those kinds. Picked as-built lines are silently omitted; the status table lies ("no as-built line picked"). `k_regions` is also never populated, so a k-boundary pick cannot produce K95/K98 areas even after the flag is fixed.

**Fix:** Set `not_applicable` only for roles with no picks, and either document k-boundary as out of PDF v1 or emit `k_regions` from the picked k-boundary line:

```python
na = {}
if not roles["as-built"]:
    na["as-built"] = "no as-built line picked on this PDF section"
if not roles["k-boundary"]:
    na["k-boundary"] = "no K boundary picked on this PDF section"
summary["not_applicable"] = na
```

### WR-04: Geometry propose never draws the D-13 overlay

**File:** `src/kcs_core/pdfimg.py:831-834` and `src/kcs_core/ops.py:1084-1111`
**Issue:** 07-02 requires an overlay PNG of region, anchors, tim, datum, axes, and picked paths on the propose path. `render_overlay` exists and `--edit` calls it. `normalize_to_engineering` / `op_pdf_geometry_propose` write `summaries/` and `sections.json` only. CLI `kcs pdf --geometry` and MCP `pdf_geometry_propose` therefore have no overlay artifact at the two-step geometry gate — the step where the user is supposed to confirm lines before `units_confirmed=True`.

**Fix:** Call `render_overlay` from `normalize_to_engineering` (same args as the edit path) and add the PNG to the propose envelope `artifacts` list next to the summary path.

## Info

### IN-01: Duplicate `mcp[cli]` runtime pin

**File:** `pyproject.toml:8-10`
**Issue:** `"mcp[cli]>=1.17,<2"` appears twice in `dependencies`. Harmless (lockfile has one `mcp` row) but noisy. `uv.lock` otherwise only promotes `pymupdf>=1.28.2,<2` from the removed `[dependency-groups] dev` into runtime — that part is clean.
**Fix:** Delete the duplicate line.

### IN-02: Overlay axes are hardcoded to A4 landscape points

**File:** `src/kcs_core/pdfimg.py:960-972`
**Issue:** Offset axis is `(20, ty)`–`(822, ty)` and elevation axis `(dx, 20)`–`(dx, 575)`, i.e. the tracer 842×595 page. A different page size gets axes that do not span the sheet (or run off it). Cosmetic, not a quantity bug.
**Fix:** Use `pg.rect` (`x0+20` / `x1-20` / `y0+20` / `y1-20`) instead of magic numbers.

### IN-03: `test_calibration_change_invalidates_geometry` does not re-read the summary on disk

**File:** `tests/test_pdf_geometry.py:228-236`
**Issue:** The test comments that "nothing was written over the confirmed summary; on disk it still validates", then calls `token_valid` against the in-memory `data` loaded **before** `normalize_to_engineering`. That helper calls `write_summary` for the same `pdf-p{page}-{canonical_id}`, so disk **is** overwritten. The asserts would still pass if on-disk state were clobbered. Re-proposal staling is fail-closed in production; the test does not prove the comment.
**Fix:** Re-load `summaries/{sid}.json` after the second normalize, or assert the on-disk file hash changed and tokens no longer match that file.

---

_Reviewed: 2026-09-06T02:06:28Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
