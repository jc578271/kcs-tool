# Phase 1: Immutable KCS Run - Pattern Map

**Mapped:** 2026-08-27
**Files analyzed:** 9 (all new — greenfield)
**Analogs found:** 0 / 9 (no existing application source, `pyproject.toml`, or tests exist)

## Greenfield Status

This is the **first implementation slice** of the project. There is no `src/`, no `tests/`, no `pyproject.toml`, and no application source anywhere in the repo (verified: repo root contains only `.claude/`, `.git/`, `.planning/`, `templates/`, `.gitignore`). Therefore **no file has a codebase analog**. Every pattern below is sourced from the authoritative planning artifacts:

- `01-RESEARCH.md` — Patterns 1-3 and Common Operations 1-3 (the concrete code to copy)
- `.planning/research/PITFALLS.md` § "Station parsing" (lines 61-72) — the sample-derived station grammar
- `.claude/CLAUDE.md` — locked stdlib conventions (pathlib, hashlib, argparse, json, Decimal, UTF-8)

The planner should treat the RESEARCH.md excerpts reproduced below as the canonical implementation reference, not as "copy from an existing file."

## File Classification

| New File | Role | Data Flow | Closest Analog | Match Quality |
|----------|------|-----------|----------------|---------------|
| `pyproject.toml` | config | n/a | none (greenfield) | no-analog |
| `src/kcs_core/__init__.py` | package init | n/a | none | no-analog |
| `src/kcs_core/run.py` | service | file-I/O + CRUD (manifest write/read) | none | no-analog |
| `src/kcs_core/station.py` | service | transform (string → discriminated result) | none | no-analog |
| `src/kcs_cli/__init__.py` | package init | n/a | none | no-analog |
| `src/kcs_cli/main.py` | controller (CLI driver) | request-response (command → result) | none | no-analog |
| `tests/test_run.py` | test | n/a | none | no-analog |
| `tests/test_station.py` | test | n/a | none | no-analog |
| `tests/fixtures/` | test fixture | n/a | none | no-analog |

## Pattern Assignments

### `src/kcs_core/station.py` (service, transform)

**Analog:** none — greenfield. **Copy from:** `01-RESEARCH.md` Pattern 1 (lines 194-267) + `PITFALLS.md` § Station parsing (lines 61-72).

**Imports pattern** (RESEARCH.md lines 199-202):
```python
import re
from dataclasses import dataclass
from decimal import Decimal
```

**Discriminated result types** (RESEARCH.md lines 214-233) — four frozen dataclasses so the caller can never silently coerce:
```python
@dataclass(frozen=True)
class Station:
    original: str
    metres: Decimal
    canonical_id: str  # str(metres) — shared across spellings (D-12)

@dataclass(frozen=True)
class Ambiguous:
    original: str
    interpretations: list[Station]  # e.g. 30.087 -> [30.087 m, 30087 m]

@dataclass(frozen=True)
class NamedPeg:
    original: str
    label: str  # requires explicit numeric value (D-11)

@dataclass(frozen=True)
class Unparseable:
    original: str
    reason: str
```

**Station grammar** (RESEARCH.md lines 204-209; grammar cross-checked against PITFALLS.md lines 64, 71):
```python
_KM_PLUS    = re.compile(r"^Km\s*(\d+)\s*\+\s*(\d+)([.,]\d+)?$", re.I)
_KM_COMPACT = re.compile(r"^Km\s*(\d{5,6})([.,]\d+)?$", re.I)
_BARE_COMPACT = re.compile(r"^(\d{5,6})([.,]\d+)?$")
_BARE_AMBIG = re.compile(r"^(\d{1,3})([.,]\d+)$")
_BARE_INT   = re.compile(r"^(\d+)$")
_PEG        = re.compile(r"^(\d+)-NC\d+$|^(\d+)-(\d+)$")
```

