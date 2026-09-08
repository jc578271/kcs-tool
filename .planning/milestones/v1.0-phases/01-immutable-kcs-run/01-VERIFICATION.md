---
phase: 01-immutable-kcs-run
verified: 2026-08-28T09:40:59Z
status: passed
score: 23/23 must-haves verified
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
---

# Phase 1: Immutable KCS Run Verification Report

**Phase Goal:** User can start a KCS run that never writes sources and preserves station strings plus Vietnamese labels
**Verified:** 2026-08-28T09:40:59Z
**Status:** passed
**Re-verification:** No — initial verification
**Mode:** mvp

PLAN user story used for flow coverage: *As a KCS engineer, I want to start a local job that never mutates sources and preserves station/Vietnamese identity, so that later quantity work has a safe, inspectable run.*

Note: `gsd-tools query user-story.validate` is false for the ROADMAP.md goal wording (not `As a …, I want to …, so that ….`). PLAN 01/02 goals are valid user stories and were used below. Implementation is verified against ROADMAP success criteria plus PLAN must_haves. Align ROADMAP with `/gsd-mvp-phase 1` if the stored goal must match the regex; that is a planning-text issue, not a missing deliverable.

## User Flow Coverage

User story: As a KCS engineer, I want to start a local job that never mutates sources and preserves station/Vietnamese identity, so that later quantity work has a safe, inspectable run.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Start | Run `kcs start --source <csv> --station Km30+087` and get a new `runs/YYYYMMDD-HHMMSS-slug` path | `src/kcs_cli/main.py` `_cmd_start` calls `start_run`; verifier ran `main(["start", …])` → exit 0, printed `…/runs/20260828-163953-dot13` | ✓ |
| Sources untouched | Source file bytes/size/mtime unchanged; run dir holds only `run.json` | `tests/test_run.py::test_sources_byte_identical_after_start`, `test_manifest_records_path_size_sha256`; mtime spot-check equal before/after | ✓ |
| Station identity | Original `Km30+087` plus metres `30087` in the manifest | `test_start_records_unambiguous_station`; `parse_station("Km30+087")` is `Station` | ✓ |
| Vietnamese identity | Diacritics in label and path round-trip in UTF-8 JSON (not `\u` escapes) | `test_vietnamese_preserved` (`ca đắp K95 đợt 13`, `mặt cắt ngang.csv`) | ✓ |
| Ambiguous/peg | `30.087` / `30-NC27` cannot complete a run without `--resolve-station` | `test_start_rejects_ambiguous_station`, `test_named_peg_without_resolve_fails`, `test_resolve_ambiguous_30_087` | ✓ |
| Hash guard | `kcs check --run` stays active while bytes match; content change or missing path locks without rewriting `sha256` | `test_hash_guard_locks_run_on_change`, `test_renamed_source_requires_new_run`, `test_check_cli_active_then_locked` | ✓ |
| Outcome | Later quantity work has a safe inspectable run (`schema_version` 1, hashes, originals) | `test_manifest_records_path_size_sha256`; writes only under `cwd/runs` | ✓ |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | User can start a job whose source DWG, XLSM, PDF, XLSX, and CSV stay byte-identical; all writes land in a new run output folder with source hashes recorded | ✓ VERIFIED | `start_run` opens sources `rb` only and writes `cwd/runs/<id>/run.json`. `test_sources_byte_identical_after_start` (CSV). Verifier hashed fake `.dwg`/`.xlsm`/`.pdf`/`.xlsx` through the same path; bytes and mtime unchanged; `file_type` inferred from suffix. |
| 2 | User can enter mixed station strings (`Km30+087`, `Km30087`, `30763.93`, comma or dot decimals) and see the original display string preserved in outputs | ✓ VERIFIED | `tests/test_station.py` (`test_km30_plus_087`, `test_km30087`, `test_30763_93`, `test_km30_plus_763_93_dot`, `test_km30_plus_763_93_comma`, `test_original_preserved`) plus `test_start_records_unambiguous_station`. |
| 3 | User can keep Vietnamese labels and diacritics through ingest so later dossier export still shows the original hạng mục names | ✓ VERIFIED | `test_vietnamese_preserved`: label `ca đắp K95 đợt 13` and filename `mặt cắt ngang.csv` round-trip; raw JSON contains the code points, not `đ`. |
| 4 | User can run `kcs start` with an explicit `--source` CSV and get a new directory under `cwd/runs/` named `YYYYMMDD-HHMMSS-slug` | ✓ VERIFIED | `test_start_creates_unique_run_dir` (two dirs, first not overwritten). CLI `main(["start", …])` created `20260828-163953-dot13`. `unique_run_dir` formats `%Y%m%d-%H%M%S-{slugify(label)}`. `--source` is `required=True` append. |
| 5 | Default run label is the cwd directory name; `--label` overrides it; manifest label keeps original Unicode including Vietnamese diacritics | ✓ VERIFIED | `test_default_label_is_cwd_name`; `test_vietnamese_preserved`. `effective_label = label if label is not None else cwd.name`. |
| 6 | Source file bytes, size, and mtime are unchanged after start; the run directory contains only `run.json` | ✓ VERIFIED | Hash+size: `test_sources_byte_identical_after_start`. Listing: `test_manifest_records_path_size_sha256`. mtime: verifier `st_mtime` identical before/after `start_run`. |
| 7 | `run.json` records each source path, size, sha256 hex, and `file_type` inferred from extension (`schema_version` 1) | ✓ VERIFIED | `test_manifest_records_path_size_sha256`: `schema_version == 1`, `file_type == "CSV"`, size and sha256 match. Suffix map `_SUPPORTED_SUFFIXES` → uppercased type. |
| 8 | Unambiguous `--station Km30+087` is stored with original `Km30+087` and metres `30087` as a Decimal JSON string | ✓ VERIFIED | `test_start_records_unambiguous_station`: `original`, `metres == "30087"`, `canonical_id == "30087"`. Metres via `str(Decimal)`, not `float`. |
| 9 | `parse_station` returns Ambiguous for `30.087` with interpretations 30.087 m and 30087 m; `start_run` raises `StartRunError` and creates no run directory when any station is not `Station` | ✓ VERIFIED | `test_ambiguous_30_087_flagged`; `test_start_rejects_ambiguous_station`; `test_ambiguous_without_resolve_still_fails`. |
| 10 | Empty or whitespace-only station text is `Unparseable`, never `Station` | ✓ VERIFIED | `test_empty_station_unparseable` for `""` and `"   "`. |
| 11 | `Km30+087`, `Km30087`, `30763.93`, `Km30+763.93`, `Km30+763,93`, `Km30103.11` parse to Decimal metres; original string is preserved verbatim | ✓ VERIFIED | Matching `tests/test_station.py` functions; originals equal stripped input. |
| 12 | `Km30+087` and `Km30087` share `canonical_id` 30087 | ✓ VERIFIED | `test_km30_plus_087_and_km30087_share_canonical_id`; `test_shared_canonical_two_spellings`. |
| 13 | Named peg `30-NC27` and `30-31` return `NamedPeg`, not `Station` | ✓ VERIFIED | `test_named_peg_requires_value`. |
| 14 | Bare integer `30` parses as 30 metres | ✓ VERIFIED | `test_bare_integer_is_metres`. |
| 15 | Compact station form is 5–6 digits; `Km` prefix is case-insensitive with optional whitespace | ✓ VERIFIED | `_KM_COMPACT` / `_BARE_COMPACT` `\d{5,6}`; `_KM_PLUS`/`_KM_COMPACT` use `re.I` and `\s*`. Verifier: `km30+087`, `KM30+087`, `Km 30 + 087`, `Km 30087` all `Station` metres 30087. |
| 16 | `run.json` is UTF-8 with `ensure_ascii=False` so Vietnamese in paths, labels, and station originals round-trip | ✓ VERIFIED | `json.dumps(..., ensure_ascii=False)` at write sites; `test_vietnamese_preserved`. |
| 17 | `kcs parse-station Km30+087` prints the original string and 30087 m and exits 0 | ✓ VERIFIED | `_cmd_parse_station` prints `{original}: {metres} m` and returns 0 for `Station`. Verifier: `main(["parse-station", "Km30+087"])` printed `Km30+087: 30087 m`, rc 0. |
| 18 | Empty source list is a validation failure; `start_run` raises `StartRunError` and creates no completed run | ✓ VERIFIED | `test_empty_sources_no_run`. |
| 19 | When several sources are missing, unreadable, or unsupported, `StartRunError.errors` lists every detected problem in one raise | ✓ VERIFIED | `test_validation_reports_all_and_no_run`: missing `.csv` + `.exe` → `len(errors) >= 2`, no `runs/` child. |
| 20 | Repeated references to the same resolved path (normcase abspath, including Windows case) collapse to one source record in first-seen order; two distinct resolved paths with identical SHA-256 remain two source records | ✓ VERIFIED | `test_dedup_by_resolved_path`; `test_distinct_paths_same_hash_kept`. Verifier: `[src, Path(str(src).upper()), other]` → `tiny.csv`, `other.csv`. Key is `os.path.normcase(os.path.abspath(...))`. |
| 21 | `--resolve-station ORIG=METRES` records that interpretation; without a matching resolve, Ambiguous and NamedPeg do not complete the run; named peg metres are never derived from the peg text | ✓ VERIFIED | `test_resolve_ambiguous_30_087`, `test_resolve_must_match_an_interpretation`, `test_named_peg_with_explicit_metres`, `test_named_peg_without_resolve_fails`. `_collect_stations` matches Ambiguous interpretations exactly; NamedPeg uses only `resolve_station` + `Decimal`. |
| 22 | `kcs check --run` recomputes SHA-256; a content change sets status `locked` and leaves the original sha256 unchanged; a missing/renamed path locks with no relink or hash-search | ✓ VERIFIED | `test_hash_guard_locks_run_on_change`, `test_renamed_source_requires_new_run`, `test_check_cli_active_then_locked`. `verify_sources` never assigns `rec["sha256"]`. No `rglob`/`os.walk`/hash-search in `src/`. |
| 23 | Empty Vietnamese hang-muc/role/label strings stay empty in `run.json` and are not replaced with a placeholder; source paths are opened with the opaque OS string | ✓ VERIFIED | `test_empty_label_stays_empty`: `label == ""`, `role is None`. Stored path is `str(path.resolve())`. No `unicodedata.normalize` on persisted paths. |

