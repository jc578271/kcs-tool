---
phase: 06-audit-pack-and-one-core
reviewed: 2026-09-05T13:15:38Z
depth: standard
files_reviewed: 19
files_reviewed_list:
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/audit.py
  - src/kcs_core/dossier.py
  - src/kcs_core/golden_gate.py
  - src/kcs_core/lift.py
  - src/kcs_core/ops.py
  - src/kcs_core/profile.py
  - src/kcs_mcp/__init__.py
  - src/kcs_mcp/__main__.py
  - src/kcs_mcp/server.py
  - tests/conftest.py
  - tests/test_audit.py
  - tests/test_dossier.py
  - tests/test_golden_gate.py
  - tests/test_kcs_mcp.py
  - tests/test_lift.py
  - tests/test_office.py
  - tests/test_ops.py
findings:
  critical: 3
  warning: 7
  info: 3
  total: 13
status: issues_found
---

# Phase 6: Code Review Report

**Reviewed:** 2026-09-05T13:15:38Z
**Depth:** standard
**Files Reviewed:** 19
**Status:** issues_found

`uv.lock` was in the workflow file list but excluded as a lockfile (no source review).

## Summary

Phase 6 lands a real one-ops core (CLI + MCP over `kcs_core.ops`) and a collecting golden gate. The audit pack's *accepted vs draft* file write is careful. The decision classifier is not: it cannot mark real D-14 lift-range / dossier / remaining tokens as effective, so `approvals.effective` is wrong on every production ledger. The audit CLI/MCP artifact path is hardcoded to the draft filename even after `audit.json` is written. `kcs verify` on a run with no `tabular.json` raises out of the envelope. Several advertised CLI/MCP parameters are no-ops.

## Critical Issues

### CR-01: Audit classifier keys never match real D-14 tokens

**File:** `src/kcs_core/audit.py:330-389`
**Issue:** BLOCKER — AUD-01/D-13/D-15 require `approvals.effective` to be the currently valid decision per gate. `_decision_key` builds `f"{gate}:{action}"` from the row's own `gate`/`action`, while `_current_hashes` uses a different vocabulary. Production tokens therefore never hit a current hash and are classified `stale`.

| Token (writer) | Decision key actually produced | `_current_hashes` key |
|---|---|---|
| lift range (`gate="range"`, `action="range"`) | `range:range` | `lift:range` |
| dossier print_manifest (`gate=action="print_manifest"`) | `print_manifest:print_manifest` | `dossier:print_manifest` |
| dossier pdf (`gate=action="pdf"`) | `pdf:pdf` | *(missing)* |
| dossier promote (`gate=action="promote"`, **no `summary_hash`**) | `promote:promote` | *(missing)* |
| remaining overrun (`gate="overrun"`) | `overrun:approve` | `remaining:approve` |

Lift *section* tokens (`gate=lift`, `action=approve`, `section=sid`) and confirm tokens (no gate → default `areas:confirm:{sid}`) do match. Tests in `tests/test_audit.py` only feed synthetic rows whose keys already agree, so they never see a `range_approval_token` / `manifest_token` / `pdf_token` / remaining overrun row.

Comments in `lift.range_approval_token` and `dossier.manifest_token` claim the provenance fields were chosen to match `lift:range` / `dossier:print_manifest`. They do not, because `_row_gate_action` prefers `row["gate"]` over the ledger default.

Promote rows also cannot become `effective` even after a key fix: they store `xlsm_sha256`/`pdf_sha256` and never `summary_hash`, which is what `classify_decisions` compares.

**Fix:** Drive keys from the ledger, matching `_current_hashes` (and add pdf/promote currents). Sketch:

```python
def _decision_key(ledger: str, row: dict) -> str:
    sid = row.get("section_id") or row.get("section")
    if ledger == "approvals":
        return f"areas:confirm:{sid}" if sid else "areas:confirm"
    if ledger == "remaining_approvals":
        return "remaining:approve"
    if ledger == "lift_approvals":
        if row.get("gate") == "range" or row.get("range"):
            return "lift:range"
        return f"lift:approve:{sid}" if sid else "lift:approve"
    gate = row.get("gate") or "approve"
    return f"dossier:{gate}"
```

Then set `current["dossier:pdf"]` / `current["dossier:promote"]` from `print_preview.json` + promoted pair hashes, and put `summary_hash` on the promote token (hash of `{xlsm_sha256, pdf_sha256}`). Add a test that classifies a real `range_approval_token` + `manifest_token` as `effective`.

