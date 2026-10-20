"""Offline behavioral check for the Ly Trinh KL CSV export (cpg-export).

Runs the real AutoLISP defuns from autolisp/hoang_566.lsp through the bounded
evaluator in check_cpdg_boundary.py, against a stubbed host and a synthetic
drawing. Never loads AutoCAD and never reads a drawing.

Run: uv run --no-sync python -X utf8 scripts/check_kl_export.py
"""

from pathlib import Path
from types import SimpleNamespace
import fnmatch
import importlib.util
import sys

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "cpdg_check", ROOT / "scripts" / "check_cpdg_boundary.py"
)
ev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ev)

SRC = ROOT / "autolisp" / "hoang_566.lsp"


def load_source():
    raw = SRC.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and raw.count(b"\xef\xbb\xbf") == 1, "one BOM"
    assert raw.count(b"\n") == raw.count(b"\r\n"), "CRLF only"
    text = raw[3:].decode("utf-8")
    code = ev.strip_lisp(text)
    depth = 0
    for char in code:
        depth += (char == "(") - (char == ")")
        assert depth >= 0, "unexpected closing parenthesis"
    assert depth == 0, "unbalanced Lisp"

    def body(name):
        start, end = ev.defun_span(code, name)
        return text[start:end]

    return body


HELPERS = """
cpg-ati cpg-at cpg-flat-l cpg-cut-k cpg-flat cpg-oknum cpg-allnum cpg-intlen
cpg-num cpg-station-m cpg-near cpg-own cpg-cen cpg-bind cpg-disk cpg-x-hit cpg-tim-near
cpg-dup-x cpg-fixed cpg-cell cpg-to-m2 cpg-dq-l cpg-csv-f cpg-csv cpg-safe-lay
cpg-dong-x cpg-dong cpg-offset cpg-pick cpg-cens cpg-disk-demo
kg-text-x kg-chain kg-chain-x kg-low-end kg-sep kg-keep
tb-pt tb-segs tb-lwverts tb-closed-p bc-mid bc-meet bc-lay-esc bc-lay-str bc-lay-has bc-records
lt-gui-rows lt-gui-stat lt-gui-bind lt-gui-run c:CPDGX
gui-seed gui-stat gui-bind gui-dong-dx gui-src gui-fill tb-noi-lab gui-lay-get gui-lay-put
""".split()


class Ename(str):
    """Distinguish synthetic entity names from ordinary AutoLISP strings."""


class Drawing:
    """Minimal entity table. Geometry is synthetic, not read from any DWG."""

    def __init__(self):
        self.ents = {}
        self.area = {}

    def add(self, name, typ, lay, box, closed=None, text=None, area=None, text_x=None):
        pairs = [(0, typ), (8, lay)]
        if closed is not None:
            pairs.append((70, 1 if closed else 0))
        if text is not None:
            x = (box[0] + box[2]) / 2 if text_x is None else text_x
            pairs.extend([(1, text), (10, [x, (box[1] + box[3]) / 2, 0.0])])
        if typ == "LINE":
            pairs.extend([(10, [box[0], box[1], 0.0]), (11, [box[2], box[3], 0.0])])
        self.ents[name] = {"typ": typ, "lay": lay, "pairs": pairs}
        self.ents[name]["box"] = box
        if area is not None:
            self.area[name] = area

    def match(self, name, flt):
        ent = self.ents[name]
        for code, want in flt or []:
            have = ent["typ"] if code == 0 else ent["lay"] if code == 8 else None
            if have is None:
                return False
            if not any(have.lower() == item.lower() for item in want.split(",")):
                return False
        return True


