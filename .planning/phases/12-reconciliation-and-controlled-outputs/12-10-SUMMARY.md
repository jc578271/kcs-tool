---
phase: 12-reconciliation-and-controlled-outputs
plan: 10
subsystem: testing
tags: [culvert, purchase, draft-official-gate, decimal, pytest, doc-07]

# Dependency graph
requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "_purchase_unsettled(purchase, current_table) shared by draft_blockers and official_blockers (12-08/12-09), op_culvert_rule_propose/approve, op_culvert_output_build/release, and the 12-07/12-08/12-09 driver-path fixtures"
provides:
  - "_purchase_unsettled PURCHASE_DECISION_FIELDS compare is None-as-empty (plus Decimal-equal when both present texts parse), so a grounded JSON number 0 / 0.0 settles against the persisted '0'"
  - "tests/test_culvert_output.py::test_doc07_driver_path_json_number_zero — propose+approve a full p1 with waste_pct the integer 0, compute_purchase, close reference, build non-DRAFT, release promotes"
  - "tests/test_culvert_output.py::test_doc07_purchase_field_compare_is_none_as_empty — the int 0 / 0.0 / None / '' / '10' compare matrix"
affects: [12-verification, phase-13-eval, culvert official release]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
# Same estimateTokens scale (chars/4 over the realized diff), never a harness token count.
actuals:
  tokens: 2808
  tasks: 3
  commits: 3
plan_head_before: 017e0296532dcc066a8f43b346f415b937d63f34

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Present-vs-empty compare: '' if value is None else str(value), then Decimal-equality as a second chance — never a falsy test on a value a caller may legally send as JSON number 0"
    - "One shared predicate helper behind both the DRAFT and OFFICIAL gates, changed in place — no second gate, no parallel artefact binding"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert_output.py
    - tests/test_culvert_output.py

key-decisions:
  - "The field compare is None-as-empty plus Decimal-equal, implemented as a nested _agrees() inside _purchase_unsettled: same helper, same two callers, same reason text — no second gate and no new module surface (D-07, D-08, D-16)"
  - "InvalidOperation moved into the module-level decimal import; a text that cannot parse is simply not numerically equal (never an error, never a default)"
  - "The helper matrix (interfaces item 6, optional) was pinned as a sibling test: it is the only evidence for float 0.0, None and '' — all three named in must_haves truth 3"
  - "Task 3 was read-only regression, so it produced no file change and no separate task commit; its evidence rides this SUMMARY"

patterns-established:
  - "A grounded falsy value is a value: JSON number 0 is not a missing field, and the test that pins it must propose the number, never the string"

requirements-completed: [DOC-07]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "An engineer who proposes and approves a full purchase p1 with waste_pct as the JSON NUMBER 0, computes purchase, and closes the reference set gets a non-DRAFT build and can promote the whole set OFFICIAL through the shared op"
    requirement: DOC-07
    verification:
      - kind: integration
        ref: "tests/test_culvert_output.py::test_doc07_driver_path_json_number_zero"
        status: pass
    human_judgment: false
  - id: D2
    description: "The shared PURCHASE_DECISION_FIELDS compare treats only None (or empty text) as empty: int 0 and float 0.0 settle against the persisted string 0, while None, '' and the 12-09 string pair '10' vs '0' stay unsettled"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py::test_doc07_purchase_field_compare_is_none_as_empty"
        status: pass
    human_judgment: false
  - id: D3
    description: "The 12-07 settled path, the 12-08 pending/status sentinel, the 12-09 string-typed stale rule, promote_set's default token requirement and the build op's draft_blockers source all survive unchanged, with goldens byte-identical"
    verification:
      - kind: integration
        ref: "PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -q (27 passed)"
        status: pass
      - kind: integration
        ref: "PYTHONUTF8=1 uv run python -m pytest tests/ -q (522 passed, 0 failed)"
        status: pass
      - kind: other
        ref: "git diff --stat -- tests/golden/ src/kcs_core/ops.py src/kcs_core/audit.py src/kcs_cli src/kcs_mcp src/kcs_core/culvert_reconcile.py src/kcs_core/takeoff.py (empty)"
        status: pass
    human_judgment: false

# Metrics
duration: 6min
completed: 2026-09-19
status: complete
---

# Phase 12 Plan 10: JSON-Number 0 % Waste Settles Against the Current Purchase Rule Summary

**A currently-approved purchase table whose `waste_pct` is the JSON number 0 now leaves DRAFT and promotes the whole set OFFICIAL, because `_purchase_unsettled` treats only `None` as empty instead of any falsy value.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-09-19T02:18:35Z
- **Completed:** 2026-09-19T02:24:44Z
- **Tasks:** 3 (2 committed, 1 read-only regression)
- **Files modified:** 2

## Accomplishments

