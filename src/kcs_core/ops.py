"""One operation layer behind the CLI and MCP drivers (RUN-01, D-09, D-10).

Every op_* returns the D-10 envelope — exactly the keys status, data,
artifacts, checkpoints, errors; status one of ok/error/paused/blocked; CLI
exit 0 ok, 1 error, 2 paused or blocked. Ops never print (T-06-05): the CLI
renders the envelope and MCP serializes the same dict. Orchestration here is
the single home — no handler logic is duplicated in kcs_mcp."""

import json
import shutil
import hashlib
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from types import SimpleNamespace

from shapely.geometry import Polygon

from kcs_core import (
    culvert,
    culvert_output,
    culvert_reconcile,
    eval as kcs_eval,
    ocrimg,
    pdfimg,
    pipe_scan,
    reconcile,
    takeoff,
    template_map,
)
from kcs_core.audit import AuditError, build_audit
from kcs_core.area import AreaError, compute_areas, preview_lobe_candidates
from kcs_core.culvert import CulvertError
from kcs_core.culvert_output import OutputError
from kcs_core.culvert_reconcile import ReconcileError
from kcs_core.cad import CadError, parse_dxf, require_working_dxf
from kcs_core.calc import VolumeError, compute_aea
from kcs_core.dossier import (
    DossierError,
    _official_station_rows,
    build_manifest,
    export_dossier_pdf,
    fill_dossier,
    lift_components,
    manifest_token,
    pdf_token,
    promote_pair,
    write_checking,
    write_dossier_approvals,
)
from kcs_core.eval import EvalError
from kcs_core.geometry import (
    GeometryError,
    Region,
    apply_repair,
    discover,
    propose_repairs,
    reject_repair,
)
from kcs_core.golden_gate import GoldenGateError, verify_golden
from kcs_core.lift import (
    LiftError,
    LiftProfile,
    apply_section_override,
    build_commit_instructions,
    confirmed_section_envelope,
    generate_lifts,
    overlay_identity,
    preview_canonical,
    range_approval_token,
    section_approval_token,
    write_preview_dxf,
)
from kcs_core.ocrimg import OcrError
from kcs_core.pdfimg import PdfImgError
from kcs_core.pipe_scan import PipeScanError
from kcs_core.profile import (
    MappingProfile,
    ProfileError,
    RoleRule,
    confirm_section,
    effective_gap_tolerance,
    load_profile,
    official_provenance,
    summary_hash,
    token_valid,
)
from kcs_core.reconcile import ReconcileMapping, reconcile_run
from kcs_core.result import (
    _to_dict,
    load_tabular,
    write_areas,
    write_approvals,
    write_commit,
    write_lift_approvals,
    write_lift_profile,
    write_preview,
    write_profile,
    write_sections,
    write_summary,
    write_volume,
)
from kcs_core.run import StartRunError, start_run, verify_sources
from kcs_core.station import Station, parse_station
from kcs_core import workspace as workspace_paths
from kcs_core.tabular import IngestError, SeriesMapping, TabularMapping, ingest_tabular
from kcs_core.takeoff import TakeoffError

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


def resolve_run(run: str, workspace=None, cwd: Path | None = None) -> Path:
    """Resolve a run through the shared explicit workspace policy."""
    return workspace_paths.resolve_run(run, workspace=workspace, cwd=cwd)


def _run_input(run_dir: Path, value):
    return workspace_paths.workspace_input(
        workspace_paths.workspace_for_run(run_dir), value
    )


def _error_envelope(e: Exception) -> dict:
    errors = list(getattr(e, "errors", None) or [str(e)])
    return envelope("error", errors=errors)


def _official_reviewer_error(reviewer) -> list[str] | None:
    """Official approvals need an explicit, non-generic reviewer (RUN-01, D-14,
    T-06-11): missing, empty or the confirm_section hardcoded identity 'human'
    is refused before anything is written."""
    name = (reviewer or "").strip() if isinstance(reviewer, str) else ""
    if not name:
        return ["--reviewer is required for official approvals (D-14)"]
    if name == "human":
        return [
            "--reviewer must name the actual reviewer; the generic identity "
            "'human' (confirm_section's hardcoded identity) is refused on "
            "official gates (D-14, GP-4)"
        ]
    return None


def _proposal_triple(canonical: dict, summary_text: str) -> dict:
    """D-11 proposal triple: human summary, the exact dict hashed by
    summary_hash, and that hash."""
    return {
        "summary": summary_text,
        "canonical_payload": canonical,
        "payload_hash": summary_hash(canonical),
    }


def _load_json(path: Path) -> dict | None:
    """Load a UTF-8 JSON file; None when absent (moved from kcs_cli)."""
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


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


def _latest_staging(run_dir: Path, suffix: str) -> Path | None:
    """Most recently staged dossier artifact by suffix (.xlsm/.pdf), or None."""
    staging_dir = run_dir / "dossier" / "staging"
    if not staging_dir.is_dir():
        return None
    files = sorted(
        staging_dir.glob(f"*{suffix}"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def _dossier_counts(run_dir: Path, k_class: str, start: str, end: str) -> tuple[int, int]:
    """station_count = official (range-clipped) remaining rows via
    dossier._official_station_rows, the same count fill_dossier passes to
    select_template, so --select and --fill agree after the clip (D-06);
    lift_count = matching preview components (0 when none). Missing
    remaining.json is a TemplateMapError so the --select CLI surfaces it."""
    rem = run_dir / "remaining.json"
    if not rem.exists():
        raise template_map.TemplateMapError(["no remaining.json; run kcs remaining first"])
    rows = json.loads(rem.read_text(encoding="utf-8")).get("rows", []) or []
    station_count = len(_official_station_rows(rows, start, end))
    lift_count = len(lift_components(run_dir, k_class))
    return station_count, lift_count


# ---------------------------------------------------------------------------
# start / check / ingest / volume / discover / confirm / areas / repair
# (orchestration lifted from kcs_cli.main _cmd_* bodies; RUN-01, D-10)
# ---------------------------------------------------------------------------


def op_start(
    sources, label=None, stations=None, resolve_station=None, role=None, root=None
) -> dict:
    """Start a new immutable run (lifted from _cmd_start)."""
    try:
        workspace = workspace_paths.resolve_workspace(root, cwd=Path.cwd())
        source_paths = [workspace_paths.workspace_input(workspace, source) for source in sources]
        run_dir = start_run(
            workspace,
            source_paths,
            label=label,
            stations=stations,
            resolve_station=dict(resolve_station or {}),
            role=role,
        )
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    except StartRunError as e:
        return _error_envelope(e)
    return envelope("ok", data={"run": str(run_dir)}, artifacts=[str(run_dir)])


def op_check(run: str) -> dict:
    """Verify recorded sources are unchanged (lifted from _cmd_check): ok on
    active, paused (exit 2) on the permanent tamper lock."""
    try:
        target = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(target)
    except FileNotFoundError:
        return envelope("error", errors=[f"no such run: {target}"])
    return envelope("ok" if status == "active" else "paused", data=status)


def op_ingest(run: str, source, sheet=None, station_col=None, area_pairs=None) -> dict:
    """Ingest a tidy tabular source into the run (lifted from _cmd_ingest)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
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
        ingest_tabular(run_dir, _run_input(run_dir, source), mapping)
    except (IngestError, OSError, ValueError) as e:
        return _error_envelope(e)
    return envelope("ok", artifacts=[str(run_dir / "tabular.json")])


def op_volume(run: str, start: str, end: str, series: list[str] | None = None) -> dict:
    """Compute AEA volumes and persist volume.json (lifted from _cmd_volume)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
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
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        work = run_dir / "work"
        work.mkdir(parents=True, exist_ok=True)
        src = _run_input(run_dir, dxf).resolve()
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
            assignment = json.loads(_run_input(run_dir, assign).read_text(encoding="utf-8"))
        proposals = discover(run_dir, model, reg, profile, assign=assignment)
        write_sections(run_dir, proposals)
    except (CadError, GeometryError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "sections.json")])


def op_confirm(run: str, summary_path) -> dict:
    """Confirm one complete section summary (lifted from _cmd_confirm)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        summary = json.loads(_run_input(run_dir, summary_path).read_text(encoding="utf-8"))
        path = confirm_section(run_dir, summary)
    except ProfileError as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(path)])


def op_areas(run: str, section: str | None = None) -> dict:
    """Compute per-section per-kind areas (lifted from _cmd_areas); a paused
    run_status keeps status paused so the CLI exits 2 (D-10)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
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
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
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
        section_view = SimpleNamespace(entities=[e for e in model.entities if e.handle in owned])
        proposals = propose_repairs(run_dir, model, section_view, profile, tol)
        if not proposals:
            raise GeometryError([f"no repair proposals for section {section}"])
    except StopIteration:
        return envelope("error", errors=["no .dxf under run/work; run kcs discover first"])
    except (CadError, GeometryError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    persisted = _load_json(run_dir / "repairs.json") or []
    triple = _proposal_triple(
        persisted, f"{len(proposals)} repair proposal(s) for section {section}"
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "repairs.json")],
        checkpoints=[{"gate": "repair", "action": "accept", "section_id": section, **triple}],
    )


def op_repair_accept(run: str, proposal_id: str | None = None) -> dict:
    """Apply one repair proposal (lifted from _cmd_repair --accept)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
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
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not proposal_id:
        return envelope("error", errors=["--proposal-id is required with --accept or --reject"])
    if not reason:
        return envelope("error", errors=["--reason is required with --reject"])
    try:
        reject_repair(run_dir, proposal_id, path=path, reason=reason)
    except GeometryError as e:
        return _error_envelope(e)
    return envelope("ok", artifacts=[str(run_dir)])


def op_remaining(
    run: str,
    map_path,
    k_region,
    k_areas=None,
    start: str | None = None,
    end: str | None = None,
    finalize: bool = False,
) -> dict:
    """Reconstruct nền-only remaining quantities (lifted from _cmd_remaining).
    Mismatch/overrun rows keep status paused (exit 2) with one checkpoint per
    bad status — they are the unresolved gate items (QTY-04)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        mp = json.loads(_run_input(run_dir, map_path).read_text(encoding="utf-8"))
        mapping = ReconcileMapping(
            bvtc=mp["bvtc"],
            prior_nen=list(mp.get("prior_nen", [])),
            current_nen=mp.get("current_nen"),
            tong_nt=mp.get("tong_nt"),
            con_lai=mp.get("con_lai"),
            le=list(mp.get("le", [])),
        )
        kareas = None
        if k_areas:
            kareas = json.loads(_run_input(run_dir, k_areas).read_text(encoding="utf-8"))
        rows = reconcile_run(
            run_dir,
            mapping,
            list(k_region or []),
            k_region_areas=kareas,
            start=start,
            end=end,
            finalize=finalize,
        )
    except reconcile.ReconcileError as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    data = {"rows": [_to_dict(r) for r in rows]}
    artifacts = [str(run_dir / "remaining.json")]
    bad = sorted({r.status for r in rows if r.status in ("mismatch", "overrun")})
    if bad:
        return envelope("paused", data=data, artifacts=artifacts, checkpoints=bad)
    return envelope("ok", data=data, artifacts=artifacts)


# ---------------------------------------------------------------------------
# lift ops (D-11: preview / approve / commit are separate functions)
# ---------------------------------------------------------------------------


def _ring_from_json(path) -> list[tuple[float, float]]:
    """[x, y] ring pairs from a JSON file (the explicit --envelope-json form)."""
    ring = json.loads(Path(path).read_text(encoding="utf-8"))
    return [(float(Decimal(str(p[0]))), float(Decimal(str(p[1])))) for p in ring]


def op_lift_preview(
    run: str,
    section_id: str | None = None,
    envelope_json=None,
    upper_ref=None,
    centerline=None,
    override=None,
    reference_confirmed: bool = False,
    centerline_confirmed: bool = False,
) -> dict:
    """Write one section's lift preview (lifted from _cmd_lift --preview).
    A proposal op: never appends lift_approvals.json (D-11). With no explicit
    ring the confirmed summary derives the envelope/upper-reference/centerline
    (D-14); preview warnings ride the envelope errors, never stdout."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not section_id:
        return envelope("error", errors=["--section is required with --preview"])
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise LiftError([f"run is {status}; refusing to preview lifts"])
        if envelope_json is not None:
            ring = _ring_from_json(_run_input(run_dir, envelope_json))
            if upper_ref is None or centerline is None:
                raise LiftError(["--upper-ref and --centerline are required with --envelope-json"])
            ref_y, cl_x = Decimal(str(upper_ref)), Decimal(str(centerline))
            ref_conf, cl_conf = bool(reference_confirmed), bool(centerline_confirmed)
        else:
            summary = _load_json(run_dir / "summaries" / f"{section_id}.json")
            if not summary:
                raise LiftError(
                    [f"no confirmed summary for section {section_id}; run kcs confirm first (D-14)"]
                )
            ring, ref_y, cl_x = confirmed_section_envelope(summary)
            ref_conf = cl_conf = True  # the confirm checkpoint licensed this (D-14)
        polygon = Polygon(ring)
        profile = LiftProfile(
            k98_lift_count=2,
            k98_lift_thickness=Decimal("0.15"),
            k95_lift_thickness=Decimal("0.25"),
            left_extent=Decimal("8.5"),
            right_extent=Decimal("8.5"),
        )
        if override:
            profile = apply_section_override(
                profile, json.loads(_run_input(run_dir, override).read_text(encoding="utf-8"))
            )
        section = generate_lifts(
            polygon,
            profile,
            upper_ref_y=ref_y,
            centerline_x=cl_x,
            reference_confirmed=ref_conf,
            centerline_confirmed=cl_conf,
            section_id=section_id,
        )
        canonical = preview_canonical(section)
        write_preview(run_dir, section_id, canonical)
        ref_line, tim_line = overlay_identity(section, polygon)
        write_preview_dxf(run_dir, section, polygon, ref_line, tim_line)
        write_lift_profile(run_dir, profile)
    except (LiftError, AreaError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        canonical,
        f"lift preview for section {section_id} ({len(canonical.get('components', []))} components)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "previews" / f"{section_id}.json")],
        errors=list(section.warnings),
        checkpoints=[
            {
                "gate": "lift",
                "action": "approve_section",
                "section_id": section_id,
                **triple,
            }
        ],
    )


def op_lift_approve_section(
    run: str, section_id: str | None = None, reviewer=None, driver: str = "cli"
) -> dict:
    """Approve one section's persisted lift preview (lifted from _cmd_lift
    --approve-section). Never generates a preview (D-11); requires an explicit
    non-generic reviewer (D-14)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not section_id:
        return envelope("error", errors=["--section is required with --approve-section"])
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        write_lift_approvals(
            run_dir, section_approval_token(run_dir, section_id, reviewer, driver=driver)
        )
    except LiftError as e:
        return _error_envelope(e)
    return envelope("ok", artifacts=[str(run_dir / "lift_approvals.json")])


def op_lift_approve_range(
    run: str,
    range_id: str | None = None,
    section_ids=None,
    reviewer=None,
    driver: str = "cli",
) -> dict:
    """Approve the whole range gate (lifted from _cmd_lift --approve-range).
    The only token that licenses the DWG write (D-16); explicit reviewer (D-14)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not range_id:
        return envelope("error", errors=["--range-id is required with --approve-range"])
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        write_lift_approvals(
            run_dir,
            range_approval_token(
                run_dir, range_id, section_ids=section_ids, reviewer=reviewer, driver=driver
            ),
        )
    except LiftError as e:
        return _error_envelope(e)
    return envelope("ok", artifacts=[str(run_dir / "lift_approvals.json")])


def op_lift_commit(
    run: str, section_ids=None, range_id: str | None = None, output=None, driver: str = "cli"
) -> dict:
    """Write commit.json after all gates pass (lifted from _cmd_lift --commit);
    build_commit_instructions runs assert_lift_writable (now the shared
    assert_official_writable gate). Core never writes a DWG (D-16). The driver
    is persisted on the official commit record (D-14)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not range_id or not output:
        return envelope("error", errors=["--range-id and --output are required with --commit"])
    try:
        payload = build_commit_instructions(run_dir, section_ids, range_id, output)
        payload["driver"] = driver
        write_commit(run_dir, payload)
    except (LiftError, AreaError, OSError, ValueError) as e:
        return _error_envelope(e)
    return envelope("ok", artifacts=[str(run_dir / "commit.json")])


# ---------------------------------------------------------------------------
# dossier ops (D-11: staging vs approval are separate functions)
# ---------------------------------------------------------------------------


