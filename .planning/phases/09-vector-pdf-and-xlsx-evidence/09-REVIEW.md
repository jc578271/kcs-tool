---
phase: 09-vector-pdf-and-xlsx-evidence
reviewed: 2026-09-10T07:28:27Z
depth: standard
files_reviewed: 7
files_reviewed_list:
  - src/kcs_core/culvert.py
  - src/kcs_core/ops.py
  - src/kcs_core/audit.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_evidence.py
  - tests/test_kcs_mcp.py
findings:
  critical: 4
  warning: 6
  info: 3
  total: 13
status: issues_found
---

# Phase 09: Code Review Report

**Reviewed:** 2026-09-10T07:28:27Z
**Depth:** standard
**Files Reviewed:** 7
**Status:** issues_found

## Summary

Phase 09's culvert evidence layer is the right shape: recorded-source opens, artifacts under `run/culvert/`, Decimal strings, append-only ledgers, `culvert:*` audit keys distinct from `areas:confirm`, and `human_evidence` defaulting to `agent_param` / `human_confirmed: false`. The 414-test suite does not cover the bugs below — split/merge never assert row/col identity, proposal ids are not charset-guarded, and `find_tables` merged cells are untested.

The four critical items are incorrect behavior or data-loss: a proposal-id path traversal that can overwrite `run.json` / `approvals.json`, colliding field evidence ids across regions on the same page, `propose_grid` crashing on pymupdf `None` cells (the merged-cell case D-06 exists to repair), and split/merge corrupting grid indices.

## Critical Issues

### CR-01: Proposal evidence_id is not charset-guarded; `..` overwrites other run artifacts

**File:** `src/kcs_core/culvert.py:80-83`
**Issue:** `_region_json_path`, `_grid_json_path`, `_xlsx_json_path`, `_convention_json_path`, and `_operand_view_path` all refuse traversal-shaped ids via `pdfimg._valid_section_name` before joining (T-09-06). `_proposal_path` does not. `require_run_artifact` only checks the resolved path stays under the run directory, so `evidence_id="../../approvals"` (or `..\..\run` on Windows) resolves to `run/approvals.json` / `run/run.json` and is allowed. `edit_fields` then `write_text`s a proposal dict over that file — destroying the ledger or the immutable run manifest. `load_proposal` (used by `op_culvert_reject` and D-09 `evidence_id` citations) shares the same join.
**Fix:**
```python
def _proposal_path(run_dir: Path, evidence_id: str) -> Path:
    if not pdfimg._valid_section_name(str(evidence_id)):
        raise CulvertError(
            [
                f"invalid evidence id {evidence_id!r}: path separators and '.'/'..' "
                "are refused before any write under proposals/ (T-09-06)"
            ]
        )
    path = Path(run_dir) / "culvert" / "proposals" / f"{evidence_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path
```

### CR-02: Field evidence_id is `{sha8}-p{page}-{n}` of words *inside the clip*, so two regions on one page clobber each other

**File:** `src/kcs_core/culvert.py:192-193`
**Issue:** `n` is `enumerate(inside, start=1)` — the nth contained word, not a page-global identity. D-03/D-07 is explicitly multiple kept regions per page, each extracted via `region_id`. Two one-word regions both write `culvert/proposals/{sha8}-p0-1.json`; the second extract silently overwrites the first (and any extract token bound to it goes stale against the new content, or worse, still hashes if the new word happens to match). Path ids in `pdfimg.propose_paths` already namespace by rect slug for this reason (D-07, D-09).
**Fix:** Include the region id (when present) and/or a stable word key (page-global index or bbox slug), e.g. `{sha8}-p{page}-{region_id}-{n}` / `{sha8}-p{page}-x{x0}y{y0}-{n}`. Refuse to overwrite an existing proposal whose `extractor_original.locator.bbox` differs.

### CR-03: `propose_grid` crashes on pymupdf merged/sparse cells (`Rect(None)` → AssertionError)

