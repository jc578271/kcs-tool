"""Thin argparse driver over kcs_core. No business logic here; the same core
functions are wrapped by the MCP driver in Phase 6."""

import argparse
import hashlib
import json
import shutil
import sys
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from shapely.geometry import Polygon

from kcs_core.area import AreaError, compute_areas
from kcs_core.cad import CadError, parse_dxf, require_working_dxf
from kcs_core.calc import VolumeError, compute_aea
from kcs_core import template_map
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
from kcs_core.lift import (
    LiftError,
    LiftProfile,
    apply_section_override,
    build_commit_instructions,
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
)
from kcs_core.reconcile import ReconcileError, ReconcileMapping, reconcile_run
from kcs_core.result import (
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
from kcs_core.ops import (
    exit_code as _envelope_exit_code,
)
from kcs_core.ops import (
    op_audit_export,
    op_verify_golden,
    resolve_run as _resolve_run,
)
from kcs_core.run import StartRunError, start_run, verify_sources
from kcs_core.station import Ambiguous, NamedPeg, Station, parse_station
from kcs_core.tabular import IngestError, SeriesMapping, TabularMapping, ingest_tabular


def _cmd_start(args: argparse.Namespace) -> int:
    resolve = {}
    for item in args.resolve_station or []:
        orig, eq, metres = item.partition("=")
        if not eq:
            print(f"invalid --resolve-station (expected ORIG=METRES): {item}", file=sys.stderr)
            return 1
        resolve[orig.strip()] = metres.strip()
    try:
        run_dir = start_run(
            Path.cwd(),
            args.source,
            label=args.label,
            stations=args.station,
            resolve_station=resolve,
            role=args.role,
        )
    except StartRunError as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(str(run_dir))
    return 0


def _cmd_parse_station(args: argparse.Namespace) -> int:
    res = parse_station(args.text)
    if isinstance(res, Station):
        print(f"{res.original}: {res.metres} m")
        return 0
    if isinstance(res, Ambiguous):
        opts = ", ".join(f"{s.metres} m" for s in res.interpretations)
        print(f"{res.original}: AMBIGUOUS -> {opts}", file=sys.stderr)
        return 2
    if isinstance(res, NamedPeg):
        print(f"{res.original}: named peg requires an explicit value", file=sys.stderr)
        return 2
    print(f"{res.original}: {res.reason}", file=sys.stderr)
    return 2


def _cmd_check(args: argparse.Namespace) -> int:
    target = _resolve_run(args.run)
    try:
        status = verify_sources(target)
    except FileNotFoundError:
        print(f"no such run: {target}", file=sys.stderr)
        return 1
    print(status)
    return 0 if status == "active" else 2


def _print_envelope(env: dict) -> None:
    """Shared ops-envelope render (D-06/D-10): artifact paths on stdout, errors
    on stderr. Never dumps the full mismatches list to stdout."""
    for artifact in env["artifacts"]:
        print(artifact)
    for err in env["errors"]:
        print(err, file=sys.stderr)


def _cmd_verify(args: argparse.Namespace) -> int:
    """kcs verify --run DIR: the same op_verify_golden the MCP tool calls."""
    env = op_verify_golden(args.run)
    _print_envelope(env)
    data = env.get("data") or {}
    first = data.get("first_mismatch")
    if first:
        print(
            f"first mismatch: {first['location']} expected "
            f"{first['expected_display']} got {first['actual_display']}"
        )
    if env["status"] != "ok":
        print(f"mismatch_count: {data.get('mismatch_count', 0)}")
    return _envelope_exit_code(env["status"])


def _cmd_audit(args: argparse.Namespace) -> int:
    """kcs audit --run DIR: build the audit pack from persisted artifacts."""
    env = op_audit_export(args.run)
    _print_envelope(env)
    for cp in env["checkpoints"]:
        print(f"unresolved: {cp}")
    return _envelope_exit_code(env["status"])


def _cmd_ingest(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    areas: list[SeriesMapping] = []
    for item in args.area:
        alias, eq, col = item.partition("=")
        if not eq:
            print(f"invalid --area (expected ALIAS=COL): {item}", file=sys.stderr)
            return 1
        areas.append(SeriesMapping(alias.strip(), col.strip()))
    mapping = TabularMapping(sheet=args.sheet, station_col=args.station_col, areas=areas)
    try:
        ingest_tabular(run_dir, args.source, mapping)
    except IngestError as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(str(run_dir / "tabular.json"))
    return 0


def _cmd_volume(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    try:
        table = load_tabular(run_dir)
        result = compute_aea(table, args.start, args.end, series=args.series)
        write_volume(run_dir, result)
    except (IngestError, VolumeError) as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(str(run_dir / "volume.json"))
    return 0


def _cmd_lift(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    section_id = args.section[0] if args.section else None
    try:
        if args.preview:
            if not section_id:
                raise LiftError(["--section is required with --preview"])
            status = verify_sources(run_dir)
            if status != "active":
                raise LiftError([f"run is {status}; refusing to preview lifts"])
            ring = json.loads(Path(args.envelope_json).read_text(encoding="utf-8"))
            pts = [(float(Decimal(str(p[0]))), float(Decimal(str(p[1])))) for p in ring]
            envelope = Polygon(pts)
            profile = LiftProfile(
                k98_lift_count=2,
                k98_lift_thickness=Decimal("0.15"),
                k95_lift_thickness=Decimal("0.25"),
                left_extent=Decimal("8.5"),
                right_extent=Decimal("8.5"),
            )
            if args.override:
                profile = apply_section_override(
                    profile, json.loads(Path(args.override).read_text(encoding="utf-8"))
                )
            section = generate_lifts(
                envelope,
                profile,
                upper_ref_y=Decimal(args.upper_ref),
                centerline_x=Decimal(args.centerline),
                reference_confirmed=bool(args.reference_confirmed),
                centerline_confirmed=bool(args.centerline_confirmed),
                section_id=section_id,
            )
            write_preview(run_dir, section_id, preview_canonical(section))
            ref_line, tim_line = overlay_identity(section, envelope)
            write_preview_dxf(run_dir, section, envelope, ref_line, tim_line)
            write_lift_profile(run_dir, profile)
            print(str(run_dir / "previews" / f"{section_id}.json"))
            _print_preview_errors(section)
            return 0
        if args.approve_section:
            if not section_id:
                raise LiftError(["--section is required with --approve-section"])
            write_lift_approvals(
                run_dir, section_approval_token(run_dir, section_id, args.reviewer)
            )
            print(str(run_dir / "lift_approvals.json"))
            return 0
        if args.approve_range:
            if not args.range_id:
                raise LiftError(["--range-id is required with --approve-range"])
            write_lift_approvals(
                run_dir, range_approval_token(run_dir, args.range_id, reviewer=args.reviewer)
            )
            print(str(run_dir / "lift_approvals.json"))
            return 0
        if args.commit:
            if not args.range_id or not args.output:
                raise LiftError(["--range-id and --output are required with --commit"])
            payload = build_commit_instructions(run_dir, args.section, args.range_id, args.output)
            write_commit(run_dir, payload)
            print(str(run_dir / "commit.json"))
            return 0
        print("one of --preview/--approve-section/--approve-range/--commit is required",
              file=sys.stderr)
        return 1
    except (LiftError, AreaError, OSError, ValueError) as e:
        if isinstance(e, (LiftError, AreaError)):
            for err in e.errors:
                print(err, file=sys.stderr)
        else:
            print(str(e), file=sys.stderr)
        return 1


def _print_preview_errors(section) -> None:
    """Echo the section's preview warnings/shortfalls to stderr so the CLI user
    sees them before approving (D-14)."""
    for w in section.warnings:
        print(w, file=sys.stderr)


def _cmd_remaining(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    try:
        mp = json.loads(Path(args.map).read_text(encoding="utf-8"))
        mapping = ReconcileMapping(
            bvtc=mp["bvtc"],
            prior_nen=list(mp.get("prior_nen", [])),
            current_nen=mp.get("current_nen"),
            tong_nt=mp.get("tong_nt"),
            con_lai=mp.get("con_lai"),
            le=list(mp.get("le", [])),
        )
        kareas = None
        if args.k_areas:
            kareas = json.loads(Path(args.k_areas).read_text(encoding="utf-8"))
        rows = reconcile_run(
            run_dir,
            mapping,
            args.k_region,
            k_region_areas=kareas,
            start=args.start,
            end=args.end,
            finalize=args.finalize,
        )
    except (ReconcileError, OSError, ValueError) as e:
        if isinstance(e, ReconcileError):
            for err in e.errors:
                print(err, file=sys.stderr)
        else:
            print(str(e), file=sys.stderr)
        return 1
    print(str(run_dir / "remaining.json"))
    bad = sorted({r.status for r in rows if r.status in ("mismatch", "overrun")})
    if bad:
        print(", ".join(bad))
        return 2
    return 0


def _repo_templates_root() -> Path:
    """Default templates root = the repo templates/ directory, if present."""
    root = Path(__file__).resolve().parents[2] / "templates"
    return root if root.is_dir() else None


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


def _load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _cmd_dossier(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    try:
        if args.manifest:
            if not args.template:
                print("--template is required with --manifest", file=sys.stderr)
                return 1
            staged = args.staged or _latest_staging(run_dir, ".xlsm")
            if not staged:
                print("no staged .xlsm; run kcs dossier --fill first", file=sys.stderr)
                return 1
            build_manifest(run_dir, staged, args.template)
            print(str(run_dir / "dossier" / "print_manifest.json"))
            return 0
        if args.approve_manifest:
            manifest = _load_json(run_dir / "dossier" / "print_manifest.json")
            if not manifest:
                print("no print_manifest.json; run kcs dossier --manifest first",
                      file=sys.stderr)
                return 1
            write_dossier_approvals(run_dir, manifest_token(manifest, args.reviewer))
            print(str(run_dir / "dossier_approvals.json"))
            return 0
        if args.pdf:
            if not args.range_id:
                print("--range-id is required with --pdf", file=sys.stderr)
                return 1
            staged = args.staged or _latest_staging(run_dir, ".xlsm")
            if not staged:
                print("no staged .xlsm; run kcs dossier --fill first", file=sys.stderr)
                return 1
            pdf = export_dossier_pdf(run_dir, args.range_id, staged)
            print(str(pdf))
            return 0
        if args.approve_pdf:
            if not args.range_id or not (args.start and args.end) or not args.template:
                print(
                    "--range-id, --start, --end and --template are required with "
                    "--approve-pdf",
                    file=sys.stderr,
                )
                return 1
            staged = args.staged or _latest_staging(run_dir, ".xlsm")
            pdf = args.pdf_path or _latest_staging(run_dir, ".pdf")
            if not staged or not pdf:
                print("no staged .xlsm/.pdf; run kcs dossier --pdf first", file=sys.stderr)
                return 1
            preview = _load_json(run_dir / "dossier" / "print_preview.json")
            if not preview:
                print("no print_preview.json; run kcs dossier --pdf first",
                      file=sys.stderr)
                return 1
            meta = dict(preview)
            meta["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
            write_dossier_approvals(run_dir, pdf_token(meta, args.reviewer))
            xlsm_out, pdf_out = promote_pair(
                run_dir, args.range_id, staged, pdf, args.template, args.start, args.end
            )
            print(str(xlsm_out))
            print(str(pdf_out))
            return 0
        if args.checking:
            path = write_checking(
                run_dir,
                draft=True if args.draft else None,
            )
            print(str(path))
            return 0
        if args.select:
            if not (args.start and args.end and args.k_class):
                print(
                    "--start, --end and --k-class are required with --select",
                    file=sys.stderr,
                )
                return 1
            root = args.templates or _repo_templates_root()
            if root is None:
                print(
                    "no templates root found; pass --templates <dir> "
                    "(default repo templates/)",
                    file=sys.stderr,
                )
                return 1
            station_count, lift_count = _dossier_counts(
                run_dir, args.k_class, args.start, args.end
            )
            path = template_map.select_template(
                root,
                args.k_class,
                args.start,
                args.end,
                explicit=args.template,
                station_count=station_count,
                lift_count=lift_count,
            )
            print(str(path))
            return 0
        if args.fill:
            if not args.range_id or not (args.start and args.end and args.k_class):
                print(
                    "--range-id, --start, --end and --k-class are required with --fill",
                    file=sys.stderr,
                )
                return 1
            path = fill_dossier(
                run_dir,
                args.range_id,
                args.k_class,
                args.start,
                args.end,
                templates_root=args.templates,
                explicit=args.template,
            )
            print(str(path))
            return 0
        print(
            "one of --checking/--select/--fill/--manifest/--approve-manifest/"
            "--pdf/--approve-pdf is required",
            file=sys.stderr,
        )
        return 1
    except (DossierError, template_map.TemplateMapError) as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        print(str(e), file=sys.stderr)
        return 1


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


def _cmd_discover(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    try:
        work = run_dir / "work"
        work.mkdir(parents=True, exist_ok=True)
        src = Path(args.dxf).resolve()
        target = work / src.name
        if src != target.resolve():
            shutil.copy2(src, target)
        require_working_dxf(run_dir, target)
        model = parse_dxf(target)
        region = _parse_region(args.region)
        # D-06/CR-05: a promoted or edited profile survives rediscover; write the
        # default only on the first discover when no profile.json exists yet.
        if (run_dir / "profile.json").exists():
            profile = load_profile(run_dir)
        else:
            profile = _default_profile()
            write_profile(run_dir, profile)
        assign = None
        if args.assign:
            assign = json.loads(Path(args.assign).read_text(encoding="utf-8"))
        proposals = discover(run_dir, model, region, profile, assign=assign)
        write_sections(run_dir, proposals)
    except (CadError, GeometryError) as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(str(run_dir / "sections.json"))
    return 0


def _cmd_confirm(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    try:
        summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
        path = confirm_section(run_dir, summary)
    except ProfileError as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(str(path))
    return 0


def _cmd_areas(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    try:
        payload = compute_areas(run_dir)
        write_areas(run_dir, payload)
    except AreaError as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(str(run_dir / "areas.json"))
    if payload["run_status"] == "paused":
        print("paused")
        return 2
    return 0


def _cmd_repair(args: argparse.Namespace) -> int:
    run_dir = _resolve_run(args.run)
    if args.propose:
        return _propose_repair(args, run_dir)
    if args.reject and not args.reason:
        print("--reason is required with --reject", file=sys.stderr)
        return 1
    if not args.proposal_id:
        print("--proposal-id is required with --accept or --reject", file=sys.stderr)
        return 1
    try:
        if args.accept:
            apply_repair(run_dir, args.proposal_id)
        else:
            reject_repair(run_dir, args.proposal_id, path=args.path, reason=args.reason)
    except GeometryError as e:
        for err in e.errors:
            print(err, file=sys.stderr)
        return 1
    print(str(run_dir))
    return 0


def _propose_repair(args: argparse.Namespace, run_dir: Path) -> int:
    """Persist repairs.json for one section by calling propose_repairs, so a
    later kcs repair --accept has a proposal_id to reference (IN-01, MAP-03).
    Argument wiring only; no business math in the driver."""
    try:
        work = run_dir / "work"
        dxf = next(p for p in work.glob("*.dxf"))
        require_working_dxf(run_dir, dxf)
        model = parse_dxf(dxf)
        profile = load_profile(run_dir)
        tol, _units = effective_gap_tolerance(run_dir)
        sections = json.loads(
            (run_dir / "sections.json").read_text(encoding="utf-8")
        ).get("sections", [])
        sec = next((s for s in sections if s["section_id"] == args.section), None)
        if sec is None:
            raise GeometryError([f"no discovered section {args.section}"])
        owned = {e["handle"] for e in sec.get("entities", [])}
        section = SimpleNamespace(
            entities=[e for e in model.entities if e.handle in owned]
        )
        proposals = propose_repairs(run_dir, model, section, profile, tol)
        if not proposals:
            raise GeometryError([f"no repair proposals for section {args.section}"])
    except (CadError, GeometryError, StopIteration) as e:
        if isinstance(e, StopIteration):
            print("no .dxf under run/work; run kcs discover first", file=sys.stderr)
        else:
            for err in e.errors:
                print(err, file=sys.stderr)
        return 1
    print(str(run_dir / "repairs.json"))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kcs")
    sub = parser.add_subparsers(dest="command", required=True)

    p_start = sub.add_parser("start", help="start a new immutable run")
    p_start.add_argument("--source", action="append", required=True, type=Path)
    p_start.add_argument("--label")
    p_start.add_argument("--role")
    p_start.add_argument("--station", action="append")
    p_start.add_argument(
        "--resolve-station",
        action="append",
        metavar="ORIG=METRES",
        help="explicit metre value for an Ambiguous or NamedPeg station; repeatable",
    )
    p_start.set_defaults(func=_cmd_start)

    p_ps = sub.add_parser("parse-station", help="parse a station string")
    p_ps.add_argument("text")
    p_ps.set_defaults(func=_cmd_parse_station)

    p_check = sub.add_parser("check", help="verify recorded sources are unchanged")
    p_check.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_check.set_defaults(func=_cmd_check)

    p_verify = sub.add_parser(
        "verify", help="verify the run against both committed golden fixtures"
    )
    p_verify.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_verify.set_defaults(func=_cmd_verify)

    p_audit = sub.add_parser(
        "audit", help="build the audit pack from persisted run artifacts"
    )
    p_audit.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_audit.set_defaults(func=_cmd_audit)

    p_ingest = sub.add_parser("ingest", help="ingest a tidy tabular source into the run")
    p_ingest.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_ingest.add_argument("--source", required=True, type=Path)
    p_ingest.add_argument("--sheet")
    p_ingest.add_argument("--station-col", required=True)
    p_ingest.add_argument(
        "--area",
        action="append",
        required=True,
        metavar="ALIAS=COL",
        help="area column mapping; repeatable",
    )
    p_ingest.set_defaults(func=_cmd_ingest)

    p_volume = sub.add_parser("volume", help="compute AEA volumes for a chainage range")
    p_volume.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_volume.add_argument("--start", required=True)
    p_volume.add_argument("--end", required=True)
    p_volume.add_argument(
        "--series",
        action="append",
        metavar="ALIAS",
        help="area alias to compute; repeatable, default all ingested aliases",
    )
    p_volume.set_defaults(func=_cmd_volume)

    p_remaining = sub.add_parser("remaining", help="reconstruct nền-only remaining quantities")
    p_remaining.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_remaining.add_argument("--map", required=True, type=Path, help="UTF-8 JSON column-role map")
    p_remaining.add_argument(
        "--k-region",
        action="append",
        required=True,
        metavar="REGION_ID",
        help="selected approved k_region area id; repeatable",
    )
    p_remaining.add_argument(
        "--k-areas",
        type=Path,
        help="JSON object region_id -> string Decimal; default load approved "
        "k_region areas from areas.json",
    )
    p_remaining.add_argument(
        "--finalize",
        action="store_true",
        help="require an approved overrun token before writing volume",
    )
    p_remaining.add_argument("--start", help="range start; also computes AEA")
    p_remaining.add_argument("--end", help="range end; also computes AEA")
    p_remaining.set_defaults(func=_cmd_remaining)

    p_lift = sub.add_parser("lift", help="generate/preview/approve/commit a K95/K98 lift cut")
    p_lift.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_lift.add_argument(
        "--section",
        action="append",
        metavar="SECTION_ID",
        help="section id(s), e.g. sec-30087; repeatable, used for --approve-section"
        " and (optionally) the --commit target list",
    )
    action = p_lift.add_mutually_exclusive_group(required=True)
    action.add_argument("--preview", action="store_true", help="write previews/{section_id}.json + .dxf")
    action.add_argument("--approve-section", action="store_true", help="approve one section's preview")
    action.add_argument("--approve-range", action="store_true", help="approve the whole range gate")
    action.add_argument("--commit", action="store_true", help="write commit.json after all gates pass")
    p_lift.add_argument("--range-id", help="range id; required with --approve-range/--commit")
    p_lift.add_argument("--output", type=Path, help="output DWG path (under the run, .dwg); --commit")
    p_lift.add_argument("--override", type=Path, help="JSON section override merged before preview")
    p_lift.add_argument("--reviewer", default="human", help="reviewer name for approval tokens")
    p_lift.add_argument("--envelope-json", type=Path, help="JSON list of [x,y] rings (--preview only)")
    p_lift.add_argument("--upper-ref", help="upper reference elevation (Decimal string)")
    p_lift.add_argument("--centerline", help="centerline x (Decimal string)")
    p_lift.add_argument("--reference-confirmed", action="store_true")
    p_lift.add_argument("--centerline-confirmed", action="store_true")
    p_lift.set_defaults(func=_cmd_lift)

    p_discover = sub.add_parser("discover", help="propose sections in a CAD region")
    p_discover.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_discover.add_argument("--dxf", required=True, type=Path, help="working DXF path")
    p_discover.add_argument("--region", required=True, help="xmin,ymin,xmax,ymax")
    p_discover.add_argument(
        "--assign",
        type=Path,
        help="path to a JSON object handle->section_id; copied into run_dir/assignments.json",
    )
    p_discover.set_defaults(func=_cmd_discover)

    p_confirm = sub.add_parser("confirm", help="confirm one complete section summary")
    p_confirm.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_confirm.add_argument("--section", required=True, help="section id, e.g. sec-30620")
    p_confirm.add_argument("--summary", required=True, type=Path, help="input summary JSON")
    p_confirm.set_defaults(func=_cmd_confirm)

    p_areas = sub.add_parser("areas", help="compute per-section per-kind areas")
    p_areas.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_areas.add_argument("--section", help="section id; default all confirmed sections")
    p_areas.set_defaults(func=_cmd_areas)

    p_repair = sub.add_parser("repair", help="propose, accept, or reject a repair")
    p_repair.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    p_repair.add_argument("--proposal-id", help="required with --accept or --reject")
    accept_reject = p_repair.add_mutually_exclusive_group(required=True)
    accept_reject.add_argument("--accept", action="store_true", help="apply the proposal")
    accept_reject.add_argument("--reject", action="store_true", help="reject the proposal")
    accept_reject.add_argument(
        "--propose", action="store_true", help="persist repairs.json for one section"
    )
    p_repair.add_argument("--section", help="section id; required with --propose")
    p_repair.add_argument("--reason", help="required with --reject")
    p_repair.add_argument(
        "--path",
        choices=["exclude", "repick"],
        default="exclude",
        help="reject path; default exclude",
    )
    p_repair.set_defaults(func=_cmd_repair)

    p_dossier = sub.add_parser("dossier", help="export KCS dossier artifacts")
    p_dossier.add_argument("--run", required=True, help="run dir path or run_id under cwd/runs/")
    dossier_action = p_dossier.add_mutually_exclusive_group(required=True)
    dossier_action.add_argument(
        "--checking", action="store_true", help="write the per-station checking workbook (xlsx)"
    )
    dossier_action.add_argument(
        "--select", action="store_true", help="select the matching K95/K98 template (fingerprint-gated)"
    )
    dossier_action.add_argument(
        "--fill", action="store_true", help="clone+fill the matching template into dossier/staging (cell-diff gated)"
    )
    dossier_action.add_argument(
        "--manifest", action="store_true", help="build the ordered print manifest (macro print set)"
    )
    dossier_action.add_argument(
        "--approve-manifest", action="store_true", help="approve the current print_manifest.json (content-bound)"
    )
    dossier_action.add_argument(
        "--pdf", action="store_true", help="export the staged combined print-set PDF (gated on approvals)"
    )
    dossier_action.add_argument(
        "--approve-pdf", action="store_true", help="approve the staged PDF then promote the XLSM/PDF pair"
    )
    p_dossier.add_argument("--start", help="chainage range start")
    p_dossier.add_argument("--end", help="chainage range end")
    p_dossier.add_argument("--k-class", choices=["K95", "K98"], help="K class")
    p_dossier.add_argument("--range-id", help="range id; required with --fill/--pdf/--approve-pdf")
    p_dossier.add_argument(
        "--templates", type=Path, help="templates root (default repo templates/)"
    )
    p_dossier.add_argument(
        "--template", type=Path, help="explicit template path (--select/--fill/--manifest/--approve-pdf)"
    )
    p_dossier.add_argument(
        "--draft",
        action="store_true",
        help="force DRAFT marking; default auto when the run is unresolved",
    )
    p_dossier.add_argument(
        "--staged", type=Path, help="staged .xlsm path (default latest under dossier/staging)"
    )
    p_dossier.add_argument(
        "--pdf-path", type=Path, help="staged .pdf path (--approve-pdf; default latest)"
    )
    p_dossier.add_argument(
        "--reviewer", default="human", help="reviewer name for approval tokens"
    )
    p_dossier.set_defaults(func=_cmd_dossier)

    return parser


def _reconfigure_utf8() -> None:
    """Make console prints safe for Vietnamese paths (WR-07).

    Run dir slugs and labels keep original Unicode (ING-06 ensure_ascii False), so
    printing them to a cp1252 console (the Windows default) raises
    UnicodeEncodeError. Reconfiguring stdout/stderr to UTF-8 once in the driver
    fixes every subcommand without the user needing PYTHONUTF8=1.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            # not a TextIOWrapper (e.g. redirected/captured), or encoding rejected
            pass


def main(argv: list[str] | None = None) -> int:
    _reconfigure_utf8()
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
