# Phase 2: Golden AEA Quantities - Pattern Map

**Mapped:** 2026-08-28
**Files analyzed:** 11 (4 new core modules, 1 modified CLI, 3 new tests, 2 golden fixtures, 1 modified pyproject)
**Analogs found:** 9 / 11 (only `golden.py` and the golden JSON fixtures have no codebase analog)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/tabular.py` (NEW) | service | file-I/O + transform (CSV/XLSX → normalized table) | `src/kcs_core/run.py` | role-match (same validate-everything, aggregate-errors, Decimal, source-hash-guard flow) |
| `src/kcs_core/calc.py` (NEW) | service | transform (pure Decimal AEA math) | `src/kcs_core/station.py` | role-match (Decimal transform; reuses `parse_station` canonical metres) |
| `src/kcs_core/golden.py` (NEW) | config/service | transform (versioned profile quantization) | `src/kcs_core/station.py` | partial (Decimal/quantize pattern only; profile has no existing analog) |
| `src/kcs_core/result.py` (NEW) | model/utility | transform (Decimal→str JSON serde) | `src/kcs_core/run.py` | role-match (manifest dict + `json.dumps(ensure_ascii=False)` Decimal-as-str) |
| `src/kcs_cli/main.py` (MODIFY) | controller | request-response | `src/kcs_cli/main.py` (self) | exact (add `ingest`/`volume` subcommands to existing `build_parser`/`args.func`) |
| `pyproject.toml` (MODIFY) | config | n/a | `pyproject.toml` (self) | exact (add `openpyxl` runtime dep) |
| `tests/test_tabular.py` (NEW) | test | n/a | `tests/test_run.py` | exact (tmp_path, pytest.raises, Decimal/json asserts) |
| `tests/test_calc.py` (NEW) | test | n/a | `tests/test_station.py` | exact (small direct-style exact-Decimal asserts) |
| `tests/test_golden.py` (NEW) | test | n/a | `tests/test_run.py` | role-match (JSON fixture load + exact assert, no host) |
| `tests/golden/k95_km30620_km30800.json` (NEW) | test fixture | n/a | none | no-analog |
| `tests/golden/k98_km30087_km30220.json` (NEW) | test fixture | n/a | none | no-analog |

## Pattern Assignments

### `src/kcs_core/tabular.py` (service, file-I/O + transform)

**Analog:** `src/kcs_core/run.py` — same file-I/O, same "validate everything, aggregate all errors, never produce a partial result" contract, same source-hash guard. `tabular.py` adds CSV/XLSX read + user mapping.

**Imports pattern** (run.py lines 6-14 — swap in `csv` and `openpyxl`):
```python
import csv
import json
from decimal import Decimal
from pathlib import Path

import openpyxl

from kcs_core.run import verify_sources, StartRunError
from kcs_core.station import Ambiguous, NamedPeg, Station, parse_station
```

**Aggregated-error exception** (run.py lines 20-23 — copy verbatim, rename): the whole phase's contract is D-04 "never compute a partial table":
```python
class IngestError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```

**Comma-to-dot Decimal helper** (run.py lines 72-74 — copy verbatim): never `float()` on source strings. Add the area coercion from RESEARCH.md lines 243-255:
```python
def _metres(value: str) -> Decimal:
    """Comma-to-dot then Decimal; never builtin float()."""
    return Decimal(value.replace(",", "."))
```

**D-03 cached XLSX read** (RESEARCH.md lines 243-255 — no codebase analog; openpyxl is new at runtime):
```python
wb = openpyxl.load_workbook(path, data_only=True, keep_vba=True)  # cached numbers
ws = wb[sheet]
value = ws.cell(row=r, column=col).value
if value is None or not isinstance(value, (int, float)):
    raise IngestError(f"{sheet}!{cell}: non-numeric cached result")  # D-03, D-11
area = Decimal(str(value))  # never float arithmetic
```

**Validate-all-before-create flow** (run.py lines 128-138 — copy the shape): collect every row/station/area error into `errors: list[str]`, raise only at the end, never emit a partial table:
```python
errors: list[str] = []
rows = _read_rows(path, sheet, station_col, area_cols, errors)   # D-01..D-04
normalized = _normalize(rows, errors)                             # sort, coalesce dups (D-04)
if errors:
    raise IngestError(errors)
