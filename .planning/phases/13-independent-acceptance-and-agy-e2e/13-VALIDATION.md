---
phase: "13"
slug: "independent-acceptance-and-agy-e2e"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-19"
---

# Phase 13 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded from `13-RESEARCH.md` § Validation Architecture. Task IDs filled by planner.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x with `anyio` (in-process MCP client) |
| **Config file** | `pyproject.toml` (`pythonpath = ["src"]`, `--import-mode=importlib`, markers `requires_excel` / `requires_tessdata`) |
| **Quick run command** | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short tests/test_eval.py` |
| **Full suite command** | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` |
| **Estimated runtime** | ~120 seconds (full suite; Excel-marked tests skipped unless host is present) |
| **Baseline at phase start** | 522 tests passed, 0 critical at Phase 12 close |

---

## Sampling Rate

- **After every task commit:** Run `PYTHONUTF8=1 uv run python -m pytest -q --tb=short tests/test_eval.py`
- **After every plan wave:** Run `PYTHONUTF8=1 uv run python -m pytest -q --tb=short`
- **Before `/gsd-verify-work`:** Full suite green **and** the acceptance report exists with a per-requirement status head that names a real blocker where one exists. A green suite alone does not close the phase (D-10).
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

Planner must assign Task IDs / Plan / Wave. Rows below are the Wave-0 contract from RESEARCH.md — every EVAL/AGY/RUN-ID has an automated command.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 13-W0-01 | 13-01 | 1 | EVAL-01 | T-13-02 | Unlocked catalog reports `accuracy_not_demonstrated`, never "passed" | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k catalog_unlocked` | ❌ W0 | ⬜ pending |
| 13-W0-02 | 13-02 | 2 | EVAL-01 | T-13-02 | Catalog hash covers sources + regions + rules version + extractor version + reviewer | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k catalog_lock` | ❌ W0 | ⬜ pending |
| 13-W0-03 | 13-02 | 2 | EVAL-01 | T-13-02 | Source bytes moving locks the catalog, mirroring `verify_sources` | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k catalog_source_moved` | ❌ W0 | ⬜ pending |
| 13-W0-04 | 13-03 | 3 | EVAL-02 | T-13-03 | Zero denominator ⇒ `cannot_score`, never 100% | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k cannot_score` | ❌ W0 | ⬜ pending |
| 13-W0-05 | 13-03 | 3 | EVAL-02 | T-13-03 | Exactness uses `extractor_original`; edited record still scores as machine reading | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k extractor_original_only` | ❌ W0 | ⬜ pending |
| 13-W0-06 | 13-03 | 3 | EVAL-02 | T-13-03 | One-to-one matching: duplicate/extra proposal is an error and never raises coverage | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k one_to_one` | ❌ W0 | ⬜ pending |
| 13-W0-07 | 13-03 | 3 | EVAL-02 | T-13-03 | Vector and scan scored in separate groups; embedded image table scores in raster group | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k group_split` | ❌ W0 | ⬜ pending |
| 13-W0-08 | 13-03 | 3 | EVAL-02 | T-13-03 | Manual-entry rate derived from `raw != extractor_original.raw` | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k manual_rate` | ❌ W0 | ⬜ pending |
| 13-W0-09 | 13-03 | 3 | EVAL-02 | T-13-03 | Threshold evaluation is simultaneous (`exactness AND coverage`), per group | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k thresholds` | ❌ W0 | ⬜ pending |
| 13-EVAL-03a | 13-04 | 4 | EVAL-03 | T-13-04 | `verify_reference` raises on first divergent row, naming expected/displayed/locator | integration | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_culvert_reconcile.py -k reference` | ✅ | ⬜ pending |
| 13-EVAL-03b | 13-04 | 4 | EVAL-03 | T-13-04 | Not-yet-closed set reports `preparing` (paused), not a pass | integration | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_culvert_output.py -k doc07` | ✅ | ⬜ pending |
| 13-W0-10 | 13-04 | 4 | EVAL-03 | T-13-04 | unresolved_critical is official_blockers empty AND current culvert_release token_valid AND existing verify_reference (preparing/no closed set stays not_measured/preparing; ReconcileError is not pass) | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k unresolved_predicate` | ❌ W0 | ⬜ pending |
| 13-W0-11 | 13-04 | 4 | AGY-02 | T-13-01 | Host-log extractor pulls `call_mcp_tool` rows (tool + arguments + envelope) from a synthetic DB | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k host_log` | ❌ W0 | ⬜ pending |
| 13-W0-12 | 13-05 | 5 | AGY-02 | T-13-01 | Elicitation accept ⇒ valid `human_evidence`; decline/cancel ⇒ unchanged honest default | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_kcs_mcp.py -k elicitation` | ❌ W0 | ⬜ pending |
| 13-W0-13 | 13-04 | 4 | AGY-02 | T-13-01 | E2E evidence links resolve and every hash matches its artefact | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k evidence_links` | ❌ W0 | ⬜ pending |
| 13-RUN-02a | 13-01 | 1 | RUN-02 | T-13-05 | Three drivers (op / CLI / MCP) agree per step on the eval ops | integration | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_kcs_mcp.py -k parity` | ✅ pattern / ❌ new ops | ⬜ pending |
| 13-W0-14 | 13-04 | 4 | RUN-02 | T-13-05 | Parity table is step-by-step and names a diverging step, not totals-only | unit | `PYTHONUTF8=1 uv run python -m pytest -q tests/test_eval.py -k parity_table` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_eval.py` — catalog lock/unlock, `cannot_score`, `extractor_original`-only scoring, one-to-one matching, group split, manual rate, simultaneous thresholds, unresolved predicate, host-log extract, evidence links, parity table
- [ ] `tests/test_kcs_mcp.py` — new `eval_*` parity bodies + elicitation-accept/decline/refuse bodies
- [ ] No new fixtures required: existing `tests/fixtures/` (tracer DXF, PDF bytes helpers `_culvert_bytes`, `_culvert_mixed_bytes`, `_culvert_grid_bytes`) already cover the synthetic evidence shapes the scorer needs
- [ ] Framework install: none — pytest 9.x and anyio already installed

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Real AGY session from PDF vector **and** real clear-scan through propose → reject/edit → approve → quantities → Excel/PDF + audit | AGY-02 | Unit tests and independent MCP stdio clients are not a real AGY host session | Engineer runs two separate AGY cases; save host logs + real screenshots at checkpoints; CLI parity table at end of each case |
| Engineer designates independent hold-out documents | EVAL-01 / D-01 | Sample availability is a user decision; repo currently has none | Checkpoint to pick vector + real scan; catalog lock before scoring; missing samples stay `accuracy_not_demonstrated` |
| Engineer fills and re-checks gold answers from source | EVAL-01 / D-02 / D-04 | Gold must not be extractor output relabeled | Blank answer workbook; separate re-check pass; lock only after user confirms |
| Measured exactness/coverage on the locked hold-out | EVAL-02 | A real score is a measurement, not a unit assertion | Score `extractor_original` only; simultaneous thresholds; `cannot_score` if denominator is 0 |
| Human screenshots of AGY checkpoints | AGY-02 / D-07 | Tool preview images are not host evidence; no screenshot tool observed on this host | Engineer captures real host UI at discover / wait / reject-edit / approve / output; link to run/hash |
| OFFICIAL set vs approved reference on a real closed run | EVAL-03 | No closed culvert run exists under `runs/` yet | 0 critical wrong, 0 fabricated, 0 unresolved critical, 100% row/formula/rounded-total match; totals-only match is not enough |
| CLI vs MCP vs op Decimal/error/checkpoint parity on the same decisions | RUN-02 / D-08 | Automated parity covers ops; the live AGY case still needs the end-of-run table | Step-by-step table; name the diverging step; do not drop value/error/checkpoint diffs |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
