"""Offline regression for the "nối nét thấp" junction rule.

Runs the real low-line defuns from autolisp/hoang_566.lsp through the bounded
evaluator in check_cpdg_boundary.py (loaded via check_kl_export.py), against a
synthetic drawing. Never loads AutoCAD and never reads a drawing.

Rule under test: at a junction, sweep counterclockwise starting from the ray
OPPOSITE the actual incoming stroke and take the first eligible outgoing
branch. The left-start selection and the rightward-availability filter stay as
they were.

Run: uv run --no-sync python -X utf8 scripts/check_low_line.py
"""

from pathlib import Path
import importlib.util
import math
import sys

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "kl_check", ROOT / "scripts" / "check_kl_export.py"
)
kl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kl)
ev = kl.ev

# Not in the shared HELPERS table; loaded here from the same production source.
LOW_HELPERS = (
    "tb-cross tb-param tb-xing tb-uniq-num tb-node-at tb-add-node tb-out tb-probe "
    "tb-hit-p tb-low-p tb-best tb-index-live tb-comp tb-start tb-walk tb-low-paths "
    "tb-low-has tb-low-demo"
).split()


def lisp_last(items):
    """AutoLISP last: the final element, not the final cons cell."""
    return items[-1] if items else None


def lisp_angle(a, b):
    """AutoLISP angle: XY heading from a to b in [0, 2*pi)."""
    return math.atan2(b[1] - a[1], b[0] - a[0]) % (2.0 * math.pi)


def host():
    helpers, env, out = kl.drawing_host(kl.Drawing())
    body = kl.load_source()
    for name in LOW_HELPERS:
        helpers[name] = ev.read_form(body(name))
    env["last"] = lisp_last
    env["angle"] = lisp_angle
    return helpers, env, out


def low_paths(helpers, env, items, tol=0.05):
    return ev.invoke("tb-low-paths", [items, tol], env, helpers) or []


def best(helpers, env, cands, direction, tol=0.05):
    return ev.invoke("tb-best", [cands, direction, tol], env, helpers)


def same(got, want):
    return (
        len(got) >= 2
        and len(want) >= 2
        and abs(got[0] - want[0]) <= 1e-6
        and abs(got[1] - want[1]) <= 1e-6
    )


def case_west_arrival(helpers, env):
    """Arrival westward at a left-only fork takes the upper (CCW) branch."""
    got = low_paths(
        helpers,
        env,
        [
            ["main", [[-4.0, 0.0, 0.0], [-4.0, 4.0, 0.0], [2.0, 4.0, 0.0],
                      [2.0, 2.0, 0.0], [0.0, 2.0, 0.0]]],
            ["upper", [[0.0, 2.0, 0.0], [-1.0, 3.0, 0.0]]],
            ["lower", [[0.0, 2.0, 0.0], [-1.0, 1.0, 0.0]]],
        ],
    )
    assert len(got) == 1, got
    path, ids = got[0]
    assert same(path[0], [-4.0, 0.0]), path
    assert same(path[-1], [-1.0, 3.0]), path
    assert "upper" in ids and "lower" not in ids, ids


def case_east_arrival(helpers, env):
    """Arrival eastward: reverse ray west, so a downward branch comes first."""
    got = low_paths(
        helpers,
        env,
        [
            ["main", [[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]]],
            ["down", [[2.0, 0.0, 0.0], [3.0, -1.0, 0.0]]],
            ["straight", [[2.0, 0.0, 0.0], [4.0, 0.0, 0.0]]],
            ["up", [[2.0, 0.0, 0.0], [3.0, 1.0, 0.0]]],
        ],
    )
    assert len(got) == 1, got
    path, ids = got[0]
    assert same(path[-1], [3.0, -1.0]), path
    assert "down" in ids and "straight" not in ids and "up" not in ids, ids


def main():
    helpers, env, out = host()
    case_west_arrival(helpers, env)
    case_east_arrival(helpers, env)
    print(
        "PASS: real low-line defuns: a westward arrival at a left-only fork "
        "takes the upper (CCW) branch and an eastward arrival takes the "
        "downward branch, both through tb-low-paths -> tb-walk -> tb-best"
    )
    print(
        "OFFLINE ONLY: bounded helper evaluation with a local angle/last stub; "
        "AutoCAD was not run and no drawing or DWG was read. Host UAT pending."
    )


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, KeyError, StopIteration) as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
