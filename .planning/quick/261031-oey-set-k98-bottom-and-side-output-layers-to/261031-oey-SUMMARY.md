---
phase: quick-261031-oey
plan: "01"
subsystem: autolisp-output-layers
tags: [autolisp, k98, guide, layer-color, aci, offline-tests]

# Dependency graph
requires:
  - phase: quick-261031-oey
    provides: existing K98 bottom/side workers, registration marker reader and offline Lisp host stubs
provides:
  - Fixed K98 bottom output layer H566_dayk98 (ACI 6, magenta)
  - Fixed K98 side output layer H566_bienk98 (ACI 6, magenta) with strict readback
  - Fixed registered TK guide output layer H566_dongtk (ACI 2, yellow)
  - Dedicated LAYER-record colour normalisation and TrueColor clearing behind writable/lock checks
  - Offline regressions for exact layer/colour, provenance, ownership replacement and refusals
affects: [K98 bottom/side workers, TK guide drawing, registration ownership, check_kl_export harness]

# Actuals — same scale as the plan estimate (chars/4 over the realized diff).
actuals:
  tokens: 7159
  tasks: 2
  commits: 0  # orchestrator-owned per the quick-task dispatch; executor committed nothing

tech-stack:
  added: []
  patterns:
    - "One fixed output layer per command, created/coloured inside the command's owned undo group"
    - "Layer colour set through tblobjname -> vla-object -> vla-put-Color; ACI readback and ColorMethod checked"
    - "GUIDE provenance stays in xdata while the destination layer is fixed"

key-files:
  created: []
  modified:
    - autolisp/actions/bienk98.lsp
    - autolisp/functions/k98-side.lsp
    - autolisp/actions/dongtk.lsp
    - autolisp/functions/registration-box.lsp
    - scripts/check_kl_export.py

key-decisions:
  - "K98 bottom -> H566_dayk98 and sides -> H566_bienk98, both ACI 6, matching Bo K98; TK guides -> H566_dongtk ACI 2"
  - "A single local helper h566-fixed-layer (in bienk98.lsp) owns create/check/set/readback and is reused by the guide writer"
  - "Only the dedicated target layer record's colour/TrueColor is touched; flags/state and source/unrelated layers are preserved"
  - "cp-reg-marks admits H566_dongtk only for a valid GUIDE LINE; legacy H566_<source> GUIDEs remain owned"
  - "No package installs, configuration, modules or geometry refactor; all evidence is offline host-stub evidence"

requirements-completed: [QUICK-261031-oey]

# Coverage metadata. Offline automation is proven; native acceptance is not claimed.
coverage:
  - id: D1
    description: "K98 bottom and side actions emit H566_dayk98 / H566_bienk98 with ACI 6 on both the LAYER record and the entity"
    requirement: QUICK-261031-oey
    verification:
      - kind: unit
        ref: "scripts/check_kl_export.py#OutputLayerColorTests.test_bottom_and_side_actions_emit_fixed_magenta"
        status: pass
      - kind: unit
        ref: "scripts/check_kl_export.py#OutputLayerColorTests.test_existing_writable_targets_normalise_only_their_colour"
        status: pass
      - kind: unit
        ref: "scripts/check_kl_export.py#OutputLayerColorTests.test_protected_fixed_targets_refuse_before_any_output"
        status: pass
    human_judgment: true
    rationale: "Host stubs only; native AutoCAD colour rendering/acceptance is deliberately not claimed."
  - id: D2
    description: "Registered TK guides emit H566_dongtk ACI 2 with original source provenance and repeat/legacy ownership"
    requirement: QUICK-261031-oey
    verification:
      - kind: unit
        ref: "scripts/check_kl_export.py#OutputLayerColorTests.test_registered_guides_emit_fixed_yellow_output"
        status: pass
      - kind: unit
        ref: "scripts/check_kl_export.py#OutputLayerColorTests.test_guides_replace_owned_output_and_keep_foreign_entities"
        status: pass
      - kind: unit
        ref: "scripts/check_kl_export.py#OutputLayerColorTests.test_protected_guide_target_keeps_previous_owned_output"
        status: pass
    human_judgment: true
    rationale: "Host stubs only; native AutoCAD entity/layer inspection and acceptance is deliberately not claimed."

# Metrics
duration: ~30min
completed: 2026-10-31
status: complete
---

# Quick 261031-oey: K98 and TK guide fixed output layers Summary

**K98 bottom/side results now land on magenta H566_dayk98/H566_bienk98 (ACI 6) and registered TK guides on yellow H566_dongtk (ACI 2), with dedicated layer records, preserved source provenance and unchanged geometry/ownership lifecycles.**

## Performance

- **Duration:** ~30 min (offline only)
- **Completed:** 2026-10-31
- **Tasks:** 2/2
- **Files modified:** 5

## Accomplishments