### CR-02: Accepted audit reports `audit-DRAFT.json` as the artifact

**File:** `src/kcs_core/ops.py:868-884`
**Issue:** BLOCKER — `build_audit` writes `audit.json` when `kind == "accepted"`, but `op_audit_export` always puts `run_dir/audit-DRAFT.json` in `artifacts`. CLI `kcs audit` prints that path; MCP `audit_export` returns it. After a successful accept, the draft file is either missing or a *stale* leftover from an earlier paused write (draft is never deleted). Drivers point the user at the wrong pack. `write_audit()` itself returns the correct path; only the ops envelope is wrong. `tests/test_ops.py::test_cli_audit_draft` never exercises the accepted path.

**Fix:**

```python
name = "audit-DRAFT.json" if payload["kind"] == "draft" else "audit.json"
return envelope(
    "paused" if payload["kind"] == "draft" else "ok",
    data=payload,
    artifacts=[str(run_dir / name)],
    checkpoints=list(payload.get("checkpoints", [])),
)
```

Add a CLI/ops test that after `verify_golden` + `write_audit`/`op_audit_export` on a passing run, `artifacts[0]` ends with `audit.json`.

### CR-03: `kcs verify` / MCP `verify_golden` crash when tabular data is missing

**File:** `src/kcs_core/ops.py:836-844` (callers: `src/kcs_cli/main.py:102-104`, `src/kcs_mcp/server.py:322-326`)
**Issue:** BLOCKER — `verify_golden` maps missing `tabular.json` to `GoldenGateError` (`src/kcs_core/golden_gate.py:213-222`). `op_verify_golden` only catches `VolumeError` and `FileNotFoundError`. The `FileNotFoundError` arm is dead: `load_tabular`'s `FileNotFoundError` is already wrapped. CLI `main()` has no `try` around `args.func`, so `kcs verify --run DIR` on a started-but-not-ingested run raises a traceback instead of an error envelope / exit 1. The MCP tool likewise fails the tool call instead of returning `status=error`.

The same `GoldenGateError` is the documented failure type of `assert_official_writable`; that path is mapped in lift/dossier. The verify *op* was missed.

**Fix:**

```python
from kcs_core.golden_gate import GoldenGateError, verify_golden

def op_verify_golden(run: str) -> dict:
    run_dir = resolve_run(run)
    try:
        report = verify_golden(run_dir)
    except (VolumeError, GoldenGateError) as e:
        return _error_envelope(e)
```

Add `tests/test_ops.py` covering `op_verify_golden` on a `start_run` with no ingest → `status == "error"` and no traceback.

## Warnings

### WR-01: `kcs areas --section` / MCP `areas(section=)` is a no-op

**File:** `src/kcs_cli/main.py:220-221`, `src/kcs_core/ops.py:325-341`, `src/kcs_mcp/server.py:119-121`
**Issue:** The CLI advertises `--section` ("default all confirmed sections"). `_cmd_areas` never passes `args.section`. `op_areas` accepts `section` and never uses it — `compute_areas(run_dir)` always walks every discovered section. MCP forwards `section` into the same dead parameter. Users who pass a section id still recompute the whole run with no error.

**Fix:** Thread `section` into `compute_areas` (or filter the payload), and pass `args.section` from `_cmd_areas`. If per-section compute is out of scope, drop the flag from CLI/MCP so the contract matches the code.

### WR-02: `kcs confirm --section` is required and ignored

**File:** `src/kcs_cli/main.py:216-218`, `src/kcs_cli/main.py:360-364`
**Issue:** `--section` is `required=True` but `_cmd_confirm` only forwards `--summary`. A mismatched `--section` vs `summary["section_id"]` is silently accepted; confirm writes whatever the JSON says. MCP `confirm` correctly has no separate section argument.

**Fix:** Either drop `--section` or refuse when it disagrees with the summary:

```python
summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
if summary.get("section_id") != args.section:
    return envelope("error", errors=[f"--section {args.section} != summary {summary.get('section_id')}"])
```

### WR-03: Golden collector silently truncates on interval-count mismatch

**File:** `src/kcs_core/golden_gate.py:105-144`
**Issue:** `zip(intervals, displayed)` / `zip(intervals, lengths)` stops at the shorter list. Extra/missing intervals are not reported as their own mismatch; only `displayed_total` can catch them. A run that inserts a zero-volume extra station (or drops one whose volume is absorbed into neighbors after rounding) can pass the collecting gate. D-06 says the walker reports every mismatched interval.

