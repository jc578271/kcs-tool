"""Thin argparse driver over kcs_core. No business logic here; the same core
functions are wrapped by the MCP driver in Phase 6."""

import argparse
import sys
from pathlib import Path

from kcs_core.run import StartRunError, start_run, verify_sources
from kcs_core.station import Ambiguous, NamedPeg, Station, parse_station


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
    target = Path(args.run)
    if not target.exists():
        # treat the argument as a run_id under cwd/runs/ (D-13)
        target = Path.cwd() / "runs" / args.run
    try:
        status = verify_sources(target)
    except FileNotFoundError:
        print(f"no such run: {target}", file=sys.stderr)
        return 1
    print(status)
    return 0 if status == "active" else 2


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

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
