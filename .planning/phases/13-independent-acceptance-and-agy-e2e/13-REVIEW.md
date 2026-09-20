---
phase: 13-independent-acceptance-and-agy-e2e
reviewed: 2026-09-20T11:45:56Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/kcs_core/eval.py
  - src/kcs_core/ops.py
  - tests/test_eval.py
findings:
  critical: 0
  warning: 8
  info: 3
  total: 11
status: issues_found
---

# Phase 13: Code Review Report

**Reviewed:** 2026-09-20T11:45:56Z
**Depth:** standard
**Files Reviewed:** 3
**Status:** issues_found

## Summary

Incremental review of the 13-12 / 13-13 gap-closure diff (`eval.py` +76, `ops.py` +31, `test_eval.py` +208) against `src/kcs_core/eval.py`, `src/kcs_core/ops.py`, and `tests/test_eval.py`. Prior report at `0bab3d64` had `critical: 2, warning: 7, info: 2`.

**13-12 closed CR-03.** `_parity_row` now coerces `n_steps` before `match` and returns `not_measured` when the count is missing, unreadable, or `<= 0`. `op_eval_parity` pauses on two empty recorded lists, does not call `write_parity_table`, and unlinks a leftover `parity.json`. `parity_table([], [])` is still `match: true` / `n_steps: 0` (left as the comparison identity); the D-10 cell and the persist path were the gap. `test_requirement_rows_run02_empty_steps_not_measured` would fail on the pre-patch code: empty lists used to persist a pass table, and a planted `match: true` / `n_steps: 0` file used to print `measured_pass`.

**13-13 closed remaining CR-01.** `_match_by_source_page` treats a blank gold page as this-source (still requires `_source_key` equality; a set gold page still has to equal the reading page; a remaining tie is region then no match). `_inherited_locator` copies grid-level `source` / `page` onto live and `extractor_original` locators that record neither; the stored grid JSON is not rewritten. `_reading_is_holdout` is now `bool(source) and source in holdout`, so a reading that is still sourceless after inherit is omitted. `_inherited_locator` will copy a development/outsider path onto a cell, but that cell then fails the hold-out filter — it does not enter the measurement set. Real `propose_grid` / `propose_grid_ocr` always persist `source` on the grid record, so a hold-out grid is attributable after inherit and is not silently dropped. Both new 13-13 tests would fail on the pre-patch matcher/filter; they are not vacuous.

No new critical. One new warning: T-13-12-02 leftover unlink is implemented but not exercised. Carried-forward WR-02..WR-08 and IN-01 / IN-03 are unchanged by this patch. `tests/golden/` and `culvert.py` were not retuned.

## Narrative Findings (AI reviewer)

## Warnings

### WR-09: Empty-parity test never plants a leftover pass table, so T-13-12-02 can regress to a D-10 pass

**File:** `tests/test_eval.py:902-933`, `src/kcs_core/ops.py:4225-4231`
**Issue:** 13-12's must-have was two-sided: do not persist `parity.json` for empty lists, **and** unlink a leftover pass table so it cannot survive. Production does both. The new test only covers the first half.

Beat 1 starts from a clean `_eval_run` with `cli_steps.json` / `mcp_steps.json` as `[]`. After `op_eval_parity`, `parity.json` was never written, so `assert not (run_dir / "eval" / "parity.json").exists()` stays green even if the `unlink` block is deleted. Beat 2 then **plants** `match: true` / `n_steps: 0` and only checks `_parity_row` — it never calls `op_eval_parity` again, so it cannot see a leftover from an earlier agree.

Failure scenario: a prior two-step agree left `run/eval/parity.json` with `match: true` / `n_steps: 2`. Engineer clears both step lists to `[]` and re-runs `op_eval_parity`. If the unlink is dropped, the op still pauses and still writes nothing, but the leftover table remains. `requirement_rows` then prints RUN-02 `measured_pass` for a comparison that compared nothing. Current HEAD unlinks; this test would not catch the regression.

**Fix:** In the same test, first persist an agreeing two-step table (or plant one with `n_steps: 2` / `match: true`), then overwrite both step lists as `[]`, call `op_eval_parity`, and assert `parity.json` is gone and RUN-02 is `not_measured`:

