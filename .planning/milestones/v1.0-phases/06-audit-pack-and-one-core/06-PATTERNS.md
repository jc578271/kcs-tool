# Phase 6: Audit Pack and One Core - Pattern Map

**Mapped:** 2026-09-05
**Files analyzed:** 14 (7 new, 7 modified)
**Analogs found:** 13 / 14 (1 no in-repo analog: `tests/test_kcs_mcp.py` async MCP client)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/ops.py` (NEW) | service (operation layer) | request-response | `src/kcs_cli/main.py` handler bodies (absorbed verbatim) | exact |
| `src/kcs_core/audit.py` (NEW) | service (read-only aggregator) | batch (read-only) | `src/kcs_core/dossier.py::checking_blocked` + `src/kcs_core/result.py` writers | role-match |
| `src/kcs_core/golden_gate.py` (NEW; or fold into golden.py) | service (gate) | request-response | `src/kcs_core/run.py::verify_sources` + `src/kcs_core/area.py::assert_writable` | exact |
| `src/kcs_mcp/server.py` + `__init__.py` + `__main__.py` (NEW) | adapter (transport) | request-response | `D:/projects/autocad-mcp/src/autocad_mcp/server.py` (external reference, see caveat) | role-match |
| `tests/test_golden_gate.py` (NEW) | test | — | `tests/test_golden.py` | exact |
| `tests/test_audit.py` (NEW) | test | — | `tests/conftest.py` + `tests/test_golden.py` | role-match |
| `tests/test_ops.py` (NEW) | test | — | `tests/test_cli.py` | exact |
| `tests/test_kcs_mcp.py` (NEW) | test (async) | — | none in repo (RESEARCH Pattern 6 code example) | none |
| `src/kcs_core/golden.py` (MODIFY) | model/utility | transform | itself — `compare_to_fixture` lines 59-100 | exact (self) |
| `src/kcs_core/lift.py` (MODIFY) | service | request-response | itself — `assert_lift_writable` lines 432-482 | exact (self) |
| `src/kcs_core/dossier.py` (MODIFY) | service | request-response | itself — `assert_dossier_writable` lines 298-331 | exact (self) |
| `src/kcs_cli/main.py` (MODIFY) | adapter (CLI) | request-response | itself — `_cmd_volume` lines 157-168 | exact (self) |
| `pyproject.toml` (MODIFY) | config | — | itself — lines 6-11, 23-24 | exact (self) |
| `tests/conftest.py` (MODIFY) | test fixtures | — | itself | exact (self) |

**External-reference caveat:** `D:/projects/autocad-mcp/src/autocad_mcp/server.py` is a separate git repo on this machine, not part of kcs-tool. It is the only FastMCP 1.x reference available; copy only its server lifecycle pieces (FastMCP init, stderr-only logging, `mcp.run(transport="stdio")`, JSON-string returns). **Do NOT copy its consolidated `operation + data` dispatch pattern — D-09 explicitly forbids it** (one typed `@mcp.tool` per business op instead).

## Pattern Assignments

### `src/kcs_core/ops.py` (service, request-response) — NEW

**Analog:** `src/kcs_cli/main.py` — the orchestration bodies inside the `_cmd_*` handlers move here once; both CLI and MCP then call ops.

**Core pattern to lift verbatim** — `_cmd_volume` (main.py lines 157-168) becomes `op_volume`:
```python
def _cmd_volume(args: argparse.Namespace) -> int:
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
Ops version: same body, returns the D-10 envelope instead of printing — `{"status": "ok"|"error"|"paused"|"blocked", "data": ..., "artifacts": [...], "checkpoints": [...], "errors": [...]}`. `data` payloads must go through `kcs_core.result._to_dict` semantics (Decimals as strings).

**Helpers to move here** (currently private in main.py, no core home): `_resolve_run` (main.py lines 129-134), `_load_json` (main.py lines 326-329), `_latest_staging` (main.py lines 313-323), `_repo_templates_root` (main.py lines 292-295), `_dossier_counts` (main.py lines 298-310). CLI keeps importing them from ops (or ops re-exports) so there is one copy.

