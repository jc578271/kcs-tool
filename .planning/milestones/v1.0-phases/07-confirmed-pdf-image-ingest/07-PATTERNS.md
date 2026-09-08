# Phase 7: Confirmed PDF/Image Ingest - Pattern Map

**Mapped:** 2026-09-05
**Files analyzed:** 14 (6 new, 8 modified)
**Analogs found:** 14 / 14 (all tracked source; `git ls-files` verified per file)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/pdfimg.py` (NEW) | service/adapter | file-I/O + transform | `src/kcs_core/cad.py` | role-match (CAD source adapter -> same fail-closed/Decimal contract) |
| `src/kcs_core/ops.py` (EXTEND `op_pdf_*`) | orchestration | request-response | `src/kcs_core/ops.py` (self, `op_discover`/`op_repair_propose`/`op_lift_approve_*`) | exact |
| `src/kcs_core/run.py` (EXTEND `_SUPPORTED_SUFFIXES`) | config/guard | file-I/O | `src/kcs_core/run.py` (self) | exact |
| `src/kcs_core/audit.py` (EXTEND LEDGERS + `_geometry`) | aggregation | transform | `src/kcs_core/audit.py` (self) | exact |
| approval-token helpers for pdf gates (in `pdfimg.py` or `profile.py`) | model | CRUD | `src/kcs_core/profile.py` + `src/kcs_core/reconcile.py:217-245` | exact |
| `src/kcs_cli/main.py` (EXTEND subcommands) | controller (CLI) | request-response | `src/kcs_cli/main.py` (self) | exact |
| `src/kcs_mcp/server.py` (EXTEND typed tools) | controller (MCP) | request-response | `src/kcs_mcp/server.py` (self) | exact |
| `pyproject.toml` (EXTEND deps) | config | — | `pyproject.toml` (self) | exact |
| `tests/test_pdf_ingest.py` (NEW) | test | file-I/O | `tests/test_kcs_mcp.py` `_fixture_run` + `tests/conftest.py` | exact |
| `tests/test_pdf_calibration.py` (NEW) | test | transform | `tests/conftest.py` + `tests/test_calc.py` (Decimal/fail-closed style) | role-match |
| `tests/test_pdf_geometry.py` (NEW) | test | request-response | `tests/test_confirm.py` + `tests/conftest.py` | exact |
| `tests/test_pdf_volume.py` (NEW) | test | transform | `tests/test_kcs_mcp.py:36-55` (`_combined_table`) | exact |
| synthetic PDF fixture helper (in-test, PyMuPDF) | test utility | file-I/O | none in repo | no analog (use RESEARCH.md Code Examples) |

## Pattern Assignments

### `src/kcs_core/pdfimg.py` (service/adapter, file-I/O + transform)

**Analog:** `src/kcs_core/cad.py` — the established "parse one external source into a plain IR, core never opens the native host format" adapter.

**Module docstring + host contract pattern** (`src/kcs_core/cad.py:1-19`):
```python
"""CAD ingest: parse a working DXF into a plain dataclass IR. The core never
opens a DWG (ING-03, D-01); the working DXF is a new file under the run. The
AutoCAD host is orchestrated by Antigravity, never nested here (D-01 host
contract)."""
...
# Documented Antigravity steps that produce the working DXF. A constant, not a
# live MCP client (host/core split).
HOST_SEQUENCE = (
    "drawing/open (source DWG, read-only)",
    "drawing/get_variables INSUNITS and MEASUREMENT",
    "drawing/save_as_dxf to run/work (new file)",
)
```
Copy this shape: `pdfimg.py` opens with a docstring stating the source is read-only, artifacts land under the run dir, and a `HOST_SEQUENCE` constant documents the Antigravity steps that produce the D-16 work-copy PDF (AutoCAD MCP `plot_pdf`) — never a live MCP client.

**Named-exception pattern** (`src/kcs_core/cad.py:22-25`, same shape at `profile.py:15-18` and `audit.py:33-38`):
```python
class CadError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```
Define `PdfImgError(Exception)` with the identical `errors: list[str]` shape — every `_error_envelope` consumer relies on `.errors`.

**Named-constant policy for numeric policy** (`src/kcs_core/cad.py:56-59`):
```python
# Flattening sagitta for bulged LWPOLYLINE/POLYLINE arc segments, in metres —
# the same unit MappingProfile.units uses (D-09, CR-04). Passed to ezdxf
# flattening, never a bare undocumented numeric literal.
ARC_SAGITTA = Decimal("0.1")
```
Copy for the PyMuPDF curve-flattening policy (D-09 Pitfall 4): a module-level named `Decimal`/int constant for Bézier subdivision, recorded in the summary/audit — never a bare literal, never silent smoothing.

**Decimal conversion pattern for external coordinates** (`src/kcs_core/cad.py:82,96-98`):
```python
v = Vertex(Decimal(str(x)), Decimal(str(y)), Decimal(0))
...
Vertex(Decimal(str(e.dxf.start.x)), Decimal(str(e.dxf.start.y)), Decimal(0)),
```
Apply to every `get_drawings()`/`get_text('words')`/anchor coordinate: `Decimal(str(page_float))`, never `Decimal(float)`.

**Refuse-native-format + path-under-run guard** (`src/kcs_core/cad.py:109-115, 176-191`):
```python
def parse_dxf(path: Path) -> DxfModel:
    errors: list[str] = []
    suffix = path.suffix.lstrip(".").lower()
    if suffix == "dwg":
        errors.append(f"refusing to parse a DWG in-process: {path} (suffix .dwg)")
    if errors:
        raise CadError(errors)
