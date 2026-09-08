---
phase: 03-confirmed-dwg-geometry
verified: 2026-09-01T07:55:03Z
status: passed
score: 23/24 must-haves verified
behavior_unverified: 1
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
  note: "Heuristic substring coverage only. Behavioral honor of D-05 last-token recovery, D-06 CLI profile persist, D-08 apply-to-linework, and D-10 exclude/repick is now independently confirmed by named tests plus source wiring (see gaps_closed)."
re_verification:
  previous_status: gaps_found
  previous_score: 17/24
  gaps_closed:

    - "User can store a per-project mapping profile and must confirm existing, design, as-built, and K-boundary lines on every cross-section before that section is computed (MAP-01 CLI persist / CR-05)"
    - "User can review proposed CAD gap/topology repairs and apply them only after per-location approval (MAP-03 apply-to-linework / CR-02; exclude/repick / CR-03; CLI --propose / IN-01)"
    - "Changing any selected entity, role, closure, or repair invalidates the previous ApprovalToken and compute_section_areas raises until confirm_section runs again (D-05 last-token recovery / CR-01)"
    - "parse_dxf records bulge via xyb plus virtual_entities densification so arcs are not stored as chords (CR-04)"
    - "areas.json writes under the run directory with Decimal-as-string quantities, profile version snapshot, insunits, and effective gap_tolerance (WR-04)"
  gaps_remaining: []
  regressions: []
behavior_unverified_items:

  - truth: "A single local operator runs kcs discover, confirm, and areas sequentially; this phase does not define a parallel-run or interruption contract (MAP-01 concurrency, MAP-03 concurrency)"
    test: "Held-out overlapping discover/confirm/areas on one run, or explicit human sign-off that sequential CLI is the whole contract"
    expected: "No silent corruption under overlapping commands, or a documented refusal to support that case"
    why_human: "Tagged verification: backstop. Presence of sequential CLI handlers is not evidence about parallel/interruption behavior."
human_verification:

  - test: "After AutoCAD MCP drawing/open + save_as_dxf of the sample DWG, re-hash the source and confirm the working DXF is a different path"
    expected: "Source sha256 unchanged; DXF suffix; not the DWG path"
    why_human: "Host AutoCAD session. Core never opens DWG; census.json / bvhc_dot13_excerpt.dxf show the checkpoint already ran once."

  - test: "Held-out overlapping discover/confirm/areas on one run, or explicit accept that one local sequential operator is the whole contract"
    expected: "No silent corruption, or a documented refusal"
    why_human: "verification: backstop. Sequential handlers are not a concurrency proof."
---

# Phase 3: Confirmed DWG Geometry Verification Report

**Phase Goal:** User can ingest a DWG copy, confirm line roles and topology, and obtain per-station K95/K98 areas with invalid geometry excluded
**Verified:** 2026-09-01T07:55:03Z
**Status:** human_needed
**Re-verification:** Yes — after gap closure (plans 03-06, 03-07, 03-08)
**Mode:** mvp

PLAN user story used for flow coverage: *As a KCS engineer, I want to ingest a DWG copy, confirm line roles and topology, and get honest per-station K95/K98 areas, so that later AEA volumes rest on inspectable geometry rather than invented CAD.*

Note: ROADMAP.md goal wording is not `As a …, I want to …, so that ….`. PLAN 01–08 goals are valid user stories and were used below. Implementation is verified against ROADMAP success criteria plus PLAN must_haves. Align ROADMAP with `/gsd-mvp-phase 3` if the stored goal must match the regex; that is a planning-text issue, not a missing deliverable.

Prior verification (`03-VERIFICATION.prior-gaps.md`, 2026-08-30, 17/24, `gaps_found`) is the baseline. This pass re-checked the five FAILED truths at all three levels plus data-flow, ran `uv run pytest` once (174 passed), and regression-checked previously VERIFIED truths.

## User Flow Coverage