# only on zero errors: normalize via parse_station, then emit table
```

**Source-hash guard before read** (run.py lines 173-206): `verify_sources(run_dir)` must be called and must return `"active"` before opening any tabular source; a `"locked"` run refuses to ingest (Phase 1 contract, CONTEXT.md line 93).

---

### `src/kcs_core/calc.py` (service, transform)

**Analog:** `src/kcs_core/station.py` — pure Decimal transform over the canonical station identity. Reuse `parse_station`/`Station` for the station axis (D-08); do NOT fork a second parser.

**Imports pattern** (station.py lines 14-16 + AEA code from RESEARCH.md lines 257-272):
```python
from dataclasses import dataclass
from decimal import Decimal

from kcs_core.station import Station, parse_station
```

**AEA interval computation** (RESEARCH.md lines 257-272 — no codebase analog; verbatim from golden `dtich G27=(D26+D27)/2*C27`):
```python
def interval_volumes(stations: list[tuple[Decimal, Decimal]]):
    """stations = sorted (metres, area) pairs. Returns list of (from, to, L, a1, a2, V)."""
    vols = []
    for i in range(1, len(stations)):
        m1, a1 = stations[i - 1]
        m2, a2 = stations[i]
        L = m2 - m1                       # actual station difference (D-08), never a 20 m grid
        V = L * (a1 + a2) / 2             # full precision (D-14)
        vols.append((m1, m2, L, a1, a2, V))
    return vols
# first station has no prior partner -> volume 0 (golden G26=0, KL I13=0)
```

**Off-cọc interpolation** (D-05..D-07) — full-precision `Decimal` ratio; no codebase analog, verify by hand-computed unit tests (RESEARCH.md Open Question 2):
```python
t = (bound - left_metres) / (right_metres - left_metres)  # full precision Decimal
area = left_area + t * (right_area - left_area)            # full precision (D-07)
```

**Closed-range filter + no extrapolation** (D-06, D-08): require `start < end`; if a bound lies outside the covered station domain, fail with the missing boundary and available domain — do not auto-swap and do not extrapolate.

---

### `src/kcs_core/golden.py` (config/service, transform)

**Analog:** partial — no versioned-profile analog exists. Copy the **Decimal + `ROUND_HALF_UP` quantization** convention from `station.py` (`_dec` lines 51-53, `Decimal` fields). The profile itself is a new pattern; RESEARCH.md lines 275-292 is the implementation reference.

**Versioned GoldenProfile** (RESEARCH.md lines 275-292 — verbatim):
```python
from decimal import Decimal, ROUND_HALF_UP

class GoldenProfile:
    """v1 derived from K95/K98 golden: 2 dp, Excel ROUND (half-away-from-zero)."""
    version = "v1"
    places = Decimal("0.01")

    def round_report(self, value: Decimal) -> Decimal:
        return value.quantize(self.places, rounding=ROUND_HALF_UP)

profile = GoldenProfile()
total = sum(vols)                                # full-precision Decimal sum (D-14)
displayed_total = profile.round_report(total)    # e.g. Decimal("73484.24")
# Compare str(displayed_total) == golden fixture "73484.24" (exact, D-16)
```
**Key rule (D-13/D-14/D-16):** quantize ONLY at a report cell via `round_report()`; intervals and sums stay full precision. Never round per-interval before summing. Never use `math.isclose` or builtin `round()`.

---

### `src/kcs_core/result.py` (model/utility, transform)

**Analog:** `src/kcs_core/run.py` — the manifest dict + `json.dumps(...)` pattern with `Decimal` already stored as strings.

**Decimal-as-str serialization** (run.py lines 140-166, 167-169 — copy the shape; result dataclasses store `Decimal` and serialize `str(...)`):
```python
import json
from dataclasses import dataclass
from decimal import Decimal

@dataclass
class IntervalResult:
    from_m: Decimal
    to_m: Decimal
    length: Decimal
    a1: Decimal
    a2: Decimal
    volume: Decimal

