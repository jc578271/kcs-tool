---
phase: 11-culvert-takeoff
reviewed: 2026-09-16T13:30:41Z
depth: standard
files_reviewed: 8
files_reviewed_list:
  - src/kcs_cli/main.py
  - src/kcs_core/audit.py
  - src/kcs_core/culvert.py
  - src/kcs_core/ops.py
  - src/kcs_core/takeoff.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_takeoff.py
  - tests/test_kcs_mcp.py
findings:
  critical: 1
  warning: 7
  info: 2
  total: 10
status: issues_found
---

# Phase 11: Code Review Report

**Reviewed:** 2026-09-16T13:30:41Z
**Depth:** standard
**Files Reviewed:** 8
**Status:** issues_found

## Summary

Phase 11’s takeoff kernel is the right shape: CLI and MCP both call `kcs_core.ops.op_culvert_*`, which call `kcs_core.takeoff` / `kcs_core.culvert`. There is no second numeric path. Quantities are `Decimal` strings, `quantize` uses a named `decimal` mode, builtin `round()` is absent, missing states are not written as 0, stale rounding/kgm/conversion tables stop official display, sources are opened read-only, artifacts stay under the run via `require_run_artifact`, and JSON uses `ensure_ascii=False` with a CLI UTF-8 stdout reconfigure.

The ship-stopper is operand licensing: `resolve_operand` hashes a one-field `operand_view`, while approve/audit hash the full licensed `field_ids` list. A grid (or any multi-field) `culvert_operand` token that audit classifies effective will still compute as `missing_operand`. Tests hide this by creating one evidence id per role.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Multi-field operand tokens never license a takeoff binding

**File:** `src/kcs_core/takeoff.py:249-266`
**Issue:** `culvert_operand` approval hashes `{evidence_hash, convention_hash, field_ids}` for the **whole** licensed list (`culvert.operand_view(..., field_ids=ids)` then `_operand_token`). Audit recomputes that same view from the stored list (`audit._current_hashes` passes `stored["field_ids"]`). Takeoff instead does:

```python
view = culvert.operand_view(run_dir, eid, field_ids=[fid])
...
token_valid(row, view)
```

`summary_hash` includes `field_ids`, so a token issued for `["cell-A", "cell-B"]` does not match a view hashed with `["cell-A"]`. Every binding to one cell of an approved grid (the documented D-14 shape: one evidence, many field ids) returns `operand_not_approved`, collapsed to line status `missing_operand`. Independent fields still compute only because `_culvert_run` mints one evidence id per role with `field_ids: [eid]`.

The inverse hole is also unguarded: there is no `fid in licensed_field_ids` check. A fix that only switches to the stored list without that membership test would let any extract-confirmed field on that evidence through.

**Fix:** Recompute today’s view the same way audit does, then require the bound field to be on that license:

```python
try:
    view = culvert.operand_view(run_dir, eid)  # field_ids=None → stored list
except (CulvertError, pdfimg.PdfImgError) as e:
    return {**out, "state": "operand_not_approved",
            "reason": "; ".join(getattr(e, "errors", None) or [str(e)])}
if fid not in set(view.get("field_ids") or []):
    return {
        **out,
        "state": "operand_not_approved",
        "reason": f"field {fid} is not on the culvert_operand license for {eid} (D-14)",
    }
if not any(
    row.get("gate") == "culvert_operand"
    and str(row.get("evidence_id") or "") == eid
    and fid in {str(f) for f in (row.get("field_ids") or [])}
    and token_valid(row, view)
    for row in _approval_rows(run_dir)
):
    return {
        **out,
        "state": "operand_not_approved",
        "reason": f"no token_valid culvert_operand row covers {eid} field {fid} (D-14)",
    }
```

Add a test that approves two field ids on one evidence (a grid) and binds only one of them in `rect_lwh_n` / `len_area`.

## Warnings

### WR-01: `sum_parts` is order-dependent and fails closed on a parent listed first

