---
phase: 12-reconciliation-and-controlled-outputs
reviewed: 2026-09-18T16:10:18Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/kcs_core/culvert_output.py
  - tests/test_culvert_output.py
findings:
  critical: 0
  warning: 4
  info: 4
  total: 8
status: issues_found
---

# Phase 12: Code Review Report

**Reviewed:** 2026-09-18T16:10:18Z
**Depth:** standard
**Files Reviewed:** 2
**Status:** issues_found

## Summary

Incremental re-review of plan 12-09 (the stale purchase-rule gate that closes
CR-02). Diff base `7134236` (the previous phase-12 review). Scope is the two
files 12-09 changed: `src/kcs_core/culvert_output.py` (+47/−14) and
`tests/test_culvert_output.py` (+191/−3).

12-09 threads the currently-approved purchase rule table into the shared helper
`_purchase_unsettled(purchase, current_table)` (`culvert_output.py:1097-1155`),
called from `draft_blockers` (`:1180`) and `official_blockers` (`:1287`). When
`current_table` is a dict, every persisted `ok` row whose `rule_id` is missing
from that table **or** whose `PURCHASE_DECISION_FIELDS` disagree is unsettled.
When `current_table` is `None` the field loop is skipped entirely — the 12-08
pending/status sentences are untouched, and `official_blockers` keeps its own
is-None reason (`:1272-1278`) instead of duplicating it inside the helper.

**CR-02 is closed.** The new body `test_doc07_driver_path_stale_purchase_rule`
(`tests/test_culvert_output.py:1063-1197`) is a real pin of the pre-fix hole, not
a tautology: after `compute_purchase` under a full p1 (`status ok`, `pending []`,
`waste_pct "10"`, `purchase_qty "2"`), the same `rule_id` is re-approved with
`waste_pct "0"` and purchase.json is left unrewritten. On the pre-12-09 helper
(artefact-only `status`/`pending`) `draft_blockers` would be empty, the build
would return `ok`/`draft False`, and the first assert at `:1170` would fail.
Both legs are in the body: build stays `paused`/`draft True` with a DRAFT
purchase stem and a "different purchase rule table" reason (`:1169-1176`);
release stays `paused`, writes no accepted `export.json`, and writes no
`culvert_release` row (`:1189-1197`).

The two widened p1 fixtures in `_driver_run` (`:399-412`) and `_releasable_run`
(`:317-330`) are legitimate: they now carry the same `PURCHASE_DECISION_FIELDS`
values `_purchase_ok` already writes, so the settled 12-07 path still
string-compares equal. No 12-07 assertion was inverted. (The sentinel body at
`:1004-1017` was widened too, contrary to the plan's "do not rewrite" clause;
that loop does not fire there — no `ok` purchase row — so 12-08 is not
neutralised.) `promote_set` still calls `official_blockers(run_dir, export_id)`
with the default token requirement (`:1339`); `op_culvert_output_build` still
takes `draft` from `draft_blockers`.

No new critical. Prior WR-01, WR-02, WR-05 remain open in these files (12-09
did not claim them). One new warning in the 12-09 compare itself (WR-06).

### Prior findings (12-REVIEW at 7134236)

| ID | 12-09 status | Evidence |
|----|--------------|----------|
| CR-02 (`_purchase_unsettled` settles from the purchase artefact alone; a re-approved rule with different decision fields still built non-DRAFT and promoted OFFICIAL) | **Closed** | Helper takes `current_table` (`culvert_output.py:1097-1155`). `rule is not None and all(fields agree)` is the only continue — missing `rule_id` and field disagreement both append the recompute reason (`:1142-1154`). `draft_blockers` fetches via `approved_rule` (`:1180`); `official_blockers` binds the payload once, keeps the is-None sentence, and passes the same object (`:1272-1287`). `test_doc07_driver_path_stale_purchase_rule` (`:1063-1197`) would be RED on the pre-12-09 helper at the build assert (`:1170`). |
| WR-01 (PDF export not all-or-nothing) | **Open, unrelated** | `culvert_output.py:784-810` byte-identical to the reviewed revision. |
| WR-02 (`content_check` DRAFT is oddHeader-only) | **Open, unrelated** | `culvert_output.py:867-871` byte-identical. |
| WR-05 (`_purchase_unsettled` reports every pending group twice on real `compute_purchase` output) | **Open, out of 12-09** | Concatenation at `:1121` unchanged. 12-09's field loop walks `ok` rows only, so it does not add a third copy of the pending reason. |
| IN-02 (12-08 test cannot isolate `official_blockers`) | **Open, inherited by the new test** | See IN-02 below. |
| IN-03 (`build_purchase_workbook` third draft predicate) | **Open, unrelated** | `:721-722` still `draft = bool(pending)`. |
| IN-04 (dead `or` fallback in `promote_set`) | **Open, unrelated** | `:1369-1371` unchanged (line shift only). |

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: PDF export is still not all-or-nothing (prior WR-02, still open)

