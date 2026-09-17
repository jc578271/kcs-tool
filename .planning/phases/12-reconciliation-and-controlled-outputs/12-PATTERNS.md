# Phase 12: Reconciliation and Controlled Outputs - Pattern Map

**Mapped:** 2026-09-17
**Files analyzed:** 9 source files (2 new) + 4 test files (2 new) + 1 CLI/MCP pair
**Analogs found:** 13 / 13 files have an in-repo analog (7 *patterns* have none — see `## No Analog Found`)

Phase 12 is additive: no new dependency, no new kernel. Both new modules mirror an existing
module's shape, and every modified file extends itself in place. All analog paths below are
git-tracked source (`git ls-files` verified this session); no `.gsd/capabilities/` mirror
path appears. `src/kcs_core/culvert_reconcile.py` and `src/kcs_core/culvert_output.py` do
not exist yet (verified: `exists=n tracked=0`).

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/culvert_reconcile.py` (NEW) | service (domain model + rule store) | transform (persisted artefacts → Decimal rows) | `src/kcs_core/reconcile.py` | role-match (**shape only** — earthwork semantics are forbidden, see below) |
| `src/kcs_core/culvert_output.py` (NEW) | service (output build + release gate) | file-I/O + batch | `src/kcs_core/dossier.py` + `src/kcs_core/office.py` | exact-for-shape |
| `src/kcs_core/takeoff.py` (MOD: `RULE_KINDS` +1, purchase builder + loader) | service (rule store) | transform | in-file `propose_rule` / `discover_rounding` / `_rounding_rows` | exact (in-file) |
| `src/kcs_core/audit.py` (MOD: culvert accepted block, 3 gates, payload keys) | registry + transform | batch | in-file `_accepted_blockers`, `_decision_key`, `_current_hashes` | exact (in-file) |
| `src/kcs_core/office.py` (MOD, optional +1 helper) | host boundary (Excel COM) | file-I/O | in-file `export_pdf`, `inspect_print_layout` | exact (in-file) |
| `src/kcs_core/ops.py` (MOD, Phase-12 op block) | controller / op layer | request-response | in-file Phase-09/11 culvert blocks | exact (in-file) |
| `src/kcs_cli/main.py` (MOD) | controller (CLI adapter) | request-response | in-file `_cmd_culvert` + `culvert_action` parser group | exact (in-file) |
| `src/kcs_mcp/server.py` (MOD) | controller (MCP adapter) | request-response | in-file `culvert_takeoff_*` / `culvert_rule_*` tools | exact (in-file) |
| `tests/test_culvert_reconcile.py` (NEW) | test (Wave 0) | unit | `tests/test_culvert_takeoff.py` | exact |
| `tests/test_culvert_output.py` (NEW) | test (Wave 0; `requires_excel` on PDF cases only) | unit + integration | `tests/test_culvert_takeoff.py` + `tests/test_office.py:94` | exact |
| `tests/test_audit.py` (MOD: +culvert cases) | test (regression surface) | unit | in-file earthwork cases (**must stay untouched**) | exact (in-file) |
| `tests/test_kcs_mcp.py` (MOD) | test (contract + parity) | contract/parity | in-file `INTEGRATE_TOOLS:251-319`, `normalize_payload` | exact (in-file) |
| `tests/test_culvert_takeoff.py` (MOD: 1 membership assert) | test | unit | in-file `assert "conversion" in takeoff.RULE_KINDS` (~line 1100) | exact (in-file) |

### Runtime artefacts (not source files)

| Artefact | Shape analog |
|----------|--------------|
| `run/culvert/reconcile/rows.json` | one dict per row, `{id, status, note}` proposal shape (`culvert.py:2601-2628` conventions) + `ReconcileRow` status vocabulary (`reconcile.py:52`) |
| `run/culvert/rules/purchase.json` | another `rules/{kind}.json` — byte-for-byte the `propose_rule` payload shape (`takeoff.py:823-831`) |
| `run/culvert/reference.json` | `golden_state.json` append-on-transition idea (`golden_gate.py:230`) + `{version, sources[], rules[], status}` |
| `run/culvert/output/staging/<export_id>/` | `run/dossier/staging/` (`dossier.py:852-872`) |
| `approvals.json` rows (`culvert_reconcile`, `culvert_reference`, `culvert_release`, `culvert_rule:purchase`) | `culvert.py:2712-2737` row + `profile.official_provenance` |

## Pattern Assignments

### `src/kcs_core/culvert_reconcile.py` (service, transform)

**Primary analog (shape only):** `src/kcs_core/reconcile.py` — the only module that
reconstructs a two-sided Decimal balance, names a status vocabulary and traces operands.
**Do not import `ReconcileMapping` / `ReconcileRow` / `bvtc_nen` / `k_region`**: those are
the earthwork nền balance (`reconcile.py:28-55`) and CONTEXT forbids the semantics.

**Module docstring + named error** (`reconcile.py:1-25`) — state the requirement IDs, the
Decimal rule and the fail-closed behaviour, then stop:

```python
"""QTY-04 nền-only remaining reconstruction (D-01..D-04).
... computed at full Decimal precision, never clamped, and a disagreement ...
pauses at a named checkpoint instead of silently fixing the reconstruction (D-01)."""

