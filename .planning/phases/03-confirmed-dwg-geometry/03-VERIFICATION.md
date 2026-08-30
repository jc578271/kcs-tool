---
phase: 03-confirmed-dwg-geometry
verified: 2026-08-30T14:05:40Z
status: gaps_found
score: 17/24 must-haves verified
behavior_unverified: 1
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
  note: "Heuristic substring coverage only. Behavioral non-honor of D-05 last-token recovery, D-06 CLI profile persist, D-08 apply-to-linework, and D-10 exclude/repick wiring is recorded as gaps below."
gaps:
  - truth: "User can store a per-project mapping profile and must confirm existing, design, as-built, and K-boundary lines on every cross-section before that section is computed"
    status: failed
    reason: "kcs discover always write_profile(_default_profile()) and never load_profile, so a promoted or edited profile.json is replaced with version 1 HT/TK/CLOSE on the next region scan (CR-05). Confirm-before-compute itself holds."
    artifacts:
      - path: src/kcs_cli/main.py
        issue: "_cmd_discover lines 167-173 always construct _default_profile() and write_profile; load_profile is not imported in kcs_cli"
    missing:
      - "Load profile.json when present; write the default only on first discover"
      - "Preserve promoted version/rules across subsequent kcs discover"
  - truth: "User can review proposed CAD gap/topology repairs and apply them only after per-location approval"
    status: failed
    reason: "propose_repairs is not on the CLI. apply_repair only appends a repairs sidecar; entity points and closures are unchanged; bridge/closure after==before. reject_repair writes exceptions.json/repick.json that confirm_section and compute_section_areas never read. Accepting a closure cannot close an open pair (CR-02, CR-03, IN-01)."
    artifacts:
      - path: src/kcs_core/geometry.py
        issue: "apply_repair (397-422) records after coords on summary['repairs'] only; propose_repairs sets after=before for bridge/closure (321-336)"
      - path: src/kcs_core/area.py
        issue: "_build_kind_geometry reads entities[h]['points'] only; never summary['repairs'] or exceptions.json"
      - path: src/kcs_core/profile.py
        issue: "confirm_section does not read repick.json"
      - path: src/kcs_cli/main.py
        issue: "kcs repair only accept/reject; nothing calls propose_repairs"
    missing:
      - "Mutate working linework on apply (trim-extend: replace endpoint; bridge/closure: insert a confirmed closure segment whose after is the new segment, not a copy of before)"
      - "Have _build_kind_geometry consume updated points / confirmed closures"
      - "On exclude, omit the affected kind from approved totals; on repick, refuse those handles at confirm"
      - "CLI path to propose repairs (kcs repair --propose or discover-time persist)"
  - truth: "Changing any selected entity, role, closure, or repair invalidates the previous ApprovalToken and compute_section_areas raises until confirm_section runs again"
    status: failed
    reason: "write_approvals appends. _token returns the first ledger row for the section. After apply_repair or a legitimate re-confirm, the new hash is appended but compute/assert_writable still hash-check the stale first token and raise. The documented D-05 recovery path is unreachable (CR-01). Independent proof: confirm → mutate → confirm again → AreaError summary hash mismatch; last token is valid, first is not."
    artifacts:
      - path: src/kcs_core/area.py
        issue: "_token (225-233) returns the first matching section row"
      - path: src/kcs_core/result.py
        issue: "write_approvals (179-190) appends without replacing the active token"
      - path: src/kcs_core/profile.py
        issue: "token_valid ignores approved"
    missing:
      - "Resolve the last approved token for a section (append-only audit, last-wins for compute)"
      - "Require approved is True"
      - "Test: confirm → apply_repair or mutate → confirm again → compute_section_areas succeeds"
  - truth: "parse_dxf records bulge via xyb plus virtual_entities densification so arcs are not stored as chords"
    status: failed
    reason: "LWPOLYLINE keeps original chord vertices then concatenates virtual_entities ARC flattening(0.1) samples (self-overlapping IR). POLYLINE vertices drop bulge (Decimal 0). Independent proof: bulge=1 segment yields p0=(0,0) bulge 1, p1=(10,0) bulge 0, then 9 arc samples. test_lwpolyline_keeps_bulge only asserts len(points)>2 (CR-04)."
    artifacts:
      - path: src/kcs_core/cad.py
        issue: "_lwpolyline_vertices concatenates vertices + arc_points (56-71); _polyline_vertices stores bulge 0 (81-85); flattening(0.1) is a magic float sagitta"
    missing:
      - "Replace bulged segments with ordered flattened arc points (omit duplicated joints); keep chord vertices only when bulge==0"
      - "Honor POLYLINE vertex bulge the same way"
      - "Document sagitta in profile units; assert densified points lie off the chord and preserve start/end order"
  - truth: "areas.json writes under the run directory with Decimal-as-string quantities, profile version snapshot, insunits, and effective gap_tolerance"
    status: failed
    reason: "compute_areas payload keys are only run_status / sections / optional totals. Independent proof: insunits, gap_tolerance, profile_version absent. parse_dxf records $INSUNITS but compute never copies it (WR-04)."
    artifacts:
      - path: src/kcs_core/area.py
        issue: "compute_areas (308-314) writes run_status/sections/totals only"
    missing:
      - "Copy insunits, measurement, profile version, and effective gap_tolerance/units onto areas.json"
      - "Refuse compute unless units_confirmed (or equivalent checkpoint) is true"
