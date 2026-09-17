---
phase: 12-reconciliation-and-controlled-outputs
plan: 01
subsystem: culvert-reconcile core
tags:
  - decimal
  - culvert
  - reconciliation
  - identity-key
  - draft-gate
  - excel-com
  - audit-domain
  - cli
  - mcp

requires:
  - phase: 11-culvert-takeoff
    provides: "takeoff.results.json qty_native lines, RULE_KINDS, results_path"
  - phase: 11-culvert-takeoff
    provides: "profile.token_valid / summary_hash, result.write_approvals"
  - phase: 10-pdf-plan-ingest
    provides: "pdfimg.require_run_artifact, dossier._write_json_atomic, ops.op_pending, five-key envelope"
  - phase: 09-culvert-evidence
    provides: "audit decision classification, _current_hashes, gate vocabulary"

provides:
  - "kcs_core.culvert_reconcile: identity-keyed propose_rows / rows_path / group_slices / group_payload"
  - "kcs_core.culvert_output: new-.xlsx-only build_quantity_workbook with in-workbook DRAFT markers"
  - "audit culvert domain discriminator (culvert / earthwork / both / none) that retires the earthwork golden blocker for culvert runs"
  - "culvert_reconcile pending gate on op_pending with shared group_payload token shape"
  - "op_culvert_reconcile_propose / op_culvert_output_build plus --reconcile-propose / --output-build and two MCP typed tools"

affects:
  - 12-02
  - 12-03
  - 12-04
  - 12-05
  - 12-06

actuals:
  tokens: 17934
  tasks: 3
  commits: 3

plan_head_before: 3af4f61e2b16cadebd157566b33f1ae1a6c095ac

tech-stack:
  added: []
  patterns:
    - "identity key = material + component + unit + sorted scope_ids (D-01), never a value, never a filename"
    - "one group token content shape shared by audit._current_hashes and ops.op_pending"
    - "domain discriminator by observable artefacts, not by a run.json schema change"
    - "staging directory named by export id, never by mtime"

key-files:
  created:
    - src/kcs_core/culvert_reconcile.py
    - src/kcs_core/culvert_output.py
    - tests/test_culvert_reconcile.py
    - tests/test_culvert_output.py
  modified:
    - src/kcs_core/audit.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_audit.py
    - tests/test_kcs_mcp.py

decisions:
  - "DRAFT is written INSIDE the workbook (oddHeader + repeating banner row), not only in the filename (DOC-07, D-16)"
  - "the .xlsm refusal is enforced in the op before any writer runs; openpyxl is only ever pointed at a new .xlsx"
  - "culvert runs drop the earthwork both-fixture golden blocker and gain a reference-closure blocker instead (AUD-03)"
  - "the culvert:reconcile decision key is registered before the areas:confirm fall-through so a new gate can never inherit another gate's token (Pitfall 6)"
  - "export staging is selected by export id, never by mtime (Pitfall 8)"

metrics:
  duration: 22m
  completed: 2026-09-17
  tasks: 3
  files: 10

status: complete
---

# Phase 12 Plan 01: Reconcile Core and Controlled Outputs Summary

One identity-keyed BVTC↔takeoff reconciliation whose proposed rows carry both sides with their own locators, a new-.xlsx DRAFT workbook that a real Excel COM export proves onto paper, and a culvert-domain audit discriminator — all reachable from both the CLI and MCP through one shared core.

## Performance

- **Duration:** 22m (base `3af4f61` 16:49 → `c7d1599` 17:12, +07:00)
- **Tasks:** 3/3
- **Commits:** 3 (measured `git rev-list --count 3af4f61..HEAD`)
- **Files:** 10 changed, 1811 insertions, 18 deletions

## Task Commits

| # | Task | Commit | Files |
| - | ---- | ------ | ----- |
| 1 | Excel host probe + Wave 0 named tests (TDD) | `2fa6ed9` | tests/test_culvert_reconcile.py, tests/test_culvert_output.py, tests/test_kcs_mcp.py |
| 2 | Reconcile core + DRAFT workbook + audit domain (tracer, TDD) | `0f7bc1c` | src/kcs_core/culvert_reconcile.py, src/kcs_core/culvert_output.py, src/kcs_core/audit.py, src/kcs_core/ops.py, tests/test_audit.py |
| 3 | CLI + MCP wiring | `c7d1599` | src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_kcs_mcp.py |

## Tracer Feedback Gate

Task 2 is the tracer. `AUTO_CFG` was not `"true"` and `human_verify_mode` resolved to
`end-of-phase`, and Task 2's `<verify>` is automated-only, so the gate re-ran the
`<verify>` command end-to-end after the task commit: the three REC-01 tracer bodies
plus the AUD-03 discriminator passed and `git diff --stat -- tests/golden/` was empty
(0 lines). Gate passed — no checkpoint raised. The two later commits did not touch
`tests/golden/` either.

## Host Probe Result (RESEARCH A1–A4)

