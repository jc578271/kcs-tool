---
phase: 12-reconciliation-and-controlled-outputs
reviewed: 2026-09-18T12:05:09Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - src/kcs_core/culvert_output.py
  - tests/test_culvert_output.py
findings:
  critical: 1
  warning: 3
  info: 3
  total: 7
status: issues_found
---

# Phase 12: Code Review Report

**Reviewed:** 2026-09-18T12:05:09Z
**Depth:** standard
**Files Reviewed:** 2
**Status:** issues_found

## Summary

Incremental re-review of plan 12-08 (the pending-blind purchase gate). Diff base
`a366c09` (the previous phase-12 review). Scope is the two files 12-08 changed:
`src/kcs_core/culvert_output.py` (+39/-23) and `tests/test_culvert_output.py`
(+121). `uv run python -m pytest -q --tb=short tests/test_culvert_output.py` →
**24 passed**.

12-08 replaced the rows-only walk in both predicates with one shared helper
`_purchase_unsettled` (`culvert_output.py:1097-1126`), called from
`draft_blockers` (`:1148`) and `official_blockers` (`:1254`). The helper reports
a file-level `status` other than `ok` (missing/empty counts) plus every `rows`
**or** `pending` entry that is not `ok`. Both halves of prior **CR-01 are
closed**, verified empirically, not just by the new test: with the staged set's
`draft` flag forced to `false`, `official_blockers` still returns the purchase
reasons, so the `draft_blockers` fix is not what is carrying the release half.

Re-reviewing that path adversarially turned up **one remaining critical in the
same "settle without recompute" class**: the helper covers a table computed while
*no rule existed*, but not a table computed under a rule that has since been
**re-proposed and re-approved with different values**. A full reproduction is
below (CR-02): `draft_blockers` `[]`, `build` `ok`/`draft False`,
`official_blockers` clean, `op_culvert_output_release` → `ok`, accepted set
promoted with a six-file OFFICIAL set (including `audit.json`), whose
`Số mua (đề xuất)` of 2 contradicts the approved-and-current purchase rule
(which yields 1). The purchase rule table changed after `compute_purchase` and
nothing relates the two.

The helper also reports the same pending group **twice** on the normal
`compute_purchase` output, because `pending` is a filtered view of `rows`
holding the *same dict objects* (`culvert_reconcile.py:861-865`) — the reported
"N culvert condition(s) unresolved" count is inflated (WR-05).

Prior warnings WR-01 and WR-02 are in-scope files and still open at unchanged
lines. WR-03/WR-04/IN-01 live in `ops.py` / `culvert_reconcile.py`, which are
outside this round's two-file scope and were not re-verified.

### Prior findings (12-REVIEW at a366c09)

| ID | 12-08 status | Evidence |
|----|--------------|----------|
| CR-01 (`draft_blockers` / `official_blockers` ignore `purchase.json` `pending` and file `status`) | **Closed** | `_purchase_unsettled` (`culvert_output.py:1097-1126`) is called from `:1148` and `:1254`. `test_doc07_driver_path_pending_purchase_sentinel` (`tests/test_culvert_output.py:891-1010`) fails on the pre-12-08 code at `:978` (rows-only walk sees `rows: []` → no purchase reason → `draft False` → `status ok`, not `paused`). Probe: with `export.json["draft"]` forced to `false`, `official_blockers` still returns the two purchase reasons — the half that the new test alone cannot isolate (see IN-02). |
| WR-01 (PDF export not all-or-nothing, prior WR-02) | **Open, unrelated** | `culvert_output.py:759-810` byte-identical to the reviewed revision. |
| WR-02 (`content_check` DRAFT is oddHeader-only, prior WR-05) | **Open, unrelated** | `culvert_output.py:867-871` byte-identical. |
| WR-03 (`op_pending` ok while D-15 blocks, prior WR-06) | **Unrelated / out of scope** | `ops.py` is not in this round's file list; 12-08 did not touch it. |
| WR-04 (unclean BVTC → `InvalidOperation`, prior WR-04) | **Unrelated / out of scope** | `ops.py` / `culvert_reconcile.py`; not in this round's file list. |
| IN-01 (`op_culvert_output_build` docstring describes the removed predicate) | **Open, unrelated** | `ops.py:3592-3594` still reads "The set stays DRAFT while any culvert accepted condition is unresolved". Not in this round's file list. |

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-02: An OFFICIAL release is granted to a purchase table computed under a superseded purchase rule table

