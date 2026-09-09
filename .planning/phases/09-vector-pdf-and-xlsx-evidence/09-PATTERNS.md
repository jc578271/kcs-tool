# Phase 9: Vector PDF and XLSX Evidence - Pattern Map

**Mapped:** 2026-09-09
**Files analyzed:** 7 (1 new module, 4 extend, 2 test files)
**Analogs found:** 7 / 7 (all verified tracked via `git ls-files`; all excerpts read from current source this session — line numbers supersede Phase 08 PATTERNS where ops.py shifted)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/culvert.py` (NEW) | service (evidence IR + xlsx per-cell reader + inventory classifier) | transform + file-I/O | `tabular._read_xlsx` + `ingest_tabular` guards (tabular.py:154-324); `pdfimg.list_pages`/`mark_region`/`propose_station` (pdfimg.py:193-345) | role-match (diverge on fail-all → per-cell issues, RESEARCH Pattern 3) |
| `src/kcs_core/ops.py` (EXTEND: `op_culvert_*`, `op_pending`) | service (orchestration) | request-response | `op_pdf_calibration_propose` ops.py:936-1029; `op_pdf_calibration_approve` :1032-1070; `op_pdf_reject` :1078-1157; `op_pending` :1160-1245 | exact |
| `src/kcs_core/audit.py` (EXTEND: `_decision_key`, `_current_hashes`) | service (classifier) | transform | `_decision_key` audit.py:344-371; `_current_hashes` audit.py:374-414 | exact |
| `src/kcs_cli/main.py` (EXTEND: culvert subparser) | controller (CLI) | request-response | `p_pdf` action-group parser main.py:563-675; `render_envelope` :103-127; `p_pending` :677-683 | exact |
| `src/kcs_mcp/server.py` (EXTEND: culvert tools) | controller (MCP) | request-response | `pdf_calibration_approve` server.py:399-402; `pdf_reject` server.py:491-496; `_dumps` :30-31 | exact |
| `tests/test_culvert_evidence.py` (NEW, Wave 0) | test | — | `_synthetic_pdf` test_pdf_calibration.py:48-70; in-test workbook builder test_tabular.py:136-148; lock test test_tabular.py:47-56 | exact scaffolds |
| `tests/test_kcs_mcp.py` (EXTEND: `INTEGRATE_TOOLS`) | test | — | `INTEGRATE_TOOLS` test_kcs_mcp.py:251-290 + exact-set assert :326; in-memory session :218-231 | exact |

Unchanged-by-contract (reuse, no edit): `run.py` (`start_run`/`verify_sources` already accept `pdf`/`xlsx` — run.py:16-29, 131-219), `profile.py` (`summary_hash`/`official_provenance`/`token_valid` — now with `human_evidence`), `result.py` (`write_approvals` :211-222), `pdfimg.py` (guards/`list_pages`/`mark_region`/`_valid_section_name` reused as-is).

## Pattern Assignments

### `src/kcs_core/culvert.py` (service, transform + file-I/O)

**Analog A — XLSX dual-open read (ING-08):** `src/kcs_core/tabular.py:154-167` — copy the open shape, **diverge from the fail-all contract**:

```python
# tabular.py:154-167 (verbatim) — dual-open, never save; culvert keeps the two
# workbook handles but replaces "missing cache is an error" with per-cell status
def _read_xlsx(source: Path, mapping: TabularMapping, errors: list[str]) -> list[TableRow]:
    """Dual-open the workbook: data_only=True for cached numbers, data_only=False
    for formula text (D-03). Never save. Formula cells keep formula + address +
    cached Decimal on provenance; a missing or non-numeric cache is an error."""
    if mapping.sheet is None:
        errors.append("workbook source requires mapping.sheet")
        return []
    wb_cached = openpyxl.load_workbook(source, data_only=True, keep_vba=True)
    wb_formula = openpyxl.load_workbook(source, data_only=False, keep_vba=True)
```

**Cell-ref + provenance shape to reuse** (tabular.py:59-66, 235-239):

```python
# tabular.py:59-66 (verbatim)
def _cell_ref(col_idx: int, row_num: int) -> str:
    """0-based column index + 1-based row number -> A1-style ref."""
    letters = ""
    n = col_idx + 1
    while n:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return f"{letters}{row_num}"

