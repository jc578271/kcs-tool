"""Thin argparse driver over kcs_core. No business logic here; the same core
functions are wrapped by the MCP driver in Phase 6."""

import argparse
import sys
from pathlib import Path

from kcs_core.calc import VolumeError, compute_aea
from kcs_core.result import load_tabular, write_volume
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