**Status mapping** — mirror existing CLI exit-code semantics (main.py `_cmd_check` line 126: `0 if status == "active" else 2`; `_cmd_areas` lines 538-542: prints "paused", returns 2 on paused run):
- exit 0 ↔ `status: "ok"`
- exit 1 ↔ `status: "error"` (core `XxxError.errors` list)
- exit 2 ↔ `status: "paused"` (unresolved checkpoints) or `"blocked"` (golden fail)

**Error contract** (every core module already follows it; ops must catch these, not invent new ones):
```python
# kcs_core/run.py:20-23 — the canonical error shape
class StartRunError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```
Same shape: `ProfileError` (profile.py:14-17), `AreaError` (area.py:19-22), `LiftError`, `DossierError`, `IngestError`, `VolumeError`, `CadError`, `GeometryError`, `ReconcileError`, `TemplateMapError`. ops maps `e.errors` → envelope `errors`.

**Operations to expose** (one `op_*` per D-09 tool; orchestration lifted from the matching `_cmd_*`): `op_start` (77-99), `op_check` (118-126), `op_ingest` (137-154), `op_volume` (157-168), `op_discover` (484-513), `op_confirm` (516-526), `op_areas` (529-542), `op_repair` (545-600), `op_remaining` (253-289), lift actions (171-243), dossier actions (332-459), plus new `op_verify_golden` and `op_audit_export`. Proposal and approval stay split per D-11 — lift `--preview` vs `--approve-section/--approve-range` and dossier `--manifest/--pdf` vs `--approve-manifest/--approve-pdf` become separate ops, never merged.

---

### `src/kcs_core/audit.py` (service, read-only batch aggregation) — NEW

**Analog:** `src/kcs_core/dossier.py::checking_blocked` — the established "walk persisted run artifacts, never reopen sources" pattern:

```python
# kcs_core/dossier.py:117-151 (excerpt)
def checking_blocked(run_dir: Path) -> list[str]:
    """Reasons that keep official XLSM/PDF closed (D-17). ..."""
    reasons: list[str] = []
    remaining = _load_json(run_dir / "remaining.json")
    rem_rows = (remaining or {}).get("rows", []) or []
    for row in rem_rows:
        status = row.get("status")
        if status in BLOCK_STATUSES:
            station = (row.get("station") or {}).get("original") or "?"
            reasons.append(f"{station}: {status}")
    areas = _load_json(run_dir / "areas.json")
    ...
    run = _load_json(run_dir / "run.json") or {}
```
Copy: `json.loads(path.read_text(encoding="utf-8"))` per artifact, tolerate missing files, accumulate reasons/rows. Audit reads the same artifact set: `run.json` (source path/size/sha256, run.py:140-166), `profile_snapshot.json` (profile.py:165-189), `summaries/*.json`, `repairs.json`/`repick.json`, `areas.json` (area.py:320-366 payload shape), `volume.json`/`remaining_volume.json` (VolumeResult shape with per-interval `from_m/to_m/length/a1/a2/volume`, result.py:147-155), `remaining.json`, `previews/*.json` + `lift_profile.json` + `commit.json`, `dossier/` artifacts, the four ledgers (`approvals.json`, `remaining_approvals.json`, `lift_approvals.json`, `dossier_approvals.json`).

**Serialization to reuse** — never add a second Decimal path:
```python
# kcs_core/result.py:14-16, 181-184
def _to_dict(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    ...
def _dump(path: Path, obj) -> None:
    path.write_text(
        json.dumps(_to_dict(obj), ensure_ascii=False, indent=2), encoding="utf-8"
    )
```
`ensure_ascii=False` is mandatory everywhere (Vietnamese headers; ING-06).

