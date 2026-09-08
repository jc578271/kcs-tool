---
phase: 04-remaining-quantities-and-lift-cut
reviewed: 2026-09-02T07:18:55Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - src/kcs_cli/main.py
  - src/kcs_core/lift.py
  - src/kcs_core/reconcile.py
  - src/kcs_core/result.py
  - src/kcs_core/area.py
  - tests/fixtures/lift_envelope.dxf
  - tests/fixtures/lift_envelope_asymmetric.dxf
  - tests/fixtures/reconcile_nen_row.json
  - tests/fixtures/tonghop_k95_excerpt.json
  - tests/fixtures/tonghop_k98_excerpt.json
  - tests/test_lift.py
  - tests/test_reconcile.py
findings:
  critical: 1
  warning: 12
  info: 3
  total: 16
status: issues_found
---

# Phase 4: Code Review Report

**Reviewed:** 2026-09-02T07:18:55Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** issues_found

## Summary

Phase 4 remaining-quantity and lift-cut code is mostly Decimal-aware and fail-closed on the happy path: `le` cannot be a reconstruction operand, signed overrun is preserved, write-gate path checks refuse a recorded source and a path outside the run, and preview hashes bind section tokens. Several trust-boundary and audit holes remain. The one Critical is an uncaught `VolumeError` on `kcs remaining --start/--end`. Warnings concentrate on the lift range-id gate (`or` instead of `and`), unused `current_nen` corroboration, preview hatches that are not solid fills, thickness/shortfall fields that do not match clipped geometry, and CLI lift defaults that never reload `lift_profile.json`.

## Critical Issues

### CR-01: `kcs remaining --start/--end` crashes on `VolumeError`

**File:** `src/kcs_cli/main.py:262-268` (call chain `src/kcs_core/reconcile.py:313-322`)
**Issue:** `reconcile_run` calls `compute_aea` when both `start` and `end` are set. `VolumeError` is a bare `Exception` (not `ValueError`). `_cmd_remaining` only catches `(ReconcileError, OSError, ValueError)`, so a bad station, empty series, or other AEA domain error dumps a traceback instead of printing `e.errors` and returning 1. `remaining.json` has already been written, so the crash happens after a partial persist. Future MCP wrapping the same core function would see the same leak.
**Fix:** Wrap at the shared call site so every consumer gets `ReconcileError`:

```python
# src/kcs_core/reconcile.py — inside reconcile_run, around the compute_aea call
from kcs_core.calc import VolumeError, compute_aea

try:
    result = compute_aea(
        _remaining_table(rows),
        start,
        end,
        series=["remaining_before_current", "current_lot", "remaining_after_current"],
    )
except VolumeError as e:
    raise ReconcileError(list(e.errors)) from e
```

## Warnings

### WR-01: Lift range gate does not bind `range_id`

**File:** `src/kcs_core/area.py:389-393`
**Issue:** The write-gate predicate is `(t.get("gate") == "range" or t.get("range") == range_id)`. A token with `"gate": "range"` for range `R1` therefore licenses a commit of range `R2` whenever the preview-hash canonical matches. `range_approval_token` stores both fields; the `or` drops the range identity half of D-13/D-16. Geometry is still hash-bound, but the named range approval is not.
**Fix:**

```python
if not any(
    t.get("approved") is True
    and t.get("gate") == "range"
    and t.get("range") == range_id
    and token_valid(t, canonical)
    for t in tokens
):
    errors.append(f"missing or unapproved lift range gate: {range_id} (D-13, D-16, T-04-01)")
```

### WR-02: Workbook `current_nen` is never a reconciliation check

**File:** `src/kcs_core/reconcile.py:35-36` and `117-157`
**Issue:** D-03 says the matching workbook current-lot column is corroboration and a reconciliation check, not a selector. `ReconcileMapping.current_nen` is validated against `le` and duplicate aliases, then ignored. `reconcile_station` `get()`s `bvtc`, `prior_nen`, `con_lai`, and `tong_nt` only. A workbook current-nền cell that disagrees with the selected k_region sum never sets `mismatch` and never appends a checkpoint. Operators can finalize a current_lot that the workbook contradicts.
**Fix:** After computing `current_lot`, when `mapping.current_nen` is set:

```python
workbook_current = get(mapping.current_nen, "current nền")
# ... after current_lot is computed, once errors is empty ...
if workbook_current is not None and current_lot != workbook_current:
    if status == "ok":
        status = "mismatch"
    checkpoints.append("workbook_current_nen_mismatch")
```

