# Phase 1: Immutable KCS Run - Research

**Researched:** 2026-08-27
**Domain:** Local filesystem run lifecycle, source immutability, station identity, Vietnamese/UTF-8 preservation
**Confidence:** HIGH

## Summary

Phase 1 is a **pure-stdlib greenfield slice**: create a new run directory under `./runs/`, validate an explicit source list (DWG/XLSM/PDF/XLSX/CSV), record each source's path/size/SHA-256 without copying it, parse mixed Vietnamese station strings into a canonical metre value while preserving the original text, and keep Vietnamese diacritics intact through the manifest. No CAD, no Excel, no geometry, no quantities — those are later phases. The run manifest (`run.json`) and the station parser are the two durable artifacts this phase produces; later phases consume both.

The station parser is the only genuinely novel logic. The grammar is already documented at HIGH confidence from direct sample inspection in `.planning/research/PITFALLS.md` § "Station parsing": `Km30+087`, `Km30087`, `30763.93`, `Km30+763.93`, `Km30+763,93`, `Km30103.11`, cọc `30-NC27`. The one hard rule (D-10) is that a bare `30.087` is **ambiguous** (30.087 m vs `Km30+087` = 30087 m) and must never be guessed — it pauses for explicit confirmation. The parser returns a discriminated result (`Station` / `Ambiguous` / `NamedPeg` / `Unparseable`) so the caller can never silently coerce.

**Primary recommendation:** Build `src/kcs_core/run.py` (run creation, hashing, manifest, hash-guard) and `src/kcs_core/station.py` (station parser) behind a thin `kcs_cli` argparse driver (`kcs start`, `kcs check`, `kcs parse-station`). Add **zero runtime dependencies** — `pathlib`, `hashlib.sha256`, `argparse`, `json`, `datetime`, `re`, `decimal.Decimal` cover everything. Dev deps only: `pytest` (9.0.3 installed) and `ruff`. This matches the locked stack and the "minimum module structure" guidance in CONTEXT.md.

## Project Constraints (from CLAUDE.md)

Directives from `D:/cty566/kcs-tool/.claude/CLAUDE.md` that constrain Phase 1 planning:

- **Python 3.12** (`>=3.10,<3.14`), **uv** for venv/lock, **`src/` layout**.
- **Stdlib for filesystem/hash**: `pathlib`, `hashlib.sha256`, `argparse`, `json`, `csv`, `shutil`, `logging`, `dataclasses`. Do not add packages for these.
- **`decimal.Decimal`** for quantity arithmetic (later phases); do not use builtin `round()` or float equality. Station metres should be `Decimal`, not float.
- **`PYTHONUTF8=1`** on Windows console + Vietnamese paths. Never `open()` with cp1252.
- **Sources are read-only legal/approved artifacts.** New working/output files must live under the run tree, never beside or over the recorded source path.
- **One core behind CLI and MCP** — CLI entry points stay thin so the same Phase 1 functions can be wrapped by the MCP driver in Phase 6 without a second behavior path.
- **pytest 9.x** with `pythonpath = ["src"]`, `addopts = ["--import-mode=importlib"]`.
- **ruff** for lint+format (one tool; skip black/isort/flake8).
- **Do not share AutoCAD MCP's `.venv`** — dedicated `kcs-tool` venv.
- **No web app / FastAPI / Docker / cloud** — local CLI + MCP only.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Run directory and identity
- **D-01:** Create runs beneath `./runs/` in the current working directory. The current working directory—not the source file's parent—is the run root context.
- **D-02:** Name each run directory with a timestamp followed by a human-readable label, for example `20260827-143512-dot13-km30-32`.
- **D-03:** Derive the default label from the current working directory name, with an explicit label override available when needed.
- **D-04:** Every `start` operation creates a new run. It must never reuse, resume, or write into a prior run, even when the source set is identical.