- Closed the carried-forward 12-VERIFICATION SC5 / DOC-07 WR-06 blocker: `_purchase_unsettled` compared with `str(value or "")`, so a legal explicit `0` % became the empty text, disagreed with `compute_purchase`'s persisted `"0"`, and deadlocked the set in DRAFT — with a recompute reason naming a command that could never clear it.
- The compare is now `"" if value is None else str(value)` with a Decimal-equality fallback, so JSON `0` and `0.0` both settle against `"0"` while `"10"` vs `"0"` (the 12-09 CR-02 contract) still keeps DRAFT and `None` / `""` still disagree. Both gates that share the helper — `draft_blockers` and `official_blockers` — moved together, because they are one helper.
- Pinned the gap end-to-end on the real op path: `test_doc07_driver_path_json_number_zero` proposes and approves the integer-0 table through `op_culvert_rule_propose` / `op_culvert_rule_approve`, computes purchase, builds, host-fakes the PDFs with the build envelope's own draft flag, and releases. It was RED on HEAD against a `waste_pct` typed as a number — the fixture that the 12-07 settled path and the 12-09 stale-rule path could not reach, because both plant strings.
- No production surface beyond the one compare moved: `ops.py`, `audit.py`, CLI, MCP, `culvert_reconcile.py`, `takeoff.py`, the workbook layout, the PDF export and `tests/golden/` are all byte-identical.

## Task Commits

Each task was committed atomically:

1. **Task 1: End-to-end JSON-number 0 % waste — failing driver-path test** - `688e7a8` (test)
2. **Task 2: Helper treats grounded 0 / 0.0 as present and equal to persisted 0** - `28cc872` (fix)
3. **Task 3: Keep 12-07/12-08/12-09 regression and golden empty** - no commit (read-only regression; no file change)

**Plan metadata:** the `docs(12-10): complete JSON-number 0 % waste purchase-rule settlement plan` commit on this branch (not hash-pinned here: this file rides that commit)

_Note: Task 3 ran the full output suite plus the consumer suites and changed nothing, so an empty commit would add no audit value — its evidence is the coverage block above._

## Files Created/Modified

- `src/kcs_core/culvert_output.py` - `_purchase_unsettled` now maps `None` to the empty text and otherwise `str(value)`, with a Decimal-equality fallback; a nested `_agrees()` keeps the change local to the one field loop. `InvalidOperation` joined the module-level `decimal` import. The docstring records why a grounded falsy value must not read as a missing one (D-07).
- `tests/test_culvert_output.py` - adds `test_doc07_driver_path_json_number_zero` (RED on HEAD, GREEN after the fix) and `test_doc07_purchase_field_compare_is_none_as_empty` (the int 0 / 0.0 / `None` / `""` / `"10"` matrix).

## Decisions Made

- **One helper, changed in place.** The compare lives inside the existing `_purchase_unsettled`, so `draft_blockers` and `official_blockers` cannot drift and no second gate, hash, artefact binding, CLI flag or MCP tool appears (D-08, D-16).
- **`_agrees()` is nested, not module-level.** It has exactly one caller in one field loop; keeping it inside `_purchase_unsettled` makes the whole contract readable in one screen and leaves no new module surface.
- **A text that cannot parse is not numerically equal.** `Decimal("takeoff")` raises `InvalidOperation`, caught and returned as `False` — the equality of plain texts is already handled one line earlier, so strings like `basis` and `round_mode` compare exactly as before.
- **The optional matrix was kept.** Interfaces item 6 was marked optional, but float `0.0`, `None` and `""` are each named in this plan's must_haves truths, and the driver-path test alone cannot evidence three of them.
- **Task 3 produced no commit.** It is a read-only regression task; the same call 09-07 made (an empty commit adds no audit value, the SUMMARY carries the evidence).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- The full `tests/test_culvert_output.py` run emits a Windows COM fatal-exception dump from `test_host_probe_oddheader_a3_print_area` (the `requires_excel` Excel host probe) interleaved with the pytest summary. It reproduces with that one test run alone, the test passes, and the trace is entirely inside the Excel `DispatchEx`/`Quit` teardown at `tests/test_culvert_output.py:433` — pre-existing host noise, unrelated to this plan and out of scope.
- The full suite's 10 warnings all originate in `tests/test_tabular.py` (a `ZipFile.__del__` on an already-closed file), also pre-existing.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 12's remaining gap is closed. `DOC-07` is the last requirement this plan declares and its shared-ID gate now reports 1/1 ready (every other declarer — 12-01, 12-05, 12-06, 12-07, 12-08, 12-09 — had already finished).
- 12-VERIFICATION.md still carries `status: gaps_found` from 2026-09-18T16:22:04Z. Its single failed truth (SC5 / DOC-07) is what this plan fixes, so the phase needs a re-verification pass — the report itself was not rewritten here.
- Still open from the same review, deliberately not addressed by this plan: WR-01 (each PDF written immediately), WR-02 (`content_check` reads `oddHeader` only), WR-03 (`op_pending` ignores reference/release), WR-04 (unclean BVTC raises `InvalidOperation`), WR-05 (duplicated pending reasons), and IN-02..IN-05.
- `CARRY-04` (the KM122 culvert reference set is not engineer-approved) still blocks OFFICIAL on real data; nothing here changes that.

---
*Phase: 12-reconciliation-and-controlled-outputs*
*Completed: 2026-09-19*

## Self-Check: PASSED

- FOUND: `src/kcs_core/culvert_output.py` (modified)
- FOUND: `tests/test_culvert_output.py` (modified)
- FOUND: `.planning/phases/12-reconciliation-and-controlled-outputs/12-10-SUMMARY.md`
- FOUND: commit `688e7a8` (Task 1 RED test)
- FOUND: commit `28cc872` (Task 2 helper fix)
- FOUND: `def test_doc07_driver_path_json_number_zero` present in `tests/test_culvert_output.py`
- `_purchase_ok` occurrences in `src/kcs_core/culvert_output.py`: 0 (the fixture helper was never a production symbol)