**File:** `src/kcs_core/culvert_output.py:784-810`, `src/kcs_core/ops.py:3675-3682`
**Issue:** Unchanged by 12-09 and still reachable. `export_workbooks_pdf` writes each PDF in place and refuses any path that already exists; `record_export` of the PDF hashes runs only after the loop, and `op_culvert_output_export` runs `content_check` after that. A quantity PDF that lands while the purchase conversion or its content check fails leaves the exported PDF on disk with an `error` envelope; the retry then hits "pdf already exists". `promote_set` rmtree's on failure (`:1396-1398`); the export half does not.
**Fix:** Convert to temp names, `content_check` the temps, then rename and `record_export`. On any failure delete only the temps this call wrote and leave the recorded set as it was.

### WR-02: `content_check` still classifies DRAFT from `oddHeader` only (prior WR-05, still open)

**File:** `src/kcs_core/culvert_output.py:32-35`, `:251-253`, `:867-871`
**Issue:** Unchanged by 12-09. The writer puts DRAFT on the banner row **and** `oddHeader` so a host that drops one still prints the other, but the checker reads only `oddHeader.center.text`. A workbook that still carries `DRAFT — còn dòng chưa giải…` in row 1 with a stripped page header is classified non-draft: the PDF is not required to carry `DRAFT`, `header_row` is 1 instead of 2, and `official_blockers` can treat the set as releasable if `export.json` also says `draft: false`.
**Fix:** Treat the workbook as draft when either marker is present and still require the PDF to carry `DRAFT` in that case:

```python
draft = any(
    "DRAFT" in (wb[name].oddHeader.center.text or "")
    or (wb[name].cell(1, 1).value and "DRAFT" in str(wb[name].cell(1, 1).value))
    for name in wb.sheetnames
)
```

### WR-05: `_purchase_unsettled` reports every pending group twice on real `compute_purchase` output (still open)

**File:** `src/kcs_core/culvert_output.py:1121-1130`
**Issue:** Unchanged by 12-09. `compute_purchase` builds `pending` as a filtered view of the same list persisted as `rows` (`culvert_reconcile.py:865`), so `rows + pending` emits one identical reason per pending demand row plus the file-level `status` reason. `len(blockers)` is printed as "N culvert condition(s) unresolved". The new field loop does not walk pending rows, so 12-09 does not make this worse. Fail-closed — warning, not critical.
**Fix:** Walk the union by identity, not by concatenation:

```python
seen: set[int] = set()
for row in list(purchase.get("rows") or []) + list(purchase.get("pending") or []):
    if not isinstance(row, dict) or id(row) in seen:
        continue
    seen.add(id(row))
    if str(row.get("status") or "") == "ok":
        continue
    ...
```

### WR-06: Field compare treats numeric `0` as missing, so a grounded 0 % waste never string-equals the persisted `"0"`

**File:** `src/kcs_core/culvert_output.py:1143-1145`
**Issue:** New with 12-09. The stale check is `str(row.get(field) or "") == str(rule.get(field) or "")`. `or ""` is a falsy test, not a None test. JSON `waste_pct: 0` (legal — D-07 forbids *defaulting* a missing waste to 0 %, not *recording* an explicit 0 %) is falsy, so the rule side becomes `""`. `compute_purchase` persists `str(Decimal(0))` → `"0"`. `"0" != ""` → the row is flagged stale.

