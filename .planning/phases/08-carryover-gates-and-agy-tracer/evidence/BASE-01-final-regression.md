# BASE-01 — Post-Change Final Regression Evidence

**Requirement:** BASE-01 (final full regression after ALL Phase 08 changes; golden K95/K98 baseline survived) · **Plan:** 08-05 Task 3 · **Phase:** 08-carryover-gates-and-agy-tracer
**Recorded:** 2026-09-09 by the 08-05 continuation executor · **Rule:** no test was skipped, disabled, deleted, or rewritten to obtain this result; any failure would be recorded verbatim and stop the phase (08-01 P1 still binds).

---

## Verdict

**GREEN.** Exit code 0. Zero failed, zero errors, zero skipped. The tree was verified clean on `src/` and `tests/` before the run (`git status --porcelain tests/ src/` → empty).

## Run identity

| Field | Value |
|-------|-------|
| Date | 2026-09-09 |
| git HEAD sha | `f29388dc8ef47cea5b3d2f98ae028dbd0ac1255a` (post 08-05 Tasks 1–2; all 08-01..08-04 changes in) |
| Pre-run tree check | `git status --porcelain tests/ src/` → empty |
| Command | `PYTHONUTF8=1 uv run pytest -q` (full suite, from repo root) |
| Wall time | 164.32 s |
| Exit code | 0 |

## Counts (final summary line, verbatim)

```
360 passed, 11 warnings in 164.32s (0:02:44)
```

`uv run pytest --collect-only -q` → `360 tests collected` — collected == passed, so the count is exact: **360 passed, 0 failed, 0 errors, 0 skipped**.

## Delta vs the 08-01 baseline

| | Baseline (08-01) | Final (08-05) | Δ |
|--|------------------|---------------|---|
| Collected/passed | 340 | **360** | **+20** |

The +20 tests are new tests added by phase plans 08-01..08-04 — no baseline test was removed. `git diff --numstat 4a260b7..HEAD -- tests/`: 9 files, **663 insertions / 2 deletions**, no file deleted:

- `tests/test_area.py` +83/−2 (WR-04 calibration gate filter; the −2 are two modified single-polygon assertion lines — the 08-02 gate-filter change, goldens reference no k-region component ids)
- `tests/test_audit.py` +30, `tests/test_cli.py` +27, `tests/test_kcs_mcp.py` +68 (host_probe/pdf_reject/pending tool contracts), `tests/test_ops.py` +196 (human_evidence mechanism + section resolvers), `tests/test_pdf_calibration.py` +22, `tests/test_pdf_geometry.py` +172, `tests/test_pdf_ingest.py` +19, `tests/test_profile.py` +46 — all pure additions.

## Golden integrity (the BASE-01 core)

- `git log --oneline 4a260b7fbb6523154b5bde90a3dd2120fc97d07f..HEAD -- tests/golden/` → **empty** — no phase commit touched the fixtures across the whole phase.
- `git diff --stat tests/golden/` → **empty** — working tree fixtures byte-identical to the committed state.
- `tests/test_golden.py` (12 tests) and `tests/test_golden_gate.py` (10 tests) ran inside this suite with **0 skipped, 0 failed** — the committed fixtures `tests/golden/k95_km30620_km30800.json` and `tests/golden/k98_km30087_km30220.json` still reproduce the approved K95/K98 numbers post-rounding on the post-all-changes tree.

## Skip audit

No `SKIPPED`/`XFAIL`/`XPASS` outcome in the run — 0 skipped, 0 xfail. The `requires_excel` marker deselected nothing: every Excel-COM test ran and passed.

## Warnings (11, pre-existing, non-failing)

Same class as the 08-01 baseline: `PytestUnraisableExceptionWarning` noise from `ZipFile.__del__` during GC of leaked zip handles in `tests/test_dossier.py`/`tests/test_tabular.py`. Resource-warning artifacts of test code, not product failures. Unchanged from baseline (11 = 11); out of scope for this plan.

## Cross-file consistency sweep (Task 3, step 3)

- Every `(path, sha256)` pair recorded across the three 08-05 evidence files (`UAT-D16-prep.md`, `UAT-01-outcome.md`, `AGY-01-tracer-record.md`) re-computed from disk: **13/13 PASS** (4 historical leads + source DWG before-hash + 8 session-run artifacts incl. `approvals.json` `2816205e…15bb`).
- Every referenced artifact path exists; the one regex-sweep "missing" line (`templates/13`) is a parser artifact at the directory-name space — the full Vietnamese path verified in the pairs table.

## Conclusion

BASE-01 is answered by the real run: **green before (08-01: 340 passed at `4a260b7`) and green after all five plans' changes (08-05: 360 passed at `f29388d`)**, fixtures byte-identical (`tests/golden/` zero phase commits, zero working-tree diff), zero tests skipped/disabled/deleted, and the two −2 lines are documented 08-02 assertion adjustments — never an edit-to-green.