**Fix:** If `len(intervals) != len(displayed)` (when `displayed` is present), append a mismatch row naming both counts before zipping. Same for `lengths`. Do not rely on the total alone.

### WR-04: MAP-04 MCP test never reaches the token gate

**File:** `tests/test_kcs_mcp.py:342-357`
**Issue:** `test_mcp_lift_commit_refuses_without_tokens` calls the tool with `output_path` and no `range_id`. The tool parameter is `output` (`src/kcs_mcp/server.py:206-214`). FastMCP ignores the extra field; `op_lift_commit` then returns `error` because `--range-id and --output are required` — before `assert_lift_writable`. The test would stay green if token/golden checks were deleted.

**Fix:** Pass `range_id` and `output` (valid `.dwg` under the run) so the op actually hits the approval/golden gate, then assert `status != "ok"` and that the error names a token/gate.

### WR-05: MCP `dossier_select` has no templates-root default (CLI does)

**File:** `src/kcs_mcp/server.py:229-242`, `src/kcs_core/ops.py:646-666`, `src/kcs_cli/main.py:167-176`
**Issue:** CLI `--select` does `templates_root=args.templates or _repo_templates_root()`. MCP passes `templates_root=None` through, and `op_dossier_select` then errors `"no templates root found"`. `fill_dossier` (and therefore MCP `dossier_fill`) still defaults to repo `templates/`. Same inputs, different drivers — D-12 parity hole.

**Fix:** In `op_dossier_select`, if `templates_root is None`, use `_repo_templates_root()` and only error when that is also `None`. MCP then matches CLI.

### WR-06: `assert_official_writable` can leak `VolumeError` out of lift/dossier ops

**File:** `src/kcs_core/golden_gate.py:265-285`, `src/kcs_core/ops.py:619-624`, `src/kcs_core/ops.py:702-715`
**Issue:** Inline `verify_golden()` always evaluates *both* fixtures. A K95-only ingest (`start` of K98 below the covered domain) raises `VolumeError` from `compute_aea`. `assert_official_writable` does not catch it. `op_lift_commit` catches `(LiftError, AreaError, OSError, ValueError)` — not `VolumeError`. `op_dossier_fill` catches `DossierError` / `TemplateMapError`. Result: traceback instead of an envelope on a run that cannot satisfy D-05.

**Fix:** Catch `VolumeError` in `verify_golden` (or `assert_official_writable`) and re-raise `GoldenGateError(list(e.errors))`. Lift/dossier already map `GoldenGateError`.

### WR-07: Confirmed-summary envelope drops every polyline after a closed first ring

**File:** `src/kcs_core/lift.py:354-379`
**Issue:** `_chain_ring` pops the first polyline and, if `ring[0] == ring[-1]`, returns immediately. `confirmed_section_envelope` feeds existing → design → k-boundary → as-built → closures. A closed `existing` LWPOLYLINE (common CAD) becomes the entire envelope; design and closures are ignored. `--envelope-json` is the escape hatch, but the default confirm-derived path is wrong for that shape.

**Fix:** Only treat a single-segment closed ring as complete when `not segs`. If other segments remain, keep chaining (or refuse with the existing D-14 closed-ring error).

## Info

### IN-01: Duplicate `mcp[cli]` pin and split `dev` extra vs group

**File:** `pyproject.toml:6-13`, `pyproject.toml:18-19`, `pyproject.toml:46-49`
**Issue:** `mcp[cli]>=1.17,<2` is listed twice. `[project.optional-dependencies] dev` has pytest/ruff; `[dependency-groups] dev` has only pymupdf. `uv sync` installs the dependency-group; `--extra dev` installs pytest. Easy to get a venv that cannot run tests.

**Fix:** One mcp pin. Put pytest, ruff, and pymupdf in the same uv `dev` group (or document `uv sync --extra dev --group dev`).

### IN-02: `_append_state` comment does not match the code

**File:** `src/kcs_core/golden_gate.py:178-192`
**Issue:** Docstring says a consecutive identical result “updates only the report”. The body `return path` without writing. Harmless (`golden_report.json` was already overwritten) but the ledger comment is false.

**Fix:** Say “identical result+fingerprint is a no-op; the report file was already replaced in place.”

### IN-03: MCP `discover` docstring mislabels `assign`

**File:** `src/kcs_mcp/server.py:85-87`
**Issue:** Says `region` is “a run-relative assignment JSON when given.” `region` is the bbox; `assign` is the JSON path.

**Fix:** Correct the tool docstring so Antigravity does not pass the assignment file as `region`.

---

_Reviewed: 2026-09-05T13:15:38Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
