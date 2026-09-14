---
phase: 10-clear-scan-ocr-and-uncertainty
reviewed: 2026-09-14T08:46:59Z
depth: standard
files_reviewed: 9
files_reviewed_list:
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/culvert.py
  - src/kcs_core/ocrimg.py
  - src/kcs_core/ops.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_evidence.py
  - tests/test_kcs_mcp.py
  - tests/test_ocr_runtime.py
findings:
  critical: 4
  warning: 8
  info: 4
  total: 16
status: issues_found
---

# Phase 10: Code Review Report

**Reviewed:** 2026-09-14T08:46:59Z
**Depth:** standard
**Files Reviewed:** 9
**Status:** issues_found

## Summary

Phase 10's OCR surface is the right shape: pymupdf-bundled Tesseract via `Pixmap.pdfocr_tobytes` (never `Page.get_textpage_ocr`), `require_ocr` fails closed instead of a successful empty scan, scan ops never call `ocr_setup` / network / setx (`test_ocr_scan_op_no_install` pins this), download URLs are hardcoded to official `tesseract-ocr/tessdata_fast` (not caller-supplied), holes stay empty, and CLI/MCP share `ops.py`. Those contracts hold.

What does not hold is the product path around them. First CLI/MCP OCR propose/grid envelopes omit the D-03 clip pair because artifacts are collected before the producer writes them — and `test_ocr_side_by_side_artifacts` hides that by calling `propose_fields_ocr` first. `_UNIT_TOKENS` is bound twice in `culvert.py`, so PDF-09 `missing_unit` uses the BOQ count-unit tuple. Sparse OCR rows are padded as empty cells (D-05) and then every filled cell on that row is tagged `column_alignment` (`blocks_calc`). OCR field ids are still page-scoped, so two kept regions on one page clobber each other.

Installer provenance is recorded but never verified before use; `urlopen` has no timeout or size cap; `tessdata_dir` is an unconstrained write target. Raster `group_issues` exists and is never invoked from OCR ops, then `op_culvert_xlsx_read` overwrites `issues.json` with xlsx-only groups.

## Critical Issues

### CR-01: First OCR propose/grid success omits D-03 original/processed clips from `artifacts[]`

**File:** `src/kcs_core/ops.py:1635-1656` and `src/kcs_core/ops.py:1850-1875`
**Issue:** `_ocr_region_artifacts` is collected *before* `propose_fields_ocr` / `propose_grid_ocr` run. Those producers write `{region_id}.original.pass1.png`, `{region_id}.processed.pass2.png`, and `{region_id}.json` only after both OCR passes. On a cold first call the pre-collection is `[]`, so a successful envelope lists proposal/grid JSON only — the opposite of the op docstring ("listed on artifacts (D-03) — never proposals/*.json only") and of plan 10-02. The error path is the one case where collecting-before is correct (list whatever already existed). `test_ocr_side_by_side_artifacts` calls `culvert.propose_fields_ocr(..., light=True)` and *then* the op, so the PNGs already exist when the stale collection runs; the test cannot fail this bug.
**Fix:** Collect previews after a successful producer; keep the before-collection only on the error path. Stop pre-calling the producer in the side-by-side test.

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
    artifacts = [
        str(run_dir / "culvert" / "proposals" / f"{r['evidence_id']}.json")
        for r in records
    ] + _ocr_region_artifacts(run_dir, region_id)
```

Apply the same after-success collection in `op_culvert_ocr_grid_propose`. Change `test_ocr_side_by_side_artifacts` to call only the op.

### CR-02: `_UNIT_TOKENS` is defined twice; OCR `missing_unit` uses the BOQ count-unit tuple

**File:** `src/kcs_core/culvert.py:54` overwritten at `src/kcs_core/culvert.py:785-800`
**Issue:** Line 54 binds the OCR length/mass set used by `_has_unit_token` (`mm`, `cm`, `m`, `km`, `kg`, `tấn`, `t`, `m2`, `m3`, `m²`, `m³`). Line 785 rebinds the same name to the `_unit_like_row` tuple (`mm`, `cm`, `m`, `m2`, `m3`, `kg`, `t`, `ton`, `%`, `cai`, `cái`, `con`, `bo`, `bộ`). `_has_unit_token` (called from `propose_fields_ocr` and `propose_grid_ocr`) therefore:

- treats `cái` / `con` / `bo` / `%` as units, so a numeric diameter sitting next to a count word never gets `missing_unit` (false negative; `missing_unit` is in `_BLOCKING_CAUSES`);
- no longer recognises `km`, `tấn`, `m²`, `m³`, so a number next to those tokens is flagged `missing_unit` (false positive).

The leftover comment at lines 66–67 is the severed tail of the `_PATCH_KEYS` docstring — evidence this was a bad splice, not an intentional shared list.
**Fix:** Two names. Keep the BOQ tuple for `_unit_like_row`; give `_has_unit_token` its own frozen set.

```python
_OCR_UNIT_TOKENS = frozenset(
    {"mm", "cm", "m", "km", "kg", "tấn", "t", "m2", "m3", "m²", "m³"}
)
_UNIT_TOKENS = (
    "mm", "cm", "m", "m2", "m3", "kg", "t", "ton", "%",
    "cai", "cái", "con", "bo", "bộ",
)