behavior_unverified_items:
  - truth: "A single local operator runs kcs discover, confirm, and areas sequentially; this phase does not define a parallel-run or interruption contract (MAP-01 concurrency, MAP-03 concurrency)"
    test: "Held-out overlapping discover/confirm/areas on one run, or explicit human sign-off that sequential CLI is the whole contract"
    expected: "No silent corruption under overlapping commands, or a documented refusal to support that case"
    why_human: "Tagged verification: backstop. Presence of sequential CLI handlers is not evidence about parallel/interruption behavior."
---

# Phase 3: Confirmed DWG Geometry Verification Report

**Phase Goal:** User can ingest a DWG copy, confirm line roles and topology, and obtain per-station K95/K98 areas with invalid geometry excluded
**Verified:** 2026-08-30T14:05:40Z
**Status:** gaps_found
**Re-verification:** No — initial verification
**Mode:** mvp

PLAN user story used for flow coverage: *As a KCS engineer, I want to ingest a DWG copy, confirm line roles and topology, and get honest per-station K95/K98 areas, so that later AEA volumes rest on inspectable geometry rather than invented CAD.*

Note: `gsd-tools query user-story.validate` is false for the ROADMAP.md goal wording (not `As a …, I want to …, so that ….`). PLAN 01–05 goals are valid user stories and were used below. Implementation is verified against ROADMAP success criteria plus PLAN must_haves. Align ROADMAP with `/gsd-mvp-phase 3` if the stored goal must match the regex; that is a planning-text issue, not a missing deliverable.

03-REVIEW.md (`issues_found`, 5 critical / 8 warning) was treated as a lead list. Each claimed defect was independently confirmed or refuted against source plus a live proof script (not SUMMARY claims). Tracer gates that already hold: unavailable `None`, no `make_valid`, unsigned lobes, paused omits `totals`, DWG never opened, `kcs areas` writes then exits 2. Those do not make the phase goal true.

## User Flow Coverage

