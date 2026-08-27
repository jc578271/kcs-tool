---
phase: 1
slug: immutable-kcs-run
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-08-27
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x (`>=8,<10`) |
| **Config file** | `pyproject.toml` — `[tool.pytest.ini_options]` `pythonpath=["src"]`, `addopts=["--import-mode=importlib"]` |
| **Quick run command** | `uv run pytest tests/test_station.py -x` |
| **Full suite command** | `uv run pytest -x` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_station.py -x` (or the task's named test file when the station module is not yet present)
- **After every plan wave:** Run `uv run pytest -x`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 0 | ING-01 | T-1-01 | Sources opened read-only; writes only under `./runs/` | unit | `uv run pytest tests/test_run.py::test_sources_byte_identical_after_start -x` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 0 | ING-01 | T-1-01 | Manifest records path/size/sha256; no source copy | unit | `uv run pytest tests/test_run.py::test_manifest_records_path_size_sha256 -x` | ❌ W0 | ⬜ pending |
| 01-01-03 | 01 | 0 | ING-01 | T-1-01 | Unique run dir under `./runs/` on every start | unit | `uv run pytest tests/test_run.py::test_start_creates_unique_run_dir -x` | ❌ W0 | ⬜ pending |
| 01-01-04 | 01 | 0 | ING-01 | T-1-02 | Missing/unreadable/unsupported → all errors, no completed run | unit | `uv run pytest tests/test_run.py::test_validation_reports_all_and_no_run -x` | ❌ W0 | ⬜ pending |
| 01-01-05 | 01 | 0 | ING-01 | T-1-01 | Dedup same resolved path; distinct paths with same hash kept | unit | `uv run pytest tests/test_run.py::test_dedup_by_resolved_path -x` | ❌ W0 | ⬜ pending |
| 01-01-06 | 01 | 0 | ING-01 | T-1-01 | Hash-guard locks run on source content change (D-13/D-14) | unit | `uv run pytest tests/test_run.py::test_hash_guard_locks_run_on_change -x` | ❌ W0 | ⬜ pending |
| 01-01-07 | 01 | 0 | ING-01 | T-1-01 | Renamed/moved source requires a new run (D-15) | unit | `uv run pytest tests/test_run.py::test_renamed_source_requires_new_run -x` | ❌ W0 | ⬜ pending |
| 01-02-01 | 01 | 0 | ING-02 | T-1-03 | `Km30+087`, `Km30087`, `30763.93`, comma/dot decimals → metres | unit | `uv run pytest tests/test_station.py -x` | ❌ W0 | ⬜ pending |
| 01-02-02 | 01 | 0 | ING-02 | T-1-03 | Bare `30.087` flagged `Ambiguous`, never auto-resolved | unit | `uv run pytest tests/test_station.py::test_ambiguous_30_087_flagged -x` | ❌ W0 | ⬜ pending |
| 01-02-03 | 01 | 0 | ING-02 | T-1-03 | Named peg `30-NC27` requires an explicit numeric value | unit | `uv run pytest tests/test_station.py::test_named_peg_requires_value -x` | ❌ W0 | ⬜ pending |
| 01-02-04 | 01 | 0 | ING-02 | T-1-03 | Original station string preserved; canonical identity shared | unit | `uv run pytest tests/test_station.py::test_original_preserved -x` | ❌ W0 | ⬜ pending |
| 01-03-01 | 01 | 0 | ING-06 | T-1-04 | Vietnamese path + labels preserved verbatim in UTF-8 manifest | unit | `uv run pytest tests/test_run.py::test_vietnamese_preserved -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

Threat refs (from RESEARCH.md Security Domain):
- **T-1-01** Source overwrite/corruption — read-only open, writes under run dir, hash-guard lock
- **T-1-02** Path traversal / invalid source — extension allowlist, no completed run on validation failure
- **T-1-03** Ambiguous station silently coerced — discriminated `Ambiguous` result, explicit resolve
- **T-1-04** Unicode NFC/NFD confusion — opaque OS-path I/O, NFC key only in memory

---

## Wave 0 Requirements

- [ ] `tests/test_run.py` — stubs for ING-01, ING-06 (run creation, hashing, hash-guard, Vietnamese)
- [ ] `tests/test_station.py` — stubs for ING-02 (sample station forms, ambiguity, named pegs)
- [ ] `tests/fixtures/` — small committed files (tiny `.csv` / `.txt`) for hashing tests; do not commit the 16 MB sample DWG
- [ ] `pyproject.toml` — pytest config (`pythonpath`, `importlib`), `[project.scripts] kcs = "kcs_cli.main:main"`
- [ ] Dev install: `uv add --dev "pytest>=8,<10" "ruff>=0.16"`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| *(none)* | — | All Phase 1 behaviors have automated verification. Ambiguous-station confirmation is an explicit CLI flag (`--resolve-station`), not an interactive prompt, so it is unit-testable. | — |

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
