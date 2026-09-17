---
phase: 11-culvert-takeoff
plan: 06
subsystem: culvert-takeoff
tags: [culvert, takeoff, d-14, operand-license, grid, audit-hash, regression]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence
    provides: "operand_view / write_operand_view / culvert_operand + culvert_extract tokens / extract_confirmed_fields (the D-14 license store)"
  - phase: 11-culvert-takeoff
    provides: "resolve_operand, FORMULAS len_area, propose/compute, and the _culvert_run test fixture (11-01); the 11-VERIFICATION CR-01 reproduction (11-05 close)"
provides:
  - "resolve_operand hashes the STORED licensed field_ids list (same view audit._current_hashes recomputes) and requires the bound field_id to be a member of it before token_valid"
  - "tests/test_culvert_takeoff.py::test_cul01_multifield_grid_license — two licensed grid cells on one token, one bound, one extract-confirmed-but-unlicensed"
affects: [12-reconciliation-and-controlled-outputs, 13-independent-acceptance-and-agy-e2e]

actuals:
  tokens: 1820
  tasks: 2
  commits: 3           # MEASURED: git rev-list --count f4dd844..HEAD (2 task commits + this plan's metadata commit)
  plan_head_before: f4dd844b321d207a488c1eac2c20ceb159ce2160

tech-stack:
  added: []
  patterns:
    - "One evidence + many field_ids (D-14 grid license): the takeoff hashes the stored license list, never a one-field rebuild of the bound field"
    - "Licensed != bound: a field on the approved list is eligible, and only the caller's role binding makes it an operand"
    - "Membership check ordered BEFORE token_valid: extract-confirmed is not a license"

key-files:
  created: []
  modified:
    - src/kcs_core/takeoff.py
    - tests/test_culvert_takeoff.py

key-decisions:
  - "operand_view is called with field_ids omitted so the stored licensed list is re-read — the same recompute audit._current_hashes performs, keeping the takeoff and the audit classifier on one hash (D-14)"
  - "The bound field_id must be a member of the licensed list BEFORE token_valid; membership is a separate gate from hash validity because extract-confirmed is not an operand license (CR-01 inverse hole)"
  - "The culvert_operand row must itself list the bound field, so a singleton row can never license a sibling cell of the same evidence"
  - "Role stays the caller's binding key and the field id never implies one (D-01)"
  - "No new function, op, CLI flag, MCP tool, or module — the fix is inside resolve_operand"

patterns-established:
  - "Multi-field license hash alignment: any future reader of an operand license must recompute the view the same way audit does (stored list) and check membership"

requirements-completed: [CUL-01]

coverage:
  - id: D1
    description: "A token-valid Phase 09/10 multi-field (grid) operand license licenses a takeoff binding of one LISTED field"
    requirement: CUL-01
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_multifield_grid_license"
        status: pass
      - kind: integration
        ref: "PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_takeoff.py -q (26 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "A field extract-confirmed on that same evidence but absent from the licensed list never enters a formula (operand_not_approved, never a computed number)"
    requirement: CUL-01
    verification:
      - kind: unit
        ref: "tests/test_culvert_takeoff.py#test_cul01_multifield_grid_license (cell-X → operand_not_approved naming cell-X, the license and D-14)"
        status: pass
    human_judgment: false
  - id: D3
    description: "No regression on the one-field-per-evidence path and the K95/K98 goldens"
    verification:
      - kind: integration
        ref: "PYTHONUTF8=1 uv run python -m pytest -q (473 passed, 10 warnings)"
        status: pass
      - kind: other
        ref: "git diff --stat -- tests/golden/ (empty)"
        status: pass
    human_judgment: false

duration: 5 min
completed: 2026-09-17
status: complete
---

# Phase 11 Plan 06: Multi-field grid operand license Summary

**`resolve_operand` now hashes the stored D-14 licensed field list and requires the bound `field_id` to be on it, so an approved grid token licenses one listed cell while an extract-confirmed but unlicensed cell stays `operand_not_approved`.**

## Performance

- **Duration:** 5 min
- **Started:** 2026-09-17T00:56:02Z
- **Completed:** 2026-09-17T01:01:31Z
- **Tasks:** 2 completed
- **Files modified:** 2

## Accomplishments

- Closed 11-VERIFICATION truth 6 / CR-01: a `culvert_operand` token issued over a multi-field (grid) evidence — the documented Phase 09 D-14 shape PDF-05 tables use — now licenses a takeoff binding of one listed field instead of collapsing the line to `missing_operand`.
- Closed the inverse hole the review named: `resolve_operand` refuses a bound `field_id` that is extract-confirmed on that evidence but absent from the license, *before* `token_valid`, and the matching `culvert_operand` row must itself list the bound field — so an unlicensed cell can never reach a formula.
- Put the takeoff on the same hash the audit already recomputes (`operand_view` with the stored list, exactly `audit._current_hashes`), so a token the audit classifier reports `effective` can no longer be refused by the calculation path.
- Preserved the fail-closed states (`missing_operand`, `not_extract_confirmed`, `conflict`, empty-raw) and the caller-supplied role (D-01); no new op, CLI flag, MCP tool, module, or ledger row.

## Task Commits

Each task was committed atomically (TDD RED → GREEN):