def _has_unit_token(texts) -> bool:
    for text in texts:
        for token in re.split(r"[\s,;:]+", str(text).strip()):
            if token.strip("().[]\"'").lower() in _OCR_UNIT_TOKENS:
                return True
    return False
```

### CR-03: `column_alignment` fires on every sparse OCR row and is `blocks_calc`

**File:** `src/kcs_core/culvert.py:1107-1130`
**Issue:** After D-05 hole padding, every row already has `ncols == len(title_row)` cells (empty slots become `raw ""` / `issue empty_cell`). Alignment is then decided by `misaligned = bool(title_row) and n_words != len(title_row)` — a *word* count, not a cell count. Any real BOQ row with a blank cell therefore tags **every filled cell** on that row with `column_alignment`. That cause is in `_BLOCKING_CAUSES` (`culvert.py:2228-2233`). Plan 10-03 said flag when a row's *cell* count differs and do not invent padding; this implementation pads *and* flags words. Sparse quantity tables are the normal case, not the exception.
**Fix:** Do not use word-count vs title length once holes are padded. Flag `column_alignment` only when a word's x-range is ambiguous across two bands (or drop the reason until that detector exists). Empty slots already carry `empty_cell`.

```python
        n_words = sum(len(ws) for ws in slots.values())
        misaligned = False  # holes are padded; word-count != ncols is not misalignment
```

### CR-04: OCR field `evidence_id` is `{sha8}-p{page}-ocr{n}` — two kept regions on one page overwrite each other

**File:** `src/kcs_core/culvert.py:367-368`
**Issue:** `n` is `enumerate(words, start=1)` inside the clip, not a page-global or region-scoped identity. D-03/D-07 is multiple kept regions per page. Two one-word OCR extracts both write `culvert/proposals/{sha8}-p0-ocr1.json`; the second silently replaces the first (and any extract token bound to it). OCR grids avoid this because `grid_id == region_id`. Vector fields have the same shape (`{sha8}-p{page}-{n}`) from Phase 09 CR-02; this is the new OCR copy of that collision, not a fix.
**Fix:** Namespace by region and refuse a silent overwrite when the stored locator bbox differs.

```python
        evidence_id = f"{sha[:8]}-p{page}-{region_id}-ocr{n}"
        target = _proposal_path(run_dir, evidence_id)
        if target.exists():
            existing = json.loads(target.read_text(encoding="utf-8"))
            if (existing.get("locator") or {}).get("bbox") != list(w["bbox"]):
                raise CulvertError(
                    [f"ocr evidence id {evidence_id} already stores a different bbox"]
                )