# tabular.py:235-239 (verbatim) — the provenance dict shape per cell
prov: dict = {"ref": ref, "cached": str(value)}
fcell = ws_formula.cell(row=cell.row, column=idx)
if fcell.data_type == "f":
    prov["formula"] = fcell.value
```

The culvert per-cell record extends this to `{sheet, address, raw, value, formula, cached, operands, issue}` (RESEARCH Code Example `cell_record`). `Decimal(str(value))` only — never `Decimal(float)` (Pitfall 8).

**Analog B — opener/source guards (ING-07):** every culvert document opener copies `require_recorded_source` (pdfimg.py:74-95) verbatim in behavior — verify_sources active, then resolved normcased path must be in `run.json` `sources[].path`:

```python
# pdfimg.py:81-95 (verbatim, core of the guard)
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
```

Every artifact write goes through `require_run_artifact` (pdfimg.py:58-71). Error class shape: `PdfImgError` (pdfimg.py:45-50) / `IngestError` (tabular.py:24-27) — aggregate `.errors` list, name item + next action.

**Analog C — page inventory (PDF-02):** `list_pages` (pdfimg.py:193-228) is the extendable per-page walk — culvert adds rotation/mediabox/cropbox/image/drawing counts and the class field:

```python
# pdfimg.py:200-218 (verbatim, trimmed) — the loop and artifact-write shape
doc = pymupdf.open(src)
pages: list[dict] = []
try:
    for n, page in enumerate(doc):
        rect = page.rect
        words = page.get_text("words")
        pages.append({
            "page": n,
            "width": str(Decimal(str(rect.width))),
            "height": str(Decimal(str(rect.height))),
            "word_count": len(words),
        })
        thumb = thumbs_dir / f"page-{n}.png"
        require_run_artifact(run_dir, thumb)
        thumb.parent.mkdir(parents=True, exist_ok=True)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(0.5, 0.5), alpha=False)
        thumb.write_bytes(pix.tobytes("png"))
finally:
    doc.close()
# then pages_json.write_text(json.dumps({"source": str(src), "pages": pages},
#     ensure_ascii=False, indent=2), encoding="utf-8")
```

**Analog D — region mark + preview PNG (D-03/D-07):** `mark_region` (pdfimg.py:236-268) — rect validation via `_rect` (pdfimg.py:108-118), preview drawn on a work copy, record with `rect` as string list:

```python
# pdfimg.py:253-267 (verbatim) — overlay + preview + record
with _work_page(src, page) as (_doc, pg):
    shape = pg.new_shape()
    shape.draw_rect(pymupdf.Rect(float(r[0]), float(r[1]), float(r[2]), float(r[3])))
    shape.finish(color=(1, 0, 0), width=1)
    shape.commit(overlay=True)
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
    preview_png.write_bytes(pix.tobytes("png"))
record = {
    "region_id": region_id, "page": page, "source": str(src),
    "rect": [str(v) for v in r], "preview_png": str(preview_png),
}
```

**Analog E — words-in-rect proposals (PDF-04):** `propose_station` (pdfimg.py:271-345) — strict Decimal containment, raw string preserved, nothing approved:

```python
# pdfimg.py:298-306 (verbatim) — containment test; culvert locators must add the
# derotation of user rects BEFORE this test (research Pattern 4, no in-repo analog)
inside = [
    w
    for w in words
    if rect[0] <= Decimal(str(w[0]))
    and Decimal(str(w[2])) <= rect[2]
    and rect[1] <= Decimal(str(w[1]))
    and Decimal(str(w[3])) <= rect[3]
]
ordered = sorted(inside, key=lambda w: (w[1], w[0]))  # display (y0,x0) order
```

**Analog F — status table artifact (D-05/D-12):** `_pdf_status_table` (pdfimg.py:1135-1175) — "displayed by CLI/MCP envelopes, not a browser": a plain JSON dict naming every item with its status; the culvert issue queue copies this shape with one entry per cause grouping affected cells, each cell keeping its own locator.

**Analog G — grid/field edit that stale-dates approval (D-06/D-15):** `edit_line_points` (pdfimg.py:1469-1576) — mutate the persisted proposal only, keep raw evidence in sync, recompute derived fields, void confirmation, never append a token:

```python
# pdfimg.py:1469-1483 + 1551-1554 (verbatim, trimmed)
def edit_line_points(run_dir: Path, section_id: str, role: str, points) -> dict:
    """D-11 line-only edit: replace ONE role's page-space points, keep every
    other role, rewrite the summary (new full hash) and render_overlay again.
    Calibration is never rewritten ... and NO geometry token is appended: the
    previous geometry token remains in the append-only ledger but no longer
    validates against the rewritten summary, so compute stays paused until a
    fresh geometry approval (D-11, D-14)."""
    ...
    # the corrected coordinates are a fresh proposal: confirmation is voided
    # until the user re-approves geometry (D-11); the calibration token stays
    # valid because the calibration block is untouched (D-14)
    summary["units_confirmed"] = False