#### Source declaration and validation
- **D-05:** Users explicitly list every source file included in a run. Do not recursively scan the current folder or require a separate manifest input format.
- **D-06:** Infer the broad file type from its extension (`DWG`, `XLSM`, `PDF`, `XLSX`, or `CSV`). A business role such as `drawing` or `k98_template` is optional at run creation.
- **D-07:** Validate the entire source list before finalizing a run. If any requested file is missing, unreadable, or unsupported, report every detected problem and do not create a completed run.
- **D-08:** Deduplicate repeated references to the same resolved path. Preserve distinct paths as distinct source records even when their SHA-256 hashes match.

#### Station identity
- **D-09:** User-facing results show both the exact original station string and its normalized value in metres.
- **D-10:** Never guess an ambiguous station string such as `30.087`. Pause for explicit user confirmation, record the selected interpretation, and do not complete the affected operation until resolved.
- **D-11:** A named peg such as `30-NC27` or `30-31` must be supplied with an explicit numeric station value; never infer its location from the label or neighboring stations.
- **D-12:** Different spellings that normalize to the same metre value share one canonical station identity. Preserve every original spelling together with its source and row/location provenance.

#### Source changes after run creation
- **D-13:** Recompute and compare source hashes before every later step that reads a source.
- **D-14:** If content at the recorded path has a different hash, lock the old run against further processing and require a new run. Never re-baseline the source identity inside the old run.
- **D-15:** A renamed or moved source also requires a new run, even when its content hash is unchanged. The original path is part of source identity; Phase 1 has no relink or automatic hash-search behavior.
- **D-16:** Do not archive full source copies inside the run. Store source path, size, and SHA-256; later phases create only the working copies they specifically require.

### Claude's Discretion
- Exact CLI option names and JSON filenames/schema, provided they implement the decisions above.
- Timestamp timezone notation, slug sanitization, and the smallest collision suffix needed to guarantee that every start creates a unique directory.
- Internal hashing chunk size, temporary-directory mechanics, and error-message formatting.
- Representation of a pending ambiguous-station confirmation, provided it is explicit, persisted, replayable, and never silently resolved.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-01 | User can run a job without modifying source DWG, XLSM, PDF, XLSX, or CSV; all writes go to a new run output folder and source hashes are recorded | D-01..D-08, D-13..D-16. `run.py` creates a unique dir under `./runs/`, validates the explicit source list, records path/size/SHA-256, never copies sources, and exposes a hash-guard that locks the run on any change. |
| ING-02 | User can enter mixed station strings (`Km30+087`, `Km30087`, `30763.93`, comma or dot decimals) and see the original display string preserved in outputs | D-09..D-12. `station.py` parses the sample-derived grammar into a canonical metre value, preserves `original` verbatim, flags `30.087` as ambiguous, requires explicit values for named pegs, and shares one canonical identity across spellings. |
| ING-06 | User can keep Vietnamese labels and diacritics through ingest and dossier export | UTF-8 everywhere (`PYTHONUTF8=1`), opaque OS-path I/O, NFC key only for in-memory identity, original Unicode preserved verbatim in the manifest. |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Run lifecycle (create, manifest, hash-guard) | API/Backend (`kcs_core.run`) | — | Pure filesystem logic; no UI. Later MCP wraps the same functions. |
| Source validation & hashing | API/Backend (`kcs_core.run`) | — | Read-only open, SHA-256, dedup by resolved path. |
| Station identity (parse, canonical, ambiguity) | API/Backend (`kcs_core.station`) | — | Domain logic; one numeric path for CLI/MCP/tests. |
| Vietnamese/UTF-8 preservation | API/Backend (data layer) | — | Opaque path I/O + verbatim original strings in manifest. |
| CLI surface | API/Backend (`kcs_cli`, thin) | — | argparse → core; no business logic in the driver. |
| Filesystem persistence (run dir, manifest) | Database/Storage (filesystem as store) | — | `run.json` is the durable record; no database. |

## Standard Stack