User story: As a KCS engineer, I want to ingest a DWG copy, confirm line roles and topology, and get honest per-station K95/K98 areas, so that later AEA volumes rest on inspectable geometry rather than invented CAD.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Start a run on a DWG source | Source hashed; bytes unchanged | `start_run`; `tests/test_confirm.py::test_cli_discover_confirm_areas` dummy DWG sha256 unchanged | ✓ |
| Host exports a working DXF | New file under the run; source not QSAVE; core never opens `.dwg` | `HOST_SEQUENCE` constant; `parse_dxf` suffix guard; `require_working_dxf`; `tests/fixtures/census.json` + `bvhc_dot13_excerpt.dxf` from the 03-01 AutoCAD checkpoint | ✓ core |
| Discover inside a CAD region | Ordered section list; outside bbox omitted | `discover`; `tests/test_geometry.py` region/empty/order cases | ✓ |
| Confirm one complete summary | Token bound to summary hash; compute refused without it | `confirm_section`; `compute_section_areas` token_valid gate; `test_confirm_one_summary` | ✓ |
| Review and apply a repair | After-coords become working linework; reject exclude/repick actually change totals/confirm | `apply_repair` sidecar only; `exceptions.json` / `repick.json` unread; CLI has no `--propose` | ✗ |
| Obtain per-station areas | existing-design / existing-asbuilt / design-asbuilt / k95 / k98; invalid on named exceptions | `tests/test_area.py` kinds, D-07, D-12, D-13, D-15, D-16 | ✓ tracer |
| Unanswered checkpoint | `run_status=paused`, no `totals`, `kcs areas` exit 2; `assert_writable` raises | `test_paused_two_sections`, `test_cli_areas_exit_2_when_paused`, `test_assert_writable_paused` | ✓ |
| Outcome | Later AEA rests on inspectable geometry, not invented CAD | Invalid rings excluded (good). Accepted repairs do not enter geometry; re-confirm cannot restore compute | ✗ |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | User can ingest 2D cross-sections from a DWG via AutoCAD MCP into a working DXF copy without QSAVE of the source drawing | ✓ VERIFIED | Core never opens DWG (`test_parse_dxf_refuses_dwg` monkeypatches `ezdxf.readfile`). `require_working_dxf` requires an active hash-guard and a `.dxf` under the run. CLI discover copies the DXF into `run/work`. `HOST_SEQUENCE` documents Antigravity `drawing/open` → `get_variables` → `save_as_dxf`. Census fixture records sample INSUNITS 6. |
| 2 | User can store a per-project mapping profile and must confirm existing, design, as-built, and K-boundary lines on every cross-section before that section is computed | ✗ FAILED | Confirm-before-compute holds (`token_valid` gate). Profile round-trip/promote work in Python. CLI `kcs discover` overwrites `profile.json` with hardcoded version `"1"` HT/TK/CLOSE every scan (proof: version 2 with sample-layer rules → discover → version 1 HT/TK/CLOSE). `load_profile` is not used by the CLI. |
| 3 | User can review proposed CAD gap/topology repairs and apply them only after per-location approval | ✗ FAILED | Proposals exist (bridge/trim/closure tests). Apply does not change entity points; `after==before` for bridge/closure; compute still sees the unclosed pair (and then hits CR-01 hash mismatch). Exclude/repick sidecars are ignored by confirm/compute. `kcs repair` cannot propose. |
| 4 | User can obtain per-station areas for existing–design, existing–as-built, design–as-built, and each K layer; unclosed or self-intersecting polygons stay on a named exception list and are not included in approved totals | ✓ VERIFIED | `test_existing_asbuilt_and_design_asbuilt` (20/10/10), `test_k_region_confirmed_class` (k95 area 4, id `k95-30620-a`), `test_self_intersection_exception`, `test_unclosed_exception`. No `make_valid` in cad/area. Warning: an all-exception kind is still `status=approved` with `total=Decimal(0)` and can enter complete `kind_totals` as 0. |
| 5 | User sees the run pause, not complete, when a required checkpoint is unanswered; CLI refuses CAD/Excel writes without the same approval tokens | ✓ VERIFIED | `test_paused_two_sections` omits `totals`; `test_cli_areas_exit_2_when_paused` writes then returns 2. `assert_writable` raises on missing summary, stale hash, duplicate handle. No CAD/Excel write command exists yet; the guard is the library function later phases must call. CLI `areas` correctly does not call `assert_writable`. |
| 6 | parse_dxf records `$INSUNITS` from `doc.header` (never modelspace units) | ✓ VERIFIED | `cad.py:96-97`; `test_parse_dxf_insunits` expects 6 on the tracer DXF. |
| 7 | LWPOLYLINE/POLYLINE bulge densification replaces chords with ordered arc samples | ✗ FAILED | Proof: chord vertices kept then ARC samples appended (11 points, p0/p1 still the chord). POLYLINE bulge coerced to 0. `flattening(0.1)` is an undocumented float sagitta. |
| 8 | One discover call is bounded by the user region; outside entities omitted; empty bbox returns `[]` | ✓ VERIFIED | `test_outside_region_ignored`, `test_on_boundary_included`, `test_one_unit_outside_excluded`, `test_empty_region`. Warning: spanning segments with both vertices outside the bbox are dropped (WR-08). |
| 9 | A mapping profile proposes candidate entities only; a profile match never sets an approved role | ✓ VERIFIED | `test_propose_never_approves`, `test_propose_idempotent`, `test_asbuilt_and_k_rules`. CLI discover never calls `propose_candidates` (advisory path is API-only). |
| 10 | `confirm_section` refuses `blocked=True`; compute and `assert_writable` refuse a source handle on two confirmed summaries | ✓ VERIFIED | `test_confirm_refuses_blocked`, `test_compute_refuses_duplicate_handle`, `test_assert_writable_duplicate_handle`, `test_compute_unique_handle_after_assignment`. |
| 11 | Tracer section existing-design area is Decimal 20; kinds that need as-built or K stay unavailable, not zero | ✓ VERIFIED | `test_existing_design_area_20`; `test_na_asbuilt_unavailable` (`total is None`, reason `no-hc`). |
| 12 | Source DWG bytes are unchanged after ingest; core never opens a DWG | ✓ VERIFIED | `test_cli_discover_confirm_areas` sha256; `test_parse_dxf_refuses_dwg`. |
| 13 | `areas.json` carries Decimal-as-string quantities plus profile version snapshot, insunits, and effective gap_tolerance | ✗ FAILED | Quantities are Decimal strings. Proof: payload keys `run_status`/`sections`/`totals` only — no `insunits`, `gap_tolerance`, or `profile_version`. Snapshot file exists at confirm (`test_run_records_snapshot`) but is not copied onto areas.json. |
| 14 | A single local operator runs kcs discover, confirm, and areas sequentially; this phase does not define a parallel-run or interruption contract | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | Sequential CLI handlers exist. Tagged `verification: backstop`. No held-out concurrency/interruption test. |
| 15 | A correction during section review is a run-local override; promote writes a new profile version; the run snapshot is not mutated by a later promote | ✓ VERIFIED | `test_run_local_override_does_not_bump_version`, `test_promote_creates_new_version`, `test_run_records_snapshot`. Undone on the CLI path by truth 2. |
| 16 | Changing any selected entity, role, closure, or repair invalidates the previous ApprovalToken and compute raises until `confirm_section` runs again | ✗ FAILED | Invalidation holds (`test_change_invalidates_token`). Recovery does not: proof confirm → mutate repairs → confirm again → `AreaError: summary hash mismatch`; ledger length 2; first token matches old hash; last token matches new hash; `_token` returns first. |
| 17 | `gap_tolerance` is a profile Decimal with units metres; a run may override it in `overrides.json` | ✓ VERIFIED | `test_gap_tolerance_default`, `test_run_override_tolerance`, `test_effective_value_persisted`. Not copied onto `areas.json` (truth 13). |
| 18 | When a section lacks one unique parseable label, discover may set confidence `low` with nearest-TEXT evidence; it is never auto-confirmed | ✓ VERIFIED | `test_low_confidence_nearest`, `test_ambiguous_text_not_silent` (`station is None`). Warning: `write_sections` omits `evidence` from `sections.json` (WR-01). |
| 19 | If an entity handle is inside two proposed section local regions, both are blocked until assigned; the same source entity is not counted twice | ✓ VERIFIED | `test_entity_in_two_regions_blocks_both`, `test_explicit_assignment_clears_one`, `test_assignment_persisted`, `test_no_double_count`. Warning: `confirm_section` does not merge `assignments.json` itself (tests copy by hand; WR-07). |
| 20 | The tool may propose only two local repairs (bridge a small endpoint gap, or trim/extend to one unambiguous intersection) plus confirmed end closures, each with exact before/after and a stable proposal id | ✓ VERIFIED | `test_bridge_within_tolerance`, `test_no_bridge_over_tolerance`, `test_trim_extend_one_intersection`, `test_two_intersections_refused`, `test_closure_proposal_open_ends`. Propose-only; apply is truth 3/21. |
| 21 | apply_repair puts after-coordinates into working linework; reject exclude omits the kind from approved totals; reject repick forces the next confirm to supply replacement handles | ✗ FAILED | Proof: after apply, entity points unchanged, `closures_list=[]`, then compute raises CR-01. After exclude, existing-design still `total=20 status=approved exceptions=[]`. After repick, `confirm_section` of the same handles succeeds. Tests only assert sidecar files. |
| 22 | Disconnected valid regions of one kind sum to the section total; crossing confirmed role lines split into simple lobes summed as positive components (no signed netting) | ✓ VERIFIED | `test_disconnected_sum` (4+4=8); `test_crossing_lobes_no_netting` (two positive components, total is their sum). |
| 23 | Every K-layer region has a user-confirmed k95 or k98 class and a stable region_id; nearby CAD text is provenance only | ✓ VERIFIED | `test_k_region_confirmed_class` keeps `k95-30620-a` / provenance `K95` while CAD text is `K98 leftover`; `test_k_suggested_order_not_identity`. |
| 24 | Unclosed or self-intersecting components stay on a named exception list ordered by station metres then component_id and are omitted from approved component totals; no silent `make_valid` | ✓ VERIFIED | `test_self_intersection_exception`, `test_unclosed_exception`, `test_exception_order`. Grep: no `make_valid` in `src/`. |

