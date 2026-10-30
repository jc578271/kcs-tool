"""Offline regression for the "nối nét thấp" junction rule.

Runs the real low-line defuns from autolisp/hoang_566.lsp through the bounded
evaluator in check_cpdg_boundary.py (loaded via check_kl_export.py), against a
synthetic drawing. Never loads AutoCAD and never reads a drawing.

Rule under test: each component starts at its actual minimum-X source point
(ties choose lower Y), takes the first eligible ray counterclockwise from the
reverse incoming ray, and stops at its first actual maximum-X node. The back ray
is last in that sweep: a dead end returns on its incoming source edge, while
near-duplicate copies cannot masquerade as forward branches. A trace that repeats
a directed edge before maximum X is refused, never returned as a prefix.

Run: uv run --no-sync python -X utf8 scripts/check_low_line.py
"""

from pathlib import Path
import copy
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
    "tb-hit-p tb-low-p tb-best tb-index-live tb-comp tb-start tb-low-refusal tb-walk tb-low-paths "
    "tb-low-bands tb-low-one "
    "tb-low-has tb-low-demo"
).split()


def lisp_last(items):
    """AutoLISP last: the final element, not the final cons cell."""
    return items[-1] if items else None


def lisp_angle(a, b):
    """AutoLISP angle: XY heading from a to b in [0, 2*pi)."""
    return math.atan2(b[1] - a[1], b[0] - a[0]) % (2.0 * math.pi)


def host(drawing=None):
    helpers, env, out = kl.drawing_host(drawing if drawing is not None else kl.Drawing())
    body = kl.load_source()
    for name in LOW_HELPERS:
        helpers[name] = ev.read_form(body(name))
    env["last"] = lisp_last
    env["*tb-low-diag*"] = None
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
    """Preserve the west-arrival oracle and return a max-reaching permutation path."""
    upper = [0, 1, [0.0, 2.0], [-1.0, 3.0], "upper"]
    lower = [1, 2, [0.0, 2.0], [-1.0, 1.0], "lower"]
    assert best(helpers, env, [upper, lower], [-1.0, 0.0])[4] == "upper"
    got = low_paths(helpers, env, [
        ["main", [[-4.0, 0.0, 0.0], [0.0, 0.0, 0.0], [4.0, 0.0, 0.0]]],
        ["down", [[0.0, 0.0, 0.0], [0.0, -1.0, 0.0], [4.0, -1.0, 0.0]]],
    ])
    assert len(got) == 1, got
    path, ids = got[0]
    assert same(path[0], [-4.0, 0.0]) and same(path[-1], [4.0, -1.0]), path
    assert "down" in ids and "main" in ids, ids
    return path


def case_east_arrival(helpers, env):
    """East arrival takes the first downward ray and returns from its dead end."""
    down = [0, 1, [2.0, 0.0], [3.0, -1.0], "down"]
    straight = [1, 2, [2.0, 0.0], [4.0, 0.0], "straight"]
    up = [2, 3, [2.0, 0.0], [3.0, 1.0], "up"]
    assert best(helpers, env, [down, straight, up], [1.0, 0.0])[4] == "down"
    got = low_paths(helpers, env, [
        ["main", [[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]]],
        ["down", [[2.0, 0.0, 0.0], [3.0, -1.0, 0.0]]],
        ["straight", [[2.0, 0.0, 0.0], [4.0, 0.0, 0.0]]],
        ["up", [[2.0, 0.0, 0.0], [3.0, 1.0, 0.0]]],
    ])
    assert len(got) == 1, got
    assert [tuple(point[:2]) for point in got[0][0]] == [
        (0.0, 0.0), (2.0, 0.0), (3.0, -1.0), (2.0, 0.0), (4.0, 0.0),
    ], got
    assert set(got[0][1]) == {"main", "down", "straight"}, got


def case_direct_angles(helpers, env):
    """Exact rays: reverse-ray CCW ordering, oblique and wraparound."""
    east = [0, 1, [0.0, 0.0], [1.0, 0.0], "east"]
    south = [1, 2, [0.0, 0.0], [0.0, -1.0], "south"]
    # Incoming NW reverses to SE; east is 45 degrees CCW away, south 315.
    assert best(helpers, env, [east, south], [-1.0, 1.0])[4] == "east"

    # Incoming SW reverses to NE; north is 45 degrees away, east is 315.
    # The reference ray must itself be normalized before subtracting headings.
    north = [2, 3, [0.0, 0.0], [0.0, 1.0], "north"]
    assert best(helpers, env, [east, north], [-1.0, -1.0])[4] == "north", (
        "southwest arrival must not leave a negative sweep"
    )
    assert best(helpers, env, [east, north], [0.0, -1.0])[4] == "north", (
        "south arrival must preserve the zero-angle north continuation"
    )

    # Incoming east reverses to west (180 degrees). A heading of 170 degrees
    # must give a 350-degree sweep, not win with a negative sweep.
    def at(deg, name):
        rad = math.radians(deg)
        return [0, 1, [1.0, 0.0], [1.0 + math.cos(rad), math.sin(rad)], name]

    assert best(helpers, env, [at(170.0, "nw"), at(185.0, "ssw")],
                [1.0, 0.0])[4] == "ssw"

    # Equal angle stays deterministic under the existing tb-low-p tie-break.
    short = [0, 1, [0.0, 0.0], [0.0, -1.0], "short"]
    long = [1, 2, [0.0, 0.0], [0.0, -3.0], "long"]
    assert best(helpers, env, [short, long], [1.0, 0.0])[4] == "short"


