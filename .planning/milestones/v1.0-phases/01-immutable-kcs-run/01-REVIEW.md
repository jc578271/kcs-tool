---
phase: 01-immutable-kcs-run
reviewed: 2026-08-28T09:33:24Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - .gitignore
  - pyproject.toml
  - src/kcs_cli/__init__.py
  - src/kcs_cli/main.py
  - src/kcs_core/__init__.py
  - src/kcs_core/run.py
  - src/kcs_core/station.py
  - tests/fixtures/tiny.csv
  - tests/test_run.py
  - tests/test_station.py
findings:
  critical: 0
  warning: 7
  info: 3
  total: 10
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-08-28T09:33:24Z
**Depth:** standard
**Files Reviewed:** 10
**Status:** issues_found

## Summary

Walking skeleton is intact on the paths the tests cover: sources are opened `"rb"` only, `run.json` is UTF-8 with `ensure_ascii=False`, Ambiguous `30.087` is not auto-resolved, hashes are not re-baselined on lock, and `Km30+087` / `Km30087` share `canonical_id` `"30087"`. No source-file write or silent station coercion was found.

The defects are off the golden-path tests. They hit D-12 identity, D-07 validate-then-create, `kcs check` run-root resolution (including `..` fallback), NamedPeg metre validation, `start_run`'s `cwd` vs process cwd, Windows trailing-dot directory names, and cp1252 stdout — all on the Windows + Vietnamese surface this tool is built for.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: canonical_id does not normalize equal metre values (D-12)

**File:** `src/kcs_core/station.py:62-63`
**Issue:** `canonical_id` is `str(metres)`. `Decimal` keeps trailing zeros, so spellings that are the same chainage do not share an id:

- `parse_station("Km30+087")` → `canonical_id == "30087"`
- `parse_station("Km30+087.00")` / `"Km30+087,00"` → `canonical_id == "30087.00"`
- `parse_station("Km30087")` → `"30087"`

Reproduced: those ids are not equal. PITFALLS and the Excel `"Km"#"+"000.00` format emit `.00`. Later grouping by `canonical_id` will split one station. NamedPeg `--resolve-station 30-NC27=30087.00` has the same split.

**Fix:** One formatter used everywhere `canonical_id` is assigned (parser and resolve paths):

```python
def canonical_id(metres: Decimal) -> str:
    s = format(metres, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s or "0"
```

Do not use `Decimal.normalize()` — `str(Decimal("30087.00").normalize())` is `"3.0087E+4"`.

### WR-02: Hashing happens after mkdir; unreadable sources are not validation errors (D-07)

**File:** `src/kcs_core/run.py:48-69` and `src/kcs_core/run.py:131-155`
**Issue:** D-07 and `start_run`'s docstring require collecting every problem, then creating the directory. `_collect_sources` only checks `is_file()` and suffix. `path.stat()` / `sha256_file(path)` run inside the manifest comprehension **after** `run_dir.mkdir`. A `PermissionError` (Excel/AutoCAD lock, ACL) raises with a new empty `runs/<id>/` and no `run.json`. Unreadable files never appear in `StartRunError.errors`.

**Fix:** Hash during collection; mkdir only after `errors` is empty:

```python
# in _collect_sources, after suffix check:
try:
    size = path.stat().st_size
    digest = sha256_file(path)
except OSError as e:
    errors.append(f"unreadable: {path} ({e})")
    continue
records.append((path, suffix.upper(), size, digest))
```

Use the precomputed size/digest in the manifest. Do not call `sha256_file` after `mkdir`.

### WR-03: `kcs check --run` resolves any existing path first; fallback can leave `./runs/`

**File:** `src/kcs_cli/main.py:53-57`
**Issue:** Logic is “if `Path(args.run)` exists, use it; else `cwd/runs/<arg>`”. Two failures:

1. **Wrong run.** A cwd directory whose name equals `run_id` is preferred over `runs/<run_id>`. Reproduced: decoy `cwd/<run_id>/run.json` was locked; the real `runs/<run_id>` stayed `active`.
2. **Write escape.** `verify_sources` mutates `run.json`. `--run ..\..\other` (exists) writes there. `--run ..\..\other` (missing) becomes `cwd/runs/../../other`, which is outside `./runs/`.

D-13 intended “run dir path or run_id under cwd/runs/”, not “any existing relative path wins”.

**Fix:**

```python
def _resolve_run_dir(arg: str, cwd: Path) -> Path:
    p = Path(arg)
    if p.is_absolute() or len(p.parts) > 1:
        return p
    under = cwd / "runs" / arg
    return under if under.exists() else p
```

Reject `..` in `p.parts` for the relative-id case. Keep writes inside the chosen run directory only.

### WR-04: NamedPeg metres are unvalidated; `Decimal()` can crash or store non-quantities

**File:** `src/kcs_core/run.py:72-74` and `src/kcs_core/run.py:104-112`
**Issue:** Ambiguous resolve requires `str(interp.metres) == metres_str` (safe). NamedPeg calls `_metres()` with no guard:

- `--resolve-station 30-NC27=Infinity` / `NaN` / `-1` / `1e5` become `Station` values (`Infinity`, `NaN`, `-1`, `1E+5`).
- `--resolve-station 30-NC27=abc` or empty value raises `decimal.InvalidOperation` — not `StartRunError` — so the CLI prints a traceback.

CLI `except StartRunError` does not catch this (main.py:20-32).

**Fix:**

```python
def _metres(value: str) -> Decimal:
    try:
        metres = Decimal(value.replace(",", "."))
    except InvalidOperation as e:
        raise ValueError(f"invalid metres: {value}") from e
    if not metres.is_finite() or metres < 0:
        raise ValueError(f"invalid metres: {value}")
    return metres
```

In `_collect_stations`, catch `ValueError` and `errors.append(...)`. Optionally require NamedPeg metres to match the same `canonical_id()` as unambiguous stations so `30087.00` and `30087` share identity (WR-01).

### WR-05: `start_run(cwd, ...)` does not resolve relative sources against `cwd`

**File:** `src/kcs_core/run.py:55-63` and `src/kcs_core/run.py:118-135`
**Issue:** Dedup uses `os.path.abspath(str(p))` (process cwd). `is_file()` / `sha256_file` / `path.resolve()` also use process cwd. The `cwd` argument is only the run root and default label.

Reproduced: `start_run(proj, [Path("tiny.csv")])` while process cwd is `other/` recorded `other/tiny.csv` under `proj/runs`. Same call with process cwd `proj/` failed `not a file: tiny.csv`.

CLI is consistent today (`Path.cwd()` is both). Phase 6 MCP wrapping the same function with a client cwd will hash the wrong file or miss sources.

**Fix:**

```python
path = p if p.is_absolute() else (cwd / p)
key = os.path.normcase(os.path.abspath(str(path)))
```

Pass `cwd` into `_collect_sources`. Store `str(path.resolve())` as now.

### WR-06: Windows strips trailing dots from run directory names; manifest `run_id` does not

**File:** `src/kcs_core/run.py:34-45` and `src/kcs_core/run.py:137-142`
**Issue:** `slugify` keeps `.` (`[^\w.-]+`). Label `test.` yields candidate `YYYYMMDD-HHMMSS-test.`. On this machine: `mkdir` succeeded, `listdir` showed `YYYYMMDD-HHMMSS-test` (dot stripped), `run.json` `run_id` was still `'...-test.'`. Win32 treats `foo.` as `foo`, so `exists()` lies. Two labels that differ only by a trailing dot can collide or disagree with `run_id`.

`slugify("..")` is `".."`; the timestamp prefix keeps it under `runs/`, so this is not `../` traversal — it is a Windows name bug.

**Fix:** Strip trailing dots/spaces after slugify; map empty / `.` / `..` to `run`:

```python
def slugify(label: str) -> str:
    s = re.sub(r"[^\w.-]+", "-", label, flags=re.UNICODE).strip("-.")
    s = s.rstrip(" .")
    if s in {"", ".", ".."}:
        return "run"
    return s
```

### WR-07: CLI prints Unicode without forcing UTF-8 stdout (ING-06)

**File:** `src/kcs_cli/main.py:33` and `src/kcs_cli/main.py:40-49`
**Issue:** `slugify` keeps Vietnamese letters (`\w` + `re.UNICODE`), so `--label "ca đắp K95 đợt 13"` creates `runs/<ts>-ca-đắp-K95-đợt-13`. `print(str(run_dir))` then raises `UnicodeEncodeError` on cp1252 (confirmed without `PYTHONUTF8`). `start_run` already succeeded; the process dies after the write. User sees failure, retries, and gets extra runs. CLAUDE.md already records this console crash.

**Fix:** At the top of `main()`:

```python
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")
```

`run.json` encoding is already correct; this is the CLI surface.

## Info

### IN-01: Bare plus form from PITFALLS is Unparseable

**File:** `src/kcs_core/station.py:18-23`
**Issue:** PITFALLS lists `30+087` and `30+087.00`. Grammar only accepts plus with a `Km` prefix, so both return `Unparseable`. Phase 1 must-haves did not include bare plus; later filename/sheet ingest will hit it.

**Fix:** When ingest starts parsing those strings, add `^\d+\s*\+\s*\d+([.,]\d+)?$` in the same order as `Km-plus`, or keep Unparseable and require `Km`.

### IN-02: Peg `NC` is case-sensitive; `Km` is not

**File:** `src/kcs_core/station.py:18` vs `src/kcs_core/station.py:23`
**Issue:** `_KM_PLUS` / `_KM_COMPACT` use `re.I`. `_PEG` does not. `30-NC27` is `NamedPeg`; `30-nc27` is `Unparseable`.

**Fix:** Compile `_PEG` with `re.I`, or document that `NC` must be uppercase.

### IN-03: Provenance always records `--station`

**File:** `src/kcs_core/run.py:162`
**Issue:** A station completed via `--resolve-station` still gets `provenance.ref == "--station"`. Metres are stored, so replay is possible, but the confirmation path is not in the audit record D-10 asked to persist.

**Fix:** Set `ref` to `--resolve-station` when the value came from the resolve map.

---

_Reviewed: 2026-08-28T09:33:24Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