### Core (stdlib only — Phase 1 adds ZERO runtime dependencies)

| Module | Purpose | Why Standard |
|--------|---------|--------------|
| `pathlib.Path` | Run dir creation, source path resolution, manifest I/O | Modern stdlib path API; supersedes `os.path` for new code. |
| `hashlib.sha256` | Source integrity hashing | Collision-resistant, stdlib, no deps. Read in 1 MiB chunks. |
| `argparse` | CLI (`kcs start/check/parse-station`) | Locked in CLAUDE.md; stdlib. |
| `json` | `run.json` manifest read/write | Diffable golden format; `ensure_ascii=False` to keep Vietnamese. |
| `datetime` | Timestamp run naming + ISO 8601 `created_at` | Stdlib. |
| `re` | Station grammar + slug sanitization | Stdlib. |
| `decimal.Decimal` | Station metre values | Locked in CLAUDE.md; avoids float contamination. |
| `dataclasses` | `Station`/`Ambiguous`/`NamedPeg`/`Unparseable` result types | Stdlib, minimal. |
| `os.path.normcase` | Case-insensitive dedup key on Windows | Stdlib. |

### Supporting (dev only)

| Tool | Version | Purpose | When to Use |
|------|---------|---------|-------------|
| pytest | 9.0.3 (installed) / `>=8,<10` | Unit tests | `pythonpath=["src"]`, `--import-mode=importlib`. |
| ruff | 0.16.5 (latest) / `>=0.16` | Lint + format | One tool; skip black/isort/flake8. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| stdlib `hashlib` | `cryptography` / `hashlib.blake2b` | No gain for integrity; SHA-256 is the locked choice. |
| stdlib `argparse` | typer / click | Nice help text, but CLAUDE.md locks argparse. |
| stdlib `json` | yaml / toml | `run.json` is the diffable golden format; no new dep. |
| `decimal.Decimal` | float | Float contamination; CLAUDE.md locks Decimal. |

**Installation:**
```bash
uv init --package kcs-tool
uv add --dev "pytest>=8,<10" "ruff>=0.16"
# Runtime env (User or venv activation)
set PYTHONUTF8=1
```

**Version verification:** `pytest` 9.0.3 confirmed installed (this machine); PyPI latest 9.1.1. `ruff` 0.16.5 confirmed on PyPI (not yet installed — `uv add --dev ruff`). No runtime packages are added in Phase 1.

## Package Legitimacy Audit

> Phase 1 installs **no runtime packages**. The only additions are dev tools `pytest` and `ruff`, both already locked in CLAUDE.md.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pytest | PyPI | 20+ yrs | unknown (seam data gap) | github.com/pytest-dev/pytest | SUS* | Approved — canonical, already locked in CLAUDE.md |
| ruff | PyPI | since 2022 | unknown (seam data gap) | docs.astral.sh/ruff | SUS* | Approved — canonical, already locked in CLAUDE.md |

*The seam returned `SUS` for both solely because it could not fetch weekly-download counts (`unknown-downloads`) and, for ruff, because the latest release date is today (`too-new`). These are **data-gap artifacts, not real signals**: pytest is the de-facto Python test framework and ruff is the Astral linter, both long-established with official repos and both already mandated by CLAUDE.md. No `checkpoint:human-verify` is needed beyond confirming the version at `uv add` time.

**Packages removed due to [SLOP] verdict:** none.
**Packages flagged as suspicious [SUS]:** pytest, ruff — false positives from missing download data; both are the locked dev stack.

## Architecture Patterns

### System Architecture Diagram

