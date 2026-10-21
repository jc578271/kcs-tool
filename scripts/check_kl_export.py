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
import math
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def dcl_controls():
    """Control type and declared attributes from the real DCL.

    Native widget contracts, not mock conveniences: a :button paints its
    declared label (it has no value attribute); a :list_box shows its items and
    its tile value is the selected item index ("" clears the selection); a
    :text paints the value set with set_tile.
    """
    text = (ROOT / "autolisp" / "hoang_566.dcl").read_bytes()
    text = text[3:].decode("utf-8") if text.startswith(b"\xef\xbb\xbf") else text.decode("utf-8")
    controls = {}
    for kind in ("button", "text", "list_box"):
        for block in re.findall(r":\s*%s\s*\{(.*?)\}" % kind, text, re.S):
            key = re.search(r'key\s*=\s*"([^"]+)"', block)
            if not key:
                continue
            control = {"type": kind}
            for attr in ("label", "width", "height", "multiple_select",
                         "fixed_width", "fixed_height"):
                found = re.search(r'\b%s\s*=\s*"?([^";]*)"?' % attr, block)
                if found:
                    control[attr] = found.group(1).strip()
            controls[key.group(1)] = control
    return controls


DCL_CONTROLS = dcl_controls()
DCL_BUTTONS = {
    key: control.get("label", "")
    for key, control in DCL_CONTROLS.items()
    if control["type"] == "button"
}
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
kg-text-x kg-text-xs kg-chain kg-chain-x kg-low-end kg-sep kg-keep kg-hit kg-segs
tb-pt tb-segs tb-lwverts tb-heavyverts tb-closed-p tb-keep tb-drop tb-h566-lay tb-ce-pairs tb-cur-ed tb-poly-data
bc-lo bc-hi bc-mid bc-meet bc-lay-esc bc-lay-str bc-lay-has bc-records
bc-keep-p bc-in bc-grow bc-union bc-area bc-cover bc-gather bc-cells
bc-widths bc-median bc-seed-span bc-axis-span bc-pack bc-has-wide bc-bands bc-proj
tb-v- tb-dot tb-len tb-at kb-src-segs kb-bottom kb-inpt kb-k98-lays kb-out-sides
cp-cen cp-u-pt cp-u-span cp-u-cell cp-near-tim cp-cell-tim cp-cell-rec
cp-st-cens cp-cens-box cp-k98-class cp-k98-buckets cp-k98-jobs cp-wall-drop
cp-k98-handle cp-k98-geom-before cp-k98-gap-before
cp-k98-in-circles cp-k98-gap cp-k98-has cp-k98-pick cp-k98-ok
cp-xy cp-flat cp-clip cp-item-box cp-union-flat cp-zoom-box cp-zoom-pt cp-zoom-back
cp-role-items cp-curve-segs cp-seg-pairs cp-ray-at cp-pocket cp-grp-at
cp-in-grp cp-free-pt cp-u-near cp-out-recs cp-out-here cp-lay cp-bo-seeds cp-bo-set
cp-cmd cp-esc cp-view-get cp-view-put cp-bo-one
bc-tail-first bc-count bc-retag cp-stage cp-bo-try cp-undo-close cp-undo-ready
lt-gui-rows lt-gui-seed lt-gui-stat lt-gui-run c:CPDGX c:H566
lt-gui-actions lt-gui-fill
gui-seed gui-stat gui-stat-demo gui-dong-dx gui-src gui-fill tb-noi-lab
gui-common-keys gui-multi-keys gui-row-put gui-field-layers gui-lay-count
gui-lay-count-fill
gui-dx-text gui-field-pick gui-field-bind gui-lay-add-live gui-clear-field
gui-request gui-page gui-tabs gui-actions station-gui-actions station-gui-fill
gui-lay-show gui-lay-loop gui-clear-all gui-op gui-show
gui-mig-classify gui-mig-apply gui-mig-text gui-conflict-show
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
        selected={},
        tiles={},
        displayed={},
        commands=[],
        vars={},
        dcs=[0.0, 0.0],
        ucs=[0.0, 0.0],
        cmd_fail=False,
        trans_fail=False,
        store_writes=[],
        store_raises=[],
        dialog_id=0,
        dialog_names=[],
        tile_actions={},
        scripts=[],
        done=None,
        created=[],
        edmods=[],
    )
    out.layers = {ent["lay"] for ent in drawing.ents.values()} | {"0"}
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

    def answer_call(kind, args):
        # A queued exception models a native prompt cancelled with Esc.
        value = answer(kind, args)
        if isinstance(value, BaseException):
            raise value
        return value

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

    def action_tile(key, code):
        out.tile_actions[key] = code
        return None

    def set_tile(key, value):
        out.tiles[key] = value
        control = DCL_CONTROLS.get(key, {})
        if control.get("type") == "button":
            # A button paints its declared label, never the tile value.
            out.displayed[key] = control.get("label", "")
        elif control.get("type") == "list_box":
            # A list box shows its items; its value is the selected index and
            # "" clears that selection (ddins2.lsp, shipped Autodesk).
            out.selected[key] = None if value == "" else value
            out.displayed[key] = list(out.lists.get(key, []))
        else:
            out.displayed[key] = value
        return value

    def get_tile(key):
        return out.tiles.get(key, "")

    def load_dialog(path):
        out.dialog_id += 1
        return out.dialog_id

    def unload_dialog(dlg):
        return True

    def new_dialog(name, dlg):
        out.dialog_names.append(name)
        out.tile_actions = {}
        out.done = None
        return 1

    def done_dialog(rc=None):
        out.done = 0 if rc is None else rc
        return out.done

    def start_dialog():
        # Each queued script is one dialog session: a list of tile keys whose
        # real registered callback text is evaluated through the bounded reader.
        script = out.scripts.pop(0) if out.scripts else []
        for key in script:
            code = out.tile_actions.get(key)
            assert code is not None, f"unregistered tile: {key}"
            # The Lisp source escapes callback quotes; the reader takes the bare form.
            ev.evaluate(ev.read_form(code.replace('\\"', '"')), env, helpers)
            if out.done is not None:
                break
        return out.done if out.done is not None else 0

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
            # Tests replace env["command"] to model native input/tail effects.
            return CatchError() if out.cmd_fail else env["command"](*args)
        if fn in helpers:
            # A nil argument list means no arguments, as in AutoLISP. Native
            # vl-catch-all-apply turns an error into a value; a broken check
            # must still surface, so AssertionError is re-raised.
            try:
                return ev.invoke(fn, list(args or []), env, helpers)
            except AssertionError:
                raise
            except (IndexError, RuntimeError, StopIteration, TypeError, ValueError):
                return CatchError()
        if callable(env.get(fn)):
            return guarded(lambda: env[fn](*(args or [])))
        raise AssertionError(f"unstubbed call: {fn}")

    def command(*args):
        out.commands.append(list(args))
        if list(args)[:2] == ["_.ZOOM", "_W"]:
            # A window zoom moves the DCS frame the next capture would read.
            out.dcs[0] += 5.0
            out.dcs[1] -= 5.0
        return None

    def ssget(mode, *args):
        if mode == "X":
            flt = args[0] if args else None
            got = [name for name in drawing.ents if drawing.match(name, flt)]
            return got or None
        assert mode == "C", mode
        p1, p2, flt = args
        lo = (min(p1[0], p2[0]), min(p1[1], p2[1]))
        hi = (max(p1[0], p2[0]), max(p1[1], p2[1]))
        got = []
        for name in drawing.ents:
            if not drawing.match(name, flt):
                continue
            x0, y0, x1, y1 = drawing.ents[name]["box"]
            if x0 <= hi[0] and x1 >= lo[0] and y0 <= hi[1] and y1 >= lo[1]:
                got.append(name)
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
            ordered = sorted(items or [])
            # Native vl-sort drops an element equal to its sorted neighbour.
            return [item for index, item in enumerate(ordered)
                    if index == 0 or item != ordered[index - 1]]
        import functools

        def compare(a, b):
            if ev.truth(apply(cmp, [a, b])):
                return -1
            return 1 if ev.truth(apply(cmp, [b, a])) else 0

        kept = []
        for item in sorted(items or [], key=functools.cmp_to_key(compare)):
            if kept and not ev.truth(apply(cmp, [kept[-1], item])) \
                    and not ev.truth(apply(cmp, [item, kept[-1]])):
                continue
            kept.append(item)
        return kept

    def lcons(item, items):
        # AutoLISP dotted pair when the tail is an atom, list otherwise.
        if items is None:
            return [item]
        if isinstance(items, list):
            return [item, *items]
        return (item, items)

    def tblsearch(table, name):
        assert table == "LAYER", table
        return [(70, 0)] if name in out.layers else None

    def entmake(pairs):
        pairs = [list(pair) for pair in pairs]

        def field(code, index=1):
            return next((pair[index] for pair in pairs
                         if pair and pair[0] == code and len(pair) > index), None)

        typ = field(0)
        if typ == "LAYER":
            out.layers.add(field(2))
            return pairs
        name = f"new{len(out.created)}"
        verts = [[pair[1], pair[2]] for pair in pairs
                 if pair and pair[0] == 10 and len(pair) > 2]
        xs = [point[0] for point in verts] or [0.0]
        ys = [point[1] for point in verts] or [0.0]
        drawing.ents[name] = {
            "typ": typ,
            "lay": field(8) or "",
            "pairs": pairs,
            "box": (min(xs), min(ys), max(xs), max(ys)),
        }
        out.created.append(name)
        return pairs

    def order():
        return list(drawing.ents)

    def entnext(name=None):
        names = order()
        if name is None:
            return Ename(names[0]) if names else None
        if name not in names:
            return None
        index = names.index(name) + 1
        return Ename(names[index]) if index < len(names) else None

    def entmod(pairs):
        # Synthetic entmod edits the entity this run created last; no handle is
        # carried in the bounded data pairs.
        if not out.created:
            return None
        drawing.ents[out.created[-1]]["pairs"] = [list(pair) for pair in pairs]
        return pairs

    base_type = env["type"]
    env.update(
        {
            "cons": lcons,
            "apply": apply,
            "float": float,
            "cos": math.cos,
            "sin": math.sin,
            "pi": math.pi,
            "tblsearch": tblsearch,
            "entmake": entmake,
            "entlast": lambda: Ename(order()[-1]) if order() else None,
            "entnext": entnext,
            "entmod": entmod,
            # Symbols reach a stub lowercased by the bounded reader.
            "vlax-curve-getclosestpointto": lambda _en, _pt: [1e6, 1e6, 0.0],
            "append": lambda *ls: [x for seq in ls for x in (seq or [])],
            "subst": lambda new, old, items: [new if x == old else x for x in (items or [])],
            "cddr": lambda items: (
                None if not items else (items[2] if isinstance(items, tuple) else items[2:])
            ),
            "eq": lambda a, b: a is b,
            # AutoLISP listp is true for a dotted pair too; cons returns a tuple.
            "listp": lambda value: value is None or isinstance(value, (list, tuple)),
            "sqrt": lambda value: value**0.5,
            "vl-remove": lambda item, items: [x for x in (items or []) if x != item],
            "vl-string-search": lambda what, text: text.find(what) if what in text else None,
            "alert": lambda *args: out.notes.extend(args),
            "wcmatch": lambda text, pattern: fnmatch.fnmatchcase(text, pattern),
            "entsel": lambda *args: answer_call("picks", args),
            "start_list": start_list,
            "add_list": add_list,
            "end_list": end_list,
            "set_tile": set_tile,
            "get_tile": get_tile,
            "action_tile": action_tile,
            "load_dialog": load_dialog,
            "new_dialog": new_dialog,
            "start_dialog": start_dialog,
            "done_dialog": done_dialog,
            "unload_dialog": unload_dialog,
            "gui-path": lambda: "SYNTHETIC.dcl",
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
            # A selection set is a plain list here. Native ssadd mutates the set
            # and returns it, so a caller that ignores the return still adds.
            "ssadd": lambda name=None, ss=None: (
                [] if ss is None
                else (ss.append(name) if name is not None else None) or ss
            ),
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
            "tb-pick": lambda *args: answer_call("picks", args),
            "vl-prin1-to-string": lisp_print,
            "cp-gui-lay-of": lambda sel: drawing.ents.get(sel[0], {}).get("lay") if sel else None,
            "getpoint": lambda *args: answer_call("points", args),
            "getcorner": lambda *args: answer_call("corners", args),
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
                "*cpdg-off*",
                "*cp-in-err*",
                "*gui-page*",
                "*gui-lay*",
                "*gui-rows*",
                "*gui-tick*",
                "*gui-pick*",
                "*gui-req*",
                "*gui-from*",
                "*gui-win*",
                "*h566-gui-loaded*",
                "*h566-gui-ver*",
                "*h566-mig*",
            )
        )
    )
    env["*error*"] = None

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

    for name in (
        "gui-lay-put",
        "gui-lay-add",
        "gui-row-put",
        "gui-seed",
        "lt-gui-seed",
        "gui-request",
        "gui-page",
        "gui-field-pick",
        "gui-field-bind",
        "gui-lay-add-live",
        "gui-clear-field",
        "gui-clear-all",
        "gui-op",
        "gui-lay-loop",
        "gui-show",
        "lt-gui-run",
        "gui-mig-classify",
        "gui-mig-apply",
        "gui-snap-save",
        "gui-snap-load",
        "gui-snap-once",
        # These set the shared *CP-K98-WHY* refusal name, so they must run in
        # place rather than in the evaluator's copied helper environment.
        "cp-k98-class",
        "cp-k98-ok",
        "cp-k98-jobs",
        "cp-k98-buckets",
        "kb-out-sides",
    ):
        env[name] = global_defun(name)
    return helpers, env, out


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

    # ---- One canonical station selection feeds both consumers. ----
    helpers, env, out = drawing_host(labels)
    out.picks = [[Ename("chosen"), [100.0, 101.0]], [Ename("d"), [100.0, 0.0]]]
    assert env["gui-field-bind"]("Lý trình") is True
    assert env["gui-field-bind"]("Dóng TK") is True
    assert ev.invoke("gui-lay-get", ["Lý trình"], env, helpers) == "LYTRINH"
    assert ev.invoke("gui-lay-get", ["Dóng TK"], env, helpers) == "DONG"
    assert ev.invoke("gui-dx-text", [], env, helpers) == "0.000"

    # Bán kính is typed. It never scans, picks, transforms or measures.
    scans = []
    traced = {name: env[name] for name in ("ssget", "getpoint", "trans", "distance")}
    for name, helper in traced.items():
        env[name] = lambda *args, _n=name, _f=helper: scans.append(_n) or _f(*args)
    out.reals = [1700]
    assert env["gui-field-bind"]("Bán kính") is True
    for name, helper in traced.items():
        env[name] = helper
    assert scans == [], scans
    assert env["*cpdg-rad*"] == 1700
    assert ev.invoke("lt-gui-stat", ["Bán kính"], env, helpers) == "1700.000"

    # Enter, zero, negative and a cancelled prompt keep the accepted radius.
    for bad in (None, 0, -7.5):
        out.reals = [bad]
        assert not env["gui-field-bind"]("Bán kính")
        assert env["*cpdg-rad*"] == 1700
    out.reals = [RuntimeError("cancel")]
    assert not env["gui-field-bind"]("Bán kính")
    assert env["*cpdg-rad*"] == 1700

    # Quantity and geometry read the same layers, radius and validated X.
    env["*cpdg-rad*"] = 40.0
    env["*lt-kl*"] = ["566_CPDG_TC"]
    calls = []
    saved_export = helpers.pop("cpg-export")
    env["cpg-export"] = lambda *args: calls.append(list(args))
    out.points = [[90.0, 0.0]]
    out.corners = [[110.0, 400.0]]
    env["lt-gui-run"]()
    helpers["cpg-export"] = saved_export
    env.pop("cpg-export", None)
    assert calls == [
        [["LYTRINH"], ["DONG"], ["566_CPDG_TC"], [[90.0, 0.0], [110.0, 400.0]], 40.0, 0.0]
    ], calls
    out.lines.clear()
    out.points = [[90.0, 0.0]]
    out.corners = [[110.0, 400.0]]
    env["lt-gui-run"]()
    assert row(out.lines) == ["Km35+100.00", "35100.000", "240.000"], out.lines
    assert ev.invoke("cpg-off", [], env, helpers) == 0.0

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

    # The common pair selects dong 110, not the nearer wrong dong, for every
    # sign and text alignment. The quantity path receives the same choice.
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
            assert env["gui-field-bind"]("Lý trình") is True
            assert env["gui-field-bind"]("Dóng TK") is True
            assert ev.invoke("cpg-off", [], env, helpers) == off, (typ, h, v, off)
            assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == f"{off:.3f}"
            out.reals = [4.0]
            assert env["gui-field-bind"]("Bán kính") is True
            assert env["*cpdg-rad*"] == 4.0
            env["*lt-kl*"] = ["566_CPDG_TC"]
            out.points = [[80.0, 90.0]]
            out.corners = [[140.0, 110.0]]
            env["lt-gui-run"]()
            assert row(out.lines) == ["Km35+0.00", "35000.000", "4.000"], (off, out.lines)

            # CPDGX keeps its explicit command-line picks and leaves the shared
            # selection untouched.
            before = {
                key: value
                for key, value in env.items()
                if key.startswith(("*gui-", "*cpdg-", "*lt-"))
            }
            calls = []
            saved_export = helpers.pop("cpg-export")
            env["cpg-export"] = lambda *args: calls.append(list(args))
            out.picks = [[Ename("text"), [box_x, 101.0]], [Ename("right"), [110.0, 0.0]]]
            run_body("c:cpdgx", env, helpers)
            helpers["cpg-export"] = saved_export
            env.pop("cpg-export", None)
            assert calls == [
                [["LYTRINH"], ["DONG"], ["566_CPDG_LDXKC", "566_CPDG_TC"], None, None, off]
            ], calls
            after = {
                key: value
                for key, value in env.items()
                if key.startswith(("*gui-", "*cpdg-", "*lt-"))
            }
            assert before == after

    # The distance row is status only: it asks nothing and writes nothing.
    before = {key: value for key, value in env.items() if key.startswith("*lt-")}
    out.prompts.clear()
    out.files.clear()
    out.lines.clear()
    assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == f"{off:.3f}"
    assert not out.prompts and not out.files and not out.lines
    assert before == {key: value for key, value in env.items() if key.startswith("*lt-")}

    # Also exercise CPDGX against the actual exporter, not only its arguments.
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
        before = {
            key: value
            for key, value in env.items()
            if key.startswith(("*gui-", "*cpdg-", "*lt-"))
        }
        out.picks = [None if name is None else [Ename(name), [0.0, 0.0]]]
        assert not env[ "gui-field-bind"](pick)
        after = {
            key: value
            for key, value in env.items()
            if key.startswith(("*gui-", "*cpdg-", "*lt-"))
        }
        assert before == after

    # Missing/deleted calibration stops Tính before any zone or file prompt.
    for sample in ("text", "right"):
        saved = pld.ents.pop(sample)
        assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == ""
        out.prompts.clear()
        out.files.clear()
        out.lines.clear()
        env["lt-gui-run"]()
        assert not out.prompts and not out.files and not out.lines
        # Bán kính needs no calibration: it asks one number and never picks.
        out.prompts.clear()
        out.reals = [31.25]
        assert env["gui-field-bind"]("Bán kính") is True
        assert [kind for kind, _args in out.prompts] == ["reals"], out.prompts
        assert env["*cpdg-rad*"] == 31.25
        pld.ents[sample] = saved
    env["*gui-rows*"] = None
    env["*cpdg-off*"] = None
    assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == ""
    out.prompts.clear()
    out.files.clear()
    out.lines.clear()
    env["lt-gui-run"]()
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

    # A fresh session can still enter the common radius; Tính refuses with no
    # getpoint and no file until the common layers and calibration exist.
    helpers, env, out = drawing_host(Drawing())
    out.reals = [1700]
    assert env["gui-field-bind"]("Bán kính") is True
    assert env["*cpdg-rad*"] == 1700
    assert ev.invoke("lt-gui-stat", ["Bán kính"], env, helpers) == "1700.000"
    assert not out.points and not out.picks and not out.corners
    out.prompts.clear()
    env["lt-gui-run"]()
    assert not out.prompts and not out.files and not out.lines

    # ---- Three pages, count-only multi-layer values and a layer subdialog. ----
    # gui-seed folds old names onto canonical keys and creates no display row.
    helpers, env, out = drawing_host(Drawing())
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    env["gui-seed"]()
    assert env["*gui-rows*"] is None and env["*gui-tick*"] is None
    env["*gui-lay*"] = [("K98 LDXKC", "L"), ("K98 TC", "T,L"), ("Vết bùn", "B")]
    env["gui-seed"]()
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == "L,T"
    assert ev.invoke("gui-lay-get", ["Nối nét thấp"], env, helpers) == "B"
    for old in ("K98 TC", "K98 LDXKC", "Vết bùn"):
        assert ev.invoke("gui-lay-get", [old], env, helpers) == "", old

    # A count is the only main value; the stored layer string never changes.
    env["*gui-lay*"] = [
        ("Đường tự nhiên", "HT"),
        ("Nối nét thấp", "NOI"),
        ("K98", "A,B"),
        ("Dóng TK", "DONG"),
        ("Lý trình", "LYTRINH"),
    ]
    env["*lt-kl*"] = ["KL1"]
    env["*cpdg-off*"] = 0.6
    # h566-layer-count-zero: each multi-layer value is a single-item list_box
    # under the original f_* key, so the digits themselves are clickable. A
    # button would paint only its DCL label and could never show the count.
    counts = {"f_noinet": "1", "f_k98": "2"}
    out.tiles.clear()
    out.displayed.clear()
    out.lists.clear()
    out.selected.clear()
    run_body("gui-fill", env, helpers)
    assert out.tiles == {"v_tunhien": "HT", **dict.fromkeys(counts, "")}, out.tiles
    assert out.lists == {key: [want] for key, want in counts.items()}, out.lists
    for key, want in counts.items():
        assert out.lists[key] == [want] and out.lists[key][0].isdigit(), (key, out.lists)
        # The rendered value is the count; tile value "" leaves it unselected
        # so a single click on it still fires the registered f_* action.
        assert out.displayed[key] == [want], out.displayed[key]
        assert out.selected[key] is None, out.selected[key]
        assert DCL_CONTROLS[key]["type"] == "list_box", key
    out.tiles.clear()
    out.displayed.clear()
    out.lists.clear()
    out.selected.clear()
    run_body("lt-gui-fill", env, helpers)
    assert out.tiles == {"f_kl": ""}, out.tiles
    assert out.lists == {"f_kl": ["1"]}, out.lists
    assert out.displayed == {"f_kl": ["1"]}, out.displayed
    assert out.selected == {"f_kl": None}, out.selected
    out.tiles.clear()
    run_body("station-gui-fill", env, helpers)
    assert out.tiles == {
        "v_lytrinh": "LYTRINH",
        "v_dong": "DONG",
        "v_rad": "",
        "v_dx": "0.600",
    }, out.tiles
    assert ev.invoke("gui-lay-count", ["K98"], env, helpers) == "2"
    assert ev.invoke("gui-lay-count", ["Nối nét thấp"], env, helpers) == "1"
    assert ev.invoke("gui-lay-count", ["KL"], env, helpers) == "1"
    env["*lt-kl*"] = None
    assert ev.invoke("gui-lay-count", ["KL"], env, helpers) == "0"
    assert ev.invoke("gui-lay-get", ["Dóng TK"], env, helpers) == "DONG"
    # The retired role surfaces are not active keys and carry no count.
    for old in ("Lề GC", "Mặt đường"):
        assert old not in ev.invoke("gui-common-keys", [], env, helpers), old
        assert ev.invoke("gui-lay-count", [old], env, helpers) == "0", old

    # Each page projects only its own inputs; a page switch keeps every value.
    out.dialog_names.clear()
    for page, dlg in (("station", "station_gui"), ("pld", "kcs_gui"), ("kl", "lt_gui")):
        env["*gui-page*"] = page
        out.scripts = [[]]
        assert env["gui-show"]() == 0
    assert out.dialog_names == ["station_gui", "kcs_gui", "lt_gui"], out.dialog_names
    env["*gui-page*"] = "station"
    out.scripts = [["tab_pld"]]
    assert env["gui-show"]() == 4 and env["*gui-page*"] == "pld"
    out.scripts = [["tab_kl"]]
    assert env["gui-show"]() == 4 and env["*gui-page*"] == "kl"
    out.scripts = [["tab_station"]]
    assert env["gui-show"]() == 4 and env["*gui-page*"] == "station"
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == "A,B"
    assert ev.invoke("gui-lay-get", ["Lý trình"], env, helpers) == "LYTRINH"

    # Clicking the numeric value itself opens the same field list, and every
    # fill rebuilds the list unselected, so a later single click works again.
    env["*gui-page*"] = "pld"
    for step in (["f_noinet"], ["close"], ["f_noinet"]):
        out.scripts = [step]
        rc = env["gui-show"]()
        if step == ["f_noinet"]:
            assert rc == 5, rc
            assert env["*gui-req*"] == ["pld", "Nối nét thấp", "layers"]
            assert out.lists["f_noinet"] == ["1"], out.lists
            assert out.selected["f_noinet"] is None, out.selected
        else:
            assert rc == 0, rc

    # Empty input still shows 0 in the clickable value.
    env["*gui-lay*"] = [pair for pair in env["*gui-lay*"] if pair[0] != "Nối nét thấp"]
    out.scripts = [["f_noinet"]]
    assert env["gui-show"]() == 5
    assert out.lists["f_noinet"] == ["0"], out.lists
    assert out.selected["f_noinet"] is None, out.selected
    assert env["*gui-req*"] == ["pld", "Nối nét thấp", "layers"]

    # The real count callback opens layers_gui; Add commits on Enter, de-duplicates
    # case-insensitively and keeps the selection order.
    live = Drawing()
    live.add("ka", "LINE", "A", (0.0, 0.0, 1.0, 0.0))
    live.add("kb", "LINE", "B", (2.0, 0.0, 3.0, 0.0))
    store = {}
    helpers, env, out = drawing_host(live, store)
    env.update({"*gui-lay*": None, "*gui-rows*": None, "*gui-page*": "pld"})
    env["*gui-lay*"] = [("Lý trình", "LYTRINH")]
    out.scripts = [["f_k98"], ["add"], ["close"], []]
    out.picks = [[Ename("ka")], [Ename("kb")], [Ename("ka")], None]
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == "A,B"
    assert ev.invoke("gui-lay-get", ["Lý trình"], env, helpers) == "LYTRINH"
    assert out.dialog_names == ["kcs_gui", "layers_gui", "layers_gui", "kcs_gui"], (
        out.dialog_names
    )
    assert '"K98"' in store["H566_GUI_SETTINGS_V1"]

    # Esc after one tentative pick rolls the whole Add back and returns to the
    # recorded origin; the previous accepted list and the store are unchanged.
    writes = len(out.store_writes)
    out.scripts = [["f_k98"], ["add"], ["close"], []]
    out.picks = [[Ename("ka")], RuntimeError("esc")]
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == "A,B"
    assert ev.invoke("gui-lay-get", ["Lý trình"], env, helpers) == "LYTRINH"
    assert len(out.store_writes) == writes + 1, out.store_writes
    assert env["*gui-page*"] == "pld"

    # Field Clear all empties only that field and persists the explicit nil.
    out.scripts = [["f_k98"], ["clear"], ["close"], []]
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == ""
    assert ev.invoke("gui-lay-get", ["Lý trình"], env, helpers) == "LYTRINH"
    saved = store["H566_GUI_SETTINGS_V1"]
    assert '("K98" nil)' in saved, saved
    assert ev.invoke("gui-lay-count", ["K98"], env, helpers) == "0"

    # A failed store write restores only that field and says so.
    env["*gui-lay*"] = [("K98", "A,B"), ("Lý trình", "LYTRINH")]
    out.scripts = [["f_k98"], ["clear"], ["close"], []]
    out.store_raises.append(RuntimeError("native store down"))
    out.notes.clear()
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == "A,B"
    assert ev.invoke("gui-lay-get", ["Lý trình"], env, helpers) == "LYTRINH"
    assert any("Xóa trường" in str(note) for note in out.notes), out.notes

    # The KL field uses the same subdialog but keeps its own list.
    env["*gui-page*"] = "kl"
    env["*lt-kl*"] = ["KL1"]
    out.scripts = [["f_kl"], ["add"], ["close"], []]
    out.picks = [[Ename("ka")], None]
    run_body("c:h566", env, helpers)
    assert env["*lt-kl*"] == ["KL1", "A"], env["*lt-kl*"]

    # Main Clear all empties every page, keeps the page and persists it.
    env["*gui-lay*"] = [("K98", "A,B"), ("Lý trình", "LYTRINH")]
    env["*gui-rows*"] = [("Lý trình", Ename("ka"))]
    env["*cpdg-rad*"] = 12.5
    env["*cpdg-off*"] = 0.6
    env["*lt-kl*"] = ["KL1"]
    env["*gui-tick*"] = [("cpdg", "1")]
    env["*gui-page*"] = "pld"
    out.scripts = [["clear_all"], []]
    run_body("c:h566", env, helpers)
    assert env["*gui-lay*"] is None and env["*gui-rows*"] is None
    assert env["*cpdg-rad*"] is None and env["*cpdg-off*"] is None
    assert env["*lt-kl*"] is None and env["*gui-tick*"] is None
    assert env["*gui-page*"] == "pld"
    cleared = store["H566_GUI_SETTINGS_V1"]
    assert '("K98" nil)' in cleared and '("lt-kl" nil)' in cleared, cleared
    assert set(store) == {"H566_GUI_SETTINGS_V1"}, store

    # A fresh session sharing only the store resurrects no cleared value, and
    # Tính fails closed before a window or file prompt.
    ch, ce, _ = drawing_host(Drawing(), store)
    ce["gui-snap-once"]()
    ce["gui-seed"]()
    assert ev.invoke("gui-lay-get", ["K98"], ce, ch) == ""
    assert len(ce["*gui-lay*"]) == 5
    assert ce["*cpdg-rad*"] is None and ce["*cpdg-off*"] is None
    assert ce["*lt-kl*"] is None and ce["*gui-tick*"] is None
    out.prompts.clear()
    out.files.clear()
    out.lines.clear()
    ce["lt-gui-run"]()
    assert not out.prompts and not out.files and not out.lines

    # A failed store write restores every value and reports the failure.
    env["*gui-lay*"] = [("K98", "A,B")]
    env["*cpdg-rad*"] = 12.5
    out.store_raises.append(RuntimeError("native store down"))
    out.notes.clear()
    out.scripts = [["clear_all"], []]
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["K98"], env, helpers) == "A,B"
    assert env["*cpdg-rad*"] == 12.5
    assert any("Xóa tất cả" in str(note) for note in out.notes), out.notes

    # ---- One button runs exactly one existing operation. ----
    for key in ("giuak98", "bienk98", "danhcap", "cpdg"):
        calls = []
        env["c:" + key] = lambda *args, _calls=calls: _calls.append(list(args))
        env["*gui-tick*"] = [("cpdg", "1"), ("danhcap", "1")]
        out.points = [[0.0, 0.0]]
        out.corners = [[10.0, 10.0]]
        env["gui-op"](key)
        assert calls == [[]], (key, calls)
        assert env["*gui-from*"] is None and env["*gui-win*"] is None

    # An unknown key and a cancelled window fail closed: no command, no flags.
    for key, points, corners in (
        ("tick", [], []),
        ("giuak98", [RuntimeError("esc")], []),
        ("cpdg", [[0.0, 0.0]], [RuntimeError("esc")]),
        ("cpdg", [None], []),
        ("cpdg", [[0.0, 0.0]], [None]),
    ):
        calls = []
        env["c:" + ("cpdg" if key == "tick" else key)] = lambda *args, _calls=calls: (
            _calls.append(list(args))
        )
        out.points = list(points)
        out.corners = list(corners)
        out.notes.clear()
        env["gui-op"](key)
        assert calls == [], (key, calls)
        assert env["*gui-from*"] is None and env["*gui-win*"] is None

    # Only the two window prompts are guarded. The native command is dispatched
    # directly, so its own *error* handler owns cleanup and a native failure is
    # propagated rather than reported as GUI success.
    op_body = load_source()("gui-op")
    dispatch = op_body.index("(c:GIUAK98)")
    assert "vl-catch-all-apply" not in op_body[dispatch:], "no catch around the command"
    assert op_body.count("vl-catch-all-apply") == 2, "only the window prompts are guarded"
    for call in ("(c:GIUAK98)", "(c:BIENK98)", "(c:DANHCAP)", "(c:CPDG)"):
        assert call in op_body, call

    def native_boom(*_args):
        raise RuntimeError("native")

    env["c:giuak98"] = native_boom
    out.points = [[0.0, 0.0]]
    out.corners = [[1.0, 1.0]]
    try:
        env["gui-op"]("giuak98")
    except RuntimeError as exc:
        assert str(exc) == "native"
    else:
        raise AssertionError("a native failure must not be swallowed")
    # The native handler restores these on a real failure; reset the stub state.
    env["*gui-from*"] = None
    env["*gui-win*"] = None

    # Every main dialog exposes the same three literal page keys.
    dcl = (ROOT / "autolisp" / "hoang_566.dcl").read_bytes()
    assert dcl.startswith(b"\xef\xbb\xbf") and dcl.count(b"\xef\xbb\xbf") == 1, "one DCL BOM"
    assert dcl.count(b"\n") == dcl.count(b"\r\n"), "DCL CRLF only"
    dtext = dcl[3:].decode("utf-8")
    for dialog in ("station_gui : dialog", "kcs_gui : dialog", "lt_gui : dialog",
                   "layers_gui : dialog", "common_conflict : dialog"):
        assert dtext.count(dialog) == 1, dialog
    for key in ("tab_station", "tab_pld", "tab_kl"):
        assert dtext.count('key = "%s"' % key) == 3, key
    assert dtext.count("is_enabled = false") == 3
    for label in ("Lý trình", "Vẽ hình", "Tính KL"):
        assert dtext.count('label = "%s"' % label) >= 3, label
    assert 'label = "Xóa hết"' in dtext
    assert "Xóa trường" not in dtext, "the list button clears the whole field"
    for key in ("f_tunhien", "f_noinet", "f_k98",
                "f_lytrinh", "f_dong", "f_rad", "f_kl", "clear_all",
                "op_giuak98", "op_bienk98", "op_danhcap", "op_cpdg"):
        assert 'key = "%s"' % key in dtext, key
    # The retired role surfaces have no row, callback or value slot left.
    for key in ("f_legec", "f_matduong", "v_legec", "v_matduong"):
        assert 'key = "%s"' % key not in dtext, key
    assert 'label = "Lề GC"' not in dtext and 'label = "Mặt đường"' not in dtext
    # The count is the clickable value itself: a compact single-item list_box
    # under the original f_* key, never a static-zero button or a text tile.
    assert dtext.count('label = "0"') == 0, "no static count label remains"
    for key in ("f_noinet", "f_k98", "f_kl"):
        control = DCL_CONTROLS[key]
        assert control["type"] == "list_box", (key, control)
        assert control.get("multiple_select") == "false", (key, control)
        assert control.get("height") == "2", (key, control)
        assert control.get("fixed_width") == "true", (key, control)
        assert control.get("fixed_height") == "true", (key, control)
    for key in ("v_noinet", "v_k98", "v_kl"):
        assert 'key = "%s"' % key not in dtext, key
    assert "tick" not in dtext.lower(), "no tick controls remain"
    assert "scan" not in dtext, "the old main Add scan control is gone"

    # ---- Role is the horizontal gap to the calibrated station TK X. ----
    def u_case(*records):
        """One open straight U per record (name x0 x1 y0 y1) and its bc-record."""
        drawing = Drawing()
        recs = []
        for name, x0, x1, y0, y1 in records:
            drawing.add(name, "LWPOLYLINE", "K98", (x0, y0, x1, y1), closed=False)
            drawing.ents[name]["pairs"].extend(
                [(10, [x0, y0]), (10, [x0, y1]), (10, [x1, y1]), (10, [x1, y0])]
            )
            recs.append([name, x0, y0, x1, y1])
        return drawing, recs

    def class_of(records, tx=0.0, drawing=None):
        drawing = Drawing() if drawing is None else drawing
        h, e, _ = drawing_host(drawing)
        return ev.invoke("cp-k98-class", [records, tx], e, h), e, h

    def role_names(pairs):
        assert pairs is not None, "expected a classification"
        return [(pair[0], pair[1]) for pair in pairs]

    def refuses(records, why, tx=0.0, drawing=None):
        pairs, case_env, _ = class_of(records, tx, drawing)
        assert pairs is None, pairs
        assert case_env["*cp-k98-why*"] == why, (why, case_env["*cp-k98-why*"])

    # Four objects: outer gaps 6 and 8, two central halves touching TK.
    # The tracer's own roles are the two farthest; both central halves stay TC.
    tracer, tracer_recs = u_case(
        ("L_OUT", -10.0, -6.0, 0.0, 4.0),
        ("L_IN", -3.0, 0.0, 0.0, 4.0),
        ("R_IN", 0.0, 3.0, 0.0, 4.0),
        ("R_OUT", 8.0, 16.0, 0.0, 4.0),
    )
    pairs, case_env, case_helpers = class_of(tracer_recs, 0.0, tracer)
    assert role_names(pairs) == [
        ("566_CPDG_LDXKC", "L_OUT"),
        ("566_CPDG_TC", "L_IN"),
        ("566_CPDG_TC", "R_IN"),
        ("566_CPDG_LDXKC", "R_OUT"),
    ], pairs
    # Rank uses the nearest horizontal extent, never the object midpoint or width.
    wide, wide_recs = u_case(
        ("WIDE", -12.0, 8.0, 0.0, 4.0),
        ("LEFT", -6.0, -2.0, 0.0, 4.0),
        ("RIGHT", 2.0, 6.0, 0.0, 4.0),
    )
    # A width that spans TK has zero gap and is TC despite its extent; the two
    # objects whose nearest ends are equally distant both stay LDXKC.
    assert role_names(class_of(wide_recs, 0.0, wide)[0]) == [
        ("566_CPDG_TC", "WIDE"),
        ("566_CPDG_LDXKC", "LEFT"),
        ("566_CPDG_LDXKC", "RIGHT"),
    ]
    # A wide asymmetric object is ranked by its nearest extent, not its midpoint.
    asym, asym_recs = u_case(
        ("A", -16.0, -8.0, 0.0, 4.0),
        ("B", 2.0, 20.0, 0.0, 4.0),
        ("C", -6.0, -4.0, 0.0, 4.0),
    )
    assert role_names(class_of(asym_recs, 0.0, asym)[0]) == [
        ("566_CPDG_LDXKC", "A"),
        ("566_CPDG_LDXKC", "C"),
        ("566_CPDG_TC", "B"),
    ]

    # Exactly two objects: two positive gaps are both LDXKC, two zero gaps both
    # TC, and a mixed pair is a refusal.
    two_pos, two_pos_recs = u_case(("A", -10.0, -6.0, 0.0, 4.0), ("B", 6.0, 10.0, 0.0, 4.0))
    assert role_names(class_of(two_pos_recs, 0.0, two_pos)[0]) == [
        ("566_CPDG_LDXKC", "A"),
        ("566_CPDG_LDXKC", "B"),
    ]
    two_zero, two_zero_recs = u_case(("A", -3.0, 0.0, 0.0, 4.0), ("B", 0.0, 3.0, 0.0, 4.0))
    assert role_names(class_of(two_zero_recs, 0.0, two_zero)[0]) == [
        ("566_CPDG_TC", "A"),
        ("566_CPDG_TC", "B"),
    ]
    mixed, mixed_recs = u_case(("A", -3.0, 0.0, 0.0, 4.0), ("B", 6.0, 10.0, 0.0, 4.0))
    refuses(mixed_recs, "hai-object-lech-nua", 0.0, mixed)

    # The existing 1e-6 tolerance decides zero, at and just above it.
    for delta, expected in ((5e-7, "566_CPDG_TC"), (1e-6, "566_CPDG_TC"),
                            (2e-6, "566_CPDG_LDXKC")):
        near, near_recs = u_case(
            ("A", -3.0, -delta, 0.0, 4.0), ("B", delta, 3.0, 0.0, 4.0)
        )
        assert [role for role, _ in role_names(class_of(near_recs, 0.0, near)[0])] == [
            expected,
            expected,
        ], delta

    # A tie inside the selected pair keeps both; a tie at the 2nd/3rd cutoff
    # refuses rather than guessing which object is TC.
    pair_tie, pair_tie_recs = u_case(
        ("A", -12.0, -8.0, 0.0, 4.0),
        ("B", 8.0, 12.0, 0.0, 4.0),
        ("C", -4.0, -2.0, 0.0, 4.0),
        ("D", 2.0, 4.0, 0.0, 4.0),
    )
    assert [role for role, _ in role_names(class_of(pair_tie_recs, 0.0, pair_tie)[0])] == [
        "566_CPDG_LDXKC", "566_CPDG_TC", "566_CPDG_TC", "566_CPDG_LDXKC",
    ], "selected-pair tie"
    cutoff_tie, cutoff_tie_recs = u_case(
        ("A", -12.0, -8.0, 0.0, 4.0),
        ("B", -8.0, -4.0, 0.0, 4.0),
        ("C", 4.0, 8.0, 0.0, 4.0),
    )
    refuses(cutoff_tie_recs, "dong-hang-khong-xac-dinh", 0.0, cutoff_tie)

    # Repeated source identities are deduplicated; distinct equal-gap objects
    # both survive. Enumeration order cannot change a role.
    dup, dup_recs = u_case(("A", -10.0, -6.0, 0.0, 4.0), ("B", 6.0, 10.0, 0.0, 4.0))
    dup_pairs = ev.invoke("cp-k98-class", [dup_recs + [dup_recs[0]], 0.0],
                          class_of(dup_recs, 0.0, dup)[1], class_of(dup_recs, 0.0, dup)[2])
    assert role_names(dup_pairs) == [
        ("566_CPDG_LDXKC", "A"),
        ("566_CPDG_LDXKC", "B"),
    ], dup_pairs
    rev_pairs = ev.invoke("cp-k98-class", [list(reversed(tracer_recs)), 0.0],
                          class_of(tracer_recs, 0.0, tracer)[1],
                          class_of(tracer_recs, 0.0, tracer)[2])
    assert sorted(role_names(rev_pairs)) == sorted(role_names(pairs)), rev_pairs

    # Native vl-sort drops an element whose comparator calls it equal, so a
    # bare gap sort loses one of two identical-gap objects. A complete order
    # must keep every row: two 6-gap objects outrank one 0-gap object.
    equal_gap, equal_gap_recs = u_case(
        ("A", -10.0, -6.0, 0.0, 4.0),
        ("BX", 6.0, 10.0, 0.0, 4.0),
        ("CX", -3.0, 3.0, 0.0, 4.0),
    )
    equal_pairs = ev.invoke("cp-k98-class", [equal_gap_recs, 0.0],
                            class_of(equal_gap_recs, 0.0, equal_gap)[1],
                            class_of(equal_gap_recs, 0.0, equal_gap)[2])
    assert role_names(equal_pairs) == [
        ("566_CPDG_LDXKC", "A"),
        ("566_CPDG_TC", "CX"),
        ("566_CPDG_LDXKC", "BX"),
    ], equal_pairs
    # The same two exact zero gaps must both survive the order and stay TC;
    # a dedup would leave one row and refuse as "it-hon-hai-object".
    zero_pairs = ev.invoke("cp-k98-class", [two_zero_recs, 0.0],
                           class_of(two_zero_recs, 0.0, two_zero)[1],
                           class_of(two_zero_recs, 0.0, two_zero)[2])
    assert role_names(zero_pairs) == [
        ("566_CPDG_TC", "A"),
        ("566_CPDG_TC", "B"),
    ], zero_pairs
    # Two objects with the same X extents are still two objects. The box order
    # must compare the full box, not only minX/maxX.
    equal_x, equal_x_recs = u_case(
        ("LOW", -10.0, -6.0, 0.0, 4.0),
        ("HIGH", -10.0, -6.0, 20.0, 24.0),
    )
    assert role_names(class_of(equal_x_recs, 0.0, equal_x)[0]) == [
        ("566_CPDG_LDXKC", "LOW"),
        ("566_CPDG_LDXKC", "HIGH"),
    ]
    # Even an identical box stays two rows: the source handle breaks the tie.
    same_box, same_box_recs = u_case(
        ("ONE", -10.0, -6.0, 0.0, 4.0),
        ("TWO", -10.0, -6.0, 0.0, 4.0),
    )
    assert role_names(class_of(same_box_recs, 0.0, same_box)[0]) == [
        ("566_CPDG_LDXKC", "ONE"),
        ("566_CPDG_LDXKC", "TWO"),
    ]
    # Input enumeration cannot change which object is picked or its role.
    for order in (equal_gap_recs, list(reversed(equal_gap_recs)),
                  [equal_gap_recs[1], equal_gap_recs[2], equal_gap_recs[0]]):
        assert role_names(ev.invoke("cp-k98-class", [order, 0.0],
                                    class_of(equal_gap_recs, 0.0, equal_gap)[1],
                                    class_of(equal_gap_recs, 0.0, equal_gap)[2])
                            ) == role_names(equal_pairs), order

    # The gap helper itself: zero inside the extent, nearest end otherwise.
    assert ev.invoke("cp-k98-gap", [-10.0, -6.0, 0.0], env, helpers) == 6.0
    assert ev.invoke("cp-k98-gap", [-10.0, -6.0, -8.0], env, helpers) == 0.0
    assert ev.invoke("cp-k98-gap", [-10.0, -6.0, -20.0], env, helpers) == 10.0
    assert ev.invoke("cp-k98-gap", [-10.0, -6.0, -6.0], env, helpers) == 0.0

    # Every invalid required member refuses the whole bucket by name; it is
    # never dropped so the reduced population cannot be reclassified.
    refuses([], "khong-co-object")
    refuses([tracer_recs[0]], "it-hon-hai-object", 0.0, tracer)
    refuses(tracer_recs, "thieu-dong-tk", None, tracer)
    refuses([[None, -10.0, 0.0, -6.0, 4.0]], "object-khong-hop-le")
    refuses([["A", 0.0, 0.0, -10.0, 4.0]], "bien-object-dao")
    bad_geom = Drawing()
    bad_geom.add("circle", "CIRCLE", "K98", (0.0, 0.0, 4.0, 4.0))
    refuses([["circle", 0.0, 0.0, 4.0, 4.0]], "hinh-hoc-khong-ho-tro", 0.0, bad_geom)
    closed = Drawing()
    closed.add("closed", "LWPOLYLINE", "K98", (-4.0, 0.0, 0.0, 4.0), closed=True)
    closed.ents["closed"]["pairs"].extend(
        [(10, [-4.0, 0.0]), (10, [-4.0, 4.0]), (10, [0.0, 4.0]), (10, [0.0, 0.0])]
    )
    refuses([["closed", -4.0, 0.0, 0.0, 4.0]], "duong-kin-khong-ho-tro", 0.0, closed)
    flat = Drawing()
    flat.add("dot", "LINE", "K98", (0.0, 0.0, 0.0, 0.0))
    refuses([["dot", 0.0, 0.0, 0.0, 0.0]], "hinh-hoc-suy-bien", 0.0, flat)

    # kb-src-segs keeps one source entity's own layer and never joins another.
    seg_dr = Drawing()
    seg_dr.add("la", "LINE", "LA", (0.0, 5.0, 10.0, 5.0))
    seg_dr.add("lb", "LINE", "LB", (0.0, 5.0, 10.0, 5.0))
    h, e, _ = drawing_host(seg_dr)
    assert ev.invoke("kb-src-segs", [["la", 0.0, 5.0, 10.0, 5.0]], e, h) == [
        [[0.0, 5.0, 0.0], [10.0, 5.0, 0.0], "LA"]
    ]
    assert ev.invoke("kb-src-segs", [["lb", 0.0, 5.0, 10.0, 5.0]], e, h) == [
        [[0.0, 5.0, 0.0], [10.0, 5.0, 0.0], "LB"]
    ]

    # cp-k98-jobs keeps the (out-layer seed original-item) shape for every
    # classed object, including the two TC halves.
    tracer_station = [[0.0, 2.0]]
    jobs = ev.invoke("cp-k98-jobs", [tracer_recs, tracer_station, 20.0],
                     class_of(tracer_recs, 0.0, tracer)[1],
                     class_of(tracer_recs, 0.0, tracer)[2])
    assert [(job[0], job[2][0]) for job in jobs] == [
        ("566_CPDG_LDXKC", "L_OUT"),
        ("566_CPDG_TC", "L_IN"),
        ("566_CPDG_TC", "R_IN"),
        ("566_CPDG_LDXKC", "R_OUT"),
    ], jobs
    # A flat LINE still has a positive width, so it classifies, but it has no
    # U seed: the request refuses by name before any output is created.
    flat_pair = Drawing()
    flat_pair.add("fa", "LINE", "K98", (-10.0, 5.0, -6.0, 5.0))
    flat_pair.add("fb", "LINE", "K98", (6.0, 5.0, 10.0, 5.0))
    flat_recs = [["fa", -10.0, 5.0, -6.0, 5.0], ["fb", 6.0, 5.0, 10.0, 5.0]]
    flat_env = class_of(flat_recs, 0.0, flat_pair)[1]
    flat_helpers = class_of(flat_recs, 0.0, flat_pair)[2]
    refused = ev.invoke("cp-k98-jobs", [flat_recs, [[0.0, 5.0]], 20.0], flat_env, flat_helpers)
    assert refused is None and flat_env["*cp-k98-why*"] == "thieu-diem-u", (
        refused, flat_env["*cp-k98-why*"])

    # One station's refusal is sticky: a later valid station must not clear the
    # reason and leave partial jobs, in either enumeration order.
    sticky_site, sticky_recs = u_case(
        ("PA", -10.0, -6.0, 0.0, 4.0),
        ("PB", 6.0, 10.0, 0.0, 4.0),
        ("SOLO", 90.0, 94.0, 40.0, 44.0),
    )
    sticky_cens = [[0.0, 2.0], [100.0, 42.0]]
    # SOLO is the only candidate of the second station; PA/PB are a valid pair.
    for records, expected in (
        ([sticky_recs[2], sticky_recs[0], sticky_recs[1]], "it-hon-hai-object"),
        ([sticky_recs[0], sticky_recs[1], sticky_recs[2]], "it-hon-hai-object"),
    ):
        sh, se, so = drawing_host(sticky_site)
        se["cp-cmd"] = lambda *_args: (_ for _ in ()).throw(
            AssertionError("classification must not run a command"))
        jobs_sticky = ev.invoke("cp-k98-jobs", [records, sticky_cens, 20.0], se, sh)
        assert jobs_sticky is None, (records, jobs_sticky)
        assert se["*cp-k98-why*"] == expected, (records, se["*cp-k98-why*"])
        assert not so.created and not so.edmods and not so.commands, so
        sides_sticky = ev.invoke("kb-out-sides", [records, sticky_cens, 20.0], se, sh)
        assert sides_sticky is None, (records, sides_sticky)
        assert se["*cp-k98-why*"] == expected, (records, se["*cp-k98-why*"])
        assert not so.created and not so.edmods and not so.commands, so
    # An ambiguous station owner refuses before any classification and the
    # reason survives the rest of the request.
    tie_site, tie_recs = u_case(
        ("MID", 8.0, 12.0, 0.0, 4.0), ("SIDE", 20.0, 24.0, 0.0, 4.0))
    tie_cens = [[0.0, 0.0], [20.0, 0.0]]
    tie_h, tie_e, tie_o = drawing_host(tie_site)
    tie_e["cp-cmd"] = lambda *_args: (_ for _ in ()).throw(
        AssertionError("classification must not run a command"))
    tie_jobs = ev.invoke("cp-k98-jobs", [tie_recs, tie_cens, 20.0], tie_e, tie_h)
    assert tie_jobs is None, tie_jobs
    assert tie_e["*cp-k98-why*"] == "so-huu-tram-khong-xac-dinh", tie_e["*cp-k98-why*"]
    assert not tie_o.created and not tie_o.edmods and not tie_o.commands, tie_o

    # Missing, deleted and unsupported samples leave the read-only X blank.
    helpers, env, out = drawing_host(Drawing())
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    env["gui-seed"]()
    assert ev.invoke("gui-dx-text", [], env, helpers) == ""

    blank = Drawing()
    blank.add("dtxt", "TEXT", "LYTRINH", (99.4, 100.0, 100.6, 102.0), text="Km35+0.00")
    blank.add("ddong", "LINE", "DONG", (100.0, 0.0, 100.0, 200.0))
    helpers, env, out = drawing_host(blank)
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    env["gui-seed"]()
    out.picks = [[Ename("dtxt"), [100.0, 101.0]], [Ename("ddong"), [100.0, 0.0]]]
    for lab in ("Lý trình", "Dóng TK"):
        assert env["gui-field-bind"](lab) is True
    assert ev.invoke("gui-dx-text", [], env, helpers) == "0.000"
    saved = blank.ents.pop("dtxt")
    assert ev.invoke("gui-dx-text", [], env, helpers) == ""
    blank.ents["dtxt"] = saved
    assert ev.invoke("gui-dx-text", [], env, helpers) == "0.000"

    # A circle dóng and a non-text station sample are not measurable.
    bad = Drawing()
    bad.add("circle", "CIRCLE", "DONG", (100.0, 0.0, 100.0, 0.0))
    bad.add("line", "LINE", "LYTRINH", (99.0, 100.0, 101.0, 100.0))
    helpers, env, out = drawing_host(bad)
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    env["gui-seed"]()
    out.picks = [[Ename("line"), [100.0, 100.0]], [Ename("circle"), [100.0, 0.0]]]
    for lab in ("Lý trình", "Dóng TK"):
        assert not env["gui-field-bind"](lab)
    assert ev.invoke("gui-dx-text", [], env, helpers) == ""

    # ---- Station circles own candidates; outward ends follow LDXKC class. ----
    def out_case(drawing, cens, rad):
        env_case = class_of(tracer_recs, 0.0, drawing)[1]
        helpers_case = class_of(tracer_recs, 0.0, drawing)[2]
        return ev.invoke("kb-out-sides", [tracer_recs, cens, rad], env_case, helpers_case)

    station = [[0.0, 2.0]]
    # Only the two LDXKC objects yield an outward end: L_OUT left, R_OUT right.
    tracer_sides = out_case(tracer, station, 20.0)
    assert tracer_sides is not None and len(tracer_sides) == 2, tracer_sides
    assert tracer_sides[0][1] == -1.0 and tracer_sides[1][1] == 1.0, tracer_sides
    assert tracer_sides[0][0][0][2] == "K98" and tracer_sides[1][0][0][2] == "K98"
    # One source entity's own segments, never another object's, feed the copy.
    assert len(tracer_sides[0][0]) == 3 and len(tracer_sides[1][0]) == 3

    # Two positive-gap LDXKC on the same side both extend; classification does
    # not require one object on each side.
    same_side, same_side_recs = u_case(
        ("LF", -12.0, -8.0, 0.0, 4.0), ("LN", -4.0, -1.0, 0.0, 4.0)
    )
    same_sides = ev.invoke("kb-out-sides", [same_side_recs, [[0.0, 2.0]], 20.0],
                           class_of(same_side_recs, 0.0, same_side)[1],
                           class_of(same_side_recs, 0.0, same_side)[2])
    assert len(same_sides) == 2 and [side for _segs, side in same_sides] == [-1.0, -1.0], (
        same_sides)

    # Two center-touching halves are both TC, so the bottom extension adds no
    # end at all; the caller then refuses because there is nothing to draw.
    central_sides = ev.invoke("kb-out-sides", [two_zero_recs, [[0.0, 2.0]], 20.0],
                              class_of(two_zero_recs, 0.0, two_zero)[1],
                              class_of(two_zero_recs, 0.0, two_zero)[2])
    assert central_sides is None, central_sides

    # A failure refuses the whole request: no partial pair list reaches drawing.
    refuses_out = ev.invoke("kb-out-sides", [tracer_recs, [[0.0, 2.0], [20.0, 2.0]], 20.0],
                            class_of(tracer_recs, 0.0, tracer)[1],
                            class_of(tracer_recs, 0.0, tracer)[2])
    assert refuses_out is None, refuses_out

    # No stations, or no positive radius, adds no end and never calls cpg-disk.
    plain_env = class_of(tracer_recs, 0.0, tracer)[1]
    plain_helpers = class_of(tracer_recs, 0.0, tracer)[2]
    assert ev.invoke("kb-out-sides", [tracer_recs, None, 100.0], plain_env, plain_helpers) is None
    saved_disk = plain_helpers.pop("cpg-disk")
    assert ev.invoke("kb-out-sides", [tracer_recs, station, None], plain_env, plain_helpers) is None
    assert ev.invoke("kb-out-sides", [tracer_recs, station, 0.0], plain_env, plain_helpers) is None
    plain_helpers["cpg-disk"] = saved_disk

    # Vertically separate stations sharing one tim X stay independent.
    multi, multi_recs = u_case(
        ("DL", -10.0, -6.0, 0.0, 4.0), ("DR", 6.0, 10.0, 0.0, 4.0),
        ("UL", -10.0, -6.0, 20.0, 24.0), ("UR", 6.0, 10.0, 20.0, 24.0),
        ("FL", 90.0, 94.0, 40.0, 44.0), ("FR", 106.0, 110.0, 40.0, 44.0),
    )
    multi_cens = [[0.0, 2.0], [0.0, 22.0], [100.0, 42.0]]
    multi_sides = ev.invoke("kb-out-sides", [multi_recs, multi_cens, 12.0],
                            class_of(multi_recs, 0.0, multi)[1],
                            class_of(multi_recs, 0.0, multi)[2])
    assert [side for _segs, side in multi_sides] == [-1.0, 1.0, -1.0, 1.0, -1.0, 1.0], multi_sides

    # A long U whose bbox touches the circle but whose center is outside the
    # station rectangle is still a candidate; a far object is irrelevant.
    long_dr, long_recs = u_case(("LONG", -20.0, -1.0, 0.0, 4.0), ("OTHER", 6.0, 10.0, 0.0, 4.0))
    long_env = class_of(long_recs, 0.0, long_dr)[1]
    long_helpers = class_of(long_recs, 0.0, long_dr)[2]
    buckets = ev.invoke("cp-k98-buckets", [long_recs, [[0.0, 2.0]], 5.0], long_env, long_helpers)
    assert len(buckets) == 1 and len(buckets[0]) == 3, buckets
    far_dr, far_recs = u_case(("FAR", -50.0, -40.0, 0.0, 4.0), ("NEAR", 0.0, 4.0, 0.0, 4.0))
    far_env = class_of(far_recs, 0.0, far_dr)[1]
    far_helpers = class_of(far_recs, 0.0, far_dr)[2]
    far_buckets = ev.invoke("cp-k98-buckets", [far_recs, [[0.0, 2.0]], 5.0], far_env, far_helpers)
    assert len(far_buckets) == 1 and len(far_buckets[0]) == 3, far_buckets

    # Equal nearest ownership is ambiguous and refuses; only a strictly nearer
    # station owns an object.
    tie_cens = [[0.0, 0.0], [20.0, 0.0]]
    tie_dr, tie_recs = u_case(("MID", 8.0, 12.0, 0.0, 4.0), ("SIDE", 20.0, 24.0, 0.0, 4.0))
    tie_env = class_of(tie_recs, 0.0, tie_dr)[1]
    tie_helpers = class_of(tie_recs, 0.0, tie_dr)[2]
    assert ev.invoke("cp-k98-buckets", [tie_recs, tie_cens, 20.0], tie_env, tie_helpers) is None
    assert tie_env["*cp-k98-why*"] == "so-huu-tram-khong-xac-dinh"
    near_cens = [[0.0, 0.0], [100.0, 0.0]]
    near_buckets = ev.invoke("cp-k98-buckets", [tie_recs, near_cens, 60.0], tie_env, tie_helpers)
    assert len(near_buckets) == 1 and near_buckets[0][0] == [0.0, 0.0], near_buckets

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
    assert params[:split] == ["items", "tx"], params
    assert "le-segs" not in params and "road-segs" not in params and "ymax" not in params
    # The window selects anchors, not source bottoms; circles filter the latter.
    assert '(ssget "X" flt)' not in bien, "no all-drawing pairwise gather"
    assert "defun kb-clusters" not in SRC.read_bytes().decode("utf-8")
    assert "defun cp-lay-segs" not in SRC.read_bytes().decode("utf-8")
    assert "defun cp-under-p" not in SRC.read_bytes().decode("utf-8")
    assert "bc-records lays" in bien and "cp-k98-in-circles it cens" in bien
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
        < bo_try.index('(cp-cmd (list "_.-BOUNDARY" "_A" "_B" "_N" bset "" "" (trans pt 0 1) ""))')
        < bo_try.index('(cp-stage "-BOUNDARY trả điều khiển")')
        < bo_try.index('( (= (getvar "CMDACTIVE") 0)')
    )
    # The complete boundary-set selection is one stream; nothing is queued and
    # the old implicit whole-view boundary call is gone.
    assert '(command "_.-BOUNDARY"' not in bo_try
    assert "SendCommand" not in bo_try and "vl-catch-all-apply 'command" not in bo_try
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

    # cp-bo-try hands the exact local wall set to one complete stream.
    native = []
    no_cmd_helpers = {key: value for key, value in helpers.items() if key != "cp-cmd"}

    def bo_cmd(args):
        native.append(list(args))
        return True

    env["cp-cmd"] = bo_cmd
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], ["wall1"], "OUT"],
                     env, no_cmd_helpers) == 1
    assert native == [["_.-BOUNDARY", "_A", "_B", "_N", ["wall1"], "", "",
                       [5.0, 5.0, 0.0], ""]], native
    assert out.edmods == ["new1"], out.edmods

    # The wall set is required: a missing or empty set starts nothing.
    native.clear()
    for empty in (None, []):
        assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], empty, "OUT"],
                         env, no_cmd_helpers) is None
    assert not native
    # A busy host or a missing command-s refuses before any command.
    out.vars["CMDACTIVE"] = 1
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], ["wall1"], "OUT"],
                     env, no_cmd_helpers) is None
    out.vars["CMDACTIVE"] = 0
    env["atoms-family"] = lambda _flag: []
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], ["wall1"], "OUT"],
                     env, no_cmd_helpers) is None
    env["atoms-family"] = lambda _flag: ["COMMAND-S"]
    assert not native

    # A host still busy after the single stream is a reported failure: no
    # count, no retag, and no second command attempt.
    def stuck(args):
        native.append(list(args))
        out.vars["CMDACTIVE"] = 1
        return None

    env["cp-cmd"] = stuck
    out.edmods.clear()
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], ["wall1"], "OUT"],
                     env, no_cmd_helpers) is None
    assert len(native) == 1 and out.edmods == [], (native, out.edmods)
    out.vars["CMDACTIVE"] = 0

    # A failed request may already have appended objects: the idle count still
    # runs and a negative number keeps the owned-group rollback available.
    def failed(args):
        native.append(list(args))
        return None

    env["cp-cmd"] = failed
    out.edmods.clear()
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], ["wall1"], "OUT"],
                     env, no_cmd_helpers) == -1
    assert out.edmods == [], out.edmods

    # In-memory mutation: the previous count/retag must fail exactly these
    # assertions, so the check really bites on the old logic.
    legacy = {key: value for key, value in helpers.items() if key != "cp-cmd"}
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
    env["cp-cmd"] = bo_cmd
    assert ev.invoke("old-count", ["tailpoly"], env, legacy) == 4
    out.edmods.clear()
    assert ev.invoke("old-bo", [[5.0, 5.0, 0.0], ["wall1"], "OUT"], env, legacy) == 4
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
    env["cp-cmd"] = bo_cmd
    assert ev.invoke("cp-bo-try", [[5.0, 5.0, 0.0], ["wall1"], "OUT"],
                     env, no_cmd_helpers) == 0
    ev.invoke("bc-retag", ["tailpoly"], env, helpers)
    assert out.edmods == [], out.edmods
    chain.append("new1")

    # Cancellation is synchronous: cp-bo-try never queues a command and never
    # walks the entity chain while CMDACTIVE is nonzero.
    assert "command" not in ev.strip_lisp(bo_try), "no queued cancellation"
    assert "vla-SendCommand" not in ev.strip_lisp(body("cp-esc"))
    out.commands.clear()
    out.vars["CMDACTIVE"] = 0
    assert ev.invoke("cp-esc", [], env, helpers) is True
    assert not out.commands, out.commands
    out.vars["CMDACTIVE"] = 1
    env["command"] = lambda *args: out.commands.append(list(args)) or out.vars.update(
        {"CMDACTIVE": 0})
    assert ev.invoke("cp-esc", [], env, helpers) is True
    assert out.commands == [[]], out.commands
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
    nil_no_cmd = {key: value for key, value in nil_helpers.items() if key != "cp-cmd"}
    nil_env["cp-cmd"] = lambda args: True
    nil_env["entlast"] = lambda: None
    assert ev.invoke("cp-bo-try", [[0.5, 0.5, 0.0], ["wall1"], "566_CPDG_TC"],
                     nil_env, nil_no_cmd) == 0
    assert nil_out.edmods == [], nil_out.edmods
    nil_env["entlast"] = lambda: Ename("gone")
    assert ev.invoke("cp-bo-try", [[0.5, 0.5, 0.0], ["wall1"], "566_CPDG_TC"],
                     nil_env, nil_no_cmd) == 0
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
    assert ev.invoke("cp-bo-try", [[0.5, 0.5, 0.0], ["wall1"], "566_CPDG_TC"],
                     live_env, live_helpers) == 2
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
    # Error handlers never cancel or restore host work while a command is busy:
    # they only report, and view/undo work sits behind the idle guard.
    def handler_text(name, source):
        code = ev.strip_lisp(source)
        start, end = ev.defun_span(code, "*error*")
        return source[start:end]

    for name in ("c:BIENK98", "c:GIUAK98", "c:CPDG"):
        err = handler_text(name, body(name))
        assert "cp-esc" not in err, name
        assert "vla-EndUndoMark" not in err, name
        assert "cp-undo-close" in err and "(getvar \"CMDACTIVE\") 0" in err, name
    err = handler_text("c:CPDG", cpdg)
    assert err.index("(if vneed") < err.index("cp-undo-close"), err
    # One restore call site per exit, each guarded by the shared pending flag.
    assert cpdg.count("(cp-view-put vget)") == 2
    assert cpdg.count("(if vneed") == 2
    # Startup never ends a group it did not open; cp-undo-ready refuses instead.
    assert "vla-EndUndoMark" not in cpdg
    assert "(cp-undo-ready (getvar \"UNDOCTL\"))" in cpdg
    # The classifier loop variable is its own; overwriting the caller's `it`
    # would corrupt the enclosing job loops.
    klass = body("cp-k98-class")
    assert "(defun cp-k98-class (items tx / out seen rows gaps n cut picks r role it)" in klass
    assert "(vl-sort rows 'cp-k98-gap-before)" in klass
    assert "(mapcar 'cadr rows) 'cp-k98-geom-before" in klass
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
    # EXTEND takes one (ename pick-point) selection pair per object in UCS,
    # not an ename token followed by a separate point token.
    assert "(list en (trans (kb-inpt (car sa) (cadr sa)) 0 1))" in bien
    # One complete EXTEND stream from the precomputed todo list, not one
    # incremental command per pick; the owned group wraps it.
    assert '(cp-cmd (append (list "_.EXTEND" "") todo (list "")))' in bien
    assert '(command "_.EXTEND" "")' not in bien
    assert "(tb-cur-ed (list (cons 8 (car pr))))" in bien and "(entlast)" in bien
    assert "(cp-undo-ready (getvar \"UNDOCTL\"))" in bien
    assert "(cp-undo-close uopen" in bien
    assert '(command "_.UNDO"' not in bien
    assert "cp-k98-demo" not in SRC.read_bytes().decode("utf-8")
    for name in ("kb-k98-lays", "gui-field-bind", "gui-field-pick", "gui-fill",
                 "c:CPDG", "c:BIENK98"):
        for old in ("K98 TC", "K98 LDXKC"):
            assert old not in body(name), (name, old)

    # The retired surfaces and the distance-to-tim split are gone from every
    # production helper; both callers use the shared gap classifier.
    for name in ("cp-k98-class", "cp-k98-jobs", "kb-out-sides", "c:CPDG", "c:BIENK98"):
        for old in ("cp-tim-gap", "cp-tim-on", "cp-tim-keep", "cp-tim-xs",
                    "cp-lay-segs", "cp-under-p", "kb-clusters"):
            assert old not in body(name), (name, old)
    assert "(cp-k98-class (cddr b) tx)" in body("kb-out-sides")
    assert "cp-k98-class (cddr b) tx" in body("cp-k98-jobs")
    # GIUAK98 feeds the same one-token-per-object EXTEND stream in UCS.
    giuak = body("c:GIUAK98")
    assert "(list en (trans (caddr pr) 0 1))" in giuak
    assert '(cp-cmd (append (list "_.EXTEND" "") todo (list "")))' in giuak
    # A later station never clears an earlier refusal and emits partial work.
    assert "(if (null *CP-K98-WHY*)" in body("cp-k98-jobs")
    assert "(if (null *CP-K98-WHY*)" in body("kb-out-sides")

    # ---- Retired inputs never return after a warm load or a fresh store. ----
    legacy_store = {
        "H566_GUI_SETTINGS_V1": (
            '(("h566-ver" 1) ("Đường tự nhiên" "HT") ("K98" "A,B")'
            ' ("Lề GC" "LE") ("Mặt đường" "MD")'
            ' ("Lý trình" "LYTRINH") ("Dóng TK" "DONG") ("page" "pld"))'
        )
    }
    lh, le_env, _ = drawing_host(Drawing(), legacy_store)
    le_env["gui-snap-load"]()
    assert ev.invoke("gui-lay-get", ["K98"], le_env, lh) == "A,B"
    assert ev.invoke("gui-lay-get", ["Đường tự nhiên"], le_env, lh) == "HT"
    for old in ("Lề GC", "Mặt đường"):
        assert ev.invoke("gui-lay-get", [old], le_env, lh) == "", old
    keys = [key for key, _value in le_env["*gui-lay*"]]
    assert "Lề GC" not in keys and "Mặt đường" not in keys, keys
    assert keys == ["Đường tự nhiên", "K98", "Lý trình", "Dóng TK"], keys
    assert le_env["*gui-page*"] == "pld"
    # The next save emits only active keys.
    assert le_env["gui-snap-save"]() is True
    saved = legacy_store["H566_GUI_SETTINGS_V1"]
    assert "Lề GC" not in saved and "Mặt đường" not in saved, saved
    # A malformed retired value still rejects the whole snapshot.
    bad_store = {"H566_GUI_SETTINGS_V1": '(("h566-ver" 1) ("Lề GC" 3))'}
    bhh, bh_env, _ = drawing_host(Drawing(), bad_store)
    bh_env["gui-snap-load"]()
    assert bh_env["*gui-lay*"] is None and bh_env["*h566-gui-ver*"] is None

    # ---- One canonical settings snapshot survives a mocked restart. ----
    # The real save prints one data list; the real load reads that text back.
    literals = [None, [], "Lề_GC", r"A\B", 'A"B', 12.5]
    assert lisp_read(lisp_print(literals)) == [None, None, *literals[2:]]
    store = {}
    helpers, env, out = drawing_host(Drawing(), store)
    env.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    env["gui-seed"]()
    layer_sets = [
        ("Đường tự nhiên", "HT"),
        ("Nối nét thấp", "NOI"),
        ("K98", "K98A,K98B"),
        ("Dóng TK", "DONG"),
        ("Lý trình", "LYTRINH"),
    ]
    for label, layers in layer_sets:
        env["gui-lay-put"](label, layers)
    env["*cpdg-rad*"] = 12.5
    env["*cpdg-off*"] = 0.6
    env["*lt-kl*"] = ["566_CPDG_TC", "566_CPDG_LDXKC"]
    env["*gui-page*"] = "kl"
    assert env["gui-snap-save"]() is True
    saved = store["H566_GUI_SETTINGS_V1"]
    assert saved.startswith("(") and '("h566-ver" 1)' in saved, saved
    assert '("page" "kl")' in saved, saved
    assert '("lt-kl" ("566_CPDG_TC" "566_CPDG_LDXKC"))' in saved, saved
    for label, _ in layer_sets:
        assert f'("{label}"' in saved, label

    # A second host starts with fresh globals and shares only the native store.
    helpers2, env2, out2 = drawing_host(Drawing(), store)
    env2["gui-snap-load"]()
    for label, layers in layer_sets:
        assert ev.invoke("gui-lay-get", [label], env2, helpers2) == layers, label
    assert len(env2["*gui-lay*"]) == 5
    assert env2["*gui-rows*"] is None and env2["*gui-tick*"] is None
    assert env2["*cpdg-rad*"] == 12.5 and env2["*cpdg-off*"] == 0.6
    assert env2["*lt-kl*"] == ["566_CPDG_TC", "566_CPDG_LDXKC"]
    assert env2["*lt-text*"] == ["LYTRINH"] and env2["*lt-dong*"] == ["DONG"]
    assert env2["*lt-rad*"] == 12.5
    assert env2["*gui-page*"] == "kl" and env2["*h566-mig*"] is None

    # A cleared field is one explicit nil in the snapshot and returns cleared.
    assert env2["gui-clear-field"]("Đường tự nhiên") is True
    saved = store["H566_GUI_SETTINGS_V1"]
    assert '("Đường tự nhiên" nil)' in saved, saved
    dh, de, _ = drawing_host(Drawing(), store)
    de["gui-snap-load"]()
    assert ev.invoke("gui-lay-get", ["Đường tự nhiên"], de, dh) == ""
    assert ev.invoke("gui-lay-get", ["K98"], de, dh) == "K98A,K98B"

    # A partial setup round-trips; every other field is an explicit nil.
    partial_store = {}
    ph, pe, _ = drawing_host(Drawing(), partial_store)
    pe.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    pe["gui-seed"]()
    pe["gui-lay-put"]("K98", "K98A,K98B")
    pe.update({"*gui-page*": "pld", "*cpdg-rad*": 12.5})
    assert pe["gui-snap-save"]() is True
    partial = partial_store["H566_GUI_SETTINGS_V1"]
    assert '("Đường tự nhiên" nil)' in partial and '("lt-kl" nil)' in partial, partial
    fh, fresh, _ = drawing_host(Drawing(), partial_store)
    fresh["gui-snap-once"]()
    assert fresh["*gui-page*"] == "pld" and fresh["*cpdg-rad*"] == 12.5
    assert ev.invoke("gui-lay-get", ["K98"], fresh, fh) == "K98A,K98B"
    assert len(fresh["*gui-lay*"]) == 5
    assert all(fresh[key] is None for key in ("*lt-text*", "*lt-dong*", "*lt-kl*"))

    # Opening the dialog seeds the count without dropping the restored values.
    fresh["*gui-rows*"] = None
    fresh["gui-seed"]()
    assert ev.invoke("gui-lay-get", ["K98"], fresh, fh) == "K98A,K98B"
    assert ev.invoke("gui-lay-count", ["K98"], fresh, fh) == "2"
    assert fresh["*gui-tick*"] is None and fresh["*cpdg-rad*"] == 12.5

    # Cancelling the real conflict dialog ends that H566 attempt: no main
    # dialog, no operation, no store write, and both candidate sets survive.
    conflict_store = {
        "H566_GUI_SETTINGS_V1": (
            '(("Lý trình" "PLDT") ("Dóng TK" "PLDD") ("cpg-rad" 5.0)'
            ' ("lt-text" ("OLDT")) ("lt-dong" ("OLDD")) ("lt-rad" 3.0)'
            ' ("cpg-off" 0.6) ("page" "pld"))'
        )
    }
    xh, xe, xo = drawing_host(Drawing(), conflict_store)
    xe["gui-snap-load"]()
    assert xe["*h566-mig*"] == [["PLDT"], ["PLDD"], 5.0, ["OLDT"], ["OLDD"], 3.0]
    before = conflict_store["H566_GUI_SETTINGS_V1"]
    xo.scripts = [["cancel"], ["op_giuak98"], []]
    xo.points = [[0.0, 0.0]]
    xo.corners = [[1.0, 1.0]]
    run_body("c:h566", xe, xh)
    assert xo.dialog_names == ["common_conflict"], xo.dialog_names
    assert not xo.store_writes and conflict_store["H566_GUI_SETTINGS_V1"] == before
    assert not xo.prompts and not xo.commands and not xo.files
    assert xe["*h566-mig*"] == [["PLDT"], ["PLDD"], 5.0, ["OLDT"], ["OLDD"], 3.0]
    assert ev.invoke("gui-lay-get", ["Lý trình"], xe, xh) == "PLDT"
    assert ev.invoke("gui-lay-get", ["Dóng TK"], xe, xh) == "PLDD"

    # Choosing a side resolves the tuple and the main dialog then opens.
    side_store = dict(conflict_store)
    yh, ye, yo = drawing_host(Drawing(), side_store)
    ye["gui-snap-load"]()
    yo.scripts = [["use_pld"], []]
    run_body("c:h566", ye, yh)
    assert yo.dialog_names == ["common_conflict", "kcs_gui"], yo.dialog_names
    assert ye["*h566-mig*"] is None and ye["*h566-gui-ver*"] == 1
    assert ye["*cpdg-rad*"] == 5.0 and ye["*lt-text*"] == ["PLDT"]
    assert '("Dóng TK" "PLDD")' in side_store["H566_GUI_SETTINGS_V1"]

    def snapshot_state():
        return {
            key: value
            for key, value in env2.items()
            if key.startswith(("*gui-", "*lt-", "*cpdg-", "*h566-"))
        }

    # Missing, empty, non-list, unknown-key, ENAME, bad radius/sample and a
    # duplicate or unknown page each leave every global alone and raise nothing.
    for bad in (
        None,
        "",
        "not-a-list",
        '(("unknown" "x"))',
        '(("page" lt))',
        '(("page" #<Entity name: 1>))',
        '(("cpg-rad" 0.0))',
        '(("cpg-off" "0.6"))',
        '(("lt-text" ("A" "B")))',
        '(("lt-kl" "566_CPDG_TC"))',
        '(("giuak98" "2"))',
        '(("Lý trình" "A,B") ("cpg-rad" 1.0))',
        '(("K98" "A,B") ("h566-ver" 2))',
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
    de["gui-seed"]()
    run_body("gui-stat-demo", de, dh)
    assert demo_store == {}, demo_store

    # One load per session: a warm APPLOAD keeps the value the user changed.
    warm_store = {"H566_GUI_SETTINGS_V1": '(("h566-ver" 1) ("page" "pld") ("cpg-rad" 3.0))'}
    dh2, de2, _ = drawing_host(Drawing(), warm_store)
    assert de2["*h566-gui-loaded*"] is None
    de2["gui-snap-once"]()
    assert de2["*gui-page*"] == "pld" and de2["*cpdg-rad*"] == 3.0
    de2["*gui-page*"] = "kl"
    de2["*cpdg-rad*"] = 9.5
    de2["gui-snap-once"]()
    assert de2["*gui-page*"] == "kl" and de2["*cpdg-rad*"] == 9.5
    assert de2["*h566-gui-loaded*"] is True

    # c:H566 writes the canonical snapshot on close and on a page switch.
    dlg_store = {}
    helpers3, env3, out3 = drawing_host(Drawing(), dlg_store)
    env3.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    env3["gui-seed"]()
    env3["*gui-lay*"] = [("Nối nét thấp", "NOI")]

    def dialog(*rcs):
        queue = [value if callable(value) else (lambda v=value: v) for value in rcs]

        def show(*_args):
            return queue.pop(0)()

        env3["gui-show"] = show

    def switch_page():
        env3["*gui-page*"] = "kl"
        return 4

    dialog(0)
    run_body("c:h566", env3, helpers3)
    assert len(out3.store_writes) == 1 and "H566_GUI_SETTINGS_V1" in dlg_store

    writes = len(out3.store_writes)
    dialog(switch_page, 0)
    run_body("c:h566", env3, helpers3)
    assert len(out3.store_writes) == writes + 2, out3.store_writes
    assert '("page" "kl")' in dlg_store["H566_GUI_SETTINGS_V1"]

    # An accepted operation saves before it can throw.
    env3["*gui-page*"] = "pld"

    def boom(*_args):
        raise RuntimeError("scan")

    env3["*gui-req*"] = ["pld", "giuak98", "op"]
    env3["gui-op"] = boom
    writes = len(out3.store_writes)
    dialog(5, 0)
    try:
        run_body("c:h566", env3, helpers3)
    except RuntimeError:
        pass
    else:
        raise AssertionError("the operation error must escape")
    assert len(out3.store_writes) == writes + 1, "save before the operation"

    # Tính is saved before the exporter can throw.
    env3["*gui-req*"] = ["kl", "", "run"]
    env3["lt-gui-run"] = boom
    writes = len(out3.store_writes)
    dialog(5)
    try:
        run_body("c:h566", env3, helpers3)
    except RuntimeError:
        pass
    else:
        raise AssertionError("the run error must escape")
    assert len(out3.store_writes) == writes + 1, "save before Tính"

    # Clear all stays an input operation: no command, no file, no extra save.
    calls = []
    env3["gui-clear-all"] = lambda: calls.append("clear")
    env3["*gui-req*"] = ["", "", "clear"]
    out3.commands.clear()
    out3.files.clear()
    writes = len(out3.store_writes)
    dialog(5, 0)
    run_body("c:h566", env3, helpers3)
    assert calls == ["clear"] and not out3.commands and not out3.files
    assert len(out3.store_writes) == writes + 1, "close still saves"

    # A field bind accepts one object; an unsupported label is refused.
    bd = Drawing()
    bd.add("bd", "LINE", "SOME", (0.0, 0.0, 1.0, 1.0))
    bh, be, bo = drawing_host(bd)
    be.update({"*gui-rows*": None, "*gui-lay*": None, "*gui-tick*": None})
    be["gui-seed"]()
    assert not be["gui-field-bind"]("Không có")
    bo.picks = [[Ename("bd")]]
    assert be["gui-field-bind"]("Đường tự nhiên") is True
    assert ev.invoke("gui-lay-get", ["Đường tự nhiên"], be, bh) == "SOME"
    assert be["*gui-rows*"] == [("Đường tự nhiên", Ename("bd"))]
    bo.picks = [None]
    assert not be["gui-field-bind"]("Đường tự nhiên")
    bo.reals = [5.0]
    assert be["gui-field-bind"]("Bán kính") is True and be["*cpdg-rad*"] == 5.0
    bo.reals = [0.0]
    assert not be["gui-field-bind"]("Bán kính") and be["*cpdg-rad*"] == 5.0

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
        assert re["gui-snap-save"]() is True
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
    assert fe["gui-snap-save"]() is True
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

    # The station page shows the saved setting and displaying it never writes.
    writes = list(fo.store_writes)
    assert ev.invoke("gui-dx-text", [], fe, fh) == "0.600"
    assert fo.store_writes == writes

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

    # One calibration provider and one common selection for every GUI consumer.
    for name in ("c:CPDG", "c:BIENK98", "c:GIUAK98", "cp-st-cens"):
        assert "(cpg-off)" in body(name), name
    for name in ("c:CPDG", "c:BIENK98"):
        assert '(gui-src "Lý trình")' not in body(name), name
        assert '(gui-src "Dóng TK")' not in body(name), name
    for name in ("gui-snap-save", "gui-snap-ok", "gui-snap-load"):
        assert "cpg-off" in body(name), name
    # Tính reads the same common layers, radius and validated X.
    lt_run = body("lt-gui-run")
    assert "'cpg-off" in lt_run and "(cpg-export" in lt_run
    assert '(gui-lay-get "Lý trình")' in lt_run
    assert '(gui-lay-get "Dóng TK")' in lt_run
    assert "*LT-TEXT-SAMPLE*" not in lt_run and "*LT-TEXT*" not in lt_run

    # ---- The real four-object station reaches both K98 drawing bodies. ----
    # Two outer U boxes (gaps 6 and 8 to TK X) and two halves touching TK X.
    # The retired road/shoulder layers are not selected anywhere below.
    def k98_site(far=0):
        site = Drawing()
        site.add("stext", "TEXT", "LYTRINH", (-0.6, -1.0, 0.6, 0.0),
                 text="Km35+0.00", text_x=0.0)
        site.add("sdong", "LINE", "DONG", (0.0, -100.0, 0.0, 100.0))
        for name, x0, x1 in (
            ("lout", -10.0, -6.0),
            ("lin", -3.0, 0.0),
            ("rin", 0.0, 3.0),
            ("rout", 8.0, 16.0),
        ):
            site.add(name, "LWPOLYLINE", "K98", (x0, -20.0, x1, -19.0), closed=False)
            site.ents[name]["pairs"].extend(
                [(10, [x0, -20.0]), (10, [x0, -19.0]),
                 (10, [x1, -19.0]), (10, [x1, -20.0])]
            )
        for index in range(far):
            x = 1000.0 + index * 10.0
            site.add(f"far{index}", "LWPOLYLINE", "K98",
                     (x, -20.0, x + 4.0, -19.0), closed=False)
            site.ents[f"far{index}"]["pairs"].extend(
                [(10, [x, -20.0]), (10, [x, -19.0]),
                 (10, [x + 4.0, -19.0]), (10, [x + 4.0, -20.0])]
            )
        return site

    def station_host(site):
        h, e, o = drawing_host(site)
        e.update(
            {
                "*gui-from*": True,
                "*gui-win*": [[-50.0, -100.0], [50.0, 100.0]],
                "*gui-lay*": [
                    ("Lý trình", "LYTRINH"),
                    ("Dóng TK", "DONG"),
                    ("K98", "K98"),
                ],
                "*gui-rows*": [
                    ("Lý trình", Ename("stext")),
                    ("Dóng TK", Ename("sdong")),
                ],
                "*cpdg-off*": 0.0,
                "*cpdg-rad*": 100.0,
                "*lt-text*": ["LYTRINH"],
                "*lt-dong*": ["DONG"],
                "*lt-kl*": ["K98"],
            }
        )
        o.vars.update(
            {"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
             "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER", "HPGAPTOL": 0.0}
        )
        # Only the native edges are stubbed; the command bodies stay real.
        h.pop("cp-cmd")
        return h, e, o

    def native_cmd(out, site, stream):
        def command(args):
            args = list(args)
            stream.append(args)
            verb = str(args[0]).upper()
            if verb == "_.UNDO":
                mark = str(args[1]).upper() if len(args) > 1 else ""
                if mark in ("_BEGIN", "BEGIN", "_BE", "BE"):
                    out.vars["UNDOCTL"] = out.vars.get("UNDOCTL", 0) | 8
                else:
                    out.vars["UNDOCTL"] = out.vars.get("UNDOCTL", 0) & ~8
                return True
            if verb == "_.-BOUNDARY":
                # One synthetic outline per accepted request, appended in order.
                name = f"bo{len(out.created)}"
                site.ents[name] = {
                    "typ": "LWPOLYLINE",
                    "lay": "0",
                    "pairs": [[0, "LWPOLYLINE"], [8, "0"]],
                    "box": (-1.0, -1.0, 1.0, 1.0),
                }
                out.created.append(name)
            return True
        return command

    def frozen(site, names):
        return {name: repr((site.ents[name]["pairs"], site.ents[name]["box"]))
                for name in names}

    sources = ("stext", "sdong", "lout", "lin", "rin", "rout")

    # BIENK98 copies only the two outward LDXKC bottoms and extends those ends.
    site = k98_site()
    before = frozen(site, sources)
    streams = []
    bh, be, bo = station_host(site)
    # A nonidentity UCS: the pick token must be translated from WCS, not raw.
    bo.ucs = [3.0, -2.0]
    be["cp-cmd"] = native_cmd(bo, site, streams)
    bh["c:bienk98"] = ev.read_form(without_defun(body("c:BIENK98"), "*error*"))
    run_body("c:bienk98", be, bh)
    assert len(bo.created) == 2, bo.created
    copies = [site.ents[name] for name in bo.created]
    assert all(ent["lay"] == "H566_K98" for ent in copies), copies
    made = sorted(
        sorted((round(pair[1], 6), round(pair[2], 6))
               for pair in ent["pairs"] if pair[0] == 10)
        for ent in copies
    )
    assert made == [[(-10.0, -19.0), (-6.0, -19.0)],
                    [(8.0, -19.0), (16.0, -19.0)]], made
    extends = [args for args in streams if str(args[0]).upper() == "_.EXTEND"]
    assert len(extends) == 1, streams
    extend = extends[0]
    assert extend[0] == "_.EXTEND" and extend[1] == "" and extend[-1] == "", extend
    # One (ename pick-point) selection token per object, in UCS.
    tokens = extend[2:-1]
    assert len(tokens) == 2 and all(len(token) == 2 for token in tokens), tokens
    assert {str(token[0]) for token in tokens} == set(bo.created), tokens
    assert sorted(tuple(token[1]) for token in tokens) == [
        (-6.5, -21.0, 0.0), (18.5, -21.0, 0.0)], tokens
    assert bo.vars["UNDOCTL"] == 1, "BIENK98 left its owned undo group open"
    assert frozen(site, sources) == before, "a K98 source entity was modified"

    # The same station through CPDG: one explicit local wall set per job.
    site = k98_site()
    before = frozen(site, sources)
    streams = []
    ch, ce, co = station_host(site)
    ce["cp-cmd"] = native_cmd(co, site, streams)
    mods = []
    base_entmod = ce["entmod"]

    def record_entmod(pairs):
        mods.append(dict(pairs).get(8))
        return base_entmod(pairs)

    ce["entmod"] = record_entmod
    ch["c:cpdg"] = ev.read_form(without_defun(body("c:CPDG"), "*error*"))
    run_body("c:cpdg", ce, ch)
    requests = [args for args in streams if str(args[0]).upper() == "_.-BOUNDARY"]
    assert len(requests) == 4, (streams, co.notes)
    for request in requests:
        assert request[1:4] == ["_A", "_B", "_N"], request
        assert request[5] == "" and request[6] == "" and request[8] == "", request
        assert request[4], request
    seeds = sorted(tuple(round(value, 6) for value in request[7])
                   for request in requests)
    assert seeds == [(-8.0, -19.5, 0.0), (-1.5, -19.5, 0.0),
                     (1.5, -19.5, 0.0), (12.0, -19.5, 0.0)], seeds
    owned = {-8.0: "lout", -1.5: "lin", 1.5: "rin", 12.0: "rout"}
    for request in requests:
        bset = [str(name) for name in request[4]]
        source = owned[round(request[7][0], 6)]
        assert source in bset, (source, bset)
        if source in ("lout", "rout"):
            assert bset == [source], (source, bset)
    assert sorted(mods) == ["566_CPDG_LDXKC", "566_CPDG_LDXKC",
                            "566_CPDG_TC", "566_CPDG_TC"], mods
    assert any("CPDG đã bo 4" in str(note) for note in co.notes), co.notes
    assert co.vars["UNDOCTL"] == 1, "CPDG left its owned undo group open"
    assert frozen(site, sources) == before, "CPDG modified a K98 source entity"

    # GIUAK98 copies each kept dóng and extends only its lower end. Native
    # EXTEND wants one (ename pick-point) token per copy, in the current UCS.
    gsite = Drawing()
    gsite.add("gt1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
    gsite.add("gt2", "TEXT", "LYTRINH", (299.4, 98.0, 300.6, 100.0),
              text="Km35+0.00", text_x=300.0)
    gsite.add("gd1", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
    gsite.add("gd2", "LINE", "DONG", (300.0, 0.0, 300.0, 50.0))
    gsources = ("gt1", "gt2", "gd1", "gd2")
    gbefore = frozen(gsite, gsources)
    gstreams = []
    gh_, ge_, go_ = drawing_host(gsite)
    gh_.pop("cp-cmd")
    ge_["cp-cmd"] = native_cmd(go_, gsite, gstreams)
    ge_.update({"*gui-from*": None, "*gui-win*": None})
    go_.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                     "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER"})
    # A nonidentity UCS: the WCS lower-end pick must be transformed per token.
    go_.ucs = [-4.0, 7.0]
    go_.picks = [[Ename("gd1"), [100.0, 0.0]], [Ename("gt1"), [100.0, 99.0]]]
    go_.points = [None]
    gh_["c:giuak98"] = ev.read_form(without_defun(body("c:GIUAK98"), "*error*"))
    run_body("c:giuak98", ge_, gh_)
    assert len(go_.created) == 2, (go_.created, go_.notes)
    gxtends = [args for args in gstreams if str(args[0]).upper() == "_.EXTEND"]
    assert len(gxtends) == 1, gstreams
    gtokens = gxtends[0][2:-1]
    assert len(gtokens) == 2 and all(len(tok) == 2 for tok in gtokens), gtokens
    assert {str(tok[0]) for tok in gtokens} == set(go_.created), gtokens
    assert sorted(tuple(tok[1]) for tok in gtokens) == [
        (96.0, 7.5, 0.0), (296.0, 7.5, 0.0)], gtokens
    assert go_.vars["UNDOCTL"] == 1, "GIUAK98 left its owned undo group open"
    # Only the copied plines are extended; every source dóng and text is intact.
    assert frozen(gsite, gsources) == gbefore, "GIUAK98 modified a source entity"

    # ---- Error handlers never run host work while a command is busy. ----
    def run_error(name, values):
        text = body(name)
        code = ev.strip_lisp(text)
        start, end = ev.defun_span(code, "*error*")
        form = ev.read_form(text[start:end])
        h, e, o = drawing_host(Drawing())
        o.vars.update({"CMDACTIVE": 1, "UNDOCTL": 9, "OSMODE": 0, "CMDECHO": 1,
                       "TRIMEXTENDMODE": 2})

        def reject(what):
            def no(*_args, **_kwargs):
                raise AssertionError(f"{what} ran while the host was busy")
            return no

        for name_ in ("command", "command-s", "entmake", "entmod", "tblsearch"):
            e[name_] = reject(name_)
        for name_ in ("cp-cmd", "cp-esc", "cp-undo-close", "cp-view-put", "cp-zoom-back"):
            h[name_] = reject(name_)
        local = dict(e)
        local.update(values)
        for expr in form[3:]:
            ev.evaluate(expr, local, h)
        return o

    for name, note in (("c:BIENK98", "lệnh còn bận"),
                       ("c:GIUAK98", "lệnh còn bận"),
                       ("c:CPDG", "CPDG còn bận")):
        busy = run_error(
            name,
            {"msg": "boom", "olderr": None, "mode": None, "uopen": True,
             "oldgap": 0.2, "vneed": True, "vget": ["w"], "chg": True,
             "nmade": 3, "newlays": ["566_CPDG_TC"], "clay": "0",
             "osmd": 0, "cmdch": 1},
        )
        assert any(note in str(line) for line in busy.notes), (name, busy.notes)
        assert not busy.created and not busy.edmods and not busy.commands, (name, busy)
        # The host mode is left for manual recovery, not restored from the hook.
        assert busy.vars.get("TRIMEXTENDMODE") == 2, (name, busy.vars)

    # CPDG never closes a group it did not open: it refuses before any geometry
    # read or write and leaves the open group to its owner.
    refuse_h, refuse_e, refuse_o = drawing_host(Drawing())
    refuse_e.update(
        {"*gui-from*": True, "*gui-win*": [[-50.0, -100.0], [50.0, 100.0]],
         "kb-k98-lays": lambda *_args: (_ for _ in ()).throw(
             AssertionError("refused CPDG must not read layers"))}
    )
    refuse_o.vars.update({"UNDOCTL": 9, "CMDACTIVE": 0, "OSMODE": 0, "CMDECHO": 1})
    refuse_h["c:cpdg"] = ev.read_form(without_defun(body("c:CPDG"), "*error*"))
    run_body("c:cpdg", refuse_e, refuse_h)
    assert any("CPDG cần UNDO All" in str(line) for line in refuse_o.notes), (
        refuse_o.notes)
    assert not refuse_o.created and not refuse_o.edmods and not refuse_o.commands, refuse_o

    # Off-station K98 geometry does not add detailed geometry work. The one
    # bounded bbox pass grows, but every source read after it stays fixed.
    def bien_reads(far):
        site = k98_site(far)
        streams = []
        h, e, o = station_host(site)
        e["cp-cmd"] = native_cmd(o, site, streams)
        reads = []
        base_entget = e["entget"]
        e["entget"] = lambda name: reads.append(name) or base_entget(name)
        h["c:bienk98"] = ev.read_form(without_defun(body("c:BIENK98"), "*error*"))
        run_body("c:bienk98", e, h)
        assert len(o.created) == 2, o.created
        assert len([args for args in streams
                    if str(args[0]).upper() == "_.EXTEND"]) == 1, streams
        return len(reads)

    near_reads = bien_reads(0)
    assert bien_reads(200) == near_reads
    assert bien_reads(400) == near_reads

    # ---- tb-pick ends on Enter, retries only a missed pick, and keeps Esc. ----
    pick_drawing = Drawing()
    pick_drawing.add("pk", "LWPOLYLINE", "K98", (0.0, 0.0, 1.0, 1.0), closed=False)
    ph, pe, po = drawing_host(pick_drawing)
    ph["tb-pick"] = ev.read_form(body("tb-pick"))

    # An ordinary Enter is a finished selection, not a retry loop.
    po.picks = [None]
    assert ev.invoke("tb-pick-lays", ["\nChọn: "], pe, ph) is None
    assert len(po.prompts) == 1, po.prompts

    # ERRNO 7 is the known missed pick: say so and re-prompt once. The shared
    # layer loop then ends on an ordinary Enter.
    steps = [("miss", None), ("pick", [Ename("pk"), [0.5, 0.5]]), ("enter", None)]
    po.prompts = []

    def entsel_steps(out):
        def read(*args):
            out.prompts.append(("entsel", args))
            kind, value = steps.pop(0)
            if kind == "miss":
                out.vars["ERRNO"] = 7
                return None
            if kind == "esc":
                raise value
            out.vars["ERRNO"] = 0
            return value
        return read

    pe["entsel"] = entsel_steps(po)
    assert ev.invoke("tb-pick-lays", ["\nChọn: "], pe, ph) == ["K98"]
    assert len(po.prompts) == 3, po.prompts

    # Esc leaves tb-pick as the caller's error, never as another prompt.
    steps[:] = [("esc", RuntimeError("esc"))]
    try:
        ev.invoke("tb-pick-lays", ["\nChọn: "], pe, ph)
        raise AssertionError("Esc must propagate")
    except RuntimeError:
        pass

    # The GUI sample pick reaches the same helper and keeps the field on cancel.
    gui_site = Drawing()
    gui_site.add("gt", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
                 text="Km35+0.00", text_x=100.0)
    gui_site.add("gd", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
    gh, ge, go = drawing_host(gui_site)
    gh["tb-pick"] = ev.read_form(body("tb-pick"))
    ge.update({"*gui-lay*": [("Lý trình", "OLD")], "*gui-rows*": []})
    go.picks = [None]
    assert ge["gui-field-pick"]("Lý trình") is None
    assert ev.invoke("gui-lay-get", ["Lý trình"], ge, gh) == "OLD"

    steps[:] = [("miss", None), ("pick", [Ename("gt"), [100.0, 99.0]])]
    go.prompts = []
    ge["entsel"] = entsel_steps(go)
    assert ge["gui-field-pick"]("Lý trình") is True
    assert ev.invoke("gui-lay-get", ["Lý trình"], ge, gh) == "LYTRINH"
    assert len(go.prompts) == 2, go.prompts

    steps[:] = [("esc", RuntimeError("esc"))]
    assert ge["gui-field-pick"]("Lý trình") is None
    assert ev.invoke("gui-lay-get", ["Lý trình"], ge, gh) == "LYTRINH"

    print(
        "PASS: real LT/CPDGX defuns with host stubs: signed/zero station offsets,"
        " TEXT/MTEXT alignment and sample guards, canonical CSV centres,"
        " labelled-dong assignment, circle overlap/ties and closed-area guards,"
        " read-only calibrated X; three pages share one station selection,"
        " multi-layer fields show a count and open one layer list with"
        " transactional Add and per-field clear, every operation button dispatches"
        " one native command directly so its own handler owns failure cleanup, and"
        " main Clear all empties all pages transactionally; cancelling a legacy"
        " conflict ends the attempt with no dialog, operation or write; the KL"
        " radius is the typed positive number, kept on Enter/cancel/zero/negative;"
        " one K98 multi-layer row feeds CPDG and BIENK98, the horizontal gap to"
        " the calibrated station TK X ranks the two farthest objects LDXKC and"
        " the rest TC, both real bodies turn that into two boundary sets and two"
        " outward EXTEND ends, touching halves stay separate source objects, and"
        " off-station geometry adds no detailed reads; tb-pick ends on Enter,"
        " retries only ERRNO 7 and leaves Esc with its caller; one WCS"
        " view snapshot replaces the per-U previous-view zoom and restores once"
        " with ZOOM Center; one canonical snapshot survives a mocked restart"
        " through H566_GUI_SETTINGS_V1, and the measured X calibration is reused"
        " only when current geometry confirms it; a missing or erased tail marker"
        " counts and retags nothing, so only entities after a live marker become"
        " output"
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
