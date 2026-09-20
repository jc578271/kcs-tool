---
phase: 13-independent-acceptance-and-agy-e2e
reviewed: 2026-09-20T09:39:54Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/kcs_core/eval.py
  - src/kcs_core/ops.py
  - tests/test_eval.py
findings:
  critical: 2
  warning: 7
  info: 2
  total: 11
status: issues_found
---

# Phase 13: Code Review Report

**Reviewed:** 2026-09-20T09:39:54Z
**Depth:** standard
**Files Reviewed:** 3
**Status:** issues_found

## Summary

Incremental review of the 13-11 delta (`eval.py` +266, `ops.py` +14, `test_eval.py` +401) against current `src/kcs_core/eval.py`, `src/kcs_core/ops.py`, and `tests/test_eval.py`. Prior report at `861f8f4` had `critical: 2, warning: 6, info: 3`.

13-11 did close two of those. **CR-02 is fixed:** `_judged_text` judges snapshot `raw` unless both the gold answer and the snapshot `value` are numbers. **WR-01 is fixed:** AGY-02 is derived from `run/eval/host_log.json` as `pending_host_evidence` (never `measured_pass`), RUN-02 from persisted `parity.json`, and `op_eval_parity` writes that file.

What 13-11 did not close is the scoring instrument on the path this module actually owns. The new source+page matcher and hold-out filter are real, but they are dead on designate-seeded gold (page left blank on purpose) and on every real culvert grid (cell locators have no `source`). The new D-10 RUN-02 cell then introduces a fabricated pass: `parity_table([], [])` is `match: true` / `n_steps: 0`, `_parity_row` prints `measured_pass`.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Scorer still cannot match the designate → extract path, and still scores every real grid (carried forward)

**File:** `src/kcs_core/eval.py:476-497`, `src/kcs_core/eval.py:1023-1029`, `src/kcs_core/eval.py:1047-1072`, `src/kcs_core/eval.py:1232-1253`, `src/kcs_core/eval.py:1452-1457`
**Issue:** 13-11 addressed the original CR-01 in the tests, not on the artefacts this module produces.

What is fixed: field proposals that carry `locator.source` are dropped when that path is not a hold-out (`_reading_is_holdout`); gold-empty groups no longer vote on overall status; `_match_by_source_page` exists; `_judged_text` is CR-02. `test_score_matches_real_extractor_id` / `test_score_ignores_non_holdout_sources` / `test_score_groups_without_gold_do_not_vote` go green.

What still reproduces:

1. **Gold page is blank by design, and the new matcher requires it.** `_seed_region` sets `page: None` because "the tool has not opened the document here". `write_gold_sheet` writes that empty identity column. `_lock_blockers` only requires a non-empty `value`. `_match_by_source_page` returns `None` when `page` is missing on either side (`if not source or not page: return None`, then gold `"" == "1"`). Field-id equality still fails (`f-1` vs `{sha[:8]}-p{page}-{n}`). Ingested gold locators are strings, so the rect fallback still never fires. On the designate → extract → lock → score path every real proposal is `extra_proposal` and every gold field is uncovered. The 13-08 fixture hides this by planting `"page": "1"` on gold (`tests/test_eval.py:1232`).

2. **Real grid cells have no `source` on the locator, so the hold-out filter keeps them and the matcher cannot pair them.** `culvert.propose_grid` / `propose_grid_ocr` write `"source"` on the **grid** record and `locator: {space, page, bbox}` on each **cell** — no `source`. `_grid_readings` copies `region_id` and `preview_png` but not `grid["source"]`. `_reading_is_holdout` then does `return not source or source in holdout`, so every sourceless table cell in the run — including KM122 development grids — is scored. They default to group `scan` (`_group_of`). They cannot match gold via source+page (no source). They become `extra_proposal` and enter the exactness denominator of any scan group that has gold. The new ignore-non-holdout test only plants a **field** proposal with `locator.source` set; `test_group_split_vector_vs_raster` plants a cell locator with no source, which is the real shape, and never asserts it was filtered or matched.

The original "tests hide this by planting `evidence_id == f-1`" coincidence moved: they now plant matching pages and (in the one hold-out test) a source on the cell locator. Real `propose_fields` locators do have `source`; real `propose_grid` cell locators do not.

**Fix:** Copy grid-level source/page onto every cell locator before scoring; fail closed on an unattributable reading; treat a blank gold page as "this source" rather than "no match".