Recompute does not clear it: the artefact is rewritten to `"0"` again, the rule table still holds int `0`, and the gate still disagrees. The reason text tells the engineer to `kcs culvert --purchase-compute`, which cannot make the set leave DRAFT. `--rules` is `json.loads`'d (`ops.py:2352-2359`) and persisted as given (`takeoff.propose_rule`), so a number `0` is a documented input shape, not a fixture-only curiosity. Fail-closed (will not promote a wrong number) but it deadlocks a valid 0 % table.

The CR-02 body uses the string `"0"`, so this path is untested.
**Fix:** Compare None-as-empty, not falsy-as-empty:

```python
def _as_text(value) -> str:
    return "" if value is None else str(value)

if rule is not None and all(
    _as_text(row.get(field)) == _as_text(rule.get(field))
    for field in PURCHASE_DECISION_FIELDS
):
    continue
```

## Info

### IN-02: Neither driver-path test isolates the `official_blockers` half of the helper

**File:** `tests/test_culvert_output.py:1041-1060` (12-08 sentinel), `:1178-1197` (12-09 stale-rule)
**Issue:** Both bodies `record_export(..., draft=bool(built["data"]["draft"]))` after a DRAFT build, so release is already refused by "the staged set is a DRAFT set" (`culvert_output.py:1267-1271`) even if `_purchase_unsettled` were dropped from `official_blockers`. The 12-09 build assert (`:1170`) *does* pin `draft_blockers` — on pre-12-09 code it fails. The release assert (`:1190`) does not pin the official half. Production is correct today (`official_blockers` still calls the helper at `:1287` and does not return early on `manifest["draft"]`), but a later edit that unthreads `current_table` from only the official caller would stay green.
**Fix:** After recording the PDFs, assert the helper reason through `official_blockers` with the manifest `draft` flag cleared (or pass `draft=False` into a direct `official_blockers` call on a copy of the staged set) so the DRAFT-set short-circuit cannot answer for the field compare.

### IN-03: `build_purchase_workbook` keeps a third, weaker copy of the draft predicate

**File:** `src/kcs_core/culvert_output.py:721-722`
**Issue:** Unchanged. Default remains `draft = bool(pending)` — neither file-level `status`, nor `rows`, nor the new current-table compare. Not reachable through `op_culvert_output_build` (always passes an explicit `draft`). Drift risk now that the helper owns three reasons the writer does not.
**Fix:** `if draft is None: draft = bool(_purchase_unsettled(payload, approved_rule(run_dir, "purchase")))`.

### IN-04: Dead `or` fallback in `promote_set`'s audit-draft message

**File:** `src/kcs_core/culvert_output.py:1369-1371`
**Issue:** `"…OFFICIAL set: " + "; ".join(pack.get("checkpoints") or []) or "no reason recorded"` binds as `(prefix + join) or "no reason recorded"`; `prefix` is a non-empty literal, so the fallback never fires.
**Fix:**

```python
+ ("; ".join(pack.get("checkpoints") or []) or "no reason recorded")
```

### IN-05: `rule_id` absent is implemented but not pinned; material/unit are not in the compare

**File:** `src/kcs_core/culvert_output.py:1142-1154`, `tests/test_culvert_output.py:1063-1197`
**Issue:** The continue is `rule is not None and all(fields agree)`, so a persisted `ok` row whose `rule_id` is gone from the current table *is* unsettled — that branch has no test. The new body only retargets `waste_pct` on the same `rule_id`. `PURCHASE_DECISION_FIELDS` also omits `material`/`unit` (the keys `compute_purchase` matches on, `culvert_reconcile.py:829-833`); a re-approve that only retargets p1 from C30 to C25 still string-compares equal and can still leave DRAFT. Out of the 12-09 must-have (decision fields + missing `rule_id`), but it is the same "settle without recompute" class on a different field set.
**Fix:** One extra assert in the existing body (drop p1 from the re-approved table, or change only `material`) so the missing-`rule_id` continue is not a vacant branch. Adding `material`/`unit` to the compare is a product decision, not a 12-09 miss.

---

_Reviewed: 2026-09-18T16:10:18Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
