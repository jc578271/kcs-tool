---
phase: 03-confirmed-dwg-geometry
reviewed: 2026-09-01T07:47:46Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/area.py
  - src/kcs_core/cad.py
  - src/kcs_core/geometry.py
  - src/kcs_core/profile.py
  - src/kcs_core/result.py
  - tests/conftest.py
  - tests/fixtures/bvhc_dot13_excerpt.dxf
  - tests/fixtures/census.json
  - tests/fixtures/dummy_source.dwg
  - tests/fixtures/tracer_section.dxf
  - tests/test_area.py
  - tests/test_cad.py
  - tests/test_confirm.py
  - tests/test_geometry.py
  - tests/test_profile.py
findings:
  critical: 2
  warning: 11
  info: 4
  total: 17
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-09-01T07:47:46Z
**Depth:** standard
**Files Reviewed:** 17
**Status:** issues_found

## Summary

Plans 06–08 closed the previous blockers (last-token recovery, apply-to-linework, post-confirm exclude/repick, bulge densify, profile clobber, units copied onto `areas.json`, `kcs repair --propose`). Tracer gates still hold: unavailable is `None`, no `make_valid`, unsigned lobes, paused omits `totals`, DWG never opened.

Two quantity bugs remain on paths the new CLI actually exposes. Duplicate parseable labels with the same canonical station emit two `sec-{id}` rows; `compute_areas` then adds the same confirmed summary twice (`20` → `40`). `kcs repair --propose` then `--reject --path exclude` before confirm writes `section_id: null`, so the exclusion never reaches compute. Several D-02/D-03/D-07/D-09 gates are still advisory (ignored `--section`, dropped evidence, vertex-only region test, approved zeros).

## Narrative Findings (AI reviewer)

Live proofs (throwaway `uv run python` against current `kcs_core`, not the tracer suite): two `Km30+620` TEXT entities in one region → `sections.json` ids `['sec-30620','sec-30620']` → `totals['existing-design'] == '40'`. Reject-exclude before confirm → exception `section_id: None` → later compute status `approved`. `units_confirmed=False` → `assert_writable` ALLOWED, `compute_areas` RAISES. Empty `as-built` without `not_applicable` → `approved` / `Decimal(0)`.

## Critical Issues

### CR-01: Duplicate station labels double `kind_totals`

**File:** `src/kcs_core/geometry.py:112-144` (discover), `src/kcs_core/area.py:328-346` (sum)
**Issue:** `discover` emits one proposal per parseable TEXT, with `section_id=f"sec-{st.canonical_id}"`. Two labels of the same station (`Km30+620` on both sides of a sheet, or `Km30+620` plus compact `30620`) become two slices that share one id. `write_sections` keeps both rows. `compute_areas` iterates discovered rows, overwrites `sections[sid]`, but **adds** `kind_totals` once per row. Proven: 10×2 m ring (area 20) yields `run_status: complete` and `totals['existing-design'] == '40'`. Duplicate chainage text is normal on the sample sheets.
**Fix:** Collapse labels by `canonical_id` before slicing (one section per station; extra TEXT is evidence, not a second slice). De-dupe `section_id` in `compute_areas` as a backstop:

```python
seen: set[str] = set()
for sec in discovered:
    sid = sec["section_id"]
    if sid in seen:
        continue
    seen.add(sid)
    ...
```

Refuse `write_sections` when two proposals share an id.

### CR-02: Exclude-before-confirm never reaches totals

**File:** `src/kcs_core/geometry.py:519-530`, `src/kcs_core/area.py:240-252`
**Issue:** `kcs repair --propose` does not require a confirmed summary (that is the path 03-08 just added). `reject_repair(..., path="exclude")` sets `section_id = _summary_owning_handles(...)`, which is `None` when `summaries/` is empty. `_load_excluded_kinds` drops rows without `sid and kind`. Proven: exception row is `{'kind': 'existing-design', 'section_id': None, ...}`; after a later `confirm_section`, `existing-design` is `approved`, not `excluded`. Natural CLI order (discover → propose → reject exclude → confirm → areas) silently ignores D-10.
**Fix:** Resolve the section from `sections.json` when no summary exists; never persist `section_id: None` for an exclude. Optionally re-bind pending exceptions at `confirm_section`.

```python
def _section_owning_handles(run_dir: Path, handles: list) -> str | None:
    sid = _summary_owning_handles(run_dir, handles)
    if sid:
        return sid
    path = run_dir / "sections.json"
    if not path.exists():
        return None
    want = set(handles)
    for sec in json.loads(path.read_text(encoding="utf-8")).get("sections", []):
        owned = {e.get("handle") for e in sec.get("entities", [])}
        if want & owned:
            return sec["section_id"]
    return None
```

If still unresolved, raise `GeometryError` instead of writing a dead row.

## Warnings

### WR-01: Low-confidence evidence is dropped from `sections.json`