...
def require_working_dxf(run_dir: Path, dxf_path: Path) -> Path:
    """Hash-guard the recorded sources, then confirm the parse target is a new
    .dxf under the run directory (ING-03, T-03-01)."""
    errors: list[str] = []
    status = verify_sources(run_dir)
    if status != "active":
        errors.append(f"run is {status}; refusing to parse a working DXF")
    resolved = dxf_path.resolve()
    run_root = run_dir.resolve()
    if not resolved.is_relative_to(run_root):
        errors.append(f"working DXF must live under the run directory: {dxf_path}")
```
Mirror as `require_run_artifact_dir(run_dir, path)`: `verify_sources(run_dir) != "active"` fails closed, and every thumbnail/overlay/JSON path must resolve inside the run directory (security domain: path traversal).

**Decimal distance helper to reuse, not copy** (`src/kcs_core/geometry.py:252-256`):
```python
def _distance(p1, p2) -> Decimal:
    """Euclidean distance in Decimal arithmetic (D-08; never binary float)."""
    dx = Decimal(p1[0]) - Decimal(p2[0])
    dy = Decimal(p1[1]) - Decimal(p2[1])
    return (dx * dx + dy * dy).sqrt()
```
Calibration `s_h = real_distance / _distance(a_h1, a_h2)` uses this exact shape (import it, or keep the identical 4 lines local to pdfimg and say so in the docstring).

**Proposal dataclasses with stable ids** (`src/kcs_core/geometry.py:31-39, 224-232`):
```python
@dataclass
class SectionProposal:
    section_id: str
    station: Station | None
    confidence: str
    entities: list
    blocked: bool = False
    block_reason: str = ""
    evidence: dict = field(default_factory=dict)
...
@dataclass
class RepairProposal:
    """A minimal local repair proposal (D-08, D-09, D-14). proposal_id is a
    stable hash of kind + sorted handles + before/after strings so the same
    inputs always yield the same id (MAP-03 idempotency)."""