```

## Warnings

### WR-01: OCR propose/grid ops never call `group_issues`; raster causes never reach `issues.json` on the CLI/MCP path

**File:** `src/kcs_core/ops.py:1611-1677` and `src/kcs_core/ops.py:1833-1884`
**Issue:** Plan 10-03 required raster causes in the existing `issues.json` queue. `group_issues` None-path does scan `grids/*.json` and method=ocr proposals, but the only product callers are `op_culvert_xlsx_read` (xlsx cells only) and xlsx supplement/conflict_group edits. `op_culvert_ocr_propose` / `op_culvert_ocr_grid_propose` never call it. `op_pending` only surfaces raster groups if `issues.json` already exists. `test_ocr_group_issues_raster_causes` calls `culvert.group_issues(run_dir)` directly, so the function is green and the engineer-facing queue is not.
**Fix:** After a successful OCR propose/grid write, call `culvert.group_issues(run_dir)` (cells=None) so raster causes join any existing xlsx groups. Add an assertion that the op envelope's run then has those causes in `culvert/issues.json`.

### WR-02: `op_culvert_xlsx_read` overwrites `issues.json` with xlsx-only groups and drops raster

**File:** `src/kcs_core/ops.py:2272`
**Issue:** `group_issues(run_dir, read["cells"])` takes the xlsx-only branch and `write_text`s a full replacement. A prior `group_issues()` from a supplement — or any future OCR-op call from WR-01 — is wiped the next time the workbook is re-read. The None-path docstring says "xlsx and raster groups both stay (D-06)".
**Fix:** Always rebuild from disk (cells=None), or merge `read["cells"]` with the grid/proposal scan instead of replacing:

```python
        issues = culvert.group_issues(run_dir)  # None-path: xlsx + grids + ocr proposals
```

If the xlsx-only argument must stay for unit tests, add a merge path used by the op.

### WR-03: Tessdata fetch has no timeout, no size cap, no expected digest; scan ops never verify `ocr.json`

**File:** `src/kcs_core/ocrimg.py:228-229`, `src/kcs_core/ocrimg.py:92-114`, `src/kcs_core/ocrimg.py:160`
**Issue:** URLs are correctly hardcoded to `https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/{vie,eng}.traineddata` (no caller URL, no SSRF). Provenance `url/tag/size/sha256/checked_at` is written to `ocr.json` after the files land. Gaps vs "recorded before use":

- `urlopen` has no timeout — `ocr_setup(confirm=true)` can hang the CLI/MCP process.
- `resp.read()` is unbounded — a moving `main` (or a compromised/redirected body) can fill memory/disk. Empty payloads are refused; huge ones are not.
- `TESSDATA_FAST_TAG = "tessdata_fast/main"` is a branch name, not a git tag/commit. The two files can change independently of `ocr.json` from the last install.
- `require_ocr` only checks that the two filenames exist. A 0-byte fake (what the tests plant) or a truncated write is enough to pass the scan-op guard. `ocr.json` is never read on the scan path.

**Fix:** `urlopen(url, timeout=30)`, cap `resp.read` (vie+eng tessdata_fast is a few MB; refuse > e.g. 32 MiB), pin expected sha256 constants (or a commit-pinned raw URL), and have `require_ocr` compare file sha256 to `ocr.json` when that record exists.

### WR-04: `tessdata_dir` is an unconstrained download+write destination, including MCP `ocr_setup(confirm=true)`

**File:** `src/kcs_core/ocrimg.py:188`, `src/kcs_core/ocrimg.py:265`, `src/kcs_mcp/server.py:647-658`
**Issue:** `dest = Path(tessdata_dir) if tessdata_dir else DEFAULT_TESSDATA_DIR` then `mkdir` + `write_bytes` of `vie.traineddata` / `eng.traineddata`, plus `dest.parent / "ocr.json"`. MCP exposes this as a tool: `confirm=true` does not require a prior dry-run, and `tessdata_dir` is any writable path. That can write language data into `templates/` (violates source/template read-only) or clobber a user `ocr.json` sitting beside a custom dest (`C:\ocr.json` if dest is `C:\tessdata`). Scan ops remain isolated from install; this is the installer trust boundary.
**Fix:** Resolve dest, default to `DEFAULT_TESSDATA_DIR`, refuse dest outside `%LOCALAPPDATA%/kcs-tool/` (keep a test hook that points at `tmp_path`), write provenance at `dest / "ocr.json"` not `dest.parent`, and treat MCP `confirm=true` without a matching dry-run dest as still valid only for that allowlisted folder.

### WR-05: Second traineddata `write_bytes` failure leaves a partial install

**File:** `src/kcs_core/ocrimg.py:224-254`
**Issue:** Comment says "the two files land together or not at all". Fetch is all-or-nothing (payloads stay in memory). Writes are sequential with no rollback: if `eng.traineddata` raises after `vie.traineddata` is written, dest is half-installed, `ocr.json` is not written, and `require_ocr` will then pass as soon as a later retry writes `eng` — or fail naming only `eng` while `vie` is whatever the failed attempt stored. `_d11_stop` does not delete `written`.
**Fix:** Write to `*.traineddata.part` then replace, or delete any files already written in the `except OSError` before raising.

### WR-06: D-04 switch always checkpoints, and `op_pending` never lists `*.switch.json`

**File:** `src/kcs_core/ops.py:1701-1720` and `src/kcs_core/ops.py:1162-1364`
**Issue:** `propose_ocr_switch` correctly writes `{region_id}.switch.json` only when vector words contain U+FFFD and returns `status: "none"` otherwise. The op then *always* emits `checkpoints=[{gate: culvert_ocr_switch, action: run culvert --ocr-propose, needed: ...}]`. That asks the engineer to OCR a clean vector region. `op_pending` lists calibration, geometry, scope, proposals, grids, conventions, and `issues.json` — not `culvert/ocr/*.switch.json`. When `needed` is true the ask lives only on the in-memory envelope; `kcs pending` will not show it. `test_ocr_d04_switch_asks_first` uses `_plain_pdf` (no U+FFFD) and only asserts `env["checkpoints"]`, so it locks in the false ask and never checks that a switch record was written.
**Fix:** Emit the checkpoint only when `needed` is true; in `op_pending`, glob `culvert/ocr/*.switch.json` with `status == "proposed"` as `gate: culvert_ocr_switch`. Point the switch test at a word containing `\ufffd` and assert the sidecar exists.

### WR-07: `_insert_empty` copies `uncertainty` / `issue` onto new empty cells

**File:** `src/kcs_core/culvert.py:1248-1257`
**Issue:** Split does `{**c, "id": ..., "raw": "", "value": None, "status": "empty", "component": None}`. OCR grid cells now carry `uncertainty` and sometimes `issue`. The inserted empty cell inherits `column_alignment` / `pass1_pass2_differ` / `missing_unit` from its neighbour while claiming status empty. `group_issues` will then queue a ghost raster cause for a cell the engineer never saw OCR'd. Phase 09 split did not have those keys; Phase 10 made the copy wrong.
**Fix:** Explicit empty record — do not spread OCR uncertainty/issue.

```python
            out.append(
                {
                    "id": f"c{next_id}",
                    "row": c["row"] if axis == "col" else index + 1,
                    "col": c["col"] if axis == "row" else index + 1,
                    "raw": "",
                    "value": None,
                    "status": "empty",
                    "component": None,
                    "bbox": list(c.get("bbox") or []),
                    "locator": dict(c.get("locator") or {}),
                }
            )
```

(Keep the existing axis-shift of the source cell; only the inserted copy needs a clean dict.)

### WR-08: `--dpi` is an unbounded int on both OCR field and grid paths

**File:** `src/kcs_cli/main.py:978-979`, `src/kcs_core/culvert.py:324`, `src/kcs_core/culvert.py:1030`
**Issue:** `int(dpi) if dpi else ocrimg.DEFAULT_DPI` accepts `-1` and `99999`. Help text says the flag is for `--ocr-propose` only, but `_cmd_culvert` also passes `args.dpi` into `--ocr-grid`. A huge dpi renders a pixmap that can exhaust memory; a negative dpi is a pymupdf error that becomes a generic envelope. MCP `culvert_ocr_propose` / `culvert_ocr_grid_propose` take the same unconstrained `dpi`.
**Fix:** Clamp to a documented window (e.g. 72–600) in `ocr_region_words` (one guard for CLI and MCP). Update the argparse help to name `--ocr-grid` as well.

## Info

### IN-01: Dead `_UNCERTAINTY_REASONS` and severed `_PATCH_KEYS` comment

**File:** `src/kcs_core/culvert.py:48-68`
**Issue:** `_UNCERTAINTY_REASONS` is never used to validate appended reasons, so `column_alignment` / `empty_cell` / `ocr_uncertain` are free-form strings. Lines 66–67 are a leftover fragment (`# records (a pdf field...`) sitting between `_has_unit_token` and `_PATCH_KEYS`.
**Fix:** Delete the unused tuple (or use it as an allowlist) and restore the `_PATCH_KEYS` docstring to one block.

### IN-02: `test_ocr_d04_switch_asks_first` never injects U+FFFD

**File:** `tests/test_culvert_evidence.py:1600-1611`
**Issue:** The PDF is `_plain_pdf` ASCII. The test cannot fail a missing `switch.json` write or a `needed=False` skip. See WR-06.
**Fix:** Insert a vector word containing `\ufffd` (or monkeypatch `get_text("words")`) and assert `culvert/ocr/{rid}.switch.json` plus `needed is True`.

### IN-03: `test_ocr_group_issues_raster_causes` does not assert the 10-03 contract

**File:** `tests/test_culvert_evidence.py:1663-1671`
**Issue:** Plan 10-03 required a `missing_unit` grid cell grouped beside an xlsx `external_ref_unverified` group, with `blocks_calc` first. The test calls `propose_fields_ocr` without `light=True` (so no uncertainty), then asserts only `ocr_uncertain`. 10-03-SUMMARY records that the Wave-0 name was kept by introducing the generic cause. The plan's coexistence/`blocks_calc` sort is untested, which is why WR-01/WR-02 survived.
**Fix:** Drive the test through the op, include one xlsx artifact with an issue, and assert both groups plus sort order.

### IN-04: CLI tessdata/dpi help omits `--ocr-grid`

**File:** `src/kcs_cli/main.py:973-979`
**Issue:** `--tessdata-dir` and `--dpi` help strings say `--ocr-propose` only. `_cmd_culvert` passes both into `--ocr-grid` (line 421-424).
**Fix:** Name both flags in the help.

---

_Reviewed: 2026-09-14T08:46:59Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
