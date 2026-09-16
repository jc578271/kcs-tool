# Phase 11: Culvert Takeoff - Pattern Map

**Mapped:** 2026-09-16
**Files analyzed:** 9 source/test files (+ 6 runtime artifacts)
**Analogs found:** 9 / 9 (every file has an in-repo analog; two *patterns* have no analog — see `## No Analog Found`)

Phase 11 is additive: no new dependency, no new kernel. Every file either extends an
existing module in place or mirrors an existing module's shape. All analog paths below are
git-tracked source (`git ls-files` verified); no `.gsd/capabilities/` mirror paths appear.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/kcs_core/takeoff.py` (NEW) | service (domain compute) | transform (artifacts in → Decimal compute → artifacts out) | `src/kcs_core/reconcile.py` + `src/kcs_core/calc.py` | role-match |
| `src/kcs_core/ops.py` (MOD, Phase-11 block) | controller/op layer | request-response | same file: `op_culvert_convention_approve`, `op_culvert_operand_approve`, `op_pending` | exact (in-file) |
| `src/kcs_core/culvert.py` (MOD, +1 function) | service (artifact edit) | CRUD on stored artifact | same file: `apply_batch_edits` | exact (in-file) |
| `src/kcs_core/audit.py` (MOD, +2 branches) | config/registry | batch/transform | same file: `_decision_key`, `_current_hashes` | exact (in-file) |
| `src/kcs_cli/main.py` (MOD) | controller (CLI adapter) | request-response | same file: `_cmd_culvert` + `p_culvert` parser group | exact (in-file) |
| `src/kcs_mcp/server.py` (MOD) | controller (MCP adapter) | request-response | same file: `culvert_convention_*`, `culvert_operand_approve` | exact (in-file) |
| `tests/test_culvert_takeoff.py` (NEW) | test (Wave 0) | unit/integration | `tests/test_culvert_evidence.py` | exact |
| `tests/test_kcs_mcp.py` (MOD) | test (contract + parity) | contract/parity | same file: `INTEGRATE_TOOLS`, `normalize_payload`, parity tests | exact (in-file) |
| `tests/conftest.py` (MOD, optional) | test support | — | same file: `anyio_backend` fixture, `write_json` | exact (in-file) |

## Pattern Assignments

### `src/kcs_core/takeoff.py` (service, transform)

**Primary analog:** `src/kcs_core/reconcile.py` — the only in-repo module that computes
Decimal quantities, carries a named status vocabulary (`ok | mismatch | overrun`), traces
`operands` per row and **refuses to turn missing into 0**.
**Secondary analog:** `src/kcs_core/calc.py` — the pure-compute shape (error class, frozen
result dataclass, full-precision totals + displayed totals).

**Module docstring pattern** (`reconcile.py:1-10`, `calc.py:1-4`) — state the IDs, the
Decimals-stay-full rule and the fail-closed behaviour, then stop:

```python
"""QTY-04 nền-only remaining reconstruction (D-01..D-04).

Reconcile the BVTC-minus-sum-of-prior-nền balance against the workbook Còn lại
while never mixing lề (shoulder) into any operand. The three reconstructed
values ... are computed at full Decimal precision, never clamped, and a
disagreement ... pauses at a named checkpoint instead of silently fixing the
reconstruction (D-01)."""
```

**Named error class** (`reconcile.py:22-25`, identical in `calc.py:14-17`,
`culvert.py:71-76`) — `.errors` drives `ops._error_envelope`:

```python
class TakeoffError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
```

**Row + result dataclass shape** (`calc.py:20-57`) — the closest template for a takeoff
line and its result. Note `formula` is a **named string field**, and totals come in a
full/displayed pair:

```python
@dataclass
class VolumeResult:
    range_start: str
    range_end: str
    mapping: object
    profile_version: str
    formula: str                                  # named formula, not a cell ref
    stations: list[Station]
    intervals: dict[str, list[IntervalResult]]
    totals_full: dict[str, Decimal]
    totals_displayed: dict[str, Decimal]
