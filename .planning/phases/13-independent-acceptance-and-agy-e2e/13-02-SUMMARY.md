---
phase: 13-independent-acceptance-and-agy-e2e
plan: 02
subsystem: testing
tags: [eval, acceptance, gold-sheet, catalog-lock, designate, mcp, cli, openpyxl, decimal, tdd, wave-2]

# Dependency graph
requires:
  - phase: 13-independent-acceptance-and-agy-e2e
    provides: "13-01: EvalError, MATCHING_RULES_VERSION, catalog_path, prepare_catalog, catalog_label, requirement_rows, _refuse_eval_xlsx, _catalog_body/_catalog_state/_stamp, op_eval_catalog, the D-10 report head, tests/test_eval.py Wave-0 names, tests/test_kcs_mcp.py normalize_payload"
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "ops.envelope/resolve_run/_error_envelope/_official_reviewer_error, pdfimg.require_run_artifact, profile.summary_hash, run.sha256_file/verify_sources, dossier._write_json_atomic"
provides:
  - "src/kcs_core/eval.py: GROUPS, GOLD_HEADERS, gold_path, gold_sheet_rel, gold_sheet_path, load_catalog, designate_sources, write_gold_sheet, ingest_gold_sheet, record_recheck, lock_catalog, _verify_catalog_sources, _lock_blockers"
  - "run/eval/gold.xlsx (new file only) and run/eval/gold.json {fields:[field_id, source, page, region, value, unit, component, notes, locator]}"
  - "catalog.json locked state whose version is content-derived over sources+sha256, regions/fields, matching/extractor/config versions, reviewer, gold_sheet and gold content"
  - "ops.op_eval_designate / op_eval_gold_sheet / op_eval_lock; CLI kcs eval --designate (--source/--group), --gold-sheet (--output), --lock (--reviewer); MCP eval_designate / eval_gold_sheet / eval_lock"
  - "tests/test_eval.py: the D-02/D-03 sheet contract and the D-04 recheck-then-lock contract green; tests/test_kcs_mcp.py: the three-driver designate/gold/lock parity bodies"
affects: [13-03, 13-04, 13-05, 13-06, 13-07]

actuals:
  tokens: 10823
  tasks: 3
  commits: 6
plan_head_before: fdb937fb7c8411059af3fae0072fbce7622a1168

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Identity body vs payload: _catalog_body() is the ONLY hashed identity, and _stamp() merges it over the stored payload so audit-only keys (the D-04 recheck timestamp) survive a rewrite without entering the version"
    - "Two-tier refusal: a domain function raises EvalError (culvert_reconcile.close_reference shape) and the op translates it into a PAUSED envelope carrying the same named blockers, so nothing half-locks and no adapter re-words the reason"
    - "Engineer-facing artefact ladder (_refuse_eval_xlsx): new file only, no .xlsm, must resolve under the run dir — the sheet is never overwritten while the machine reading (gold.json) is refreshed"
    - "TDD per task: test(13-02) RED commit first, then the feat(13-02) GREEN commit, 6 commits for 3 tasks"

key-files:
  created: []
  modified:
    - src/kcs_core/eval.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_eval.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "The lock identity gains the gold content and reduces the recheck to WHO rechecked: the timestamp is recorded in catalog.json for the audit trail but is not hashed, so two catalogues with the same sources, answers and reviewer are the same version on all three drivers (D-01)"
  - "designate_sources seeds one page-level region/field per designated source, so the answer rows come from catalog.regions[].fields[] (the must-have) and the lock has scored fields it can require an answer for; the page is left blank because the tool has not opened the document and will not claim a page it never looked at"
  - "A refused lock rewrites the catalogue as preparing with its named blockers and raises; a source that moved raises BEFORE any write, so a locked-out hold-out never gets a catalogue rewrite that could look like progress and the stored sha256 is never re-baselined (D-01, T-13-04)"
  - "op_eval_lock runs _official_reviewer_error first, then ingests the filled sheet, then records the D-04 recheck with the SAME reviewer string, then locks — so `kcs eval --lock --reviewer NAME` is the whole 13-06 resume with no --ingest or --recheck flag (D-04, T-13-03)"
  - "op_eval_lock is `ok` only when the catalogue reads locked; a missing sheet, a missing recheck or an empty required cell is PAUSED with the named blocker, so `ok` is never a claim of acceptance (D-10)"
  - "write_gold_sheet only ever writes EMPTY answer cells and reads the catalogue's identity columns alone, so a proposal raw planted on the field cannot reach the workbook (D-02, T-13-02)"
  - "deliberate simplification: the gold sheet does NOT page-count the source with pymupdf (the plan offered it as optional). The writer must not open a document it was not asked to open, the in-test fixtures are synthetic PDF bytes, and `page` is an engineer-filled reference column; add page seeding when a real hold-out PDF is designated under 13-06"

