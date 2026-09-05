"""One operation layer behind the CLI and MCP drivers (RUN-01, D-09, D-10).

Every op_* returns the D-10 envelope — exactly the keys status, data,
artifacts, checkpoints, errors; status one of ok/error/paused/blocked; CLI
exit 0 ok, 1 error, 2 paused or blocked. Ops never print (T-06-05): the CLI
renders the envelope and MCP serializes the same dict. Orchestration here is
the single home — no handler logic is duplicated in kcs_mcp."""

import json
import shutil
import hashlib
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from shapely.geometry import Polygon

from kcs_core import template_map
from kcs_core.audit import AuditError, build_audit
from kcs_core.area import AreaError, compute_areas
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
from kcs_core.profile import (
    MappingProfile,
    ProfileError,
    RoleRule,
    confirm_section,
    effective_gap_tolerance,
    load_profile,
    summary_hash,
)
from kcs_core.reconcile import ReconcileError, ReconcileMapping, reconcile_run
from kcs_core.result import (
    _to_dict,
    load_tabular,
    write_areas,
    write_commit,
    write_lift_approvals,
    write_lift_profile,
    write_preview,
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
    persisted = _load_json(run_dir / "repairs.json") or []
    triple = _proposal_triple(
        persisted, f"{len(proposals)} repair proposal(s) for section {section}"
    )
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(run_dir / "repairs.json")],
        checkpoints=[
            {"gate": "repair", "action": "accept", "section_id": section, **triple}
        ],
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
    run_dir = resolve_run(run)
    try:
        mp = json.loads(Path(map_path).read_text(encoding="utf-8"))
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
            kareas = json.loads(Path(k_areas).read_text(encoding="utf-8"))
        rows = reconcile_run(
            run_dir,
            mapping,
            list(k_region or []),
            k_region_areas=kareas,
            start=start,
            end=end,
            finalize=finalize,
        )
    except ReconcileError as e:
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
    run_dir = resolve_run(run)
    if not section_id:
        return envelope("error", errors=["--section is required with --preview"])
    try:
        status = verify_sources(run_dir)
        if status != "active":
            raise LiftError([f"run is {status}; refusing to preview lifts"])
        if envelope_json is not None:
            ring = _ring_from_json(envelope_json)
            if upper_ref is None or centerline is None:
                raise LiftError(
                    ["--upper-ref and --centerline are required with --envelope-json"]
                )
            ref_y, cl_x = Decimal(str(upper_ref)), Decimal(str(centerline))
            ref_conf, cl_conf = bool(reference_confirmed), bool(centerline_confirmed)
        else:
            summary = _load_json(run_dir / "summaries" / f"{section_id}.json")
            if not summary:
                raise LiftError(
                    [f"no confirmed summary for section {section_id}; "
                     f"run kcs confirm first (D-14)"]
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
                profile, json.loads(Path(override).read_text(encoding="utf-8"))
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
        canonical, f"lift preview for section {section_id} ({len(canonical.get('components', []))} components)"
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
    run_dir = resolve_run(run)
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
    run_dir = resolve_run(run)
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
    run_dir = resolve_run(run)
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
    run_dir = resolve_run(run)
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
    run_dir = resolve_run(run)
    if not (start and end and k_class):
        return envelope(
            "error", errors=["--start, --end and --k-class are required with --select"]
        )
    if templates_root is None:
        # Same driver parity as CLI --select and op_dossier_fill: fall back to
        # the repo templates/ root, error only when that is absent too.
        templates_root = _repo_templates_root()
        if templates_root is None:
            return envelope(
                "error",
                errors=[
                    "no templates root found; pass --templates <dir> (default repo templates/)"
                ],
            )
    try:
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
    run_dir = resolve_run(run)
    if not range_id or not (start and end and k_class):
        return envelope(
            "error",
            errors=["--range-id, --start, --end and --k-class are required with --fill"],
        )
    try:
        path = fill_dossier(
            run_dir,
            range_id,
            k_class,
            start,
            end,
            templates_root=templates_root,
            explicit=template,
        )
    except (DossierError, template_map.TemplateMapError) as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(path)])


def op_dossier_manifest(run: str, template=None, staged=None) -> dict:
    """Build the ordered print manifest (lifted from _cmd_dossier --manifest).
    A proposal op: never writes a dossier approval (D-11)."""
    run_dir = resolve_run(run)
    if not template:
        return envelope("error", errors=["--template is required with --manifest"])
    staged = Path(staged) if staged else _latest_staging(run_dir, ".xlsm")
    if not staged:
        return envelope("error", errors=["no staged .xlsm; run kcs dossier --fill first"])
    try:
        manifest = build_manifest(run_dir, staged, Path(template))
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
    run_dir = resolve_run(run)
    manifest = _load_json(run_dir / "dossier" / "print_manifest.json")
    if not manifest:
        return envelope(
            "error", errors=["no print_manifest.json; run kcs dossier --manifest first"]
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    try:
        write_dossier_approvals(
            run_dir, manifest_token(manifest, reviewer, driver=driver)
        )
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(run_dir / "dossier_approvals.json")])


def op_dossier_pdf(run: str, range_id: str | None = None, staged=None) -> dict:
    """Export the staged combined print-set PDF (lifted from _cmd_dossier --pdf);
    gated on a valid print_manifest approval and a clean cell diff."""
    run_dir = resolve_run(run)
    if not range_id:
        return envelope("error", errors=["--range-id is required with --pdf"])
    staged = Path(staged) if staged else _latest_staging(run_dir, ".xlsm")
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
    run_dir = resolve_run(run)
    if not range_id or not (start and end) or not template:
        return envelope(
            "error",
            errors=[
                "--range-id, --start, --end and --template are required with --approve-pdf"
            ],
        )
    if (errs := _official_reviewer_error(reviewer)) is not None:
        return envelope("error", errors=errs)
    staged = Path(staged) if staged else _latest_staging(run_dir, ".xlsm")
    pdf = Path(pdf_path) if pdf_path else _latest_staging(run_dir, ".pdf")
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
            run_dir, range_id, staged, pdf, Path(template), start, end,
            reviewer=reviewer, driver=driver,
        )
    except DossierError as e:
        return _error_envelope(e)
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        return envelope("error", errors=[str(e)])
    return envelope("ok", artifacts=[str(xlsm_out), str(pdf_out)])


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
    run_dir = resolve_run(run)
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