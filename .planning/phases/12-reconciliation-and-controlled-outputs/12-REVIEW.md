---
phase: 12-reconciliation-and-controlled-outputs
reviewed: 2026-09-17T15:20:38Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - src/kcs_core/culvert_output.py
  - src/kcs_core/ops.py
  - src/kcs_core/profile.py
  - tests/test_culvert_output.py
findings:
  critical: 1
  warning: 4
  info: 1
  total: 6
status: issues_found
---

# Phase 12: Code Review Report

**Reviewed:** 2026-09-17T15:20:38Z
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

## Summary

Incremental re-review of plan 12-07 (reachable OFFICIAL on the shared op). Diff base `8b79b9e`; scope is the four files that changed.

The two prior criticals are **closed** on the real driver path. `test_doc07_driver_path_release`, `test_doc07_token_valid_missing_hash`, `test_doc07_official_gate`, `test_doc07_release_two_step_token`, and `test_doc07_no_bypass` all pass. CLI/MCP still have no skip/force option; `promote_set` still demands a current `culvert_release` token (default `require_token=True`).

12-07 made OFFICIAL reachable, which also made a weaker purchase-pending check reachable: both `draft_blockers` and `official_blockers` inspect `purchase.json["rows"]` only, while the workbook writer drafts on `pending` and writes Chưa giải from that list. A stale `purchase.json` with an empty/ok `rows` array and a nonempty `pending` (the no-rule sentinel `compute_purchase` inserts only into `pending`) can now build a non-DRAFT set and, after a later rule approve without recompute, promote OFFICIAL.

Prior warnings in these files that 12-07 did not own (PDF export not all-or-nothing, oddHeader-only DRAFT probe, `op_pending` blind to D-15, `InvalidOperation` on reconcile propose) are still present at the same lines.

### Prior findings (12-REVIEW before 12-07)

| ID | In-scope files | 12-07 |
|----|----------------|-------|
| CR-01 (draft = `_culvert_blockers`, token pre-check deadlock) | `ops.py`, `culvert_output.py` | **Resolved.** `op_culvert_output_build` uses `draft_blockers` (`ops.py:3600-3603`). `op_culvert_output_release` pre-checks `official_blockers(..., require_token=False)` (`ops.py:3745-3747`). `promote_set` still calls `official_blockers(run_dir, export_id)` with the default (`culvert_output.py:1290`). Pinned by `test_doc07_driver_path_release`. |
| CR-02 (hashless `culvert_release` row / `token_valid` KeyError) | `ops.py`, `profile.py` | **Resolved.** Release write sets `"summary_hash": summary_hash(payload)` (`ops.py:3778-3786`). `token_valid` dict path uses `token.get("summary_hash")` (`profile.py:156-158`). Pinned by `test_doc07_token_valid_missing_hash` and `test_doc07_release_two_step_token`. |
| WR-01 (tests never took the driver path) | `tests/test_culvert_output.py` | **Resolved.** `test_doc07_driver_path_release` (`tests/test_culvert_output.py:838-888`) calls `op_culvert_output_build` then `op_culvert_output_release` with no planted `culvert_release` row. |
| WR-02 (PDF export not all-or-nothing) | `culvert_output.py`, `ops.py` | **Open.** Same loop: write PDF, refuse existing, `content_check` after. |
| WR-03 (`purchase_base` message inverted) | `culvert_reconcile.py` | Out of this file scope. |
| WR-04 (unclean BVTC → `InvalidOperation`) | `ops.py` except list; root in `culvert_reconcile.py` | **Open** at `ops.py:3359-3362` (still no `DecimalException`). Root `_row` / `_dec` is out of this file scope. |
| WR-05 (`content_check` oddHeader-only) | `culvert_output.py` | **Open.** `content_check` still keys draftness off `oddHeader` only. |
| WR-06 (`op_pending` ok while D-15 blocks) | `ops.py` | **Open.** Still no `culvert_reference` / `culvert_release` pending items. |
| IN-01, IN-02, IN-03 | `culvert_reconcile.py`, `takeoff.py`, `kcs_mcp/server.py` | Out of this file scope. |

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: `draft_blockers` / `official_blockers` ignore `purchase.json` `pending` and file `status`

**File:** `src/kcs_core/culvert_output.py:1115-1124`, `src/kcs_core/culvert_output.py:1229-1238`, `src/kcs_core/culvert_output.py:719-722`, `src/kcs_core/ops.py:3600-3616`
**Issue:** 12-07's workbook DRAFT flag and the release pre-check both walk `purchase["rows"]` for `status != "ok"`. They never look at `purchase["pending"]` or file-level `status`.

`compute_purchase` writes pending demand into `rows`, then **also** inserts the no-rule sentinel into `pending` only (`culvert_reconcile.py:865-892`). `build_purchase_workbook` still treats `bool(pending)` as the default draft flag and fills Chưa giải from `pending` (`culvert_output.py:719-737`). The op overrides that default with `draft_blockers` (`ops.py:3600-3616`).

Reachable sequence on the driver path 12-07 just opened:

1. `--purchase-compute` while no ok demand and no approved purchase rule → `rows: []`, `pending: [sentinel]`, `status: "pending"`.
2. Settle quantity rows; `--rule-approve --kind purchase`; do **not** recompute purchase.
3. Close the current reference set.
4. `--output-build` → `draft_blockers` sees empty `rows` (vacuously ok) → **non-DRAFT** `purchase.xlsx` with Chưa giải still listing "no token_valid purchase rule table", no banner, no `oddHeader`.
5. `official_blockers` sees the now-current `approved_rule` and empty `rows` → no purchase reason → `--output-release` promotes OFFICIAL.