**File:** `src/kcs_core/culvert.py:619-622`
**Issue:** `Page.find_tables` → `Table.rows` pads missing columns with `None` (`xdict.get(x)` in pymupdf `table.py`). `extract()` already special-cases `if cell is None`. This code does `pymupdf.Rect(cell_rect)` which raises `AssertionError: arg=None`. `op_culvert_grid_propose` does not catch `AssertionError`, so the CLI/MCP traceback instead of a pending grid. D-06 exists specifically because real quantity tables have merged cells — those PDFs never reach `edit_grid`.
**Fix:**
```python
for c_idx, cell_rect in enumerate(t_row.cells):
    if cell_rect is None:
        cells.append(
            {
                "id": f"c{len(cells)}",
                "row": r_idx,
                "col": c_idx,
                "raw": "",
                "value": None,
                "bbox": [],
                "locator": {"space": LOCATOR_SPACE, "page": page, "bbox": []},
                "status": "empty",
                "component": None,
            }
        )
        continue
    rect = pymupdf.Rect(cell_rect)
    ...
```

### CR-04: Grid `split` does not insert *after* the named index; `merge` decrements rows/cols *before* the pair

**File:** `src/kcs_core/culvert.py:715-766`
**Issue:** D-06 split is documented as "insert one EMPTY duplicate **after** the named row/col". `_insert_empty` copies the new cell without setting `axis: index + 1`, so the empty cell shares `(row, col)` with the source and the next index is a hole (old `index+1` became `index+2`). `_merge_pair` then does `axis: int(c[axis]) - 1` for **every** cell not in `{a, b}` — merging rows 1 and 2 of a 3-row grid turns row 0 into `-1`. Tests only split/reassign and never assert unique `(row, col)` or merge, so this shipped green.
**Fix:**
```python
# _insert_empty: empty copy belongs on the new index
if idx == index:
    out.append({**c, "id": f"c{next_id}", axis: index + 1,
                "raw": "", "value": None, "status": "empty", "component": None})

# _merge_pair: only shift indices after the collapsed pair
out = merged + [
    {**c, axis: int(c[axis]) - 1} if int(c[axis]) > b else dict(c)
    for c in cells if int(c[axis]) not in (a, b)
]
```

## Warnings

### WR-01: Operand approve does not refuse records that still carry an open `issue`

**File:** `src/kcs_core/ops.py:1974-1985`
**Issue:** D-14 says fields that remain "chưa duyệt/có vấn đề" must block dependent steps. D-09 says a `no_numeric_cache` cell stays an issue until a cited `human_supplement`. `op_culvert_operand_approve` checks convention, extract-confirmed field ids, and `conflict_group` disagreement — not `record["issue"]` (cell) or per-cell `issue`/`status=="empty"` (grid). A formula cell with `value is None` and `issue=no_numeric_cache` can be extract-approved (allowed by D-16) **and then operand-approved**, licensing a missing number for Phase 11.
**Fix:** Before writing the operand token, refuse any requested field whose backing record has a non-null `issue`, `status in {"empty", "dropped", "pending"}`, or (for cells) `value is None` while `issue` was ever set. Name the cell id and the issue in the error.

### WR-02: D-16 `conflict_state` ignores grid cells; grid operand approve never reads per-cell `conflict_group`

**File:** `src/kcs_core/culvert.py:1831-1871`, `src/kcs_core/ops.py:1974`
**Issue:** `apply_batch_edits` can `set_conflict_group` on grid cells. `conflict_state` only scans `culvert/proposals` and `culvert/xlsx`. `op_culvert_operand_approve` reads `record.get("conflict_group")` on the **grid root**, not on the named cells. Two disagreeing grid cells (or a grid cell grouped with a PDF field) do not block operand approval; both values are not even loaded.
**Fix:** Scan `culvert/grids/*.json` cells in `conflict_state`. For `kind == "grid"`, union `conflict_group` from each requested cell and refuse if any group `disagrees`.

### WR-03: Reject path only loads PDF field proposals; pending advertises reject for xlsx issue cells

