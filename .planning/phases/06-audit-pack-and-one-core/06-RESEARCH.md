# Phase 6: Audit Pack and One Core - Research

**Researched:** 2026-09-05
**Domain:** Audit aggregation from persisted run artifacts, golden fail-closed gate, shared CLI/MCP operation layer over `kcs_core`, MCP Python SDK FastMCP 1.x stdio server
**Confidence:** HIGH (in-repo patterns verified by reading source; MCP SDK verified against the installed 1.27.2 package)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

### Self-contained audit
- **D-01:** The accepted audit artifact is one self-contained `audit.json`, not a manifest that requires the original run directory and not a copied evidence folder. It embeds the snapshots needed to reconstruct the result while source binaries remain represented by identity, path, size, and SHA-256 rather than copied into JSON. — **Reversibility:** costly — once audit files and tests consume this container, changing to a multi-file contract requires schema migration or compatibility readers.
- **D-02:** Include only the effective geometry chain that contributed to results: selected source entity IDs and ordered coordinates, confirmed role assignments, accepted repairs/closures/lobes, resulting component polygons, exclusions, and full-precision areas. Do not embed unused entities from the whole discovered CAD region.
- **D-03:** Permit a clearly non-final `audit-DRAFT.json` while checkpoints remain unresolved. Create an immutable accepted `audit.json` only after source, section/lift/dossier approvals and golden verification all pass; never silently overwrite an accepted audit.
- **D-04:** Store a step trace for every reported quantity. Each AEA interval/series records `L`, `A1`, `A2`, full-precision `V`, the formula, profile/rounding policy, and displayed value. Lift and workbook projections retain their applicable station/lift/component/sheet/cell identities so the first divergent step is visible without recomputing from totals alone.

### Golden fail-closed gate
- **D-05:** Run both committed golden cases—K95 `Km30+620–Km30+800` and K98 `Km30+087–Km30+220`—before every official DWG commit and every accepted XLSM/PDF promotion, regardless of the current run's K class. Also expose an explicit verification operation so the user can run the gate early. Draft/staging outputs do not become official merely because they can be generated before this gate.
- **D-06:** On mismatch, persist a complete `golden_report.json`. CLI output shows the first mismatch, total mismatch count, and report path; MCP returns the same status plus the structured mismatch collection. Do not require repeated runs to discover one mismatch at a time and do not flood normal CLI output with the full report.
- **D-07:** Each mismatch uses a typed domain locator. AEA mismatches identify series and `from`/`to` stations; lift mismatches identify station/section, lift index, side, and component where applicable; workbook mismatches identify sheet and cell. When a value spans multiple layers, retain every applicable locator rather than forcing all failures into an Excel-cell coordinate.
- **D-08:** A golden failure blocks the run recoverably and is persisted in the audit trail, but it must not reuse the permanent source-tamper lock. Official writes remain refused until a fresh verification against the current core/configuration and fixture identities passes; that later pass may reopen the same run and supersedes, but does not erase, the failed verification history.

### Shared CLI/MCP surface
- **D-09:** Expose one typed MCP tool per business operation, covering the existing start/check/ingest/volume/discover/confirm/repair/areas/remaining/lift/dossier capabilities plus verify and audit. Do not use one generic `operation + payload` dispatcher and do not collapse checkpoints into opaque multi-step workflow tools. Exact tool names may follow the corresponding CLI vocabulary. — **Reversibility:** costly — Antigravity tool definitions become a consumed external contract, so regrouping or renaming them later requires client migration.
- **D-10:** Every MCP operation returns a consistent structured envelope with `status`, `data`, `artifacts`, `checkpoints`, and `errors`. CLI commands call the same shared operation functions and render that result as concise stdout/stderr plus exit codes; MCP must not call or parse CLI text. — **Reversibility:** costly — Antigravity and parity tests will consume the envelope fields as a stable response contract.
- **D-11:** Proposal/preview and approval remain separate operations. A proposal tool returns the human-readable summary, canonical payload, and payload hash; only a later explicit `approve_*` operation may append an approval token. No MCP tool may generate and approve a checkpoint in the same call, and MCP must support the complete approval flow rather than forcing the user to switch to CLI.
- **D-12:** Same-core parity means canonical business payload equality, not totals-only equality and not transport byte equality. For identical inputs, core-direct, CLI, and MCP paths must yield the same Decimal strings, station/interval rows, geometry/lift components, content hashes, and persisted artifact contents after excluding only declared environment/transport metadata such as invocation driver, timestamps, and path presentation.

### Approval provenance
- **D-13:** Embed the full append-only approval/rejection history and also derive the currently effective decision for every gate. The audit must let a reader see both what happened and which token licenses the present result; it may not retain only the latest valid token or leave the user to interpret an unannotated raw ledger.
- **D-14:** An official approval requires an explicitly entered reviewer identity. Persist the timezone-aware timestamp, invocation driver (`cli` or `mcp`), tool/core version, gate, and action alongside that reviewer. Do not infer the reviewer from the Windows account and do not accept the existing generic default `human` as sufficient provenance for a new official decision.
- **D-15:** Classify every decision as `effective`, `superseded`, `rejected`, or `stale` and state the reason. For stale/superseded entries, retain the approved hash and the current/replacing hash or decision identity that caused invalidation; a bare `valid: false` is insufficient.
- **D-16:** Persist the compact summary shown to the user, the canonical payload they approved, and its hash at decision time. Do not keep only a hash that depends on reconstructing later state, and do not store the full Antigravity/chat transcript in the audit.