```

**Decimal coercion rule** (`reconcile.py:58-61`) — never `float()`:

```python
def _dec(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))
```

**Full-precision compute + rounded display, kept apart** (`calc.py:172-203`) — the shape
D-15's two totals must copy, **but not its policy**:

```python
        totals_full[alias] = sum((v.volume for v in vols), Decimal(0))

    profile = GoldenProfile()                      # earthwork policy — DO NOT copy
    totals_displayed = {a: profile.round_report(v) for a, v in totals_full.items()}
```

`calc.py` rounds *one* total for display; D-15 needs **two differently-computed totals**
(`sum-then-round` vs `round-then-sum`) plus `difference` and `effective`. Copy the *pairing*
shape and the "both stay on the result object" discipline; take the rounding rule itself
from the approved `rounding.json` row (see Shared Patterns → Rounding).

**Do not** import `GoldenProfile` into `takeoff.py` (CONTEXT: "`GoldenProfile` là chính
sách nền; không dùng làm chính sách cống"); `calc.py:9` is a counter-example, not a template.

**Guardrail for the file's own docstring:** state that line status is a closed vocabulary
(Pattern 5 of `11-RESEARCH.md`) and that `observed_out_of_scope` / `missing_operand` /
`missing_mass` lines are excluded from every total.

---

### `src/kcs_core/ops.py` (controller, request-response) — MODIFY

**Analog:** the file's own Phase-09 culvert block, already marked with a banner
(`ops.py:1367-1373`). Add the Phase-11 ops under a second banner, in the same order.

**Op docstring pattern** (`ops.py:2152-2165`) — name the gates consumed, the refusal
conditions and who consumes the artifact downstream:

```python
def op_culvert_operand_approve(
    run: str, evidence_id, reviewer=None, field_ids=None, driver: str = "cli"
) -> dict:
    """Approve named fields of one extract-confirmed evidence as operand-eligible
    (PDF-06, D-13, D-14, D-16): the official reviewer gate runs first, then a
    token_valid culvert_convention row must cover the region ... The
    culvert_operand token hashes {evidence, convention, field_ids} — distinct
    from culvert:extract and areas:confirm (T-09-07) — and Phase 11 consumes the
    persisted operand view under run/culvert/operands/."""
```

**Propose-op skeleton** (`ops.py:2070-2111`) — resolve → verify → core call → D-11 triple →
`ok` + artifacts + checkpoint. A propose op **never** writes a ledger row:

```python
    run_dir = resolve_run(run)
    if not region_id:
        return envelope("error", errors=["--evidence-id is required ... (D-13 region)"])
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        conv = culvert.propose_conventions(run_dir, str(region_id))
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(conv, f"culvert convention proposal for region {region_id}: ...")
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "conventions" / f"{region_id}.json")],
        checkpoints=[{"gate": "culvert_convention", "action": "approve",
                      "region_id": str(region_id), **triple}],
    )
```

**Approve-op skeleton** (`ops.py:2114-2149`) — reviewer gate **first**, before anything is
written; then core token; then `write_approvals`:

```python
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    ...
        token = culvert.approve_conventions(run_dir, str(region_id), reviewer, driver=driver)
    ...
    try:
        write_approvals(run_dir, token)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[..., str(run_dir / "approvals.json")])
```

**Precondition ladder** (`ops.py:2178-2249`) — the exact ordering a takeoff-compute op must
follow: run active → evidence loads → dependency gate is `token_valid` (naming the missing
gate in the error) → ids known → ids extract-confirmed → `conflict_state(...)["disagrees"]`
refuses. Copy the error wording style: it names the gate, the ids and the decision id.

**Pending surfacing** (`ops.py:1320-1342` + `1362-1364`) — extend `op_pending`, do **not**
build a second one. New undecided gates append `{"gate", "artifact", "action"}` items in
the `conventions_dir` block's shape; the return line stays:

```python
    return envelope(
        "paused" if items else "ok", data={"pending_count": len(items), "pending": items}
    )