patterns-established:
  - "D-01 designate→gold→recheck→lock chain where every step is separately refusable and every refusal names what is missing"
  - "The gold answer cells are empty by construction and the extractor string is asserted ABSENT from the saved workbook bytes — independence is tested, not asserted in prose"

requirements-completed: [EVAL-01]

coverage:
  - id: D1
    description: "designate_sources records the engineer's hold-out paths hashed (never copied), seeds the answer rows, and refuses a KM122 path as hold-out; the catalogue is preparing until lock"
    requirement: EVAL-01
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_gold_sheet_empty_answers"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_catalog_lock_hash_covers_identity"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_eval_lock"
        status: pass
    human_judgment: false
  - id: D2
    description: "write_gold_sheet writes a NEW workbook with the eight engineer-facing columns and EMPTY answer cells, no extractor value in the bytes, and refuses an existing path or a .xlsm; ingest_gold_sheet reads it back with an empty cell staying unanswered"
    requirement: EVAL-01
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_gold_sheet_empty_answers"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_gold_sheet_refuses_existing_and_xlsm"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_eval_gold_sheet"
        status: pass
    human_judgment: false
  - id: D3
    description: "lock_catalog requires the D-04 recheck, the ingested filled sheet and an answer in every scored field, and a hold-out whose bytes moved fails closed as source_hash_mismatch without re-baselining the stored sha256"
    requirement: EVAL-01
    verification:
      - kind: unit
        ref: "tests/test_eval.py#test_catalog_lock_requires_recheck_and_filled_gold"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_catalog_lock_hash_covers_identity"
        status: pass
      - kind: unit
        ref: "tests/test_eval.py#test_catalog_source_moved_locks"
        status: pass
    human_judgment: false
  - id: D4
    description: "CLI --designate/--gold-sheet/--lock and MCP eval_designate/eval_gold_sheet/eval_lock reach the same ops; --lock ingests and records the D-04 recheck and the reviewer gate refuses a missing or generic identity"
    requirement: EVAL-01
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_eval_gold_sheet"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_parity_eval_lock"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_eval_lock_without_reviewer_is_error"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D5
    description: "EVAL-01 flagged probe: the 2+2 collection milestone stays a recommendation, and designate_sources records whatever the engineer names — including none, which is the honest accuracy_not_demonstrated"
    verification: []
    human_judgment: true
    rationale: "This is a promise made to a human at the 13-06 D-01 checkpoint, not a tool behaviour: only the engineer can confirm that the paths they named are independent of the KM122 development set and that nobody treated 2+2 as a delivery gate. The tool side (no minimum count is enforced, and an empty designation stays accuracy_not_demonstrated) is carried by the D1 tests."

duration: 11min
completed: 2026-09-19
status: complete
---

# Phase 13 Plan 02: Independent Acceptance and AGY E2E Summary

**A scoring catalogue the extractor cannot pre-answer: designate hashes the engineer's hold-out (KM122 refused as hold-out), a blank gold workbook the engineer fills from the source, a separate D-04 recheck, then a content-derived lock that fails closed when a source moves**

## Performance

- **Duration:** 11 min
- **Started:** 2026-09-19T16:25:57Z
- **Completed:** 2026-09-19T16:37:00Z
- **Tasks:** 3 (each run as a RED → GREEN TDD cycle)
- **Files modified:** 6 (895 insertions, 14 deletions)

## Accomplishments