```python
def _reading_is_holdout(reading: dict, holdout: set[str]) -> bool:
    source = _reading_source_key(reading)
    return bool(source) and source in holdout  # unattributable is not hold-out


def _grid_readings(run_dir: Path) -> list[dict]:
    # inside the cell loop, before _reading(...):
    loc = dict(record.get("locator") or {})
    if grid.get("source") and not loc.get("source"):
        loc["source"] = grid["source"]
    if loc.get("page") is None and grid.get("page") is not None:
        loc["page"] = grid["page"]
    record["locator"] = loc
    snapshot = record.get("extractor_original")
    if isinstance(snapshot, dict):
        snap_loc = dict(snapshot.get("locator") or loc)
        if grid.get("source") and not snap_loc.get("source"):
            snap_loc["source"] = grid["source"]
        snapshot["locator"] = snap_loc


def _match_by_source_page(reading, locator, fields):
    source = _source_key(locator.get("source"))
    if not source:
        return None
    page = _as_text(locator.get("page")).strip()
    candidates = [f for f in fields if _source_key(f["source"]) == source]
    if page:
        paged = [
            f for f in candidates
            if _as_text(f["page"]).strip() in ("", page)
        ]
        if paged:
            candidates = paged
    if len(candidates) == 1:
        return candidates[0]
    region = _as_text(reading["region_id"]).strip()
    narrowed = [
        f for f in candidates
        if region and _as_text(f["region"]).strip() == region
    ]
    return narrowed[0] if len(narrowed) == 1 else None
```

Add two tests that do **not** plant page-on-gold or source-on-cell: one designate-style gold row (`page` empty, `field_id="f-1"`) beside a `{sha[:8]}-p1-1` proposal; one real `propose_grid` cell locator (no `source`) from a non-hold-out path, asserting it is absent from `records` and `errors`.

### CR-03: Empty (or vacant) step lists persist as RUN-02 `measured_pass`

**File:** `src/kcs_core/eval.py:1892-1924`, `src/kcs_core/eval.py:376-412`, `src/kcs_core/ops.py:4197-4223`
**Issue:** `parity_table([], [])` returns `{"match": True, "n_steps": 0, "diverging_step": None, "steps": []}`. Confirmed at runtime. `op_eval_parity` treats a missing file as pause-and-write-nothing, but a present file that loads as `[]`, `{}`, `false`, `0`, or `""` is not `None`: `list(left or [])` becomes `[]`, the table is persisted, and `_parity_row` does `if table.get("match"):` → **`measured_pass`**. Evidence text becomes `"0 step(s) agree between the cli and mcp drivers"`.

That is a D-10 pass with no compared command. The `parity_table` docstring still says "two empty lists agree"; that was written before RUN-02 was derived from this artefact. Combining them fabricates acceptance. `test_requirement_rows_run02_from_parity` only covers a 2-step diverge then a 2-step agree.

`_parity_row` also accepts any truthy `match` (the JSON boolean is fine; a hand-planted `{"match": true}` without steps is also `measured_pass`).

**Fix:** Do not persist a comparison that compared nothing, and do not let `n_steps == 0` print `measured_pass`.

```python
# eval._parity_row
if not isinstance(table, dict):
    return {..., "status": "not_measured", ...}
try:
    n_steps = int(table.get("n_steps") or 0)
except (TypeError, ValueError):
    n_steps = 0
if n_steps <= 0:
    return {
        "id": "RUN-02",
        "status": "not_measured",
        "evidence": "run/eval/parity.json compared 0 steps",
        "blockers": ["-"],
    }
if table.get("match") is True:
    ...

# ops.op_eval_parity, after the missing-file check
cli, mcp = lists["cli"], lists["mcp"]
if not isinstance(cli, list) or not isinstance(mcp, list) or not cli or not mcp:
    return envelope(
        "paused",
        data={"match": False, "diverging_step": None, "n_steps": 0, "steps": []},
        checkpoints=["no steps to compare (RUN-02, D-08)"],
    )
```

Test: write `cli_steps.json` / `mcp_steps.json` as `[]`, call `op_eval_parity`, assert no `parity.json` (or `n_steps == 0` is not `measured_pass` in `requirement_rows`).

## Warnings

### WR-02: `write_region_image` can only clip a `run.json` source — independent hold-out is not one (carried forward)

**File:** `src/kcs_core/eval.py:1993-2010`
**Issue:** Still opens the field's source through `require_recorded_source`, which refuses any path not in `run.json` `sources[]`. `designate_sources` still hashes hold-out files onto the catalogue only and never registers them as run sources. The unit test still plants a recorded source. `PdfImgError` is still not wrapped as `EvalError`.

**Fix:** Resolve against catalogue `sources[]` (re-hash, fail closed on mismatch). Wrap `PdfImgError` as `EvalError`. Keep the "never open an unrecorded file" rule — the catalogue hash is the record.

