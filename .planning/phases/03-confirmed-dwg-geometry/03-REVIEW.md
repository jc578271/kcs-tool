---
phase: 03-confirmed-dwg-geometry
reviewed: 2026-08-30T16:45:00Z
depth: standard
files_reviewed: 13
files_reviewed_list:
  - src/kcs_core/cad.py
  - src/kcs_core/profile.py
  - src/kcs_core/geometry.py
  - src/kcs_core/area.py
  - src/kcs_core/result.py
  - src/kcs_cli/main.py
  - tests/conftest.py
  - tests/test_cad.py
  - tests/test_profile.py
  - tests/test_geometry.py
  - tests/test_area.py
  - tests/test_confirm.py
  - pyproject.toml
findings:
  critical: 5
  warning: 8
  info: 2
  total: 15
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-08-30T16:45:00Z
**Depth:** standard
**Files Reviewed:** 13
**Status:** issues_found

## Summary

Phase 3 tracer paths (existing-design = 20, unavailable kinds as `total: None`, no `make_valid`, unsigned lobe sums, paused payload without `totals`, `assert_writable` on missing/stale/duplicate, CAD text not used as K identity, core never opens `.dwg`, `kcs areas` writes then exits 2) are implemented and the tests lock those shapes. They do **not** prove the repair/re-confirm loop, bulge IR, or profile persistence.

The defects below break D-05/T-03-07 (re-confirm never restores a matching token), MAP-03/D-08/D-10 (apply/reject do not change linework or totals), bulge densification (appended chords, not replaced arcs), and D-06 (`kcs discover` rewrites `profile.json`).

## Critical Issues

### CR-01: Re-confirm cannot restore compute — ledger first-token wins

**File:** `src/kcs_core/area.py:225-233` (caller), `src/kcs_core/result.py:179-190` (append)
**Issue:** `write_approvals` appends. `_token` returns the **first** ledger row for that section. D-05 / 03-02 require: change invalidates the token, `confirm_section` again, then compute proceeds. After `apply_repair` or a legitimate re-confirm, the new hash is appended but compute/`assert_writable` still hash-check the stale first token and raise `summary hash mismatch`. The documented recovery path is unreachable. `token_valid` also ignores `approved`.
**Fix:** Treat the ledger as append-only audit and resolve the **last** approved token; require `approved is True`.

```python
def _token(run_dir: Path, section_id: str) -> dict | None:
    approvals_path = run_dir / "approvals.json"
    if not approvals_path.exists():
        return None
    approvals = json.loads(approvals_path.read_text(encoding="utf-8"))
    match = None
    for token in approvals:
        if token.get("section") == section_id and token.get("approved") is True:
            match = token
    return match
```

Also set `token_valid` to require `approved` on both `ApprovalToken` and dict forms. Add a test: confirm → mutate/apply_repair → confirm again → `compute_section_areas` succeeds.

### CR-02: `apply_repair` does not apply after-coordinates to working linework

**File:** `src/kcs_core/geometry.py:397-422`, `src/kcs_core/area.py:103-193`
**Issue:** 03-04 requires apply to put that proposal's `after` coordinates into the section's working linework. Implementation only appends `{proposal_id, kind, after}` onto `summary["repairs"]`. Entity `points` are unchanged. `_build_kind_geometry` reads `entities[h]["points"]` only — it never consults `repairs`. Bridge proposals set `after == before`, so even a literal apply would add no segment (plan: "propose a straight segment between those exact points"). Accepting a trim/bridge/closure therefore cannot close an open pair; compute still emits the unclosed exception (D-14/D-16) after the user approved the repair.
**Fix:** Mutate the confirmed entities (trim-extend: replace the matching endpoint; bridge/closure: insert a confirmed closure segment with the two `after` points). Have `_build_kind_geometry` consume those updated points (or apply `summary["repairs"]` before polygonize). For bridges, `after` must be the new segment, not a copy of `before`. Re-confirm remains required (D-05).

### CR-03: Reject exclude/repick never reaches confirm or totals

**File:** `src/kcs_core/geometry.py:425-469`, `src/kcs_core/profile.py:190-218`, `src/kcs_core/area.py:281-314`
**Issue:** D-10 / T-03-04: exclude must keep the affected kind off approved totals; repick must force the next confirm to supply replacement handles. `reject_repair` writes `exceptions.json` / `repick.json` and stops. `confirm_section` does not read `repick.json`. `compute_areas` / `_build_kind_geometry` do not read `exceptions.json`. Exclude is a sidecar the quantity path ignores; the operator can re-confirm the same handles after a repick.
**Fix:** On confirm, refuse any handle listed in `repick.json` for that role. On compute, treat `exceptions.json` entries as named GEO-02 exceptions and omit those kinds/sections from approved totals / `kind_totals` (same shape as invalid rings). Wire a test that exclude actually drops the kind from `compute_section_areas`.