```

**Reviewer gate** (`ops.py:133-146`) — reuse verbatim; never reimplement the string check.

**Envelope** (`ops.py:93-111`) — every new op returns exactly these five keys.
`exit_code` (`ops.py:114-116`) maps paused/blocked to 2.

---

### `src/kcs_core/culvert.py` (service, artifact edit) — MODIFY (+1 function)

**Analog:** `apply_batch_edits` (`culvert.py:2743-2832`) — validate **everything first**,
then rewrite, then return a before/after preview and the new hash; **no ledger row** (an
edit is not an approval).

```python
def apply_batch_edits(run_dir: Path, evidence_id: str, patches) -> dict:
    """D-15 batch edit on ONE evidence record: every patch {id, op, payload} is
    validated FIRST — unknown ids or unknown ops error naming the candidates and
    NOTHING is applied — then ... the artifact is rewritten (prior tokens go
    stale, MAP-06) and no ledger row is appended: an edit is not an approval.
    Returns {preview, new_hash, artifact} with one before/after entry per patch."""
```

**Load/path helpers to reuse rather than re-derive** — `_convention_json_path`
(`culvert.py:2478`), `load_convention` (`culvert.py:2493-2512`), and the traversal guard
shape in `_operand_view_path` (`culvert.py:2661-2674`):

```python
    if not pdfimg._valid_section_name(str(evidence_id)):
        raise CulvertError([f"invalid evidence id {evidence_id!r} for an operand view path (T-09-06)"])
    path = Path(run_dir) / "culvert" / "operands" / f"{evidence_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path
```

`pdfimg._valid_section_name` (`pdfimg.py:389-396`) refuses `/`, `\`, `.`, `..`;
`pdfimg.require_run_artifact` (`pdfimg.py:58-71`) verifies the run is active and the path
resolves under the run dir. **Every** new id that becomes a filename component goes through
both.

**The one thing to change:** `_convention_columns` (`culvert.py:2566-2598`) proposes only
`mm`/`m`/`unknown`:

```python
            if str(unit_raw or "").strip() in ("mm", "m"):
                unit = str(unit_raw).strip()
            else:
                unit = "unknown"  # only the engineer widens this (D-13)
```

The new `set_convention_units(run_dir, region_id, units)` rewrites the stored table and
returns a before/after preview (the `apply_batch_edits` return shape). The rewrite
stale-dates the `culvert_convention` token via `token_valid`, which is the correct MAP-06
behaviour. `approve_conventions` (`culvert.py:2631-2658`) must stay unchanged — it approves
without rewriting.

**Pitfall 5 from RESEARCH is live here:** `_UNIT_TOKENS` is bound twice —
`culvert.py:54` (a **set**, includes `m³`, `tấn`) then `culvert.py:785` (a **tuple**,
includes `cai`/`bộ`). The later binding wins. Do not silently merge them in this phase.

---

### `src/kcs_core/audit.py` (registry, transform) — MODIFY (+2 branches)

**Analog:** the file's own culvert branches.

**`_decision_key`** (`audit.py:344-386`) — add the Phase-11 branch **before** the
fall-through, keeping `return f"areas:confirm:{sid}" if sid else "areas:confirm"` last
(`audit.py:379`). Existing culvert branch to copy:

```python
        if gate == "culvert_convention":
            region = row.get("region_id") or sid
            return f"culvert:convention:{region}" if region else "culvert:convention"
```

Phase-11 keys: `culvert:rule:{kind}` (kind in kgm, conversion, rounding) and `culvert:takeoff:{scope_id}`. kg/m is not a fifth gate — it is `culvert:rule:kgm`.

**`_current_hashes`** (`audit.py:389-494`) — add the matching entries computed from the
persisted artifacts, exactly as the convention/operand blocks do:

```python
    conventions_dir = run_dir / "culvert" / "conventions"
    if conventions_dir.is_dir():
        for f in sorted(conventions_dir.glob("*.json")):
            data = _load(f)
            rid = (data or {}).get("region_id") or f.stem
            current[f"culvert:convention:{rid}"] = summary_hash(data)