```
User / Antigravity
        │  kcs start --source <path>... [--role] [--label] [--station] [--resolve-station]
        ▼
┌────────────────────────────── kcs_cli (thin argparse) ──────────────────────────────┐
│  start_run(cwd, sources, label, stations, resolve)                                  │
└──────────────────────────────────────┬──────────────────────────────────────────────┘
                                       ▼
┌────────────────────────────── kcs_core.run ──────────────────────────────────────────┐
│  1. Resolve run root = cwd / "runs"                                                 │
│  2. Validate ALL sources (exists / is-file / supported ext) → collect every error   │
│  3. Dedup by resolved path (normcase abspath)                                       │
│  4. Hash each source (sha256, 1 MiB chunks) → path, size, sha256                    │
│  5. Parse stations → Station | Ambiguous | NamedPeg | Unparseable                   │
│  6. Create unique run dir (timestamp-label[-N])                                    │
│  7. Write run.json (sources, stations, status=active)                               │
└──────────────────────────────────────┬──────────────────────────────────────────────┘
                                       ▼
                        run.json  (durable manifest, UTF-8)
                                       ▲
┌────────────────────────────── kcs_core.run (hash-guard) ────────────────────────────┐
│  verify_sources(run_dir): recompute sha256 of each recorded path;                  │
│  any mismatch → status=locked, refuse further processing (D-13/D-14)                │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

Trace the primary use case: user lists sources → all validated before any dir is created → hashes recorded → unique run dir created → manifest written. A later step calls `verify_sources` before reading any source; a changed hash locks the run.

### Recommended Project Structure
```
pyproject.toml
src/kcs_core/
├── __init__.py
├── run.py          # run creation, hashing, manifest, hash-guard
└── station.py      # station parser + canonical identity
src/kcs_cli/
├── __init__.py
└── main.py         # argparse: kcs start | check | parse-station
tests/
├── test_run.py
├── test_station.py
└── fixtures/       # small committed files for hashing tests
```

### Pattern 1: Discriminated station parse result
**What:** `parse_station` returns one of four frozen dataclasses so the caller can never silently coerce an ambiguous or unparseable string.
**When to use:** Every station string entering the system (CLI args now; filenames/sheet cells in later phases).
**Example:**
```python
# src/kcs_core/station.py
import re
from dataclasses import dataclass
from decimal import Decimal

_KM_PLUS    = re.compile(r"^Km\s*(\d+)\s*\+\s*(\d+)([.,]\d+)?$", re.I)
_KM_COMPACT = re.compile(r"^Km\s*(\d{5,6})([.,]\d+)?$", re.I)
_BARE_COMPACT = re.compile(r"^(\d{5,6})([.,]\d+)?$")
_BARE_AMBIG = re.compile(r"^(\d{1,3})([.,]\d+)$")
_BARE_INT   = re.compile(r"^(\d+)$")
_PEG        = re.compile(r"^(\d+)-NC\d+$|^(\d+)-(\d+)$")

def _dec(s: str) -> Decimal:
    return Decimal(s.replace(",", "."))  # Vietnamese comma decimal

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

### Pattern 2: Chunked SHA-256 hashing
**What:** Hash a file without loading it whole into memory (the sample DWG is 16 MB).
**When to use:** Every source hash at start and every `verify_sources` call.
**Example:**
```python
# src/kcs_core/run.py
import hashlib
from pathlib import Path

def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()
```

