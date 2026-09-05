"""One operation layer behind the CLI and MCP drivers (RUN-01, D-09, D-10).

Every op_* returns the D-10 envelope — exactly the keys status, data,
artifacts, checkpoints, errors; status one of ok/error/paused/blocked; CLI
exit 0 ok, 1 error, 2 paused or blocked. Ops never print (T-06-05): the CLI
renders the envelope and MCP serializes the same dict. Orchestration here is
the single home — no handler logic is duplicated in kcs_mcp."""

import json
import shutil
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from kcs_core.audit import AuditError, build_audit
from kcs_core.area import AreaError, compute_areas
from kcs_core.cad import CadError, parse_dxf, require_working_dxf
from kcs_core.calc import VolumeError, compute_aea
from kcs_core.geometry import (
    GeometryError,
    Region,
    apply_repair,
    discover,
    propose_repairs,
    reject_repair,
)
from kcs_core.golden_gate import verify_golden
from kcs_core.profile import (
    MappingProfile,
    ProfileError,
    RoleRule,
    confirm_section,
    effective_gap_tolerance,
    load_profile,
)
from kcs_core.result import (
    _to_dict,
    load_tabular,
    write_areas,
    write_profile,
    write_sections,
    write_volume,
)
from kcs_core.run import StartRunError, start_run, verify_sources
from kcs_core.tabular import IngestError, SeriesMapping, TabularMapping, ingest_tabular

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


def _load_json(path: Path) -> dict | None:
    """Load a UTF-8 JSON file; None when absent (moved from kcs_cli)."""
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _repo_templates_root() -> Path | None:
    """Default templates root = the repo templates/ directory, if present."""
    root = Path(__file__).resolve().parents[2] / "templates"
    return root if root.is_dir() else None


def _default_profile() -> MappingProfile:
    """Tracer mapping profile (existing=HT, design=TK, closure=CLOSE)."""
    return MappingProfile(
        schema_version=1,
        version="1",
        units="metres",
        gap_tolerance=Decimal("0.010"),
        rules=[
            RoleRule("existing", ["HT"], [], []),
            RoleRule("design", ["TK"], [], []),
            RoleRule("closure", ["CLOSE"], [], []),
        ],
    )


def _parse_region(text: str) -> Region:
    parts = text.split(",")
    if len(parts) != 4:
        raise GeometryError(["region must be xmin,ymin,xmax,ymax"])
    return Region(*(Decimal(p.strip()) for p in parts))


# ---------------------------------------------------------------------------
# start / check / ingest / volume / discover / confirm / areas / repair
# (orchestration lifted from kcs_cli.main _cmd_* bodies; RUN-01, D-10)
# ---------------------------------------------------------------------------


def op_start(sources, label=None, stations=None, resolve_station=None, role=None, root=None) -> dict:
    """Start a new immutable run (lifted from _cmd_start)."""
    try:
        run_dir = start_run(
            Path(root) if root else Path.cwd(),
            [Path(s) for s in sources],
            label=label,
            stations=stations,
            resolve_station=dict(resolve_station or {}),
            role=role,
        )
    except StartRunError as e:
        return _error_envelope(e)
    return envelope("ok", data={"run": str(run_dir)}, artifacts=[str(run_dir)])


def op_check(run: str) -> dict:
    """Verify recorded sources are unchanged (lifted from _cmd_check): ok on
    active, paused (exit 2) on the permanent tamper lock."""
    target = resolve_run(run)
    try:
        status = verify_sources(target)
    except FileNotFoundError:
        return envelope("error", errors=[f"no such run: {target}"])
    return envelope("ok" if status == "active" else "paused", data=status)


def op_ingest(run: str, source, sheet=None, station_col=None, area_pairs=None) -> dict:
    """Ingest a tidy tabular source into the run (lifted from _cmd_ingest)."""
    run_dir = resolve_run(run)
    areas: list[SeriesMapping] = []
    errors: list[str] = []
    for item in area_pairs or []:
        alias, eq, col = str(item).partition("=")
        if not eq:
            errors.append(f"invalid --area (expected ALIAS=COL): {item}")
        else:
            areas.append(SeriesMapping(alias.strip(), col.strip()))
    if not errors and not station_col:
        errors.append("station_col is required")
    if errors:
        return envelope("error", errors=errors)
    mapping = TabularMapping(sheet=sheet, station_col=station_col, areas=areas)
    try:
        ingest_tabular(run_dir, Path(source), mapping)
    except (IngestError, OSError, ValueError) as e:
        return _error_envelope(e)
    return envelope("ok", artifacts=[str(run_dir / "tabular.json")])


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