**File:** `src/kcs_core/takeoff.py:1377-1385` and `src/kcs_core/takeoff.py:1508-1524`
**Issue:** `compute` walks `lines.json` once. `_compute_line` for `sum_parts` looks up `computed.get(p)` from **already processed** children. The CUL-01 test happens to list the detail before the rollup. A natural payload with the parent first (`parts: ["c30-body-g1"]` then the detail group) yields `missing_operand` / “not computable yet” even though every part is present and would compute. That is fail-closed (not a silent 0) but it is still a wrong named state for a valid grouping.

**Fix:** Either topological-sort groups so every `parts` id is computed first, or iterate until `computed` stops growing (cap at `len(groups)` and then mark leftover parents `missing_operand`). Refuse cycles.

### WR-02: `edit_lines` can attach a procurement role that `propose_lines` refuses

**File:** `src/kcs_core/takeoff.py:648-651` (propose guard at `372-381`)
**Issue:** `propose_lines` rejects `purchase_qty` / `stock_qty` / `order_qty` (CUL-06, D-10). `set_role` only checks that payload has `role`, `evidence_id`, and `field_id`, then writes `target["roles"][payload["role"]]`. An edit can hang a commercial count on an otherwise geometric line. Extra roles are ignored by the formula lambda so the number is not multiplied — but the refused quantity is now stored on the official line group and hashed into the `culvert_takeoff` token.

**Fix:** In the validation pass, reject `payload["role"] in _PURCHASE_ROLES` with the same wording as propose, and optionally reject roles outside `FORMULAS[target["formula"]][0]` (plus collapse-synthesized `unit_volume`/`count` if you allow those).

### WR-03: `propose_lines` does not require one binding per formula parameter

**File:** `src/kcs_core/takeoff.py:335-405`
**Issue:** The module contract is “one binding per parameter role”. Unknown formulas are refused; missing roles are not. `rect_lwh_n` with only `length` writes `lines.json`, then `_compute_line` hits `KeyError` in the lambda and reports `missing_operand`. That is fail-closed at compute, but the proposal checkpoint will ask the engineer to approve a group that cannot evaluate.

**Fix:** After reading `formula`, require `set(FORMULAS[formula][0]) <= set(roles)` (and for `sum_parts`, a non-empty `parts` list). Collect errors and refuse the whole list, same as unknown formulas.

### WR-04: Grid-cell `conflict_group` never blocks a takeoff operand

**File:** `src/kcs_core/takeoff.py:268-276` and `src/kcs_core/culvert.py:2419-2459`
**Issue:** D-16 says a disagreeing `conflict_group` must not become an operand. `resolve_operand` reads `record.get("conflict_group")` then `conflict_state`. For `kind == "grid"`, `record` is the whole grid JSON, not the bound cell. `conflict_state` only walks `culvert/proposals` and `culvert/xlsx` — it never opens `culvert/grids`. `apply_batch_edits` can set `conflict_group` on a grid cell. Two disagreeing grid cells in one group still resolve `state: ok` and enter `FORMULAS`.

**Fix:** In `resolve_operand`, if `kind == "grid"`, take `conflict_group` from the cell whose `id == fid`. Extend `conflict_state` to scan `culvert/grids/*.json` cells the same way it scans xlsx cells.

### WR-05: Exclusions match `scope_id` only, not the listed identity

**File:** `src/kcs_core/takeoff.py:566-573` and `src/kcs_core/takeoff.py:1509-1521`
**Issue:** `propose_exclusions` stores dossier identities (`vữa M100`, móng giật cấp, …). `compute` does `excluded.get(group["scope_id"])`. A listed identity that is not exactly a takeoff `scope_id` is persisted, never applied, and the line is still computed and summed. The CUL-08 test only passes because it uses `identity == scope_id == "m100-mortar"`. Binding-level `status: observed_out_of_scope` still works; the exclusions file does not.

**Fix:** Match on `scope_id`, and also on a stable identity key you document (e.g. `material`, or `f"{material}:{component}"`). If identity is defined to be `scope_id`, validate that at propose time against `lines.json` and refuse unknown identities so a listed-but-unmatched exclusion cannot exist.

### WR-06: `_UNIT_TOKENS` is bound twice; OCR unit detection loses `tấn` / `m²`

