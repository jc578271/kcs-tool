# Phase 5: KCS Dossier Export - Pattern Map

**Mapped:** 2026-09-02
**Files analyzed:** 8 (3 new modules, 2 new test files, 3 modified)
**Analogs found:** 8 / 8

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/office.py` (NEW) | service (host boundary) | file-I/O + request-response | `src/kcs_core/lift.py` (`write_preview_dxf` copy2 + host boundary) | role-match |
| `src/kcs_core/template_map.py` (NEW) | model + utility | transform | `src/kcs_core/profile.py` (hash/token + dataclass models) | role-match |
| `src/kcs_core/dossier.py` (NEW) | service (orchestrator) | CRUD + file-I/O | `src/kcs_core/lift.py` (`assert_lift_writable` + `build_commit_instructions`) | exact |
| `src/kcs_core/result.py` | analog only (not modified) | CRUD | existing `_dump` / ledger-append | declined — `dossier.py` copies that shape for sidecars |
| `src/kcs_cli/main.py` (MOD) | controller | request-response | `src/kcs_cli/main.py` `_cmd_lift`/`_cmd_remaining` | exact |
| `tests/test_dossier.py` (NEW) | test | CRUD | `tests/test_lift.py` | exact |
| `tests/test_office.py` (NEW) | test (integration) | file-I/O | `tests/test_lift.py` + `tests/conftest.py` | role-match |
| `pyproject.toml` (MOD) | config | — | existing `dependencies` block | exact |

## Pattern Assignments

### `src/kcs_core/office.py` (service, file-I/O + request-response)

**Analog:** `src/kcs_core/lift.py` (host boundary + `shutil.copy2`), `src/kcs_core/tabular.py` (workbook open/read)

**Imports pattern** (lift.py:11-23):
```python
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import shutil
import win32com.client  # NEW: only module that touches Excel COM
```
Note: `win32com.client` is a new import; `shutil` already used in lift.py:17 and main.py:6.

**Host-boundary + byte-copy pattern** (lift.py:607-664 `write_preview_dxf`):
```python
# office.py — the ONLY module that touches Excel COM (D-02)
def fill_and_recalc(template: Path, staging: Path, writes: dict[str, dict[str, object]]) -> dict:
    shutil.copy2(template, staging)  # D-02: byte-copy preserves VBA/ActiveX/OLE/print
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    try:
        wb = excel.Workbooks.Open(str(staging), UpdateLinks=0)  # never update external links
        for sheet, cells in writes.items():
            ws = wb.Sheets(sheet)
            for ref, value in cells.items():
                ws.Range(ref).Value = value
        excel.CalculateFull()  # D-02: full recalc, not per-cell
        results = {sheet: {ref: ws.Range(ref).Value for ref in refs}
                   for sheet, refs in _mapped_derived.items()}
        wb.Save()  # stays .xlsm
        wb.Close(SaveChanges=False)
        return results
    finally:
        excel.Quit()
```
The `try/finally` with `excel.Quit()` mirrors lift.py's `finally`-style resource discipline. `shutil.copy2` pattern is lift.py:663 (`shutil.copy2(path, run_dir / "preview.dxf")`).

**PDF export pattern** (D-10..D-13):
```python
def export_pdf(staged_xlsm: Path, pdf_path: Path) -> None:
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False; excel.DisplayAlerts = False
    try:
        wb = excel.Workbooks.Open(str(staged_xlsm), UpdateLinks=0)
        wb.ExportAsFixedFormat(0, str(pdf_path), IgnorePrintAreas=False, OpenAfterPublish=False)
        wb.Close(SaveChanges=False)
    finally:
        excel.Quit()