### CR-04: Bulge densification appends arc samples onto chord vertices

**File:** `src/kcs_core/cad.py:56-71` (LWPOLYLINE), `src/kcs_core/cad.py:81-85` (POLYLINE)
**Issue:** Must-have densification is wrong. For a bulged LWPOLYLINE the original chord vertices are kept, then `virtual_entities()` ARC `flattening(0.1)` points are **concatenated**. Area/linework consumers walk `points` in order, so the IR is chord + arc tail (self-overlap / sliver), not an arc-replaced polyline. `flattening(0.1)` is a magic float sagitta. Old-style `POLYLINE` vertices drop bulge entirely (`Decimal(0)`), so arcs become chords — the pitfall this code claims to avoid. Tracer tests only assert `len(points) > 2` and first bulge == 1.
**Fix:** Walk segments; if bulge == 0 keep the vertex; if bulge != 0 replace that segment with ordered flattened arc points (omit duplicated joints). Do the same for `POLYLINE` bulge. Keep a documented sagitta in profile units, not a bare `0.1`. Assert densified points lie off the chord and preserve start/end order.

### CR-05: `kcs discover` overwrites `profile.json` with the hardcoded default

**File:** `src/kcs_cli/main.py:167-173`
**Issue:** Every discover builds `_default_profile()` (version `"1"`, HT/TK/CLOSE only) and `write_profile`s it. A promoted profile (D-06) or edited rules are destroyed on the next region scan. `discover()` itself never uses `profile` for filtering, so the write is pure clobber.
**Fix:** Load `profile.json` when present; write the default only on first discover.

```python
profile_path = run_dir / "profile.json"
if profile_path.exists():
    profile = load_profile(run_dir)
else:
    profile = _default_profile()
    write_profile(run_dir, profile)
```

## Warnings

### WR-01: Low-confidence evidence is dropped from `sections.json`

**File:** `src/kcs_core/result.py:45-53`
**Issue:** D-02 requires nearest-label evidence (`nearest_text`, `distance`, `handle`) to be visible. `SectionProposal.evidence` exists in memory; `_to_dict` omits it. CLI `kcs discover` persists `confidence` without the evidence an operator would review.
**Fix:** Include `"evidence": obj.evidence` in the `SectionProposal` branch (and round-trip it in the discover CLI test).

### WR-02: IR skips the sample drawing's dominant entity types

**File:** `src/kcs_core/cad.py:99-151`
**Issue:** `parse_dxf` keeps LWPOLYLINE, LINE, POLYLINE, TEXT. Census of the sample excerpt: INSERT 36024, MTEXT 29722, TEXT 26715, HATCH 966, LINE 69108. Station labels in MTEXT and geometry inside INSERTs never enter `discover`. Region-bounded proposals on the real DWG will miss sections / roles that the tracer (pure TEXT + LWPOLYLINE) never exercises.
**Fix:** Parse MTEXT (`plain_text()` / insert), explode or record INSERT with transform, and at least inventory HATCH handles as K-region candidates. Fail closed with a named skip list for unsupported types rather than silent drop.

### WR-03: Area totals take IEEE `shapely.area` through `float()` coordinates

**File:** `src/kcs_core/area.py:51-53`, `src/kcs_core/area.py:127-128`, `src/kcs_core/area.py:141-143`, `src/kcs_core/area.py:188-190`
**Issue:** Every vertex is `float(p["x"])` before `LineString`/`Polygon`. Approved m² is `Decimal(str(poly.area))` with no quantize. Shapely is the agreed engine, but this is the exact float contamination Phase 2 forbade for quantities (`438.18999999999994` class). Non-axis-aligned CAD will put binary artifacts into `areas.json` and AEA inputs. `_compute_pair` still marks status `approved` when every ring is an exception and `total` is `Decimal(0)` — distinct from D-07 `None`, but a complete run will add that 0 into `kind_totals`.
**Fix:** Keep the shapely seam, then `quantize` with the documented mode before totals. Do not treat an all-exception kind as an approved 0 if downstream AEA would consume it; use `None` + exceptions or a non-approved status.

### WR-04: `$INSUNITS` / `$MEASUREMENT` are read and then ignored