def case_max_x_first_node(helpers, env):
    """Walk the first max-X node reached, not another endpoint at lower Y."""
    reps = [[x, y, 0.0] for x, y in (
        (0.0, 0.0), (3.0, 0.0), (4.0, 2.0), (2.0, 2.0),
        (1.0, 3.0), (5.0, 4.0), (3.0, 1.0), (5.0, -4.0),
    )]
    edges = [
        [0, 1, reps[0], reps[1], "lead-a"],
        [1, 2, reps[1], reps[2], "lead-b"],
        [2, 3, reps[2], reps[3], "lead-c"],
        [3, 4, reps[3], reps[4], "upper-a"],
        [4, 5, reps[4], reps[5], "upper-max"],
        [3, 6, reps[3], reps[6], "lower-a"],
        [6, 7, reps[6], reps[7], "lower-max"],
    ]
    component = list(range(len(edges)))
    start = ev.invoke("tb-start", [reps, edges, component], env, helpers)
    walk = ev.invoke("tb-walk", [reps, edges, component, start, 0.05], env, helpers)
    assert [tuple(point[:2]) for point in walk[0]] == [
        (0.0, 0.0), (3.0, 0.0), (4.0, 2.0), (2.0, 2.0),
        (1.0, 3.0), (5.0, 4.0),
    ], walk
    assert set(walk[1]) == {"lead-a", "lead-b", "lead-c", "upper-a", "upper-max"}, walk
    assert (5.0, -4.0) not in [tuple(point[:2]) for point in walk[0]], walk


def case_revisited_junction(helpers, env):
    """A repeated vertex or reverse bridge is not a repeated directed edge."""
    junction = [2.0, 0.0, 0.0]
    lead = ["lead", [[0.0, 0.0, 0.0], junction]]
    cases = [
        ([lead,
          ["down", [junction, [2.0, -1.0, 0.0]]],
          ["across", [[2.0, -1.0, 0.0], [3.0, -1.0, 0.0]]],
          ["return", [[3.0, -1.0, 0.0], junction]],
          ["exit", [junction, [5.0, 2.0, 0.0]]]],
         [(0.0, 0.0), (2.0, 0.0), (2.0, -1.0), (3.0, -1.0),
          (2.0, 0.0), (5.0, 2.0)]),
        ([lead,
          ["bridge", [junction, [4.0, 0.0, 0.0]]],
          ["down", [[4.0, 0.0, 0.0], [4.0, -1.0, 0.0]]],
          ["across", [[4.0, -1.0, 0.0], [5.0, -1.0, 0.0]]],
          ["up", [[5.0, -1.0, 0.0], [5.0, 1.0, 0.0]]],
          ["return", [[5.0, 1.0, 0.0], [4.0, 0.0, 0.0]]],
          ["exit", [junction, [6.0, 4.0, 0.0]]]],
         [(0.0, 0.0), (2.0, 0.0), (4.0, 0.0), (4.0, -1.0),
          (5.0, -1.0), (5.0, 1.0), (4.0, 0.0), (2.0, 0.0), (6.0, 4.0)]),
    ]
    for items, expected in cases:
        for sources in (items, [[name, list(reversed(points))]
                                for name, points in reversed(items)]):
            got = low_paths(helpers, env, sources)
            assert len(got) == 1, got
            assert [tuple(point[:2]) for point in got[0][0]] == expected, got
            assert set(got[0][1]) == {name for name, _points in items}, got


def case_back_ray_contacts(helpers, env):
    """A tolerance-merged duplicate is still the back ray, at survey coordinates too."""
    for ox, oy in ((0.0, 0.0), (431609.82951305, 2441095.92757881)):
        start, junction, end = [[ox + x, oy, 0.0] for x in (0.0, 2.0, 5.0)]
        items = [
            ["lead", [start, junction]],
            ["duplicate", [start, [ox + 2.000001, oy + 0.000001, 0.0]]],
            ["exit", [junction, end]],
        ]
        for sources in (items, list(reversed(items)),
                        [[name, list(reversed(points))] for name, points in items]):
            got = low_paths(helpers, env, sources)
            assert len(got) == 1, got
            assert got[0][0] == [start, junction, end], got
            assert set(got[0][1]) == {"lead", "exit"}, got