**Immutable-vs-draft write** — copy the atomic write + refuse-overwrite combo:
```python
# kcs_core/dossier.py:92-114 (excerpt)
def _write_json_atomic(path: Path, payload) -> Path:
    """Write payload as UTF-8 JSON to path atomically (temp file + os.replace). ..."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.{os.getpid()}.tmp"
    try:
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        os.replace(tmp, path)
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return path
```
- `audit-DRAFT.json`: overwriteable draft (use `_write_json_atomic`).
- `audit.json`: refuse if exists — raise `AuditError(["audit.json already exists ..."])`, mirroring how `promote_pair` refuses overwrites (`_unique_stem_paths` gives `-2, -3...` suffixes instead, dossier.py:1004).

**Approval-token shapes the classifier must read** (legacy rows lack the new D-14 fields — label `provenance: "legacy"` with a `missing` list, never invent values):
```python
# kcs_core/result.py:72-78 (approvals.json row)
{
    "section": obj.section,
    "summary_hash": obj.summary_hash,
    "approved": obj.approved,
    "reviewer": obj.reviewer,
}
# kcs_core/lift.py:517-522 (section token) and 532-538 (range token, adds "gate": "range", "range")
{"section": section_id, "summary_hash": ..., "approved": True, "reviewer": reviewer}
# kcs_core/dossier.py:972-980 (pdf token; gate: "pdf") and 1049-1057 (promote row: gate "promote" + xlsm_sha256/pdf_sha256, no reviewer/hash fields)
```
`_last_dossier_token` (dossier.py) and `area._token` (area.py:225-237) are the existing "last row wins" resolution patterns; the audit classifier instead annotates **every** row with `effective/superseded/rejected/stale` + reason (D-15), keeping the approved hash and the replacing hash.

**Content-hash binding** — reuse, do not reimplement:
```python
# kcs_core/profile.py:85-98
def summary_hash(summary: dict) -> str:
    """sha256 of the canonical summary JSON (D-05)."""
    return hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

def token_valid(token, summary: dict) -> bool:
    ...
```

---

### `src/kcs_core/golden_gate.py` (service, request-response gate) — NEW (or extend golden.py)

**Analog A — the comparator being extended** (`src/kcs_core/golden.py`, whole file is 100 lines):

```python
# kcs_core/golden.py:13-24 — the ONLY quantization in the project; gate reuses it
class GoldenProfile:
    version = "v1"
    places = Decimal("0.01")
    def round_report(self, value: Decimal) -> Decimal:
        return value.quantize(self.places, rounding=ROUND_HALF_UP)

# kcs_core/golden.py:59-100 — compare_to_fixture: raises at FIRST mismatch (D-06 forbids this
# for the gate; keep the function untouched for the Phase 2 contract, add a collecting walker)
def compare_to_fixture(result, fixture, source: str = "fixture") -> None:
    profile = GoldenProfile()
    series = fixture["series"]
    intervals = result.intervals[series]
    displayed = fixture["displayed_intervals"]   # <-- line 69: KeyError on the K98 fixture (GP-1)
    for i, (interval, expected) in enumerate(zip(intervals, displayed)):
        actual = str(profile.round_report(interval.volume))
        if actual != expected:
            raise GoldenMismatch(source=source, location=..., expected_display=...,
                actual_display=..., operands={"L": ..., "A1": ..., "A2": ..., "V": ...},
                formula=result.formula, profile_version=result.profile_version,
                policy="2 decimal places, ROUND_HALF_UP")
```
The mismatch-row field set to carry into `golden_report.json` rows is exactly the `GoldenMismatch` attribute set (golden.py:33-56) plus typed locators (D-07): `{"domain": "aea"|"lift"|"workbook", ...domain keys...}`. A report row keeps **every** applicable locator.

**GP-1 verified:** `tests/golden/k98_km30087_km30220.json` has keys `profile_version, range_start, range_end, series, stations, lengths, displayed_total, excluded_pegs` — **no `displayed_intervals`**. The collecting comparator must branch: compare `displayed_intervals` when present, `lengths` when present, always `displayed_total`. K95 fixture (11 stations, 10 intervals, total `73484.24`) exercises the interval path.