```
Model PDF page/region/path candidates the same way: dataclasses, `confidence`, `block_reason`, `evidence` dict, and a deterministic id for path picks (D-09/D-12).

**No analog for the PyMuPDF calls themselves.** Extraction/rendering snippets are probe-verified in RESEARCH.md § Code Examples (`pymupdf.open`, `get_drawings`, `get_text("words")`, `get_pixmap(matrix=Matrix(z,z))`, Shape `draw_*`/`commit(overlay=True)` on a fresh open, raster `pymupdf.open(stream=..., filetype="png")`, in-test synthetic PDF). Planner copies those directly; do not invent an in-repo precedent that does not exist.

---

### `src/kcs_core/ops.py` (orchestration, request-response) — EXTEND

**Analog:** itself. Three distinct op shapes to mirror for the new `op_pdf_*` family.

**Envelope + status/exit contract** (`src/kcs_core/ops.py:83-106`):
```python
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2
...
def envelope(status, data=None, artifacts=None, checkpoints=None, errors=None) -> dict:
    """The D-10 envelope: exactly five keys, list fields never None."""
```
Every new op returns `envelope(...)`; extraction proposal ops may return `status="paused"` so the CLI exits 2 while a section is unconfirmed (precedent `op_remaining`/`op_areas`, `ops.py:459-462, 334-340`).

**Extraction/proposal op shape** (`src/kcs_core/ops.py:280-309` `op_discover`):
```python
run_dir = resolve_run(run)
try:
    work = run_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    ...
    require_working_dxf(run_dir, target)
    ...
    proposals = discover(run_dir, model, reg, profile, assign=assignment)
    write_sections(run_dir, proposals)
except (CadError, GeometryError) as e:
    return _error_envelope(e)
except (OSError, ValueError) as e:
    return envelope("error", errors=[str(e)])
return envelope("ok", artifacts=[str(run_dir / "sections.json")])
```
Pattern for `op_pdf_pages`, `op_pdf_regions`, `op_pdf_paths`: `resolve_run` -> artifact dir under run -> guard -> core call -> write JSON artifact -> artifact path in envelope; domain error via `_error_envelope`, OSError/ValueError separately.

**Proposal triple + pending checkpoint** (`src/kcs_core/ops.py:139-146` helper, `343-387` `op_repair_propose`):
```python
def _proposal_triple(canonical: dict, summary_text: str) -> dict:
    """D-11 proposal triple: human summary, the exact dict hashed by
    summary_hash, and that hash."""
    return {
        "summary": summary_text,
        "canonical_payload": canonical,
        "payload_hash": summary_hash(canonical),
    }
...
    triple = _proposal_triple(persisted, f"{len(proposals)} repair proposal(s) for section {section}")
    return envelope(
        "ok",
        data=triple,
        artifacts=[...],
        checkpoints=[{"gate": "repair", "action": "accept", "section_id": section, **triple}],
    )
```
`op_pdf_calibration_propose` and `op_pdf_geometry_propose` return this exact triple with `gate: "pdf_calibration"` / `gate: "pdf_geometry"`; propose ops never append a ledger row (D-11).

**Official approve op shape** (`src/kcs_core/ops.py:563-580` `op_lift_approve_section`):
```python
run_dir = resolve_run(run)
if not section_id:
    return envelope("error", errors=["--section is required with --approve-section"])
if (errs := _official_reviewer_error(reviewer)) is not None:
    return envelope("error", errors=errs)
try:
    write_lift_approvals(
        run_dir, section_approval_token(run_dir, section_id, reviewer, driver=driver)
    )
except LiftError as e:
    return _error_envelope(e)
return envelope("ok", artifacts=[str(run_dir / "lift_approvals.json")])
```
Copy verbatim for `op_pdf_calibration_approve` / `op_pdf_geometry_approve`: required-arg guard first, then `_official_reviewer_error`, then the token writer, artifact = the ledger path.

**Explicit reviewer refusal (D-15)** (`src/kcs_core/ops.py:123-136`):
```python
def _official_reviewer_error(reviewer) -> list[str] | None:
    name = (reviewer or "").strip() if isinstance(reviewer, str) else ""
    if not name:
        return ["--reviewer is required for official approvals (D-14)"]
    if name == "human":
        return ["--reviewer must name the actual reviewer; the generic identity 'human' ..."]
    return None
