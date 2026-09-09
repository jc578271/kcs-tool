# Phase 8: Carryover Gates and AGY Tracer - Pattern Map

**Mapped:** 2026-09-09
**Files analyzed:** 12 (10 modify, 1 exists-but-called-new in research, 1 run-only)
**Analogs found:** 12 / 12 (all in tracked source; every analog verified `git ls-files` — `runs/` artifacts are gitignored leads, never analogs)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog (same file's existing code) | Match Quality |
|-------------------|------|-----------|---------------------------------------------|---------------|
| `src/kcs_core/pdfimg.py` (modify: CR-01) | service (PDF geometry) | transform (page→engineering) | `derive_calibration` own h-branch, pdfimg.py:497-501 | exact (fix mirrors the guard that exists for H) |
| `src/kcs_core/pdfimg.py` (modify: WR-02) | service | file-I/O | `require_run_artifact` pdfimg.py:58-71 + `verify_sources` run.py:186-219 | role-match |
| `src/kcs_core/pdfimg.py` (modify: WR-01) | service | transform | `lift.py` `section_approval_token` lift.py:584-596 (splat) | exact |
| `src/kcs_core/pdfimg.py` (modify: WR-06) | service | file-I/O | `render_overlay` pdfimg.py:1215+ / `resolve_calibration_path` pdfimg.py:425 | role-match |
| `src/kcs_core/ops.py` (modify: WR-03, section guard) | service (orchestration) | request-response | `op_pdf_calibration_approve` ops.py:996-1030 (+ `_valid_section_name` pdfimg.py:365-372) | exact |
| `src/kcs_core/ops.py` (new: `op_pdf_reject`, D-04) | service | request-response | `op_repair_reject` ops.py:405-418 | exact |
| `src/kcs_core/ops.py` (new: `op_pending`, D-12) | service | request-response (read-only) | `op_check` ops.py:241-249 | role-match |
| `src/kcs_core/ops.py` (new: `op_host_probe`, D-02) | service | event-driven (host round-trip) | envelope+artifact pattern of `op_pdf_calibration_propose` ops.py:965-993 | partial (no in-repo async/elicitation analog) |
| `src/kcs_core/area.py` (modify: WR-04) | service (compute) | batch | `_token` area.py:324-336 + gate-filter precedent ops.py:1256-1262 | exact |
| `src/kcs_core/profile.py` (modify: `human_evidence`) | model (approval token) | CRUD (append-only) | `official_provenance` profile.py:93-115 (extends itself) | exact |
| `src/kcs_core/audit.py` (modify, optional) | service (classifier) | transform | `classify_decisions` audit.py:417-465 | exact |
| `src/kcs_mcp/server.py` (modify: host_probe/pdf_reject/pdf_pending tools) | controller (MCP) | request-response | `repair_reject` tool server.py:110-115; envelope wrapper server.py:22-23, 31-56 | exact |
| `tests/test_pdf_calibration.py` (modify) | test | — | `test_fail_closed_coincident_anchors` tests/test_pdf_calibration.py:202-217 | exact |
| `tests/test_area.py` (modify) | test | — | `test_compute_refuses_duplicate_handle` tests/test_area.py:132+ | role-match |
| `tests/test_kcs_mcp.py` (modify) | test | — | in-memory session pattern tests/test_kcs_mcp.py:218-231 | exact |
| `tests/test_ops.py` (modify — **already exists**, 402 lines; research's "new test_ops.py" is wrong) | test | — | `test_official_token_provenance` tests/test_ops.py:352-375 | exact |
| `tests/test_golden.py` + `tests/test_kcs_mcp.py` parity (run only, no edit) | test | — | BASE-01: existing suite re-run, not rewritten | n/a |

## Pattern Assignments

### CR-01 fix — `src/kcs_core/pdfimg.py::derive_calibration` (fail-closed scale derivation)

**Analog:** the horizontal guard that already exists in the same function, pdfimg.py:497-507.

```python
# pdfimg.py:497-507 (current, verbatim) — H has a real branch, V silently keeps None
s_h = s_v = None
if h and rd is not None:
    page_dist = _distance(h[0], h[1])  # Euclidean pair distance (RESEARCH Q3)
    if page_dist != 0:
        s_h = rd / page_dist
if v and rdl is not None:
    page_dy = abs(v[1][1] - v[0][1])
    if page_dy != 0:
        s_v = rdl / page_dy          # <-- BUG: no else; s_v stays None, no error
if errors:
    raise PdfImgError(errors)
```

The hole: `_anchor_pair` (pdfimg.py:547-551) only refuses **identical** points — two distinct V anchors sharing y (`(80,400)`,`(81,400)`) pass validation, `page_dy == 0` skips assignment with no error, and pdfimg.py:520 serializes `"s_v": str(s_v)` → `"None"`. Copy the error wording style from `_anchor_pair`'s coincident message:

```python
# pdfimg.py:547-551 (verbatim) — the wording family to extend
if pts[0] == pts[1]:
    errors.append(
        f"{label} anchors are coincident; the page distance is zero and no "
        f"default scale may be invented (D-05)"
    )
```

**Fix shape (research Pattern 1):** else-branch appends the zero-delta error; after both branches, require `s_h`/`s_v` non-None and positive before `raise PdfImgError(errors)` — block at **propose** time instead of at normalize time (normalize already dies on `Decimal("None")` at pdfimg.py:899-906, but the gate already accepted invalid input by then).

**Regression test to copy:** `tests/test_pdf_calibration.py:202-217` (`test_fail_closed_coincident_anchors`) — same `_synthetic_pdf` + `_cal_kwargs` + `mark_region` scaffold (tests/test_pdf_calibration.py:21-70), with `v_anchors=[(80, 400), (81, 400)]` (same y, distinct x — currently has **no test at all**; assert `PdfImgError` and `not list(run_dir.rglob("calibration*.json"))`).

---

### WR-02 fix — recorded-source check on every `op_pdf_*`/pdfimg path opener

**Analog:** `require_run_artifact` (pdfimg.py:58-71) — the existing guard shape to copy verbatim for a new `require_recorded_source(run_dir, src)`:

```python
# pdfimg.py:58-71 (verbatim)
def require_run_artifact(run_dir: Path, path: Path) -> Path:
    """Hash-guard the recorded sources, then confirm the artifact path resolves
    under the run directory (T-07-04; cad.require_working_dxf shape)."""
    errors: list[str] = []
    status = verify_sources(run_dir)
    if status != "active":
        errors.append(f"run is {status}; refusing to touch run artifacts")
    resolved = Path(path).resolve()
    run_root = Path(run_dir).resolve()
    if not resolved.is_relative_to(run_root):
        errors.append(f"run artifact must live under the run directory: {path}")
    if errors:
        raise PdfImgError(errors)
    return resolved
```

The new check compares `str(Path(src).resolve())` against the `sources[].path` recorded in `run.json` — the manifest written by `start_run` (run.py:160-169, `str(path.resolve())`, absolute, UTF-8). Apply at the top of `list_pages` (pdfimg.py:169), `mark_region` (:212), `propose_station` (:247), `propose_paths` (:689), and wherever `derive_calibration`/`attach_external_measure` open a document. Ops callers already wrap `PdfImgError` → `_error_envelope` (ops.py:961-964), so CLI/MCP parity is free.

**Warning sign the fix is needed (Pitfall 6):** artifacts whose `source` string is not a recorded `run.json` path — see pdfimg.py:201 (`"source": str(src)` written unchecked).

---

### WR-01 fix — splat provenance onto PDF token rows (pdfimg.py:1562-1577)

**Analog:** `lift.py` `section_approval_token` — the row shape `classify_decisions` already reads as `current`:

```python
# src/kcs_core/lift.py:584-596 (verbatim) — splat at ROW level
return {
    "section": section_id,
    "summary_hash": summary_hash(canonical),
    "approved": True,
    **official_provenance(
        gate="lift",
        action="approve",
        summary_text=f"lift preview for section {section_id} approved for DWG commit",
        canonical_payload=canonical,
        reviewer=reviewer,
        driver=driver,
    ),
}
```

Current PDF tokens nest it one level down, so `classify_decisions` (audit.py:460-461) sees no top-level provenance fields and marks every PDF row `legacy`:

```python
# pdfimg.py:1562-1577 (current, verbatim) — the nested shape to flatten
def _pdf_token(section: str, payload: dict, gate: str, reviewer: str, driver: str) -> dict:
    return {
        "section": section,
        "summary_hash": summary_hash(payload),
        "approved": True,
        "gate": gate,
        "reviewer": reviewer,
        "official_provenance": official_provenance(   # <-- nested; lift splats
            gate, f"{gate}_approve", f"{gate} approval for section {section}",
            payload, reviewer, driver=driver,
        ),
    }
```

**Fix:** replace the nested key with `**official_provenance(...)` exactly like lift.py (keep `gate`/`reviewer`/`summary_hash` top-level keys). `PROVENANCE_FIELDS` (audit.py:21-30) stays **unchanged** — the fields become present at row level, flipping classification to `current` with no classifier edit. Regression: extend `tests/test_audit.py` PDF cases (existing file, 553 lines) to assert a fresh PDF token classifies `current`.

---

### WR-04 fix — gate-aware ledger lookup (`src/kcs_core/area.py::_token`)

**Analog:** the gate-filtered lookup that already exists in `op_pdf_geometry_approve` (ops.py:1256-1262):

```python
# ops.py:1256-1262 (verbatim) — filter by gate + token_valid, not last-wins
rows = _load_json(run_dir / "approvals.json") or []
if not any(
    r.get("gate") == "pdf_calibration"
    and r.get("section") == section
    and token_valid(r, summary.get("calibration") or {})
    for r in rows
):
    return envelope("error", errors=[...])
```

**Current buggy shape** (area.py:324-336, verbatim) — last approved row of ANY gate wins, so a legal calibration re-approve can shadow the standing geometry token:

```python
def _token(run_dir: Path, section_id: str) -> dict | None:
    """Last approved ledger row for the section, or None (D-05, CR-01). ..."""
    approvals_path = run_dir / "approvals.json"
    if not approvals_path.exists():
        return None
    approvals = json.loads(approvals_path.read_text(encoding="utf-8"))
    match = None
    for token in approvals:
        if token.get("section") == section_id and token.get("approved") is True:
            match = token          # <-- WR-04: ignores token["gate"]
    return match
```

**Fix:** keep last-wins *within the geometry gate* — skip `gate == "pdf_calibration"` rows (a geometry re-approve of identical content must still win over its own superseded history). Consumers stay unchanged: `_token` is called at area.py:384 (`compute_section_areas`) and area.py:434 (`compute_areas`), both then `token_valid(token, target)`. Regression: new `tests/test_area.py::test_calibration_row_does_not_shadow_geometry_token` following the existing summary+ledger scaffold (`test_compute_refuses_duplicate_handle`, tests/test_area.py:132+).

---

### D-04 — new `op_pdf_reject` (record a rejection as a ledger row)

**Analog:** `op_repair_reject` (ops.py:405-418, verbatim) — argument-validation-then-ledger shape, error envelope on missing args:

```python
def op_repair_reject(
    run: str, proposal_id: str | None = None, path: str = "exclude", reason: str | None = None
) -> dict:
    """Reject one repair proposal (lifted from _cmd_repair --reject)."""
    run_dir = resolve_run(run)
    if not proposal_id:
        return envelope("error", errors=["--proposal-id is required with --accept or --reject"])
    if not reason:
        return envelope("error", errors=["--reason is required with --reject"])
    try:
        reject_repair(run_dir, proposal_id, path=path, reason=reason)
    except GeometryError as e:
        return _error_envelope(e)
    return envelope("ok", artifacts=[str(run_dir)])
```

`op_pdf_reject(run, section, reason, reviewer=None, driver="cli")` mirrors this: require `section` + `reason`, load the persisted proposal via `pdfimg.resolve_calibration_path` (ops.py:1010 is the exact call to reuse), then `write_approvals(run_dir, {**token_shape, "approved": False, "reason": reason, **official_provenance(...)})`. `classify_decisions` already renders unapproved rows: `if row.get("approved") is not True: decision, reason = "rejected", "approved is false"` (audit.py:438-439). MCP tool analog: `repair_reject` (server.py:110-115).

---

### D-12 — new `op_pending` (list checkpoints awaiting a decision)

**Analog:** `op_check` (ops.py:241-249, verbatim) — the smallest read-only envelope op; plus `_error_envelope` for the domain-error mapping:

```python
def op_check(run: str) -> dict:
    """Verify recorded sources are unchanged (lifted from _cmd_check): ok on
    active, paused (exit 2) on the permanent tamper lock."""
    target = resolve_run(run)
    try:
        status = verify_sources(target)
    except FileNotFoundError:
        return envelope("error", errors=[f"no such run: {target}"])
    return envelope("ok" if status == "active" else "paused", data=status)
```

`op_pending(run)` = `resolve_run` → `verify_sources` first (run.py:186-219 — a locked run must report the lock, never a pending list) → read persisted artifacts only: `pdf/calibration/*.json` proposals vs `approvals.json` tokens + `summaries/*.json`. No new state store (RESEARCH "Don't Hand-Roll": "Small op reading persisted artifacts"). Status `paused` when items await decision, `ok` when none.

---

### D-02 / MAP-07 — `human_evidence` on `official_provenance` + new `op_host_probe`

**Analog (field):** `official_provenance` itself (profile.py:93-115, verbatim) — the block every official token already carries; `human_evidence` is one extra optional key, defaulting to the honest `mechanism="agent_param"`, `human_confirmed=False`:

```python
# profile.py:93-115 (current, verbatim) — extend, never replace
def official_provenance(
    gate: str, action: str, summary_text: str, canonical_payload: dict,
    reviewer: str, driver: str = "cli",
) -> dict:
    """D-14 provenance block every official approval token carries. ..."""
    from kcs_core.golden_gate import CORE_VERSION
    return {
        "timestamp": datetime.now().astimezone().isoformat(),
        "driver": driver,
        "core_version": CORE_VERSION,
        "gate": gate,
        "action": action,
        "summary_text": summary_text,
        "canonical_payload": canonical_payload,
        "reviewer": reviewer,
    }
```

Default block to add (research Pattern 2): `{"mechanism": "agent_param", "human_confirmed": False, "elicitation": {...only when a host-mediated round-trip happened...}}`. `True` is reachable **only** through `ctx.elicit` returning `action="accept"`; decline/cancel writes no token (D-04); host "Method not found" records the error and keeps `agent_param` → classification stays `human_needed`. `PROVENANCE_FIELDS` (audit.py:21-30) must stay unchanged so legacy/current classification logic is untouched.

**Analog (op):** `op_pdf_calibration_propose`'s tail — verify → persist one artifact → envelope with the artifact path (ops.py:965-993):

```python
# ops.py:965-993 (verbatim, trimmed) — artifact-write + checkpoint shape
target = run_dir / "pdf" / "calibration" / f"{sid}.json"
pdfimg.require_run_artifact(run_dir, target)
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps({...}, ensure_ascii=False, indent=2), encoding="utf-8")
triple = _proposal_triple(cal, summary_text)
return envelope("ok", data=triple, artifacts=[str(target)], checkpoints=[...])
```

`op_host_probe(run, probe, root=None)` writes `host_probe.json` (`{at, elicitation, client: {...}}`) with `require_run_artifact` and returns the standard envelope. The **host round-trip lives in the MCP tool, not the op** — the op only records what the tool observed (fail closed: agent-supplied probe text is recorded as `mechanism="agent_param"`, never `human_confirmed`).

**Elicitation types already installed** (mcp 1.29.1, `.venv/Lib/site-packages/mcp/server/elicitation.py:12-36`): `AcceptedElicitation{action:"accept", data}` / `DeclinedElicitation` / `CancelledElicitation`; FastMCP `Context.elicit` requires a pydantic BaseModel with primitive fields. **No in-repo analog exists for an async tool — `host_probe` is the first `async def` tool in server.py.** In-memory test pattern below; probe outcome must be verified on the real host (fail closed per D-02).

---

### WR-03 / section-name guard — `op_pdf_geometry_approve` hardening

**Analog:** the guard that already exists for the calibration path family, `_valid_section_name` (pdfimg.py:365-372, verbatim):

```python
def _valid_section_name(section: str) -> bool:
    """A section id is also a filename component under pdf/calibration; path
    separators and traversal are refused before any write or load (T-07-14)."""
    return (
        bool(section)
        and not any(c in section for c in ("/", "\\"))
        and section not in (".", "..")
    )
```

`op_pdf_geometry_approve` (ops.py:1242) interpolates raw `--section` into `summaries/{section}.json` with no guard — apply `_valid_section_name` before `_load_json`/`write_summary`, matching the existing error-envelope style at ops.py:1005-1008 (`if not section: return envelope("error", errors=[...])`).

---

### D-13 — per-error guidance (no new format)

**Analog:** the envelope itself (ops.py:92-106) + `_error_envelope` (ops.py:123-125). Errors are already a list; the fix is ordering/content of the strings, not structure:

```python
# ops.py:92-106 (verbatim)
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
def envelope(status, data=None, artifacts=None, checkpoints=None, errors=None) -> dict:
    """The D-10 envelope: exactly five keys, list fields never None."""
    return {"status": status, "data": data, "artifacts": list(artifacts or []),
            "checkpoints": list(checkpoints or []), "errors": list(errors or [])}
```

Aggregate `PdfImgError` wording precedent (pdfimg.py:529-531, 543-546): each error names the item, the region/mark, and the decision paragraph (D-05/D-07). New `derive_calibration` errors follow this wording family; nothing renders a traceback.

---

### MCP tools — `src/kcs_mcp/server.py` additions

**Analog:** `repair_reject` tool (server.py:110-115, verbatim) — thin typed wrapper, one op call, `_dumps` envelope:

```python
@mcp.tool()
def repair_reject(
    run: str, proposal_id: str | None = None, path: str = "exclude", reason: str | None = None
) -> str:
    """Reject one persisted repair proposal (path: exclude|repick)."""
    return _dumps(ops.op_repair_reject(run, proposal_id, path=path, reason=reason))
```

Rules that are load-bearing for the new tools: `_dumps(envelope) = json.dumps(envelope, ensure_ascii=False)` (server.py:22-23 — Vietnamese station text survives stdout); approval tools take explicit `reviewer: str` and pass `driver="mcp"` (server.py:186-189); docstrings carry the D-x decision IDs. `host_probe` is the **first async tool** — signature per research Pattern 3 (`async def host_probe(run: str, root: str | None = None) -> str`, `Context` parameter, `pydantic.BaseModel` probe schema). Update the `INTEGRATE_TOOLS` set in `tests/test_kcs_mcp.py:251+` when adding tools.

---

## Shared Patterns

### 1. Five-key envelope + error mapping (every new op)
**Source:** ops.py:92-106, 123-125; **Apply to:** `op_pdf_reject`, `op_pending`, `op_host_probe`.
`envelope(...)` with exactly `status/data/artifacts/checkpoints/errors`; domain exceptions (`.errors` list) → `_error_envelope(e)`; OSError/ValueError → `envelope("error", errors=[str(e)])` (ops.py:961-964 is the reference try/except block).

### 2. Hash-lock before any run touch
**Source:** `verify_sources` run.py:186-219 (never re-baselines; writes the only allowed mutation — `status locked`); `require_run_artifact` pdfimg.py:58-71.
**Apply to:** every new op and every `op_pdf_*` gaining WR-02. Resume path (D-12) = re-verify then show pending; a changed source locks, it never re-baselines.

### 3. Official reviewer gate
**Source:** `_official_reviewer_error` ops.py:128-141 (refuses empty and the hardcoded `"human"` identity).
**Apply to:** any new op that writes a token (`op_pdf_reject` included — a rejection is still a decision row). Pattern of use: `if (errs := _official_reviewer_error(reviewer)) is not None: return envelope("error", errors=errs)` (ops.py:1007-1008).

### 4. Content-hash token + append-only ledger
**Source:** `summary_hash` profile.py:86-90; `token_valid` profile.py:118-124; `_pdf_token` pdfimg.py:1562-1577; `write_approvals` (result.py, used ops.py:1023-1028).
**Apply to:** `op_pdf_reject` rows and the WR-01 splat. Proposal ops never append `approvals.json` (ops.py:922-923 docstring: "A proposal op: never appends approvals.json (D-11)").

### 5. `ok` does not mean cleared
**Source:** ops.py:986-993 — proposal ops return `status="ok"` **with** a `checkpoints` entry (`{"gate": "pdf_calibration", "action": "approve", "section_id": sid, **triple}`).
**Apply to:** the tracer flow and `op_pending` semantics — the host reads `checkpoints` + current approval state; "ok" ≠ "cleared to continue" (CONTEXT Established Patterns; anti-pattern list in RESEARCH).

### 6. Decimal strings + UTF-8 everywhere
**Source:** `_dec` pdfimg.py:74-81 (never Decimal(float)); server.py:22-23 `ensure_ascii=False`; run.py:80 `encoding="utf-8"` + `PYTHONUTF8=1` for CLI (Pitfall 7).
**Apply to:** all new payloads/artifacts (`host_probe.json`, reject rows, pending list).

### 7. Test scaffolds to copy
- **Synthetic PDF fixture:** `_synthetic_pdf`/`_cal_kwargs`/`RECT` tests/test_pdf_calibration.py:21-70 — the CR-01 regression reuses these verbatim with only `v_anchors` changed.
- **In-memory MCP:** `create_connected_server_and_client_session` tests/test_kcs_mcp.py:218-231 (`@pytest.mark.anyio`, `session.call_tool("name", {...})`, `json.loads(result.content[0].text)`) — the host_probe tool test follows this; elicitation is expected to error in-memory, which is exactly the fail-closed branch.
- **Provenance assertions:** `test_official_token_provenance` tests/test_ops.py:352-375 (driver/reviewer/core_version/timestamp/canonical_payload/summary_hash round-trip) — extend with `human_evidence` defaults.
- **Golden run scaffold:** `_fixture_run` tests/test_ops.py:45-68 (combined CSV over both fixtures; `_tamper_tabular` :168-175 for the blocked branch).

## No Analog Found

| File/Change | Role | Data Flow | Reason | Fallback |
|-------------|------|-----------|--------|----------|
| `op_host_probe` / `host_probe` tool (async elicitation) | service/controller | event-driven | No async tool or elicitation call exists anywhere in the repo; the mechanism lives only in the installed SDK (`.venv/.../mcp/server/fastmcp/server.py:1206-1238`, `elicitation.py:12-36`) | Research Pattern 3 excerpt; outcome must be verified on the real host, fail closed (D-02) |
| `human_evidence` mechanism field | model | — | No prior mechanism/provenance-of-action field exists; the nearest structure is `official_provenance` itself, which this extends | Same structure, one nested dict, default `agent_param`/`human_confirmed=false` |
| `host_probe.json` artifact | artifact | file-I/O | New artifact name; layout copies `pdf/pages.json` write shape (pdfimg.py:197-203) | `require_run_artifact` + `json.dumps(..., ensure_ascii=False, indent=2)` |

## Metadata

**Analog search scope:** `src/kcs_core/` (pdfimg, ops, area, profile, audit, run, lift, golden_gate), `src/kcs_mcp/server.py`, `tests/` (test_ops, test_kcs_mcp, test_pdf_calibration, test_area, test_audit, test_golden)
**Files scanned:** 20 tracked source/test files + 4 venv SDK files (mcp elicitation/session — read-only reference, not edit targets)
**Tracked-source gate:** all named analogs verified via `git ls-files` (src/kcs_core, src/kcs_mcp, tests all tracked). `runs/` historical artifacts are gitignored (`.gitignore` line 2) and appear only as D-05 *leads*, never as analogs.
**Corrections to RESEARCH.md:** `tests/test_ops.py` already exists (402 lines, Wave-0 envelope/provenance tests) — the D-04 test extends it, it is not new.
**Pattern extraction date:** 2026-09-09