class ReconcileError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```

**Decimal coercion — never `float()`** (`reconcile.py:58-61`, identical at
`takeoff.py:130-134`):

```python
def _dec(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))
```

**Two-sided row with a separate adjustment column and an exact difference**
(`reconcile.py:104-174`) — the shape D-03 needs. Note the discipline to copy: missing
operands collect into `errors` and raise, **they never become `Decimal(0)`**:

```python
    def get(alias, label):
        if alias is None:
            return None
        if alias not in areas:
            errors.append(f"missing area for {label} alias {alias}")
            return None
        return _dec(areas[alias])
    ...
    if errors:
        raise ReconcileError(errors)
    remaining_before = bvtc - sum(prior_vals, Decimal(0))
```

**Status vocabulary + separate checkpoint list** (`reconcile.py:146-158`) — copy the
"precedence order is explicit and a mismatch is a checkpoint, not a silent fix" shape:

```python
    status = "ok"
    checkpoints: list[str] = []
    if remaining_after < 0:
        status = "overrun"  # overrun takes precedence over a workbook mismatch
    if con_lai is not None and remaining_after != con_lai:
        if status == "ok":
            status = "mismatch"
        checkpoints.append("workbook_con_lai_mismatch")
```

Phase 12's closed vocabulary is `ok | pending | mismatch | conflict` and the reason list is
`unresolved: [...]` — **never an empty string** (12-RESEARCH Pattern 1).

**"Missing is a state, never 0" row shape** (`takeoff.py:1320-1345`, `_state_line`) — the
exact precedent for a reconcile row whose BVTC side or takeoff side is absent. Copy the
`None`-fields + `status` + `reason` + `locator` discipline:

```python
def _state_line(group: dict, status: str, reason, locator=None) -> dict:
    """A line that is a listed STATE, not a computed quantity: no raw, no display
    and never a 0 (CUL-05, CUL-08)."""
    return {..., "unit": None, "raw": None, "displayed": None,
            "status": status, "reason": reason}
```

**Takeoff side is COPIED, never recomputed** (`takeoff.py:1492-1582`) — read
`run/culvert/takeoff/results.json` and mirror `compute`'s own invariant: only
`status == "ok"` and `rollup != "part"` lines reach a total (`takeoff.py:1543-1552`).
Anything else is `pending` with the line's own `reason`, never summed:

```python
        if raw is not None:
            computed[line["scope_id"]] = raw
            units[line["scope_id"]] = line["unit"]
            if line["status"] == "ok" and line.get("rollup") != "part":
                native_unit = str(line["unit_native"])
                totals[native_unit] = totals.get(native_unit, Decimal(0)) + _dec(
                    line["qty_native"]
                )
```

**Rule lifecycle for the purchase table (DOC-05, D-06/D-07/D-08)** — take the propose
builder from `propose_rule` (`takeoff.py:781-833`) and the *survey* builder from
`discover_rounding` (`takeoff.py:716-771`). This is the direct analog for D-07's "survey
the chosen document set and PROPOSE waste / commercial stock / rounding": note that the
survey emits **no `places` and no `mode` key at all**, and an empty survey writes
`rules: []` rather than inventing a row:

```python
def discover_rounding(run_dir) -> list[dict]:
    """Survey the PERSISTED evidence store for rounding candidates (D-13, A6).
    ... No ``places`` and no ``mode`` key is ever emitted — the cell format
    proves nothing about the rounding, and conflicting formats for one
    (unit, step) keep both candidates rather than picking a winner."""
    ...
                    "basis": {
                        "sheet": cell.get("sheet"),
                        "address": cell.get("address"),
                        "number_format": number_format,
                        "note": note,
                    },
                    "examples": ([] if raw_value in (None, "") else [{"raw": str(raw_value)}]),
```

```python
    payload = {
        "kind": kind,
        "version": _next_version(run_dir, kind),
        "source_locators": source_locators,
        "rules": rules_out,
        "basis": basis,
        "examples": examples,
        "status": "proposed",
    }
    _write(rule_path(run_dir, kind), payload)
```

The purchase row's missing field (`waste_pct`, `stock_length`, `round_mode`) must leave the
row `pending` **naming the missing field** — the `discover_rounding` convention (emit no
default) is the precedent, not `_apply_conversion`'s silent return.

**Rounding arithmetic** (`takeoff.py:1179-1200`, `_quantize`) — `rounding=` is mandatory;
the name comes from the approved row, never `GoldenProfile`:

```python
    value.quantize(Decimal(1).scaleb(-int(rule["places"])),
                   rounding=getattr(decimal_module, rule["mode"]))
