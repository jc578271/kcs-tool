# Phase 3: Confirmed DWG Geometry - Pattern Map

**Mapped:** 2026-08-30
**Files analyzed:** 11 new/modified
**Analogs found:** 11 / 11

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/cad.py` (NEW) | parser/service | file-I/O → transform | `src/kcs_core/tabular.py` (ingest) + `result.py` `_to_dict` | role-match |
| `src/kcs_core/profile.py` (NEW) | model/state-machine | config/state (persisted) | `src/kcs_core/run.py` (manifest json under run) | role-match |
| `src/kcs_core/geometry.py` (NEW) | service/engine | transform (node/polygonize) | `src/kcs_core/calc.py` (`compute_aea`) | role-match |
| `src/kcs_core/area.py` (NEW) | service | transform → CRUD (per-kind areas) | `src/kcs_core/calc.py` + `result.py` writers | role-match |
| `src/kcs_cli/main.py` (MODIFY) | controller | request-response | `src/kcs_cli/main.py` (existing handlers) | exact |
| `src/kcs_core/result.py` (MODIFY) | utility | file-I/O (JSON write) | `src/kcs_core/result.py` (extension) | exact |
| `pyproject.toml` (MODIFY) | config | n/a | `pyproject.toml` (deps list) | exact |
| `tests/test_cad.py` (NEW) | test | — | `tests/test_calc.py` (fixture + tmp_path helper) | role-match |
| `tests/test_profile.py` (NEW) | test | — | `tests/test_run.py` (manifest/state asserts) | role-match |
| `tests/test_geometry.py` (NEW) | test | — | `tests/test_calc.py` (validate-all + raises) | role-match |
| `tests/test_area.py` (NEW) | test | — | `tests/test_calc.py` (Decimal asserts + exceptions) | role-match |

**Modify-note:** `result.py` extension is additive only (new dataclasses in `_to_dict`); existing branches and `write_volume`/`load_tabular` stay untouched so Phase 2 consumers hold.

---

## Pattern Assignments

### `src/kcs_core/cad.py` (parser/service, file-I/O → transform)

**Analog:** `src/kcs_core/tabular.py` (ingest validates-then-builds records) and `src/kcs_core/result.py` `_to_dict`

`cad.parse_dxf(dxf_path)` should follow the "validate everything first, then build a record list" shape used across the core. DXF is a file input like tabular's CSV/XLSX; ezdxf reads it headless (no AutoCAD). Emit a plain dataclass IR (not shapely here — cad only reads CAD structure); area lives in geometry/area.

**Imports pattern** (`src/kcs_core/run.py:6-14` — core modules import siblings by package name; stdlib first):
```python
import ezdxf
from dataclasses import dataclass, field
from kcs_core.station import parse_station          # reuse, never a CAD station parser
```

**Validate-all-first record build** (`src/kcs_core/run.py:48-69` — `_collect_sources` collects errors then returns records):
```python
def _collect_source_records(path, errors):
    if not path.is_file():
        errors.append(f"not a file: {path}")
        return []
    # ... filter entities, collect records; append to errors, never raise mid-scan
```

**Unit census before any geometry** (`03-RESEARCH.md` Code Example; `$INSUNITS` never `msp.units`, which is always 0):
```python
doc = ezdxf.readfile(work_dxf)                 # DXF only; DWG comes via AutoCAD MCP
insunits = doc.header['$INSUNITS']             # InsertUnits; 6 = meters
msp = doc.modelspace()
for e in msp:
    if e.dxftype() not in ("LWPOLYLINE", "POLYLINE", "LINE"):
        continue
    rec = {"handle": e.dxf.handle, "layer": e.dxf.layer, "aci": e.dxf.color,
           "closed": getattr(e, "closed", None)}
    if e.dxftype() == "LWPOLYLINE":
        rec["xyb"] = [tuple(p[:3]) for p in e.get_points("xyb")]  # bulge honored