**File:** `src/kcs_core/result.py:45-53`
**Issue:** D-02 requires nearest-label evidence (`nearest_text`, `distance`, `handle`) to be visible. `SectionProposal.evidence` exists in memory; `_to_dict` omits it. `kcs discover` persists `confidence: low` with no reason an operator can review.
**Fix:** Include `"evidence": obj.evidence` in the `SectionProposal` branch and assert it on the CLI discover artifact.

### WR-02: IR skips the sample drawing's dominant entity types

**File:** `src/kcs_core/cad.py:120-173`
**Issue:** `parse_dxf` keeps LWPOLYLINE, LINE, POLYLINE, TEXT. Census of the sample excerpt: INSERT 36024, MTEXT 29722, TEXT 26715, HATCH 966, LINE 69108. Station labels in MTEXT and geometry inside INSERTs never enter `discover`. Region-bounded proposals on the real DWG miss sections/roles the tracer (pure TEXT + LWPOLYLINE) never exercises.
**Fix:** Parse MTEXT (`plain_text()` / insert), explode or record INSERT with transform, inventory HATCH handles as K-region candidates. Fail closed with a named skip list for unsupported types rather than silent drop.

### WR-03: Exception-only and missing-role kinds are `approved` zeros

**File:** `src/kcs_core/area.py:196-202`, `src/kcs_core/area.py:289-297`
**Issue:** `_compute_pair` always returns `status="approved"` with `total=Decimal(0)` when every ring is an exception (GEO-02: invalid geometry must not enter approved totals). `compute_areas` then adds that 0 into `kind_totals` (`status == "approved" and total is not None`). Independently: if `roles["as-built"]` is empty and `not_applicable` has no `as-built` key, existing-asbuilt/design-asbuilt are `approved` / `0` with an "unclosed pair" exception (D-07: absent roles are unavailable, not zero). `confirm_section` does not require handles-or-NA for existing/design/as-built/k-boundary (MAP-02).
**Fix:** If `components` is empty and `exceptions` is not, use a non-approved status and `total=None`. Treat a missing role without `not_applicable` as confirm-refuse or `unavailable`. Do not add non-approved kinds to `kind_totals`.

### WR-04: CLI `--section` is parsed and ignored

**File:** `src/kcs_cli/main.py:191-201`, `src/kcs_cli/main.py:204-217`, `src/kcs_cli/main.py:340-349`
**Issue:** `kcs confirm --section` is never compared to `summary["section_id"]` — a mismatched file still confirms the JSON id. `kcs areas --section` never filters; the whole run is computed (and may exit 2 because some other section is unanswered).
**Fix:** Confirm: refuse when `args.section != summary["section_id"]`. Areas: if `--section` is set, compute that id (still paused/complete per `sections.json` policy).

### WR-05: Profile color/linetype match uses raw DXF values, not resolved ByLayer

**File:** `src/kcs_core/cad.py:128`, `src/kcs_core/profile.py:75-80`
**Issue:** `aci=e.dxf.color` is 256 for BYLAYER; `linetype` is often `ByLayer`. Sample layers encode meaning in color/linetype (e.g. `DP-TN-DuongTuNhien` DASHED). `propose_candidates` will not match color/linetype rules against typical ByLayer linework; only exact layer-name rules work.
**Fix:** Resolve ACI and linetype through the layer table at parse time; store both raw and resolved on `CadEntity`.

### WR-06: Run-level `assignments.json` is not merged at confirm

**File:** `src/kcs_core/profile.py:204-246`, `src/kcs_core/area.py:44-49`
**Issue:** `discover(assign=)` persists `assignments.json` (D-03). `confirm_section` writes the caller's summary as-is. `_owned_handles` uses `summary["assignment"]` only. If the operator confirms without copying the run map into the summary, a previously assigned handle is unowned/shared again and compute/`assert_writable` refuse (or double-count if `blocked` was false).
**Fix:** In `confirm_section`, merge `run_dir/assignments.json` into `summary["assignment"]` (summary wins on conflict, or refuse mismatch).

### WR-07: Crossing lines that do not vertex-in-region are dropped

**File:** `src/kcs_core/geometry.py:42-59`
**Issue:** `_entity_in_region` / `_entity_in_slice` test vertices and TEXT insert only. A LINE/LWPOLYLINE that spans the bbox with both ends outside is omitted, so a section can be confirmed incomplete. Dual-region D-03 only sees vertices that land in two slices. Sample census is LINE-heavy (69108).
**Fix:** Treat an entity as in-region if any segment intersects the closed bbox, not only if a vertex is inside.

### WR-08: Trim-extend intersects infinite lines in float, then `round()`

