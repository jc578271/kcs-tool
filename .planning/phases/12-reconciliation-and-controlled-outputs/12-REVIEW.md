---
phase: 12-reconciliation-and-controlled-outputs
reviewed: 2026-09-17T12:02:49Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - src/kcs_core/culvert_reconcile.py
  - src/kcs_core/culvert_output.py
  - src/kcs_core/audit.py
  - src/kcs_core/ops.py
  - src/kcs_core/takeoff.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_output.py
  - tests/test_culvert_reconcile.py
  - tests/test_audit.py
  - tests/test_kcs_mcp.py
  - tests/test_culvert_takeoff.py
findings:
  critical: 2
  warning: 6
  info: 3
  total: 11
status: issues_found
---

# Phase 12: Code Review Report

**Reviewed:** 2026-09-17T12:02:49Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** issues_found

## Summary

Phase 12's numeric core is in good shape: identity-keyed pairing, missing sides as JSON null, isolated adjustment column, Decimal purchase arithmetic, content-hashed `culvert_reconcile` / `culvert_reference` tokens, CLI and MCP both call the same ops, and the skip/force flags really are absent. The no-bypass *intent* is real.

The release gate as wired cannot complete through those drivers. `op_culvert_output_build` marks every first set DRAFT because it reuses `_culvert_blockers` (which includes "no `culvert_release`"), `official_blockers` then refuses DRAFT *and* requires a current `culvert_release` token *before* the op that is supposed to write that token runs, and the token the op eventually writes omits `summary_hash` so `token_valid` cannot accept it. Tests go green by calling `build_*_workbook(..., draft=False)` and planting a hashed ledger row. CLI/MCP never take that path.

That is the inverse of the question this review was asked: OFFICIAL cannot be reached *with* both approval steps on the real drivers, not because the gate is skippable.

CLI/MCP wiring itself does not drift. `after_adjustment = bvtc + adjustment`, `PURCHASE_DECISION_FIELDS` living in `culvert_reconcile`, and the two qualified `ReconcileError` classes are not findings.

## Critical Issues

### CR-01: CLI/MCP cannot promote an OFFICIAL set — draft predicate and token pre-check deadlock

**File:** `src/kcs_core/ops.py:3600-3609`, `src/kcs_core/ops.py:3751-3781`, `src/kcs_core/culvert_output.py:1158-1162`, `src/kcs_core/culvert_output.py:1204-1212`, `src/kcs_core/audit.py:473-508`
**Issue:** The shared op *is* the gate, and both drivers call it (`kcs_cli/main.py:489-497`, `kcs_mcp/server.py:880-888`, `kcs_mcp/server.py:995-1008`). On that path OFFICIAL is unreachable.

1. `op_culvert_output_build` sets `draft = bool(_culvert_blockers(run_dir))`. `_culvert_blockers` always appends "no culvert_release decision covers a whole staged set" until `released_export_id` is set — i.e. until *after* a successful release. The first build is therefore always DRAFT (`quantity-DRAFT.xlsx`, banner, `oddHeader`, `export.json` `"draft": true`). `test_doc07_official_gate` asserts this.

2. `official_blockers` refuses any staged set with `manifest["draft"]` true: "a draft preview is never released as the whole OFFICIAL set".

3. The same function, when every other D-14 condition is clear, still appends "no approved-and-current culvert_release decision over these exact file hashes". That is the token `op_culvert_output_release` is *about to write*. The op concatenates `reference_blockers + official_blockers` and, if nonempty, returns `paused` and writes **no** ledger row.

Net user path:

- `kcs culvert --output-build` → always DRAFT (step 2 not done yet).
- `kcs culvert --output-export` → DRAFT PDFs.
- `kcs culvert --output-release --reviewer …` → paused on DRAFT and/or missing token; ledger unchanged.
- Repeat forever. There is no `--approve-release` and no skip/force flag.

The flip side of the same wrong predicate: after a release token exists (tests plant one), `_culvert_blockers` can go empty even for a *new* dirty export id, so a later `--output-build` would emit non-DRAFT `quantity.xlsx` for a set that has not itself been released.

