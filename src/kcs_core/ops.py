"""One operation layer behind the CLI and MCP drivers (RUN-01, D-09, D-10).

Every op_* returns the D-10 envelope — exactly the keys status, data,
artifacts, checkpoints, errors; status one of ok/error/paused/blocked; CLI
exit 0 ok, 1 error, 2 paused or blocked. Ops never print (T-06-05): the CLI
renders the envelope and MCP serializes the same dict. Orchestration here is
the single home — no handler logic is duplicated in kcs_mcp."""

from pathlib import Path

from kcs_core.audit import AuditError, build_audit
from kcs_core.calc import VolumeError, compute_aea
from kcs_core.golden_gate import verify_golden
from kcs_core.result import _to_dict, load_tabular, write_volume

ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2


def envelope(
    status: str,
    data=None,
    artifacts=None,
    checkpoints=None,
    errors=None,
) -> dict:
    """The D-10 envelope: exactly five keys, list fields never None."""
    return {
        "status": status,
        "data": data,
        "artifacts": list(artifacts or []),
        "checkpoints": list(checkpoints or []),
        "errors": list(errors or []),
    }


def exit_code(status: str) -> int:
    """CLI exit mapping (D-10): 0 ok, 1 error, 2 paused or blocked."""
    return _EXIT_CODES.get(status, 2)


def resolve_run(run: str) -> Path:
    """A run directory path, or a run_id under cwd/runs/ (moved from
    kcs_cli._resolve_run so every driver resolves runs the same way)."""
    target = Path(run)
    if not target.exists():
        target = Path.cwd() / "runs" / run
    return target


def _error_envelope(e: Exception) -> dict:
    errors = list(getattr(e, "errors", None) or [str(e)])
    return envelope("error", errors=errors)


def op_volume(run: str, start: str, end: str, series: list[str] | None = None) -> dict:
    """Compute AEA volumes and persist volume.json (lifted from _cmd_volume)."""
    run_dir = resolve_run(run)
    try:
        table = load_tabular(run_dir)
        result = compute_aea(table, start, end, series=series)
        path = write_volume(run_dir, result)
    except (VolumeError, FileNotFoundError) as e:
        return _error_envelope(e)
    return envelope("ok", data=_to_dict(result), artifacts=[str(path)])


def op_verify_golden(run: str) -> dict:
    """Verify the run's tabular data against BOTH committed golden fixtures —
    the same call the MCP verify_golden tool makes. Status ok on a pass,
    blocked on any mismatch (D-06)."""
    run_dir = resolve_run(run)
    try:
        report = verify_golden(run_dir)
    except (VolumeError, FileNotFoundError) as e:
        return _error_envelope(e)
    report_path = str(run_dir / "golden_report.json")
    data = {
        "passed": report["passed"],
        "mismatch_count": report["mismatch_count"],
        "first_mismatch": report["mismatches"][0] if report["mismatches"] else None,
        "mismatches": report["mismatches"],
        "fingerprint": report["fingerprint"],
    }
    if report["passed"]:
        return envelope("ok", data=data, artifacts=[report_path])
    first = data["first_mismatch"]
    return envelope(
        "blocked",
        data=data,
        artifacts=[report_path],
        errors=[
            f"golden gate failed: {report['mismatch_count']} mismatch(es); first: "
            f"{first['location']} expected {first['expected_display']} got "
            f"{first['actual_display']} (D-06)"
        ],
    )


def op_audit_export(run: str) -> dict:
    """Build the audit pack from persisted artifacts only (T-06-04). While any
    gate is unresolved or golden has not passed, the pack is a draft:
    audit-DRAFT.json, status paused; the accepted audit.json write is 06-03."""
    run_dir = resolve_run(run)
    if not run_dir.is_dir():
        return envelope("error", errors=[f"no such run: {run_dir}"])
    try:
        payload = build_audit(run_dir)
    except AuditError as e:
        return _error_envelope(e)
    return envelope(
        "paused" if payload["kind"] == "draft" else "ok",
        data=payload,
        artifacts=[str(run_dir / "audit-DRAFT.json")],
        checkpoints=list(payload.get("checkpoints", [])),
    )
