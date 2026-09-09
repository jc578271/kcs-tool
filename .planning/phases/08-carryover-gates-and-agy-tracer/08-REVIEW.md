---
phase: 08-carryover-gates-and-agy-tracer
reviewed: 2026-09-09T10:31:02Z
depth: standard
files_reviewed: 19
files_reviewed_list:
  - .gsd/dispatch-isolation-sentinel.json
  - pyproject.toml
  - uv.lock
  - scripts/mcp_stdio_smoke.py
  - src/kcs_cli/main.py
  - src/kcs_core/area.py
  - src/kcs_core/ops.py
  - src/kcs_core/pdfimg.py
  - src/kcs_core/profile.py
  - src/kcs_mcp/server.py
  - tests/test_area.py
  - tests/test_audit.py
  - tests/test_cli.py
  - tests/test_kcs_mcp.py
  - tests/test_ops.py
  - tests/test_pdf_calibration.py
  - tests/test_pdf_geometry.py
  - tests/test_pdf_ingest.py
  - tests/test_profile.py
findings:
  critical: 1
  warning: 6
  info: 2
  total: 9
status: issues_found
---

# Phase 08: Code Review Report

**Reviewed:** 2026-09-09T10:31:02Z
**Depth:** standard
**Files Reviewed:** 19
**Status:** issues_found

## Summary

Phase 08 lands the CR-01 fail-closed scale derivation, WR-01..07 area/PDF fixes, `human_evidence` on `official_provenance`, and the new decision surface (`op_pdf_reject` / `op_pending` / `op_host_probe` plus CLI and MCP wrappers). Those claimed fixes check out at the call sites: zero vertical page delta does not invent a scale; `_token` skips `pdf_calibration` when selecting a compute-licensing row; lobe `component_id` is kept beside `region_id`; `_pdf_token` splats provenance at row level; `require_recorded_source` matches `start_run`'s resolved paths; pydantic is pinned `>=2.13,<3` (lock 2.13.5); elicitation `action` values are JSON-safe strings; `host_probe` never sets `human_confirmed`.

The new reject op does not participate in the two-step compute gate. After a geometry approval, `op_pdf_reject` is a ledger annotation only — `compute_areas` / `op_pdf_volume` still treat the section as complete. That is incorrect for D-04 / D-14 and must be fixed before this ships. Additional holes: official reject/approve skip the tamper lock, `op_host_probe` leaks `FileNotFoundError`, pending still lists a just-rejected proposal, and `pdf_reject` cannot reject geometry despite pending advertising that action.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Rejected calibration still licenses compute

**File:** `src/kcs_core/area.py:328-346`
**Issue:** `op_pdf_reject` appends `approved: False` on gate `pdf_calibration`, but compute never consults that gate. `_token` skips every `pdf_calibration` row (WR-04) and returns the standing `pdf_geometry` / CAD confirm token. `token_valid` then hashes the full summary, which reject does not rewrite (`units_confirmed` stays `True`). Sequence: calibrate + approve → geometry + approve → `op_pdf_reject` → `compute_areas` / `op_pdf_volume` still run on the rejected scales. D-04 forbids a refusal becoming agreement on a silent re-run; D-14 is a two-step gate. `op_pdf_geometry_approve` (ops.py:1469-1473) already requires a live `token_valid` calibration row — compute does not. Tests cover reject→classify and reject→re-propose, not reject→compute.

**Fix:** Keep the WR-04 skip when *selecting* the compute token, and separately require a currently valid calibration token for PDF sections:

```python
def _calibration_licensed(run_dir: Path, section_id: str, summary: dict) -> bool:
    if not str(section_id).startswith("pdf-p"):
        return True
    approvals_path = run_dir / "approvals.json"
    if not approvals_path.exists():
        return False
    rows = json.loads(approvals_path.read_text(encoding="utf-8"))
    cal = summary.get("calibration") or {}
    return any(
        r.get("gate") == "pdf_calibration"
        and r.get("section") == section_id
        and token_valid(r, cal)
        for r in rows
    )
```

Call it from `compute_section_areas` (after the existing `_token` check, ~393) and from the `compute_areas` loop (~444). A later approve of *new* calibration content still will not match `summary["calibration"]` until geometry is re-proposed — that is the D-16 voiding rule, not a regression.

## Warnings

### WR-01: Official reject/approve mutate a locked run

**File:** `src/kcs_core/ops.py:1076-1111`
**Issue:** `op_pending` and `op_pdf_calibration_propose` call `verify_sources` first and refuse a locked run. `op_pdf_reject` (new) and `op_pdf_calibration_approve` (~1017-1052) load the proposal and `write_approvals` with no hash-guard. `verify_sources` documents lock as the only allowed mutation of an existing run. After a source tamper, an official decision row can still be appended.

**Fix:** Guard both official ops the same way geometry approve already does:

```python
try:
    pdfimg.require_run_artifact(run_dir, path)
    proposal = _load_json(path)
except PdfImgError as e:
    return _error_envelope(e)
```

