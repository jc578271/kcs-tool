---
phase: 13-independent-acceptance-and-agy-e2e
reviewed: 2026-09-20T18:40:00Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - src/kcs_cli/main.py
  - src/kcs_core/culvert.py
  - src/kcs_core/culvert_reconcile.py
  - src/kcs_core/eval.py
  - src/kcs_core/ops.py
  - src/kcs_core/profile.py
  - src/kcs_core/takeoff.py
  - src/kcs_mcp/server.py
  - tests/test_eval.py
  - tests/test_kcs_mcp.py
findings:
  critical: 2
  warning: 6
  info: 3
  total: 11
status: issues_found
---

# Phase 13: Code Review Report

**Reviewed:** 2026-09-20T18:40:00Z
**Depth:** standard
**Files Reviewed:** 10
**Status:** issues_found

## Summary

Phase 13 adds the independent-acceptance core (`kcs_core.eval`), three-driver eval ops, and the extracted `validate_human_evidence` guard. The human-evidence rule itself is **not loosened**: the checks moved verbatim into one function; `official_provenance` still calls it; MCP `eval_lock` does not take a caller-typed evidence argument and only stores what `_elicited_evidence` observed. Culvert/takeoff/reconcile diffs in this range are passthrough of that same block.

The eval scorer and the D-10 report, however, do not implement the workflow they sit on. `designate_sources` seeds `f-N` gold rows and refuses to copy hold-out bytes into `run.json`; `score()` then reads **every** persisted culvert proposal/grid in the run and matches only by `evidence_id == field_id`. Real extractor ids are `{sha[:8]}-p{page}-{n}`. Unmatched development-set readings become `extra_proposal` and can force overall `cannot_score`. Gold-vs-extractor comparison also uses snapshot `value`, which is `None` for non-numeric tokens. AGY-02/RUN-02 artefacts are written (or computed) but the D-10 table never derives those two cells.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Scorer judges the whole run's proposals, not the locked hold-out, and cannot match real extractor ids

**File:** `src/kcs_core/eval.py:900-912`, `src/kcs_core/eval.py:915-941`, `src/kcs_core/eval.py:1080-1095`, `src/kcs_core/eval.py:1262-1329`, `src/kcs_core/eval.py:430-483`
**Issue:** `score()` loads every `culvert/proposals/*.json` and `culvert/grids/*.json` in the run. Matching is field-id equality (`evidence_id` / grid cell id vs gold `field_id`) then structured-locator rect. The designate path this module also owns seeds one gold field per source as `f-1`, `f-2`, … and records hold-out paths on the catalogue only (hashed, never copied, never a `run.json` source). Culvert proposals use ids like `{sha[:8]}-p{page}-{n}`. Ingested gold locators are strings (`"path | page N | region"`), so `_locator_rect` is empty and the rect fallback never fires.

Consequences on a real run (KM122 already extracted as development provenance, plus a locked independent hold-out):

1. Every real proposal is `extra_proposal`. Every gold field is uncovered. Exactness is 0 / n_readings; coverage is 0.
2. Unmatched **label** readings default to group `vector` (`_group_of` line 1053). `scored_groups` includes any group that has records even when it has **no gold** (line 1321). A vector extras pile with `n_gold == 0` is `cannot_score`, and overall status becomes `cannot_score` even if the scan hold-out group would have passed.
3. Tests hide this by planting `evidence_id` equal to `f-1` / `f-2` (`tests/test_eval.py:448-467`). That identity does not exist on the designate → extract path.

**Fix:** Restrict readings to designated hold-out sources (catalogue `sources[].path`, compared via `_source_key`). Do not put unmatched non-hold-out readings into a group and do not let a gold-empty extras group vote on overall status. Match gold to readings by source + page + region / structured locator (or seed catalogue `field_id` from the extractor evidence id the engineer is answering). Keep `extra_proposal` only for unmatched readings **on the hold-out**.

```python
holdout = {_source_key(s.get("path")) for s in catalog.get("sources") or []}

def _reading_source(reading: dict) -> str:
    loc = reading.get("locator") or {}
    return _source_key(loc.get("source") if isinstance(loc, dict) else "")

readings = [
    r for r in _field_readings(run_dir) + _grid_readings(run_dir)
    if _reading_source(r) in holdout
]
# scored_groups: only groups with gold_by_group[group]
scored_groups = [g for g in GROUPS if gold_by_group[g]]
```