### WR-03: Gold ingest turns Excel numeric cells into IEEE `float` strings (carried forward)

**File:** `src/kcs_core/eval.py:459-467`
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

**File:** `src/kcs_core/eval.py:1801`
**Issue:** Still `sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)`. A path containing `?` or `#` (or needing percent-encoding) changes URI parse. `mode=ro` is the AGY-02 safety property. Tests still use space-free `tmp_path` files.

**Fix:** Percent-encode the path, or connect by filesystem path and `PRAGMA query_only = ON` immediately.

```python
from urllib.parse import quote
uri = f"file:{quote(db.resolve().as_posix())}?mode=ro"
conn = sqlite3.connect(uri, uri=True)
```

### WR-05: CLI catalogue lock records no `human_evidence` (carried forward)

**File:** `src/kcs_core/eval.py:776-800`, `src/kcs_core/ops.py:3992-4026`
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

**File:** `tests/test_eval.py:568-585`
**Issue:** Body still reuses `_locked_score_run` and then asserts a tautology of `_measure`. The `>=` on strings is still lexicographic. A constructed 100% coverage / 50% exactness case is still never asserted, so a regression that ORs the thresholds would not fail this test.

**Fix:** Plant N gold fields with known exact/miss counts so coverage ≥ 0.80 and exactness < 0.98, assert `status == "below_threshold"`, and compare with `Decimal(...)`.

### WR-07: `_first_status_object` treats any `status` key as the D-10 envelope

**File:** `src/kcs_core/eval.py:1760-1771`, `src/kcs_core/eval.py:1818-1820`
**Issue:** The forward-scan is `if "status" in candidate`. Confirmed at runtime: given `[{ToolName}, {label}, {status: locked, version: v}, {status: ok, data, errors}]`, the function returns the catalogue-shaped object, not the envelope. A real AGY step that inlines a catalog/score payload (both carry `status`) records the wrong envelope. AGY-02 cannot become `measured_pass` from this today (`_host_log_row` never promotes), so this is evidence corruption rather than a fabricated D-10 pass — but the extract is the host's own call record, and a later reader of `envelope.status` will see a lie. `test_host_log_scans_forward_for_status` only plants a non-status object between call and envelope.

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

### WR-08: `evidence_links` still omits `eval/parity.json` after it became the RUN-02 source of truth

**File:** `src/kcs_core/eval.py:2051-2058`
**Issue:** D-07 is "every local artefact this run's acceptance rests on, with its sha256". 13-11 made `run/eval/parity.json` the artefact the D-10 RUN-02 cell is derived from. `EVIDENCE_ARTEFACTS` lists catalog, gold, scores, host_log, and the report pair — not parity. A report that prints RUN-02 `measured_pass` does not give the engineer a hash of the table that decided it.

**Fix:** Add `("eval/parity.json", "parity")` to `EVIDENCE_ARTEFACTS`. Extend `test_evidence_links_hash_match` to require that kind once the file exists.

## Info

### IN-01: `CATALOG_LABELS` comment contradicts the mapping (carried forward)

**File:** `src/kcs_core/eval.py:56-63`
**Issue:** Comment still says `locked` maps to `measured_pass` "only once a real score exists". The dict still always maps `locked` → `measured_pass`, and `test_unresolved_predicate_d10_status_from_scores_and_reference` still asserts that without a score.

**Fix:** Rewrite the comment to: EVAL-01 `measured_pass` means the catalogue is locked; EVAL-02 is the score cell.

### IN-03: Host-log brace scanner does not ignore braces inside JSON strings (carried forward)

**File:** `src/kcs_core/eval.py:1722-1757`
**Issue:** `_balanced_end` still counts every `{` / `}`. A tool argument containing a brace desynchronizes the scan. The artefact is labelled `printable_string_not_schema_stable`, so this is disclosed, but a real AGY payload with nested JSON in `Arguments` can still drop or splice rows. Now that the extract is a D-10 input (even as `pending_host_evidence`), a spliced row is a corrupted AGY-02 evidence file.

**Fix:** Parse with a scanner that skips quoted strings, or extract only objects that have `tool`/`ToolName` and then take the next D-10 envelope (WR-07).

## Prior findings outside this scope (not re-verified)

- **IN-02** (`src/kcs_cli/main.py:1418-1427`): CLI `--gold-sheet` help says the flag "needs --output" while `--output` is optional. Not in this file list.

CR-02 and WR-01 from the `861f8f4` report are **not** carried forward; 13-11 fixed them (see Summary).

---

_Reviewed: 2026-09-20T09:39:54Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