def op_discover(run: str, dxf, region: str, assign=None) -> dict:
    """Propose sections in a CAD region (lifted from _cmd_discover). D-06/CR-05:
    a promoted or edited profile survives rediscover; the default profile is
    written only on the first discover when no profile.json exists yet."""
    run_dir = resolve_run(run)
    try:
        work = run_dir / "work"
        work.mkdir(parents=True, exist_ok=True)
        src = Path(dxf).resolve()
        target = work / src.name
        if src != target.resolve():
            shutil.copy2(src, target)
        require_working_dxf(run_dir, target)
        model = parse_dxf(target)
        reg = _parse_region(region)
        if (run_dir / "profile.json").exists():
            profile = load_profile(run_dir)
        else:
            profile = _default_profile()
            write_profile(run_dir, profile)
        assignment = None
        if assign:
            assignment = json.loads(Path(assign).read_text(encoding="utf-8"))
        proposals = discover(run_dir, model, reg, profile, assign=assignment)
        write_sections(run_dir, proposals)
    except (CadError, GeometryError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "sections.json")])


def op_confirm(run: str, summary_path) -> dict:
    """Confirm one complete section summary (lifted from _cmd_confirm)."""
    run_dir = resolve_run(run)
    try:
        summary = json.loads(Path(summary_path).read_text(encoding="utf-8"))
        path = confirm_section(run_dir, summary)
    except ProfileError as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(path)])


def op_areas(run: str, section: str | None = None) -> dict:
    """Compute per-section per-kind areas (lifted from _cmd_areas); a paused
    run_status keeps status paused so the CLI exits 2 (D-10)."""
    run_dir = resolve_run(run)
    try:
        payload = compute_areas(run_dir)
        path = write_areas(run_dir, payload)
    except AreaError as e:
        return _error_envelope(e)
    status = "paused" if payload.get("run_status") == "paused" else "ok"
    return envelope(
        status,
        data=payload,
        artifacts=[str(path)],
        checkpoints=list(payload.get("checkpoints", [])),
    )


def op_repair_propose(run: str, section: str | None = None) -> dict:
    """Persist repairs.json for one section (lifted from _propose_repair) so a
    later op_repair_accept has a proposal_id to reference (IN-01, MAP-03).
    A proposal op: its pending-approval checkpoint stays on the envelope (D-11)."""
    run_dir = resolve_run(run)
    if not section:
        return envelope("error", errors=["--section is required with --propose"])
    try:
        work = run_dir / "work"
        dxf = next(p for p in work.glob("*.dxf"))
        require_working_dxf(run_dir, dxf)
        model = parse_dxf(dxf)
        profile = load_profile(run_dir)
        tol, _units = effective_gap_tolerance(run_dir)
        sections = json.loads((run_dir / "sections.json").read_text(encoding="utf-8")).get(
            "sections", []
        )
        sec = next((s for s in sections if s["section_id"] == section), None)
        if sec is None:
            raise GeometryError([f"no discovered section {section}"])
        owned = {e["handle"] for e in sec.get("entities", [])}
        section_view = SimpleNamespace(
            entities=[e for e in model.entities if e.handle in owned]
        )
        proposals = propose_repairs(run_dir, model, section_view, profile, tol)
        if not proposals:
            raise GeometryError([f"no repair proposals for section {section}"])
    except StopIteration:
        return envelope("error", errors=["no .dxf under run/work; run kcs discover first"])
    except (CadError, GeometryError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        artifacts=[str(run_dir / "repairs.json")],
        checkpoints=[{"gate": "repair", "action": "accept", "section_id": section}],
    )


def op_repair_accept(run: str, proposal_id: str | None = None) -> dict:
    """Apply one repair proposal (lifted from _cmd_repair --accept)."""
    run_dir = resolve_run(run)
    if not proposal_id:
        return envelope("error", errors=["--proposal-id is required with --accept or --reject"])
    try:
        apply_repair(run_dir, proposal_id)
    except GeometryError as e:
        return _error_envelope(e)
    return envelope("ok", artifacts=[str(run_dir)])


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


# ---------------------------------------------------------------------------
# golden gate + audit (06-02/06-03)
# ---------------------------------------------------------------------------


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