### Claude's Discretion
- Exact audit schema keys, deterministic ordering, schema-version number, canonicalization helper names, and draft filename collision strategy, provided `audit.json` remains self-contained, inspectable, stable, and never overwrites an accepted artifact.
- Exact persisted representation of the recoverable golden-block state and current core/config fingerprint, provided a stale passing verification cannot license a changed implementation or fixture.
- Exact MCP module/server entry point and individual tool names, provided there is a discoverable typed tool per business operation and the response envelope above stays consistent.
- Exact concise CLI wording and Antigravity display formatting for audit/golden/checkpoint summaries.
- How legacy approval records that lack new provenance fields are represented; missing facts must be labeled unknown/legacy rather than invented.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| AUD-01 | User can inspect an audit JSON that records source hashes, mapping version, chosen entity ids, polygons, areas, lengths, AEA formula, rounding stage, and approval decisions | `kcs_core/audit.py` builder aggregates only persisted artifacts (run.json, profile_snapshot.json, summaries/, areas.json, volume.json, remaining*.json, previews/, commit.json, dossier/, 4 approval ledgers, golden state); reuse `result.py::_to_dict` Decimal-as-string shapes — see Architecture Patterns P5 |
| AUD-02 | User can fail a run when golden K95 `Km30+620–Km30+800` or K98 `Km30+087–Km30+220` differs after documented rounding, with station/lift/cell coordinates | Collecting golden comparator over both fixtures (existing `compare_to_fixture` raises at first mismatch — Phase 6 needs a collect-all variant), `golden_report.json`, typed locators, recoverable block state (not the tamper lock), shared official-write guard — see Patterns P3/P4 and Pitfall GP-1 |
| RUN-01 | User can drive the same calculation core from Antigravity, CLI, and MCP so chat, tests, and CAD produce the same numbers | `kcs_core/ops.py` shared operation layer returning the D-10 envelope; CLI re-renders it; new `src/kcs_mcp/` FastMCP stdio server exposes one typed tool per op; parity tests drive core-direct + CLI + in-process MCP client — see Patterns P2/P6 and Code Examples |
</phase_requirements>

## Summary

Phase 6 is an in-repo aggregation, gating, and adapter phase — not a new-algorithm phase. Almost everything it needs already exists in `kcs_core` as verified patterns: `result.py` central Decimal-as-string serialization plus run-local JSON writers, `golden.py` `GoldenProfile`/`GoldenMismatch`/`compare_to_fixture`, `profile.py::summary_hash`/`token_valid` content-hash binding, `run.py::verify_sources` tamper lock, and the two write gates `lift.assert_lift_writable` and `dossier.assert_dossier_writable` that both already route through `area.assert_writable`. The only **new external dependency is `mcp[cli]>=1.17,<2`** (not currently installed in the kcs-tool venv — verified). Everything else is stdlib.

The architecture that satisfies D-09..D-12 with the least code is a **shared operation layer** (`kcs_core/ops.py`): every business operation becomes a pure function that validates args, calls the existing core functions, and returns the envelope `{"status", "data", "artifacts", "checkpoints", "errors"}`. The CLI refactors to parse args → call ops → render; the new `src/kcs_mcp/` server wraps the same ops in FastMCP typed tools and returns the envelope as a compact JSON string. No second kernel exists because ops *is* the core's orchestration layer, moved out of the CLI handlers.

Two pieces are genuinely new logic and must not drift: (1) a **collecting golden comparator** — the existing `compare_to_fixture` raises at the first divergent interval, while D-06 requires a complete report with a total mismatch count, and the current function would `KeyError` on the committed K98 fixture (it has `lengths`/`displayed_total` but **no** `displayed_intervals` key — verified against `tests/golden/k98_km30087_km30220.json`); (2) the **golden gate inside a shared official-write guard** — fresh verification of both fixtures runs inline at every `build_commit_instructions` / accepted-pair promotion, persisted as recoverable history, never reusing the run.json tamper `locked` state.