**Score:** 17/24 truths verified (1 present, behavior-unverified)

### Required Artifacts

gsd-tools `verify.artifacts` reports 17/17 paths exist (L1). L2/L3/L4 below.

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/cad.py` | CadError, parse_dxf, require_working_dxf, HOST_SEQUENCE | ⚠️ HOLLOW densify | Exists, imported, DWG guard real. Bulge densify appends instead of replacing. |
| `src/kcs_core/profile.py` | MappingProfile, propose_candidates, confirm_section, token_valid, override/promote | ✓ VERIFIED | Substantive; CLI does not load it on discover. |
| `src/kcs_core/geometry.py` | discover, RepairProposal, propose/apply/reject_repair | ⚠️ HOLLOW apply | Discover is real. apply/reject persist sidecars the quantity path ignores. |
| `src/kcs_core/area.py` | all kinds, lobe split, exceptions, paused, assert_writable | ✓ VERIFIED | Tracer kinds and pause/write-guard hold. Does not consume repairs/exceptions.json. `_token` first-wins. |
| `src/kcs_core/result.py` | write_sections/profile/approvals/areas/summary | ✓ VERIFIED | Decimal-as-string, UTF-8. `_to_dict(SectionProposal)` drops `evidence`. `write_approvals` appends. |
| `src/kcs_cli/main.py` | kcs discover/confirm/repair/areas | ⚠️ PARTIAL | Commands exist. discover clobbers profile; `--section` parsed and ignored; repair has no propose. |
| `tests/fixtures/tracer_section.dxf` | 10×2 m existing-design ring, TEXT Km30+620 | ✓ VERIFIED | `test_parse_dxf_insunits`. |
| `tests/fixtures/census.json` | INSUNITS, layers, entity_type_counts from sample excerpt | ✓ VERIFIED | insunits 6, measurement 1, INSERT 36024 / MTEXT 29722 / LINE 69108. |
| `tests/fixtures/dummy_source.dwg` | Hash-guarded dummy source | ✓ VERIFIED | Never passed to `parse_dxf`. |
| `tests/test_*.py` (cad/profile/geometry/area/confirm) | Requirement-linked tests | ✓ EXISTS | 164 pytest including phase 1–2 passed. Several MAP-03/D-05 tests are sidecar-only (see Test Quality). |

### Key Link Verification

gsd-tools `verify.key-links` reports pattern-found on every PLAN-declared link. Pattern presence is not apply-to-totals wiring.

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `cad.py` | `run.py` | `require_working_dxf` → `verify_sources` | ✓ WIRED | Raises when status is not `active`. |
| `geometry.py` | `station.py` | `parse_station` | ✓ WIRED | No second grammar. |
| `area.py` | `profile.py` | `token_valid` / `summary_hash` | ⚠️ PARTIAL | Hash check runs, but `_token` reads the first ledger row so re-confirm cannot satisfy it. |
| `main.py` | `geometry.py` | discover after `require_working_dxf` | ✓ WIRED | Then clobbers `profile.json`. |
| `main.py` | `geometry.py` | repair → `apply_repair` / `reject_repair` | ⚠️ HOLLOW | Called, but apply does not change linework and reject does not reach totals. |
| `geometry.py` apply | `area.py` `_build_kind_geometry` | `summary["repairs"]` / updated points | ✗ NOT_WIRED | Area builder never reads `repairs`. |
| `geometry.py` reject exclude | `area.py` | `exceptions.json` | ✗ NOT_WIRED | Compute still returns approved 20. |
| `geometry.py` reject repick | `profile.py` confirm | `repick.json` | ✗ NOT_WIRED | Confirm of dropped handles succeeds. |
| `main.py` discover | `profile.py` `load_profile` | persist across scans | ✗ NOT_WIRED | Always `_default_profile()`. |
| `SectionProposal.evidence` | `sections.json` | `_to_dict` | ✗ NOT_WIRED | Evidence omitted. |
| `area.py` | shapely | `unary_union` / `polygonize` / `is_valid` | ✓ WIRED | No `make_valid`. Vertices go through `float()`. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `compute_section_areas` | kind totals | Confirmed summary entity points → shapely → `Decimal(str(poly.area))` | Yes, for closed tracer rings | ✓ FLOWING |
| `compute_section_areas` | unavailable kinds | `summary["not_applicable"]` | Yes, `total=None` | ✓ FLOWING |
| `apply_repair` | `summary["repairs"]` | Proposal `after` copied onto a sidecar list | Sidecar only; area path ignores it | ⚠️ HOLLOW |
| `reject_repair` exclude | `exceptions.json` | Named exception written | Quantity path ignores it | ✗ DISCONNECTED |
| `reject_repair` repick | `repick.json` | Handles listed | Confirm ignores it | ✗ DISCONNECTED |
| `kcs discover` | `profile.json` | Hardcoded `_default_profile()` | Overwrites stored rules | ✗ HOLLOW_PROP |
| `areas.json` | insunits / gap_tolerance | `parse_dxf` / profile | Not copied | ✗ DISCONNECTED |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Phase 1–3 tests | `uv run pytest tests/test_cad.py tests/test_profile.py tests/test_geometry.py tests/test_area.py tests/test_confirm.py tests/test_run.py tests/test_station.py tests/test_calc.py tests/test_tabular.py tests/test_golden.py tests/test_cli.py -q` | 164 passed | ✓ PASS (does not catch CR-01..05) |
| CR-01 re-confirm | live proof: confirm → mutate repairs → confirm → `compute_section_areas` | `AreaError: summary hash mismatch`; ledger_len=2; last token valid | ✗ FAIL |
| CR-02 apply | live proof: open pair, apply closure | `entity_points_unchanged True`; `closures_list []`; then CR-01 | ✗ FAIL |
| CR-03 exclude | live proof: reject exclude then compute | `total 20 status approved exceptions []` | ✗ FAIL |
| CR-03 repick | live proof: reject repick then confirm same handles | `confirm_after_repick SUCCEEDED` | ✗ FAIL |
| CR-04 bulge | live proof: LWPOLYLINE bulge=1 | chord then arc appended; POLYLINE bulges `['0','0']` | ✗ FAIL |
| CR-05 discover | live proof: write version 2 sample-layer profile, `kcs discover` | `clobbered_to_default True` | ✗ FAIL |
| D-16 / DWG | grep + suffix guard | no `make_valid`; `.dwg` refused before `readfile` | ✓ PASS |

### Probe Execution

No `scripts/*/tests/probe-*.sh` and no phase-declared probes. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| ING-03 | 03-01, 03-03 | Ingest 2D sections from DWG via AutoCAD MCP into a working DXF without QSAVE | ✓ SATISFIED | Host/core split + census excerpt + DWG suffix guard + hash-guard. Warning: parse skips MTEXT/INSERT/HATCH that dominate the sample census. |
| MAP-01 | 03-02 | Store a per-project mapping profile for existing/design/as-built/K-layer | ✗ BLOCKED | Python persist works; `kcs discover` destroys the stored profile. |
| MAP-02 | 03-01, 03-02, 03-03 | Confirm existing, design, as-built, K-boundary before compute | ✓ SATISFIED | Token gate + N/A reasons + blocked/duplicate-handle refusal. Re-confirm recovery is MAP-02/D-05 and is blocked (see GEO/MAP gaps). |
| MAP-03 | 03-04 | Review proposed CAD repairs and apply only after per-location approval | ✗ BLOCKED | Propose tests pass; apply/reject do not change geometry or totals; no CLI propose. |
| MAP-04 | 03-05 | Pause when a checkpoint is unanswered; refuse CAD/Excel writes without tokens | ✓ SATISFIED | Paused payload + exit 2 + `assert_writable`. |
| GEO-01 | 03-01, 03-05 | Per-station areas for existing–design, existing–as-built, design–as-built, each K layer | ✓ SATISFIED | Kind tests at value level. |
| GEO-02 | 03-05 | Unclosed/self-intersecting stay on a named exception list; not in approved totals | ✓ SATISFIED | Exception tests; no `make_valid`. Warning: all-exception kind is `approved` + `Decimal(0)`. |

REQUIREMENTS.md maps ING-03, MAP-01..04, GEO-01, GEO-02 to Phase 3. No orphaned IDs. All seven are accounted for.

### Review findings (independent)

| ID | Claim | Independent result |
| --- | ------ | ------------------- |
| CR-01 | First ledger token wins; re-confirm cannot restore compute | CONFIRMED BLOCKER |
| CR-02 | apply_repair does not mutate working linework; bridge after==before | CONFIRMED BLOCKER |
| CR-03 | exclude/repick never reach confirm or totals | CONFIRMED BLOCKER |
| CR-04 | Bulge densify appends chords+arcs; POLYLINE drops bulge | CONFIRMED BLOCKER (PLAN densify must-have; tracer has no bulge so GEO-01 tracer still 20) |
| CR-05 | kcs discover overwrites profile.json | CONFIRMED BLOCKER |
| WR-01 | evidence dropped from sections.json | CONFIRMED warning |
| WR-02 | IR skips MTEXT/INSERT/HATCH | CONFIRMED warning (census counts) |
| WR-03 | float shapely.area; all-exception approved 0 | CONFIRMED warning |
| WR-04 | insunits/gap_tolerance omitted from areas.json | CONFIRMED; raised to FAILED must-have |
| WR-05 | CLI `--section` ignored | CONFIRMED warning |
| WR-06 | ByLayer ACI/linetype unresolved | CONFIRMED warning |
| WR-07 | assignments.json not merged at confirm | CONFIRMED warning |
| WR-08 | spanning segments with vertices outside bbox dropped | CONFIRMED warning |
| IN-01 | propose_repairs not on CLI | CONFIRMED; contributes to MAP-03 fail |
| IN-02 | builtin `round` on trim intersection | CONFIRMED warning |

### Decision Coverage

gsd-tools `check.decision-coverage-verify`: 16/16 CONTEXT.md decisions substring-honored (non-blocking). Behavioral misses against D-05 (last-token recovery), D-06 (CLI profile persist), D-08 (apply-to-linework), D-10 (exclude/repick wiring) are the gaps above.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_cad.py | ING-03 | 4 | 0 | no | value (INSUNITS 6); bulge only `len>2` | INSUFFICIENT for densify |
| tests/test_profile.py | MAP-01, MAP-02 | 11 | 0 | no | value | OK for persist; no rediscover clobber case |
| tests/test_geometry.py | ING-03, MAP-02, MAP-03 | 24 | 0 | no | value on propose; sidecar-only on apply/reject | INSUFFICIENT for MAP-03 apply |
| tests/test_area.py | GEO-01, GEO-02 | 14 | 0 | no | value (20/10/4/8) | OK |
| tests/test_confirm.py | MAP-02, MAP-04 | 10 | 0 | no | value (paused, exit 2) | OK; no re-confirm success case |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 4 (bulge densify, apply linework, exclude totals, re-confirm restore) → WARNING (tests exist and pass; they do not prove the requirement)

Misleading tests (Confirmation Bias Counter):
- `test_apply_repair_updates_summary` passes by asserting `summary["repairs"]` and hash change — not working linework.
- `test_reject_exclude` passes by asserting `exceptions.json` — compute still approves the kind.
- `test_lwpolyline_keeps_bulge` passes because appended arc samples make `len>2`.
- `test_change_invalidates_token` never calls `confirm_section` a second time.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/kcs_core/cad.py | 56-71 | Densify concatenates chord+arc | 🛑 Blocker | Wrong IR for bulged polylines |
| src/kcs_core/area.py | 225-233 | First-token wins | 🛑 Blocker | D-05 recovery unreachable |
| src/kcs_core/geometry.py | 397-422 | apply writes sidecar only | 🛑 Blocker | MAP-03 apply is a no-op on geometry |
| src/kcs_cli/main.py | 167-173 | discover clobbers profile | 🛑 Blocker | MAP-01 CLI persist |
| src/kcs_core/geometry.py | 355-361 | builtin `round(..., 6)` | ⚠️ Warning | Banker's rounding on trim after-coords |
| src/kcs_core/area.py | 51-53, 127-128 | `float()` vertices into shapely | ⚠️ Warning | IEEE residue in approved m² |
| src/kcs_cli/main.py | 182-208, 293-300 | `--section` unused | ⚠️ Warning | Confirm/areas ignore the flag |

No `TBD`/`FIXME`/`XXX` in phase-modified `src/`.

No later milestone phase (4–7) covers repair apply, last-token recovery, bulge densify, or profile clobber. Nothing deferred.

### Human Verification Required

Status is `gaps_found`, so these do not set `human_needed`. Recorded so they are not lost:

1. **AutoCAD MCP export (harvested from 03-01-PLAN `<human-check>`)**
   **Test:** After `drawing/open` + `save_as_dxf` of the sample DWG, re-hash the source and confirm the working DXF is a different path.
   **Expected:** Source sha256 unchanged; DXF suffix; not the DWG path.
   **Why human:** Host AutoCAD session. `census.json` / `bvhc_dot13_excerpt.dxf` show the checkpoint already ran once.

2. **Backstop sequential contract (truth 14)**
   **Test:** Held-out overlapping discover/confirm/areas, or explicit accept that one local sequential operator is the whole contract.
   **Expected:** No silent corruption, or a documented refusal.
   **Why human:** `verification: backstop`. Sequential handlers are not a concurrency proof.

### Gaps Summary

The tracer path is real: hash-guarded DXF ingest, region-bounded discover, one-summary confirm, existing-design 20, remaining GEO-01 kinds, invalid rings on an exception list, paused run with `kcs areas` exit 2, DWG never opened, no `make_valid`, unsigned lobes. Phase 1–2 tests still pass (164).

The phase goal is not achieved because the mapping/repair loop the goal names is hollow on the user CLI:

1. **MAP-03 apply/reject** — accepting a repair cannot close geometry; excluding a repair cannot drop a kind; repick cannot block re-confirm. This is the same root as CR-02/CR-03.
2. **D-05 recovery** — any legitimate re-confirm after a change leaves compute permanently hash-mismatched (CR-01). Operators cannot finish the documented repair→re-confirm→areas path.
3. **MAP-01 CLI persist** — `kcs discover` destroys promoted profiles (CR-05).
4. **ING-03 densify** — bulged LWPOLYLINE IR is chord+arc tail; old-style POLYLINE drops bulge (CR-04).
5. **D-06/D-09 on areas.json** — insunits and effective gap_tolerance never reach the geometry result (WR-04).

Fix those five, then re-verify. Do not treat the green pytest run as MAP-03/D-05 evidence.

---

_Verified: 2026-08-30T14:05:40Z_
_Verifier: Claude (gsd-verifier)_
