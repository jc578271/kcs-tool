# Phase 13: Independent Acceptance and AGY E2E - Pattern Map

**Mapped:** 2026-09-19
**Files analyzed:** 7 (3 new, 4 modified)
**Analogs found:** 7 / 7 (4 exact, 3 role-match) + 3 partial (report/parity/host-log sub-parts)

Everything below is read from the working tree this session. Every analog path is
git-TRACKED (verified with `git ls-files --`); no gitignored mirror is cited. `templates/`,
`runs/` and `out/` are gitignored (`.gitignore`) — they are **data**, referenced by absolute
path + sha256 only, and are never named as code analogs.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/eval.py` (NEW) | service (core domain module) | batch/transform + file-I/O | `src/kcs_core/golden_gate.py` | exact (gate + report artifact + append-only state) |
| `src/kcs_core/eval.py` → catalog lock/version half | service | file-I/O | `src/kcs_core/culvert_reconcile.py` (`prepare`/`close`/`verify` + `_stamp`) | exact |
| `src/kcs_core/eval.py` → XLSX writers (gold sheet + report workbook) | utility (writer) | file-I/O | `src/kcs_core/culvert_output.py` (`_sheet`/`_append`/`_refuse_target`/`_save`) | exact |
| `src/kcs_core/eval.py` → host-log extractor (D-07) | utility | file-I/O (sqlite read-only) | — | **no analog** (new; nearest is `_load` json helpers) |
| `src/kcs_core/eval.py` → Markdown report writer (D-09/D-10) | utility (writer) | file-I/O | — | **no analog** (`src/` writes no `.md`; nearest `golden_gate` report dict) |
| `src/kcs_core/ops.py` (+ `op_eval_*`) | service (ops layer) | request-response | same file: `op_culvert_reference_verify` / `op_culvert_output_release` | exact |
| `src/kcs_cli/main.py` (+ `kcs eval …` group) | CLI adapter | request-response | same file: `render_envelope` + `p_culvert` group | exact |
| `src/kcs_mcp/server.py` (+ `eval_*` tools, elicitation wiring) | MCP adapter | request-response | same file: `host_probe` + thin `@mcp.tool` wrappers | exact |
| `tests/test_eval.py` (NEW) | test | batch/assert | `tests/test_culvert_reconcile.py` (`_culvert_run` synthetic helper) | exact |
| `tests/test_kcs_mcp.py` (extend: eval parity + elicitation) | test | request-response parity | same file: `test_parity_culvert_reference` + `normalize_payload` | exact |
| `.planning/phases/13-…/evidence/**` (NEW) | artifact/doc | file-I/O | `.planning/phases/08-carryover-gates-and-agy-tracer/evidence/` | role-match |

**Reused read-only, NOT modified** (RESEARCH § Standard Stack, CONTEXT § "Reuse"):
`src/kcs_core/run.py`, `profile.py`, `culvert.py`, `culvert_reconcile.py`, `culvert_output.py`,
`audit.py`, `pdfimg.py`, `dossier.py`. Phase 13 must not add a second verification path for
EVAL-03 or a second locking model.

---

## Pattern Assignments

### `src/kcs_core/eval.py` — gate + report + ledger shape (service, batch/file-I/O)

**Analog:** `src/kcs_core/golden_gate.py`

**Module docstring + decision-ID convention** (lines 1-14):
```python
"""Golden gate (AUD-02, D-05..D-08, GP-1, GP-3): collect every mismatch between
the run's tabular data and BOTH committed golden fixtures, persist an
inspectable report, and refuse official DWG/XLSM writes on a fail.

Design rules:
- The collecting walker never stops at the first divergence
  ...
"""
CORE_VERSION = "0.1.0"
POLICY = "2 decimal places, ROUND_HALF_UP"
```
Copy this style for `eval.py`: module docstring names the requirement IDs it serves, then a
`Design rules:` block stating the non-negotiables (blank gold, `cannot_score`, one-to-one
matching, no pre-fill). Module-level `CORE_VERSION` is imported by `profile.official_provenance`
(lines 113) — do not mint a second version constant.

**Domain error with an `errors: list[str]`** (lines 33-38, identical shape in `run.py:33-36`):
```python
class GoldenGateError(Exception):
    """Domain error with an errors: list[str] (same shape as StartRunError)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```
`ops._error_envelope` (see ops section) reads `e.errors` off exactly this shape.

**Content fingerprint over the locked identity** (lines 192-203):
```python
def fingerprint(fixture_identities: list[dict]) -> str:
    """sha256 over the profile version, both fixture digests, the core version
    and the policy string — the identity a golden_state row is bound to."""
    payload = {
        "core_version": CORE_VERSION,
        "fixtures": {f["name"]: f["sha256"] for f in fixture_identities},
        "policy": POLICY,
        "profile_version": GoldenProfile.version,
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
```
The catalog hash (D-01: sources+hash, regions/fields, matching-rules version, extractor/config
version, reviewer) uses this exact canonical-JSON form. Canonical hashing also lives at
`src/kcs_core/profile.py:86-90` (`summary_hash`), which is what `token_valid` re-reads — reuse
`profile.summary_hash` rather than writing a third hasher.

**Append-only state ledger, transition-driven** (lines 206-230):
```python
def _append_state(run_dir: Path, fp: str, result: str, at: datetime, report_path: Path) -> Path:
    """Append one golden_state.json row on a result transition. Rows are never
    erased (D-08); ... the ledger records state changes rather than polls."""
    from kcs_core.dossier import _write_json_atomic  # lazy: avoids the gate<->dossier cycle

    path = run_dir / "golden_state.json"
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
    else:
        state = {"rows": []}
    rows = state.setdefault("rows", [])
    if rows and rows[-1].get("result") == result and rows[-1].get("fingerprint") == fp:
        return path
    rows.append({"fingerprint": fp, "result": result, "at": at.isoformat(), "report": str(report_path)})
    return _write_json_atomic(path, state)
```
This is the D-13/D-14/D-16 "history is append-only, a re-check is a new row" shape — an eval
run's score history and the D-16 gold-dispute ticket must not overwrite earlier rows.

**Report artifact = derived data only** (lines 281-300): the report dict is assembled from
`generated_at`, the pinned identities, the fingerprint, the boolean and the row list, then written
through `_write_json_atomic`; the returned dict carries `report_path`. Never hand-author the
report. `verify_reference`-style "not a golden yet" is `paused`, not `ok` (see EVAL-03 below).

**Atomic write helper to reuse** (`src/kcs_core/dossier.py:93-113`) — always via the lazy import
inside the function (the gate↔dossier cycle is real):
```python
def _write_json_atomic(path: Path, payload) -> Path:
    """Write payload as UTF-8 JSON to path atomically (temp file + os.replace). ..."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.{os.getpid()}.tmp"
    try:
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    ...
```

**Analog for the catalog lifecycle half:** `src/kcs_core/culvert_reconcile.py`

**Version derived from content, blockers named** (lines 1270-1292):
```python
def _stamp(status: str, body: dict, blockers: list) -> dict:
    """The payload with its status and version. The version is derived from the
    CONTENT, so the same set is the same version ..."""
    return {
        **body,
        "status": status,
        "version": f"{status}-{summary_hash(body)[:12]}",
        "blockers": list(blockers),
    }
```
A catalog with no locked samples must land as `status` naming the honest label
(`accuracy_not_demonstrated`) with its blockers listed — never a silent pass.

**A refused close rewrites PREPARING, then raises** (lines 1295-1317):
```python
    body, blockers = _reference_facts(run_dir)
    if blockers:
        _write_json_atomic(reference_path(run_dir), _stamp("preparing", body, blockers))
        raise ReconcileError([...])
    payload = _stamp("closed", body, [])
    _write_json_atomic(reference_path(run_dir), payload)
```

**Not-closed is reported, not raised** (lines 1368-1375) — this is the exact shape the catalog
lock needs when the engineer has not yet designated hold-out material:
```python
    if not isinstance(stored, dict) or stored.get("status") != "closed":
        return {
            "status": "preparing",
            "version": (stored or {}).get("version"),
            "mandatory_scope": scope,
            "rows": rows,
            "blockers": _reference_blockers(scope, rows, _approved_rules(run_dir)[1]),
        }
```

**Scoring input snapshot — `extractor_original` only** (`src/kcs_core/culvert.py:236-247`):
```python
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
Same snapshot exists on the OCR path (`culvert.py:415`) and on grids (`culvert.py:1178`).
Loaders: `culvert.load_proposal` (`culvert.py:116`), `culvert.load_grid` (`culvert.py:766`).
Vocabulary to score against: `culvert.SCOPE_COMPONENTS` (`culvert.py:27`), locator space
`culvert.LOCATOR_SPACE = "unrotated_mediabox"` (`culvert.py:23`). Manual rate is the derived
fact `rec["raw"] != rec["extractor_original"]["raw"]` — no new bookkeeping.

**XLSX half of `eval.py`** — analog `src/kcs_core/culvert_output.py`

**Sheet builder** (lines 248-263) and **row append** (lines 283-288):
```python
def _sheet(wb: Workbook, title: str, headers: list[str], draft: bool, first: bool):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    if draft:
        ws.append(list(_BANNER))
        ws.oddHeader.center.text = "DRAFT"
    ws.append(list(headers))
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = 8  # A3 (D-12)
    ...
    ws.print_area = f"A1:{last_col}{max(ws.max_row, 1)}"
    return ws

def _append(ws, table: list[list]) -> None:
    for line in table:
        ws.append(line)
    last_col = get_column_letter(max(ws.max_column, 1))
    ws.print_area = f"A1:{last_col}{max(ws.max_row, 1)}"
    _fit_columns(ws)
```
Divergence to honour (D-02/D-03): the **gold answer sheet appends headers plus EMPTY answer
columns** — no extractor value ever enters it. The report workbook (D-09/D-11/D-12) follows
`_append` fully.

**New-file-only refusal ladder** (lines 533-548) — run this before any writer:
```python
def _refuse_target(run_dir: Path, out_path, draft: bool, kind: str) -> Path:
    ...
    out_path = pdfimg.require_run_artifact(run_dir, Path(out_path))
    if out_path.suffix.lower() == ".xlsm":
        raise OutputError([f"{kind} workbook must be .xlsx, not {out_path.suffix} (T-12-01)"])
    if out_path.exists():
        raise OutputError([f"{kind} workbook already exists: {out_path} (D-09)"])
```
D-16 requires a *new* gold version rather than an overwrite, so the "already exists" arm is the
mechanism for "chỉ sửa đáp án nếu có căn cứ ... phiên bản mới".

**Save** (lines 565-569):
```python
def _save(wb: Workbook, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    wb.close()
    return out_path
```

**Workbook composition** (lines 599-605) shows the "one builder, several named sheets" shape; the
acceptance report's error table is grouped by file/page/region (D-11) with gold ↔ raw ↔ locator
columns (D-12) — same one-sheet-per-concern discipline.

---

### `src/kcs_core/ops.py` — new `op_eval_*` wrappers (service, request-response)

**Analog:** same file — `op_culvert_reference_verify` (3561-3580), `op_culvert_reference_close`
(3525-3558), `op_culvert_output_release` (3694-3809).

**Envelope + exit codes** (lines 105-128) — every new op returns this, exactly five keys:
```python
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2

def envelope(status: str, data=None, artifacts=None, checkpoints=None, errors=None) -> dict:
    """The D-10 envelope: exactly five keys, list fields never None."""
    return {"status": status, "data": data, "artifacts": list(artifacts or []),
            "checkpoints": list(checkpoints or []), "errors": list(errors or [])}

def exit_code(status: str) -> int:
    return _EXIT_CODES.get(status, 2)
```
`cannot_score` and `accuracy_not_demonstrated` are **`paused`** carriers (exit 2), never `ok`
with a zero score.

**Standard op body** (3561-3580) — resolve, verify_sources, domain call, two catch tiers:
```python
def op_culvert_reference_verify(run: str) -> dict:
    run_dir = resolve_run(run)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        report = culvert_reconcile.verify_reference(run_dir)
    except ReconcileError as e:
        return _error_envelope(e)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok" if report["status"] == "closed" else "paused", data=report)
```
Helpers used above: `resolve_run` (131-137), `_error_envelope` (140-142:
`errors = list(getattr(e, "errors", None) or [str(e)])`).

**Reviewer gate + token write** (3525-3558) and **`_official_reviewer_error`** (145-158) — any
eval op that writes a lock/approval row runs the gate FIRST, then `verify_sources`, then writes
through `result.write_approvals` (`src/kcs_core/result.py:211-222`, append-only ledger).

**Blockers ⇒ paused with per-reason checkpoints, no ledger row** (3694-3775): the D-13/D-16
"a failed case stays failed, history untouched, no label flip" behaviour is this shape —
`envelope("paused", data={... "blockers": blockers ...}, checkpoints=[{"gate": ..., "action": ...,
"summary": reason} for reason in blockers])`.

**Human-evidence wiring (the one genuinely missing link, RESEARCH Pitfall 5)** — the existing
call site passes no `human_evidence` (3787-3797):
```python
                **official_provenance(
                    gate="culvert_release",
                    action="culvert_output_release",
                    summary_text=(...),
                    canonical_payload=payload,
                    reviewer=reviewer,
                    driver=driver,
                ),
```
`profile.official_provenance` already fails closed on an unbacked claim
(`src/kcs_core/profile.py:120-133`): `human_confirmed is True` requires `mechanism == "elicitation"`,
`elicitation.action == "accept"`, and a non-empty `message_hash` **and** `at`. Phase 13 adds the
`human_evidence=` argument and forwards the MCP-observed round-trip; it must NOT relax the guard
and must NOT pass a synthesized block when the host returned `decline`/`cancel`.

**Observation-recording op to copy for the host-log/evidence ops:** `op_host_probe`
(2818-2848) — validates the observed value against a closed set, calls
`pdfimg.require_run_artifact`, writes verbatim, and its docstring states that `ok` means
"recorded", not "a human confirmed". The same honesty applies to a recorded score: `ok` = the
report exists.

---

### `src/kcs_cli/main.py` — `kcs eval …` group (CLI adapter, request-response)

**Analog:** same file.

**One shared renderer** (lines 141-165):
```python
def render_envelope(env: dict) -> int:
    """Shared ops-envelope render (D-06/D-10): artifact paths on stdout, errors
    on stderr. ...
    Blocked prints the first mismatch, the mismatch count and the report path;
    paused prints 'paused' plus one unresolved line per checkpoint. Returns the exit code."""
    data = env.get("data") or {}
    for artifact in env["artifacts"]:
        print(artifact)
    ...
    elif env["status"] == "paused":
        print("paused")
        for cp in env["checkpoints"]:
            print(f"unresolved: {cp}")
    return _envelope_exit_code(env["status"])
```

**Trivial handler** (128-129) and **full-JSON handler** (132-138, the `pending` precedent for a
payload-first command):
```python
def _cmd_check(args: argparse.Namespace) -> int:
    return render_envelope(op_check(args.run))

def _cmd_pending(args: argparse.Namespace) -> int:
    env = op_pending(args.run)
    print(json.dumps(env, ensure_ascii=False, indent=2))
    return _envelope_exit_code(env["status"])
```
A `--parity-table` (D-08) prints a table, so it follows the `_cmd_pending` full-payload arm.

**Grouped subparser with mutually exclusive actions** (878-893): `p_culvert` is the exact shape
for `kcs eval`:
```python
    p_culvert = sub.add_parser("culvert", help="...")
    p_culvert.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    culvert_action = p_culvert.add_mutually_exclusive_group(required=True)
    culvert_action.add_argument("--inventory", action="store_true", help="...")
```
Each action gets `--help` text naming its requirement ID, then `p_eval.set_defaults(func=_cmd_eval)`
(the file's uniform dispatch, e.g. line 553). New `op_eval_*` names are added to the
`from kcs_core.ops import (...)` block (lines 9-89), alphabetically.
Note: `--host-log`/`--parity` must be CLI-reachable too — RUN-02 requires the same ops on both
drivers (the sole CLI-less precedent, `op_host_probe`, exists only because a CLI has no host to
probe; an eval op has no such excuse).

---

### `src/kcs_mcp/server.py` — `eval_*` tools + elicitation wiring (MCP adapter, request-response)

**Analog:** same file.

**Schema model + JSON dump helper** (23-31):
```python
class Probe(BaseModel):
    """Elicitation schema for host_probe (D-02): one primitive ack field, the
    minimal form an agent client could auto-answer and a human would see."""
    ack: bool

def _dumps(envelope: dict) -> str:
    return json.dumps(envelope, ensure_ascii=False)
```
`ensure_ascii=False` is what keeps Decimal-as-string payloads readable/stable (GP-5).

**Thin wrapper tool** (995-1008) — no logic in the tool, one op call, driver="mcp":
```python
    return _dumps(ops.op_culvert_output_release(run, export_id, reviewer, driver="mcp"))
```

**Elicitation round-trip to copy for the business checkpoint** (1011-1038):
```python
@mcp.tool()
async def host_probe(run: str, ctx: Context, root: str | None = None) -> str:
    """Probe the connected client for MCP elicitation support and record the
    observation verbatim ... ok means the observation was RECORDED — never that a
    human confirmed anything ..."""
    declared = None
    if ctx.session is not None and ctx.session.client_params is not None:
        declared = ctx.session.client_params.capabilities.elicitation is not None
    try:
        result = await ctx.elicit(
            "Xác nhận con người: bạn có thấy biểu mẫu này không? / Human confirm: "
            "do you see this form?",
            Probe,
        )
        probe = {"elicitation": result.action, "client": {"declared_by_client": declared}}
        data = getattr(result, "data", None)
        if data is not None:
            probe["ack"] = bool(getattr(data, "ack", None))
    except Exception as e:  # e.g. "Method not found" from a client without elicitation
        probe = {"elicitation": "error", "detail": str(e)[:500],
                 "client": {"declared_by_client": declared}}
    return _dumps(ops.op_host_probe(run, probe, root=root))
```
Verified SDK shapes (installed package, `.venv/Lib/site-packages/mcp/server/elicitation.py:17-36`):
`AcceptedElicitation{action:"accept", data}` / `DeclinedElicitation{action:"decline"}` /
`CancelledElicitation{action:"cancel"}`. The new approve-side wiring maps `accept` →
`{"mechanism": "elicitation", "human_confirmed": True, "elicitation": {"action": "accept",
"message_hash": <hash of the rendered message/summary>, "at": <iso>}}`; `decline`/`cancel`/
exception → the honest `{"mechanism": "agent_param", "human_confirmed": False}` default. A probe
`cancel` is not a business `accept` (RESEARCH Pitfall 5).

**Server bootstrap** (1041-1048) — unchanged; stderr-only logging (stdout is the JSON-RPC
session).

---

### `tests/test_eval.py` (NEW) — Wave 0 contract tests (test, batch/assert)

**Analog:** `tests/test_culvert_reconcile.py` + `tests/test_culvert_evidence.py` +
`tests/test_run.py`

**Imports inside test bodies while the module is unwritten** (`tests/test_culvert_evidence.py:1-11`):
> "Every import of kcs_core.culvert and of the later op_culvert_* ops lives inside a test body so
> collection succeeds while those modules/ops are still unwritten (Nyquist Wave 0 ...). Fixtures
> are in-test pymupdf PDFs and openpyxl workbooks; live templates/ files are never expected
> answers (D-16)."

**Synthetic run helper, no production import at build time** (`tests/test_culvert_reconcile.py:96-137`):
```python
def _culvert_run(tmp_path, cells=None, lines=None, source_name="cul.pdf") -> Path:
    """A synthetic culvert run with a persisted BVTC cell artifact and a
    persisted takeoff results.json (REC-01 inputs).
    The helper never imports kcs_core.culvert_reconcile: Wave 0 collection stays
    green while the module is unwritten. ... `source_name` only renames the
    recorded source file — never a fixture knob for the numbers (REC-03)."""
    from kcs_core.run import start_run
    ...
    src.write_bytes(b"%PDF-1.4 synthetic culvert reconcile source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    ...
    return run_dir
```
`test_eval.py` needs the same helper for a synthetic catalog + gold sheet + `extractor_original`
proposal records. Do **not** import `templates/` or `runs/` fixtures.

**Lock/tamper test style** (`tests/test_run.py:11-63`): tiny in-test source writers
(`_write_tiny`, `_sha256`), then assert `run.json` fields and byte-identity after the call
(`test_sources_byte_identical_after_start`). `catalog_source_moved` mirrors
`verify_sources`' `source_hash_mismatch` (`src/kcs_core/run.py:186-219`) — same lock semantics,
same "never re-baseline" rule.

**In-test vector/OCR fixture** (`tests/test_culvert_evidence.py:30-44`):
```python
def _plain_pdf(path: Path, text: str | None = "KM122+000") -> Path:
    """One vector page (one line) plus one ASCII word, rotation 0."""
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    ...
```
This is how `group_split` (vector vs raster group) and `extractor_original_only` are pinned
without any real sample.

**anyio backend fixture** (`tests/conftest.py:67-70`) is required for any `async` body.

---

### `tests/test_kcs_mcp.py` (extend) — eval parity + elicitation (test, parity)

**Analog:** same file.

**Exclusion contract + normalizer** (lines 25, 192-204):
```python
TRANSPORT_KEYS = {"driver", "timestamp", "created_at", "generated_at", "at"}

def normalize_payload(obj, base=None):
    """D-12 exclusions: drop driver/timestamp keys and rewrite absolute paths
    under the run dir to run-relative so the three drivers compare equal."""
```
Driver/timestamp/path may differ legitimately; **value, error, checkpoint, permission or source
differences may not** (D-08).

**Three-driver parity body** (711-844): op call → `cli_main.main([...])` → in-process MCP session,
then assert the normalized envelopes agree and that the ledger row carries its own decision key.
```python
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session
    ...
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("culvert_reference_verify", {"run": str(run_dir)})
    verify_env = json.loads(result.content[0].text)
```
`INTEGRATE_TOOLS` (251+) is the tool-set assertion list — new `eval_*` tools must be added there
or the existing tool-surface test will not know them.

**Elicitation tests (new, W0-12)**: exercise accept/decline/cancel/exception against
`profile.official_provenance` — accept yields a valid `human_evidence` block; the other three leave
`{"mechanism": "agent_param", "human_confirmed": False}` unchanged and never raise.

---

### `.planning/phases/13-independent-acceptance-and-agy-e2e/evidence/**` (NEW artifacts)

**Analog:** `.planning/phases/08-carryover-gates-and-agy-tracer/evidence/` (git-tracked
`*.md` files: `AGY-session-checklist.md`, `AGY-01-tracer-record.md`, `MAP-07-decision.md`,
`screenshots/`).

Evidence layout to mirror: one Markdown file per recorded observation, named
`<REQ-ID>-<topic>.md`, each linking run/artifact/hash, plus a `screenshots/` subdirectory that a
human fills. `runs/`, `templates/` and `out/` are gitignored — every link into them must be
paired with a sha256 and, where the artifact is small and non-source, a copy under `evidence/`
(RESEARCH Pitfall 1). The host-log extract from
`~/.gemini/antigravity-cli/conversations/*.db` is a printable-string extraction from a protobuf
blob: say so in the file, hash the extract, and keep the raw DB copy beside it. If screenshots or
a real score cannot be produced, record the gap explicitly — never reconstruct.

---

## Shared Patterns

### Envelope contract
**Source:** `src/kcs_core/ops.py:105-128`
**Apply to:** every new `op_eval_*`, and therefore both adapters.
```python
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2
```
`cannot_score` / `accuracy_not_demonstrated` are `paused`. MCP tools return
`json.dumps(envelope, ensure_ascii=False)`; the CLI returns `exit_code(status)`.

### Source lock before any run write
**Source:** `src/kcs_core/run.py:186-219` + `src/kcs_core/pdfimg.py:58-71`
**Apply to:** every eval op that touches a run artifact.
```python
    status = verify_sources(run_dir)
    if status != "active":
        raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
```
plus `require_run_artifact(run_dir, path)` which additionally refuses a path resolving outside the
run directory (V5 path traversal). Sources themselves are never written or copied.

### Canonical JSON hashing / Decimal as strings
**Source:** `src/kcs_core/profile.py:86-90` (`sort_keys=True, ensure_ascii=False`), `profile.py:147-158`
(`token_valid` fails closed when the hash field is missing).
**Apply to:** catalog lock, score artifact, report artifact, every approval token.
All ratios/thresholds are `Decimal`; never `float`, never builtin `round()`. Thresholds are
verbatim: exactness ≥98% vector / ≥95% scan-clear and coverage ≥80% / ≥70%, simultaneous.

### Honest human evidence
**Source:** `src/kcs_core/profile.py:120-133`
**Apply to:** every approval row written by an eval op, and the MCP approve-side wiring.
Default stays `{"mechanism": "agent_param", "human_confirmed": False}` unless a host round-trip
actually returned `accept` with a message hash and time.

### Append-only history
**Source:** `src/kcs_core/result.py:211-222` (`write_approvals` appends) and
`src/kcs_core/golden_gate.py:206-230` (`_append_state` on transition).
**Apply to:** score history, failed-attempt records (D-14), gold-dispute tickets (D-16), re-check
passes. Nothing is deleted or relabeled.

### New-file-only, never `.xlsm`
**Source:** `src/kcs_core/culvert_output.py:533-548`
**Apply to:** the gold answer workbook and the report workbook — new `.xlsx` under a run-local
`eval/` (or new-versioned) path; KCS `.xlsm` stays on the `shutil.copy2` + Excel COM route and is
untouched by Phase 13.

### UTF-8 everywhere
**Source:** every writer in `src/kcs_core/` (`encoding="utf-8"` on `read_text`/`write_text`).
**Apply to:** report Markdown, XLSX (openpyxl), JSON, and stdout (`PYTHONUTF8=1`). Vietnamese
headers (`Lýtrinh`, `ĐO CHAT`, `Km30+087`) truncate a report on a cp1252 console
(RESEARCH Pitfall 6).

### Read-only reuse for EVAL-03 (no new path)
**Source:** `src/kcs_core/culvert_reconcile.py:1354-1412` (`verify_reference`),
`src/kcs_core/culvert_output.py:1077` (`reference_blockers`), `:1260` (`official_blockers`),
`:1345` (`promote_set`), `:936` (`export_manifest`), `:949` (`staged_entries`),
`src/kcs_core/audit.py:781` (`classify_decisions`), `:841` (`audit_payload`).
**Apply to:** the report's EVAL-03 row. Define "critical unresolved" as the conjunction the release
gate already uses (`official_blockers == []` **and** a current `culvert_release` token over the
staged hashes) so the report cannot disagree with the gate. Do not re-derive the conditions.

---

## No Analog Found

| Sub-capability | Role | Data Flow | Reason / nearest thing |
|----------------|------|-----------|------------------------|
| AGY host-log extractor (`~/.gemini/antigravity-cli/conversations/*.db`) | utility | file-I/O (sqlite read-only) | No code in `src/` reads a sqlite DB or a protobuf blob. New, small: `sqlite3.connect(f"file:{db}?mode=ro", uri=True)` + a regex over `steps.step_payload` rows with `step_type = 132`. Must be labelled a printable-string extraction, not a schema-stable parse |
| Markdown acceptance report writer (D-09) | utility | file-I/O | `src/` writes **no** `.md` anywhere (verified). Nearest: `golden_gate.verify_golden`'s report dict → `_write_json_atomic`, plus a plain `path.write_text(..., encoding="utf-8")`. Keep it a string builder in `eval.py`, no template engine |
| Step-by-step CLI parity table (D-08) | service | transform | Partial: `tests/test_kcs_mcp.py::normalize_payload` + the three-driver parity bodies compare one envelope at a time; no step-indexed table exists. Build it from the same `TRANSPORT_KEYS` exclusion contract so the table and the tests cannot disagree |
| `cannot_score` / `accuracy_not_demonstrated` label vocabulary | service | transform | No code hits for either string (RESEARCH Summary). The definitions live in `.planning/REQUIREMENTS.md` § H, I, Acceptance contract and `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/MATCHING-RULES.md` — implement them verbatim, do not redefine |

## Metadata

**Analog search scope:** `src/kcs_core/`, `src/kcs_cli/`, `src/kcs_mcp/`, `tests/`,
`.planning/phases/08-…/evidence/`, `.planning/phases/09-…/eval/`, `.gitignore`, `pyproject.toml`.
**Files read this session:** `golden_gate.py`, `run.py`, `profile.py`, `ops.py` (head + reference/release ops + `op_host_probe`), `culvert.py` (proposal snapshot), `culvert_reconcile.py` (reference lifecycle), `culvert_output.py` (writers + refusal ladder), `dossier.py` (`_write_json_atomic`), `pdfimg.py` (`require_run_artifact`), `result.py` (`write_approvals`), `kcs_cli/main.py`, `kcs_mcp/server.py`, `tests/conftest.py`, `tests/test_run.py`, `tests/test_kcs_mcp.py`, `tests/test_culvert_reconcile.py`, `tests/test_culvert_evidence.py`, `pyproject.toml`, `13-CONTEXT.md`, `13-RESEARCH.md`, `13-VALIDATION.md`.
**Tracked-source gate:** every cited path verified with `git ls-files --` (all present). No
`.gsd/capabilities/**` mirror paths cited.
**Pattern extraction date:** 2026-09-19