def op_dossier_checking(run: str, draft: bool | None = None) -> dict:
    """Write the per-station checking workbook (lifted from _cmd_dossier
    --checking); a paused run yields the DRAFT workbook (D-17)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        path = write_checking(run_dir, draft=draft)
    except DossierError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(path)])


def op_dossier_select(
    run: str,
    start: str | None = None,
    end: str | None = None,
    k_class: str | None = None,
    templates_root=None,
    template=None,
) -> dict:
    """Fingerprint-gated template selection (lifted from _cmd_dossier --select)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not (start and end and k_class):
        return envelope("error", errors=["--start, --end and --k-class are required with --select"])
    try:
        templates_root, template = workspace_paths.dossier_template_paths(
            run_dir, templates_root=templates_root, template=template
        )
        station_count, lift_count = _dossier_counts(run_dir, k_class, start, end)
        path = template_map.select_template(
            templates_root,
            k_class,
            start,
            end,
            explicit=template,
            station_count=station_count,
            lift_count=lift_count,
        )
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    except template_map.TemplateMapError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(path)])


def op_dossier_fill(
    run: str,
    range_id: str | None = None,
    k_class: str | None = None,
    start: str | None = None,
    end: str | None = None,
    templates_root=None,
    template=None,
) -> dict:
    """Clone+fill the matching template into dossier/staging (lifted from
    _cmd_dossier --fill); cell-diff gated, staging only (D-05)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not range_id or not (start and end and k_class):
        return envelope(
            "error",
            errors=["--range-id, --start, --end and --k-class are required with --fill"],
        )
    try:
        templates_root, template = workspace_paths.dossier_template_paths(
            run_dir, templates_root=templates_root, template=template
        )
        path = fill_dossier(
            run_dir,
            range_id,
            k_class,
            start,
            end,
            templates_root=templates_root,
            explicit=template,
        )
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    except (DossierError, template_map.TemplateMapError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(path)])


def op_dossier_manifest(run: str, template=None, staged=None) -> dict:
    """Build the ordered print manifest (lifted from _cmd_dossier --manifest).
    A proposal op: never writes a dossier approval (D-11)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not template:
        return envelope("error", errors=["--template is required with --manifest"])
    try:
        staged = (
            workspace_paths.run_target(run_dir, staged)
            if staged
            else _latest_staging(run_dir, ".xlsm")
        )
        _search_root, template_path = workspace_paths.dossier_template_paths(
            run_dir, template=template
        )
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not staged:
        return envelope("error", errors=["no staged .xlsm; run kcs dossier --fill first"])
    try:
        manifest = build_manifest(run_dir, staged, template_path)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    except (DossierError, template_map.TemplateMapError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        manifest, f"print manifest with {len(manifest.get('order', []))} sheets"
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "dossier" / "print_manifest.json")],
        checkpoints=[{"gate": "dossier", "action": "approve_manifest", **triple}],
    )


def op_dossier_approve_manifest(run: str, reviewer=None, driver: str = "cli") -> dict:
    """Approve the current print_manifest.json content-bound (lifted from
    _cmd_dossier --approve-manifest). Never rebuilds the manifest (D-11);
    requires an explicit non-generic reviewer (D-14)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    manifest = _load_json(run_dir / "dossier" / "print_manifest.json")
    if not manifest:
        return envelope(
            "error", errors=["no print_manifest.json; run kcs dossier --manifest first"]
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        write_dossier_approvals(run_dir, manifest_token(manifest, reviewer, driver=driver))
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "dossier_approvals.json")])


def op_dossier_pdf(run: str, range_id: str | None = None, staged=None) -> dict:
    """Export the staged combined print-set PDF (lifted from _cmd_dossier --pdf);
    gated on a valid print_manifest approval and a clean cell diff."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not range_id:
        return envelope("error", errors=["--range-id is required with --pdf"])
    try:
        staged = (
            workspace_paths.run_target(run_dir, staged)
            if staged
            else _latest_staging(run_dir, ".xlsm")
        )
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not staged:
        return envelope("error", errors=["no staged .xlsm; run kcs dossier --fill first"])
    try:
        pdf = export_dossier_pdf(run_dir, range_id, staged)
    except DossierError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(pdf)])


def op_dossier_approve_pdf(
    run: str,
    range_id: str | None = None,
    start: str | None = None,
    end: str | None = None,
    template=None,
    staged=None,
    pdf_path=None,
    reviewer=None,
    driver: str = "cli",
) -> dict:
    """Approve the staged PDF then promote the XLSM/PDF pair (lifted from
    _cmd_dossier --approve-pdf). Approval (pdf_token) and promotion
    (promote_pair) are the two official writes of this op (D-13); explicit
    reviewer (D-14)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not range_id or not (start and end) or not template:
        return envelope(
            "error",
            errors=["--range-id, --start, --end and --template are required with --approve-pdf"],
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        _search_root, template_path = workspace_paths.dossier_template_paths(
            run_dir, template=template
        )
        staged = (
            workspace_paths.run_target(run_dir, staged)
            if staged
            else _latest_staging(run_dir, ".xlsm")
        )
        pdf = (
            workspace_paths.run_target(run_dir, pdf_path)
            if pdf_path
            else _latest_staging(run_dir, ".pdf")
        )
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not staged or not pdf:
        return envelope("error", errors=["no staged .xlsm/.pdf; run kcs dossier --pdf first"])
    preview = _load_json(run_dir / "dossier" / "print_preview.json")
    if not preview:
        return envelope("error", errors=["no print_preview.json; run kcs dossier --pdf first"])
    try:
        meta = dict(preview)
        meta["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        write_dossier_approvals(run_dir, pdf_token(meta, reviewer, driver=driver))
        xlsm_out, pdf_out = promote_pair(
            run_dir,
            range_id,
            staged,
            pdf,
            template_path,
            start,
            end,
            reviewer=reviewer,
            driver=driver,
        )
    except DossierError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(xlsm_out), str(pdf_out)])


# ---------------------------------------------------------------------------
# PDF/image ingest (ING-05, 07-02): one op per D-01..D-14 step; the same
# functions serve the CLI pdf subcommand and the MCP pdf_* tools (RUN-01).
# Sources stay read-only; every artifact lands under the run directory.
# ---------------------------------------------------------------------------


def _pdf_rect(rect):
    """xmin,ymin,xmax,ymax string (or 4-list) -> list of 4 values for pdfimg."""
    if isinstance(rect, str):
        rect = rect.split(",")
    return [p.strip() if isinstance(p, str) else p for p in (rect or [])]


def resolve_pdf_section_id(run_dir: Path, section: str | None) -> str | None:
    """The stored section id for a --section argument (WR-03, G-07-4): a bare
    canonical id (30620) resolves the derived pdf-p{page}-{canonical} artifacts
    through pdfimg.resolve_calibration_path, so every geometry op hits the same
    files without repeating --station. A missing calibration proposal fails
    closed with the calibrate-first error (WR-05): falling back to the raw name
    would split the namespace — a bare draft written before calibrate is
    orphaned once the derived id exists — except when a derived summary for the
    id already exists. A traversal-shaped id is refused here before any path is
    built (T-08-03). None stays None."""
    if not section:
        return section
    try:
        return pdfimg.resolve_calibration_path(run_dir, section).stem
    except PdfImgError as e:
        if any("not a usable section id" in err for err in e.errors):
            raise
        # WR-05: write paths never create raw-named artifacts. The raw name
        # resolves only when exactly one derived summary already exists.
        derived = sorted((run_dir / "summaries").glob(f"pdf-p*-{section}.json"))
        if len(derived) > 1:
            raise PdfImgError(
                [
                    f"section {section} matches several summaries: "
                    + ", ".join(p.name for p in derived)
                    + " (D-14)"
                ]
            )
        if derived:
            return derived[0].stem
        raise


def _json_arg(value):
    """A JSON string argument (CLI/MCP --anchors/--picks) or an already-parsed
    list/dict; None stays None."""
    if value is None or isinstance(value, (list, dict)):
        return value
    return json.loads(value)


def _lobe_ids(lobes):
    """Confirmed lobe ids from CLI/MCP input (G-07-2): None stays None; a list
    is used as-is; a string is comma-separated tokens (same shape as --ids).
    One splitter for both drivers so CLI and MCP parse identically (RUN-01)."""
    if lobes is None:
        return None
    if isinstance(lobes, str):
        return [s.strip() for s in lobes.split(",") if s.strip()]
    return [str(x) for x in lobes]


def op_pdf_pages(run: str, source) -> dict:
    """List the PDF/image pages (sizes, word counts, thumbnails); no
    get_drawings at this step (D-01)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        pages = pdfimg.list_pages(run_dir, _run_input(run_dir, source))
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data={"source": str(source), "pages": pages},
        artifacts=[str(run_dir / "pdf" / "pages.json")],
    )


def op_pdf_regions(run: str, source, page: int, rect) -> dict:
    """Mark one region rectangle on one page; the record and preview PNG land
    under run/pdf/regions (D-02) and the source is never saved."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        record = pdfimg.mark_region(run_dir, _run_input(run_dir, source), page, _pdf_rect(rect))
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", data=record, artifacts=[record["preview_png"]])


def op_pdf_calibration_propose(
    run: str,
    source,
    page: int,
    section,
    rect,
    anchors,
    external=None,
    locator=None,
    kind=None,
    station=None,
) -> dict:
    """Derive the section-local calibration proposal and persist it under
    run/pdf/calibration as pdf/calibration/{derived_section_id}.json — the
    derived id pdf-p{page}-{canonical} from pdfimg.normalize_pdf_section_id, so
    --geometry loads the same file a bare --section wrote (G-07-4, D-14).
    With --external (a recorded run source carrying the number), --locator and
    --kind, the D-08 evidence attaches: the external value is copied into the
    calibration block beside the STILL mandatory marked anchors, with
    path/sha256/locator recorded. The station original is the explicit
    --station when given (a D-03 user correction), else the strictly-inside
    proposal; a title-block range is never the identity (G-07-1). A proposal
    op: never appends approvals.json (D-11); the D-11 triple rides data and
    the checkpoint."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not section:
        return envelope("error", errors=["--section is required with --calibrate"])
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to derive a calibration"])
        anchor_data = _json_arg(anchors) or {}
        cal = pdfimg.derive_calibration(
            run_dir,
            _run_input(run_dir, source),
            page=page,
            region=_pdf_rect(rect),
            h_anchors=anchor_data.get("h"),
            real_distance=anchor_data.get("real_distance"),
            v_anchors=anchor_data.get("v"),
            real_delta=anchor_data.get("real_delta"),
            tim=anchor_data.get("tim"),
            datum=anchor_data.get("datum"),
            datum_elev=anchor_data.get("datum_elev"),
        )
        if external is not None:
            cal = pdfimg.attach_external_measure(
                run_dir, cal, _run_input(run_dir, external), locator, kind
            )
        proposal = pdfimg.propose_station(run_dir, _run_input(run_dir, source), page, {"rect": _pdf_rect(rect)})
        original = station if isinstance(station, str) else (station or {}).get("original")
        if not original:
            original = proposal["original"]
        sid, warning = pdfimg.normalize_pdf_section_id(page, section, original)
        station_dict = None
        if original:
            res = parse_station(original)
            if isinstance(res, Station):
                station_dict = {
                    "original": res.original,
                    "metres": str(res.metres),
                    "canonical_id": res.canonical_id,
                }
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    target = run_dir / "pdf" / "calibration" / f"{sid}.json"
    pdfimg.require_run_artifact(run_dir, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {
                "section": sid,
                "source": str(source),
                "page": page,
                "station": station_dict,
                "calibration": cal,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    summary_text = f"calibration proposal for section {sid} (s_h={cal['s_h']}, s_v={cal['s_v']})"
    if warning:
        summary_text += f"; {warning}"
    triple = _proposal_triple(cal, summary_text)
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(target)],
        checkpoints=[
            {"gate": "pdf_calibration", "action": "approve", "section_id": sid, **triple}
        ],
    )


def op_pdf_calibration_approve(
    run: str, section: str | None = None, reviewer=None, driver: str = "cli"
) -> dict:
    """Approve the persisted calibration proposal (D-14 step 1). Never derives
    a calibration (D-11); requires an explicit non-generic reviewer (D-15).
    The proposal file resolves through pdfimg.resolve_calibration_path so a
    bare canonical --section approves the derived pdf-p{page}-{canonical} file,
    and the token carries the STORED derived section id (G-07-4, D-14)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not section:
        return envelope("error", errors=["--section is required with --approve-calibration"])
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        path = pdfimg.resolve_calibration_path(run_dir, section)
        # WR-01: official decisions hash-guard the recorded sources the way
        # op_pending does — a locked run never takes a new approval row.
        pdfimg.require_run_artifact(run_dir, path)
        proposal = _load_json(path)
    except PdfImgError as e:
        return _error_envelope(e)
    if not proposal:
        return envelope(
            "error",
            errors=[
                f"no calibration proposal for section {section}; run kcs pdf --calibrate first"
            ],
        )
    stored = str(proposal.get("section") or section)
    try:
        write_approvals(
            run_dir,
            pdfimg.calibration_token(
                stored, proposal["calibration"], reviewer=reviewer, driver=driver
            ),
        )
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "approvals.json")])


# ---------------------------------------------------------------------------
# decision ops (08-03: reject D-04, pending D-12/D-13, host probe D-02)
# ---------------------------------------------------------------------------


def op_pdf_reject(
    run: str, section: str | None = None, reason: str | None = None,
    reviewer=None, driver: str = "cli",
) -> dict:
    """Record a calibration-proposal rejection as an append-only approvals.json
    decision row (D-04), the argument-validation-then-ledger shape of
    op_repair_reject. The row carries the D-14 provenance block, so
    classify_decisions renders it 'rejected' with audit.py unchanged; a later
    approve of new content stays valid (append-only ledger, D-04)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not section:
        return envelope("error", errors=["--section is required with --reject-calibration"])
    if not reason:
        return envelope("error", errors=["--reason is required with --reject-calibration"])
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        path = pdfimg.resolve_calibration_path(run_dir, section)
        # WR-01: a refusal row is an official decision too — hash-guard the
        # recorded sources so a locked run never takes one.
        pdfimg.require_run_artifact(run_dir, path)
        proposal = _load_json(path)
    except PdfImgError as e:
        return _error_envelope(e)
    if not proposal:
        return envelope(
            "error",
            errors=[
                f"no calibration proposal for section {section}; run kcs pdf --calibrate first"
            ],
        )
    stored = str(proposal.get("section") or section)
    payload = proposal.get("calibration") or {}
    # WR-04: a calibration refusal may never silently un-license approved
    # geometry. While the section's live pdf_geometry token still validates and
    # the proposal being rejected IS the calibration that geometry was approved
    # on (same content hash), refuse and name both gates — geometry has no
    # reject path; NEW calibration content can still be refused freely (D-04).
    summary = _load_json(run_dir / "summaries" / f"{stored}.json")
    rows = _load_json(run_dir / "approvals.json") or []
    if (
        summary
        and summary_hash(payload) == summary_hash(summary.get("calibration") or {})
        and any(
            r.get("gate") == "pdf_geometry"
            and r.get("section") == stored
            and token_valid(r, summary)
            for r in rows
        )
    ):
        return envelope(
            "error",
            errors=[
                f"section {stored} has an approved pdf_geometry token on this "
                "calibration; a pdf_calibration reject would void approved geometry — "
                "propose new calibration content instead (D-04, D-14)"
            ],
        )
    try:
        write_approvals(
            run_dir,
            {
                "section": stored,
                "summary_hash": summary_hash(payload),
                "approved": False,
                "reason": reason,
                "gate": "pdf_calibration",
                **official_provenance(
                    "pdf_calibration",
                    "pdf_calibration_reject",
                    f"calibration proposal for section {stored} rejected: {reason}",
                    payload,
                    reviewer,
                    driver=driver,
                ),
            },
        )
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "approvals.json")])