**Vietnamese comma-decimal normalization** (RESEARCH.md lines 211-212) — never `float()` on station strings:
```python
def _dec(s: str) -> Decimal:
    return Decimal(s.replace(",", "."))  # Vietnamese comma decimal
```

**Core parse dispatch** (RESEARCH.md lines 235-266) — the one hard rule (D-10): bare `30.087` returns `Ambiguous`, never auto-resolved:
```python
def parse_station(text: str) -> Station | Ambiguous | NamedPeg | Unparseable:
    s = text.strip()
    m = _KM_PLUS.match(s)
    if m:
        km, m_part, dec = m.groups()
        metres = _dec(km) * 1000 + _dec(m_part + (dec or ""))
        return Station(s, metres, str(metres))
    m = _KM_COMPACT.match(s)
    if m:
        digits, dec = m.groups()
        metres = _dec(digits + (dec or ""))
        return Station(s, metres, str(metres))
    m = _BARE_COMPACT.match(s)
    if m:
        digits, dec = m.groups()
        metres = _dec(digits + (dec or ""))
        return Station(s, metres, str(metres))
    m = _BARE_AMBIG.match(s)
    if m:
        digits, dec = m.groups()
        decimal_m = _dec(digits + dec)                 # 30.087 m
        compact   = _dec(digits) * 1000 + _dec(dec)    # 30+087 = 30087 m
        return Ambiguous(s, [Station(s, decimal_m, str(decimal_m)),
                             Station(s, compact, str(compact))])
    m = _BARE_INT.match(s)
    if m:
        metres = _dec(m.group(1))
        return Station(s, metres, str(metres))
    m = _PEG.match(s)
    if m:
        return NamedPeg(s, s)
    return Unparseable(s, "no station grammar matched")
```

**Sample inputs to cover** (PITFALLS.md line 64, all present in `templates/`): `Km30+087`, `Km30087`, `Km30+763.93`, `Km30+763,93`, `Km30103.11`, `30763.93`, `30.087` (ambiguous), `30-NC27` (named peg), `30-31` (named peg).

---

### `src/kcs_core/run.py` (service, file-I/O + CRUD)

**Analog:** none — greenfield. **Copy from:** `01-RESEARCH.md` Patterns 2-3 (lines 269-307) + Common Operations 1 & 3 (lines 366-426).

**Imports pattern** (RESEARCH.md lines 275-277, 292-294):
```python
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
```

**Chunked SHA-256 hashing** (RESEARCH.md lines 278-284) — never load the 16 MB DWG whole; read-only `"rb"` open (D-16, source-safety):
```python
def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()
```

**Unique run directory naming** (RESEARCH.md lines 296-307) — `YYYYMMDD-HHMMSS-<slug>` with smallest collision suffix `-2`, `-3`, … so every start is unique (D-04):
```python
def slugify(label: str) -> str:
    s = re.sub(r"[^\w.-]+", "-", label, flags=re.UNICODE).strip("-")
    return s or "run"

def unique_run_dir(root: Path, label: str, now: datetime | None = None) -> Path:
    now = now or datetime.now()
    base = f"{now:%Y%m%d-%H%M%S}-{slugify(label)}"
    candidate, n = root / base, 2
    while candidate.exists():
        candidate, n = root / f"{base}-{n}", n + 1
    return candidate
```

**Run creation + manifest write** (RESEARCH.md lines 403-426) — validate ALL sources first (D-07), dedup by normcase abspath (D-08), record path/size/sha256 only (D-16), `ensure_ascii=False` to keep Vietnamese (ING-06):
```python
def start_run(cwd: Path, sources: list[Path], label: str | None = None,
              stations: list[dict] | None = None) -> Path:
    run_root = cwd / "runs"
    run_root.mkdir(parents=True, exist_ok=True)
    # ... validate all sources (collect every error), dedup by normcase abspath,
    #     hash each, parse stations ...
    run_dir = unique_run_dir(run_root, label or cwd.name)
    run_dir.mkdir(parents=True)
    manifest = {
        "schema_version": 1,
        "run_id": run_dir.name,
        "created_at": datetime.now().astimezone().isoformat(),
        "cwd": str(cwd),
        "label": label or cwd.name,
        "status": "active",
        "sources": [{"path": str(p), "file_type": ext, "role": role,
                     "size": p.stat().st_size, "sha256": sha256_file(p)}
                    for p, role in source_records],
        "stations": stations or [],
    }
    (run_dir / "run.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return run_dir
```