`test_host_probe_oddheader_a3_print_area` ran against the live Excel COM host
(`EXCEL_OK 16.0`, Excel available — the Task 1 `<precondition>` was satisfied, so no
fallback was needed). It wrote a `host_probe.json` sidecar recording:

| Probe | Finding | Consequence for DOC-06/DOC-07 |
| ----- | ------- | ----------------------------- |
| A1 | openpyxl `oddHeader.center.text` survives `SaveAs(FileFormat=57)` into the PDF text | `culvert_output` sets the oddHeader per sheet **and** keeps the banner row inside `print_title_rows` — a silent header drop still leaves DRAFT on paper |
| A2 | accented headers round-trip; the body tolerates an ASCII fold if the host folds them | `test_doc06_pdf_matches_workbook` asserts key strings, not a raster diff and not a page count |
| A3 | `DispatchEx("Excel.Application")` succeeds | real Excel COM export is the only PDF path; no fallback library |
| A4 | landscape + `paperSize=8` (A3) + `fitToWidth=1`/`fitToHeight=0` round-trip through openpyxl 3.1.5 | D-12 layout is written in the workbook, not re-imposed at export |

The probe's `tmp_path` is removed by pytest, so no probe artifact is committed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Synthetic run helpers could not create nested fixture dirs**

- **Found during:** Task 1 (first RED run)
- **Issue:** `_culvert_run` and the in-body fixture of `test_parity_culvert_reconcile` wrote to `tmp_path/"conflict"/...` and `run_dir/culvert/xlsx/...` without creating the parents, so the bodies failed with `FileNotFoundError` instead of exercising the intended API.
- **Fix:** `_culvert_run` now starts with `tmp_path = Path(tmp_path); tmp_path.mkdir(parents=True, exist_ok=True)`; the parity body creates `run_dir/culvert/xlsx` and `run_dir/culvert/takeoff` before writing.
- **Files modified:** tests/test_culvert_reconcile.py, tests/test_kcs_mcp.py
- **Commit:** `2fa6ed9`

**2. [Rule 1 - Bug] Refusal-path bodies raised the wrong error class**

- **Found during:** Task 1 (RED run)
- **Issue:** the `.xlsm` and sentinel-path assertions built their paths from `tmp_path`, which is *outside* the run directory, so `pdfimg.require_run_artifact`'s containment guard raised `PdfImgError` before `build_quantity_workbook` could reach its own `.xlsm` / existing-path refusal. The test asserted `OutputError` and failed for the wrong reason.
- **Fix:** both paths are now run-dir-relative (`run_dir / "culvert" / "output" / "out.xlsm"`, `.../quantity.xlsx`), so the op's own refusal is what raises.
- **Files modified:** tests/test_culvert_output.py
- **Commit:** `2fa6ed9`

**3. [Rule 2 - Correctness] Audit needed an observable domain discriminator**

- **Found during:** Task 2
- **Issue:** the plan requires a culvert-domain audit that does not demand the earthwork both-fixture golden pass, but `_accepted_blockers` had no way to tell the two runs apart, and deleting the golden block would have regressed earthwork runs.
- **Fix:** added `_run_domain(run_dir)` returning `culvert` / `earthwork` / `both` / `none` from observable artefacts (`run/culvert/` vs `tabular.json`), wrapped the golden block in `if domain != "culvert"`, appended `_culvert_blockers` for culvert/both, and recorded `domain` in the audit payload. The earthwork path is untouched — the full suite still passes every pre-existing earthwork and PDF-only audit test, and `tests/golden/` has 0 lines of diff.
- **Files modified:** src/kcs_core/audit.py
- **Commit:** `0f7bc1c`

**4. [Rule 2 - Correctness] The new gate key had to be registered before the `areas:confirm` fall-through**

- **Found during:** Task 2
- **Issue:** Pitfall 6 — a new gate that reaches `_decision_key` after the `areas:confirm` branch silently inherits that gate's token shape, so a `culvert_reconcile` approval could classify as effective off an unrelated hash.
- **Fix:** the `gate == "culvert_reconcile"` branch returns `culvert:reconcile:{group}` from `row["group_id"]` (falling back to the scope id) and sits **above** the `areas:confirm` return; `_current_hashes` emits the matching `culvert:reconcile:{group_id}` hash from the same `group_slices`/`group_payload` pair that `op_pending` uses.
- **Files modified:** src/kcs_core/audit.py, src/kcs_core/ops.py
- **Commit:** `0f7bc1c`

### Plan-compliance corrections (no commit boundary of their own — folded into `2fa6ed9`)

Five draft-test corrections were made before the Wave 0 commit so the tests match the
plan's literal contract:

1. Removed an invented tenth reconcile body (`test_rec01_conflict_group_disagreeing_is_not_a_pair`) — the plan says "named defs exactly"; the WR-04 `conflict_group` assertions were folded into `test_rec01_pair_proposal`.
2. Replaced invented identifiers with plan-sanctioned ones: `approve_group` (core, REC-02) and `verify_reference` (REC-03).
3. `test_rec01_two_sides_difference_status` no longer asserts `unresolved == []`; the plan's interface says `unresolved` is a non-empty named-reason list when the row is not `ok`, so it now asserts a named "differ" reason.
4. `test_doc04_quantity_workbook` asserts the full DOC-04 sheet set (`Chi tiết`, `Phụ lục`) so it stays RED until 12-05 owns the complete set, instead of going green on 12-01's three sheets.
5. The `requires_excel` mark stays function-scoped on the probe and the two COM export bodies only — never a module-level `pytestmark` — so collecting the suite never spawns Excel.

### Out-of-scope, not fixed

The plan commit ledger at `.git/gsd-plan-head-before-12-01` held the literal string
`.git` (a bad capture) rather than a SHA. It was repaired to the real base,
`3af4f61e2b16cadebd157566b33f1ae1a6c095ac` — verified independently as the parent of
the first task commit — before the measurement below was taken. No source file was
affected.

## Verification

| Check | Command | Result |
| ----- | ------- | ------ |
| Task 1 host probe + named defs | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py tests/test_culvert_reconcile.py -q --tb=short` | probe passes; RED bodies fail loudly, none `xfail` |
| Task 2 tracer `<verify>` | reconcile tracer bodies + AUD-03 | pass; `git diff --stat -- tests/golden/` = 0 lines |
| Task 3 parity | `tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher tests/test_kcs_mcp.py::test_parity_culvert_reconcile tests/test_culvert_reconcile.py::test_rec01_two_sides_difference_status` | 3 passed |
| Full suite | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` | 10 failed, 486 passed — every failure is a body owned by 12-02..12-06 |
| Golden fixtures untouched | `git diff --stat -- tests/golden/` | 0 lines |
| Sources read-only | `test_doc06_source_unchanged` sha256 before/after | identical |

### Deliberately RED, owned by later plans

These bodies are the Nyquist Wave 0 contract — they import and call the intended API
and fail until the plan that owns them lands. They are not stubs and not skipped:

| Body | Owner |
| ---- | ----- |
| `test_doc04_quantity_workbook` (full sheet set) | 12-05 |
| `test_doc05_purchase_pending_missing_field` | 12-03 |
| `test_doc05_purchase_rule_gate` | 12-03 |
| `test_doc07_whole_set` | 12-06 |
| `test_doc07_two_step` | 12-06 |
| `test_rec02_adjustment_isolated` | 12-02 |
| `test_rec02_group_approve` | 12-02 |
| `test_rec02_exclusion_unmatched` | 12-02 |
| `test_rec03_reference_preparing` | 12-04 |
| `test_rec03_not_filename_authority` | 12-04 |

## Known Stubs

None. No placeholder value, empty array, or unwired data source was introduced. The
DRAFT workbook is a complete artefact for the rows it is given; the sheets 12-05 adds
(`Chi tiết`, `Phụ lục`) are asserted by a RED body rather than stubbed in production
code, so the gate is visible in the test suite instead of hidden behind a placeholder.

## Threat Flags

None beyond the plan's `<threat_model>`. The new write path
(`run/culvert/output/staging/<export_id>/<name>`) is created only through
`pdfimg.require_run_artifact` containment, `.xlsm` and existing-path targets are
refused before any writer runs, and no CLI flag or MCP tool exposes a skip/force/bypass
argument (asserted by `test_doc07_official_gate` and `test_doc07_no_bypass`).

## Decisions Made

- DRAFT is carried **inside** the workbook (per-sheet odds header + a banner row inside `print_title_rows`), not only in the filename — a printed page cannot be mistaken for an approved one (DOC-07, D-16).
- Pairing is always a **proposal** keyed on identity (material + component + unit + sorted scope_ids); a proposal writes no `approvals.json` row, and two bound cells of one identity that disagree are a `conflict`, never a silently chosen pair (D-01, WR-04).
- A missing side is JSON `null` with a named reason and status `pending`; the digit zero is never substituted, and no subtraction is performed.
- The output op stages into `run/culvert/output/staging/<export_id>/` where the export id is minted from a timestamp with a `-2`/`-3` collision loop — selection is by id, never by mtime (Pitfall 8).
- Domain is decided from observable artefacts (`run/culvert/` directory vs `tabular.json`), not by adding a field to `run.json`, so existing runs need no migration.

## Self-Check

Files exist:

- [x] `src/kcs_core/culvert_reconcile.py`
- [x] `src/kcs_core/culvert_output.py`
- [x] `tests/test_culvert_reconcile.py`
- [x] `tests/test_culvert_output.py`
- [x] `src/kcs_core/audit.py` (modified)
- [x] `src/kcs_core/ops.py` (modified)
- [x] `src/kcs_cli/main.py` (modified)
- [x] `src/kcs_mcp/server.py` (modified)
- [x] `tests/test_audit.py` (modified)
- [x] `tests/test_kcs_mcp.py` (modified)

Commits exist: `2fa6ed9`, `0f7bc1c`, `c7d1599` — all three present on `docs/phase-07-context`.

## Self-Check: PASSED