- `designate_sources` hashes each hold-out path with `run.sha256_file` (never copying it), records `path`/`sha256`/`file_type`/`group`/`role` on `catalog.sources`, and seeds one page-level region/field per source so the answer sheet's rows come from `catalog.regions[].fields[]`. A KM122 path is refused unless it is explicitly `role="development"` — the development set can never be silently relabelled into an independent sample (D-01, T-13-02).
- `write_gold_sheet` writes a NEW `run/eval/gold.xlsx` titled `Phiếu đáp án` with exactly `field_id, source, page, region, value, unit, component, notes`; the four answer cells are written EMPTY, and the test plants an extractor raw on the catalogue field and asserts its bytes are absent from the saved workbook — independence is tested, not promised (D-02, D-03, T-13-02).
- `ingest_gold_sheet` reads the filled sheet read-only into `run/eval/gold.json` (`field_id, source, page, region, value, unit, component, notes, locator`); an empty cell stays unanswered rather than becoming a zero, a float cell is rendered as its shortest string so no IEEE float enters a golden comparison, and the engineer's workbook is never written (D-02, D-05, D-16).
- `record_recheck` records the separate named recheck with its time and locks nothing; `lock_catalog` requires that recheck, the ingested sheet and an answer in every scored field, re-reads every hold-out hash first, and on refusal rewrites `preparing` with its named blockers and raises — nothing half-locks (D-01, D-04).
- A hold-out whose bytes moved raises `source_hash_mismatch` BEFORE anything is written and the stored sha256 is never re-baselined, mirroring `run.verify_sources` (D-01, T-13-04).
- The locked version is content-derived over sources+sha256, regions/fields, matching/extractor/config versions, reviewer, `gold_sheet` and the gold content, so changing any of them drops the stored lock back to `preparing` — and the same content locked on two drivers produces the SAME version (D-01).
- `op_eval_designate` (always paused), `op_eval_gold_sheet` (ok = the blank sheet exists) and `op_eval_lock` (reviewer gate → ingest → recheck → lock, ok = locked) carry all of it to `kcs eval --designate/--gold-sheet/--lock` and MCP `eval_designate/eval_gold_sheet/eval_lock`, with no `--ingest`, `--recheck`, skip or force flag (D-04, T-13-03).

## Task Commits

Each task ran as a RED → GREEN TDD cycle:

1. **Task 1: Blank gold workbook from catalog fields** — `3d0e84b` (test, RED) → `a7c9872` (feat, GREEN)
2. **Task 2: Recheck then lock, and source-moved fail-closed** — `4ea4ffa` (test, RED) → `7533310` (feat, GREEN)
3. **Task 3: CLI/MCP designate, gold-sheet, lock** — `fd6e264` (test, RED) → `a93ee03` (feat, GREEN)

**Plan metadata:** recorded with this SUMMARY (docs commit)

_Note: no REFACTOR commit was needed — no cleanup pass was justified after GREEN._

## Files Created/Modified

- `src/kcs_core/eval.py` — `designate_sources`, `write_gold_sheet`, `ingest_gold_sheet`, `record_recheck`, `lock_catalog`, `_verify_catalog_sources`, `_lock_blockers`, `_gold_rows`, `_seed_region`, `_text`, `_locator`, `gold_path`, `gold_sheet_path`, `gold_sheet_rel`, `load_catalog`; `_catalog_body` gains the gold content and the recheck identity; `_stamp` now merges an identity body over the stored payload
- `src/kcs_core/ops.py` — `op_eval_designate`, `op_eval_gold_sheet`, `op_eval_lock` immediately before `op_eval_report`
- `src/kcs_cli/main.py` — three new mutually exclusive actions plus `--source`, `--group`, `--output`, `--reviewer`; `_cmd_eval` dispatches all five eval actions
- `src/kcs_mcp/server.py` — `eval_designate`, `eval_gold_sheet`, `eval_lock` immediately before `host_probe`
- `tests/test_eval.py` — `test_gold_sheet_empty_answers`, `test_gold_sheet_refuses_existing_and_xlsm`, `test_catalog_lock_requires_recheck_and_filled_gold`, plus the `_designated_run` helper
- `tests/test_kcs_mcp.py` — `test_parity_eval_gold_sheet`, `test_parity_eval_lock`, `test_eval_lock_without_reviewer_is_error`, the `_eval_designated_run` helper, and the three new `INTEGRATE_TOOLS` names

## Decisions Made