def case_refusal_diagnostics(helpers, env, out):
    """Report genuine refusals, not a successful return through a junction."""
    previous = env.get("*tb-low-diag*")
    env["*tb-low-diag*"] = True
    junction = [2.0, 0.0, 0.0]
    lead = ["lead", [[0.0, 0.0, 0.0], junction]]
    loop = [lead,
            ["down", [junction, [2.0, -1.0, 0.0]]],
            ["across", [[2.0, -1.0, 0.0], [3.0, -1.0, 0.0]]],
            ["return", [[3.0, -1.0, 0.0], junction]],
            ["exit", [junction, [5.0, 2.0, 0.0]]]]
    for items, reason, maximum, stop, next_point in (
        ([["vertical", [[0.0, 0.0, 0.0], [0.0, 2.0, 0.0]]]],
         "max-x-at-start-node", "0.00000000", "0.00000000,0.00000000", "nil"),
        ([["short", [[0.0, 0.0, 0.0], [0.03, 0.0, 0.0]]]],
         "all-edges-collapsed", "0.03000000", "0.00000000,0.00000000", "nil"),
        ([["zero", [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]]],
         "no-nonzero-segments", "0.00000000", "0.00000000,0.00000000", "nil"),
    ):
        before = len(out.notes)
        assert low_paths(helpers, env, items) == [], reason
        notes = [str(note) for note in out.notes[before:]
                 if "[H566 low-line refuse]" in str(note)]
        assert len(notes) == 1, (reason, notes)
        assert all(field in notes[0] for field in (
            "reason=" + reason, "min=(0.00000000,0.00000000)",
            "max-x=" + maximum, "stop=(" + stop + ")", "next=" + next_point,
        )), notes
    before = len(out.notes)
    assert len(low_paths(helpers, env, [lead])) == 1
    assert len(low_paths(helpers, env, loop)) == 1
    assert len(out.notes) == before, out.notes[before:]

    # Defensive cycle guard: an interior-face start, unlike tb-start's min-X,
    # repeats a directed edge even though this connected graph has an exit.
    reps = [[x, y, 0.0] for x, y in (
        (0, 0), (1, 0), (1, 1), (0, 1), (-1, -1), (2, -1),
    )]
    edges = [[a, b, reps[a], reps[b], str(index)]
             for index, (a, b) in enumerate(((0, 1), (1, 2), (2, 3),
                                            (3, 0), (0, 4), (0, 5)))]
    walk = ev.invoke("tb-walk", [reps, edges, list(range(len(edges))),
                                  [1, reps[1]], 0.05], env, helpers)
    assert not walk[0], walk
    assert "reason=repeated-directed-edge" in str(out.notes[-1]), out.notes
    before = len(out.notes)
    env["*tb-low-diag*"] = None
    assert low_paths(helpers, env, [["short", [[0.0, 0.0, 0.0],
                                             [0.03, 0.0, 0.0]]]]) == []
    assert len(out.notes) == before, out.notes[before:]
    env["*tb-low-diag*"] = previous


def case_south_arrival(helpers, env):
    """A southward arrival follows the first south ray, then returns to continue."""
    south = [0, 1, [0.0, 0.0], [0.0, -1.0], "south"]
    east = [1, 2, [0.0, 0.0], [1.0, 0.0], "east"]
    assert best(helpers, env, [south, east], [0.0, -1.0])[4] == "south"
    got = low_paths(helpers, env, [
        ["main", [[-2.0, 2.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 0.0]]],
        ["south", [[0.0, 0.0, 0.0], [0.0, -1.0, 0.0]]],
        ["east", [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]],
    ])
    assert len(got) == 1, got
    assert [tuple(point[:2]) for point in got[0][0]] == [
        (-2.0, 2.0), (0.0, 2.0), (0.0, 0.0), (0.0, -1.0),
        (0.0, 0.0), (1.0, 0.0),
    ], got
    assert set(got[0][1]) == {"main", "south", "east"}, got


def case_demo(helpers, env, out):
    """The six real tb-low-demo examples still pass (they only print failures)."""
    ev.invoke("tb-low-demo", [], env, helpers)
    failures = [note for note in out.notes if "failed" in str(note)]
    assert not failures, failures


def case_permutations(helpers, env, reference):
    """Item order and point-list direction do not change the path."""
    permuted = low_paths(
        helpers,
        env,
        [
            ["down", [[4.0, -1.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, 0.0]]],
            ["main", [[4.0, 0.0, 0.0], [0.0, 0.0, 0.0], [-4.0, 0.0, 0.0]]],
        ],
    )
    assert len(permuted) == 1, permuted
    path = permuted[0][0]
    assert len(path) == len(reference), (path, reference)
    assert all(same(a, b) for a, b in zip(path, reference)), (path, reference)


def case_shapes(helpers, env):
    """Empty, tolerance, T/intersection/overlap noding and max-X loop shapes."""
    assert low_paths(helpers, env, []) == []
    assert low_paths(helpers, env, [["z", [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]]]) == []

    split = low_paths(helpers, env, [
        ["a", [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]],
        ["b", [[10.0, 0.0, 0.0], [11.0, 0.0, 0.0]]],
    ])
    assert len(split) == 2, split
    assert all(len(path) == 2 for path, _ids in split), split

    near = low_paths(helpers, env, [
        ["a", [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]],
        ["b", [[1.03, 0.0, 0.0], [2.0, 0.0, 0.0]]],
    ])
    assert len(near) == 1, near
    assert same(near[0][0][-1], [2.0, 0.0]), near

    wide = low_paths(helpers, env, [
        ["a", [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]],
        ["b", [[1.2, 0.0, 0.0], [2.0, 0.0, 0.0]]],
    ])
    assert len(wide) == 2, wide

    tee = low_paths(helpers, env, [
        ["main", [[0.0, 0.0, 0.0], [4.0, 0.0, 0.0]]],
        ["stem", [[2.0, 0.0, 0.0], [2.0, 1.0, 0.0]]],
    ])
    assert len(tee) == 1 and [tuple(p[:2]) for p in tee[0][0]] == [
        (0.0, 0.0), (2.0, 0.0), (4.0, 0.0)
    ], tee

    crossing = low_paths(helpers, env, [
        ["diagonal-a", [[0.0, 0.0, 0.0], [4.0, 4.0, 0.0]]],
        ["diagonal-b", [[0.0, 4.0, 0.0], [4.0, 0.0, 0.0]]],
    ])
    assert len(crossing) == 1 and all(
        same(point, expected) for point, expected in zip(
            crossing[0][0], [(0.0, 0.0), (2.0, 2.0), (4.0, 0.0)], strict=True
        )
    ), crossing

    overlap = low_paths(helpers, env, [
        ["long", [[0.0, 0.0, 0.0], [5.0, 0.0, 0.0]]],
        ["inside", [[2.0, 0.0, 0.0], [4.0, 0.0, 0.0]]],
    ])
    assert len(overlap) == 1 and [tuple(p[:2]) for p in overlap[0][0]] == [
        (0.0, 0.0), (2.0, 0.0), (4.0, 0.0), (5.0, 0.0)
    ], overlap

    loop = low_paths(helpers, env, [
        ["ab", [[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]]],
        ["bc", [[2.0, 0.0, 0.0], [1.0, 2.0, 0.0]]],
        ["ca", [[1.0, 2.0, 0.0], [0.0, 0.0, 0.0]]],
    ])
    assert len(loop) == 1 and len(loop[0][0]) == 2, loop
    assert same(loop[0][0][0], [0.0, 0.0]) and same(loop[0][0][-1], [2.0, 0.0]), loop