```

For purchase quantities the mode is the literal `decimal` mode name (`ROUND_UP` is
away-from-zero == Excel `ROUNDUP` for positives; `ROUND_HALF_UP` == Excel `ROUND`) — store
the name verbatim so the audit can print it (12-RESEARCH Pattern 3).

**Versioned reference set (REC-03, D-13)** — no in-repo analog for the artefact; the
*close/transition* shape comes from `golden_gate._append_state` (`golden_gate.py:200-230`):
persist a state row only on a transition, never a cached pass flag. Build + test against a
**labelled synthetic** set; the KM122 reference stays `preparing`.

**Guardrails to state in the module docstring:** pairing is a proposal only (D-01), a group
row must say `match_level: "group"` (D-02), `after_adjustment` is written back NOWHERE
(D-03), and a rule row never mixes two bases (D-05).

---

### `src/kcs_core/culvert_output.py` (service, file-I/O + batch)

**Primary analog:** `src/kcs_core/dossier.py` — the repo's only new-`.xlsx` builder and its
only staging→promote discipline. **Secondary:** `src/kcs_core/office.py` for the PDF step.

**Module docstring + "openpyxl is safe only for a NEW .xlsx"** (`dossier.py:1-21`) — copy
the boundary statement verbatim in spirit:

```python
This module owns the checking path and later JSON sidecars. It never touches
Excel COM, never calls compute_aea, and never saves a .xlsm (host/core split,
CLAUDE.md). openpyxl is safe here only because we build a NEW plain .xlsx.
```

**Workbook build + refuse-before-write ladder** (`dossier.py:155-199`) — the exact
DOC-04 gate. Copy the four refusals and the `Workbook()` / `wb.save()` ending:

```python
    if verify_sources(run_dir) == "locked":
        raise DossierError(["run sources are locked; refusing to write a checking workbook (D-13)"])
    ...
    if out_path.suffix.lower() == ".xlsm":
        raise DossierError([f"checking workbook must be .xlsx, not {out_path.suffix} (T-05-01)"])
    if out_path.exists():
        raise DossierError([f"checking workbook already exists: {out_path} (D-09)"])

    wb = Workbook()
    _fill_theo(wb, run_dir, draft)
    ...
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
```

**Header constants** (`dossier.py:41-60`) — module-level header lists plus a `draft` switch
that renames the sheet; the D-10 "summary → reconciliation → detail" sheet order and the
`ĐVT` / `BVTC` / `bóc tách` / `chênh lệch` column names should be constants of this shape:

```python
THEO_HEADERS = ["STT", "Lý trình", "canonical_id", "area", "status", "warnings"]
AEA_HEADERS = ["Từ", "Đến", "L", "A1", "A2", "V_core", "V_check", "delta"]
```

**Decimal → cell number ONLY at the openpyxl boundary** (`dossier.py:82-90`) — `float(str(d))`
via `Decimal`, never builtin `round()`:

```python
def _num(value) -> float | None:
    """Decimal-as-string persistence -> number for a stored checking cell."""
    if value is None:
        return None
    return float(str(Decimal(str(value))))
```

**DRAFT is NOT enough as a title** — `dossier.py:59,205` (`DRAFT_TITLE`) is the
counter-example CONTEXT explicitly rejects. DOC-07/D-16 needs, in addition: an openpyxl
page header on every sheet so it reaches paper, a `Chưa giải` sheet listing every unresolved
row, per-column `đề xuất` vs `đã duyệt` labels, and the audit `kind`. Print layout is set
**at write time** (verified by the researcher on openpyxl 3.1.5):

```python
ws.page_setup.orientation = "landscape"
ws.page_setup.paperSize = 8              # A3 (D-12)
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0            # never squeeze the table onto one page
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_area = "A1:I120"
ws.print_title_rows = "1:5"              # D-12 repeat the header
ws.oddHeader.center.text = "DRAFT"       # D-16 marker that reaches the PDF
```

**PDF export — the WORKING route, not the documented one** (`office.py:136-183`) — DOC-06
says "bảo toàn vùng in" and the project CLAUDE.md lists `ExportAsFixedFormat`; that API
raises `Document not saved` in this host (05-05 Rule-3). Call the existing helper, do not
write a second COM path:

```python
                wb.Sheets(print_sheets[0]).Activate()
                wb.Sheets(print_sheets).Select()  # export exactly this group, in tab order
                wb.SaveAs(str(pdf_path), FileFormat=57)  # xlTypePDF; honors print areas
```

Two hard-won details to keep: `xlSheetHidden` is `0`, and SaveAs-PDF emits only the active
sheet unless the print sheets are **selected as a group**. `export_pdf` already refuses an
existing `pdf_path` (`office.py:156-157`) and restores visibility in `finally`.

**PDF↔workbook content check (DOC-06)** — read the produced PDF back with the repo's
existing reader pattern (`pdfimg.py:17` `import pymupdf`, open/close discipline at
`pdfimg.py:293-297`):

```python
    doc = pymupdf.open(src)
    try:
        words = doc[page].get_text("words")
    finally:
        doc.close()