# serialize:
(run_dir / "volume.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
```
- Every `Decimal` survives as a string in JSON (D-14, RESEARCH.md line 148).
- `ensure_ascii=False` preserves Vietnamese headers/sheets (ING-06, run.py line 168).
- Result + provenance + `profile_version: "v1"` (D-15) live under the Phase 1 run tree (`runs/<id>/`).

---

### `src/kcs_cli/main.py` (controller, request-response) — MODIFY

**Analog:** itself — `main.py` lines 67-115. Add `ingest` and `volume` subcommands following the existing `build_parser()` / `args.func` thin-wrapper pattern (CONTEXT.md line 95). Exact names are discretion; keep them thin.

**Existing subcommand pattern** (main.py lines 67-92 — copy the shape for two new subparsers):
```python
p_start = sub.add_parser("start", help="start a new immutable run")
p_start.add_argument("--source", action="append", required=True, type=Path)
p_start.set_defaults(func=_cmd_start)
```

**Handler pattern** (main.py lines 12-34 — copy the `try/except` + stderr-print + non-zero exit shape):
```python
def _cmd_volume(args: argparse.Namespace) -> int:
    try:
        # delegate ALL parsing + math to kcs_core.calc / kcs_core.tabular
        result = compute_aea(ingest_tabular(...), args.start, args.end)
    except (StartRunError, IngestError) as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(result)  # or write result JSON under run tree
    return 0
```
**Do not put business logic in the CLI** (CONTEXT.md line 87): it only converts args and prints results/errors.

**UTF-8 reconfigure** (main.py lines 95-108) is already in place and covers new subcommands — no change needed.

---

### `pyproject.toml` (config) — MODIFY

**Analog:** itself. Move `openpyxl` from "inspected" to "imported at runtime" (RESEARCH.md lines 96-99):
```toml
dependencies = ["openpyxl>=3.1.5,<4"]
```
Install via `uv add "openpyxl>=3.1.5,<4"` (RESEARCH.md line 98). No other new runtime dependency. `[tool.pytest.ini_options]` (`pythonpath=["src"]`, `--import-mode=importlib`) is already correct for the new tests — no change.

---

### `tests/test_tabular.py` (test)

**Analog:** `tests/test_run.py` — same `tmp_path` fixtures, `pytest.raises(StartRunError)`, JSON-load asserts. Cover ING-04 (D-03, D-04).
- `test_xlsx_cached_value_read` — `openpyxl.load_workbook(tmp, data_only=True)`; missing/non-numeric cell raises `IngestError` (D-03).
- `test_blank_rows_ignored_and_sorted` — valid rows sorted by canonical metres (D-04).
- `test_duplicate_agreeing_coalesced` — duplicates coalesce when all selected areas agree, provenance retained (D-04).
- `test_conflicting_duplicate_fails_whole` — `pytest.raises(IngestError)`, `len(e.value.errors) >= N`, no partial table (D-04).
- `test_hash_guard_locks_before_read` — `verify_sources` `"locked"` blocks ingest (Phase 1 contract).
- `test_vietnamese_preserved` — header/sheet preserved verbatim (ING-06).

### `tests/test_calc.py` (test)

**Analog:** `tests/test_station.py` — small direct-style exact-`Decimal` asserts (lines 1-9). Cover QTY-01, QTY-02 (D-05..D-09, D-14).
- `test_aea_equal_spacing` — `V = L*(A1+A2)/2` exact Decimal (golden `G27=14170.5`).
- `test_aea_unequal_spacing` — `L = metres[i]-metres[i-1]`; K95 `3.93`/`16.07`, K98 `13`/`3.11`/`16.89` (QTY-01).
- `test_extra_peg_splits_interval` — `30763.93` kept first-class (Pitfall 3).
- `test_first_station_volume_zero` — degenerate `A/2*L = 0` (Pitfall 4).
- `test_interpolation_off_coc` — hand-computed expected for `Km30+635` between `30620→30640` (D-05..D-07, Open Question 2).
- `test_no_extrapolation` — out-of-domain bound fails, reports missing boundary + domain (D-06).
- `test_reversed_bounds_rejected` — `start >= end` fails, no auto-swap (D-08).

### `tests/test_golden.py` (test)

**Analog:** `tests/test_run.py` — load committed JSON, exact string compare, no host at runtime. Cover QTY-03 (D-13, D-15, D-16).
- `test_k95_total` — `GoldenProfile().round_report(sum(full_precision_intervals))` string == fixture `"73484.24"` (RESEARCH.md lines 287-292).
- `test_k95_per_interval_displayed` — each interval quantized to 2 dp matches fixture (Open Question 1 recommendation).
- `test_k98_total` — includes `13`/`3.11`/`16.89` intervals + extra pegs `30103.11` etc.
- `test_profile_v1_locked` — profile version is `"v1"`, 2 dp, `ROUND_HALF_UP`; cannot choose alternate ad hoc (D-15).
- `test_round_half_up_tie` — synthetic `.xx5` rounds up, matching Excel ROUND (Open Question 3, documented as inferred not golden).

### `tests/golden/*.json` (test fixture)

**Analog:** none — new. Generate once via openpyxl from the golden workbooks, commit compact quantized JSON (RESEARCH.md lines 373-377). Tests must NOT require Excel/AutoCAD/binary workbooks at runtime (CONTEXT.md line 96).
- `k95_km30620_km30800.json` — areas (Lýtrinh O), interval vols (dtich G displayed), total (G77 displayed `"73484.24"`).
- `k98_km30087_km30220.json` — station list incl. extra pegs, interval lengths `13/3.11/16.89`.

## Shared Patterns

### Validate-everything, fail-closed, never partial (D-04, D-11)
**Source:** `run.py` lines 20-23, 128-138 (`StartRunError`, `errors: list[str]`, raise only at end).
**Apply to:** `tabular.py` (ingest), `calc.py` (range/interpolation), CLI handlers.
Aggregate ALL detected row/station/area/range errors; raise once with the full list; never create artifacts or compute a partial table. A missing/non-numeric area is an import error, never a coerced 0 (D-03, D-11).

### Decimal, never float (D-14)
**Source:** `station.py` lines 51-53 (`_dec`), `run.py` lines 72-74 (`_metres`), RESEARCH.md lines 257-292.
**Apply to:** every module. `Decimal.quantize(places, rounding=ROUND_HALF_UP)` reproduces Excel `ROUND`; keep intervals/sums full precision; serialize `str(Decimal)`; never builtin `round()` (banker's) or float equality.

### Source immutability + hash guard (Phase 1 contract)
**Source:** `run.py` lines 173-206 (`verify_sources`), lines 140-166 (manifest records path/size/sha256).
**Apply to:** `tabular.py` (call `verify_sources` before any source open), `result.py` (write only under the run tree). Sources stay read-only; `data_only=True` + `keep_vba=True` cached read, never `save()`.

### UTF-8 / Vietnamese preservation (ING-06)
**Source:** `run.py` lines 167-169 (`ensure_ascii=False` + `encoding="utf-8"`), `main.py` lines 95-108 (`_reconfigure_utf8`).
**Apply to:** `result.py` (JSON write), `tabular.py` (sheet/header provenance), CLI output. Keep original headers/sheets/station text verbatim; `Decimal` serialized as strings.

### Golden profile is the ONLY quantization (D-13, D-15, D-16)
**Source:** RESEARCH.md lines 179-186, 275-292.
**Apply to:** `calc.py` (outputs full precision), `result.py` (records `profile_version`), `test_golden.py` (compares quantized value to displayed fixture string). Never compare to raw cached float (`73484.23815000006`); quantize to 2 dp and compare to displayed `"73484.24"`.

## No Analog Found

Files with no close codebase match (planner should use RESEARCH.md patterns instead):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/kcs_core/golden.py` | config/service | transform | No existing versioned-profile/config abstraction in the codebase; the only precedent is RESEARCH.md's `GoldenProfile` example (lines 275-292) |
| `tests/golden/k95_km30620_km30800.json` | test fixture | n/a | Golden fixtures are generated once from the binary workbooks and committed; no committed fixture precedent exists |
| `tests/golden/k98_km30087_km30220.json` | test fixture | n/a | same as above |

## Metadata

**Analog search scope:** `D:/cty566/kcs-tool/src/` (kcs_core, kcs_cli), `D:/cty566/kcs-tool/tests/`, `pyproject.toml`. No CAD/Excel/MCP code exists — Phase 2 is headless.
**Files scanned:** 7 source files (`station.py`, `run.py`, `main.py`, both `__init__.py`), 3 test files (`test_run.py`, `test_station.py`, `test_cli.py`), `tests/fixtures/tiny.csv`, `pyproject.toml`.
**Pattern extraction date:** 2026-08-28
**Pattern sources:** `src/kcs_core/run.py`, `src/kcs_core/station.py`, `src/kcs_cli/main.py`, `tests/test_run.py`, `tests/test_station.py`, `tests/test_cli.py` (Phase 1 analogs); `02-RESEARCH.md` (AEA method, GoldenProfile, openpyxl cached read, golden fixtures); `02-CONTEXT.md` (D-01..D-16 decisions).