**File:** `src/kcs_core/ops.py:1700-1714`, `src/kcs_core/ops.py:1342-1359`
**Issue:** `op_culvert_extract_approve` uses `load_evidence` (field / grid / cell). `op_culvert_reject` uses `load_proposal` only — a grid_id or `{sha8}-x-{sheet}-{address}` errors with "no culvert proposal". `op_pending` still lists `culvert/issues.json` items as `gate: culvert_extract` / `action: "approve or reject"`, and 09-04 planned proposed grids as "approve or reject". The advertised action cannot be performed; issue cells actually need D-09 supplement, not extract-reject.
**Fix:** Point `op_culvert_reject` at `load_evidence`. For issue-queue items, advertise `action: "supplement"` (or omit reject). Align grid pending action with whatever reject supports.

### WR-04: Convention propose crashes on a sparse unit row (`None.strip()`)

**File:** `src/kcs_core/culvert.py:1992`
**Issue:** `_unit_like_row` ignores empty cells, so `["mm", None, "m"]` still nominates `unit_row`. `_convention_columns` then does `unit_row[col].strip()` when the entry is `None` → `AttributeError`. `op_culvert_convention_propose` does not catch `AttributeError`, so this is a traceback rather than an envelope.
**Fix:** `unit_raw = (unit_row[col] or "").strip() if col < len(unit_row) else ""`

### WR-05: XLSX numeric evidence is `str(python float)`, not the OOXML cached text

**File:** `src/kcs_core/culvert.py:1364-1373`
**Issue:** Literal and cached numbers come from openpyxl as `float`. `str(cached)` / `str(fval)` then `_decimal_str` is the IEEE path the stack already documents (`438.18999999999994`). D-05 forbids float arithmetic for quantities; Phase 11 will consume these strings as operands. `str(1043.15)` happens to round-trip; many 2-dp values will not.
**Fix:** Prefer the formula/cached cell's string via a Decimal-safe conversion (`format(cached, "f")` is not enough). Minimum: `str(Decimal(str(cached)))` after rejecting `isinstance(cached, float)` unless the XML `<v>` text is parsed (the `_add_cached` test helper already edits that text).

### WR-06: Extract-approve does not refuse `dropped` (or batch-`approved`) proposal status

**File:** `src/kcs_core/ops.py:1660-1697`, `src/kcs_core/culvert.py:280-283`
**Issue:** `edit_fields` / `apply_batch_edits` can set `status` to `"dropped"` or `"approved"` with no ledger row (MAP-06: edit is not an approve). `op_culvert_extract_approve` never inspects `status`. A dropped field can still be extract-approved; a patched `status=approved` looks official in the JSON while `human_evidence` on the real token remains `agent_param`.
**Fix:** Refuse extract-approve when `status == "dropped"`. Drop `status` from `_PATCH_KEYS` (or allow only `proposed|dropped`) so edit cannot self-certify approval.

## Info

### IN-01: Duplicate `import openpyxl` inside `propose_scope`

**File:** `src/kcs_core/culvert.py:1149-1150`
**Issue:** Module already imports `openpyxl` at line 13; the inner import is dead weight.
**Fix:** Delete the inner import.

### IN-02: Convention grouping-mark detection cannot fire

**File:** `src/kcs_core/culvert.py:1927-1953`
**Issue:** `_GROUPING_MARK` is only applied to tokens that already `_decimal_str`-match. `_NUMERIC` rejects commas/spaces, so `"1,234.56"` never enters `numeric` and `grouping` stays `"none"`. Harmless (engineer confirms) but the proposal is always empty.
**Fix:** Run `_GROUPING_MARK` over `non_empty`, not `numeric`.

### IN-03: `test_pdf03_filename_is_not_confirmed_scope` would accept a 19-page default fill

**File:** `tests/test_culvert_evidence.py:444`
**Issue:** `assert all(not ids or len(ids) < 20 for ids in include_ids)` does not encode D-01 ("không chọn sẵn trang 1–20"). A prefill of pages 0–18 passes.
**Fix:** `assert all(ids == [] for ids in include_ids)`.

---

_Reviewed: 2026-09-10T07:28:27Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