```python
_write_json(
    run_dir / "eval" / "parity.json",
    {"match": True, "diverging_step": None, "n_steps": 2, "steps": [{"match": True}]},
)
_write_json(run_dir / "eval" / "cli_steps.json", [])
_write_json(run_dir / "eval" / "mcp_steps.json", [])
assert ops.op_eval_parity(str(run_dir))["status"] == "paused"
assert not (run_dir / "eval" / "parity.json").exists()
row = next(r for r in kcs_eval.requirement_rows(run_dir) if r["id"] == "RUN-02")
assert row["status"] == "not_measured"
```

### WR-02: `write_region_image` can only clip a `run.json` source — independent hold-out is not one (carried forward)

**File:** `src/kcs_core/eval.py:2054`
**Issue:** Still opens the field's source through `require_recorded_source`, which refuses any path not in `run.json` `sources[]`. `designate_sources` still hashes hold-out files onto the catalogue only and never registers them as run sources. The unit test still plants a recorded source. `PdfImgError` is still not wrapped as `EvalError`.

**Fix:** Resolve against catalogue `sources[]` (re-hash, fail closed on mismatch). Wrap `PdfImgError` as `EvalError`. Keep the "never open an unrecorded file" rule — the catalogue hash is the record.

### WR-03: Gold ingest turns Excel numeric cells into IEEE `float` strings (carried forward)

**File:** `src/kcs_core/eval.py:478-486`
**Issue:** `_text` is unchanged: `str(int(value))` for `float.is_integer()`, else `repr(value)`. `repr(0.1 + 0.2)` is `'0.30000000000000004'`. Those strings become locked gold and are compared with `_same`. Builtin `int()` on a float is still outside the Decimal rule for quantity-like answers.

**Fix:**

```python
def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float, Decimal)):
        return format(Decimal(str(value)), "f")
    return str(value).strip()
```

### WR-04: Host-log sqlite URI is unquoted — `mode=ro` can be displaced (carried forward)

**File:** `src/kcs_core/eval.py:1845`
**Issue:** Still `sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)`. A path containing `?` or `#` (or needing percent-encoding) changes URI parse. `mode=ro` is the AGY-02 safety property. Tests still use space-free `tmp_path` files.

**Fix:** Percent-encode the path, or connect by filesystem path and `PRAGMA query_only = ON` immediately.

```python
from urllib.parse import quote
uri = f"file:{quote(db.resolve().as_posix())}?mode=ro"
conn = sqlite3.connect(uri, uri=True)
```

### WR-05: CLI catalogue lock records no `human_evidence` (carried forward)

**File:** `src/kcs_core/eval.py:795-819`, `src/kcs_core/ops.py:4025-4026`
**Issue:** `lock_catalog` still only stores the D-05 block when `human_evidence is not None`. `op_eval_lock(..., human_evidence=None)` still passes nothing on the CLI path, so a CLI-locked `catalog.json` has no mechanism block at all. The guard is not bypassed (unbacked `human_confirmed=True` still raises when a blob is supplied), but the artefact does not honestly record `agent_param`.

**Fix:** Default the same block `official_provenance` uses, after `validate_human_evidence`:

```python
if human_evidence is None:
    human_evidence = {"mechanism": "agent_param", "human_confirmed": False}
validate_human_evidence(human_evidence)
payload["human_evidence"] = human_evidence
```

Keep stripping it from the **envelope** in `op_eval_lock` (RUN-02 parity).

### WR-06: `test_thresholds_simultaneous_and` does not test the AND (carried forward)

**File:** `tests/test_eval.py:570-587`
**Issue:** Body still reuses `_locked_score_run` and then asserts a tautology of `_measure`. The `>=` on strings is still lexicographic. A constructed 100% coverage / 50% exactness case is still never asserted, so a regression that ORs the thresholds would not fail this test.

**Fix:** Plant N gold fields with known exact/miss counts so coverage ≥ 0.80 and exactness < 0.98, assert `status == "below_threshold"`, and compare with `Decimal(...)`.

### WR-07: `_first_status_object` treats any `status` key as the D-10 envelope (carried forward)