```

For a plain text presence check use `page.get_text()`; page count alone cannot satisfy
"kiểm tra nội dung khớp Excel". **Wave-0 probe A1/A2** decides whether the watermark and
accents survive into the extracted text.

**Never-overwrite naming** (`dossier.py:863-872`) — reuse the helper's shape; note it checks
BOTH members, and Phase 12's set is six files so extend the same pattern rather than
inventing a counter:

```python
def _unique_stem_paths(out_dir: Path, stem: str) -> tuple[Path, Path]:
    """Never-overwrite (stem).xlsm/.pdf pair; -2, -3, ... on collision (D-09)."""
    xlsm = out_dir / f"{stem}.xlsm"; pdf = out_dir / f"{stem}.pdf"; n = 2
    while xlsm.exists() or pdf.exists():
        xlsm = out_dir / f"{stem}-{n}.xlsm"; pdf = out_dir / f"{stem}-{n}.pdf"; n += 1
    return xlsm, pdf
```

**Whole-set promote (D-14/D-15)** — `promote_pair` (`dossier.py:1001-1088`) is the
two-artefact analog of the six-artefact release. Copy exactly these four steps: re-verify
the sha recorded at export before any copy, refuse an empty file, `_unique_stem_paths`, then
record the hashes in the ledger with `official_provenance(gate="culvert_release", ...)`:

```python
    current_sha = hashlib.sha256(xlsm_path.read_bytes()).hexdigest()
    if current_sha != recorded_sha:
        raise DossierError([f"staged XLSM sha256 changed since export (recorded {recorded_sha}, "
                            f"current {current_sha}); refusing to promote (D-13)"])
    ...
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise DossierError([f"staged PDF missing or empty: {pdf_path}; refusing to promote (DOC-02)"])
```

**Do NOT copy `ops._latest_staging`** (`ops.py:195-205`) — it sorts by `st_mtime`; Phase 12
selects by the recorded `export_id` + sha256 (12-RESEARCH Pitfall 8).

---

### `src/kcs_core/takeoff.py` (service, rule store) — MODIFY

**Analog:** in-file. The change is one tuple entry plus one builder and one loader.

```python
RULE_KINDS = ("kgm", "conversion", "rounding")   # takeoff.py:104  ->  + "purchase"
```

Everything downstream is already generic over `kind` and was verified this session:

- `rule_path` builds `run/culvert/rules/{kind}.json` through `_valid_id` + `require_run_artifact` (`takeoff.py:179-180`, `:151-168`).
- `propose_rule` / `approve_rule` validate membership in `RULE_KINDS` (`takeoff.py:790-794`, `:1595-1599`).
- `_token_valid_rule` matches a `culvert_rule` row by `kind` + `token_valid` (`takeoff.py:967-976`).
- The loaders are **per-kind** (`takeoff.py:979-1009`), so `rules/purchase.json` cannot reach
  `compute`:

```python
def _rounding_rows(run_dir: Path) -> list[dict] | None:
    if not _token_valid_rule(run_dir, "rounding"):
        return None
    payload = _load(rule_path(run_dir, "rounding")) or {}
    return [row for row in payload.get("rules") or []
            if isinstance(row, dict) and row.get("places") is not None and row.get("mode")]
```

**`RULE_KINDS` is read in four places** — grep before and after (12-RESEARCH Pitfall 5):
`takeoff.py:791`, `takeoff.py:1596`, `ops.py:~2554`, `ops.py:~2657` (three are error-message
joins, one is the loader). The audit side is generic by glob and needs no edit for this part.

**Watch `_PURCHASE_ROLES`** (`takeoff.py:89`) — it already exists
(`("purchase_qty", "stock_qty", "order_qty")`) and Phase 11 review **WR-02** records that
`edit_lines` `set_role` does not re-guard purchase roles. The new purchase rule kind must
not widen that hole; the docstring at `takeoff.py:86-89` records the intent.

---

### `src/kcs_core/audit.py` (registry + transform) — MODIFY

**Analog:** in-file. Three separate edits, none of which may touch the earthwork branch.

**1. `_accepted_blockers` (`audit.py:312-341`)** — the highest-risk edit. Today it mixes
shared safety rows with one earthwork-only row:

```python
    run = _load(run_dir / "run.json") or {}
    if run.get("status") != "active":
        reasons.append(f"sources: run status {run.get('status')}")
    areas = _load(run_dir / "areas.json")
    if areas is not None and areas.get("run_status") != "complete":
        reasons.append(f"areas: run_status {areas.get('run_status')}")

    state = _load(run_dir / "golden_state.json")
    rows = state.get("rows") if isinstance(state, dict) else state
    if not rows:
        reasons.append("golden: no passing both-fixture verify (run kcs verify)")   # <- earthwork only