```

Also `edit_target` (pdfimg.py:1449-1466): an edit must name exactly one target — ambiguity is an error naming the candidates, never a guess (D-15).

### `src/kcs_core/ops.py` — `op_culvert_*` + `op_pending` extension (service, request-response)

**Analog A — proposal op shape:** `op_pdf_calibration_propose` (ops.py:936-1029) — verify → core call → persist artifact under run dir → `_proposal_triple` → envelope with checkpoint:

```python
# ops.py:960-967 + 1001-1029 (verbatim, trimmed)
run_dir = resolve_run(run)
if not section:
    return envelope("error", errors=["--section is required with --calibrate"])
try:
    status = verify_sources(run_dir)
    if status != "active":
        raise PdfImgError([f"run is {status}; refusing to derive a calibration"])
    ...
except PdfImgError as e:
    return _error_envelope(e)
except (OSError, RuntimeError, ValueError, TypeError) as e:
    return envelope("error", errors=[str(e)])
target = run_dir / "pdf" / "calibration" / f"{sid}.json"
pdfimg.require_run_artifact(run_dir, target)
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps({...}, ensure_ascii=False, indent=2), encoding="utf-8")
triple = _proposal_triple(cal, summary_text)
return envelope("ok", data=triple, artifacts=[str(target)],
    checkpoints=[{"gate": "pdf_calibration", "action": "approve", "section_id": sid, **triple}])
```

Proposal ops **never append approvals.json** (docstring ops.py:958: "A proposal op: never appends approvals.json (D-11)"). Render-at-propose precedent for "beside source": `op_pdf_geometry_propose` renders the overlay on every propose (ops.py:1381-1392).

**Analog B — approve op:** `op_pdf_calibration_approve` (ops.py:1032-1070): reviewer gate → resolve persisted proposal → `require_run_artifact` → `write_approvals` with token. Cross-gate precondition (D-13 convention confirm gates value approvals) copies the WR-04 check inside `op_pdf_reject` (ops.py:1116-1127):

```python
# ops.py:1043-1049 (verbatim) — reviewer gate + hash-guard before load
if (errs := _official_reviewer_error(reviewer)) is not None:
    return envelope("error", errors=errs)
try:
    path = pdfimg.resolve_calibration_path(run_dir, section)
    pdfimg.require_run_artifact(run_dir, path)
    proposal = _load_json(path)
except PdfImgError as e:
    return _error_envelope(e)

# ops.py:1117-1127 (verbatim) — cross-gate precondition via token_valid
rows = _load_json(run_dir / "approvals.json") or []
if (... any(
    r.get("gate") == "pdf_geometry"
    and r.get("section") == stored
    and token_valid(r, summary)
    for r in rows
): return envelope("error", errors=[...]))
```

**Analog C — reject op (append-only refusal row):** `op_pdf_reject` (ops.py:1078-1157) — argument-validation-then-ledger; the row is `approved: False` with splatted provenance:

```python
# ops.py:1136-1157 (verbatim, trimmed)
write_approvals(run_dir, {
    "section": stored,
    "summary_hash": summary_hash(payload),
    "approved": False,
    "reason": reason,
    "gate": "pdf_calibration",
    **official_provenance(
        "pdf_calibration", "pdf_calibration_reject",
        f"calibration proposal for section {stored} rejected: {reason}",
        payload, reviewer, driver=driver),
})
```

**Analog D — op_pending extension:** `op_pending` (ops.py:1160-1245). Rules to copy exactly: `verify_sources` FIRST (a locked run reports the lock + lock detail, never a pending list, ops.py:1170-1182); glob persisted artifacts only; per proposal, `token_valid` match on `gate`+`section` suppresses the item (ops.py:1193-1199); a refusal of the *same content hash* downgrades action to `re-propose` (ops.py:1200-1206); gates without a reject path advertise `action: "approve"` only (ops.py:1232-1241); status `paused` when items remain (ops.py:1243-1245). New culvert artifact dirs (`run/culvert/...`) join this walk — do not add a second pending op.

**Analog E — reviewer/envelope/triple primitives** (all current, ops.py):

```python
# ops.py:91-109 envelope; 126-128 _error_envelope; 131-144 reviewer gate; 147-154 triple
def _official_reviewer_error(reviewer) -> list[str] | None:
    name = (reviewer or "").strip() if isinstance(reviewer, str) else ""
    if not name:
        return ["--reviewer is required for official approvals (D-14)"]
    if name == "human":
        return ["--reviewer must name the actual reviewer; the generic identity "
                "'human' ... is refused on official gates (D-14, GP-4)"]
    return None