**Analog B — the recoverable-state gate** (`src/kcs_core/run.py::verify_sources`, lines 173-206). Copy the re-verify structure but **never** touch `run.json.status` (GP-3):
```python
def verify_sources(run_dir: Path) -> str:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["status"] == "locked":
        return "locked"
    lock = None
    for rec in manifest["sources"]:
        ...
        actual = sha256_file(path)
        if actual != rec["sha256"]:
            lock = {"reason": "source_hash_mismatch", "path": rec["path"],
                    "expected": rec["sha256"], "actual": actual}
            break
    if lock is not None:
        manifest["status"] = "locked"   # permanent tamper lock — golden gate must NOT reuse this
        ...
```
Golden block state goes to a separate append-only `golden_state.json` (rows `{fingerprint, result: pass|fail, at, report}`; fingerprint = sha256 over GoldenProfile.version + fixture sha256s + core version + policy string). A later fresh pass supersedes, never erases, failed rows.

**Analog C — errors-accumulation gate** (`src/kcs_core/area.py::assert_writable`, lines 399-445): collect all gate errors into one `errors` list, raise `AreaError(errors)` at the end. The shared `assert_official_writable` composes: `verify_sources` → `assert_writable(run_dir, range_id=...)` → `verify_golden()` (both fixtures, inline — D-08 forbids a cached pass flag).

**Analog D — fixture-driven compute for the gate** (`tests/test_golden.py:20-35`, reusable in the gate itself so it never opens Excel):
```python
def _table_from_fixture(fixture):
    """Build a TabularTable in-memory from a committed golden fixture's station
    areas so pytest never opens Excel or the binary workbooks (QTY-03)."""
    series = fixture["series"]
    rows = [
        TableRow(
            Station(entry["metres"], Decimal(entry["metres"]), entry["metres"]),
            {series: Decimal(entry["area"])},
            {},
        )
        for entry in fixture["stations"]
    ]
    mapping = TabularMapping(sheet=None, station_col="station", areas=[SeriesMapping(series, series)])
    return TabularTable(mapping=mapping, rows=rows)
# then: compute_aea(table, fixture["range_start"], fixture["range_end"]) → compare_to_fixture
```
File digests for fixture identities: `kcs_core.run.sha256_file` (run.py:26-31).

---

### `src/kcs_core/lift.py` (MODIFY) and `src/kcs_core/dossier.py` (MODIFY) — shared official-write guard

**Analog (self):** both write gates already funnel through `area.assert_writable`; Phase 6 inserts one shared `assert_official_writable` between them so DWG commit and dossier promotion cannot diverge (D-05).

```python
# kcs_core/lift.py:432-482 (excerpt) — the pattern assert_dossier_writable mirrors
def assert_lift_writable(run_dir, section_ids=None, range_id=None, output_path=None) -> None:
    section_ids = list(section_ids or [])
    status = verify_sources(run_dir)
    if status != "active":
        raise LiftError([f"run is {status}; refusing to write a lift DWG (D-13)"])
    ...
    try:
        assert_writable(run_dir, range_id=range_id)          # <-- shared checkpoint gate
    except AreaError as e:
        raise LiftError(list(e.errors)) from e
    if output_path is not None:
        op = Path(output_path)
        op = op if op.is_absolute() else (run_dir / op)
        resolved = op.resolve()
        manifest = loads((run_dir / "run.json").read_text(encoding="utf-8"))
        for rec in manifest.get("sources", []):
            if resolved == Path(rec["path"]).resolve():
                raise LiftError([f"output path {resolved} is a recorded source (T-04-01)"])
        if not resolved.is_relative_to(run_dir.resolve()):
            raise LiftError([f"output path {resolved} escapes the run directory (T-04-02)"])
        if resolved.suffix.lower() != ".dwg":
            raise LiftError([f"output path must end in .dwg: {resolved}"])
    return None
```
```python
# kcs_core/dossier.py:298-331 (excerpt) — same shape, DossierError + .xlsm
def assert_dossier_writable(run_dir, range_id, output_path=None) -> None:
    run_dir = Path(run_dir)
    status = verify_sources(run_dir)
    if status != "active":
        raise DossierError([f"run is {status}; refusing an official XLSM (D-13)"])
    blocked = checking_blocked(run_dir)
    if blocked:
        raise DossierError([f"official XLSM write blocked: {reason} (D-17)" for reason in blocked])
    try:
        assert_writable(run_dir, range_id=range_id)
    except AreaError as e:
        raise DossierError(list(e.errors)) from e
    # ... identical source/containment/suffix checks (T-05-01, T-05-03)
```
**Change:** each gate keeps its own header checks (lift: previews/tokens; dossier: `checking_blocked`) and output-path containment, then calls the new shared `assert_official_writable(run_dir, range_id=...)` in place of the bare `assert_writable` call. That adds the fresh golden gate to both paths. Call sites that must pass through it: `build_commit_instructions` (lift.py:541-550, calls `assert_lift_writable` at line 550) and `promote_pair` (dossier.py:983-1045, calls `assert_dossier_writable` at line 1045). Keep the existing D-13 token vocabulary in error strings (`(D-13)`, `(T-04-01)` style suffixes).