- **The hashed identity is one function and the payload is a superset of it.** `_catalog_body()` is the only thing that is hashed and it now includes the locked gold content; `_stamp()` merges that body over the stored payload so the D-04 recheck's timestamp is recorded in `catalog.json` yet never enters the version. Result: `prepare_catalog` still recognises a real lock, and two runs locked with identical content and reviewer get the identical `locked-<hash>` on CLI and MCP (D-01).
- **Regions/fields are the row source, so designate seeds them.** The must-have says the gold rows come from `catalog.regions[].fields[]` the engineer can check, not from the extractor's proposal list; seeding one page-level field per designated source is what gives the lock a scored field it can require an answer for. `page` stays blank because the tool has never opened the document.
- **A refused lock is `paused`, never `error`.** The domain raises `EvalError` (the `culvert_reconcile.close_reference` shape) and the op translates it into a paused envelope carrying the same named blockers — so a CLI/MCP caller sees exactly what is missing, and `ok` remains reachable only when the catalogue actually reads `locked`.
- **A moved source raises before any write.** `_verify_catalog_sources` runs first in `lock_catalog`, so a locked-out hold-out never even gets a "preparing with blockers" rewrite that could be mistaken for progress; the stored sha256 is untouched.
- **The gold sheet is versioned, the machine reading is not.** `write_gold_sheet` goes through `_refuse_eval_xlsx` (new file only, no `.xlsm`, under the run dir — D-16, T-13-07), while `gold.json` is refreshed on every ingest because it is a machine reading of the engineer's sheet, not an approval.
- **No `driver` argument on `op_eval_lock`.** `human_evidence` is not wired yet (13-05) and `official_provenance` is not called here, so a `driver` parameter would be inert; 13-05 adds it when it has something to forward.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] The RED parity helper pre-wrote the sheet it asked a driver to write**
- **Found during:** Task 3 (making `test_parity_eval_gold_sheet` pass)
- **Issue:** `_eval_designated_run` wrote the blank sheet via the op so the lock test could fill it. The gold-sheet parity test then asked op/CLI/MCP to write that same path and every driver hit the D-16 refusal (`status: error`, exit 1) — the test was asserting a capability against a sheet that already existed.
- **Fix:** the helper now writes the sheet only when `answers` is given (the lock case); the gold-sheet parity test leaves the write to the driver under test.
- **Files modified:** tests/test_kcs_mcp.py
- **Verification:** `tests/test_kcs_mcp.py::test_parity_eval_gold_sheet` passes (op and MCP envelopes equal after `normalize_payload`, all three sheets on disk).
- **Committed in:** `a93ee03` (Task 3 GREEN commit)

**2. [Rule 2 - Missing Critical] The artifact assertion assumed one path separator**
- **Found during:** Task 3 (same test)
- **Issue:** `normalize_payload` strips a single leading separator, so on Windows the normalized artifact is `eval\gold.xlsx`. Asserting the literal `"eval/gold.xlsx"` would have encoded the test machine's separator and failed on any other platform.
- **Fix:** the artifact is asserted as `str(Path("eval") / "gold.xlsx")`, and the platform-stable claim (`data.gold_sheet == "eval/gold.xlsx"`, the forward-slash form `gold_sheet_rel` records and the lock reads back) carries the literal.
- **Files modified:** tests/test_kcs_mcp.py
- **Verification:** the four-test Task-3 command passes.
- **Committed in:** `a93ee03` (Task 3 GREEN commit)

---

**Total deviations:** 2 auto-fixed (2 test-correctness gaps found while making the RED tests pass; no production-code bug, no scope creep, no new dependency)
**Impact on plan:** Both fixes make the parity claim true rather than merely green. No architectural change was needed.

## Issues Encountered

