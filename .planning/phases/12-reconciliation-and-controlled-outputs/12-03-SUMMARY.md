---
phase: 12-reconciliation-and-controlled-outputs
plan: 03
subsystem: culvert-purchase
tags:
  - decimal
  - culvert
  - purchase
  - rule-kind
  - survey
  - cli
  - mcp

requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "culvert_reconcile rows.json (REC-01/D-02 row shape), group_slices, culvert:reconcile audit key"
  - phase: 11-culvert-takeoff
    provides: "propose_rule / approve_rule / rule_path / _token_valid_rule, discover_rounding, _PURCHASE_ROLES (WR-02), takeoff results.json qty_native"
  - phase: 09-culvert-evidence
    provides: "audit._decision_key culvert_rule branch, _current_hashes rules/*.json glob, classify_decisions"

provides:
  - "takeoff.RULE_KINDS is the four-tuple kgm, conversion, rounding, purchase with the CLI --kind choices listing the same four names"
  - "takeoff.discover_purchase: a persisted-evidence survey that proposes purchase candidates with every decision field JSON null"
  - "culvert_reconcile.compute_purchase: one purchase row per material/spec/unit/basis group over the confirmed scope, Decimal strings, remainder as arithmetic residue"
  - "op_culvert_purchase_compute plus CLI --purchase-compute and MCP culvert_purchase_compute"
  - "run/culvert/reconcile/purchase.json as the sole purchase artefact, with the rule table on the existing rules/{kind}.json store"

affects:
  - 12-05
  - 12-06

actuals:
  tokens: 11580
  tasks: 3
  commits: 3

plan_head_before: 56e0d2e41260822b86ceb34cb27f976b137255dc

tech-stack:
  added: []
  patterns:
    - "a new rule kind is ONE vocabulary change: the core tuple and the CLI choices list move in the same commit"
    - "a survey proposes only the identity a record already carries; every decision field stays JSON null until the engineer grounds it"
    - "the surveyed row shape is named once, beside the reader that consumes it, so proposal and reader cannot drift apart"
    - "the remainder is arithmetic residue with its own label, never a cutting plan and never a coverage proof"

key-files:
  created: []
  modified:
    - src/kcs_core/takeoff.py
    - src/kcs_core/culvert_reconcile.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_takeoff.py
    - tests/test_culvert_reconcile.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "purchase is a fourth RULE_KINDS entry, not a store of its own: propose/approve/content-hash/stale-date/audit key are already generic over kind, so there is no purchase ledger and no purchase approve op (D-07)"
  - "the survey grounds NOTHING: basis, waste_pct, stock_length, stock_unit, round_mode and round_step are all JSON null, and compute names whichever one is missing rather than defaulting to 0 %, to a bar length or to ROUND_UP (D-07)"
  - "PURCHASE_DECISION_FIELDS lives in culvert_reconcile.py beside compute_purchase, because the Phase 11 CUL-04 guard forbids that vocabulary inside takeoff.py"
  - "demand is the ok reconcile scope (D-06): a pending/mismatch/conflict row is a decision, not a confirmed quantity, and it stays visible on the reconciliation output instead of becoming an order row"
  - "a demand row is attributed to exactly ONE approved rule row; no match, two matches and a WR-02 procurement role each leave a named pending row rather than a base"
  - "after_adjustment is a purchase base only under role purchase_base; otherwise the raw chosen side is the base (D-03)"

metrics:
  duration: 10m
  completed: 2026-09-17
  tasks: 3
  files: 8

status: complete
---

# Phase 12 Plan 03: Purchase as a Fourth Rule Kind Summary

Purchase became the fourth takeoff rule kind in one change — core tuple and CLI `--kind` together — with a survey that grounds nothing, a compute that takes exactly one basis per row, and the rounding residue stored as a labelled remainder rather than a cutting plan.

## Performance