```
Reuse as-is; never write a `reviewer="human"` default (the legacy bug lives at `profile.py:264-270` — do not copy that).

**Volume op shape for the new bridge op** (`src/kcs_core/ops.py:268-277` `op_volume`):
```python
try:
    table = load_tabular(run_dir)
    result = compute_aea(table, start, end, series=series)
    path = write_volume(run_dir, result)
except (VolumeError, FileNotFoundError) as e:
    return _error_envelope(e)
return envelope("ok", data=_to_dict(result), artifacts=[str(path)])
```
The new bridge op follows this, but builds its table from confirmed section areas instead of `load_tabular` (Pitfall 10: `op_volume` is tabular-only).

**Missing artifact guard + run resolution** (`src/kcs_core/ops.py:109-115, 149-153`):
```python
def resolve_run(run: str) -> Path: ...
def _load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
```
Reuse `_load_json` for summaries/regions/calibration reads; return `envelope("error", errors=[...])` when absent (precedent `op_dossier_approve_manifest`, `ops.py:749-758`).

---

### Volume bridge (new op + helper) — the `_remaining_table` adapter precedent

**Analog:** `src/kcs_core/reconcile.py:248-272` — pack computed rows into a `TabularTable` and hand it to `compute_aea` so there is no second volume formula.

```python
def _remaining_table(rows: list[ReconcileRow]) -> TabularTable:
    """The three nền series as a TabularTable so compute_aea owns interval math
    and report rounding (QTY-02 reuse; no second volume formula)."""
    mapping = TabularMapping(
        sheet=None,
        station_col="station",
        areas=[
            SeriesMapping("remaining_before_current", "remaining_before_current"),
            ...
        ],
    )
    table_rows = [
        TableRow(r.station, {...areas...}, {})
        for r in rows
    ]
    return TabularTable(mapping=mapping, rows=table_rows)
```
and its consumption (`src/kcs_core/reconcile.py:291-294, 313-322`):
```python
status = verify_sources(run_dir)
if status != "active":
    raise ReconcileError([f"run is {status}; refusing to reconcile remaining"])
...
if start and end:
    from kcs_core.calc import compute_aea
    result = compute_aea(_remaining_table(rows), start, end, series=[...])
    write_remaining_volume(run_dir, result)
```
The Phase 7 bridge copies this: `verify_sources` gate -> per-kind series from `areas.json` confirmed sections -> `TabularMapping(sheet=None, station_col="station", areas=[SeriesMapping(kind, kind)...])` -> `TableRow(Station(...), {kind: Decimal total}, {})` -> `compute_aea` -> write via a `result.py` writer. Test-fixture shape for the same construct: `tests/test_kcs_mcp.py:36-55` `_combined_table()` builds `TableRow(Station(metres, Decimal(metres), metres), {"design": Decimal(entry["area"])}, {})`.

**Hash-bound finalize gate precedent** (`src/kcs_core/reconcile.py:207-245` `remaining_hash` + `_overrun_gate`):
```python
payload_hash = remaining_hash(rows)
approved = any(
    t.get("gate") == "overrun"
    and t.get("approved") is True
    and t.get("summary_hash") == payload_hash
    for t in _remaining_approvals(run_dir)
)
if not approved:
    raise ReconcileError([...])
```
The geometry-approval gate in `compute`/bridge paths checks its token the same way: gate tag + `approved is True` + hash match, else fail closed.

---

### Approval tokens and provenance (calibration step 1, geometry step 2)

**Analog:** `src/kcs_core/profile.py:86-124` — the content-hash contract everything binds to.

```python
def summary_hash(summary: dict) -> str:
    """sha256 of the canonical summary JSON (D-05)."""
    return hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

