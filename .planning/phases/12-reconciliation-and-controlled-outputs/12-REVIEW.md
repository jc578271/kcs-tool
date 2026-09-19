---
phase: 12-reconciliation-and-controlled-outputs
reviewed: 2026-09-19T02:48:26Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/kcs_core/culvert_output.py
  - tests/test_culvert_output.py
findings:
  critical: 0
  warning: 3
  info: 4
  total: 7
status: issues_found
---

# Phase 12: Code Review Report

**Reviewed:** 2026-09-19T02:48:26Z
**Depth:** standard
**Files Reviewed:** 2
**Status:** issues_found

## Summary

Incremental re-review after plan 12-10 (JSON-number 0 % waste settlement). Diff
base `53632ab` (the previous phase-12 review). Scope is still the two files:
`src/kcs_core/culvert_output.py` and `tests/test_culvert_output.py`. The 12-10
delta is commits `688e7a8` (failing driver-path test) and `28cc872` (the compare
fix). Later commits on this branch are planning docs only.

12-10 replaces the 12-09 falsy compare
`str(row.get(field) or "") == str(rule.get(field) or "")` with nested `_agrees`
(`culvert_output.py:1144-1157`): only `None` becomes the empty text; two present
texts agree when they are equal or when both construct the same `Decimal`.
`draft_blockers` (`:1205`) and `official_blockers` (`:1312`) still pass the
`approved_rule` payload. `promote_set` still calls
`official_blockers(run_dir, export_id)` with the default token requirement
(`:1364`). `op_culvert_output_build` still takes `draft` from `draft_blockers`.

**WR-06 is closed.** `test_doc07_purchase_field_compare_is_none_as_empty`
(`tests/test_culvert_output.py:1332-1374`) is not a tautology: persisted
`waste_pct "0"` against JSON number `0` / `0.0` returns no reasons, while
`None`, `""`, and `"10"` still emit the recompute sentence. The driver body
`test_doc07_driver_path_json_number_zero` (`:1200-1329`) proposes and approves
a full p1 with `waste_pct: 0` (int), asserts `compute_purchase` persists
`"0"` / `purchase_qty "2"` / empty pending, asserts the stored rule table still
holds `int` 0, then walks the shared ops to `ok` / `draft False` and an
accepted `export.json`. On the pre-12-10 helper that body is RED at the
different-table filter (`:1299-1300`) and at the build assert (`:1302`).

**CR-02 stays closed.** `_agrees("10", "0")` is not Decimal-equal, so the 12-09
string-typed re-approve (`test_doc07_driver_path_stale_purchase_rule`) still
flags a superseded table. No 12-07 / 12-08 / 12-09 assertion was inverted.

No new critical. Prior WR-01, WR-02, WR-05 remain open in these files (12-10
did not claim them). WR-06 is dropped.

### Prior findings (12-REVIEW at 53632ab)