**File:** `src/kcs_core/culvert_output.py:1097-1126` (`_purchase_unsettled`), `:1240-1245` and `:1253-1254` (`official_blockers`), `:1147-1148` (`draft_blockers`)
**Issue:** `_purchase_unsettled` decides "settled" from the purchase artefact alone: file `status == "ok"`, no non-`ok` entry in `rows`/`pending`. Nothing compares the persisted order rows with the purchase rule table that is approved **now**.

`culvert_reconcile.compute_purchase` derives every order number from the *current* `token_valid` purchase table (`culvert_reconcile.py:802`, `:651-618`) and persists the result with **no binding to that table** — `purchase.json` carries `status`, `missing_rule`, `rows`, `pending`, `note`, and each row keeps `rule_id` plus the derived `waste_pct` / `stock_length` / `round_mode` / `round_step` values, but no hash or version of the rule table. `op_culvert_rule_approve` re-approves whatever is in `rules/purchase.json` (`ops.py:2688-2717`), and `takeoff.approve_rule` explicitly records that "the rule table is NOT rewritten" and only re-hashes it — so proposing and approving a corrected table does not invalidate, delete or stale-date `purchase.json`. `official_blockers` only asks whether *some* current `culvert_rule`/`purchase` token exists (`:1240` discards the table it fetched), and `build_purchase_workbook` copies the artefact verbatim (`:696-739`).

Reachable entirely through documented ops — approve a purchase rule, compute, then correct a value and re-approve (the only way to change a rule), which is exactly a "settle without recompute" flow:

1. `--rule-propose/--rule-approve --kind purchase` with `p1: C30 waste_pct 10, stock_length 6, ROUND_UP`.
2. `--purchase-compute` → one `ok` row, `purchase_qty: "2"`, `status: "ok"`, `pending: []`.
3. `--rule-propose/--rule-approve --kind purchase` with `p1` corrected to `waste_pct 0, stock_length 12` (a fresh token over the new content; the old token goes stale, `purchase.json` untouched).
4. `--output-build` → `draft_blockers` `[]`, envelope `ok`, `draft False`, name `purchase.xlsx`.
5. `--output-export`, then `--output-release` → `ok`; the whole set is promoted and `audit.json` (kind `accepted`) rides along.

Reproduced against the current tree (synthetic run, `purchase.json` produced by the real `compute_purchase`, rule table replaced by the real propose/approve shape):

```
compute_purchase: ok  rows: [... "waste_pct": "10", "stock_length": "6", "purchase_qty": "2" ...]
approved purchase rule is now: {... "waste_pct": "0", "stock_length": "12" ...}
draft_blockers: []
build: ok draft: False
official_blockers: ['...holds no approved-and-current culvert_release decision...']   # no purchase reason
release: ok []
accepted set promoted: True   # audit.json, export.json, purchase.pdf, purchase.xlsx, quantity.pdf, quantity.xlsx
released purchase_qty cell: 2
released waste_pct cell: 10
```

The released OFFICIAL order book says `Số mua (đề xuất) = 2` with `Hao hụt (%) = 10` while the approved-and-current rule (waste 0, stock 12) yields 1 — and the audit pack classified itself `accepted`, so neither the release gate nor the audit names it. D-08/DOC-07: "an order quantity that no approved rule grounds is never released"; after step 3 the printed numbers are grounded by no currently approved rule. This is the same class 12-08 set out to close — the plan's own test is named "settle without recompute" — 12-08 closed the no-rule variant and left the changed-rule variant open.

**Fix:** Cross-check the persisted rows against the table that is approved now, inside the shared helper, and thread the table through both callers (in scope: `official_blockers` already fetches it at `:1240` and drops it; `draft_blockers` must fetch it with the read-only `approved_rule`, never `takeoff.rule_path`).