def official_provenance(gate, action, summary_text, canonical_payload, reviewer, driver="cli") -> dict:
    """D-14 provenance block every official approval token carries. The
    reviewer and driver come from the caller — never the OS account (T-06-11);
    core_version imports lazily (golden_gate -> area -> profile cycle)."""
    from kcs_core.golden_gate import CORE_VERSION
    return {
        "timestamp": datetime.now().astimezone().isoformat(),
        "driver": driver,
        "core_version": CORE_VERSION,
        "gate": gate,
        ...
    }

def token_valid(token, summary: dict) -> bool:
    """True when the approval token is approved and its hash still matches the
    summary content (D-05, CR-01). ... An unapproved row never licenses compute."""
    if isinstance(token, ApprovalToken):
        return token.approved is True and summary_hash(summary) == token.summary_hash
    return token.get("approved") is True and summary_hash(summary) == token["summary_hash"]
```
Two-step binding (D-14): calibration token hashes the calibration block only; geometry token hashes the full summary that embeds `calibration` + `calibration_hash`, so a line edit stales only the geometry token while a calibration edit invalidates both.

**Separate ledger file precedent** (`src/kcs_core/reconcile.py:217-221`):
```python
def _remaining_approvals(run_dir: Path) -> list[dict]:
    path = run_dir / "remaining_approvals.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))
```
Gate-tagged rows in `approvals.json` or a new `pdf_approvals.json` are both viable (discretion); whichever is chosen must be added to `audit.LEDGERS`.

**Anti-pattern to avoid** (`src/kcs_core/profile.py:264-270`): `confirm_section` still hardcodes `reviewer="human"` — new PDF/image approvals must NOT copy this; they take `reviewer` + `driver` parameters and persist `official_provenance`.

---

### `src/kcs_core/run.py` — EXTEND `_SUPPORTED_SUFFIXES`

**Analog:** itself (`src/kcs_core/run.py:16, 64-68`).
```python
_SUPPORTED_SUFFIXES = {"dwg", "xlsm", "pdf", "xlsx", "csv"}
...
suffix = path.suffix.lstrip(".").lower()
if suffix not in _SUPPORTED_SUFFIXES:
    errors.append(f"unsupported file type: {path}")
    continue
records.append((path, suffix.upper()))
```
Add image suffixes (`png`, `jpg`, `jpeg`, `tif`, `tiff`) to the set only; `sha256_file` (`run.py:26-31`) is type-agnostic and unchanged. Error text stays lowercase-suffix based.

---

### `src/kcs_core/audit.py` — EXTEND LEDGERS + geometry projection

**Analog:** itself.

Fixed ledger tuple to extend (`src/kcs_core/audit.py:20`):
```python
LEDGERS = ("approvals", "remaining_approvals", "lift_approvals", "dossier_approvals")
```

Explicit projection — new summary fields do NOT flow automatically (`src/kcs_core/audit.py:155-201`, key lines 189-200):
```python
sections.append(
    {
        "section_id": sid,
        "station": summary.get("station"),
        "roles": summary.get("roles") or {},
        "closures": summary.get("closures") or [],
        "lobes": summary.get("lobes") or [],
        "repairs": summary.get("repairs") or [],
        "entities": chain,
        "kinds": section_areas.get("kinds") or {},
    }
)
```
Add named keys deliberately: source page/region, calibration anchors, H/V scales, tim/datum, effective transform, raster-draft provenance. Nothing else in audit changes; the docstring contract (read persisted artifacts only, never recompute, `audit.py:1-9`) holds.

AEA-step reader is filename-bound (`src/kcs_core/audit.py:48-76`):
```python
for source, name in (("volume", "volume.json"), ("remaining", "remaining_volume.json")):
    volume = _load(run_dir / name)
    if not volume:
        continue