- Bottom and side workers choose one literal destination per side-mode, preflight its locked/frozen flags before any undo group, and build each polyline with explicit `group 8` and `group 62 = 6` (no `tb-cur-ed`/CECOLOR/TrueColor inheritance).
- New `h566-fixed-layer` creates a missing target through `cp-lay`, verifies `cp-lay-bad`, sets the LAYER record colour through `tblobjname` -> `vlax-ename->vla-object` -> `vla-put-Color`, then reads back ACI and ColorMethod; only the target layer's colour/TrueColor changes.
- `kb-side-copy-check` now requires exactly `H566_bienk98`, entity ACI 6 and no group 420 while retaining every vertex/base/normal/elevation/upward-collinearity oracle.
- `h566-op-dongtk` writes `H566_dongtk` ACI 2 lines through `tb-line-data` with the unchanged `cp-reg-xdata` arguments (original `olay` provenance); a failed target setup is reported as non-success and prior owned guides stay.
- `cp-reg-marks` gained only a GUIDE-role, LINE-type `H566_dongtk` allowance (case-insensitive), so repeat Draw and re-registration retire the owned guide without admitting foreign/malformed/unmarked entities.
- The offline harness now keeps real LAYER records, exposes `tblobjname`/layer Color/TrueColor and clears modeled TrueColor when an ACI is set, so tests assert stored records and effective entity colours.

## Verification Evidence

| Check | Command | Result |
|---|---|---|
| Task 1 RED (before Lisp) | `uv run --no-sync python -X utf8 -m unittest discover -s scripts -p check_kl_export.py -k K98SideExtensionTests -k OutputLayerColorTests -v` | Ran 8, FAILED (8) — first `AssertionError: h566-fixed-layer is missing` |
| Task 1 GREEN | same focused command | Ran 8, OK |
| Task 2 RED (before Lisp) | `uv run --no-sync python -X utf8 -m unittest discover -s scripts -p check_kl_export.py -k OutputLayerColorTests -v` | Ran 6, FAILED (3) — e.g. `'H566_DONG' != 'H566_dongtk'` |
| Task 2 GREEN / final focused | focused command above | Ran 11 tests in 34.612 s, OK |
| Static AutoLISP | `uv run --no-sync python -X utf8 scripts/check_autolisp.py autolisp` | PASS: 47 AutoLISP file(s) |
| GUI routing | `uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only` | exit 0, 4 PASS lines |
| Full offline checker | `PYTHONUTF8=1 uv run --no-sync python scripts/check_kl_export.py` | exit 0, 27 reported PASS lines |
| Whitespace | `git diff --check` | exit 0 (only Git's benign autocrlf LF->CRLF notice for the Python file) |
| Encodings | byte inspection | all four `.lsp`: UTF-8 BOM + CRLF, 0 LF-only lines; `check_kl_export.py`: no BOM, LF |

Final coordinator checks: 13 focused tests passed in 41.261 s; static checks passed for 47 files; the final full checker and GUI-routing command both completed with exit 0, followed by a clean `git diff --check`. Two added regressions first failed, then passed: AutoCAD layer-name case-insensitive readback, and refusal when TrueColor/ColorMethod cannot be read. Side readback accepts only the requested logical layer, and the dedicated-layer helper requires confirmed ACI ColorMethod 195. `OutputLayerColorTests` now has 8 tests.

All checks use synthetic host stubs. No AutoCAD/GUI/MCP/COM host operation, DWG access, deployment, migration or native acceptance was performed. Changes remain uncommitted.

## Files Created/Modified

- `autolisp/actions/bienk98.lsp` — added `h566-fixed-layer`; unified fixed-destination preflight; explicit magenta layer/ACI for bottom and sides; failure-only reporting.
- `autolisp/functions/k98-side.lsp` — strict `H566_bienk98` + ACI 6 + no-TrueColor copy readback, geometry oracles unchanged.
- `autolisp/actions/dongtk.lsp` — protected-target preflight; fixed `H566_dongtk` ACI 2 output; unchanged xdata provenance and owned-GUIDE replacement; yellow success description.
- `autolisp/functions/registration-box.lsp` — narrow GUIDE/LINE allowance for `H566_dongtk`; legacy source-layer ownership retained.
- `scripts/check_kl_export.py` — real LAYER records/`tblobjname`/layer colour stubs; updated superseded output expectations; added `OutputLayerColorTests` (8 tests) and harness/static expectation updates.

## Decisions Made

- One fixed output layer per command; no per-source `H566_` naming remains for these three outputs.
- Layer normalisation is colour-only and refuses locked/frozen targets rather than repairing flags.
- Destination naming is not provenance: GUIDE xdata still records the original source layer and handles.
- A single small local helper is reused by both writers instead of duplicating create/check/set/readback logic; no shared helper behaviour changed.

## Deviations from Plan

None to implementation scope. One superseded static assertion in the full checker still pinned the old `tb-cur-ed (list (cons 8 (car pr)))` bottom shape; it was updated to the new explicit bottom destination/colour contract (test expectation, not production behaviour).

## Issues Encountered

- The first full-checker run stopped on that superseded static assertion; updated it and reran to exit 0.
- Native acceptance remains unclaimed by design: the offline host models layer records and colours but is not AutoCAD.

## Task Commits

None — staging/commits and STATE/ROADMAP bookkeeping are orchestrator-owned for this quick task. The executor left the changes uncommitted.

## Next Phase Readiness

- Implementation and offline verification are complete; ready for orchestrator staging/commit.
- Native AutoCAD UAT (layer colours, locked/frozen refusal, repeat replacement on a real drawing) is still required and was intentionally not performed.