### WR-02: `op_host_probe` fails open on a missing run

**File:** `src/kcs_core/ops.py:1212-1223`
**Issue:** `require_run_artifact` → `verify_sources` → `run.json.read_text()`. Missing run raises `FileNotFoundError` (an `OSError`), which this op does not catch — unlike `op_pending` (1124-1125). `target.write_text` sits outside the `try`, so a disk error also escapes. The MCP tool (`server.py:533`) then returns a JSON-RPC exception instead of the five-key envelope. Status `ok` on this tool means "observation recorded"; a crash is not that contract.

**Fix:**

```python
try:
    pdfimg.require_run_artifact(run_dir, target)
    target.write_text(
        json.dumps({"at": datetime.now().astimezone().isoformat(), **probe},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
except FileNotFoundError:
    return envelope("error", errors=[f"no such run: {run_dir}"])
except PdfImgError as e:
    return _error_envelope(e)
except OSError as e:
    return envelope("error", errors=[str(e)])
```

### WR-03: Pending treats a recorded reject as still awaiting a decision

**File:** `src/kcs_core/ops.py:1143-1156`
**Issue:** Pending is "each proposal without a `token_valid` row". `token_valid` requires `approved is True`, so after `op_pdf_reject` the same calibration file is still listed with `action: "approve or reject"`. D-04: record the refusal, then a *new* preview and a *new* decision — not a second approve/reject on the rejected artifact. `test_op_pending_lists_awaiting_gates` only covers propose→pending and approve→empty.

**Fix:** A same-section same-hash `pdf_calibration` row (approve *or* reject) resolves the current proposal. Keep `token_valid` for compute licensing (CR-01). After reject, either omit the item or set `action` to `re-propose` so AGY does not offer approve of the refused scales.

### WR-04: Geometry pending advertises reject; `pdf_reject` writes calibration

**File:** `src/kcs_core/ops.py:1168-1180`
**Issue:** Geometry items use `action: "approve or reject"`, but the only reject op hashes the calibration block and sets `gate: "pdf_calibration"`. An agent following pending on a geometry-only item and calling `pdf_reject` / `kcs pdf --reject-calibration` appends a calibration refusal for that section. Combined with CR-01 this is currently a no-op on compute; after CR-01 it would un-license an already-approved calibration that the human did not intend to reject. There is no `pdf_geometry` reject path.

**Fix:** Geometry pending `action` should be `approve` until a geometry reject exists. If calibration reject is invoked on a section that already has an effective geometry token, refuse with an error naming the gate (`pdf_calibration` vs `pdf_geometry`).

### WR-05: Bare-section resolve swallows missing calibration

**File:** `src/kcs_core/ops.py:854-869`
**Issue:** `resolve_pdf_section_id` re-raises only "not a usable section id"; any other `PdfImgError` (including "no calibration proposal") returns the raw `--section`. Used by raster draft (1557), edit (1358), and geometry approve (1448). A bare `30620` draft *before* calibrate writes `pdf/drafts/30620.json`. After calibrate the derived id is `pdf-p0-30620`, so the draft is orphaned. Geometry propose does *not* use this helper (it calls `resolve_calibration_path` directly and fails closed). The helper's docstring calls the fallback intentional; the write path makes it a namespace split, not a later missing-file error.

**Fix:** Do not swallow missing-calibration errors on write paths. Draft/edit/approve should fail with the existing "run kcs pdf --calibrate first" error, or require `pdf-p{page}-` before any artifact is created. Leave the fallback only if a derived summary already exists.

### WR-06: Line edit persists before overlay render

**File:** `src/kcs_core/pdfimg.py:1558-1572`
**Issue:** `write_summary` runs, then `render_overlay`. If overlay raises (`require_recorded_source`, I/O), `_pdf_geometry_edit` returns an error envelope but the summary is already rewritten (`units_confirmed=False`, `lobes=[]`, new entities). Caller sees failure; disk has a new proposal. `overlay_png` is only attached on the in-memory dict after write, so the persisted summary never records the overlay path.

**Fix:** Render the overlay first (or write summary + overlay_png in one `write_summary` after overlay succeeds). On overlay failure, leave the previous summary bytes in place.

## Info

### IN-01: Dead `pages_json` assignment

**File:** `src/kcs_core/pdfimg.py:199`
**Issue:** `pages_json` is bound at 199, unused in the page loop, then rebound at 222 before the write.
**Fix:** Drop line 199; keep the assignment next to `require_run_artifact` / `write_text`.

### IN-02: Geometry approve calls a private helper

**File:** `src/kcs_core/ops.py:1443`
**Issue:** `pdfimg._valid_section_name` is a private function. `resolve_calibration_path` already applies the same guard; approve uses the private name *and* `resolve_pdf_section_id`, so the contract is split across three sites.
**Fix:** Export a public `valid_section_name` (or reuse `resolve_calibration_path` / `require_run_artifact` as the single choke point).

---

_Reviewed: 2026-09-09T10:31:02Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