def case_direction_resets(helpers, env):
    """Each component starts +X after a prior component ends southeastward."""
    previous_best = helpers["tb-best"]
    helpers["tb-best-original"] = previous_best
    directions = []
    helpers["tb-best"] = ev.read_form(
        "(defun tb-best (cands dir tol) (record-low-direction dir) "
        "(tb-best-original cands dir tol))"
    )
    env["record-low-direction"] = lambda direction: directions.append(list(direction))
    got = low_paths(helpers, env, [
        ["lead", [[-10.0, 2.0, 0.0], [-9.0, 0.0, 0.0]]],
        ["ab", [[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]]],
        ["bc", [[2.0, 0.0, 0.0], [0.0, 2.0, 0.0]]],
        ["ca", [[0.0, 2.0, 0.0], [0.0, 0.0, 0.0]]],
    ])
    assert len(got) == 2, got
    lead = [path for path, _ids in got if same(path[0], [-10.0, 2.0])]
    loop = [path for path, _ids in got if same(path[0], [0.0, 0.0])]
    assert len(lead) == 1 and len(loop) == 1, got
    assert same(lead[0][-1], [-9.0, 0.0]), lead[0]
    assert same(loop[0][1], [2.0, 0.0]), loop[0]
    assert directions == [[1.0, 0.0], [1.0, 0.0]], directions
    helpers["tb-best"] = previous_best
    helpers.pop("tb-best-original")
    env.pop("record-low-direction")


def run_low_line_command(drawing, selected_layers, source_colors=None, routing_error=False):
    """Run the real Đánh cấp action through its registered synthetic host."""
    body = kl.load_source()
    helpers, env, out = host(drawing)
    for name in ("tb-open-pts tb-blocked-p tb-prefer-ed tb-lay-col tb-red-poly "
                 "tb-lays-wild tb-lays-blocked").split():
        helpers[name] = ev.read_form(body(name))
    helpers["h566-op-danhcap"] = ev.read_form(
        kl.without_defun(body("h566-op-danhcap"), "*error*")
    )
    if routing_error:
        helpers["tb-low-paths"] = ev.read_form(
            "(defun tb-low-paths (items tol) (test-low-line-route-error))"
        )

        def fail_route():
            raise ValueError("synthetic routing error")

        env["test-low-line-route-error"] = fail_route
        env["vl-catch-all-error-message"] = lambda _error: "synthetic routing error"
    if source_colors:
        native_tblsearch = env["tblsearch"]
        out.source_layer_records = {}

        def colored_tblsearch(table, name):
            record = native_tblsearch(table, name)
            if table == "LAYER" and record and name in source_colors:
                colored = [pair for pair in record if pair[0] != 62] + [(62, source_colors[name])]
                out.source_layer_records[name] = colored
                return colored
            return record

        env["tblsearch"] = colored_tblsearch

    window = [[-20.0, -250.0], [20.0, 20.0]]
    env.update({
        "*gui-from*": True,
        "*gui-win*": window,
        "*gui-lay*": [("Lý trình", "LYTRINH"),
                       ("Nối nét thấp", ",".join(selected_layers))],
        "*gui-rows*": None,
        "*cpdg-off*": None,
        "*cpdg-tk-off*": None,
        "*cpdg-rad*": 10.0,
    })
    out.vars.update({"OSMODE": 16383, "CMDACTIVE": 0, "CMDECHO": 1})
    env["*gui-zone*"] = [kl.Ename(name) for name in env["ssget"]("C", *window) or []]
    kl.run_body("h566-op-danhcap", env, helpers)
    return out


