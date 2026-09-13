# Phase 10: Clear-Scan OCR and Uncertainty - Pattern Map

**Mapped:** 2026-09-13
**Files analyzed:** 9 (2 new, 7 extended)
**Analogs found:** 9 / 9

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/ocrimg.py` (NEW) | service (OCR executor + diagnostic + guard) | transform (render → OCR → map) + file-I/O | `src/kcs_core/pdfimg.py` | exact |
| `src/kcs_core/culvert.py` (EXTEND: OCR proposals, OCR grid, raster issues) | service (evidence store) | CRUD (JSON artifacts) | `src/kcs_core/culvert.py` (self: `propose_fields`, `propose_grid`, `group_issues`) | exact |
| `src/kcs_core/ops.py` (EXTEND: ocr-status / ocr propose / ocr grid ops) | service (op layer) | request-response (5-key envelope) | `src/kcs_core/ops.py` (self: `op_culvert_propose`, `op_culvert_grid_propose`) | exact |
| `src/kcs_cli/main.py` (EXTEND: culvert flags + new subcommand) | route (adapter) | request-response | `src/kcs_cli/main.py` (self: `_cmd_culvert`, `p_culvert` parser) | exact |
| `src/kcs_mcp/server.py` (EXTEND: same tools, parity) | route (adapter) | request-response | `src/kcs_mcp/server.py` (self: culvert tools) | exact |
| `tests/test_ocr_runtime.py` (NEW) | test | batch (unit, fixture-driven) | `tests/test_pdf_ingest.py` + `tests/test_office.py` (marker/skip) | role-match |
| `tests/test_culvert_evidence.py` (EXTEND: OCR fixture PDFs) | test | batch (unit, fixture-driven) | `tests/test_culvert_evidence.py` (self: `_image_table_pdf`, `_grid_pdf`) | exact |
| `tests/test_kcs_mcp.py` (EXTEND: OCR parity) | test | request-response (in-memory MCP) | `tests/test_kcs_mcp.py` (self: `test_parity_*`) | exact |
| `pyproject.toml` (EXTEND: `requires_tessdata` marker) | config | config | `pyproject.toml` (self: markers block) | exact |
| `kcs.ocr.json` (POSSIBLE NEW — research Open Question 3, planner decides) | config | file-I/O | `src/kcs_core/run.py` (`run.json` manifest write) + `ops._load_json` | partial |

## Pattern Assignments

### `src/kcs_core/ocrimg.py` (service, transform + file-I/O)

**Analog:** `src/kcs_core/pdfimg.py` — same host/core split, same "never touch the source" contract, same named-error + guard shape. This is the module the new file should be modelled on (and imported by `culvert.py`).

**Module header + imports pattern** (pdfimg.py lines 1-26):
```python
"""PDF/image ingest (ING-05): pages, region marks, ... Sources are read-only —
every artifact lands under the run directory and source bytes are never
rewritten (D-01, T-07-03). ... pymupdf reads that copy or a raster scan and is
never a live MCP client."""

import csv
import json
import os
import re
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pymupdf