```python
#: the rule fields an order row is derived from; a change to any of them
#: means the persisted table was computed under a different rule (D-07, D-08).
_PURCHASE_DECISION_FIELDS = (
    "basis", "waste_pct", "stock_length", "stock_unit", "round_mode", "round_step",
)


def _purchase_unsettled(purchase: dict, rules: list[dict] | None) -> list[str]:
    ...
    by_id = {str(rule.get("rule_id") or ""): rule for rule in rules or []}
    for row in list(purchase.get("rows") or []) + list(purchase.get("pending") or []):
        if not isinstance(row, dict) or str(row.get("status") or "") == "ok":
            continue
        ...
    for row in purchase.get("rows") or []:
        if not isinstance(row, dict) or str(row.get("status") or "") != "ok":
            continue
        rule = by_id.get(str(row.get("rule_id") or ""))
        if rule is not None and any(
            str(row.get(f) or "") != str(rule.get(f) or "")
            for f in _PURCHASE_DECISION_FIELDS
        ):
            reasons.append(
                "purchase group "
                + str(row.get("rule_id") or row.get("material") or "(unnamed)")
                + " was computed under a different purchase rule table than the one "
                "now approved: recompute with kcs culvert --purchase-compute before "
                "this set can leave DRAFT (DOC-05, D-07, D-08)"
            )
    return reasons
```

`draft_blockers` → `rules = approved_rule(run_dir, "purchase")`; `official_blockers` → keep the `:1240` result (`rules = approved_rule(...)`; the `is None` reason stays) and pass it. A stronger alternative is to persist the rule table's `summary_hash` into `purchase.json` at compute time and compare hashes, but that touches `culvert_reconcile.py` (outside this review's scope) and needs a schema bump for existing artefacts.

**Pin it:** a sibling of the 12-08 body — `_driver_run`-shaped fixture, `compute_purchase` with a full rule row, then re-propose + re-approve the same `rule_id` with one decision field changed, then assert `draft_blockers` non-empty, `op_culvert_output_build` `paused`/`draft is True`, and `op_culvert_output_release` does not promote.

## Warnings

### WR-01: PDF export is still not all-or-nothing (prior WR-02, still open)

**File:** `src/kcs_core/culvert_output.py:784-810`, `src/kcs_core/ops.py:3675-3682`
**Issue:** Unchanged by 12-08 and still reachable. `export_workbooks_pdf` writes each PDF in place and refuses any path that already exists; `record_export` of the PDF hashes runs only after the loop, and `op_culvert_output_export` runs `content_check` after that. A quantity PDF that lands while the purchase conversion or its content check fails leaves the exported PDF on disk with an `error` envelope; the retry then hits "pdf already exists". `promote_set` rmtree's on failure (`:1363-1366`); the export half does not.
**Fix:** Convert to temp names, `content_check` the temps, then rename and `record_export`. On any failure delete only the temps this call wrote and leave the recorded set as it was.

### WR-02: `content_check` still classifies DRAFT from `oddHeader` only (prior WR-05, still open)

**File:** `src/kcs_core/culvert_output.py:32-35`, `:251-253`, `:867-871`
**Issue:** Unchanged by 12-08. The writer puts DRAFT on the banner row **and** `oddHeader` so a host that drops one still prints the other, but the checker reads only `oddHeader.center.text`. A workbook that still carries `DRAFT — còn dòng chưa giải…` in row 1 with a stripped page header is classified non-draft: the PDF is not required to carry `DRAFT`, `header_row` is 1 instead of 2, and `official_blockers` can treat the set as releasable if `export.json` also says `draft: false`.
**Fix:** Treat the workbook as draft when either marker is present and still require the PDF to carry `DRAFT` in that case:

```python
draft = any(
    "DRAFT" in (wb[name].oddHeader.center.text or "")
    or (wb[name].cell(1, 1).value and "DRAFT" in str(wb[name].cell(1, 1).value))
    for name in wb.sheetnames
)
```

### WR-05: `_purchase_unsettled` reports every pending group twice on real `compute_purchase` output

**File:** `src/kcs_core/culvert_output.py:1116-1125`
**Issue:** New with 12-08. `compute_purchase` builds `pending` as a filtered view of the very same list that is persisted as `rows` — `pending = [r for r in out if r["status"] != "ok"]` before `out` is stored (`culvert_reconcile.py:861-865`), so the entries are the *same dict objects*, not copies. Iterating `rows + pending` therefore emits one identical reason per pending demand row plus the file-level `status` reason. Probe on the real producer shape (`rows: 1`, `pending: 1`, `rows[0] is pending[0] is True`):