```

Key and hash must stay symmetric: `classify_decisions` (`audit.py:497-545`) reports
`stale` with `"no current content hash available for this gate"` when a key has no hash —
that is the exact symptom of Pitfall 9.

---

### `src/kcs_cli/main.py` (controller, request-response) — MODIFY

**Analog:** `_cmd_culvert` (`main.py:343-426`) — a flat `if args.<flag>: return
render_envelope(op_...)` chain ending in a default branch. Add the `--takeoff-*` /
`--rule-*` branches in the same style:

```python
    if args.propose_convention:
        return render_envelope(op_culvert_convention_propose(args.run, args.evidence_id))
    if args.approve_convention:
        return render_envelope(
            op_culvert_convention_approve(args.run, args.evidence_id, args.reviewer)
        )
```

**Parser** (`main.py:797-994`) — extend the existing `culvert` subparser:
- new flags go into the **existing** `culvert_action` mutually exclusive group
  (`main.py:802`) so `--takeoff-propose` and `--propose` can never combine;
- closed vocabularies use `choices=` (`main.py:942-945` shows the pattern for
  `--component`);
- update the subparser `help=` text (`main.py:798-800`) to mention the takeoff actions.
- `--reviewer` (`main.py:990-992`) and any new list/JSON flags follow the existing
  comma-separated / JSON-string conventions (`--field-ids`, `--patches`, `--edits`).

---

### `src/kcs_mcp/server.py` (controller, request-response) — MODIFY

**Analog:** the culvert evidence tools (`server.py:726-757`). One `@mcp.tool()` per op, a
docstring that states the gate/refusal behaviour, `driver="mcp"` on every approval, and
`_dumps(...)` around the envelope.

```python
@mcp.tool()
def culvert_convention_approve(run: str, region_id: str, reviewer: str) -> str:
    """Approve one convention table (official; explicit reviewer required,
    driver=mcp, MAP-05): approving conventions approves NO value and writes no
    extract or operand row (PDF-06, D-13, T-09-01)."""
    return _dumps(
        ops.op_culvert_convention_approve(run, region_id, reviewer, driver="mcp")
    )
```

Rules (from the module docstring, `server.py:1-9`):
- typed parameters, **no generic dispatcher**;
- proposal tools return the D-11 triple already on the envelope;
- official approval tools take an explicit `reviewer: str` and pass `driver="mcp"`;
- approval and proposal are **separate tool names** — never one tool that does both.

Adding a tool without extending `INTEGRATE_TOOLS` fails `test_typed_tools_not_dispatcher`
(Pitfall 10).

---

### `tests/test_culvert_takeoff.py` (test, Wave 0) — NEW

**Analog:** `tests/test_culvert_evidence.py`.

**Header + import discipline** (`test_culvert_evidence.py:1-18`) — imports of the
not-yet-written module live **inside test bodies** so collection succeeds while RED:

```python
"""Phase 09 Wave 0: named culvert evidence tests (ING-07, PDF-02..06, ING-08,
MAP-05, MAP-06).

Every import of kcs_core.culvert and of the later op_culvert_* ops lives
inside a test body so collection succeeds while those modules/ops are still
unwritten (Nyquist Wave 0, same style as tests/test_pdf_calibration.py). ...
Fixtures are in-test pymupdf PDFs and openpyxl workbooks; live templates/
files are never expected answers (D-16).
"""

from kcs_core.run import sha256_file, start_run
```

**Fixture helpers** (`test_culvert_evidence.py:281-304`) — small module-level readers, no
fixture framework:

```python
def _approvals(run_dir) -> list[dict]:
    path = Path(run_dir) / "approvals.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))
```

**Full-workflow test shape** (`test_culvert_evidence.py:1031-1048`) — build a synthetic run
with `start_run`, drive it through the real ops, assert on the envelopes. The takeoff tests
copy this exactly:

```python
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    ...
    refused = ops.op_culvert_operand_approve(str(run_dir), eid, "Lan", [eid])
    assert refused["status"] == "error"
    assert ops.op_culvert_convention_propose(str(run_dir), eid)["status"] == "ok"
    assert ops.op_culvert_convention_approve(str(run_dir), eid, "Lan")["status"] == "ok"
    granted = ops.op_culvert_operand_approve(str(run_dir), eid, "Lan", [eid])