```

**Error handling pattern:** No domain error class here — this is the host boundary. Raise `OSError`/`RuntimeError` on COM failure; the orchestrator (`dossier.py`) wraps them into a domain error. Do NOT put business rules in this module (host/core split, CLAUDE.md).

---

### `src/kcs_core/template_map.py` (model + utility, transform)

**Analog:** `src/kcs_core/profile.py` (hash/token + dataclass models), `src/kcs_core/reconcile.py` (fail-closed validation)

**Imports pattern** (profile.py:5-11):
```python
import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
```

**Content-bound approval token pattern** (profile.py:85-98 `summary_hash`/`token_valid`):
```python
def summary_hash(summary: dict) -> str:
    """sha256 of the canonical summary JSON (D-05)."""
    return hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

def token_valid(token, summary: dict) -> bool:
    if isinstance(token, ApprovalToken):
        return token.approved is True and summary_hash(summary) == token.summary_hash
    return token.get("approved") is True and summary_hash(summary) == token["summary_hash"]
```
Reuse `summary_hash`/`token_valid` directly (import from `kcs_core.profile`) for the print-manifest token (D-11), final PDF token (D-13), and cell-diff acceptance (D-05). Do not re-implement.

**Dataclass model pattern** (profile.py:37-42 `ApprovalToken`):
```python
@dataclass
class ApprovalToken:
    section: str
    summary_hash: str
    approved: bool
    reviewer: str
```
Model the template map, structural fingerprint, print manifest, and cell-diff report as plain dataclasses (matching `profile.py`/`reconcile.py`), not pydantic — the existing `result.py` JSON writers already handle Decimal-as-string serialization.

**Fail-closed validation pattern** (reconcile.py:64-101 `_validate_roles`):
```python
def _validate_roles(mapping: ReconcileMapping, errors: list[str]) -> None:
    """Fail-closed role map validation (A4, T-04-04): ... All problems collect into one."""
    if not mapping.bvtc or not mapping.bvtc.strip():
        errors.append("BVTC role is empty; failing closed (A4)")
    ...
```
D-08 structural fingerprint validation follows this exact pattern: collect every mismatch into one `errors` list, raise once, never partially accept.

**Print-set extraction pattern** (D-10, from RESEARCH Common Operation 1):
```python
import re
from openpyxl import load_workbook

def print_set_from_macro(template) -> list[str]:
    """Parse the `code in` sheet's VBA `Sub lnloc()` for the ordered Sheets(...).PrintOut calls."""
    wb = load_workbook(template, keep_vba=True, data_only=False)
    macro = wb["code in"]["A1"].value or ""
    return re.findall(r'Sheets\("([^"]+)"\)\.PrintOut', macro)
```
Read-only openpyxl inspection (matches tabular.py:161-162 dual-open `keep_vba=True`); never `save()`.

**Error class pattern** (reconcile.py:22-26):
```python
class ReconcileError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```

---

### `src/kcs_core/dossier.py` (service, CRUD + file-I/O)

**Analog:** `src/kcs_core/lift.py` (`assert_lift_writable` + `build_commit_instructions` + approval tokens)

**Imports pattern** (lift.py:11-23):
```python
from dataclasses import dataclass
from decimal import Decimal
from json import loads
from pathlib import Path

from kcs_core.area import AreaError, assert_writable
from kcs_core.profile import summary_hash, token_valid
from kcs_core.run import verify_sources
```

**Write-gate pattern** (lift.py:432-482 `assert_lift_writable`):
```python
def assert_lift_writable(run_dir, section_ids=None, range_id=None, output_path=None) -> None:
    status = verify_sources(run_dir)
    if status != "active":
        raise LiftError([f"run is {status}; refusing to write a lift DWG (D-13)"])
    ...
    try:
        assert_writable(run_dir, range_id=range_id)   # Phase 3 confirm tokens + range gate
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
    return None
```
`dossier.py` reuses `assert_writable(run_dir, range_id)` (area.py:399-445) as the XLSM/PDF write gate (D-09, D-05). Copy the output-path guard (never a recorded source, never escapes run dir) for the XLSM/PDF output paths.

**Orchestration pattern** (lift.py:541-590 `build_commit_instructions`):
```python
def build_commit_instructions(run_dir, section_ids, range_id, output_path) -> dict:
    section_ids = list(section_ids or _target_section_ids(run_dir))
    output = _resolve_output(run_dir, output_path)
    assert_lift_writable(run_dir, section_ids=section_ids, range_id=range_id, output_path=output)
    sections: list[dict] = []
    for sid in section_ids:
        preview_file = run_dir / "previews" / f"{sid}.json"
        canonical = loads(preview_file.read_text(encoding="utf-8"))
        sections.append({...})
    return {"output_path": str(output), "sections": sections, ...}