```

Extract a `_culvert_blockers` that keeps every shared row (`run status active`,
`areas run_status` when areas exist, lift token when `commit.json` exists, dossier promote
record when a promoted pair exists — `_lift_range_blockers` / `_dossier_blockers` at
`audit.py:280-341`) and drops the golden row, then dispatch on the observable artefact set
(12-RESEARCH Open Question 1). Do **not** weaken `verify_golden`; a culvert run has no
`tabular.json` and `verify_golden` fails closed on that (`golden_gate.py:243-251`), and
`assert_official_writable` evaluates BOTH K95/K98 fixtures by name
(`golden_gate.py:260-276`, `FIXTURE_NAMES` at `:30`).

**2. `_decision_key` (`audit.py:344-395`)** — every new gate MUST be registered ABOVE the
fall-through. The file's own comment records the lesson:

```python
        # Phase 11 (D-13/D-16): rule tables and line groups are their own content
        # keys, registered BEFORE the areas:confirm fall-through so a takeoff
        # token is never looked up in the earthwork namespace (Pitfall 9).
        if gate == "culvert_rule":
            kind = row.get("kind") or sid
            return f"culvert:rule:{kind}" if kind else "culvert:rule"
        if gate == "culvert_takeoff":
            scope = row.get("scope_id") or sid
            return f"culvert:takeoff:{scope}" if scope else "culvert:takeoff"
        return f"areas:confirm:{sid}" if sid else "areas:confirm"        # <-- fall-through
```

Add branches for `culvert_reconcile` / `culvert_reference` / `culvert_release` in the same
shape (content key scoped by group id / version / export_id).

**3. `_current_hashes` (`audit.py:398-518`)** — add the matching current-content entries.
Key and hash must stay **symmetric**: a key with no hash reports `stale` with
`"no current content hash available for this gate"` (`audit.py:557-558`). Copy the glob
idiom:

```python
    rules_dir = run_dir / "culvert" / "rules"
    if rules_dir.is_dir():
        for f in sorted(rules_dir.glob("*.json")):
            data = _load(f)
            kind = (data or {}).get("kind") or f.stem
            current[f"culvert:rule:{kind}"] = summary_hash(data)
```

**4. `build_audit` payload (`audit.py:581-641`)** — add `quantities["culvert"]` and
`outputs["culvert_export"]` beside the existing buckets, and reuse `LEDGERS`
(`audit.py:20`) / `PROVENANCE_FIELDS` (`:21-30`) / `classify_decisions` (`:521-569`) as they
are. The accepted-write guard is already correct and stays:

```python
        accepted = run_dir / "audit.json"
        if accepted.exists():
            raise AuditError([f"audit.json already exists: {accepted}; an accepted audit is immutable (D-03)"])
```

---

### `src/kcs_core/ops.py` (controller, request-response) — MODIFY

**Analog:** the file's own Phase-11 culvert block, already banner-delimited
(`ops.py:2306-2313`). Add the Phase-12 ops under a second banner in the same order.

**Envelope contract** (`ops.py:94-117`) — every new op returns exactly five keys:

```python
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2
```

**JSON-arg coercion** (`ops.py:2316-2325`) — reuse `_takeoff_json` for every list/JSON CLI
flag instead of writing a second parser:

```python
def _takeoff_json(value, label: str):
    if not isinstance(value, str):
        return value, None
    try:
        return json.loads(value), None
    except ValueError as e:
        return None, envelope("error", errors=[f"{label} must be valid JSON: {e}"])
```

**Propose-op skeleton** (`ops.py:2328-2380`) — resolve → verify → core call → D-11 triple →
`ok` + artifacts + checkpoints. A propose op **never** writes a ledger row:

```python
    run_dir = resolve_run(run)
    parsed, parse_error = _takeoff_json(bindings, "--bindings")
    if parse_error is not None:
        return parse_error
    ...
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        payload = takeoff.propose_lines(run_dir, parsed)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(payload, (...))
    return envelope("ok", data=triple,
                    artifacts=[str(run_dir / "culvert" / "takeoff" / "lines.json")],
                    checkpoints=[{"gate": "culvert_takeoff", "scope_id": group["scope_id"],
                                  "action": "approve", **triple} for group in payload["groups"]])
```

**Approve-op skeleton** (`ops.py:2433-2461`, `:2646-2675`) — reviewer gate **FIRST**, then
core token, then `write_approvals`:

```python
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    ...
        token = takeoff.approve_group(run_dir, str(scope_id), reviewer, driver=driver)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    try:
        write_approvals(run_dir, token)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "approvals.json")])
```

**DRAFT vs OFFICIAL gate lives HERE, in `op_*`** — that is what makes "no bypass from CLI
or MCP" structural rather than a promise. The envelope already maps a blocked set to exit 2
(`ops.py:115-117`). There is **no `--force` flag** anywhere, matching CONTEXT.

**Pending surfacing** (`ops.py:1163-1410`) — extend `op_pending`'s existing blocks
(rule tables at `:1347-1368`, line groups at `:1369-1388`) with the reconcile group / purchase
group / reference / release items in the same `{"gate", "artifact", "action"}` shape; the
return line is unchanged:

```python
    return envelope(
        "paused" if items else "ok", data={"pending_count": len(items), "pending": items}
    )