def op_pending(run: str) -> dict:
    """List decision gates awaiting a human, from persisted artifacts only
    (D-12, D-13): each pdf/calibration proposal without a token_valid
    pdf_calibration row, and each pdf geometry summary without a token_valid
    pdf_geometry row. A calibration proposal whose exact content was refused
    (WR-03) reports action re-propose, never a second approve/reject; geometry
    items advertise approve only — there is no geometry reject (WR-04).
    verify_sources runs FIRST — a locked run reports the lock and never a
    pending list. No new state store; status paused (exit 2) when items await a
    decision, ok when none."""
    try:
        target = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(target)
    except FileNotFoundError:
        return envelope("error", errors=[f"no such run: {target}"])
    if status != "active":
        lock = (json.loads((target / "run.json").read_text(encoding="utf-8"))).get(
            "lock"
        ) or {}
        detail = str(lock.get("reason") or "unknown reason")
        if lock.get("path"):
            detail += f" ({lock['path']})"
        return envelope("paused", data="locked", errors=[f"run is locked: {detail}"])
    rows = _load_json(target / "approvals.json") or []
    items: list[dict] = []
    cal_dir = target / "pdf" / "calibration"
    if cal_dir.is_dir():
        for path in sorted(cal_dir.glob("*.json")):
            proposal = _load_json(path)
            if not proposal:
                continue
            sid = str(proposal.get("section") or path.stem)
            cal = proposal.get("calibration") or {}
            decided = [
                r
                for r in rows
                if r.get("gate") == "pdf_calibration" and r.get("section") == sid
            ]
            if any(token_valid(r, cal) for r in decided):
                continue  # a currently approved token: nothing pending (D-14)
            if any(r.get("summary_hash") == summary_hash(cal) for r in decided):
                # WR-03/D-04: this exact content was refused — the ledger
                # resolved the proposal. The next step is a NEW proposal, never
                # a second approve/reject of the refused scales.
                action = "re-propose"
            else:
                action = "approve or reject"
            items.append(
                {
                    "gate": "pdf_calibration",
                    "section_id": sid,
                    "artifact": str(path),
                    "action": action,
                }
            )
    summaries = target / "summaries"
    if summaries.is_dir():
        for path in sorted(summaries.glob("*.json")):
            summary = _load_json(path)
            if not summary:
                continue
            sid = str(summary.get("section_id") or path.stem)
            # CAD confirm rows never carry a pdf_geometry gate: only the
            # derived pdf-p<page>- namespace is a decision gate (D-14).
            if not re.match(r"pdf-p\d+-", sid):
                continue
            if not any(
                r.get("gate") == "pdf_geometry"
                and r.get("section") == sid
                and token_valid(r, summary)
                for r in rows
            ):
                # WR-04: there is no pdf_geometry reject path — pending must
                # never advertise one, or an agent would answer a geometry item
                # with the calibration reject op.
                items.append(
                    {
                        "gate": "pdf_geometry",
                        "section_id": sid,
                        "artifact": str(path),
                        "action": "approve",
                    }
                )
    scope = _load_json(target / "culvert" / "scope.json")
    if isinstance(scope, dict):
        for comp in culvert.SCOPE_COMPONENTS:
            block = scope.get(comp)
            if isinstance(block, dict) and block.get("confirmed") is not True:
                # D-04: every unconfirmed component stays a decision item until
                # its own approve — one component's approve never empties this.
                items.append(
                    {
                        "gate": "culvert_scope",
                        "component": comp,
                        "artifact": str(target / "culvert" / "scope.json"),
                        "action": "approve",
                    }
                )
    prop_dir = target / "culvert" / "proposals"
    if prop_dir.is_dir():
        for path in sorted(prop_dir.glob("*.json")):
            proposal = _load_json(path)
            if not proposal:
                continue
            eid = str(proposal.get("evidence_id") or path.stem)
            decided = [
                r
                for r in rows
                if r.get("gate") == "culvert_extract" and r.get("evidence_id") == eid
            ]
            if any(token_valid(r, proposal) for r in decided):
                continue  # a currently approved token: nothing pending (D-14)
            if any(r.get("summary_hash") == summary_hash(proposal) for r in decided):
                # this exact content was refused — the ledger resolved the
                # proposal; the next step is a NEW proposal, never a second
                # approve/reject of the refused content (D-04).
                action = "re-propose"
            else:
                action = "approve or reject"
            items.append(
                {
                    "gate": "culvert_extract",
                    "evidence_id": eid,
                    "artifact": str(path),
                    "action": action,
                }
            )
    grids_dir = target / "culvert" / "grids"
    if grids_dir.is_dir():
        for path in sorted(grids_dir.glob("*.json")):
            grid = _load_json(path)
            if not grid:
                continue
            gid = str(grid.get("grid_id") or path.stem)
            decided = [
                r
                for r in rows
                if r.get("gate") == "culvert_extract" and r.get("evidence_id") == gid
            ]
            if any(token_valid(r, grid) for r in decided):
                continue  # a currently approved token: nothing pending (D-14)
            if str(grid.get("status") or "") == "pending" or any(
                r.get("summary_hash") == summary_hash(grid) for r in decided
            ):
                # PDF-05: an unclear structure can never be approved — the next
                # step is editing the region and re-proposing, never a second
                # approve of refused content (D-04).
                action = "re-propose"
            else:
                action = "approve"
            items.append(
                {
                    "gate": "culvert_extract",
                    "evidence_id": gid,
                    "artifact": str(path),
                    "action": action,
                }
            )
    conventions_dir = target / "culvert" / "conventions"
    if conventions_dir.is_dir():
        for path in sorted(conventions_dir.glob("*.json")):
            conv = _load_json(path)
            if not conv:
                continue
            rid = str(conv.get("region_id") or path.stem)
            decided = [
                r
                for r in rows
                if r.get("gate") == "culvert_convention"
                and str(r.get("region_id") or "") == rid
            ]
            if any(token_valid(r, conv) for r in decided):
                continue  # a currently approved convention: nothing pending (D-14)
            items.append(
                {
                    "gate": "culvert_convention",
                    "region_id": rid,
                    "artifact": str(path),
                    "action": "approve",
                }
            )
    # Phase 11 (D-13/D-16): a rule table and a line group are their own content
    # hashes — a kg/m edit never stales the rounding row, and approving one scope
    # leaves the other groups pending.
    rules_dir = target / "culvert" / "rules"
    if rules_dir.is_dir():
        for path in sorted(rules_dir.glob("*.json")):
            rule = _load_json(path)
            if not rule:
                continue
            kind = str(rule.get("kind") or path.stem)
            decided = [
                r
                for r in rows
                if r.get("gate") == "culvert_rule" and str(r.get("kind") or "") == kind
            ]
            if any(token_valid(r, rule) for r in decided):
                continue  # a currently approved rule table: nothing pending
            items.append(
                {
                    "gate": "culvert_rule",
                    "kind": kind,
                    "artifact": str(path),
                    "action": "approve",
                }
            )
    takeoff_lines = _load_json(target / "culvert" / "takeoff" / "lines.json")
    if isinstance(takeoff_lines, dict):
        for group in takeoff_lines.get("groups") or []:
            scope_id = str(group.get("scope_id") or "")
            decided = [
                r
                for r in rows
                if r.get("gate") == "culvert_takeoff"
                and str(r.get("scope_id") or "") == scope_id
            ]
            if any(token_valid(r, group) for r in decided):
                continue  # an approved scope: the other groups stay pending (D-16)
            items.append(
                {
                    "gate": "culvert_takeoff",
                    "scope_id": scope_id,
                    "artifact": str(target / "culvert" / "takeoff" / "lines.json"),
                    "action": "approve",
                }
            )
    # Phase 12 (D-04/D-16): a reconciliation group awaits the engineer's keep
    # until a culvert_reconcile row matches its slice of rows.json.
    reconcile = _load_json(target / "culvert" / "reconcile" / "rows.json")
    if isinstance(reconcile, dict):
        artifact = str(target / "culvert" / "reconcile" / "rows.json")
        for group_id, members in culvert_reconcile.group_slices(
            reconcile.get("rows") or []
        ).items():
            payload = culvert_reconcile.group_payload(group_id, members)
            decided = [
                r
                for r in rows
                if r.get("gate") == "culvert_reconcile"
                and str(r.get("group_id") or "") == group_id
            ]
            if any(token_valid(r, payload) for r in decided):
                continue  # a kept group: the other groups stay pending (D-16)
            items.append(
                {
                    "gate": "culvert_reconcile",
                    "group_id": group_id,
                    "artifact": artifact,
                    "action": "keep",
                }
            )
    issues_path = target / "culvert" / "issues.json"
    if issues_path.exists():
        issues = _load_json(issues_path)
        if isinstance(issues, dict):
            for item in issues.get("groups") or []:
                # ING-08/D-12: one work item per cause listing every affected
                # cell; a supplement edit re-groups the queue, so a listed
                # cause is still open and no single approval empties it.
                items.append(
                    {
                        "gate": "culvert_extract",
                        "cause": str(item.get("cause") or ""),
                        "cells": [
                            str(c.get("id") or "") for c in item.get("cells") or []
                        ],
                        "artifact": str(issues_path),
                        "action": "approve or reject",
                    }
                )
    return envelope(
        "paused" if items else "ok", data={"pending_count": len(items), "pending": items}
    )


# ---------------------------------------------------------------------------
# culvert evidence (Phase 09, ING-07, MAP-05, MAP-06): one core for the CLI
# culvert subcommand and the MCP culvert_* tools. A proposal op never appends
# approvals.json (D-11); the culvert_extract gate rides the checkpoint and the
# approve/reject ops write append-only rows (MAP-06). Culvert numbers never
# touch the nền calibration/tim/AEA helpers (PDF-06, D-13).
# ---------------------------------------------------------------------------


def op_culvert_inventory(run: str, source) -> dict:
    """Classify every page of a recorded PDF source into run/culvert/pages.json
    (PDF-02): vector_text/vector_path/image_table/mixed/image_or_scan/empty,
    ocr_needed flags, raw identity labels, and one region record per BOQ
    raster. Image tables are never reported as read (T-09-05); the source is
    never saved and run/pdf/ is untouched."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        inventory = culvert.inventory_pages(run_dir, _run_input(run_dir, source))
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data=inventory,
        artifacts=[str(run_dir / "culvert" / "pages.json")],
    )


def op_culvert_scope_propose(run: str) -> dict:
    """Propose the culvert scope (PDF-03, D-01, D-02): PDF page items plus one
    item per recorded xlsx/xlsm sheet, grouped by component as a PROPOSAL only.
    Foreign/leftover identity (DG122 marks, 2x2x2 sheet headers) stays visible
    in suspect[]; nothing is confirmed here — filename, page-count and
    sheet-count never pre-fill include_ids (D-01). A proposal op: never appends
    approvals.json (D-11); the culvert_scope gate rides the checkpoint."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        scope = culvert.propose_scope(run_dir)
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    components = culvert.SCOPE_COMPONENTS
    item_count = sum(len(scope[c].get("items") or []) for c in components)
    triple = _proposal_triple(
        scope,
        f"culvert scope proposal: {item_count} item(s) across components, "
        f"{len(scope.get('suspect') or [])} suspect; nothing confirmed (D-01)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "scope.json")],
        checkpoints=[{"gate": "culvert_scope", "action": "approve", **triple}],
    )


def op_culvert_scope_approve(
    run: str,
    reviewer=None,
    component: str | None = None,
    include_ids=None,
    exclude_ids=None,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Confirm ONE culvert scope component (D-04): the official reviewer gate
    runs first, then only that component's confirmed/include_ids/exclude_ids
    are rewritten and the culvert_scope token hashes that component's slice of
    scope.json — every other component stays unconfirmed with its pending
    lists, and the run is never marked complete by one approve (D-04)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not component:
        return envelope(
            "error",
            errors=[
                "--component is required with --approve-scope; components: "
                + ", ".join(culvert.SCOPE_COMPONENTS)
            ],
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    ids = include_ids if isinstance(include_ids, list) else (_lobe_ids(include_ids) or [])
    excl = exclude_ids if isinstance(exclude_ids, list) else (_lobe_ids(exclude_ids) or [])
    try:
        # WR-01: an official decision hash-guards the recorded sources first.
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        token = culvert.approve_scope_component(
            run_dir,
            component,
            ids,
            excl,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    try:
        write_approvals(run_dir, token)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "culvert" / "scope.json"), str(run_dir / "approvals.json")])