---

### `src/kcs_mcp/server.py`, `__init__.py`, `__main__.py` (adapter, request-response) — NEW

**Analog (external reference):** `D:/projects/autocad-mcp/src/autocad_mcp/server.py` — FastMCP 1.x lifecycle only.

```python
# autocad_mcp/server.py:9, 25, 527-550 (lifecycle pieces to copy)
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("autocad-mcp")
...
def main():
    """Run the MCP server on stdio transport."""
    import logging
    import sys
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)],   # <-- stderr only: stdout owns JSON-RPC (GP-6)
    )
    ...
    mcp.run(transport="stdio")
```
**Do NOT copy** the `operation: str, data: dict | None` consolidated dispatch (server.py lines 33-80 et al.) — D-09 forbids it. kcs-tool shape (RESEARCH Pattern 2):
```python
import json
from mcp.server.fastmcp import FastMCP
from kcs_core import ops

mcp = FastMCP("kcs")

def _envelope(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False)   # JSON-string return avoids FastMCP/pydantic coercion of dict+Decimal (GP-5)

@mcp.tool()
def volume(run: str, start: str, end: str, series: list[str] | None = None) -> str:
    """Compute AEA volumes for a chainage range; returns the standard envelope."""
    return _envelope(ops.op_volume(run, start, end, series=series))

if __name__ == "__main__":
    mcp.run(transport="stdio")
```
- One `@mcp.tool()` per business op (D-09); approval tools (`lift_approve_section`, `lift_approve_range`, `dossier_approve_manifest`, `dossier_approve_pdf`) are separate from proposal tools (`lift_preview`, `dossier_manifest`, `dossier_pdf`) per D-11; plus `verify_golden`, `audit_export`.
- `__main__.py` calls the `main()`/`mcp.run()` entry so `python -m kcs_mcp` works (Antigravity registration: `command: .venv/Scripts/python.exe`, `args: ["-m", "kcs_mcp"]`).
- ops must never `print()` to stdout (GP-6) — the envelope is the only channel.

---

### `src/kcs_cli/main.py` (MODIFY — adapter refactor)

**Analog (self):** handlers become parse → `ops.op_*` → render. Current orchestration in `_cmd_*` moves to ops; CLI keeps only argument coercion, printing, and exit codes.

```python
# main.py:814-818 — entry point unchanged in shape
def main(argv: list[str] | None = None) -> int:
    _reconfigure_utf8()
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
```
```python
# main.py:798-812 — keep: UTF-8 reconfigure for Vietnamese paths (WR-07)
def _reconfigure_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            pass
```
- Render rule per D-06/D-10: print artifact paths (as today), first golden mismatch + mismatch count + `golden_report.json` path on failure; never dump the full report to stdout.
- Exit codes stay 0/1/2 per the status mapping above.
- **D-14 (GP-4 verified):** `--reviewer` defaults to `"human"` at main.py:696 (lift) and 791-792 (dossier); `confirm_section` writes `reviewer="human"` (profile.py:242). Keep `"human"` valid for draft/non-official tokens, but argparse must reject a missing/literal-`"human"` reviewer on official-gate actions (`--approve-section`, `--approve-range`, `--commit`, `--approve-manifest`, `--approve-pdf`) and ops must pass `driver="cli"`, tz-aware timestamp, and core version into the new provenance fields.

