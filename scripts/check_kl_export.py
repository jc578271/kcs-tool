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


def without_defun(text, name):
    """Drop one defun defined inside a command body so the evaluator can run it.

    c:DANHCAP installs its own *error* handler with an inner defun; that handler
    clears transient execution flags, restores OSMODE/CMDECHO and the undo
    group, and touches none of the settings this check persists.
    """
    code = ev.strip_lisp(text)
    start, end = ev.defun_span(code, name)
    return text[:start] + "nil" + text[end:]


HELPERS = """
cpg-ati cpg-at cpg-flat-l cpg-cut-k cpg-flat cpg-oknum cpg-allnum cpg-intlen
cpg-num cpg-station-m cpg-near cpg-own cpg-cen cpg-bind cpg-disk cpg-x-hit cpg-tim-near
cpg-dup-x cpg-fixed cpg-cell cpg-to-m2 cpg-dq-l cpg-csv-f cpg-csv cpg-safe-lay
cpg-dong-x cpg-dong cpg-offset cpg-off cpg-pick cpg-cens cpg-disk-demo
kg-text-x kg-text-xs kg-chain kg-chain-x kg-low-end kg-sep kg-keep
tb-pt tb-segs tb-lwverts tb-closed-p bc-mid bc-meet bc-lay-esc bc-lay-str bc-lay-has bc-records
bc-keep-p bc-in bc-grow bc-union bc-area bc-cover bc-gather
tb-v- tb-dot tb-len tb-at kb-clusters kb-bottom kb-inpt kb-k98-lays kb-out-sides
cp-cen cp-u-pt cp-u-cell cp-near-tim cp-cell-tim
cp-under-p cp-lay-segs cp-st-cens cp-cens-box cp-k98-class cp-k98-buckets cp-k98-jobs cp-wall-drop
cp-xy cp-flat cp-clip cp-item-box cp-union-flat cp-zoom-box cp-zoom-pt cp-zoom-back
cp-cmd cp-view-get cp-view-put
bc-tail-first bc-count bc-retag tb-drop cp-stage cp-bo-try cp-undo-close
lt-gui-rows lt-gui-seed lt-gui-stat lt-gui-bind lt-gui-run c:CPDGX c:H566
gui-seed gui-stat gui-stat-demo gui-bind gui-dong-dx gui-src gui-fill tb-noi-lab
gui-snap-lay gui-snap-lt-ok gui-snap-save gui-snap-ok gui-snap-load gui-snap-once
gui-lay-get gui-lay-put gui-lay-add tb-lay tb-lay-list tb-lay-share tb-lay-wild
tb-pick-lays cp-gui-names cp-gui-join
""".split()


class Ename(str):
    """Distinguish synthetic entity names from ordinary AutoLISP strings."""


class CatchError:
    """Synthetic vl-catch-all error object; non-nil in AutoLISP."""


def lisp_print(value):
    """prin1 text for the snapshot shapes; read back with the evaluator parser."""
    if value is None:
        return "nil"
    if isinstance(value, str):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(value, list):
        return "(" + " ".join(lisp_print(item) for item in value) + ")"
    return repr(value)


def lisp_read(text):
    """Decode the snapshot's data shapes, including native nil and string escapes."""
    def data(value):
        if isinstance(value, ev.Text):
            return ev.Text(value.replace(r'\"', '"').replace(r"\\", "\\"))
        if isinstance(value, list):
            return [data(item) for item in value] or None
        if value == "nil":
            return None
        if ev.is_number(value):
            return value
        raise ValueError("not a snapshot data atom")

    return data(ev.read_form(text))


def trans_point(out, pt, src, dst):
    """DCS moves as the view pans; WCS and UCS stay fixed in these tests.

    VIEWCTR is a UCS point (AutoCAD system-variable reference), so a snapshot
    needs UCS -> WCS (1 -> 0) and a restore WCS -> current UCS (0 -> 1). The
    mock keeps that translation exact and makes any DCS read visibly wrong.
    """
    if out.trans_fail:
        return CatchError()
    z = pt[2] if len(pt) > 2 else 0.0
    if src == 1 and dst == 0:
        return [pt[0] - out.ucs[0], pt[1] - out.ucs[1], z]
    if src == 2 and dst == 0:
        return [pt[0] + out.dcs[0], pt[1] + out.dcs[1], z]
    if src == 0 and dst == 1:
        return [pt[0] + out.ucs[0], pt[1] + out.ucs[1], z]
    return [pt[0], pt[1], z]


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