### CR-02: Label (and any non-numeric) gold always mismatches — comparison uses snapshot `value`, not the judged `raw`

**File:** `src/kcs_core/eval.py:858-877`, `src/kcs_core/eval.py:1117-1118`, `src/kcs_core/eval.py:1125-1148`
**Issue:** `_record_of` treats `extractor_original.raw` as the scored reading (`"reading": snapshot["raw"]`). `_mismatch_class` instead compares `field["value"]` to `reading["reading"]["value"]`. Culvert snapshots set `value` only via `_decimal_str(raw)`, which is `None` for a non-numeric token (`src/kcs_core/culvert.py:92-100`, `242-245`). `_as_text(None)` is `""`, so `_same(gold_word, "")` is false and the class is always `"number"`.

EVAL-02 reports a `label` series. A correct word reading can never be `exact`. Numeric cells happen to work because `value` is a Decimal string.

**Fix:** Judge the same snapshot field the record already stores as `reading` — `raw` — and only use `value` when both sides are numeric.

```python
def _mismatch_class(reading: dict, field: dict) -> str | None:
    # unit / component / row_col unchanged ...
    snapshot = reading["reading"]
    judged = snapshot.get("value") or snapshot.get("raw")
    if not _same(field["value"], judged) and not _same(field["value"], snapshot.get("raw")):
        return "number"
    # locator check unchanged ...
```

## Warnings

### WR-01: D-10 AGY-02 and RUN-02 cells stay `not_measured` after the measurements exist

**File:** `src/kcs_core/eval.py:333-341`, `src/kcs_core/eval.py:45-54`, `src/kcs_core/ops.py:4176-4232`
**Issue:** `requirement_rows` derives EVAL-01/02/03 from artefacts, then hard-codes AGY-02 and RUN-02 as `not_measured` / "no measurement recorded yet". `extract_host_log` writes `run/eval/host_log.json` (and `evidence_links` hashes it). `op_eval_parity` computes a table but never persists it. `pending_host_evidence` is in `STATUS_LABELS` and is never assigned. A report written after a successful host-log extract still claims AGY-02 was not measured (D-10).

**Fix:** Derive AGY-02 from `host_log.json` (`measured_pass` or `pending_host_evidence` when the extract exists but has zero `call_mcp_tool` rows). Persist `parity_table` under `run/eval/parity.json` and derive RUN-02 from `match` / `diverging_step`. Leave `not_measured` only when the artefact is absent.

### WR-02: `write_region_image` can only clip a `run.json` source — independent hold-out is not one

**File:** `src/kcs_core/eval.py:1787-1804`, `src/kcs_core/pdfimg.py:74-95`
**Issue:** The helper opens the field's source through `require_recorded_source`, which refuses any path not in `run.json` sources[]. Designate explicitly does **not** register hold-out files as run sources (`eval.py:176-177`, `430-437`). The unit test plants a recorded source (`tests/test_eval.py:818-853`). `write_report` does not call this yet, but the public helper cannot render the documents EVAL-01 was built to score.

`require_recorded_source` also raises `PdfImgError`, not `EvalError`, so a future `write_report` caller that only catches `EvalError` will leak a different domain error.

**Fix:** Resolve the path against catalogue `sources[]` (re-hash, fail closed on mismatch) rather than `run.json`. Wrap `PdfImgError` as `EvalError`. Keep the "never open an unrecorded file" rule — the catalogue hash is the record.

### WR-03: Gold ingest turns Excel numeric cells into IEEE `float` strings

**File:** `src/kcs_core/eval.py:389-397`
**Issue:** `_text` claims "shortest string so a number typed in Excel never carries an IEEE float". Implementation: `str(int(value))` for `float.is_integer()`, else `repr(value)`. `repr(0.1 + 0.2)` is `'0.30000000000000004'`. Builtin `int()` on a float is also outside the Decimal rule for quantity-like gold answers. Those strings become locked gold and are compared with `_same`.

**Fix:**

```python
from decimal import Decimal

def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float, Decimal)):
        return format(Decimal(str(value)), "f")
    return str(value).strip()
```

### WR-04: Host-log sqlite URI is unquoted — `mode=ro` can be displaced

**File:** `src/kcs_core/eval.py:1606-1609`
**Issue:** `sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)` interpolates the path raw. A path containing `?` or `#` (or needing percent-encoding for spaces) changes URI parse. `mode=ro` is the AGY-02 safety property; a query-string collision can drop it. Tests use space-free `tmp_path` files, so this is untested on the real AGY store path class.