**File:** `src/kcs_core/eval.py:1804-1816`, `src/kcs_core/eval.py:1862-1864`
**Issue:** The forward-scan is `if "status" in candidate`. Confirmed previously at runtime: given `[{ToolName}, {label}, {status: locked, version: v}, {status: ok, data, errors}]`, the function returns the catalogue-shaped object, not the envelope. A real AGY step that inlines a catalog/score payload (both carry `status`) records the wrong envelope. AGY-02 cannot become `measured_pass` from this today (`_host_log_row` never promotes), so this is evidence corruption rather than a fabricated D-10 pass — but the extract is the host's own call record, and a later reader of `envelope.status` will see a lie. `test_host_log_scans_forward_for_status` only plants a non-status object between call and envelope.

**Fix:** Require a D-10 envelope shape, not a bare `status` key:

```python
_ENVELOPE_STATUSES = {"ok", "error", "paused", "blocked"}

def _first_status_object(objects, start):
    for candidate in objects[start:]:
        if (
            isinstance(candidate, dict)
            and candidate.get("status") in _ENVELOPE_STATUSES
            and "errors" in candidate
            and "checkpoints" in candidate
        ):
            return candidate
    return None
```

Test: insert `{"status": "locked", "version": "v"}` between the call object and the envelope; assert the row's envelope is the `ok` one.

### WR-08: `evidence_links` still omits `eval/parity.json` after it became the RUN-02 source of truth (carried forward)

**File:** `src/kcs_core/eval.py:2096-2103`
**Issue:** D-07 is "every local artefact this run's acceptance rests on, with its sha256". 13-11 made `run/eval/parity.json` the artefact the D-10 RUN-02 cell is derived from. `EVIDENCE_ARTEFACTS` still lists catalog, gold, scores, host_log, and the report pair — not parity. A report that prints RUN-02 `measured_pass` does not give the engineer a hash of the table that decided it. 13-12 did not close this; empty comparisons now unlink the file, but a real agree still has no evidence link.

**Fix:** Add `("eval/parity.json", "parity")` to `EVIDENCE_ARTEFACTS`. Extend `test_evidence_links_hash_match` to require that kind once the file exists.

## Info

### IN-01: `CATALOG_LABELS` comment contradicts the mapping (carried forward)

**File:** `src/kcs_core/eval.py:56-63`
**Issue:** Comment still says `locked` maps to `measured_pass` "only once a real score exists". The dict still always maps `locked` → `measured_pass`, and `test_unresolved_predicate_d10_status_from_scores_and_reference` still asserts that without a score.

**Fix:** Rewrite the comment to: EVAL-01 `measured_pass` means the catalogue is locked; EVAL-02 is the score cell.

### IN-03: Host-log brace scanner does not ignore braces inside JSON strings (carried forward)

**File:** `src/kcs_core/eval.py:1766-1801`
**Issue:** `_balanced_end` still counts every `{` / `}`. A tool argument containing a brace desynchronizes the scan. The artefact is labelled `printable_string_not_schema_stable`, so this is disclosed, but a real AGY payload with nested JSON in `Arguments` can still drop or splice rows. Now that the extract is a D-10 input (even as `pending_host_evidence`), a spliced row is a corrupted AGY-02 evidence file.

**Fix:** Parse with a scanner that skips quoted strings, or extract only objects that have `tool`/`ToolName` and then take the next D-10 envelope (WR-07).

### IN-04: New grid test does not lock hold-out inherit by itself

**File:** `tests/test_eval.py:1589-1648`, `tests/test_eval.py:527-548`
**Issue:** `test_score_grid_cell_without_source_is_not_holdout` plants an outsider grid whose cells have no `source`, plus a sourceless field proposal. Pre-patch that fails (sourceless extras kept). Post-patch it passes if **either** inherit copies the outsider path and the hold-out filter drops it, **or** inherit is a no-op and omit-sourceless drops the cell. It does not assert that a hold-out grid cell's scored locator gained `grid.source`.

Hold-out inherit is actually locked by the modified `test_group_split_vector_vs_raster`: the cell locator is still `{page, bbox}` only, the grid now carries the recorded hold-out `source`, and `scan["table"]["n_records"] == 1`. Omit-without-inherit would make that count 0. Do not "simplify" that fixture by putting `source` on the cell locator, or inherit can regress while both new 13-13 names stay green.

**Fix:** Keep the raster fixture cell sourceless, or add one assert on the hold-out table record's `locator["source"]` / `extractor_original.locator["source"]`.

---

_Reviewed: 2026-09-20T11:45:56Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