```

Conventions to carry over: reviewer name is a plain string constant (`RV = "Tran Thi Lan"`,
line 22); assertions check `status` and the *presence* of named states, not magic numbers;
no `templates/` file is ever an expected answer.

---

### `tests/test_kcs_mcp.py` (test, contract + parity) — MODIFY

**Pinned sets** (`test_kcs_mcp.py:251-337`) — every new MCP tool name is added to
`INTEGRATE_TOOLS` **and**, for propose/approve pairs, to `PROPOSAL_APPROVE_NAMES`, in the
same task as the tool. The assertions that enforce it:

```python
    names = set(await _tool_names())
    assert not names & {"operation", "dispatch", "run_operation"}
    assert names == INTEGRATE_TOOLS          # test_typed_tools_not_dispatcher, :355
```

**Parity test template** (`test_kcs_mcp.py:523-557`) — the exact shape for
`test_parity_culvert_takeoff`:

```python
    op_env = op_culvert_ocr_grid_propose(str(run_dir), region["region_id"])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("culvert_ocr_grid_propose",
                                         {"run": str(run_dir), "region_id": region["region_id"]})
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
    assert op_n == mcp_n
```

with `normalize_payload` (`:192-204`) dropping `TRANSPORT_KEYS = {"driver", "timestamp",
"created_at", "generated_at", "at"}` (`:25`) and rewriting absolute run-dir paths.
CLI parity uses `cli_main.main([...])` and the returned exit code (`:424`).

---

### `tests/conftest.py` (test support) — MODIFY (optional)

Add at most one helper that builds a synthetic culvert run (evidence JSON written directly
under `run/culvert/`), following the existing minimal style — `anyio_backend`
(`conftest.py:67-70`) and `write_json` (`conftest.py:83-84`). No fixture framework.

---

### Runtime artifacts (not source files)

| Artifact | Shape analog |
|----------|--------------|
| `run/culvert/takeoff/lines.json` | `run/culvert/conventions/{region_id}.json` — `{id, ..., status: "proposed", note}` (`culvert.py:2601-2628`) |
| `run/culvert/takeoff/results.json` | `calc.VolumeResult` fields (`calc.py:46-57`): named `formula` + full/displayed totals |
| `run/culvert/takeoff/exclusions.json` | `propose_scope`'s `suspect[]`-with-locators idea (`culvert.py:1623-1630`) |
| `run/culvert/rules/{kgm,conversion,rounding}.json` | same `{id, status, note}` proposal + `summary_hash` gate shape as conventions |

Each is written with `json.dumps(payload, ensure_ascii=False, indent=2)` and
`path.parent.mkdir(parents=True, exist_ok=True)` (`culvert.py:2623-2627`).

## Shared Patterns

### Envelope (all new ops)
**Source:** `src/kcs_core/ops.py:93-116`
**Apply to:** every `op_*` in the Phase-11 block
```python
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2
```

### Official reviewer gate
**Source:** `src/kcs_core/ops.py:133-146`
**Apply to:** every Phase-11 approve op, before any write
```python
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
```
Never set `human_evidence` in takeoff code; `official_provenance` (`profile.py:93-144`)
already defaults to `{"mechanism": "agent_param", "human_confirmed": False}` and raises
`ValueError` on an unobserved `human_confirmed=True`.

### Approval row + staleness engine
**Source:** `src/kcs_core/culvert.py:2712-2737` (row), `profile.py:86-90` (`summary_hash`),
`profile.py:147-153` (`token_valid`), `result.py:211-222` (`write_approvals`)
**Apply to:** `culvert_rule:{kind}` (including kind kgm), `culvert_takeoff:{scope_id}`
```python
    row = {
        "evidence_id": evidence_id,
        "field_ids": list(view.get("field_ids") or []),
        "summary_hash": summary_hash(view),
        "approved": True,
        "gate": "culvert_operand",
        "reviewer": reviewer,
    }
    row.update(official_provenance("culvert_operand", "culvert_operand_approve",
                                   summary_text, view, reviewer, driver=driver))