def case_leftmost_ccw_yellow():
    """Actual command proves extrema, first-ray refusal, and fixed result color."""
    def execute(segments, layers, colors=None, routing_error=False):
        drawing = kl.Drawing()
        drawing.add("guide", "LINE", "DONG", (0.0, -100.0, 0.0, 0.0))
        drawing.add("station", "TEXT", "LYTRINH", (-1.0, -201.0, 1.0, -200.0),
                    text="Km35+0.00", text_x=0.0)
        for name, layer, start, end in segments:
            drawing.add(name, "LINE", layer, (*start, *end))
        drawing.add("old-result", "LWPOLYLINE", "H566_noinetthap",
                    (8.0, -8.0, 9.0, -8.0))
        drawing.ents["old-result"]["pairs"].extend([
            (62, 5), (90, 2), (70, 0), (10, [8.0, -8.0, 0.0]),
            (10, [9.0, -8.0, 0.0])
        ])
        assert kl.register_guide(drawing, "guide", "station")
        before = copy.deepcopy(drawing.ents)
        out = run_low_line_command(drawing, layers, colors, routing_error)
        assert all(drawing.ents[name] == ent for name, ent in before.items())
        return drawing, out

    def result_vertices(drawing, out):
        assert len(out.created) == 1, (out.created, out.notes)
        result = drawing.ents[out.created[0]]
        vertices = [tuple(pair[1:3]) if len(pair) > 2 else tuple(pair[1][:2])
                    for pair in result["pairs"] if pair[0] == 10]
        assert result["lay"] == "H566_noinetthap", result
        assert next(pair[1] for pair in result["pairs"] if pair[0] == 62) == 2, result
        assert not any(pair[0] == 420 for pair in result["pairs"]), result
        return vertices

    segments = [
        ("main-1", "SRC_A", (0.0, 3.0), (2.0, 2.0)),
        ("main-2", "SRC_A", (2.0, 2.0), (0.0, 0.0)),
        ("main-3", "SRC_A", (0.0, 0.0), (2.0, -2.0)),
        ("main-4", "SRC_A", (2.0, -2.0), (4.0, 0.0)),
        ("branch-1", "SRC_B", (2.0, -2.0), (1.0, -3.0)),
        ("branch-2", "SRC_B", (1.0, -3.0), (1.0, -4.0)),
        ("branch-3", "SRC_B", (1.0, -4.0), (5.0, -4.0)),
    ]
    expected = [(0.0, 0.0), (2.0, -2.0), (1.0, -3.0),
                (1.0, -4.0), (5.0, -4.0)]
    drawing, out = execute(segments, ["SRC_A", "SRC_B"], {"SRC_A": 1, "SRC_B": 4})
    assert result_vertices(drawing, out) == expected
    assert not any("[H566 low-line refuse]" in str(note) for note in out.notes), out.notes
    assert {name: next(pair[1] for pair in record if pair[0] == 62)
            for name, record in out.source_layer_records.items()} == {"SRC_A": 1, "SRC_B": 4}
    assert all((70, 0) in record for record in out.source_layer_records.values())

    reversed_sources = [(name, layer, end, start)
                        for name, layer, start, end in reversed(segments)]
    drawing, out = execute(reversed_sources, ["SRC_B", "SRC_A"],
                           {"SRC_A": 1, "SRC_B": 4})
    assert result_vertices(drawing, out) == expected

    drawing, out = execute([
        ("end", "SRC_A", (0.0, 0.0), (-1.0, 0.0)),
        ("leftmost-interior", "SRC_A", (-1.0, 0.0), (2.0, -1.0)),
        ("to-max", "SRC_A", (2.0, -1.0), (5.0, -1.0)),
    ], ["SRC_A"], {"SRC_A": 3})
    assert result_vertices(drawing, out) == [(-1.0, 0.0), (2.0, -1.0), (5.0, -1.0)]

    dead_end = [
        ("lead", "SRC_A", (0.0, 0.0), (2.0, 0.0)),
        ("first-dead-end", "SRC_A", (2.0, 0.0), (3.0, -1.0)),
        ("later-route", "SRC_A", (2.0, 0.0), (1.0, 1.0)),
        ("later-max", "SRC_A", (1.0, 1.0), (5.0, 1.0)),
    ]
    drawing, out = execute(dead_end, ["SRC_A"])
    assert result_vertices(drawing, out) == [
        (0.0, 0.0), (2.0, 0.0), (3.0, -1.0), (2.0, 0.0),
        (1.0, 1.0), (5.0, 1.0),
    ]
    assert not any("[H566 low-line refuse]" in str(note) for note in out.notes), out.notes

    loop = [
        ("lead", "SRC_A", (0.0, 0.0), (2.0, 0.0)),
        ("loop-1", "SRC_A", (2.0, 0.0), (2.0, -1.0)),
        ("loop-2", "SRC_A", (2.0, -1.0), (3.0, -1.0)),
        ("loop-3", "SRC_A", (3.0, -1.0), (3.0, 0.0)),
        ("loop-4", "SRC_A", (3.0, 0.0), (2.0, 0.0)),
        ("later-route", "SRC_A", (2.0, 0.0), (1.0, 2.0)),
        ("later-max", "SRC_A", (1.0, 2.0), (5.0, 3.0)),
    ]
    drawing, out = execute(loop, ["SRC_A"])
    assert result_vertices(drawing, out) == [
        (0.0, 0.0), (2.0, 0.0), (2.0, -1.0), (3.0, -1.0),
        (3.0, 0.0), (2.0, 0.0), (1.0, 2.0), (5.0, 3.0),
    ]
    assert not any("[H566 low-line refuse]" in str(note) for note in out.notes), out.notes

    drawing, out = execute(dead_end + [
        ("independent-valid", "SRC_A", (6.0, 0.0), (9.0, 0.0))
    ], ["SRC_A"])
    assert len(out.created) == 2, (out.created, out.notes)
    vertices = sorted(tuple(tuple(pair[1:3]) if len(pair) > 2 else tuple(pair[1][:2])
                            for pair in drawing.ents[name]["pairs"] if pair[0] == 10)
                      for name in out.created)
    assert vertices == [
        ((0.0, 0.0), (2.0, 0.0), (3.0, -1.0), (2.0, 0.0), (1.0, 1.0), (5.0, 1.0)),
        ((6.0, 0.0), (9.0, 0.0)),
    ], vertices
    assert all(next(pair[1] for pair in drawing.ents[name]["pairs"] if pair[0] == 62) == 2
               for name in out.created)

    drawing, out = execute([("valid-source", "SRC_A", (0.0, 0.0), (5.0, 0.0))],
                           ["SRC_A"], routing_error=True)
    assert out.created == [], (out.created, out.notes)