```
draft_blockers (3):
  - purchase table status is pending: ...
  - purchase group C30 is pending: no approved purchase rule row covers material 'C30' unit 'm3': ...
  - purchase group C30 is pending: no approved purchase rule row covers material 'C30' unit 'm3': ...   # duplicate
build status: paused draft: True len(blockers): 3
```

The gate itself stays fail-closed — this is the reported set, not the decision, so it is a warning and not a critical. But `len(blockers)` is printed verbatim as "N culvert condition(s) unresolved" in `op_culvert_output_build`'s checkpoint (`ops.py:3630-3634`) and returned in `data["blockers"]`, so the engineer is told there are three unresolved conditions when there are two. It also silently defeats the helper's documented "every row OR pending entry" intent. `test_doc07_release_pending_purchase_group` appends its pending row to `rows` only, so no test sees the duplicate; the prior review's suggested fix deduped by object identity and the plan dropped that clause.
**Fix:** Walk the union by identity, not by concatenation:

```python
seen: set[int] = set()
entries = list(purchase.get("rows") or []) + list(purchase.get("pending") or [])
for row in entries:
    if not isinstance(row, dict) or id(row) in seen:
        continue
    seen.add(id(row))
    ...
```

(If the fix above lands, apply the same guard to the rule-comparison loop.)

## Info

### IN-02: The new test cannot isolate the `official_blockers` half it was added for

**File:** `tests/test_culvert_output.py:977-1009`
**Issue:** Step (e) genuinely pins `draft_blockers` — on pre-12-08 code there is no purchase reason, `draft` is `False`, and the `:978` assert fails. Step (g) does not pin `official_blockers`: `record_export` in step (f) records `draft: True` from the build (`:993-998`), so the release is refused by "the staged set is a DRAFT set" (`culvert_output.py:1235-1239`) even if `_purchase_unsettled` were removed from `official_blockers` — the assertion at `:1001` passes either way. The behaviour is correct today (verified by forcing `export.json["draft"]` to `false` and calling `official_blockers` directly); the test just does not defend it. The step (e) reason assertion (`:985-988`) is also loose — `"pending" in reason` matches almost every reason string, including the file-status one.
**Fix:** Add one direct assertion, e.g. after step (f):
`assert any("purchase" in reason for reason in official_blockers(run_dir, export_id))`, plus a case with the manifest's `draft` flag cleared so the DRAFT-set short-circuit cannot answer for the helper.

### IN-03: `build_purchase_workbook` keeps a third, weaker copy of the draft predicate

**File:** `src/kcs_core/culvert_output.py:719-727`
**Issue:** The helper's docstring says it is "one home for the pending set `build_purchase_workbook` already lists on Chưa giải, shared by `draft_blockers` and `official_blockers` so the two cannot drift", but the writer's own default remains `draft = bool(pending)` — it reads neither the file-level `status` nor `rows`. Not reachable through `op_culvert_output_build` (which always passes an explicit `draft`) and not producible by `compute_purchase` (which sets `status = "pending"` whenever `pending` is non-empty), so this is drift risk rather than a live hole; the first producer that writes a pending `rows` entry without the mirroring `pending` entry would get a non-DRAFT filename from a direct call.
**Fix:** `if draft is None: draft = bool(_purchase_unsettled(payload, approved_rule(run_dir, "purchase")))` — one predicate, three callers.

### IN-04: Dead `or` fallback in `promote_set`'s audit-draft message

**File:** `src/kcs_core/culvert_output.py:1333-1340`
**Issue:** `"…OFFICIAL set: " + "; ".join(pack.get("checkpoints") or []) or "no reason recorded"` binds as `(prefix + join) or "no reason recorded"`, and `prefix` is a non-empty literal, so the fallback can never fire; when `checkpoints` is empty the message just ends with a dangling ": ". Unreachable in practice (`audit_payload` sets `kind: "draft"` exactly when `checkpoints` is non-empty, and the `pack.get("checkpoints")` list holds strings, so the join cannot raise), which is why it is Info — but the intent is clearly a conditional.
**Fix:**
```python
"the culvert audit pack is still a draft, so this is not the whole "
"OFFICIAL set: "
+ ("; ".join(pack.get("checkpoints") or []) or "no reason recorded")
```

---

_Reviewed: 2026-09-18T12:05:09Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