**File:** `src/kcs_core/geometry.py:268-280`, `src/kcs_core/geometry.py:350-373`
**Issue:** `_line_intersection` is the infinite-line formula on `float` coordinates. A pair of short segments whose extensions meet near one endpoint produces a trim even when the crossing is not on either segment (phantom extend). `round(..., 6)` is banker's rounding the rest of the core forbids. Distance itself is Decimal. Fine for the 3.0 tracer; not for audit-grade after-coordinates (D-08: one unambiguous intersection).
**Fix:** Intersect in Decimal (or quantize with explicit `ROUND_HALF_UP` after `Decimal(str(...))`). Require the intersection to lie on at least one segment, or on the bounded extension of the trimmed line within `effective_tolerance`.

### WR-09: `units_confirmed` is not one checkpoint

**File:** `src/kcs_core/profile.py:165-189`, `src/kcs_core/profile.py:204-246`, `src/kcs_core/area.py:276-282`, `src/kcs_core/area.py:369-405`
**Issue:** `confirm_section` accepts `units_confirmed=False` (or omitted) and still writes an approval token. `_write_profile_snapshot` always records `units_confirmed: True`. `compute_section_areas` then refuses. `compute_areas` does not catch that `AreaError`, so one unconfirmed-units section aborts the run instead of D-11 pause with provisional rows. `assert_writable` never checks the flag — proven ALLOWED — so a later CAD/Excel write is licensed without the units checkpoint (D-09).
**Fix:** Refuse confirm unless `summary["units_confirmed"] is True`. In `compute_areas`, treat units refusal like a missing token (`complete = False; continue`). Mirror the same check in `assert_writable`.

### WR-10: Repair ownership is `handle in entities`, not assignment

**File:** `src/kcs_core/geometry.py:417-425`, `src/kcs_core/geometry.py:478-488`
**Issue:** `apply_repair` and `_summary_owning_handles` pick the first summary whose `entities` dict contains the handle. They ignore `assignment` and `_owned_handles`. After a D-03 assignment both summaries can still list the handle in `entities` (operator paste, or the test fixture shape). Apply/reject then mutate or exclude the non-owner; the owning section stays approved.
**Fix:** Resolve ownership with the same predicate as compute (`assignment.get(h, sid) == sid` and handle listed in roles/closures), not dict membership.

### WR-11: Bridge/closure uses only `existing[0]` and `design[0]`

**File:** `src/kcs_core/geometry.py:326-348`
**Issue:** `propose_repairs` bridges the first profile-matched existing line against the first design line. Extra HT/TK pieces in the section are ignored. Candidate order is modelspace iteration, so which gap is proposed is unstable. Real sections often have more than one existing-ground piece.
**Fix:** Pair endpoints across all role-line candidates (or refuse with a named exception when more than one line per role is present, so the operator re-picks).

## Info

### IN-01: `discover()` ignores `profile`

**File:** `src/kcs_core/geometry.py:100-109`
**Issue:** The `profile` argument is unused. Discovery attaches every in-region entity; role filtering only happens later in `propose_candidates` / `propose_repairs`. Harmless given D-04, but the CLI still loads/writes a profile as if discover consumed it. `_default_profile` layers (`HT`/`TK`/`CLOSE`) also do not match the sample census (`DP-TN-DuongTuNhien`, `DP-TN-DuongThietKe`, `8 Dap K98`), so first-run `kcs repair --propose` on the golden DWG yields no role-pair repairs.
**Fix:** Document that discover is region-only, or filter attached entities by profile as candidates (still unapproved). Seed the default profile from `census.json` layers.

### IN-02: `kcs repair --propose` error handling is incomplete

**File:** `src/kcs_cli/main.py:243-273`, `src/kcs_cli/main.py:360`
**Issue:** Missing `sections.json` raises uncaught `FileNotFoundError` (not in the `except`). `--section` is not required by argparse when `--propose` is set (`no discovered section None`). First `work/*.dxf` via `glob` is filesystem-order if more than one DXF exists.
**Fix:** `required=True` on `--section` when proposing; catch `FileNotFoundError`/`JSONDecodeError`; pick the DXF `kcs discover` copied, or require `--dxf`.

### IN-03: `apply_repair` is not idempotent

**File:** `src/kcs_core/geometry.py:426-444`
**Issue:** A second `--accept` of the same bridge/closure overwrites `entities["repair:{id[:8]}"]` but appends the handle to `closures` again. `proposal_id[:8]` is also a 32-bit collision surface.
**Fix:** Skip if `handle` is already in `closures`; use the full `proposal_id` in the synthetic handle.

### IN-04: Lobe ids follow `polygonize` order

**File:** `src/kcs_core/area.py:161-166`
**Issue:** Multi-polygon ids are `lob-{canonical}-{idx}`. Shapely/GEOS polygonize order is not a geometry hash. A confirmed `lobes` list can miss after a GEOS change (D-13).
**Fix:** Id by sorted rounded centroid or WKT hash, not enumeration order.

---

Prior 2026-08-30 criticals CR-01..CR-05, WR-04 (units persist), and IN-01 (propose CLI) are fixed in the current tree and are not re-opened. WR-01, WR-02, WR-05..WR-08 from that review remain, re-verified against this source.

_Reviewed: 2026-09-01T07:47:46Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