```
`dossier.check/select_template/manifest/fill/export_pdf` follow this: gate first (`assert_writable`), then load persisted JSON IR, then emit a payload. Never re-read geometry or recompute AEA (CONTEXT.md code_context).

**Never-overwrite unique-stem pattern** (run.py:39-45 `unique_run_dir`):
```python
def unique_run_dir(root: Path, label: str, now=None) -> Path:
    now = now or datetime.now()
    base = f"{now:%Y%m%d-%H%M%S}-{slugify(label)}"
    candidate, n = root / base, 2
    while candidate.exists():
        candidate, n = root / f"{base}-{n}", n + 1
    return candidate
```
D-09: the accepted XLSM/PDF pair uses a template-style stem and never overwrites an existing path. Copy this `while candidate.exists()` loop for `_unique_stem(out_dir, stem)`.

**Approval token pattern** (lift.py:511-538 `section_approval_token`/`range_approval_token`):
```python
def section_approval_token(run_dir, section_id, reviewer="human") -> dict:
    preview_file = run_dir / "previews" / f"{section_id}.json"
    if not preview_file.exists():
        raise LiftError([f"no persisted preview for section {section_id} (D-16)"])
    canonical = loads(preview_file.read_text(encoding="utf-8"))
    return {"section": section_id, "summary_hash": summary_hash(canonical),
            "approved": True, "reviewer": reviewer}
```
D-11/D-13 manifest and PDF approvals bind to `summary_hash` of the exact manifest/payload; a changed payload invalidates the prior approval.

**Checking XLSX build pattern** (D-14..D-17, from RESEARCH Common Operation 2):
```python
from openpyxl import Workbook
from openpyxl.styles import Font

def write_checking(run_dir, out_path, *, draft: bool) -> Path:
    wb = Workbook()
    ws = wb.active; ws.title = "Theo lý trình"   # D-14: one row per station
    ws.append(["STT", "Lý trình", "Diện tích", "Trạng thái"])
    aea = wb.create_sheet("Khoảng AEA")          # D-14: from/to, L, A1, A2, V
    aea.append(["Từ", "Đến", "L", "A1", "A2", "V"])
    lift = wb.create_sheet("Lớp K")              # D-15: one row per station/lift/component
    lift.append(["component_id", "K", "Lift", "Side", "t_cfg", "t_act",
                 "w_target", "w_achieved", "area", "partial", "clipped", "warnings"])
    if draft:
        ws.title = "Theo lý trình (DRAFT)"       # D-17: visibly marked
    wb.save(out_path)
    return out_path