---

### `pyproject.toml` (MODIFY — config)

**Analog (self):** existing blocks to extend in place.
```toml
# pyproject.toml:6-11  — add "mcp[cli]>=1.17,<2" here (upper bound mandatory, GP-7)
dependencies = [
    "ezdxf>=1.4.4,<2",
    "openpyxl>=3.1.5,<4",
    "pywin32>=312",
    "shapely==2.1.2",
]
# pyproject.toml:23-24 — add the new package
[tool.hatch.build.targets.wheel]
packages = ["src/kcs_core", "src/kcs_cli"]   # -> + "src/kcs_mcp"
```

### `tests/conftest.py` (MODIFY — test fixtures)

**Analog (self):** already carries the shared helper style for run-dir building:
```python
# tests/conftest.py:30-64 (excerpt) — build_tracer_summary: canonical confirmed summary
# with real entity handles; and a plain json writer:
def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
```
Add: an `anyio_backend` fixture (`anyio` arrives transitively with `mcp`; fallback A1 = `pytest-asyncio`). If parity tests need a full Phase-1..5 fixture run, add one builder here in this same style (RESEARCH Wave-0 gap).

---

### `tests/test_golden_gate.py` (NEW — test, AUD-02)

**Analog:** `tests/test_golden.py` — fixture-path constants, in-memory table builder, exact-string asserts, no Excel/CAD.
```python
# tests/test_golden.py:14-17, 55-62 (excerpt)
FIXTURE = Path(__file__).parent / "fixtures" / "k95_design.csv"
GOLDEN = Path(__file__).parent / "golden"
K95_FIXTURE = GOLDEN / "k95_km30620_km30800.json"
K98_FIXTURE = GOLDEN / "k98_km30087_km30220.json"
...
def test_k95_total():
    fixture = json.loads(K95_FIXTURE.read_text(encoding="utf-8"))
    table = _table_from_fixture(fixture)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    ...
    assert str(result.totals_displayed["design"]) == fixture["displayed_total"]
```
Cover: collecting comparator over both fixtures (including the K98 no-`displayed_intervals` shape, GP-1), `golden_report.json` contents + mismatch count, typed locators (D-07 schema), recoverable `golden_state.json` block that does **not** set `run.json.status = "locked"` (GP-3), official writes refused on fail and allowed after a fresh pass, `compare_to_fixture` still passes untouched (regression).

### `tests/test_audit.py` (NEW — test, AUD-01)

**Analog:** `tests/conftest.py::build_tracer_summary` + `write_json` (build a run dir in `tmp_path`, confirm sections, then run the audit builder); assert the audit embeds source hashes, mapping version, entity ids, polygons/areas (Decimal-as-string), AEA steps, approval classification; assert `audit.json` refuses overwrite and `audit-DRAFT.json` is produced while paused.

### `tests/test_ops.py` (NEW — test, RUN-01 envelope)

**Analog:** `tests/test_cli.py` — in-process driver invocation, no subprocess:
```python
# tests/test_cli.py:6-7, 21-24 (excerpt)
from kcs_cli import main as cli_main
...
rc = cli_main.main(["parse-station", "Km30+087"])
assert rc == 0
```
Cover: envelope keys exactly `{status, data, artifacts, checkpoints, errors}`; status→exit-code mapping; ops reuse of `_to_dict` string Decimals.

### `tests/test_kcs_mcp.py` (NEW — test, RUN-01 parity) — **no in-repo analog**