**File:** `src/kcs_core/cad.py:96-97`, `src/kcs_core/area.py:308-314`
**Issue:** T-03-03 / 03-01 must-have: persist `insunits` and effective `gap_tolerance` on `areas.json`. `parse_dxf` records the header; `compute_areas` writes only `run_status` / `sections` / optional `totals`. Coordinates are treated as metres regardless of INSUNITS 4 (mm) or 0 (unitless). Pitfall 1 is a 10⁶× area error. `units_confirmed` on the summary is never checked.
**Fix:** Copy `insunits`, `measurement`, profile version, and effective gap/units onto `areas.json`. Refuse `compute_section_areas` unless `units_confirmed` is true (or an equivalent checkpoint).

### WR-05: CLI `--section` is parsed and ignored

**File:** `src/kcs_cli/main.py:182-186`, `src/kcs_cli/main.py:195-208`, `src/kcs_cli/main.py:293-300`
**Issue:** `kcs confirm --section` never compared to `summary["section_id"]` — a mismatched file still confirms. `kcs areas --section` never filters; the whole run is computed (and may exit 2 because some other section is unanswered).
**Fix:** Confirm: refuse when `args.section != summary["section_id"]`. Areas: if `--section` is set, compute that id (still paused/complete per `sections.json` policy, documented).

### WR-06: Profile color/linetype match uses raw DXF values, not resolved ByLayer

**File:** `src/kcs_core/cad.py:107-108`, `src/kcs_core/profile.py:74-80`
**Issue:** `aci=e.dxf.color` is 256 for BYLAYER; `linetype` is often `ByLayer`. Sample layers encode meaning in color/linetype (e.g. `DP-TN-DuongTuNhien` DASHED). `propose_candidates` will not match color/linetype rules against typical ByLayer linework; only exact layer-name rules work.
**Fix:** Resolve ACI and linetype through the layer table at parse time; store both raw and resolved on `CadEntity`.

### WR-07: Run-level `assignments.json` is not merged at confirm/compute

**File:** `src/kcs_core/profile.py:190-218`, `src/kcs_core/area.py:44-48`
**Issue:** `discover(assign=)` persists `assignments.json` (D-03). `confirm_section` writes the caller’s summary as-is. `_owned_handles` uses `summary["assignment"]` only. If the operator confirms without copying the run map into the summary, a previously assigned handle is unowned/shared again and compute/`assert_writable` refuse (or double-count if `blocked` was false).
**Fix:** In `confirm_section`, merge `run_dir/assignments.json` into `summary["assignment"]` (summary wins on conflict, or refuse mismatch). Tests already do this by hand.

### WR-08: Crossing lines that do not vertex-in-region are dropped

**File:** `src/kcs_core/geometry.py:46-59`
**Issue:** `_entity_in_region` / `_entity_in_slice` test vertices and TEXT insert only. A LINE/LWPOLYLINE that spans the bbox with both ends outside is omitted, so a section can be confirmed incomplete. Dual-region D-03 only sees vertices that land in two slices.
**Fix:** Treat an entity as in-region if any segment intersects the closed bbox, not only if a vertex is inside.

## Info

### IN-01: `propose_repairs` is not on the CLI

**File:** `src/kcs_cli/main.py:211-226`
**Issue:** `kcs repair` only accept/reject. Nothing in the driver calls `propose_repairs`, so `repairs.json` is tests-only unless a caller uses the Python API.
**Fix:** Add `kcs repair --propose` (or run it from discover) once CR-02/CR-03 are real.

### IN-02: Trim intersection uses builtin `round` on floats

**File:** `src/kcs_core/geometry.py:256-268`, `src/kcs_core/geometry.py:355-361`
**Issue:** `_line_intersection` is float; `round(..., 6)` is banker's rounding the rest of the core forbids. Distance itself is Decimal. Fine for the 3.0 tracer; not for audit-grade after-coordinates.
**Fix:** Intersect in Decimal or quantize with an explicit `ROUND_HALF_UP` after `Decimal(str(...))`.

---

Threat-model items that hold on the tracer: D-07 unavailable is `None` not `Decimal(0)`; D-16 has no `make_valid`; D-13 sums unsigned shapely areas; D-11 omits `totals` while paused; D-15 uses confirmed `k_regions[].class` plus `provenance_text`; `parse_dxf` refuses `.dwg` and never talks to AutoCAD; `kcs areas` writes `areas.json` then exits 2 when paused.

_Reviewed: 2026-08-30T16:45:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