User story: As a KCS engineer, I want to ingest a DWG copy, confirm line roles and topology, and get honest per-station K95/K98 areas, so that later AEA volumes rest on inspectable geometry rather than invented CAD.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Start a run on a DWG source | Source hashed; bytes unchanged | `start_run`; `tests/test_confirm.py::test_cli_discover_confirm_areas` dummy DWG sha256 unchanged | ✓ |
| Host exports a working DXF | New file under the run; source not QSAVE; core never opens `.dwg` | `HOST_SEQUENCE`; `parse_dxf` suffix guard; `require_working_dxf`; `tests/fixtures/census.json` + `bvhc_dot13_excerpt.dxf` | ✓ core (live AutoCAD still human) |
| Discover inside a CAD region | Ordered section list; outside bbox omitted; stored profile survives rediscover | `discover`; `test_cr05_discover_does_not_clobber_profile`; region tests | ✓ |
| Confirm one complete summary | Token bound to summary hash; compute refused without it; last approved row licenses re-confirm | `confirm_section`; `_token` last-wins; `test_cr01_reconfirm_after_apply_compute_succeeds` | ✓ |
| Review and apply a repair | After-coords become working linework; reject exclude/repick change totals/confirm; CLI `--propose` | `apply_repair` inserts `repair:` closures / replaces trim endpoint; `test_cr02_trim_extend_replaces_endpoint`; `test_cr03_exclude_omits_kind`; `test_cr03_repick_refuses_confirm`; `test_cli_repair_propose` | ✓ |
| Obtain per-station areas | existing-design / existing-asbuilt / design-asbuilt / k95 / k98; invalid on named exceptions; units provenance | `tests/test_area.py`; `test_wr04_areas_json_copies_units` | ✓ |
| Unanswered checkpoint | `run_status=paused`, no `totals`, `kcs areas` exit 2; `assert_writable` raises | `test_paused_two_sections`, `test_cli_areas_exit_2_when_paused`, `test_assert_writable_paused` | ✓ |
| Outcome | Later AEA rests on inspectable geometry, not invented CAD | Invalid rings excluded; accepted closures enter polygonize; excluded kinds are `status=excluded` `total=None`, not approved zeros | ✓ |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | User can ingest 2D cross-sections from a DWG via AutoCAD MCP into a working DXF copy without QSAVE of the source drawing | ✓ VERIFIED | Core never opens DWG (`test_parse_dxf_refuses_dwg` monkeypatches `ezdxf.readfile`). `require_working_dxf` requires an active hash-guard and a `.dxf` under the run. CLI discover copies the DXF into `run/work`. `HOST_SEQUENCE` documents Antigravity `drawing/open` → `get_variables` → `save_as_dxf`. Census fixture records sample INSUNITS 6. Live AutoCAD session remains a harvested human check. |
| 2 | User can store a per-project mapping profile and must confirm existing, design, as-built, and K-boundary lines on every cross-section before that section is computed | ✓ VERIFIED | Confirm-before-compute holds (`token_valid` gate). `_cmd_discover` calls `load_profile` when `profile.json` exists and writes `_default_profile()` only on first discover (`src/kcs_cli/main.py` 171-177). `test_cr05_discover_does_not_clobber_profile`: version 2 SAMPLE-HT survives two `kcs discover` scans. |
| 3 | User can review proposed CAD gap/topology repairs and apply them only after per-location approval | ✓ VERIFIED | `propose_repairs` persists `repairs.json`. CLI `kcs repair --propose --section` (`test_cli_repair_propose`). `apply_repair` inserts `repair:` closure entities / replaces trim-extend endpoints (`test_cr01`, `test_cr02`). Exclude omits the kind (`test_cr03_exclude_omits_kind`). Repick refuses confirm of dropped handles (`test_cr03_repick_refuses_confirm`). `apply_repair` does not call `confirm_section`. |
| 4 | User can obtain per-station areas for existing–design, existing–as-built, design–as-built, and each K layer; unclosed or self-intersecting polygons stay on a named exception list and are not included in approved totals | ✓ VERIFIED | `test_existing_asbuilt_and_design_asbuilt` (20/10/10), `test_k_region_confirmed_class` (k95 area 4), `test_self_intersection_exception`, `test_unclosed_exception`. No `make_valid` in `src/`. Excluded kinds are `status=excluded` with `total=None` (not approved zeros). Warning: an all-exception (invalid-geometry) kind is still `status=approved` with `total=Decimal(0)`. |
| 5 | User sees the run pause, not complete, when a required checkpoint is unanswered; CLI refuses CAD/Excel writes without the same approval tokens | ✓ VERIFIED | `test_paused_two_sections` omits `totals`; `test_cli_areas_exit_2_when_paused` writes then returns 2. `assert_writable` raises on missing summary, stale hash, duplicate handle. No CAD/Excel write command exists yet; the guard is the library function later phases must call. |
| 6 | parse_dxf records `$INSUNITS` from `doc.header` (never modelspace units) | ✓ VERIFIED | `cad.py:117-118`; `test_parse_dxf_insunits` expects 6 on the tracer DXF. |
| 7 | LWPOLYLINE/POLYLINE bulge densification replaces chords with ordered arc samples | ✓ VERIFIED | Shared `_densify_virtual` walks `virtual_entities()` LINE/ARC; `ARC_SAGITTA = Decimal("0.1")` metres; no `get_points` concatenation. `test_lwpolyline_densify_off_chord`: start/end preserved, interior y off chord, no stored bulge 1. `test_polyline_densify_off_chord` same for old-style POLYLINE. `test_lwpolyline_chord_when_bulge_zero`: exactly two vertices. Misleading `test_lwpolyline_keeps_bulge` is gone. |
| 8 | One discover call is bounded by the user region; outside entities omitted; empty bbox returns `[]` | ✓ VERIFIED | `test_outside_region_ignored`, `test_on_boundary_included`, `test_one_unit_outside_excluded`, `test_empty_region`. Warning: spanning segments with both vertices outside the bbox are dropped (WR-08). |
| 9 | A mapping profile proposes candidate entities only; a profile match never sets an approved role | ✓ VERIFIED | `test_propose_never_approves`, `test_propose_idempotent`, `test_asbuilt_and_k_rules`. |
| 10 | `confirm_section` refuses `blocked=True`; compute and `assert_writable` refuse a source handle on two confirmed summaries | ✓ VERIFIED | `test_confirm_refuses_blocked`, `test_compute_refuses_duplicate_handle`, `test_assert_writable_duplicate_handle`. |
| 11 | Tracer section existing-design area is Decimal 20; kinds that need as-built or K stay unavailable, not zero | ✓ VERIFIED | `test_existing_design_area_20`; `test_na_asbuilt_unavailable` (`total is None`). |
| 12 | Source DWG bytes are unchanged after ingest; core never opens a DWG | ✓ VERIFIED | `test_cli_discover_confirm_areas` sha256; `test_parse_dxf_refuses_dwg`. |
| 13 | `areas.json` carries Decimal-as-string quantities plus profile version snapshot, insunits, and effective gap_tolerance | ✓ VERIFIED | `compute_areas` copies `insunits`/`measurement` from `cad_meta.json` and `profile_version`/`gap_tolerance`/`units` from `profile_snapshot.json`. `test_wr04_areas_json_copies_units`. `compute_section_areas` raises unless `units_confirmed is True` (`test_units_unconfirmed_refuses_compute`). Discover writes `cad_meta.json`. |
| 14 | A single local operator runs kcs discover, confirm, and areas sequentially; this phase does not define a parallel-run or interruption contract | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | Sequential CLI handlers exist. Tagged `verification: backstop`. No held-out concurrency/interruption test. Abstain (`insufficient_spec`). |
| 15 | A correction during section review is a run-local override; promote writes a new profile version; the run snapshot is not mutated by a later promote | ✓ VERIFIED | `test_run_local_override_does_not_bump_version`, `test_promote_creates_new_version`, `test_run_records_snapshot`. CLI rediscover no longer undoes this (truth 2). |
| 16 | Changing any selected entity, role, closure, or repair invalidates the previous ApprovalToken and compute raises until `confirm_section` runs again | ✓ VERIFIED | Invalidation: `test_change_invalidates_token`. Recovery: `_token` returns the last `approved is True` ledger row; `write_approvals` stays append-only; `token_valid` requires `approved is True`. `test_cr01_reconfirm_after_apply_compute_succeeds`: ledger length 2; first hash ≠ mutated; last hash matches; `compute_section_areas` returns existing-design Decimal 20. |
| 17 | `gap_tolerance` is a profile Decimal with units metres; a run may override it in `overrides.json` | ✓ VERIFIED | `test_gap_tolerance_default`, `test_run_override_tolerance`, `test_effective_value_persisted`. Now also copied onto `areas.json` (truth 13). |
| 18 | When a section lacks one unique parseable label, discover may set confidence `low` with nearest-TEXT evidence; it is never auto-confirmed | ✓ VERIFIED | `test_low_confidence_nearest`, `test_ambiguous_text_not_silent`. Warning: `write_sections` `_to_dict(SectionProposal)` still omits `evidence` from `sections.json` (WR-01). |
| 19 | If an entity handle is inside two proposed section local regions, both are blocked until assigned; the same source entity is not counted twice | ✓ VERIFIED | `test_entity_in_two_regions_blocks_both`, `test_explicit_assignment_clears_one`, `test_assignment_persisted`, `test_no_double_count`. Warning: `confirm_section` still does not merge `assignments.json` itself (WR-07). |
| 20 | The tool may propose only two local repairs (bridge a small endpoint gap, or trim/extend to one unambiguous intersection) plus confirmed end closures, each with exact before/after and a stable proposal id | ✓ VERIFIED | `test_bridge_within_tolerance`, `test_no_bridge_over_tolerance`, `test_trim_extend_one_intersection`, `test_two_intersections_refused`, `test_closure_proposal_open_ends`. Bridge/closure `after` is the insertable two-point segment. |
| 21 | apply_repair puts after-coordinates into working linework; reject exclude omits the kind from approved totals; reject repick forces the next confirm to supply replacement handles | ✓ VERIFIED | Closure apply: `repair:` entity points equal proposal `after`; `closures` non-empty; polygonize yields 20 (`test_cr01`). Trim-extend: TK last point becomes (3, 0); HT unchanged (`test_cr02`). Exclude: `status=excluded`, `total is None`, reason present (`test_cr03_exclude_omits_kind`). Repick: `confirm_section` of dropped handles raises `ProfileError`; replacement accepted (`test_cr03_repick_refuses_confirm`). `test_apply_repair_updates_summary` now asserts working closures, not only the sidecar. |
| 22 | Disconnected valid regions of one kind sum to the section total; crossing confirmed role lines split into simple lobes summed as positive components (no signed netting) | ✓ VERIFIED | `test_disconnected_sum` (4+4=8); `test_crossing_lobes_no_netting`. |
| 23 | Every K-layer region has a user-confirmed k95 or k98 class and a stable region_id; nearby CAD text is provenance only | ✓ VERIFIED | `test_k_region_confirmed_class`; `test_k_suggested_order_not_identity`. |
| 24 | Unclosed or self-intersecting components stay on a named exception list ordered by station metres then component_id and are omitted from approved component totals; no silent `make_valid` | ✓ VERIFIED | `test_self_intersection_exception`, `test_unclosed_exception`, `test_exception_order`. Grep: no `make_valid` in `src/`. |