### Pattern 3: Unique run directory naming
**What:** `YYYYMMDD-HHMMSS-<slug>` with a smallest collision suffix `-2`, `-3`, … so every start is unique (D-04).
**When to use:** `start_run` before writing the manifest.
**Example:**
```python
# src/kcs_core/run.py
import re
from datetime import datetime
from pathlib import Path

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

### Anti-Patterns to Avoid
- **Silently coercing an ambiguous station:** `30.087` must never auto-resolve to either 30.087 m or 30087 m. Return `Ambiguous` and require an explicit resolution (D-10).
- **Failing fast on the first bad source:** D-07 requires reporting *every* detected problem, not stopping at the first. Collect all errors, then refuse to create the run.
- **Copying sources into the run:** D-16 forbids archiving full source copies. Store path/size/SHA-256 only.
- **Re-baselining a changed source:** D-14 forbids updating the recorded hash inside an old run. Lock the run and require a new one.
- **Using float for station metres:** `Decimal` only; float equality and `round()` are banned by CLAUDE.md.
- **Normalizing the on-disk path for I/O:** open with the opaque OS path; use an NFC key only for in-memory identity (PITFALLS § Locale/Unicode).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Source integrity hash | Custom checksum | `hashlib.sha256` | Collision-resistant, stdlib, no deps. |
| Run manifest persistence | Database / YAML / pickle | `json` + `pathlib` | Diffable golden format; UTF-8. |
| CLI parsing | Custom arg loop | `argparse` | Stdlib, locked in CLAUDE.md. |
| Path handling | String concatenation | `pathlib.Path` | Cross-platform, resolves, no MAX_PATH foot-guns. |
| Station metre arithmetic | float | `decimal.Decimal` | Avoids `438.18999999999994`-style contamination. |
| Timestamp naming | Manual date math | `datetime` | Stdlib. |

**Key insight:** Phase 1 is deliberately dependency-free. Every problem it solves has a stdlib answer. Adding a package here would violate the locked stack and the "minimum module structure" guidance. The only "hand-rolled" logic that is genuinely new is the station grammar — and that is domain-specific, not a library problem.

## Common Pitfalls

### Pitfall 1: Ambiguous `30.087` silently resolved
**What goes wrong:** A parser that "strips non-digits" or treats the dot as a decimal separator turns `30.087` into 30.087 m, or a compact parser turns it into 30087 m — a 1000× error that looks plausible.
**Why it happens:** The dot is ambiguous: decimal metres vs compact km+m separator. PITFALLS § Station parsing documents this exact trap.
**How to avoid:** Return `Ambiguous` with both interpretations; require an explicit `--resolve-station "30.087=30087"` (or interactive confirm) before the run completes. Never auto-pick.
**Warning signs:** A station value that is ~1000× off the sample range (Km30-32); `30.087` appearing in a manifest with a single metres value.

### Pitfall 2: Vietnamese comma decimal parsed as thousands or locale float
**What goes wrong:** `float("30,087")` throws or becomes 30087 depending on locale; `Km30+763,93` mis-parses.
**Why it happens:** Vietnamese uses comma as decimal in labels/sheet names; the CSV uses dot; compact `30620` is metres, not 30.620 km.
**How to avoid:** Normalize `,` → `.` before `Decimal` construction; never use `float()` on station strings; treat compact 5-6 digit integers as metres.
**Warning signs:** `Decimal("763,93")` raising `InvalidOperation`; a station off by 1000×.

### Pitfall 3: NFC/NFD path mismatch "loses" a file
**What goes wrong:** Matching an NFC-normalized path to an on-disk NFD name (or vice versa) fails to open a real file. The sample date format uses decomposed `ngày`.
**Why it happens:** Windows path lookup and Python string comparison treat NFC/NFD differently.
**How to avoid:** Open with the opaque OS path as given; use a separate NFC key only for in-memory identity/dedup. Preserve the original Unicode verbatim in the manifest.
**Warning signs:** `FileNotFoundError` on a path that visibly exists; dedup failing to collapse two spellings of the same file.

### Pitfall 4: MAX_PATH (260) failure on the real hồ sơ tree
**What goes wrong:** `13 Nghiem thu dot 13 Km30+087-Km32+000\01 Ho so KCS\…` plus Vietnamese names plus `+` exceeds 260 chars; `open()` fails with a misleading `FileNotFoundError`.
**Why it happens:** Win32 MAX_PATH limit; the real template tree is deep.
**How to avoid:** Use `pathlib` (long-path aware on modern Python/Windows), enable `LongPathsEnabled`, or use `\\?\` absolute paths for output. Do not rename source hồ sơ to shorten.
**Warning signs:** Works on a short `C:\kcs\` copy, fails from the real tree.

### Pitfall 5: Writing into a source file
**What goes wrong:** A run step opens a source DWG/XLSM/PDF for write and corrupts an approved legal artifact.
**Why it happens:** Sources are read-only by policy but nothing enforces it.
**How to avoid:** Open sources `"rb"` only; all writes land under the run dir; `verify_sources` recomputes hashes before every later read (D-13) and locks on mismatch (D-14).
**Warning signs:** Source mtime/size changed; hash mismatch on `kcs check`.

## Code Examples

Verified patterns from official sources (stdlib, Python 3.12):

### Common Operation 1: Hash a source file (chunked)
```python
# Source: Python hashlib docs pattern; stdlib
import hashlib
from pathlib import Path