Also persist `workbook_current_nen` on `ReconcileRow` next to `workbook_con_lai`.

### WR-03: Preview DXF hatch is a pattern named SOLID, not a solid fill

**File:** `src/kcs_core/lift.py:675-676`
**Issue:** `hatch.set_pattern_fill("SOLID")` leaves `dxf.solid_fill == 0` and `pattern_type == 1`. `set_solid_fill()` is the API that sets `solid_fill == 1`. Overlay hatches will not render as the D-14/D-15 SOLID fill; AutoCAD will look up a hatch pattern named SOLID. `commit.json` still says `"hatch": "SOLID"`, so a host that copies the overlay code inherits the same bug.
**Fix:**

```python
hatch = msp.add_hatch(dxfattribs={"layer": layer, "color": color})
hatch.set_solid_fill(color=color)
hatch.paths.add_polyline_path(ring[:-1] if ring[0] == ring[-1] else ring, is_closed=True)
```

### WR-04: `thickness_actual` is not the clipped band height

**File:** `src/kcs_core/lift.py:271-278`
**Issue:** Every non-remainder band is built with `partial=False` and `thickness_actual=thickness_cfg`. Envelope clip reduces geometry/area, but the preview table and DXF label still claim the configured thickness. Reproduced: envelope height 0.20 m, K98 2×0.15 m → second K98 area is 0.425 (0.05 m × 8.5 m) while `thickness_actual` stays `0.15` and `partial` is false. D-14/D-15 require actual thickness on the table and label. Only the leftover K95 remainder currently sets `thickness_actual < configured`.
**Fix:** Derive actual thickness from the clipped geometry (e.g. `Decimal(str(geom.bounds[3] - geom.bounds[1]))` once `polys` is non-empty), set `partial=True` when it is below configured by more than the existing 1e-9 epsilon, and keep D-06's extra leftover band only for the K95 remainder below the K98 stack.

### WR-05: `kcs lift --preview` never reads `lift_profile.json`

**File:** `src/kcs_cli/main.py:169-175`
**Issue:** Every preview constructs a fresh `LiftProfile(2, 0.15, 0.25, 8.5, 8.5)` in the CLI driver, then optionally merges `--override`. `write_lift_profile` is called afterward and never loaded back. D-08 is one approved profile for the range; a second section preview without `--override` silently reverts to sample defaults. Profile defaults also live in the argparse driver, against the thin-CLI rule.
**Fix:** Put sample defaults on a `LiftProfile.sample()` (or `load_lift_profile(run_dir)` that falls back to sample), load `run_dir/lift_profile.json` when present, then apply `--override`. Keep numbers out of `_cmd_lift`.

### WR-06: Section override is fail-open

**File:** `src/kcs_core/lift.py:91-107`
**Issue:** Unknown keys are skipped. A typo (`k98_half_width` from the Tong hop fixture, `left_extnet`) applies nothing and still produces an approvable preview. `k98_lift_count=-1` is accepted: `range(1, 0)` emits no K98, `remaining_top = upper_ref - (-1)*thickness` starts K95 *above* the confirmed reference. Zero `k95_lift_thickness` raises `decimal.DivisionByZero`, which `_cmd_lift` also does not catch (`ArithmeticError` is not in its `except`).
**Fix:** Reject keys outside `_ALLOWED_OVERRIDES`. Require `k98_lift_count >= 0` and all thicknesses/extents `> 0`. Raise `LiftError` naming the field.

### WR-07: K95 shortfall target is envelope bbox, not the envelope

**File:** `src/kcs_core/lift.py:284-298`
**Issue:** K95 width is specified to follow the envelope, not the 8.5 m K98 cap. The code sets `k95_left/right` from `envelope.bounds` vs centerline, then runs the same D-11 check `achieved < extent - 1e-9`. A tapered envelope is always narrower than its bbox on some bands, so every such K95 component is flagged `clipped` and gets a shortfall warning even though the clip is exactly the confirmed envelope. `preview_canonical` uses the same comparison without the 1e-9 epsilon (`lift.py:363`), so section-level `clipped` can disagree with the warning list.
**Fix:** For K95, set `width_target` to the achieved envelope width (or omit shortfall). Keep D-11 shortfall only for K98 vs `left_extent`/`right_extent`. Use one comparison helper for warnings and `clipped`.