```
Data sources: `run.json` stations, `areas.json`, `remaining.json` (ReconcileRow), `remaining_volume.json` (VolumeResult.intervals), `previews/*.json` (LiftComponent dicts). Never recompute AEA — read `VolumeResult` (calc.py:46-57).

---

### `src/kcs_core/result.py` (UNCHANGED — MOD declined)

Phase 5 does not modify this file. `dossier.py` writes the checking `.xlsx` and run-tree sidecars (`cell_diff.json`, `print_manifest.json`, `dossier_approvals.json`) using the same `json.dumps(..., ensure_ascii=False, indent=2)` and ledger-append shape as `_dump` / `write_lift_approvals`. Copy the analog; do not add `write_checking` / `write_manifest` / `write_cell_diff` here.

**Analog:** existing writers in the same file.

**Writer pattern** (result.py:248-252 `write_remaining_volume`):
```python
def write_remaining_volume(run_dir: Path, result: VolumeResult) -> Path:
    """Persist the three-series AEA result without clobbering volume.json."""
    path = run_dir / "remaining_volume.json"
    _dump(path, result)
    return path
```
Add `write_checking` / `write_manifest` / `write_cell_diff` writers following this exact shape: `path = run_dir / "<name>.json"`, `_dump(path, obj)` (result.py:181-184), return `path`. `_to_dict` (result.py:14-178) already serializes Decimal-as-string and `ensure_ascii=False` for Vietnamese.

**Ledger-append pattern** (result.py:211-222 `write_approvals`):
```python
def write_approvals(run_dir: Path, token) -> Path:
    path = run_dir / "approvals.json"
    if path.exists():
        ledger = json.loads(path.read_text(encoding="utf-8"))
    else:
        ledger = []
    ledger.append(_to_dict(token))
    path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
```
Use a separate ledger file per gate (as `write_remaining_approvals`/`write_lift_approvals` do) so manifest/PDF/cell-diff tokens stay valid independently.

---

### `src/kcs_cli/main.py` (MOD, controller, request-response)

**Analog:** existing `_cmd_lift` (main.py:156-228) and `_cmd_remaining` (main.py:238-274).

**Thin-handler pattern** (main.py:156-228 `_cmd_lift`):
```python
def _cmd_lift(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    section_id = args.section[0] if args.section else None
    try:
        if args.preview:
            ...
            write_preview(run_dir, section_id, preview_canonical(section))
            print(str(run_dir / "previews" / f"{section_id}.json"))
            return 0
        ...
    except (LiftError, AreaError, OSError, ValueError) as e:
        if isinstance(e, (LiftError, AreaError)):
            for err in e.errors:
                print(err, file=sys.stderr)
        else:
            print(str(e), file=sys.stderr)
        return 1
```
Add `kcs check` / `kcs dossier` / `kcs export` handlers: `_resolve_run(args.run)` (main.py:114-119), call core functions, print result paths, return 0/1/2. No business logic in the driver.

**Parser registration pattern** (main.py:494-517 `p_lift`):
```python
p_lift = sub.add_parser("lift", help="generate/preview/approve/commit a K95/K98 lift cut")
p_lift.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
action = p_lift.add_mutually_exclusive_group(required=True)
action.add_argument("--preview", action="store_true", ...)
p_lift.set_defaults(func=_cmd_lift)
```
Register new subparsers in `build_parser()` (main.py:418-560) with `set_defaults(func=...)`.

**UTF-8 console pattern** (main.py:563-576 `_reconfigure_utf8`): already called in `main()` (main.py:580); no change needed for Vietnamese paths.

---

### `tests/test_dossier.py` (NEW, test, CRUD)

**Analog:** `tests/test_lift.py`.

**Test structure pattern** (test_lift.py:1-67):
```python
"""... Wave 0 tests: ... (D-05..D-16)."""
import json
from decimal import Decimal
from pathlib import Path
import pytest
from kcs_core.lift import (...)
from kcs_core.profile import summary_hash, token_valid
from kcs_core.result import write_commit, write_lift_approvals, write_preview
from kcs_core.run import start_run

FIXTURE = Path(__file__).parent / "fixtures"
DUMMY = FIXTURE / "dummy_source.dwg"
```
Tests: `test_template_selection`, `test_fingerprint_fail_closed`, `test_cell_diff`, `test_manifest`, `test_checking_workbook`, `test_draft` (no Excel needed). Use `start_run` (run.py:118-170) to build a run dir, `write_*` writers to seed JSON IR, then assert on the returned payloads. Fixtures under `tests/fixtures/` (extracted template fingerprint + expected checking XLSX JSON).

---

### `tests/test_office.py` (NEW, test integration, file-I/O)

**Analog:** `tests/test_lift.py` structure + `tests/conftest.py` fixtures.

**Marking pattern** (per CLAUDE.md pytest section): mark Excel COM tests `requires_excel` so they skip when Excel/pywin32 absent:
```python
import pytest
pytestmark = pytest.mark.requires_excel
```
Tests: XLSM fill via Excel COM (D-02), PDF export + page checks (D-12/D-13). These are integration tests that need the real K95/K98 templates and Excel; they skip in CI without Excel.

---

### `pyproject.toml` (MOD, config)

**Analog:** existing `dependencies` block (pyproject.toml:6-10):
```toml
dependencies = [
    "ezdxf>=1.4.4,<2",
    "openpyxl>=3.1.5,<4",
    "shapely==2.1.2",
]
```
Add `"pywin32>=312",` to this list (RESEARCH: `uv add "pywin32>=312"`). No other pyproject change needed; pytest config (`pythonpath`, `addopts`, `testpaths`) already present.

## Shared Patterns

### Source-verification gate
**Source:** `src/kcs_core/run.py:173-206` `verify_sources`
**Apply to:** `dossier.py`, `office.py` (via dossier), all CLI handlers
```python
status = verify_sources(run_dir)
if status != "active":
    raise LiftError([f"run is {status}; refusing to ..."])
```
Every official XLSM/PDF write requires `verify_sources` active first (CONTEXT.md code_context).

### Write gate (XLSM/PDF)
**Source:** `src/kcs_core/area.py:399-445` `assert_writable`
**Apply to:** `dossier.py` fill/export_pdf
```python
try:
    assert_writable(run_dir, range_id=range_id)
except AreaError as e:
    raise LiftError(list(e.errors)) from e
```
Reuse directly; do not re-implement. `assert_writable` already enforces Phase 3 confirm tokens + lift range gate.

### Content-bound approval tokens
**Source:** `src/kcs_core/profile.py:85-98` `summary_hash`/`token_valid`
**Apply to:** `template_map.py`, `dossier.py` (manifest D-11, PDF D-13, cell-diff D-05)
```python
from kcs_core.profile import summary_hash, token_valid
token = {"gate": "print_manifest", "summary_hash": summary_hash(manifest),
         "approved": True, "reviewer": "human"}
# token_valid(token, manifest) re-checks the hash before export
```
A changed manifest/payload invalidates the prior approval.

### Decimal-as-string JSON + Vietnamese
**Source:** `src/kcs_core/result.py:14-184` `_to_dict`/`_dump`
**Apply to:** all new writers and persisted schemas
```python
def _dump(path: Path, obj) -> None:
    path.write_text(json.dumps(_to_dict(obj), ensure_ascii=False, indent=2), encoding="utf-8")
```
Never use builtin `round()`/float equality; quantize only at report cells with `GoldenProfile.round_report` (golden.py:23-24, 2 dp ROUND_HALF_UP).

### Domain error class
**Source:** `src/kcs_core/reconcile.py:22-26` (also lift.py:50-54, area.py:19-23, calc.py:14-18)
**Apply to:** `dossier.py`, `template_map.py`
```python
class DossierError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```
Every module defines its own `*Error` with an `errors: list[str]`; CLI handlers iterate `e.errors`.

### Never overwrite existing paths
**Source:** `src/kcs_core/run.py:39-45` `unique_run_dir`
**Apply to:** `dossier.py` XLSM/PDF promotion (D-09)
```python
candidate, n = out_dir / f"{stem}.xlsm", 2
while candidate.exists():
    candidate = out_dir / f"{stem}-{n}.xlsm"; n += 1
```

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/kcs_core/office.py` (Excel COM) | service | file-I/O | No existing Excel COM module in the repo (RESEARCH: "no office.py exists"). Pattern sourced from RESEARCH Common Operations 1-3 + lift.py host-boundary discipline. |
| `tests/test_office.py` (requires_excel) | test | file-I/O | No existing `requires_excel`-marked test. Marking convention from CLAUDE.md pytest section. |

## Metadata

**Analog search scope:** `src/kcs_core/`, `src/kcs_cli/`, `tests/`, `pyproject.toml`
**Files scanned:** 10 (run, area, profile, result, reconcile, lift, tabular, calc, golden, main, conftest, test_lift)
**Pattern extraction date:** 2026-09-02