No async MCP test exists anywhere in the repo. Use RESEARCH Pattern 6 verbatim:
```python
import anyio, pytest, json
from mcp import ClientSession
from mcp.shared.memory import create_connected_server_and_client_session
from kcs_mcp.server import mcp as kcs_server

@pytest.mark.anyio
async def test_mcp_volume_envelope(tmp_path, anyio_backend):
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("volume",
            {"run": str(run_dir), "start": "Km30+620", "end": "Km30+800"})
        envelope = json.loads(result.content[0].text)
    assert envelope["status"] == "ok"
```
Parity test (D-12): build one fixture run; run the same op core-direct / via `cli_main.main([...])` / via MCP tool; delete only declared transport keys (`driver`, timestamps, absolute path prefixes) and compare full canonical payload + artifact bytes.

## Shared Patterns

### Errors-as-list domain exceptions
**Source:** `src/kcs_core/run.py:20-23` (same shape in profile.py:14, area.py:19, lift.py, dossier.py)
**Apply to:** `ops.py` (catch and map), `audit.py` (`AuditError`), `golden_gate.py` (`GoldenGateError`)
```python
class StartRunError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```

### Decimal-as-string + ensure_ascii=False JSON
**Source:** `src/kcs_core/result.py:14-16, 181-184` (`_to_dict`, `_dump`)
**Apply to:** ops envelope `data`, audit pack, golden report operands, MCP `_envelope`. Never `str()` a float result; never `json.dumps` without `ensure_ascii=False`.

### Content-hash approval binding
**Source:** `src/kcs_core/profile.py:85-98` (`summary_hash`, `token_valid`)
**Apply to:** audit approval classification (D-13/D-15), golden-state fingerprint, new provenance fields on official tokens (D-14/D-16: keep summary text + canonical payload + hash at decision time).

### Gate: verify_sources → checkpoint gates → output containment
**Source:** `src/kcs_core/lift.py:432-482`, `src/kcs_core/dossier.py:298-331`, both over `src/kcs_core/area.py:399-445::assert_writable`
**Apply to:** the new `assert_official_writable` (adds fresh both-fixture golden verify between checkpoints and write; writes `golden_report.json` + `golden_state.json` on fail; never touches the tamper lock).

### Atomic JSON sidecar writes
**Source:** `src/kcs_core/dossier.py:92-114` (`_write_json_atomic`)
**Apply to:** `audit.json` / `audit-DRAFT.json`, `golden_report.json`, `golden_state.json` (crash-safe; same pattern the dossier sidecars already use).

### Append-only ledger append
**Source:** `src/kcs_core/result.py:211-222` (`write_approvals`), 288-299 (`write_lift_approvals`); dossier `write_dossier_approvals`
**Apply to:** `golden_state.json` history rows (append, supersede-on-pass, never erase — D-08).

### Adapter purity (no business logic in CLI or MCP)
**Source:** `src/kcs_cli/main.py:1-2` docstring — "Thin argparse driver over kcs_core. No business logic here; the same core functions are wrapped by the MCP driver in Phase 6."
**Apply to:** `ops.py` is the one orchestration home; CLI renders envelopes, MCP serializes them; neither recomputes (project constraint: one calculation core; no nested MCP).

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `tests/test_kcs_mcp.py` | test (async) | event-driven (stdio/memory transport) | No async/MCP test exists in the repo; anyio + `mcp.shared.memory` client is new. Use RESEARCH Pattern 6. |

Partial external: `src/kcs_mcp/server.py` has its FastMCP reference in a different repo (`D:/projects/autocad-mcp`), with its dispatch pattern explicitly forbidden by D-09.

## Metadata

**Analog search scope:** `src/kcs_core/*.py`, `src/kcs_cli/main.py`, `tests/`, `pyproject.toml`, external `D:/projects/autocad-mcp/src/autocad_mcp/server.py`
**Files scanned:** ~20 (read in full: golden.py, run.py, result.py, profile.py, area.py, main.py, pyproject.toml, conftest.py, test_golden.py, test_cli.py, K98 golden fixture, autocad-mcp server.py; targeted reads: lift.py 400-600, dossier.py 80-154/290-364/960-1058; all named analogs verified git-tracked via `git ls-files`)
**Pattern extraction date:** 2026-09-05