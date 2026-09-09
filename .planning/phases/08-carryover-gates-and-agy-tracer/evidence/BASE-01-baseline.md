# BASE-01 — Pre-Change Baseline Regression Evidence

**Requirement:** BASE-01 (golden K95/K98 regression + source/approval/XLSM protection intact on current code)
**Plan:** 08-01 Task 1 · **Phase:** 08-carryover-gates-and-agy-tracer
**Recorded:** 2026-09-09

## Verdict

**GREEN.** Exit code 0. Zero failed, zero errors, zero skipped, zero xfail. No test was skipped, disabled, deleted, or edited to obtain this result — the working tree was verified clean on the committed HEAD before the run.

## Run identity

| Field | Value |
|-------|-------|
| Date | 2026-09-09 |
| git HEAD sha | `4a260b7fbb6523154b5bde90a3dd2120fc97d07f` |
| Pre-run tree check | `git status --porcelain tests/ src/` → empty (committed baseline state) |
| Command | `PYTHONUTF8=1 uv run pytest -v --tb=short` (full suite, from repo root, per project convention) |
| Wall time | 188.41 s |
| Exit code | 0 |

## Counts (final summary line, verbatim)

```
================ 340 passed, 11 warnings in 188.41s (0:03:08) =================
```

| Metric | Count |
|--------|-------|
| Collected (`--collect-only -q`) | **340 tests collected** |
| Passed | **340** |
| Failed | **0** |
| Errors | **0** |
| Skipped | **0** |
| Xfail / Xpass | **0 / 0** |

## Skip / xfail audit

- The verbose run contains **no `SKIPPED` and no `XFAIL`/`XPASS` outcome markers** — 0 skipped, 0 xfail.
- The only line matching `skip` in the log is the test *name* `tests/test_tabular.py::test_xlsx_fully_empty_row_still_skipped`, which **PASSED** — it tests that a fully empty xlsx row is skipped during ingest, it is not itself a skipped test.
- The `requires_excel` marker exists in `pyproject.toml` but nothing is skipped by it: Excel is installed on this machine and every `test_office.py` / `test_dossier.py` Excel-COM test **ran and passed** (no deselection, no skip reason anywhere in the run).

## Golden regression confirmation

`tests/test_golden.py` and `tests/test_golden_gate.py` both ran in this suite with **0 skipped** — every test PASSED:

- `tests/test_golden.py` — 12 tests passed (incl. `test_k95_total`, `test_k95_per_interval_displayed`, `test_k98_lengths_and_zero_design`, `test_mismatch_total`, `test_cli_ingest_volume`)
- `tests/test_golden_gate.py` — 10 tests passed (incl. `test_golden_report_persisted`, `test_both_fixtures_always_run`, `test_official_write_blocked_on_mismatch`, `test_uncovered_domain_fails_closed`)

Both committed fixtures `tests/golden/k95_km30620_km30800.json` and `tests/golden/k98_km30087_km30220.json` are covered by these tests and were not modified (`git status` clean before and after the run).

## Warnings (11, all pre-existing, non-failing)

All 11 warnings are `PytestUnraisableExceptionWarning` noise raised from `ZipFile.__del__` during interpreter GC of leaked zip handles in `tests/test_dossier.py` (1) and `tests/test_tabular.py` (10, incl. `test_cli_sheet_flag`). They are resource-warning artifacts of test code, not product failures; no action taken in this plan (out of scope).

## A4 resolution

RESEARCH Assumption A4 ("the current suite may be red; last full run claimed 340 passed on 2026-09-07 but was never re-run") is now **resolved by a real run**: the claim reproduces — 340 passed on committed code at `4a260b7`. No RED escalation was needed; Task 2 (CR-01 tracer fix) proceeds on a recorded green baseline.