def case_registered_command():
    """Real Đánh cấp draws from saved circles, never rediscovers source TK."""
    body = kl.load_source()
    base = kl.Drawing()
    for x in (0.0, 100.0):
        guide, station = f"guide{x}", f"station{x}"
        base.add(guide, "LINE", "DONG", (x, -100.0, x, 0.0))
        # Deliberately far below the registered upper endpoint.
        base.add(station, "TEXT", "LYTRINH", (x - 1, -201.0, x + 1, -200.0),
                 text=f"Km{35 + int(x)}+0.00", text_x=x)
        assert kl.register_guide(base, guide, station)
        base.add(f"left{x}", "LINE", "NOI", (x - 4, -2.0, x, -2.0))
        base.add(f"right{x}", "LINE", f"NOI_R{int(x)}", (x, -2.0, x + 4, -2.0))
        base.add(f"secondary{x}", "TEXT", "LYTRINH",
                 (x + 7, -201.0, x + 8, -200.0), text="Km122+003.48")
    base.add("outside-circle", "LINE", "NOI", (30.0, -2.0, 34.0, -2.0))
    base.add("circle-corner", "LINE", "NOI", (8.0, 8.0, 9.0, 8.0))
    base.add("outside-zone", "LINE", "NOI", (-4.0, 3.0, 4.0, 3.0))
    expected = [tuple((x + dx, -2.0) for dx in (-4, 0, 4)) for x in (0.0, 100.0)]

    for state in ("visible", "off", "frozen", "deleted",
                  "bad-radius", "missing-pair", "markers-outside-zone"):
        drawing = copy.deepcopy(base)
        if state in ("off", "frozen"):
            drawing.lay_state["DONG"] = state
        elif state == "deleted":
            for name in tuple(drawing.ents):
                if drawing.ents[name]["lay"] in ("DONG", "TEXTK"):
                    drawing.ents.pop(name)
        helpers, env, out = host(drawing)
        for name in ("tb-open-pts tb-blocked-p tb-prefer-ed tb-lay-col tb-red-poly "
                     "tb-lays-wild tb-lays-blocked").split():
            helpers[name] = ev.read_form(body(name))
        helpers["h566-op-danhcap"] = ev.read_form(kl.without_defun(body("h566-op-danhcap"), "*error*"))
        if state == "missing-pair":
            for mark in ev.invoke("cp-reg-marks", [], env, helpers):
                if mark[1] == "BOTTOM":
                    drawing.ents.pop(mark[2])
        env.update({
            "*gui-from*": True,
            "*gui-win*": [[-20.0, -250.0], [140.0, 20.0]],
            "*gui-lay*": [("Lý trình", "LYTRINH"),
                           ("Nối nét thấp", "NOI,NOI_R0,NOI_R100")],
            "*gui-rows*": None,
            "*cpdg-off*": None,
            "*cpdg-tk-off*": None,
            "*cpdg-rad*": None if state == "bad-radius" else 10.0,
            # A stale diagnostic value from the user's drawing must be inert.
            "*h566-danhcap-no-cen*": True,
        })
        out.vars.update({"OSMODE": 16383, "CMDECHO": 1, "CMDACTIVE": 0})
        zone = ev.invoke("ssget", ["C", *env["*gui-win*"]], env, helpers)
        env["*gui-zone*"] = [kl.Ename(name) for name in zone
                               if name != "outside-zone"
                               and not (state == "markers-outside-zone"
                                        and drawing.ents[name]["typ"] == "SOLID")]
        before = copy.deepcopy(drawing.ents)
        forbidden_calls = []

        def forbidden(name):
            def fail(*_args):
                forbidden_calls.append(name)
                raise AssertionError(f"registered Đánh cấp called {name}")
            return fail

        # Remove helper definitions too: evaluator dispatch prefers them to env.
        for name in ("cp-st-ev cp-st-resolve cp-st-dongs cpg-off cpg-tk-off "
                     "cpg-offset cpg-tk-offset cpg-dong-x").split():
            helpers.pop(name, None)
            env[name] = forbidden(name)
        entget = env["entget"]

        def registered_entget(name, *apps):
            assert not str(name).startswith("guide"), "read source TK after registration"
            return entget(name, *apps)

        env["entget"] = registered_entget
        kl.run_body("h566-op-danhcap", env, helpers)
        assert not forbidden_calls, (state, forbidden_calls)
        assert all(drawing.ents[name] == ent for name, ent in before.items()), state
        assert out.vars["OSMODE"] == 16383 and out.vars["CMDECHO"] == 1
        valid = state in ("visible", "off", "frozen", "deleted")
        got = []
        for name in out.created:
            ent = drawing.ents[name]
            assert ent["typ"] == "LWPOLYLINE" and ent["lay"] == "H566_noinetthap", ent
            got.append(tuple(tuple(p[1:3]) if len(p) > 2 else tuple(p[1][:2])
                             for p in ent["pairs"] if p[0] == 10))
        assert sorted(got) == (expected if valid else []), (state, got, out.notes)
        assert not any("Bỏ qua lý trình" in str(note) for note in out.notes), out.notes
        if valid:
            assert any("đã vẽ 2 nét mới từ 4 nét thẳng" in str(note)
                       for note in out.notes), out.notes