def drawing_host(drawing, store=None):
    body = load_source()
    helpers = {name.lower(): ev.read_form(body(name)) for name in HELPERS + ["cpg-export"]}
    env = ev.environment()
    out = SimpleNamespace(
        lines=[],
        notes=[],
        picks=[],
        points=[],
        corners=[],
        reals=[],
        initgets=[],
        prompts=[],
        files=[],
        lists={},
        tiles={},
        commands=[],
        vars={},
        dcs=[0.0, 0.0],
        ucs=[0.0, 0.0],
        cmd_fail=False,
        trans_fail=False,
        store_writes=[],
        store_raises=[],
    )
    # One store can be shared by two hosts to model a real AutoCAD restart.
    store = {} if store is None else store
    active_list = [None]

    def get_env(name):
        if out.store_raises:
            raise out.store_raises.pop(0)
        return store.get(name)

    def set_env(name, value):
        if out.store_raises:
            raise out.store_raises.pop(0)
        store[name] = value
        out.store_writes.append((name, value))
        return value

    def guarded(call):
        # Native vl-catch-all-apply turns a failed storage call into a value.
        try:
            return call()
        except (AssertionError, IndexError, RuntimeError, StopIteration, TypeError, ValueError):
            return CatchError()

    def answer(kind, args):
        out.prompts.append((kind, args))
        answers = getattr(out, kind)
        assert answers, f"unexpected {kind} prompt: {args}"
        return answers.pop(0)

    def getreal(*args):
        # Stub only, not native AutoCAD: native initget 6 re-prompts on zero or
        # negative. This returns the queued value or raises a queued exception.
        value = answer("reals", args)
        if isinstance(value, BaseException):
            raise value
        return value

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
        if fn == "getenv":
            return guarded(lambda: get_env(args[0]))
        if fn == "setenv":
            return guarded(lambda: set_env(args[0], args[1]))
        if fn == "read":
            # Real read parses data only; text, lists and numbers, never eval.
            return guarded(lambda: lisp_read(args[0]))
        if fn == "bc-ent-box":
            return ent_box(args[0])
        if fn == "vlax-ename->vla-object":
            return args[0]
        if fn == "vlax-curve-getarea":
            return drawing.area.get(args[0])
        if fn in ("getvar", "setvar", "trans"):
            return env[fn](*args)
        if fn == "command-s":
            return CatchError() if out.cmd_fail else command(*args)
        if fn in helpers:
            # A nil argument list means no arguments, as in AutoLISP.
            return ev.invoke(fn, list(args or []), env, helpers)
        raise AssertionError(f"unstubbed call: {fn}")

    def command(*args):
        out.commands.append(list(args))
        if list(args)[:2] == ["_.ZOOM", "_W"]:
            # A window zoom moves the DCS frame the next capture would read.
            out.dcs[0] += 5.0
            out.dcs[1] -= 5.0
        return None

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
            "cddr": lambda items: (
                None if not items else (items[2] if isinstance(items, tuple) else items[2:])
            ),
            "eq": lambda a, b: a is b,
            "sqrt": lambda value: value**0.5,
            "vl-remove": lambda item, items: [x for x in (items or []) if x != item],
            "vl-string-search": lambda what, text: text.find(what) if what in text else None,
            "alert": lambda *args: out.notes.extend(args),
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
            "vl-catch-all-error-p": lambda value: isinstance(value, CatchError),
            "getvar": lambda name: (
                out.vars[name]
                if name in out.vars
                else {"INSUNITS": 6, "EXTMIN": [0, 0], "EXTMAX": [1, 1]}.get(name)
            ),
            "setvar": lambda name, value: out.vars.__setitem__(name, value),
            "command": command,
            "atoms-family": lambda _flag: ["COMMAND-S"],
            "cp-esc": lambda: out.vars.__setitem__("CMDACTIVE", 0),
            "vl-registry-read": lambda *a: "." if "sDecimal" in a[-1] else ",",
            "tb-pick": lambda *args: answer("picks", args),
            "vl-prin1-to-string": lisp_print,
            "cp-gui-lay-of": lambda sel: drawing.ents.get(sel[0], {}).get("lay") if sel else None,
            "getpoint": lambda *args: answer("points", args),
            "getcorner": lambda *args: answer("corners", args),
            "initget": lambda bits, *keywords: out.initgets.append(bits),
            "getreal": getreal,
            "trans": lambda pt, src, dst: trans_point(out, pt, src, dst),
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
                "*cpdg-rad*",
                "*cp-in-err*",
                "*gui-page*",
                "*h566-gui-loaded*",
            )
        )
    )
    env["*error*"] = None
    # AutoLISP reads an unset global as nil; the bounded evaluator needs it bound.
    env["*cpdg-off*"] = None
    env["*gui-rows*"] = None

    # The bounded evaluator copies the environment for a helper call, so a
    # global setq inside a defun would be lost. These really do mutate the
    # session globals, so evaluate their bodies in place and restore their locals.
    def global_defun(name):
        form = helpers.pop(name)
        params = form[2] if isinstance(form[2], list) else []
        split = params.index("/") if "/" in params else len(params)
        bound = params[:split] + params[split + 1 :]
        missing = object()

        def call(*values):
            saved = {p: env.get(p, missing) for p in bound}
            env.update(zip(params[:split], values, strict=True))
            env.update(dict.fromkeys(params[split + 1 :]))
            value = None
            for expr in form[3:]:
                value = ev.evaluate(expr, env, helpers)
            for p in bound:
                if saved[p] is missing:
                    env.pop(p, None)
                else:
                    env[p] = saved[p]
            return value

        return call

    for name in ("gui-lay-put", "gui-lay-add", "gui-snap-load", "gui-snap-once"):
        env[name] = global_defun(name)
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
    split = params.index("/") if "/" in params else len(params)
    env.update(dict.fromkeys(params[split + 1 :]))
    value = None
    for expr in form[3:]:
        value = ev.evaluate(expr, env, helpers)
    return value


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

    # Radius entry is manual and independent of either station label's Y.
    helpers, env, out = drawing_host(labels)
    out.picks = [[Ename("chosen"), [100.0, 101.0]], [Ename("d"), [100.0, 0.0]]]
    for pick in ("Lý trình", "Dóng TK"):
        env["*lt-pick*"] = row_index(helpers, env, pick)
        run_body("lt-gui-bind", env, helpers)
    assert env["*lt-text-sample*"] == "chosen" and env["*lt-dong-sample*"] == "d"
    # The radius is typed, never derived. This drawing has two station texts at
    # nearly the same X and different Y, so a centre scan used to matter; now
    # nothing may scan, pick, transform, or measure for Bán kính.
    env["*lt-pick*"] = row_index(helpers, env, "Bán kính")
    scans = []
    traced = {name: env[name] for name in ("ssget", "getpoint", "trans", "distance")}
    for name, helper in traced.items():
        env[name] = lambda *args, _n=name, _f=helper: scans.append(_n) or _f(*args)
    no_geometry = {
        name: helper
        for name, helper in helpers.items()
        if name not in ("cpg-cens", "bc-records", "cpg-offset")
    }
    out.reals = [1700]
    run_body("lt-gui-bind", env, no_geometry)
    for name, helper in traced.items():
        env[name] = helper
    assert scans == [], scans
    assert env["*lt-rad*"] == 1700, env["*lt-rad*"]
    assert ev.invoke("lt-gui-stat", ["Bán kính"], env, helpers) == "1700.000"

    # A later positive entry replaces it; Enter, zero, negative and cancel do not.
    out.reals = [12.5]
    run_body("lt-gui-bind", env, helpers)
    assert env["*lt-rad*"] == 12.5
    assert ev.invoke("lt-gui-stat", ["Bán kính"], env, helpers) == "12.500"
    out.reals = [None]
    run_body("lt-gui-bind", env, helpers)
    assert env["*lt-rad*"] == 12.5
    out.reals = [0, -7.5]
    for _ in range(2):
        run_body("lt-gui-bind", env, helpers)
        assert env["*lt-rad*"] == 12.5
    out.reals = [RuntimeError("cancel")]
    try:
        run_body("lt-gui-bind", env, helpers)
    except RuntimeError:
        pass
    else:
        raise AssertionError("cancel must escape the radius bind")
    assert env["*lt-rad*"] == 12.5
    assert out.initgets and set(out.initgets) == {6}, out.initgets

    # Tính takes its usual checks and forwards the typed radius unchanged.
    env["*lt-kl*"] = ["566_CPDG_TC"]
    calls = []
    env["cpg-export"] = lambda *args: calls.append(list(args))
    out.points = [[80.0, 90.0]]
    out.corners = [[140.0, 110.0]]
    run_body("lt-gui-run", env, {k: v for k, v in helpers.items() if k != "cpg-export"})
    assert len(calls) == 1 and calls[0][4] == 12.5, calls
    env.pop("cpg-export", None)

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
            out.reals = [4.0]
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

    # Missing/deleted calibration stops Tính before any zone or file prompt.
    for sample in ("text", "right"):
        saved = pld.ents.pop(sample)
        assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == ""
        out.prompts.clear()
        out.files.clear()
        out.lines.clear()
        run_body("lt-gui-run", env, helpers)
        assert not out.prompts and not out.files and not out.lines
        # Bán kính needs no calibration: it asks one number and never picks a
        # point, even on this broken pair.
        env["*lt-pick*"] = row_index(helpers, env, "Bán kính")
        out.prompts.clear()
        out.reals = [31.25]
        run_body("lt-gui-bind", env, helpers)
        assert [kind for kind, _args in out.prompts] == ["reals"], out.prompts
        assert env["*lt-rad*"] == 31.25
        pld.ents[sample] = saved
    env["*lt-text-sample*"] = None
    assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == ""
    out.prompts.clear()
    out.files.clear()
    out.lines.clear()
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

    # A fresh session with nil *LT-* stores can still enter a radius, while
    # Tính keeps refusing with no getpoint and no file.
    helpers, env, out = drawing_host(Drawing())
    env["*lt-pick*"] = row_index(helpers, env, "Bán kính")
    out.reals = [1700]
    run_body("lt-gui-bind", env, helpers)
    assert env["*lt-rad*"] == 1700
    assert ev.invoke("lt-gui-stat", ["Bán kính"], env, helpers) == "1700.000"
    assert not out.points and not out.picks and not out.corners
    out.prompts.clear()
    run_body("lt-gui-run", env, helpers)
    assert not out.prompts and not out.files and not out.lines

    # ---- PLD tab: Khoảng cách X and Bán kính are separate PLD rows. ----
    # A fresh nil session gets the nine rows in seed order, one status row.
    helpers, env, out = drawing_host(Drawing())
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", env, helpers)
    labels = [row[0] for row in env["*gui-rows*"]]
    assert labels == [
        "Đường tự nhiên",
        "Nối nét thấp",
        "K98",
        "Lề GC",
        "Mặt đường",
        "Dóng TK",
        "Khoảng cách X",
        "Lý trình",
        "Bán kính",
    ], labels
    # A second seed still keeps one K98, one status, and one radius row.
    run_body("gui-seed", env, helpers)
    labels = [row[0] for row in env["*gui-rows*"]]
    assert len(labels) == 9, labels
    assert labels.count("Khoảng cách X") == 1
    assert labels.count("K98") == 1
    assert labels.count("Lề GC") == 1
    assert labels.count("Mặt đường") == 1
    assert labels.count("Bán kính") == 1

    # An old session keeps its samples, folds both role layer lists onto K98,
    # drops both role rows and still puts Khoảng cách X right after Dóng TK.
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
            "*gui-lay*": [
                ("K98 LDXKC", "L"),
                ("K98 TC", "T,L"),
            ],
            "*gui-tick*": None,
        }
    )
    run_body("gui-seed", env, helpers)
    labels = [row[0] for row in env["*gui-rows*"]]
    assert labels == [
        "Đường tự nhiên",
        "Nối nét thấp",
        "Dóng TK",
        "Khoảng cách X",
        "Lý trình",
        "K98",
        "Lề GC",
        "Mặt đường",
        "Bán kính",
    ], labels
    assert labels.index("Khoảng cách X") == labels.index("Dóng TK") + 1, labels
    loaded_rows = {row[0]: list(row) for row in env["*gui-rows*"]}
    assert loaded_rows["Dóng TK"] == ["Dóng TK", Ename("right")]
    assert loaded_rows["Lý trình"] == ["Lý trình", Ename("text")]
    assert loaded_rows["Khoảng cách X"] == ["Khoảng cách X"]
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == "L,T"
    for old in ("K98 TC", "K98 LDXKC"):
        assert ev.invoke("gui-lay-get", [old], env, helpers) == "", old
        assert not any(row[0] == old for row in env["*gui-rows*"]), old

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

    # The PLD Bán kính row stores only *CPDG-RAD*, never the Ly Trinh *LT-RAD*.
    # Enter, zero, negative, and cancel leave the previous value.
    env["*lt-rad*"] = 7.25
    env["*gui-pick*"] = pld_index(env, "Bán kính")
    bits = len(out.initgets)
    out.reals = [12.5]
    run_body("gui-bind", env, helpers)
    assert env["*cpdg-rad*"] == 12.5 and env["*lt-rad*"] == 7.25
    assert ev.invoke("gui-stat", [pld_row(env, "Bán kính")], env, helpers) == "12.500"
    out.lists.clear()
    run_body("gui-fill", env, helpers)
    assert (
        out.lists["lines"].index("Bán kính")
        == out.lists["stat"].index("12.500")
        == pld_index(env, "Bán kính")
    )
    run_body("gui-seed", env, helpers)
    assert env["*cpdg-rad*"] == 12.5, "gui-seed must not clear the CPDG radius"
    env["*gui-pick*"] = pld_index(env, "Bán kính")
    for bad in (None, 0.0, -3.5):
        out.reals = [bad]
        run_body("gui-bind", env, helpers)
        assert env["*cpdg-rad*"] == 12.5, bad
    try:
        out.reals = [RuntimeError("cancel")]
        run_body("gui-bind", env, helpers)
    except RuntimeError:
        pass
    assert env["*cpdg-rad*"] == 12.5
    assert out.initgets[bits:] == [6] * 5, out.initgets[bits:]
    assert ev.invoke("gui-stat", [pld_row(env, "Bán kính")], env, helpers) == "12.500"

    # An ordinary entsel row still binds, and only that row gains the entity.
    before = {row[0]: tuple(row) for row in env["*gui-rows*"]}
    env["*gui-pick*"] = pld_index(env, "Đường tự nhiên")
    out.picks = [[Ename("ptext"), [80.0, 101.0]]]
    run_body("gui-bind", env, helpers)
    after = {row[0]: tuple(row) for row in env["*gui-rows*"]}
    for label in after:
        if label != "Đường tự nhiên":
            assert after[label] == before[label], label
    assert after["Đường tự nhiên"] == ("Đường tự nhiên", Ename("ptext")), after["Đường tự nhiên"]

    # The one K98 row takes many layers. A repeat is dropped; the row stays nil
    # and its comma list is the status. Lines and stat keep the same index.
    live.add("ka", "LINE", "A", (0.0, 0.0, 1.0, 0.0))
    live.add("kb", "LINE", "B", (2.0, 0.0, 3.0, 0.0))
    before = {row[0]: tuple(row) for row in env["*gui-rows*"]}
    env["*gui-pick*"] = pld_index(env, "K98")
    out.picks = [[Ename("ka")], [Ename("kb")], [Ename("ka")], None]
    run_body("gui-bind", env, helpers)
    after = {row[0]: tuple(row) for row in env["*gui-rows*"]}
    for label in after:
        if label != "K98":
            assert after[label] == before[label], label
    assert after["K98"] == ("K98",), after["K98"]
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == "A,B"
    assert ev.invoke("gui-stat", [pld_row(env, "K98")], env, helpers) == "A,B"
    assert ev.invoke("kb-k98-lays", [], env, helpers) == ["A", "B"]
    saved = env["*gui-lay*"]
    env["*gui-lay*"] = [("Khác", "B")]
    assert ev.invoke("kb-k98-lays", [], env, helpers) is None
    env["*gui-lay*"] = saved
    out.lists.clear()
    run_body("gui-fill", env, helpers)
    assert (
        out.lists["lines"].index("K98") == out.lists["stat"].index("A,B") == pld_index(env, "K98")
    )

    # Lề GC and Mặt đường take many layers the same way: a repeat is dropped,
    # the row stays nil, and lines and stat keep the same index.
    live.add("lc", "LINE", "C", (4.0, 0.0, 5.0, 0.0))
    live.add("lc2", "LINE", "D", (6.0, 0.0, 7.0, 0.0))
    live.add("md", "LINE", "E", (8.0, 0.0, 9.0, 0.0))
    live.add("md2", "LINE", "F", (10.0, 0.0, 11.0, 0.0))
    for label, first, second, layers in (
        ("Lề GC", Ename("lc"), Ename("lc2"), "C,D"),
        ("Mặt đường", Ename("md"), Ename("md2"), "E,F"),
    ):
        before = {row[0]: tuple(row) for row in env["*gui-rows*"]}
        env["*gui-pick*"] = pld_index(env, label)
        out.picks = [[first], [second], [first], None]
        run_body("gui-bind", env, helpers)
        after = {row[0]: tuple(row) for row in env["*gui-rows*"]}
        for other in after:
            if other != label:
                assert after[other] == before[other], other
        assert after[label] == (label,), after[label]
        assert ev.invoke("gui-lay-get", [label], env, helpers) == layers
        assert ev.invoke("gui-stat", [pld_row(env, label)], env, helpers) == layers
        out.lists.clear()
        run_body("gui-fill", env, helpers)
        assert (
            out.lists["lines"].index(label)
            == out.lists["stat"].index(layers)
            == pld_index(env, label)
        )

    # ---- Role is the surface directly above the object center X. ----
    def box(label, x0, x1, y0=0.0, y1=1.0):
        return [label, x0, y0, x1, y1]

    le_line = [[[90.0, 10.0], [110.0, 10.0]]]
    md_line = [[[190.0, 10.0], [210.0, 10.0]]]
    under_le = box("LE", 95.0, 105.0)
    under_md = box("MD", 195.0, 205.0)
    # A box far from X=0 still takes the line over its own center only.
    pairs = ev.invoke("cp-k98-class", [[under_le, under_md], le_line, md_line, 50.0], env, helpers)
    assert [(pair[0], pair[1]) for pair in pairs] == [
        ("566_CPDG_LDXKC", "LE"),
        ("566_CPDG_TC", "MD"),
    ], pairs

    # Nothing directly above: omitted, however far the box is from any tim X.
    assert (
        ev.invoke("cp-k98-class", [[box("N", 500.0, 510.0)], le_line, md_line, 50.0], env, helpers)
        is None
    )
    # Level role hits, a surface at/below the seed, and a vertical stroke add
    # no role. A sloped surface crossing above the seed does.
    level = [[[[95.0, 5.0], [105.0, 5.0]]], [[[95.0, 5.0], [105.0, 5.0]]], 50.0]
    assert ev.invoke("cp-k98-class", [[box("S", 95.0, 105.0)], *level], env, helpers) is None
    for y in (0.25, 0.5):
        below = [[[[95.0, y], [105.0, y]]], []]
        assert (
            ev.invoke("cp-k98-class", [[box("S", 95.0, 105.0)], *below, 50.0], env, helpers) is None
        )
    vertical = [[[[100.0, 0.0], [100.0, 50.0]]], []]
    assert (
        ev.invoke("cp-k98-class", [[box("S", 95.0, 105.0)], *vertical, 50.0], env, helpers) is None
    )
    sloped = [[[[90.0, 5.0], [110.0, 15.0]]], []]
    assert [
        pair[0]
        for pair in ev.invoke(
            "cp-k98-class", [[box("S", 95.0, 105.0)], *sloped, 50.0], env, helpers
        )
    ] == ["566_CPDG_LDXKC"]

    # A U entirely under a sloped road can have its bbox top ABOVE the road
    # at center X. Cast from the existing boundary seed, not that remote corner.
    grade = box("GRADE", 90.0, 110.0, 0.0, 8.0)
    grade_road = [[[90.0, 10.0], [110.0, 6.0]]]
    assert (
        ev.invoke("cp-k98-class", [[grade], [], grade_road, 50.0], env, helpers)[0][0]
        == "566_CPDG_TC"
    )
    touching = box("TOUCH", 95.0, 105.0, 0.0, 5.0)
    assert (
        ev.invoke(
            "cp-k98-class", [[touching], [], [[[95.0, 5.0], [105.0, 5.0]]], 50.0], env, helpers
        )[0][0]
        == "566_CPDG_TC"
    )
    # Being centered on the tim cannot turn shoulder cover into TC; nor can
    # having three objects force two under the road to become LDXKC.
    near_center = box("CENTER", -1.0, 1.0)
    assert (
        ev.invoke(
            "cp-k98-class", [[near_center], [[[-2.0, 5.0], [2.0, 5.0]]], [], 50.0], env, helpers
        )[0][0]
        == "566_CPDG_LDXKC"
    )
    three = [box(str(i), i * 5.0, i * 5.0 + 2.0) for i in range(3)]
    assert [
        pair[0]
        for pair in ev.invoke(
            "cp-k98-class", [three, [], [[[-1.0, 5.0], [15.0, 5.0]]], 50.0], env, helpers
        )
    ] == ["566_CPDG_TC"] * 3
    for invalid_ceiling in (None, "unknown"):
        assert (
            ev.invoke("cp-k98-class", [[under_le], le_line, [], invalid_ceiling], env, helpers)
            is None
        )

    # Two stacked heights at one X: only the lower cover names the role, so an
    # upper Lề GC line cannot steal a box directly under Mặt đường.
    stacked = [
        [[[90.0, 15.0], [110.0, 15.0]]],
        [[[90.0, 5.0], [110.0, 5.0]]],
        50.0,
    ]
    assert [
        pair[0]
        for pair in ev.invoke("cp-k98-class", [[box("S", 95.0, 105.0)], *stacked], env, helpers)
    ] == ["566_CPDG_TC"]

    # The station circle's top scopes the search: a line on an upper stacked
    # section is not a cover for a lower object with no local surface.
    above = [[[[90.0, 30.0], [110.0, 30.0]]], []]
    assert ev.invoke("cp-k98-class", [[box("S", 95.0, 105.0)], *above, 20.0], env, helpers) is None
    assert [
        pair[0]
        for pair in ev.invoke("cp-k98-class", [[box("S", 95.0, 105.0)], *above, 40.0], env, helpers)
    ] == ["566_CPDG_LDXKC"]

    # cp-lay-segs reads real LINE and straight-polyline geometry; an arc or a
    # bulged curve is unsupported and adds nothing.
    segs_dr = Drawing()
    segs_dr.add("line", "LINE", "LE", (0.0, 5.0, 10.0, 5.0))
    segs_dr.add("poly", "LWPOLYLINE", "MD", (20.0, 5.0, 40.0, 5.0), closed=False)
    segs_dr.ents["poly"]["pairs"].extend([(10, [20.0, 5.0]), (10, [30.0, 7.0]), (10, [40.0, 5.0])])
    segs_dr.add("arc", "LWPOLYLINE", "LE", (50.0, 5.0, 60.0, 5.0), closed=False)
    segs_dr.ents["arc"]["pairs"].extend([(10, [50.0, 5.0]), (42, 0.5), (10, [60.0, 5.0])])
    h, e, _ = drawing_host(segs_dr)
    assert ev.invoke("cp-lay-segs", [["LE"]], e, h) == [[[0.0, 5.0, 0.0], [10.0, 5.0, 0.0]]]
    md_segs = ev.invoke("cp-lay-segs", [["MD"]], e, h)
    assert len(md_segs) == 2 and md_segs[0] == [
        [20.0, 5.0, 0.0],
        [30.0, 7.0, 0.0],
    ], md_segs
    assert ev.invoke("cp-lay-segs", [None], e, h) is None

    # The caller scopes by the current station's top (center Y + radius), not a
    # global ceiling: an upper section's line cannot class a lower object.
    def job_host(surface_y):
        job_dr = Drawing()
        job_dr.add("le", "LINE", "LE", (-5.0, surface_y, 1.0, surface_y))
        h, e, _ = drawing_host(job_dr)
        e.update(
            {
                "*gui-lay*": [("Lề GC", "LE"), ("Mặt đường", "MD")],
                "*gui-rows*": None,
                "*gui-tick*": None,
            }
        )
        item = [[[[-4.0, 0.0], [0.0, 0.0], "J"]], -4.0, 0.0, 0.0, 1.0]
        return ev.invoke("cp-k98-jobs", [[item], [[0.0, 0.0]], 5.0], e, h)

    assert job_host(30.0) is None
    jobs = job_host(2.0)
    assert len(jobs) == 1 and jobs[0][0] == "566_CPDG_LDXKC", jobs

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

    # ---- Station circles own candidates; outward ends follow LDXKC class. ----
    helpers, env, _ = drawing_host(Drawing())

    def bottom(label, x0, x1, y=0.0, y1=None):
        # (cluster minx miny maxx maxy); the label rides on the one segment.
        if y1 is None:
            y1 = y
        return [[[[x0, y], [x1, y], label]], min(x0, x1), y, max(x0, x1), y1]

    def sides(pairs):
        return sorted((pair[0][0][2], pair[1]) for pair in pairs)

    def out_case(bottoms, cens, rad, le, md):
        # le/md are (xa, xb, y) straight LINEs on their own role layer.
        role_dr = Drawing()
        for i, (xa, xb, y) in enumerate(le):
            role_dr.add(f"le{i}", "LINE", "LE", (xa, y, xb, y))
        for i, (xa, xb, y) in enumerate(md):
            role_dr.add(f"md{i}", "LINE", "MD", (xa, y, xb, y))
        h, e, _ = drawing_host(role_dr)
        e.update(
            {
                "*gui-lay*": [("Lề GC", "LE"), ("Mặt đường", "MD")],
                "*gui-rows*": None,
                "*gui-tick*": None,
            }
        )
        return ev.invoke("kb-out-sides", [bottoms, cens, rad], e, h)

    one = [[0.0, 0.0]]
    four = [
        bottom("L1", -12.0, -8.0),
        bottom("L2", -6.0, -4.0),
        bottom("R1", 4.0, 6.0),
        bottom("R2", 8.0, 12.0),
    ]
    # L1 and R2 sit directly under Lề GC; the inner two under Mặt đường.
    assert sides(
        out_case(
            four,
            one,
            100.0,
            [(-11.0, -9.0, 2.0), (9.0, 11.0, 2.0)],
            [(-6.0, -4.0, 2.0), (4.0, 6.0, 2.0)],
        )
    ) == [
        ("L1", -1.0),
        ("R2", 1.0),
    ]

    # Reversed vertex order still selects the geometric outer end.
    rev = [bottom("L", -2.0, -12.0), bottom("R", 30.0, 20.0)]
    assert sides(out_case(rev, one, 100.0, [(-8.0, -6.0, 2.0), (24.0, 26.0, 2.0)], [])) == [
        ("L", -1.0),
        ("R", 1.0),
    ]
    left = ev.invoke("kb-bottom", [rev[0][0], -1.0], env, helpers)
    right = ev.invoke("kb-bottom", [rev[1][0], 1.0], env, helpers)
    # kb-inpt sits min(0.5, 0.25 * length) back from that outer endpoint.
    assert ev.invoke("kb-inpt", [left[1], left[0]], env, helpers)[0] == -11.5
    assert ev.invoke("kb-inpt", [right[1], right[0]], env, helpers)[0] == 29.5

    # A Mặt đường bottom adds no end. No stations, or no positive radius, add
    # none either and must not call cpg-disk.
    both_tc = [bottom("A", -1.0, 1.0), bottom("B", -0.5, 0.5)]
    assert out_case(both_tc, one, 100.0, [], [(-1.0, 1.0, 2.0)]) is None
    center_tc = [bottom("C", -1.0, 1.0)]
    assert out_case(center_tc, one, 100.0, [], [(-1.0, 1.0, 2.0)]) is None
    plain_helpers, plain_env, _ = drawing_host(Drawing())
    plain_env.update({"*gui-lay*": [("Lề GC", "LE"), ("Mặt đường", "MD")]})
    assert ev.invoke("kb-out-sides", [four, None, 100.0], plain_env, plain_helpers) is None
    saved_disk = plain_helpers.pop("cpg-disk")
    assert ev.invoke("kb-out-sides", [four, one, None], plain_env, plain_helpers) is None
    assert ev.invoke("kb-out-sides", [four, one, 0.0], plain_env, plain_helpers) is None
    plain_helpers["cpg-disk"] = saved_disk

    # One offset bottom gets exactly its own outward end.
    assert sides(out_case([bottom("SL", -10.0, -2.0)], one, 100.0, [(-7.0, -5.0, 2.0)], [])) == [
        ("SL", -1.0)
    ]
    assert sides(out_case([bottom("SR", 2.0, 10.0)], one, 100.0, [(5.0, 7.0, 2.0)], [])) == [
        ("SR", 1.0)
    ]

    # Two LDXKC on one side: only the farther center moves, never the inner one.
    same_left = [bottom("LF", -12.0, -8.0), bottom("LN", -4.0, -1.0)]
    assert sides(out_case(same_left, one, 100.0, [(-11.0, -9.0, 2.0), (-3.0, -2.0, 2.0)], [])) == [
        ("LF", -1.0)
    ]
    same_right = [bottom("RN", 1.0, 4.0), bottom("RF", 8.0, 12.0)]
    assert sides(out_case(same_right, one, 100.0, [(2.0, 3.0, 2.0), (9.0, 11.0, 2.0)], [])) == [
        ("RF", 1.0)
    ]

    # Vertically separate stations sharing one tim X, and a second station X,
    # stay independent. Each station's own line, inside its own circle top,
    # covers its bottoms; another section's line does not.
    up_l, up_r = bottom("UL", -10.0, -2.0, 20.0, 21.0), bottom("UR", 2.0, 10.0, 20.0, 21.0)
    low_l, low_r = bottom("DL", -10.0, -2.0, 0.0, 1.0), bottom("DR", 2.0, 10.0, 0.0, 1.0)
    far_l, far_r = bottom("FL", 90.0, 98.0, 40.0, 41.0), bottom("FR", 102.0, 110.0, 40.0, 41.0)
    cens = [[0.0, 20.0], [0.0, 0.0], [100.0, 40.0]]
    stacked = out_case(
        [up_l, up_r, low_l, low_r, far_l, far_r],
        cens,
        12.0,
        [(-8.0, 8.0, 22.0), (-8.0, 8.0, 2.0), (92.0, 108.0, 42.0)],
        [],
    )
    assert sides(stacked) == sorted(
        [
            ("UL", -1.0),
            ("UR", 1.0),
            ("DL", -1.0),
            ("DR", 1.0),
            ("FL", -1.0),
            ("FR", 1.0),
        ]
    )

    # A long U whose bbox touches the circle but whose center is outside both
    # the anchor window and the union rectangle is still a candidate.
    edge = bottom("LONG", -20.0, -1.0, 0.0, 1.0)
    edge_cens = [[0.0, 0.0]]
    buckets = ev.invoke("cp-k98-buckets", [[edge], edge_cens, 5.0], env, helpers)
    assert len(buckets) == 1 and len(buckets[0]) == 3, buckets
    assert sides(out_case([edge], edge_cens, 5.0, [(-11.0, -10.0, 2.0)], [])) == [("LONG", -1.0)]
    assert (
        ev.invoke(
            "cp-k98-buckets",
            [[bottom("FAR", -50.0, -40.0, 0.0, 1.0)], edge_cens, 5.0],
            env,
            helpers,
        )
        is None
    )

    # Two adjacent circles do not share an object: the nearest center owns it.
    near_two = ev.invoke(
        "cp-k98-buckets",
        [[bottom("MID", 10.0, 14.0, 0.0, 1.0)], [[0.0, 0.0], [20.0, 0.0]], 12.0],
        env,
        helpers,
    )
    assert len(near_two) == 1 and near_two[0][0] == [20.0, 0.0], near_two

    # ---- Station centres come from the PLD sample pair and parsed texts. ----
    st = Drawing()
    st.add("tdong", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
    st.add("t1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0), text="Km35+0.00")
    st.add("t2", "TEXT", "LYTRINH", (99.4, 118.0, 100.6, 120.0), text="Km35+0.00")
    helpers, env, _ = drawing_host(st)
    env.update(
        {
            "*gui-rows*": [("Lý trình", Ename("t1")), ("Dóng TK", Ename("tdong"))],
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG")],
        }
    )
    window = [[0.0, 0.0], [300.0, 300.0]]
    stations = ev.invoke("cp-st-cens", [window, ["LYTRINH"], ["DONG"]], env, helpers)
    assert sorted(stations) == [[100.0, 99.0], [100.0, 119.0]], stations

    # Missing labels and a non-measurable offset produce no group.
    env["*gui-rows*"] = [("Lý trình", None), ("Dóng TK", None)]
    assert ev.invoke("cp-st-cens", [window, ["LYTRINH"], ["DONG"]], env, helpers) is None
    st.add("circle", "CIRCLE", "DONG", (100.0, 0.0, 100.0, 0.0))
    env["*gui-rows*"] = [("Lý trình", Ename("t1")), ("Dóng TK", Ename("circle"))]
    assert ev.invoke("cp-st-cens", [window, ["LYTRINH"], ["DONG"]], env, helpers) is None
    env["*gui-rows*"] = [("Lý trình", Ename("t1")), ("Dóng TK", Ename("tdong"))]
    assert ev.invoke("cp-st-cens", [window, ["LYTRINH"], ["DONG"]], env, helpers) == stations

    # ---- One captured view replaces the per-U previous-view return. ----

    def view_host(**over):
        h, e, o = drawing_host(Drawing())
        o.vars.update(
            {
                "CMDACTIVE": 0,
                "VIEWSIZE": 100.0,
                "VIEWMODE": 0,
                "TILEMODE": 1,
                "CVPORT": 2,
                "VIEWCTR": [1000.0, 500.0],
            }
        )
        o.vars.update(over)
        # The drawing sits in a translated UCS; the DCS origin is a display
        # artefact that must never reach the snapshot.
        o.ucs = [30.0, -40.0]
        o.dcs = [10.0, -20.0]
        native_equal = e["="]

        def view_equal(*values):
            assert not any(isinstance(v, CatchError) for v in values), "unguarded getvar error"
            return native_equal(*values)

        e["="] = view_equal
        return h, e, o

    def windows(h, e, o, count, snap):
        grp = [["e1", 0.0, 0.0, 10.0, 10.0]]
        cell = [[0.0, 0.0], [20.0, 20.0]]
        for _ in range(count):
            assert ev.invoke("cp-zoom-pt", [[5.0, 5.0], 2.0, cell, grp], e, h)
            if not snap:
                assert ev.invoke("cp-zoom-back", [], e, h)
        if count > 0 and snap:
            assert ev.invoke("cp-view-put", [snap], e, h)
        return [cmd[:2] for cmd in o.commands]

    # Snapshot is physical WCS at capture time. VIEWCTR is a UCS point, so the
    # centre moves by the UCS translation; a DCS origin must not touch it.
    helpers, env, out = view_host()
    snap = ev.invoke("cp-view-get", [], env, helpers)
    assert snap == [[970.0, 540.0, 0.0], 100.0, 1, 2], snap
    # A DCS origin can sit any distance from the geometry; it must never leak
    # into the centre, or the restore lands in empty space.
    out.dcs = [1.0e6, -1.0e6]
    assert ev.invoke("cp-view-get", [], env, helpers) == snap, "DCS leaked into the snapshot"

    # 0/1/3 windows: no restore, then one ZOOM Center only after all windows.
    assert windows(helpers, env, out, 0, snap) == []
    out.commands.clear()
    got = windows(helpers, env, out, 1, snap)
    assert got == [["_.ZOOM", "_W"], ["_.ZOOM", "_C"]], got
    assert out.commands[-1] == ["_.ZOOM", "_C", [1000.0, 500.0, 0.0], 100.0], out.commands[-1]
    out.commands.clear()
    got = windows(helpers, env, out, 3, snap)
    assert got == [["_.ZOOM", "_W"]] * 3 + [["_.ZOOM", "_C"]], got
    assert out.commands[-1][2] == [1000.0, 500.0, 0.0], out.commands[-1]
    assert out.dcs != [10.0, -20.0], out.dcs  # the DCS frame really moved

    # Unsupported snapshots fall back to legacy: nil, never a guessed view.
    for over in (
        {"VIEWSIZE": None},
        {"VIEWSIZE": 0.0},
        {"VIEWCTR": [1000.0]},
        {"VIEWCTR": ["x", "y"]},
        {"VIEWCTR": [1000.0, 500.0, "z"]},
        {"VIEWCTR": [1000.0, 500.0, 0.0, 1.0]},
        {"VIEWMODE": 1},
        {"CMDACTIVE": 1},
        *(
            {name: CatchError()}
            for name in ("CMDACTIVE", "VIEWSIZE", "VIEWMODE", "TILEMODE", "CVPORT", "VIEWCTR")
        ),
    ):
        h, e, _ = view_host(**over)
        assert ev.invoke("cp-view-get", [], e, h) is None, over
    for over in ({"VIEWMODE": 1}, {"VIEWSIZE": None}):
        h, e, o = view_host(**over)
        assert (
            windows(h, e, o, 3, ev.invoke("cp-view-get", [], e, h))
            == [["_.ZOOM", "_W"], ["_.ZOOM", "_P"]] * 3
        )
    h, e, o = view_host()
    o.trans_fail = True
    assert ev.invoke("cp-view-get", [], e, h) is None

    # Restore refuses another viewport, a busy command, or failed native calls.
    h, e, o = view_host()
    snap = ev.invoke("cp-view-get", [], e, h)
    assert snap is not None
    o.vars["CVPORT"] = 3
    assert not ev.invoke("cp-view-put", [snap], e, h) and not o.commands
    o.vars["CVPORT"] = 2
    o.vars["CMDACTIVE"] = 1
    assert not ev.invoke("cp-view-put", [snap], e, h) and not o.commands
    o.vars["CMDACTIVE"] = 0
    o.cmd_fail = True
    assert not ev.invoke("cp-view-put", [snap], e, h) and not o.commands
    o.cmd_fail = False
    o.trans_fail = True
    assert not ev.invoke("cp-view-put", [snap], e, h) and not o.commands
    o.trans_fail = False
    assert not ev.invoke("cp-view-put", [None], e, h) and not o.commands
    assert not ev.invoke("cp-view-put", [[[1.0, 2.0], 100.0, 1, 2]], e, h)
    assert ev.invoke("cp-view-put", [snap], e, h)
    assert [cmd[:2] for cmd in o.commands] == [["_.ZOOM", "_C"]], o.commands
    for name in ("CMDACTIVE", "TILEMODE", "CVPORT"):
        h, e, o = view_host()
        saved = ev.invoke("cp-view-get", [], e, h)
        o.vars[name] = CatchError()
        assert not ev.invoke("cp-view-put", [saved], e, h) and not o.commands
    # The captured centre is physical WCS, so a UCS change before the restore
    # only changes how that same point is expressed for ZOOM Center.
    h, e, o = view_host()
    saved = ev.invoke("cp-view-get", [], e, h)
    assert saved[0] == [970.0, 540.0, 0.0], saved
    o.dcs = [-4000.0, 2500.0]
    o.ucs = [25.0, -15.0]
    assert ev.invoke("cp-view-put", [saved], e, h)
    assert o.commands[-1] == ["_.ZOOM", "_C", [995.0, 525.0, 0.0], 100.0], o.commands[-1]

    # Both commands read only the one K98 list and classify every U. BIENK98
    # wiring: one spec per outward pair, one kb-bottom call, one EXTEND loop.
    body = load_source()
    bien = body("c:BIENK98")
    cpdg = body("c:CPDG")
    params = ev.read_form(bien)[2]
    assert "lay" in params[params.index("/") + 1 :]
    params = ev.read_form(body("cp-k98-class"))[2]
    split = params.index("/")
    assert params[:split] == ["items", "le-segs", "road-segs", "ymax"], params
    assert "timx" not in params, params
    # The window selects anchors, not source bottoms; circles filter the latter.
    assert '(setq ss (ssget "X" flt))' in bien
    assert '(ssget "C"' not in bien
    assert "kb-k98-lays" in bien and "tb-pick-lays" in bien
    assert "kb-k98-lays" in cpdg and "tb-pick-lays" in cpdg
    assert "cp-k98-jobs" in cpdg and "cp-ask-lays" not in cpdg
    assert "cp-st-cens box txtlay timlay" in cpdg
    assert "(cp-role-items nil lays" in cpdg
    assert "(cp-k98-jobs" in cpdg and "*CPDG-RAD*" in cpdg
    assert "cpg-disk" not in cpdg and "cp-tim-xs" not in cpdg

    # Diagnostic markers bracket the native call, not just the whole bo interval.
    # This checks source wiring only; it cannot simulate native prompt consumption.
    bo_one = body("cp-bo-one")
    assert bo_one.index('(cp-stage "kiểm tra điểm bo")') < bo_one.index("(cp-free-pt ")
    bo_try = body("cp-bo-try")
    assert (
        bo_try.index('(cp-stage "gọi -BOUNDARY")')
        < bo_try.index('(command "_.-BOUNDARY" (trans pt 0 1) "")')
        < bo_try.index('(cp-stage "-BOUNDARY trả điều khiển")')
        < bo_try.index('(if (/= (getvar "CMDACTIVE") 0)')
    )
    # Only documented input may follow the primary call: one Enter to finish the
    # point prompt, then the documented no-argument (command) = Esc. The old
    # undocumented (command nil) continuation is gone.
    assert "(command nil)" not in bo_try

    # ---- Post-boundary tail: entlast is the last MAIN entity. ----
    # A heavy POLYLINE's VERTEX/SEQEND records still follow it in the entity
    # chain. Counting or retagging from (entnext (entlast)) would read those
    # pre-existing subentities: a false outline count and edited old geometry.
    tail = Drawing()
    tail.add("tailpoly", "POLYLINE", "SRC", (0.0, 0.0, 10.0, 10.0))
    tail.add("v1", "VERTEX", "SRC", (0.0, 0.0, 0.0, 0.0))
    tail.add("v2", "VERTEX", "SRC", (10.0, 10.0, 10.0, 10.0))
    tail.add("seqend", "SEQEND", "SRC", (0.0, 0.0, 0.0, 0.0))
    tail.add("new1", "LWPOLYLINE", "0", (0.0, 0.0, 10.0, 10.0))
    chain = ["tailpoly", "v1", "v2", "seqend", "new1"]
    for name in chain:
        tail.ents[name]["pairs"].append((999, name))
    helpers, env, out = drawing_host(tail)
    out.edmods = []
    out.vars.update({"CMDACTIVE": 0, "OSMODE": 0})
    env.update(
        {
            "entlast": lambda: Ename("tailpoly"),
            "entnext": lambda name=None: (
                Ename(chain[chain.index(name) + 1])
                if name in chain and chain.index(name) + 1 < len(chain)
                else None
            ),
            "entmod": lambda pairs: out.edmods.append(
                next((pair[1] for pair in pairs if pair[0] == 999), None)
            ),
        }
    )
    assert ev.invoke("bc-tail-first", ["tailpoly"], env, helpers) == "new1"
    assert ev.invoke("bc-count", ["tailpoly"], env, helpers) == 1
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], None, "OUT"], env, helpers) == 1
    assert out.edmods == ["new1"], out.edmods

    # In-memory mutation: the previous count/retag must fail exactly these
    # assertions, so the check really bites on the old logic.
    legacy = dict(helpers)
    legacy["old-count"] = ev.read_form(
        body("bc-count").replace("(bc-tail-first ent)", "(if ent (entnext ent) (entnext))")
    )
    legacy["old-bo"] = ev.read_form(
        body("cp-bo-try")
        .replace(
            "(setq nxt (bc-tail-first last))",
            "(setq nxt (if last (entnext last) (entnext)))",
        )
        .replace("(bc-count last)", "(old-count last)")
    )
    assert ev.invoke("old-count", ["tailpoly"], env, legacy) == 4
    out.edmods.clear()
    assert ev.invoke("old-bo", [[5.0, 5.0, 0.0], None, "OUT"], env, legacy) == 4
    assert out.edmods == ["v1", "v2", "seqend", "new1"], out.edmods

    # The same helper keeps BOCAT's retag off pre-existing subentities.
    env.update(
        {
            "tblsearch": lambda table, name: None,
            "tb-h566-lay": lambda lay: "H566_" + lay,
        }
    )
    out.edmods.clear()
    ev.invoke("bc-retag", ["tailpoly"], env, helpers)
    assert out.edmods == ["new1"], out.edmods
    legacy["old-retag"] = ev.read_form(
        body("bc-retag").replace(
            "(setq e (bc-tail-first from))",
            "(setq e (if from (entnext from) (entnext)))",
        )
    )
    out.edmods.clear()
    ev.invoke("old-retag", ["tailpoly"], env, legacy)
    assert out.edmods == ["v1", "v2", "seqend", "new1"], out.edmods

    # With no new main entity, the old tail's subentities are not outputs at all.
    assert chain.pop() == "new1"
    out.edmods.clear()
    assert ev.invoke("bc-count", ["tailpoly"], env, helpers) == 0
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], None, "OUT"], env, helpers) == 0
    ev.invoke("bc-retag", ["tailpoly"], env, helpers)
    assert out.edmods == [], out.edmods
    chain.append("new1")

    # After the primary call one Enter may finish -BOUNDARY. A prompt still
    # active after that Enter is cancelled with the documented no-argument
    # (command) = Esc; appended objects come back as a negative count and are
    # not retagged, so the caller can still roll the owned group back.
    def pending(*args):
        out.commands.append(list(args))
        out.vars["CMDACTIVE"] = 0 if not args else 1
        return None

    out.commands.clear()
    out.edmods.clear()
    out.vars["CMDACTIVE"] = 0
    env["command"] = pending
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], None, "OUT"], env, helpers) == -1
    assert out.commands[-1] == [] and [c for c in out.commands if c == [""]] == [[""]], out.commands
    assert out.edmods == [], out.edmods

    # If cancellation does not return the host to idle, do not count or retag
    # its in-progress entity chain. The caller must take its existing hang exit.
    next_entity = env["entnext"]

    def still_pending(*args):
        out.commands.append(list(args))
        out.vars["CMDACTIVE"] = 1
        return None

    def idle_next(name=None):
        assert out.vars["CMDACTIVE"] == 0, "entity walk while native command is active"
        return next_entity(name)

    out.commands.clear()
    out.vars["CMDACTIVE"] = 0
    env.update({"command": still_pending, "entnext": idle_next})
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], None, "OUT"], env, helpers) is None
    assert out.commands == [["_.-BOUNDARY", [5.0, 5.0, 0.0], ""], [""], []], out.commands
    assert out.edmods == [], out.edmods
    env.update({"command": pending, "entnext": next_entity})
    out.vars["CMDACTIVE"] = 0

    # A cancelled bo may already have appended objects. The negative count is
    # not "made", but CPDG must still mark the run changed so the owned group
    # can be rolled back when nothing else was created.
    assert "(and (numberp nnew) (< nnew 0))" in cpdg

    # ---- Undo stays inside this run's owned, closed group. ----
    # U is the only operation in the scan that can remove pre-existing entities,
    # and it is sent only for a group this run opened, confirmed closed, and
    # provably changed. Host calls are stubs: this checks dispatch, not native
    # restoration.
    def undo_run(owned, changed, discard, active, end_ok=True, end_effect=True):
        state = {"ctl": 61, "active": active, "commands": []}

        def undo_cmd(args):
            state["commands"].append(list(args))
            if args == ["_.UNDO", "_End"]:
                if end_ok and end_effect:
                    state["ctl"] &= ~8
                return end_ok
            assert args == ["_.U"], args
            # A sent U is modelled as reverting the closed group only.
            return True

        undo_env = ev.environment()
        undo_env.update(
            {
                "getvar": lambda name: state["ctl"] if name == "UNDOCTL" else state["active"],
                "cp-cmd": undo_cmd,
            }
        )
        # cp-cmd is a real helper in the default set; this sweep stubs it so the
        # dispatch (not a second copy of cp-cmd) is what is under test.
        result = ev.invoke(
            "cp-undo-close",
            [owned, changed, discard],
            undo_env,
            {key: value for key, value in helpers.items() if key != "cp-cmd"},
        )
        return ev.truth(result[1]), ev.truth(result[0]), state["commands"]

    for owned, changed, discard, active, end_ok, end_effect, send in [
        (True, True, True, 0, True, True, True),
        (True, False, True, 0, True, True, False),
        (False, True, True, 0, True, True, False),
        (True, True, False, 0, True, True, False),
        (True, True, True, 1, True, True, False),
        (True, True, True, 0, False, True, False),
        (True, True, True, 0, True, False, False),
    ]:
        sent, still_owned, commands = undo_run(
            owned, changed, discard, active, end_ok, end_effect
        )
        assert sent == send, (owned, changed, discard, active, end_ok, end_effect, commands)
        assert (["_.U"] in commands) == send, commands
        if not owned or active:
            assert not commands, commands
        closed = active == 0 and end_ok and end_effect
        assert still_owned == (owned and not closed), (owned, closed, commands)

    # ---- A missing or dead tail marker means "no new output". ----
    # A nil marker is the documented dangerous case: AutoLISP (entnext) with no
    # argument starts at the FIRST entity of the drawing, so the old helper
    # counted and retagged every pre-existing entity onto the output layer.
    # A dead ename has no documented "next" here, so the stub fails the run if
    # it is ever traversed; the entget guard must refuse the walk first. The
    # fixture does not claim any native behaviour for a dead ename.
    pre = Drawing()
    pre_chain = ["old1", "old2", "old3"]
    for name in pre_chain:
        pre.add(name, "LWPOLYLINE", "SRC", (0.0, 0.0, 1.0, 1.0))
        pre.ents[name]["pairs"].extend([(62, 7), (999, name)])
    nil_helpers, nil_env, nil_out = drawing_host(pre)
    nil_out.vars.update({"CMDACTIVE": 0, "OSMODE": 0})
    nil_out.edmods = []

    def walk_from(name=None):
        if name is None:
            return Ename(pre_chain[0])
        if name == "gone":
            raise AssertionError("a dead marker was traversed")
        if name in pre_chain and pre_chain.index(name) + 1 < len(pre_chain):
            return Ename(pre_chain[pre_chain.index(name) + 1])
        return None

    nil_env.update(
        {
            "entnext": walk_from,
            "tblsearch": lambda *_args: None,
            "tb-h566-lay": lambda lay: "H566_" + lay,
            "entmod": lambda pairs: nil_out.edmods.append(
                next(pair[1] for pair in pairs if pair[0] == 999)
            ),
        }
    )
    assert ev.invoke("bc-tail-first", [None], nil_env, nil_helpers) is None, (
        "a nil marker walked from the drawing's first entity"
    )
    assert ev.invoke("bc-tail-first", ["gone"], nil_env, nil_helpers) is None, (
        "a dead marker was not refused before the walk"
    )
    assert ev.invoke("bc-count", [None], nil_env, nil_helpers) == 0, (
        "a nil marker counted the whole drawing as new output"
    )
    ev.invoke("bc-retag", [None], nil_env, nil_helpers)
    assert nil_out.edmods == [], nil_out.edmods
    # The boundary command is stubbed and appends nothing.
    nil_env["entlast"] = lambda: None
    assert ev.invoke("cp-bo-try", [[0.5, 0.5, 0.0], None, "566_CPDG_TC"], nil_env, nil_helpers) == 0
    assert nil_out.edmods == [], nil_out.edmods
    nil_env["entlast"] = lambda: Ename("gone")
    assert ev.invoke("cp-bo-try", [[0.5, 0.5, 0.0], None, "566_CPDG_TC"], nil_env, nil_helpers) == 0
    assert nil_out.edmods == [], nil_out.edmods

    # In-memory mutation: the previous unanchored walk must fail these same
    # assertions, so the nil/dead guard really bites. The dead marker stub
    # raises when traversed; the old walk reaches it before any entget check.
    dead = dict(nil_helpers)
    dead["old-count"] = ev.read_form(
        body("bc-count").replace("(bc-tail-first ent)", "(if ent (entnext ent) (entnext))")
    )
    dead["old-retag"] = ev.read_form(
        body("bc-retag").replace(
            "(setq e (bc-tail-first from))",
            "(setq e (if from (entnext from) (entnext)))",
        )
    )
    nil_out.edmods.clear()
    assert ev.invoke("old-count", [None], nil_env, dead) == 3
    ev.invoke("old-retag", [None], nil_env, dead)
    assert nil_out.edmods == ["old1", "old2", "old3"], nil_out.edmods
    try:
        ev.invoke("old-count", ["gone"], nil_env, dead)
    except AssertionError as exc:
        assert "dead marker was traversed" in str(exc), exc
    else:
        raise AssertionError("the old walk did not touch the dead marker")

    # A live marker names the real tail (old3). The stubbed boundary appends
    # new1 and new2 DURING the call, so only those may be retagged; every
    # original keeps its layer, colour and existence.
    live = Drawing()
    live_chain = ["old1", "old2", "old3"]
    for name in live_chain:
        live.add(name, "LWPOLYLINE", "SRC", (0.0, 0.0, 1.0, 1.0))
        live.ents[name]["pairs"].extend([(62, 7), (999, name)])
    live_helpers, live_env, live_out = drawing_host(live)
    live_out.vars.update({"CMDACTIVE": 0, "OSMODE": 0})
    live_out.edmods = []

    def live_next(name=None):
        if name is None:
            return Ename(live_chain[0])
        if name in live_chain and live_chain.index(name) + 1 < len(live_chain):
            return Ename(live_chain[live_chain.index(name) + 1])
        return None

    def live_command(*args):
        live_out.commands.append(list(args))
        if list(args)[:1] == ["_.-BOUNDARY"]:
            for new in ("new1", "new2"):
                live.add(new, "LWPOLYLINE", "0", (0.0, 0.0, 1.0, 1.0))
                live.ents[new]["pairs"].append((999, new))
                live_chain.append(new)
        return None

    def live_edmod(pairs):
        name = next(pair[1] for pair in pairs if pair[0] == 999)
        live_out.edmods.append(name)
        # Apply the write the way entmod would, minus the test sentinel.
        live.ents[name]["pairs"] = [pair for pair in pairs if pair[0] != 999]

    live_env.update(
        {
            "entlast": lambda: Ename("old3"),
            "entnext": live_next,
            "tblsearch": lambda *_args: None,
            "command": live_command,
            "entmod": live_edmod,
        }
    )
    assert ev.invoke("cp-bo-try", [[0.5, 0.5, 0.0], None, "566_CPDG_TC"], live_env, live_helpers) == 2
    assert live_out.edmods == ["new1", "new2"], live_out.edmods
    for name in ("old1", "old2", "old3"):
        pairs = live.ents[name]["pairs"]
        assert name in live.ents and (8, "SRC") in pairs and (62, 7) in pairs, (name, pairs)
    for name in ("new1", "new2"):
        pairs = live.ents[name]["pairs"]
        assert (8, "566_CPDG_TC") in pairs and (62, 7) in pairs, (name, pairs)

    # One capture attempt, pending marked before the zoom, and no per-U return
    # when a snapshot exists; the legacy return stays after its native bo.
    assert cpdg.count("(setq vget (cp-view-get))") == 1
    assert "(if (not vtry)" in cpdg
    zoom_at = cpdg.index("(cp-zoom-pt pick far cbox grp)")
    assert cpdg.index('(cp-stage "zoom")') < cpdg.index("(setq vneed (if vget T nil))") < zoom_at
    assert zoom_at < cpdg.index("(setq vneed T)") < cpdg.index("(cp-bo-one pick bset outlay)")
    bo_at = cpdg.index("(cp-bo-one pick bset outlay)")
    fallback_at = cpdg.index("(if (and (null vget) zoomed)", bo_at)
    assert cpdg.index("(cp-zoom-back)", zoom_at) > bo_at
    assert "(cp-zoom-back)" in cpdg[fallback_at : fallback_at + 400]
    assert "(if zoomed" not in cpdg
    # Normal restore runs once after the bo loop and before the group ends.
    tail = cpdg[cpdg.index("(foreach job jobs") :]
    assert tail.count("(if vneed") == 1
    assert "(cp-undo-close uopen chg (= nmade 0))" in tail[tail.index("(if vneed") :]
    # Error restore follows cancellation and still precedes ending the group.
    err = cpdg[cpdg.index("(defun *error* (msg)") : cpdg.index(";; Esc during -BOUNDARY")]
    assert err.index("(cp-esc)") < err.index("(if vneed") < err.index("vla-EndUndoMark")
    # One restore call site per exit, each guarded by the shared pending flag.
    assert cpdg.count("(cp-view-put vget)") == 2
    assert cpdg.count("(if vneed") == 2
    # VIEWCTR is a UCS point, so capture is UCS->WCS (1 0) and never DCS (2 0).
    # Restore is WCS->current UCS (0 1) with _C, never a final _P.
    vget = body("cp-view-get")
    vput = body("cp-view-put")
    assert "1 0)" in vget and "2 0)" not in vget, "VIEWCTR is UCS, not DCS"
    assert "(list cen size tm cv)" in vget
    assert '"_C"' in vput and '"_P"' not in vput and "0 1)" in vput
    assert '(numberp (setq cur (vl-catch-all-apply \'getvar (list "CMDACTIVE"))))' in vput
    assert "cp-st-cens box txtlay timlay" in bien
    assert "(setq sides (kb-out-sides items cens *CPDG-RAD*))" in bien
    assert "cpg-disk" not in bien
    assert "(setq cl (car pr) sb (kb-bottom cl (cadr pr)))" in bien
    assert bien.count("(kb-bottom ") == 1
    assert "(kb-inpt (car sa) (cadr sa))" in bien
    assert '(command "_.EXTEND" "")' in bien
    assert "(command (list (car pr) (cadr pr)))" in bien
    assert "(tb-cur-ed (if (and ed" in bien and "(entlast)" in bien
    assert "cp-k98-demo" not in SRC.read_bytes().decode("utf-8")
    for name in ("kb-k98-lays", "gui-bind", "gui-fill", "c:CPDG", "c:BIENK98"):
        for old in ("K98 TC", "K98 LDXKC"):
            assert old not in body(name), (name, old)

    # The distance-to-tim split is gone, its helpers with it, and both callers
    # read the two surface layers before they classify.
    for name in ("cp-k98-class", "cp-k98-jobs", "kb-out-sides", "c:CPDG", "c:BIENK98"):
        for old in ("cp-tim-gap", "cp-tim-on", "cp-tim-keep", "cp-tim-xs"):
            assert old not in body(name), (name, old)
    assert "cp-lay-segs" in body("cp-k98-jobs") and "cp-lay-segs" in body("kb-out-sides")
    assert cpdg.index("Chưa chọn Lề GC") < cpdg.index("(cp-k98-jobs")
    assert cpdg.index("Chưa chọn Mặt đường") < cpdg.index("(cp-k98-jobs")
    assert bien.index("Chưa chọn Lề GC") < bien.index("(kb-out-sides")
    assert bien.index("Chưa chọn Mặt đường") < bien.index("(kb-out-sides")

    # ---- GUI settings survive a mocked restart through one native env var. ----
    # The real save prints one data list; the real load reads that text back.
    literals = [None, [], "Lề_GC", r"A\B", 'A"B', 12.5]
    assert lisp_read(lisp_print(literals)) == [None, None, *literals[2:]]
    store = {}
    helpers, env, out = drawing_host(Drawing(), store)
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", env, helpers)
    layer_sets = [
        ("Đường tự nhiên", "HT"),
        ("Nối nét thấp", "NOI"),
        ("K98", "K98A,K98B"),
        ("Lề GC", "LE"),
        ("Mặt đường", "MD"),
        ("Dóng TK", "DONG"),
        ("Lý trình", "LYTRINH"),
    ]
    for label, layers in layer_sets:
        env["gui-lay-put"](label, layers)
    ticks = [("giuak98", "1"), ("bienk98", "0"), ("danhcap", "1"), ("cpdg", "0")]
    env["*gui-tick*"] = list(ticks)
    env["*cpdg-rad*"] = 12.5
    env["*lt-rad*"] = 7.5
    env["*lt-text*"] = ["LYTRINH"]
    env["*lt-dong*"] = ["DONG"]
    env["*lt-kl*"] = ["566_CPDG_TC", "566_CPDG_LDXKC"]
    env["*gui-page*"] = "lt"
    ev.invoke("gui-snap-save", [], env, helpers)
    saved = store["H566_GUI_SETTINGS_V1"]
    assert saved.startswith("(") and '"lt"' in saved, saved

    # A second host starts with fresh globals and shares only the native store.
    helpers2, env2, out2 = drawing_host(Drawing(), store)
    env2["gui-snap-load"]()
    assert env2["*gui-lay*"] == layer_sets, env2["*gui-lay*"]
    assert env2["*gui-tick*"] == ticks, env2["*gui-tick*"]
    assert env2["*cpdg-rad*"] == 12.5
    assert env2["*lt-rad*"] == 7.5
    assert env2["*lt-text*"] == ["LYTRINH"]
    assert env2["*lt-dong*"] == ["DONG"]
    assert env2["*lt-kl*"] == ["566_CPDG_TC", "566_CPDG_LDXKC"]
    assert env2["*gui-page*"] == "lt"

    # A PLD-only setup must also round-trip while all LT lists are still nil.
    partial_store = {}
    ph, pe, _ = drawing_host(Drawing(), partial_store)
    pe.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", pe, ph)
    pe["gui-lay-put"]("K98", "K98A,K98B")
    pe.update({"*gui-page*": "pld", "*cpdg-rad*": 12.5})
    ev.invoke("gui-snap-save", [], pe, ph)
    _, fresh, _ = drawing_host(Drawing(), partial_store)
    fresh["gui-snap-once"]()
    assert fresh["*gui-page*"] == "pld" and fresh["*cpdg-rad*"] == 12.5
    assert fresh["*gui-lay*"] == [("K98", "K98A,K98B")]
    assert fresh["*gui-tick*"] == pe["*gui-tick*"]
    assert all(fresh[key] is None for key in ("*lt-text*", "*lt-dong*", "*lt-kl*"))

    # Opening the dialog seeds rows without dropping the restored values.
    env2["*gui-rows*"] = None
    run_body("gui-seed", env2, helpers2)
    assert ev.invoke("gui-lay-get", ["K98"], env2, helpers2) == "K98A,K98B"
    assert ev.invoke("gui-stat", [pld_row(env2, "K98")], env2, helpers2) == "K98A,K98B"
    assert env2["*gui-tick*"] == ticks and env2["*cpdg-rad*"] == 12.5

    def snapshot_state():
        return {
            key: value
            for key, value in env2.items()
            if key.startswith(("*gui-", "*lt-", "*cpdg-", "*h566-"))
        }

    # Missing, empty, non-list, unknown-key, ENAME, bad radius, over-long sample
    # and bad tick each leave every global alone and raise nothing.
    for bad in (
        None,
        "",
        "not-a-list",
        '(("unknown" "x"))',
        '(("page" lt))',
        '(("page" #<Entity name: 1>))',
        '(("cpg-rad" 0.0))',
        '(("cpg-off" "0.6"))',
        '(("cpg-off" nil))',
        '(("lt-text" ("A" "B")))',
        '(("lt-kl" "566_CPDG_TC"))',
        '(("giuak98" "2"))',
        '(("page" "lt") ("page" "pld"))',
    ):
        before = snapshot_state()
        store["H566_GUI_SETTINGS_V1"] = bad
        env2["gui-snap-load"]()
        assert snapshot_state() == before, bad

    # A storage failure is one warning that names the env var, never silence.
    before_store = dict(store)
    out.store_raises.append(RuntimeError("native store down"))
    out.notes.clear()
    ev.invoke("gui-snap-save", [], env, helpers)
    assert store == before_store, store
    assert any("H566_GUI_SETTINGS_V1" in note for note in out.notes), out.notes
    out2.store_raises.append(RuntimeError("native store down"))
    before = snapshot_state()
    env2["gui-snap-load"]()
    assert snapshot_state() == before

    # The APPLOAD demo keeps its temporary layer values in RAM and never writes.
    demo_store = {}
    dh, de, do = drawing_host(Drawing(), demo_store)
    de.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", de, dh)
    run_body("gui-stat-demo", de, dh)
    assert demo_store == {}, demo_store

    # One load per session: a warm APPLOAD keeps the value the user changed.
    warm_store = {"H566_GUI_SETTINGS_V1": '(("page" "pld") ("lt-rad" 3.0))'}
    dh2, de2, _ = drawing_host(Drawing(), warm_store)
    assert de2["*h566-gui-loaded*"] is None
    de2["gui-snap-once"]()
    assert de2["*gui-page*"] == "pld" and de2["*lt-rad*"] == 3.0
    de2["*gui-page*"] = "lt"
    de2["*lt-rad*"] = 9.5
    de2["gui-snap-once"]()
    assert de2["*gui-page*"] == "lt" and de2["*lt-rad*"] == 9.5
    assert de2["*h566-gui-loaded*"] is True

    # c:H566 saves right after the dialog returns, before any scan can throw.
    dlg_store = {}
    helpers3, env3, out3 = drawing_host(Drawing(), dlg_store)
    env3.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", env3, helpers3)
    env3["*gui-lay*"] = [("Nối nét thấp", "NOI")]
    env3["*gui-tick*"] = list(ticks)

    def dialog(*rcs):
        queue = [value if callable(value) else (lambda v=value: v) for value in rcs]

        def show(*_args):
            return queue.pop(0)()

        env3["gui-show"] = show

    def switch_page():
        env3["*gui-page*"] = "lt"
        return 4

    dialog(0)
    run_body("c:h566", env3, helpers3)
    assert len(out3.store_writes) == 1 and "H566_GUI_SETTINGS_V1" in dlg_store

    writes = len(out3.store_writes)
    dialog(switch_page, 0)
    run_body("c:h566", env3, helpers3)
    assert len(out3.store_writes) == writes + 2, out3.store_writes
    assert '"lt"' in dlg_store["H566_GUI_SETTINGS_V1"]

    # A scan error after the return cannot lose the snapshot already written.
    env3["*gui-page*"] = "pld"

    def boom(*_args):
        raise RuntimeError("scan")

    writes = len(out3.store_writes)
    env3["gui-show"] = lambda *_args: 2
    env3["gui-add"] = boom
    try:
        run_body("c:h566", env3, helpers3)
    except RuntimeError:
        pass
    else:
        raise AssertionError("the queued scan error must escape")
    assert len(out3.store_writes) == writes + 1, "snapshot before the scan"

    # A refused registration adds no write; an accepted one writes once more.
    env3["*gui-page*"] = "pld"
    pld_helpers = {k: v for k, v in helpers3.items() if k != "gui-bind"}
    writes = len(out3.store_writes)
    env3["gui-bind"] = lambda *_args: None
    dialog(3, 0)
    run_body("c:h566", env3, pld_helpers)
    assert len(out3.store_writes) == writes + 2, "cancel adds no write"
    writes = len(out3.store_writes)
    env3["gui-bind"] = lambda *_args: True
    dialog(3, 0)
    run_body("c:h566", env3, pld_helpers)
    assert len(out3.store_writes) == writes + 3, "accepted registration writes"
    env3["*gui-page*"] = "lt"
    lt_helpers = {k: v for k, v in helpers3.items() if k != "lt-gui-bind"}
    writes = len(out3.store_writes)
    env3["lt-gui-bind"] = lambda *_args: True
    dialog(3, 0)
    run_body("c:h566", env3, lt_helpers)
    assert len(out3.store_writes) == writes + 3, "accepted LT registration writes"

    # The real binds return T only for an accepted change, nil for a refusal.
    bd = Drawing()
    bd.add("bd", "LINE", "SOME", (0.0, 0.0, 1.0, 1.0))
    bh, be, bo = drawing_host(bd)
    be.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    run_body("gui-seed", be, bh)
    be["*gui-pick*"] = None
    assert not run_body("gui-bind", be, bh)
    be["*gui-pick*"] = pld_index(be, "Khoảng cách X")
    assert not run_body("gui-bind", be, bh)
    be["*gui-pick*"] = pld_index(be, "Đường tự nhiên")
    bo.picks = [[Ename("bd")]]
    assert run_body("gui-bind", be, bh) is True
    bo.picks = [None]
    assert not run_body("gui-bind", be, bh)
    be["*gui-pick*"] = pld_index(be, "Bán kính")
    bo.reals = [5.0]
    assert run_body("gui-bind", be, bh) is True
    bo.reals = [None]
    assert not run_body("gui-bind", be, bh)
    be["*lt-pick*"] = row_index(bh, be, "Bán kính")
    bo.reals = [4.0]
    assert run_body("lt-gui-bind", be, bh) is True
    bo.reals = [None]
    assert not run_body("lt-gui-bind", be, bh)
    be["*lt-pick*"] = None
    assert not run_body("lt-gui-bind", be, bh)

    # c:DANHCAP persists its accepted layer list; an early stop writes nothing.
    dan_store = {}
    dan_drawing = Drawing()
    dan_drawing.add("nl", "LINE", "NOI", (0.0, 0.0, 10.0, 0.0))
    dh3, de3, do3 = drawing_host(dan_drawing, dan_store)
    # Mutate the host's own helper table so vl-catch-all-apply sees the same one.
    dan_helpers = dh3
    dan_helpers.pop("bc-lay-str", None)
    dan_helpers["c:dancap"] = ev.read_form(without_defun(body("c:DANHCAP"), "*error*"))
    dan_helpers["tb-low-paths"] = ev.read_form("(defun tb-low-paths (items fuzz) nil)")
    de3.update(
        {
            "*gui-lay*": [("Nối nét thấp", "NOI")],
            "*gui-tick*": None,
            "*gui-from*": True,
            "*gui-win*": None,
            "tb-lays-wild": lambda _lays: None,
            "tb-lays-blocked": lambda *_args: None,
            "tb-blocked-p": lambda _ent: None,
            "tb-open-pts": lambda _ent: [[0.0, 0.0], [10.0, 0.0]],
            "tb-prefer-ed": lambda _ents, _lay: [(0, "LINE"), (8, "NOI")],
            "tb-red-poly": lambda _ed, _pts, _col: True,
            "tb-lay-col": lambda _lay: 1,
            "bc-lay-str": lambda _lays: "NOI",
        }
    )
    run_body("c:dancap", de3, dan_helpers)
    assert "H566_GUI_SETTINGS_V1" in dan_store, dan_store
    assert ev.invoke("gui-lay-get", ["Nối nét thấp"], de3, dan_helpers) == "NOI"
    writes = len(do3.store_writes)
    de3["*gui-lay*"] = None
    run_body("c:dancap", de3, dan_helpers)
    assert len(do3.store_writes) == writes, "an early stop must not write"

    # ---- A restart keeps the CPDG calibration without any saved ENAME. ----
    # The sample rows are intentionally not persisted. CPDG only needs the
    # signed X calibration, and a reused value must still match a current
    # text/dóng pair before it is trusted.
    for expected_off in (-0.6, 0.0, 0.6):
        rdraw = Drawing()
        rdraw.add("rdong", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
        text_x = 100.0 - expected_off
        rdraw.add(
            "rtext", "TEXT", "LYTRINH", (text_x, 98.0, text_x + 1.2, 100.0),
            text="Km35+0.00", text_x=text_x,
        )
        rstore = {}
        rh, re, ro = drawing_host(rdraw, rstore)
        re.update(
            {
                "*gui-rows*": [("Lý trình", Ename("rtext")), ("Dóng TK", Ename("rdong"))],
                "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG")],
                "*gui-tick*": [("cpdg", "1")],
                "*cpdg-rad*": 12.5,
                "*lt-text*": ["LYTRINH"],
                "*lt-dong*": ["DONG"],
                "*lt-kl*": ["566_CPDG_TC"],
            }
        )
        ev.invoke("gui-snap-save", [], re, rh)
        saved = rstore["H566_GUI_SETTINGS_V1"]
        assert '"cpg-off"' in saved, saved

        # A fresh APPLOAD shares only the store; zero and either sign work.
        fh, fe, fo = drawing_host(rdraw, rstore)
        fe["gui-snap-once"]()
        window = [[0.0, 0.0], [300.0, 300.0]]
        assert ev.invoke("gui-src", ["Lý trình"], fe, fh) is None
        assert ev.invoke("gui-src", ["Dóng TK"], fe, fh) is None
        assert abs(fe["*cpdg-off*"] - expected_off) < 1e-9, fe["*cpdg-off*"]
        stations = ev.invoke("cp-st-cens", [window, ["LYTRINH"], ["DONG"]], fe, fh)
        assert stations == [[100.0, 99.0]], stations

    # A value without a current text/dóng pair at exactly that offset must
    # yield no calibration; matching coordinates are not a drawing identity.
    fe["*cpdg-off*"] = 5.0
    assert ev.invoke("cpg-off", [], fe, fh) is None
    assert ev.invoke("cp-st-cens", [window, ["LYTRINH"], ["DONG"]], fe, fh) is None
    fe["*cpdg-off*"] = 0.6
    fe["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Dóng TK", "MISSING")]
    assert ev.invoke("cpg-off", [], fe, fh) is None
    fe["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG")]

    # A save after the restart must keep the remembered value, not drop it.
    ev.invoke("gui-snap-save", [], fe, fh)
    assert '"cpg-off"' in rstore["H566_GUI_SETTINGS_V1"], rstore["H566_GUI_SETTINGS_V1"]

    # Live samples still win over the remembered value.
    lh, le, lo = drawing_host(rdraw, rstore)
    le.update(
        {
            "*gui-rows*": [("Lý trình", Ename("rtext")), ("Dóng TK", Ename("rdong"))],
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG")],
            "*cpdg-off*": 5.0,
        }
    )
    assert abs(ev.invoke("cpg-off", [], le, lh) - 0.6) < 1e-9
    assert (
        ev.invoke("cp-st-cens", [window, ["LYTRINH"], ["DONG"]], le, lh)
        == stations
    )

    # Standalone GIUAK98 must measure the two explicit command-line picks,
    # independent of any remembered calibration or GUI sample rows.
    for remembered in (None, 5.0):
        ch, ce, co = drawing_host(rdraw)
        ch["c:giuak98"] = ev.read_form(without_defun(body("c:GIUAK98"), "*error*"))
        ch.pop("kg-text-xs")
        ce.update(
            {
                "*cpdg-off*": remembered,
                "*gui-from*": None,
                "*gui-win*": None,
                "*gui-rows*": None,
                "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG")],
                "tblsearch": lambda *_args: [(70, 0)],
                # Stop after the measured offset, before any drawing command.
                "kg-text-xs": lambda *_args: None,
            }
        )
        co.picks = [[Ename("rdong"), [100.0, 0.0]], [Ename("rtext"), [99.4, 99.0]]]
        co.points = [None]
        run_body("c:giuak98", ce, ch)
        assert any("Khoảng cách X" in str(note) and "0.600" in str(note) for note in co.notes), (
            remembered, co.notes
        )
        assert not co.picks and not co.points and not co.commands, co.commands

    # The PLD status displays the saved setting without pretending the LT
    # page has fresh samples, and displaying it must not write the store.
    writes = list(fo.store_writes)
    assert ev.invoke("gui-stat", [["Khoảng cách X", None]], fe, fh) == "0.600"
    assert fo.store_writes == writes and fe["*lt-text-sample*"] is None
    assert fe["*lt-dong-sample*"] is None

    # A mismatching drawing must fail closed without trying every text/dong
    # combination. Count the real provider's three-argument offset comparisons.
    grid = Drawing()
    count = 24
    for i in range(count):
        x = float(i * 100)
        grid.add(f"t{i}", "TEXT", "LYTRINH", (x, 98.0, x + 1.0, 100.0),
                 text=f"Km35+{i}.00", text_x=x)
        grid.add(f"d{i}", "LINE", "DONG", (x + 50.0, 0.0, x + 50.0, 50.0))
    gh, ge, go = drawing_host(grid)
    ge.update({"*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG")],
               "*cpdg-off*": 0.6})
    minus, comparisons = ge["-"], []

    def counted_minus(*args):
        if len(args) == 3 and args[2] == 0.6:
            comparisons.append(args)
        return minus(*args)

    ge["-"] = counted_minus
    assert ev.invoke("cpg-off", [], ge, gh) is None
    assert len(comparisons) <= 2 * count, len(comparisons)

    # One calibration provider for every GUI scan command. Explicit command-line
    # picks still win, and LT keeps its own fresh per-session sample pair.
    for name in ("c:CPDG", "c:BIENK98", "c:GIUAK98", "cp-st-cens"):
        assert "(cpg-off)" in body(name), name
    for name in ("c:CPDG", "c:BIENK98"):
        assert '(gui-src "Lý trình")' not in body(name), name
        assert '(gui-src "Dóng TK")' not in body(name), name
    for name in ("gui-snap-save", "gui-snap-ok", "gui-snap-load"):
        assert "cpg-off" in body(name), name
    assert "(cpg-off)" not in body("lt-gui-run")
    assert "*LT-TEXT-SAMPLE*" in body("lt-gui-run")

    print(
        "PASS: real LT/CPDGX defuns with host stubs: signed/zero PLD offsets,"
        " TEXT/MTEXT alignment and sample guards, canonical CSV centres,"
        " labelled-dong assignment, circle overlap/ties and closed-area guards,"
        " read-only calibrated X status; the PLD Khoảng cách X row sits after"
        " Dóng TK, shows the signed distance, and ignores a status double-click;"
        " the KL radius is the typed positive number, kept on Enter/cancel/"
        " zero/negative; one K98 multi-layer row feeds CPDG and BIENK98, the"
        " Lề GC and Mặt đường surfaces above each center pick LDXKC or TC, the"
        " station top scopes the search only, and only an outward end is"
        " extended; one WCS view snapshot replaces the per-U"
        " previous-view zoom and restores once with ZOOM Center; the safe GUI"
        " settings survive a mocked restart through H566_GUI_SETTINGS_V1 and the"
        " measured X calibration is reused only when current geometry confirms it,"
        " a missing or erased tail marker counts and retags nothing, so only"
        " entities after a live marker become output"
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