**Primary recommendation:** Build in this order: (1) `kcs_core/ops.py` envelope layer + CLI refactor, (2) golden collecting verifier + shared `assert_official_writable` gate, (3) `kcs_core/audit.py` audit pack, (4) `src/kcs_mcp/` FastMCP server, (5) three-driver parity tests. Add `mcp[cli]>=1.17,<2` in Wave 0; planner inserts a `checkpoint:human-verify` for the package (seam verdict SUS, see audit below).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Audit pack construction (AUD-01) | Core (`kcs_core/audit.py`) | — | Reads only persisted run JSON artifacts; must never reopen DWG/XLSM or recompute (CONTEXT code_context) |
| Golden verification + report (AUD-02) | Core (`kcs_core/golden.py` extension + gate module) | — | Reuses `GoldenProfile` quantization; no new arithmetic allowed (CONTEXT code_context) |
| Official-write gate (golden + checkpoints + sources) | Core (shared guard called by lift + dossier) | — | One guard so DWG commit and dossier promotion can never diverge (CONTEXT integration points) |
| Business operations / envelope | Core (`kcs_core/ops.py`) | — | Existing CLI handler orchestration moves here once; both adapters call it |
| CLI rendering (stdout/exit codes) | Adapter (`kcs_cli/main.py`) | — | Parses args, renders envelope, no business logic |
| MCP transport + typed tools | Adapter (`src/kcs_mcp/`, stdio) | — | FastMCP 1.x; validates args into ops calls; never parses CLI text (D-10) |
| Antigravity orchestration | External host | — | Calls KCS MCP tools and AutoCAD/Excel MCPs separately; no nested MCP (CLAUDE.md) |
| DWG / XLSM / PDF output | External host (AutoCAD MCP, Excel COM) | Core issues instruction/approval payloads | Core never writes a .dwg (Phase 4 locked); unchanged by Phase 6 |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| kcs_core (existing) | 0.1.0 | All arithmetic, serialization, hashing, ledgers, gates | Every quantity path already lives here; Phase 6 adds only orchestration/aggregation [VERIFIED: src/kcs_core/*] |
| `mcp[cli]` | `>=1.17,<2` (1.27.2 proven locally) | KCS MCP stdio server | SDK FastMCP 1.x mandated by CLAUDE.md; `<2` upper bound is mandatory — the README says `pip install mcp` now installs 2.x with a breaking `MCPServer` API [CITED: github.com/modelcontextprotocol/python-sdk] |
| stdlib `json`, `hashlib`, `pathlib`, `datetime`, `argparse` | 3.12 | Envelope dicts, canonical hashing, audit builder, CLI | Established in-repo pattern; no pydantic/dataclasses-for-JSON needed beyond existing dataclasses |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| anyio | transitive via `mcp` (not yet installed — verified absent) | Async in-process MCP client tests | `mcp.shared.memory.create_connected_server_and_client_session` is anyio-based; anyio ships a pytest plugin (`anyio_backend` fixture) [ASSUMED — plugin mechanics verified only from training knowledge] |
| pytest | 9.1.1 (installed) | All golden/audit/parity tests | Existing config in pyproject.toml [VERIFIED: pyproject.toml:26-33] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Plain-dict envelope + `result.py::_to_dict` | pydantic models for audit/envelope | CLAUDE.md lists pydantic as a supporting library, but **pydantic is not a dependency today** (verified: pyproject.toml deps are ezdxf/openpyxl/pywin32/shapely only) and `result.py` serialization is plain dicts. Adding pydantic would be a second serialization path. Keep plain dicts; log as decision point |
| One typed tool per op (D-09) | autocad-mcp-style consolidated `operation` dispatcher | autocad-mcp v3 consolidates 8 tools with operation dispatch [VERIFIED: D:/projects/autocad-mcp/src/autocad_mcp/server.py] — **explicitly forbidden here by D-09** |
| Fresh golden run at write time | Cached "verified" flag consulted later | D-08 requires "fresh verification against the current core/configuration and fixture identities" — a cached flag is exactly what D-08 forbids; run the gate inline |

**Installation (Wave 0):**
```bash
uv add "mcp[cli]>=1.17,<2"
```

**Version verification:** `uv add` resolves 1.x latest from PyPI; local ground truth for the pinned line is the running 1.27.2 in `D:/projects/autocad-mcp/.venv` and `D:/projects/excel-mcp-server/.venv` (verified via `importlib.metadata`). CLAUDE.md sources quote PyPI `mcp` 2.1.1 as the current 2.x line [CITED: CLAUDE.md Sources].

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| mcp | PyPI | latest release 2026-08-25 (2.x line) | unknown to seam | github.com/modelcontextprotocol/python-sdk [CITED] | [SUS] | Flagged — `gsd-tools query package-legitimacy check` returned SUS with reasons `["too-new", "unknown-downloads"]`. **The SUS signal attaches to the 2.x release recency; this phase pins `>=1.17,<2`, and 1.27.2 of this exact package is already in daily use in two local MCP venvs.** Keep, but planner must insert a `checkpoint:human-verify` before `uv add` (per SUS protocol) to confirm the resolved 1.x version |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** `mcp` — `mcp[cli]>=1.17,<2` [WARNING: flagged as suspicious — verify before using.] Planner inserts one `checkpoint:human-verify` task ahead of the install.

No other package is installed by this phase. anyio/pydantic/certifi etc. arrive as transitive dependencies of `mcp` and are not separately declared.

## Architecture Patterns

### System Architecture Diagram

```
                       ┌────────────────────────────────────────────┐
 Antigravity ──────────►  src/kcs_mcp (FastMCP stdio)                │
 (host orchestrator)   │  typed tools: start, check, ingest,        │
                       │  volume, discover, confirm, repair,        │
 CLI user ─────────────┼─►  areas, remaining, lift_preview,          │
 kcs ...               │  lift_approve_section/range, lift_commit,  │
                       │  dossier_*, verify_golden, audit_export    │
                       └───────────────┬────────────────────────────┘
                                       │ same functions
                                       ▼
                       ┌────────────────────────────────────────────┐
                       │ kcs_core/ops.py  (shared operation layer)  │
                       │  validate args → core fn → ENVELOPE        │
                       │  {status, data, artifacts, checkpoints,    │
                       │   errors}                                  │
                       └──┬─────────────────┬───────────────────────┘
              writes/read │                 │ gate calls
                          ▼                 ▼
   ┌──────────────────────────┐   ┌──────────────────────────────────┐
   │ run dir artifacts        │   │ assert_official_writable()       │
   │ run.json tabular.json    │   │  verify_sources (tamper lock)    │
   │ volume.json areas.json   │   │  assert_writable (checkpoints)   │
   │ remaining*.json previews/│   │  verify_golden: BOTH fixtures,   │
   │ commit.json summaries/   │   │   collect ALL mismatches →       │
   │ dossier/ 4 ledgers       │   │   golden_report.json             │
   │ profile_snapshot.json    │   │  → recoverable golden_state.json │
   └───────────┬──────────────┘   └──────────────────────────────────┘
               │ read-only aggregation (never reopen DWG/XLSM)
               ▼
   ┌──────────────────────────┐      immutable on accept:
   │ kcs_core/audit.py        │ ───► audit.json  (D-01 self-contained)
   │  D-02 chain, D-04 steps, │      audit-DRAFT.json while paused
   │  D-13..D-16 approvals    │
   └──────────────────────────┘
```

### Recommended Project Structure
```
src/
├── kcs_core/
│   ├── ops.py          # NEW: shared operations returning the D-10 envelope
│   ├── golden.py       # EXTEND: collect-all comparator + fixture loading (no new arithmetic)
│   ├── golden_gate.py  # NEW (or fold into golden.py): verify_golden, report, state, shared write guard
│   └── audit.py        # NEW: audit pack builder + effective-decision derivation
├── kcs_cli/
│   └── main.py         # REFACTOR: handlers delegate to ops, render envelope
└── kcs_mcp/            # NEW package (add to hatch wheel packages)
    ├── __init__.py
    ├── __main__.py     # python -m kcs_mcp → mcp.run(transport="stdio")
    └── server.py       # FastMCP("kcs"); one @mcp.tool per business op (D-09)
tests/
├── test_golden_gate.py # AUD-02: collecting comparator, report, locators, recoverable block
├── test_audit.py       # AUD-01: audit content + approval classification
├── test_ops.py         # envelope behavior (may fold into test_cli.py)
└── test_kcs_mcp.py     # RUN-01: in-process MCP client, envelope, parity
```
Also update `pyproject.toml` `[tool.hatch.build.targets.wheel] packages` to include `src/kcs_mcp` and add the dependency. Antigravity registration (user step, not code): add `kcs-mcp` server to `C:\Users\ngleh\.gemini\config\mcp_config.json` with `command: <kcs-tool>/.venv/Scripts/python.exe`, `args: ["-m", "kcs_mcp"]` — same shape as the four existing servers [VERIFIED: mcp_config.json].

### Pattern 1: Shared operation layer returning the D-10 envelope
**What:** Every CLI handler's body (argument coercion done, orchestration kept) moves into `ops.py` as `def op_xxx(...) -> dict` returning exactly `{"status": ..., "data": ..., "artifacts": [...], "checkpoints": [...], "errors": [...]}`. Status vocabulary: `ok`, `error`, `paused` (unresolved checkpoints), `blocked` (golden fail). CLI maps envelope → prints + exit codes (0 ok, 1 error, 2 paused/blocked — matching existing `kcs areas` / `kcs remaining` behavior); MCP returns the envelope.
**When to use:** all 11 existing capabilities + `verify` + `audit` (D-09).
**Example:**
```python
# kcs_core/ops.py — orchestration lifted verbatim from _cmd_volume
def op_volume(run: str, start: str, end: str, series=None) -> dict:
    run_dir = _resolve_run(run)  # move _resolve_run/_load_json helpers here, import from CLI no more
    try:
        table = load_tabular(run_dir)
        result = compute_aea(table, start, end, series=series)
        write_volume(run_dir, result)
    except (IngestError, VolumeError) as e:
        return {"status": "error", "data": None, "artifacts": [],
                "checkpoints": [], "errors": list(e.errors)}
    return {"status": "ok", "data": {"totals_displayed": result.totals_displayed},
            "artifacts": [str(run_dir / "volume.json")], "checkpoints": [], "errors": []}
```

### Pattern 2: Typed FastMCP tool per operation, JSON-string envelope
**What:** `FastMCP("kcs")`; each tool is a plain typed function calling one op and returning `json.dumps(envelope, ensure_ascii=False)`. FastMCP validates return values via pydantic — returning a compact JSON string (the autocad-mcp pattern, `_json()` helper) avoids any Decimal/dict coercion surprises and keeps the envelope byte-stable for parity tests [VERIFIED: D:/projects/autocad-mcp/src/autocad_mcp/client.py:68-70].
**When to use:** every D-09 tool. Approval and proposal stay split (D-11): e.g. `lift_preview` vs `lift_approve_section`, `dossier_manifest` vs `dossier_approve_manifest` — no tool may do both in one call.
**Example:**
```python
# src/kcs_mcp/server.py
import json
from mcp.server.fastmcp import FastMCP
from kcs_core import ops

mcp = FastMCP("kcs")

def _envelope(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False)

@mcp.tool()
def volume(run: str, start: str, end: str, series: list[str] | None = None) -> str:
    """Compute AEA volumes for a chainage range; returns the standard envelope."""
    return _envelope(ops.op_volume(run, start, end, series=series))

if __name__ == "__main__":
    mcp.run(transport="stdio")  # default transport is stdio anyway
```

### Pattern 3: Collecting golden comparator (no new arithmetic)
**What:** Keep `compare_to_fixture` untouched for the test contract; add a collecting walker that iterates both fixtures, compares every interval (when `displayed_intervals` exists), every `lengths` entry (K98 shape), and the displayed total, returning a list of typed-locator mismatch dicts instead of raising. Reuse `GoldenProfile().round_report` and the `GoldenMismatch` field set (`source, location, expected_display, actual_display, operands{L,A1,A2,V}, formula, profile_version, policy`) as the per-row payload [VERIFIED: src/kcs_core/golden.py:13-100].
**When to use:** `verify_golden()` (explicit op, D-05) and the write gate. `golden_report.json` = `{generated_at, profile_version, fixture identities (sha256), mismatches: [...], mismatch_count, passed: bool}`.
**Example:**
```python
# typed locators (D-07) — the schema, quoted from CONTEXT D-07 domains
{"domain": "aea",   "series": "design", "from_m": "...", "to_m": "...", "interval_index": 2}
{"domain": "lift",  "section_id": "sec-30620", "lift_index": 1, "side": "left", "component_id": "..."}
{"domain": "workbook", "sheet": "KL", "cell": "F13"}
```
A report row carries every applicable locator (D-07: "retain every applicable locator").

### Pattern 4: Shared official-write guard with fresh golden gate
**What:** New `assert_official_writable(run_dir, ...)` = `verify_sources` → `area.assert_writable` (existing checkpoint/range gates) → `verify_golden()` over BOTH fixtures. `lift.assert_lift_writable` and `dossier.assert_dossier_writable` each call it (keeping their existing output-path containment checks). On golden failure: write `golden_report.json`, append the failure to a run-local `golden_state.json` history, raise with the first mismatch + count + report path (CLI), envelope carries the full collection (MCP).
**When to use:** every official DWG commit instruction (`build_commit_instructions`) and every accepted XLSM/PDF promotion (`promote_pair` path) — D-05 "regardless of the current run's K class".
**Fingerprint (discretion area, recommendation):** bind each `golden_state.json` row to `{"fingerprint": sha256(GoldenProfile.version + fixture sha256s + kcs-tool version + rounding policy string), "result": "pass"|"fail", "at": <tz-aware iso>, "report": path}`. A stale pass can never license a changed fixture/profile because the gate re-runs — the fingerprint is for the audit trail and for surfacing "you changed something since the last pass".

### Pattern 5: Audit pack builder — read-only aggregation
**What:** `kcs_core/audit.py` walks the run dir and assembles one self-contained `audit.json` (D-01) from: `run.json` (source path/size/sha256), `profile_snapshot.json` (mapping version + rules at confirm time), `summaries/*.json` (chosen entity handles + ordered points), `repairs.json`/`repick.json` (accepted repairs/exclusions), `areas.json` (components, full-precision areas, exceptions), `volume.json` + `remaining_volume.json` (AEA steps: L, A1, A2, V, formula, profile_version, displayed), `remaining.json` (remaining trace), `previews/*.json` + `lift_profile.json` + `commit.json` (lift components + output path), `dossier/` artifacts (manifest, cell map, promoted pair hashes), the four approval ledgers, and golden state history. Draft vs accepted per D-03: `audit-DRAFT.json` (overwriteable, non-final) while `compute_areas` status is `paused` or gates unresolved; accepted `audit.json` refuses overwrite (`AuditError` if the file exists).
**Approval derivation (D-13/D-15):** flatten the four ledgers (`approvals.json`, `remaining_approvals.json`, `lift_approvals.json`, `dossier_approvals.json`) and classify each row `effective` / `superseded` / `rejected` / `stale` with a reason; for stale/superseded keep both the approved hash and the current/replacing hash.
**Provenance (D-14/D-16):** new official decisions gain `reviewer` (explicit arg — **remove the `--reviewer` default `"human"` on official gates**), timezone-aware `timestamp`, `driver` ("cli"|"mcp"), `core_version`, `gate`, `action`, plus the user-facing summary text, the canonical payload, and its `summary_hash` at decision time. Legacy rows without these fields are labeled `{"provenance": "legacy", "missing": ["timestamp", "driver", ...]}` — never invented (discretion area).

### Pattern 6: Three-driver parity testing (D-12)
**What:** One fixture run built once in tmp_path; then compute the same operation via (a) ops call (core-direct), (b) `kcs_cli.main.main([...])` in-process, (c) MCP tool through the in-memory client. Normalize by deleting declared transport keys (`driver`, `timestamp`/`created_at`, absolute path prefixes) and compare the full canonical payload + artifact JSON bytes.
**Example (verified against installed mcp 1.27.2):**
```python
import anyio
import pytest
from mcp import ClientSession
from mcp.shared.memory import create_connected_server_and_client_session
from kcs_mcp.server import mcp as kcs_server

@pytest.mark.anyio
async def test_mcp_volume_envelope(tmp_path, anyio_backend):
    # ... build a run via ops first ...
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("volume",
            {"run": str(run_dir), "start": "Km30+620", "end": "Km30+800"})
        envelope = json.loads(result.content[0].text)
    assert envelope["status"] == "ok"
    assert envelope["data"]["totals_displayed"]["design"] == "73484.24"
```
`create_connected_server_and_client_session(server, read_timeout_seconds=None, ..., raise_exceptions=False)` is an `@asynccontextmanager` yielding a `ClientSession` over memory streams; it accepts a `FastMCP` instance directly [VERIFIED: installed mcp 1.27.2, mcp/shared/memory.py — signature inspected].

### Anti-Patterns to Avoid
- **Nested MCP:** the KCS MCP server must not call AutoCAD MCP or Excel MCP — Antigravity orchestrates each server separately [CITED: CLAUDE.md "Do not nest MCP servers"].
- **Second kernel:** ops must call the existing core functions; any re-implementation of AEA/rounding inside ops/audit is a second calculation path (forbidden by project constraint "Tích hợp").
- **Audit recomputation:** audit.json is assembled from persisted artifacts; reopening the DXF or re-running compute in the builder creates a parallel result path (CONTEXT integration points).
- **stdout pollution in the MCP server:** stdio transport owns stdout — every `print()`/logging line corrupts the JSON-RPC session. All diagnostics go to stderr or into envelope `errors`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Canonical content hashing | New canonicalizer | `kcs_core.profile.summary_hash` (sort_keys JSON sha256) [VERIFIED: src/kcs_core/profile.py:85-89] | Already the approval-binding mechanism; audit/golden identities must match |
| File digests | Chunked hasher | `kcs_core.run.sha256_file` [VERIFIED: src/kcs_core/run.py:26-31] | Same digests as run.json source records |
| Decimal→JSON | Custom serializer | `kcs_core.result._to_dict` + `_dump` [VERIFIED: src/kcs_core/result.py:14-178] | The one Decimal-as-string path; audit must reuse it or drift |
| Rounding policy | Any quantize call | `GoldenProfile().round_report` [VERIFIED: src/kcs_core/golden.py:13-24] | The ONLY quantization in the project (Phase 2 lock) |
| First-mismatch compare | Rewrite | Extend `golden.py` with a collecting walker around the same fields | Phase 2 contract (`test_golden.py`) keeps passing |
| MCP protocol/stdio | Hand-rolled JSON-RPC loop | `mcp.server.fastmcp.FastMCP` 1.x | SDK handles schema, framing, transport |
| Atomic JSON sidecars | `write_text` on the live file | `dossier._write_json_atomic` pattern [VERIFIED: src/kcs_core/dossier.py:92] | Crash-safe dossier writes are a Phase 5 requirement; golden_state/audit deserve the same |
| Ledger append | Ad-hoc list append per file | Existing `write_*_approvals` family in result.py/dossier.py | Keeps append-only, hash-bound semantics |

**Key insight:** Phase 6 is a *consumer* of every previously locked mechanism. Its risk is not hard math — it is three ways for the same numbers to diverge (new serializer, new rounding call, recompute path). Reusing the five helpers above removes all three.

## Runtime State Inventory

> Included because Phase 6 introduces new persisted state and evolves approval-record schema (legacy ledger handling).

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Existing run dirs contain 4 approval ledgers whose rows lack timestamp/driver/version/gate fields (`approvals.json` rows are `{section, summary_hash, approved, reviewer}` [VERIFIED: src/kcs_core/result.py:72-78]; lift/remaining/dossier ledgers are `{gate?, section?/range?, summary_hash, approved, reviewer}` [VERIFIED: src/kcs_core/lift.py:517-538, src/kcs_core/dossier.py manifest_token/pdf_token]) | Code edit only: classifier labels them `provenance: legacy` with missing-field list; no data migration of old ledgers |
| Live service config | Antigravity `mcp_config.json` (4 servers; no kcs entry yet) [VERIFIED: C:\Users\ngleh\.gemini\config\mcp_config.json] | Manual user registration step after Wave with the MCP server; document in plan |
| OS-registered state | None — no scheduled tasks/services touched | None |
| Secrets/env vars | None — Phase 6 reads no secrets | None |
| Build artifacts | `uv.lock` + venv must gain `mcp` + transitive deps after `uv add` | Run `uv sync` in the install task |

## Common Pitfalls

### GP-1: `compare_to_fixture` KeyErrors on the committed K98 fixture
**What goes wrong:** `compare_to_fixture` unconditionally reads `fixture["displayed_intervals"]` [VERIFIED: src/kcs_core/golden.py:69-70]. The K98 fixture has no `displayed_intervals` or `interval_volumes` key — only `lengths` and `displayed_total` [VERIFIED: tests/golden/k98_km30087_km30220.json:17-19].
**Why it happens:** Phase 2 tests exercised K98 through the length/total assertions only (`test_k98_lengths_and_zero_design`), never through `compare_to_fixture`.
**How to avoid:** the collecting comparator branches on present keys: compare `displayed_intervals` when present, `lengths` when present, always `displayed_total`.
**Warning signs:** a golden gate that passes K95 and crashes on K98 in the first end-to-end run.

### GP-2: One-mismatch-at-a-time golden gate
**What goes wrong:** raising `GoldenMismatch` at the first divergence reports one mismatch per run; D-06 explicitly forbids "repeated runs to discover one mismatch at a time".
**How to avoid:** collect rows across both fixtures (K95 first, then K98, deterministic order), write `golden_report.json`, return count + first row only in CLI stdout.
**Warning signs:** CLI output dumps the full report (also a D-06 violation).

### GP-3: Golden failure leaking into the tamper lock
**What goes wrong:** reusing `verify_sources`' `status: locked` (permanent, sha-never-rebaselined) to express a golden failure would make the run permanently unrecoverable.
**How to avoid:** separate `golden_state.json` history (recoverable, append rows, supersedes on later pass) — D-08. The gate refuses while the latest verification against the *current* fingerprint is a failure; a fresh pass reopens.
**Warning signs:** any code path that writes `run.json.status = "locked"` from the golden gate.

### GP-4: `--reviewer` default `"human"` silently satisfies D-14
**What goes wrong:** both `kcs lift` and `kcs dossier` default `--reviewer` to `"human"` [VERIFIED: src/kcs_cli/main.py:696, 791-792], and `confirm_section` writes `reviewer="human"` [VERIFIED: src/kcs_core/profile.py:242]. D-14 says the generic default `human` is not sufficient provenance for a **new official decision**.
**How to avoid:** keep the default for draft/non-official tokens, but official gate approvals require an explicit `--reviewer` (argparse: required for approve/commit/promote actions, error if absent or literally `"human"`), and ops/MCP pass it through with driver/timestamp/version.
**Warning signs:** audit rows where `driver`/`timestamp` exist but `reviewer == "human"` on a gate promotion.

### GP-5: FastMCP return-type coercion
**What goes wrong:** FastMCP validates tool returns via pydantic; a dict with Decimals or non-JSON types either errors or coerces.
**How to avoid:** tools return `json.dumps(envelope, ensure_ascii=False)` strings (autocad-mcp `_json` pattern); ensure all envelope values are already strings via `result._to_dict` semantics.
**Warning signs:** `pydantic ValidationError` surfacing from a tool call only when data is non-trivial.

### GP-6: stdout corruption of the stdio session
**What goes wrong:** any `print()` to stdout inside the server (progress, warnings, library noise) injects garbage into the JSON-RPC stream; Antigravity sees a broken server.
**How to avoid:** configure logging to stderr like autocad-mcp `main()` does [VERIFIED: D:/projects/autocad-mcp/src/autocad_mcp/server.py tail]; never print from ops when running under MCP (ops must not print — that is also why the envelope exists).
**Warning signs:** client-side JSON decode errors or truncated tool results.

### GP-7: `pip install mcp` silently pulls 2.x
**What goes wrong:** the README states `pip install mcp` now installs 2.x with the breaking `MCPServer` API [CITED: github.com/modelcontextprotocol/python-sdk README].
**How to avoid:** `uv add "mcp[cli]>=1.17,<2"`; the upper bound must be in pyproject before any import of `mcp` lands.
**Warning signs:** `from mcp.server import MCPServer` appearing in venv site-packages headers / import errors on `mcp.server.fastmcp`.

### GP-8: Path divergence between drivers breaking parity
**What goes wrong:** D-12 parity compares "persisted artifact contents after excluding only declared environment/transport metadata"; absolute path differences between CLI (cwd) and MCP (server cwd) runs otherwise fail falsely.
**How to avoid:** normalize run-dir-absolute paths to run-relative in the parity comparator and declare path presentation as excluded metadata; keep artifact *contents* (which already store absolute source paths identically from run.json) untouched.

## Code Examples

### Envelope contract (D-10 — exact keys)
```json
{
  "status": "ok | error | paused | blocked",
  "data": { "operation-specific canonical payload, Decimals as strings" },
  "artifacts": ["run-relative or absolute artifact paths written"],
  "checkpoints": [{"gate": "...", "summary": "...", "payload_hash": "..."}],
  "errors": ["machine-readable error strings"]
}
```

### Golden report row (D-06/D-07)
```json
{
  "source": "k95_km30620_km30800.json",
  "domain": "aea",
  "locators": [{"series": "design", "from_m": "30640", "to_m": "30660", "interval_index": 2}],
  "expected_display": "11029.60",
  "actual_display": "99999.99",
  "operands": {"L": "20", "A1": "682.5", "A2": "608.26", "V": "12907.60"},
  "formula": "V = L * (A1 + A2) / 2",
  "profile_version": "v1",
  "policy": "2 decimal places, ROUND_HALF_UP"
}
```
Field names mirror `GoldenMismatch` attributes [VERIFIED: src/kcs_core/golden.py:27-56] so the collecting walker is a thin loop over the same data.

### Approval decision row (D-14/D-15/D-16)
```json
{
  "gate": "lift_range", "action": "approve", "decision": "effective",
  "reviewer": "Nguyen Van A", "timestamp": "2026-09-05T09:15:00+07:00",
  "driver": "mcp", "core_version": "0.1.0", "summary_hash": "…",
  "summary_text": "Approve lift range r1: 3 sections, 6 components",
  "canonical_payload": { "...": "the exact approved content" },
  "reason": "hash matches current content"
}
```

### Golden fixture identities (verified file contents)
K95 fixture: `displayed_total "73484.24"`, 11 stations, 10 `displayed_intervals`, series `design` [VERIFIED: tests/golden/k95_km30620_km30800.json:1-45]. K98 fixture: `displayed_total "0.00"`, 9 stations, `lengths ["13","3.11","16.89","20","20","20","20","20"]`, no `displayed_intervals` key [VERIFIED: tests/golden/k98_km30087_km30220.json:1-19]. The gate's K98 path must therefore check lengths + total, not per-interval displayed volumes.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| MCP Python SDK 1.x FastMCP | 2.x `MCPServer` line (2026-07-28 spec) | README (fetched 2026-09-05): "This is v2 ... current stable release line" | **No change for kcs-tool v1**: pin `<2`; v1.x still receives critical fixes; migrate after Antigravity verification [CITED: README] |
| autocad-mcp consolidated dispatch (v3.1, 8 tools) | kcs-tool typed-per-op surface | D-09 locks typed tools for kcs-tool | Do not copy autocad-mcp's tool consolidation pattern |

**Deprecated/outdated:**
- Prefect FastMCP 2/3 (`fastmcp` package): different framework; explicitly "Never in kcs-tool" per CLAUDE.md.
- `mcp.run()` on 2.x API: not applicable under the `<2` pin.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | anyio ships a pytest plugin usable via `@pytest.mark.anyio` + `anyio_backend` fixture for the MCP client tests | Code Examples, Validation Architecture | MCP tests need `pytest-asyncio` added instead — trivial dev-dep swap, no design impact |
| A2 | `mcp[cli]>=1.17,<2` resolves cleanly under Python 3.12 on this machine (1.27.2 proven in sibling venvs on the same box, but not yet in *this* venv) | Standard Stack | Install failure → pick the exact locally-proven pin `mcp[cli]==1.27.2` |
| A3 | Pydantic-free envelopes/audit (plain dicts) are acceptable despite CLAUDE.md listing pydantic as a supporting library | Standard Stack (Alternatives) | If the user wants pydantic models, add one dependency and swap dict construction — contained to ops.py/audit.py |
| A4 | Tool naming scheme (`lift_preview`, `lift_approve_section`, `dossier_approve_manifest`, `verify_golden`, `audit_export`, …) is within D-09 discretion ("Exact tool names may follow the corresponding CLI vocabulary") | Architecture Patterns P2 | Renames later require Antigravity config update (D-09 flags this as costly — confirm names at discuss/plan time) |
| A5 | Golden gate scope = AEA comparison from the two committed fixtures; lift/workbook locators are schema-complete now but exercised on AEA data only (fixtures contain no lift/cell authority) | Pattern 3, Open Questions | If the user expects cell-level goldens against sample XLSMs in Phase 6, scope grows (see Open Questions 2) |
| A6 | audit-DRAFT.json may be silently overwritten (it is explicitly non-final); only accepted `audit.json` is immutable | Pattern 5 | If the user wants draft history, add timestamped draft files |

## Open Questions

1. **Pydantic for envelope/audit or plain dicts?**
   - What we know: CLAUDE.md recommends pydantic for result/audit models; the codebase has never used it; `result.py` is the de-facto serializer.
   - What's unclear: whether adding pydantic (transitive anyway via mcp) as a *direct* dep for audit models is wanted.
   - Recommendation: plain dicts (fewest moving parts, one serialization path). Confirm at planning.
2. **Does AUD-02's "station/lift/cell coordinates" require comparing lift components or dossier cells against sample workbooks in Phase 6?**
   - What we know: the committed golden fixtures define AEA authority only; D-07 defines the locator taxonomy for all three domains; Phase 5's fingerprint/cell-map fixtures exist.
   - What's unclear: whether the gate must also validate a run's lift components and dossier cells against template-derived identities, or only carry locators capable of it.
   - Recommendation: implement the locator schema fully; gate content = both AEA fixtures (matches D-05's "committed golden cases"). Extend lift/cell checks later without changing the report contract.
3. **Reviewer identity UX on CLI for official gates** — prompt interactively, or error demanding `--reviewer <name>`?
   - Recommendation: require the flag (error when missing or literal `"human"`); no interactive prompt (keeps CLI scriptable and MCP symmetric).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 venv (kcs-tool) | everything | ✓ | 3.12.x, kcs-tool 0.1.0 installed | — |
| uv | install/sync | ✓ | 0.11.28 | — |
| `mcp` package | MCP server | ✗ (not installed in this venv — verified `ModuleNotFoundError`) | pin `>=1.17,<2` | None — Wave 0 `uv add` |
| anyio | MCP client tests | ✗ (arrives with mcp) | transitive | — |
| pytest | all tests | ✓ | 9.1.1 | — |
| AutoCAD / Excel hosts | not required by Phase 6 core work | ✓ on machine | — | Parity tests use fixture runs; no host app needed |

**Missing dependencies with no fallback:** none (mcp is installable; that is the only gap).
**Missing dependencies with fallback:** anyio via mcp; if the anyio pytest plugin misbehaves, `pytest-asyncio` dev-dep (A1).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 (existing; anyio plugin for MCP async tests) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` (`pythonpath = ["src"]`, `--import-mode=importlib`) [VERIFIED: pyproject.toml:26-33] |
| Quick run command | `uv run pytest tests/test_golden.py tests/test_golden_gate.py -q` |
| Full suite command | `uv run pytest -q` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| AUD-01 | audit.json embeds source hashes, mapping version, entity ids, polygons, areas, AEA steps, approvals with classification; never overwrites accepted; draft while paused | unit (fixture run in tmp_path) | `uv run pytest tests/test_audit.py -q` | ❌ Wave 0 |
| AUD-02 | collecting comparator over both fixtures (incl. K98 shape), golden_report.json, typed locators, recoverable block, official writes refused on fail and allowed after fresh pass | unit | `uv run pytest tests/test_golden_gate.py -q` | ❌ Wave 0 |
| RUN-01 | envelope keys exact; one typed tool per op; proposal/approve split; parity of payload+artifacts across ops/CLI/MCP excluding declared metadata; refuse commit without checkpoint tokens on both drivers | unit + in-process MCP client | `uv run pytest tests/test_kcs_mcp.py tests/test_ops.py -q` | ❌ Wave 0 |
| (regression) | existing Phase 2 golden contract keeps passing | existing | `uv run pytest tests/test_golden.py -q` | ✅ |

### Sampling Rate
- **Per task commit:** quick run command above (+ `tests/test_cli.py`)
- **Per wave merge:** `uv run pytest -q`
- **Phase gate:** full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `uv add "mcp[cli]>=1.17,<2"` + `uv sync` (checkpoint:human-verify per SUS verdict)
- [ ] `tests/test_golden_gate.py` — covers AUD-02
- [ ] `tests/test_audit.py` — covers AUD-01
- [ ] `tests/test_ops.py` (or fold into `test_cli.py`) + `tests/test_kcs_mcp.py` — covers RUN-01; needs an `anyio_backend` fixture in `tests/conftest.py`
- [ ] `pyproject.toml`: add `src/kcs_mcp` to hatch wheel packages
- [ ] Existing gap to keep closed: a reusable "build a complete Phase-1..5 fixture run" helper if `tests/conftest.py` lacks one (it currently carries only small fixtures — verify during planning)

## Security Domain

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local single-user tool; MCP binds to stdio, no network listener |
| V3 Session Management | no | No sessions; stdio lifetime only |
| V4 Access Control | yes | Output-path containment already enforced (under-run check, never-a-source) in `assert_lift_writable`/`assert_dossier_writable` [VERIFIED: src/kcs_core/lift.py:470-481, src/kcs_core/dossier.py:319-330] — the shared guard must preserve it |
| V5 Input Validation | yes | Typed FastMCP signatures + ops-layer validation (same errors as CLI); never trust tool args as paths without resolve+containment |
| V6 Cryptography | yes (hashing only) | stdlib hashlib sha256 via `sha256_file`/`summary_hash`; no hand-rolled crypto, no secrets |
| V14 Error handling | yes | Envelope `errors` carries machine strings; MCP tools must not leak tracebacks into stdout (stderr/logging only) |

### Known Threat Patterns for this stack
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal via MCP tool path args (`--output`, `--template`) | Tampering/Elevation | Reuse the resolve + `is_relative_to(run_dir)` + never-a-recorded-source checks inside the shared guard for every new op that takes a path |
| Approvals forged or replayed after content change | Tampering/Repudiation | Content-hash tokens (`token_valid`) stay the only license; D-14 provenance (explicit reviewer + driver + timestamp) and D-15 classification make the audit trail repudiable |
| Prompt-injected auto-approval through chat | Tampering | D-11 split: no tool both proposes and approves; official approvals need explicit reviewer identity — never the Windows account (D-14) |
| Stdout injection corrupting the stdio protocol | Tampering (transport) | No stdout writes in the server; logging to stderr |
| Golden-gate bypass by staging drafts | Elevation | D-05: drafts never become official; gate runs inline before commit/promotion, not before staging |

## Sources

### Primary (HIGH confidence)
- `src/kcs_core/run.py`, `result.py`, `golden.py`, `profile.py`, `calc.py`, `area.py`, `lift.py`, `dossier.py`, `src/kcs_cli/main.py` — read this session; all in-repo claims tagged `[VERIFIED: <path>:<lines>]`
- `tests/golden/k95_km30620_km30800.json`, `tests/golden/k98_km30087_km30220.json`, `tests/test_golden.py` — read this session
- `pyproject.toml`, `uv.lock` presence, venv package list — inspected this session
- Installed `mcp` 1.27.2 in `D:/projects/autocad-mcp/.venv` — `FastMCP.__init__/run/tool` signatures and `mcp.shared.memory.create_connected_server_and_client_session` source inspected via `inspect` this session
- `D:/projects/autocad-mcp/src/autocad_mcp/server.py` + `client.py` — local FastMCP reference implementation, read this session
- `C:\Users\ngleh\.gemini\config\mcp_config.json` — server registration shape, read this session

### Secondary (MEDIUM confidence)
- modelcontextprotocol/python-sdk README (github.com/modelcontextprotocol/python-sdk) — 2.x status, `<2` pin warning, v1.x maintenance status [CITED]

### Tertiary (LOW confidence)
- anyio pytest plugin mechanics — training knowledge only [ASSUMED A1]

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — one new dependency, verified against installed sibling venvs and the official README; everything else is existing code
- Architecture: HIGH — patterns lifted from six verified in-repo modules; decisions D-01..D-16 map 1:1 onto them
- Pitfalls: HIGH — GP-1..GP-4 verified directly from source lines; GP-5..GP-7 verified from the installed SDK / README

**Research date:** 2026-09-05
**Valid until:** 2026-10-05 (stable: local stack; revisit only if `mcp` 1.x line changes)