**Hash-guard** (D-13/D-14) — `verify_sources(run_dir)` recomputes sha256 of each recorded path; any mismatch → `status=locked`, refuse further processing. No codebase analog; implement per RESEARCH.md lines 170-174. Never re-baseline a changed hash inside the old run.

**Dedup key** (D-08, Windows case-insensitive): `os.path.normcase(os.path.abspath(p))` — RESEARCH.md line 104. Distinct paths stay distinct even when hashes match.

---

### `src/kcs_cli/main.py` (controller, request-response)

**Analog:** none — greenfield. **Copy from:** `01-RESEARCH.md` Architecture Diagram (lines 150-174) + `argparse` stdlib convention (CLAUDE.md).

**Thin-driver pattern** — CLI entry points stay thin so the same Phase 1 functions can be wrapped by the MCP driver in Phase 6 without a second behavior path (CONTEXT.md line 87). No business logic in the driver; it only parses args and calls `kcs_core.run` / `kcs_core.station`.

**Commands** (RESEARCH.md lines 152, 468): `kcs start --source <path>... [--role] [--label] [--station] [--resolve-station]`, `kcs check --run <id>`, `kcs parse-station <text>`.

**Ambiguity resolution** (D-10, RESEARCH.md lines 460-463): explicit `--resolve-station "30.087=30087"` flag for MVP — non-interactive, replayable, testable. Never auto-pick.

**Entry point** (RESEARCH.md line 520): `[project.scripts] kcs = "kcs_cli.main:main"`.

---

### `pyproject.toml` (config)

**Analog:** none — greenfield. **Copy from:** `01-RESEARCH.md` lines 122-128, 487-492, 520.

- `[project]` — Python `>=3.10,<3.14` (3.12.10 on this machine), `src/` layout.
- `[project.scripts] kcs = "kcs_cli.main:main"`.
- `[tool.pytest.ini_options]` — `pythonpath = ["src"]`, `addopts = ["--import-mode=importlib"]`.
- `[tool.ruff]` — lint + format, one tool.
- Dev deps only: `pytest>=8,<10`, `ruff>=0.16`. **Zero runtime dependencies** (Phase 1 is pure stdlib).

---

### `src/kcs_core/__init__.py` / `src/kcs_cli/__init__.py` (package init)

**Analog:** none — greenfield. Empty package markers (or minimal re-exports of `parse_station` / `start_run`). No pattern to copy; keep minimal.

---

### `tests/test_run.py` (test)

**Analog:** none — greenfield. **Copy from:** `01-RESEARCH.md` Validation Architecture (lines 495-509).

Cover ING-01 + ING-06. Test names and behaviors (RESEARCH.md lines 498-509):
- `test_start_creates_unique_run_dir` — unique dir under `./runs/`
- `test_sources_byte_identical_after_start` — sources unchanged
- `test_manifest_records_path_size_sha256` — no source copy
- `test_validation_reports_all_and_no_run` — all errors, no run (D-07)
- `test_dedup_by_resolved_path` — dedup same path; distinct paths same hash both kept (D-08)
- `test_hash_guard_locks_run_on_change` — D-13/D-14
- `test_renamed_source_requires_new_run` — D-15
- `test_vietnamese_preserved` — Vietnamese path + station verbatim in UTF-8 manifest (ING-06)

Use `tmp_path` fixture (pytest stdlib) for run dirs; write small fixture files for hashing.

---

### `tests/test_station.py` (test)

**Analog:** none — greenfield. **Copy from:** `01-RESEARCH.md` lines 505-508 + Common Operation 2 (lines 380-395).