**Fix:** Percent-encode the path (or use `Path.as_uri()` and append `?mode=ro`). Alternatively connect by filesystem path and `PRAGMA query_only = ON` immediately.

```python
from urllib.parse import quote
uri = f"file:{quote(db.resolve().as_posix())}?mode=ro"
conn = sqlite3.connect(uri, uri=True)
```

### WR-05: CLI catalogue lock records no `human_evidence` (honest default skipped)

**File:** `src/kcs_core/eval.py:706-730`, `src/kcs_cli/main.py:549-550`, `src/kcs_core/ops.py:3992-4027`
**Issue:** `official_provenance` always writes `{"mechanism": "agent_param", "human_confirmed": False}` when the caller passes `None`. `lock_catalog` is the new human-decision recorder and only stores evidence when `human_evidence is not None`. CLI `op_eval_lock(args.run, args.reviewer)` passes nothing, so a CLI-locked `catalog.json` has no D-05 block at all. MCP always writes one (`_elicited_evidence`). The guard is not bypassed (MCP does not accept a caller-typed blob; unbacked `human_confirmed=True` still raises), but the artefact does not honestly record that the CLI lock was agent_param.

**Fix:** Default the same block `official_provenance` uses, after `validate_human_evidence`:

```python
if human_evidence is None:
    human_evidence = {"mechanism": "agent_param", "human_confirmed": False}
validate_human_evidence(human_evidence)
payload["human_evidence"] = human_evidence
```

Keep stripping it from the **envelope** in `op_eval_lock` (RUN-02 parity).

### WR-06: `test_thresholds_simultaneous_and` does not test the AND, and compares Decimal strings lexicographically

**File:** `tests/test_eval.py:568-585`
**Issue:** The docstring says coverage can pass while exactness fails. The body reuses `_locked_score_run` and then:

```python
if group["status"] == "measured_pass":
    assert group["exactness"] >= "0.98" and group["coverage"] >= "0.80"
else:
    assert group["status"] in {"below_threshold", "cannot_score"}
```

That is implied by `_measure` itself (tautology). The `>=` on strings is lexicographic (`"10" >= "9"` is false; `"0.9" >= "0.98"` is false). A constructed 100% coverage / 50% exactness case is never asserted, so a regression that ORs the thresholds would not fail this test.

**Fix:** Plant N gold fields with known exact/miss counts so coverage ≥ 0.80 and exactness < 0.98, assert `status == "below_threshold"`, and compare with `Decimal(...)`.

## Info

### IN-01: `CATALOG_LABELS` comment contradicts the mapping (contract is lock → EVAL-01 `measured_pass`)

**File:** `src/kcs_core/eval.py:56-63`
**Issue:** The comment says `locked` maps to `measured_pass` "only once a real score exists (13-03/13-04 own that refinement)". The dict always maps `locked` → `measured_pass`, and `test_unresolved_predicate_d10_status_from_scores_and_reference` asserts that without a score. 13-01 documented this as EVAL-01 vocabulary (catalogue locked ≠ EVAL-02 scored). The comment is stale and will mislead the next edit into "fixing" a contract.

**Fix:** Rewrite the comment to: EVAL-01 `measured_pass` means the catalogue is locked; EVAL-02 is the score cell.

### IN-02: CLI `--gold-sheet` help says the flag "needs --output"; `--output` is optional

**File:** `src/kcs_cli/main.py:1418-1427`
**Issue:** Help text requires `--output`; `write_gold_sheet` defaults to `run/eval/gold.xlsx`. Same shape as the MCP tool.

**Fix:** Drop "needs --output" or say "defaults to run/eval/gold.xlsx".

### IN-03: Host-log brace scanner does not ignore braces inside JSON strings

**File:** `src/kcs_core/eval.py:1548-1583`
**Issue:** `_balanced_end` counts every `{` / `}`. A tool argument containing a brace desynchronizes the scan. The artefact is labelled `printable_string_not_schema_stable`, so this is disclosed, but a real AGY payload with nested JSON in `Arguments` can drop or splice rows.

**Fix:** When this extract is next trusted for a D-10 cell (WR-01), parse with a JSON scanner that skips quoted strings, or extract only objects that have `tool`/`ToolName`.

---

_Reviewed: 2026-09-20T18:40:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