```
If the bridge writes a new volume filename, extend this tuple; otherwise reuse `write_volume`-shaped output so no change is needed.

---

### `src/kcs_cli/main.py` — EXTEND

**Analog:** itself.

Import block (`src/kcs_cli/main.py:1-37`): module docstring "Thin argparse driver over kcs_core. No business logic here"; all ops imported from `kcs_core.ops`, `render_envelope` is the only renderer.

Subcommand registration pattern (`src/kcs_cli/main.py:349-364` `discover`/`confirm`):
```python
p_discover = sub.add_parser("discover", help="propose sections in a CAD region")
p_discover.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
...
p_discover.set_defaults(func=_cmd_discover)
```
Envelope render + exit codes (`src/kcs_cli/main.py:75-99` `render_envelope`): artifacts to stdout, errors to stderr, paused prints one `unresolved:` line per checkpoint, returns `exit_code(status)`. New `kcs pdf-*` subcommands must reuse `render_envelope` — no bespoke printing (T-06-05).

---

### `src/kcs_mcp/server.py` — EXTEND typed tools

**Analog:** itself.

Module contract (`src/kcs_mcp/server.py:1-9`): "One @mcp.tool per INTEGRATE capability ... no generic operation dispatcher (D-09), no nested AutoCAD/Excel MCP ... Every tool wraps one kcs_core.ops.op_* and returns json.dumps(envelope, ensure_ascii=False) so Decimal strings survive (GP-5)".

Tool shape (`src/kcs_mcp/server.py:31-51` `start`, and `84-88` `discover`):
```python
@mcp.tool()
def discover(run: str, dxf: str, region: str, assign: str | None = None) -> str:
    """Propose sections in a CAD region ("xmin,ymin,xmax,ymax"); assign is the
    run-relative role-assignment JSON when given."""
    return _dumps(ops.op_discover(run, dxf, region, assign=assign))