```

**Bulge handling** (Pitfall 2 — `get_points("xy")` drops arcs; use `xyb` and/or `virtual_entities()` for LINE/ARC primitives honoring bulge). Gate the emit behind a `confirmation`/provenance record carrying `source_handle`, `source_layer`, `confidence` — mirroring how `result.py` records `provenance` on every row.

**Error type** — copy the list-of-errors exception from `calc.py:14-18` (`VolumeError`) rather than a plain `ValueError`, so CLI loops and prints all errors at once:
```python
class CadError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```

### `src/kcs_core/profile.py` (model/state-machine, config/state)

**Analog:** `src/kcs_core/run.py` (manifest `dict` serialized under run tree; immutable snapshot)

Mapping profile is a persisted per-project `profile.json` + `approvals.json` (approval-ledger). The pattern mirrors `run.py`'s build-manifest → write JSON under run tree, and `verify_sources`' read-back-and-compare for the D-05 content-hash token check.

**Persist-under-run JSON blob** (`src/kcs_core/run.py:140-169`):
```python
profile = {
    "schema_version": 1,                  # mapping_profile/v1
    "version": version_str,               # D-06 immutable snapshot of version actually used
    "layers": {...},                      # layer/color/linetype -> role candidate
    "gap_tolerance": {"value": str(Decimal), "units": "metres"}  # D-09 profile value
}
(profile_dir / "profile.json").write_text(
    json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
```

**Approval token bound to content hash (D-05)** — `verify_sources` read-back-and-compare philosophy (`run.py:173-206`) applied to the summary; recompute before compute, mismatch invalidates:
```python
import hashlib, json

def summary_hash(summary: dict) -> str:    # D-05: token bound to exact confirmed summary
    return hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

token = {"section": canonical_id, "summary_hash": summary_hash(confirmed_section),
         "approved": True, "reviewer": "human"}
```
Write `approvals.json` as a ledger list of such tokens — replayable for Phase 6 audit.

### `src/kcs_core/geometry.py` (service/engine, transform)

**Analog:** `src/kcs_core/calc.py` `compute_aea` (validate-all-first, build structure, full-Decimal sums)

Discovery/region/proposal/repair/split-lobes. The hard parts (node-then-polygonize, `is_valid`) are owned by shapely per Research Pattern 2; this module orchestrates confirmation state + exceptions.

**Validate-all-then-compute guard, collect errors list** (copy the whole `errors: list[str]` accumulate-then-raise shape from `calc.py:71-113`):
```python
errors: list[str] = []
# D-03: if an entity appears in two proposed regions, append error for both.
if len(owner_sections.get(handle, [])) > 1:
    errors.append(f"entity #{handle} belongs to sections "
                  f"{', '.join(owner_sections[handle])}; block both (D-03)")
if errors:
    raise GeometryError(errors)
```

**Node-then-polygonize crossing lobes (D-13), never `make_valid` (D-16)** (Research Pattern 2):
```python
import shapely.ops as ops
from shapely import is_valid, is_valid_reason, polygonize
from decimal import Decimal

noded = ops.unary_union([existing_line, design_line])  # split crossing at intersections
lobes = list(polygonize(noded))                         # [] if lines don't close (D-14 first)
exceptions, approved = [], []
for lobe in lobes:
    if not is_valid(lobe):
        exceptions.append({"id": stable_comp_id, "reason": is_valid_reason(lobe)})
        continue                                         # D-16: never make_valid, never partial
    approved.append(lobe)
```

**Disconnected-region summed area with per-component full precision (D-12)** (`calc.py:184` uses `sum((...), Decimal(0))`; no signed netting D-13):
```python
total = Decimal(0)
components = []
for idx, poly in enumerate(approved):
    a = Decimal(str(shp_area(poly)))                     # full Decimal precision
    components.append({"component_id": f"k95-{canonical_id}-{idx}", "area": a})
    total += a
```

**Repair proposals (D-08..D-10)** — restrict to two shapes (bridge-small-endpoint-gap / trim-extend-to-one-intersection); each returns exact before/after coordinates, never a silent auto-close (D-14). Reject → re-pick or named `exclude` exception, no fallback.

### `src/kcs_core/area.py` (service, transform → CRUD)

**Analog:** `src/kcs_core/calc.py` (per-kind full-precision results) + `src/kcs_core/result.py` (writers)

Per-station per-kind areas (existing-design / existing-asbuilt / design-asbuilt / each K-layer), each section row carries `status` (`provisional`/`approved`) per D-11; no aggregate until required tokens. `not applicable` (D-07) emits a labelled gap, not a zero.

**Dataclass result + full-precision totals** (copy `calc.py:20-58` dataclass style; `IntervalResult`/`VolumeResult`):
```python
@dataclass
class StationArea:
    station: Station          # Reuse kcs_core.station.Station
    kind: str                 # "existing-design" | "existing-asbuilt" | "design-asbuilt" | "k95" | "k98"
    status: str               # "provisional" | "approved" (D-11)
    components: list[dict]    # [{component_id, area: Decimal}, ...]
    total: Decimal
    exceptions: list[dict]    # named exception list, never in approved total (D-16)
```

**Paused-run write refusal (MAP-04)** — guard on `areas.json` promotion: before writing an approved total or permitting any CAD/Excel write, recompute each section's `summary_hash` against `approvals.json`; mismatch or missing token → refuse (same read-back philosophy as `verify_sources`, `run.py:173-206`).

### `src/kcs_cli/main.py` (controller, request-response)

**Analog:** exact — existing `main.py` handlers. Add four thin subcommands `discover | confirm | repair | areas`. Copy the exact shape of `_cmd_ingest`/`_cmd_volume` (`main.py:75-106`): resolve run → call core → catch typed error → print all `e.errors` to stderr → print target path. No business logic (module docstring line 1-2).

```python
def _cmd_discover(args):
    run_dir = _resolve_run(args.run)                 # reuse, main.py:67-72
    try:
        dxf = run_dir / "work" / slug              # core begins at the MCP-exported DXF
        result = cad.parse_dxf(dxf)                # verify_sources() FIRST (hash guard)
    except CadError as e:
        for err in e.errors: print(err, file=sys.stderr)
        return 1
    print(str(run_dir / "sections.json")); return 0
```

**Parser wiring** — register under `build_parser()` (`main.py:109-160`) exactly like `p_volume`:
```python
p_discover = sub.add_parser("discover", help="propose sections + roles in a CAD region")
p_discover.add_argument("--run", required=True)
p_discover.add_argument("--region", required=True)     # x0,y0,x1,y1
p_discover.set_defaults(func=_cmd_discover)
```

### `src/kcs_core/result.py` (utility, file-I/O — MODIFY)

**Analog:** exact — extend `_to_dict`/`_dump`/writer functions. Copy `result.py:14-76` `_to_dict` and add branches for the new dataclasses (StationArea, SectionProposal, ApprovalToken, ExceptionRecord), always `str(obj)` for `Decimal` (branch at `result.py:14-16`). Never break existing `write_tabular`/`write_volume`/`load_tabular`.

```python
def _to_dict(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    # ...existing Station/SeriesMapping/TabularTable/IntervalResult branches (keep)...
    if isinstance(obj, StationArea):                     # NEW
        return {"station": _to_dict(obj.station), "kind": obj.kind,
                "status": obj.status,
                "components": [{**c, "area": str(c["area"])} for c in obj.components],
                "total": str(obj.total), "exceptions": obj.exceptions}
    return obj
```

**Writers** — add `write_sections(run_dir, ...)`, `write_profile`, `write_approvals`, `write_area(run_dir, areas)` following `write_tabular` (`result.py:85-88`): `path = run_dir / "<name>.json"; _dump(path, obj); return path`. UTF-8 (`ensure_ascii=False`) via `_dump` (`result.py:79-82`) preserves Vietnamese station/CAD text.

### `pyproject.toml` (config — MODIFY)

**Analog:** exact — dependencies array. Append the two locked deps; do not float shapely:
```toml
dependencies = [
    "openpyxl>=3.1.5,<4",
    "ezdxf>=1.4.4,<2",
    "shapely==2.1.2",
]
```

### Tests (NEW) — analog `tests/test_calc.py`, `tests/test_run.py`

**Test conventions** (from `tests/test_calc.py:1-42` and `tests/test_run.py:1-15`): direct small pytest cases, committed fixture via `FIXTURE = Path(__file__).parent / "fixtures" / "..."`, `tmp_path` builders, `json.loads(path.read_text(...))` to assert on persisted JSON with **string** Decimal values, `pytest.raises(TypedError)` with `[]`-errors, and `monkeypatch.chdir` for `_resolve_run` (`test_run.py:196`). No AutoCAD at test time — geometry tests run off the committed fixture.

```python
# tests/test_area.py — copy `_table` helper style (test_calc.py:17-42) but build geometry from fixture
from decimal import Decimal
import pytest
from kcs_core.area import build_section_areas
FIXTURE = Path(__file__).parent / "fixtures" / "geometry.json"

def test_disconnected_sum_full_precision():
    areas = build_section_areas(...)
    assert areas["k95"].total == Decimal(...)          # full precision
    assert str(areas["k95"].total) == "..."            # string in JSON

def test_exception_list_never_approved(tmp_path):
    with pytest.raises(...) as ei: ...
    # invalid/self-intersecting stays a named exception; total excludes it; no make_valid (D-16)
```

---

## Shared Patterns

### Source hash guard (mandatory before every source/DXF read)
**Source:** `src/kcs_core/run.py:173-206` (`verify_sources`)
**Apply to:** `geometry.py` discovery, `cad.py` parse, every CLI handler before touching the run.
```python
status = verify_sources(run_dir)          # re-hash recorded DWG/DXF
if status == "locked":
    return "locked"                        # mismatch locks the run; never proceed
# AutoCAD MCP opened the source read-only and exported a NEW work DXF; core reads the DXF only.
```

### Validate-everything-first error handling
**Source:** `src/kcs_core/calc.py:71-113` (`errors` accumulate-then-raise), `src/kcs_core/run.py:128-133`
**Apply to:** `cad.py`, `geometry.py`, `area.py`, all new CLI handlers.
```python
errors: list[str] = []
# ...append every detectable problem; do not raise on the first...
if errors:
    raise CadError(errors)               # ";"-joined message + .errors list
```

### Decimal-as-string + UTF-8 JSON
**Source:** `src/kcs_core/result.py:79-82` (`_dump`: `ensure_ascii=False`, `Decimal`→`str`)
**Apply to:** all new artifacts (`sections.json`, `profile.json`, `approvals.json`, `areas.json`). Never `float()`, never builtin `round()`.

### Vietnamese path/text safety
**Source:** `src/kcs_cli/main.py:163-176` (`_reconfigure_utf8`) + `run.py` `ensure_ascii=False`
**Apply to:** every new CLI print of a run dir / DXF path / sheet name.

## No Analog Found

All new files map to an existing in-repo analog — there is no file with no match. The genuinely *new* surface (ezdxf read, shapely polygonize/validity) has no in-repo precedent; use `03-RESEARCH.md` "Pattern 1 / Pattern 2" code examples plus `03-VALIDATION.md` for those, rather than an analog. `CAD.py` reads DXF but keeps the same file-input + validate-first + record-`_to_dict` shape as the tabular ingest path.

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/kcs_core/cad.py` (ezdxf parse) | parser/service | file-I/O → transform | ezdxf + `$INSUNITS` + bulge handling are new; use RESEARCH Pattern 1, shape from tabular/run |

## Metadata

**Analog search scope:** `src/kcs_core/` (run, station, result, calc, tabular, golden), `src/kcs_cli/main.py`, `tests/` (test_run, test_calc, test_cli, test_station, test_golden, test_tabular), `pyproject.toml`, `tests/fixtures/`
**Files scanned:** 10 source files + 6 test files + pyproject.toml
**Pattern extraction date:** 2026-08-30
