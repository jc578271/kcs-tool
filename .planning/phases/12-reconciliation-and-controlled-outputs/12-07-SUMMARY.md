---
phase: 12-reconciliation-and-controlled-outputs
plan: 07
subsystem: culvert-output
tags: [doc-07, d-14, d-15, d-16, draft-gate, release-gate, token-valid]

# Dependency graph
requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "12-06: official_blockers, promote_set, op_culvert_output_build/release and the tests/test_culvert_output.py helpers"
provides:
  - "culvert_output.draft_blockers — the workbook DRAFT predicate: unresolved rows / unclosed-or-stale reference / unsettled purchase, never the audit accepted list"
  - "official_blockers(..., require_token=True) — the release pre-check passes False, promote_set and the audit pack keep the default"
  - "the release op writes summary_hash(release_payload) on its own culvert_release row, so OFFICIAL is reachable with no planted ledger row"
  - "profile.token_valid dict path fails closed on a missing hash field (no KeyError)"
affects: [13, audit-pack, cli-output-release, mcp-output-release]

actuals:
  tokens: 4287
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "One predicate per question: the workbook DRAFT flag reads unresolved quantities/reference/purchase; the audit accepted list stays in the audit builder"
    - "A gate's pre-check must not demand the token it is about to write; the post-write guard (promote_set) keeps the full requirement"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert_output.py
    - src/kcs_core/ops.py
    - src/kcs_core/profile.py
    - tests/test_culvert_output.py

key-decisions:
  - "draft_blockers owns the workbook DRAFT flag; _culvert_blockers stays the audit accepted condition only (D-16)"
  - "require_token defaults to True and is relaxed in exactly one call site — the release pre-check (D-15)"
  - "the op sets summary_hash(release_payload) itself instead of changing official_provenance to emit it (D-15)"

patterns-established:
  - "Driver-path test: build through the op, host-fake the PDFs with the envelope's own draft flag, release with an empty culvert_release ledger"

requirements-completed: [DOC-07]

coverage:
  - id: D1
    description: "An engineer with settled quantities, a closed current reference and a settled purchase.json builds a non-DRAFT set and releases it OFFICIAL through the shared op with no planted culvert_release row"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py::test_doc07_driver_path_release"
        status: pass
    human_judgment: false
  - id: D2
    description: "A dict token with no stored hash field fails closed (False, no exception) while a matching hash still licenses"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py::test_doc07_token_valid_missing_hash"
        status: pass
    human_judgment: false
  - id: D3
    description: "The two-step contract holds: the release op writes a current culvert_release decision over the staged hashes, and rewriting a staged member stale-dates it and pauses the next release"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py::test_doc07_release_two_step_token"
        status: pass
    human_judgment: false
  - id: D4
    description: "Unresolved rows still produce DRAFT, a closed reference still does not license files, and neither driver gained a skip/force/bypass option"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py::test_doc07_official_gate"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py::test_doc07_no_bypass"
        status: pass
    human_judgment: false

duration: 10 min
completed: 2026-09-17
status: complete
---

# Phase 12 Plan 07: Reachable OFFICIAL on the Shared Culvert Output Op Summary

**Draft is now unresolved quantities/reference/purchase — not "no release yet" — so the shared op builds a non-DRAFT set and writes its own hashed culvert_release decision, making OFFICIAL reachable from CLI and MCP with nothing planted.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-09-17T14:52:53Z
- **Completed:** 2026-09-17T15:03:10Z
- **Tasks:** 3 completed
- **Files modified:** 4

## Accomplishments
- Closed the 12-VERIFICATION DOC-07 gap: `op_culvert_output_build` no longer uses the audit pack's accepted-condition list as the workbook DRAFT predicate, so a settled run builds `quantity.xlsx` / `purchase.xlsx` instead of a DRAFT set that could never be released.
- `op_culvert_output_release` pre-checks with `official_blockers(..., require_token=False)`, then writes `summary_hash(release_payload(export_id, manifest))` beside the provenance, then hands off to `promote_set`, which still demands a current `culvert_release` token — one relax point, no bypass.
- `profile.token_valid` reads the dict hash field with `.get`, so a hashless approved row matches nothing instead of raising `KeyError`.
- The driver path is now proven end-to-end by a test that plants nothing: build → synthetic PDFs recorded on the same export id → release → `status ok` and a `token_valid` ledger row over the staged hashes.

## Task Commits

Each task was committed atomically:

1. **Task 1: End-to-end driver-path OFFICIAL — failing tests** - `22e49cd` (test — RED)
2. **Task 2: Fix draft predicate, release pre-check, hashed token, fail-closed token_valid** - `2f89e3e` (feat — GREEN)
3. **Task 3: Invert two-step first half; keep stale-after-rewrite** - `dd55d32` (test)

