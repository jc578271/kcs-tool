---
phase: 10-clear-scan-ocr-and-uncertainty
reviewed: 2026-09-14T10:18:58Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/kcs_core/ops.py
  - tests/test_culvert_evidence.py
findings:
  critical: 0
  warning: 2
  info: 1
  total: 3
status: issues_found
---

# Phase 10: Code Review Report

**Reviewed:** 2026-09-14T10:18:58Z
**Depth:** standard
**Files Reviewed:** 2
**Status:** issues_found

## Summary

Incremental review of plan 10-05 (D-03 first-success envelope listing) against `2c358916e548600bdc2873e618309d5852ed72e0..HEAD` in `src/kcs_core/ops.py` and `tests/test_culvert_evidence.py`.

Prior CR-01 is closed on the ok path: both `op_culvert_ocr_propose` and `op_culvert_ocr_grid_propose` re-collect `_ocr_region_artifacts` after the producer returns, and the two producer-free tests would fail if that re-collect were removed. CLI/MCP already return this envelope unchanged. Error branches still bind the pre-producer snapshot, and no test inspects `artifacts[]` on a named-error envelope, so T-10-G03 (do not advertise clips `write_region_previews` did not write) is unpinned.

## Warnings

### WR-01: Error envelopes keep the pre-producer snapshot, so a failure after `write_region_previews` omits clips that exist on disk

**File:** `src/kcs_core/ops.py:1635-1652` and `src/kcs_core/ops.py:1854-1867`
**Issue:** The ok path now re-scans `run/culvert/ocr/` (1656 / 1871). The except branches still assign `previews` captured at 1635 / 1854, before `propose_fields_ocr` / `propose_grid_ocr`. Both producers call `write_region_previews` *after* the OCR passes and *before* persisting proposals/grids. A later `OSError` (JSON write) or `CulvertError` (`_proposal_path`) on a cold run therefore returns `artifacts=[]` while `{region_id}.original.pass1.png`, `{region_id}.processed.pass2.png`, and `{region_id}.json` are already on disk.

T-10-G03 forbids fabricating paths, not a post-attempt disk scan. `_ocr_region_artifacts` only lists files that exist: missing tessdata still yields `[]` (`require_ocr` runs first); a partial write lists the real clips. The pre-producer snapshot is the weaker of the two legal options and loses the post-write failure window the op docstring says the engineer should see.

**Fix:** Collect after the producer attempt on both except paths (same helper, still no invented names):

```python
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        records = culvert.propose_fields_ocr(
            run_dir, str(region_id), tessdata_dir=tessdata_dir, dpi=dpi, light=light
        )
    except (CulvertError, PdfImgError, OcrError) as e:
        env = _error_envelope(e)
        env["artifacts"] = _ocr_region_artifacts(run_dir, region_id)
        return env
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope(
            "error",
            errors=[str(e)],
            artifacts=_ocr_region_artifacts(run_dir, region_id),
        )
    previews = _ocr_region_artifacts(run_dir, region_id)
```

Apply the same except-path scan in `op_culvert_ocr_grid_propose`. Drop the unused before-producer assignment.

### WR-02: Named-error tests never inspect `artifacts[]`, so T-10-G03 is unpinned

**File:** `tests/test_culvert_evidence.py:1499-1515` and `tests/test_culvert_evidence.py:1661-1678`
**Issue:** Plan 10-05 must-have: named-error envelopes list only pre-existing `culvert/ocr/` files; success is never claimed by fabricating clip paths. `test_ocr_empty_runtime_is_error_not_ok` and `test_ocr_grid_missing_runtime_is_error` assert `status == "error"` and `"traineddata" in errors` only. A regression that stuffed `{rid}.original.pass1.png` onto a missing-runtime envelope (hardcoded names, no `write_region_previews`) would still pass. The two new first-success tests also assert envelope suffixes without `Path(a).exists()`, so they cannot distinguish a disk scan from invented strings once the producer has written the files.

**Fix:** On the missing-runtime tests, assert `env["artifacts"] == []` (cold `ocr/` dir) or that every listed path exists. On the first-success tests, assert the three D-03 paths exist:

```python
    assert env["artifacts"] == []  # missing tessdata: write_region_previews did not run

    # first-success:
    for a in artifacts:
        if a.endswith((f"{rid}.original.pass1.png", f"{rid}.processed.pass2.png",
                       f"culvert/ocr/{rid}.json")):
            assert Path(a).is_file(), a
```

## Info

### IN-01: Redundant substring assert left on the rewritten side-by-side test

**File:** `tests/test_culvert_evidence.py:1720`
**Issue:** After the three suffix asserts, `assert any("processed" in a for a in artifacts)` cannot fail unless those already failed. Dead weight from the pre-10-05 substring check.
**Fix:** Delete line 1720.

---

_Reviewed: 2026-09-14T10:18:58Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