- **The gold-sheet write is not idempotent by design (D-16), which shapes every parity test that touches it.** The catalog op is idempotent and 13-01 could compare the same envelope twice; a one-shot writer cannot. The lock parity test therefore drives three separate designated runs (one per driver) and compares after `normalize_payload`, with the content-derived version as the strongest equality claim: all three lock to the same `locked-<hash>`.
- **The recheck timestamp would have broken that equality** had it been hashed into the identity body. Reducing the hashed recheck to WHO rechecked (Decision 1) kept the audit trail in `catalog.json` and made "the same set is the same version" true across drivers.
- **`test_catalog_lock_requires_recheck_and_filled_gold` runs the lock three times** (no recheck → empty cells → locked) so the D-04 refusal order and the round-trip through `prepare_catalog` are both pinned; it is named under `catalog_lock` so the plan's own `-k` selection catches it.
- **The 10 remaining `tests/test_eval.py` failures are the planned Wave-0 contracts of 13-03 and 13-04** (`score`, `THRESHOLDS`, `unresolved_critical`, `extract_host_log`, `evidence_links`, `parity_table`). They fail on the not-yet-written API, not on fixtures or syntax; nothing was appended to `WINDOWS.md`.
- **Pre-existing `E741` at `tests/test_kcs_mcp.py:1126`** (line 1123 before this plan's three `INTEGRATE_TOOLS` lines) left alone — out of scope, unchanged by this plan.

## User Setup Required

None - no external service configuration required by this plan. No new package, `templates/` never read as answers, `runs/` stays out of git.

## Next Phase Readiness

- **Wave 2 chain is live for the rest of Phase 13.** 13-06's D-01/D-02/D-03/D-04 checkpoint can now drive: `kcs eval --designate --source P --group vector|scan` (or MCP `eval_designate`), `kcs eval --gold-sheet --output ...`, then `kcs eval --lock --reviewer NAME` — which ingests the filled sheet, records the recheck from that same reviewer and locks, so `run/eval/gold.json` exists for 13-03's scorer.
- **Seams the next plans must honour:** `run/eval/gold.json` is `{fields:[{field_id, source, page, region, value, unit, component, notes, locator}]}` with `""` for an unanswered cell (13-03 scores it); `catalog.json` locked bodies carry `gold` (the ingested fields) and the version form stayed `{status}-{summary_hash(_catalog_body(stored))[:12]}`; `_catalog_body` is the only hashed identity — put anything new that must bind the lock in there, and anything that is an event (a timestamp) beside it.
- **13-05 owns the human-evidence seam:** `op_eval_lock` deliberately takes no `driver` and forwards no `human_evidence`, so `official_provenance`'s default stays honest until the MCP elicitation round-trip is wired.
- **Full suite:** 536 passed, 10 failed (the intentional Wave-0 RED set for 13-03/13-04) — 528 passed, 12 failed at the end of 13-01, i.e. 6 new tests green and the 2 lock contracts flipped green, 0 regressions. `ruff check` clean on every file this plan touched (only the pre-existing `E741` above). `git diff -- tests/golden/` empty.
- **Plan-level verification:** `catalog_lock` + `catalog_source_moved` pass, `catalog_unlocked` still passes, the three parity bodies pass, and `test_typed_tools_not_dispatcher` pins the exact typed tool set including `eval_designate`, `eval_gold_sheet`, `eval_lock`.

## TDD Gate Compliance

| Task | RED | GREEN | REFACTOR | Status |
|------|-----|-------|----------|--------|
| 1 | `3d0e84b` (2 failing: `designate_sources`/`write_gold_sheet` absent) | `a7c9872` | — | Pass |
| 2 | `4ea4ffa` (3 failing: `lock_catalog` absent) | `7533310` | — | Pass |
| 3 | `fd6e264` (3 failing: `op_eval_designate`/`op_eval_gold_sheet`/`op_eval_lock` absent) | `a93ee03` | — | Pass |

Each RED commit precedes its GREEN commit, the failing test in every RED run was the target test named by the plan, and no `refactor(...)` commit was made because no cleanup pass was justified.

## Self-Check: PASSED

- FOUND: src/kcs_core/eval.py
- FOUND: src/kcs_core/ops.py
- FOUND: src/kcs_cli/main.py
- FOUND: src/kcs_mcp/server.py
- FOUND: tests/test_eval.py
- FOUND: tests/test_kcs_mcp.py
- FOUND: 3d0e84b (Task 1 RED)
- FOUND: a7c9872 (Task 1 GREEN)
- FOUND: 4ea4ffa (Task 2 RED)
- FOUND: 7533310 (Task 2 GREEN)
- FOUND: fd6e264 (Task 3 RED)
- FOUND: a93ee03 (Task 3 GREEN)
- Commits measured, not narrated: `git rev-list --count fdb937f..HEAD` = 6 (3 RED + 3 GREEN)

---
*Phase: 13-independent-acceptance-and-agy-e2e*
*Completed: 2026-09-19*