```
One typed tool per new `op_pdf_*`, approval tools take an explicit `reviewer: str` and pass `driver="mcp"`.

---

### Tests (Wave 0)

**Analog for run/summary setup:** `tests/test_kcs_mcp.py:73-80` `_fixture_run` (start_run core-direct, real writers via CLI) and `tests/conftest.py:30-64` `build_tracer_summary` — the canonical confirmed-summary shape every gate consumes:
```python
return {
    "section_id": section_id,
    "station": {"original": "Km30+620", "metres": "30620", "canonical_id": "30620"},
    "roles": {"existing": [...], "design": [...], "as-built": [], "k-boundary": []},
    "closures": [...],
    "not_applicable": {...},
    "units": "metres",
    "units_confirmed": True,
    "lobes": [], "repairs": [], "assignment": {}, "blocked": False,
    "entities": {...},
}
```
PDF/image summaries extend this shape with `source`, `page`, `region`, `calibration`, `calibration_hash` — the confirm/area/audit code paths then behave identically.

**Analog for Decimal/fail-closed math tests:** `tests/test_calc.py` (existing AEA + invalid-range tests; same style, pytest, `tmp_path` runs). Test files use `write_json` from `conftest.py:83-84` and lazy imports for not-yet-written modules (pattern: `tests/test_kcs_mcp.py:3-8` — imports inside test functions so collection succeeds).

**Synthetic PDF fixture — no analog in repo.** Build in-test with PyMuPDF per RESEARCH.md Code Examples (`pymupdf.open(); doc.new_page(width=842, height=595)`, `page.new_shape()`, `page.insert_text((50, 50), "Km30+620")`, `doc.save(path)`). No binary fixtures, no AutoCAD (`requires_acad` is reserved for the D-16 UAT item only).

---

## Shared Patterns

### 1. Error envelope + typed error
**Source:** `src/kcs_core/ops.py:83-106, 118-120`; `src/kcs_core/cad.py:22-25`
**Apply to:** `pdfimg.py`, all new `op_pdf_*` ops, CLI/MCP wrappers.
```python
class PdfImgError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
# in each op: except PdfImgError as e: return _error_envelope(e)
```

### 2. Proposal/approval separation (D-11/D-14)
**Source:** `src/kcs_core/ops.py:139-146, 343-387, 563-580`
**Apply to:** `op_pdf_calibration_propose` / `op_pdf_calibration_approve` / `op_pdf_geometry_propose` / `op_pdf_geometry_approve`. Propose = `_proposal_triple` + checkpoint on envelope, no ledger write. Approve = required-arg guard, `_official_reviewer_error`, token writer.

### 3. Content-hash token binding
**Source:** `src/kcs_core/profile.py:86-124`; gate-check precedent `src/kcs_core/reconcile.py:224-245`
**Apply to:** both PDF approval gates and the bridge's compute gate. `token_valid`-style check before any compute; hash of the exact canonical payload.

### 4. Decimal everywhere / no float contamination
**Source:** `src/kcs_core/cad.py:82,96-98` (`Decimal(str(x))`), `src/kcs_core/geometry.py:252-256` (Decimal `_distance`), `src/kcs_core/run.py:72-74` (`_metres` never `float()`)
**Apply to:** all anchor coordinates, scales, transforms, page-space distances, and every serialized quantity (Decimal as JSON strings).

### 5. Read-only sources + run-local artifacts + path guard
**Source:** `src/kcs_core/cad.py:176-191` (`require_working_dxf`), `src/kcs_core/run.py:26-31` (`sha256_file`)
**Apply to:** every PDF/image artifact write and the overlay "fresh open, never save the source" rule (D-13).

### 6. Driver parity: CLI renders, MCP serializes
**Source:** `src/kcs_cli/main.py:75-99` (`render_envelope`), `src/kcs_mcp/server.py:22-23` (`_dumps`)
**Apply to:** every new op. No printing in ops (`src/kcs_core/ops.py:1-7` docstring: "Ops never print ... Orchestration here is the single home").

### 7. Explicit audit projection
**Source:** `src/kcs_core/audit.py:20, 155-201`
**Apply to:** the audit extension — add new summary keys and any new ledger to the named field lists explicitly; nothing flows implicitly.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| PyMuPDF page/thumbnail/path/words extraction in `pdfimg.py` | service | file-I/O | No PyMuPDF code exists in `src/` (pymupdf is dev-group only, `pyproject.toml:46-49`); use RESEARCH.md probe-verified snippets as the pattern source |
| Overlay draw-on-copy rendering (`new_shape`/`draw_*`/`commit(overlay=True)` + `get_pixmap`) | utility | file-I/O | No precedent; RESEARCH.md Code Example "Thumbnail + overlay on a copy" is the pattern |
| Raster image opened as one-page document (`pymupdf.open(stream=..., filetype="png")`) | utility | file-I/O | No precedent; RESEARCH.md documents the probe (page.rect = px x 72/96) |
| Calibration derivation/validation (H/V anchors -> Decimal scales, y-flip transform) | utility | transform | New numeric code by design (research: "the only genuinely new numeric code in this phase"); mirror `geometry._distance` Decimal style |
| Synthetic in-test PDF fixture | test utility | file-I/O | No precedent; RESEARCH.md snippet |

## Metadata

**Analog search scope:** `src/kcs_core/`, `src/kcs_cli/`, `src/kcs_mcp/`, `tests/`, `pyproject.toml`
**Files read in full or targeted:** `ops.py`, `profile.py`, `cad.py`, `reconcile.py`, `run.py`, `audit.py`, `geometry.py`, `kcs_cli/main.py`, `kcs_mcp/server.py`, `tests/conftest.py`, `tests/test_kcs_mcp.py`, `pyproject.toml`
**Git tracking:** all analog paths verified tracked via `git ls-files` (no gitignored mirrors named)
**Pattern extraction date:** 2026-09-05