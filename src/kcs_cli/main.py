"""Thin argparse driver over kcs_core. No business logic here; the same core
functions are wrapped by the MCP driver in Phase 6."""

import argparse
import json
import shutil
import sys
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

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
from kcs_core.profile import (
    MappingProfile,
    ProfileError,
    RoleRule,
    confirm_section,
    effective_gap_tolerance,
    load_profile,
)
from kcs_core.result import (
    load_tabular,
    write_areas,
    write_profile,
    write_sections,
    write_volume,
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


def _resolve_run(run: str) -> Path:
    target = Path(run)
    if not target.exists():
        # treat the argument as a run_id under cwd/runs/ (D-13)
        target = Path.cwd() / "runs" / run
    return target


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