**File:** `src/kcs_core/culvert.py:54` and `src/kcs_core/culvert.py:785-800`
**Issue:** The module sets `_UNIT_TOKENS` to a set including `km`, `tấn`, `m²`, `m³`, then rebinds the name to a tuple (`ton`, `%`, `cai`, …) used by `_unit_like_row`. `_has_unit_token` looks up the name at call time, so it uses the tuple. `CONVENTION_UNITS` even comments that it “never merges the two `_UNIT_TOKENS` bindings”. After the rebind, a cluster whose only unit token is `tấn` or `m²` is not a unit for the PDF-09 `missing_unit` check, and `%` / `cai` newly count as units. Phase 11 convention writes go through `CONVENTION_UNITS`; this split still poisons any takeoff operand that originated as OCR/grid text with those tokens.

**Fix:** One frozen vocabulary (or a single alias map). `_has_unit_token` should casefold and share `CONVENTION_UNITS` (plus the OCR-only tokens you actually want). Delete the first assignment.

### WR-07: `_bind_mass` can raise `InvalidOperation` out of `compute`

**File:** `src/kcs_core/takeoff.py:1094-1097`
**Issue:** `propose_rule` persists caller kg/m rows as given. An approved row with missing/`None` `kg_per_m` hits `_dec(None)` → `Decimal("None")` → `decimal.InvalidOperation`. That is not converted to `TakeoffError` and is not caught by `op_culvert_takeoff_compute` (`InvalidOperation` is `ArithmeticError`, not `ValueError`). The CLI/MCP path traces instead of a five-key envelope. `_apply_conversion` already catches this for factors.

**Fix:** Validate kgm rows at propose/approve (`diameter` token + Decimal `kg_per_m` + locator), and wrap the multiply:

```python
try:
    line["kg"] = str(_dec(line["raw"]) * _dec(row.get("kg_per_m")))
except (ArithmeticError, ValueError, decimal.InvalidOperation):
    return (
        f"approved kg/m for diameter {diameter} is not a Decimal: "
        "length is shown without a mass (CUL-05, T-11-09)"
    )
```

### WR-08: XLSX cached numbers enter operands via `str(float)`

**File:** `src/kcs_core/culvert.py:1907-1909` (parser `src/kcs_core/culvert.py:92-100`)
**Issue:** `cell_record` does `record["cached"] = str(cached)` and `_decimal_str(cached)` on openpyxl `data_only=True` values. When `cached` is a Python float, `str(cached)` is the IEEE repr (`438.18999999999994` is the template example this repo already cites). `_decimal_str` accepts that token and `Decimal(text)` keeps it. `resolve_operand` then `_dec(raw)` and `FORMULAS` multiply the contaminated string. Extract-confirm hashes the bad value rather than refusing it.

**Fix:** Never persist `str(float)`. Prefer the formula-side literal when the cell is not a formula; for cached formula results, convert with a Decimal-safe path (e.g. format through a decimal quantize the engineer still has to confirm, or read the cached value from the XML as a decimal string). Reject a `value` that is not already a decimal-literal string at operand resolve.

## Info

### IN-01: Rounding survey treats any formula containing the substring `SUM` as a total

**File:** `src/kcs_core/takeoff.py:727-728`
**Issue:** `step = "total" if ("SUM" in text or "SUBTOTAL" in text) else "line"` classifies `SUMPRODUCT`, `SUMMARY`, etc. as `total`. Candidates are not auto-approved, so this is a noisy survey rather than a wrong official number.

**Fix:** Match function names with a regex (`\bSUM\(` / `\bSUBTOTAL\(`) instead of substring search.

### IN-02: Stale comments around formulas and `_UNIT_TOKENS`

**File:** `src/kcs_core/takeoff.py:300` and `src/kcs_core/culvert.py:66-67`
**Issue:** `propose_lines` still says “one of the five FORMULAS” but `FORMULAS` has six keys (`steel_len` included). `culvert.py` has a leftover comment fragment between `_has_unit_token` and `_PATCH_KEYS` (“# records (a pdf field and an xlsx cell…”). Neither changes runtime behavior.

**Fix:** Say “closed FORMULAS registry”. Delete the orphaned comment.

---

_Reviewed: 2026-09-16T13:30:41Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