```
`summary_hash` is canonical (`sort_keys=True, ensure_ascii=False`) — never hash with an
inline `json.dumps`. A Phase-11 row uses `summary_hash(<persisted artifact dict>)` so any
later rule edit stale-dates every dependent approval for free (D-12).

### Guarded artifact path
**Source:** `src/kcs_core/pdfimg.py:389-396` (`_valid_section_name`) + `:58-71`
(`require_run_artifact`)
**Apply to:** `takeoff/lines.json`, `takeoff/results.json`, `takeoff/exclusions.json`,
`rules/{kind}.json`
```python
    if not pdfimg._valid_section_name(str(evidence_id)):
        raise CulvertError([f"invalid evidence id {evidence_id!r} ... (T-09-06)"])
    path = Path(run_dir) / "culvert" / "operands" / f"{evidence_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
```
Use both; do not invent a third guard.

### Operand eligibility (do not re-implement)
**Source:** `src/kcs_core/culvert.py:2677-2699` (`operand_view`), `:2400-2416`
(`extract_confirmed_fields`), `:2419-2476` (`conflict_state`), `:2342-2389`
(`load_evidence`)
**Apply to:** every formula parameter in `takeoff.py`
The four-link chain from RESEARCH Pattern 1: `load_evidence` → `extract_confirmed_fields`
→ `token_valid` on the `culvert_operand` row against a freshly recomputed `operand_view` →
engineer-confirmed **role**. A `field_id` alone never implies a role (D-01).

### Decimal serialization
**Source:** `src/kcs_core/result.py:14-16`
**Apply to:** every takeoff artifact and op `data`
```python
def _to_dict(obj):
    if isinstance(obj, Decimal):
        return str(obj)
```
JSON round-trips Decimals as **strings**; never `float()`, never `round()`.

### Rounding
**Source:** approved `rounding.json` row; **not** `GoldenProfile`
```python
    value.quantize(Decimal(1).scaleb(-int(rule["places"])),
                   rounding=getattr(decimal_module, rule["mode"]))
```
`rounding=` is mandatory on every `quantize`; catch `decimal.InvalidOperation` (exceeding
the default precision 28) and surface a named error rather than swallowing it
(RESEARCH Pattern/Pitfall 6).

## No Analog Found

Patterns with no in-repo precedent — the planner should take these from `11-RESEARCH.md`
directly.

| Pattern | Why no analog | Where the planner gets it |
|---------|---------------|---------------------------|
| Named-formula registry (`rect_lwh_n`, `tri_lwh_n`, `len_area`, `group_count`, `sum_parts`) as a closed dict of role-parameterised Decimal functions | No module in the repo evaluates a formula from approved roles; `calc.py` hard-codes one AEA formula string, `reconcile.py` one subtractions chain | `11-RESEARCH.md` § Architecture Patterns → Pattern 2 (with the observed source shapes) |
| Two *differently computed* totals (`total_by_rule` vs `total_of_displayed` + `difference` + `effective`) | `calc.py:56-57` pairs full/displayed but rounds one number; the D-15 divergence case does not exist anywhere | `11-RESEARCH.md` § Pattern 4 |
| Closed line-status vocabulary (`preview_unrounded`, `missing_mass`, `missing_operand`, `observed_out_of_scope`, `adjustment_note`) | Closest is `ReconcileRow.status = ok\|mismatch\|overrun` (`reconcile.py:52`) — different semantics, must not be reused | `11-RESEARCH.md` § Pattern 5 |

## Metadata

**Analog search scope:** `src/kcs_core/`, `src/kcs_cli/`, `src/kcs_mcp/`, `tests/`
**Files scanned:** 13 read directly (`culvert.py`, `ops.py`, `audit.py`, `profile.py`,
`result.py`, `calc.py`, `reconcile.py`, `pdfimg.py`, `main.py`, `server.py`,
`test_culvert_evidence.py`, `test_kcs_mcp.py`, `conftest.py`); 30 tracked files listed
**Tracked-source check:** all cited paths verified with `git ls-files`; no
`.gsd/capabilities/` mirror path emitted
**Pattern extraction date:** 2026-09-16