```

**Reviewer gate** (`ops.py:134-147`) — reuse verbatim, never reimplement.

---

### `src/kcs_cli/main.py` (controller, request-response) — MODIFY

**Analog:** in-file `_cmd_culvert` (`main.py:352-449`) — a flat
`if args.<flag>: return render_envelope(op_...)` chain ending in a default branch:

```python
    if args.takeoff_approve:
        return render_envelope(
            op_culvert_takeoff_approve(args.run, args.scope_id, args.reviewer)
        )
    if args.rule_propose:
        return render_envelope(
            op_culvert_rule_propose(args.run, args.kind, rules=args.rules)
        )
```

**Parser** (`main.py:838-1130`) — new flags go into the **existing** `culvert_action`
mutually exclusive group (`main.py:841`), so two actions can never combine. Closed
vocabularies use `choices=` — and `--kind` is one of them, so it must be widened in the
same task as `RULE_KINDS`:

```python
    culvert_action = p_culvert.add_mutually_exclusive_group(required=True)
    culvert_action.add_argument("--rule-propose", action="store_true", help=...)
    ...
    p_culvert.add_argument(
        "--kind",
        choices=["kgm", "conversion", "rounding"],     # main.py:1117 -> + "purchase"
        help="rule table kind (--rule-propose/--rule-approve; D-07, D-12, D-13)",
    )
```

Also update the subparser `help=` text (`main.py:836-839`) to mention the Phase-12 actions.

---

### `src/kcs_mcp/server.py` (controller, request-response) — MODIFY

**Analog:** the culvert takeoff/rule tools (`server.py:761-845`). One `@mcp.tool()` per op,
a docstring that states the gate/refusal behaviour, `driver="mcp"` on every approval,
`_dumps(...)` around the envelope:

```python
@mcp.tool()
def culvert_takeoff_approve(run: str, scope_id: str, reviewer: str) -> str:
    """Approve ONE takeoff line group (official, explicit reviewer required,
    driver=mcp): the culvert_takeoff row hashes exactly that persisted group, so a
    role/formula/rule change stale-dates this scope alone and every other group
    stays pending — one approve never completes the culvert."""
    return _dumps(
        ops.op_culvert_takeoff_approve(run, scope_id, reviewer, driver="mcp")
    )
```

Rules from the module docstring (`server.py:1-9`): typed parameters, **no generic
dispatcher**; proposal tools return the D-11 triple already on the envelope; approval tools
take an explicit `reviewer: str` and pass `driver="mcp"`; proposal and approval are separate
tool names.

Adding a tool without extending `INTEGRATE_TOOLS` fails `test_typed_tools_not_dispatcher`
(`names == INTEGRATE_TOOLS`).

---

### `src/kcs_core/office.py` (host boundary) — MODIFY (optional, +1 helper)

**Analog:** in-file. If the PDF↔workbook content check lands host-side, mirror
`inspect_print_layout` (`office.py:75-119`): `DispatchEx` + `Visible=False` +
`DisplayAlerts=False`, `Open(..., UpdateLinks=0)`, `wb.Close(SaveChanges=False)` and
`excel.Quit()` in nested `finally`s, and `RuntimeError` wrapping `pywintypes.com_error`:

```python
    try:
        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False
        try:
            wb = excel.Workbooks.Open(str(staged_xlsm), UpdateLinks=0)
            try:
                ...
            finally:
                wb.Close(SaveChanges=False)
        finally:
            excel.Quit()
    except pywintypes.com_error as e:
        raise RuntimeError(f"Excel COM failure during inspect_print_layout: {e}") from e
```

Do **not** add a second COM entry point: `export_pdf` stays the single PDF path.

---

### `tests/test_culvert_reconcile.py` + `tests/test_culvert_output.py` (test, Wave 0) — NEW

**Analog:** `tests/test_culvert_takeoff.py`.

**Header + import discipline** (`test_culvert_takeoff.py:1-31`) — imports of the
not-yet-written module live **inside test bodies** so collection succeeds while RED:

```python
"""Phase 11 Wave 0: named culvert takeoff tests (CUL-01..CUL-08, MAP-06,
RUN-02, D-01..D-16).

Every import of kcs_core.takeoff and of the later op_culvert_takeoff_* /
op_culvert_rule_* ops lives INSIDE a test body so collection succeeds while
those modules/ops are still unwritten (Nyquist Wave 0 ...).
Fixtures are in-test synthetic run dirs written under runs/ + run/culvert/;
live templates/ files are NEVER expected answers (D-16) and no workbook digit
is pinned as an approved number. Run with PYTHONUTF8=1.
"""
```

**Minimal fixture helpers, no fixture framework** (`test_culvert_takeoff.py:39-56`) and a
synthetic run built with the real `start_run` (`:68-98`):

```python
def _write_json(path: Path, payload) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path

def _approvals(run_dir) -> list[dict]:
    path = Path(run_dir) / "approvals.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))
```

```python
    src = tmp_path / "cul.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic culvert takeoff source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