def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()
```

### Common Operation 2: Parse a station and preserve the original
```python
# Source: PITFALLS.md § Station parsing grammar (sample-derived, HIGH)
from kcs_core.station import parse_station, Station, Ambiguous, NamedPeg, Unparseable

for raw in ["Km30+087", "Km30087", "30763.93", "Km30+763,93", "30.087", "30-NC27"]:
    r = parse_station(raw)
    if isinstance(r, Station):
        print(f"{r.original!r} -> {r.metres} m  (canonical {r.canonical_id})")
    elif isinstance(r, Ambiguous):
        print(f"{r.original!r} AMBIGUOUS: " + " | ".join(f"{s.metres} m" for s in r.interpretations))
    elif isinstance(r, NamedPeg):
        print(f"{r.original!r} NAMED PEG: requires explicit numeric value")
    else:
        print(f"{r.original!r} UNPARSEABLE: {r.reason}")
```

### Common Operation 3: Create a run and write the manifest
```python
# Source: D-01..D-08, D-16; stdlib
import json
from pathlib import Path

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

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `os.path` string ops | `pathlib.Path` | Python 3.4+ | Cleaner, long-path aware, no manual join. |
| `float` station arithmetic | `decimal.Decimal` | Locked in CLAUDE.md | No IEEE contamination in identity. |
| Whole-file `read()` + hash | Chunked `hashlib` update | Always | Handles 16 MB DWG without RAM spikes. |
| `openpyxl`/DB for manifest | `json` + `pathlib` | This phase | Diffable golden format, zero deps. |

**Deprecated/outdated:**
- `os.path` string manipulation for new code — use `pathlib.Path`.
- `float()` on station strings — use `Decimal` with explicit `,`→`.` normalization.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | A bare small integer (e.g. `30`) is treated as metres, not ambiguous. D-10 names only `30.087`. | Station parser | If a user means 30 km, value is 1000× off. Low risk in the Km30-32 sample range. |
| A2 | Compact station form is 5-6 digits (2-digit km). PITFALLS notes this breaks at km≥100 or km<10. | Station parser | Future km≥100 stations mis-parse. Fine for Phase 1 sample; revisit when a wider range appears. |
| A3 | `Km` prefix is case-insensitive with optional whitespace. | Station parser | Sample uses `Km`; a lowercase `km` would otherwise fail. Low risk. |
| A4 | Default run label = cwd name; the example `dot13-km30-32` implies an explicit `--label` override. | Run naming | Cosmetic; label is human-readable only. |
| A5 | Timestamp uses local time; ISO 8601 with offset recorded in `created_at`. | Run naming | Timezone ambiguity in audit; low risk for a single-user local tool. |
| A6 | SHA-256 chunk size 1 MiB is fine (correctness unaffected; only performance). | Hashing | None — any chunk size yields the same digest. |
| A7 | `run.json` is the manifest filename; `kcs start/check/parse-station` are the CLI commands. | CLI/schema | Within Claude's discretion; planner may rename. |

## Open Questions

1. **Should the run manifest record user-declared stations in Phase 1?**
   - What we know: ING-02 requires "see the original display string preserved in outputs"; the manifest is the only Phase 1 output.
   - What's unclear: Stations are not yet extracted from files (that is Phase 2+), so they are user-declared via `--station`.
   - Recommendation: Record user-declared stations in `run.json` (original/metres/canonical_id/provenance) to satisfy ING-02 end-to-end. The parser is the durable asset regardless.

