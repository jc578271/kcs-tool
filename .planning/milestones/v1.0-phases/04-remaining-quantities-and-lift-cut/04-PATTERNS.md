# Phase 4: Remaining Quantities and Lift Cut - Pattern Map

**Mapped:** 2026-09-02
**Files analyzed:** 9 new/modified
**Analogs found:** 8 / 9

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/reconcile.py` | service (business rules on tabular data) | transform/CRUD | `src/kcs_core/calc.py` | role-match (exact compute + error pattern) |
| `src/kcs_core/lift.py` | geometry/model computation | transform (polygon clipping) | `src/kcs_core/area.py` | role-match (same shapely + component pattern) |
| `src/kcs_core/preview.py` | model/utility (hash-bound approval) | request-response | `src/kcs_core/profile.py` | role-match (exact hash/token pattern) |
| `src/kcs_core/result.py` (extend) | config (JSON writers) | serialization | `src/kcs_core/result.py` (self) | exact (reuse `_to_dict` + `write_*`) |
| `src/kcs_core/area.py` (extend) | service (write gate) | CRUD guard | `src/kcs_core/area.py` `assert_writable()` | exact (self, add range token) |
| `src/kcs_cli/main.py` (extend) | controller | request-response | `src/kcs_cli/main.py` `_cmd_*` | exact (self command-handler pattern) |
| `tests/test_reconcile.py` | test | transform | `tests/test_calc.py` | exact (`_table` helper + pytest.raises) |
| `tests/test_lift.py` | test | transform (geometry) | `tests/test_area.py` / `tests/test_geometry.py` | role-match |
| `tests/fixtures/*.json` + DXF | fixture | — | `tests/fixtures/*.csv`, `tests/golden/*.json` | role-match |

All analog paths are git-tracked (verified `git ls-files` non-empty for every `src/kcs_core/*.py`, `src/kcs_cli/main.py`, `tests/conftest.py`). No mirror/gitignored paths referenced.

## Key Cross-Cutting Pattern (reads before every new module)
Every `kcs_core` module that touches a run starts the read path with the source-hash guard `verify_sources(run_dir)` gated on `status == "active"` (see `calc.py:288-295`, `cad.py:180-183`), and persists artifacts under the run tree via JSON writers with `ensure_ascii=False`.

---

## Pattern Assignments

### `src/kcs_core/reconcile.py` (service, transform) — QTY-04

**Analog:** `src/kcs_core/calc.py` (full file, 204 lines)

**Aggregated-errors exception + dataclasses** (`calc.py:14-27`, `44-57`):
```python
class VolumeError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors

# use the same shape: class ReconcileError(Exception) with self.errors: list[str]
```

**Aggregate-named-errors-and-raise-once skeleton** (`calc.py:71-95`):
```python
def compute_aea(table, start, end, series=None) -> VolumeResult:
    errors: list[str] = []
    # validate: parse station -> errors.append(...) each, never fail fast
    if errors:
        raise VolumeError(errors)
    # ... validate domain, unknown series, empty table
    if errors:
        raise VolumeError(errors)
    # ... missing-area check, raise once at end
    if errors:
        raise VolumeError(errors)
```

**Business-role mapping on top of `SeriesMapping`** — reconcile reuses the existing `SeriesMapping`/`TabularMapping` structs (`tabular.py:30-44`) and adds *business-role* validation (BVTC, prior nền lots, current-lot corroboration, `Tổng NT`, `Còn lại`, lề exclusion). Do **not** build a second spreadsheet parser. Operands: `remaining_before = BVTC − Σ prior nền`; `current_lot = G` (selected approved k_region from `areas.json` / `summaries/*.json` via D-03); `remaining_after = remaining_before − current_lot`. Shoulder/lề excluded from every operand (D-01).

**Full-precision Decimal + report rounding** (`calc.py:181-187`):
```python
volume = length * (a1 + a2) / Decimal(2)  # full precision (D-14)
profile = GoldenProfile()
totals_displayed = {a: profile.round_report(v) for a, v in totals_full.items()}
```

**Checkpoint-on-mismatch (D-01, D-04):** mismatch vs workbook `Tổng NT`/`Còn lại` pauses at a named checkpoint; negative `remaining_after` is preserved signed (never clamp) and requires a separate overrun approval (D-04). This is a named `checkpoint:` result state in the reconcile JSON, not a silent fix.

---

### `src/kcs_core/lift.py` (geometry/model, transform) — LAY-01

**Analog:** `src/kcs_core/area.py` `_build_kind_geometry` (`area.py:103-193`)

**Shapely imports + validity gate (`area.py:11-12`, `131-141`)** — reuse verbatim for lift-band clipping:
```python
from shapely import is_valid, is_valid_reason
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union

poly = Polygon(pts)
if not is_valid(poly):
    exceptions.append({... "reason": is_valid_reason(poly)})
    continue
a = Decimal(str(poly.area))   # never float equality; Decimal(str(...))
```

**Component retention with stable `component_id` (`area.py:129-142`, `213-215`)** — lift output keeps each disconnected left/right piece as a stable component (D-12), never bridges gaps:
```python
cid = f"{kind}-{canonical}-{comp_idx}"
comp_idx += 1
components.append({"component_id": cid, "area": a})
total += a
# lift label shape (CONTEXT specifics): "K98-L03-R t=<actual>" or "K95-L07-L t=<actual>"
# class: K98|K95, left/right, lift index, actual thickness (D-15)
```

**Research-derived profile defaults (LAY-01, all Decimal, configurable — never bare floats):** `k98_lift_count=2`, `k98_lift_thickness=0.15 m`, `k98_half_width=8.5 m` (independent left/right, D-10), `k95_lift_thickness=0.25 m`. K98 = top `count`×`thickness` bands clipped to configured half-width; K95 = 0.25 m bands cut downward to envelope base, clipping to the confirmed envelope (D-11). Non-divisible remainder becomes one identified bottom partial lift (D-06). Use shapely `intersection`/`difference`/`offset_curve` for clipping — never hand-rolled polygon slicing. These defaults must enter via `checkpoint:human-verify` tasks until A1-A5 are confirmed against the same workbooks (research notes).

---

### `src/kcs_core/preview.py` (model/utility, request-response) — LAY-02

**Analog:** `src/kcs_core/profile.py` (full file, 246 lines)

**Hash-bound approval token pattern (`profile.py:85-98`)** — reuse `summary_hash`/`token_valid` directly; preview approval binds a token to the canonical preview JSON (D-08, D-13):
```python
def summary_hash(summary: dict) -> str:
    return hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

def token_valid(token, summary: dict) -> bool:
    if isinstance(token, ApprovalToken):
        return token.approved is True and summary_hash(summary) == token.summary_hash
    return token.get("approved") is True and summary_hash(summary) == token["summary_hash"]
```

**Canonical JSON snapshot + override invalidation (`profile.py:204-246`, `165-189`)** — a section override changes the preview JSON → hash changes → prior token invalidates → section must re-approve (D-08). Reuse `ApprovalToken` dataclass + `write_approvals(run_dir, token)` append-only ledger (`result.py:179-190`):
```python
@dataclass
class ApprovalToken:
    section: str
    summary_hash: str
    approved: bool
    reviewer: str
```
Preview payload (D-14): `preview.json` (configured/actual thickness, left/right target vs achieved width, bottom partial lifts, clipped portions, components, warnings) + `preview.dxf`/GeoJSON overlay with per-component stable IDs. Hash covers the canonical JSON. Rendering is done by the AutoCAD host/Antigravity — the core never renders raster.

---

### `src/kcs_core/result.py` (extend, config) — writers

**Analog:** `src/kcs_core/result.py` itself (full file, 236 lines)

**Extend `_to_dict` for new dataclasses + add `write_reconcile`/`write_lift`/`write_preview`/`write_commit`** following `write_volume`/`write_areas` (`result.py:149-197`). Decimal always serializes as string via `str(obj)` (`result.py:14-16`); `_dump` uses `ensure_ascii=False` for Vietnamese headers/sheets:
```python
def _to_dict(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    # phase 4 types (ReconcileRow, LiftBand, PreviewToken, ...) added here
    # with lazy imports to avoid result <-> module import cycles (result.py:18-23)

def _dump(path: Path, obj) -> None:
    path.write_text(
        json.dumps(_to_dict(obj), ensure_ascii=False, indent=2), encoding="utf-8"
    )
```

---

### `src/kcs_core/area.py` (extend) — final range write gate

**Analog:** `src/kcs_core/area.py` `assert_writable` (`area.py:369-405`)

**Extend `assert_writable(run_dir)` with the final range approval token (D-16)** — one atomic DWG copy only after all target sections approved AND the final range gate passes; refuse with aggregated `AreaError.errors`:
```python
def assert_writable(run_dir: Path) -> None:
    errors: list[str] = []
    # ... existing per-section token checks (area.py:376-388)
    # NEW: plus final range gate token check (area.py pattern extends here)
    if errors:
        raise AreaError(errors)
    return None
```

---

### `src/kcs_cli/main.py` (extend, controller)

**Analog:** `src/kcs_cli/main.py` `_cmd_volume` / `_cmd_areas` (`main.py:123-134`, `204-217`)

**Thin command-handler pattern** — no business logic in the driver; wrap core call in try/except of the aggregated error, print each error to stderr, return 1:
```python
def _cmd_volume(args) -> int:
    run_dir = _resolve_run(args.run)
    try:
        table = load_tabular(run_dir)
        result = compute_aea(table, args.start, args.end, series=args.series)
        write_volume(run_dir, result)
    except (IngestError, VolumeError) as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(str(run_dir / "volume.json"))
    return 0
```
Wire each new subcommand via `build_parser()` (`main.py:278-370`): `sub.add_parser(...)`, `add_argument`, `p.set_defaults(func=_cmd_...)`, `--run required` resolved by `_resolve_run(args.run)` (`main.py:95-100`). New commands mirror `areas` returning exit code 2 on paused status (`main.py:214-217`).

---

### `tests/test_reconcile.py` (test)

**Analog:** `tests/test_calc.py` (full file, 258 lines)

**`_table(tmp_path)` helper + pytest.raises on aggregated errors:**
```python
def _table(tmp_path):
    src = tmp_path / "k95_design.csv"
    src.write_bytes(FIXTURE.read_bytes())
    run_dir = start_run(tmp_path, [src])
    mapping = TabularMapping(sheet=None, station_col="station", areas=[...])
    return ingest_tabular(run_dir, src, mapping)

with pytest.raises(VolumeError) as ei:
    compute_aea(...)
msg = str(ei.value)
assert "30620" in msg      # assert on aggregated message content
```
New fixtures under `tests/fixtures/` (`reconcile_nen_row.json`, `tonghop_k98_excerpt.json`, `tonghop_k95_excerpt.json`, asymmetric envelope DXF) — reuse `tests/fixtures/*.csv` and `tests/golden/*.json` convention; committed exact post-round JSON strings (`test_calc.py:84-89`), never float isclose. `tests/conftest.py` already provides `tracer_model`/`tracer_summary` fixtures and `write_json` helper.

---

### `tests/test_lift.py` (test)

**Analog:** `tests/test_area.py` / `tests/test_geometry.py` — build a `DxfModel` from a fixture and drive shapely; assert on stable `component_id`s, `total` as Decimal strings, `exceptions` lists (`conftest.py:30-64` shows the canonical confirmed-summary builder with `units_confirmed: True`). Cover: `test_k98_lift_geometry`, `test_partial_bottom_lift`, `test_clip_shortfall_and_components`, `test_override_invalidates_approval`, `test_write_gate` (exact `test_*` names from RESEARCH.md).

---

## Shared Patterns

### Aggregated-errors exception type
**Source:** `src/kcs_core/calc.py:14-18` (`VolumeError`), mirrored in `tabular.py:24-27`, `geometry.py:17-20`, `area.py:19-22`, `cad.py:22-25`
**Apply to:** all new modules (`reconcile.py`, `lift.py`, `preview.py`)
```python
class XError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```
Every new module defines its own error type with `.errors: list[str]`, aggregates all problems across the request, and raises once. Blank/missing/invalid data never becomes zero or an approved total.

### Decimal string arithmetic (never float `round()`/`==`)
**Source:** `src/kcs_core/calc.py:181-187`, `area.py:141`, `geometry.py:252-256`
**Apply to:** all reconcile/lift arithmetic and all area/volume/width/thickness values
- `volume = length * (a1 + a2) / Decimal(2)` full precision
- `a = Decimal(str(poly.area))` at the shapely boundary
- report-cell rounding only via `GoldenProfile().round_report` (`calc.py:186-187`)

### Hash-bound approval ledger
**Source:** `src/kcs_core/profile.py:85-98` (`summary_hash`/`token_valid`), `src/kcs_core/result.py:179-190` (`write_approvals`)
**Apply to:** every lift-profile snapshot, per-section preview approval, final range gate
- Approvals are append-only, bound to content sha256
- Any override changes the canonical JSON → hash → prior token invalidates via `token_valid` → section re-approves (D-08)
- `assert_writable` reads the most recent approved ledger row (`area.py:225-237`)

### Verify-sources hash guard
**Source:** `src/kcs_core/calc.py:288-290`, `cad.py:180-184`, `tabular.py:288-291`
**Apply to:** every read path of a run
```python
status = verify_sources(run_dir)
if status != "active":
    raise XError([f"run is {status}; refusing to ..."])
```

### Component retention and explicit exceptions
**Source:** `src/kcs_core/area.py:103-193`
**Apply to:** `lift.py` and all preview/commit records
- Disconnected left/right pieces retained as stable components with side + area + provenance (D-12)
- Never bridge an empty gap; never silent `make_valid`/buffer(0) into pay area (D-16)
- Invalid/unconfirmed geometry stays a named `exception`, never an approved total

### Host/core split for DWG output
**Source:** `src/kcs_core/cad.py:13-19` (`HOST_SEQUENCE`), `cad.py:176-191` (`require_working_dxf`)
**Apply to:** commit path only — the core emits approved geometry instructions (DXF/JSON); the AutoCAD host writes one atomic new DWG copy, never the source. Output resolved under the run tree and refused otherwise.

---

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/kcs_core/preview.py` (visual overlay renderer) | — | — | No rendering exists in the repo and none should be added. The core emits `preview.json` + `preview.dxf`/GeoJSON; the AutoCAD host/Antigravity renders the visual overlay (A5). Planner must NOT add a PNG/plotting library. |

## Metadata

**Analog search scope:** `src/kcs_core/`, `src/kcs_cli/`, `tests/`
**Files scanned:** 15 source + 13 test + fixtures
**Pattern extraction date:** 2026-09-02
**Note for planner:** profile defaults (`0.15`, `2`, `8.5`, `0.25`) and the workbook column roles (QTY-04 A4) require `checkpoint:human-verify` tasks before locking them into committed code (RESEARCH.md Assumptions A1-A5).