```

Conventions carried over: `RV = "Tran Thi Lan"` as a plain reviewer constant; assertions
check `status` and the *presence* of named states, not magic numbers; a `_culvert_run()`
helper builds the token-valid ledger rows directly with `summary_hash` so no op call is
needed (`test_culvert_takeoff.py:68-100`). Phase 12 needs the same helper shape for a
token-valid takeoff `results.json` and a **labelled synthetic reference** (no KM122 number).

**Excel marker discipline** (`tests/test_office.py:94`) — only the export/PDF tests carry it;
keep workbook-build / reconcile / purchase / reference / gate tests Excel-free:

```python
pytestmark = [pytest.mark.requires_excel]
```

**Module-source guard helper** (`test_culvert_takeoff.py:52-60`) — `_takeoff_code` strips
the docstring before asserting what the code may not do. Reuse this shape for "no Phase 12
path calls `Workbook.save` on a `.xlsm`" and "no `--force` flag exists":

```python
def _takeoff_code(takeoff) -> str:
    """The module source WITHOUT its docstring: a docstring may NAME what the
    code is forbidden to do, the code may not do it."""
```

---

### `tests/test_kcs_mcp.py` (test, contract + parity) — MODIFY

**Pinned sets** (`test_kcs_mcp.py:251-319`) — every new MCP tool name goes into
`INTEGRATE_TOOLS` **and**, for propose/approve pairs, into `PROPOSAL_APPROVE_NAMES`
(`:321-344+`), in the same task as the tool. `names == INTEGRATE_TOOLS` is an exact-equality
assertion.

**Parity template** — the shape to copy for `test_parity_culvert_reconcile`: call the op,
call the MCP tool, assert the five envelope keys, then compare `normalize_payload(op_env)`
to `normalize_payload(mcp_env)` (which drops `TRANSPORT_KEYS` and rewrites run-dir paths).
CLI parity goes through `cli_main.main([...])` and the returned exit code.

---

### `tests/test_audit.py` (test) — MODIFY

**Analog:** in-file earthwork cases. `tests/test_audit.py` + `tests/test_golden_gate.py` +
`tests/golden/` are the **BASE-01 regression surface** — make "the earthwork branch is
behaviourally identical" an explicit verification item, not an assumption. Add the culvert
cases (`kind: accepted` with no `tabular.json` and no `golden_state` row, plus the per-row
trace test) beside them using the same `_write_json` / `_load` helpers
(`test_audit.py:17-29`).

---

### `tests/test_culvert_takeoff.py` (test) — MODIFY (one line)

Add one membership assertion beside the existing one:

```python
    assert "conversion" in takeoff.RULE_KINDS      # existing (~line 1100)
    assert "purchase" in takeoff.RULE_KINDS         # Phase 12 (12-RESEARCH A6)
```

## Shared Patterns

### Envelope (all new ops)
**Source:** `src/kcs_core/ops.py:94-117`
**Apply to:** every `op_*` in the Phase-12 block
```python
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2
```

### Official reviewer gate
**Source:** `src/kcs_core/ops.py:134-147`
**Apply to:** every Phase-12 approve op, before anything is written
```python
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
```
Never set `human_evidence` in Phase 12: `official_provenance` already defaults to
`{"mechanism": "agent_param", "human_confirmed": False}` and raises `ValueError` on an
unobserved `human_confirmed=True` (`profile.py:115-133`).

### Approval row + staleness engine
**Source:** `src/kcs_core/takeoff.py:1605-1625` (row), `profile.py:86-90` (`summary_hash`),
`profile.py:147-153` (`token_valid`), `result.py:211-222` (`write_approvals`)
**Apply to:** `culvert_reconcile:{group}`, `culvert_rule:purchase`, `culvert_reference`, `culvert_release`
```python
    row = {
        "scope_id": str(scope_id),
        "summary_hash": summary_hash(group),
        "approved": True,
        "gate": "culvert_takeoff",
        "reviewer": reviewer,
    }
    row.update(official_provenance("culvert_takeoff", "culvert_takeoff_approve",
                                   summary_text, group, reviewer, driver=driver))
```
`summary_hash` is canonical (`sort_keys=True, ensure_ascii=False`) — never hash with an
inline `json.dumps`. Hashing the persisted dict means any later edit stale-dates the token
for free. **Deselecting a row is a re-propose/rewrite, not a new "unapprove" op.**

### Guarded artifact path
**Source:** `src/kcs_core/pdfimg.py:58-71` (`require_run_artifact`), `:74-95`
(`require_recorded_source`), `:389-396` (`_valid_section_name`)
**Apply to:** every new `run/culvert/...` path and every source read
```python
def require_run_artifact(run_dir: Path, path: Path) -> Path:
    errors: list[str] = []
    status = verify_sources(run_dir)              # verify_sources runs FIRST
    if status != "active":
        errors.append(f"run is {status}; refusing to touch run artifacts")
    resolved = Path(path).resolve()
    if not resolved.is_relative_to(Path(run_dir).resolve()):
        errors.append(f"run artifact must live under the run directory: {path}")
    if errors:
        raise PdfImgError(errors)
    return resolved