# Decimal Euclidean helper reused from geometry (not copied; D-08).
from kcs_core.area import preview_lobe_candidates
...
from kcs_core.run import sha256_file, verify_sources
```
Copy this: module docstring citing the phase + decision IDs (D-01..D-12 for Phase 10), `import pymupdf` only stdlib/pymupdf, cross-imports from sibling modules by symbol (never a second engine or host client). Constants as module-level tuples with decision-ID comments (see `IMAGE_SUFFIXES` line 42, `HOST_SEQUENCE` lines 30-34 — ocrimg.py should declare its own constants the same way, e.g. the D-01 "one light pass" op list and the default dpi/language).

**Named aggregate error pattern** (pdfimg.py lines 45-50; identical in culvert.py lines 48-53):
```python
class PdfImgError(Exception):
    """Named aggregate error (cad.CadError shape); .errors drives _error_envelope."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```
`ocrimg.py` needs its own `OcrError(Exception)` with the exact same `.errors` list shape (ops.py `_error_envelope` reads `getattr(e, "errors", None)`).

**Source guard pattern** (pdfimg.py lines 74-95):
```python
def require_recorded_source(run_dir: Path, src) -> Path:
    errors: list[str] = []
    status = verify_sources(run_dir)
    if status != "active":
        errors.append(f"run is {status}; refusing to touch run artifacts")
    resolved = Path(src).resolve()
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    recorded = {os.path.normcase(str(rec.get("path"))) for rec in manifest.get("sources", [])}
    if os.path.normcase(str(resolved)) not in recorded:
        errors.append(
            f"source {src} is not a recorded run source; register it with "
            "kcs start (hash-guarded, read-only) first (D-08)"
        )
    if errors:
        raise PdfImgError(errors)
    return resolved
```
OCR must call the EXISTING guards (import from `kcs_core.pdfimg` like culvert.py does, line 17: `from kcs_core import pdfimg`) — never write a second file manager. Every write path in ocrimg.py goes through `pdfimg.require_run_artifact` (lines 58-71).

**In-memory work-copy pattern** (pdfimg.py lines 153-169) — this is the template for the OCR pass-2 / rotation-safe render copy (D-01):
```python
@contextmanager
def _work_page(src: Path, page: int):
    """(doc, page) of a freshly opened WORK COPY: the source document itself
    when it is a PDF, or an in-memory PDF conversion for raster documents
    (Shape drawing needs a PDF page). The source file is never saved (D-13)."""
    doc = pymupdf.open(src)
    try:
        if doc.is_pdf:
            yield doc, doc[page]
            return
        work = pymupdf.open("pdf", doc.convert_to_pdf())
        try:
            yield work, work[page]
        finally:
            work.close()
    finally:
        doc.close()
```

**Validation-helper pattern** (pdfimg.py lines 108-118; `_dec` at 98-105) — reuse for dpi/language/rect args in OCR ops:
```python
def _rect(values, errors: list[str], label: str) -> list[Decimal] | None:
    if values is None or len(values) != 4:
        errors.append(f"{label} must be a 4-number rectangle (xmin,ymin,xmax,ymax)")
        return None
    rect = []
    for v in values:
        d = _dec(v, errors, f"{label} coordinate")
        if d is None:
            return None
        rect.append(d)
    return rect
```

**Core OCR pipeline** (no in-codebase analog — implement per 10-RESEARCH Pattern 1, lines 252-258; every numeric claim below was probe-verified on this machine 2026-09-13):
```python
# 1. clip render at 200-300 dpi — clip is read in UNROTATED space (probe-verified)
pix = pg.get_pixmap(clip=pymupdf.Rect(float(clip[0]), float(clip[1]), float(clip[2]), float(clip[3])),
                    dpi=dpi, alpha=False)
# 2. OCR to a 1-page PDF, then words — tessdata passed per call (D-11: never setx)
b = pix.pdfocr_tobytes(compress=True, language="vie+eng", tessdata=str(tessdata_dir))
words = pymupdf.open(stream=b)[0].get_text("words")
# 3. map OCR page-point space -> clip space -> unrotated space:
#    pt = clip.x0 + w.x0 * (clip_w_pt / ocr_page_w);  view -> unrot via pg.derotation_matrix
```
Record the transform chain in the locator `ocr` block exactly as RESEARCH line 258 specifies (`dpi`, `clip_unrotated`, `view_rect`, `pixmap_px`, `language`, `tessdata_dir`, `transform`) — processed-image coordinates are never source coordinates (inherited contract).

**Diagnostic pattern** (no analog; RESEARCH Pattern 3, lines 287-298): `require_ocr()` resolves tessdata dir (explicit arg → process-local `TESSDATA_PREFIX` → project-local config → `pymupdf.get_tessdata()` last) and on miss raises the named aggregate error listing the missing file AND the next action ("kcs ocr-setup / ask the agent (D-09)"). Catch `RuntimeError` ("No tessdata specified and Tesseract is not installed") and `FzErrorLibrary` ("Tesseract language initialisation failed") and translate — never let them leak raw. Scan ops NEVER install (D-09): no network, no writes outside the run in any OCR op.

---

### `src/kcs_core/culvert.py` (service, CRUD artifacts — EXTEND)

**Analog:** itself. Three functions are the templates the OCR producers copy.

**OCR label proposals — copy `propose_fields` (lines 110-260)**. Key excerpts:

Region-kept + guard opening (lines 121-150):
```python
run_dir = Path(run_dir)
region = None
if region_id not in (None, ""):
    region = load_region(run_dir, str(region_id))
    status = str(region.get("status") or "proposed")
    if status != "kept":
        raise CulvertError(
            [
                f"region {region_id} status is {status}; extract via region_id "
                "requires a kept region (D-03)"
            ]
        )
...
src = pdfimg.require_recorded_source(run_dir, Path(source))  # WR-02: recorded only
errors: list[str] = []
r = pdfimg._rect(rect, errors, "culvert rect")
if errors:
    raise PdfImgError(errors)
sha = sha256_file(src)
```

Proposal record shape with locator + `extractor_original` (lines 199-233) — OCR proposals copy this verbatim and ADD `method: "ocr"` + `readings` + `uncertainty` (10-RESEARCH Pattern 2, lines 265-281):
```python
evidence_id = f"{sha[:8]}-p{page}-{n}"
locator = {
    "source": str(src),
    "sha256": sha,
    "page": page,
    "space": LOCATOR_SPACE,
    "rotation": rotation,
    "mediabox": mediabox,
    "cropbox": cropbox,
    "bbox": [str(Decimal(str(w[0]))), str(Decimal(str(w[1]))), str(Decimal(str(w[2]))), str(Decimal(str(w[3])))],
}
raw = str(w[4])
value = _decimal_str(raw)
record = {
    "evidence_id": evidence_id,
    "raw": raw,
    "value": value,
    "locator": locator,
    "status": "proposed",
    "extractor_original": {
        "raw": raw,
        "value": value,
        "locator": dict(locator),
    },
}
```
Note `LOCATOR_SPACE = "unrotated_mediabox"` (line 22) and `derotate_user_rect` (lines 56-66) — the OCR word mapping must land in the same space via the same `page.derotation_matrix`:
```python
unrot = pymupdf.Rect(*(float(v) for v in rect)) * page.derotation_matrix
return [Decimal(str(unrot.x0)), Decimal(str(unrot.y0)), Decimal(str(unrot.x1)), Decimal(str(unrot.y1))]
```

Artifact write + traversal guard (lines 80-90, 228-233):
```python
def _proposal_path(run_dir: Path, evidence_id: str) -> Path:
    if not pdfimg._valid_section_name(str(evidence_id)):
        raise CulvertError(
            [
                f"invalid evidence id {evidence_id!r}: path separators and '.'/'..' "
                "are refused before any write under proposals/ (T-09-06)"
            ]
        )
    path = Path(run_dir) / "culvert" / "proposals" / f"{evidence_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path
...
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
```
OCR ids follow `_valid_section_name` before any path build (V5 threat pattern in RESEARCH).

**OCR grid — copy `propose_grid` (lines 554-674)**. The kept-region gate (lines 568-582) and the cell record (lines 626-652):
```python
region = load_region(run_dir, str(region_id))
status = str(region.get("status") or "proposed")
if status != "kept":
    raise CulvertError([...f"grid propose requires a kept region (D-03)..."])
src = pdfimg.require_recorded_source(run_dir, Path(str(region.get("source") or "")))
clip = region.get("rect_unrotated")
```
```python
cells.append(
    {
        "id": f"c{len(cells)}",
        "row": r_idx,
        "col": c_idx,
        "raw": text,
        "value": _decimal_str(text),
        "bbox": bbox,
        "locator": {"space": LOCATOR_SPACE, "page": page, "bbox": bbox},
        "status": "ok" if text else "empty",
        "component": None if comp == "unclassified" else comp,
    }
)
```
Hole conventions (lines 548-551) — unchanged for OCR cells (D-02/D-06: no zero, no neighbour):
```python
def _cell_text(raw) -> str:
    """An extract hole is an EMPTY cell: '' (None or blank never becomes a
    filled value, D-05)."""
    return str(raw) if raw is not None and str(raw).strip() else ""
```
Unit-row nomination (lines 541-545) and page-frame guard (lines 610-617, `>= Decimal("0.9")` of mediabox → `status pending` with a `basis`) apply to the OCR grid the same way. **Gap flagged in 10-CONTEXT:** the grid record (lines 655-668) has NO `extractor_original` snapshot — the OCR grid producer must add one (snapshot of all cells before any edit; D-05/contract).

**Raster issues — extend `group_issues` (lines 1697-1749)**. Cause-bucketing shape to extend (never replace — Phase 09 xlsx grouping stays):
```python
groups: dict[str, list[dict]] = {}
for cell in cells:
    issue = cell.get("issue")
    if not issue:
        continue
    missing = str(cell.get("missing_sheet") or "")
    cause = f"{issue}:{missing}" if issue == "external_ref_unverified" and missing else str(issue)
    groups.setdefault(cause, []).append(cell)
...
items.append({"cause": cause, "cells": [{"id": ..., "sheet": ..., "address": ..., "locator": ..., "issue": ...}], "status": "waiting"})
```
Raster causes (`pass1_pass2_differ`, `ocr_char_unclear`/U+FFFD, `missing_unit`, `column_alignment`, `ocr_unavailable`) join this dict; cells re-read from `run/culvert/xlsx/*.json` today (lines 1706-1711) — the re-read must also pick up `run/culvert/grids/*.json` so OCR cells regroup the same way.

**Choose-reading/edit — copy `apply_batch_edits` preview (lines 2162-2252)** (D-08: choosing an observed reading is a plain edit, no forced note):
```python
preview.append(
    {
        "id": str(patch.get("id")),
        "op": op,
        "before": before,
        "after": dict(target),
    }
)
artifact.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
return {"evidence_id": ..., "kind": kind, "preview": preview, "new_hash": summary_hash(payload), "artifact": str(artifact)}
```
Validate-all-first then apply (lines 2194-2215); artifact rewrite stale-dates prior tokens (MAP-06); no ledger row — edit is not an approve. `_PATCH_KEYS = ("value", "raw", "status", "conflict_group")` (line 45) already covers picking a reading (set_raw/set_value).

**Evidence id resolution — `load_evidence` (lines 1761-1780)** already routes `proposals/` and `grids/` stores by id, so OCR artifacts dropped in the same directories need no new loader:
```python
for kind, sub in (("field", "proposals"), ("grid", "grids")):
    path = run_dir / "culvert" / sub / f"{eid}.json"
    if path.exists():
        pdfimg.require_run_artifact(run_dir, path)
        return json.loads(path.read_text(encoding="utf-8")), kind, path
```

**D-04 vector-mojibake hook — inventory labels (lines 1039-1057)**: `text_encoding: "raw_unconfirmed"` and `ocr_needed` already exist as inventory labels; the D-04 "propose switch to OCR" is a NEW named op that reads the kept region's vector words for `chr(0xFFFD)` and asks first — never an automatic fallback inside inventory/propose.

---

### `src/kcs_core/ops.py` (service, request-response — EXTEND)

**Analog:** itself — `op_culvert_propose` (1475-1527) is the exact wrapper shape every new OCR op copies.

**Envelope** (lines 92-115):
```python
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2

def envelope(status, data=None, artifacts=None, checkpoints=None, errors=None) -> dict:
    """The D-10 envelope: exactly five keys, list fields never None."""
    return {"status": status, "data": data, "artifacts": list(artifacts or []),
            "checkpoints": list(checkpoints or []), "errors": list(errors or [])}

def _error_envelope(e: Exception) -> dict:
    errors = list(getattr(e, "errors", None) or [str(e)])
    return envelope("error", errors=errors)
```

**Op wrapper with try/except ladder** (lines 1475-1527):
```python
def op_culvert_propose(run, source=None, page=0, rect=None, driver="cli", region_id=None) -> dict:
    run_dir = resolve_run(run)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        records = culvert.propose_fields(run_dir, Path(source) if source is not None else None,
                                         page, _pdf_rect(rect) if rect is not None else None,
                                         region_id=region_id)
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    artifacts = [str(run_dir / "culvert" / "proposals" / f"{r['evidence_id']}.json") for r in records]
```
New OCR ops add `OcrError` to both except clauses. **Pitfall 4 warning baked in here:** lines 1508-1509 return `ok` with `evidence_ids: []` for an EMPTY vector extract — that semantic must NOT be inherited by the raster path; missing OCR runtime is an error naming the component, "OCR ran and read nothing" is ok.

**Checkpoint triple** (lines 148-155, 1510-1527):
```python
triple = _proposal_triple(first, f"culvert field proposal {first['evidence_id']}: raw={first['raw']!r}")
return envelope("ok", data=triple, artifacts=artifacts,
    checkpoints=[{"gate": "culvert_extract", "action": "approve", "evidence_id": first["evidence_id"], **triple}])
```
Grid op variant (lines 1619-1636) shows the pending-gate action flip: `"action": "approve" if grid["status"] == "proposed" else "re-propose"`.

**Approve gate** (lines 1639-1697) — OCR approvals reuse it unchanged: official reviewer check (`_official_reviewer_error`, lines 132-145), explicit `field_ids` subset validated against `evidence_field_ids` (lines 1672-1682), pending grid refusal (1664-1671), append-only token via `culvert._culvert_token` (1684-1694). No new OCR approval gate is created (inherited contract).

---

### `src/kcs_cli/main.py` (route — EXTEND)

**Analog:** itself — the culvert router + parser.

**Subcommand routing** (lines 338-407): each action is one flag dispatching to exactly one op, `return render_envelope(op_...(...))`. New OCR actions (e.g. `--ocr-status`, `--ocr-region`) are added to the same `culvert_action` mutually-exclusive group in insertion order before the final fallback (line 407).
```python
if args.propose_grid:
    return render_envelope(op_culvert_grid_propose(args.run, args.region_id))
```

**Parser block** (lines 764-927): `p_culvert = sub.add_parser("culvert", help=...)`, `--run required`, `culvert_action = p_culvert.add_mutually_exclusive_group(required=True)`, then per-flag `add_argument` with decision-ID help strings (e.g. lines 895-927: `--page`, `--region-id`, `--grid-id`, `--evidence-id`, `--reason`). New OCR flags (`--dpi`, `--tessdata-dir`, `--language`) follow the same help-with-decision-id style. Imports at lines 17-31 are the explicit `from kcs_core.ops import op_...` list — extend it.

---

### `src/kcs_mcp/server.py` (route — EXTEND)

**Analog:** itself — thin `@mcp.tool()` wrappers returning `_dumps(ops.op_...)` (lines 511-680). One excerpt as the template:
```python
@mcp.tool()
def culvert_grid_propose(run: str, region_id: str) -> str:
    """Propose one vector table grid from a kept region (PDF-05, D-05): ... Nothing is approved (D-11)."""
    return _dumps(ops.op_culvert_grid_propose(run, region_id, driver="mcp"))
```
Every new OCR op gets a same-named tool with `driver="mcp"` and a docstring carrying the phase decision IDs. `host_probe` (lines 683-695) only probes elicitation — do not extend it for OCR; the OCR diagnostic is its own op (PDF-08).

---

### `tests/test_ocr_runtime.py` (test, NEW)

**Analog:** `tests/test_pdf_ingest.py` (fixture-PDF + tmp_path structure) and `tests/test_office.py` (marker + skip pattern for machine-dependent backends).

**Fixture PDF pattern** (test_culvert_evidence.py lines 76-88; the OCR fixture copies this and adds a Vietnamese fontfile — RESEARCH Pitfall 3):
```python
def _image_table_pdf(path: Path) -> Path:
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((80, 395), "KM122+000", fontsize=10)
    pix = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 300, 300))
    page.insert_image(pymupdf.Rect(400, 200, 700, 500), pixmap=pix)
    doc.save(path)
    doc.close()
    return path
```
OCR fixtures MUST insert text with `fontfile=r'C:\Windows\Fonts\arial.ttf'` — base-14 `helv` loses Vietnamese diacritics and produces fake mojibake (probe-verified).

**Marker/skip pattern** (test_office.py lines 91-94):
```python
        pytest.skip("Microsoft Excel / pywin32 not available")
...
pytestmark = [pytest.mark.requires_excel]
```
Copy as `pytestmark = [pytest.mark.requires_tessdata]` for the OCR smoke tests, with a runtime availability check that calls `pytest.skip(...)` (never fail) when tessdata is absent. Guard/diagnostic-missing tests (PDF-08) stay unmarked — this machine IS the no-tessdata case.

**Wave-0 envelope test pattern** (test_ops.py lines 1-25): module docstring stating wave/decision IDs, `_write_json` helper with `ensure_ascii=False, indent=2` UTF-8, in-process CLI via `cli_main.main([...]) == 0`.

**Parity test pattern** (test_kcs_mcp.py lines 408-430):
```python
@pytest.mark.anyio
async def test_parity_verify_golden(tmp_path):
    from kcs_core.ops import op_verify_golden
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session
    run_dir = _fixture_run(tmp_path)
    op_env = op_verify_golden(str(run_dir))
    cli_env_rc = cli_main.main(["verify", "--run", str(run_dir)])
    ...
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("verify_golden", {"run": str(run_dir)})
    mcp_env = json.loads(result.content[0].text)
    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
```
New OCR ops get one `test_parity_*` each. `normalize_payload` drops `TRANSPORT_KEYS = {"driver", "timestamp", "created_at", "generated_at", "at"}` (line 25) — OCR artifacts must not carry extra driver-varying keys beyond that set, or parity breaks.

---

### `pyproject.toml` (config — EXTEND)

**Analog:** itself, markers block (lines 29-35):
```toml
[tool.pytest.ini_options]
pythonpath = ["src"]
addopts = ["--import-mode=importlib"]
testpaths = ["tests"]
markers = [
    "requires_excel: needs Microsoft Excel and pywin32",
]
```
Add one line: `"requires_tessdata: needs vie/eng traineddata installed per-user (D-09..D-11)",`. Dependencies (lines 6-14) stay UNCHANGED — pymupdf is already pinned, zero new pip packages (research Package Audit).

---

### `kcs.ocr.json` (config, POSSIBLE NEW — planner decides path/name, RESEARCH Open Question 3)

**Analog:** `src/kcs_core/run.py` manifest write (lines 153-182) for the record shape (URL, version/tag, size, sha256, checked_at — D-10 supply-chain fields), and `ops._load_json` (ops.py lines 158-162) for the read:
```python
def _load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
```
`run.py` write excerpt to copy:
```python
manifest = {"schema_version": 1, ..., "sources": [{"path": ..., "size": ..., "sha256": sha256_file(path), ...}]}
(run_dir / "run.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
```
This is a MACHINE asset record, not a run artifact — it lives project-local (repo root or `.kcs/`), never inside `run.json` (RESEARCH line 408). Hash the two `.traineddata` files with `run.sha256_file` (run.py lines 39-44).

## Shared Patterns

### Five-key envelope + aggregate errors
**Source:** `src/kcs_core/ops.py` lines 92-129; `src/kcs_core/pdfimg.py` lines 45-50; `src/kcs_core/culvert.py` lines 48-53
**Apply to:** `ocrimg.py`, both ops extensions, both adapters
```python
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
def envelope(status, data=None, artifacts=None, checkpoints=None, errors=None): ...
def _error_envelope(e): return envelope("error", errors=list(getattr(e, "errors", None) or [str(e)]))
```
`OcrError` must carry `.errors: list[str]` so `_error_envelope` works. Error strings always name the missing component AND the next action (D-09 wording), e.g. `missing language data file <dir>/vie.traineddata; next action: kcs ocr-setup (D-09)`.

### Source guards before any open or write
**Source:** `src/kcs_core/pdfimg.py` lines 58-95, 108-118; `src/kcs_core/culvert.py` lines 80-90
**Apply to:** every new op in ops.py and every path in ocrimg.py
```python
src = pdfimg.require_recorded_source(run_dir, Path(source))
path = Path(run_dir) / "culvert" / "ocr" / f"{name}.json"
pdfimg.require_run_artifact(run_dir, path)   # after _valid_section_name(id) check
```
Processed/preview images are run artifacts under the run dir; the source PDF and hashes are never rewritten.

### Locator contract: `unrotated_mediabox` + Decimal strings
**Source:** `src/kcs_core/culvert.py` lines 22, 56-66, 201-210, 630-648
**Apply to:** every OCR word/cell record
```python
LOCATOR_SPACE = "unrotated_mediabox"
"bbox": [str(Decimal(str(v))) for v in (rect.x0, rect.y0, rect.x1, rect.y1)]
```
OCR bbox mapping uses the SAME `page.derotation_matrix` chain as `derotate_user_rect`; processed-image coords never self-declare as source coords — record the `ocr` transform chain beside them (10-RESEARCH Pattern 1 step 5).

### Snapshot before edit (`extractor_original`)
**Source:** `src/kcs_core/culvert.py` lines 219-223 (proposals), gap at 655-668 (grids)
**Apply to:** BOTH the OCR label proposal and the OCR grid producer
```python
"extractor_original": {"raw": raw, "value": value, "locator": dict(locator)},
```
Pass-1/pass-2 readings live in `readings[]` with their config; `extractor_original` never changes when a user picks a reading — a human pick is an edit, never extractor success (D-05/D-08).

### Empty means empty
**Source:** `src/kcs_core/culvert.py` lines 548-551, 649
**Apply to:** all OCR cells and uncertainty records
```python
"status": "ok" if text else "empty"
```
`""`/None holes stay holes with an issue cause; never `0`, never the neighbour, never a guessed third reading (D-02/D-06).

### Proposal checkpoint triple
**Source:** `src/kcs_core/ops.py` lines 148-155, 1510-1527, 1619-1636
**Apply to:** every new proposal op (OCR label, OCR grid, D-04 switch request)
```python
triple = _proposal_triple(payload, "<human summary>")
checkpoints=[{"gate": "culvert_extract", "action": "approve", "evidence_id": ..., **triple}]
```
Proposal ops never append `approvals.json` (D-11); approval rides the existing `culvert_extract` gate with explicit `field_ids` (ops.py lines 1639-1697).

### CLI/MCP parity
**Source:** `src/kcs_cli/main.py` lines 338-407, 764-927; `src/kcs_mcp/server.py` lines 511-627; `tests/test_kcs_mcp.py` lines 408-430
**Apply to:** every new op from day one
```python
return _dumps(ops.op_culvert_grid_propose(run, region_id, driver="mcp"))
```
Adapters stay thin: route/parse only; one op per action flag; one `test_parity_*` per op comparing normalized envelopes.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/kcs_core/ocrimg.py` OCR executor body | service | transform | No OCR code exists anywhere in `src/kcs_core` (verified: zero OCR references in Phase 09 source; `pyproject.toml` has no OCR dep). Implement from 10-RESEARCH Pattern 1 (probe-verified pipeline, lines 252-258) + Pitfalls 1-3; reuse only the pdfimg guard/work-copy skeletons quoted above. |
| `require_ocr()` diagnostic | guard/diagnostic | request-response | Only existing probe is `host_probe` (server.py lines 683-695), which checks MCP elicitation, not OCR. Model the honesty contract on it (record observed state, never a stale note) but the tessdata resolution + smoke-OCR logic is new. |
| D-01 light-processing menu | utility | transform | pymupdf exposes `csGRAY` render + `gamma_with` only; no deskew/denoise exists and none may be added (stack rule). One pass, on a pixmap copy, ops recorded. |

## Metadata

**Analog search scope:** `src/kcs_core/` (pdfimg, culvert, ops, run), `src/kcs_cli/main.py`, `src/kcs_mcp/server.py`, `tests/` (culvert_evidence, ops, kcs_mcp, office, pdf_ingest, conftest), `pyproject.toml`
**Files scanned:** 13
**Analog paths verified git-tracked:** yes (all 12 named analogs listed via `git ls-files`)
**Pattern extraction date:** 2026-09-13
**Key reuse verdict (from 10-RESEARCH):** all evidence/approve/audit/transform machinery exists from Phase 09; the only genuinely new code is the OCR executor + diagnostic + uncertainty model — keep the diff narrow and route everything through the existing gates.