| ID | 12-10 status | Evidence |
|----|--------------|----------|
| CR-02 (stale purchase-rule gate) | **Still closed** | `_agrees("10", "0")` is False (`culvert_output.py:1154-1157`). `test_doc07_driver_path_stale_purchase_rule` (`:1063-1197`) still requires the recompute reason (`:1176`). |
| WR-01 (PDF export not all-or-nothing) | **Open, unrelated** | `culvert_output.py:784-810` byte-identical to the reviewed revision. |
| WR-02 (`content_check` DRAFT is oddHeader-only) | **Open, unrelated** | `culvert_output.py:867-871` byte-identical. |
| WR-05 (`_purchase_unsettled` reports every pending group twice on real `compute_purchase` output) | **Open, unrelated** | Concatenation at `:1131` unchanged. 12-10's `_agrees` loop still walks `ok` rows only. |
| WR-06 (field compare treats numeric `0` as missing) | **Closed** | `_agrees` (`:1144-1157`) uses `None` → `""`, not `or ""`. `str(0) == "0"`; `Decimal("0.0") == Decimal("0")`. Driver path `:1200-1329` and helper pin `:1332-1374`. Recompute is no longer a deadlock for an explicit 0 %. |
| IN-02 (driver-path tests do not isolate `official_blockers`) | **Open, narrowed** | 12-08 (`:1041-1060`) and 12-09 (`:1178-1197`) still `record_export(..., draft=True)` after a DRAFT build. 12-10's success path does go through `official_blockers` (non-DRAFT set), and the new helper pin is caller-agnostic — see IN-02. |
| IN-03 (`build_purchase_workbook` third draft predicate) | **Open, unrelated** | `:721-722` still `draft = bool(pending)`. |
| IN-04 (dead `or` fallback in `promote_set`) | **Open, unrelated** | `:1394-1396` unchanged (line shift only). |
| IN-05 (`rule_id` absent not pinned; material/unit not in the compare) | **Open, unrelated** | Continue at `:1167-1172` still `rule is not None and all(_agrees(...))`. 12-10 pins `waste_pct` 0 / 0.0 / None / `""` / `"10"` on the same `rule_id` only. |

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: PDF export is still not all-or-nothing (prior WR-01, still open)

**File:** `src/kcs_core/culvert_output.py:784-810`, `src/kcs_core/ops.py:3675-3682`
**Issue:** Unchanged by 12-10 and still reachable. `export_workbooks_pdf` writes each PDF in place and refuses any path that already exists; `record_export` of the PDF hashes runs only after the loop, and `op_culvert_output_export` runs `content_check` after that. A quantity PDF that lands while the purchase conversion or its content check fails leaves the exported PDF on disk with an `error` envelope; the retry then hits "pdf already exists". `promote_set` rmtree's on failure (`:1421-1424`); the export half does not.
**Fix:** Convert to temp names, `content_check` the temps, then rename and `record_export`. On any failure delete only the temps this call wrote and leave the recorded set as it was.

### WR-02: `content_check` still classifies DRAFT from `oddHeader` only (prior WR-02, still open)

**File:** `src/kcs_core/culvert_output.py:32-35`, `:251-253`, `:867-871`
**Issue:** Unchanged by 12-10. The writer puts DRAFT on the banner row **and** `oddHeader` so a host that drops one still prints the other, but the checker reads only `oddHeader.center.text`. A workbook that still carries `DRAFT — còn dòng chưa giải…` in row 1 with a stripped page header is classified non-draft: the PDF is not required to carry `DRAFT`, `header_row` is 1 instead of 2, and a set whose `export.json` also says `draft: false` is not refused for missing DRAFT on paper. Production `op_culvert_output_build` records `draft` from `draft_blockers`, so this is a checker/writer contract gap rather than a current driver bypass.
**Fix:** Treat the workbook as draft when either marker is present and still require the PDF to carry `DRAFT` in that case:

```python
draft = any(
    "DRAFT" in (wb[name].oddHeader.center.text or "")
    or (wb[name].cell(1, 1).value and "DRAFT" in str(wb[name].cell(1, 1).value))
    for name in wb.sheetnames
)
```

### WR-05: `_purchase_unsettled` reports every pending group twice on real `compute_purchase` output (still open)

**File:** `src/kcs_core/culvert_output.py:1131-1140`
**Issue:** Unchanged by 12-10. `compute_purchase` builds `pending` as a filtered view of the same list persisted as `rows` (`culvert_reconcile.py:865`), so `rows + pending` emits one identical reason per pending demand row plus the file-level `status` reason. After a JSON round-trip those dicts are equal in content but not the same object, so an `id(row)` dedup (the previous suggested fix) would not collapse them. `len(blockers)` is printed as "N culvert condition(s) unresolved". The `_agrees` loop does not walk pending rows, so 12-10 does not make this worse. Fail-closed — warning, not critical.
**Fix:** Dedup by value, not by identity. Walk pending first (it also holds the no-rule sentinel, which is not in `rows`), then skip a `rows` entry that already compared equal:

```python
seen: list[dict] = []
for row in list(purchase.get("pending") or []) + list(purchase.get("rows") or []):
    if not isinstance(row, dict) or row in seen:
        continue
    seen.append(row)
    if str(row.get("status") or "") == "ok":
        continue
    ...
```

## Info

### IN-02: 12-08 / 12-09 driver-path tests still do not isolate the `official_blockers` half

**File:** `tests/test_culvert_output.py:1041-1060` (12-08 sentinel), `:1178-1197` (12-09 stale-rule)
**Issue:** Both failure-path bodies still `record_export(..., draft=bool(built["data"]["draft"]))` after a DRAFT build, so release is already refused by "the staged set is a DRAFT set" (`culvert_output.py:1292-1296`) even if `_purchase_unsettled` were dropped from `official_blockers`. 12-10 narrows this: `test_doc07_purchase_field_compare_is_none_as_empty` (`:1332-1374`) pins the shared helper directly, and `test_doc07_driver_path_json_number_zero` (`:1309-1329`) promotes a non-DRAFT set so `official_blockers` does run — but that success path cannot catch a later edit that unthreads `current_table` from only the official caller. Production is correct today (`official_blockers` still calls the helper at `:1312` and does not return early on `manifest["draft"]`).
**Fix:** After recording the PDFs on the 12-08 / 12-09 bodies, assert the helper reason through `official_blockers` with the manifest `draft` flag cleared (or pass `draft=False` into a direct `official_blockers` call on a copy of the staged set) so the DRAFT-set short-circuit cannot answer for the field compare.

### IN-03: `build_purchase_workbook` keeps a third, weaker copy of the draft predicate

**File:** `src/kcs_core/culvert_output.py:721-722`
**Issue:** Unchanged. Default remains `draft = bool(pending)` — neither file-level `status`, nor `rows`, nor the current-table compare. Not reachable through `op_culvert_output_build` (always passes an explicit `draft`). Drift risk now that the helper owns three reasons the writer does not; a direct `build_purchase_workbook(run_dir)` after a 12-09 stale re-approve (`pending []`, `status ok`, fields disagree) would still name the file `purchase.xlsx`.
**Fix:** `if draft is None: draft = bool(_purchase_unsettled(payload, approved_rule(run_dir, "purchase")))`.

### IN-04: Dead `or` fallback in `promote_set`'s audit-draft message

**File:** `src/kcs_core/culvert_output.py:1394-1396`
**Issue:** `"…OFFICIAL set: " + "; ".join(pack.get("checkpoints") or []) or "no reason recorded"` binds as `(prefix + join) or "no reason recorded"`; `prefix` is a non-empty literal, so the fallback never fires.
**Fix:**

```python
+ ("; ".join(pack.get("checkpoints") or []) or "no reason recorded")
```

### IN-05: `rule_id` absent is implemented but not pinned; material/unit are not in the compare

**File:** `src/kcs_core/culvert_output.py:1167-1179`, `tests/test_culvert_output.py:1063-1197`, `:1332-1374`
**Issue:** The continue is still `rule is not None and all(_agrees(...))`, so a persisted `ok` row whose `rule_id` is gone from the current table *is* unsettled — that branch has no test. 12-09 retargets `waste_pct` on the same `rule_id`; 12-10 retargets the same field's 0 / 0.0 / None / `""` / `"10"` shapes. `PURCHASE_DECISION_FIELDS` still omits `material`/`unit` (the keys `compute_purchase` matches on, `culvert_reconcile.py:829-833`); a re-approve that only retargets p1 from C30 to C25 still compares equal and can still leave DRAFT. Out of the 12-10 must-have (None-as-empty 0 %), but it is the same "settle without recompute" class on a different field set.
**Fix:** One extra assert in the existing helper pin (drop p1 from the table, or change only `material`) so the missing-`rule_id` continue is not a vacant branch. Adding `material`/`unit` to the compare is a product decision, not a 12-10 miss.

---

_Reviewed: 2026-09-19T02:48:26Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