def op_culvert_propose(
    run: str, source=None, page: int = 0, rect=None, driver: str = "cli", region_id=None
) -> dict:
    """Propose culvert evidence fields from vector PDF words (D-03): raw token
    plus Decimal string, locator in unrotated mediabox space, nothing approved.
    verify_sources runs first — a locked run refuses here (ING-07). One of rect
    or region_id is required: a region_id loads the KEPT region's stored
    rect_unrotated and any other status is refused (D-03); proposals then carry
    the D-07 cluster_id/preview_png context."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        records = culvert.propose_fields(
            run_dir,
            _run_input(run_dir, source) if source is not None else None,
            page,
            _pdf_rect(rect) if rect is not None else None,
            region_id=region_id,
        )
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    artifacts = [
        str(run_dir / "culvert" / "proposals" / f"{r['evidence_id']}.json")
        for r in records
    ]
    if region_id not in (None, ""):
        artifacts.append(
            str(run_dir / "culvert" / "regions" / f"{region_id}.cluster.json")
        )
    if not records:
        return envelope("ok", data={"evidence_ids": []}, artifacts=artifacts)
    first = records[0]
    triple = _proposal_triple(
        first,
        f"culvert field proposal {first['evidence_id']}: raw={first['raw']!r}",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=artifacts,
        checkpoints=[
            {
                "gate": "culvert_extract",
                "action": "approve",
                "evidence_id": first["evidence_id"],
                **triple,
            }
        ],
    )


# ---------------------------------------------------------------------------
# Phase 10 OCR (PDF-07, PDF-08, D-09..D-11): the live diagnostic and the kept-
# region scan op. Scan ops NEVER install anything and never leave the machine
# (D-09, T-10-02); a missing OCR runtime is a named error envelope, never ok
# with an empty evidence list (Pitfall 4).
# ---------------------------------------------------------------------------


def op_ocr_status(tessdata_dir=None) -> dict:
    """Live OCR capability diagnostic (PDF-08, D-09): engine, pymupdf version,
    resolved tessdata dir, vie/eng language file presence and a smoke OCR only
    when both language files exist. NOT run-scoped: every call observes the
    machine now — missing components are data.missing with status ok, never a
    cached 'not installed' note and never a confidence field (D-05, Pitfall 5)."""
    try:
        status = ocrimg.ocr_status(tessdata_dir)
    except (OcrError, OSError, RuntimeError, ValueError, TypeError) as e:
        return _error_envelope(e)
    return envelope("ok", data=status)


def op_ocr_setup(confirm: bool = False, tessdata_dir=None) -> dict:
    """Permissioned per-user tessdata install support (PDF-08, D-09..D-12), NOT
    run-scoped and NEVER reachable from a scan op (D-09, T-10-02). confirm=False
    is the dry-run: status ok with the planned dest, the two official
    tessdata_fast URLs, dest paths and an ocr_setup checkpoint asking for
    permission — no network call, nothing written. confirm=True downloads ONLY
    vie.traineddata and eng.traineddata into the per-user dest, records
    url/tag/size/sha256/checked_at in ocr.json beside it and re-runs ocr_status;
    the success envelope carries the ocr_trial checkpoint inviting a small
    region trial — never an auto-picked page, file or run (D-12). An unwritable
    dest is a named error that stops (no elevation, no machine-wide fallback,
    D-11). No setx, no subprocess, no drawing bytes leave the machine (D-10)."""
    try:
        data = ocrimg.ocr_setup(confirm=confirm, tessdata_dir=tessdata_dir)
    except (OcrError, OSError, RuntimeError, ValueError, TypeError) as e:
        return _error_envelope(e)
    if not confirm:
        return envelope(
            "ok",
            data=data,
            checkpoints=[
                {
                    "gate": "ocr_setup",
                    "action": "confirm",
                    "what": (
                        "download vie.traineddata and eng.traineddata from the "
                        "official tesseract-ocr/tessdata_fast URLs into the "
                        "per-user dest (no admin, no setx)"
                    ),
                    "resume": "re-run with confirm=true after permission (D-09)",
                }
            ],
        )
    return envelope(
        "ok",
        data=data,
        checkpoints=[
            {
                "gate": "ocr_trial",
                "action": "pick a small kept region and run culvert --ocr-propose",
                "resume": "the engineer picks the region; nothing is auto-started (D-12)",
            }
        ],
    )


def _ocr_region_artifacts(run_dir: Path, region_id) -> list[str]:
    """Existing run/culvert/ocr/ artifacts of one region (D-03): the original
    and light-processed clip PNGs, the ops sidecar and a switch record when
    present, listed beside the proposals — never proposals/*.json only. No
    glob metacharacter can widen the match (plain prefix scan)."""
    rid = str(region_id or "")
    base = Path(run_dir) / "culvert" / "ocr"
    if not rid or not base.is_dir():
        return []
    prefix = f"{rid}."
    return [str(p) for p in sorted(base.iterdir()) if p.name.startswith(prefix)]


def op_culvert_ocr_propose(
    run: str,
    region_id,
    tessdata_dir=None,
    dpi=None,
    light: bool = True,
    driver: str = "cli",
) -> dict:
    """Propose culvert OCR label fields from a KEPT region (PDF-07): one
    proposal per recognised word with method ocr, the observed readings and
    the locator.ocr transform chain; approve rides the existing
    culvert_extract gate (D-08). light defaults to the D-01 always-on single
    light pass: exactly one processed-copy pass 2 with recorded ops plus the
    closed uncertainty reasons, and the original/processed clip pair under
    run/culvert/ocr/ listed on artifacts (D-03) — never a loop, never a
    deskew. verify_sources runs first (ING-07); require_ocr runs inside
    propose_fields_ocr so a missing runtime is a named error envelope — never
    ok with an empty evidence list (PDF-08); the region's existing ocr/
    side-by-side artifacts are still listed beside the error so the engineer
    can look at the clips. Empty words after a successful OCR run stay ok with
    an empty list. The op never installs anything (D-09)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not region_id:
        return envelope("error", errors=["--region-id is required with --ocr-propose (D-03)"])
    previews = _ocr_region_artifacts(run_dir, region_id)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        records = culvert.propose_fields_ocr(
            run_dir,
            str(region_id),
            tessdata_dir=tessdata_dir,
            dpi=dpi,
            light=light,
        )
    except (CulvertError, PdfImgError, OcrError) as e:
        env = _error_envelope(e)
        env["artifacts"] = previews
        return env
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)], artifacts=previews)
    # D-03: re-collect AFTER the producer — write_region_previews just wrote
    # the clips, so the first ok envelope lists them (the before-producer
    # collection stays on the except branches only; no paths are invented).
    previews = _ocr_region_artifacts(run_dir, region_id)
    artifacts = [
        str(run_dir / "culvert" / "proposals" / f"{r['evidence_id']}.json")
        for r in records
    ] + previews
    if not records:
        return envelope("ok", data={"evidence_ids": []}, artifacts=artifacts)
    first = records[0]
    triple = _proposal_triple(
        first,
        f"culvert OCR field proposal {first['evidence_id']}: method=ocr "
        f"raw={first['raw']!r} (PDF-07, D-05; approve via culvert_extract)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=artifacts,
        checkpoints=[
            {
                "gate": "culvert_extract",
                "action": "approve",
                "evidence_id": first["evidence_id"],
                **triple,
            }
        ],
    )


def op_culvert_ocr_switch_propose(run: str, region_id, driver: str = "cli") -> dict:
    """D-04 ask-first vector->OCR switch (PDF-09, T-10-D04): read the VECTOR
    words of a KEPT region; mojibake words (chr(0xFFFD), the inventory
    text_encoding raw_unconfirmed case) produce run/culvert/ocr/
    {region_id}.switch.json (method_from vector, method_to ocr) and a
    checkpoint pointing at `kcs culvert --ocr-propose` — the tool ASKS and
    waits. No OCR runs here, no proposal with method ocr is written by this
    op, nothing is approved (no write_approvals) and this is NOT a new
    approve gate (D-04); inventory_pages and propose_fields stay vector-only."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not region_id:
        return envelope("error", errors=["--region-id is required with --ocr-switch (D-04)"])
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        record = culvert.propose_ocr_switch(run_dir, str(region_id))
    except (CulvertError, PdfImgError, OcrError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    needed = record["status"] == "proposed"
    triple = _proposal_triple(
        record,
        f"culvert OCR switch proposal {record['region_id']}: vector -> ocr, "
        f"{len(record.get('words') or [])} mojibake word(s); next action: run "
        "kcs culvert --ocr-propose (D-04 ask-first, no auto fallback)",
    )
    return envelope(
        "ok",
        data={**triple, "needed": needed},
        artifacts=[record["switch_json"]] if record.get("switch_json") else [],
        checkpoints=[
            {
                "gate": "culvert_ocr_switch",
                "action": "run culvert --ocr-propose",
                "region_id": record["region_id"],
                "needed": needed,
                **triple,
            }
        ],
    )


def op_culvert_region_propose(
    run: str, source, page: int, rect, region_id=None, driver: str = "cli"
) -> dict:
    """Propose one culvert region (D-03, D-07): the caller rect is render
    space, stored as rect_render and derotated as rect_unrotated beside a
    preview PNG under run/culvert/regions; a whole-page rect stays pending with
    its D-03 basis. A proposal op: never appends approvals.json (D-11); the
    region decision rides the checkpoint (keep/drop, D-03)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        region = culvert.propose_region(
            run_dir, _run_input(run_dir, source), page, _pdf_rect(rect), region_id=region_id
        )
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        region,
        f"culvert region proposal {region['region_id']}: status "
        f"{region['status']} (keep/drop before extract, D-03)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[
            str(run_dir / "culvert" / "regions" / f"{region['region_id']}.json"),
            str(region.get("preview_png")),
        ],
        checkpoints=[
            {
                "gate": "culvert_region",
                "action": "decide",
                "region_id": region["region_id"],
                **triple,
            }
        ],
    )


def op_culvert_region_decide(run: str, region_id, decision: str) -> dict:
    """Write one region decision keep/drop (D-03): keep is granted only from
    proposed, drop from proposed/pending/kept; a locked run refuses here and an
    unknown id errors naming the candidate regions. No approvals.json row: the
    region status itself is the gate on extract via region_id."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not region_id:
        return envelope(
            "error",
            errors=["--region-id is required with --keep-region/--drop-region (D-03)"],
        )
    if str(decision) not in ("keep", "drop"):
        return envelope("error", errors=["decision must be keep or drop (D-03)"])
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        region = culvert.decide_region(run_dir, str(region_id), str(decision))
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data=region,
        artifacts=[str(run_dir / "culvert" / "regions" / f"{region['region_id']}.json")],
    )


def op_culvert_grid_propose(run: str, region_id, driver: str = "cli") -> dict:
    """Propose one vector table grid from a kept culvert region (PDF-05, D-05):
    find_tables clipped to the region's unrotated rect proposes row/col cells
    with per-cell locators plus the title/unit rows; unclear structure (no
    table, or a page-frame/title-block table) stays status pending and cannot
    be extract-approved. A proposal op: never appends approvals.json (D-11);
    the culvert_extract gate rides the checkpoint for a proposed grid."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        grid = culvert.propose_grid(run_dir, str(region_id) if region_id else "")
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        grid,
        f"culvert grid proposal {grid['grid_id']}: status {grid['status']}, "
        f"{len(grid.get('cells') or [])} cell(s) (PDF-05, D-05)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "grids" / f"{grid['grid_id']}.json")],
        checkpoints=[
            {
                "gate": "culvert_extract",
                "action": "approve" if grid["status"] == "proposed" else "re-propose",
                "evidence_id": grid["grid_id"],
                **triple,
            }
        ],
    )


def op_culvert_ocr_grid_propose(
    run: str, region_id, tessdata_dir=None, dpi=None, driver: str = "cli"
) -> dict:
    """Propose one OCR table grid from a kept culvert region (PDF-07, D-05):
    the pass-1 words are grouped into rows/cols on the Phase 09 grid store with
    method ocr, required per-cell uncertainty from the ONE D-01 light pass and
    an extractor_original snapshot of ALL cells (T-10-04); holes stay empty
    (D-05) and a >=90-percent mediabox grouping stays pending (PDF-05). A
    proposal op: never appends approvals.json (D-11); the existing
    culvert_extract gate rides the checkpoint (D-08). verify_sources runs first
    (ING-07); require_ocr runs inside propose_grid_ocr so a missing runtime is
    a named error envelope — never ok with an empty grid (PDF-08, Pitfall 4);
    the region's original/processed clip pair is still listed beside the error
    when it exists. find_tables is never called on the raster (PDF-07)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not region_id:
        return envelope("error", errors=["--region-id is required with --ocr-grid (D-03)"])
    previews = _ocr_region_artifacts(run_dir, region_id)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        grid = culvert.propose_grid_ocr(
            run_dir, str(region_id), tessdata_dir=tessdata_dir, dpi=dpi
        )
    except (CulvertError, PdfImgError, OcrError) as e:
        env = _error_envelope(e)
        env["artifacts"] = previews
        return env
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)], artifacts=previews)
    # D-03: re-collect AFTER the producer — write_region_previews just wrote
    # the clips, so the first ok envelope lists them (the before-producer
    # collection stays on the except branches only; no paths are invented).
    previews = _ocr_region_artifacts(run_dir, region_id)
    triple = _proposal_triple(
        grid,
        f"culvert OCR grid proposal {grid['grid_id']}: method=ocr, status "
        f"{grid['status']}, {len(grid.get('cells') or [])} cell(s) (PDF-07, D-05; "
        "approve via culvert_extract)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[
            str(run_dir / "culvert" / "grids" / f"{grid['grid_id']}.json")
        ] + previews,
        checkpoints=[
            {
                "gate": "culvert_extract",
                "action": "approve" if grid["status"] == "proposed" else "re-propose",
                "evidence_id": grid["grid_id"],
                **triple,
            }
        ],
    )


def op_culvert_extract_approve(
    run: str,
    evidence_id,
    reviewer=None,
    field_ids=None,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Approve one culvert extract proposal (MAP-05, D-14): the official
    reviewer gate runs first, then field_ids must be a non-empty subset of the
    evidence's field ids — unknown ids error naming candidates and omitted
    fields stay unapproved (D-14); the row records exactly the named list and
    nothing is written onto the record. One approve path per evidence kind
    (D-16): a pdf proposal (its own evidence_id), a grid (cell ids, PDF-05) or
    an xlsx cell record (its own id). The token is append-only (MAP-06)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not evidence_id:
        return envelope("error", errors=["--evidence-id is required with --approve-extract"])
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    ids = field_ids if isinstance(field_ids, list) else _lobe_ids(field_ids)
    if not ids:
        return envelope(
            "error",
            errors=["--field-ids is required with --approve-extract (D-14 explicit field list)"],
        )
    try:
        record, kind, _path = culvert.load_evidence(run_dir, str(evidence_id))
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    if kind == "grid" and str(record.get("status") or "") == "pending":
        return envelope(
            "error",
            errors=[
                f"grid {evidence_id} status is pending; unclear structure "
                "waits and cannot be extract-approved (PDF-05)"
            ],
        )
    allowed = culvert.evidence_field_ids(record, kind)
    unknown = [str(i) for i in ids if str(i) not in allowed]
    if unknown:
        return envelope(
            "error",
            errors=[
                f"unknown field ids: {', '.join(unknown)}; proposed fields: "
                + ", ".join(str(a) for a in allowed)
                + " (D-14)"
            ],
        )
    try:
        write_approvals(
            run_dir,
            culvert._culvert_token(
                str(evidence_id),
                record,
                "culvert_extract",
                reviewer,
                driver,
                field_ids=[str(i) for i in ids],
                human_evidence=human_evidence,
            ),
        )
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "approvals.json")])


def op_culvert_reject(
    run: str,
    evidence_id,
    reason: str | None = None,
    reviewer=None,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Record a culvert extract refusal as an append-only approvals.json row
    (MAP-05, D-04): reviewer gate and reason required, provenance splatted at
    row level, the proposal itself unchanged."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not evidence_id:
        return envelope("error", errors=["--evidence-id is required with --reject"])
    if not reason:
        return envelope("error", errors=["--reason is required with --reject"])
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        record = culvert.load_proposal(run_dir, evidence_id)
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    try:
        write_approvals(
            run_dir,
            culvert._culvert_token(
                evidence_id,
                record,
                "culvert_extract",
                reviewer,
                driver,
                approved=False,
                reason=reason,
                human_evidence=human_evidence,
            ),
        )
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "approvals.json")])


def op_culvert_edit(run: str, evidence_id, patches, driver: str = "cli") -> dict:
    """Rewrite one proposal in place (value/raw/status/conflict_group), apply
    the D-09 human_supplement patch to one per-cell xlsx record by id, or — when
    patches is a LIST of {id, op, payload} — run the D-15 batch edit: every id
    is validated before anything is applied, a before/after preview rides the
    envelope, the artifact is rewritten so prior tokens go stale and no ledger
    row is appended (edit is not an approve, MAP-06). A cell supplement
    refreshes the issue queue and the group stays waiting — sibling cells of the
    same cause are not approved by it (D-12)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not evidence_id:
        return envelope("error", errors=["--evidence-id is required with --edit"])
    try:
        parsed = _json_arg(patches)
        if isinstance(parsed, list):
            batch = culvert.apply_batch_edits(run_dir, str(evidence_id), parsed)
            triple = _proposal_triple(
                batch,
                f"culvert batch edit on {evidence_id}: {len(batch['preview'])} "
                "patch(es) applied with before/after preview; re-approve before "
                "use (D-15, MAP-06)",
            )
            return envelope("ok", data=triple, artifacts=[batch["artifact"]])
        record = culvert.edit_fields(run_dir, evidence_id, parsed)
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
        return envelope("error", errors=[str(e)])
    cell_artifact = record.pop("artifact", None) if isinstance(record, dict) else None
    if cell_artifact:
        triple = _proposal_triple(
            record,
            f"culvert cell {evidence_id} supplemented (D-09); the cause group stays "
            "waiting until every cell resolves (D-12)",
        )
        return envelope(
            "ok",
            data=triple,
            artifacts=[cell_artifact, str(run_dir / "culvert" / "issues.json")],
        )
    triple = _proposal_triple(record, f"culvert proposal {evidence_id} edited")
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "proposals" / f"{evidence_id}.json")],
    )


def op_culvert_grid_edit(run: str, grid_id, edits, driver: str = "cli") -> dict:
    """Apply D-06 structure edits (split/merge/reassign) to one stored grid:
    the grid JSON is rewritten — a new hash stale-dates any prior extract token
    (MAP-06) — no ledger row is appended, no empty cell is filled and the
    source PDF is never touched (T-09-02). A pending grid is refused: its only
    fix is a smaller region re-proposal (PDF-05)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        grid = culvert.edit_grid(
            run_dir, str(grid_id) if grid_id else "", _json_arg(edits)
        )
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        grid,
        f"culvert grid {grid['grid_id']} edited (D-06); re-approve before use (MAP-06)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[
            str(run_dir / "culvert" / "grids" / f"{grid['grid_id']}.json")
        ],
    )


def op_culvert_convention_propose(run: str, region_id) -> dict:
    """Propose the per-region/column convention table (PDF-06, D-13) for one
    culvert evidence record (a pdf proposal, a grid or an xlsx cell): one
    column per table column with unit in {mm, m, unknown}, decimal/grouping
    marks, a diameter symbol, a count flag and raw -> PROPOSED interpretation
    examples. Nothing is auto-applied; a proposal op never appends
    approvals.json (D-11) and the culvert_convention gate rides the
    checkpoint."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not region_id:
        return envelope(
            "error",
            errors=["--evidence-id is required with --propose-convention (D-13 region)"],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        conv = culvert.propose_conventions(run_dir, str(region_id))
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        conv,
        f"culvert convention proposal for region {region_id}: "
        f"{len(conv.get('columns') or [])} column(s) proposed, nothing auto-applied "
        "(PDF-06, D-13)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "conventions" / f"{region_id}.json")],
        checkpoints=[
            {
                "gate": "culvert_convention",
                "action": "approve",
                "region_id": str(region_id),
                **triple,
            }
        ],
    )


def op_culvert_convention_approve(
    run: str,
    region_id,
    reviewer=None,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Confirm one culvert convention table (PDF-06, D-13): the official
    reviewer gate runs first, then the culvert_convention token hashes the
    STORED table (approve rewrites nothing, MAP-06). Confirming conventions
    approves no value — no culvert_extract and no culvert_operand row is
    written here."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not region_id:
        return envelope(
            "error",
            errors=["--evidence-id is required with --approve-convention (D-13 region)"],
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        token = culvert.approve_conventions(
            run_dir,
            str(region_id),
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    try:
        write_approvals(run_dir, token)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        artifacts=[
            str(run_dir / "culvert" / "conventions" / f"{region_id}.json"),
            str(run_dir / "approvals.json"),
        ],
    )


def op_culvert_operand_approve(
    run: str,
    evidence_id,
    reviewer=None,
    field_ids=None,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Approve named fields of one extract-confirmed evidence as operand-eligible
    (PDF-06, D-13, D-14, D-16): the official reviewer gate runs first, then a
    token_valid culvert_convention row must cover the region (units are
    confirmed before any number becomes an operand and a missing convention is
    an error naming it), every requested field must already be extract-confirmed
    (an unlisted field is never covered retroactively, D-14), and a
    conflict_group that still disagrees refuses the approve while both values
    stay stored (D-16). The culvert_operand token hashes
    {evidence, convention, field_ids} — distinct from culvert:extract and
    areas:confirm (T-09-07) — and Phase 11 consumes the persisted operand view
    under run/culvert/operands/."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not evidence_id:
        return envelope("error", errors=["--evidence-id is required with --approve-operand"])
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    ids = field_ids if isinstance(field_ids, list) else _lobe_ids(field_ids)
    if not ids:
        return envelope(
            "error",
            errors=["--field-ids is required with --approve-operand (D-14 explicit field list)"],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        record, kind, _path = culvert.load_evidence(run_dir, str(evidence_id))
        conv_path = run_dir / "culvert" / "conventions" / f"{evidence_id}.json"
        if not conv_path.exists():
            return envelope(
                "error",
                errors=[
                    f"no culvert convention table for region {evidence_id}: confirm the "
                    "per-region/column convention before any operand approve "
                    "(PDF-06, D-13)"
                ],
            )
        conv = culvert.load_convention(run_dir, str(evidence_id))
        rows = _load_json(run_dir / "approvals.json") or []
        if not any(
            r.get("gate") == "culvert_convention"
            and str(r.get("region_id") or "") == str(evidence_id)
            and token_valid(r, conv)
            for r in rows
        ):
            return envelope(
                "error",
                errors=[
                    f"region {evidence_id} has no token_valid culvert_convention row: "
                    "confirm the convention table before any operand approve "
                    "(PDF-06, D-13)"
                ],
            )
        allowed = culvert.evidence_field_ids(record, kind)
        unknown = [str(i) for i in ids if str(i) not in allowed]
        if unknown:
            return envelope(
                "error",
                errors=[
                    f"unknown field ids: {', '.join(unknown)}; fields: "
                    + (", ".join(allowed) or "none")
                    + " (D-14)"
                ],
            )
        confirmed = culvert.extract_confirmed_fields(run_dir, str(evidence_id), record)
        missing = [str(i) for i in ids if str(i) not in confirmed]
        if missing:
            return envelope(
                "error",
                errors=[
                    "field(s) not extract-confirmed: "
                    + ", ".join(missing)
                    + "; approve the extract first (D-14, D-16)"
                ],
            )
        group = record.get("conflict_group")
        if group:
            state = culvert.conflict_state(run_dir, str(group))
            if state["disagrees"]:
                return envelope(
                    "error",
                    errors=[
                        f"conflict_group {group} still disagrees: "
                        + "; ".join(state["reasons"])
                        + " - operand approval refused, both values stay stored (D-16)"
                    ],
                )
        view = culvert.operand_view(
            run_dir, str(evidence_id), field_ids=[str(i) for i in ids]
        )
        view_path = culvert.write_operand_view(run_dir, view)
        write_approvals(
            run_dir,
            culvert._operand_token(
                str(evidence_id),
                view,
                reviewer,
                driver,
                human_evidence=human_evidence,
            ),
        )
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        artifacts=[str(view_path), str(run_dir / "approvals.json")],
    )


# ---------------------------------------------------------------------------
# culvert takeoff (Phase 11, CUL-01/CUL-07/CUL-08, D-01/D-13/D-14/D-15/D-16):
# named formulas over approved operands plus content-hashed rule and line-group
# gates. A propose or edit op never appends approvals.json (D-11); a preview
# without a token_valid rounding rule writes no culvert_takeoff row (D-14); a
# listed exclusion is a state with a locator, never a quantity (CUL-08). One op
# per action for CLI and MCP.
# ---------------------------------------------------------------------------


def _takeoff_json(value, label: str):
    """A caller JSON string/list from either driver as (value, error_envelope).
    None stays None and a list passes through; a malformed JSON string refuses
    with the five-key error envelope instead of leaking a partial parse (RUN-01)."""
    if not isinstance(value, str):
        return value, None
    try:
        return json.loads(value), None
    except ValueError as e:
        return None, envelope("error", errors=[f"{label} must be valid JSON: {e}"])


def op_culvert_takeoff_propose(run: str, bindings=None) -> dict:
    """Propose the takeoff line groups (CUL-01, D-01, D-02): every group names one
    of the closed FORMULAS and one binding per parameter role, so a cached workbook
    total can never stand in for a formula. Nothing is approved here (D-11); each
    group rides its own culvert_takeoff checkpoint keyed by scope_id (D-16)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    parsed, parse_error = _takeoff_json(bindings, "--bindings")
    if parse_error is not None:
        return parse_error
    if not parsed:
        return envelope(
            "error",
            errors=[
                "--bindings JSON is required with --takeoff-propose: a list of "
                "{scope_id, material, component, formula, roles} groups (CUL-01, D-01)"
            ],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        payload = takeoff.propose_lines(run_dir, parsed)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        payload,
        (
            f"culvert takeoff proposal: {len(payload['groups'])} line group(s), "
            "nothing approved (D-01)"
        ),
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "takeoff" / "lines.json")],
        checkpoints=[
            {
                "gate": "culvert_takeoff",
                "scope_id": group["scope_id"],
                "action": "approve",
                "summary": (
                    f"line group {group['scope_id']} ({group['material']} "
                    f"{group['component']}): formula {group['formula']}, "
                    f"{len(group['roles'])} role(s) (D-16)"
                ),
                "canonical_payload": group,
                "payload_hash": summary_hash(group),
            }
            for group in payload["groups"]
        ],
    )


def op_culvert_takeoff_compute(run: str) -> dict:
    """Compute the takeoff lines over approved operands (CUL-01, CUL-07): the
    displayed value comes from the token_valid per-unit rounding row only, and
    while that rule is still pending every computable line is shown as a
    full-precision Decimal string flagged chưa chốt with no final total
    (D-14). Missing operands stay a named state, never a 0 (CUL-05)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        results = takeoff.compute(run_dir)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        results,
        (
            f"culvert takeoff compute: {len(results['lines'])} line(s), status "
            f"{results['status']}"
            + (
                "; no token_valid rounding rule yet, values stay unrounded (D-14)"
                if results["chua_chot"]
                else ""
            )
        ),
    )
    checkpoints = []
    if results["chua_chot"]:
        checkpoints.append(
            {
                "gate": "culvert_rule",
                "kind": "rounding",
                "action": "approve",
                "artifact": str(run_dir / "culvert" / "rules" / "rounding.json"),
                "summary": (
                    "no token_valid per-unit/per-step rounding table for this run; "
                    "propose and approve one before any final total (D-13, D-14)"
                ),
            }
        )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "takeoff" / "results.json")],
        checkpoints=checkpoints,
    )


def op_culvert_takeoff_approve(
    run: str,
    scope_id,
    reviewer=None,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Approve ONE line group (official, D-16): the reviewer gate runs first, then
    the culvert_takeoff row hashes exactly that persisted group, so a later role,
    formula or rule change stale-dates this scope alone and every other group stays
    pending — one approve never completes the culvert (D-16, MAP-06)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not scope_id:
        return envelope(
            "error",
            errors=["--scope-id is required with --takeoff-approve (D-16 per-scope approval)"],
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        token = takeoff.approve_group(
            run_dir,
            str(scope_id),
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    try:
        write_approvals(run_dir, token)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "approvals.json")])


def op_culvert_takeoff_edit(run: str, patches=None) -> dict:
    """Batch-edit the takeoff line groups (D-15, MAP-06): every patch is validated
    against the persisted groups FIRST, so an unknown scope_id or op refuses the
    whole list and nothing is half-rewritten. A rewritten group no longer matches
    its culvert_takeoff token, which stale-dates that scope alone. No ledger row
    is appended — an edit is not an approval (D-11)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    parsed, parse_error = _takeoff_json(patches, "--patches")
    if parse_error is not None:
        return parse_error
    if not parsed:
        return envelope(
            "error",
            errors=[
                "--patches JSON is required with --takeoff-edit: a list of "
                "{scope_id, op, payload} (D-15)"
            ],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        edited = takeoff.edit_lines(run_dir, parsed)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    scopes = len({str(p["scope_id"]) for p in edited["preview"]})
    triple = _proposal_triple(
        edited,
        (
            f"culvert takeoff edit: {len(edited['preview'])} patch(es) over "
            f"{scopes} line group(s); every group is re-hashed and the untouched "
            "groups keep their token, nothing approved (D-15, MAP-06)"
        ),
    )
    return envelope("ok", data=triple, artifacts=[edited["artifact"]])


def op_culvert_takeoff_exclusions(run: str, items=None) -> dict:
    """List the identities observed in the dossier that are NOT culvert geometry
    (CUL-08, D-16): vữa M100, móng giật cấp C25, a foreign identity or a workbook
    adjustment literal. Each item carries its own status and source locator and
    only the four listing keys are stored, so an exclusion is never a quantity.
    Nothing is approved here (D-11) and compute omits every listed identity."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    parsed, parse_error = _takeoff_json(items, "--items")
    if parse_error is not None:
        return parse_error
    if not parsed:
        return envelope(
            "error",
            errors=[
                "--items JSON is required with --takeoff-exclusions: a list of "
                "{identity, status, locator, note} (CUL-08)"
            ],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        payload = takeoff.propose_exclusions(run_dir, parsed)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        payload,
        (
            f"culvert takeoff exclusions: {len(payload['items'])} identity(ies) "
            "listed out of scope with their locators, none of them summed and "
            "nothing approved (CUL-08, D-16)"
        ),
    )
    return envelope("ok", data=triple, artifacts=[str(takeoff.exclusions_path(run_dir))])


def op_culvert_rule_propose(run: str, kind, rules=None) -> dict:
    """Propose ONE rule table kind (D-07, D-12, D-13, DOC-05): kg/m, conversion,
    rounding or purchase. For rounding or purchase with no caller --rules the
    survey of the persisted run evidence IS the proposal — candidate rounding
    {unit, step, basis, examples} rows with no places and no mode, or candidate
    purchase rows with no basis, waste, stock length or rounding mode; an empty
    survey writes rules [] and the checkpoint asks. A caller rules list is an
    override and is persisted as given. No ledger row (D-11)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not kind:
        return envelope(
            "error",
            errors=[
                "--kind is required with --rule-propose; kinds: "
                + ", ".join(takeoff.RULE_KINDS)
            ],
        )
    parsed, parse_error = _takeoff_json(rules, "--rules")
    if parse_error is not None:
        return parse_error
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        payload = takeoff.propose_rule(run_dir, str(kind), rules=parsed)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    survey = str(kind) in ("rounding", "purchase") and parsed is None
    triple = _proposal_triple(
        payload,
        (
            f"culvert {payload['kind']} rule proposal ({payload['version']}): "
            f"{len(payload['rules'])} row(s)"
            + (
                (
                    "; D-13 survey of persisted evidence, no places or mode selected "
                    "(the engineer decides)"
                    if str(kind) == "rounding"
                    else "; D-07 survey of persisted run evidence, no basis, waste, "
                    "stock length or rounding mode selected (the engineer decides)"
                )
                if survey
                else "; caller-supplied rules, persisted as given (D-13 override)"
            )
        ),
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "rules" / f"{payload['kind']}.json")],
        checkpoints=[
            {
                "gate": "culvert_rule",
                "kind": payload["kind"],
                "action": "approve",
                **triple,
            }
        ],
    )


def op_culvert_rule_discover_kgm(run: str) -> dict:
    """Discover the diameter→kg/m table inside the engineer's document set
    (CUL-05, D-07): the pairs come from the PERSISTED cell records of
    run/culvert/xlsx/*.json, never from a hard-coded standard and never from a
    freshly opened workbook. The result is written to rules/kgm.json as a
    PROPOSAL with the source locator of every paired cell, so this op appends no
    ledger row — the existence of a table in the dossier is never an approval
    (D-11), and approval stays --rule-approve --kind kgm."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        payload = takeoff.discover_kgm(run_dir)
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        payload,
        (
            f"culvert kgm rule discovery ({payload['version']}): "
            f"{len(payload['rules'])} diameter row(s) paired from "
            f"{len(payload['source_locators'])} persisted cell record(s), no "
            "standard weight substituted and nothing approved (CUL-05, D-07)"
            + (
                f"; {len(payload['conflicts'])} diameter(s) carry conflicting "
                "kg/m values and stay unresolved (D-07)"
                if payload["conflicts"]
                else ""
            )
        ),
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "culvert" / "rules" / "kgm.json")],
        checkpoints=[
            {
                "gate": "culvert_rule",
                "kind": "kgm",
                "action": "approve",
                **triple,
            }
        ],
    )


def op_culvert_rule_approve(
    run: str,
    kind,
    reviewer=None,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Approve ONE rule table kind (official, D-07/D-12/D-13): the reviewer gate
    runs first, then the culvert_rule row hashes the stored rules/{kind}.json, so a
    kg/m edit never stale-dates the rounding approval and editing the table
    stale-dates its own row and every dependent line (MAP-06)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not kind:
        return envelope(
            "error",
            errors=[
                "--kind is required with --rule-approve; kinds: "
                + ", ".join(takeoff.RULE_KINDS)
            ],
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        token = takeoff.approve_rule(
            run_dir,
            str(kind),
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    try:
        write_approvals(run_dir, token)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "approvals.json")])


def op_culvert_convention_units(
    run: str, region_id, units, driver: str = "cli"
) -> dict:
    """Record the engineer's UNIT on one stored convention table (D-13, 11-05):
    --units is a JSON list of {column_id, unit} (or one bare unit name for a
    single-column table) and every column_id/unit is validated FIRST against the
    stored table and the closed CONVENTION_UNITS set — an unknown name refuses
    the whole call and writes nothing. The table is rewritten (MAP-06: the
    convention token and every operand view over it go stale) and the
    before/after preview rides the envelope. This is an EDIT: no ledger row is
    appended and no convention is approved here (D-11)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not region_id:
        return envelope(
            "error",
            errors=[
                "--region-id is required with --convention-units (D-13 region)"
            ],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        updated = culvert.set_convention_units(run_dir, str(region_id), units)
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        updated,
        (
            f"culvert convention units for region {region_id}: "
            f"{len(updated['preview'])} column(s) rewritten, "
            + ", ".join(
                f"{p['column_id']} {p['before']}->{p['after']}" for p in updated["preview"]
            )
            + "; the convention token and every operand view over it must be "
            "re-approved (D-13, MAP-06)"
        ),
    )
    return envelope(
        "ok",
        data={**triple, "new": updated["new"], "preview": updated["preview"]},
        artifacts=[updated["artifact"]],
    )


# ---------------------------------------------------------------------------
# Quick 260925-f9a: circular-culvert (cống tròn) raster scan — previews plus a
# volume from human-confirmed rows only. No OCR and no box-culvert takeoff.
# ---------------------------------------------------------------------------


def op_pipe_scan(run: str, source) -> dict:
    """Classify every page of a recorded PDF and export image_or_scan pages as
    preview PNGs under run/culvert/pipe_scan/pages/ (T-pipe-01/T-pipe-02). Page
    points and pixels are evidence; no metre is produced here (D-05)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        data = pipe_scan.scan_raster(run_dir, _run_input(run_dir, source))
    except (PipeScanError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data=data,
        artifacts=[str(run_dir / "culvert" / "pipe_scan" / "inventory.json")],
    )


def op_pipe_rows(run: str, rows_json) -> dict:
    """Store the human-entered rows verbatim (T-pipe-02): a row_id that is a
    path, or a duplicate, writes nothing."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        rows = json.loads(rows_json)
    except (TypeError, ValueError) as e:
        return envelope("error", errors=[f"--rows must be JSON: {e}"])
    try:
        data = pipe_scan.save_rows(run_dir, rows)
    except (PipeScanError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data=data,
        artifacts=[str(run_dir / "culvert" / "pipe_scan" / "rows.json")],
    )


def op_pipe_volume(run: str) -> dict:
    """The Decimal annulus of confirmed rows only, summed into total_m3
    (T-pipe-03). Reads rows.json and opens no PDF; an empty included set gives
    total_m3 null, never zero."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        data = pipe_scan.volume(run_dir)
    except (PipeScanError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data=data,
        artifacts=[str(run_dir / "culvert" / "pipe_scan" / "volume.json")],
    )


def op_pipe_catalog(source, xlsx, root=None) -> dict:
    """Write a title-sheet index inside the explicitly selected workspace.

    Relative sources and outputs are workspace-relative; output must be a new
    contained .xlsx. The MCP adapter has no ambient workspace selection.
    """
    try:
        workspace = workspace_paths.resolve_workspace(root, cwd=Path.cwd())
        source_path = workspace_paths.workspace_input(workspace, source)
        output_path = workspace_paths.workspace_target(workspace, xlsx)
        data = pipe_scan.write_catalog(source_path, output_path)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    except (PipeScanError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", data=data, artifacts=[data["xlsx"]])


def op_pipe_extract_pdf(source, xlsx, evidence, cache, root=None) -> dict:
    """Refuse the superseded OCR-only engineering takeoff; preserve old inputs."""
    return envelope("error", errors=[
        "OCR-only engineering takeoff is disabled: use pipe --prepare-vision for source "
        "images, let AGY read them with its configured cloud model, then pipe --vision-draft "
        "to validate source-linked proposals. No output was written."
    ])


def op_pipe_vision_prepare(source, cache, packet, pages, root=None, dpi=180) -> dict:
    """Prepare source images from cached OCR locators; no engineering inference."""
    from kcs_core.pipe_vision import prepare_vision_packet

    try:
        data = prepare_vision_packet(
            workspace=root, pdf=source, cache=cache, packet=packet, pages=pages, dpi=dpi
        )
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=list(getattr(e, "errors", None) or [str(e)]))
    return envelope(
        "paused", data=data,
        artifacts=[data["packet"], *[str(Path(data["workspace"]) / item["path"]) for item in data["images"]]],
        checkpoints=["AGY must read the actual images; OCR is navigation only. No values or approvals inferred."],
    )


def op_pipe_vision_draft(packet, proposals, xlsx, evidence, root=None) -> dict:
    """Validate host image proposals and export an unapproved ordinary XLSX."""
    from kcs_core.pipe_vision import build_vision_draft

    try:
        data = build_vision_draft(
            workspace=root, packet=packet, proposals=proposals, xlsx=xlsx, evidence=evidence
        )
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=list(getattr(e, "errors", None) or [str(e)]))
    return envelope(
        "paused", data=data, artifacts=[data["xlsx"], data["validation"], data["proposal"]],
        checkpoints=["Image observations remain unapproved; human source/scope/value checks are required."],
    )


def op_pipe_ordering(reference, source, xlsx, root=None, profile=None) -> dict:
    """Import a reference workbook and emit an explicitly unapproved DRAFT."""
    if root is None or not str(root).strip():
        return envelope("error", errors=["an explicit workspace root is required"])
    try:
        workspace = workspace_paths.resolve_workspace(root, cwd=Path.cwd())
        reference_path = workspace_paths.workspace_target(
            workspace, workspace_paths.workspace_input(workspace, reference)
        )
        source_path = workspace_paths.workspace_target(
            workspace, workspace_paths.workspace_input(workspace, source)
        )
        output_path = workspace_paths.workspace_target(workspace, xlsx)
        relative_output = output_path.relative_to(workspace)
        if not relative_output.parts or relative_output.parts[0].casefold() != "out":
            raise workspace_paths.WorkspaceError("ordering draft output must be under the selected workspace out/")
        if not reference_path.is_file() or not source_path.is_file():
            raise workspace_paths.WorkspaceError("reference XLSX and source PDF must exist inside the selected workspace")
        from kcs_core.pipe_ordering import build_ordering_draft

        data = build_ordering_draft(
            reference_path, source_path, output_path, profile=profile
        )
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=list(getattr(e, "errors", None) or [str(e)]))
    return envelope(
        "paused",
        data=data,
        artifacts=[str(output_path)],
        checkpoints=["DRAFT quantities, source claims, profile applicability and engineering approval require human review"],
    )


def op_culvert_xlsx_read(run: str, source, sheet=None) -> dict:
    """Read one recorded culvert XLSX source as per-cell evidence (ING-08,
    D-08): dual-open with openpyxl distinguishes value/formula/cached, the
    Tokenizer lists direct operands, and a missing cache stays the per-cell
    issue no_numeric_cache while neighbouring cells keep reading (no fail-all,
    D-09). Column roles are proposed per sheet from header text only (D-11 —
    the filename is never consulted), and the issue cells are grouped by cause
    into run/culvert/issues.json with every affected cell listed; one
    supplement never approves the group (D-12). verify_sources runs first — a
    locked run refuses here (ING-07). Nothing is saved, recalculated or opened
    through Excel COM (D-10)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        read = culvert.read_xlsx_evidence(run_dir, _run_input(run_dir, source), sheet=sheet)
        roles = []
        for artifact in read["artifacts"]:
            roles.extend(culvert.propose_roles(run_dir, artifact))
        issues = culvert.group_issues(run_dir, read["cells"])
    except (CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    checkpoints = [
        {
            "gate": "culvert_extract",
            "action": "approve or reject",
            "cause": item["cause"],
            "addresses": [f"{c['sheet']}!{c['address']}" for c in item["cells"]],
        }
        for item in issues["groups"]
    ]
    return envelope(
        "ok",
        data={
            "excerpt": "per-cell data excerpt (not an Excel screenshot; D-08)",
            "source": read["source"],
            "sha256": read["sha256"],
            "sheets": read["sheets"],
            "cells": read["cells"],
            "roles": roles,
            "issues": issues["groups"],
            "issue_count": issues["issue_count"],
        },
        artifacts=read["artifacts"] + [str(run_dir / "culvert" / "issues.json")],
        checkpoints=checkpoints,
    )


def op_host_probe(run: str, probe, root=None) -> dict:
    """Record one MCP host elicitation-probe observation verbatim (MAP-07,
    D-02, T-08-01) as runs/<run>/host_probe.json. The host round-trip lives in
    the MCP tool (08-04); this op records ONLY what the caller observed and
    never derives human_confirmed (T-08-01). No CLI driver: the probe measures
    an MCP host capability and a CLI driver has no host to probe — the op stays
    in the shared core for the MCP tool and RUN-02 parity."""
    try:
        run_dir = resolve_run(run, workspace=root)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not isinstance(probe, dict) or str(probe.get("elicitation") or "") not in (
        "accept",
        "decline",
        "cancel",
        "error",
        "not_probed",
    ):
        return envelope(
            "error",
            errors=[
                "probe.elicitation must be one of accept, decline, cancel, "
                "error, not_probed (D-02)"
            ],
        )
    target = run_dir / "host_probe.json"
    try:
        # WR-02: a missing run (verify_sources reads run.json) and any write
        # failure surface as the five-key envelope — status ok on this tool
        # means an observation was recorded, so a crash is never that contract.
        pdfimg.require_run_artifact(run_dir, target)
        target.write_text(
            json.dumps(
                {"at": datetime.now().astimezone().isoformat(), **probe},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except FileNotFoundError:
        return envelope("error", errors=[f"no such run: {run_dir}"])
    except PdfImgError as e:
        return _error_envelope(e)
    except OSError as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(target)])


def op_pdf_paths(run: str, source, page: int, rect) -> dict:
    """Candidate vector paths clipped to a region, persisted under
    run/pdf/paths (D-09); stroke style is evidence, never a role."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        paths = pdfimg.propose_paths(run_dir, _run_input(run_dir, source), page, _pdf_rect(rect))
        target = run_dir / "pdf" / "paths" / f"page-{page}.json"
        pdfimg.require_run_artifact(run_dir, target)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(
                {"page": page, "source": str(source), "paths": paths},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", data={"page": page, "paths": paths}, artifacts=[str(target)])


def op_pdf_geometry_propose(
    run: str,
    source,
    page: int,
    rect,
    picks,
    section: str | None = None,
    station=None,
    edit=None,
    lobes=None,
) -> dict:
    """Normalize picked paths into a CAD-shaped summary proposal (D-13). The
    section id is normalized against --section through
    pdfimg.normalize_pdf_section_id BEFORE any write — a bare canonical is
    accepted and rewritten to the derived pdf-p{page}-{canonical} id, a
    different canonical errors — so a mismatch leaves no partial artifacts
    (D-03, G-07-4). lobes (None, a list or a comma-separated string, G-07-2)
    confirms a subset of the proposal's lobe_candidates onto summary lobes.
    With an edit payload (role plus add/delete/change points) the D-11 edit
    path runs instead: one line is corrected on the persisted summary, the
    overlay is regenerated, and a FRESH geometry approval is required — no
    approval token is written here (D-11)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if edit is not None:
        return _pdf_geometry_edit(run_dir, section, edit)
    try:
        # WR-03: the calibration proposal resolves through resolve_calibration_path
        # BEFORE the station is read, so a bare canonical --section recovers the
        # station it stores (G-07-4).
        proposal = _load_json(pdfimg.resolve_calibration_path(run_dir, section)) if section else None
        if station is None:
            station = (proposal or {}).get("station")
        original = station if isinstance(station, str) else (station or {}).get("original")
        if not original:
            return envelope(
                "error",
                errors=[
                    "--station is required: no station text was proposed for this section "
                    "(a scan has no words); the user must supply one (D-03)"
                ],
            )
        sid, _normalized = pdfimg.normalize_pdf_section_id(page, section, original)
        if proposal is None or section != sid:
            proposal = _load_json(run_dir / "pdf" / "calibration" / f"{sid}.json")
        if not proposal:
            return envelope(
                "error",
                errors=[
                    f"no calibration proposal for section {sid}; run kcs pdf --calibrate "
                    "first (D-14 step 1)"
                ],
            )
        summary = pdfimg.normalize_to_engineering(
            run_dir,
            _run_input(run_dir, source),
            page,
            _pdf_rect(rect),
            proposal["calibration"],
            _json_arg(picks),
            station,
            lobes=_lobe_ids(lobes),
        )
        # D-13: the reviewer sees the picked draft or vector points on the
        # original image BEFORE approving — the overlay renders on every
        # propose, not only on the edit path (T-07-13).
        overlay = pdfimg.render_overlay(
            run_dir,
            Path(summary["source"]),
            page=int(summary.get("page", 0)),
            region=(summary.get("region") or {}).get("rect"),
            calibration=summary.get("calibration") or {},
            picks=summary.get("picks"),
            section_id=summary["section_id"],
        )
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError, InvalidOperation) as e:
        return envelope("error", errors=[str(e)])
    sid = summary["section_id"]
    triple = _proposal_triple(
        summary,
        f"geometry proposal for section {sid} ({len(summary.get('picks', []))} picked lines, "
        f"blocked={summary['blocked']})",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[
            str(run_dir / "summaries" / f"{sid}.json"),
            str(run_dir / "sections.json"),
            str(overlay),
        ],
        checkpoints=[{"gate": "pdf_geometry", "action": "approve", "section_id": sid, **triple}],
    )


def _pdf_geometry_edit(run_dir: Path, section: str | None, edit) -> dict:
    """D-11 edit path of op_pdf_geometry_propose: resolve the payload (role
    plus add/delete/change points) against the named line's current page-space
    points, then hand the final point list to pdfimg.edit_line_points. Indices
    apply to the current points: change first, then delete (descending), then
    add (append). This path never calls write_approvals or geometry_token
    (D-11) — the returned proposal needs a fresh geometry approval."""
    if not section:
        return envelope("error", errors=["--section is required with --edit (D-11)"])
    payload = _json_arg(edit) or {}
    try:
        sid = resolve_pdf_section_id(run_dir, section)  # WR-03: bare canonical resolves
        role = payload.get("role")
        if not role:
            raise PdfImgError(["edit payload needs a named line/role (D-11)"])
        summary = _load_json(run_dir / "summaries" / f"{sid}.json")
        if not summary:
            raise PdfImgError([f"no summary for section {sid}; run kcs pdf --geometry first"])
        target, err = pdfimg.edit_target(summary, role)
        if err:
            raise PdfImgError([err])
        current = next(
            (
                r.get("points") or []
                for r in summary.get("picks") or []
                if r.get("path_id") == target
            ),
            None,
        )
        if current is None:
            raise PdfImgError([f"no pick row for line {target} on section {section}"])
        pts = [[Decimal(str(p[0])), Decimal(str(p[1]))] for p in current]
        for ch in payload.get("change") or []:
            if not (isinstance(ch, list) and len(ch) == 3):
                raise PdfImgError([f"change entries must be [index, x, y]: {ch!r}"])
            i = int(ch[0])
            if not 0 <= i < len(pts):
                raise PdfImgError([f"change index {i} out of range for line {target}"])
            pts[i] = [Decimal(str(ch[1])), Decimal(str(ch[2]))]
        for d in payload.get("delete") or []:
            i = int(d)
            if not 0 <= i < len(pts):
                raise PdfImgError([f"delete index {i} out of range for line {target}"])
        for i in sorted({int(d) for d in payload.get("delete") or []}, reverse=True):
            del pts[i]
        for add in payload.get("add") or []:
            if not (isinstance(add, list) and len(add) == 2):
                raise PdfImgError([f"add entries must be [x, y]: {add!r}"])
            pts.append([Decimal(str(add[0])), Decimal(str(add[1]))])
        if not pts:
            raise PdfImgError([f"edit leaves line {target} with no points (D-11)"])
        new_summary = pdfimg.edit_line_points(run_dir, sid, role, [[p[0], p[1]] for p in pts])
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, ValueError, TypeError, InvalidOperation) as e:
        return envelope("error", errors=[str(e)])
    sid = new_summary["section_id"]
    triple = _proposal_triple(
        new_summary,
        f"geometry edit proposal for section {sid} (line {target}: {len(pts)} "
        f"point(s)); fresh geometry approval required (D-11)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[
            str(run_dir / "summaries" / f"{sid}.json"),
            # WR-06b: the envelope names the section-named overlay edit_line_points
            # rendered — never the page-level file two sections would clobber
            str(new_summary.get("overlay_png")),
        ],
        checkpoints=[
            {"gate": "pdf_geometry", "action": "approve", "section_id": sid, **triple}
        ],
    )


def op_pdf_geometry_approve(
    run: str, section: str | None = None, reviewer=None, driver: str = "cli", lobes=None
) -> dict:
    """Approve the geometry proposal and set units_confirmed (D-14 step 2).
    Never normalizes (D-11); refuses a blocked summary and requires an approved
    pdf_calibration token matching the summary's calibration (D-13, D-15).
    lobes (None, a list or a comma-separated string, G-07-2) is validated
    against the proposal's lobe_candidates and written onto summary lobes
    BEFORE geometry_token hashes the content, so the token always covers the
    confirmed list (D-14, T-07-17); an unknown id is an error envelope and
    writes no token."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not section:
        return envelope("error", errors=["--section is required with --approve-geometry"])
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    # WR-03/T-08-03: a traversal-shaped --section is refused BEFORE any
    # summaries/ read or write (T-07-14), and the artifact path is confirmed
    # under the run directory before it is loaded.
    if not pdfimg._valid_section_name(section):
        return envelope(
            "error",
            errors=[f"--section {section!r} is not a usable section id (D-14)"],
        )
    sid = resolve_pdf_section_id(run_dir, section)  # WR-03: bare canonical resolves
    summary_path = run_dir / "summaries" / f"{sid}.json"
    try:
        pdfimg.require_run_artifact(run_dir, summary_path)
    except PdfImgError as e:
        return _error_envelope(e)
    summary = _load_json(summary_path)
    if not summary:
        return envelope(
            "error",
            errors=[f"no geometry proposal for section {sid}; run kcs pdf --geometry first"],
        )
    if summary.get("blocked"):
        return envelope(
            "error",
            errors=[
                f"summary for section {sid} is blocked by low-confidence picks; "
                "re-pick with high confidence before approving (D-13)"
            ],
        )
    rows = _load_json(run_dir / "approvals.json") or []
    if not any(
        r.get("gate") == "pdf_calibration"
        and r.get("section") == sid
        and token_valid(r, summary.get("calibration") or {})
        for r in rows
    ):
        return envelope(
            "error",
            errors=[
                f"no approved pdf_calibration token matching section {sid}'s calibration; "
                "approve the calibration first (D-14 step 1)"
            ],
        )
    # D-14/G-07-2/WR-07: apply the confirmed lobes BEFORE the token so
    # geometry_token hashes the summary that lists them (T-07-17). Validation is
    # against the LIVE recomputed preview (same polygonize walk as compute,
    # D-13); the stored list is used only when the summary has no entities at
    # all — a single polygon is a plain component whose preview is empty (D-12),
    # never a license for a stale stored id.
    lobes_list = _lobe_ids(lobes)
    if lobes_list is not None:
        candidate_rows = preview_lobe_candidates(summary)
        if not candidate_rows and not summary.get("entities"):
            candidate_rows = list(summary.get("lobe_candidates") or [])
        cand_ids = {c["id"] for c in candidate_rows}
        unknown = [x for x in lobes_list if x not in cand_ids]
        if unknown:
            return envelope(
                "error",
                errors=[
                    f"unknown lobe id(s) for section {sid}: {', '.join(unknown)}; "
                    "confirm only ids listed in the geometry proposal's lobe_candidates "
                    "(D-13, G-07-2)"
                ],
            )
        summary = dict(summary, lobes=lobes_list)
    approved = dict(summary, units_confirmed=True)
    try:
        write_summary(run_dir, sid, approved)
        write_approvals(
            run_dir,
            pdfimg.geometry_token(sid, approved, reviewer=reviewer, driver=driver),
        )
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        artifacts=[str(run_dir / "summaries" / f"{sid}.json"), str(run_dir / "approvals.json")],
    )


def op_pdf_volume(run: str, start: str, end: str, series: list[str] | None = None) -> dict:
    """AEA volume over CONFIRMED PDF sections through the unchanged kernel
    (D-09): compute_areas gates on the two-step tokens; a paused run_status is
    envelope status paused (exit 2) and writes no volume.json (D-14)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        payload = compute_areas(run_dir)
        if payload.get("run_status") != "complete":
            return envelope(
                "paused",
                data={"run_status": payload.get("run_status")},
                errors=[
                    "volume needs a complete confirmed run; every PDF section must have "
                    "approved calibration and geometry tokens (D-14)"
                ],
            )
        write_areas(run_dir, payload)
        table = pdfimg.pdf_areas_table(run_dir)
        result = compute_aea(table, start, end, series=series)
        path = write_volume(run_dir, result)
    except (AreaError, PdfImgError, VolumeError) as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", data=_to_dict(result), artifacts=[str(path)])


def op_pdf_raster_draft(run: str, section: str | None, drafts, proposer) -> dict:
    """Register Antigravity-proposed raster point sequences as UNTRUSTED
    drafts (D-10, T-07-01). Proposal op: returns the D-11 triple on the draft
    record and never appends approvals.json — a host proposal cannot authorize
    compute; the user confirms the points through the geometry propose/approve
    gates (D-10)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not section:
        return envelope("error", errors=["--section is required with --draft"])
    try:
        sid = resolve_pdf_section_id(run_dir, section)  # WR-03: bare canonical resolves
        record = pdfimg.register_raster_draft(run_dir, sid, _json_arg(drafts), proposer)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    triple = _proposal_triple(
        record,
        f"raster draft proposal for section {sid} ({len(record['drafts'])} line(s) "
        f"proposed by {record['proposer']}, trusted=False); confirm through geometry "
        "propose/approve before any compute (D-10)",
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "pdf" / "drafts" / f"{sid}.json")],
        checkpoints=[
            {"gate": "pdf_geometry", "action": "propose", "section_id": sid, **triple}
        ],
    )


def op_pdf_join(run: str, source, page: int, rect, ids) -> dict:
    """Join several candidate path ids into ONE logical line in the user's
    explicit order (D-12) — an inspection op over the persisted candidates.
    A gapped join FAILS CLOSED (G-07-6): status error with the gap strings and
    the joined dict kept for inspection — never status ok, never a checkpoint
    pointing at a CAD repair path (PDF ingest writes no DXF for
    op_repair_propose), never an invented vertex (T-07-19)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        if isinstance(ids, str):
            ordered = [s.strip() for s in ids.split(",")]
        else:
            ordered = [str(i) for i in (ids or [])]
        ordered = [s for s in ordered if s]
        if not ordered:
            return envelope(
                "error", errors=["--ids (comma-separated path ids) is required with --join"]
            )
        paths = pdfimg.propose_paths(run_dir, _run_input(run_dir, source), page, _pdf_rect(rect))
        joined = pdfimg.join_path_fragments(paths, ordered)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    if joined.get("gaps"):
        return envelope("error", data=joined, errors=list(joined["gaps"]))
    return envelope("ok", data=joined)


def op_pdf_select_primary(run: str, canonical_id: str, section: str | None = None) -> dict:
    """Record the user's explicit primary choice among sections sharing one
    canonical station (D-04): the named section computes, the others become
    excluded traceable references. Competing geometry is never merged or
    averaged (T-07-03)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not section:
        return envelope("error", errors=["--section is required with --primary"])
    if not canonical_id:
        return envelope("error", errors=["--ids (canonical station id) is required with --primary"])
    try:
        result = pdfimg.select_primary_station(run_dir, canonical_id, section)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", data=result, artifacts=[str(run_dir / "sections.json")])


# ---------------------------------------------------------------------------
# golden gate + audit (06-02/06-03)
# ---------------------------------------------------------------------------


def op_verify_golden(run: str) -> dict:
    """Verify the run's tabular data against BOTH committed golden fixtures —
    the same call the MCP verify_golden tool makes. Status ok on a pass,
    blocked on any mismatch (D-06)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        report = verify_golden(run_dir)
    except (VolumeError, GoldenGateError) as e:
        # GoldenGateError covers the fail-closed no-tabular.json case (D-05) —
        # a run without ingested data gets an error envelope, never a traceback.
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
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not run_dir.is_dir():
        return envelope("error", errors=[f"no such run: {run_dir}"])
    try:
        payload = build_audit(run_dir)
    except AuditError as e:
        return _error_envelope(e)
    name = "audit-DRAFT.json" if payload["kind"] == "draft" else "audit.json"
    return envelope(
        "paused" if payload["kind"] == "draft" else "ok",
        data=payload,
        artifacts=[str(run_dir / name)],
        checkpoints=list(payload.get("checkpoints", [])),
    )


# ---------------------------------------------------------------------------
# Phase 12 (REC-01, DOC-04..DOC-07, AUD-03): culvert reconciliation and controlled
# outputs. A proposal never approves (D-11), and every gate lives HERE in the
# shared op layer, so neither driver can reach around it (T-12-04).
# ---------------------------------------------------------------------------


def _new_export_id(run_dir: Path) -> str:
    """A fresh export id no staged set can already own (Pitfall 8: a staged set
    is selected by its recorded export id, never by newest-file mtime)."""
    base = datetime.now().strftime("%Y%m%d-%H%M%S")
    staging = Path(run_dir) / "culvert" / "output" / "staging"
    export_id, n = base, 2
    while (staging / export_id).exists():
        export_id = f"{base}-{n}"
        n += 1
    return export_id


def op_culvert_reconcile_propose(run: str) -> dict:
    """Propose the identity-keyed BVTC-bóc tách rows (REC-01, D-01).

    Pairing is by material + component + unit + sorted scope ids — never by a
    value, never by a workbook filename. The takeoff side is COPIED from
    `takeoff/results.json` and never recomputed, and a missing side stays JSON
    null with a named reason rather than a 0 (D-16). Nothing is approved: each
    row group rides a culvert_reconcile checkpoint with action keep (D-04) and
    no ledger row is appended (D-11)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        payload = culvert_reconcile.propose_rows(run_dir)
        target = culvert_reconcile.rows_path(run_dir)
    except (ReconcileError, TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    groups = culvert_reconcile.group_slices(payload["rows"])
    unresolved = [row for row in payload["rows"] if row["status"] != "ok"]
    triple = _proposal_triple(
        payload,
        (
            f"culvert reconcile proposal: {len(payload['rows'])} row(s), "
            f"{len(unresolved)} unresolved, nothing approved (D-01)"
        ),
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(target)],
        checkpoints=[
            {
                "gate": "culvert_reconcile",
                "group_id": group_id,
                "action": "keep",
                "summary": (
                    f"reconcile group {group_id}: {len(members)} row(s), status "
                    + ", ".join(sorted({str(r['status']) for r in members}))
                    + " (D-04)"
                ),
                "canonical_payload": culvert_reconcile.group_payload(group_id, members),
                "payload_hash": summary_hash(
                    culvert_reconcile.group_payload(group_id, members)
                ),
            }
            for group_id, members in groups.items()
        ],
    )


def op_culvert_reconcile_adjust(
    run: str, row_id=None, value=None, reviewer=None, note: str = "", role: str = "display_only"
) -> dict:
    """Record an approved adjustment on ONE named row (REC-02, D-03).

    `--row-id` may be a row_id or the scope_id that addresses exactly one row;
    anything else (none, or many) refuses the whole call. The value is a Decimal
    string and the role names the closed vocabulary of what the after-adjustment
    column is FOR. This is an EDIT: no ledger row is appended (D-11), and only
    rows.json is rewritten — `takeoff/results.json` and `lines.json` are handed
    to no writer (T-12-03)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not row_id or value is None or value == "":
        return envelope(
            "error",
            errors=[
                "--row-id and --value are required with --reconcile-adjust; "
                "roles: " + ", ".join(culvert_reconcile.ADJUSTMENT_ROLES) + " (REC-02)"
            ],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        culvert_reconcile.apply_adjustment(
            run_dir, row_id, value, note=note, role=role, reviewer=reviewer
        )
    except (ReconcileError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok", artifacts=[str(culvert_reconcile.rows_path(run_dir))]
    )


def op_culvert_reconcile_approve(
    run: str,
    group_id=None,
    reviewer=None,
    row_ids=None,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Approve ONE reconcile group (REC-02, D-04): the official reviewer gate runs
    FIRST, then the culvert_reconcile row content-hashes the group's slice of
    rows.json, so editing any member stale-dates the group and only that group.
    `--row-ids` is a JSON list (or comma-separated list) of the rows the engineer
    kept; a row not named is deselected, stays pending and leaves the hash."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not group_id:
        return envelope(
            "error",
            errors=["--group-id is required with --reconcile-approve (D-04)"],
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    keep, parse_error = _takeoff_json(row_ids, "--row-ids")
    if parse_error is not None:
        return parse_error
    if isinstance(keep, str):
        keep = [t.strip() for t in keep.split(",") if t.strip()]
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        token = culvert_reconcile.approve_group(
            run_dir,
            group_id,
            reviewer,
            driver=driver,
            row_ids=keep,
            human_evidence=human_evidence,
        )
    except (ReconcileError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    try:
        write_approvals(run_dir, token)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "approvals.json")])


def op_culvert_purchase_compute(run: str) -> dict:
    """Compute the purchase quantities over the confirmed scope (DOC-05).

    One row per material/spec/unit/basis group, read from the token_valid
    `purchase` rule table and the persisted reconcile rows: `takeoff.compute` is
    never called, so an order quantity never replaces a design or takeoff
    quantity (D-05, T-12-03). A group whose rule leaves a decision field unset, or
    whose demand cannot be attributed to exactly ONE approved rule — a takeoff
    line carrying a procurement role included (WR-02) — stays pending and NAMES
    why, and nothing is defaulted to 0 %, to a bar length or to ROUND_UP (D-07).
    This is the compute half only: there is no purchase store, no purchase approve
    op and no skip flag (D-08)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        payload = culvert_reconcile.compute_purchase(run_dir)
        target = culvert_reconcile.purchase_path(run_dir)
    except (ReconcileError, TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    pending = payload["pending"]
    triple = _proposal_triple(
        payload,
        (
            f"culvert purchase compute: {len(payload['rows'])} row(s), "
            f"{len(pending)} pending"
            + (
                "; no token_valid purchase rule table yet, so no order quantity is "
                "grounded (DOC-05, D-07)"
                if payload["missing_rule"]
                else ""
            )
        ),
    )
    return envelope(
        "ok" if payload["status"] == "ok" else "paused",
        data={**triple, "status": payload["status"], "pending": pending},
        artifacts=[str(target)],
        checkpoints=[
            {
                "gate": "culvert_rule",
                "kind": "purchase",
                "action": "approve",
                "rule_id": entry.get("rule_id"),
                "summary": " ".join(entry.get("unresolved") or []),
            }
            for entry in pending
        ],
    )


def op_culvert_reference_close(
    run: str, reviewer=None, driver: str = "cli", human_evidence: dict | None = None
) -> dict:
    """Close the ONE versioned reference set of the run (REC-03, D-13, D-15 step 1).

    The official reviewer gate runs FIRST, then the whole mandatory scope is
    checked as one unit: a refused close rewrites reference.json as `preparing`
    with the blockers and appends NO approvals row, because a partial set is never
    a golden. A successful close appends the culvert_reference token — the STEP-1
    gate only: it writes no release token and licenses no file (D-15)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        target = culvert_reconcile.reference_path(run_dir)
        token = culvert_reconcile.close_reference(
            run_dir, reviewer, driver=driver, human_evidence=human_evidence
        )
    except ReconcileError as e:
        return envelope(
            "paused", data={"status": "preparing", "blockers": list(e.errors)}
        )
    except (TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    try:
        write_approvals(run_dir, token)
    except (OSError, ValueError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data={"status": "closed", "version": token["version"]},
        artifacts=[str(target), str(run_dir / "approvals.json")],
    )


def op_culvert_reference_verify(run: str) -> dict:
    """Compare the closed reference set with what the run displays now (REC-03).

    A set that is still preparing reports `paused` with its blockers — it is not a
    golden yet, so there is nothing to verify against — and a closed set whose
    displayed value or pinned source sha has moved is an error naming the first
    divergent row. No reviewer gate: reading the golden approves nothing."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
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


def op_culvert_output_build(run: str) -> dict:
    """Build the TWO workbooks of one export set (DOC-04, DOC-05, DOC-07).

    Both are NEW `.xlsx` files under `run/culvert/output/staging/<export_id>/`,
    with a fresh export id minted per call, and the set is recorded in that
    directory's `export.json` — selected by the id and its hashes, never by
    newest-file mtime (Pitfall 8, D-09). The purchase/order workbook is written
    ONLY when `run/culvert/reconcile/purchase.json` already exists: a missing
    purchase artefact keeps the whole set DRAFT and is named, and nothing is
    recomputed from it (D-09, D-05). The set stays DRAFT while any culvert
    accepted condition is unresolved, and a DRAFT build reports status paused
    (exit 2): there is no force or skip flag on either driver (T-12-04)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        blockers = list(culvert_output.draft_blockers(run_dir))
        purchase = culvert_output.purchase_path(run_dir)
        export_id = _new_export_id(run_dir)
        draft = bool(blockers)
        staging = run_dir / "culvert" / "output" / "staging" / export_id
        quantity = culvert_output.build_quantity_workbook(
            run_dir,
            staging / ("quantity-DRAFT.xlsx" if draft else "quantity.xlsx"),
            draft=draft,
        )
        written = [quantity]
        kinds = {quantity.name: "quantity"}
        if purchase.exists():
            built = culvert_output.build_purchase_workbook(
                run_dir,
                staging / ("purchase-DRAFT.xlsx" if draft else "purchase.xlsx"),
                draft=draft,
            )
            written.append(built)
            kinds[built.name] = "purchase"
        culvert_output.record_export(run_dir, export_id, draft=draft, names=kinds)
    except (OutputError, ReconcileError, TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    checkpoints = (
        [
            {
                "gate": "culvert_output",
                "export_id": export_id,
                "action": "review",
                "summary": (
                    f"export {export_id} is DRAFT: {len(blockers)} culvert "
                    "condition(s) unresolved; nothing is official (D-14, D-16)"
                ),
            }
        ]
        if draft
        else []
    )
    return envelope(
        "paused" if draft else "ok",
        data={"export_id": export_id, "draft": draft, "blockers": blockers},
        artifacts=[str(path) for path in written],
        checkpoints=checkpoints,
    )


def op_culvert_output_export(run: str, export_id=None) -> dict:
    """Export the staged workbooks of ONE export id to PDF and check them
    (DOC-06, DOC-07).

    The host converts through `office.export_pdf` only (SaveAs FileFormat 57,
    the one working host API here): layout, print areas and DRAFT markers are
    already ON the workbook, so nothing is re-imposed and the host is never
    asked to render anything of its own. Each PDF is read back with pymupdf and
    compared with the workbook it came from — DRAFT marker, Chưa giải list and
    at least one identity/material token — so a silent host drop is an error,
    not a pass. The set is selected by `--export-id`, never by newest-file
    mtime. This is the export half only: it promotes no file, writes no
    approvals row and leaves the release gate to its own step (D-15, T-12-04)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not str(export_id or "").strip():
        return envelope(
            "error",
            errors=[
                "--export-id is required with --output-export: an export set is "
                "selected by the id the build recorded, never by newest-file "
                "mtime (DOC-06, Pitfall 8)"
            ],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        converted = culvert_output.export_workbooks_pdf(run_dir, export_id)
        checks = [
            {
                "kind": item["kind"],
                **culvert_output.content_check(item["xlsx"], item["pdf"]),
            }
            for item in converted
        ]
    except (OutputError, ReconcileError, TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data={"export_id": str(export_id), "files": converted, "checks": checks},
        artifacts=[item["pdf"] for item in converted],
    )


def op_culvert_output_release(
    run: str,
    export_id=None,
    reviewer=None,
    driver: str = "cli",
    confirm: bool = True,
    human_evidence: dict | None = None,
) -> dict:
    """Release ONE staged export set as the whole OFFICIAL set (DOC-07, D-14, D-15).

    `confirm=False` releases nothing: it reports the D-15 step-2 checkpoint so the
    exact staged set can be reviewed first. With the confirmation, the official
    reviewer gate runs, then the set is refused as a whole while ANY condition of
    `culvert_output.official_blockers` or the step-1 reference set is unresolved —
    the envelope is `paused` (exit 2), the reasons are named, the staged paths are
    listed and NO ledger row is written, so a half-settled set cannot acquire a
    release decision. When it does pass, the `culvert_release` decision is written
    over the ACTUAL staged file hashes and the whole set is promoted at once; a
    member that fails after that leaves no partial accepted set (D-14, T-12-01).

    There is no skip/force argument on either driver: this op IS the gate
    (T-12-04)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not confirm:
        return envelope(
            "paused",
            data={"export_id": str(export_id or ""), "confirm": False},
            checkpoints=[
                {
                    "gate": "culvert_release",
                    "export_id": str(export_id or ""),
                    "action": "confirm",
                    "summary": (
                        "release is the second D-15 decision: review the exact staged "
                        "set (both xlsx and both pdf) plus the audit it will carry, "
                        "then confirm over its file hashes — a closed reference set "
                        "is step 1 and licenses no file"
                    ),
                }
            ],
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    if not str(export_id or "").strip():
        return envelope(
            "error",
            errors=[
                "--export-id is required with --output-release: a set is selected by "
                "the id the build recorded, never by newest-file mtime (D-15, "
                "Pitfall 8)"
            ],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        blockers = culvert_output.reference_blockers(
            run_dir
        ) + culvert_output.official_blockers(run_dir, export_id, require_token=False)
        try:
            entries = culvert_output.staged_entries(run_dir, export_id)
        except OutputError:
            entries = []
    except (OutputError, ReconcileError, TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    if blockers:
        return envelope(
            "paused",
            data={
                "export_id": str(export_id),
                "draft": True,
                "blockers": blockers,
                "files": [entry["name"] for entry in entries],
            },
            artifacts=[str(entry["path"]) for entry in entries],
            checkpoints=[
                {
                    "gate": "culvert_release",
                    "export_id": str(export_id),
                    "action": "resolve",
                    "summary": reason,
                }
                for reason in blockers
            ],
        )
    manifest = culvert_output.export_manifest(run_dir, export_id)
    try:
        payload = culvert_output.release_payload(export_id, manifest)
        write_approvals(
            run_dir,
            {
                "approved": True,
                "export_id": str(export_id),
                # The hash is what licenses the release: it is set here, beside the
                # provenance, over the EXACT staged hashes this decision sees (D-15).
                "summary_hash": summary_hash(payload),
                **official_provenance(
                    gate="culvert_release",
                    action="culvert_output_release",
                    summary_text=(
                        f"culvert output set {export_id} released as the whole "
                        "OFFICIAL set (two xlsx, two pdf, one audit)"
                    ),
                    canonical_payload=payload,
                    reviewer=reviewer,
                    driver=driver,
                    human_evidence=human_evidence,
                ),
            },
        )
        paths = culvert_output.promote_set(run_dir, export_id, reviewer, driver=driver)
    except (OutputError, ReconcileError, TakeoffError, CulvertError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data={"export_id": str(export_id), "files": [str(path) for path in paths]},
        artifacts=[str(path) for path in paths],
    )


#: The Wave-0 body calls the release op by this shorter name; one implementation.
op_culvert_release = op_culvert_output_release


# ---------------------------------------------------------------------------
# EVAL-01: the scoring catalogue and the D-09/D-10 acceptance report
# ---------------------------------------------------------------------------


def op_eval_catalog(run: str) -> dict:
    """Prepare (or refresh) the scoring catalogue of this run (EVAL-01).

    The catalogue is written as `accuracy_not_demonstrated` when no independent
    hold-out has been designated, and that reports `paused` (exit 2) with the
    blocker as its checkpoint — NEVER `ok`, because there is nothing measured yet
    (D-01, D-10). `ok` is reachable only for a catalog whose content still hashes
    to the version it was locked at; locking itself is a later, separately
    approved step and this op approves nothing (D-04, T-13-03)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        catalog = kcs_eval.prepare_catalog(run_dir)
    except EvalError as e:
        return _error_envelope(e)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok" if catalog["status"] == "locked" else "paused",
        data={**catalog, "label": kcs_eval.catalog_label(catalog["status"])},
        artifacts=[str(kcs_eval.catalog_path(run_dir))],
        checkpoints=list(catalog.get("blockers") or []),
    )


def op_eval_designate(run: str, source, group: str | None = None) -> dict:
    """Designate the independent hold-out sources of this run (EVAL-01, D-01).

    Records the engineer's paths on the catalogue (hashed, never copied) and seeds
    the answer-sheet rows. The envelope is ALWAYS `paused`: designating a sample
    measures nothing, so it is never `ok`. A KM122 path is refused here — this
    adapter designates hold-out samples, and KM122 is the development set
    (D-01, T-13-02)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        sources = [_run_input(run_dir, item) for item in source or []]
        catalog = kcs_eval.designate_sources(run_dir, sources, group)
    except EvalError as e:
        return _error_envelope(e)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "paused",
        data={**catalog, "label": kcs_eval.catalog_label(catalog["status"])},
        artifacts=[str(kcs_eval.catalog_path(run_dir))],
        checkpoints=list(catalog.get("blockers") or []),
    )


def op_eval_gold_sheet(run: str, output: str | None = None) -> dict:
    """Write the engineer's BLANK answer sheet as a NEW workbook (EVAL-01, D-02,
    D-03).

    `ok` means one thing: the blank sheet now exists. The answer cells are empty —
    no extractor reading is offered as a suggestion, and this op approves nothing.
    An existing target or a `.xlsm` suffix is an error, never an overwrite
    (D-16, T-13-07)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        if output is not None:
            output = workspace_paths.run_target(run_dir, output)
        sheet = kcs_eval.write_gold_sheet(run_dir, output)
    except EvalError as e:
        return _error_envelope(e)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok",
        data={
            "gold_sheet": kcs_eval.gold_sheet_rel(run_dir, sheet),
            "columns": list(kcs_eval.GOLD_HEADERS),
        },
        artifacts=[str(sheet)],
    )


def op_eval_lock(
    run: str, reviewer: str | None = None, human_evidence: dict | None = None
) -> dict:
    """Ingest the filled answer sheet, record the D-04 recheck and LOCK the
    scoring catalogue (EVAL-01, D-01, D-04).

    The reviewer gate runs FIRST: a missing reviewer or the generic identity
    'human' is an error and nothing is written (D-14, T-13-03). Then the lock
    ingests the sheet the engineer filled (never a synthetic answer), records that
    same reviewer as the D-04 recheck, and locks. `ok` means LOCKED — a missing
    sheet, a missing recheck or an empty required cell is `paused` with the named
    blocker, never ok (D-04, D-10). There is deliberately no skip or force
    argument here or on the CLI: this op IS the gate."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        sheet = kcs_eval.gold_sheet_path(run_dir)
        if not sheet.is_file():
            return envelope(
                "paused",
                data=kcs_eval.load_catalog(run_dir),
                checkpoints=[
                    f"no filled answer sheet at {sheet}: write one with "
                    "kcs eval --gold-sheet, answer every required cell, then lock "
                    "(D-02, D-04)"
                ],
            )
        kcs_eval.ingest_gold_sheet(run_dir, sheet)
        kcs_eval.record_recheck(run_dir, reviewer)
        catalog = kcs_eval.lock_catalog(
            run_dir, reviewer, human_evidence=human_evidence
        )
    except EvalError as e:
        # A refused lock is PAUSED, not an error: the catalogue names what is
        # missing and the engineer can fix it (D-04).
        return envelope(
            "paused",
            data=kcs_eval.load_catalog(run_dir),
            checkpoints=list(e.errors),
        )
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    # The D-05 mechanism is an audit key on the ARTEFACT the lock wrote, not a
    # datum of the envelope: the CLI never observes a host round-trip, so echoing
    # it would make the two drivers' envelopes differ permanently on RUN-02's own
    # comparison even when the lock decision and its hash are identical (D-08).
    # The block is read back from catalog.json.
    return envelope(
        "ok",
        data={
            **{k: v for k, v in catalog.items() if k != "human_evidence"},
            "label": kcs_eval.catalog_label(catalog["status"]),
        },
        artifacts=[str(kcs_eval.catalog_path(run_dir))],
    )


def _score_blockers(scores: dict) -> list[str]:
    """Every scored group that is not a measured pass, named with its own D-13
    label: `cannot_score` and `below_threshold` are paused carriers, never ok."""
    return [
        f"{group}: {record.get('status')} — exactness {record.get('exactness')} "
        f"coverage {record.get('coverage')} (D-13)"
        for group, record in (scores.get("groups") or {}).items()
        if record.get("status") != "measured_pass"
    ]


def op_eval_score(run: str) -> dict:
    """Score the locked hold-out against the extractor's ORIGINAL readings and
    append the pass to the score history (EVAL-02, D-13, D-14).

    Source check first, then the one scorer in `kcs_core.eval.score`, then the
    append-only history row. `ok` means exactly one thing: the score artefact
    exists AND every scored group met BOTH its thresholds. `cannot_score` (an
    empty denominator — an empty slice is never a hundred) and `below_threshold`
    are `paused` with the named group as their checkpoint, and a catalogue that is
    not locked is `paused` too. There is no skip or force argument here or on the
    CLI: this op IS the gate, and a failed pass stays failed in the history
    (D-13)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        scores = kcs_eval.score(run_dir)
        kcs_eval.append_score_history(run_dir, scores)
    except EvalError as e:
        # Not locked is PAUSED, not an error: the engineer can still designate the
        # hold-out and lock it, and nothing is scored meanwhile (D-01, D-04).
        return envelope(
            "paused",
            data=kcs_eval.load_catalog(run_dir),
            checkpoints=list(e.errors),
        )
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok" if scores.get("status") == "measured_pass" else "paused",
        data=scores,
        artifacts=[str(kcs_eval.score_path(run_dir))],
        checkpoints=_score_blockers(scores),
    )


def op_eval_report(run: str) -> dict:
    """Write the D-09 acceptance report: a NEW Markdown file plus a NEW `.xlsx`
    opening with the D-10 per-requirement status table (D-09, D-10).

    `paused` while EVAL-01 still reads accuracy_not_demonstrated or otherwise
    unmeasured — writing the report is not measuring anything, so `ok` never
    means the acceptance passed and no PDF is produced for this report (D-09).
    No reviewer gate: a report approves nothing (T-13-03)."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        report = kcs_eval.write_report(run_dir)
    except EvalError as e:
        return _error_envelope(e)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    measured = report["requirements"].get("EVAL-01") in {
        "measured_pass",
        "below_threshold",
    }
    return envelope(
        "ok" if measured else "paused",
        data=report,
        artifacts=[report["markdown"], report["workbook"]],
        checkpoints=[
            f"{req}: {label}"
            for req, label in report["requirements"].items()
            if label not in {"measured_pass", "below_threshold"}
        ],
    )


def op_eval_host_log(run: str, db) -> dict:
    """Extract the host's OWN record of the calls it made (AGY-02, D-07).

    `ok` means the extract was RECORDED — never that a human confirmed anything
    and never that the tool call succeeded: the rows are what the host logged, and
    the artefact labels itself `printable_string_not_schema_stable` because the
    conversation payload is a protobuf blob (D-07). The store is read through a
    `mode=ro` sqlite URI and is byte-identical afterwards (T-13-01); the extract
    lands at `run/eval/host_log.json`, hashed by `db_sha256`."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    if not db:
        return envelope(
            "error",
            errors=["no AGY conversation store given: pass --db PATH (D-07)"],
        )
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        out = kcs_eval.extract_host_log(db, kcs_eval.host_log_path(run_dir))
        extract = kcs_eval._load_json(out) or {}
    except EvalError as e:
        return _error_envelope(e)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    rows = list(extract.get("rows") or [])
    return envelope(
        "ok",
        data={**extract, "n_rows": len(rows)},
        artifacts=[str(out)],
    )


def op_eval_parity(run: str) -> dict:
    """Compare the CLI and MCP step lists this run recorded (RUN-02, D-08).

    The two lists are `run/eval/{cli,mcp}_steps.json`, one entry per command the
    engineer ran on that driver; the comparison is `kcs_core.eval.parity_table`,
    which drops the transport keys and nothing else and names the FIRST diverging
    step. `ok` means the two drivers ended every compared step on the same
    status/data/errors/checkpoints — a divergence is `paused` with the step named,
    and a missing or stale list pauses with the path it expected rather than
    reporting a comparison that never happened. This op replays nothing: it reads
    what was recorded, so it can never mint a second approval.

    The compared table is persisted to `run/eval/parity.json` (WR-01): that file
    is the artefact the D-10 RUN-02 cell is derived from. Two recorded lists that
    are both EMPTY compared nothing, so they pause too and persist nothing —
    parity.json is removed if an earlier comparison left one, because a match flag
    riding on `n_steps` 0 must never print the D-10 RUN-02 pass (CR-03, D-10). A
    missing-list pause writes nothing — an absent file leaves RUN-02
    `not_measured` rather than recording a comparison that never happened."""
    try:
        run_dir = resolve_run(run)
    except workspace_paths.WorkspaceError as e:
        return _error_envelope(e)
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise PdfImgError([f"run is {status}; refusing to touch run artifacts"])
        lists = {
            driver: kcs_eval._load_json(kcs_eval.steps_path(run_dir, driver))
            for driver in ("cli", "mcp")
        }
    except EvalError as e:
        return _error_envelope(e)
    except PdfImgError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    missing = [driver for driver, steps in lists.items() if steps is None]
    if missing:
        return envelope(
            "paused",
            data={"match": False, "diverging_step": None, "n_steps": 0, "steps": [],
                  "missing_drivers": missing},
            checkpoints=[
                f"no recorded step list at {kcs_eval.steps_path(run_dir, driver)} — run "
                "the same commands on both drivers and record them before comparing "
                "(RUN-02, D-08)"
                for driver in missing
            ],
        )
    table = kcs_eval.parity_table(lists["cli"], lists["mcp"])
    diverging = next((step for step in table["steps"] if not step["match"]), None)
    if table["n_steps"] <= 0:
        # Two empty recorded lists compare as a match with n_steps 0 — a waiting
        # comparison, never the D-10 RUN-02 pass. Persist nothing, and remove any
        # table an earlier comparison left behind so a stale pass cannot survive
        # (CR-03, D-10, T-13-12-02).
        try:
            kcs_eval.parity_path(run_dir).unlink(missing_ok=True)
        except OSError as e:
            return envelope("error", errors=[str(e)])
        return envelope(
            "paused",
            data=table,
            artifacts=[
                str(kcs_eval.steps_path(run_dir, "cli")),
                str(kcs_eval.steps_path(run_dir, "mcp")),
            ],
            checkpoints=[
                "the recorded cli and mcp step lists compared nothing: 0 step(s) "
                "were recorded, so there is no parity to report — record the same "
                "commands on both drivers before comparing (RUN-02, D-10)"
            ],
        )
    try:
        kcs_eval.write_parity_table(run_dir, table)
    except (EvalError, PdfImgError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        return envelope("error", errors=[str(e)])
    return envelope(
        "ok" if table["match"] else "paused",
        data=table,
        artifacts=[
            str(kcs_eval.steps_path(run_dir, "cli")),
            str(kcs_eval.steps_path(run_dir, "mcp")),
            str(kcs_eval.parity_path(run_dir)),
        ],
        checkpoints=(
            []
            if diverging is None
            else [
                f"cli/mcp diverge at step {diverging['name']}: "
                f"{', '.join(diverging['differences'])} (RUN-02, D-08)"
            ]
        ),
    )