### WR-08: Left shortfall is copied onto the right component

**File:** `src/kcs_core/lift.py:228-256`
**Issue:** `lift_warnings` is shared across both sides. After L is appended, R's `warnings=list(lift_warnings)` includes L's shortfall. Reproduced on `lift_envelope_asymmetric.dxf`: R K98 components list both `L shortfall: 5.45` and `R shortfall: 5.26`. Per-component preview rows and commit metadata then attribute the wrong side. Section-level `warnings` is the combined list and is fine.
**Fix:** Compute a per-side warning list (or append to `lift_warnings` only after both components are built, and store `side_warnings` on each component).

### WR-09: `--k-areas` JSON numbers enter quantity math as floats

**File:** `src/kcs_cli/main.py:251-257`
**Issue:** `json.loads` without `parse_float=Decimal` turns `{"kr": 11.84}` into binary float, then `_dec` does `Decimal(str(value))`. That is the exact contamination path the stack forbids (template cached `438.18999999999994`). Tests happen to use strings; the CLI trust boundary does not require them.
**Fix:**

```python
kareas = json.loads(
    Path(args.k_areas).read_text(encoding="utf-8"),
    parse_float=Decimal,
)
```

Reject non-`Decimal`/str values in `_dec` rather than `str(float)`.

### WR-10: Mismatch/overrun still writes `remaining_volume.json`

**File:** `src/kcs_core/reconcile.py:310-322`
**Issue:** D-01 pauses on workbook disagreement; D-04 pauses on signed overrun. `write_remaining` always runs, then `_overrun_gate` only blocks `finalize=True`. `compute_aea` + `write_remaining_volume` still run for `--start/--end` on mismatch rows and on overrun without finalize. A later consumer can treat `remaining_volume.json` as an approved total while `remaining.json` status is `mismatch`/`overrun`.
**Fix:** Skip AEA persist unless every row is `ok`, or unless `finalize=True` and the overrun token matched. Keep writing `remaining.json` for the checkpoint.

### WR-11: `le` can still be a comparison column

**File:** `src/kcs_core/reconcile.py:73-81`
**Issue:** D-01 excludes lề from every operand *and comparison*. `_validate_roles` only refuses `le` as BVTC / prior nền / current nền. Mapping `le` as `con_lai` or `tong_nt` compares reconstructed nền against a shoulder cell and can raise `workbook_*_mismatch` (or, if numbers coincide, a false `ok`).
**Fix:** Also reject `mapping.tong_nt in le` and `mapping.con_lai in le`, same error shape as the operand checks.

### WR-12: `test_write_gate` passes without testing the range gate

**File:** `tests/test_lift.py:93-109`
**Issue:** First `assert_lift_writable` call has no `sections.json`, so `assert_writable` raises `no sections.json` wrapped as `LiftError`. The test only checks `pytest.raises(LiftError)`, then writes a range token *without* `gate`, `summary_hash`, or confirmed sections, and only asserts that a source-path output raises. It does not prove D-13/D-16 range refusal. `test_write_gate_source_and_range` covers the real gate; this tracer test still claims the contract.
**Fix:** Match on the error text (`range` / `source`), or delete this tracer now that `test_write_gate_source_and_range` exists.

## Info

### IN-01: Duplicate missing-prior error

**File:** `src/kcs_core/reconcile.py:125-129`
**Issue:** `get()` already appends `missing area for prior nền alias {a}`; the following loop appends the same string again when `v is None`.
**Fix:** Drop the extra loop; `get()` is enough.

### IN-02: Unreachable `--preview/--commit` fallback

**File:** `src/kcs_cli/main.py:219-221`
**Issue:** `add_mutually_exclusive_group(required=True)` already rejects a lift command with no action. The stderr print is dead.
**Fix:** Remove it.

### IN-03: `component_id` lift index disagrees with the label

**File:** `src/kcs_core/lift.py:244-247` and `678`
**Issue:** `component_id` uses global `band_seq` (`sec:K95-L03-L` after two K98 bands) while the DXF/commit label uses per-class `lift_index` (`K95-L01-L`). D-15 traceability still works via xdata, but the human-visible number is not the stable id.
**Fix:** Use one index (prefer per-class `lift_index`, matching the `K95-L07-L` label shape) in both `component_id` and the label.

---

_Reviewed: 2026-09-02T07:18:55Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