D-08 / D-16: unsettled purchase must keep the set DRAFT and must not license the whole table. Before 12-07 this was masked because every first build was DRAFT (`_culvert_blockers` demanded a `culvert_release` row). The driver-path fixture uses `_purchase_ok` (`status: "ok"`, `pending: []`), so it does not catch this.

**Fix:** Use the same pending set the writer already uses. Do it in both predicates so the audit pack cannot disagree:

```python
else:
    pending_rows = list(purchase.get("rows") or [])
    seen = {id(r) for r in pending_rows}
    for row in purchase.get("pending") or []:
        if id(row) not in seen:
            pending_rows.append(row)
    if str(purchase.get("status") or "") != "ok" and not pending_rows:
        reasons.append(
            "culvert purchase quantities are pending "
            "(reconcile/purchase.json status is not ok): recompute with "
            "kcs culvert --purchase-compute (DOC-05, D-08)"
        )
    for row in pending_rows:
        if str(row.get("status") or "") != "ok":
            reasons.append(
                "purchase group "
                + str(row.get("rule_id") or row.get("material") or "(unnamed)")
                + " is pending: "
                + ("; ".join(row.get("unresolved") or []) or "no reason recorded")
                + " — one settled group never licenses the whole table (D-08)"
            )
```

Pin it: `_driver_run` + a `purchase.json` with `rows: []`, `pending: [sentinel]`, `status: "pending"`, then approve the purchase rule and assert `op_culvert_output_build` is `paused` / `draft is True`, and `op_culvert_output_release` does not promote.

## Warnings

### WR-01: PDF export is not all-or-nothing (prior WR-02)

**File:** `src/kcs_core/culvert_output.py:784-810`, `src/kcs_core/ops.py:3675-3682`
**Issue:** `export_workbooks_pdf` writes each PDF immediately and refuses any path that already exists. `record_export` of the PDF hashes runs only after the loop. `op_culvert_output_export` then `content_check`s the converted list. If quantity.pdf lands and purchase.pdf conversion or its content check fails, the envelope is `error` but the PDFs stay. Retry hits `pdf already exists`. `promote_set` rmtree's on failure; the export half does not.
**Fix:** Convert to temp names, `content_check` the temps, then rename and `record_export`. On any failure delete temps this call wrote and leave the recorded set as it was.

### WR-02: `content_check` treats DRAFT as oddHeader-only (prior WR-05)

**File:** `src/kcs_core/culvert_output.py:32-35`, `src/kcs_core/culvert_output.py:251-253`, `src/kcs_core/culvert_output.py:869-871`
**Issue:** The module writes DRAFT on the banner row **and** `oddHeader` so a host that drops one still prints the other. `content_check` decides draftness only from `oddHeader.center.text`. A workbook whose banner is still `DRAFT — còn dòng…` but whose page header was stripped is classified non-draft: the PDF is not required to contain `DRAFT`, `header_row` is 1 instead of 2, and `official_blockers` can treat it as releasable if `export.json` also says `draft: false`.
**Fix:** Treat the workbook as draft if either marker is present, and still require the PDF to carry `DRAFT` in that case:

```python
draft = any(
    "DRAFT" in (wb[name].oddHeader.center.text or "")
    or (wb[name].cell(1, 1).value and "DRAFT" in str(wb[name].cell(1, 1).value))
    for name in wb.sheetnames
)
```

### WR-03: `op_pending` goes `ok` while D-15 step 1 / step 2 still block OFFICIAL (prior WR-06)

**File:** `src/kcs_core/ops.py:1400-1446`
**Issue:** Pending lists pdf calibration/geometry, culvert scope/extract/convention/rules/takeoff, and `culvert_reconcile` groups. After every group is kept, `kcs pending` returns `status: ok` with an empty list even when `reference.json` is missing/`preparing` or no `culvert_release` covers a staged set. 12-07 made those two decisions the actual remaining work on a settled run; they are still invisible. A refusal (cannot close, cannot release) reads as "nothing pending".
**Fix:** After the reconcile loop, append items when `reference_blockers` is nonempty (`gate: culvert_reference`, `action: close`) and, once a non-draft staged export exists, when `official_blockers` is nonempty (`gate: culvert_release`, `action: confirm`, include `export_id`).

### WR-04: Unclean BVTC still crashes `op_culvert_reconcile_propose` (prior WR-04)

**File:** `src/kcs_core/ops.py:3359-3362`
**Issue:** `op_culvert_reconcile_propose` still catches `ReconcileError` / `ValueError` / `TypeError`, not `decimal.InvalidOperation` (`ArithmeticError`). A bound unclean cell (`""`, `"#VALUE!"`, `"N/A"`) that `_bvtc_side` returned with an issue still hits `_dec` in `_row` (out of this file scope) and becomes an unhandled exception instead of `status: pending`.
**Fix:** Catch `decimal.DecimalException` here the same way purchase compute already does, and (in `culvert_reconcile`, next gap-closure) compute `difference` only when `unresolved` is empty.

## Info

### IN-01: `op_culvert_output_build` docstring still describes the deadlock predicate

**File:** `src/kcs_core/ops.py:3592-3594`
**Issue:** The body now uses `draft_blockers`. The docstring still says "The set stays DRAFT while any culvert accepted condition is unresolved" — the `_culvert_blockers` / accepted-list predicate 12-07 just removed. A later reader can "restore" CR-01 from the comment.
**Fix:** Say draft is unresolved quantities / unclosed-or-stale reference / unsettled `purchase.json`, never "no `culvert_release` yet".

---

_Reviewed: 2026-09-17T15:20:38Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