2. **Interactive prompt vs explicit `--resolve-station` flag for ambiguity?**
   - What we know: D-10 requires explicit, persisted, replayable, never-silent resolution.
   - What's unclear: Whether the CLI should prompt interactively or require a flag.
   - Recommendation: Explicit `--resolve-station "30.087=30087"` flag for MVP — non-interactive, replayable, testable. Interactive prompting is a later UX nicety.

3. **Is `kcs check` in scope for Phase 1?**
   - What we know: D-13 requires hash recompute before every later step that reads a source; Phase 1 has no such later step yet.
   - What's unclear: Whether to ship a standalone `kcs check` command now.
   - Recommendation: Ship a minimal `kcs check --run <id>` that recomputes hashes and locks on mismatch — it demonstrates the hash-guard (D-13/D-14) and gives Phase 2 a ready-made guard.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Core | ✓ | 3.12.10 | — |
| uv | venv/lock | ✓ | 0.11.28 | — |
| pytest | Tests | ✓ | 9.0.3 (PyPI latest 9.1.1) | — |
| ruff | Lint/format | ✗ | — (PyPI 0.16.5) | `uv add --dev ruff` |
| AutoCAD / Excel | Not needed in Phase 1 | — | — | — |

**Missing dependencies with no fallback:** none — Phase 1 is pure stdlib.
**Missing dependencies with fallback:** ruff — not installed; add as a dev dep via `uv add --dev ruff` (or skip linting this phase; pytest alone is sufficient for the MVP).

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json` — include this section.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.3 (installed) |
| Config file | `pyproject.toml` — `[tool.pytest.ini_options]` `pythonpath=["src"]`, `addopts=["--import-mode=importlib"]` |
| Quick run command | `uv run pytest tests/test_station.py -x` |
| Full suite command | `uv run pytest -x` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ING-01 | start creates a unique run dir under `./runs/` | unit | `pytest tests/test_run.py::test_start_creates_unique_run_dir -x` | ❌ Wave 0 |
| ING-01 | sources stay byte-identical after start | unit | `pytest tests/test_run.py::test_sources_byte_identical_after_start -x` | ❌ Wave 0 |
| ING-01 | manifest records path/size/sha256, no source copy | unit | `pytest tests/test_run.py::test_manifest_records_path_size_sha256 -x` | ❌ Wave 0 |
| ING-01 | missing/unreadable/unsupported source → all errors, no run | unit | `pytest tests/test_run.py::test_validation_reports_all_and_no_run -x` | ❌ Wave 0 |
| ING-01 | dedup same resolved path; distinct paths same hash both kept | unit | `pytest tests/test_run.py::test_dedup_by_resolved_path -x` | ❌ Wave 0 |
| ING-01 | hash-guard locks run on source change (D-13/14) | unit | `pytest tests/test_run.py::test_hash_guard_locks_run_on_change -x` | ❌ Wave 0 |
| ING-01 | renamed source requires new run (D-15) | unit | `pytest tests/test_run.py::test_renamed_source_requires_new_run -x` | ❌ Wave 0 |
| ING-02 | `Km30+087`, `Km30087`, `30763.93`, dot/comma decimals → metres | unit | `pytest tests/test_station.py -x` | ❌ Wave 0 |
| ING-02 | `30.087` flagged ambiguous, never auto-resolved | unit | `pytest tests/test_station.py::test_ambiguous_30_087_flagged -x` | ❌ Wave 0 |
| ING-02 | named peg `30-NC27` requires explicit value | unit | `pytest tests/test_station.py::test_named_peg_requires_value -x` | ❌ Wave 0 |
| ING-02 | original string preserved; canonical identity shared | unit | `pytest tests/test_station.py::test_original_preserved -x` | ❌ Wave 0 |
| ING-06 | Vietnamese path + station preserved verbatim in UTF-8 manifest | unit | `pytest tests/test_run.py::test_vietnamese_preserved -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_station.py -x`
- **Per wave merge:** `uv run pytest -x`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_run.py` — covers ING-01, ING-06 (run creation, hashing, hash-guard, Vietnamese)
- [ ] `tests/test_station.py` — covers ING-02 (all sample station forms, ambiguity, named pegs)
- [ ] `tests/fixtures/` — small committed files (e.g. a tiny `.csv`, `.txt`) for hashing tests; do not commit the 16 MB DWG
- [ ] `pyproject.toml` — pytest config (`pythonpath`, `importlib`), `[project.scripts] kcs = "kcs_cli.main:main"`
- [ ] Dev install: `uv add --dev "pytest>=8,<10" "ruff>=0.16"` — pytest present, ruff missing