**Plan metadata:** (this commit) — docs: complete 12-07 plan

_Note: TDD commit order is RED (`22e49cd`) before GREEN (`2f89e3e`); `dd55d32` is the task-3 test-assertion inversion the plan sequences after the fix._

## Files Created/Modified
- `src/kcs_core/culvert_output.py` - adds `draft_blockers`, adds `require_token: bool = True` to `official_blockers` gating only the missing-step-2 reason
- `src/kcs_core/ops.py` - build op takes its draft flag from `draft_blockers`; release op pre-checks with `require_token=False` and writes the hashed `culvert_release` row (the now-unused `_culvert_blockers` import was dropped)
- `src/kcs_core/profile.py` - `token_valid` dict path uses `token.get("summary_hash")`
- `tests/test_culvert_output.py` - `_driver_run` fixture plus `test_doc07_driver_path_release` and `test_doc07_token_valid_missing_hash`; `test_doc07_release_two_step_token` first half inverted to the op-written decision

## Decisions Made
- **`draft_blockers` is a separate function, not a filter over `_culvert_blockers`.** The audit builder keeps its accepted-condition list unchanged, so the pack and the workbook flag answer different questions on purpose (D-16).
- **`require_token` defaults to True.** Exactly one call site relaxes it, so `promote_set` and `audit._culvert_blockers` cannot drift into accepting a token-less set.
- **The op sets the hash field rather than teaching `official_provenance` to emit it**, matching `culvert_reconcile.close_reference` and keeping the shared provenance block identical for every gate.
- **The build op's duplicate missing-purchase reason was deleted**, not kept alongside `draft_blockers` — one predicate, one wording.

## Deviations from Plan

None - plan executed exactly as written.

Note: dropping the `_culvert_blockers` import from `ops.py` was implied by the plan's "Do not pass the audit accepted-conditions helper as the draft flag" and required by ruff once the last use went away; `src/kcs_core/audit.py` itself is untouched.

## Issues Encountered
- After Task 2 the full suite had exactly one failure, `test_doc07_release_two_step_token`, whose first half asserted pause-without-a-planted-token. This was predicted by the plan and resolved by Task 3 — no production change was made to accommodate it.

## TDD Gate Compliance
- RED: `22e49cd` — both new tests fail on HEAD (`test_doc07_driver_path_release` at `assert built["status"] == "ok"` with the blocker "culvert: no culvert_release decision covers a whole staged set"; `test_doc07_token_valid_missing_hash` at `KeyError: 'summary_hash'`).
- GREEN: `2f89e3e` — both new tests pass; `test_doc07_official_gate`, `test_doc07_promote_whole_set`, `test_doc07_promote_by_export_id`, `test_doc07_no_bypass` stay green.
- No violation: a `test(12-07)` commit precedes the `feat(12-07)` commit.

## User Setup Required
None - no external service configuration required.

## Threat Flags
None - the plan's threat register (T-12-07-01..06) covers every surface this plan touched; no new endpoint, auth path, or trust boundary was introduced.

## Verification Results
- `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -q` → 23 passed (exit 0)
- `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` → 518 passed, 10 warnings (exit 0)
- `git diff --stat 0527b64..HEAD -- tests/golden/` → empty
- `git diff --stat 0527b64..HEAD -- src/kcs_core/audit.py src/kcs_cli/ src/kcs_mcp/` → empty
- `uv run ruff check` on the four touched files → all checks passed
- Diff scope matches the plan's `files_modified` exactly: culvert_output.py, ops.py, profile.py, tests/test_culvert_output.py

## Next Phase Readiness
- DOC-07 is closed: the whole-set OFFICIAL path is reachable through the ops the CLI and MCP already call, and the audit pack's accepted conditions are unchanged.
- Known open items from 12-VERIFICATION remain out of this plan's scope by design: WR-02 (PDF export is not all-or-nothing), WR-03 (`purchase_base` pending message inverted), WR-04 (unclean BVTC values crash `propose_rows`), WR-05 (`content_check` treats DRAFT as oddHeader-only), WR-06 (`op_pending` reports ok while D-15 steps still block OFFICIAL). No blockers for a follow-up phase.

---
*Phase: 12-reconciliation-and-controlled-outputs*
*Completed: 2026-09-17*

## Self-Check: PASSED

- `12-07-SUMMARY.md` exists on disk
- Commits `22e49cd`, `2f89e3e`, `dd55d32` all exist in history
- `src/kcs_core/culvert_output.py` exists and defines `draft_blockers`