def case_offscreen_window():
    """A picked window larger than the view keeps every section it owns.

    A native Crossing selection only returns geometry the drawing area shows.
    The restored view after the shared capture shows the left section only, so
    a second selection would silently drop the right one; the captured zone and
    the view-fitted capture must decide instead.
    """
    body = kl.load_source()
    base = kl.Drawing()
    for x in (0.0, 5000.0):
        guide, station = f"guide{x}", f"station{x}"
        base.add(guide, "LINE", "DONG", (x, -100.0, x, 0.0))
        base.add(station, "TEXT", "LYTRINH", (x - 1, -201.0, x + 1, -200.0),
                 text=f"Km{35 + int(x)}+0.00", text_x=x)
        assert kl.register_guide(base, guide, station)
        base.add(f"left{x}", "LINE", "NOI", (x - 4, -2.0, x, -2.0))
        base.add(f"right{x}", "LINE", "NOI", (x, -2.0, x + 4, -2.0))
    window = [[-20.0, -250.0], [5040.0, 20.0]]
    expected = sorted(tuple((x + dx, -2.0) for dx in (-4, 0, 4)) for x in (0.0, 5000.0))

    def visibility_model(out, base_ssget):
        """Crossing sees only the left section until a window zoom runs."""
        calls = []

        def select(mode, *args):
            if mode != "C":
                return base_ssget(mode, *args)
            calls.append(args)
            zoomed = any(str(cmd[0]).upper() == "_.ZOOM" and str(cmd[1]).upper() == "_W"
                         for cmd in out.commands)
            got = base_ssget(mode, *args) or []
            if zoomed:
                return got
            return [name for name in got
                    if base.ents[name]["box"][0] < 1000.0] or None

        return select, calls

    # GUI: the captured zone is authoritative, so the command selects nothing.
    helpers, env, out = host(base)
    for name in ("tb-open-pts tb-blocked-p tb-prefer-ed tb-lay-col tb-red-poly "
                 "tb-lays-wild tb-lays-blocked").split():
        helpers[name] = ev.read_form(body(name))
    helpers["h566-op-danhcap"] = ev.read_form(kl.without_defun(body("h566-op-danhcap"), "*error*"))
    native_ssget = env["ssget"]
    env["ssget"], crossing = visibility_model(out, native_ssget)
    env.update({
        "*gui-from*": True,
        "*gui-win*": window,
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Nối nét thấp", "NOI")],
        "*gui-rows*": None,
        "*cpdg-off*": None,
        "*cpdg-tk-off*": None,
        "*cpdg-rad*": 10.0,
    })
    out.vars.update({"OSMODE": 16383, "CMDECHO": 1, "CMDACTIVE": 0})
    env["*gui-zone*"] = [kl.Ename(name) for name in native_ssget("C", *window) or []]
    kl.run_body("h566-op-danhcap", env, helpers)
    got = sorted(tuple(tuple(p[1:3]) if len(p) > 2 else tuple(p[1][:2])
                       for p in base.ents[name]["pairs"] if p[0] == 10)
                 for name in out.created)
    assert got == expected, (got, out.notes)
    assert crossing == [], ("a GUI window must not re-select", crossing)

    # Command line: no captured zone, so the same box is fitted into view first.
    drawing = copy.deepcopy(base)
    h2, e2, o2 = host(drawing)
    native_ssget2 = e2["ssget"]
    e2["ssget"], crossing2 = visibility_model(o2, native_ssget2)
    e2["*gui-from*"] = None
    o2.vars.update({"OSMODE": 16383, "CMDACTIVE": 0})
    ss = ev.invoke("cp-window-ssget", window + [["LINE"], ["NOI"]], e2, h2)
    assert sorted(str(name) for name in ss or []) == \
        ["left0.0", "left5000.0", "right0.0", "right5000.0"], ss
    assert len(crossing2) == 1, crossing2
    verbs = [str(cmd[0]).upper() + " " + str(cmd[1]).upper() for cmd in o2.commands]
    assert "_.ZOOM _W" in verbs, verbs
    assert verbs[-1] in ("_.ZOOM _C", "_.ZOOM _P"), verbs
    assert o2.vars["OSMODE"] == 16383, o2.vars
    return got


def case_band_equivalence():
    """Broad-phase partitioning must match the untouched all-pairs geometry."""
    import random

    helpers, env, _ = host()

    def canonical(paths):
        return sorted((tuple(tuple(p) for p in path), tuple(sorted(ids)))
                      for path, ids in paths or [])

    for seed in range(10):
        items = []
        for index, (x, y) in enumerate(((0, 0), (0, 100), (100, 0), (100, 100))):
            # Mid-edge contact, a fork, equal projection bounds and duplicates.
            for suffix, pts in (
                ("a", [(0, 0), (4, 0)]), ("b", [(2, 0), (2, -1), (4, -1)]),
                ("c", [(0, 0), (4, 0)]), ("near", [(4.03, 0), (6, 0)]),
            ):
                items.append([f"{index}{suffix}", [[x + a, y + b, 0.0] for a, b in pts]])
        if seed % 2:
            # A long source really spans the bands: it must keep them together.
            items.append(["span", [[-1.0, 0.0, 0.0], [107.0, 0.0, 0.0]]])
        random.Random(seed).shuffle(items)
        for index, item in enumerate(items):
            if (seed + index) % 3 == 0:
                item[1].reverse()
        before = copy.deepcopy(items)
        expected = ev.invoke("tb-low-one", [items, 0.05], env, helpers)
        assert canonical(low_paths(helpers, env, items)) == canonical(expected), seed
        assert items == before, "partitioning mutated input geometry"