Cover ING-02. Behaviors:
- `Km30+087`, `Km30087`, `30763.93`, dot/comma decimals → metres
- `test_ambiguous_30_087_flagged` — never auto-resolved (D-10)
- `test_named_peg_requires_value` — `30-NC27` requires explicit value (D-11)
- `test_original_preserved` — original string preserved; canonical identity shared (D-09, D-12)

---

### `tests/fixtures/` (test fixture)

**Analog:** none — greenfield. **Copy from:** `01-RESEARCH.md` line 519.

Small committed files for hashing tests (e.g. a tiny `.csv`, `.txt`). **Do not commit the 16 MB DWG.** Real Vietnamese-path fixtures can be referenced from `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/` for the `test_vietnamese_preserved` case, but hashing tests should use small committed fixtures.

## Shared Patterns

### UTF-8 / Vietnamese preservation (ING-06)
**Source:** CLAUDE.md + RESEARCH.md lines 22, 99, 347.
**Apply to:** `run.py` (manifest write), `station.py` (original strings), `main.py` (CLI output).
- `json.dumps(..., ensure_ascii=False)` + `write_text(..., encoding="utf-8")` for the manifest.
- `PYTHONUTF8=1` on Windows console; never `open()` with cp1252.
- Open with the opaque OS path as given; use an NFC key only for in-memory identity/dedup. Preserve original Unicode verbatim.

### Source immutability (D-13/D-14/D-16)
**Source:** CLAUDE.md + RESEARCH.md lines 23, 356-360.
**Apply to:** `run.py` (all source I/O), later phases.
- Open sources `"rb"` only; all writes land under the run dir.
- `verify_sources` recomputes hashes before every later read; lock on mismatch.
- Store path/size/SHA-256 only — never archive full source copies.

### Decimal, not float (CLAUDE.md)
**Source:** CLAUDE.md + RESEARCH.md lines 21, 314.
**Apply to:** `station.py` (metres), later quantity phases.
- `decimal.Decimal` for station metres; normalize `,` → `.` before construction.
- Never `float()` on station strings; never builtin `round()` or float equality.

### Discriminated result (D-10)
**Source:** RESEARCH.md Pattern 1.
**Apply to:** `station.py`; later phases that read station strings from filenames/sheet cells.
- Return `Station | Ambiguous | NamedPeg | Unparseable` so the caller can never silently coerce an ambiguous or unparseable string.

## No Analog Found

Every file is greenfield — no codebase analog exists for any of them. The planner should use the RESEARCH.md excerpts reproduced above as the implementation reference.

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `pyproject.toml` | config | n/a | No existing project config |
| `src/kcs_core/__init__.py` | package init | n/a | No `src/` tree exists |
| `src/kcs_core/run.py` | service | file-I/O + CRUD | No existing run/service code |
| `src/kcs_core/station.py` | service | transform | No existing parser code |
| `src/kcs_cli/__init__.py` | package init | n/a | No `src/` tree exists |
| `src/kcs_cli/main.py` | controller | request-response | No existing CLI driver |
| `tests/test_run.py` | test | n/a | No tests exist |
| `tests/test_station.py` | test | n/a | No tests exist |
| `tests/fixtures/` | test fixture | n/a | No fixtures exist |

## Metadata

**Analog search scope:** repo root (`D:/cty566/kcs-tool`) — confirmed no `src/`, `tests/`, or `pyproject.toml`; only `.claude/`, `.planning/`, `templates/`, `.gitignore`.
**Files scanned:** repo tree (greenfield — no application source).
**Pattern extraction date:** 2026-08-27
**Pattern sources:** `01-RESEARCH.md` (Patterns 1-3, Common Operations 1-3, Validation Architecture), `.planning/research/PITFALLS.md` § Station parsing (lines 61-72), `.claude/CLAUDE.md` (stdlib conventions), `templates/` (real Vietnamese paths + all five supported extensions).