```
Id-as-filename-component goes through `takeoff._valid_id` (`takeoff.py:151-162`), which
uses `_valid_section_name`. Use both guards; do not invent a third.

### Atomic JSON write
**Source:** `src/kcs_core/dossier.py:93-115`
**Apply to:** `reconcile/rows.json`, `reference.json`, the export manifest
```python
    tmp = path.parent / f".{path.name}.{os.getpid()}.tmp"
    try:
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
```
Never `path.write_text(...)` inline for an artefact that gates a release.

### Decimal serialization
**Source:** `src/kcs_core/result.py:14-16`; openpyxl boundary `dossier.py:82-90`
**Apply to:** every Phase-12 artefact and op `data`
```python
def _to_dict(obj):
    if isinstance(obj, Decimal):
        return str(obj)
```
JSON carries Decimal **strings**; the only `float()` is at the openpyxl cell boundary via
`float(str(Decimal(str(value))))`. Never builtin `round()`.

### Never-overwrite output naming
**Source:** `src/kcs_core/dossier.py:863-872`
**Apply to:** both workbooks, both PDFs, and the promoted audit — extend the helper to the
six-file set rather than inventing a counter.

## No Analog Found

Patterns with no in-repo precedent — the planner should take these from `12-RESEARCH.md`
directly.

| Pattern | Why no analog | Where the planner gets it |
|---------|---------------|---------------------------|
| Two-sided row with `match_level: "line" \| "group"`, per-side source locators and an exact `difference` (REC-01, D-01/D-02) | `ReconcileRow` (`reconcile.py:42-55`) is the earthwork nền balance with `bvtc_nen`/`k_region`; CONTEXT forbids importing those semantics | `12-RESEARCH.md` § Pattern 1 + Pattern 2 |
| Group form: one BVTC total ↔ N named takeoff members, no back-allocation, no parent+child double count (D-02) | `sum_parts` (`takeoff.py:1377-1385`, `:1508-1524`) is order-dependent; nothing in the repo reconciles a total against a member list | `12-RESEARCH.md` § Pattern 2 (+ 11-REVIEW WR-01/WR-05) |
| Purchase arithmetic chain `base → waste → ÷ stock → round → purchase_qty` with a visible `remainder` (D-05..D-08) | `_apply_conversion` (`takeoff.py:1012-1073`) only shows-or-nothing a converted figure; no chain, no residue | `12-RESEARCH.md` § Pattern 3 |
| Versioned reference set with a `preparing` → `closed` transition carrying source sha256 + per-row `expected` + locator + decision ids (REC-03, D-13) | `golden_state.json` (`golden_gate.py:200-230`) appends a state row on transition but has no versioned expected-value payload | `12-RESEARCH.md` § Requirements REC-03 + Open Question 2 |
| Whole-set release of SIX artefacts under one `export_id`, refused if any member fails (D-14) | `promote_pair` (`dossier.py:1001-1088`) is the two-artefact analog; the export-id + all-or-nothing set rule is new | `12-RESEARCH.md` § Pattern 6 |
| DRAFT watermark + unresolved list **inside** the workbook/PDF (DOC-07, D-16) | `dossier.write_checking`'s `DRAFT_TITLE` (`dossier.py:59,205`) is exactly the insufficient behaviour CONTEXT names | `12-RESEARCH.md` § Pattern 5 + Pitfall 9 + Wave-0 probe A1/A2 |
| Culvert-domain accepted conditions that keep the shared safety rows and drop the K95/K98 fixture rows (AUD-03) | `_accepted_blockers` (`audit.py:312-341`) has one undivided condition set; `verify_golden` fails closed without `tabular.json` (`golden_gate.py:243-251`) | `12-RESEARCH.md` § Pattern 5 + Open Question 1 |

## Metadata

**Analog search scope:** `src/kcs_core/`, `src/kcs_cli/`, `src/kcs_mcp/`, `tests/`
**Files read this session:** `reconcile.py`, `office.py`, `profile.py`, `dossier.py`
(1-215, 780-899, 985-1088), `audit.py` (1-40, 300-449, 452-641), `takeoff.py`
(88-202, 520-599, 700-835, 885-964, 960-1069, 1320-1351, 1478-1577, 1578-1667), `ops.py`
(88-152, 190-229, 1163-1414, 2306-2560, 2594-2683, 3223-3279), `main.py` (340-449, parser
grep), `server.py` (1-30, culvert tools), `pdfimg.py` (50-99, 286-303), `result.py` (1-30,
195-234), `area.py` (542-591), `golden_gate.py` (229-323), `culvert.py` (grep),
`tests/test_culvert_takeoff.py` (1-98), `tests/test_kcs_mcp.py` (240-344),
`tests/test_audit.py` (1-40), `tests/test_office.py` (marker grep), `11-PATTERNS.md`
**Tracked-source check:** every cited analog path verified with `git ls-files`; no
`.gsd/capabilities/` mirror path emitted. `src/kcs_core/culvert_reconcile.py` and
`src/kcs_core/culvert_output.py` verified absent (`exists=n tracked=0`).
**Pattern extraction date:** 2026-09-17