**Score:** 23/23 truths verified (0 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `pyproject.toml` | uv package, `kcs` script, pytest importlib, ruff, zero runtime deps, `requires-python >=3.10,<3.14` | ✓ VERIFIED | `dependencies = []`, `kcs = "kcs_cli.main:main"`, `pythonpath = ["src"]`, `addopts = ["--import-mode=importlib"]`. |
| `src/kcs_core/station.py` | `parse_station` plus frozen `Station`, `Ambiguous`, `NamedPeg`, `Unparseable` | ✓ VERIFIED | Discriminated dataclasses; Decimal metres; no `float()`. |
| `src/kcs_core/run.py` | `start_run`, `sha256_file` (1 MiB chunks), `unique_run_dir`, `StartRunError`, `verify_sources` | ✓ VERIFIED | Validate-then-mkdir; lock without sha256 rewrite. |
| `src/kcs_cli/main.py` | argparse `kcs start`, `parse-station`, `check` calling core only | ✓ VERIFIED | `_cmd_start` / `_cmd_parse_station` / `_cmd_check`; no second parser. |
| `tests/test_run.py` | uniqueness, byte-identity, hash-guard, resolve, Vietnamese | ✓ VERIFIED | 23 tests, value-level assertions. |
| `tests/test_station.py` | sample grammar, Ambiguous `30.087`, named peg, original preserved | ✓ VERIFIED | 12 tests. |
| `tests/fixtures/tiny.csv` | small committed CSV for hashing and `start_run` | ✓ VERIFIED | UTF-8 CSV header `STT, K.cach toi tim, Cao do`. |

**Artifacts:** 7/7 verified (01-01) + 3/3 verified (01-02 overlap)

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `src/kcs_cli/main.py` | `src/kcs_core/run.py` | start subcommand calls `start_run` | ✓ WIRED | `_cmd_start` → `start_run(...)`. `gsd-tools query verify.key-links` true. |
| `src/kcs_core/run.py` | `src/kcs_core/station.py` | `start_run` calls `parse_station` for each `--station` | ✓ WIRED | `_collect_stations` → `parse_station(text)`. |
| `src/kcs_core/run.py` | `runs/*/run.json` | `write_text` utf-8 `json.dumps ensure_ascii=False` | ✓ WIRED | Both `start_run` and `verify_sources` write with `ensure_ascii=False`. |
| `src/kcs_cli/main.py` | `src/kcs_core/run.py` | check subcommand calls `verify_sources` | ✓ WIRED | `_cmd_check` → `verify_sources(target)`. |
| `src/kcs_core/run.py` | `runs/*/run.json` | lock rewrite without changing `sources[].sha256` | ✓ WIRED | Sets `status`/`lock` only; tests assert original digest remains. |

**Wiring:** 5/5 connections verified

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `run.json` `sources[]` | path, size, sha256, file_type | `Path.stat` + `sha256_file` on operator `--source` files | Yes — hashes of real bytes | ✓ FLOWING |
| `run.json` `stations[]` | original, metres, canonical_id | `parse_station` / explicit `resolve_station` | Yes — Decimal from input strings | ✓ FLOWING |
| `run.json` `label` | label | `--label` or `cwd.name` | Yes — caller string, including Vietnamese | ✓ FLOWING |
| `kcs check` status | `active`/`locked` | Rehash of recorded paths vs stored sha256 | Yes — compared to live file bytes | ✓ FLOWING |

No static `[]` / hardcoded manifest. Empty `stations` is allowed when the user omits `--station`; empty `sources` is rejected.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Full unit suite | `uv run pytest tests/ -q` | `35 passed in 0.23s` | ✓ PASS |
| `parse-station Km30+087` | `main(["parse-station", "Km30+087"])` | `Km30+087: 30087 m`, rc 0 | ✓ PASS |
| CLI start + check lock | `main(["start", …])` then `check --run` before/after overwrite | printed run path; `active` rc 0 then `locked` rc 2; sha256 not rebased | ✓ PASS |
| mtime unchanged | `start_run` then compare `st_mtime` | equal | ✓ PASS |
| Km case/whitespace | `parse_station("km30+087")` etc. | all `Station` 30087 | ✓ PASS |
| DWG/XLSM/PDF/XLSX suffixes | `start_run` on tiny files of each suffix | bytes+mtime identical; `file_type` correct | ✓ PASS |
| Windows case dedup | same path uppercased + second file | two records, first-seen order | ✓ PASS |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | No `scripts/**/tests/probe-*.sh`; PLAN/SUMMARY do not declare probes | N/A | SKIP |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| ING-01 | 01-01, 01-02 | Job does not modify source DWG/XLSM/PDF/XLSX/CSV; writes go to a new run folder; hashes recorded | ✓ SATISFIED | Byte-identity tests, hash-guard lock, collect-all validation, path-dedup. REQUIREMENTS.md maps ING-01 → Phase 1. |
| ING-02 | 01-01, 01-02 | Mixed station strings; original display preserved | ✓ SATISFIED | Grammar tests + resolve/Ambiguous/NamedPeg + original field. |
| ING-06 | 01-01, 01-02 | Vietnamese labels and diacritics through ingest | ✓ SATISFIED | `test_vietnamese_preserved`, `ensure_ascii=False`, empty label stays empty. |

**Coverage:** 3/3 requirements satisfied. No orphaned Phase 1 IDs (REQUIREMENTS.md Phase 1 set is exactly ING-01, ING-02, ING-06).

ING-03..ING-05 and later IDs map to Phases 2–7 — not this phase.

### Prohibitions

Judgment-tier items with wired test enforcement (not flagged):

| Statement | Status | Enforcement |
| --------- | ------ | ----------- |
| Never overwrite source files | verified | `test_sources_byte_identical_after_start`; sources opened `rb` only |
| Never auto-resolve Ambiguous stations | verified | `test_start_rejects_ambiguous_station`; resolve must match an interpretation |
| Never copy sources into the run | verified | run dir listing is exactly `run.json` |
| Never re-baseline hashes in an old run | verified | `test_hash_guard_locks_run_on_change` (`sha256` stays original) |
| Never infer a named peg metre value from its label or neighboring stations | verified | `test_named_peg_without_resolve_fails`; NamedPeg metres only from `resolve_station` |

### Decision Coverage

All 16 trackable CONTEXT.md decisions (D-01..D-16) are honored by shipped artifacts (`gsd-tools query check.decision-coverage-verify`: honored 16/16, blocking false).

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_run.py` | ING-01, ING-06 | 23 | 0 | 0 | value / behavioral | PASS |
| `tests/test_station.py` | ING-02 | 12 | 0 | 0 | value | PASS |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0 — expected hashes come from `hashlib.sha256` of known fixture bytes, not from capturing `sha256_file` output into goldens
**Insufficient assertions:** 0

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/run.py` | `_collect_stations` NamedPeg branch | Non-numeric `--resolve-station` metres raise `decimal.InvalidOperation` instead of `StartRunError` | ℹ️ Info | Ambiguous bad metres are collected; NamedPeg `"abc"` is an untested error path. Does not violate must-haves. |
| `src/kcs_core/station.py` / `run.py` | docstrings | Text `float()` | ℹ️ Info | Comments forbidding builtin `float()`; no actual `float()` / `round()` calls. |

No `TBD`/`FIXME`/`XXX`. No skipped tests. No source-write path.

**Anti-patterns:** 2 info, 0 blockers, 0 warnings

### Human Verification Required

None — VALIDATION.md records no manual-only checks. CLI outputs and lock transitions are asserted in pytest plus verifier spot-checks. Not an invented UAT checklist: this phase’s user-visible outcomes are programmatically observed.

## Gaps Summary

**No gaps found.** Phase goal achieved: a KCS run can be started without writing sources, station originals and Vietnamese labels survive in `run.json`, Ambiguous/NamedPeg require explicit resolve, and the hash-guard locks on change.

---

_Verified: 2026-08-28T09:40:59Z_
_Verifier: Claude (gsd-verifier)_