`promote_set` does require both steps once a hashed token and a non-DRAFT staging set exist (step 1 via `audit_payload` → `reference_blockers` after the accepted dir is mkdir'd; step 2 via `release_token_current`). Tests reach that only by bypassing the op (see WR-01). Direct `promote_set` is not a CLI/MCP bypass.

**Fix:** Do not use the audit-pack accepted list as the workbook DRAFT predicate, and do not require the token the op is responsible for writing.

```python
# op_culvert_output_build — draft = quantities/reference/purchase unsettled,
# NOT "this run has not been released yet".
draft_reasons = list(culvert_output.reference_blockers(run_dir))
# plus unresolved rows.json / pending purchase.json / missing purchase artefact
# — never _culvert_blockers, which includes released_export_id / accepted_set.
draft = bool(draft_reasons)

# op_culvert_output_release — drop the missing-token reason from the *pre-write*
# check; promote_set still requires the token after write_approvals.
blockers = culvert_output.reference_blockers(run_dir) + [
    r for r in culvert_output.official_blockers(run_dir, export_id)
    if "culvert_release decision" not in r
]
# if blockers: pause, write nothing
# else: write token WITH summary_hash (CR-02), then promote_set(...)
```

Better: `official_blockers(..., require_token: bool = True)` and pass `False` from the op pre-check, `True` from `promote_set` / `_culvert_blockers`.

### CR-02: Release op writes a `culvert_release` token with no `summary_hash`; `token_valid` KeyErrors

**File:** `src/kcs_core/ops.py:3784-3801`, `src/kcs_core/profile.py:147-153`, `src/kcs_core/culvert_output.py:1013-1026`
**Issue:** Every other official gate (`close_reference`, `approve_group`, `takeoff.approve_rule`, `takeoff.approve_group`) sets `summary_hash` on the token *then* `update(official_provenance(...))`. `official_provenance` itself never emits `summary_hash`.

The release op is the outlier:

```python
write_approvals(
    run_dir,
    {
        "approved": True,
        "export_id": str(export_id),
        **official_provenance(
            gate="culvert_release",
            action="culvert_output_release",
            ...,
            canonical_payload=culvert_output.release_payload(export_id, manifest),
            ...
        ),
    },
)
```

`write_approvals` persists that dict as-is (`result._to_dict` returns a plain dict unchanged).

`token_valid` on a dict is:

```python
return token.get("approved") is True and summary_hash(summary) == token["summary_hash"]
```

Missing key → `KeyError`. That exception is **not** in `op_culvert_output_release`'s `except` lists (`OutputError` / `ReconcileError` / `OSError` / `ValueError` / `TypeError`). `release_token_current` calls `token_valid` on every `culvert_release` row.

Consequences:

- If CR-01 is fixed and this token is the only step-2 row, `promote_set` → `official_blockers` → `release_token_current` crashes the CLI/MCP instead of refusing or accepting.
- If a test-planted hashed token already sits earlier in the ledger, `any()` short-circuits and the call succeeds, but `classify_decisions` then marks the planted row **superseded** (later approved row, different `summary_hash`) and the op-written row **stale** (`None != current hash`). The audit `effective` map lies about the decision that just licensed OFFICIAL.
- The op docstring ("written over the ACTUAL staged file hashes") is false for the row it writes.

`_current_hashes` already hashes `release_payload(eid, {"files": staged_entries(...)})` — the payload the op *should* have hashed.

**Fix:** Hash the payload, and stop crashing on a missing field:

```python
payload = culvert_output.release_payload(export_id, manifest)
write_approvals(
    run_dir,
    {
        "approved": True,
        "export_id": str(export_id),
        "summary_hash": summary_hash(payload),
        **official_provenance(
            gate="culvert_release",
            action="culvert_output_release",
            summary_text=...,
            canonical_payload=payload,
            reviewer=reviewer,
            driver=driver,
        ),
    },
)
```

```python
# profile.token_valid — fail closed, never KeyError
return token.get("approved") is True and token.get("summary_hash") == summary_hash(summary)
```

Add an assertion in `test_doc07_release_two_step_token` (after the `ok` call, on the *last* `culvert_release` ledger row) that `summary_hash` equals `summary_hash(payload)` and that `classify_decisions` reports that row `effective`.

## Warnings

### WR-01: Green tests never take the driver path to OFFICIAL

**File:** `tests/test_culvert_output.py:247-276`, `tests/test_culvert_output.py:202-207`, `tests/test_culvert_output.py:884-917`, `tests/test_audit.py:615-625`
**Issue:** The suite can report 516 passed while CR-01/CR-02 are live because:

- `_staging_set` calls `build_quantity_workbook(..., draft=False)` / `build_purchase_workbook(..., draft=False)` and `record_export(..., draft=False)` — not `op_culvert_output_build`.
- `_token()` always inserts `summary_hash`.
- `test_doc07_release_two_step_token` plants that hashed `culvert_release` row, then calls the op. The first call (no token) correctly pauses; the second call succeeds *because of the plant*, not because the op wrote a valid token. The last `classify_decisions` call is given `[decision]` (the plant only), so the hashless row the op appended is never classified.
- `test_aud03_culvert_accepted` / `test_doc07_promote_*` call `promote_set` on `_releasable_run` (planted token + non-DRAFT staging).

`test_doc07_no_bypass` only asserts no force/skip *flag names*. It does not assert that `kcs culvert --output-build && --output-export && --output-release` can actually promote.

**Fix:** Add one driver-path test: closed reference + approved purchase + settled `purchase.json` + `op_culvert_output_build` + (host-faked or synthetic) export + `op_culvert_output_release` **with no planted `culvert_release` row**. Assert `status == "ok"`, accepted `export.json` exists, and the *op-written* ledger row `token_valid`s against `release_payload`. Until CR-01/CR-02 are fixed this test must fail.

### WR-02: PDF export is not all-or-nothing; a failed content check bricks `--output-export`

**File:** `src/kcs_core/culvert_output.py:784-810`, `src/kcs_core/ops.py:3681-3688`
**Issue:** `export_workbooks_pdf` writes each PDF immediately and refuses any path that already exists. `record_export` of the PDF hashes runs only after the loop. `op_culvert_output_export` then runs `content_check` on the converted list.

If quantity.pdf is written and purchase.pdf conversion fails, or both PDFs write and purchase fails `content_check`, the envelope is `error` but the PDFs stay on disk. Retry hits `pdf already exists: …; an export is never overwritten`. The engineer cannot finish the set through the op without manually deleting files. `promote_set` *does* rmtree on failure; the export half does not.

**Fix:** Convert to temp names (or a sidecar dir), run `content_check` on the temps, then rename into place and `record_export`. On any failure delete temps and leave the recorded set as it was. Alternatively: if `content_check` fails, unlink the PDFs this call just wrote before raising.

### WR-03: `purchase_base` pending message is inverted

**File:** `src/kcs_core/culvert_reconcile.py:711-722`
**Issue:** When `_purchase_base` returns `None`, the parenthetical is appended only if `adjustment.role == "purchase_base"`, but the text says the adjustment *does not* declare that role:

```python
+ (
    " (its adjustment does not declare role purchase_base, so the "
    "after-adjustment column is not a purchase base — D-03)"
    if str((demand_row.get("adjustment") or {}).get("role") or "")
    == "purchase_base"
    else ""
)
```

The case that actually hits this is `role == purchase_base` with `after_adjustment is None` (missing BVTC or takeoff side — `_after_adjustment` returns null). The engineer is told the opposite of the truth and will try to set a role that is already set.

**Fix:**

```python
role = str((demand_row.get("adjustment") or {}).get("role") or "")
extra = (
    " (role purchase_base is set but after_adjustment is null — both sides "
    "must be present before the after-adjustment column is a purchase base; D-03)"
    if role == "purchase_base"
    else (
        " (its adjustment does not declare role purchase_base, so the "
        "after-adjustment column is not a purchase base — D-03)"
        if role
        else ""
    )
)
```

### WR-04: Unclean / non-numeric BVTC values crash `propose_rows` instead of going pending

**File:** `src/kcs_core/culvert_reconcile.py:274-288`, `src/kcs_core/culvert_reconcile.py:337-339`, `src/kcs_core/culvert_reconcile.py:424-426`, `src/kcs_core/ops.py:3359-3362`
**Issue:** `_bvtc_side` still *returns* `winner["value"]` when `issue` is set (correctly adding an unresolved reason). `_row` / `_group_row` then compute `difference` **before** looking at `unresolved`:

```python
if bvtc_value is not None and takeoff_value is not None:
    difference = str(_dec(bvtc_value) - _dec(takeoff_value))
```

`_dec("")` / `_dec("#VALUE!")` / `_dec("N/A")` raises `decimal.InvalidOperation` (`ArithmeticError`, not `ValueError`). `op_culvert_reconcile_propose` does not catch it. A bound cell that already declared itself unclean becomes an unhandled exception instead of `status: pending`. `apply_adjustment` and `_purchase_row` *do* catch `InvalidOperation` / `DecimalException`.

Empty string is `not None`, so a blank cached value with an issue takes this path.

**Fix:** Compute difference only when unresolved is empty, and/or wrap `_dec` in `_row` / `_group_row`:

```python
difference = None
if not unresolved and bvtc_value is not None and takeoff_value is not None:
    try:
        difference = str(_dec(bvtc_value) - _dec(takeoff_value))
    except (InvalidOperation, TypeError, ValueError):
        unresolved.append(
            f"BVTC {bvtc_value!r} or takeoff {takeoff_value!r} is not a Decimal string"
        )
```

Catch `decimal.DecimalException` in `op_culvert_reconcile_propose` the same way purchase compute already does.

### WR-05: `content_check` treats DRAFT as oddHeader-only; D-16 promised two markers

**File:** `src/kcs_core/culvert_output.py:32-35`, `src/kcs_core/culvert_output.py:251-253`, `src/kcs_core/culvert_output.py:869-871`
**Issue:** The module comment says DRAFT rides the banner row *and* `oddHeader` so "a host that drops one still prints the other". `content_check` decides draftness only from `oddHeader.center.text`. A workbook whose banner is still `DRAFT — còn dòng…` but whose page header was stripped is classified non-draft: the PDF is not required to contain `DRAFT`, `header_row` is 1 instead of 2, and `official_blockers` can treat it as releasable if `export.json` also says `draft: false`.

The PDF half of the check looks for the string `DRAFT` only when that oddHeader probe was true, so the banner-only workbook would also skip the PDF marker requirement.

**Fix:** Treat the workbook as draft if *either* marker is present, and require the PDF to carry `DRAFT` in that case:

```python
draft = any(
    "DRAFT" in (wb[name].oddHeader.center.text or "")
    or (wb[name].cell(1, 1).value and "DRAFT" in str(wb[name].cell(1, 1).value))
    for name in wb.sheetnames
)
```

Keep requiring the PDF text to contain `DRAFT` whenever `draft` is true.

### WR-06: `op_pending` goes `ok` while D-15 step 1 / step 2 still block OFFICIAL

**File:** `src/kcs_core/ops.py:1400-1446`
**Issue:** Pending lists pdf calibration/geometry, culvert scope/extract/convention/rules/takeoff, and `culvert_reconcile` groups. After every group is kept, `kcs pending` returns `status: ok` with an empty list even when `reference.json` is missing/`preparing` or no `culvert_release` covers a staged set. The two decisions the release gate names are invisible. A refusal (cannot close, cannot release) becomes "nothing pending".

**Fix:** After the reconcile loop, append items when `reference_blockers` is nonempty (`gate: culvert_reference`, `action: close`) and, once a non-draft staged export exists, when `official_blockers` is nonempty (`gate: culvert_release`, `action: confirm`, include `export_id`). Same content the release op already computes.

## Info

### IN-01: Rounding mode is `getattr(decimal, name)`, not a ROUND_* whitelist

**File:** `src/kcs_core/culvert_reconcile.py:640-647`, `src/kcs_core/takeoff.py:1328-1336`
**Issue:** `getattr(decimal, "ROUND_UP")` is the right string, but `getattr(decimal, "Decimal")` / `"Context"` / `"Inexact"` is truthy and then `quantize(rounding=…)` raises `TypeError`. Purchase compute's inner `except decimal.DecimalException` does not catch that (`_quantize_purchase` raises `ReconcileError` only for `None`). Takeoff `_quantize` does catch `TypeError`. Fails closed, not a wrong number — still a wider surface than the comment ("the literal `decimal` name the engineer approved") claims.

**Fix:**

```python
_ROUNDING = {n: getattr(decimal, n) for n in decimal.__all__ if n.startswith("ROUND_")}
mode = _ROUNDING.get(str(mode_name or ""))
if mode is None:
    raise ReconcileError([f"purchase rounding mode {mode_name!r} is not a decimal rounding mode; …"])
```

Same whitelist in `takeoff._quantize`.

### IN-02: MCP `culvert_output_build` docstring omits the purchase workbook

**File:** `src/kcs_mcp/server.py:880-887`
**Issue:** The tool help says it builds "the quantity + reconciliation workbook". `op_culvert_output_build` also writes the purchase workbook when `purchase.json` exists and records both in `export.json`. CLI `--output-build` help has the same gap. Drivers call the same op (no parity bug), but an agent reading only the MCP schema will not expect the second file.

**Fix:** Mention both workbooks, the DRAFT rename, and that a missing `purchase.json` keeps the set DRAFT.

### IN-03: `approve_group(row_ids=…)` silently ignores ids that belong to other groups

**File:** `src/kcs_core/culvert_reconcile.py:1443-1458`
**Issue:** Unknown ids error. Ids that exist but are on another `group_id` pass the unknown check, then the update loop skips them. A mixed keep-list still approves this group's overlap and drops the rest of this group. Other groups are not rewritten (no cross-group approve), but the caller is not told the extra ids were ignored.

**Fix:** After resolving `selected`, error if any selected id's row has a different `group_id`, same shape as the unknown-id error.

---

_Reviewed: 2026-09-17T12:02:49Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