def case_many_sections():
    """Count real Lisp work, not wall time: separated sections must stay separate."""
    measured = []
    for count in (8, 16, 32, 64):
        helpers, env, _ = host()
        ops = {"split": 0, "edge_visits": 0, "key_compare": 0, "disk": 0}
        for name, counter in (("tb-param", "split"), ("tb-xing", "split"),
                              ("tb-out", "edge_visits"), ("cpg-disk", "disk")):
            helpers["counted-" + name] = helpers.pop(name)

            def counted(*args, name=name, counter=counter):
                ops[counter] += len(args[0]) if name == "tb-out" else 1
                return ev.invoke("counted-" + name, list(args), env, helpers)

            env[name] = counted
        base_eq = env["="]

        def key_eq(a, b):
            if isinstance(a, str) and "|" in a and isinstance(b, str) and "|" in b:
                ops["key_compare"] += 1
            return base_eq(a, b)

        env["="] = key_eq
        items, marks, centres, boxes = [], [], [], []
        for i in range(count):
            x, y = (i % 4) * 100.0, (i // 4) * 100.0
            items.extend([[f"{i}a", [[x, y, 0.0], [x + 4, y, 0.0]]],
                          [f"{i}b", [[x + 4, y, 0.0], [x + 8, y, 0.0]]]])
            for role in ("TOP", "BOTTOM", "TAG"):
                marks.append([f"{i}|guide", role, kl.Ename(f"{i}-{role}"), str(i),
                              "guide", "DONG", "LT", str(i), [x, y, 0.0],
                              [x, y - 20, 0.0], x])
            centres.append([x, y])
            boxes.append([kl.Ename(str(i)), x, y, x + 8, y])
        recs = ev.invoke("cp-reg-recs", [marks], env, helpers)
        assert [r[10] for r in recs] == [str(i) for i in range(count)], recs
        assert ev.invoke("cp-k98-only-in-circles", [boxes, centres, 10.0], env, helpers) == boxes
        paths = low_paths(helpers, env, items)
        expected = sorted(tuple((x + dx, y, 0.0) for dx in (0, 4, 8)) for x, y in centres)
        assert sorted(tuple(map(tuple, path)) for path, _ in paths) == expected, paths
        # Old 32-section costs: 3072 key comparisons, 12096 split probes,
        # and 14336 edge visits, despite no contact between separate sections.
        assert ops["key_compare"] < count * 40, ops
        assert ops["split"] <= count * 10, ops
        assert ops["edge_visits"] <= count * 40, ops
        assert ops["disk"] <= count * (count + 1) // 2, ops
        measured.append((count, dict(ops)))
        ops["disk"] = 0
        assert ev.invoke("cp-k98-in-circles", [boxes[0], centres, 10.0], env, helpers)
        assert ops["disk"] == 1, ops  # Stop as soon as an exact circle hit is known.
    return measured


def case_perf_clock():
    helpers, env, out = host()
    out.vars["MILLISECS"] = 1000
    tick = ev.invoke("h566-perf", ["start", None], env, helpers)
    out.vars["MILLISECS"] = 2250
    assert ev.invoke("h566-perf", ["normal", tick], env, helpers) == 2250
    assert "1.250s" in out.notes[-1], out.notes
    out.vars["MILLISECS"] = -2147483640
    ev.invoke("h566-perf", ["wrap", 2147483640], env, helpers)
    assert "0.016s" in out.notes[-1], out.notes


def main():
    case_perf_clock()
    helpers, env, out = host()
    reference = case_west_arrival(helpers, env)
    case_east_arrival(helpers, env)
    case_south_arrival(helpers, env)
    case_direct_angles(helpers, env)
    case_demo(helpers, env, out)
    case_permutations(helpers, env, reference)
    case_shapes(helpers, env)
    case_max_x_first_node(helpers, env)
    case_revisited_junction(helpers, env)
    case_back_ray_contacts(helpers, env)
    case_refusal_diagnostics(helpers, env, out)
    case_direction_resets(helpers, env)
    case_leftmost_ccw_yellow()
    case_registered_command()
    case_offscreen_window()
    case_band_equivalence()
    measured = case_many_sections()
    print("Many-section operation counts:", measured)
    print(
        "PASS: parsed low-line Lisp starts at actual min-X, follows the first "
        "reverse-ray CCW branch through revisited junctions/reverse bridges to "
        "the first max-X node, returns along source dead ends, distinguishes "
        "tolerance-merged back rays, and refuses directed-edge cycles "
        "and routing errors without fallback copies, and creates only ACI-2 output; "
        "west/east/south/oblique/wrap/equal-angle oracles, all six tb-low-demo cases, "
        "source/layer permutation, endpoint and refusal cases, 0.03/0.2 gap policy, "
        "T/crossing/overlap noding and direction reset also pass. Real Đánh cấp "
        "retains registered-circle, source-TK, visibility, captured-zone and "
        "off-screen selection coverage; separated XY bands preserve duplicates, "
        "input tie order and geometry without global all-pairs joining"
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