def _proposal_triple(canonical: dict, summary_text: str) -> dict:
    return {"summary": summary_text, "canonical_payload": canonical,
            "payload_hash": summary_hash(canonical)}
```

Culvert run creation needs **no new op**: `op_start` (ops.py:226-241) + `start_run` (run.py:131-183) already record `pdf`/`xlsx` sources with `path/file_type/role/size/sha256` (run.py:16-29, 160-169).

### `src/kcs_core/audit.py` — register the new gates (service, transform)

**Analog:** `_decision_key` (audit.py:344-371) — **a new gate name without a branch silently lands in `areas:confirm`** (the fall-through at :364). Add culvert branches beside the existing PDF ones:

```python
# audit.py:355-364 (verbatim) — the branch family to extend
if ledger == "approvals":
    gate = row.get("gate")
    if gate == "pdf_calibration":
        return f"pdf:calibration:{sid}" if sid else "pdf:calibration"
    if gate == "pdf_geometry":
        return f"pdf:geometry:{sid}" if sid else "pdf:geometry"
    return f"areas:confirm:{sid}" if sid else "areas:confirm"
```

**Analog:** `_current_hashes` (audit.py:374-414) — each gate's current content hash comes from a persisted artifact glob; culvert artifact dirs join this the same way `pdf:calibration`/`pdf:geometry` are derived from `summaries/*.json` (audit.py:380-392). D-16's two confirmations on the same evidence mean **two distinct content keys per evidence record** (e.g. `culvert:extract:{id}` vs `culvert:operand:{id}` — naming is planner's), both registered in both functions, or one silently shadows the other. Culvert ids must never enter `sections.json`/`summaries/*.json` (audit.py:382-392 keys off those files).

### `src/kcs_cli/main.py` — culvert subparser (controller, request-response)

**Analog:** the `pdf` subparser (main.py:563-675): one subcommand, `--run` required, `add_mutually_exclusive_group(required=True)` of actions, shared option args, `set_defaults(func=_cmd_pdf)`; the handler dispatches flags to shared ops and returns `render_envelope(...)` (main.py:103-127 — artifacts to stdout, errors to stderr, `paused` prints `unresolved:` per checkpoint). The `pending` parser (main.py:677-683) shows the two-line read-only op shape. Approval flags copy `--reviewer` (main.py:669-671) and `--reason` (main.py:672-674, "required, D-04"). Docstring/help text carries the D-x ids (e.g. main.py:606-610).

### `src/kcs_mcp/server.py` — culvert tools (controller, request-response)

**Analog:** thin typed wrapper, one op call, `_dumps` (server.py:30-31 `json.dumps(envelope, ensure_ascii=False)` — Vietnamese survives):

```python
# server.py:398-402 + 491-496 (verbatim) — approve and reject tool shapes
@mcp.tool()
def pdf_calibration_approve(run: str, reviewer: str, section: str) -> str:
    """Approve the persisted calibration proposal (official; explicit reviewer
    required, driver=mcp, D-14)."""
    return _dumps(ops.op_pdf_calibration_approve(run, section, reviewer, driver="mcp"))

@mcp.tool()
def pdf_reject(run: str, section: str, reason: str, reviewer: str) -> str:
    """Record one calibration-proposal rejection as an append-only
    approvals.json decision row (official; explicit reviewer required,
    driver=mcp, D-04/D-14)."""
    return _dumps(ops.op_pdf_reject(run, section, reason, reviewer=reviewer, driver="mcp"))
```

Rules: no generic dispatcher (module docstring server.py:1-9); every tool wraps exactly one `op_*`; official tools take explicit `reviewer: str` and pass `driver="mcp"`; proposal tools just return the op envelope (triple rides `data`/`checkpoints`). Update `INTEGRATE_TOOLS` in `tests/test_kcs_mcp.py:251-290` — the exact-set assertion `names == INTEGRATE_TOOLS` (:326) fails otherwise.

### `tests/test_culvert_evidence.py` (NEW, Wave 0) and `tests/test_kcs_mcp.py` (EXTEND)

**Analog A — synthetic PDF fixture:** `_synthetic_pdf` (test_pdf_calibration.py:48-70) — pymupdf built in-test, no committed binary, no sample numbers. For PDF-04 the rotated variant sets `page.set_rotation(270)` on this scaffold; assert containment works only after `derotation_matrix` (research Pattern 4 — no in-repo analog to copy for the matrix math itself).

**Analog B — in-test XLSX fixture (ING-08):** test_tabular.py:136-148 builder + `openpyxl.Workbook()` — extend with a missing-cache formula cell, an `ArrayFormula` (`=_xlfn.UNIQUE(...)`), and a sheet-qualified ref; the existing `_add_cached_value` helper (:147+) shows the raw-OOXML cache manipulation pattern. Never read live `templates/` as expected answers.

**Analog C — lock/tamper test:** test_tabular.py:47-56 — `start_run(tmp_path, [src])`, succeed, mutate bytes, assert refusal. ING-07 culvert version asserts the culvert op refuses on a locked run.

**Analog D — MCP parity:** in-memory session (test_kcs_mcp.py:218-231) — `create_connected_server_and_client_session(kcs_server)`, `session.call_tool(name, {...})`, `json.loads(result.content[0].text)`, assert the five envelope keys. Plus the `INTEGRATE_TOOLS` set extension (:251-290).

## Shared Patterns

### 1. Five-key envelope + error mapping
**Source:** ops.py:91-109, 126-128; **Apply to:** every `op_culvert_*`.
Exactly `status/data/artifacts/checkpoints/errors`; aggregate `.errors` exceptions → `_error_envelope(e)`; `(OSError, RuntimeError, ValueError, TypeError)` → `envelope("error", errors=[str(e)])` (ops.py:999-1000). Errors name item + next action, never a traceback.

### 2. Hash-lock before any run touch
**Source:** `verify_sources` run.py:186-219 (locks on missing/mismatch, never re-baselines); `require_recorded_source` pdfimg.py:74-95; `require_run_artifact` pdfimg.py:58-71.
**Apply to:** every culvert op and every document/artifact opener in `culvert.py`. A changed/missing KM122 source locks the run — dependents report the lock, nothing re-baselines.

### 3. Official reviewer gate + honest human evidence
**Source:** `_official_reviewer_error` ops.py:131-144; `official_provenance` profile.py:93-144 (now includes `human_evidence` defaulting to `{"mechanism": "agent_param", "human_confirmed": False}`; `True` only via recorded elicitation-accept).
**Apply to:** every culvert approve/reject op and the MCP tools (explicit `reviewer: str`, `driver="mcp"`). A caller-typed reviewer never self-certifies.

### 4. Proposal triple, proposal-op/approve-op separation, splatted token
**Source:** `_proposal_triple` ops.py:147-154; proposal ops never append approvals (ops.py:958); `_pdf_token` pdfimg.py:1602-1622 — **the WR-01 splat is already applied in current source** (Phase 08 correction): provenance fields land at ROW level, never nested under `official_provenance`.
**Apply to:** all culvert proposal/approve/reject ops — copy `_pdf_token`'s splat shape directly for new culvert token builders. Any rewrite of a proposal changes the hash → prior tokens go stale via `token_valid` (profile.py:147-153), which is MAP-06's re-approval mechanism, for free.

### 5. Gate registration is mandatory (new-token fall-through trap)
**Source:** `_decision_key` audit.py:344-371 (fall-through `areas:confirm`), `_current_hashes` audit.py:374-414, `op_pending` ops.py:1160-1245.
**Apply to:** every new culvert gate name — all three functions must know it in the same phase, and culvert ids must stay out of `sections.json`/`summaries/*.json`.

### 6. Per-cell issues, not fail-all (ING-08 divergence)
**Source:** `tabular._read_xlsx` tabular.py:154-242 is the fail-closed contract ("a partial table is never produced"); RESEARCH Pattern 3 + D-09/D-12 override for culvert.
**Apply to:** `culvert.py` xlsx reader — dual-open shape and `{"ref", "cached", "formula"}` provenance shape are reused; the error contract is not. Missing cache, unparseable construct, unresolvable operand sheet → per-cell `issue` with locator; issues group into work items by cause without hiding any cell's own problem.

### 7. Decimal strings + UTF-8 + PYTHONUTF8
**Source:** `Decimal(str(v))` pdfimg.py:98-105; `ensure_ascii=False` server.py:30-31, run.py:180-182; `_dec` never `Decimal(float)`; cached values stored as the exact string (Pitfall 8 — `438.18999999999994` class of noise stays string).
**Apply to:** all culvert artifacts, locators, bboxes, normalized values. All CLI/test runs with `PYTHONUTF8=1` (Pitfall 9).

### 8. Preview-artifact "beside source" (no host canvas)
**Source:** `mark_region` preview PNG (pdfimg.py:253-259); render-on-propose (ops.py:1381-1392); `_pdf_status_table` JSON table (pdfimg.py:1135-1175, "displayed by CLI/MCP envelopes, not a browser").
**Apply to:** grid/label/cell detail views — PNG of the region + JSON status/detail tables as run artifacts; never a web grid editor or host screenshot.

## No Analog Found

| File/Concern | Role | Data Flow | Reason | Fallback |
|------|------|-----------|--------|----------|
| Rotation/derotation locator math (PDF-04) | service | transform | No in-repo code touches `page.rotation_matrix`/`derotation_matrix`; every existing pdfimg function assumes words and `page.rect` share one space, which is false on the KM122 file (rotation 270, words in unrotated mediabox) | RESEARCH Pattern 4 probe excerpt (derotation before containment; record `space`/`rotation`/`mediabox`/`cropbox` on every locator); verify on the real file at execution |
| `openpyxl.formula.tokenizer.Tokenizer` operand extraction (D-10) | service | transform | No existing module parses formula text; `tabular` only copies it verbatim | RESEARCH Code Example (`cell_record`): RANGE tokens incl. sheet-qualified; unresolvable sheet → `external_ref_unverified` issue, never silence |
| ArrayFormula / shared-formula handling | service | transform | No `ArrayFormula` handling anywhere in `src/` | RESEARCH Pitfall 4: `.text`/`.ref` special-case; spill ref recorded as the value-bearing range |
| Per-region convention table confirm (D-13) as a distinct gate | service | request-response | No precedent for a units/interpretation table confirmed per region/column (existing `units_confirmed` is per-section geometry only — ops.py:1573); the cross-gate *mechanism* (approve requires a token_valid precondition row, ops.py:1536-1549) is the analog to wire it with | Gate ordering via the WR-04 precondition pattern; naming planner's |
| Evaluation-prep artifacts (critical fields, matching rules, hold-out plan) | model/artifact | file-I/O | No planning/evidence artifact of this kind exists in `src/` or `tests/` | Write as run/planning artifacts this phase with no approved answers (CONTEXT inherited contract) |

## Metadata

**Analog search scope:** `src/kcs_core/` (tabular, run, pdfimg, ops, audit, profile, result), `src/kcs_cli/main.py`, `src/kcs_mcp/server.py`, `tests/` (test_tabular, test_pdf_calibration, test_pdf_ingest, test_kcs_mcp)
**Files scanned:** 11 tracked source/test files (all verified tracked via `git ls-files`)
**Corrections to RESEARCH.md / 08-PATTERNS.md:** (1) `_pdf_token` (pdfimg.py:1602-1622) already splats `official_provenance` at row level — the "nested provenance" state in 08-PATTERNS/RESEARCH "State of the Art" is stale; new culvert tokens copy the splat, no classifier field changes needed. (2) `official_provenance` now carries `human_evidence` (profile.py:100-143) — culvert approvals inherit honest human evidence for free. (3) ops.py line numbers moved since Phase 08 (e.g. `op_pdf_calibration_propose` now 936-1029; `op_pending` 1160-1245); excerpts above are from current source. (4) `find_tables` has **no in-repo usage** — the API call is research-probe-verified only, clip is mandatory (Pitfall 6).
**Pattern extraction date:** 2026-09-09