1. **Task 1: End-to-end multi-field grid license — failing test (CUL-01, D-14)** - `3489beb` (test)
2. **Task 2: resolve_operand against stored license + fid membership (D-14)** - `9d83469` (feat)

**Plan metadata:** see the `docs(11-06)` close-out commit.

_Note: no REFACTOR commit — the GREEN diff was already the minimal shape of the fix._

## Files Created/Modified

- `src/kcs_core/takeoff.py` — `resolve_operand` recomputes `operand_view(run_dir, eid)` with `field_ids` omitted (stored licensed list), requires `fid` membership in `view["field_ids"]` before `token_valid`, and requires the `culvert_operand` row to list the bound `fid`.
- `tests/test_culvert_takeoff.py` — new `_grid_operand_license` fixture helper (one grid evidence, three cells, extract-confirmed as a whole; license over `cell-L`/`cell-W` written through `culvert.operand_view` + `write_operand_view`) and `test_cul01_multifield_grid_license`.

## Decisions Made

- **Hash the stored list, not a one-field rebuild.** `operand_view(run_dir, eid)` with `field_ids=None` re-reads `culverts/operands/{eid}.json`, which is byte-for-byte the recompute `audit._current_hashes` performs (it passes `stored["field_ids"]` explicitly). One hash, two readers.
- **Membership is a separate gate before `token_valid`.** `summary_hash` includes `field_ids`, so a switch to the stored list alone would let *any* extract-confirmed field of that evidence through. The membership test is what keeps `cell-X` out.
- **The row must list the bound field too.** A token whose `field_ids` omits the bound field is not a license for it, even if its hash would otherwise match.
- **Test asserts only the post-fix behavior.** The tracer deliberately asserts the licensed cell's computed raw (`"11.00"` = `Decimal("5.5") * Decimal("2.0")`) rather than pinning HEAD's wrong `operand_not_approved`, so the test documents the contract instead of the defect.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None. The RED phase reproduced CR-01 on the first run (`assert None == '11.00'` — the bound cell was refused), confirming the fixture actually exercises the gap rather than passing vacuously.

## TDD Gate Compliance

| Gate | Commit | Evidence |
|------|--------|----------|
| RED | `3489beb` (`test(11-06): …`) | `pytest tests/test_culvert_takeoff.py::test_cul01_multifield_grid_license` → returncode 1, failing assertion `assert None == '11.00'` on the target test for the planned behavior (not a collection/fixture error) |
| GREEN | `9d83469` (`feat(11-06): …`) | the same test passes; `pytest tests/test_culvert_takeoff.py -q` → 26 passed |
| REFACTOR | — | not needed; the GREEN diff (17 insertions / 2 deletions) was already minimal |

## Verification

| Check | Command | Result |
|-------|---------|--------|
| New test | `pytest tests/test_culvert_takeoff.py::test_cul01_multifield_grid_license -q` | pass |
| Takeoff suite | `pytest tests/test_culvert_takeoff.py -q` | 26 passed |
| Full regression | `pytest -q` | 473 passed, 10 warnings, 0 failed |
| Goldens | `git diff --stat -- tests/golden/` | empty |
| No new surface | grep `multifield` in `ops.py` / `main.py` / `server.py` | 0 hits — no op, CLI flag, or MCP tool added |

## Known Stubs

None — the change is a hash/membership alignment inside an existing function; no placeholder values, TODOs, or unwired data sources were introduced.

## Threat Flags

None — no new network endpoint, auth path, file access pattern, or trust boundary was introduced. Both threat-register mitigations for this plan are implemented (T-11-06-01: the stored-list view is hashed so a D-14 grid token that classifies effective actually licenses the bound field; T-11-06-02: `fid` membership of both the view and the approval row is required before `token_valid`). T-11-07 holds (`tests/golden/` untouched), and T-11-03 is unchanged (`evidence_id`/`field_id` traversal stays owned by `pdfimg._valid_section_name` / `require_run_artifact` — this plan adds no path builder).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The goal clause "từ các toán hạng đã được duyệt ở Phase 09/10" now holds for the D-14 multi-field grid license as well as the field/XLSX one-field path; both the audit classifier and the calculation path hash the same operand view.
- Still open and deliberately untouched by this plan (named in 11-REVIEW as warnings, out of this gap): WR-01 `sum_parts` child ordering, WR-02 `edit_lines set_role` not re-applying `_PURCHASE_ROLES`, WR-04 grid `conflict_group`, WR-05 exclusions identity, WR-06/WR-07.
- CARRY-04 (the KM122 culvert reference set is not engineer-approved) remains a milestone-level blocker: no OFFICIAL output until the engineer decides.

---
*Phase: 11-culvert-takeoff*
*Completed: 2026-09-17*

## Self-Check: PASSED

- `FOUND: .planning/phases/11-culvert-takeoff/11-06-SUMMARY.md`
- `FOUND: tests/test_culvert_takeoff.py`
- `FOUND: src/kcs_core/takeoff.py`
- `FOUND: 3489beb` (Task 1 RED commit)
- `FOUND: 9d83469` (Task 2 GREEN commit)
- `def test_cul01_multifield_grid_license` present (1 match)
- no `field_ids=[fid]` singleton rebuild remains in `resolve_operand`