def drawing_host(drawing):
    body = load_source()
    helpers = {name.lower(): ev.read_form(body(name)) for name in HELPERS + ["cpg-export"]}
    env = ev.environment()
    out = SimpleNamespace(
        lines=[],
        notes=[],
        picks=[],
        points=[],
        corners=[],
        prompts=[],
        files=[],
        lists={},
        tiles={},
    )
    active_list = [None]

    def answer(kind, args):
        out.prompts.append((kind, args))
        answers = getattr(out, kind)
        assert answers, f"unexpected {kind} prompt: {args}"
        return answers.pop(0)

    def start_list(key, *_mode):
        active_list[0] = key
        out.lists[key] = []

    def add_list(value):
        out.lists[active_list[0]].append(value)

    def end_list():
        active_list[0] = None

    def ent_box(name):
        x0, y0, x1, y1 = drawing.ents[name]["box"]
        return [name, x0, y0, x1, y1]

    def catch(fn, args):
        # Symbols are lowercased by the reader.
        if fn == "bc-ent-box":
            return ent_box(args[0])
        if fn == "vlax-ename->vla-object":
            return args[0]
        if fn == "vlax-curve-getarea":
            return drawing.area.get(args[0])
        if fn in helpers:
            # A nil argument list means no arguments, as in AutoLISP.
            return ev.invoke(fn, list(args or []), env, helpers)
        raise AssertionError(f"unstubbed call: {fn}")

    def ssget(mode, flt=None):
        assert mode == "X", mode
        got = [name for name in drawing.ents if drawing.match(name, flt)]
        return got or None

    def apply(fn, values):
        if isinstance(fn, list) and fn[0] == "lambda":
            local = dict(env)
            local.update(zip(fn[1], values, strict=True))
            value = None
            for expr in fn[2:]:
                value = ev.evaluate(expr, local, helpers)
            return value
        return ev.invoke(fn, values, env, helpers) if fn in helpers else env[fn](*values)

    def vl_sort(items, cmp):
        if cmp == "<":
            return sorted(items or [])
        import functools

        def compare(a, b):
            if ev.truth(apply(cmp, [a, b])):
                return -1
            return 1 if ev.truth(apply(cmp, [b, a])) else 0

        return sorted(items or [], key=functools.cmp_to_key(compare))

    def lcons(item, items):
        # AutoLISP dotted pair when the tail is an atom, list otherwise.
        if items is None:
            return [item]
        if isinstance(items, list):
            return [item, *items]
        return (item, items)

    base_type = env["type"]
    env.update(
        {
            "cons": lcons,
            "append": lambda *ls: [x for seq in ls for x in (seq or [])],
            "subst": lambda new, old, items: [new if x == old else x for x in (items or [])],
            "wcmatch": lambda text, pattern: fnmatch.fnmatchcase(text, pattern),
            "entsel": lambda *args: answer("picks", args),
            "start_list": start_list,
            "add_list": add_list,
            "end_list": end_list,
            "set_tile": lambda key, value: out.tiles.__setitem__(key, value),
            "equal": lambda a, b, fuzz=None: (
                abs(a - b) <= fuzz
                if fuzz is not None and isinstance(a, (int, float)) and isinstance(b, (int, float))
                else a == b
            ),
            "princ": lambda *args: out.notes.extend(args),
            "vl-load-com": lambda: None,
            "vl-sort": vl_sort,
            "mapcar": lambda fn, items: [apply(fn, [item]) for item in (items or [])],
            "ssget": ssget,
            "sslength": lambda ss: len(ss or []),
            "ssname": lambda ss, i: Ename((ss or [])[int(i)]),
            "entget": lambda name: drawing.ents.get(name, {}).get("pairs"),
            "type": lambda value: "ename" if isinstance(value, Ename) else base_type(value),
            "vl-catch-all-apply": catch,
            "vl-catch-all-error-p": lambda value: False,
            "getvar": lambda name: {
                "INSUNITS": 6,
                "EXTMIN": [0, 0],
                "EXTMAX": [1, 1],
            }.get(name),
            "vl-registry-read": lambda *a: "." if "sDecimal" in a[-1] else ",",
            "tb-pick": lambda *args: answer("picks", args),
            "cp-gui-lay-of": lambda sel: drawing.ents.get(sel[0], {}).get("lay") if sel else None,
            "getpoint": lambda *args: answer("points", args),
            "getcorner": lambda *args: answer("corners", args),
            "trans": lambda pt, _src, _dst: pt,
            "rtos": lambda value, _mode, places: f"{value:.{places}f}",
            "getfiled": lambda *args: out.files.append(args) or "OUT.csv",
            "open": lambda path, mode: out,
            "write-line": lambda line, fp: fp.lines.append(line),
            "close": lambda fp: None,
            # Section-cell/COM geometry is not exercised here; a missing radius
            # uses the nearest-labelled-dong fallback.
            "cpg-sects": lambda box, tlay: None,
        }
    )
    env.update(
        dict.fromkeys(
            (
                "*lt-text*",
                "*lt-dong*",
                "*lt-kl*",
                "*lt-rad*",
                "*lt-pick*",
                "*lt-text-sample*",
                "*lt-dong-sample*",
            )
        )
    )
    return helpers, env, out


def row_index(helpers, env, label):
    # Index from the real rows so a new status row cannot shift KL or radius.
    return ev.invoke("lt-gui-rows", [], env, helpers).index(label)


def pld_index(env, label):
    # PLD rows come from gui-seed, so read the index from the live list.
    return [row[0] for row in env["*gui-rows*"]].index(label)


def pld_row(env, label):
    # The status call needs the live row, including its registered entity.
    return next(row for row in env["*gui-rows*"] if row[0] == label)