**Score:** 23/24 truths verified (1 present, behavior-unverified)

### Required Artifacts

gsd-tools `verify.artifacts` on 03-01-PLAN: 7/7 paths exist (L1). L2/L3/L4 below.

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/cad.py` | CadError, parse_dxf, require_working_dxf, HOST_SEQUENCE, ARC_SAGITTA densify | ✓ VERIFIED | DWG guard real. `_densify_virtual` replaces bulged segments; POLYLINE uses the same helper. |
| `src/kcs_core/profile.py` | MappingProfile, propose_candidates, confirm_section, token_valid, override/promote, load_profile, repick gate | ✓ VERIFIED | `token_valid` requires `approved is True`. `confirm_section` reads `repick.json`. CLI discover loads the stored profile. |
| `src/kcs_core/geometry.py` | discover, RepairProposal, propose/apply/reject_repair, cad_meta | ✓ VERIFIED | `apply_repair` mutates entities/closures. `reject_repair` exclude writes `kind`+`section_id`. Discover writes `cad_meta.json`. |
| `src/kcs_core/area.py` | all kinds, lobe split, exceptions, paused, assert_writable, last-token, exclude, units provenance | ✓ VERIFIED | `_token` last approved row. Consumes `exceptions.json`. Copies units onto `areas.json`. Units-confirmed gate. |
| `src/kcs_core/result.py` | write_sections/profile/approvals/areas/summary | ✓ VERIFIED | Decimal-as-string, UTF-8. `write_approvals` still appends. `_to_dict(SectionProposal)` still drops `evidence` (WR-01 warning). |
| `src/kcs_cli/main.py` | kcs discover/confirm/repair/areas | ✓ VERIFIED | discover loads profile; repair `--propose` wired. Warning: confirm/areas still parse `--section` and ignore it (WR-05). |
| `tests/fixtures/tracer_section.dxf` | 10×2 m existing-design ring, TEXT Km30+620 | ✓ VERIFIED | `test_parse_dxf_insunits`. |
| `tests/fixtures/census.json` | INSUNITS, layers, entity_type_counts from sample excerpt | ✓ VERIFIED | insunits 6, measurement 1. |
| `tests/fixtures/dummy_source.dwg` | Hash-guarded dummy source | ✓ VERIFIED | Never passed to `parse_dxf`. |
| `tests/test_*.py` (cad/profile/geometry/area/confirm) | Requirement-linked tests including CR-01..05 | ✓ VERIFIED | 174 pytest passed. Named gap-closure tests exist and are in that green run. |

### Key Link Verification

gsd-tools `verify.key-links` on 03-06/07/08: all pattern-found. Independent wiring (not just pattern) below.

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `cad.py` | `run.py` | `require_working_dxf` → `verify_sources` | ✓ WIRED | Raises when status is not `active`. |
| `geometry.py` | `station.py` | `parse_station` | ✓ WIRED | No second grammar. |
| `area.py` | `profile.py` | `_token` last-wins then `token_valid(approved, hash)` | ✓ WIRED | Re-confirm restores compute (`test_cr01`). |
| `main.py` | `geometry.py` | discover after `require_working_dxf` | ✓ WIRED | Then loads stored profile. |
| `main.py` | `profile.py` | `_cmd_discover` → `load_profile` | ✓ WIRED | Write default only when `profile.json` absent. |
| `main.py` | `geometry.py` | repair → `propose_repairs` / `apply_repair` / `reject_repair` | ✓ WIRED | `--propose` persists `repairs.json`; accept/reject still require `--proposal-id`. |
| `geometry.py` apply | `area.py` `_build_kind_geometry` | mutated `entities`/`closures` | ✓ WIRED | Area builder already reads entity points + closures; inserted `repair:` segments polygonize to 20. |
| `geometry.py` reject exclude | `area.py` | `exceptions.json` kind+section_id | ✓ WIRED | Compute emits `status=excluded`, `total=None`. |
| `geometry.py` reject repick | `profile.py` confirm | `repick.json` | ✓ WIRED | Confirm of dropped handles raises `ProfileError`. |
| `geometry.py` discover | `area.py` compute_areas | `cad_meta.json` insunits/measurement | ✓ WIRED | Copied onto `areas.json` (`test_wr04`). |
| `cad.py` densify | ezdxf | `virtual_entities` + `ARC_SAGITTA` | ✓ WIRED | No `get_points` concatenation. |
| `area.py` | shapely | `unary_union` / `polygonize` / `is_valid` | ✓ WIRED | No `make_valid`. Vertices still go through `float()`. |
| `SectionProposal.evidence` | `sections.json` | `_to_dict` | ✗ NOT_WIRED | Evidence omitted (WR-01 warning; not a failed roadmap SC). |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `compute_section_areas` | kind totals | Confirmed summary entity points → shapely → `Decimal(str(poly.area))` | Yes, including applied closures | ✓ FLOWING |
| `compute_section_areas` | unavailable kinds | `summary["not_applicable"]` | Yes, `total=None` | ✓ FLOWING |
| `compute_section_areas` | excluded kinds | `exceptions.json` (kind, section_id, reason) | Yes, `status=excluded`, `total=None` | ✓ FLOWING |
| `apply_repair` | working entities/closures | Proposal `after` written into `summaries/*.json` | Yes; polygonize consumes them | ✓ FLOWING |
| `kcs discover` | `profile.json` | `load_profile` when present, else `_default_profile()` | Promoted version 2 survives | ✓ FLOWING |
| `areas.json` | insunits / gap_tolerance / profile_version / units | `cad_meta.json` + `profile_snapshot.json` | Yes (`test_wr04`) | ✓ FLOWING |

### Behavioral Spot-Checks

Full workspace suite ran once (per contract). Named gap-closure tests are in that run.

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Full suite | `uv run pytest -q --tb=line` | 174 passed | ✓ PASS |
| CR-01 re-confirm recovery | `tests/test_geometry.py::test_cr01_reconfirm_after_apply_compute_succeeds` | included in 174 | ✓ PASS |
| CR-02 apply linework | `test_cr02_trim_extend_replaces_endpoint` + `test_apply_repair_updates_summary` | included in 174 | ✓ PASS |
| CR-03 exclude/repick | `test_cr03_exclude_omits_kind` + `test_cr03_repick_refuses_confirm` | included in 174 | ✓ PASS |
| CR-04 bulge densify | `test_lwpolyline_densify_off_chord` + `test_polyline_densify_off_chord` | included in 174 | ✓ PASS |
| CR-05 profile persist | `test_cr05_discover_does_not_clobber_profile` | included in 174 | ✓ PASS |
| WR-04 units provenance | `test_wr04_areas_json_copies_units` + `test_units_unconfirmed_refuses_compute` | included in 174 | ✓ PASS |
| IN-01 CLI propose | `test_cli_repair_propose` | included in 174 | ✓ PASS |
| D-16 / DWG | grep + suffix guard | no `make_valid` in `src/`; `.dwg` refused before `readfile` | ✓ PASS |

### Probe Execution

No `scripts/*/tests/probe-*.sh` and no phase-declared probes. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| ING-03 | 03-01, 03-03, 03-07 | Ingest 2D sections from DWG via AutoCAD MCP into a working DXF without QSAVE | ✓ SATISFIED | Host/core split + census excerpt + DWG suffix guard + hash-guard + bulge densify. Warning: parse still skips MTEXT/INSERT/HATCH that dominate the sample census. |
| MAP-01 | 03-02, 03-08 | Store a per-project mapping profile for existing/design/as-built/K-layer | ✓ SATISFIED | Python persist + CLI `load_profile` on rediscover (`test_cr05`). |
| MAP-02 | 03-01, 03-02, 03-03, 03-06 | Confirm existing, design, as-built, K-boundary before compute | ✓ SATISFIED | Token gate + N/A reasons + blocked/duplicate-handle refusal + last-token recovery. |
| MAP-03 | 03-04, 03-06, 03-08 | Review proposed CAD repairs and apply only after per-location approval | ✓ SATISFIED | Propose + apply-to-linework + exclude/repick + CLI `--propose`. |
| MAP-04 | 03-05 | Pause when a checkpoint is unanswered; refuse CAD/Excel writes without tokens | ✓ SATISFIED | Paused payload + exit 2 + `assert_writable`. REQUIREMENTS.md checkbox/traceability still say Pending — bookkeeping stale, not an implementation gap. |
| GEO-01 | 03-01, 03-05, 03-06 | Per-station areas for existing–design, existing–as-built, design–as-built, each K layer | ✓ SATISFIED | Kind tests at value level; accepted closures enter approved existing-design 20. |
| GEO-02 | 03-05, 03-08 | Unclosed/self-intersecting stay on a named exception list; not in approved totals | ✓ SATISFIED | Exception tests; no `make_valid`; exclude is `excluded`/`None` not approved 0. Warning: all-exception (invalid) kind is still `approved` + `Decimal(0)`. |

REQUIREMENTS.md maps ING-03, MAP-01..04, GEO-01, GEO-02 to Phase 3. No orphaned IDs. All seven are accounted for.

### Review findings (independent, re-check)

| ID | Prior claim | Independent result this pass |
| --- | ------ | ------------------- |
| CR-01 | First ledger token wins; re-confirm cannot restore compute | CLOSED — `_token` last approved row; `test_cr01` |
| CR-02 | apply_repair does not mutate working linework; bridge after==before | CLOSED — insert `repair:` closures; trim replaces endpoint; `test_cr01`/`test_cr02` |
| CR-03 | exclude/repick never reach confirm or totals | CLOSED — `test_cr03_*` |
| CR-04 | Bulge densify appends chords+arcs; POLYLINE drops bulge | CLOSED — `_densify_virtual`; off-chord tests |
| CR-05 | kcs discover overwrites profile.json | CLOSED — `test_cr05` |
| WR-01 | evidence dropped from sections.json | STILL OPEN warning |
| WR-02 | IR skips MTEXT/INSERT/HATCH | STILL OPEN warning (census counts) |
| WR-03 | float shapely.area; all-exception approved 0 | STILL OPEN warning |
| WR-04 | insunits/gap_tolerance omitted from areas.json | CLOSED — `test_wr04` |
| WR-05 | CLI `--section` ignored on confirm/areas | STILL OPEN warning (`--propose` now uses it; confirm/areas still ignore) |
| WR-06 | ByLayer ACI/linetype unresolved | STILL OPEN warning |
| WR-07 | assignments.json not merged at confirm | STILL OPEN warning |
| WR-08 | spanning segments with vertices outside bbox dropped | STILL OPEN warning |
| IN-01 | propose_repairs not on CLI | CLOSED — `test_cli_repair_propose` |
| IN-02 | builtin `round` on trim intersection | STILL OPEN warning (`geometry.py` 367-368) |

### Decision Coverage

gsd-tools `check.decision-coverage-verify`: 16/16 CONTEXT.md decisions substring-honored (non-blocking). Behavioral honor of D-05, D-06, D-08, D-10 is now in source + named tests, not only substring.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_cad.py | ING-03 | 6 | 0 | no | value (INSUNITS 6; off-chord y; no bulge 1) | OK for densify |
| tests/test_profile.py | MAP-01, MAP-02 | 11 | 0 | no | value | OK; CLI clobber covered in test_confirm |
| tests/test_geometry.py | ING-03, MAP-02, MAP-03 | 30+ | 0 | no | value on propose AND apply/reject effects | OK for MAP-03 apply |
| tests/test_area.py | GEO-01, GEO-02 | 14 | 0 | no | value (20/10/4/8) | OK |
| tests/test_confirm.py | MAP-02, MAP-04, MAP-01, D-09 | 13+ | 0 | no | value (paused, exit 2, profile v2, areas.json keys) | OK; re-confirm restore is in test_geometry |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 0 remaining on the prior four (bulge densify, apply linework, exclude totals, re-confirm restore)

Confirmation Bias Counter (this pass):

- Partial requirement: `kcs confirm --section` and `kcs areas --section` are still parsed and unused (WR-05). Not a roadmap SC; warning only.
- Misleading-test check: the four sidecar-only tests that escaped CR-01..04 were rewritten or replaced. `test_change_invalidates_token` still does not re-confirm (that's now `test_cr01`).
- Untested error path: `reject_repair` exclude before any confirmed summary writes `section_id: null`; `_load_excluded_kinds` then ignores the row. Typical path is confirm-then-exclude (tested). Warning, not a failed must-have.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/kcs_core/geometry.py | 367-368 | builtin `round(..., 6)` on trim intersection | ⚠️ Warning | Banker's rounding on trim after-coords (IN-02) |
| src/kcs_core/area.py | 51-53, 127-128 | `float()` vertices into shapely | ⚠️ Warning | IEEE residue in approved m² (WR-03) |
| src/kcs_cli/main.py | 191-201, 204-216 | `--section` unused on confirm/areas | ⚠️ Warning | Flag is required on confirm, ignored (WR-05) |
| src/kcs_core/result.py | 45-53 | `_to_dict(SectionProposal)` omits `evidence` | ⚠️ Warning | Low-confidence evidence never reaches `sections.json` (WR-01) |

No `TBD`/`FIXME`/`XXX` in `src/`. No skipped requirement-linked tests.

No later milestone phase (4–7) needs to absorb a failed must-have. Remaining items are warnings. Nothing deferred as a gap.

### Human Verification Required

1. **AutoCAD MCP export (harvested from 03-01-PLAN `<human-check>`)**
   **Test:** After `drawing/open` + `save_as_dxf` of the sample DWG, re-hash the source and confirm the working DXF is a different path.
   **Expected:** Source sha256 unchanged; DXF suffix; not the DWG path.
   **Why human:** Host AutoCAD session. `census.json` / `bvhc_dot13_excerpt.dxf` show the checkpoint already ran once. Core path is programmatically verified.

2. **Backstop sequential contract (truth 14)**
   **Test:** Held-out overlapping discover/confirm/areas, or explicit accept that one local sequential operator is the whole contract.
   **Expected:** No silent corruption, or a documented refusal.
   **Why human:** `verification: backstop`. Sequential handlers are not a concurrency proof.

### Gaps Summary

None remaining as blockers. The five prior gaps are closed in source and in the 174-test green run:

1. **MAP-03 apply/reject** — accepting a closure inserts working linework that polygonizes to existing-design 20; exclude omits the kind (`total is None`); repick blocks re-confirm of dropped handles; CLI `--propose` writes `repairs.json`.
2. **D-05 recovery** — append-only ledger, last approved row licenses compute after re-confirm.
3. **MAP-01 CLI persist** — `kcs discover` loads `profile.json` when present.
4. **ING-03 densify** — bulged LWPOLYLINE/POLYLINE IR is ordered off-chord samples via `ARC_SAGITTA` metres.
5. **D-06/D-09 on areas.json** — insunits, measurement, profile_version, gap_tolerance, units copied; compute refuses unless `units_confirmed`.

Phase goal is achieved in the codebase. Status is `human_needed` solely because of the tagged backstop concurrency truth plus the harvested AutoCAD host check — not because mapping/repair/area must-haves are still hollow.

---

_Verified: 2026-09-01T07:55:03Z_
_Verifier: Claude (gsd-verifier)_