## Security Domain

> `security_enforcement` is `true` (ASVS L1, block on high) in `.planning/config.json`.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local single-user tool; no auth. |
| V3 Session Management | no | No sessions. |
| V4 Access Control | partial | Sources opened read-only (`"rb"`); all writes under the run root; hash-guard locks on change. |
| V5 Input Validation | yes | Explicit station parser (reject unparseable, flag ambiguous); source path resolution under `./runs/`; extension allowlist. |
| V6 Cryptography | yes | `hashlib.sha256` for integrity (not encryption); never hand-roll. |

### Known Threat Patterns for {stack}
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Source overwrite/corruption (the primary risk) | Tampering | Read-only open; all writes under run dir; `verify_sources` hash check before every later read; lock on mismatch (D-13/14). |
| Path traversal in output path | Tampering | Resolve output under `./runs/` root; reject paths that escape it. |
| Symlink/redirect on a source path | Tampering | Resolve source paths; verify they are regular files at the expected location. |
| Unicode normalization confusion (NFC/NFD) | Spoofing | Opaque OS-path I/O; NFC key only for in-memory identity. |
| Ambiguous station silently coerced | Tampering | `Ambiguous` result type; explicit resolution required (D-10). |

**Key security note (from PITFALLS § Security):** this is a local engineering tool, not a web app. The real "security" failure is **corrupting legal quantity documents** — source immutability is the security control that matters most in Phase 1.

## Sources

### Primary (HIGH confidence)
- `.planning/phases/01-immutable-kcs-run/01-CONTEXT.md` — locked decisions D-01..D-16, discretion areas, phase boundary.
- `.planning/REQUIREMENTS.md` — ING-01, ING-02, ING-06.
- `.planning/research/PITFALLS.md` — station grammar, locale/Unicode paths, DWG mutations (sample-derived, HIGH).
- `.planning/research/STACK.md` — stdlib facilities, Python 3.12, uv, src/ layout.
- `.claude/CLAUDE.md` — locked stack, host/core boundaries, stdlib rules.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/` — real Vietnamese paths, all five supported extensions (DWG/XLSM/PDF/XLSX/CSV), mixed station spellings in filenames.

### Secondary (MEDIUM confidence)
- Python stdlib docs (hashlib, pathlib, argparse, json, decimal, datetime) — well-established patterns; not re-fetched this session.

### Tertiary (LOW confidence)
- WebSearch for NFC/NFD Windows handling and SHA-256 chunking returned no results (search providers disabled in config); findings rest on PITFALLS.md (sample-derived HIGH) and stdlib knowledge.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — pure stdlib, locked in CLAUDE.md; versions verified on this machine.
- Architecture: HIGH — run lifecycle and station parser follow locked decisions D-01..D-16 directly.
- Pitfalls: HIGH — station/locale/source-safety traps are sample-derived in PITFALLS.md.

**Research date:** 2026-08-27
**Valid until:** 2026-09-26 (30 days — stable stdlib domain)