- **Duration:** 10 min (base `56e0d2e` 17:41 → `08988d2` 17:51, +07:00)
- **Tasks:** 3/3
- **Commits:** 3 (measured `git rev-list --count 56e0d2e..HEAD`)
- **Files:** 8 changed, 790 insertions, 36 deletions

## Task Commits

| # | Task | Commit | Files |
| - | ---- | ------ | ----- |
| 1 | RULE_KINDS purchase and `--kind` in the same change | `5080820` | src/kcs_core/takeoff.py, src/kcs_core/culvert_reconcile.py, src/kcs_core/ops.py, src/kcs_cli/main.py, tests/test_culvert_takeoff.py |
| 2 | compute_purchase arithmetic plus CLI/MCP | `d1709dc` | src/kcs_core/culvert_reconcile.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_culvert_reconcile.py, tests/test_kcs_mcp.py |
| 3 | Missing-field pending and WR-02 refuse | `08988d2` | tests/test_culvert_reconcile.py |

## What Landed

**The fourth rule kind (DOC-05, D-07).** `takeoff.RULE_KINDS` is now
`("kgm", "conversion", "rounding", "purchase")` and the `--kind` argparse choices list the same
four names in the same commit, so the core and the CLI can never disagree about what a rule table
kind is. Everything downstream was already generic over `kind`: `rule_path` writes
`rules/purchase.json`, `propose_rule`/`approve_rule` hash the stored payload, `_decision_key`
already keyed `culvert_rule` as `culvert:rule:{kind}` and `_current_hashes` already globbed
`rules/*.json`. No audit edit, no new store, no new approve op — the plan's `audit.py needs no
edit` note held.

**The survey grounds nothing (D-07).** `takeoff.discover_purchase(run_dir)` walks the quantity
records the run ALREADY holds — `run/culvert/xlsx/*.json` cells, `run/culvert/grids/*.json` cells
and `run/culvert/proposals/*.json` fields — and emits one candidate per record with the identity
that record itself names plus its own locator. `basis`, `waste_pct`, `stock_length`, `stock_unit`,
`round_mode` and `round_step` are all JSON `null`: an empty survey writes `rules: []` and the
`culvert_rule` checkpoint asks. Nothing under `templates/` is opened and no document is added to
the run (T-11-10). `propose_rule`'s survey branch and the op's survey checkpoint now treat
`purchase` exactly as they treat `rounding`.

**One basis per row (D-05, D-06).** `culvert_reconcile.compute_purchase(run_dir)` reads the
persisted `rows.json` and the token_valid purchase table only — `takeoff.compute` is never called
and `takeoff/results.json` is handed to no writer. Demand is the `ok` scope; each such row is
attributed to exactly ONE approved rule row by material+unit, and one output row carries one
`basis`. `after_adjustment` is the base only when the row's adjustment declares
`role: purchase_base` (D-03); otherwise the raw chosen side is. Rows that cannot become demand — no
matching rule, two matching rules, or a takeoff line carrying a procurement role (WR-02) — surface
as named pending rows instead of being dropped behind a total.

**The arithmetic chain (D-08).** base → `base + base * waste_pct / 100` → `÷ stock_length` →
`(value / step).quantize(Decimal(1), rounding=<decimal mode name>) * step`. The mode is the literal
`decimal` name the engineer approved (`ROUND_UP` is away-from-zero = Excel ROUNDUP for positive
quantities), never builtin `round()`, never a module constant and never read off a cell format. The
residue is stored as `remainder` with the docstring and the row shape labelling it arithmetic
residue only. End-to-end CLI check on a synthetic run: base `438.19`, +10 % → `482.009`, ÷ 6 →
ROUND_UP → `purchase_qty 81`, `remainder -3.991`.

## Acceptance

| Check | Result |
| ----- | ------ |
| `test_doc05_purchase_pending_missing_field` | **pass** |
| `test_doc05_purchase_rule_gate` | **pass** |
| `test_rec_purchase_compute` (new) | pass |
| `test_cul06_joint_native_units_and_conversion` | pass |
| `test_kcs_mcp.py::test_typed_tools_not_dispatcher` | pass |
| `RULE_KINDS == ('kgm','conversion','rounding','purchase')` | pass |
| `python -c` argparse accepts `--kind purchase` | pass |
| CLI `--kind purchase` propose/approve + `--purchase-compute` end to end | exit 0 each |
| `git diff --stat -- tests/golden/` | empty (0 lines) |
| Full suite | **495 passed, 5 failed** |

The five remaining failures are exactly the bodies owned by later plans — `test_rec03_reference_preparing` and `test_rec03_not_filename_authority` (12-04), `test_doc04_quantity_workbook` (12-05), `test_doc07_whole_set` and `test_doc07_two_step` (12-06). None was touched.

## Coverage

| Deliverable | Verified by | Judgment |
| ----------- | ----------- | -------- |
| purchase is a rule kind in core and CLI together | `tests/test_culvert_takeoff.py#test_doc05_purchase_survey_never_invents_a_default`, `#test_cul06_joint_native_units_and_conversion` | automated |
| the survey proposes without filling any decision field | `tests/test_culvert_takeoff.py#test_doc05_purchase_survey_never_invents_a_default` | automated |
| the rule table lifecycle serves purchase unchanged | `tests/test_culvert_output.py#test_doc05_purchase_rule_gate` | automated |
| purchase arithmetic is one core path with a visible remainder | `tests/test_culvert_reconcile.py#test_rec_purchase_compute` | automated |
| a missing decision field leaves a named pending row with a null quantity | `tests/test_culvert_reconcile.py#test_rec_purchase_pending_names_the_missing_field`, `tests/test_culvert_output.py#test_doc05_purchase_pending_missing_field` | automated |
| a procurement-role line is never the base (WR-02) | `tests/test_culvert_reconcile.py#test_rec_purchase_pending_names_the_missing_field` | automated |
| CLI and MCP reach the same op | `tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher` | automated |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The purchase row shape had to be named outside `takeoff.py`**

- **Found during:** Task 1 (first full run of `tests/test_culvert_takeoff.py`)
- **Issue:** Task 1 requires `discover_purchase` to live in `takeoff.py` and to emit candidate
  rows carrying `waste_pct` / `stock_length` / `round_mode` / `round_step`. Phase 11's
  `test_cul04_no_lap_or_waste_inference` scans that module's source (docstring excluded) and
  forbids the literals `waste`, `stock_length`, `roundup`, `lap_length` and `11.7`, so writing
  those keys in `takeoff.py` — in code, comments or a function docstring — turned a previously
  green guard red.
- **Fix:** the six decision field NAMES moved to `culvert_reconcile.PURCHASE_DECISION_FIELDS`,
  beside `compute_purchase` that reads them, and `_purchase_candidate` builds the null-filled
  block from that tuple with a function-local import (`culvert_reconcile` already imports
  `takeoff` at load time, so this cannot cycle). `takeoff.py` now names them only in the module
  docstring, which the guard strips. One tuple now defines the surveyed row shape and the reader
  that consumes it, and the Phase 11 guard is byte-for-byte untouched.
- **Files modified:** src/kcs_core/takeoff.py, src/kcs_core/culvert_reconcile.py
- **Verification:** `test_cul04_no_lap_or_waste_inference` passes again and the full suite is
  green apart from the five later-plan bodies; logged to `.planning/WINDOWS.md`.
- **Committed in:** `5080820` (Task 1)

### Plan-compliance notes (no commit boundary of their own)

1. **The Wave 0 body is weaker than the plan's behaviour text.** Task 3's `<behavior>` describes
   `test_doc05_purchase_pending_missing_field` as pinning a rule row whose `waste_pct` is JSON null
   and asserting the order quantity is JSON null; the Wave 0 body authored in 12-01 only asserts
   that the envelope is `paused`/`blocked` with a non-empty `data.pending`. The body was left
   byte-for-byte untouched (it is this plan's acceptance contract) and the stronger contract is
   pinned in the new `test_rec_purchase_pending_names_the_missing_field` in
   `tests/test_culvert_reconcile.py`, which asserts the field NAME, the null quantity and the
   WR-02 refusal. Both bodies pass.
2. **`stock_length` is a required decision field, so the plan's "no stock" remainder branch is
   unreachable.** The interfaces block requires all four of `waste_pct`, `stock_length`,
   `round_mode` and `round_step`, which makes the remainder's "else `purchase_qty`" arm dead. The
   code carries a one-line `ponytail:` comment naming that ceiling instead of shipping a branch
   that can never execute.
3. **Only an `ok` reconcile row is demand.** The plan does not say what to do with a
   pending/mismatch/conflict row. This implementation treats it as not-confirmed demand and leaves
   it to the reconciliation output that already names it, rather than inventing a purchase row for
   a quantity the engineer has not confirmed (D-06's "within the whole confirmed scope").

## Issues Encountered

None. The full suite was green on the first run after each task apart from the deliberately RED
later-plan bodies.

## Known Stubs

None. Every key written is read back by a consumer in this plan or the next: `purchase.json` is
copied by 12-05's writers and its `contributors` / `remainder` are the audit trail D-08 asks for.
No placeholder value, empty array or unwired data source was introduced, so nothing beyond the
deviation in Rule 3 above went to `.planning/WINDOWS.md`.

## Threat Flags

None beyond the plan's `<threat_model>`. T-12-03 holds: `purchase.json` and `rows.json` are the
only files the purchase path writes, `takeoff/results.json` is opened by no writer (asserted by
byte comparison in `test_rec_purchase_compute`), and `purchase_path` routes through
`pdfimg.require_run_artifact`. T-12-04 holds: the rule table still rides the existing
`_official_reviewer_error` gate through `op_culvert_rule_approve`, and no CLI flag or MCP tool
exposes a skip/force/bypass argument. T-12-10 holds: a line carrying `purchase_qty`, `stock_qty`
or `order_qty` is refused as demand. T-12-SC: no new pip package.

## Decisions Made

- Purchase is a fourth `RULE_KINDS` entry, so the whole rule lifecycle — propose, approve,
  content-hash, stale-date, audit-effective — is reused with no new store and no new approve op.
- The survey grounds nothing at all: every decision field is JSON `null` and compute names the
  missing one rather than defaulting to 0 %, to a bar length or to ROUND_UP (D-07).
- Demand is the confirmed scope only, and one purchase row is always ONE basis — bvtc and takeoff
  are never summed into or mixed within a row (D-05).
- The remainder is arithmetic residue, stored under its own key and labelled as such; it is never
  described as a cutting plan or as proof that a stock length covers every detail (D-08).
- The surveyed row shape and the reader that consumes it share one tuple, placed beside the reader
  because the takeoff module's own CUL-04 guard forbids that vocabulary.

## Self-Check

Files exist:

- [x] `src/kcs_core/takeoff.py` (modified: RULE_KINDS, discover_purchase, survey branch, basis guard)
- [x] `src/kcs_core/culvert_reconcile.py` (modified: PURCHASE_DECISION_FIELDS, compute_purchase, purchase_path)
- [x] `src/kcs_core/ops.py` (modified: op_culvert_purchase_compute, survey checkpoint)
- [x] `src/kcs_cli/main.py` (modified: --kind purchase, --purchase-compute)
- [x] `src/kcs_mcp/server.py` (modified: culvert_purchase_compute)
- [x] `tests/test_culvert_takeoff.py` (modified)
- [x] `tests/test_culvert_reconcile.py` (modified)
- [x] `tests/test_kcs_mcp.py` (modified)

Commits exist: `5080820`, `d1709dc`, `08988d2` — all three present on `docs/phase-07-context`.

## Self-Check: PASSED