def run_body(name, env, helpers):
    # Evaluate no-argument command bodies in place to inspect their global setq.
    # The small shared evaluator otherwise copies the environment per defun call.
    form = helpers[name]
    params = form[2]
    assert params[0] == "/", name
    env.update(dict.fromkeys(params[1:]))
    for expr in form[3:]:
        ev.evaluate(expr, env, helpers)


def run(drawing, tlay, dlay, klays, box, rad, off=0.0):
    helpers, env, out = drawing_host(drawing)
    ev.invoke("cpg-export", [tlay, dlay, klays, box, rad, off], env, helpers)
    return out.lines


def row(lines):
    assert len(lines) == 3, lines
    assert lines[0].startswith("sep="), lines
    return lines[2].split(",")


def main():
    # PLD references open straight-chain endpoints, not the dong bounding box.
    refs = Drawing()
    refs.add("poly", "LWPOLYLINE", "DONG", (80.0, 0.0, 1000.0, 200.0), closed=False)
    refs.ents["poly"]["pairs"].extend(
        [(10, [80.0, 0.0]), (10, [1000.0, 100.0]), (10, [120.0, 200.0])]
    )
    refs.add("point", "LINE", "DONG", (100.0, 0.0, 100.0, 0.0))
    refs.add("arc", "LWPOLYLINE", "DONG", (100.0, 0.0, 100.0, 200.0), closed=False)
    refs.ents["arc"]["pairs"].extend([(10, [100.0, 0.0]), (42, 0.5), (10, [100.0, 200.0])])
    refs.add("closed", "LWPOLYLINE", "DONG", (100.0, 0.0, 100.0, 200.0), closed=True)
    helpers, env, _ = drawing_host(refs)
    assert ev.invoke("cpg-dong-x", [Ename("poly")], env, helpers) == 100.0
    # No sample pair registered yet: the X distance row is blank.
    assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == ""
    for name in ("point", "arc", "closed", "deleted"):
        assert ev.invoke("cpg-dong-x", [Ename(name)], env, helpers) is None, name

    # Outlines sit below the picked window but inside the labelled station's
    # circle: the window selects the station, not its complete KL outlines.
    d = Drawing()
    d.add("txt", "TEXT", "LYTRINH", (34999.4, 100.0, 35000.6, 102.0), text="Km35+0.00")
    d.add("dong", "LINE", "DONG", (35000.0, 0.0, 35000.0, 200.0))
    d.add(
        "ldx",
        "LWPOLYLINE",
        "566_CPDG_LDXKC",
        (34988.0, 60.0, 35000.0, 80.0),
        closed=True,
        area=240.0,
    )
    d.add(
        "tc", "LWPOLYLINE", "566_CPDG_TC", (35000.0, 60.0, 35012.0, 80.0), closed=True, area=240.0
    )
    window = [[34980.0, 95.0], [35020.0, 110.0]]
    cells = row(run(d, ["LYTRINH"], ["DONG"], ["566_CPDG_LDXKC", "566_CPDG_TC"], window, 40.0))
    assert cells == ["Km35+0.00", "35000.000", "240.000", "240.000"], cells

    # Same station, KL outline not closed: the export keeps the row and leaves
    # the area blank. This is the shape the supplied CSV has.
    o = Drawing()
    o.add("txt", "TEXT", "LYTRINH", (34999.4, 100.0, 35000.6, 102.0), text="Km35+0.00")
    o.add("dong", "LINE", "DONG", (35000.0, 0.0, 35000.0, 200.0))
    o.add(
        "ldx",
        "LWPOLYLINE",
        "566_CPDG_LDXKC",
        (34988.0, 60.0, 35000.0, 80.0),
        closed=False,
        area=240.0,
    )
    o.add("reg", "REGION", "566_CPDG_TC", (35000.0, 60.0, 35012.0, 80.0), area=240.0)
    cells = row(run(o, ["LYTRINH"], ["DONG"], ["566_CPDG_LDXKC", "566_CPDG_TC"], window, 40.0))
    assert cells == ["Km35+0.00", "35000.000", "", ""], cells

    # One parsed station, three scanned dong with no station text. The KL box is
    # inside the station circle (centre = station dong X, text Y) but nearer an
    # unlabelled dong. It must reach the one row the CSV writes.
    r = Drawing()
    r.add("t100", "TEXT", "LYTRINH", (99.4, 100.0, 100.6, 102.0), text="Km35+100.00")
    for dname, dx in (("d40", 40.0), ("d70", 70.0), ("d100", 100.0), ("d130", 130.0)):
        r.add(dname, "LINE", "DONG", (dx, 0.0, dx, 200.0))
    r.add(
        "tc70",
        "LWPOLYLINE",
        "566_CPDG_TC",
        (62.0, 85.0, 78.0, 95.0),
        closed=True,
        area=240.0,
    )
    cells = row(
        run(r, ["LYTRINH"], ["DONG"], ["566_CPDG_TC"], [[-10.0, 80.0], [150.0, 110.0]], 40.0)
    )
    assert cells == ["Km35+100.00", "35100.000", "240.000"], cells

    # Two stations: each outline is nearer an unlabelled dong yet inside that
    # station's circle. One outline outside every circle and one beside an
    # unparsable station text must not be counted anywhere.
    s = Drawing()
    s.add("ta", "TEXT", "LYTRINH", (99.4, 100.0, 100.6, 102.0), text="Km35+100.00")
    s.add("tb", "TEXT", "LYTRINH", (199.4, 100.0, 200.6, 102.0), text="Km35+200.00")
    s.add("tx", "TEXT", "LYTRINH", (299.4, 100.0, 300.6, 102.0), text="ABC")
    for dname, dx in (("s100", 100.0), ("s150", 150.0), ("s200", 200.0), ("s300", 300.0)):
        s.add(dname, "LINE", "DONG", (dx, 0.0, dx, 200.0))
    s.add("a", "LWPOLYLINE", "566_CPDG_TC", (84.0, 85.0, 96.0, 95.0), closed=True, area=100.0)
    s.add("b", "LWPOLYLINE", "566_CPDG_TC", (184.0, 85.0, 196.0, 95.0), closed=True, area=200.0)
    s.add("out", "LWPOLYLINE", "566_CPDG_TC", (140.0, 85.0, 150.0, 95.0), closed=True, area=999.0)
    s.add("orph", "LWPOLYLINE", "566_CPDG_TC", (290.0, 85.0, 300.0, 95.0), closed=True, area=999.0)
    lines = run(s, ["LYTRINH"], ["DONG"], ["566_CPDG_TC"], [[-10.0, 80.0], [320.0, 110.0]], 40.0)
    assert [line.split(",") for line in lines[2:]] == [
        ["Km35+100.00", "35100.000", "100.000"],
        ["Km35+200.00", "35200.000", "200.000"],
    ], lines

    # Two dong in the window, one station text. The outline beside the dong
    # without a text is outside the station circle, so it is not counted.
    m = Drawing()
    m.add("t100", "TEXT", "LYTRINH", (99.4, 100.0, 100.6, 102.0), text="Km35+100.00")
    m.add("d0", "LINE", "DONG", (0.0, 0.0, 0.0, 200.0))
    m.add("d100", "LINE", "DONG", (100.0, 0.0, 100.0, 200.0))
    m.add("tc0", "LWPOLYLINE", "566_CPDG_TC", (-8.0, 60.0, 0.0, 80.0), closed=True, area=160.0)
    m.add("tc100", "LWPOLYLINE", "566_CPDG_TC", (100.0, 60.0, 112.0, 80.0), closed=True, area=240.0)
    lines = run(m, ["LYTRINH"], ["DONG"], ["566_CPDG_TC"], [[-20.0, 95.0], [120.0, 110.0]], 40.0)
    cells = row(lines)
    assert cells == ["Km35+100.00", "35100.000", "240.000"], cells

    # Overlapping circles use the nearest centre in XY, not entity scan order.
    # An exact tie keeps the smaller dong X, matching cpg-near's sorted input.
    for by, bounds, owner in (
        (100.0, (188.0, 85.0, 200.0, 95.0), 200.0),
        (300.0, (188.0, 90.0, 200.0, 100.0), 100.0),
        (100.0, (144.0, 95.0, 156.0, 105.0), 100.0),
    ):
        overlap = Drawing()
        for name, x, y in (("a", 100.0, 100.0), ("b", 200.0, by)):
            overlap.add(
                name,
                "TEXT",
                "LYTRINH",
                (x - 0.6, y - 1, x + 0.6, y + 1),
                text=f"Km35+{int(x)}.00",
            )
            overlap.add(f"d{name}", "LINE", "DONG", (x, 0.0, x, 400.0))
        overlap.add("area", "LWPOLYLINE", "566_CPDG_TC", bounds, closed=True, area=240.0)
        for _ in range(2):
            lines = run(
                overlap,
                ["LYTRINH"],
                ["DONG"],
                ["566_CPDG_TC"],
                [[0.0, 0.0], [320.0, 400.0]],
                250.0,
            )
            assert [line.split(",") for line in lines[2:]] == [
                ["Km35+100.00", "35100.000", "240.000" if owner == 100.0 else ""],
                ["Km35+200.00", "35200.000", "240.000" if owner == 200.0 else ""],
            ], lines
            overlap.ents = dict(reversed(overlap.ents.items()))

    # Circle Y must come from the same nearest text that supplies the CSV row,
    # not an extra parsed label on that dong with a different Y.
    labels = Drawing()
    labels.add("chosen", "TEXT", "LYTRINH", (99.4, 100.0, 100.6, 102.0), text="Km35+100.00")
    labels.add(
        "extra",
        "TEXT",
        "LYTRINH",
        (104.4, 300.0, 105.6, 302.0),
        text="Km35+999.00",
        text_x=100.0005,
    )
    labels.add("d", "LINE", "DONG", (100.0, 0.0, 100.0, 400.0))
    labels.add(
        "area", "LWPOLYLINE", "566_CPDG_TC", (98.0, 85.0, 102.0, 95.0), closed=True, area=240.0
    )
    cells = row(
        run(labels, ["LYTRINH"], ["DONG"], ["566_CPDG_TC"], [[90.0, 0.0], [110.0, 400.0]], 40.0)
    )
    assert cells == ["Km35+100.00", "35100.000", "240.000"], cells

    # Radius registration must use that same chosen text, not the extra label's Y.
    helpers, env, out = drawing_host(labels)
    out.picks = [[Ename("chosen"), [100.0, 101.0]], [Ename("d"), [100.0, 0.0]]]
    for pick in ("Lý trình", "Dóng TK"):
        env["*lt-pick*"] = row_index(helpers, env, pick)
        run_body("lt-gui-bind", env, helpers)
    assert env["*lt-text-sample*"] == "chosen" and env["*lt-dong-sample*"] == "d"
    env["*lt-pick*"] = row_index(helpers, env, "Bán kính")
    out.points = [[100.0, 305.0]]
    run_body("lt-gui-bind", env, helpers)
    assert abs(env["*lt-rad*"] - 204.0) < 1e-6, env["*lt-rad*"]

    # A centre must not borrow the Y of a closer label assigned to another dong.
    cross = Drawing()
    cross.add("a", "TEXT", "LYTRINH", (-80.6, 100.0, -79.4, 102.0), text="Km35+0.00")
    cross.add("b", "TEXT", "LYTRINH", (59.4, 300.0, 60.6, 302.0), text="Km35+100.00", text_x=20.0)
    for name, x in (("d0", 0.0), ("d100", 100.0)):
        cross.add(name, "LINE", "DONG", (x, 0.0, x, 400.0))
    cross.add("area", "LWPOLYLINE", "566_CPDG_TC", (-2.0, 85.0, 2.0, 95.0), closed=True, area=240.0)
    lines = run(
        cross, ["LYTRINH"], ["DONG"], ["566_CPDG_TC"], [[-90.0, 0.0], [110.0, 400.0]], 30.0, 80.0
    )
    assert [line.split(",") for line in lines[2:]] == [
        ["Km35+0.00", "35000.000", "240.000"],
        ["Km35+100.00", "35100.000", ""],
    ], lines

    # The no-radius fallback must also ignore the three unlabelled dongs.
    cells = row(
        run(r, ["LYTRINH"], ["DONG"], ["566_CPDG_TC"], [[-10.0, 80.0], [150.0, 110.0]], None)
    )
    assert cells == ["Km35+100.00", "35100.000", "240.000"], cells

    # Like PLD: the sample pair selects dong 110, not the nearer wrong dong.
    # Exercise registration, radius and export for each sign and text alignment.
    for off, text_x, box_x in ((20.0, 90.0, 100.0), (-20.0, 130.0, 120.0), (0.0, 110.0, 120.0)):
        for typ, h, v in (("TEXT", 0, 0), ("TEXT", 1, 0), ("TEXT", 0, 2), ("MTEXT", 0, 0)):
            pld = Drawing()
            pld.add(
                "text",
                typ,
                "LYTRINH",
                (box_x - 0.6, 100.0, box_x + 0.6, 102.0),
                text="Km35+0.00",
                text_x=box_x if h or v else text_x,
            )
            if h or v:
                pld.ents["text"]["pairs"].extend([(72, h), (73, v), (11, [text_x, 101.0, 0.0])])
            pld.add("wrong", "LINE", "DONG", (box_x, 0.0, box_x, 200.0))
            pld.add("right", "LINE", "DONG", (110.0, 0.0, 110.0, 200.0))
            pld.add(
                "area",
                "LWPOLYLINE",
                "566_CPDG_TC",
                (109.0, 99.0, 111.0, 101.0),
                closed=True,
                area=4.0,
            )
            helpers, env, out = drawing_host(pld)
            out.picks = [[Ename("text"), [box_x, 101.0]], [Ename("right"), [110.0, 0.0]]]
            for pick in ("Lý trình", "Dóng TK"):
                env["*lt-pick*"] = row_index(helpers, env, pick)
                run_body("lt-gui-bind", env, helpers)
            samples = [env["*lt-text-sample*"], env["*lt-dong-sample*"]]
            measured = ev.invoke("cpg-offset", samples, env, helpers)
            assert measured == off, (typ, h, v, off, measured)
            shown = ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers)
            assert shown == f"{off:.3f}", (off, shown)
            env["*lt-pick*"] = row_index(helpers, env, "Bán kính")
            out.points = [[110.0, 105.0]]
            run_body("lt-gui-bind", env, helpers)
            assert env["*lt-rad*"] == 4.0, (off, env["*lt-rad*"])
            env["*lt-kl*"] = ["566_CPDG_TC"]
            out.points = [[80.0, 90.0]]
            out.corners = [[140.0, 110.0]]
            run_body("lt-gui-run", env, helpers)
            assert row(out.lines) == ["Km35+0.00", "35000.000", "4.000"], (off, out.lines)

            # CPDGX must pass that measured offset and leave LT untouched.
            before = {key: value for key, value in env.items() if key.startswith("*lt-")}
            calls = []
            env["cpg-export"] = lambda *args: calls.append(list(args))
            out.picks = [[Ename("text"), [box_x, 101.0]], [Ename("right"), [110.0, 0.0]]]
            run_body("c:cpdgx", env, {k: v for k, v in helpers.items() if k != "cpg-export"})
            assert calls == [
                [["LYTRINH"], ["DONG"], ["566_CPDG_LDXKC", "566_CPDG_TC"], None, None, off]
            ], calls
            assert before == {key: value for key, value in env.items() if key.startswith("*lt-")}

    # The distance row is status only: a double-click asks nothing and writes nothing.
    env["*lt-pick*"] = row_index(helpers, env, "Khoảng cách X")
    before = {key: value for key, value in env.items() if key.startswith("*lt-")}
    out.prompts.clear()
    out.files.clear()
    out.lines.clear()
    run_body("lt-gui-bind", env, helpers)
    assert not out.prompts and not out.files and not out.lines
    assert before == {key: value for key, value in env.items() if key.startswith("*lt-")}

    # KL still registers its own row and leaves the radius alone.
    env["*lt-kl*"] = None
    env["*lt-pick*"] = row_index(helpers, env, "KL")
    rad = env["*lt-rad*"]
    out.picks = [[Ename("area")], None]
    run_body("lt-gui-bind", env, helpers)
    assert env["*lt-kl*"] == ["566_CPDG_TC"], env["*lt-kl*"]
    assert env["*lt-rad*"] == rad

    # Also exercise CPDGX against the actual exporter, not only its call arguments.
    out.lines.clear()
    out.picks = [[Ename("text"), [120.0, 101.0]], [Ename("right"), [110.0, 0.0]]]
    run_body("c:cpdgx", env, helpers)
    assert row(out.lines) == ["Km35+0.00", "35000.000", "", "4.000"], out.lines

    # Cancellation, wrong object type and unparsable samples keep registration.
    pld.add("bad-text", "TEXT", "OTHER", (0.0, 0.0, 1.0, 1.0), text="ABC")
    for pick, name in (
        ("Lý trình", None),
        ("Dóng TK", None),
        ("Lý trình", "bad-text"),
        ("Lý trình", "wrong"),
        ("Dóng TK", "area"),
    ):
        env["*lt-pick*"] = row_index(helpers, env, pick)
        before = {key: value for key, value in env.items() if key.startswith("*lt-")}
        out.picks = [None if name is None else [Ename(name), [0.0, 0.0]]]
        run_body("lt-gui-bind", env, helpers)
        assert before == {key: value for key, value in env.items() if key.startswith("*lt-")}

    # Missing/deleted calibration stops before a radius/zone/file prompt.
    for sample in ("text", "right"):
        saved = pld.ents.pop(sample)
        assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == ""
        for lab in (None, "Bán kính"):
            out.prompts.clear()
            out.files.clear()
            out.lines.clear()
            env["*lt-pick*"] = None if lab is None else row_index(helpers, env, lab)
            run_body("lt-gui-run" if lab is None else "lt-gui-bind", env, helpers)
            assert not out.prompts and not out.files and not out.lines
        pld.ents[sample] = saved
    env["*lt-text-sample*"] = None
    assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == ""
    run_body("lt-gui-run", env, helpers)
    assert not out.prompts and not out.files and not out.lines

    # No calibrated match must never fall back to the closest arbitrary dong.
    assert ev.invoke("cpg-dong", [0.0, [10.0, 12.0], 0.0], env, helpers) is None
    for bad_off in (None, 1000.0):
        out.files.clear()
        ev.invoke(
            "cpg-export", [["LYTRINH"], ["DONG"], ["566_CPDG_TC"], None, 4.0, bad_off], env, helpers
        )
        assert not out.files and not out.lines, bad_off
    ev.invoke("cpg-disk-demo", [], env, helpers)
    assert not any("failed" in note for note in out.notes), out.notes

    # A station text with no KL layer registered refuses before writing a file.
    empty = run(d, ["LYTRINH"], ["DONG"], [], window, 40.0)
    assert empty == [], empty

    # ---- PLD tab: Khoảng cách X is its own read-only status row. ----
    # An empty session seeded twice keeps seven labels and one status row.
    helpers, env, out = drawing_host(Drawing())
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    for _ in range(2):
        run_body("gui-seed", env, helpers)
    labels = [row[0] for row in env["*gui-rows*"]]
    assert labels == [
        "Đường tự nhiên",
        "Nối nét thấp",
        "K98 TC",
        "K98 LDXKC",
        "Dóng TK",
        "Khoảng cách X",
        "Lý trình",
    ], labels
    assert labels.count("Khoảng cách X") == 1

    # An already-loaded session keeps its samples and drops a stale status payload.
    helpers, env, out = drawing_host(Drawing())
    env.update(
        {
            "*gui-rows*": [
                ["Đường tự nhiên"],
                ["Nối nét thấp"],
                ["K98 TC"],
                ["K98 LDXKC"],
                ["Dóng TK", Ename("right")],
                ["Lý trình", Ename("text")],
                ["Khoảng cách X", Ename("area")],
            ],
            "*gui-lay*": None,
            "*gui-tick*": None,
        }
    )
    run_body("gui-seed", env, helpers)
    labels = [row[0] for row in env["*gui-rows*"]]
    assert labels == [
        "Đường tự nhiên",
        "Nối nét thấp",
        "K98 TC",
        "K98 LDXKC",
        "Dóng TK",
        "Khoảng cách X",
        "Lý trình",
    ], labels
    loaded_rows = {row[0]: list(row) for row in env["*gui-rows*"]}
    assert loaded_rows["Dóng TK"] == ["Dóng TK", Ename("right")]
    assert loaded_rows["Lý trình"] == ["Lý trình", Ename("text")]
    assert loaded_rows["Khoảng cách X"] == ["Khoảng cách X"]

    # Register the PLD sample pair through gui-bind's real entsel clause.
    for off, text_x, box_x in ((20.0, 90.0, 100.0), (-20.0, 130.0, 120.0), (0.0, 110.0, 120.0)):
        for typ, h, v in (("TEXT", 0, 0), ("TEXT", 1, 0), ("TEXT", 0, 2), ("MTEXT", 0, 0)):
            pld = Drawing()
            pld.add(
                "text",
                typ,
                "LYTRINH",
                (box_x - 0.6, 100.0, box_x + 0.6, 102.0),
                text="Km35+0.00",
                text_x=box_x if h or v else text_x,
            )
            if h or v:
                pld.ents["text"]["pairs"].extend([(72, h), (73, v), (11, [text_x, 101.0, 0.0])])
            pld.add("right", "LINE", "DONG", (110.0, 0.0, 110.0, 200.0))
            helpers, env, out = drawing_host(pld)
            env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
            run_body("gui-seed", env, helpers)
            out.picks = [[Ename("text"), [box_x, 101.0]], [Ename("right"), [110.0, 0.0]]]
            for pick in ("Lý trình", "Dóng TK"):
                env["*gui-pick*"] = pld_index(env, pick)
                run_body("gui-bind", env, helpers)
            assert env["*gui-rows*"][pld_index(env, "Dóng TK")][1] == Ename("right")
            assert ev.invoke("gui-dong-dx", [], env, helpers) == off, (typ, h, v, off)
            shown = ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, helpers)
            assert shown == f"{off:.3f}", (typ, h, v, shown)
            for label, lay in (("Dóng TK", "DONG"), ("Lý trình", "LYTRINH")):
                text = ev.invoke("gui-stat", [pld_row(env, label)], env, helpers)
                assert text == lay, (label, text)
                assert "kc=" not in text
            # The status path never reaches a layer get or put.
            strict = {k: v for k, v in helpers.items() if k not in ("gui-lay-get", "gui-lay-put")}
            assert (
                ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, strict) == f"{off:.3f}"
            )

    # An open polyline dóng uses the endpoint-average X, not its bbox centre.
    live = Drawing()
    live.add("poly", "LWPOLYLINE", "DONG", (80.0, 0.0, 1000.0, 200.0), closed=False)
    live.ents["poly"]["pairs"].extend(
        [(10, [80.0, 0.0]), (10, [1000.0, 100.0]), (10, [120.0, 200.0])]
    )
    live.add("ptext", "TEXT", "LYTRINH", (79.4, 100.0, 80.6, 102.0), text="Km35+0.00")
    helpers, env, out = drawing_host(live)
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", env, helpers)
    out.picks = [[Ename("ptext"), [80.0, 101.0]], [Ename("poly"), [540.0, 100.0]]]
    for pick in ("Lý trình", "Dóng TK"):
        env["*gui-pick*"] = pld_index(env, pick)
        run_body("gui-bind", env, helpers)
    assert ev.invoke("gui-dong-dx", [], env, helpers) == 20.0
    assert ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, helpers) == "20.000"

    # No stored distance: moving the alignment changes the next shown value.
    for i, pair in enumerate(live.ents["ptext"]["pairs"]):
        if pair[0] == 10:
            live.ents["ptext"]["pairs"][i] = (10, [100.0, 101.0, 0.0])
    assert ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, helpers) == "0.000"

    # gui-fill emits the same rows, and no sample row carries a kc= suffix.
    out.lists.clear()
    run_body("gui-fill", env, helpers)
    filled = out.lists["lines"]
    status = out.lists["stat"]
    assert filled == [row[0] for row in env["*gui-rows*"]]
    assert status[filled.index("Khoảng cách X")] == "0.000"
    assert status[filled.index("Dóng TK")] == "DONG"
    assert status[filled.index("Lý trình")] == "LYTRINH"
    assert all("kc=" not in item for item in status)

    # A status double-click asks nothing and changes no registration.
    env["*gui-pick*"] = pld_index(env, "Khoảng cách X")
    before = {key: value for key, value in env.items() if key.startswith(("*gui-", "*lt-"))}
    out.prompts.clear()
    out.notes.clear()
    run_body("gui-bind", env, helpers)
    assert not out.prompts and not out.lines and not out.files
    assert out.notes == ["\\nDòng chỉ đọc. Khoảng cách X tự đo từ cặp mẫu."], out.notes
    after = {key: value for key, value in env.items() if key.startswith(("*gui-", "*lt-"))}
    assert before == after

    # An ordinary role still binds, and only that row gains the entity.
    before = {row[0]: tuple(row) for row in env["*gui-rows*"]}
    env["*gui-pick*"] = pld_index(env, "K98 TC")
    out.picks = [[Ename("ptext"), [80.0, 101.0]]]
    run_body("gui-bind", env, helpers)
    after = {row[0]: tuple(row) for row in env["*gui-rows*"]}
    for label in after:
        if label != "K98 TC":
            assert after[label] == before[label], label
    assert after["K98 TC"] == ("K98 TC", Ename("ptext")), after["K98 TC"]

    # Missing, deleted and unsupported samples show a blank status.
    helpers, env, out = drawing_host(Drawing())
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", env, helpers)
    assert ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, helpers) == ""

    blank = Drawing()
    blank.add("dtxt", "TEXT", "LYTRINH", (99.4, 100.0, 100.6, 102.0), text="Km35+0.00")
    blank.add("ddong", "LINE", "DONG", (100.0, 0.0, 100.0, 200.0))
    helpers, env, out = drawing_host(blank)
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", env, helpers)
    out.picks = [[Ename("dtxt"), [100.0, 101.0]], [Ename("ddong"), [100.0, 0.0]]]
    for pick in ("Lý trình", "Dóng TK"):
        env["*gui-pick*"] = pld_index(env, pick)
        run_body("gui-bind", env, helpers)
    assert ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, helpers) == "0.000"
    saved = blank.ents.pop("dtxt")
    assert ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, helpers) == ""
    blank.ents["dtxt"] = saved
    assert ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, helpers) == "0.000"

    # A circle dóng and a non-text station sample are not measurable.
    bad = Drawing()
    bad.add("circle", "CIRCLE", "DONG", (100.0, 0.0, 100.0, 0.0))
    bad.add("line", "LINE", "LYTRINH", (99.0, 100.0, 101.0, 100.0))
    helpers, env, out = drawing_host(bad)
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", env, helpers)
    out.picks = [[Ename("line"), [100.0, 100.0]], [Ename("circle"), [100.0, 0.0]]]
    for pick in ("Lý trình", "Dóng TK"):
        env["*gui-pick*"] = pld_index(env, pick)
        run_body("gui-bind", env, helpers)
    assert ev.invoke("gui-stat", [pld_row(env, "Khoảng cách X")], env, helpers) == ""

    print(
        "PASS: real LT/CPDGX defuns with host stubs: signed/zero PLD offsets,"
        " TEXT/MTEXT alignment and sample guards, shared radius/CSV centres,"
        " labelled-dong assignment, circle overlap/ties and closed-area guards,"
        " read-only calibrated X status; the PLD Khoảng cách X row sits after"
        " Dóng TK, shows the signed distance, and ignores a status double-click"
    )
    print(
        "OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not"
        " run and no drawing or live entity was read"
    )


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, KeyError, StopIteration) as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
