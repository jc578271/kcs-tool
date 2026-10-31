"""Offline behavioral check for the Ly Trinh KL CSV export (cpg-export).

Runs the real AutoLISP defuns from autolisp/hoang_566.lsp through the bounded
evaluator in check_cpdg_boundary.py, against a stubbed host and a synthetic
drawing. Never loads AutoCAD and never reads a drawing.

Run: uv run --no-sync python -X utf8 scripts/check_kl_export.py
"""

from pathlib import Path
from types import SimpleNamespace
import argparse
import copy
import csv
import fnmatch
import importlib.util
import json
import math
import re
import sys
import unittest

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


def dcl_rows(text):
    """Key order of every : row block, with nested control braces walked.

    A row holds child control blocks, so a plain regex would stop at the first
    nested '{'. Only the row delimiters matter, not a full layout model.
    """
    found = []
    for match in re.finditer(r":\s*row\s*\{", text):
        depth, index = 1, match.end()
        while depth and index < len(text):
            depth += {"{": 1, "}": -1}.get(text[index], 0)
            index += 1
        found.append(re.findall(r'key\s*=\s*"([^"]+)"', text[match.end():index]))
    return found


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


def load_text():
    """The complete program from the entry manifest; one owner of the layout."""
    return ev.load_lsp_text()


def load_source():
    text = load_text()
    code = ev.strip_lisp(text)

    def body(name):
        start, end = ev.defun_span(code, name)
        return text[start:end]

    return body


def without_defun(text, name):
    """Drop one defun defined inside a command body so the evaluator can run it.

    h566-op-danhcap installs its own *error* handler with an inner defun; that handler
    clears transient execution flags, restores OSMODE/CMDECHO and the undo
    group, and touches none of the settings this check persists.
    """
    code = ev.strip_lisp(text)
    start, end = ev.defun_span(code, name)
    return text[:start] + "nil" + text[end:]


HELPERS = """
h566-radius-p h566-object h566-live-p h566-stop h566-kind h566-rgb h566-width h566-read h566-polyverts h566-tail h566-retag h566-fixed-layer cp-reg-com-data
cpg-ati cpg-at cpg-flat-l cpg-cut-k cpg-flat cpg-oknum cpg-allnum cpg-intlen
cpg-num cpg-station-m cpg-near cpg-own cpg-cen cpg-bind cpg-disk cpg-x-hit cpg-tim-near
cpg-dup-x cpg-fixed cpg-cell cpg-to-m2 cpg-dq-l cpg-csv-f cpg-csv cpg-safe-lay
cpg-dong-x cpg-dong cpg-offset cpg-off cpg-pick cpg-cens cpg-disk-demo
cpg-tk-offset cpg-tk-off gui-tk-dx gui-tk-dx-text gui-text-keys
cp-lay-visible-p cp-output-layer-p cp-retry-p cp-source-visible-p cp-st-visible-lays cp-st-dongs cp-st-gs cp-st-ev cp-st-resolve cp-reg-recs cp-reg-space-p cp-reg-dongs cp-reg-cens
cp-reg-app cp-reg-xdata cp-reg-one cp-reg-marks cp-reg-owned cp-reg-owned-of
cp-reg-marks-set cp-reg-app-of cp-reg-com-val cp-reg-com-ed
cp-reg-pt-p cp-reg-xy cp-reg-top cp-reg-bot cp-reg-axis cp-reg-olay cp-reg-tlay
cp-reg-stag cp-reg-sguide cp-reg-tag cp-reg-tdot cp-reg-bdot cp-reg-gl
cp-reg-pt-eq cp-reg-pt-in cp-reg-seg-cross cp-reg-seg-box-hit cp-reg-obst-p
cp-reg-blocker cp-reg-box-index cp-reg-box-node cp-reg-box-hits cp-reg-box-query cp-reg-box-band
cp-reg-item-name cp-reg-say cp-reg-dot cp-reg-tag-put cp-reg-tag-boxes
cp-reg-axis-at cp-reg-cen-at cp-reg-same-space cp-reg-in-zone
cp-st-tk-hit cp-st-tk-xs cp-k98-only-in-circles gui-zone-has
kg-text-x kg-text-x-read kg-text-xs kg-chain kg-chain-x kg-low-end kg-clip-y kg-st-band kg-band-meet kg-row-band kg-limit-copy kg-bnd-set kg-sep kg-keep kg-near kg-near-tab kg-near-xs kg-hit kg-segs
tb-pt tb-segs tb-lwverts tb-heavyverts tb-closed-p tb-keep tb-drop tb-h566-lay tb-ce-pairs tb-cur-ed tb-poly-data tb-line-data
bc-lo bc-hi bc-mid bc-meet bc-lay-esc bc-lay-str bc-lay-has bc-records
bc-keep-p bc-in bc-grow bc-union bc-area bc-cover bc-gather bc-cells
bc-widths bc-median bc-seed-span bc-axis-span bc-pack bc-has-wide bc-bands bc-proj
tb-v- tb-dot tb-cross tb-len tb-at kb-src-segs kb-bottom kb-floors kb-inpt kb-k98-lays kb-out-sides kb-lift-p kb-side-copy-check kb-side-num kb-side-read kb-side-floor-p kb-side-bearing kb-side-sign kb-side-same kb-side-out
cp-cen cp-u-pt cp-u-span cp-u-cell cp-near-tim cp-cell-tim cp-cell-rec
cp-cens-box cp-k98-class cp-k98-buckets cp-k98-jobs cp-k98-bot cp-k98-bot-jobs cp-k98-map-lay cp-wall-drop
cp-k98-cpdg-cache cp-k98-cpdg-floor cp-k98-midgap
cp-dap-items cp-dap-bottom-recs cp-dap-hit cp-dap-bottom-hit cp-dap-owner-p cp-dap-point-p cp-dap-tag cp-dap-jobs cp-dap-taken
cp-k98-handle cp-k98-geom-before cp-k98-gap-before
cp-k98-in-circles cp-k98-gap cp-k98-has cp-k98-pick cp-k98-ok
cp-xy cp-flat cp-clip cp-item-box cp-union-flat cp-zoom-box cp-zoom-pt cp-zoom-back
cp-role-items cp-curve-segs cp-seg-pairs cp-ray-at cp-pocket cp-dap-pt cp-grp-at
cp-dap-audit cp-dap-audit-end cp-dap-audit-xyz cp-dap-audit-points cp-dap-audit-result
cp-dap-path cp-dap-span cp-dap-covers cp-dap-fail cp-dap-gap cp-dap-face cp-dap-valid cp-dap-accept cp-dap-geom-path cp-dap-geom-id cp-dap-geom-print cp-dap-set-file cp-dap-set-view cp-dap-set-lines cp-dap-set-print cp-dap-same-xy cp-dap-view-box tb-pts-segs tb-ovl tb-merge
cp-dap-trace-edge-eq cp-dap-trace-add-edge cp-dap-trace-z cp-dap-trace-path-edges cp-dap-trace-edge-less cp-dap-trace-on-segment cp-dap-trace-contacts cp-dap-trace-cut-add cp-dap-trace-atom-add cp-dap-trace-node cp-dap-trace-degree cp-dap-trace-edge-at cp-dap-trace-next cp-dap-trace-walk cp-dap-trace-area cp-dap-trace-simple-p cp-dap-trace-point-less cp-dap-trace-rotate cp-dap-trace-anchor cp-dap-trace-collect cp-dap-trace-anchor-edges cp-dap-trace-edge-touch cp-dap-trace-anchor-components cp-dap-trace-taluy-p cp-dap-trace-fill-side cp-dap-trace-bucket-job cp-dap-trace-jobs cp-dap-trace-normalize cp-dap-trace-same-ring cp-dap-trace-taken cp-dap-trace-make
cp-in-grp cp-free-pt cp-u-near cp-out-recs cp-out-buckets cp-out-at cp-k98-taken cp-out-here cp-lay cp-lay-bad cp-bo-seeds cp-bo-set cp-mat-aci cp-inside cp-hit
cp-cmd cp-esc cp-view-get cp-view-put cp-bo-one
bc-tail-first bc-count bc-retag cp-stage cp-bo-try cp-undo-close cp-undo-ready h566-perf
lt-gui-rows lt-gui-seed lt-gui-stat lt-gui-run lt-gui-quad-run h566-op-cpdgx h566-op-bolopdap c:H566 h566-op-dongtk h566-op-bienk98 kb-extend-run h566-op-morongbienk98
ltq-txt ltq-csv ltq-tknum ltq-upper-pair ltq-turn
ltq-same-p ltq-mid-p ltq-dup-p ltq-ring-error ltq-norm ltq-log-angles ltq-shape
ltq-col-ys ltq-band-y-p ltq-tks ltq-sts ltq-st-col ltq-tk-xs ltq-tk-for ltq-tk-top ltq-tk-own ltq-shared ltq-bind ltq-entry-of
ltq-space-of ltq-local-rows ltq-entries ltq-diags ltq-station ltq-token ltq-line ltq-one ltq-report
lt-gui-actions lt-gui-fill
gui-seed gui-stat gui-stat-demo gui-dong-dx gui-src gui-picked gui-fill tb-noi-lab
gui-common-keys gui-multi-keys gui-row-put gui-field-layers gui-lay-count
gui-lay-count-fill
gui-dx-text gui-field-pick gui-field-bind gui-lay-add-live gui-clear-field
gui-request gui-page gui-tabs gui-actions station-gui-actions station-gui-fill
gui-lay-show gui-lay-loop gui-clear-all gui-capture cp-window-ssget gui-op gui-show
gui-mig-classify gui-mig-apply gui-mig-text gui-conflict-show
gui-snap-lay gui-snap-lt-ok gui-snap-save gui-snap-ok gui-snap-load gui-snap-once
gui-lay-get gui-lay-put gui-lay-add tb-lay tb-lay-list tb-lay-share tb-lay-wild
tb-pick-lays cp-gui-names cp-gui-join
""".split()


class Ename(str):
    """Distinguish synthetic entity names from ordinary AutoLISP strings."""


class LayerRef:
    """A LAYER table record, distinct from any created drawing entity."""

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return f"<layer {self.name}>"


class CatchError:
    """Synthetic vl-catch-all error object; non-nil in AutoLISP."""


class Variant:
    def __init__(self, value):
        self.value = value


class SafeArray:
    def __init__(self, values):
        self.values = list(values)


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
        # Native entities carry a unique handle; registration persists it.
        self.seq = 0
        # Created-entity names must stay unique across hosts on one drawing.
        self.nent = 0
        # Native layer state. A native Crossing selection omits entities on an
        # off or frozen layer; a database (X) scan still returns them.
        self.lay_state = {}
        # Real LAYER table records (a native layer has its own colour/flags).
        self.layers = {}

    def handle(self):
        self.seq += 1
        return f"{self.seq:X}"

    def add(self, name, typ, lay, box, closed=None, text=None, area=None, text_x=None):
        pairs = [(0, typ), (5, self.handle()), (8, lay)]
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
            if code == -3:
                # An app filter is the H566REG marker, not a DXF field.
                names = [pair[1][0] if isinstance(pair[1], (list, tuple)) else pair[1]
                         for pair in ent["pairs"]
                         if pair and pair[0] == -3 and len(pair) > 1]
                wanted = want if isinstance(want, (list, tuple)) else [want]
                if not any(item in names for item in wanted):
                    return False
                continue
            have = (ent["typ"] if code == 0 else ent["lay"] if code == 8
                    else next((v for c, v in ent["pairs"] if c == 410), "Model")
                    if code == 410 else None)
            if have is None:
                return False
            # Native ssget accepts wildcards in the type and layer filters.
            if not any(fnmatch.fnmatchcase(have.lower(), item.lower())
                       for item in want.split(",")):
                return False
        return True


def drawing_host(drawing, store=None):
    body = load_source()
    helpers = {name.lower(): ev.read_form(body(name)) for name in HELPERS + ["cpg-export"]}
    helpers["kb-extend-run"] = ev.read_form(without_defun(body("kb-extend-run"), "*error*"))
    env = ev.environment()
    out = SimpleNamespace(
        lines=[],
        notes=[],
        angles=[],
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
        appids=set(),
        com_reads=[],
        xdata_modes={},
        file_path="OUT.csv",
        existing=set(),
        open_fail=False,
        write_raises=False,
        closed=0,
        temp_paths=[],
    )
    out.layers = ({ent["lay"] for ent in drawing.ents.values()} | {"0"}
                  | set(drawing.layers))
    for name in out.layers:
        # Every existing layer is a real record; tests may seed its colour.
        drawing.layers.setdefault(
            name, [(0, "LAYER"), (2, name), (70, 0), (62, 7), (6, "Continuous")])
    # One store can be shared by two hosts to model a real AutoCAD restart.
    store = {} if store is None else store
    active_list = [None]

    def get_env(name):
        if out.store_raises:
            raise out.store_raises.pop(0)
        return store.get(name)

    def temp_name(prefix, directory, suffix):
        path = f"{directory}/{prefix}{len(out.temp_paths) + 1}{suffix}"
        out.temp_paths.append(path)
        return path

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
        for step in script:
            if isinstance(step, tuple):
                # A script may set a tile first: a list box's selected index.
                set_tile(*step)
                continue
            code = out.tile_actions.get(step)
            assert code is not None, f"unregistered tile: {step}"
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
        if isinstance(fn, list) and fn[:1] == ["lambda"]:
            # vl-catch-all-apply accepts a function object, not only a symbol.
            try:
                return apply(fn, list(args or []))
            except AssertionError:
                raise
            except (IndexError, RuntimeError, StopIteration, TypeError, ValueError):
                return CatchError()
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
            return guarded(lambda: env[fn](args[0]))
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
            got = [name for name in drawing.ents
                   if drawing.ents[name]["typ"] not in ("VERTEX", "SEQEND", "ATTRIB")
                   and drawing.match(name, flt)]
            return got or None
        assert mode == "C", mode
        # A GUI operation captures its zone with no entity filter.
        p1, p2 = args[0], args[1]
        flt = args[2] if len(args) > 2 else None
        lo = (min(p1[0], p2[0]), min(p1[1], p2[1]))
        hi = (max(p1[0], p2[0]), max(p1[1], p2[1]))
        got = []
        for name in drawing.ents:
            if not drawing.match(name, flt):
                continue
            # A native Crossing selection only picks geometry visible in the
            # drawing area, so an off or frozen layer drops out of the set.
            if drawing.lay_state.get(drawing.ents[name]["lay"]) in ("off", "frozen"):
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
        if table == "APPID":
            return [(0, "APPID"), (2, name)] if name in out.appids else None
        assert table == "LAYER", table
        if name not in out.layers:
            return None
        stored = next((pair[1] for pair in drawing.layers.get(name, [])
                       if pair and pair[0] == 62), 7)
        color = abs(stored) if isinstance(stored, int) else 7
        state = drawing.lay_state.get(name)
        if state == "off":
            return [(70, 0), (62, -color)]
        if state == "frozen":
            return [(70, 1), (62, color)]
        if state == "locked":
            return [(70, 4), (62, color)]
        return [(70, 0), (62, color)]

    layer_cursor = iter(())

    def tblnext(table, rewind=None):
        nonlocal layer_cursor
        assert table == "LAYER", table
        if rewind:
            layer_cursor = iter(sorted(out.layers))
        name = next(layer_cursor, None)
        return [(2, name), *tblsearch(table, name)] if name is not None else None

    def entmake(pairs):
        # Preserve dotted scalar DXF pairs: native cdr returns an atom, not [atom].
        pairs = [tuple(pair) if isinstance(pair, tuple) else list(pair) for pair in pairs]

        def field(code, index=1):
            return next((pair[index] for pair in pairs
                         if pair and pair[0] == code and len(pair) > index), None)

        def point_of(pair):
            if not pair or len(pair) < 2:
                return None
            if isinstance(pair[1], (list, tuple)):
                return list(pair[1][:2])
            if len(pair) > 2:
                return [pair[1], pair[2]]
            return None

        typ = field(0)
        if typ == "LAYER":
            name = field(2)
            out.layers.add(name)
            drawing.layers[name] = [tuple(pair) if isinstance(pair, tuple) else list(pair)
                                    for pair in pairs]
            return pairs
        drawing.nent += 1
        name = f"new{drawing.nent}"
        # A SOLID stores its four corners in codes 10-13; a TEXT stores an
        # insertion point plus a height. Both need a real box for clearance.
        codes = (10, 11, 12, 13) if typ == "SOLID" else (10, 11)
        verts = [point_of(pair) for pair in pairs if pair and pair[0] in codes]
        verts = [point for point in verts if point]
        xs = [point[0] for point in verts] or [0.0]
        ys = [point[1] for point in verts] or [0.0]
        if typ in ("TEXT", "MTEXT"):
            h = field(40)
            h = h if isinstance(h, (int, float)) and h > 0 else 2.5
            x0, y0 = xs[0], ys[0]
            width = max(len(str(field(1) or "")), 1) * h * 0.6
            box = (x0, y0, x0 + width, y0 + h)
        elif typ == "CIRCLE":
            radius = field(40)
            assert isinstance(radius, (int, float)) and radius > 0.0
            box = (xs[0] - radius, ys[0] - radius, xs[0] + radius, ys[0] + radius)
        else:
            box = (min(xs), min(ys), max(xs), max(ys))
        drawing.ents[name] = {
            "typ": typ,
            "lay": field(8) or "",
            "pairs": [(0, typ), (5, drawing.handle()), *pairs],
            "box": box,
        }
        if not any(p[0] == 410 for p in pairs):
            space = out.vars.get("CTAB", "Model") if out.vars.get("CVPORT", 2) == 1 else "Model"
            drawing.ents[name]["pairs"].append((410, space))
        out.created.append(name)
        # Native entmake returns the definition list; entlast yields its ENAME.
        return pairs

    def entget(name, *apps):
        # Native entget only returns -3 xdata when the app list asks for it.
        pairs = drawing.ents.get(name, {}).get("pairs")
        if pairs is None:
            return None
        base = [pair for pair in pairs if not pair or pair[0] != -3]
        if not apps:
            return base
        wanted = [pattern for app in apps
                  for pattern in (app if isinstance(app, (list, tuple)) else [app])]
        xd = [pair[1] for pair in pairs if pair and pair[0] == -3 and len(pair) > 1
              and any(fnmatch.fnmatchcase(pair[1][0], pattern) for pattern in wanted)]
        # Native entget puts every requested app under a single -3 group.
        return [*base, [-3, *xd]] if xd else base

    def get_xdata(name, app):
        # Synthetic ActiveX only: return the two output arrays to the evaluator.
        assert app == "H566REG", app
        out.com_reads.append(("GetXData", name))
        mode = out.xdata_modes.get(name)
        if mode == "error":
            raise RuntimeError("synthetic GetXData failure")
        fields = next((p[1] for p in drawing.ents[name]["pairs"]
                       if p[0] == -3 and p[1][0] == app), None)
        if fields is None:
            return (Variant(None), Variant(None)) if mode == "wrapped" else (None, None)
        codes, values = [1001], [Variant(app)]
        for field in fields[1:]:
            value = env["cdr"](field)
            codes.append(field[0])
            values.append(Variant(SafeArray(value) if isinstance(value, list) else value))
        if mode == "bad-length":
            values.pop()
        elif mode == "wrong-app":
            values[0] = Variant("OTHER")
        elif mode == "wrong-header":
            codes[0] = 1000
        elif mode == "bad-code":
            codes[1] = "not-a-code"
        elif mode == "bad-array":
            return "not-an-array", SafeArray(values)
        elif mode == "conversion-error":
            values[-1] = Variant(SafeArray([]))
        arrays = SafeArray(codes), SafeArray(values)
        return tuple(Variant(a) for a in arrays) if mode == "wrapped" else arrays

    def object_name(name):
        out.com_reads.append(("ObjectName", name))
        if out.xdata_modes.get(name) == "property-error":
            raise RuntimeError("synthetic ObjectName failure")
        if out.xdata_modes.get(name) == "unknown-class":
            return "AcDbUnknown"
        if out.xdata_modes.get(name) == "trace-class":
            return "AcDbTrace"
        return drawing.ents[name].get("object_name") or {
            "TEXT": "AcDbText", "MTEXT": "AcDbMText", "SOLID": "AcDbSolid",
            "LINE": "AcDbLine", "LWPOLYLINE": "AcDbPolyline", "POLYLINE": "AcDb2dPolyline",
            "INSERT": "AcDbBlockReference", "ARC": "AcDbArc", "CIRCLE": "AcDbCircle",
            "SPLINE": "AcDbSpline", "HATCH": "AcDbHatch", "ELLIPSE": "AcDbEllipse",
        }.get(drawing.ents[name]["typ"], "AcDbUnknown")

    def object_layer(name):
        out.com_reads.append(("Layer", name))
        if out.xdata_modes.get(name) == "bad-layer":
            return 7
        return drawing.ents[name]["lay"]

    def field(name, code, default=None):
        pair = next((p for p in drawing.ents[name]["pairs"] if p[0] == code), None)
        return env["cdr"](pair) if pair is not None else default

    def pair_field(pairs, code, default=None):
        pair = next((p for p in pairs if p[0] == code), None)
        return env["cdr"](pair) if pair is not None else default

    def vertices(name):
        ent = drawing.ents[name]
        if "coords" in ent:
            stride = 2 if ent["typ"] == "LWPOLYLINE" else 3
            return [ent["coords"][i:i + stride] for i in range(0, len(ent["coords"]), stride)]
        if ent["typ"] == "POLYLINE":
            points = []
            for n in list(drawing.ents)[list(drawing.ents).index(name) + 1:]:
                if drawing.ents[n]["typ"] == "SEQEND":
                    break
                if drawing.ents[n]["typ"] != "VERTEX":
                    break
                points.append(field(n, 10))
            if points:
                return points
        return [env["cdr"](p) for p in ent["pairs"] if p[0] == 10]

    def bulges(name):
        ent = drawing.ents[name]
        if "bulges" in ent:
            return ent["bulges"]
        result = []
        for pair in ent["pairs"]:
            if pair[0] == 10:
                result.append(0.0)
            elif pair[0] == 42 and result:
                result[-1] = env["cdr"](pair)
        return result

    def property_read(name, prop):
        out.com_reads.append((prop, name if not isinstance(name, LayerRef)
                              else "layer:" + name.name))
        if isinstance(name, LayerRef):
            pairs = drawing.layers.get(name.name)
            if pairs is None:
                raise RuntimeError("missing layer record")
            if prop == "Color":
                return pair_field(pairs, 62, 7)
            if prop == "TrueColor":
                return ("layercolor", name)
            raise AssertionError("unsupported layer property " + prop)
        ent = drawing.ents[name]
        if ent["typ"] == "CIRCLE" and prop in (
                "TextString", "Height", "StartPoint", "EndPoint", "InsertionPoint"):
            raise AssertionError("CIRCLE has no " + prop)
        failure = ent.get("property_error")
        if failure in (prop, "all"):
            raise RuntimeError("synthetic " + prop + " failure")
        if prop == "Center":
            assert ent["typ"] == "CIRCLE", ent
            return Variant(SafeArray(field(name, 10)))
        if prop == "Radius":
            assert ent["typ"] == "CIRCLE", ent
            return field(name, 40)
        if prop == "Coordinates":
            return Variant(SafeArray([x for point in vertices(name) for x in point]))
        if prop == "StartPoint":
            return Variant(SafeArray(field(name, 10)))
        if prop == "EndPoint":
            return Variant(SafeArray(field(name, 11)))
        if prop == "Normal":
            return Variant(SafeArray(field(name, 210, [0.0, 0.0, 1.0])))
        if prop in ("InsertionPoint", "TextAlignmentPoint"):
            return Variant(SafeArray(field(name, 10 if prop == "InsertionPoint" else 11,
                                          [0.0, 0.0, 0.0])))
        if prop == "Alignment":
            return 0 if not field(name, 72, 0) and not field(name, 73, 0) else 2
        if prop == "TrueColor":
            return ("color", name)
        if prop == "ConstantWidth" and ent.get("widths"):
            widths = [v for pair in ent["widths"] for v in pair]
            if any(v != widths[0] for v in widths):
                raise RuntimeError("Invalid input")
            return widths[0]
        if prop == "Closed":
            # Native booleans are the documented VLAX constants, not bare ints.
            return env[":vlax-true"] if field(name, 70, 0) & 1 else env[":vlax-false"]
        if prop == "Visible":
            return env[":vlax-false"] if field(name, 60, 0) else env[":vlax-true"]
        if prop == "Type":
            return ent.get("poly_type", 1 if field(name, 70, 0) & 6 else 0)
        if prop == "OwnerID":
            return ent.get("owner", field(name, 410, "Model"))
        code, default = {
            "Handle": (5, None), "TextString": (1, ""), "Height": (40, ent["box"][3] - ent["box"][1]),
            "Linetype": (6, "ByLayer"), "Color": (62, 256), "LinetypeScale": (48, 1.0),
            "Lineweight": (370, -1), "Elevation": (38, 0.0), "ConstantWidth": (43, 0.0),
        }[prop]
        return field(name, code, default)

    def get_bulge(name, index):
        out.com_reads.append(("GetBulge", name))
        if drawing.ents[name].get("property_error") == "GetBulge":
            raise RuntimeError("synthetic GetBulge failure")
        values = bulges(name)
        return values[index] if index < len(values) else 0.0

    def get_width(name, index):
        widths = drawing.ents[name].get("widths")
        return widths[index] if widths else (field(name, 43, 0.0),) * 2

    def to_object(name):
        if isinstance(name, LayerRef):
            if name.name not in drawing.layers:
                raise RuntimeError("missing layer record")
            return name
        if name not in drawing.ents:
            raise RuntimeError("erased or missing entity")
        return name

    def write_property(name, prop, value):
        if isinstance(name, LayerRef):
            pairs = drawing.layers.get(name.name)
            if pairs is None:
                raise RuntimeError("missing layer record")
            if prop != "Color":
                raise AssertionError("unsupported layer property " + prop)
            # Setting an ACI clears any competing TrueColor, as in native AutoCAD.
            drawing.layers[name.name] = [
                p for p in pairs if p and p[0] not in (62, 420)] + [(62, value)]
            return None
        ent = drawing.ents[name]
        if ent.get("property_error") == "put-" + prop:
            raise RuntimeError("synthetic setter failure")
        if prop == "Coordinates":
            coords = value.value.values
            assert ent["typ"] == "LWPOLYLINE" and len(coords) % 2 == 0
            old_bulges = bulges(name)
            points = [coords[i:i + 2] for i in range(0, len(coords), 2)]
            ent["pairs"] = [p for p in ent["pairs"] if p[0] not in (10, 42, 90)]
            ent["pairs"].append((90, len(points)))
            for i, point in enumerate(points):
                ent["pairs"].extend([(10, point), (42, old_bulges[i] if i < len(old_bulges) else 0.0)])
            ent["box"] = (min(p[0] for p in points), min(p[1] for p in points),
                            max(p[0] for p in points), max(p[1] for p in points))
            out.edmods.append(name)
        else:
            code = 8 if prop == "Layer" else 62
            ent["pairs"] = [p for p in ent["pairs"] if p[0] != code and not (prop == "Color" and p[0] == 420)]
            ent["pairs"].append((code, value))
            if prop == "Layer":
                ent["lay"] = value
            else:
                out.edmods.append(name)
        return None

    def set_bulge(name, index, value):
        pairs = drawing.ents[name]["pairs"]
        point_index = -1
        for i, pair in enumerate(pairs):
            if pair[0] == 10:
                point_index += 1
            elif pair[0] == 42 and point_index == index:
                pairs[i] = (42, value)
                return None
        raise AssertionError("coordinate setter must retain each vertex's bulge slot")

    def color_method(color):
        # ACI-based colour is method 195; an explicit TrueColor is 194.
        if isinstance(color, tuple) and color[:1] == ("layercolor",):
            pairs = drawing.layers[color[1].name]
            return 194 if any(p and p[0] == 420 for p in pairs) else 195
        return 194 if field(color[1], 420) is not None else 195

    def array_list(value):
        # Native conversion may throw for an uninitialised/empty SafeArray.
        if not isinstance(value, SafeArray) or not value.values:
            raise ValueError("synthetic SafeArray conversion failure")
        return list(value.values)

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

    def entdel(name):
        # A deleted attempt is not a live created entity; counts and ownership
        # checks see only what the run left in the drawing.
        name = str(name)
        gone = drawing.ents.pop(name, None) is not None
        if name in out.created:
            out.created.remove(name)
        return name if gone else name

    def entmod(pairs):
        # Synthetic entmod edits the entity this run created last; no handle is
        # carried in the bounded data pairs. Native entmod preserves xdata the
        # new list does not mention, so a marker survives kg-limit-copy.
        if not out.created:
            return None
        name = out.created[-1]
        old = drawing.ents[name]["pairs"]
        kept = [pair for pair in old if pair and pair[0] == -3
                and not any(p and p[0] == -3 for p in pairs)]
        drawing.ents[name]["pairs"] = [list(pair) for pair in pairs] + kept
        return pairs

    def princ(*args):
        # Vertex logs have separate assertions from frozen CSV/refusal notes.
        for arg in args:
            (out.angles if isinstance(arg, str) and "[GOC]" in arg
             else out.notes).append(arg)

    base_type = env["type"]
    env.update(
        {
            "cons": lcons,
            "apply": apply,
            "float": float,
            "cos": math.cos,
            "sin": math.sin,
            "atan": lambda y, x=1.0: math.atan2(y, x),
            "pi": math.pi,
            "tblsearch": tblsearch,
            "tblnext": tblnext,
            "tblobjname": lambda table, name: (
                LayerRef(name) if table == "LAYER" and name in drawing.layers else None),
            "entmake": entmake,
            "entlast": lambda: Ename(order()[-1]) if order() else None,
            "entnext": entnext,
            # Native handent: a persisted handle resolves to its ENAME, or nil.
            "handent": lambda h: next(
                (Ename(n) for n, ent in drawing.ents.items()
                 if any(p and p[0] == 5 and p[1] == h for p in ent["pairs"])),
                None,
            ),
            "entmod": entmod,
            # Symbols reach a stub lowercased by the bounded reader.
            "vlax-curve-getclosestpointto": lambda _en, _pt: [1e6, 1e6, 0.0],
            # Unknown native WCS geometry by default, never inferred from OCS/XY.
            # The dedicated DAP audit case supplies independent exact WCS reads.
            "vlax-curve-getstartpoint": lambda _en: None,
            "vlax-curve-getendpoint": lambda _en: None,
            "vlax-curve-getstartparam": lambda _en: None,
            "vlax-curve-getendparam": lambda _en: None,
            "vlax-curve-getpointatparam": lambda _en, _param: None,
            "append": lambda *ls: [x for seq in ls for x in (seq or [])],
            "subst": lambda new, old, items: [new if x == old else x for x in (items or [])],
            "cdddr": lambda items: items[3:] if items else None,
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
            "princ": princ,
            "vl-load-com": lambda: None,
            "vl-sort": vl_sort,
            "mapcar": lambda fn, items: [apply(fn, [item]) for item in (items or [])],
            "ssget": ssget,
            "sslength": lambda ss: len(ss),
            # A selection set is a plain list here. Native ssadd mutates the set
            # and returns it, so a caller that ignores the return still adds.
            "ssadd": lambda name=None, ss=None: (
                [] if ss is None
                else (ss.append(name) if name is not None else None) or ss
            ),
            # Native ssmemb returns the entity name when it belongs to the set.
            "ssmemb": lambda name, ss: (
                name if ss is not None and name in ss else None
            ),
            "ssname": lambda ss, i: Ename((ss or [])[int(i)]),
            "ssnamex": lambda ss: [[0, Ename(name), 0] for name in (ss or [])],
            "entget": entget,
            "regapp": lambda name: out.appids.add(name) or name,
            "entdel": entdel,
            "type": lambda value: (
                "variant" if isinstance(value, Variant)
                else "safearray" if isinstance(value, SafeArray)
                else "ename" if isinstance(value, Ename) else base_type(value)
            ),
            "vlax-ename->vla-object": to_object,
            "vlax-erased-p": lambda name: name not in drawing.ents,
            "vlax-release-object": lambda obj: None,
            # vla-get-* Boolean properties return these symbols, not numbers.
            ":vlax-true": ev.VlaxSymbol(":vlax-true"),
            ":vlax-false": ev.VlaxSymbol(":vlax-false"),
            "vlax-vbdouble": 5,
            "vlax-make-safearray": lambda _kind, bounds: SafeArray([0.0] * (bounds[1] + 1)),
            "vlax-safearray-fill": lambda array, values: setattr(array, "values", list(values)) or array,
            "vlax-make-variant": Variant,
            "vla-getwidth": get_width,
            "vla-getbulge": get_bulge,
            "vla-setbulge": set_bulge,
            "vla-put-layer": lambda name, value: write_property(name, "Layer", value),
            "vla-put-color": lambda name, value: write_property(name, "Color", value),
            "vla-put-coordinates": lambda name, value: write_property(name, "Coordinates", value),
            "vla-get-colormethod": color_method,
            "vla-get-red": lambda color: (field(color[1], 420) >> 16) & 255,
            "vla-get-green": lambda color: (field(color[1], 420) >> 8) & 255,
            "vla-get-blue": lambda color: field(color[1], 420) & 255,
            "exit": lambda: (_ for _ in ()).throw(RuntimeError("H566 stopped")),
            "vla-getxdata": get_xdata,
            "vla-get-objectname": object_name,
            "vla-get-layer": object_layer,
            "vlax-variant-value": lambda value: value.value,
            "vlax-safearray->list": array_list,
            "vl-catch-all-apply": catch,
            "vl-catch-all-error-p": lambda value: isinstance(value, CatchError),
            "getvar": lambda name: (
                out.vars[name]
                if name in out.vars
                else {"INSUNITS": 6, "EXTMIN": [0, 0], "EXTMAX": [1, 1],
                      "CTAB": "Model", "CVPORT": 2}.get(name)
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
            "vl-string-trim": lambda chars, value: value.strip(chars),
            "getfiled": lambda *args: out.files.append(args) or out.file_path,
            "findfile": lambda path: path if path in out.existing else None,
            "vl-filename-mktemp": temp_name,
            "open": lambda path, mode: None if out.open_fail else out,
            "write-line": lambda line, fp: fp.lines.append(line) if not out.write_raises else (_ for _ in ()).throw(RuntimeError("write failed")),
            "close": lambda fp: setattr(out, "closed", out.closed + 1),
            # Section-cell/COM geometry is not exercised here; a missing radius
            # uses the nearest-labelled-dong fallback.
            "cpg-sects": lambda box, tlay: None,
        }
    )
    for prop in ("Coordinates", "Center", "Radius", "StartPoint", "EndPoint", "Normal", "InsertionPoint",
                 "TextAlignmentPoint", "Alignment", "TrueColor", "ConstantWidth", "Closed",
                 "Visible", "Type", "OwnerID", "Handle", "TextString", "Height", "Linetype",
                 "Color", "LinetypeScale", "Lineweight", "Elevation"):
        env["vla-get-" + prop.lower()] = lambda name, prop=prop: property_read(name, prop)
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
                "*cpdg-tk-off*",
                "*cp-in-err*",
                "*cp-quiet*",
                "*cp-k98-why*",
                "*cp-dap-why*",
                "*cp-dap-gap*",
                "*cp-dap-obj*",
                "*cp-dap-geom*",
                "*gui-page*",
                "*gui-lay*",
                "*gui-rows*",
                "*gui-tick*",
                "*gui-pick*",
                "*gui-req*",
                "*gui-from*",
                "*gui-win*",
                "*gui-zone*",
                "*st-ev*",
                "*ltq-spaces*",
                "*ltq-hits*",
                "*ltq-tk-index*",
                "*reg-obs*",
                "*reg-geom*",
                "*reg-batch*",
                "*reg-marks*",
                "*reg-tags*",
                "*reg-tree*",
                "*reg-added*",
                "*reg-drop*",
                "*reg-skip*",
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
            try:
                value = None
                for expr in form[3:]:
                    value = ev.evaluate(expr, env, helpers)
                return value
            finally:
                for p in bound:
                    if saved[p] is missing:
                        env.pop(p, None)
                    else:
                        env[p] = saved[p]

        return call

    for name in (
        "gui-lay-put",
        "gui-lay-add",
        "gui-row-put",
        "gui-seed",
        # The batch index lives in a global the row updates; native dynamic
        # scope keeps it between rows, so run it in place rather than in the
        # evaluator's per-call environment copy.
        "cp-reg-one",
        # The per-tag geometry cache has native dynamic scope and unwinds on error.
        "cp-reg-tag-put",
        "cp-reg-obst-p",
        "lt-gui-seed",
        "gui-request",
        "gui-page",
        "gui-field-pick",
        "gui-field-bind",
        "gui-lay-add-live",
        "gui-clear-field",
        "gui-clear-all",
        "gui-op",
        "gui-lay-show",
        "gui-lay-loop",
        "gui-show",
        "lt-gui-run",
        "lt-gui-quad-run",
        "gui-mig-classify",
        "gui-mig-apply",
        "gui-snap-save",
        "gui-snap-load",
        "gui-snap-once",
        # These set shared refusal state, so they must run in place rather than
        # in the evaluator's copied helper environment.
        "cp-k98-class",
        "cp-k98-ok",
        "cp-k98-jobs",
        "cp-k98-bot",
        "cp-k98-cpdg-cache",
        "cp-k98-midgap",
        "cp-k98-bot-jobs",
        "cp-dap-jobs",
        "cp-dap-trace-contacts",
        "cp-dap-trace-node",
        "cp-dap-trace-collect",
        "cp-dap-trace-bucket-job",
        "cp-dap-trace-jobs",
        "cp-dap-trace-make",
        "cp-dap-fail",
        "cp-dap-gap",
        "cp-dap-covers",
        "cp-dap-valid",
        "cp-dap-accept",
        "cp-out-buckets",
        "cp-k98-buckets",
        "kb-out-sides",
        "kb-extend-run",
        "kb-side-read",
        "kb-side-out",
    ):
        env[name] = global_defun(name)
    # The one native-boundary lifecycle owns an inner *error* defun; load it
    # with that handler removed, exactly like the existing command bodies.
    helpers["cp-bo-run"] = ev.read_form(without_defun(body("cp-bo-run"), "*error*"))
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


def guide_points(drawing, name):
    ent = drawing.ents[name]
    if ent["typ"] == "LINE":
        return [pair[1][:2] for pair in ent["pairs"]
                if pair and pair[0] in (10, 11) and isinstance(pair[1], list)]
    return [pair[1][:2] for pair in ent["pairs"]
            if pair and pair[0] == 10 and isinstance(pair[1], list)]


def add_tk_sample(drawing, name, tkoff=0.0):
    """One Text TK label at the guide axis X; the shared resolver needs it."""
    pts = guide_points(drawing, name)
    xs = [pt[0] for pt in pts] or [0.0]
    ys = [pt[1] for pt in pts] or [0.0]
    x = xs[0] + tkoff
    y = (min(ys) + max(ys)) / 2
    drawing.add(f"tk:{name}", "TEXT", "TEXTK", (x - 0.6, y, x + 0.6, y + 2),
                text="TK", text_x=x)


def register_guide(drawing, guide, station, tk=True, tkoff=0.0):
    """Đăng ký one guide/station pair through the production writer."""
    if tk and not any(ent["typ"] == "TEXT" and ent["lay"] == "TEXTK"
                      for ent in drawing.ents.values()):
        add_tk_sample(drawing, guide, tkoff)
    helpers, env, _ = drawing_host(drawing)
    env["*cpdg-tk-off*"] = tkoff
    env["*cpdg-rad*"] = 3.125  # Explicit fixture input, never a host default.
    return ev.invoke("cp-reg-one", [Ename(guide), Ename(station)], env, helpers)


def register_guides(drawing, tlay, dlay, tkoff=0.0, off=0.0):
    """Đăng ký first: resolve with production and write markers with it."""
    if not any(ent["typ"] == "TEXT" and ent["lay"] == "TEXTK"
               for ent in drawing.ents.values()):
        for name in [n for n in drawing.ents
                     if drawing.ents[n]["lay"] in (dlay or [])
                     and drawing.ents[n]["typ"] in ("LINE", "LWPOLYLINE")]:
            add_tk_sample(drawing, name, tkoff)
    helpers, env, _ = drawing_host(drawing)
    env["*cpdg-tk-off*"] = tkoff
    env["*cpdg-rad*"] = 3.125  # Explicit fixture input, never a host default.
    env["*cpdg-off*"] = off
    env["*gui-lay*"] = [("Lý trình", ",".join(tlay)),
                        ("Dóng TK", ",".join(dlay)), ("Text TK", "TEXTK")]
    rows = ev.invoke("cp-st-dongs", [None, tlay, dlay], env, helpers)
    for row in rows or []:
        ev.invoke("cp-reg-one", [row[1], row[2]], env, helpers)


def run(drawing, tlay, dlay, klays, box, rad, off=0.0):
    register_guides(drawing, tlay, dlay, off=off)
    helpers, env, out = drawing_host(drawing)
    env["*cpdg-tk-off*"] = 0.0
    env["*cpdg-off*"] = off
    env["*gui-lay*"] = [("Lý trình", ",".join(tlay)), ("Dóng TK", ",".join(dlay)),
                        ("Text TK", "TEXTK")]
    ev.invoke("cpg-export", [tlay, klays, box, rad], env, helpers)
    return out.lines


def row(lines):
    assert len(lines) == 3, lines
    assert lines[0].startswith("sep="), lines
    return lines[2].split(",")


def host_ops(env, helpers):
    """Count host-side reads so a per-section full-drawing scan is visible.

    ssget "X" is a database walk (hidden layers included), bc-ent-box is a COM
    bounding-box read, and entget/ssmemb per entity are the other repeated
    costs. A scan repeated for every section shows up as growth here even
    though the offline host is instant.
    """
    ops = {"ssget_x": 0, "ssget_c": 0, "entget": 0, "bbox": 0, "ssmemb": 0,
           "visibility": 0, "activex": 0}
    base = {key: env[key] for key in ("ssget", "entget", "vl-catch-all-apply", "ssmemb")}
    checking_visibility = [False]
    if "cp-source-visible-p" in helpers:
        helpers["ops-source-visible-p"] = helpers.pop("cp-source-visible-p")

    def visible(en):
        checking_visibility[0] = True
        try:
            return ev.invoke("ops-source-visible-p", [en], env, helpers)
        finally:
            checking_visibility[0] = False

    env["cp-source-visible-p"] = visible

    def counted_ssget(mode, *args):
        ops["ssget_x" if mode == "X" else "ssget_c"] += 1
        return base["ssget"](mode, *args)

    def counted_entget(name, *apps):
        ops["visibility" if checking_visibility[0] else "entget"] += 1
        return base["entget"](name, *apps)

    def counted_catch(fn, args=None):
        if fn == "bc-ent-box":
            ops["bbox"] += 1
        return base["vl-catch-all-apply"](fn, args)

    def counted_ssmemb(name, selection):
        ops["ssmemb"] += 1
        return base["ssmemb"](name, selection)

    def counted_property(fn):
        def read(*args):
            ops["visibility" if checking_visibility[0] else "activex"] += 1
            return fn(*args)
        return read

    for key in list(env):
        if key.startswith("vla-get-") or key in ("vla-getxdata", "vla-getbulge", "vla-getwidth"):
            env[key] = counted_property(env[key])
    env.update({"ssget": counted_ssget, "entget": counted_entget,
                "vl-catch-all-apply": counted_catch, "ssmemb": counted_ssmemb})
    return ops


def case_source_visibility():
    """Specified oracle: hidden sources cause zero geometry reads, not late drops."""
    for state in (None, "locked", "off", "frozen", "invisible"):
        for gui in (None, True):
            d = Drawing()
            d.add("guide", "LINE", "SRC", (100.0, 0.0, 100.0, 100.0))
            d.add("station", "TEXT", "TEXT", (99.0, 98.0, 101.0, 100.0),
                  text="Km35+0.00", text_x=100.0)
            if state == "invisible":
                for ent in d.ents.values():
                    ent["pairs"].append((60, 1))
            elif state:
                d.lay_state.update({"SRC": state, "TEXT": state})
            h, e, o = drawing_host(d)
            e.update({"*gui-from*": gui, "*gui-zone*": [Ename(n) for n in d.ents],
                      "*gui-rows*": [("Dóng TK", Ename("guide")),
                                     ("Lý trình", Ename("station"))],
                      "*gui-lay*": [("Dóng TK", "SRC"), ("Lý trình", "TEXT")],
                      "*cpdg-off*": 0.0})
            geometry, selections = [], []
            base_catch, base_ssget = e["vl-catch-all-apply"], e["ssget"]

            def catch(fn, args=None):
                if fn == "bc-ent-box" or fn.startswith("vlax-curve-"):
                    geometry.append((fn, args[0]))
                return base_catch(fn, args)

            def select(mode, *args):
                got = base_ssget(mode, *args)
                selections.extend(got or [])
                return got

            # Execute the real segment/text readers, counting entry before work.
            for name in ("tb-segs", "kg-text-x"):
                h["audit-" + name] = h.pop(name)
                e[name] = lambda en, name=name: (
                    geometry.append((name, en)),
                    ev.invoke("audit-" + name, [en], e, h))[1]
            e.update({"vl-catch-all-apply": catch, "ssget": select})
            hidden = state in ("off", "frozen", "invisible")
            recs = ev.invoke("bc-records", [["SRC"]], e, h)
            assert bool(recs) != hidden, (state, gui, recs, geometry)
            gathered = ev.invoke("bc-gather", [[[90.0, -1.0], [110.0, 101.0]], None], e, h)
            assert bool(gathered[1]) != hidden, (state, gui, gathered)
            assert bool(ev.invoke("kg-text-xs", ["TEXT", None, None], e, h)) != hidden
            assert bool(ev.invoke("gui-src", ["Dóng TK"], e, h)) != hidden
            measured = ev.invoke("cpg-offset", [Ename("station"), Ename("guide")], e, h)
            assert measured == (None if hidden else 0.0), (state, measured)
            recovered = ev.invoke("cpg-off", [], e, h)
            assert recovered == (None if hidden else 0.0), (state, recovered)
            if hidden:
                assert geometry == [], (state, gui, geometry)
                if state != "invisible":
                    assert selections == [], (state, gui, selections)
            else:
                assert geometry, (state, gui)
            assert not o.created and not o.edmods


    # Mixed lists must not become an all-layer scan when hidden members drop.
    # Force stale captured membership too: native capture alone is not the gate.
    d = Drawing()
    d.add("g", "LINE", "DONG", (100.0, 0.0, 100.0, 100.0))
    d.add("s", "TEXT", "LYTRINH", (99.0, 98.0, 101.0, 100.0),
          text="Km35+0.00", text_x=100.0)
    d.add("k", "MTEXT", "TEXTK", (95.0, 88.0, 97.0, 90.0), text="TK", text_x=96.0)
    d.add("a", "LWPOLYLINE", "KL", (95.0, 95.0, 105.0, 100.0), closed=True, area=50.0)
    assert register_guide(d, "g", "s", tk=False)
    hidden_names = []
    for state in ("off", "frozen", "invisible"):
        for name, ent in list(d.ents.items()):
            if name not in ("g", "s", "k", "a"):
                continue
            dup = state + name
            d.ents[dup] = copy.deepcopy(ent)
            d.ents[dup]["lay"] = state + ent["lay"]
            d.ents[dup]["pairs"] = [(c, state + v if c == 8 else d.handle() if c == 5 else v)
                                    for c, v in d.ents[dup]["pairs"]]
            if state == "invisible":
                d.ents[dup]["pairs"].append((60, 1))
            else:
                d.lay_state[d.ents[dup]["lay"]] = state
            if name == "a":
                d.area[dup] = 999.0
            hidden_names.append(dup)
    # Current native color/flag combinations, including both hidden+locked.
    d.lay_state["DONG"] = "locked"
    h, e, o = drawing_host(d)
    e.update({"*gui-rows*": [("Lý trình", Ename("s")), ("Dóng TK", Ename("g")),
                            ("Text TK", Ename("k"))],
              "*gui-lay*": [("Lý trình", "LYTRINH,offLYTRINH,frozenLYTRINH,invisibleLYTRINH"),
                            ("Dóng TK", "DONG,offDONG,frozenDONG,invisibleDONG"),
                            ("Text TK", "TEXTK,offTEXTK,frozenTEXTK,invisibleTEXTK")],
              "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0})
    reads, selections = [], []
    base_catch, base_ssget = e["vl-catch-all-apply"], e["ssget"]

    def catch(fn, args=None):
        if fn == "bc-ent-box" or fn.startswith("vlax-curve-"):
            reads.append((fn, args[0]))
        return base_catch(fn, args)

    def select(mode, *args):
        got = base_ssget(mode, *args)
        if mode == "X":
            selections.extend(got or [])
        return got

    for name in ("tb-segs", "kg-text-x", "tb-heavyverts"):
        h["audit-" + name] = h.pop(name)
        e[name] = lambda en, name=name: (
            reads.append((name, en)), ev.invoke("audit-" + name, [en], e, h))[1]
    e.update({"vl-catch-all-apply": catch, "ssget": select})
    h["cp-gui-lay-of"] = ev.read_form(load_source()("cp-gui-lay-of"))
    for gui in (None, True):
        e.update({"*gui-from*": gui, "*gui-zone*": [Ename(n) for n in d.ents]})
        recs = ev.invoke("bc-records", [["offDONG", "DONG", "frozenDONG", "invisibleDONG"]], e, h)
        assert [r[0] for r in recs] == ["g"], recs
        assert ev.invoke("bc-records", [None], e, h) is None
        assert ev.invoke("bc-records", [["missing"]], e, h) is None
        evidence = ev.invoke("cp-st-ev", [None, ["LYTRINH", "offLYTRINH", "invisibleLYTRINH"]], e, h)
        assert [r[0] for r in evidence[6]] == ["s"], evidence
        assert [r[1][0] for r in evidence[5]] == ["k"], evidence
        assert ev.invoke("cp-curve-segs", [None], e, h) is None
        for name in hidden_names:
            en = Ename(name)
            assert ev.invoke("cp-curve-segs", [en], e, h) is None
            o.picks = [[en, [0.0, 0.0]]]
            assert ev.invoke("cpg-pick", ["sample", name.endswith(("s", "k"))], e, h) is None
            if name.endswith("g"):
                assert ev.invoke("cpg-dong-x", [en], e, h) is None
                assert ev.invoke("cpg-tk-offset", [Ename("k"), en], e, h) is None
                assert not e["cp-reg-one"](en, Ename("s"))
            if name.endswith("s"):
                assert ev.invoke("cpg-offset", [en, Ename("g")], e, h) is None
                assert not e["cp-reg-one"](Ename("g"), en)
            if name.endswith("a"):
                record = [en, *d.ents[name]["box"]]
                assert ev.invoke("cp-role-items", [None, [d.ents[name]["lay"]], [record]], e, h) is None
                assert ev.invoke("kb-src-segs", [record], e, h) is None
                assert not e["cp-k98-ok"](record)
        # KL columns stay exactly as requested; hidden areas cannot contaminate totals.
        ev.invoke("cpg-export", [["LYTRINH", "offLYTRINH", "invisibleLYTRINH"],
                                  ["KL", "offKL", "frozenKL", "invisibleKL"], None, 20.0], e, h)
        assert o.lines[-1].split(",") == ["Km35+0.00", "35000.000", "50.000", "", "", ""], o.lines
        assert not any(str(en) in hidden_names for _, en in reads), reads
        assert not any(str(en).startswith(("off", "frozen")) for en in selections), selections
    assert not o.created and not o.edmods
    # A source/owned-output distinction: nil/dead anchors must not start a DB walk.
    for name in ("bc-hit-lays", "bc-loop-box"):
        h[name] = ev.read_form(load_source()(name))
        for anchor in (None, Ename("deleted")):
            args = [anchor] if name == "bc-hit-lays" else [anchor, [0.0, 0.0]]
            assert ev.invoke(name, args, e, h) is None
    # Flag/color neighbors: lock alone is readable; off+lock and freeze+lock are not.
    for flags, color, want in ((0, 7, True), (4, 7, True), (4, -7, False),
                               (5, 7, False), (0, -7, False), (1, 7, False),
                               (2, 7, True)):
        pe = dict(e, tblsearch=lambda *_args, f=flags, c=color: [(70, f), (62, c)])
        assert ev.truth(ev.invoke("cp-lay-visible-p", ["probe"], pe, h)) == want


def case_marker_candidate_scan():
    """Keep exact V2 results without asking native ssget to inspect XDATA."""
    d = Drawing()
    h, e, _ = drawing_host(d)
    registered = (
        ("top", "TOP", "A1", 100.0, "H566_lytrinh"),
        ("bottom", "BOTTOM", "A1", 100.0, "H566_DONG"),
        ("tag", "TAG", "A1", 100.0, "H566_lytrinh"),
        ("guide", "GUIDE", "A1", 100.0, "H566_DONG"),
        ("oldtop", "TOP", "A2", 300.0, "H566_DONG"),
        ("oldbottom", "BOTTOM", "A2", 300.0, "H566_DONG"),
    )
    expected_records = [
        [stag + "|B1", role, Ename(name), stag, "B1", "DONG", "LYTRINH", stag,
         [x, 50.0, 12.5], [x, 0.0, -2.5], x]
        for name, role, stag, x, _layer in registered
    ]
    for name, role, stag, x, layer in registered:
        typ = "TEXT" if role == "TAG" else "LINE" if role == "GUIDE" else "SOLID"
        d.add(name, typ, layer, (x, 0.0, x, 50.0))
        d.ents[name]["pairs"].extend(ev.invoke(
            "cp-reg-xdata", [role, stag, "B1", "DONG", "LYTRINH", stag,
                             [x, 50.0, 12.5], [x, 0.0, -2.5], x], e, h))
    d.add("excluded-trace", "TRACE", "H566_lytrinh", (0.0, 0.0, 1.0, 1.0))
    for typ in ("TEXT", "SOLID", "LINE"):
        d.add("plain-" + typ, typ, "H566_lytrinh", (0.0, 0.0, 1.0, 1.0))
    for name, app in (
        ("foreign-app", ["OTHER", (1000, "V2")]),
        ("legacy", ["H566REG", (1000, "TK")]),
        ("malformed", ["H566REG", (1000, "V2")]),
    ):
        d.add(name, "SOLID", "H566_DONG", (0.0, 0.0, 1.0, 1.0))
        d.ents[name]["pairs"].append((-3, app))
    noise = ["OTHER", *copy.deepcopy(d.ents["top"]["pairs"][-1][1][1:])]
    d.ents["top"]["pairs"].insert(3, (-3, copy.deepcopy(noise)))
    d.ents["bottom"]["pairs"].append((-3, copy.deepcopy(noise)))
    d.ents["foreign-app"]["pairs"][-1] = (-3, copy.deepcopy(noise))
    d.ents["foreign-layer"] = copy.deepcopy(d.ents["top"])
    d.ents["foreign-layer"]["lay"] = "FOREIGN"
    d.ents["foreign-layer"]["pairs"] = [
        (8, "FOREIGN") if p[0] == 8 else p for p in d.ents["foreign-layer"]["pairs"]]
    before = copy.deepcopy(d.ents)
    for state in ("off", "frozen"):
        d.lay_state["H566_DONG"] = state
        h, e, out = drawing_host(d)
        select = e["ssget"]
        # Independent complete-record oracle; a read failure now aborts rather
        # than using the former native-reader fallback.
        native_entget = e["entget"]
        expected = expected_records
        assert ev.invoke("cp-reg-marks", [], e, h) == expected
        out.xdata_modes.clear()
        out.xdata_modes.update({"top": "wrapped", "bottom": "trace-class",
                                "plain-TEXT": "wrapped"})
        all_apps = next(p for p in native_entget(Ename("top"), ["*"]) if p[0] == -3)
        assert [app[0] for app in all_apps[1:]] == ["OTHER", "H566REG"], all_apps

        class Pickset:
            def __init__(self, names):
                self.names = names

        def members(selection):
            return selection.names if isinstance(selection, Pickset) else selection

        def candidates(mode, flt):
            assert mode == "X" and dict(flt) == {0: "TEXT,SOLID,LINE,CIRCLE", 8: "H566_*"}, \
                "marker candidates must not use a native XDATA predicate"
            names = select(mode, flt)
            return Pickset(names) if names else None

        def fixed_field_reader(*_args):
            raise AssertionError("bulk marker decoding must not call the fixed-field helper")

        h.pop("cp-reg-fld", None)
        e["cp-reg-fld"] = fixed_field_reader
        e["ssget"] = candidates
        out.vars["MILLISECS"] = 1000
        base_entget, base_length = e["entget"], e["sslength"]
        base_getxdata = e["vla-getxdata"]
        base_name, base_names = e["ssname"], e["ssnamex"]
        length_calls = [0]
        name_calls = {"bulk": 0, "indexed": 0}
        name_mode = ["good"]

        def timed_entget(name, *apps):
            assert apps == (["H566REG"],), "read only the app needed for marker validation"
            out.vars["MILLISECS"] += 25
            return base_entget(name, *apps)

        def timed_getxdata(name, app):
            # Attribution only: charge the same fake cost as entget, not a benchmark.
            out.vars["MILLISECS"] += 25
            return base_getxdata(name, app)

        def counted_length(selection):
            length_calls[0] += 1
            return base_length(members(selection))

        def indexed_name(selection, index):
            name_calls["indexed"] += 1
            return base_name(members(selection), index)

        def bulk_names(selection):
            name_calls["bulk"] += 1
            out.vars["MILLISECS"] += 75
            if name_mode[0] == "error":
                raise RuntimeError("synthetic ssnamex failure")
            if name_mode[0] == "bad-type":
                return 7
            rows = base_names(members(selection))
            if name_mode[0] == "partial":
                rows = rows[1:]
            if name_mode[0] == "bad-entry":
                rows[0] = [0, "not-an-ename", 0]
            if name_mode[0] == "polygon":
                rows = [[-1, [0.0, 0.0]], *rows]
            return rows

        e.update({"entget": timed_entget, "sslength": counted_length,
                  "vla-getxdata": timed_getxdata,
                  "ssname": indexed_name, "ssnamex": bulk_names})
        ops = host_ops(e, h)
        assert ev.invoke("cp-reg-marks", [], e, h) == expected
        e.update({"*gui-from*": True, "*gui-zone*": [Ename("top")]})
        ops.update(dict.fromkeys(ops, 0))
        out.notes.clear()
        length_calls[0] = 0
        name_calls.update(bulk=0, indexed=0)
        out.com_reads.clear()
        assert ev.invoke("cp-reg-cens", [[[90.0, -5.0], [110.0, 55.0]],
                                         ["LYTRINH"]], e, h) == [[100.0, 50.0]]
        assert ops["ssget_x"] == 1 and ops["entget"] == 0 and ops["bbox"] == 0, ops
        assert sum(api == "GetXData" for api, _ in out.com_reads) == 12, out.com_reads
        assert {name for _, name in out.com_reads} == set(d.ents) - {"foreign-layer", "excluded-trace"}
        assert length_calls[0] == 1, ("repeated native selection-length lookup", length_calls)
        assert name_calls == {"bulk": 1, "indexed": 0}, name_calls
        for label in ("chon-marker-theo-layer (12)", "lay-ten-marker: 0.075s",
                      "lay-XDATA-tho [GetXData]: 0.300s",
                      "giai-ma-XDATA-marker (6): 0.000s",
                      "ghep-cap-va-zone (1)", "chieu-tam-da-dang-ky"):
            assert any(label in str(note) for note in out.notes), (label, out.notes)
        assert d.ents == before and not out.created and not out.edmods
        # A duplicate outside the captured zone still invalidates its key.
        d.ents["duplicate"] = copy.deepcopy(d.ents["top"])
        d.ents["duplicate"]["box"] = (1000.0, 1000.0, 1001.0, 1001.0)
        assert ev.invoke("cp-reg-cens", [[[90.0, -5.0], [110.0, 55.0]],
                                         ["LYTRINH"]], e, h) is None
        d.ents.pop("duplicate")
        for mode in ("error", "bad-type", "partial", "bad-entry", "polygon"):
            name_mode[0] = mode
            name_calls.update(bulk=0, indexed=0)
            ops.update(dict.fromkeys(ops, 0))
            out.notes.clear()
            assert ev.invoke("cp-reg-marks", [], e, h) == expected, mode
            fallback = mode != "polygon"
            assert name_calls == {"bulk": 1, "indexed": 12 if fallback else 0}, \
                (mode, name_calls)
            assert any("ssnamex-fallback" in str(note) for note in out.notes) == fallback
            assert ops["entget"] == ops["bbox"] == 0, (mode, ops)
            assert d.ents == before and not out.created and not out.edmods
        name_mode[0] = "good"
        for mode in ("error", "bad-length", "wrong-app", "wrong-header", "bad-code", "bad-array",
                     "conversion-error", "property-error", "unknown-class", "bad-layer"):
            out.xdata_modes["bottom"] = mode
            ops.update(dict.fromkeys(ops, 0))
            out.notes.clear()
            out.com_reads.clear()
            try:
                ev.invoke("cp-reg-marks", [], e, h)
            except RuntimeError as exc:
                assert str(exc) == "H566 stopped", (mode, exc)
            else:
                raise AssertionError((mode, "unreadable marker was silently omitted"))
            assert ops["entget"] == ops["bbox"] == 0, (mode, ops)
            assert any("hủy toàn bộ lượt đọc" in str(note) for note in out.notes), out.notes
            assert d.ents == before and not out.created and not out.edmods
        out.xdata_modes.pop("bottom")
        # A failed COM read must not hide a global duplicate outside the zone.
        d.ents["duplicate"] = copy.deepcopy(d.ents["top"])
        d.ents["duplicate"]["box"] = (1000.0, 1000.0, 1001.0, 1001.0)
        out.xdata_modes["duplicate"] = "error"
        try:
            ev.invoke("cp-reg-cens", [[[90.0, -5.0], [110.0, 55.0]], ["LYTRINH"]], e, h)
        except RuntimeError as exc:
            assert str(exc) == "H566 stopped"
        else:
            raise AssertionError("an unreadable remote duplicate must abort the whole scan")
        d.ents.pop("duplicate")
        assert d.ents == before and not out.created and not out.edmods


def case_registration_circle():
    """The shared GUI radius draws a circle at the durable original upper end."""
    site = Drawing()
    site.add("s", "TEXT", "LYTRINH", (-0.6, 98.0, 0.6, 100.0),
             text="Km35+700.00", text_x=0.0)
    site.add("g", "LINE", "DONG", (0.0, 0.0, 0.0, 90.0))
    add_tk_sample(site, "g")
    for name, typ in (("proxy", "ACAD_PROXY_ENTITY"), ("fill", "HATCH"),
                      ("stroke", "LINE"), ("text", "TEXT")):
        site.add(name, typ, "KHUNG", (-5.0, 85.0, 5.0, 95.0),
                 text="X" if typ == "TEXT" else None)
    before = copy.deepcopy(site.ents)
    h, e, out = drawing_host(site)
    for fn in ("cp-reg-tag-boxes", "cp-reg-blocker"):
        h.pop(fn)
        e[fn] = lambda *args: (_ for _ in ()).throw(AssertionError("obsolete registration clearance"))
    catch = e["vl-catch-all-apply"]

    def no_obstacle_box(fn, args=None):
        if fn == "bc-ent-box" and (args[0] in ("proxy", "fill", "stroke", "text")
                                      or args[0] in out.created):
            raise AssertionError("registration prepared an obstacle/marker bbox")
        return catch(fn, args)

    e["vl-catch-all-apply"] = no_obstacle_box
    assert e["*cpdg-rad*"] is None, "empty host must not supply a radius"
    out.reals = [3.125]
    assert e["gui-field-pick"]("Bán kính")
    assert e["*cpdg-rad*"] == 3.125
    e.update({"*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                            ("Text TK", "TEXTK")],
              "*gui-rows*": [("Lý trình", Ename("s")), ("Dóng TK", Ename("g")),
                             ("Text TK", Ename("tk:g"))],
              "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0})
    out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 37,
                     "CMDECHO": 1, "MILLISECS": 1000})
    h.pop("cp-cmd")

    def undo(args):
        if args[0] == "_.UNDO":
            assert args in (["_.UNDO", "_Begin"], ["_.UNDO", "_End"]), args
            out.vars["UNDOCTL"] = 9 if args[1] == "_Begin" else 1
        out.commands.append(args)
        return True

    e["cp-cmd"] = undo
    h["h566-op-giuak98"] = ev.read_form(without_defun(load_source()("h566-op-giuak98"), "*error*"))
    e["h566-op-giuak98"] = lambda: run_body("h566-op-giuak98", e, h)
    out.points, out.corners = [[-10.0, -10.0]], [[10.0, 110.0]]
    e["gui-op"]("giuak98")
    kinds = [site.ents[n]["typ"] for n in out.created]
    assert kinds == ["SOLID", "SOLID", "CIRCLE"], kinds
    circle = site.ents[out.created[-1]]
    assert circle["lay"] == "H566_vongtron", circle
    fields = {p[0]: e["cdr"](p) for p in circle["pairs"]}
    assert fields[10] == [0.0, 90.0, 0.0] and fields[40] == 3.125, fields
    assert circle["box"] == (-3.125, 86.875, 3.125, 93.125)
    assert {site.ents[n]["lay"] for n in out.created[:2]} == {"H566_lytrinh"}
    assert all(site.ents[n] == ent for n, ent in before.items())
    fresh_h, fresh_e, fresh_out = drawing_host(site)
    rows = ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h)
    assert rows and rows[0][0] == [0.0, 90.0] and rows[0][3] == 0.0, rows
    assert not any(api in ("TextString", "Height", "StartPoint") and n == out.created[-1]
                   for api, n in fresh_out.com_reads)


def case_registration_failure_cleanup():
    """Partial creation, nil and raised host failures preserve the previous set."""
    for previous in (False, True):
        for failed in (2, 1, 3):
            modes = ["raise", "nil", "read-back"]
            if failed == 3:
                modes += ["center-error", "radius-error", "center-value", "radius-value",
                          "wrong-layer", "wrong-role", "wrong-payload"]
            for mode in modes:
                site = Drawing()
                site.add("g", "LINE", "DONG", (0.0, 0.0, 0.0, 90.0))
                site.add("s", "TEXT", "LYTRINH", (-0.6, 98.0, 0.6, 100.0),
                         text="Km35+700.00", text_x=0.0)
                if previous:
                    assert register_guide(site, "g", "s", tk=False)
                before = copy.deepcopy(site.ents)
                h, e, out = drawing_host(site)
                e["*cpdg-rad*"] = 6.25
                base_make = e["entmake"]
                attempts = []

                def fail(pairs):
                    if any(p[0] == 0 and p[1] in ("SOLID", "CIRCLE") for p in pairs):
                        attempts.append(True)
                        if len(attempts) == failed:
                            if mode == "raise":
                                raise RuntimeError("synthetic Escape")
                            if mode == "nil":
                                return None
                            result = base_make(pairs)
                            name = out.created[-1]
                            ent = site.ents[name]
                            if mode == "read-back":
                                out.xdata_modes[name] = "error"
                            elif mode in ("center-error", "radius-error"):
                                ent["property_error"] = "Center" if mode.startswith("center") else "Radius"
                            elif mode in ("center-value", "radius-value", "wrong-layer"):
                                code, value = {"center-value": (10, [1.0, 90.0, 0.0]),
                                               "radius-value": (40, 99.0),
                                               "wrong-layer": (8, "H566_lytrinh")}[mode]
                                ent["pairs"] = [(code, value) if p[0] == code else p
                                                for p in ent["pairs"]]
                                if mode == "wrong-layer":
                                    ent["lay"] = value
                            elif mode in ("wrong-role", "wrong-payload"):
                                app = next(p[1] for p in ent["pairs"] if p[0] == -3)
                                app[2 if mode == "wrong-role" else 6] = (1000, "corrupt")
                            return result
                    return base_make(pairs)

                e["entmake"] = fail
                try:
                    assert not e["cp-reg-one"](Ename("g"), Ename("s"))
                except RuntimeError:
                    pass  # Cancellation may propagate, but only after owned cleanup.
                assert not out.created and site.ents == before, (previous, failed, mode, out.created)


def case_registration_radius_and_ownership():
    """Input validation precedes mutation; spaces and protected ownership stay exact."""
    def fixture():
        site = Drawing()
        site.add("g", "LINE", "DONG", (0.0, 0.0, 0.0, 90.0))
        site.add("s", "TEXT", "LYTRINH", (-0.6, 98.0, 0.6, 100.0),
                 text="Km35+700.00", text_x=0.0)
        return site

    for radius in (None, 0.0, -1.0, "3.125", float("nan"), float("inf"), -float("inf")):
        site = fixture()
        assert register_guide(site, "g", "s", tk=False)
        before = copy.deepcopy(site.ents)
        h, e, out = drawing_host(site)
        e["*cpdg-rad*"] = radius
        layers = out.layers.copy()
        assert not e["cp-reg-one"](Ename("g"), Ename("s")), radius
        assert not out.created and not out.appids and out.layers == layers and site.ents == before
        out.reals = [radius]
        e["*cpdg-rad*"] = 3.125
        assert not e["gui-field-pick"]("Bán kính"), radius
        assert e["*cpdg-rad*"] == 3.125
        assert not ev.invoke("gui-snap-ok", [[["cpg-rad", radius]]], e, h) or radius is None
        h["h566-op-giuak98"] = ev.read_form(without_defun(load_source()("h566-op-giuak98"), "*error*"))
        e.update({"*cpdg-rad*": radius, "*gui-from*": True,
                  "*gui-lay*": [("Dóng TK", "DONG")]})
        out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 37, "CMDECHO": 1})
        run_body("h566-op-giuak98", e, h)
        assert not out.commands and not out.appids and not out.created and site.ents == before
        assert out.vars["OSMODE"] == 37 and out.vars["CMDECHO"] == 1
    for radius in (1e-300, 3.125):
        site = fixture()
        h, e, out = drawing_host(site)
        out.reals = [radius]
        assert e["gui-field-pick"]("Bán kính")
        assert e["cp-reg-one"](Ename("g"), Ename("s"))
        circle = site.ents[out.created[-1]]
        assert next(e["cdr"](p) for p in circle["pairs"] if p[0] == 40) == radius
        out.reals = [None, RuntimeError("Escape")]
        for _ in range(2):
            assert not e["gui-field-pick"]("Bán kính")
            assert e["*cpdg-rad*"] == radius

    # New output, its owning space, and existing retirement targets must be safe.
    for mode in ("source-owner", "source-paper", "active-paper", "old-owner",
                 "duplicate-remote", "old-locked", "old-frozen",
                 "circle-locked", "circle-frozen", "dot-locked", "dot-frozen",
                 "circle-unavailable", "dot-unavailable"):
        site = fixture()
        assert register_guide(site, "g", "s", tk=False)
        old = [n for n, ent in site.ents.items() if ent["lay"].startswith("H566_")]
        if mode == "source-owner":
            site.ents["s"]["owner"] = "OtherModelBlock"
        if mode == "source-paper":
            for n in ("s", "g"):
                site.ents[n]["pairs"].append((410, "Layout2"))
        if mode == "old-owner":
            site.ents[old[-1]]["owner"] = "OtherModelBlock"
        if mode == "duplicate-remote":
            site.ents["remote"] = copy.deepcopy(site.ents[old[0]])
            site.ents["remote"]["owner"] = "OtherModelBlock"
            site.ents["remote"]["box"] = (1000.0, 1000.0, 1001.0, 1001.0)
        if mode.startswith("old-") and mode.split("-")[1] in ("locked", "frozen"):
            # Previously accepted legacy output on a protected source-specific layer.
            n = old[0]
            site.ents[n]["lay"] = "H566_DONG"
            site.ents[n]["pairs"] = [(8, "H566_DONG") if p[0] == 8 else p
                                          for p in site.ents[n]["pairs"]]
            site.lay_state["H566_DONG"] = mode.split("-")[1]
        elif mode.startswith(("circle-", "dot-")):
            layer = "H566_vongtron" if mode.startswith("circle-") else "H566_lytrinh"
            site.lay_state[layer] = mode.split("-")[1]
        before = copy.deepcopy(site.ents)
        h, e, out = drawing_host(site)
        e["*cpdg-rad*"] = 6.25
        if mode == "active-paper":
            out.vars.update({"CTAB": "Layout2", "CVPORT": 1})
        if mode.endswith("-unavailable"):
            unavailable = "H566_vongtron" if mode.startswith("circle-") else "H566_lytrinh"
            base_search, base_make = e["tblsearch"], e["entmake"]
            e["tblsearch"] = lambda table, name: (None if table == "LAYER" and name == unavailable
                                                 else base_search(table, name))
            e["entmake"] = lambda pairs: (None if (0, "LAYER") in pairs and (2, unavailable) in pairs
                                          else base_make(pairs))
        assert not e["cp-reg-one"](Ename("g"), Ename("s")), mode
        assert not out.created and site.ents == before, mode


def case_registration_persistence():
    """Legacy/new TAGs, optional TAG, exact identity and replacement survive reload."""
    for legacy_layer in (None, "H566_DONG", "H566_lytrinh"):
        site = Drawing()
        site.add("g", "LINE", "DONG", (0.0, 0.0, 2.0, 90.0))
        # Reverse endpoint order: the saved upper endpoint, not axis/midpoint, wins.
        site.ents["g"]["pairs"] = [(10, [2.0, 90.0, 0.0]) if p[0] == 10 else
                                      (11, [0.0, 0.0, 0.0]) if p[0] == 11 else p
                                      for p in site.ents["g"]["pairs"]]
        for n in ("s", "other"):
            site.add(n, "TEXT", "LYTRINH", (-0.6, 98.0, 0.6, 100.0),
                     text="Km35+700.00" if n == "s" else "Km35+701.00", text_x=0.0)
            assert register_guide(site, "g", n, tk=False)
        site.add("engineering", "CIRCLE", "DESIGN", (-1.0, 89.0, 1.0, 91.0), closed=True, area=7.0)
        site.add("unowned-circle", "CIRCLE", "H566_vongtron", (-1.0, 89.0, 1.0, 91.0))
        site.add("unowned-text", "TEXT", "H566_lytrinh", (-1.0, 89.0, 1.0, 91.0), text="H566")
        h, e, out = drawing_host(site)
        marks = ev.invoke("cp-reg-marks", [], e, h)
        # Resolve by original station handle, never proximity or displayed text.
        shandle = next(p[1] for p in site.ents["s"]["pairs"] if p[0] == 5)
        owned = [m for m in marks if m[3] == shandle]
        tag = str(next(m[2] for m in owned if m[1] == "TAG"))
        if legacy_layer:
            ent = site.ents[tag]
            ent.update(typ="TEXT", lay=legacy_layer)
            ent["pairs"] = [(0, "TEXT") if p[0] == 0 else (8, legacy_layer) if p[0] == 8 else p
                            for p in ent["pairs"]]
            ent["pairs"].append((1, "H566"))
        fresh_h, fresh_e, fresh_out = drawing_host(site)
        assert fresh_e["*cpdg-rad*"] is None
        rows = ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h)
        assert len(rows) == 2 and all(r[0] == [2.0, 90.0] for r in rows), rows
        assert all(r[3] != 2.0 for r in rows), "center must not be projected onto the calibrated axis"
        for hidden in ("off", "frozen"):
            site.lay_state.update({"DONG": hidden, "LYTRINH": hidden, "H566_vongtron": hidden})
            assert ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h) == rows
        site.lay_state.clear()
        # Missing TAG remains a valid endpoint pair; a duplicate or missing dot does not.
        saved = site.ents.pop(tag)
        assert len(ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h)) == 2
        site.ents[tag] = saved
        top = str(next(m[2] for m in owned if m[1] == "TOP"))
        # The pure decoder also serves data-only work-count checks. Real
        # consumers independently require each present role's live OwnerID.
        for marker in owned:
            en = str(marker[2])
            site.ents[en]["owner"] = "OtherModelBlock"
            assert len(ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h)) == 1
            site.ents[en].pop("owner")
        assert ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h) == rows
        site.ents["remote-duplicate"] = copy.deepcopy(site.ents[top])
        site.ents["remote-duplicate"]["box"] = (1000.0, 1000.0, 1001.0, 1001.0)
        assert len(ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h)) == 1
        site.ents.pop("remote-duplicate")
        dot = site.ents.pop(top)
        assert len(ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h)) == 1
        site.ents[top] = dot
        protected = {n: copy.deepcopy(ent) for n, ent in site.ents.items()
                     if n not in {str(m[2]) for m in owned} and n != "g"}
        # Changed endpoints and shared radius replace only the key, including legacy TAG.
        site.ents["g"]["pairs"] = [(10, [2.0, 95.0, 0.0]) if p[0] == 10 else p
                                      for p in site.ents["g"]["pairs"]]
        site.ents["g"]["box"] = (0.0, 0.0, 2.0, 95.0)
        for radius in (6.25, 9.5):
            fresh_h, fresh_e, fresh_out = drawing_host(site)
            fresh_e["*cpdg-rad*"] = radius
            marker_names = {n for n, ent in site.ents.items() if ent["lay"].startswith("H566_")}
            base_catch = fresh_e["vl-catch-all-apply"]

            def no_placement(fn, args=None):
                assert fn not in ("cp-reg-tag-boxes", "cp-reg-blocker"), fn
                if fn == "bc-ent-box":
                    assert args[0] not in marker_names and args[0] not in fresh_out.created, args
                return base_catch(fn, args)

            fresh_e["vl-catch-all-apply"] = no_placement
            assert fresh_e["cp-reg-one"](Ename("g"), Ename("s"))
            now = ev.invoke("cp-reg-marks", [], fresh_e, fresh_h)
            selected = [m for m in now if m[3] == shandle]
            assert len(now) == 6 and len(selected) == 3
            circle = site.ents[str(next(m[2] for m in selected if m[1] == "TAG"))]
            fields = {p[0]: fresh_e["cdr"](p) for p in circle["pairs"]}
            assert circle["typ"] == "CIRCLE" and circle["lay"] == "H566_vongtron"
            assert fields[10] == [2.0, 95.0, 0.0] and fields[40] == radius
            assert all(site.ents[n] == ent for n, ent in protected.items())
        site.ents.pop("g")
        site.ents.pop("s")
        fresh_h, fresh_e, _ = drawing_host(site)
        assert len(ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], fresh_e, fresh_h)) == 2


def case_registration_reads():
    """New dots avoid named-app entget; every read failure still verifies safely."""
    args = ["H566_lytrinh", [100.0, 100.0, 0.0], 0.02,
            "A", "B", "DONG", "LYTRINH", "Km121+380.00",
            [100.0, 100.0, 0.0], [100.0, 0.0, 0.0], 100.0, "TOP"]
    for mode in (None, "wrapped", "error", "wrong-app", "missing-app"):
        site = Drawing()
        h, e, out = drawing_host(site)
        base_read, base_make = e["entget"], e["entmake"]
        reads = []
        out.xdata_modes["new1"] = mode

        def read(en, *apps):
            reads.append((en, apps))
            return base_read(en, *apps)

        def make(pairs):
            if mode == "missing-app":
                pairs = [p for p in pairs if p[0] != -3]
            return base_make(pairs)

        e.update({"entget": read, "entmake": make})
        got = ev.invoke("cp-reg-dot", args, e, h)
        assert bool(got) == (mode in (None, "wrapped")), (mode, got)
        assert not reads, (mode, reads)
        assert out.com_reads[0] == ("GetXData", Ename("new1")), out.com_reads
        assert bool(out.created) == bool(got), (mode, out.created)


def case_registration_clearance_reads():
    """Standalone obstacles stay conservative; registration never consults them."""
    for kind in ("straight", "curved", "filled", "decode-error"):
        site = Drawing()
        site.add("obstacle", "HATCH" if kind == "filled" else "LWPOLYLINE",
                 "Diachat TN", (100.0, 100.0, 500.0, 500.0))
        site.ents["obstacle"]["pairs"].extend([(10, [100.0, 100.0]),
                                                  (10, [200.0, 200.0])])
        if kind == "curved":
            site.ents["obstacle"]["pairs"].insert(4, (42, 0.5))
        before = copy.deepcopy(site.ents)
        h, e, out = drawing_host(site)
        if kind == "decode-error":
            h.pop("tb-segs")
            e["tb-segs"] = lambda en: (_ for _ in ()).throw(RuntimeError("decode"))
        item = [Ename("obstacle"), 100.0, 100.0, 500.0, 500.0]
        assert e["cp-reg-obst-p"](item, [None, 101.0, 101.0, 103.0, 102.0], 0.25)
        h.pop("cp-reg-blocker")
        e["cp-reg-blocker"] = lambda *args: (_ for _ in ()).throw(AssertionError("obsolete placement"))
        args = ["H566_vongtron", [100.0, 100.0, 0.0], 1.0,
                "A", "B", "DONG", "LYTRINH", "Km121+380.00",
                [100.0, 0.0, 0.0], 100.0]
        assert ev.invoke("cp-reg-tag-put", args, e, h)
        assert len(out.created) == 1 and site.ents[out.created[0]]["typ"] == "CIRCLE"
        assert all(site.ents[n] == ent for n, ent in before.items())


def case_registration_proxy_evidence():
    """Unknown proxy geometry blocks standalone clearance, never registration."""
    site = Drawing()
    site.add("proxy", "ACAD_PROXY_ENTITY", "8", (100.0, 100.0, 118.0, 500.0))
    site.ents["proxy"]["object_name"] = "AcDbZombieEntity"
    h, e, _ = drawing_host(site)
    item = [Ename("proxy"), *site.ents["proxy"]["box"]]
    for delta, blocked in ((-1e-7, True), (0.0, True), (1e-7, False)):
        box = [None, 118.25 + delta, 101.0, 119.0, 102.0]
        assert bool(e["cp-reg-obst-p"](item, box, 0.25)) == blocked


def case_lt_gui_quad_coords():
    """Tính KL > Quét X/cao độ: the real button writes a read-only report.

    The upper pair is chosen from the actual upper edge (each left/right side's
    higher endpoint), not the two largest Y values. x = X - registered axis X
    and H = Text TK + Y - registered upper Y, with one metre per drawing unit.
    """
    body = load_source()
    raw = (ROOT / "autolisp" / "hoang_566.dcl").read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and raw.count(b"\xef\xbb\xbf") == 1
    assert raw.count(b"\n") == raw.count(b"\r\n"), "DCL CRLF only"
    text = raw[3:].decode("utf-8")
    lt_block = text.split("lt_gui : dialog")[1].split("layers_gui : dialog")[0]
    assert 'key = "op_quad_coords"' in lt_block, lt_block
    assert 'label = "Quét X/cao độ"' in lt_block, lt_block
    actions = body("lt-gui-actions")
    assert 'action_tile "op_quad_coords"' in actions, actions
    assert '"quad"' in actions.replace('\\"', '"'), actions
    assert "lt-gui-quad-run" in body("c:H566")

    def handle_of(drawing, name):
        return next(v for code, v in drawing.ents[name]["pairs"] if code == 5)

    def add_quad(drawing, name, layer, points, closed=True, bulge=None, **extra):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        drawing.add(name, "LWPOLYLINE", layer,
                    (min(xs), min(ys), max(xs), max(ys)), closed=closed, area=100.0)
        pairs = drawing.ents[name]["pairs"]
        pairs.extend((10, [float(x), float(y)]) for x, y in points)
        if bulge is not None:
            at = next(i for i, pair in enumerate(pairs) if pair[0] == 10)
            pairs.insert(at + 1, (42, bulge))
        drawing.ents[name].update(extra)

    # Two rows in one X column (0) plus a third section in another column.
    # The two same-X TK labels are what the local row band must separate.
    d = Drawing()
    for name, text_value, x, y in (
        ("s0", "Km35+0.00", 0.0, 100.0),
        ("s1", "Km35+040.00", 0.0, 40.0),
        ("s2", "Km35+100.00", 100.0, 100.0),
        ("s3", "Km35+200.00", 200.0, 100.0),
        ("s4", "Km35+300.00", 300.0, 100.0),
        ("s5", "Km35+400.00", 400.0, 100.0),
    ):
        d.add(name, "TEXT", "LYTRINH", (x - 0.6, y - 1.0, x + 0.6, y + 1.0),
              text=text_value, text_x=x)
    d.add("g0", "LINE", "DONG", (0.0, 60.0, 0.0, 100.0))
    d.add("g1", "LINE", "DONG", (0.0, -60.0, 0.0, -20.0))
    d.add("g2", "LINE", "DONG", (100.0, 60.0, 100.0, 100.0))
    d.add("g3", "LINE", "DONG", (200.0, 60.0, 200.0, 100.0))
    d.add("g4", "LINE", "DONG", (300.0, 60.0, 300.0, 100.0))
    d.add("g5", "LINE", "DONG", (400.0, 60.0, 400.0, 100.0))
    d.add("tk0", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0), text="12.500", text_x=0.0)
    d.add("tk1", "TEXT", "TEXTK", (-0.6, -31.0, 0.6, -29.0), text="-3.25", text_x=0.0)
    d.add("tk2", "TEXT", "TEXTK", (99.4, 89.0, 100.6, 91.0), text="0,75", text_x=100.0)
    # q0: rectangular upper edge at Htim 12.5; left x exactly on the axis.
    add_quad(d, "q0", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    # q1: zero elevation is valid, not blank.
    add_quad(d, "q1", "KL", [(0.0, -40.0), (0.0, -16.75), (4.0, -16.75), (4.0, -40.0)])
    # q2: sloped top; the two globally largest Y values are both on the left
    # side (120 and 80) while the real upper edge is (96,120)-(104,70).
    add_quad(d, "q2", "KL", [(96.0, 80.0), (96.0, 120.0), (104.0, 70.0), (104.0, 60.0)])
    # q2r: same outline, reversed and rotated start vertex.
    add_quad(d, "q2r", "KL", [(104.0, 60.0), (104.0, 70.0), (96.0, 120.0), (96.0, 80.0)])
    d.lay_state["KL_LOCK"] = "locked"
    add_quad(d, "qlock", "KL_LOCK", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])

    d.add("h1", "HATCH", "KL", (0.0, 80.0, 4.0, 95.0))
    add_quad(d, "o1", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)],
             closed=False)
    add_quad(d, "b1", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)],
             bulge=0.5)
    d.add("f1", "POLYLINE", "KL", (0.0, 80.0, 4.0, 95.0), closed=True)
    d.ents["f1"]["poly_type"] = 1
    add_quad(d, "n5", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0),
                             (2.0, 85.0)])
    # A genuine pentagon whose interior peak (2,100) is higher than both
    # boundary endpoints: the peak is never the left or right vertex.
    add_quad(d, "pent", "KL", [(0.0, 80.0), (0.0, 95.0), (2.0, 100.0),
                               (4.0, 95.0), (4.0, 80.0)])
    add_quad(d, "dup", "KL", [(0.0, 80.0), (0.0, 95.0), (0.0, 95.0), (4.0, 80.0)])
    add_quad(d, "col", "KL", [(0.0, 80.0), (2.0, 90.0), (4.0, 100.0), (6.0, 80.0)])
    add_quad(d, "bow", "KL", [(0.0, 80.0), (10.0, 90.0), (0.0, 90.0), (10.0, 80.0)])
    add_quad(d, "prop", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)],
             property_error="Coordinates")
    add_quad(d, "badname", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    add_quad(d, "q3", "KL", [(196.0, 90.0), (196.0, 95.0), (204.0, 95.0), (204.0, 90.0)])
    add_quad(d, "q4", "KL", [(296.0, 90.0), (296.0, 95.0), (304.0, 95.0), (304.0, 90.0)])
    add_quad(d, "q5", "KL", [(396.0, 90.0), (396.0, 95.0), (404.0, 95.0), (404.0, 90.0)])
    add_quad(d, "hidden", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)],
             hidden=True)
    d.ents["hidden"]["pairs"].append((60, 1))
    d.lay_state["KL_OFF"] = "off"
    d.add("offhatch", "HATCH", "KL_OFF", (0.0, 80.0, 4.0, 95.0))
    # Missing/non-numeric and unequal-Y numeric local TK evidence.
    d.add("tk4a", "TEXT", "TEXTK", (299.4, 88.0, 300.6, 90.0), text="2.0", text_x=300.0)
    d.add("tk4b", "TEXT", "TEXTK", (299.4, 90.0, 300.6, 92.0), text="2.5", text_x=300.0)
    d.add("tk5", "TEXT", "TEXTK", (399.4, 89.0, 400.6, 91.0), text="12 34", text_x=400.0)

    rh, re, _ = drawing_host(d)
    re["*cpdg-tk-off*"] = 0.0
    for guide, station in (("g0", "s0"), ("g1", "s1"), ("g2", "s2"),
                           ("g3", "s3"), ("g4", "s4"), ("g5", "s5")):
        re["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
        assert ev.invoke("cp-reg-one", [Ename(guide), Ename(station)], re, rh), (
            guide, station)
    h, e, out = drawing_host(d)
    e["*cpdg-tk-off*"] = 0.0
    e["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Text TK", "TEXTK"),
                      ("Dóng TK", "DONG")]
    e["*lt-kl*"] = ["KL", "KL_LOCK", "H566_vongtron"]
    e["*cpdg-rad*"] = None
    e["*gui-page*"] = "kl"
    out.xdata_modes["badname"] = "property-error"

    def area_lines(drawing):
        ah, ae, ao = drawing_host(drawing)
        ae["*cpdg-tk-off*"] = 0.0
        ae["*cpdg-off*"] = 0.0
        ae["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Text TK", "TEXTK")]
        ev.invoke("cpg-export",
                  [["LYTRINH"], ["KL", "KL_LOCK"],
                   [[-50.0, -200.0], [450.0, 200.0]], 40.0], ae, ah)
        return ao.lines

    before = copy.deepcopy(d.ents)
    before_area = copy.deepcopy(d.area)
    export_before = area_lines(d)

    out.points = [[-50.0, -200.0]]
    out.corners = [[450.0, 200.0]]
    out.scripts = [["op_quad_coords"], []]
    run_body("c:h566", e, h)

    assert d.ents == before, "the coordinate scan mutated source entities"
    assert d.area == before_area
    assert not out.created and not out.edmods
    assert out.dialog_names == ["lt_gui", "lt_gui"], out.dialog_names
    assert out.closed == 1, out.closed
    assert out.lines[0] == "sep=,", out.lines[0]
    header = next(csv.reader([out.lines[1]]))
    assert header == [
        "Ly trinh", "Layer", "Doi tuong", "X trai (m)", "Cao do trai (m)",
        "X phai (m)", "Cao do phai (m)", "Trang thai", "Text TK", "Htim (m)",
        "Xtim (m)", "Ytim (m)",
    ], header

    rows = {}
    for line in out.lines[2:]:
        cells = next(csv.reader([line]))
        assert len(cells) == 12, cells
        rows[cells[2]] = cells
    assert len(rows) == 19, sorted(rows)

    def expect(name, station, layer, xl, hl, xr, hr, status, tk, hnum, xt, yt):
        cells = rows[handle_of(d, name)]
        got = [cells[0], cells[1]] + cells[3:]
        want = [station, layer, xl, hl, xr, hr, status, tk, hnum, xt, yt]
        assert got == want, (name, got, want)

    tk0 = handle_of(d, "tk0")
    tk1 = handle_of(d, "tk1")
    tk2 = handle_of(d, "tk2")
    expect("q0", "Km35+0.00", "KL", "0.000", "7.500", "4.000", "7.500",
           "OK", tk0, "12.500", "0.000", "100.000")
    expect("qlock", "Km35+0.00", "KL_LOCK", "0.000", "7.500", "4.000", "7.500",
           "OK", tk0, "12.500", "0.000", "100.000")
    expect("q1", "Km35+040.00", "KL", "0.000", "0.000", "4.000", "0.000",
           "OK", tk1, "-3.250", "0.000", "-20.000")
    expect("q2", "Km35+100.00", "KL", "-4.000", "20.750", "4.000", "-29.250",
           "OK", tk2, "0.750", "100.000", "100.000")
    expect("q2r", "Km35+100.00", "KL", "-4.000", "20.750", "4.000", "-29.250",
           "OK", tk2, "0.750", "100.000", "100.000")
    # Pentagons are one supported outline, not a rejected count: the highest
    # vertex on each X boundary wins, whatever the interior peak does.
    expect("pent", "Km35+0.00", "KL", "0.000", "7.500", "4.000", "7.500",
           "OK", tk0, "12.500", "0.000", "100.000")
    expect("n5", "Km35+0.00", "KL", "0.000", "7.500", "4.000", "7.500",
           "OK", tk0, "12.500", "0.000", "100.000")
    # col reduces to a valid triangle; its interior maximum (4,100) is not a
    # boundary endpoint, so both endpoints sit at Y=80.
    expect("col", "Km35+0.00", "KL", "0.000", "-7.500", "6.000", "-7.500",
           "OK", tk0, "12.500", "0.000", "100.000")

    def failed(name, station, reason, xt="", yt="", tk="", hnum=""):
        cells = rows[handle_of(d, name)]
        assert cells[0] == station, (name, cells)
        assert cells[3:7] == ["", "", "", ""], (name, cells)
        assert reason in cells[7], (name, cells[7], reason)
        assert cells[8] == tk, (name, cells)
        assert cells[9] == hnum, (name, cells)
        assert cells[10] == xt and cells[11] == yt, (name, cells)

    for name, reason in (
        ("h1", "không phải"), ("o1", "không đóng"), ("b1", "cung"),
        ("f1", "fit"), ("dup", "trùng"),
        ("bow", "bow-tie"),
        ("prop", "không đọc được"), ("badname", "không đọc được"),
    ):
        failed(name, "Km35+0.00", reason, "0.000", "100.000",
               tk0, "12.500")
    failed("q3", "Km35+200.00", "không có Text TK", "200.000", "100.000")
    expect("q4", "Km35+300.00", "KL", "-4.000", "-2.500", "4.000", "-2.500",
           "OK", handle_of(d, "tk4b"), "2.500", "300.000", "100.000")
    failed("q5", "Km35+400.00", "không phải số", "400.000", "100.000",
           handle_of(d, "tk5"), "")
    for skipped in ("hidden", "offhatch"):
        assert handle_of(d, skipped) not in rows, skipped

    # Existing area export is unchanged by the new scan.
    assert area_lines(d) == export_before

    # Window/registration/radius scope: a radius makes the section circle
    # authoritative, and a valid sibling still reports.
    mini = Drawing()
    mini.add("ms", "TEXT", "LYTRINH", (-0.6, 99.0, 0.6, 101.0),
             text="Km35+0.00", text_x=0.0)
    mini.add("mg", "LINE", "DONG", (0.0, 60.0, 0.0, 100.0))
    mini.add("mtk", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0),
             text="10.0", text_x=0.0)
    add_quad(mini, "near", "KL", [(0.0, 90.0), (0.0, 95.0), (4.0, 95.0), (4.0, 90.0)])
    add_quad(mini, "far", "KL", [(20.0, 80.0), (20.0, 95.0), (24.0, 95.0), (24.0, 80.0)])
    mh, me, _ = drawing_host(mini)
    me["*cpdg-tk-off*"] = 0.0
    me["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
    assert ev.invoke("cp-reg-one", [Ename("mg"), Ename("ms")], me, mh)
    mh, me, mo = drawing_host(mini)
    me.update({"*cpdg-tk-off*": 0.0, "*cpdg-rad*": 10.0,
               "*gui-lay*": [("Lý trình", "LYTRINH"), ("Text TK", "TEXTK")],
               "*lt-kl*": ["KL"]})
    mo.points = [[-10.0, 70.0]]
    mo.corners = [[40.0, 110.0]]
    me["lt-gui-quad-run"]()
    mini_rows = {}
    for line in mo.lines[2:]:
        cells = next(csv.reader([line]))
        mini_rows[cells[2]] = cells
    assert mini_rows[handle_of(mini, "near")][7] == "OK", mini_rows
    far = mini_rows[handle_of(mini, "far")]
    assert far[3:7] == ["", "", "", ""] and "mặt cắt" in far[7], far
    assert mo.closed == 1, mo.closed

    # Cancelled window and cancelled second corner write nothing.
    for points, corners in (([RuntimeError("esc")], []),
                            ([[-10.0, 70.0]], [RuntimeError("esc")])):
        mo.files.clear()
        mo.lines.clear()
        mo.points = points
        mo.corners = corners
        me["lt-gui-quad-run"]()
        assert not mo.files and not mo.lines, (mo.files, mo.lines)

    # Existing destination, failed open and a failed write each close/write
    # nothing and are reported instead of silently truncating.
    for field, setup in (
        ("existing", lambda: mo.existing.add("OUT.csv")),
        ("open", lambda: setattr(mo, "open_fail", True)),
        ("write", lambda: setattr(mo, "write_raises", True)),
    ):
        mo.existing.clear()
        mo.open_fail = False
        mo.write_raises = False
        mo.lines.clear()
        mo.closed = 0
        mo.notes.clear()
        mo.points = [[-10.0, 70.0]]
        mo.corners = [[40.0, 110.0]]
        setup()
        me["lt-gui-quad-run"]()
        if field == "existing":
            assert not mo.lines and any("tồn tại" in str(n) for n in mo.notes), (
                field, mo.notes)
        elif field == "open":
            assert not mo.lines and any("mở" in str(n) for n in mo.notes), (
                field, mo.notes)
        else:
            assert mo.closed == 1 and any("Ghi file lỗi" in str(n) for n in mo.notes), (
                field, mo.notes)


def case_quad_hardening():
    """Focused cases the first regression did not prove."""

    def handle_of(drawing, name):
        return next(v for code, v in drawing.ents[name]["pairs"] if code == 5)

    def quad(drawing, name, layer, points, **extra):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        drawing.add(name, "LWPOLYLINE", layer,
                    (min(xs), min(ys), max(xs), max(ys)), closed=True, area=10.0)
        drawing.ents[name]["pairs"].extend(
            (10, [float(x), float(y)]) for x, y in points)
        drawing.ents[name].update(extra)

    def row(drawing, tag, x, y, station):
        drawing.add("s" + tag, "TEXT", "LYTRINH",
                    (x - 0.6, y + 0.5, x + 0.6, y + 1.5), text=station, text_x=x)
        drawing.add("g" + tag, "LINE", "DONG", (x, y - 20.0, x, y))
        return "g" + tag, "s" + tag

    def run(drawing, pairs, points, corners, rad=None, ctab=None):
        h, e, out = drawing_host(drawing)
        e["*cpdg-tk-off*"] = 0.0
        e["*cpdg-rad*"] = rad
        e["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Text TK", "TEXTK")]
        e["*lt-kl*"] = ["KL"]
        if ctab:
            out.vars["CTAB"] = ctab
        for guide, station in pairs:
            e["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
            assert ev.invoke("cp-reg-one", [Ename(guide), Ename(station)], e, h)
        h, e, out = drawing_host(drawing)
        e["*cpdg-tk-off*"] = 0.0
        e["*cpdg-rad*"] = rad
        e["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Text TK", "TEXTK")]
        e["*lt-kl*"] = ["KL"]
        if ctab:
            out.vars["CTAB"] = ctab
        out.points, out.corners = points, corners
        e["lt-gui-quad-run"]()
        return out, {
            cells[2]: cells
            for cells in (next(csv.reader([ln])) for ln in out.lines[2:])
        }

    def text_cell(cells, index):
        return cells[index]

    # 1. Durable station identity: editing or erasing the live station text
    # after registration cannot change the CSV station.
    def report(drawing, ctab=None, cvport=2):
        h, e, out = drawing_host(drawing)
        e["*cpdg-tk-off*"] = 0.0
        e["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Text TK", "TEXTK")]
        e["*lt-kl*"] = ["KL"]
        if ctab:
            out.vars["CTAB"] = ctab
        out.vars["CVPORT"] = cvport
        entry_calls = []
        h["quad-entries-core"] = h.pop("ltq-entries")
        e["ltq-entries"] = lambda *args: (
            entry_calls.append(args), ev.invoke("quad-entries-core", list(args), e, h))[1]
        out.points, out.corners = [[-50.0, -200.0]], [[450.0, 200.0]]
        e["lt-gui-quad-run"]()
        assert len(entry_calls) <= 1, "TK ownership must be built once per drawing space"
        return out, {
            cells[2]: cells
            for cells in (next(csv.reader([ln])) for ln in out.lines[2:])
        }

    for mode in ("edit", "erase"):
        d = Drawing()
        pairs = [row(d, "0", 0.0, 100.0, "Km1+0.00")]
        d.add("tk0", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0),
              text="5.0", text_x=0.0)
        quad(d, "q0", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
        h, e, _ = drawing_host(d)
        e["*cpdg-tk-off*"] = 0.0
        for guide, station in pairs:
            e["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
            assert ev.invoke("cp-reg-one", [Ename(guide), Ename(station)], e, h)
        if mode == "edit":
            d.ents["s0"]["pairs"] = [
                (c, "Km9+9.99" if c == 1 else v) for c, v in d.ents["s0"]["pairs"]]
        else:
            del d.ents["s0"]
        out, rows = report(d)
        cells = rows[handle_of(d, "q0")]
        assert cells[0] == "Km1+0.00", (mode, cells)
        assert cells[7] == "OK", (mode, cells)

    # 2. Bind: an earlier far tie is cleared by a strictly nearer row, in both
    # row orders, and a real nearest tie refuses.
    def bind_case(order, tie=False):
        d = Drawing()
        pairs = []
        d.add("tk0", "TEXT", "TEXTK", (1.4, 86.0, 2.6, 88.0),
              text="2.0", text_x=2.0)
        for tag, y in order:
            pairs.append(row(d, tag, 2.0, y, "Km" + tag))
        quad(d, "q0", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
        out, rows = run(d, pairs, [[-50.0, -200.0]], [[450.0, 200.0]])
        cells = rows[handle_of(d, "q0")]
        return cells

    near = row(Drawing(), "n", 2.0, 87.5, "")
    assert bind_case([("n", 87.5), ("a", 107.5), ("b", 67.5)])[7] == "OK"
    assert bind_case([("b", 67.5), ("a", 107.5), ("n", 87.5)])[7] == "OK"
    tie_d = Drawing()
    tie_pairs = [row(tie_d, "p", 2.0, 87.5, "KmP"), row(tie_d, "q", 2.0, 87.5, "KmQ")]
    tie_d.add("tk0", "TEXT", "TEXTK", (1.4, 86.0, 2.6, 88.0),
              text="2.0", text_x=2.0)
    quad(tie_d, "q0", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    out, rows = run(tie_d, tie_pairs, [[-50.0, -200.0]], [[450.0, 200.0]])
    tie = rows[handle_of(tie_d, "q0")]
    assert tie[3:7] == ["", "", "", ""] and "mặt cắt" in tie[7], tie

    # 3. Current-space isolation and an out-of-window midpoint neighbour.
    d = Drawing()
    pairs = [row(d, "M", 0.0, 100.0, "Km1+0.00")]
    d.add("tkM", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0),
          text="5.0", text_x=0.0)
    quad(d, "qM", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    for name, spec in (
        ("sP", ("TEXT", "LYTRINH", (-0.6, 99.0, 0.6, 101.0), "KmP")),
        ("gP", ("LINE", "DONG", (0.0, 60.0, 0.0, 100.0), None)),
        ("tkP", ("TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0), "9.0")),
    ):
        typ, lay, box, txt = spec
        d.add(name, typ, lay, box, text=txt, text_x=0.0 if txt else None)
        d.ents[name]["pairs"].append((410, "Layout1"))
    quad(d, "qP", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    d.ents["qP"]["pairs"].append((410, "Layout1"))
    out, rows = run(d, pairs, [[-50.0, -200.0]], [[450.0, 200.0]])
    assert list(rows) == [handle_of(d, "qM")], rows
    assert rows[handle_of(d, "qM")][0] == "Km1+0.00"
    # Model space inside a floating viewport still has paper CTAB, but CVPORT > 1.
    out, rows = report(d, ctab="Layout1", cvport=2)
    assert list(rows) == [handle_of(d, "qM")], rows
    assert rows[handle_of(d, "qM")][7] == "OK", rows

    d = Drawing()
    pairs = [row(d, "A", 0.0, 100.0, "KmA"), row(d, "B", 0.0, 60.0, "KmB")]
    d.add("tkA", "TEXT", "TEXTK", (-0.6, 79.0, 0.6, 81.0),
          text="7.0", text_x=0.0)
    quad(d, "q0", "KL", [(0.0, 95.0), (0.0, 100.0), (4.0, 100.0), (4.0, 95.0)])
    out, rows = run(d, pairs, [[-10.0, 90.0]], [[10.0, 110.0]])
    mid = rows[handle_of(d, "q0")]
    assert mid[3:7] == ["", "", "", ""] and "dùng chung" in mid[7], mid

    # 4. One unreadable duplicate label cannot license the readable one.
    d = Drawing()
    pairs = [row(d, "A", 0.0, 100.0, "KmA")]
    d.add("tkok", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0),
          text="5.0", text_x=0.0)
    d.add("tkbad", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0),
          text="5.1", text_x=0.0)
    d.ents["tkbad"]["property_error"] = "InsertionPoint"
    quad(d, "q0", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    out, _ = run(d, pairs, [[-50.0, -200.0]], [[450.0, 200.0]])
    assert not out.lines and any("Text TK" in str(n) for n in out.notes), out.notes

    # 5. A visibility/metadata failure is one identified row; a later valid
    # sibling still reports.
    d = Drawing()
    pairs = [row(d, "A", 0.0, 100.0, "KmA")]
    d.add("tk", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0),
          text="5.0", text_x=0.0)
    quad(d, "bad", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)],
         property_error="Visible")
    quad(d, "good", "KL", [(6.0, 80.0), (6.0, 95.0), (10.0, 95.0), (10.0, 80.0)])
    out, rows = run(d, pairs, [[-50.0, -200.0]], [[450.0, 200.0]])
    report(d)  # Multiple candidates must reuse the one per-space TK ownership map.
    bad = next(c for c in rows.values() if c[2] == handle_of(d, "bad"))
    assert bad[3:7] == ["", "", "", ""] and "lỗi đọc" in bad[7], bad
    good = rows[handle_of(d, "good")]
    assert good[7] == "OK" and good[3] == "6.000", good

    # 5b. A failed Closed read is a read failure, never "known open", and a
    # later valid sibling still reports.
    d = Drawing()
    pairs = [row(d, "C", 0.0, 100.0, "KmC")]
    d.add("tkC", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0),
          text="5.0", text_x=0.0)
    quad(d, "cerr", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)],
         property_error="Closed")
    quad(d, "cgood", "KL", [(6.0, 80.0), (6.0, 95.0), (10.0, 95.0), (10.0, 80.0)])
    out, rows = run(d, pairs, [[-50.0, -200.0]], [[450.0, 200.0]])
    cerr = rows[handle_of(d, "cerr")]
    assert cerr[3:7] == ["", "", "", ""], cerr
    assert "trạng thái đóng" in cerr[7], cerr
    cgood = rows[handle_of(d, "cgood")]
    assert cgood[7] == "OK" and cgood[3] == "6.000", cgood

    # 5c. The closure gate must compare the native VLAX Boolean symbol, not the
    # numeric -1. Reverting only that constant must reject a genuinely closed
    # outline, while the real source accepts it and still rejects real false.
    d = Drawing()
    quad(d, "cclosed", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    d.add("copen", "LWPOLYLINE", "KL", (6.0, 80.0, 10.0, 95.0),
          closed=False, area=10.0)
    d.ents["copen"]["pairs"].extend(
        (10, [float(x), float(y)])
        for x, y in [(6.0, 80.0), (6.0, 95.0), (10.0, 95.0), (10.0, 80.0)])
    h, e, _ = drawing_host(d)
    shape = load_source()("ltq-shape")
    assert ":vlax-true" in shape, shape
    accepted = ev.invoke("ltq-shape", [Ename("cclosed")], e, h)
    assert accepted[0] == "ok", accepted
    rejected = ev.invoke("ltq-shape", [Ename("copen")], e, h)
    assert rejected[0] == "err" and "không đóng" in rejected[1], rejected
    numeric = shape.replace(":vlax-true", "-1")
    assert numeric != shape
    h["ltq-shape"] = ev.read_form(numeric)
    wrong = ev.invoke("ltq-shape", [Ename("cclosed")], e, h)
    assert wrong[0] == "err" and "không đóng" in wrong[1], wrong

    # 6. Text fields are formula-safe and embedded line breaks survive quoting.
    d = Drawing()
    pairs = [row(d, "A", 0.0, 100.0, "=HYPERLINK(\"x\")\nsection")]
    d.add("tk", "TEXT", "TEXTK", (-0.6, 89.0, 0.6, 91.0),
          text="1\n2", text_x=0.0)
    quad(d, "q0", "KL", [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    out, rows = run(d, pairs, [[-50.0, -200.0]], [[450.0, 200.0]])
    cells = next(c for c in rows.values() if c[2] == handle_of(d, "q0"))
    assert cells[0].startswith("'="), cells
    assert "\nsection" in cells[0] and "1\n2" not in cells, cells
    for index in (0, 1, 2, 7, 8):
        assert not text_cell(cells, index).lstrip().startswith(("=", "+", "@")), cells
        assert not text_cell(cells, index).lstrip().startswith("-") or text_cell(
            cells, index).lstrip("-").replace(".", "", 1).isdigit(), cells
    assert out.closed == 1


def case_ltq_shape_normalize():
    """Quét X/cao độ: every native simple outline of at least three meaningful
    vertices is accepted. Left/right are the highest vertices on the minimum and
    maximum X boundary, never the globally highest pair. The raw ring is refused
    before the calculation-only 179-180 degree reduction can conceal it.
    """
    shape_src = load_source()("ltq-shape")
    source = load_text()
    # The closure contract fixed in the previous cycle must stay in place.
    assert "'vla-get-Closed" in shape_src
    assert ":vlax-true" in shape_src
    # Raw validation precedes the reduction and the reduced ring is revalidated.
    assert "(ltq-ring-error raw nil)" in shape_src
    assert "(ltq-ring-error vs T)" in shape_src
    # The retired four-corner helpers have no remaining definition; the
    # generalized ring helpers replace them.
    for retired in ("defun ltq-next", "defun ltq-adj", "defun ltq-opp-pair",
                    "defun ltq-norm4"):
        assert retired not in source, retired
    for present in ("defun ltq-ring-error", "defun ltq-norm ",
                    "defun ltq-upper-pair"):
        assert present in source, present

    def make(points, bulges=None, name="p"):
        d = Drawing()
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        d.add(name, "LWPOLYLINE", "KL", (min(xs), min(ys), max(xs), max(ys)),
              closed=True, area=10.0)
        d.ents[name]["pairs"].extend(
            (10, [float(x), float(y)]) for x, y in points)
        if bulges is not None:
            d.ents[name]["bulges"] = list(bulges)
        return d

    angle_logs = []

    def shape(points, bulges=None):
        d = make(points, bulges)
        before = copy.deepcopy(d.ents)
        h, e, out = drawing_host(d)
        got = ev.invoke("ltq-shape", [Ename("p")], e, h)
        assert d.ents == before, "ltq-shape mutated source geometry"
        angle_logs[:] = out.angles
        # Every original vertex keeps one log line with its own index and exact
        # formatted X/Y, including vertices the calculation ring drops and an
        # explicit closing repeat.
        assert len(angle_logs) == len(points), angle_logs
        for i, line in enumerate(angle_logs):
            assert f"dinh={i + 1}/{len(points)} " in line, line
            assert (f" X={points[i][0]:.12f} Y={points[i][1]:.12f} " in line), (
                i, line)
            assert "goc-hai-canh=" in line, line
        return got

    h, e, _ = drawing_host(Drawing())
    for angle in (179.0, 179.5, 180.0, 178.99):
        turn = math.radians(180.0 - angle)
        got = ev.invoke("ltq-mid-p", [[-1.0, 0.0], [0.0, 0.0],
                                    [math.cos(turn), math.sin(turn)]], e, h)
        assert bool(got) == (angle >= 179.0), (angle, got)

    base = [(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)]
    want = shape(base)
    assert want[0] == "ok", want
    assert all("goc-hai-canh=90.000000000000 deg" in line for line in angle_logs), angle_logs

    def accepted(points, bulges=None):
        got = shape(points, bulges)
        assert got[0] == "ok" and got[1] == want[1], got

    # A zero-bulge vertex strictly between its neighbours keeps the identical
    # boundary: raw5 on one edge, raw6 on two edges.
    accepted([(0.0, 80.0), (0.0, 87.5), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    accepted([(0.0, 80.0), (0.0, 87.5), (0.0, 95.0), (2.0, 95.0),
              (4.0, 95.0), (4.0, 80.0)])
    assert [float(re.search(r"goc-hai-canh=([0-9.]+) deg", line).group(1))
            for line in angle_logs] == [90.0, 180.0, 90.0, 180.0, 90.0, 90.0], angle_logs
    # Rotated start vertex and reversed winding are the same outline.
    accepted([(0.0, 95.0), (2.0, 95.0), (4.0, 95.0), (4.0, 80.0),
              (0.0, 80.0), (0.0, 87.5)])
    accepted([(4.0, 80.0), (4.0, 95.0), (2.0, 95.0), (0.0, 95.0),
              (0.0, 87.5), (0.0, 80.0)])
    # One repeated closing endpoint is redundant too.
    accepted([(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0), (0.0, 80.0)])
    assert all("goc-hai-canh=90.000000000000 deg" in line for line in angle_logs), angle_logs

    # Real drawing magnitudes (native X ~ 4.45e5, Y ~ 2.44e6): the double
    # rounding of a vertex snapped onto a sloped edge exceeds a raw 1e-9 cross
    # bound (t = 1/3 and 2/3 give 1.164e-9). Include snaps near each endpoint:
    # an angular bound shrinks with the short half-edge and still rejects them.
    n0 = (445245.7542094, 2442067.0812231)
    n1 = (445255.7542094, 2442087.0812231)
    n2 = (445275.7542094, 2442087.0812231)
    n3 = (445265.7542094, 2442067.0812231)
    native = shape([n0, n1, n2, n3])
    assert native[0] == "ok", native
    for t in (1e-5, 1e-4, 1.0 / 3.0, 2.0 / 3.0, 0.9999):
        mid = (n0[0] + t * (n1[0] - n0[0]), n0[1] + t * (n1[1] - n0[1]))
        got = shape([n0, mid, n1, n2, n3])
        assert got[0] == "ok" and got[1] == native[1], (t, got)
    # A genuine fifth corner at native scale, above the top edge so the ring
    # stays simple, keeps the same boundary endpoints as the four-corner form.
    peak = (445265.7542094, 2442095.0)
    five_native = shape([n0, n1, peak, n2, n3])
    assert five_native == ["ok", [list(n0), list(n2)]], five_native
    # nc sits on the closing bottom edge, so that ring retraces the boundary
    # instead of adding a corner: a geometric refusal, not a corner count.
    nc = (445250.7542094, 2442067.0812231)
    corner = shape([n0, nc, n1, n2, n3])
    assert corner[0] == "err" and "quay đầu" in corner[1], corner
    bent = (n0[0] + 1e-5 * (n1[0] - n0[0]),
            n0[1] + 1e-5 * (n1[1] - n0[1]) + 1e-7)
    corner = shape([n0, bent, n1, n2, n3])
    assert corner[0] == "ok" and corner[1] == native[1], corner

    # The redundant vertex can be the first stored one, on the closing seam:
    # reduction wraps last->first and must not eat a real first corner. The
    # native seam below is the sloped n0->n1 edge, where the raw cross exceeds
    # 1e-9, so the scale-aware bound is exercised at the seam too.
    accepted([(0.0, 87.5), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0), (0.0, 80.0)])
    for t in (1e-5, 1e-4, 1.0 / 3.0, 2.0 / 3.0, 0.9999):
        seam = (n0[0] + t * (n1[0] - n0[0]), n0[1] + t * (n1[1] - n0[1]))
        got = shape([seam, n1, n2, n3, n0])
        assert got[0] == "ok" and got[1] == native[1], (t, got)
    # A genuine first corner survives the seam pass, rotated or at scale.
    seam_corner = shape([(0.0, 95.0), (2.0, 100.0), (4.0, 95.0), (4.0, 80.0), (0.0, 80.0)])
    assert seam_corner == ["ok", [[0.0, 95.0], [4.0, 95.0]]], seam_corner
    native_corner = shape([nc, n1, n2, n3, n0])
    assert native_corner[0] == "err" and "quay đầu" in native_corner[1], native_corner

    # A near-straight extra corner is ignored, but the cutoff is not widened: a
    # bend below 179 degrees is retained as a genuine corner and still is not an
    # endpoint because it is not on an X boundary.
    for angle in (179.5, 178.99):
        rise = math.tan(math.radians(180.0 - angle))
        got = shape([(-1.0, 80.0), (0.0, 80.0), (1.0, 80.0 + rise),
                     (1.0, 95.0), (-1.0, 95.0)])
        assert got == ["ok", [[-1.0, 95.0], [1.0, 95.0]]], (angle, got)

    # Raw 5/6-vertex outlines supplied in the user's AutoCAD log: the retained
    # endpoints are the logged points 3/1 and 4/2 positions, not global heights.
    fixtures = (
        ([(432857.1042094477, 2441077.840773150),
          (432856.9542094476, 2441077.846773150),
          (432854.7063180591, 2441077.936688805),
          (432854.7063180591, 2441077.236688805),
          (432857.1042094477, 2441077.140773149)], (0, 2, 3, 4), (2, 0)),
        ([(432837.7542094476, 2441077.014273150),
          (432837.7542094476, 2441077.114273149),
          (432835.5042094477, 2441077.024273149),
          (432835.3542094476, 2441077.018273150),
          (432835.3542094476, 2441076.318273149),
          (432837.7542094476, 2441076.414273150)], (1, 3, 4, 5), (3, 1)),
    )
    for points, corners, ends in fixtures:
        expected = shape([points[i] for i in corners])
        assert expected == ["ok", [list(points[ends[0]]),
                                   list(points[ends[1]])]], expected
        assert shape(points) == expected

    # Genuine 3/5/6-corner outlines, every cyclic start and both windings, with
    # and without one explicit closing repeat: the same boundary pair.
    def variants(points):
        n = len(points)
        for winding in (list(points), list(reversed(points))):
            for k in range(n):
                rot = winding[k:] + winding[:k]
                yield rot
                yield rot + [rot[0]]

    outlines = (
        # triangle: its lowest corners are also the two boundary endpoints
        ([(0.0, 80.0), (2.0, 100.0), (4.0, 80.0)], ((0.0, 80.0), (4.0, 80.0))),
        # A genuine very sharp corner is not a collinear reversal/overlap.
        ([(0.0, 0.0), (100.0, 0.0), (0.001, 0.001)],
         ((0.0, 0.0), (100.0, 0.0))),
        # pentagon whose interior peak is higher than both endpoints
        ([(0.0, 80.0), (0.0, 95.0), (2.0, 100.0), (4.0, 95.0), (4.0, 80.0)],
         ((0.0, 95.0), (4.0, 95.0))),
        # concave hexagon with a genuine downward spike
        ([(0.0, 80.0), (0.0, 90.0), (2.0, 95.0), (4.0, 90.0),
          (4.0, 80.0), (2.0, 75.0)], ((0.0, 90.0), (4.0, 90.0))),
        # X ties at both boundaries: the higher vertex on each side wins
        ([(0.0, 80.0), (4.0, 80.0), (4.0, 95.0), (2.0, 97.0), (0.0, 95.0)],
         ((0.0, 95.0), (4.0, 95.0))),
        # a retained 2-degree interior peak above both boundary endpoint Ys
        ([(0.0, 10.0), (5.0, 10.0873), (10.0, 10.0), (10.0, 0.0), (0.0, 0.0)],
         ((0.0, 10.0), (10.0, 10.0))),
        # a removable near-straight upper midpoint is never an endpoint either
        ([(0.0, 10.0), (5.0, 10.02), (10.0, 10.0), (10.0, 0.0), (0.0, 0.0)],
         ((0.0, 10.0), (10.0, 10.0))),
    )
    for points, ends in outlines:
        want_pair = [list(ends[0]), list(ends[1])]
        for variant in variants(points):
            assert shape(variant) == ["ok", want_pair], (points, variant, ends)

    # A bulge anywhere in the raw record is refused before any vertex drops,
    # including on a vertex the angular rule would otherwise remove.
    curved = shape([(0.0, 80.0), (0.0, 87.5), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)],
                   [0.0, 0.5, 0.0, 0.0, 0.0])
    assert curved[0] == "err" and "cung (bulge)" in curved[1], curved

    # A native unfitted 2D POLYLINE carries its vertices as VERTEX records; the
    # same generalized rule applies through that host representation.
    heavy = Drawing()
    heavy.add("hp", "POLYLINE", "KL", (0.0, 80.0, 4.0, 100.0), closed=True)
    for i, (x, y) in enumerate([(0.0, 80.0), (0.0, 95.0), (2.0, 100.0),
                                (4.0, 95.0), (4.0, 80.0)]):
        heavy.add(f"hv{i}", "VERTEX", "KL", (x, y, x, y))
        heavy.ents[f"hv{i}"]["pairs"].append((10, [x, y, 0.0]))
    heavy.add("hseq", "SEQEND", "KL", (0.0, 0.0, 0.0, 0.0))
    heavy_before = copy.deepcopy(heavy.ents)
    hh, he, _ = drawing_host(heavy)
    got = ev.invoke("ltq-shape", [Ename("hp")], he, hh)
    # Heavy 2D vertices stay XYZ-shaped, exactly as the shared reader returns them.
    assert got == ["ok", [[0.0, 95.0, 0.0], [4.0, 95.0, 0.0]]], got
    assert heavy.ents == heavy_before, "the heavy POLYLINE path mutated source geometry"

    # An adjacent collinear backtrack/overlap is not a redundant vertex.
    back = shape([(0.0, 80.0), (0.0, 72.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0)])
    assert back[0] == "err" and "quay đầu" in back[1], back
    # A genuine obtuse corner with a negative dot is not a backtrack.
    spike = shape([(0.0, 80.0), (2.0, 75.0), (4.0, 80.0), (4.0, 95.0), (0.0, 95.0)])
    assert spike == ["ok", [[0.0, 95.0], [4.0, 95.0]]], spike
    # A nonadjacent repeat is a degenerate touch, never a removable vertex.
    dup = shape([(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (0.0, 80.0), (4.0, 80.0)])
    assert dup[0] == "err" and "trùng" in dup[1], dup
    # A late duplicate index, past the old third corner.
    late_dup = shape([(0.0, 80.0), (0.0, 95.0), (4.0, 95.0), (4.0, 80.0),
                      (2.0, 90.0), (4.0, 95.0)])
    assert late_dup[0] == "err" and "trùng" in late_dup[1], late_dup
    # Crossings at late indices and on the closing seam are refused.
    bow = shape([(0.0, 80.0), (10.0, 90.0), (0.0, 90.0), (5.0, 85.0), (10.0, 80.0)])
    assert bow[0] == "err" and "bow-tie" in bow[1], bow
    late_cross = shape([(0.0, 0.0), (0.0, 4.0), (2.0, 6.0), (4.0, 4.0),
                        (4.0, 0.0), (-1.0, 2.0)])
    assert late_cross[0] == "err" and "bow-tie" in late_cross[1], late_cross
    seam_touch = shape([(0.0, 80.0), (0.0, 95.0), (2.0, 80.0), (4.0, 95.0),
                        (4.0, 80.0)])
    assert seam_touch[0] == "err" and "bow-tie" in seam_touch[1], seam_touch
    # A removable near-straight vertex cannot be dropped to hide a crossing: the
    # second vertex is within 1 degree of straight but its raw edges cross the
    # notch, so the raw ring must refuse before any reduction.
    hidden = shape([(-10.0, 0.0), (0.0, 0.05), (10.0, 0.0), (10.0, 10.0),
                    (5.0, 10.0), (5.0, 0.03), (-5.0, 0.03), (-5.0, 10.0),
                    (-10.0, 10.0)])
    assert hidden[0] == "err" and "bow-tie" in hidden[1], hidden
    # Degenerate rings: all-collinear and too few vertices are geometry errors,
    # never a corner count.
    flat = shape([(0.0, 80.0), (2.0, 80.0), (4.0, 80.0)])
    assert flat[0] == "err" and "quay đầu" in flat[1], flat
    too_few = shape([(0.0, 80.0), (4.0, 80.0)])
    assert too_few[0] == "err" and "3 đỉnh" in too_few[1], too_few
    # The reduction refuses to leave fewer than three meaningful vertices even
    # when it is called directly, rather than retaining a removable corner.
    h, e, _ = drawing_host(Drawing())
    degenerate = ev.invoke(
        "ltq-norm", [[[0.0, 80.0], [2.0, 80.0], [4.0, 80.0]]], e, h)
    assert degenerate[0] == "err" and "suy biến" in degenerate[1], degenerate


def case_quad_tk_auto():
    """Quét X/cao độ owns Text TK automatically: the saved signed X distance to
    the registered axis plus the local station row band. Unregistered headings
    bound the registered row, so one registration cannot open the band over six
    same-X labels. The unique highest bbox-midpoint Y wins; a highest-Y tie
    still refuses without a prompt or a first/nearest/numeric-height pick."""
    def scene(station_x, tk_x, tkoff, off=None, drop_station=False,
              edit_station=None, extra=(), unreadable_station=False,
              tk_text="-3,25", extra_text=None, third=False, prepare=None,
              shift=(0.0, 0.0), reverse=False):
        d = Drawing()
        d.add("g", "LINE", "DONG", (0.0, 80.0, 0.0, 100.0))
        d.add("s", "TEXT", "LYTRINH",
              (station_x - 0.6, 100.5, station_x + 0.6, 101.5),
              text="Km36+779.98", text_x=station_x)
        # Five neighbouring section headings that were never registered.
        for i, y in enumerate((71.0, 41.0, 11.0, -19.0, -49.0)):
            d.add(f"s{i+1}", "TEXT", "LYTRINH",
                  (station_x - 0.6, y - 1.0, station_x + 0.6, y + 1.0),
                  text=f"Km36+{779.98 - (i + 1) * 30.0:.2f}", text_x=station_x)
        for i, y in enumerate((101.0, 71.0, 41.0, 11.0, -19.0, -49.0)):
            d.add(f"tk{i}", "TEXT", "TEXTK",
                  (tk_x - 0.6, y - 1.0, tk_x + 0.6, y + 1.0),
                  text=tk_text if i == 0 else str(70 + i), text_x=tk_x)
        extra_text = extra_text or {}
        for name, x, y, layout in extra:
            d.add(name, "TEXT", "TEXTK",
                  (x - 0.6, y - 1.0, x + 0.6, y + 1.0),
                  text=extra_text.get(name, "999"), text_x=x)
            if layout:
                d.ents[name]["pairs"].append((410, layout))
        objs = [("q0", 0.0), ("q1", 6.0)] + ([("q2", 12.0)] if third else [])
        for name, x in objs:
            d.add(name, "LWPOLYLINE", "KL", (x, 80.0, x + 4.0, 95.0),
                  closed=True, area=60.0)
            d.ents[name]["pairs"].extend(
                (10, [px, py]) for px, py in
                [(x, 80.0), (x, 95.0), (x + 4.0, 95.0), (x + 4.0, 80.0)])
        if prepare:
            prepare(d)
        dx, dy = shift
        if dx or dy:
            for ent in d.ents.values():
                x0, y0, x1, y1 = ent["box"]
                ent["box"] = (x0 + dx, y0 + dy, x1 + dx, y1 + dy)
                ent["pairs"] = [
                    (p[0], [p[1][0] + dx, p[1][1] + dy, *p[1][2:]])
                    if p[0] in (10, 11) else p for p in ent["pairs"]]
        h, e, _ = drawing_host(d)
        e["*cpdg-tk-off*"] = tkoff
        e["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
        assert ev.invoke("cp-reg-one", [Ename("g"), Ename("s")], e, h)
        if reverse:
            d.ents = dict(reversed(list(d.ents.items())))
        if edit_station is not None:
            d.ents["s"]["pairs"] = [
                (1, edit_station) if c == 1 else (c, v)
                for c, v in d.ents["s"]["pairs"]]
        if drop_station:
            del d.ents["s"]
        if unreadable_station:
            d.ents["s1"]["property_error"] = "TextString"
        # A fresh host models a restart: only the saved scalars remain, and the
        # registration markers are the durable identities.
        h, e, out = drawing_host(d)
        native_owner = e["vla-get-ownerid"]
        e["vla-get-ownerid"] = lambda en: d.ents[en].get("owner_id", native_owner(en))
        e["*cpdg-tk-off*"] = tkoff
        if off is not None:
            e["*cpdg-off*"] = off
        e["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Text TK", "TEXTK"),
                          ("Dóng TK", "DONG")]
        e["*lt-kl*"] = ["KL"]
        e["*cpdg-rad*"] = None
        before = copy.deepcopy(d.ents)
        calls = []
        h["ltq-entries-core"] = h.pop("ltq-entries")
        e["ltq-entries"] = lambda *args: (
            calls.append(args), ev.invoke("ltq-entries-core", list(args), e, h))[1]
        out.points = [[-50.0 + dx, -200.0 + dy]]
        out.corners = [[450.0 + dx, 200.0 + dy]]
        e["lt-gui-quad-run"]()
        assert d.ents == before, "the TK scan mutated source entities"
        assert not out.created and not out.edmods, (out.created, out.edmods)
        assert not out.picks, out.picks
        assert not [p for p in out.prompts if p[0] == "picks"], out.prompts
        return d, out, calls

    def cells_of(out):
        rows = list(csv.reader(out.lines[2:]))
        assert "Htim raw" not in next(csv.reader([out.lines[1]]))
        assert all(len(cells) == 12 for cells in rows), rows
        return rows

    def handle_of(drawing, name):
        return next(v for c, v in drawing.ents[name]["pairs"] if c == 5)

    def selected(drawing, out, name, value, raw):
        rows = cells_of(out)
        want = [handle_of(drawing, name), value]
        assert rows and all(cells[7] == "OK" and cells[8:10] == want
                            for cells in rows), (name, rows, want)
        notes = " ".join(str(n) for n in out.notes)
        y = (drawing.ents[name]["box"][1] + drawing.ents[name]["box"][3]) / 2
        assert "highest-position-Y" in notes and "chọn hình học" in notes, notes
        assert f"handle={want[0]}" in notes and f"midY={y:.7f}" in notes, notes
        assert f'raw="{raw}"' in notes, notes
        return notes

    # Native coordinates/handles, but synthetic entities only. Translating the
    # entire fixture keeps the signed relation, row bounds and CSV geometry real.
    def native_pair(drawing):
        for name, handle in (("tk0", "1BCD7CE"), ("tktop", "264E7F9")):
            drawing.ents[name]["pairs"] = [
                (c, handle if c == 5 else v) for c, v in drawing.ents[name]["pairs"]]
        x0, _, x1, _ = drawing.ents["tk0"]["box"]
        drawing.ents["tk0"]["box"] = (x0, 96.4, x1, 98.4)

    for reverse in (False, True):
        d, out, calls = scene(0.0, 0.25, -0.25, tk_text="207.06",
                              extra=(("tktop", 0.25, 101.0, None),),
                              extra_text={"tktop": "207.06"}, prepare=native_pair,
                              shift=(445245.7542094, 2442070.6812231 - 101.0),
                              reverse=reverse)
        assert len(calls) == 1, calls
        notes = selected(d, out, "tktop", "207.060", "207.06")
        assert "tkoff đã lưu=-0.2500000" in notes, notes
        assert "Xtim đã ĐK=445245.7542094" in notes, notes
        assert "XText cần=445246.0042094" in notes, notes
        assert "số cùng hàng=2" in notes, notes
        assert "midY=2442070.6812231" in notes, notes
        assert all(cells[0] == "Km36+779.98" for cells in cells_of(out))
        low = d.ents["tk0"]["box"]
        assert abs((low[1] + low[3]) / 2 - 2442067.0812231) <= 1e-9, low
        assert "ứng viên 1BCD7CE" in notes and "Y=2442067.0812231" in notes, notes

    # Zero prompts. The correct label is chosen by the saved X relation plus
    # the row band, for positive, negative and zero saved signed X distance.
    for tkoff, tk_x in ((0.0, 0.0), (2.5, -2.5), (-2.5, 2.5)):
        d, out, calls = scene(0.0, tk_x, tkoff)
        chosen = next(v for c, v in d.ents["tk0"]["pairs"] if c == 5)
        rows = cells_of(out)
        assert len(calls) == 1, calls  # ownership built once for both objects
        assert len(rows) == 2, out.lines
        for cells in rows:
            assert cells[7] == "OK", cells
            assert cells[8:10] == [chosen, "-3.250"], cells
            assert cells[3] in ("0.000", "6.000"), cells
            assert cells[5] in ("4.000", "10.000"), cells
            assert cells[4] == "-8.250" and cells[6] == "-8.250", cells

    # Geometric position wins over parsed value, including zero, negative and
    # comma decimals; higher nonnumeric, wrong-side, column and layout impostors
    # never compete. Both signs must retain their saved X relation.
    for tkoff in (-0.25, 0.25):
        for raw, value in (("0", "0.000"), ("-0,5", "-0.500"), ("12,75", "12.750")):
            x = -tkoff
            d, out, _ = scene(0.0, x, tkoff, tk_text="999",
                              extra=(("top", x, 104.0, None),
                                     ("word", x, 108.0, None),
                                     ("wrongside", -x, 109.0, None),
                                     ("column", 50.0, 110.0, None),
                                     ("paper", x, 111.0, "Layout1")),
                              extra_text={"top": raw, "word": "tim"})
            notes = selected(d, out, "top", value, raw)
            assert "cùng hàng=3" in notes and "số cùng hàng=2" in notes, notes

    # A tall lower-midpoint label has the highest top edge and insertion Y.
    # Neither is the ranking coordinate; the shorter, lower-valued label wins.
    def tall_lower(drawing):
        drawing.ents["tk0"]["box"] = (-0.6, 80.0, 0.6, 120.0)
        for name, y in (("tk0", 150.0), ("top", 90.0)):
            drawing.ents[name]["pairs"] = [
                (c, [v[0], y, *v[2:]]) if c == 10 else (c, v)
                for c, v in drawing.ents[name]["pairs"]]

    d, out, _ = scene(0.0, 0.0, 0.0, tk_text="999", prepare=tall_lower,
                      extra=(("top", 0.0, 104.0, None),), extra_text={"top": "2"})
    selected(d, out, "top", "2.000", "2")

    # Exact/fuzzy ties at the maximum refuse in either traversal order;
    # differences beyond tolerance choose the actual maximum.
    for delta in (0.0, 0.5e-6, 2e-6):
        for reverse in (False, True):
            d, out, _ = scene(0.0, 0.0, 0.0, reverse=reverse,
                              extra=(("top", 0.0, 101.0 + delta, None),))
            if delta > 1e-6:
                selected(d, out, "top", "999.000", "999")
            else:
                rows = cells_of(out)
                assert rows and all("nhiều Text TK" in c[7] and c[8:10] == ["", ""]
                                    for c in rows), rows
                notes = " ".join(str(n) for n in out.notes)
                assert "highest-position-Y" in notes and "cao nhất=2" in notes, notes
                assert "chọn hình học" not in notes, notes
                for name in ("tk0", "top"):
                    assert f"ứng viên {handle_of(d, name)}" in notes, notes

    # Two passes: lower ties cannot poison a later unique maximum. The chained
    # near-ties have exactly TWO candidates within tolerance of the true maximum,
    # never a first-seen anchor or all three connected candidates.
    from itertools import permutations
    for chain in (False, True):
        for order in permutations(("tk0", "middle", "top")):
            def reorder(drawing):
                labels = {name: drawing.ents.pop(name) for name in order}
                drawing.ents.update(labels)
            d, out, _ = scene(0.0, 0.0, 0.0, prepare=reorder,
                              extra=(("middle", 0.0, 101.0 + (0.75e-6 if chain else 0), None),
                                     ("top", 0.0, 101.0 + (1.5e-6 if chain else 3), None)))
            if chain:
                rows = cells_of(out)
                assert rows and all("nhiều Text TK" in c[7] for c in rows), (order, rows)
                notes = " ".join(str(n) for n in out.notes)
                assert "cao nhất=2" in notes and "chọn hình học" not in notes, notes
            else:
                selected(d, out, "top", "999.000", "999")

    # A uniquely highest shared label is still refused, never replaced with
    # the lower privately owned number. The other registration has no KL object.
    def shared_upper_row(drawing):
        drawing.add("upper-s", "TEXT", "LYTRINH", (-0.6, 340.5, 0.6, 341.5),
                    text="Km36+800.00", text_x=0.0)
        drawing.add("upper-g", "LINE", "DONG", (0.0, 320.0, 0.0, 340.0))
        h, e, _ = drawing_host(drawing)
        e["*cpdg-tk-off*"] = 0.0
        e["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
        assert ev.invoke("cp-reg-one", [Ename("upper-g"), Ename("upper-s")], e, h)

    d, out, _ = scene(0.0, 0.0, 0.0, prepare=shared_upper_row,
                      extra=(("shared", 0.0, 221.0, None),), extra_text={"shared": "7"})
    rows = cells_of(out)
    assert rows and all("dùng chung" in c[7] and c[3:7] == [""] * 4 for c in rows), rows
    assert all(c[8:10] == [handle_of(d, "shared"), "7.000"] for c in rows), rows
    notes = " ".join(str(n) for n in out.notes)
    assert "chọn hình học" in notes and "Text TK dùng chung nhiều mặt cắt" in notes, notes
    assert f"handle={handle_of(d, 'shared')}" in notes, notes
    assert notes.count("[TK] Lý trình") == 1, notes  # other owner is outside the window

    # Same layout/X/row but a different OwnerID must not win geometrically.
    d, out, _ = scene(0.0, 0.0, 0.0,
                      extra=(("foreign", 0.0, 110.0, None),),
                      prepare=lambda drawing: drawing.ents["foreign"].update(owner_id="other-owner"))
    selected(d, out, "tk0", "-3.250", "-3,25")

    # No eligible local label retains its attributable refusal.
    _, out, _ = scene(0.0, 1.0, 0.0)
    rows = cells_of(out)
    assert rows and all("không có Text TK cục bộ" in c[7] for c in rows), rows

    # The saved signed station X supplies the column when the durable source
    # handle is erased; an edit keeps the live handle as the row identity.
    for kwargs in ({"station_x": 3.0, "off": -3.0, "drop_station": True},
                   {"station_x": 0.0, "edit_station": "Km36+780.00"}):
        d, out, _ = scene(tk_x=0.0, tkoff=0.0, **{"station_x": 0.0, **kwargs})
        for cells in cells_of(out):
            assert cells[7] == "OK" and cells[8] != "", cells
            assert cells[9] == "-3.250", cells
            assert cells[0] == "Km36+779.98", cells  # durable, never a live read

    # Another layout and another X column never compete with the local label.
    d, out, _ = scene(0.0, 0.0, 0.0,
                      extra=(("tkfar", 50.0, 101.0, None),
                             ("tkpaper", 0.0, 101.0, "Layout1")))
    for cells in cells_of(out):
        assert cells[7] == "OK" and cells[9] == "-3.250", cells

    # Unequal-Y numeric duplicates now select the unique highest label; the
    # diagnostics retain every candidate and the counts, but explain the winner.
    # One line per registered row, not per object.
    d, out, _ = scene(0.0, 0.0, 0.0, extra=(("tkdup", 0.0, 97.0, None),),
                      third=True)
    rows = cells_of(out)
    assert len(rows) == 3, rows
    selected(d, out, "tk0", "-3.250", "-3,25")
    assert not out.picks
    notes = " ".join(str(n) for n in out.notes)
    h0 = next(v for c, v in d.ents["tk0"]["pairs"] if c == 5)
    hd = next(v for c, v in d.ents["tkdup"]["pairs"] if c == 5)
    assert notes.count("[TK] Lý trình") == 1, notes
    assert "Lý trình Km36+779.98" in notes, notes
    assert "tkoff đã lưu=0.0000000" in notes, notes
    assert "XText cần=0.0000000" in notes, notes
    assert "cùng hàng=2" in notes and "số cùng hàng=2" in notes, notes
    assert f"ứng viên {h0}" in notes and f"ứng viên {hd}" in notes, notes
    assert "-3,25" in notes and "999" in notes, notes
    assert notes.count("dX=0.0000000") >= 2, notes
    assert "không số" not in notes, notes

    # A readable non-numeric label in the same row band is not a competing
    # elevation: the single numeric local label is used automatically.
    d, out, _ = scene(0.0, 0.0, 0.0, extra=(("tkword", 0.0, 97.0, None),),
                      extra_text={"tkword": "tim"})
    rows = cells_of(out)
    assert rows and all(cells[7] == "OK" and cells[9] == "-3.250"
                        for cells in rows), rows
    assert not out.picks
    notes = " ".join(str(n) for n in out.notes)
    assert "cùng hàng=2" in notes and "số cùng hàng=1" in notes, notes

    # No numeric local label: a clear attributable refusal, never a guess.
    d, out, _ = scene(0.0, 0.0, 0.0, tk_text="tim")
    rows = cells_of(out)
    assert rows and all("Text TK không phải số" in cells[7] for cells in rows), rows
    assert all(cells[9] == "" for cells in rows), rows
    notes = " ".join(str(n) for n in out.notes)
    assert "ứng viên" in notes and "không số" in notes, notes

    # Saved -0.25 means the registered axis is 0.25 m to the left of the Text
    # TK (dX = Xđóng - XText). A +0.25 wrong-side impostor is not a candidate.
    d, out, _ = scene(0.0, 0.25, -0.25,
                      extra=(("tkimp", -0.25, 97.0, None),),
                      extra_text={"tkimp": "-8,5"})
    rows = cells_of(out)
    assert rows and all(cells[7] == "OK" and cells[9] == "-3.250"
                        for cells in rows), rows
    chosen = next(v for c, v in d.ents["tk0"]["pairs"] if c == 5)
    assert all(cells[8] == chosen for cells in rows), rows
    notes = " ".join(str(n) for n in out.notes)
    assert "tkoff đã lưu=-0.2500000" in notes, notes
    assert "XText cần=0.2500000" in notes, notes
    assert "cùng X toàn không gian=6" in notes, notes
    assert "cùng hàng=1" in notes and "số cùng hàng=1" in notes, notes
    assert "tkimp" not in notes and "-8,5" not in notes, notes

    # An unreadable neighbouring heading must stop rather than silently widen
    # the row and potentially license the wrong Text TK.
    _, out, _ = scene(0.0, 0.0, 0.0, unreadable_station=True)
    assert not out.lines and not out.files, out.lines
    assert any("chữ lý trình" in str(note) for note in out.notes), out.notes

    # Erased source with no saved station X: the unchanged open band admits
    # six numeric labels, whose unique highest midpoint still wins.
    d, out, _ = scene(0.0, 0.0, 0.0, drop_station=True)
    notes = selected(d, out, "tk0", "-3.250", "-3,25")
    assert "số cùng hàng=6" in notes, notes
    assert not [p for p in out.prompts if p[0] == "picks"], out.prompts


def case_quad_calibration_recovery():
    """Quét X/cao độ asks the station page's own sample picker when the Text
    TK/Dóng TK calibration is absent, then measures and saves it. A saved zero
    or signed scalar is reused with no prompt; a cancelled pick writes nothing.
    """
    def quad(drawing, name, layer, points):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        drawing.add(name, "LWPOLYLINE", layer,
                    (min(xs), min(ys), max(xs), max(ys)), closed=True, area=10.0)
        drawing.ents[name]["pairs"].extend(
            (10, [float(x), float(y)]) for x, y in points)

    def scene(tkoff):
        d = Drawing()
        d.add("s1", "TEXT", "LYTRINH", (99.4, 100.5, 100.6, 101.5),
              text="Km35+0.00", text_x=100.0)
        tkx = 100.0 - tkoff
        d.add("k1", "TEXT", "TEXTK", (tkx - 0.6, 89.0, tkx + 0.6, 91.0),
              text="5.0", text_x=tkx)
        d.add("g1", "LINE", "DONG", (100.0, 80.0, 100.0, 100.0))
        quad(d, "q1", "KL", [(100.0, 80.0), (100.0, 95.0),
                             (104.0, 95.0), (104.0, 80.0)])
        h, e, _ = drawing_host(d)
        e["*cpdg-tk-off*"] = tkoff
        e["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
        assert ev.invoke("cp-reg-one", [Ename("g1"), Ename("s1")], e, h)
        return d

    def scan(drawing, tkoff, picks=(), rows=None, store=None):
        h, e, out = drawing_host(drawing, store)
        h["tb-pick"] = ev.read_form(load_source()("tb-pick"))
        e.update({"*cpdg-tk-off*": tkoff, "*cpdg-off*": 7.5, "*gui-rows*": rows,
                  "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                                ("Text TK", "TEXTK")],
                  "*lt-kl*": ["KL"]})
        out.picks = list(picks)
        out.points = [[-50.0, -200.0]]
        out.corners = [[450.0, 200.0]]
        e["lt-gui-quad-run"]()
        return e, out

    def picked(out):
        return [p[1][0] for p in out.prompts if p[0] == "picks"]

    def cells_of(out):
        rows = [next(csv.reader([line])) for line in out.lines[2:]]
        assert len(rows) == 1, out.lines
        assert rows[0][0] == "Km35+0.00" and rows[0][7] == "OK", rows
        assert any(f"[GOC] handle={rows[0][2]} layer=KL" in line
                   for line in out.angles), out.angles
        return rows[0]

    def handle_of(drawing, name):
        return next(v for code, v in drawing.ents[name]["pairs"] if code == 5)

    def ok_offset(tkoff):
        # A saved zero or signed scalar is reused exactly, with no prompt.
        d = scene(tkoff)
        _, out = scan(d, tkoff)
        assert not picked(out), out.prompts
        cells = cells_of(out)
        assert cells[8] == handle_of(d, "k1") and cells[9] == "5.000", cells
        assert cells[10] == "100.000", cells
        assert "tkoff đã lưu=%.7f" % tkoff in " ".join(map(str, out.notes))

    for tkoff in (0.0, -2.5):
        ok_offset(tkoff)

    # Missing pair: the two real sample picks measure the signed offset, the
    # CSV is written and the new calibration is persisted for the next session.
    store = {}
    site = scene(4.0)
    _, out = scan(site, None, picks=[[Ename("g1"), [100.0, 90.0]],
                                     [Ename("k1"), [96.0, 90.0]]], store=store)
    assert len(picked(out)) == 2 and "Dóng TK" in picked(out)[0] \
        and "Text TK" in picked(out)[1], picked(out)
    cells = cells_of(out)
    assert cells[8] == handle_of(site, "k1") and cells[9] == "5.000", cells
    assert cells[10] == "100.000", cells
    saved = store["H566_GUI_SETTINGS_V1"]
    assert '("cpg-tk-off" 4.0)' in saved and '("Text TK" "TEXTK")' in saved, saved

    # A fresh session reads that saved scalar and scans without a prompt.
    rh, re2, ro2 = drawing_host(scene(4.0), store)
    re2["gui-snap-load"]()
    assert re2["*cpdg-tk-off*"] == 4.0, re2["*cpdg-tk-off*"]
    ro2.points = [[-50.0, -200.0]]
    ro2.corners = [[450.0, 200.0]]
    re2["lt-gui-quad-run"]()
    assert not picked(ro2), ro2.prompts
    assert cells_of(ro2)[10] == "100.000"

    # Only the missing row is asked for; the live Dóng TK sample is kept.
    _, out3 = scan(scene(4.0), None, rows=[("Dóng TK", Ename("g1"))],
                   picks=[[Ename("k1"), [96.0, 90.0]]])
    assert len(picked(out3)) == 1 and "Text TK" in picked(out3)[0], picked(out3)
    cells_of(out3)

    # Cancelling either pick, or refusing an invalid second sample, restores
    # the whole calibration attempt rather than retaining a partial pair.
    for picks in ([None], [[Ename("g1"), [100.0, 90.0]], None],
                  [[Ename("g1"), [100.0, 90.0]], [Ename("g1"), [100.0, 90.0]]]):
        cancel_store = {}
        env4, out4 = scan(scene(4.0), None, picks=picks, store=cancel_store)
        assert len(picked(out4)) == len(picks) and "Dóng TK" in picked(out4)[0], picked(out4)
        assert not out4.lines and not out4.files, (out4.lines, out4.files)
        assert env4["*cpdg-tk-off*"] is None
        assert env4["*gui-rows*"] is None, env4["*gui-rows*"]
        assert env4["*cpdg-off*"] == 7.5, env4["*cpdg-off*"]
        assert env4["*gui-lay*"] == [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                                       ("Text TK", "TEXTK")], env4["*gui-lay*"]
        assert not cancel_store, cancel_store
        assert any("Chưa có hiệu chuẩn Text TK/Dóng TK" in str(note)
                   for note in out4.notes), out4.notes


def case_hidden_source_keeps_calibration():
    """Specified oracle: LAYOFF of Dóng TK / Lý trình / Text TK keeps the two
    read-only X rows and the saved cpg-off/cpg-tk-off values. An explicit
    sample change or clear still replaces them, so the cache is never stale.
    """
    def scene():
        d = Drawing()
        d.add("g", "LINE", "DONG", (100.0, 0.0, 100.0, 100.0))
        d.add("s", "TEXT", "LYTRINH", (99.0, 98.0, 101.0, 100.0),
              text="Km35+0.00", text_x=100.0)
        d.add("k", "TEXT", "TEXTK", (94.0, 88.0, 96.0, 92.0),
              text="TK", text_x=95.0)
        d.add("k2", "TEXT", "TEXTK", (92.0, 78.0, 94.0, 82.0),
              text="TK2", text_x=93.0)
        return d

    def host(d, store):
        h, e, out = drawing_host(d, store)
        e.update({
            "*gui-rows*": [("Dóng TK", Ename("g")), ("Lý trình", Ename("s")),
                           ("Text TK", Ename("k"))],
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*cpdg-off*": None, "*cpdg-tk-off*": None,
            "*h566-gui-ver*": 1,
        })
        return h, e, out

    store = {}
    d = scene()
    before = copy.deepcopy(d.ents)
    h, e, _ = host(d, store)
    assert e["gui-snap-save"]()
    assert e["*cpdg-off*"] == 0.0 and e["*cpdg-tk-off*"] == 5.0
    saved = store["H566_GUI_SETTINGS_V1"]
    assert '("cpg-off" 0.0)' in saved and '("cpg-tk-off" 5.0)' in saved, saved
    assert ev.invoke("gui-dx-text", [], e, h) == "0.000"
    assert ev.invoke("gui-tk-dx-text", [], e, h) == "5.000"

    # LAYOFF every source: both rows keep the recorded values and the next
    # save must not overwrite the stored scalars with nil.
    d.lay_state.update({"DONG": "off", "LYTRINH": "off", "TEXTK": "off"})
    assert ev.invoke("gui-dx-text", [], e, h) == "0.000"
    assert ev.invoke("gui-tk-dx-text", [], e, h) == "5.000"
    assert e["gui-snap-save"]()
    saved = store["H566_GUI_SETTINGS_V1"]
    assert '("cpg-off" 0.0)' in saved and '("cpg-tk-off" 5.0)' in saved, saved
    assert d.ents == before, "source entities changed"
    assert d.lay_state == {"DONG": "off", "LYTRINH": "off", "TEXTK": "off"}

    # A fresh session with the same off layers still shows the saved values.
    d2 = scene()
    d2.lay_state.update({"DONG": "off", "LYTRINH": "off", "TEXTK": "off"})
    h2, e2, _ = host(d2, store)
    e2["gui-snap-load"]()
    assert ev.invoke("gui-dx-text", [], e2, h2) == "0.000"
    assert ev.invoke("gui-tk-dx-text", [], e2, h2) == "5.000"

    # An explicit new Text TK sample clears the memory first (as gui-field-pick
    # does), so the new pair replaces the old value instead of reviving it.
    d3 = scene()
    d3.lay_state["LYTRINH"] = "off"
    h3, e3, _ = host(d3, store)
    e3["gui-snap-load"]()
    e3["*gui-rows*"] = [("Dóng TK", Ename("g")), ("Lý trình", Ename("s")),
                        ("Text TK", Ename("k2"))]
    e3["*cpdg-tk-off*"] = None
    assert e3["gui-snap-save"]()
    assert e3["*cpdg-tk-off*"] == 7.0
    assert '("cpg-tk-off" 7.0)' in store["H566_GUI_SETTINGS_V1"]

    # An explicit clear removes the row and the scalar, so the saved value
    # becomes nil and the row stays blank.
    e3["*gui-rows*"] = [("Dóng TK", Ename("g")), ("Lý trình", Ename("s"))]
    e3["*cpdg-tk-off*"] = None
    assert e3["gui-snap-save"]()
    assert e3["*cpdg-tk-off*"] is None
    assert '("cpg-tk-off" nil)' in store["H566_GUI_SETTINGS_V1"]
    assert ev.invoke("gui-tk-dx-text", [], e3, h3) == ""


# ---- bo k98: actual floor seeds, local CPDG exclusion, K98 role layers. ----
# Every assertion below runs the production Lisp against the synthetic host.
# No DWG, drawing copy or native command is read or executed.

def k98_u(drawing, name, x0, x1, y0=-20.0, y1=-19.0, reverse=False):
    """One open U whose horizontal bottom is the only floor segment."""
    drawing.add(name, "LWPOLYLINE", "K98", (x0, y0, x1, y1), closed=False)
    pts = [(x0, y1), (x0, y0), (x1, y0), (x1, y1)]
    if reverse:
        pts.reverse()
    drawing.ents[name]["pairs"].extend((10, [x, y]) for x, y in pts)
    return [name, x0, y0, x1, y1]


def k98_out(drawing, name, layer, pts, space=None):
    """One closed pre-run result outline made of real vertices."""
    xs = [point[0] for point in pts]
    ys = [point[1] for point in pts]
    drawing.add(name, "LWPOLYLINE", layer, (min(xs), min(ys), max(xs), max(ys)),
                closed=True)
    drawing.ents[name]["pairs"].extend((10, [x, y]) for x, y in pts)
    if space is not None:
        drawing.ents[name]["pairs"].append((410, space))


def k98_rect(x0, y0, x1, y1):
    return [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]


def bo_site():
    site = Drawing()
    site.add("stext", "TEXT", "LYTRINH", (-0.6, -1.0, 0.6, 0.0),
             text="Km35+0.00", text_x=0.0)
    site.add("sdong", "LINE", "DONG", (0.0, -100.0, 0.0, 0.0))
    site.add("stk", "TEXT", "TEXTK", (-0.6, -1.0, 0.6, 0.0),
             text="TK", text_x=0.0)
    for name, x0, x1 in (("lout", -10.0, -6.0), ("lin", -3.0, 0.0),
                         ("rin", 0.0, 3.0), ("rout", 8.0, 16.0)):
        k98_u(site, name, x0, x1)
    register_guide(site, "sdong", "stext", tk=False)
    return site


def k98_site():
    """K98-only positive evidence; the shared CPDG/DAP site stays unchanged."""
    site = bo_site()
    for name, layer in (("lout", "566_CPDG_LDXKC"), ("lin", "566_CPDG_TC"),
                        ("rin", "566_CPDG_TC"), ("rout", "566_CPDG_LDXKC")):
        x0, _, x1, _ = site.ents[name]["box"]
        k98_out(site, "floor_" + name, layer, k98_rect(x0, -19.6, x1, -19.3))
    return site


def ent_pts(ent):
    """Real vertices of one stub entity, in drawing order."""
    if ent["typ"] == "LINE":
        return [next(pair[1] for pair in ent["pairs"] if pair[0] == 10),
                next(pair[1] for pair in ent["pairs"] if pair[0] == 11)]
    return [pair[1] for pair in ent["pairs"] if pair[0] == 10]


def pt_seg_gap(pt, a, b):
    """Exact 2D distance from one point to one segment."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    t = 0.0 if length <= 1e-18 else max(
        0.0, min(1.0, ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dy) / length))
    return ((pt[0] - a[0] - t * dx) ** 2 + (pt[1] - a[1] - t * dy) ** 2) ** 0.5


def bo_cmd(out, site, stream):
    """Record native commands; answer each accepted boundary with one outline."""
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
        if verb in ("_.U", "U"):
            out.vars["CMDACTIVE"] = 0
            return True
        if verb == "_.-BOUNDARY":
            # Every accepted boundary appends one live entity; names must stay
            # unique across runs on the same drawing.
            site.nent += 1
            name = f"bo{site.nent}"
            site.ents[name] = {
                "typ": "LWPOLYLINE", "lay": "0",
                "pairs": [(0, "LWPOLYLINE"), (5, site.handle()), (8, "0")],
                "box": (-1.0, -1.0, 1.0, 1.0),
            }
            out.created.append(name)
        return True
    return command


def bo_host(site):
    helpers, env, out = drawing_host(site)
    env.update({
        "*gui-from*": True,
        "*gui-win*": [[-50.0, -100.0], [50.0, 100.0]],
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                      ("Text TK", "TEXTK"), ("K98", "K98,H566_vongtron"),
                      ("Taluy", "TALUY"), ("Đáy đắp", "DAYDAP")],
        "*gui-rows*": [("Lý trình", Ename("stext")), ("Dóng TK", Ename("sdong"))],
        "*gui-zone*": [Ename(name) for name in site.ents],
        "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 100.0,
        "*ltq-spaces*": None,
    })
    env["angle"] = lambda a, b: math.atan2(b[1] - a[1], b[0] - a[0]) % (2.0 * math.pi)
    out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                     "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER", "HPGAPTOL": 0.0})
    helpers.pop("cp-cmd", None)
    # Legacy job/handoff tests deliberately use bo_cmd's geometryless result.
    # They cannot certify contours. Dedicated DAP acceptance/integration cases
    # restore the REAL guard and supply declared native vertices, never this mock.
    helpers.pop("cp-dap-accept", None)
    env["cp-dap-accept"] = lambda _anchor, _job, n: n
    dap_native_geometry(site, env)

    def closest(en, pt):
        # Real stub geometry, not the far-away sentinel: the exact 1e-6 preflight
        # and the view-size guard must measure the same curves the job picked.
        pts, best = ent_pts(site.ents[str(en)]), None
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = dx * dx + dy * dy
            t = 0.0 if length <= 1e-18 else max(
                0.0, min(1.0, ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dy) / length))
            gap = pt_seg_gap(pt, a, b)
            if best is None or gap < best[0]:
                best = (gap, [a[0] + t * dx, a[1] + t * dy, 0.0])
        return best[1] if best else [1e6, 1e6, 0.0]

    env["vlax-curve-getclosestpointto"] = closest
    stream = []
    env["cp-cmd"] = bo_cmd(out, site, stream)
    native = env["command"]

    def command(*args):
        verb = [str(item).upper() for item in args[:2]]
        screen = out.vars.get("SCREENSIZE") or [1600, 900]
        if verb[:1] == ["_.ZOOM"] and len(args) >= 4:
            if verb[1] == "_W":
                # Direct native zooms share the request stream and host timing hook.
                env["cp-cmd"](list(args))
                width = abs(args[2][0] - args[3][0])
                height = abs(args[2][1] - args[3][1])
                out.vars["VIEWSIZE"] = max(height, width * screen[1] / screen[0])
            else:
                out.vars["VIEWSIZE"] = abs(args[3])
        return native(*args)

    env["command"] = command
    return helpers, env, out, stream


def bo_run(site, kind):
    helpers, env, out, stream = bo_host(site)
    env["kind"] = kind
    run_body("cp-bo-run", env, helpers)
    return helpers, env, out, stream


def bo_requests(stream):
    return [args for args in stream if str(args[0]).upper() == "_.-BOUNDARY"]


def bo_frozen(site, names):
    return {name: repr((site.ents[name]["pairs"], site.ents[name]["box"]))
            for name in names}


def bo_layer(site, name):
    return next(str(pair[1]) for pair in site.ents[str(name)]["pairs"] if pair[0] == 8)


def case_bo_k98():
    # A real pre-run TC contour supplies a 0.015425 gap for lin only.
    narrow = bo_site()
    k98_out(narrow, "cpdg_narrow", "566_CPDG_TC",
            k98_rect(-3.0, -19.984575, 0.0, -19.5))
    _, _, narrow_out, narrow_stream = bo_run(narrow, "K98")
    narrow_seeds = [request[7] for request in bo_requests(narrow_stream)]
    assert len(narrow_seeds) == 1 and all(
        abs(actual - expected) < 1e-9
        for actual, expected in zip(narrow_seeds[0], (-1.5, -19.9922875, 0.0))
    ), ("K98 narrow-gap midpoint", narrow_seeds, narrow_out.notes)

    # The offset utility still supports an explicit 0.1. A 30-wide,
    # 0.15-thin U must not scale that rise with its diagonal: the old formula
    # would jump 0.30 up and land inside a CPDG region above the K98.
    wide = Drawing()
    wide_rec = k98_u(wide, "wide", 0.0, 30.0, y0=-20.0, y1=-19.85)
    rev = Drawing()
    rev_rec = k98_u(rev, "wide", 0.0, 30.0, y0=-20.0, y1=-19.85, reverse=True)
    stair = Drawing()
    stair.add("step", "LWPOLYLINE", "K98", (0.0, -20.0, 30.0, -19.0), closed=False)
    stair.ents["step"]["pairs"].extend([
        (10, [0.0, -19.0]), (10, [0.0, -20.0]), (10, [10.0, -20.0]),
        (10, [10.0, -19.5]), (10, [30.0, -19.5]), (10, [30.0, -19.0])])
    vee = Drawing()
    vee.add("v", "LWPOLYLINE", "K98", (0.0, -20.0, 30.0, -19.0), closed=False)
    vee.ents["v"]["pairs"].extend([
        (10, [0.0, -19.0]), (10, [15.0, -20.0]), (10, [30.0, -19.0])])
    wall = Drawing()
    wall.add("wall", "LWPOLYLINE", "K98", (0.0, -20.0, 0.0, -19.0), closed=False)
    wall.ents["wall"]["pairs"].extend([(10, [0.0, -19.0]), (10, [0.0, -20.0])])
    wh, we, _ = drawing_host(wide)
    rh, re, _ = drawing_host(rev)
    sh, se, _ = drawing_host(stair)
    vh, ve, _ = drawing_host(vee)
    bh, be, _ = drawing_host(wall)
    seed = ev.invoke("cp-k98-bot", [wide_rec, 0.1], we, wh)
    assert seed is not None, "a wide U has a readable floor"
    assert round(seed[0], 6) == 15.0 and round(seed[1] - (-20.0), 9) == 0.1, seed
    assert round(seed[1], 6) != round(((-20.0 + -19.85) / 2.0), 6), (
        "the seed must sit above the floor, not at the U box centre")
    assert ev.invoke("cp-k98-bot", [wide_rec, None], we, wh) == seed, "default rise is 0.1"
    assert ev.invoke("cp-k98-bot", [rev_rec, 0.1], re, rh) == seed, "vertex order is irrelevant"
    # Connected sloped floors can have unequal segment midpoint heights.
    # Probe both a split straight floor and an asymmetric two-slope floor.
    base_pairs = [pair for pair in wide.ents["wide"]["pairs"] if pair[0] != 10]
    for floor_pts, expected_y in (
        ([[0.0, -19.85], [0.0, -20.0], [10.0, -19.98],
          [30.0, -19.94], [30.0, -19.85]], -19.87),
        ([[0.0, -19.85], [0.0, -19.95], [10.0, -20.0],
          [30.0, -19.9], [30.0, -19.85]], -19.875),
    ):
        wide.ents["wide"]["pairs"] = base_pairs + [(10, point) for point in floor_pts]
        slope_seed = ev.invoke("cp-k98-bot", [wide_rec, 0.1], we, wh)
        assert slope_seed is not None and abs(slope_seed[1] - expected_y) < 1e-9, slope_seed
        wide.ents["wide"]["pairs"] = base_pairs + [(10, point) for point in reversed(floor_pts)]
        assert ev.invoke("cp-k98-bot", [wide_rec, 0.1], we, wh) == slope_seed
    for helper, locals_ in (("kb-bottom", ("sa",)), ("cp-k98-bot", ("sa",))):
        params = ev.read_form(load_source()(helper))[2]
        assert all(name in params[params.index("/") + 1:] for name in locals_), helper
    assert ev.invoke("cp-k98-bot", [["step", 0.0, -20.0, 30.0, -19.0], 0.1], se, sh) is None, (
        "a competing floor height refuses")
    vseed = ev.invoke("cp-k98-bot", [["v", 0.0, -20.0, 30.0, -19.0], 0.1], ve, vh)
    assert vseed is not None and round(vseed[1] - (-20.0), 9) == 0.1, vseed
    assert ev.invoke("cp-k98-bot", [["wall", 0.0, -20.0, 0.0, -19.0], 0.1], be, bh) is None, (
        "a missing floor refuses instead of falling back to the box centre")

    # ---- One K98 run: real seeds, local exclusion, K98 role layers. ----
    site = k98_site()
    # A contour enclosing the K98 floor blocks lin, even with a good floor above.
    k98_out(site, "cpdg_lin", "566_CPDG_TC", k98_rect(-3.0, -20.5, 0.0, -19.5))
    # A concave prior K98 outline whose box contains lout's midpoint but whose
    # actual region does not: actual-contour exclusion coverage stays intact.
    k98_out(site, "old_concave", "566_K98_LDXKC",
            [(-10.0, -20.5), (-6.0, -20.5), (-6.0, -20.2), (-9.5, -20.2),
             (-9.5, -19.0), (-10.0, -19.0)])
    # The same XY as rin's seed, but in another drawing space.
    k98_out(site, "cpdg_space", "566_CPDG_TC", k98_rect(0.0, -20.5, 3.0, -19.5),
            space="Layout2")
    # A TC outline over rout's seed is the wrong role for an LDXKC job.
    k98_out(site, "cpdg_role", "566_CPDG_TC", k98_rect(8.0, -20.5, 16.0, -19.5))
    sources = ("stext", "sdong", "stk", "lout", "lin", "rin", "rout")
    prior = ("cpdg_lin", "old_concave", "cpdg_space", "cpdg_role",
             "floor_lout", "floor_lin", "floor_rin", "floor_rout")
    before = bo_frozen(site, sources + prior)
    helpers, env, out, stream = bo_host(site)
    made = []
    base_make = env["entmake"]

    def record_layer(pairs):
        made.append(list(pairs))
        return base_make(pairs)

    env["entmake"] = record_layer
    env["kind"] = "K98"
    run_body("cp-bo-run", env, helpers)

    requests = bo_requests(stream)
    assert len(requests) == 3, (stream, out.notes)
    seeds = sorted(tuple(round(value, 6) for value in request[7])
                   for request in requests)
    assert seeds == [(-8.0, -19.8, 0.0), (1.5, -19.8, 0.0),
                     (12.0, -19.8, 0.0)], seeds
    owners = {-8.0: "lout", 1.5: "rin", 12.0: "rout"}
    for request in requests:
        assert request[1:4] == ["_A", "_B", "_N"], request
        assert request[5] == "" and request[6] == "" and request[8] == "", request
        bset = [str(name) for name in request[4]]
        source = owners[round(request[7][0], 6)]
        assert source in bset, (source, bset)
        assert all(bo_layer(site, name) not in (
            "566_CPDG_LDXKC", "566_CPDG_TC", "566_K98_LDXKC", "566_K98_TC")
            for name in bset), bset
    made_layers = {}
    for pairs in made:
        if any(pair[0] == 0 and pair[1] == "LAYER" for pair in pairs):
            layer = next(pair[1] for pair in pairs if pair[0] == 2)
            made_layers[layer] = next(pair[1] for pair in pairs if pair[0] == 62)
    # The concave prior result already owns LDXKC; only the missing TC layer is created.
    assert made_layers == {"566_K98_TC": 6}, made_layers
    created_lays = sorted(bo_layer(site, name) for name in out.created)
    assert created_lays == ["566_K98_LDXKC", "566_K98_LDXKC", "566_K98_TC"], created_lays
    for name in out.created:
        pairs = site.ents[str(name)]["pairs"]
        assert (62, 6) in pairs, pairs
        assert not any(pair[0] == 420 for pair in pairs), pairs
    assert all(abs(request[7][0] - (-1.5)) > 1e-6 for request in requests), (
        "a matching CPDG region must skip the K98 job")
    assert any("đã bo 3" in str(note) for note in out.notes), out.notes
    assert any("Bỏ qua K98" in str(note) for note in out.notes), out.notes
    assert bo_frozen(site, sources + prior) == before, "a source or prior result changed"

    # ---- The real bo k98 button captures and dispatches the real wrapper. ----
    ui = k98_site()
    uh, ue, uo, ustream = bo_host(ui)
    wrapper = load_source()("h566-op-bok98")
    assert '(cp-bo-run "K98")' in wrapper, wrapper
    mode = ev.read_form(wrapper)[3][1]

    def dispatch():
        # The mode comes from the real wrapper; the shared worker runs in place
        # so its dynamic *CP-K98-WHY* writes survive like native AutoLISP.
        ue["kind"] = mode
        run_body("cp-bo-run", ue, uh)

    ue["h566-op-bok98"] = dispatch
    # Normal GUI entry starts with no ambient zone; gui-op's local zone owns the
    # captured set and unwinds back to nil when the button returns.
    ue["*gui-zone*"] = None
    uo.points = [list(ue["*gui-win*"][0])]
    uo.corners = [list(ue["*gui-win*"][1])]
    ue["gui-op"]("bok98")
    urequests = bo_requests(ustream)
    assert len(urequests) == 4, (ustream, uo.notes)
    useeds = sorted(tuple(round(value, 6) for value in request[7])
                    for request in urequests)
    assert useeds == [(-8.0, -19.8, 0.0), (-1.5, -19.8, 0.0),
                      (1.5, -19.8, 0.0), (12.0, -19.8, 0.0)], useeds
    assert ue["*gui-from*"] is None and ue["*gui-win*"] is None
    assert ue["*gui-zone*"] is None

    # ---- Prior K98 results: same-role duplicates are skipped, and CPDG stays
    # ---- on its own centre seeds and layers after a K98 run.
    dups = k98_site()
    k98_out(dups, "old_tc", "566_K98_TC", k98_rect(-3.0, -20.5, 0.0, -19.5))
    k98_out(dups, "old_concave", "566_K98_LDXKC",
            [(-10.0, -20.5), (-6.0, -20.5), (-6.0, -20.2), (-9.5, -20.2),
             (-9.5, -19.0), (-10.0, -19.0)])
    dbefore = bo_frozen(dups, ("lout", "lin", "rin", "rout", "old_tc", "old_concave"))
    dh, de, do, dstream = bo_host(dups)
    de["kind"] = "K98"
    run_body("cp-bo-run", de, dh)
    drequests = bo_requests(dstream)
    assert len(drequests) == 3, (dstream, do.notes)
    dseeds = sorted(round(request[7][0], 6) for request in drequests)
    assert dseeds == [-8.0, 1.5, 12.0], dseeds
    assert all(abs(request[7][0] - (-1.5)) > 1e-6 for request in drequests), (
        "an earlier K98 result at the same seed must not be duplicated")
    assert any("để nguyên 1" in str(note) for note in do.notes), do.notes
    assert bo_frozen(dups, ("lout", "lin", "rin", "rout", "old_tc", "old_concave")) == dbefore

    cpdg = bo_site()
    for name in ("old_tc", "old_concave"):
        pts = ent_pts(dups.ents[name])
        k98_out(cpdg, name, bo_layer(dups, name), pts)
    cbefore = bo_frozen(cpdg, tuple(cpdg.ents))
    ch, ce, co, cstream = bo_host(cpdg)
    ce["kind"] = "CPDG"
    run_body("cp-bo-run", ce, ch)
    crequests = bo_requests(cstream)
    assert len(crequests) == 4, (cstream, co.notes)
    assert all(abs(request[7][1] - (-19.5)) < 1e-6 for request in crequests), (
        "CPDG keeps its existing box-centre seed")
    clayers = sorted(bo_layer(cpdg, name) for name in co.created)
    assert clayers == ["566_CPDG_LDXKC", "566_CPDG_LDXKC",
                       "566_CPDG_TC", "566_CPDG_TC"], clayers
    for request in crequests:
        assert all(bo_layer(cpdg, str(name)) not in ("566_K98_LDXKC", "566_K98_TC")
                   for name in request[4]), request
    assert bo_frozen(cpdg, tuple(cbefore)) == cbefore
    assert bo_frozen(dups, ("lout", "lin", "rin", "rout", "old_tc", "old_concave")) == dbefore

    print("PASS: bo k98 uses the midpoint between the actual U floor and the"
          " pre-run same-X CPDG bottom, including a 0.015425 gap; keeps full"
          " role classification, dialog capture, prior-result/concave exclusions,"
          " same-space/same-role ownership and ACI 6; CPDG keeps centre seeds")
    print("OFFLINE ONLY: bounded Lisp/host stubs; AutoCAD was not run and no"
          " drawing, DWG or native boundary was touched")


def case_k98_midgap_guard():
    """Real Lisp geometry and worker: signed gaps, identity, no fallback or lost refusal."""
    site = bo_site()
    k98_out(site, "floor", "566_CPDG_TC", k98_rect(-3.0, -19.9, 0.0, -19.5))
    h, e, _, _ = bo_host(site)
    rows = ev.invoke("cp-reg-dongs", [e["*gui-win*"], ["LYTRINH"]], e, h)
    marker = str(ev.invoke("cp-reg-tdot", [rows[0][1]], e, h))
    native_owner = e["vla-get-ownerid"]
    e["vla-get-ownerid"] = lambda en: None if str(en) == marker else native_owner(en)
    cached = ev.invoke("cp-k98-cpdg-cache", [
        [[rows[0][0], "566_CPDG_TC", ["floor", -3.0, -19.9, 0.0, -19.5]]], rows
    ], e, h)
    assert cached is None and e.get("*cp-k98-why*") == "khong-doc-duoc-owner-tram-k98", (
        "unknown registered OwnerID must refuse, not become a local missing floor",
        cached, e.get("*cp-k98-why*"))

    def vertices(site, name, points):
        ent = site.ents[name]
        ent["pairs"] = [pair for pair in ent["pairs"] if pair[0] != 10]
        ent["pairs"].extend((10, list(point)) for point in points)
        ent["box"] = (min(p[0] for p in points), min(p[1] for p in points),
                      max(p[0] for p in points), max(p[1] for p in points))

    def station(site, dx=0.0, dy=0.0, prefix="", objects=True):
        site.add(prefix + "stext", "TEXT", "LYTRINH",
                 (dx - 0.6, dy - 1.0, dx + 0.6, dy), text="Km35+40.00", text_x=dx)
        site.add(prefix + "sdong", "LINE", "DONG", (dx, dy - 100.0, dx, dy))
        site.add(prefix + "stk", "TEXT", "TEXTK",
                 (dx - 0.6, dy - 1.0, dx + 0.6, dy), text="TK", text_x=dx)
        if objects:
            for name, x0, x1 in (("lout", -10, -6), ("lin", -3, 0),
                                 ("rin", 0, 3), ("rout", 8, 16)):
                k98_u(site, prefix + name, dx + x0, dx + x1, dy - 20, dy - 19)
        assert register_guide(site, prefix + "sdong", prefix + "stext", tk=False)

    def floor_site(gap, top=-19.5):
        site = bo_site()
        k98_out(site, "floor", "566_CPDG_TC", k98_rect(-3, -20 + gap, 0, top))
        return site

    def worker(site, expected=(), why=None, adjust=None, window=None):
        before = bo_frozen(site, tuple(site.ents))
        layers = repr(site.lay_state)
        h, e, out, stream = bo_host(site)
        if window:
            e["*gui-win*"] = window
        if adjust:
            adjust(e)
        e["kind"] = "K98"
        run_body("cp-bo-run", e, h)
        seeds = sorted(tuple(request[7]) for request in bo_requests(stream))
        assert len(seeds) == len(expected) and all(
            abs(a - b) < 1e-8 for got, want in zip(seeds, sorted(expected))
            for a, b in zip(got, want)), (seeds, expected, out.notes)
        assert e.get("*cp-k98-why*") == why, (e.get("*cp-k98-why*"), why, out.notes)
        assert bo_frozen(site, tuple(before)) == before, "source/prior contour mutated"
        assert len(out.created) == len(expected)
        if not expected:
            assert stream == [] and repr(site.lay_state) == layers, (stream, site.lay_state)
            assert any((why or "Không có K98 đủ điều kiện") in str(note)
                       for note in out.notes), out.notes
        for request in bo_requests(stream):
            assert all(not bo_layer(site, name).startswith(("566_CPDG_", "566_K98_"))
                       for name in request[4]), request
        return h, e, out, stream

    # Full worker, narrow through wide; zero/negative/tolerance gaps skip locally.
    for gap in (0.015425, 0.05, 0.1, 0.4, 0.0, -0.05, 1e-6, 2e-6):
        expected = [(-1.5, -20 + gap / 2, 0)] if gap > 2e-6 else []
        worker(floor_site(gap), expected)
    worker(bo_site())  # no CPDG and no fallback to arbitrary walls/old K98
    # The same 2e-6 threshold must not grow into a positive gap by subtracting
    # two survey-sized coordinates (a few ulps can change that comparison).
    for gap in (2e-6, 0.015425):
        site = Drawing()
        station(site, 439000.0, 2443000.0)
        k98_out(site, "floor", "566_CPDG_TC",
                k98_rect(438997.0, 2442980.0 + gap, 439000.0, 2442980.5))
        worker(site, [(438998.5, 2442980.0 + gap / 2, 0)] if gap > 2e-6 else [],
               window=[[438950, 2442900], [439050, 2443100]])

    # Split/sloped floors, a shared bottom vertex, off-centre CPDG X, survey units,
    # and reversed vertices/contours. Heights are checked at K98 X, not CPDG mid-X.
    for dx, dy in ((0.0, 0.0), (439000.0, 2443000.0)):
        for reverse in (False, True):
            site = Drawing()
            station(site, dx, dy)
            upoints = [(-3, -19.5), (-3, -20.1), (-1.5, -20.07),
                       (0, -20.04), (0, -19.5)]
            cpoints = [(-4, -19.9), (-1.5, -19.775), (0, -19.7),
                       (0, -19.3), (-4, -19.3)]
            vertices(site, "lin", [(dx + x, dy + y) for x, y in
                                   (reversed(upoints) if reverse else upoints)])
            k98_out(site, "floor", "566_CPDG_TC", [(dx + x, dy + y) for x, y in
                    (reversed(cpoints) if reverse else cpoints)])
            k98_out(site, "far", "566_CPDG_TC",
                    k98_rect(dx - 3, dy - 19.6, dx, dy - 19.3))
            if reverse:
                site.ents = dict(reversed(list(site.ents.items())))
            _, _, _, stream = worker(site, [(dx - 1.5, dy - 19.9225, 0)],
                window=[[dx - 50, dy - 100], [dx + 50, dy + 100]])
            assert dy - 20.07 < bo_requests(stream)[0][7][1] < dy - 19.775

    # A bounding box containing X is not a hit on an actual edge at that X.
    site = bo_site()
    k98_out(site, "notch", "566_CPDG_TC",
            [(-3, -19.9), (-2, -19.9), (-2, -19.5), (-1, -19.5),
             (-1, -19.9), (0, -19.9), (0, -19.3), (-3, -19.3)])
    # The notch does have a real bottom at -19.5, not the bbox minimum -19.9.
    worker(site, [(-1.5, -19.75, 0)])
    h, e, _, _ = bo_host(bo_site())
    assert ev.invoke("cp-k98-cpdg-floor", [[-1.5, -20, 0],
        [[[-4, -19], [-3, -18]], [[-3, -18], [-4, -18]],
         [[-4, -18], [-4, -19]]]], e, h) is None

    outside_edges = bo_site()
    k98_out(outside_edges, "bbox_only", "566_CPDG_TC",
            [(-4, -19.9), (-3.1, -19.8), (-4, -19.5)])
    outside_edges.ents["bbox_only"]["box"] = (-4, -19.9, 0, -19.5)
    worker(outside_edges)

    # Nearest bottom wins before sign filtering. Never substitute an upward exit.
    for near, top, expected in ((0.05, -19.9, [(-1.5, -19.975, 0)]),
                                (-0.05, -20.01, []), (0.0, -19.9, []),
                                (1e-6, -19.9, []), (2e-6, -19.9, []), (-0.05, -19.5, []),
                                (-2.0, -19.9, [])):
        for reverse in (False, True):
            site = floor_site(near, top=top)
            k98_out(site, "far", "566_CPDG_TC", k98_rect(-3, -19.6, 0, -19.3))
            if reverse:
                site.ents = dict(reversed(list(site.ents.items())))
            worker(site, expected)
    # The nearest positive bottom is outside a blocking contour, and so is its
    # midpoint. A higher lobe still intersects the vertical path and blocks it.
    site = floor_site(0.4, top=-19.3)
    k98_out(site, "blocker", "566_CPDG_TC",
            [(-3, -20.8), (0, -20.8), (0, -20.7), (-2, -20.7),
             (-2, -19.95), (0, -19.95), (0, -19.9), (-3, -19.9)])
    worker(site)
    for reverse in (False, True):
        tied = floor_site(0.05)
        k98_out(tied, "same_floor", "566_CPDG_TC", k98_rect(-3, -19.95, 0, -19.4))
        if reverse:
            tied.ents = dict(reversed(list(tied.ents.items())))
        worker(tied, why="day-cpdg-khong-duy-nhat")
    malformed = bo_site()
    k98_out(malformed, "crossed", "566_CPDG_TC",
            [(-3, -19.9), (0, -19.3), (-3, -19.3), (0, -19.9)])
    worker(malformed, why="hinh-hoc-cpdg-khong-xac-dinh")
    curved = floor_site(0.1)
    curved.ents["floor"]["pairs"].append((42, 0.25))
    worker(curved, why="hinh-hoc-cpdg-khong-xac-dinh")

    # Wrong role/OwnerID/layout, hidden, uncaptured and non-CPDG results cannot
    # supply bottoms. A closer ineligible surface must not hide valid evidence.
    for kind in ("role", "owner", "layout", "hidden", "zone", "prior-k98", "other"):
        for good in (False, True):
            site = bo_site()
            layer = {"role": "566_CPDG_LDXKC", "prior-k98": "566_K98_TC",
                     "other": "UNRELATED"}.get(kind, "566_CPDG_TC")
            k98_out(site, "wrong", layer, k98_rect(-3, -19.95, 0, -19.9),
                    space="Layout2" if kind == "layout" else None)
            if kind == "owner":
                site.ents["wrong"]["owner"] = "different-OwnerID-same-Model-layout"
                site.ents["wrong"]["pairs"].append((410, "Model"))
            if kind == "hidden":
                site.ents["wrong"]["pairs"].append((60, 1))
            if good:
                k98_out(site, "good", "566_CPDG_TC", k98_rect(-3, -19.6, 0, -19.3))
            adjust = (lambda e: e.update({"*gui-zone*": [name for name in e["*gui-zone*"]
                                                        if str(name) != "wrong"]})) if kind == "zone" else None
            worker(site, [(-1.5, -19.8, 0)] if good else [], adjust=adjust)
    # Same registered station and nominal layer but unknown ownership is global.
    unknown = floor_site(0.1)
    unknown.ents["floor"]["owner"] = None
    worker(unknown, why="khong-doc-duoc-owner-cpdg")
    unknown = floor_site(0.1)
    unknown.ents["lin"]["owner"] = None
    worker(unknown, why="khong-doc-duoc-owner-k98")

    # Actual points must be in the window AND disk, even if entity boxes touch.
    worker(floor_site(20.2, top=0.5), window=[[-50, -100], [50, 0.1]])
    site = floor_site(0.1)
    vertices(site, "lin", [(-3, -19), (-3, -23), (-1.5, -23), (0, -23), (0, -19)])
    worker(site, adjust=lambda e: e.update({"*cpdg-rad*": 22.0}))
    site = bo_site()
    k98_out(site, "outside_disk", "566_CPDG_TC",
            [(-3, 99), (0, 101.2), (0, 102), (-3, 102)])
    worker(site, window=[[-50, -100], [50, 200]])

    # A CPDG bbox can be owned by another registered station even though its
    # actual edge crosses this U's X. Do not scan around the matched snapshot.
    for good in (False, True):
        site = bo_site()
        station(site, 50, prefix="second_", objects=False)
        k98_out(site, "other_station", "566_CPDG_TC",
                [(-3, -19.95), (105, -19.95), (105, -19.9), (-3, -19.9)])
        if good:
            k98_out(site, "good", "566_CPDG_TC", k98_rect(-3, -19.6, 0, -19.3))
        worker(site, [(-1.5, -19.8, 0)] if good else [],
               window=[[-50, -100], [160, 100]])

    # Mixed stations/jobs: missing floor, missing CPDG and a nonpositive gap are
    # local skips. Full-population roles survive both station/entity orders.
    for reverse in (False, True):
        site = bo_site()
        station(site, 300, prefix="second_")
        expected = []
        for dx, prefix in ((0, ""), (300, "second_")):
            vertices(site, prefix + "lin", [(dx - 3, -19), (dx - 2.5, -21),
                                           (dx - 2, -23), (dx, -30)])
            k98_u(site, prefix + "missing_cpdg", dx - 1, dx)
            for name, x0, x1, gap, role in (("lout", -10, -6, 0.05, "LDXKC"),
                                           ("rout", 8, 16, 0.1, "LDXKC"),
                                           ("rin", 0, 3, -0.05, "TC")):
                k98_out(site, prefix + "floor_" + name, "566_CPDG_" + role,
                        k98_rect(dx + x0, -20 + gap, dx + x1, -19.5))
                if gap > 0:
                    expected.append((dx + (x0 + x1) / 2, -20 + gap / 2, 0))
        if reverse:
            site.ents = dict(reversed(list(site.ents.items())))
        worker(site, expected, window=[[-50, -100], [350, 100]])

    # Ambiguity refuses the whole request, including good jobs/stations later.
    for reverse in (False, True):
        site = floor_site(0.1)
        station(site, 40, prefix="second_", objects=False)
        k98_out(site, "ambiguous_owner", "566_CPDG_TC",
                k98_rect(-3, -19.9, 43, -19.5))
        if reverse:
            site.ents = dict(reversed(list(site.ents.items())))
        worker(site, why="so-huu-tram-khong-xac-dinh", window=[[-50, -100], [100, 100]])
        site = floor_site(0.1)
        vertices(site, "lout", [(-10, -19), (-10, -20), (-9, -20),
                                (-9, -19.5), (-6, -19.5), (-6, -19)])
        if reverse:
            site.ents = dict(reversed(list(site.ents.items())))
        worker(site, why="day-k98-khong-duy-nhat")

    # Snapshot/bucket/edge preparation happens once, not once per U. Wrappers
    # count the original defuns; no geometry or classification is substituted.
    site = k98_site()
    before = bo_frozen(site, tuple(site.ents))
    h, e, out, stream = bo_host(site)
    counts = {"bc-gather": 0, "cp-out-recs": 0, "cp-out-buckets": 0}
    cache_calls = []
    edges = []
    preparing = False
    native_cache = e["cp-k98-cpdg-cache"]

    def prepared_cache(*values):
        nonlocal preparing
        cache_calls.append(True)
        preparing = True
        try:
            return native_cache(*values)
        finally:
            preparing = False

    e["cp-k98-cpdg-cache"] = prepared_cache

    def counted(name):
        original = h.pop(name, None)
        native = e.get(name)
        if original:
            h["counted-" + name] = original

        def call(*values):
            if name == "kg-segs":
                if preparing:
                    edges.append(str(values[0]))
            else:
                counts[name] += 1
            return (ev.invoke("counted-" + name, list(values), e, h)
                    if original else native(*values))
        e[name] = call

    for name in (*counts, "kg-segs"):
        counted(name)
    e["kind"] = "K98"
    run_body("cp-bo-run", e, h)
    assert len(bo_requests(stream)) == 4, (stream, out.notes)
    assert counts == {"bc-gather": 1, "cp-out-recs": 1, "cp-out-buckets": 1}, counts
    # Existing cp-out-at/cp-pocket still read geometry for exclusion/boundary;
    # the new floor-evidence preparation, specifically, reads each contour once.
    assert len(cache_calls) == 1, cache_calls
    assert sorted(edges) == ["floor_lin", "floor_lout", "floor_rin", "floor_rout"], edges
    assert bo_frozen(site, tuple(before)) == before

    # Preserve an existing refusal even across direct producer/helper calls.
    h, e, _, _ = bo_host(floor_site(0.1))
    e["*cp-k98-why*"] = "preexisting-refusal"
    assert ev.invoke("cp-k98-bot-jobs", [[], [[0, 0]], 100, rows, []], e, h) is None
    ev.invoke("cp-k98-bot", [["lin", -3, -20, 0, -19], 0.0], e, h)
    assert e["*cp-k98-why*"] == "preexisting-refusal"
    print("PASS: K98 signed midpoint gaps, actual sloped/joint/survey floors, nearest"
          " bottom/top-exit/blocker/tie guards, registered OwnerID/role/station/zone"
          " identity and two-order multi-station local continuation; no source mutation")


def case_bo_k98_colors():
    site = Drawing()
    for name, layer in (("a", "566_CPDG_LDXKC"), ("b", "566_CPDG_TC"),
                        ("c", "566_K98_LDXKC"), ("d", "566_K98_TC"),
                        ("e", "H566_BO")):
        site.add(name, "LWPOLYLINE", "0", (0.0, 0.0, 1.0, 1.0), closed=True)
        site.ents[name]["pairs"].append((420, 0xFFFFFF))
    helpers, env, _ = drawing_host(site)
    for name, layer, aci in (("a", "566_CPDG_LDXKC", 4), ("b", "566_CPDG_TC", 4),
                             ("c", "566_K98_LDXKC", 6), ("d", "566_K98_TC", 6),
                             ("e", "H566_BO", 7)):
        ev.invoke("h566-retag", [Ename(name), layer], env, helpers)
        pairs = site.ents[name]["pairs"]
        assert (62, aci) in pairs, (name, pairs)
        assert not any(pair[0] == 420 for pair in pairs), (
            "an inherited TrueColor must not override the material ACI")
        assert bo_layer(site, name) == layer, name
    for layer, aci in (("566_CPDG_LDXKC", 4), ("566_CPDG_TC", 4),
                       ("566_K98_LDXKC", 6), ("566_K98_TC", 6), ("H566_BO", 7)):
        assert ev.invoke("cp-mat-aci", [layer], env, helpers) == aci, layer

    # New material layers get the same visible colour, and an existing result
    # layer is reused without recolouring it.
    made = []
    base_make = env["entmake"]

    def record(pairs):
        made.append(list(pairs))
        return base_make(pairs)

    env["entmake"] = record
    for layer in ("566_CPDG_LDXKC", "566_CPDG_TC", "566_K98_LDXKC", "566_K98_TC"):
        assert ev.invoke("cp-lay", [layer, ev.invoke("cp-mat-aci", [layer], env, helpers)],
                         env, helpers) == layer
    colors = {}
    for pairs in made:
        layer = next(pair[1] for pair in pairs if pair[0] == 2)
        colors[layer] = next(pair[1] for pair in pairs if pair[0] == 62)
    assert colors == {"566_CPDG_LDXKC": 4, "566_CPDG_TC": 4,
                      "566_K98_LDXKC": 6, "566_K98_TC": 6}, colors
    assert ev.invoke("cp-lay", ["566_K98_TC", 6], env, helpers) == "566_K98_TC"
    assert len(made) == 4, "an existing layer is reused, not recreated"

    # Generic selected-layer KL export reads each K98 result layer on its own.
    def export_site(layer, area, name):
        drawing = Drawing()
        drawing.add("txt", "TEXT", "LYTRINH", (34999.4, 100.0, 35000.6, 102.0),
                    text="Km35+0.00")
        drawing.add("dong", "LINE", "DONG", (35000.0, 0.0, 35000.0, 100.0))
        drawing.add(name, "LWPOLYLINE", layer, (34988.0, 60.0, 35000.0, 80.0),
                    closed=True, area=area)
        return drawing

    for layer, area in (("566_K98_LDXKC", 240.0), ("566_K98_TC", 120.0)):
        drawing = export_site(layer, area, "out")
        frozen = repr((drawing.ents["out"]["pairs"], drawing.ents["out"]["box"]))
        cells = row(run(drawing, ["LYTRINH"], ["DONG"], [layer],
                        [[34980.0, 95.0], [35020.0, 110.0]], 40.0))
        assert cells == ["Km35+0.00", "35000.000", "%.3f" % area], (layer, cells)
        assert repr((drawing.ents["out"]["pairs"], drawing.ents["out"]["box"])) == frozen

    print("PASS: new CPDG results are sky blue/cyan ACI 4, new K98 results ACI 6, the shared"
          " BOCAT caller stays ACI 7, inherited TrueColor is cleared, new"
          " material layers carry the same colour while existing layers are"
          " reused, and each K98 result layer exports independently without"
          " touching its source")
    print("OFFLINE ONLY: bounded Lisp/host stubs; AutoCAD and Excel were not run")


# ---- bo lop dap: midpoint of the Taluy-to-bottom gap, green 566_LOPDAP. ----

def dap_bottom(site, y=-22.0, x0=0.0, x1=30.0, name="daydap", layer="DAYDAP"):
    """One real Đáy đắp edge under the Taluy, inside the station circle."""
    site.add(name, "LINE", layer, (x0, y, x1, y))
    return site


def dap_site(reverse=False, sloped=False):
    """The shared K98 section plus one open Taluy source on its own layer."""
    site = dap_bottom(bo_site())
    if sloped:
        pts = [(0.0, -19.0), (0.0, -20.0), (10.0, -19.98),
               (30.0, -19.94), (30.0, -19.0)]
    else:
        pts = [(0.0, -19.0), (0.0, -20.0), (30.0, -20.0), (30.0, -19.0)]
    if reverse:
        pts = list(reversed(pts))
    xs = [point[0] for point in pts]
    ys = [point[1] for point in pts]
    site.add("taluy", "LWPOLYLINE", "TALUY", (min(xs), min(ys), max(xs), max(ys)),
             closed=False)
    site.ents["taluy"]["pairs"].extend((10, [x, y]) for x, y in pts)
    return site


def dap_run(site, answers=()):
    helpers, env, out, stream = bo_host(site)
    env["kind"] = "DAP"
    out.reals = list(answers)
    run_body("cp-bo-run", env, helpers)
    return helpers, env, out, stream


def dap_seed(stream):
    requests = bo_requests(stream)
    assert len(requests) == 1, (stream, )
    return [round(value, 6) for value in requests[0][7]]


def case_dap_complete_cell():
    """Retain the historical cp-dap-pt cell-coverage contract.

    The live Bo K95 route now traces source edges. This direct helper fixture
    remains because the legacy function and its callers are still present.
    """
    d = Drawing()
    segs = (
        ("low", (10.0, -0.5), (13.95, -0.5)),
        ("cap", (13.95, -0.5), (14.0, -0.45)),
        ("right", (14.0, -0.45), (14.0, 2.0)),
        ("floor", (10.0, 0.0), (14.0, 0.0)),
        ("left", (10.0, -0.5), (10.0, 2.0)),
        # One more wall of the same covering cell, outside the seed's face.
        ("far", (30.0, 0.0), (33.0, 2.0)),
    )
    for name, a, b in segs:
        d.add(name, "LINE", "SEC", (min(a[0], b[0]), min(a[1], b[1]),
                                    max(a[0], b[0]), max(a[1], b[1])))
        d.ents[name]["pairs"].extend([(10, list(a)), (11, list(b))])
    recs = [[Ename(name), *d.ents[name]["box"]] for name in d.ents]
    h, e, _ = drawing_host(d)
    seed = [12.0, -0.1, 0.0]
    pocket = ev.invoke("cp-pocket", [recs, seed], e, h)
    assert pocket is not None, "the fixture cell must produce a ray pocket"
    assert len(pocket[0]) == 4, pocket[0]
    assert not any(str(item[0]) == "cap" for item in pocket[0]), (
        "the short cap must be the segment the sampled rays omit", pocket[0])
    # The set is the seed's face, not the cell: the cap comes in, `far` stays out.
    full = ev.invoke("cp-dap-pt", [recs, seed, recs, []], e, h)
    assert full is not None and len(full[0]) == 5, full
    assert any(str(item[0]) == "cap" for item in full[0]), full[0]
    assert not any(str(item[0]) == "far" for item in full[0]), (
        "a wall outside the seed's face box must not enter the boundary set",
        full[0])
    print("PASS: historical cp-dap-pt face helper keeps the short closing cap"
          " and excludes the distant wall; this helper is not the live Bo K95 route")


def case_dap_source_walls():
    """Retain direct helper coverage without treating it as the live route."""
    # Live tracing reads visible locked sources; no BOUNDARY wall list is built.
    # The end-to-end Bo K95 fixture asserts this in case_dap_clockwise_tracer.
    # The Taluy is mandatory to this historical helper even when the pocket misses it.
    d = Drawing()
    walls = (("top", (0.0, 0.0), (10.0, 0.0)),
             ("left", (0.0, 0.0), (0.0, -6.0)),
             ("right", (10.0, 0.0), (10.0, -6.0)),
             ("bottom", (0.0, -6.0), (10.0, -6.0)),
             ("taluy", (0.0, -3.0), (10.0, -3.0)))
    for name, a, b in walls:
        d.add(name, "LINE", "TALUY" if name == "taluy" else "SEC",
              (min(a[0], b[0]), min(a[1], b[1]),
               max(a[0], b[0]), max(a[1], b[1])))
        d.ents[name]["pairs"].extend([(10, list(a)), (11, list(b))])
    recs = [[Ename(name), *d.ents[name]["box"]] for name in d.ents
            if name != "taluy"]
    taluy = [Ename("taluy"), *d.ents["taluy"]["box"]]
    h, e, _ = drawing_host(d)
    seed = [5.0, -4.5, 0.0]
    pkt = ev.invoke("cp-dap-pt", [recs, seed, recs, [taluy]], e, h)
    assert pkt is not None, "the face must still be built"
    assert "taluy" in [str(item[0]) for item in pkt[0]], (
        "the job's own Taluy must be a wall", [str(it[0]) for it in pkt[0]])
    print("PASS: historical cp-dap-pt retains direct source-wall coverage;"
          " this helper is separate from live Bo K95 tracing")


def case_dap_native_audit():
    """Audit native facts, not a synthetic claim that BOUNDARY bleeding is fixed."""
    body = load_source()
    body("cp-dap-audit")  # RED before instrumentation, not a native-contour oracle.
    for z, gap in ((0.0, 0.0), (2.5, 0.0), (2.5, 0.0001)):
        site = dap_site()
        site.ents["taluy"]["pairs"].extend([(38, z), (210, [0.0, 0.0, 1.0])])
        site.add("join", "LINE", "JOIN", (gap, -30.0, gap, -18.0))
        site.ents["join"]["pairs"] = [(0, "LINE"), (5, "JOIN-H"), (8, "JOIN"),
                                      (10, [gap, -30.0, z]), (11, [gap, -18.0, z])]
        for name, handle, x0, space in (("peer", "PEER-H", 30., "Model"),
                                         ("foreign", "FOREIGN-H", 30., "Layout1"),
                                         ("distant", "DISTANT-H", 300., "Model")):
            site.add(name, "LINE", "TALUY", (x0, -19., x0 + 5., -18.))
            site.ents[name]["pairs"] = [(0, "LINE"), (5, handle), (8, "TALUY"),
                (10, [x0, -19., z]), (11, [x0 + 5., -18., z]), (410, space)]
        h, e, out, stream = bo_host(site)
        # Independent native WCS reads retain elevation; the real core helper
        # still uses LW XY OCS with fallback Z=0. No native face is simulated.
        def points(en):
            ent = site.ents[str(en)]
            elev = next((p[1] for p in ent["pairs"] if p[0] == 38), 0.0)
            return [list(p[:2]) + [p[2] if len(p) > 2 else elev] for p in ent_pts(ent)]

        def closest(en, pt):
            choices = []
            ps = points(en)
            for a, b in zip(ps, ps[1:]):
                delta = [v - u for u, v in zip(a, b)]
                length = sum(v * v for v in delta)
                t = max(0.0, min(1.0, sum((p - u) * d for p, u, d in
                            zip(pt, a, delta)) / length)) if length else 0.0
                q = [u + t * d for u, d in zip(a, delta)]
                choices.append((math.dist(pt, q), q))
            return min(choices)[1]

        e.update({"vlax-curve-getstartpoint": lambda en: points(en)[0],
                  "vlax-curve-getendpoint": lambda en: points(en)[-1],
                  "vlax-curve-getstartparam": lambda _en: 0.0,
                  "vlax-curve-getendparam": lambda en: len(points(en)) - 1,
                  "vlax-curve-getpointatparam": lambda en, i: points(en)[int(i)],
                  "vlax-curve-getclosestpointto": closest,
                  "distance": lambda a, b: math.dist(a, b) if len(a) == len(b)
                              else math.dist(a[:2], b[:2])})
        records = [[Ename(n), *site.ents[n]["box"]]
                   for n in ("taluy", "daydap", "join", "peer", "foreign", "distant")]
        bset = [records[0][0], records[1][0]]  # The real connecting wall is omitted.
        job = ["566_LOPDAP", [15.0, -21.0, 0.0], records[0], [0.0, 0.0], records[1]]
        before = copy.deepcopy(site.ents), list(bset), dict(out.vars)
        ev.invoke("cp-dap-audit", [job, bset, records, ["TALUY"]], e, h)
        notes = "\n".join(str(n) for n in out.notes)
        assert "[DAP-AUDIT v1] Taluy in-bset=yes" in notes, notes
        assert "[DAP-AUDIT v1] Day in-bset=yes" in notes, notes
        own = next(n for n in out.notes if "Taluy in-bset=yes" in str(n))
        handle = next(p[1] for p in site.ents["taluy"]["pairs"] if p[0] == 5)
        assert all(token in own for token in ("live=yes", "LWPOLYLINE", "TALUY", handle, "210")), own
        assert f"zWCS=({z:.9f},{z:.9f})" in notes and "complete=yes" in notes, notes
        assert "core-start=(0.000000000,-19.000000000,0.000000000)" in notes, notes
        assert f"start=(0.000000000,-19.000000000,{z:.9f})" in notes, notes
        pool = next(n for n in out.notes if "Taluy start-pool " in str(n))
        assert "JOIN-H" in pool and "in-bset=no" in pool, pool
        assert f"d3={gap:.9f}" in pool, pool  # Exact contact and small open gap differ.
        sent = next(n for n in out.notes if "Taluy start-set " in str(n))
        assert "JOIN-H" not in sent, sent
        assert f"d3={math.sqrt(9.0 + z * z):.9f}" in sent and "dXY=3.000000000" in sent, sent
        assert (site.ents, bset, out.vars) == before and not stream, "audit must be read-only"
        assert not out.created and not out.edmods
        peer = next((n for n in out.notes if "Taluy-peer=PEER-H " in str(n)), "")
        assert "in-bset=no" in peer and "LINE" in peer and "TALUY" in peer, peer
        assert f"(30.000000000,-19.000000000,{z:.9f})" in peer, peer
        assert f"(35.000000000,-18.000000000,{z:.9f})" in peer, peer
        assert "Taluy-peer=FOREIGN-H" not in notes and "Taluy-peer=DISTANT-H" not in notes, notes
        out.notes.clear()
        ev.invoke("cp-dap-audit", [job, [*bset, Ename("peer")], records, ["TALUY"]], e, h)
        assert any("Taluy-peer=PEER-H in-bset=yes" in str(n) for n in out.notes), out.notes
        # An unreadable native sample must be unknown, never silently Z=0.
        out.notes.clear()
        e["vlax-curve-getpointatparam"] = lambda en, i: points(en)[0] if i == 0 else (
            _ for _ in ()).throw(ValueError("unreadable"))
        ev.invoke("cp-dap-audit", [job, [], records, ["TALUY"]], e, h)
        notes = "\n".join(str(n) for n in out.notes)
        assert "Taluy in-bset=no" in notes and "complete=no" in notes, notes
    # Diagnostics remain explicit-only; live tracing bypasses the audit helpers.
    assert "cp-dap-audit" not in body("cp-bo-run")
    params = ev.read_form(body("cp-bo-run"))[2]
    assert "*cp-quiet*" in params[params.index("/") + 1:], "quiet must unwind with the worker"
    for kind in ("CPDG", "K98"):
        _, _, sibling, _ = bo_run(bo_site() if kind == "CPDG" else k98_site(), kind)
        assert any("CPDG:" in str(note) for note in sibling.notes), (kind, sibling.notes)
    print("PASS: explicit read-only DAP audit retains WCS/gap/exact-set diagnostics;"
          " live Bo K95 tracing bypasses it and CPDG/K98 behavior remains separate")


def dap_native_geometry(site, env):
    """Exact WCS reads for declared flat synthetic/relayed Z0 linework, not BOUNDARY."""
    def points(en):
        pairs = site.ents[str(en)]["pairs"]
        normal = next((v for c, v in pairs if c == 210), [0., 0., 1.])
        if list(normal) != [0., 0., 1.]:
            raise ValueError("fixture has no tilted-OCS native model")
        z = next((v for c, v in pairs if c == 38), 0.)
        return [list(p) if len(p) == 3 else [*p, z] for p in ent_pts(site.ents[str(en)])]

    def closed(en):
        return any(c == 70 and v & 1 for c, v in site.ents[str(en)]["pairs"])

    env.update({"vlax-curve-getstartparam": lambda _en: 0.,
                "vlax-curve-getendparam": lambda en: len(points(en)) - (0 if closed(en) else 1),
                "vlax-curve-getstartpoint": lambda en: points(en)[0],
                "vlax-curve-getendpoint": lambda en: points(en)[0 if closed(en) else -1],
                "vlax-curve-getpointatparam": lambda en, i: points(en)[
                    0 if closed(en) and int(i) == len(points(en)) else int(i)]})


def dap_contour_fixture(real=False):
    """Relayed actual failure; positive is independently specified, NOT its missing shoulder."""
    if real:
        taluy = [(435453.478572404,2443086.970236119),(435465.478572404,2443080.970236120),
                 (435467.478572404,2443080.850236119),(435479.478572404,2443074.850236119),
                 (435481.478572404,2443074.730236119),(435484.076171427,2443073.431436608)]
        bottom = [(435360.321682559,2443115.758806841),(435361.018572404,2443116.475985022),
            (435361.394390262,2443116.862743947),(435362.356939813,2443116.922340380),
            (435376.038569318,2443110.081525629),(435378.038569318,2443110.381525628),
            (435394.038569318,2443102.381525628),(435396.038569318,2443102.681525628),
            (435412.038569319,2443094.681525628),(435414.038569318,2443094.981525629),
            (435430.038569318,2443086.981525628),(435432.878369318,2443086.877041342),
            (435433.278519318,2443086.476941342),(435433.678519319,2443086.476941342),
            (435434.078519318,2443086.876941342),(435437.978572404,2443087.180236119),
            (435439.978519319,2443087.220235057),(435442.228572404,2443087.265236119),
            (435442.478572404,2443087.265236119),(435442.728572404,2443087.265236119),
            (435448.478519319,2443087.150941342),(435450.478519319,2443087.110941342),
            (435450.978519319,2443087.080941342),(435451.033789311,2443087.077625142),
            (435453.028572404,2443086.080233595),(435453.028572404,2443085.080233595),
            (435455.028572404,2443085.080233595),(435455.028572404,2443084.080233596),
            (435457.028572404,2443084.080233596),(435457.028572404,2443083.080233595),
            (435459.028572404,2443083.080233595),(435459.028572404,2443082.080233596),
            (435461.028572404,2443082.080233596),(435461.028572404,2443081.077625143),
            (435463.033789311,2443081.077625143),(435465.033789311,2443080.957625142),
            (435465.033789311,2443079.957625143),(435467.033789311,2443079.957625143),
            (435467.033789311,2443078.957625143),(435469.033789311,2443078.957625143),
            (435469.033789311,2443077.957625142),(435471.033789311,2443077.957625142),
            (435471.033789311,2443076.957625142),(435473.033789311,2443076.957625142),
            (435473.033789311,2443075.957625143),(435475.033789311,2443075.957625143),
            (435475.033789311,2443074.957625142),(435477.033789311,2443074.957625142),
            (435479.033789311,2443074.837625142),(435479.033789311,2443073.837625142),
            (435481.033789311,2443073.837625142),(435481.033789311,2443072.848110206),
            (435483.012819183,2443072.848110206),(435483.012819183,2443072.548110206),
            (435484.076171427,2443073.131436608),(435484.076171427,2443073.431436608),
            (435486.078519318,2443074.529870732),(435488.567519318,2443075.379970732),
            (435490.438519319,2443075.876020733),(435492.478572404,2443076.416803245),
            (435493.445187501,2443076.673036058)]
        outline = [(435485.645760940,2443114.452022853),
                   (435408.845760935,2443114.452022853),
                   (435408.845760935,2443096.277929820), *bottom[8:56],
                   (435485.645760940,2443074.292471141)]
        seed = [435468.777371916,2443079.579230753,0.]
    else:
        taluy = [(0.,5.), (4.,4.76), (6.,4.64), (10.,2.64)]
        bottom = [(0.,0.), (4.,0.), (4.,1.), (6.,1.), (10.,1.)]
        # Specified left/right walls, upper slope+berm, and stepped lower edge.
        outline = [*taluy, *reversed(bottom)]
        seed = [5.,2.85,0.]
    site = Drawing()
    records = []
    for name, layer, pts in (("taluy", "TALUY", taluy), ("daydap", "DAYDAP", bottom)):
        xs, ys = list(zip(*pts))
        box = (min(xs),min(ys),max(xs),max(ys))
        site.add(name,"LWPOLYLINE",layer,box,closed=False)
        site.ents[name]["pairs"].extend([(38,0.),(210,[0.,0.,1.]),*((10,list(p)) for p in pts)])
        records.append([Ename(name),*box])
    return site, ["566_LOPDAP",seed,records[0],[seed[0],seed[1]+20.],records[1]], outline


def case_dap_source_extent():
    """Actual nine-path failure; analytical extra ROAD is NOT a drawing source."""
    from shapely.geometry import LineString, Point
    from shapely.ops import polygonize, unary_union

    site, job, wrong = dap_contour_fixture(True)
    top = ent_pts(site.ents["taluy"])
    bottom = ent_pts(site.ents["daydap"])
    shoulder = [(435452.728572404,2443087.015236120), top[0]]
    frame = [(435408.845760935,2443114.452022853),
             (435485.645760940,2443114.452022853),
             (435485.645760940,2443055.052022867),
             (435408.845760935,2443055.052022867)]

    def add(name, layer, points, closed=False):
        xs, ys = zip(*points)
        site.add(name, "LWPOLYLINE", layer,
                 (min(xs),min(ys),max(xs),max(ys)), closed=closed)
        site.ents[name]["pairs"].extend(
            [(38,0.),(210,[0.,0.,1.]),*((10,list(p)) for p in points)])

    add("297363E", "H566_noinetthap", bottom)
    add("25F0686", "1. Khungin", frame, True)
    add("234FF76", "STAIR", [*bottom[48:53],bottom[52]])
    add("234FF74", "STAIR", [*bottom[24:35],bottom[34]])
    add("1F8EB30", "SHOULDER", shoulder)
    add("234FF75", "STAIR", [*bottom[35:48],bottom[47]])
    add("276EBDE", "AREA", top)
    names = ["297363E","25F0686","234FF76","234FF74","1F8EB30",
             "daydap","taluy","234FF75","276EBDE"]
    origin = (435442.478572404,2443087.265236119)

    def points(name):
        pts = ent_pts(site.ents[name])
        return [*pts,pts[0]] if name == "25F0686" else pts

    def line(pts):
        return LineString([(p[0]-origin[0],p[1]-origin[1]) for p in pts])

    seed = Point(job[1][0]-origin[0],job[1][1]-origin[1])
    def seed_faces(selected):
        paths = [line(points(n)) for n in selected]
        return [p for p in polygonize(unary_union(paths)) if p.contains(seed)]

    assert points("297363E") == bottom and points("276EBDE") == top
    assert len(names) == 9
    for selected in (names, [n for n in names if n not in ("297363E","276EBDE")]):
        faces = seed_faces(selected)
        assert len(faces) == 1
        assert line(top).intersection(faces[0].boundary).length < 1e-6
        assert line([*wrong,wrong[0]]).hausdorff_distance(faces[0].boundary) < 1e-6
    assert not seed_faces([n for n in names if n not in ("25F0686","297363E","276EBDE")])
    gap = Point(shoulder[0][0]-origin[0],shoulder[0][1]-origin[1]).distance(line(bottom))
    assert abs(gap-0.702127603225937) < 1e-8, gap

    # Explicitly analytical continuation: never imply this line is in logs.txt.
    add("fixture-road", "ROAD", [shoulder[0],bottom[23]])
    # Inside the frame but outside the fixed defining-source bounds: no recursive growth.
    add("frame-bait", "OTHER", [(435460.,2443060.),(435462.,2443061.)])
    add("far", "OTHER", [(435900.,2443080.),(435902.,2443081.)])
    pool_names = [*names,"fixture-road","frame-bait","far"]
    recs = [[Ename(n),*site.ents[n]["box"]] for n in pool_names]
    srcs = [next(it for it in recs if str(it[0]) == name) for name in ("taluy","daydap")]
    h, e, _ = drawing_host(site)
    pocket = ev.invoke("cp-pocket", [recs,job[1]],e,h)
    assert {str(it[0]) for it in pocket[0]} == {"234FF75","276EBDE"}, pocket
    bounds = ev.invoke("bc-union", [pocket[0]],e,h)
    road = next(it for it in recs if str(it[0]) == "fixture-road")
    assert not ev.invoke("bc-meet", [road,bounds],e,h)
    for order in (recs,list(reversed(recs))):
        pkt = ev.invoke("cp-dap-pt", [order,job[1],order,srcs],e,h)
        selected = [str(it[0]) for it in pkt[0]]
        assert "fixture-road" in selected, ("mandatory source extent must retain the next real link",selected)
        assert "frame-bait" not in selected and "far" not in selected, selected
        faces = seed_faces(selected)
        assert len(faces) == 1
        assert line(top).difference(faces[0].boundary.buffer(1e-6)).length < 1e-6
    print("PASS: exact nine-path replay proves dangling shoulder/frame face even after dedup;"
          " defining-source bounds retain an analytical next ROAD link outside the ray pocket"
          " in either order, without inventing edges or recursive frame/station expansion")


def case_dap_source_acceptance():
    """Actual wrong upper loop must not count or suppress; do not solve native BOUNDARY."""
    for real in (True, False):
        site, job, outline = dap_contour_fixture(real)
        k98_out(site,"prior","566_LOPDAP",outline)
        site.add("dot","SOLID","H566_DIEMBO",(job[1][0],job[1][1],job[1][0],job[1][1]))
        h,e,out = drawing_host(site)
        dap_native_geometry(site,e)
        out.vars.update({"CMDACTIVE":0,"OSMODE":0})
        h.pop("cp-cmd")
        frozen = bo_frozen(site,tuple(site.ents))
        deleted = []
        erase = e["entdel"]
        e["entdel"] = lambda en: (deleted.append(str(en)),erase(en))[1]

        def native(args):
            assert args == ["_.-BOUNDARY","_A","_B","_N",[job[2][0],job[4][0]],"","",job[1],""]
            k98_out(site,"candidate","0",outline)
            return True

        e["cp-cmd"] = native
        anchor = Ename("dot")
        n = ev.invoke("cp-bo-try",[job[1],[job[2][0],job[4][0]],"566_LOPDAP"],e,h)
        assert n == 1, "native stub returns the exact supplied closed output"
        assert ev.invoke("cp-inside",[job[1],ev.invoke("kg-segs",[Ename("candidate")],e,h)],e,h)
        n = ev.invoke("cp-dap-accept",[anchor,job,n],e,h)
        assert n == (0 if real else 1), ("Taluy-following acceptance",real,n,out.notes)
        assert ("candidate" not in site.ents) == real
        assert deleted == (["candidate"] if real else []), deleted
        assert bo_frozen(site,tuple(frozen)) == frozen, "never touch prior/source/seed dot"
        rows = [[job[3],"566_LOPDAP",[Ename("prior"),*site.ents["prior"]["box"]]]]
        assert bool(ev.invoke("cp-dap-taken",[rows,job[1],job,job[2]],e,h)) == (not real), (
            "wrong prior loop must not suppress a rerun",real,out.notes)
        assert bo_frozen(site,tuple(frozen)) == frozen
    print("PASS: exact native wrong contour contains seed but is rejected/deleted only when new;"
          " same wrong PRIOR loop remains untouched and cannot suppress; independent analytical"
          " Taluy+berm/bottom contour is accepted and suppresses correctly")


def case_dap_acceptance_edges():
    """Continuous source coverage, plane/shape refusals and owned-only cleanup."""
    for label, expected in (("exact",True),("reverse",True),("split",True),
            ("native-noise",True),("near",True),("far",False),("point-samples",False),
            ("wrong-bottom",False),("small",False),("open",False),("bulge",False),
            ("fit",False),("region",False),("partial",False),("z",False),
            ("source-z",False),("tilt",False),("space",False),("unknown-space",False),
            ("self-touch",False),("end-legs",True),("extended-bottom",True),
            ("survey",True),("line-sources",True),("source-bulge",False)):
        site, job, outline = dap_contour_fixture()
        if label == "reverse":
            outline.reverse()
            for name in ("taluy","daydap"):
                pairs = site.ents[name]["pairs"]
                site.ents[name]["pairs"] = [p for p in pairs if p[0] != 10] + list(
                    reversed([p for p in pairs if p[0] == 10]))
        if label == "split":
            outline = [p for a,b in zip(outline,outline[1:]+outline[:1])
                       for p in (a,((a[0]+b[0])/2.,(a[1]+b[1])/2.))]
        if label in ("native-noise","near","far"):
            dy = {"native-noise":2e-8,"near":0.5e-6,"far":2e-6}[label]
            outline = [(x,y+dy) for x,y in outline]
        if label == "point-samples":
            top = ent_pts(site.ents["taluy"])
            outline = [p for a,b in zip(top,top[1:]) for p in (a,
                (a[0]+.25*(b[0]-a[0]),a[1]+.25*(b[1]-a[1])+.01),
                ((a[0]+b[0])/2.,(a[1]+b[1])/2.),
                (a[0]+.75*(b[0]-a[0]),a[1]+.75*(b[1]-a[1])+.01))] + outline[3:]
        if label == "wrong-bottom":
            outline = outline[:4]+[(10.,-1.),(0.,-1.)]
        if label == "small":
            outline = [(4.,4.76),(6.,4.64),(6.,1.),(4.,1.)]
        if label == "self-touch":
            outline = [outline[0],(-1.,6.),outline[0],*outline[1:]]
        if label == "end-legs":
            pairs = site.ents["taluy"]["pairs"]
            site.ents["taluy"]["pairs"] = [p for p in pairs if p[0] != 10]+[
                (10,[0.,6.]),*[p for p in pairs if p[0] == 10],(10,[10.,3.64])]
        if label == "extended-bottom":
            pairs = site.ents["daydap"]["pairs"]
            site.ents["daydap"]["pairs"] = [p for p in pairs if p[0] != 10]+[
                (10,[-2.,0.]),*[p for p in pairs if p[0] == 10],(10,[12.,1.])]
        if label == "source-z":
            site.ents["daydap"]["pairs"] = [(c,1. if c == 38 else v)
                                                      for c,v in site.ents["daydap"]["pairs"]]
        if label == "source-bulge":
            site.ents["taluy"]["pairs"].append((42,.01))
        if label == "line-sources":
            outline = [outline[0],outline[3],outline[4],outline[-1]]
            for name in ("taluy","daydap"):
                ent = site.ents[name]
                pts = ent_pts(ent)
                ent["typ"] = "LINE"
                ent["pairs"] = [(c,"LINE" if c == 0 else v) for c,v in ent["pairs"]
                                if c not in (10,70)]+[(10,[*pts[0],0.]),(11,[*pts[-1],0.])]
        if label == "survey":
            for idx in (2,4):
                ent = site.ents[str(job[idx][0])]
                ent["pairs"] = [(c,[v[0]+440000.,v[1]+2443000.] if c == 10 else v)
                                for c,v in ent["pairs"]]
                job[idx] = [job[idx][0],job[idx][1]+440000.,job[idx][2]+2443000.,
                            job[idx][3]+440000.,job[idx][4]+2443000.]
                ent["box"] = tuple(job[idx][1:])
            job[1] = [job[1][0]+440000.,job[1][1]+2443000.,0.]
            outline = [(x+440000.,y+2443000.) for x,y in outline]
        k98_out(site,"candidate","566_LOPDAP",outline,space="Layout2" if label == "space" else None)
        pairs = site.ents["candidate"]["pairs"]
        if label in ("open","fit","region"):
            site.ents["candidate"]["pairs"] = [(c,
                (0 if label == "open" else 3) if c == 70 else
                "REGION" if label == "region" and c == 0 else v) for c,v in pairs]
        if label == "bulge":
            pairs.append((42,.01))
        if label == "z":
            pairs.append((38,2e-6))
        if label == "tilt":
            pairs.append((210,[0.,1.,0.]))
        h,e,out = drawing_host(site)
        dap_native_geometry(site,e)
        out.vars["CMDACTIVE"] = 0
        if label == "partial":
            sample = e["vlax-curve-getpointatparam"]
            e["vlax-curve-getpointatparam"] = lambda en,i: None if i == 1 else sample(en,i)
        if label == "unknown-space":
            e["vla-get-ownerid"] = lambda _en: None
        frozen = copy.deepcopy(site.ents)
        assert bool(ev.invoke("cp-dap-valid",[Ename("candidate"),job],e,h)) == expected, label
        rows = [[job[3],"566_LOPDAP",[Ename("candidate"),*site.ents["candidate"]["box"]]]]
        assert bool(ev.invoke("cp-dap-taken",[rows,job[1],job,job[2]],e,h)) == expected, label
        if expected:
            rows[0][1] = "566_K98_TC"
            assert not ev.invoke("cp-dap-taken",[rows,job[1],job,job[2]],e,h), "wrong role"
            rows[0][1] = "566_LOPDAP"
            rows[0][0] = [job[3][0],job[3][1]+1.]
            assert not ev.invoke("cp-dap-taken",[rows,job[1],job,job[2]],e,h), "wrong station"
        assert site.ents == frozen and not out.edmods, label

    site,_,_ = dap_contour_fixture()
    h,e,_ = drawing_host(site)
    source = [[[0.,0.],[10.,0.]]]
    for gap,expected in ((0.,True),(0.5e-6,True),(2e-6,False)):
        edges = [[[0.,0.],[5.-gap/2.,0.]],[[5.+gap/2.,0.],[10.,0.]]]
        assert bool(ev.invoke("cp-dap-covers",[source,edges],e,h)) == expected, ("interval gap",gap)
    assert not ev.invoke("cp-dap-covers",[None,source],e,h)
    assert not ev.invoke("cp-dap-covers",[source,None],e,h)
    assert not ev.invoke("cp-dap-span",[[[0.,0.],[3.,0.],[3.,2.],[0.,2.]],1.,2.],e,h), "no invented join"
    assert not ev.invoke("cp-dap-span",[[[0.,0.],[3.,0.]],1.,1.],e,h)

    for status in (3,None,0,-3):
        site,job,outline = dap_contour_fixture()
        k98_out(site,"prior","566_LOPDAP",k98_rect(-5.,-5.,15.,10.))
        site.add("dot","SOLID","H566_DIEMBO",(5.,2.85,5.,2.85))
        frozen = bo_frozen(site,tuple(site.ents))
        for name,pts in (("good",outline),("wrong",k98_rect(-5.,-5.,15.,10.)),
                         ("island",k98_rect(1.,1.,2.,2.))):
            k98_out(site,name,"566_LOPDAP",pts)
        # Main-entity membership, not entnext alone, excludes native child rows.
        site.add("child","VERTEX","0",(0.,0.,0.,0.))
        h,e,out = drawing_host(site)
        dap_native_geometry(site,e)
        out.vars["CMDACTIVE"] = 0
        deleted,erased = [],{}
        def toggle(en):
            en = str(en)
            deleted.append(en)
            if en in site.ents:
                erased[en] = site.ents.pop(en)
            else:
                site.ents[en] = erased.pop(en)  # native entdel restores on second call
            return Ename(en)
        e["entdel"] = toggle
        n = ev.invoke("cp-dap-accept",[Ename("dot"),job,status],e,h)
        assert n == (1 if status == 3 else 0), (status,n,out.notes)
        assert set(deleted) == {"wrong","island",*(() if status == 3 else ("good",))}, deleted
        assert "child" in site.ents and bo_frozen(site,tuple(frozen)) == frozen
        ev.invoke("cp-dap-accept",[Ename("dot"),job,status],e,h)
        assert len(deleted) == len(set(deleted)), "never toggle failed candidates back alive"

    for label in ("busy","dead-anchor","missing-anchor","tail-error","erase-fails"):
        site,job,_ = dap_contour_fixture()
        site.add("dot","SOLID","H566_DIEMBO",(5.,2.85,5.,2.85))
        k98_out(site,"candidate","566_LOPDAP",k98_rect(-5.,-5.,15.,10.))
        h,e,out = drawing_host(site)
        dap_native_geometry(site,e)
        out.vars["CMDACTIVE"] = 1 if label == "busy" else 0
        anchor = Ename("dot")
        if label == "dead-anchor":
            site.ents.pop("dot")
        if label == "missing-anchor":
            anchor = None
        if label == "tail-error":
            e["ssget"] = lambda *_a: None
        deleted = []
        e["entdel"] = lambda en: (deleted.append(str(en)),en)[1]  # lie: still live
        frozen = copy.deepcopy(site.ents)
        n = ev.invoke("cp-dap-accept",[anchor,job,1],e,h)
        assert n == (-1 if label == "erase-fails" else None), (label,n)
        assert deleted == (["candidate"] if label == "erase-fails" else []), (label,deleted)
        assert site.ents == frozen and not out.edmods, label
    print("PASS: DAP continuous source-edge coverage (not sampled contacts), reversed/split/noisy"
          " positives, source interval/end-leg handling, shape/plane/space refusals, multi-output"
          " owned-only cleanup, cancellation, no entdel restore toggles, and fail-safe unknown ownership/erase")


def case_dap_acceptance_run():
    """Live DAP acceptance dispatches through the trace validator, not BOUNDARY."""
    worker = load_source()("cp-bo-run")
    assert "(cp-dap-trace-jobs" in worker
    assert "(cp-dap-trace-taken job obuck)" in worker
    assert "(cp-dap-trace-make job)" in worker
    print("PASS: live DAP acceptance is wired to source tracing and validated output")


def case_dap_rejection_reason():
    """Failure-only evidence: one branch name per dropped OWNED new result.

    Native BOUNDARY did produce one candidate for the Cọc 53 seed; only the
    shared predicate refused it. This case pins the observability, not a new
    acceptance rule: the correct contour and every prior-result scan stay
    silent, and each path is still read once per validation.
    """
    def probe(label, build, why):
        site, job, outline = dap_contour_fixture()
        build(site, job, outline)
        h, e, out = drawing_host(site)
        dap_native_geometry(site, e)
        out.vars["CMDACTIVE"] = 0
        reads = []
        start = e["vlax-curve-getstartparam"]
        e["vlax-curve-getstartparam"] = lambda en: (reads.append(str(en)), start(en))[1]
        got = bool(ev.invoke("cp-dap-valid", [Ename("candidate"), job], e, h))
        reason = e.get("*cp-dap-why*")
        assert got == (why is None), (label, got, reason)
        assert (reason is None) == got, ("a pass must leave no reason", label, reason)
        if why:
            assert reason.startswith(why), (label, reason)
        assert len(reads) <= 3, ("one path read per validation", label, reads)
        assert not got or len(reads) == 3, ("a pass reads all three paths once", label, reads)

    def cand(pts=None, pairs=None, edit=None):
        def build(site, job, outline):
            k98_out(site, "candidate", "566_LOPDAP", outline if pts is None else pts)
            rows = site.ents["candidate"]["pairs"]
            rows.extend(pairs or [])
            if edit:
                site.ents["candidate"]["pairs"] = edit(rows)
        return build

    def opened(rows):
        return [(c, 0 if c == 70 else v) for c, v in rows]

    def region(rows):
        return [(c, "REGION" if c == 0 else v) for c, v in rows]

    def wrong_bottom(site, job, outline):
        k98_out(site, "candidate", "566_LOPDAP", outline[:4] + [(10.0, -1.0), (0.0, -1.0)])

    def seed_out_x(site, job, outline):
        job[1] = [50.0, 2.85, 0.0]
        k98_out(site, "candidate", "566_LOPDAP", outline)

    def no_overlap(site, job, outline):
        ent = site.ents["daydap"]
        ent["pairs"] = [(c, [v[0] + 100.0, v[1]] if c == 10 else v) for c, v in ent["pairs"]]
        k98_out(site, "candidate", "566_LOPDAP", outline)

    def source_bulge(site, job, outline):
        site.ents["taluy"]["pairs"].append((42, .01))
        k98_out(site, "candidate", "566_LOPDAP", outline)

    def source_z(site, job, outline):
        site.ents["daydap"]["pairs"] = [(c, 1.0 if c == 38 else v)
                                        for c, v in site.ents["daydap"]["pairs"]]
        k98_out(site, "candidate", "566_LOPDAP", outline)

    probe("exact", cand(), None)
    probe("region", cand(edit=region), "ket-qua-khong-phai-polyline")
    probe("open", cand(edit=opened), "ket-qua-khong-khep-kin flags=0")
    probe("bulge", cand(pairs=[(42, .01)]), "ket-qua-khong-phai-duong-thang")
    probe("dup-vertex", cand(pts=[(0., 5.), (0., 5.), (10., 2.64), (10., 1.), (0., 1.)]),
          "ket-qua-co-canh-0")
    probe("bowtie", cand(pts=[(0., 5.), (10., 2.64), (0., 2.64), (10., 5.)]), "ket-qua-tu-cat")
    probe("self-touch", cand(pts=[(0., 5.), (-1., 6.), (0., 5.), (4., 4.76), (6., 4.64),
                                  (10., 2.64)]), "ket-qua-tu-cham")
    probe("seed-on-edge", cand(pts=[(0., 2.85), (10., 2.85), (10., 1.), (0., 1.)]),
          "seed-nam-tren-vien")
    probe("seed-outside", cand(pts=[(0., 10.), (10., 10.), (10., 9.), (0., 9.)]),
          "seed-ngoai-ket-qua")
    probe("seed-x", seed_out_x, "seed-ngoai-khoang-X")
    probe("no-overlap", no_overlap, "nguon-khong-chong-khoang-X")
    probe("source-bulge", source_bulge, "nguon-taluy-khong-phai-duong-thang")
    probe("source-z", source_z, "nguon-day-khong-phai-duong-thang")
    probe("small", cand(pts=[(4., 4.76), (6., 4.64), (6., 1.), (4., 1.)]), "khong-bam-taluy")
    probe("wrong-bottom", wrong_bottom, "khong-bam-day")
    assert probe  # reason per branch, no success noise at the predicate

    def emit(pts, extra=None, n=1, unreadable=False, off=None,
             broken_formatter=False, no_formatter=False):
        site, job, _ = dap_contour_fixture()
        if off:
            ox, oy = off
            for ent in site.ents.values():
                ent["pairs"] = [(c, [v[0] + ox, v[1] + oy] if c == 10 else v)
                                for c, v in ent["pairs"]]
                ent["box"] = (ent["box"][0] + ox, ent["box"][1] + oy,
                              ent["box"][2] + ox, ent["box"][3] + oy)
            job[1] = [job[1][0] + ox, job[1][1] + oy, 0.]
            for idx in (2, 4):
                job[idx][1:5] = [job[idx][1] + ox, job[idx][2] + oy,
                                 job[idx][3] + ox, job[idx][4] + oy]
            pts = [(x + ox, y + oy) for x, y in pts]
        site.add("dot", "SOLID", "H566_DIEMBO",
                 (job[1][0], job[1][1], job[1][0], job[1][1]))
        h, e, out = drawing_host(site)
        dap_native_geometry(site, e)
        out.vars.update({"CMDACTIVE": 0, "OSMODE": 0})
        k98_out(site, "candidate", "0", pts)
        if extra:
            k98_out(site, *extra)
        if broken_formatter:
            h["cp-dap-geom-print"] = ev.read_form(
                '(defun cp-dap-geom-print () (rtos 1 2 "x"))')
        if no_formatter:
            h.pop("cp-dap-geom-print")
        if unreadable:
            e["*cp-dap-obj*"] = "old-handle [LWPOLYLINE]"
            e["entget"] = lambda *_a: (_ for _ in ()).throw(ValueError("unreadable"))
        reads = []
        start = e["vlax-curve-getstartparam"]
        e["vlax-curve-getstartparam"] = lambda en: (reads.append(str(en)), start(en))[1]
        made = ev.invoke("cp-dap-accept", [Ename("dot"), job, n], e, h)
        lines = [str(note) for note in out.notes if "DAP loại nét mới" in str(note)]
        geo = [str(note) for note in out.notes if "[DAP-GEOM v1]" in str(note)]
        return made, lines, geo, reads, site

    small = [(4., 4.76), (6., 4.64), (6., 1.), (4., 1.)]
    made, lines, geo, reads, site = emit(dap_contour_fixture()[2])
    assert (made, lines, geo, len(reads)) == (1, [], [], 3), (made, lines, geo, reads)
    made, lines, geo, reads, site = emit(small)
    assert made == 0 and len(lines) == 1 and len(geo) == 7 and len(reads) == 3, (
        made, lines, geo, reads)
    assert "[LWPOLYLINE]" in lines[0] and "khong-bam-taluy canh=(" in lines[0], lines
    assert geo[0].startswith(r"\n[DAP-GEOM v1] seed="), geo[0]
    assert all(tag in geo[i] for i, tag in ((4, "path-candidate"), (5, "path-taluy"),
                                            (6, "path-day"))), geo

    # Survey coordinates, exact order and 9 decimals; metadata identities and
    # no second path/curve read (3 startparam reads is one per validation).
    off = (440000., 2443000.)
    base, _, _ = dap_contour_fixture()
    made, lines, geo, reads, site = emit(small, off=off)
    assert made == 0 and len(lines) == 1 and len(reads) == 3 and len(geo) == 7, (
        made, lines, geo, reads)

    def fmt(pts):
        return " ".join(f"({x + off[0]:.9f},{y + off[1]:.9f})" for x, y in pts)

    assert geo[0] == (r"\n[DAP-GEOM v1] seed=(440005.000000000,2443002.850000000,0.000000000)"
                      " lo=440000.000000000 hi=440010.000000000"
                      " face=(440000.000000000,440010.000000000)"), geo[0]
    assert geo[1].startswith(r"\n[DAP-GEOM v1] candidate handle="), geo[1]
    assert "type=LWPOLYLINE layer=0" in geo[1], geo[1]
    assert "type=LWPOLYLINE layer=TALUY elev=0.000000000" in geo[2], geo[2]
    assert "type=LWPOLYLINE layer=DAYDAP elev=0.000000000" in geo[3], geo[3]
    # The closed candidate path keeps the validator's own closing sample.
    assert geo[4] == (r"\n[DAP-GEOM v1] path-candidate n=5 ["
                      + fmt(small + small[:1]) + "]"), geo[4]
    assert geo[5] == (r"\n[DAP-GEOM v1] path-taluy n=4 ["
                      + fmt(ent_pts(base.ents["taluy"])) + "]"), geo[5]
    assert geo[6] == (r"\n[DAP-GEOM v1] path-day n=5 ["
                      + fmt(ent_pts(base.ents["daydap"])) + "]"), geo[6]
    for name in ("taluy", "daydap"):
        want = [(c, [v[0] + off[0], v[1] + off[1]] if c == 10 else v)
                for c, v in base.ents[name]["pairs"]]
        assert site.ents[name]["pairs"] == want, ("source untouched", name)
    assert "candidate" not in site.ents and "dot" in site.ents, "owned cleanup ran"

    made, lines, geo, reads, site = emit(dap_contour_fixture()[2],
                                         extra=("island", "0", small))
    assert made == 1 and len(lines) == 1 and len(geo) == 7 and len(reads) == 6, (
        "one block per dropped output", made, lines, geo, reads)
    made, lines, geo, reads, site = emit(dap_contour_fixture()[2], n=0)
    assert made == 0 and lines == [r"\nDAP loại nét mới ?: chua-co-so-net-moi"] and not geo, (
        made, lines, geo)
    made, lines, geo, reads, site = emit(small, unreadable=True)
    assert made == 0 and lines == [r"\nDAP loại nét mới ?: loi-khi-kiem-tra"] and not geo, (
        made, lines, geo)

    # A diagnostic failure must never change deletion, counts or the outcome.
    made, lines, geo, reads, site = emit(small, broken_formatter=True)
    assert made == 0 and len(lines) == 1 and not geo, (made, lines, geo)
    assert "candidate" not in site.ents, "cleanup must ignore a broken formatter"
    made, lines, geo, reads, site = emit(dap_contour_fixture()[2], no_formatter=True)
    assert made == 1 and not lines and not geo, ("absent formatter is not called", made, geo)

    site, job, _ = dap_contour_fixture()
    k98_out(site, "prior", "566_LOPDAP", small)
    site.add("dot", "SOLID", "H566_DIEMBO", (job[1][0], job[1][1], job[1][0], job[1][1]))
    h, e, out = drawing_host(site)
    dap_native_geometry(site, e)
    out.vars["CMDACTIVE"] = 0
    k98_out(site, "candidate", "566_LOPDAP", dap_contour_fixture()[2])
    prior_pairs = copy.deepcopy(site.ents["prior"]["pairs"])
    rows = [[job[3], "566_LOPDAP", [Ename("prior"), *site.ents["prior"]["box"]]]]
    assert not ev.invoke("cp-dap-taken", [rows, job[1], job, job[2]], e, h)
    assert ev.invoke("cp-dap-accept", [Ename("dot"), job, 1], e, h) == 1
    assert ev.invoke("cp-dap-accept", [Ename("dot"), job, 0], e, h) == 0
    assert not [note for note in out.notes if "[DAP-GEOM" in str(note)], out.notes
    assert [str(note) for note in out.notes if "DAP loại nét mới" in str(note)] == [
        r"\nDAP loại nét mới ?: chua-co-so-net-moi"], out.notes
    assert site.ents["prior"]["pairs"] == prior_pairs, "prior untouched"
    print("PASS: a refused new native result names its first DAP branch (type/closure/"
          "straight/ring/seed/X-interval/Taluy/bottom coverage) with bounded source and "
          "candidate numbers; an owned coverage refusal additionally prints the exact "
          "ordered 9-decimal seed/lo/hi/face and candidate/Taluy/bottom XY paths with "
          "entity metadata and no extra path reads; the correct contour, prior-result "
          "scans, nonpositive/cancelled and non-coverage refusals stay silent; a thrown "
          "or absent formatter cannot change cleanup; validation still reads each path once")


def case_dap_source_contact():
    """The seed's required source span ends at a REAL Taluy/bottom contact.

    Analytical coordinates, NOT the Cọc 53 native drawing and NOT a replay of
    its BOUNDARY result: two straight selected sources cross at (5, 2). The
    closed face on each side of that real contact contains its own seed and
    follows the actual source edges only up to the contact. Refusing such a
    face just because the shared X interval is wider is the defect under test.
    """
    left_face = [(0., 4.), (5., 2.), (0., 0.)]
    right_face = [(5., 2.), (10., 0.), (10., 4.)]

    def build(off=(0., 0.), reverse=False, split=False):
        ox, oy = off

        def source(pts):
            pts = [(x + ox, y + oy) for x, y in pts]
            if split:
                pts = [p for a, b in zip(pts, pts[1:])
                       for p in (a, ((a[0] + b[0]) / 2., (a[1] + b[1]) / 2.))] + [pts[-1]]
            return list(reversed(pts)) if reverse else pts

        site, recs = Drawing(), []
        for name, lay, pts in (("taluy", "TALUY", source([(0., 4.), (10., 0.)])),
                               ("daydap", "DAYDAP", source([(0., 0.), (10., 4.)]))):
            xs, ys = zip(*pts)
            box = (min(xs), min(ys), max(xs), max(ys))
            site.add(name, "LWPOLYLINE", lay, box, closed=False)
            site.ents[name]["pairs"].extend(
                [(38, 0.), (210, [0., 0., 1.]), *((10, list(p)) for p in pts)])
            recs.append([Ename(name), *box])
        seeds = {"left": [2. + ox, 1. + oy, 0.], "right": [8. + ox, 2. + oy, 0.]}
        job = ["566_LOPDAP", seeds["left"], recs[0],
               [seeds["left"][0], seeds["left"][1] + 20.], recs[1]]
        return site, job, seeds

    def valid(site, job, pts, expect, why=None):
        k98_out(site, "candidate", "566_LOPDAP", pts)
        h, e, out = drawing_host(site)
        dap_native_geometry(site, e)
        out.vars["CMDACTIVE"] = 0
        got = bool(ev.invoke("cp-dap-valid", [Ename("candidate"), job], e, h))
        reason = e.get("*cp-dap-why*")
        assert got == expect, (why, got, reason)
        if expect:
            assert reason is None, (why, reason)
        else:
            assert reason and reason.startswith(why), (why, reason)
        assert not got or not any("DAP loại nét mới" in str(note) for note in out.notes)
        return e, h, out

    def shift(pts, off):
        return [(x + off[0], y + off[1]) for x, y in pts]

    for label, side, off, reverse, split in (
            ("left-base", "left", (0., 0.), False, False),
            ("right-base", "right", (0., 0.), False, False),
            ("left-reversed", "left", (0., 0.), True, False),
            ("right-split", "right", (0., 0.), False, True),
            ("left-survey", "left", (440000., 2443000.), False, False),
            ("right-survey", "right", (440000., 2443000.), False, False),
            ("left-reversed-split-survey", "left", (440000., 2443000.), True, True)):
        site, job, seeds = build(off, reverse, split)
        job[1] = seeds[side]
        valid(site, job, shift(left_face if side == "left" else right_face, off), True, label)

    # X contacts identify components only for monotone source paths. A source
    # that doubles back must not gain a guessed interval, even if it retraces
    # the same line and the cropped face would otherwise cover every segment.
    site, job, _ = build()
    site.ents["taluy"]["pairs"] = [
        (c, v) for c, v in site.ents["taluy"]["pairs"] if c != 10
    ] + [(10, list(p)) for p in ((0., 4.), (4., 2.4), (2., 3.2), (10., 0.))]
    valid(site, job, left_face, False, "nguon-cham-khong-ro")

    # Arbitrary crop, wrong frame, short rectangle and partial required edge are
    # still refused; the contact only bounds which ACTUAL source edges matter.
    for label, pts, why in (
            ("arbitrary-crop", [(0., 4.), (2.5, 3.), (2.5, 1.), (0., 0.)], "khong-bam-taluy"),
            ("wrong-frame", k98_rect(-5., -5., 15., 10.), "khong-bam-taluy"),
            ("short-rectangle", k98_rect(0., 0., 5., 2.), "khong-bam-taluy"),
            ("partial-required-edge", [(0., 4.), (5., 2.), (5., .9), (0., .9)],
             "khong-bam-day")):
        site, job, seeds = build()
        job[1] = seeds["left"]
        valid(site, job, pts, False, why)

    # Collinear overlapping sources have no separable contact: refuse instead
    # of inventing which side owns the seed. This loop would otherwise pass.
    site, recs = Drawing(), []
    for name, lay, pts in (("taluy", "TALUY", [(0., 0.), (10., 0.)]),
                           ("daydap", "DAYDAP", [(5., 0.), (10., 0.)])):
        xs, ys = zip(*pts)
        box = (min(xs), min(ys), max(xs), max(ys))
        site.add(name, "LWPOLYLINE", lay, box, closed=False)
        site.ents[name]["pairs"].extend(
            [(38, 0.), (210, [0., 0., 1.]), *((10, list(p)) for p in pts)])
        recs.append([Ename(name), *box])
    job = ["566_LOPDAP", [7., .5, 0.], recs[0], [7., 20.5], recs[1]]
    valid(site, job, k98_rect(5., 0., 10., 1.), False, "nguon-cham-khong-ro")

    # Same shared predicate for PRIOR results; a cropped prior still cannot
    # suppress, and a refused owned NEW result is the only thing erased.
    for valid_prior in (True, False):
        site, job, seeds = build()
        job[1] = seeds["left"]
        k98_out(site, "prior", "566_LOPDAP",
                left_face if valid_prior else [(0., 4.), (2.5, 3.), (2.5, 1.), (0., 0.)])
        h, e, out = drawing_host(site)
        dap_native_geometry(site, e)
        out.vars["CMDACTIVE"] = 0
        rows = [[job[3], "566_LOPDAP", [Ename("prior"), *site.ents["prior"]["box"]]]]
        assert bool(ev.invoke("cp-dap-taken", [rows, job[1], job, job[2]], e, h)) == valid_prior
        assert not any("DAP loại nét mới" in str(note) for note in out.notes)

    site, job, seeds = build()
    job[1] = seeds["left"]
    site.add("dot", "SOLID", "H566_DIEMBO",
             (seeds["left"][0], seeds["left"][1], seeds["left"][0], seeds["left"][1]))
    h, e, out = drawing_host(site)
    dap_native_geometry(site, e)
    out.vars.update({"CMDACTIVE": 0, "OSMODE": 0})
    k98_out(site, "candidate", "0", [(0., 4.), (2.5, 3.), (2.5, 1.), (0., 0.)])
    assert ev.invoke("cp-dap-accept", [Ename("dot"), job, 1], e, h) == 0
    assert "candidate" not in site.ents and not out.created, out.created
    print("PASS: the seed's source component ends at a REAL Taluy/bottom contact on"
          " either side, in reversed/split/survey coordinates; arbitrary crops, wrong"
          " frames, short rectangles, partial required edges and inseparable collinear"
          " contacts stay refused; valid prior suppresses, refused owned new is erased")


def case_dap_coc53_rejected():
    """Exact Cọc 53 native refusal: the ACTUAL wrong candidate, 9-dp evidence.

    Provenance: the three paths below were pasted by the user from the native
    [DAP-GEOM v1] block (scratch/dap-coc53-rejected.json, immutable). This is a
    NEGATIVE fixture, NOT an expected contour. The parent replay (Decimal
    Shapely) proved the candidate's closing edge is the first 1:2 Taluy slope
    extended 0.076619350 m past its real kink; it omits the actual 6%/2 m berm
    and the true slope/toe, and its left steps are not on either selected
    source. The other 36 members of the 39-entity native set are UNKNOWN, so
    this case proves the actual candidate must be refused -- not that the
    native source set closes somewhere else.
    """
    taluy = [
        (439255.849317205, 2443082.624308914),
        (439267.849317205, 2443076.624308914),
        (439269.849317205, 2443076.504308914),
        (439275.949702405, 2443073.454116312)]
    bottom = [
        (439189.851710637, 2443100.421462228),
        (439190.851710600, 2443100.421735485),
        (439197.980459220, 2443100.423683469),
        (439198.897399102, 2443100.797258936),
        (439201.561231024, 2443101.881621819),
        (439207.254209448, 2443098.086302866),
        (439209.254209448, 2443098.386302866),
        (439209.930479656, 2443097.935456060),
        (439210.754209448, 2443097.386302866),
        (439221.254209448, 2443090.386302866),
        (439223.254209448, 2443090.686302866),
        (439235.254209448, 2443082.686302866),
        (439236.154209448, 2443082.482302866),
        (439236.554209448, 2443082.082302866),
        (439236.954209448, 2443082.082302866),
        (439237.354209448, 2443082.482302866),
        (439241.254209448, 2443082.791302866),
        (439245.504209448, 2443082.876302866),
        (439245.754209448, 2443082.876302866),
        (439246.004209448, 2443082.876302866),
        (439253.754209448, 2443082.716302866),
        (439254.254209448, 2443082.686302866),
        (439255.339835125, 2443082.143490027),
        (439255.339835125, 2443081.143490027),
        (439257.339835125, 2443081.143490027),
        (439257.339835125, 2443080.143490027),
        (439259.339835125, 2443080.143490027),
        (439259.339835125, 2443079.143490027),
        (439261.339835125, 2443079.143490027),
        (439261.339835125, 2443078.143490027),
        (439263.339835125, 2443078.143490027),
        (439263.339835125, 2443077.143490027),
        (439265.339835125, 2443077.143490027),
        (439265.339835125, 2443076.686302866),
        (439266.254209448, 2443076.686302866),
        (439268.254209448, 2443076.566302865),
        (439268.254209448, 2443075.566302864),
        (439270.254209448, 2443075.566302864),
        (439270.254209448, 2443074.566302864),
        (439272.254209448, 2443074.566302864),
        (439272.254209448, 2443073.566302862),
        (439274.254209448, 2443073.566302862),
        (439274.254209448, 2443072.945154049),
        (439275.496507075, 2443072.945154049),
        (439275.496507075, 2443072.645154049),
        (439275.949702405, 2443073.154116312),
        (439275.949702405, 2443073.454116312),
        (439276.274209448, 2443073.818554839),
        (439278.358209448, 2443076.158744839),
        (439280.634209448, 2443078.464694839),
        (439281.336679206, 2443079.176408432)]
    # The native closing sample repeats the first vertex; the fixture keeps the
    # 18 real vertices and the evaluator adds the same closing sample.
    candidate = [
        (439255.849317205, 2443082.624308914),
        (439255.339835125, 2443082.654877839),
        (439255.339835125, 2443081.837877839),
        (439255.489835125, 2443081.831877839),
        (439255.489835125, 2443081.531877838),
        (439255.339835125, 2443081.143490027),
        (439257.339835125, 2443081.143490027),
        (439257.339835125, 2443080.143490027),
        (439259.339835125, 2443080.143490027),
        (439259.339835125, 2443079.143490027),
        (439261.339835125, 2443079.143490027),
        (439261.339835125, 2443078.143490027),
        (439263.339835125, 2443078.143490027),
        (439263.339835125, 2443077.143490027),
        (439265.339835125, 2443077.143490027),
        (439265.339835125, 2443076.686302865),
        (439266.254209445, 2443076.686302866),
        (439267.925936555, 2443076.585999239)]
    seed = [439265.899509805, 2443077.142757740, 0.0]

    site = Drawing()
    recs = []
    for name, lay, pts in (("taluy", "TALUY", taluy), ("daydap", "DAYDAP", bottom)):
        xs, ys = zip(*pts)
        box = (min(xs), min(ys), max(xs), max(ys))
        site.add(name, "LWPOLYLINE", lay, box, closed=False)
        site.ents[name]["pairs"].extend(
            [(38, 0.0), (210, [0.0, 0.0, 1.0]), *((10, list(p)) for p in pts)])
        recs.append([Ename(name), *box])
    job = ["566_LOPDAP", seed, recs[0], [seed[0], seed[1] + 20.0], recs[1]]
    site.add("dot", "SOLID", "H566_DIEMBO", (seed[0], seed[1], seed[0], seed[1]))
    h, e, out = drawing_host(site)
    dap_native_geometry(site, e)
    out.vars.update({"CMDACTIVE": 0, "OSMODE": 0})
    k98_out(site, "candidate", "0", candidate)
    before = copy.deepcopy(site.ents)
    reads = []
    start = e["vlax-curve-getstartparam"]
    e["vlax-curve-getstartparam"] = lambda en: (reads.append(str(en)), start(en))[1]
    made = ev.invoke("cp-dap-accept", [Ename("dot"), job, 1], e, h)
    lines = [str(note) for note in out.notes if "DAP loại nét mới" in str(note)]
    geo = [str(note) for note in out.notes if "[DAP-GEOM v1]" in str(note)]

    # The actual candidate is refused at the first ACTUAL Taluy edge it omits:
    # the 2 m 6% berm, not at type/closure/plane/ring/seed/X/space.
    assert made == 0 and len(lines) == 1 and len(geo) == 7 and reads == [
        "candidate", "taluy", "daydap"], (made, lines, geo, reads)
    assert lines[0].endswith(
        "khong-bam-taluy canh=(439267.849,2443076.624)-(439269.849,2443076.504)"
        " dai=2.004 phu=0"), lines[0]

    # 9-decimal evidence, in the validator's own order and including the
    # candidate's closing sample. This is the actual negative input, not a
    # reconstructed "desired" contour.
    def fmt(pts):
        return " ".join(f"({x:.9f},{y:.9f})" for x, y in pts)

    assert geo[0] == (r"\n[DAP-GEOM v1] seed=(439265.899509805,2443077.142757740,0.000000000)"
                      " lo=439255.849317205 hi=439275.949702405"
                      " face=(439255.849317205,439275.949702405)"), geo[0]
    assert geo[1].startswith(r"\n[DAP-GEOM v1] candidate handle="), geo[1]
    assert "type=LWPOLYLINE layer=0" in geo[1], geo[1]
    assert "type=LWPOLYLINE layer=TALUY elev=0.000000000" in geo[2], geo[2]
    assert "type=LWPOLYLINE layer=DAYDAP elev=0.000000000" in geo[3], geo[3]
    assert geo[4] == (r"\n[DAP-GEOM v1] path-candidate n=19 ["
                      + fmt([*candidate, candidate[0]]) + "]"), geo[4]
    assert geo[5] == (r"\n[DAP-GEOM v1] path-taluy n=4 [" + fmt(taluy) + "]"), geo[5]
    assert geo[6] == (r"\n[DAP-GEOM v1] path-day n=51 [" + fmt(bottom) + "]"), geo[6]

    # Owned cleanup only: the rejected new candidate is erased; the yellow dot
    # and both selected sources are untouched.
    assert "candidate" not in site.ents and "dot" in site.ents, site.ents
    assert site.ents["taluy"]["pairs"] == before["taluy"]["pairs"], "taluy untouched"
    assert site.ents["daydap"]["pairs"] == before["daydap"]["pairs"], "bottom untouched"
    assert not out.created or "candidate" in out.created, out.created
    print("PASS: the exact native Cọc 53 candidate (19-point closing sample, 9-dp"
          " user evidence) is refused at the real 6%/2 m Taluy berm (2.004 m, 0"
          " coverage); its closing edge is the extended first 1:2 slope, not the"
          " selected Taluy; owned cleanup removes only the rejected new result and"
          " leaves both sources and the seed dot untouched")


def case_dap_set_capture():
    """Failure-only one-shot native-set/view capture: read-only, guarded I/O.

    It records the ACTUAL native boundary set (never a reconstruction from the
    three known paths) plus the request-time view/scale, so the next run can
    separate a competing selected-source shortcut (A) from native
    view-resolution loss (B). Each capture uses a new file; its path is printed.
    """
    site, job, _ = dap_contour_fixture()
    site.add("peer", "LINE", "SRC", (0., 6., 2., 6.))
    bset = [Ename("taluy"), Ename("daydap"), Ename("peer")]
    view = [[440000., 2443000., 0.], 140., [537., 800.], 2, 1, 2,
            [0., 0., 1.], 0., [0., 0., 0.], [1., 0., 0.], [0., 1., 0.],
            0., 70., [440005., 2443002.85]]

    def fresh():
        h, e, out = drawing_host(site)
        dap_native_geometry(site, e)
        return h, e, out

    before = copy.deepcopy(site.ents)
    h, e, out = fresh()
    ev.invoke("cp-dap-set-print", [job, bset, view], e, h)
    assert len(out.lines) == 3 + len(bset), out.lines
    assert out.lines[0].startswith("[DAP-SET v1]"), out.lines[0]
    assert "station=(5.0 22.85)" in out.lines[1] and "bset=3" in out.lines[1], out.lines[1]
    assert all(tag in out.lines[2] for tag in (
        "viewsize=140.0", "screensize=(537.0 800.0)", "viewmode=2", "tilemode=1",
        "cvport=2", "hpgaptol-request=0.0", "radius=70.0",
        "station-wcs=(440005.0 2443002.85)")), out.lines[2]
    assert "role=job-taluy" in out.lines[3] and "role=job-day" in out.lines[4], out.lines[3:5]
    assert "role=other" in out.lines[5], out.lines[5]
    assert 'vertices-WCS=("(0.000000000,6.000000000,0.000000000)"' in out.lines[5], out.lines[5]
    assert out.closed == 1 and site.ents == before and not out.created and not out.edmods
    assert any("h566-dap-bset-" in str(n) for n in out.notes), out.notes
    ev.invoke("cp-dap-set-print", [job, bset, view], e, h)
    assert len(out.temp_paths) == len(set(out.temp_paths)) == 2, out.temp_paths
    assert out.closed == 2 and site.ents == before

    # A failed open or a failed write is reported with the same exact path and
    # cannot change any acceptance/cleanup state; a handle is always closed.
    h, e, out = fresh()
    out.open_fail = True
    ev.invoke("cp-dap-set-print", [job, bset, view], e, h)
    assert not out.lines and out.closed == 0, (out.lines, out.closed)
    assert any("không mở được" in str(n) and "h566-dap-bset-" in str(n)
               for n in out.notes), out.notes
    h, e, out = fresh()
    out.write_raises = True
    ev.invoke("cp-dap-set-print", [job, bset, view], e, h)
    assert not out.lines and out.closed == 1, (out.lines, out.closed)
    assert any("lỗi ghi" in str(n) and "h566-dap-bset-" in str(n)
               for n in out.notes), out.notes
    assert site.ents == before, "the capture never edits geometry"
    for operation in ("vl-filename-mktemp", "close"):
        h, e, out = fresh()
        e[operation] = lambda *_a: (_ for _ in ()).throw(RuntimeError("capture failed"))
        ev.invoke("cp-dap-set-print", [job, bset, view], e, h)
        assert not any("đã ghi tập nguồn" in str(note) for note in out.notes), out.notes
        assert any("tệp chẩn đoán" in str(note) for note in out.notes), out.notes
        assert site.ents == before

    print("PASS: the explicit historical capture writes the ACTUAL native set,"
          " ordered WCS geometry and request-time view to a local file; it is read-only,"
          " closes handles on success/write failure and leaves state unchanged")


def case_dap_local_first_pass():
    """Retain direct coverage of the historical seed-based view-box helper."""
    entries = json.loads(
        (ROOT / "tests" / "fixtures" / "dap_coc53_set.json").read_text(encoding="utf-8"))
    by_role = {entry["role"]: entry for entry in entries}

    def add_source(target, name, pts, closed=False):
        pts = [(float(x), float(y)) for x, y, _z in pts]
        xs, ys = zip(*pts)
        target.add(name, "LWPOLYLINE", "SRC", (min(xs), min(ys), max(xs), max(ys)),
                   closed=closed)
        target.ents[name]["pairs"].extend(
            [(38, 0.0), (210, [0.0, 0.0, 1.0]), *((10, list(p)) for p in pts)])

    def box_rec(target, name):
        x0, y0, x1, y1 = target.ents[name]["box"]
        return [Ename(name), x0, y0, x1, y1]

    drawing = Drawing()
    add_source(drawing, "taluy", by_role["job-taluy"]["points"])
    add_source(drawing, "daydap", by_role["job-day"]["points"])
    add_source(drawing, "peer", by_role["closure-peer"]["points"])
    add_source(drawing, "frame", by_role["frame"]["points"], closed=True)
    # The captured native set held exact duplicates of both required sources.
    # They add no closure evidence and must not pull in the 90 m bottom extent.
    for name, source in (("duptaluy", "taluy"), ("dupbottom", "daydap")):
        drawing.add(name, "LWPOLYLINE", "SRC", drawing.ents[source]["box"], closed=False)
        drawing.ents[name]["pairs"] = copy.deepcopy(drawing.ents[source]["pairs"])

    seed = [439265.899509805, 2443077.142757740, 0.0]
    job = ["566_LOPDAP", seed, box_rec(drawing, "taluy"),
           [seed[0], seed[1] + 20.0], box_rec(drawing, "daydap")]
    grp = [box_rec(drawing, name) for name in drawing.ents]
    helpers, env, _out = drawing_host(drawing)
    dap_native_geometry(drawing, env)
    env["CMDACTIVE"] = 0
    fitted = ev.invoke("cp-dap-view-box", [job, grp], env, helpers)

    # Parent's independent full-source face bounds. Reference geometry only,
    # never an approved or golden quantity.
    oracle = [439255.189835125, 2443072.645154049,
              439275.949702405, 2443082.663877839]
    assert fitted is not None, "the actual selected sources must produce a fit"
    assert all(abs(a - b) < 1e-9 for a, b in zip(fitted, oracle)), (fitted, oracle)
    width, height = fitted[2] - fitted[0], fitted[3] - fitted[1]
    # No full-bottom (91.49 m x 29.24 m) and no print-frame (76.8 m x 59.4 m)
    # inflation: the fit stays on the actual local face.
    assert width < 21.0 and height < 10.1, (width, height)
    assert fitted[0] > 439199.4 and fitted[1] > 2443055.2, fitted
    # The existing ZOOM _W margin still covers the face, and the captured
    # 3.37 cm neck stays above one vertical pixel on the 1280x537 viewport.
    margin = max(0.5, 0.05 * max(width, height))
    assert fitted[0] - margin <= oracle[0] and fitted[1] - margin <= oracle[1]
    assert fitted[2] + margin >= oracle[2] and fitted[3] + margin >= oracle[3]
    neck_px = 0.0337125142175538785 / (height + 2.0 * margin) * 537.0
    assert neck_px > 1.0, neck_px
    # Duplicates of the required sources cannot change the fitted box.
    unique = [row for row in grp if str(row[0]) not in ("duptaluy", "dupbottom")]
    assert ev.invoke("cp-dap-view-box", [job, unique], env, helpers) == fitted

    print("PASS: historical cp-dap-view-box fits the local helper sources only;"
          " live Bo K95 no longer creates a seed-based view or BOUNDARY request")


def case_dap_worker_timings():
    """A real Bo K95 run reports total/gather clocks without boundary timing."""
    worker = load_source()("cp-bo-run")
    assert '(h566-perf "DAP/tong" dapt)' in worker
    assert "(cp-dap-trace-jobs" in worker
    case_dap_clockwise_tracer()


def case_dap_gather_captured_zone():
    """GUI source gather enumerates the captured zone, never the whole drawing.

    Native evidence: DAP/gom-net = 14.172 s of DAP/tong = 14.813 s. That phase
    runs only cp-cens-box (Lisp) and bc-gather. bc-gather used to select every
    source-type entity on every visible layer and then ask ssmemb for each
    candidate, discarding everything outside the authoritative *GUI-ZONE*.
    The GUI branch now re-applies the identical exact type/visible-layer filter
    to the zone through cp-window-ssget. Non-GUI callers keep the drawing-wide
    scan, and the post-filters (zone, visibility, window, frame width) do not
    move. Counts below are deterministic host-operation counts, NOT a
    benchmark; no native speedup is claimed.
    """
    box = [[-1.0, -1.0], [20.0, 20.0]]

    def fixture():
        d = Drawing()
        d.add("in", "LINE", "SRC", (0.0, 0.0, 10.0, 10.0))
        d.add("cross", "LINE", "SRC", (500.0, 0.0, 510.0, 10.0))
        d.add("hidden", "LINE", "HID", (1.0, 1.0, 2.0, 2.0))
        d.add("invis", "LINE", "SRC", (3.0, 3.0, 4.0, 4.0))
        d.ents["invis"]["pairs"].append((60, 1))
        d.add("note", "TEXT", "SRC", (5.0, 5.0, 6.0, 6.0), text="x")
        # A cross-space record is not filtered here; bc-gather has no space gate.
        d.add("paper", "LINE", "SRC", (2.0, 2.0, 8.0, 8.0))
        d.ents["paper"]["pairs"].append((410, "Layout1"))
        d.add("aux", "LINE", "AUX", (7.0, 1.0, 9.0, 3.0))
        d.add("marker", "CIRCLE", "H566_VONGTRON", (11.0, 11.0, 13.0, 13.0))
        d.lay_state["HID"] = "off"
        return d

    def gather(d, lays, gui=True, off_zone=0):
        for index in range(off_zone):
            d.add(f"off{index}", "LINE", "SRC",
                  (100.0 + index, 0.0, 101.0 + index, 10.0))
        h, e, _ = drawing_host(d)
        e.update({"*gui-from*": gui,
                  "*gui-zone*": [Ename(name) for name in d.ents
                                 if not name.startswith("off")]})
        ops = host_ops(e, h)
        got = ev.invoke("bc-gather", [box, lays], e, h)
        names = ([str(rec[0]) for rec in got[0]],
                 [str(rec[0]) for rec in got[1]])
        return ops, names

    # Selected layers: one captured-zone pass, no drawing-wide scan. The window
    # drops "cross"; hidden and invisible sources drop out; annotations and
    # result markers are not source types; the cross-space record stays.
    ops, names = gather(fixture(), ["SRC"])
    assert ops["ssget_x"] == 0 and ops["ssget_c"] == 0, ops
    assert ops["ssmemb"] == 4 and ops["bbox"] == 3, ops
    assert names == (["paper", "in"], ["paper", "in"]), names

    # All layers is the same filter widened to every visible layer, not to the
    # drawing. Captured order is reversed by the existing cons, never sorted.
    expected = (["aux", "paper", "in"], ["aux", "paper", "in"])
    ops, names = gather(fixture(), None)
    assert names == expected, names
    # Off-zone sources on a matching type and layer add zero host reads: the
    # gather no longer walks them. Adding forty leaves every counter unchanged.
    wide_ops, wide_names = gather(fixture(), None, off_zone=40)
    assert wide_names == expected, wide_names
    assert wide_ops == ops, (ops, wide_ops)
    assert wide_ops["ssget_x"] == 0 and wide_ops["ssmemb"] == 5, wide_ops

    # Without a captured GUI operation the drawing-wide database scan is kept
    # byte-for-byte; it never asks the zone and returns the same record set.
    ops, names = gather(fixture(), None, gui=False)
    assert ops["ssget_x"] == 1 and ops["ssmemb"] == 0 and ops["bbox"] == 4, ops
    assert names == expected, names

    # An empty capture fails closed without any native selection or geometry read.
    h, e, _ = drawing_host(fixture())
    e.update({"*gui-from*": True, "*gui-zone*": []})
    ops = host_ops(e, h)
    assert ev.invoke("bc-gather", [box, ["SRC"]], e, h) == [None, None]
    assert ops["ssget_x"] == 0 and ops["ssmemb"] == 0 and ops["bbox"] == 0, ops

    # Captured order is preserved end to end: no invented handle sort.
    h, e, _ = drawing_host(fixture())
    e.update({"*gui-from*": True, "*gui-zone*": [Ename("paper"), Ename("in")]})
    assert [str(rec[0]) for rec in ev.invoke("bc-gather", [box, ["SRC"]], e, h)[1]] == [
        "in", "paper"]
    e["*gui-zone*"] = [Ename("in"), Ename("paper")]
    assert [str(rec[0]) for rec in ev.invoke("bc-gather", [box, ["SRC"]], e, h)[1]] == [
        "paper", "in"]

    # The old native-boundary worker fixture is superseded by real Bo K95
    # captured-window tracing, station isolation and permutation checks.
    case_dap_clockwise_gui()


def case_dap_bset_audit():
    """Nine declared objects test exact-set observability, not missing human peers."""
    site,job,_ = dap_contour_fixture(True)
    bset = [job[2][0],job[4][0]]
    for i in range(7):
        name = f"peer{i}"
        site.add(name,"ARC" if i == 6 else "LINE",f"SRC{i}",(i*3.,10.,i*3.+2.,12.))
        if i == 6:
            site.ents[name]["pairs"].extend([(10,[18.,11.,0.]),(40,7.25),(50,.2),(51,2.4)])
        bset.append(Ename(name))
    for unsupported in (False,True):
        h,e,out = drawing_host(site)
        dap_native_geometry(site,e)
        out.vars.update({"VIEWCTR":[435468.0,2443080.0],"VIEWSIZE":153.6,"SCREENSIZE":[1600,900]})
        base = e["vl-catch-all-apply"]
        requested = []
        def caught(fn,args):
            if fn == "getvar":
                requested.append(args[0])
                if unsupported and args[0] in ("VIEWCTR","VIEWSIZE","SCREENSIZE"):
                    return CatchError()
            return base(fn,args)
        e["vl-catch-all-apply"] = caught
        frozen = copy.deepcopy(site.ents),dict(out.vars)
        ev.invoke("cp-dap-audit",[job,bset,[job[2],job[4]],["TALUY"]],e,h)
        notes = "\n".join(str(n) for n in out.notes)
        assert "bset-count=9" in notes and sum(" bset[" in str(n) for n in out.notes) == 9, notes
        for i,en in enumerate(bset):
            handle = next(v for c,v in site.ents[str(en)]["pairs"] if c == 5)
            row = next(str(n) for n in out.notes if f" bset[{i}]={handle} " in str(n))
            assert "raw-DXF=" in row and "vertices-WCS=" in row, row
            if str(en) == "peer6":
                assert "ARC" in row and "7.25" in row and "vertices-WCS=unavailable" in row, row
        for var in ("VIEWCTR","VIEWSIZE","SCREENSIZE"):
            assert var in requested and f"{var}={'unavailable' if unsupported else ''}" in notes, notes
        if not unsupported:
            assert "VIEWSIZE=153.6" in notes and "SCREENSIZE=(1600 900)" in notes, notes
        assert (site.ents,out.vars) == frozen and not out.edmods and not out.commands
    print("PASS: read-only audit dumps every one of the actual nine selection members (even outside"
          " recs, with raw curved DXF) and caught VIEWCTR/VIEWSIZE/SCREENSIZE; no view/frame inference")


def case_dap_native_results():
    """Real output vertices expose blind count/retag; audit is not a contour fix."""
    for label, specs in (
        ("outside-only", (("outside", (0., 0., 1., 1.), "outside"),)),
        ("inside-only", (("outer", (-10., -10., 10., 10.), "inside"),)),
        ("outer-plus-island", (("outer", (-10., -10., 10., 10.), "inside"),
                              ("island", (0., 0., 1., 1.), "outside"))),
        ("edge", (("edge", (5., 0., 10., 10.), "on/near-edge"),)),
        ("near-edge", (("near", (4.9999995, 0., 10., 10.), "on/near-edge"),)),
        ("inside-neighbor", (("near", (4.999998, 0., 10., 10.), "inside"),)),
        ("outside-neighbor", (("near", (5.000002, 0., 10., 10.), "outside"),)),
        ("open", (("open", (-10., -10., 10., 10.), "unknown"),)),
        ("bulged", (("bulged", (-10., -10., 10., 10.), "unknown"),)),
        ("unreadable", (("bad", (-10., -10., 10., 10.), "unknown"),)),
        ("region", (("region", (-10., -10., 10., 10.), "unknown"),)),
        ("fitted", (("fitted", (-10., -10., 10., 10.), "unknown"),)),
        ("singleton", (("single", (-10., -10., 10., 10.), "unknown"),)),
        ("no-output", ()),
    ):
        site = Drawing()
        k98_out(site, "prior", "PRIOR", k98_rect(-20., -20., 20., 20.))
        site.add("wall", "LINE", "SRC", (40., 40., 41., 41.))
        h, e, out = drawing_host(site)
        h.pop("cp-cmd")
        out.vars.update({"OSMODE": 0, "CMDACTIVE": 0})
        before = bo_frozen(site, ("prior", "wall"))
        seed, stream, audit_notes = [5., 5., 0.], [], []

        def native(args):
            stream.append(list(args))
            for name, box, _status in specs:
                k98_out(site, name, "0", k98_rect(*box))
                site.ents[name]["pairs"].extend([(38, 2.5), (210, [0., 0., 1.])])
                if label == "open":
                    site.ents[name]["pairs"] = [(c, 0 if c == 70 else v)
                                                   for c, v in site.ents[name]["pairs"]]
                if label == "bulged":
                    site.ents[name]["pairs"].append((42, 0.25))
                if label in ("region", "fitted"):
                    typ = "REGION" if label == "region" else "POLYLINE"
                    site.ents[name]["typ"] = typ
                    site.ents[name]["pairs"] = [
                        (c, typ if c == 0 else 3 if c == 70 else v)
                        for c, v in site.ents[name]["pairs"]]
                if label == "singleton":
                    kept = False
                    pairs = []
                    for c, v in site.ents[name]["pairs"]:
                        if c != 10 or not kept:
                            pairs.append((c, v))
                        kept |= c == 10
                    site.ents[name]["pairs"] = pairs
            # Explicit read-only diagnostic, independently observed before retag.
            snapshot = copy.deepcopy(site.ents), dict(out.vars), list(stream)
            ah, ae, ao = drawing_host(site)
            for name in ("vlax-curve-getstartparam", "vlax-curve-getendparam",
                         "vlax-curve-getpointatparam"):
                ae[name] = e[name]
            ev.invoke("cp-dap-audit-result", [seed, Ename("wall")], ae, ah)
            assert (site.ents, out.vars, stream) == snapshot and not ao.edmods, label
            audit_notes.extend(ao.notes)
            return True

        def sample(en, i):
            if label == "unreadable":
                raise ValueError("unreadable native vertex")
            pts = ent_pts(site.ents[str(en)])
            return list(pts[int(i) % len(pts)]) + [2.5]

        e.update({"cp-cmd": native,
                  "vlax-curve-getstartparam": lambda _en: 0.,
                  "vlax-curve-getendparam": lambda en: float(len(ent_pts(site.ents[str(en)])) -
                      (0 if any(c == 70 and v & 1 for c, v in site.ents[str(en)]["pairs"]) else 1)),
                  "vlax-curve-getpointatparam": sample})
        tail = h.pop("h566-tail")
        tail_reads = []
        def read_tail(anchor):
            tail_reads.append(anchor)
            return ev.invoke("h566-tail", [anchor], e, {**h, "h566-tail": tail})
        e["h566-tail"] = read_tail
        n = ev.invoke("cp-bo-try", [seed, [Ename("wall")], "566_LOPDAP"], e, h)
        assert tail_reads == [Ename("wall")], ("count/retag must share one real tail read", label, tail_reads)
        # Preserve current acceptance: this check records the defect, NOT a claim
        # that count means correctness or that a native island was reproduced.
        assert n == len(specs), (label, n, out.notes)
        assert list(map(str, out.edmods)) == [name for name, _box, _status in specs], (
            "retag exactly the owned MAIN tail in order", label, out.edmods)
        assert stream == [["_.-BOUNDARY", "_A", "_B", "_N", [Ename("wall")],
                           "", "", seed, ""]], stream
        assert bo_frozen(site, ("prior", "wall")) == before, label
        assert set(site.ents) == {"prior", "wall", *(name for name, _, _ in specs)}, label
        assert not any("[DAP-AUDIT v1]" in str(row) for row in out.notes), (
            "production request must not generate a result audit", label, out.notes)
        notes = "\n".join(str(row) for row in audit_notes)
        assert f"native-new={len(specs)}" in notes, (
            "explicit audit must report the owned count, not assume correctness", label, notes)
        for name, _box, status in specs:
            handle = next(v for c, v in site.ents[name]["pairs"] if c == 5)
            row = next((row for row in audit_notes if f"output={handle} " in str(row)), "")
            assert f"seed-XY={status}" in row and "layer-before=0" in row, (label, name, row)
            assert bo_layer(site, name) == "566_LOPDAP", (label, name)
            if status != "unknown":
                assert ",2.500000000)" in row, row  # Native WCS, not core Z=0.
        # Only new outputs may be described. The live prior outline and wall
        # anchor are not native results, even though the prior contains the seed.
        prior = next(v for c, v in site.ents["prior"]["pairs"] if c == 5)
        assert f"output={prior} " not in notes, notes
        snapshot = copy.deepcopy(site.ents), dict(out.vars), list(stream)
        out.edmods.clear()
        ev.invoke("cp-dap-audit-result", [seed, Ename("wall")], e, h)
        assert (site.ents, out.vars, stream) == snapshot and not out.edmods, label
    print("PASS: DAP audit reports each owned native output and its exact straight"
          " WCS-XY containment (inside/outside/edge/unknown), including extra loops;"
          " count/retag stays unchanged, so this is NOT a native contour fix")


def case_bo_lopdap():
    worker = load_source()("cp-bo-run")
    assert "(cp-dap-trace-jobs" in worker and "(cp-dap-trace-make job)" in worker, worker
    assert "(cp-dap-trace-taken job obuck)" in worker, worker
    params = ev.read_form(load_source()("cp-dap-jobs"))[2]
    assert "it" in params[params.index("/") + 1:], "legacy helper locals stay isolated"
    # A missing Taluy floor never drops valid jobs before or after its station.
    mixed = Drawing()
    mixed.add("no_floor", "LINE", "TALUY", (0.0, -20.0, 0.0, -19.0))
    mixed.add("has_floor", "LINE", "TALUY", (500.0, -20.0, 530.0, -20.0))
    for name, y in (("at_tim", 0.0), ("above_tim", 0.05)):
        mixed.add(name, "LINE", "TALUY", (0.0, y, 30.0, y))
    mixed.add("daydap0", "LINE", "DAYDAP", (0.0, -22.0, 30.0, -22.0))
    mixed.add("daydap500", "LINE", "DAYDAP", (495.0, -22.0, 535.0, -22.0))
    dh, de, dout = drawing_host(mixed)
    recs = [[Ename(name), *ent["box"]] for name, ent in mixed.ents.items()
            if not name.startswith("daydap")]
    bottoms = [[Ename(name), *ent["box"]] for name, ent in mixed.ents.items()
               if name.startswith("daydap")]
    for ordered, bots in ((recs, bottoms), (list(reversed(recs)),
                                            list(reversed(bottoms)))):
        jobs = ev.invoke("cp-dap-jobs", [ordered, bots, [[0.0, 0.0], [500.0, 0.0]],
                                         100.0, None], de, dh)
        assert len(jobs or []) == 1 and str(jobs[0][2][0]) == "has_floor", jobs
        assert jobs[0][1] == [515.0, -21.0, 0.0], jobs
        assert de.get("*cp-k98-why*") is None, de.get("*cp-k98-why*")
    assert any("thieu-day-dap" in str(note) for note in dout.notes), dout.notes
    # Ambiguous ownership is still a hard refusal, not a skippable missing floor.
    jobs = ev.invoke("cp-dap-jobs", [[recs[1]], bottoms, [[500.0, 0.0], [530.0, 0.0]],
                                     100.0, None], de, dh)
    assert jobs is None and de.get("*cp-k98-why*") == "so-huu-tram-khong-xac-dinh"

    # Both vertical directions, bbox X rather than floor midpoint X, ties and
    # overlaps. Repeat at survey-size coordinates; test the unshifted hit Y.
    for pts, hit in (
        ([(0, -8), (0, 2), (8, 2), (10, 6)], [5.0, 2.0, 0.0]),
        ([(0, 6), (0, -2), (8, -2), (10, -8)], [5.0, -2.0, 0.0]),
        ([(0, -2), (10, -2), (10, 2), (0, 2)], None),
        ([(0, -4), (5, -4), (5, 2), (10, 2)], None),
    ):
        for dx, dy in ((0.0, 0.0), (440000.0, 2443000.0)):
            projected = Drawing()
            shifted = [[x + dx, y + dy] for x, y in pts]
            box = (min(p[0] for p in shifted), min(p[1] for p in shifted),
                   max(p[0] for p in shifted), max(p[1] for p in shifted))
            projected.add("taluy", "LWPOLYLINE", "TALUY", box, closed=False)
            projected.ents["taluy"]["pairs"].extend((10, p) for p in shifted)
            projected.add("daydap", "LINE", "DAYDAP",
                          (dx - 2.0, dy - 4.0, dx + 12.0, dy - 4.0))
            ph, pe, _ = drawing_host(projected)
            rec = [Ename("taluy"), *box]
            bottoms = [[Ename("daydap"), *projected.ents["daydap"]["box"]]]
            got = ev.invoke("cp-dap-hit", [rec], pe, ph)
            expected = [hit[0] + dx, hit[1] + dy, 0.0] if hit else None
            assert got == expected, (got, expected)
            jobs = ev.invoke("cp-dap-jobs", [[rec], bottoms, [[dx, dy]],
                                             100.0, None], pe, ph)
            if hit and hit[1] < 0.0:
                assert len(jobs or []) == 1, jobs
                assert jobs[0][1] == [expected[0], (expected[1] + dy - 4.0) / 2.0, 0.0], jobs
            else:
                assert jobs is None, jobs
            assert pe.get("*cp-k98-why*") is None

    # The one setter clears an inherited TrueColor on the new layer.
    d = Drawing()
    d.add("green", "LWPOLYLINE", "0", (0.0, 0.0, 1.0, 1.0), closed=True)
    d.ents["green"]["pairs"].append((420, 0xFFFFFF))
    gh, ge, _ = drawing_host(d)
    ev.invoke("h566-retag", [Ename("green"), "566_LOPDAP"], ge, gh)
    gpairs = d.ents["green"]["pairs"]
    assert (62, 3) in gpairs and not any(pair[0] == 420 for pair in gpairs), gpairs
    assert ev.invoke("cp-mat-aci", ["566_LOPDAP"], ge, gh) == 3

    # Legacy Taluy multi-layer settings remain available to their other callers.
    # A generic pick on a multi-layer row appends; a single-layer row replaces.
    pick = Drawing()
    pick.add("tal1", "LINE", "TAL1", (0.0, -20.0, 30.0, -19.0))
    pick.add("tal2", "LINE", "TAL2", (0.0, -30.0, 30.0, -29.0))
    pick.add("ht1", "LINE", "HT1", (0.0, 0.0, 10.0, 0.0))
    pick.add("ht2", "LINE", "HT2", (0.0, 1.0, 10.0, 1.0))
    phost, penv, pout = drawing_host(pick)
    penv.update({"*gui-lay*": [], "*gui-rows*": [], "*gui-tick*": None})
    for name, want in (("tal1", "TAL1"), ("tal2", "TAL1,TAL2")):
        pout.picks = [[Ename(name), [5.0, -5.0]]]
        assert penv["gui-field-bind"]("Taluy") is True
        assert ev.invoke("gui-lay-get", ["Taluy"], penv, phost) == want
    # A case-insensitive repeat does not grow the accepted list.
    pout.picks = [[Ename("tal1"), [5.0, -5.0]]]
    assert penv["gui-field-bind"]("Taluy") is True
    assert ev.invoke("gui-lay-get", ["Taluy"], penv, phost) == "TAL1,TAL2"
    # Cancelling a generic pick keeps the accepted list.
    pout.picks = [RuntimeError("esc")]
    assert not penv["gui-field-bind"]("Taluy")
    assert ev.invoke("gui-lay-get", ["Taluy"], penv, phost) == "TAL1,TAL2"
    # A single-layer field is still replace-only.
    for name, want in (("ht1", "HT1"), ("ht2", "HT2")):
        pout.picks = [[Ename(name), [5.0, 0.0]]]
        assert penv["gui-field-bind"]("Đường tự nhiên") is True
        assert ev.invoke("gui-lay-get", ["Đường tự nhiên"], penv, phost) == want
    # The modal add commits on Enter and discards its whole draft on Esc.
    penv["*gui-lay*"] = [("Taluy", "TAL1")]
    pout.picks = [[Ename("tal2"), [5.0, -5.0]], None]
    assert ev.invoke("gui-lay-add-live", ["Taluy"], penv, phost) is True
    assert ev.invoke("gui-lay-get", ["Taluy"], penv, phost) == "TAL1,TAL2"
    penv["*gui-lay*"] = [("Taluy", "TAL1")]
    pout.picks = [RuntimeError("esc")]
    assert not ev.invoke("gui-lay-add-live", ["Taluy"], penv, phost)
    assert ev.invoke("gui-lay-get", ["Taluy"], penv, phost) == "TAL1"
    # The accepted list survives the existing snapshot save/reload.
    store = {}
    ph2, pe2, _ = drawing_host(pick, store)
    pe2.update({"*gui-lay*": [("Taluy", "TAL1,TAL2")], "*gui-rows*": []})
    assert pe2["gui-snap-save"]()
    fh, fe, _ = drawing_host(pick, store)
    fe.update({"*gui-lay*": [], "*gui-rows*": []})
    fe["gui-snap-load"]()
    assert ev.invoke("gui-lay-get", ["Taluy"], fe, fh) == "TAL1,TAL2"

    print("PASS: live DAP dispatch is routed to Bo K95 tracing; legacy Taluy-layer"
          " binding, persistence and historical cp-dap-jobs helper contracts remain intact")
    print("OFFLINE ONLY: bounded Lisp/host stubs; no native AutoCAD operation was run")


def case_dap_bottom_guard():
    """Đáy đắp is its own list and only a real downward hit licenses a job."""
    src = load_source()
    assert '"Đáy đắp"' in src("gui-common-keys")
    assert '"Đáy đắp"' in src("gui-multi-keys")
    assert 'action_tile "f_daydap"' in src("gui-actions")
    assert 'gui-lay-count-fill "f_daydap" "Đáy đắp"' in src("gui-fill")
    bo_src = src("cp-bo-run")
    assert '(and (equal kind "DAP") lays)' not in bo_src
    assert "(cp-dap-trace-jobs inrecs lays cens *CPDG-RAD* rrows)" in bo_src
    dcl = (ROOT / "autolisp" / "hoang_566.dcl").read_text(encoding="utf-8-sig")
    widget = dcl.split('key = "f_daydap"')[1].split("}")[0]
    assert "multiple_select = true" in widget, widget

    # Two bottoms bind and persist independently of Taluy.
    pick = Drawing()
    pick.add("b1", "LINE", "B1", (0.0, -22.0, 30.0, -22.0))
    pick.add("b2", "LINE", "B2", (0.0, -24.0, 30.0, -24.0))
    pick.add("tal", "LINE", "TAL", (0.0, -20.0, 30.0, -19.0))
    ph, pe, pout = drawing_host(pick)
    pe.update({"*gui-lay*": [], "*gui-rows*": [], "*gui-tick*": None})
    for name, want in (("b1", "B1"), ("b2", "B1,B2")):
        pout.picks = [[Ename(name), [5.0, -22.0]]]
        assert pe["gui-field-bind"]("Đáy đắp") is True
        assert ev.invoke("gui-lay-get", ["Đáy đắp"], pe, ph) == want
    pout.picks = [[Ename("b1"), [5.0, -22.0]]]
    assert pe["gui-field-bind"]("Đáy đắp") is True
    assert ev.invoke("gui-lay-get", ["Đáy đắp"], pe, ph) == "B1,B2"
    assert ev.invoke("gui-lay-get", ["Taluy"], pe, ph) == ""
    pout.picks = [[Ename("tal"), [5.0, -20.0]]]
    assert pe["gui-field-bind"]("Taluy") is True
    assert ev.invoke("gui-lay-get", ["Taluy"], pe, ph) == "TAL"
    ev.invoke("gui-lay-put", ["Đáy đắp", "B1,B2"], pe, ph)
    store = {}
    sh, se, _ = drawing_host(pick, store)
    se["*gui-lay*"] = [("Taluy", "TAL"), ("Đáy đắp", "B1,B2")]
    se["*gui-rows*"] = []
    assert se["gui-snap-save"]()
    lh, le, _ = drawing_host(pick, store)
    le.update({"*gui-lay*": [], "*gui-rows*": []})
    le["gui-snap-load"]()
    assert ev.invoke("gui-lay-get", ["Đáy đắp"], le, lh) == "B1,B2"
    assert ev.invoke("gui-lay-get", ["Taluy"], le, lh) == "TAL"
    # A legacy snapshot without the field clears a live value and refuses DAP.
    store["H566_GUI_SETTINGS_V1"] = '(("h566-ver" 1) ("Taluy" "TAL"))'
    oh, oe, _ = drawing_host(pick, store)
    oe.update({"*gui-lay*": [("Đáy đắp", "B1,B2")], "*gui-rows*": []})
    oe["gui-snap-load"]()
    assert ev.invoke("gui-lay-get", ["Đáy đắp"], oe, oh) == ""

    def gate(bottoms=None, owner=None):
        d = Drawing()
        box = (0.0, -20.0, 30.0, -20.0)
        d.add("tal", "LINE", "TALUY", box)
        d.ents["tal"]["pairs"].extend([(10, [0.0, -20.0]), (10, [30.0, -20.0])])
        bots = []
        for i, pts in enumerate(bottoms or []):
            name = "daydap%d" % i
            bb = (min(p[0] for p in pts), min(p[1] for p in pts),
                  max(p[0] for p in pts), max(p[1] for p in pts))
            d.add(name, "LWPOLYLINE", "DAYDAP", bb, closed=False)
            d.ents[name]["pairs"].extend((10, list(p)) for p in pts)
            if owner:
                d.ents[name]["owner"] = owner
            bots.append([Ename(name), *bb])
        h, e, _ = drawing_host(d)
        return ev.invoke("cp-dap-jobs", [[[Ename("tal"), *box]], bots,
                                         [[0.0, 0.0]], 100.0, None], e, h)

    # The bbox spans the ray but its edges meet only above the Taluy.
    assert gate([[(10.0, -21.0), (15.0, -19.0), (20.0, -21.0)]]) is None
    # Coincident or tolerance-sized gaps have no safe midpoint. A narrow real
    # gap is valid: the seed halves it instead of jumping below the bottom.
    for gap in (0.0, 0.0000001, 0.000001):
        assert gate([[(0.0, -20.0 - gap), (30.0, -20.0 - gap)]]) is None
    for gap in (0.015425, 0.05, 0.1, 2.0):
        jobs = gate([[(0.0, -20.0 - gap), (30.0, -20.0 - gap)]])
        assert len(jobs or []) == 1, (gap, jobs)
        assert abs(jobs[0][1][1] - (-20.0 - gap / 2.0)) < 1e-9, jobs
    # The nearest bottom decides; the farther one must not pull the seed down.
    jobs = gate([[(0.0, -20.05), (30.0, -20.05)],
                 [(0.0, -25.0), (30.0, -25.0)]])
    assert len(jobs or []) == 1 and jobs[0][1] == [15.0, -20.025, 0.0], jobs
    # Reported survey-size coordinates: the 0.1 jump crossed this thin gap.
    native = Drawing()
    x, y, bottom_y = 439067.141070, 2443078.049425, 2443078.034
    native.add("tal", "LINE", "TALUY", (x - 1.0, y, x + 1.0, y))
    native.add("day", "LINE", "DAYDAP", (x - 1.0, bottom_y, x + 1.0, bottom_y))
    h, e, _ = drawing_host(native)
    jobs = ev.invoke("cp-dap-jobs", [
        [[Ename("tal"), *native.ents["tal"]["box"]]],
        [[Ename("day"), *native.ents["day"]["box"]]],
        [[439045.754209, 2443084.276906]], 100.0, None], e, h)
    assert len(jobs or []) == 1, jobs
    assert jobs[0][1][0] == x and bottom_y < jobs[0][1][1] < y, jobs
    assert abs(jobs[0][1][1] - (y + bottom_y) / 2.0) < 1e-9, jobs
    # A vertical edge on the ray is a zero-distance hit (refused); below it is real.
    assert gate([[(15.0, -25.0), (15.0, -19.0)]]) is None
    jobs = gate([[(15.0, -25.0), (15.0, -22.0)]])
    assert len(jobs) == 1 and jobs[0][1] == [15.0, -21.0, 0.0], jobs
    # Another drawing space is never the same section.
    assert gate([[(0.0, -22.0), (30.0, -22.0)]], owner="other-owner") is None
    jobs = gate([[(0.0, -22.0), (30.0, -22.0)]])
    assert len(jobs) == 1 and jobs[0][1] == [15.0, -21.0, 0.0], jobs

    # A box touching the owner disk does not license a hit outside that disk.
    assert gate([[(-200.0, -200.0), (200.0, -200.0), (200.0, 50.0)]]) is None

    print("PASS: historical cp-dap-jobs midpoint/source guards and Taluy/Đáy đắp"
          " settings remain intact; live DAP no longer depends on those roles")
    print("OFFLINE ONLY: bounded Lisp/host stubs; AutoCAD was not run")


def case_gui_routing():
    """Real callbacks/request/op/H566 loop; only endpoints and host are stubbed."""
    import ast
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    calls_in = lambda nodes: [n.func.id for node in nodes for n in ast.walk(node)
                             if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    suite = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    cli = next(n for n in tree.body if isinstance(n, ast.If)
               and isinstance(n.test, ast.Compare) and isinstance(n.test.left, ast.Name)
               and n.test.left.id == "__name__")
    route = next(n for n in ast.walk(cli) if isinstance(n, ast.If)
                 and isinstance(n.test, ast.Attribute) and n.test.attr == "gui_routing_only")
    assert "case_gui_routing" not in calls_in(suite.body), "keep historical measurement inventory"
    assert calls_in(route.body).count("case_gui_routing") == 1, "focused CLI must run GUI case"
    assert calls_in(route.orelse) == ["main", "case_gui_routing"], "normal CLI must run both"
    drawing = Drawing()
    drawing.add("route-source", "LINE", "ROUTE", (1.0, 1.0, 2.0, 2.0))
    helpers, env, out = drawing_host(drawing)
    out.vars.update({"CMDACTIVE": 0, "OSMODE": 37, "CMDECHO": 1, "MILLISECS": 1000,
                     "VIEWCTR": [5., 5.], "VIEWSIZE": 20., "VIEWMODE": 0, "TILEMODE": 1,
                     "CVPORT": 2})
    env["gui-seed"]()
    calls, echoes = [], []
    command = env["command"]
    failure = None
    def observed_command(*args):
        echoes.append(out.vars["CMDECHO"])
        if (failure == "zoom" and list(args)[:2] == ["_.ZOOM", "_W"]) or (
                failure == "restore" and list(args)[:2] != ["_.ZOOM", "_W"]):
            raise RuntimeError("capture command failed")
        return command(*args)
    env["command"] = observed_command
    keys = ("giuak98", "bienk98", "morongbienk98", "danhcap", "cpdg", "dongtk",
            "bok98", "bolopdap")

    def endpoint(key):
        def call(*args):
            assert env["*gui-from*"] is True
            assert env["*gui-win*"] == [[0.0, 0.0], [10.0, 10.0]]
            assert env["*gui-zone*"] == [Ename("route-source")]
            assert out.vars["CMDECHO"] == 1, "restore caller echo before dispatch"
            calls.append((key, list(args)))
        return call

    for key in keys:
        name = "h566-op-" + key
        helpers.pop(name, None)  # Endpoints only: routing helpers remain real.
        env[name] = endpoint(key)

    for key in keys:
        calls.clear()
        env["*gui-req*"] = None
        out.tile_actions.clear()
        page = "station" if key == "giuak98" else "pld"
        ev.invoke("station-gui-actions" if page == "station" else "gui-actions",
                  [], env, helpers)
        tile = "op_dangky" if key == "giuak98" else "op_" + key
        callback = out.tile_actions[tile]
        ev.evaluate(ev.read_form(callback.replace('\\"', '"')), env, helpers)
        assert out.done == 5 and env["*gui-req*"] == [page, key, "op"]
        assert not calls, "callback queues a request, not an operation"
        env["*gui-tick*"] = [("cpdg", "1"), ("danhcap", "1")]
        out.points, out.corners = [[0.0, 0.0]], [[10.0, 10.0]]
        env["gui-op"](env["*gui-req*"][1])
        assert calls == [(key, [])], (key, calls)
        assert env["*gui-from*"] is None and env["*gui-win*"] is None
        assert env["*gui-zone*"] is None and out.vars["OSMODE"] == 37
        assert echoes and set(echoes) == {0}, "internal capture commands must be quiet"
        assert out.vars["CMDECHO"] == 1
        assert [kind for kind, _ in out.prompts[-2:]] == ["points", "corners"]
        assert any("[H566 time] ZOOM-tra-view" in str(note) for note in out.notes), out.notes

    # A caught zoom/selection/view failure still restores both caller sysvars.
    ssget = env["ssget"]
    for failure in ("zoom", "selection", "restore"):
        calls.clear()
        echoes.clear()
        out.notes.clear()
        if failure == "selection":
            env["ssget"] = lambda *_a: (_ for _ in ()).throw(RuntimeError("selection failed"))
        out.points, out.corners = [[0.0, 0.0]], [[10.0, 10.0]]
        env["gui-op"]("morongbienk98")
        assert not calls and env["*gui-zone*"] is None, failure
        assert echoes and set(echoes) == {0}, (failure, echoes)
        assert out.vars["CMDECHO"] == 1 and out.vars["OSMODE"] == 37, (failure, out.vars)
        assert any("màn hình" in str(note) for note in out.notes), (failure, out.notes)
        env["ssget"] = ssget
    failure = None

    # Unknown keys and cancellation of either corner (nil or Esc) fail closed.
    for key, points, corners in (
        ("tick", [], []), ("", [], []), (None, [], []),
        ("giuak98", [RuntimeError("esc")], []),
        ("cpdg", [[0.0, 0.0]], [RuntimeError("esc")]),
        ("morongbienk98", [RuntimeError("esc")], []),
        ("morongbienk98", [[0.0, 0.0]], [RuntimeError("esc")]),
        ("cpdg", [None], []), ("cpdg", [[0.0, 0.0]], [None]),
    ):
        calls.clear()
        out.prompts.clear()
        out.points, out.corners = list(points), list(corners)
        env["gui-op"](key)
        assert not calls and not out.points and not out.corners, (key, calls)
        if key in ("tick", "", None):
            assert not out.prompts, "invalid keys must not even prompt"
        assert env["*gui-from*"] is None and env["*gui-win*"] is None
        assert env["*gui-zone*"] is None

    # Both nil and an empty native set must refuse dispatch after real capture.
    ssget = env["ssget"]
    for empty in (None, []):
        for key in ("cpdg", "morongbienk98"):
            calls.clear()
            env["ssget"] = lambda *args, value=empty: value
            out.points, out.corners = [[0.0, 0.0]], [[10.0, 10.0]]
            env["gui-op"](key)
            assert not calls and env["*gui-zone*"] is None
            assert env["*gui-from*"] is None and env["*gui-win*"] is None
    env["ssget"] = ssget

    # Retain the original shared capture/cleanup and direct-error assertions.
    body = load_source()
    op_body = body("gui-op")
    dispatch = op_body.index("(h566-op-giuak98)")
    assert "vl-catch-all-apply" not in op_body[dispatch:], "no catch around the operation"
    assert op_body.count("vl-catch-all-apply") == 2, "only the window prompts are guarded"
    assert "(gui-capture p1 p2 nil)" in op_body
    for key in keys:
        assert "(h566-op-" + key + ")" in op_body, key
    cap_body = body("gui-capture")
    assert 'ssget (list "C" p1 p2 flt)' in cap_body, cap_body
    assert cap_body.count("ssget") == 1 and 'ssget "X"' not in cap_body, cap_body
    assert cap_body.index("cp-view-get") < cap_body.index("cp-zoom-box") < \
        cap_body.index('ssget (list "C" p1 p2 flt)') < cap_body.index("cp-view-put"), cap_body
    assert "cp-zoom-back" in cap_body, "a view without a snapshot still returns"
    assert cap_body.count("vl-catch-all-apply") == 5, cap_body
    assert "(not (vl-catch-all-error-p zok)) zok" in cap_body, cap_body
    assert "vl-catch-all-apply 'cp-view-put" in cap_body, cap_body
    assert "vl-catch-all-apply 'cp-zoom-back" in cap_body, cap_body
    win_body = body("cp-window-ssget")
    assert "*GUI-ZONE*" in win_body and "gui-capture" in win_body, win_body
    assert "(ssget" not in win_body, win_body
    for name in ("h566-op-danhcap", "kg-text-xs", "h566-op-dongtk"):
        body_text = body(name)
        assert "cp-window-ssget" in body_text, name
        assert '(ssget "C"' not in body_text, name
        assert "'ssget (list \"C\"" not in body_text, name

    # H566's actual dialog loop consumes real callback requests for every route.
    for key in keys:
        calls.clear()
        env["*gui-page*"] = "station" if key == "giuak98" else "pld"
        tile = "op_dangky" if key == "giuak98" else "op_" + key
        out.scripts = [[tile], ["close"]]
        out.dialog_names.clear()
        out.points, out.corners = [[0.0, 0.0]], [[10.0, 10.0]]
        run_body("c:h566", env, helpers)
        dialog = "station_gui" if key == "giuak98" else "kcs_gui"
        assert out.dialog_names == [dialog, dialog], (key, out.dialog_names)
        assert calls == [(key, [])] and env["*gui-req*"] is None
        assert env["*gui-zone*"] is None and env["*gui-from*"] is None

    assert not any("Ba trang Ly trinh" in str(note) for note in out.notes), out.notes

    def native_boom(*_args):
        assert env["*gui-zone*"] == [Ename("route-source")]
        raise RuntimeError("native")

    env["h566-op-giuak98"] = native_boom
    for through_loop in (False, True):
        env["*gui-page*"] = "station"
        out.scripts = [["op_dangky"]]
        out.points, out.corners = [[0.0, 0.0]], [[10.0, 10.0]]
        writes = len(out.store_writes)
        try:
            if through_loop:
                run_body("c:h566", env, helpers)
            else:
                env["gui-op"]("giuak98")
        except RuntimeError as exc:
            assert str(exc) == "native"
        else:
            raise AssertionError("an endpoint failure must not be swallowed")
        assert env["*gui-zone*"] is None, "dynamic zone must unwind on error"
        if through_loop:
            assert len(out.store_writes) == writes + 1, "save before the operation"
        # The real operation's native handler owns these flags; the endpoint is stubbed.
        env["*gui-from*"] = None
        env["*gui-win*"] = None
    print("PASS: focused real GUI routing, eight private operations, callbacks/request/"
          "H566 loop, invalid/cancel/empty capture/error propagation; host stubs only")
    case_dap_clockwise_tracer()
    case_dap_clockwise_gui()
    case_dap_clockwise_topology()


def case_dap_clockwise_tracer():
    """The real DAP entry must follow a first-layer source ring, not BOUNDARY."""
    site = bo_site()
    edges = (
        ("left", "LEFT", (0.0, 0.0), (0.0, -10.0)),
        ("bottom", "BOTTOM", (0.0, -10.0), (10.0, -10.0)),
        ("right", "SIDE", (10.0, 0.0), (10.0, -10.0)),
        ("top", "START", (0.0, 0.0), (10.0, 0.0)),
    )
    for name, layer, a, b in edges:
        site.add(name, "LINE", layer,
                 (min(a[0], b[0]), min(a[1], b[1]),
                  max(a[0], b[0]), max(a[1], b[1])))
        site.ents[name]["pairs"] = [
            pair for pair in site.ents[name]["pairs"] if pair[0] not in (10, 11)
        ] + [(10, list(a)), (11, list(b)), (410, "Model")]
    sources = tuple(name for name, *_ in edges)
    site.lay_state["START"] = "locked"
    before = bo_frozen(site, sources)
    k98_out(site, "prior_outer", "566_LOPDAP", k98_rect(-5.0, -15.0, 15.0, 5.0))
    prior_before = bo_frozen(site, ("prior_outer",))
    helpers, env, out, stream = bo_host(site)
    env.update({"*gui-from*": None, "*gui-win*": None, "*gui-zone*": None,
                "*gui-lay*": [("Lý trình", "LYTRINH")],
                "*gui-rows*": [("Lý trình", Ename("stext")),
                               ("Dóng TK", Ename("sdong"))]})
    out.vars.update({"OSMODE": 37, "CMDECHO": 1, "HPGAPTOL": 2.5,
                     "CLAYER": "SRC", "UNDOCTL": 1})
    restored = (37, 1, 2.5, "SRC", 1)
    source_recs = [[Ename(name), *site.ents[name]["box"]]
                   for name, *_ in edges]
    rrows = ev.invoke("cp-reg-dongs", [[[-20.0, -20.0], [20.0, 20.0]], ["LYTRINH"]],
                      env, helpers)
    jobs = ev.invoke("cp-dap-trace-jobs", [source_recs,
                     ["START", "LEFT", "SIDE", "BOTTOM"], [row[0] for row in rrows],
                     100.0, rrows], env, helpers)
    provenance = jobs[0][4]
    assert len(provenance) == 4 and all(edge[2] for edge in provenance), provenance
    assert any(src[1] == "START" for src in provenance[0][2]), provenance[0]
    out.picks = [[Ename(name), [0.0, 0.0]] for name in ("top", "left", "right", "bottom")] + [None]
    out.points, out.corners = [[-20.0, -20.0]], [[20.0, 20.0]]
    base_make = env["entmake"]

    def native_lwpoly_make(pairs):
        result = base_make(pairs)
        if pairs and pairs[0] == (0, "LWPOLYLINE") and out.created:
            name = out.created[-1]
            site.ents[name]["pairs"] = [
                (pair[0], list(pair[1:])) if pair[0] in (10, 11, 210) and len(pair) > 2
                else pair for pair in site.ents[name]["pairs"]
            ]
        return result

    env["entmake"] = native_lwpoly_make
    # Invoke the actual one-line public wrapper; the source function itself is
    # evaluated by the real bounded Lisp reader and all drawing calls are stubbed.
    ev.invoke("h566-op-bolopdap", [], env, helpers)
    assert tuple(out.vars[name] for name in ("OSMODE", "CMDECHO", "HPGAPTOL", "CLAYER", "UNDOCTL")) == restored, out.vars
    made = [name for name in out.created if bo_layer(site, name) == "566_LOPDAP"]
    assert len(made) == 1, ("one clockwise source ring from ordered layer picks", made, out.notes)
    result = site.ents[made[0]]["pairs"]
    ring = ent_pts(site.ents[made[0]])
    assert ring == [[0.0, 0.0], [10.0, 0.0], [10.0, -10.0], [0.0, -10.0]], result
    actual_edges = {frozenset((tuple(a), tuple(b)))
                    for a, b in zip(ring, ring[1:] + ring[:1])}
    source_edges = {frozenset((tuple(a), tuple(b))) for _, _, a, b in edges}
    assert actual_edges == source_edges, ("every output edge needs a source", actual_edges, source_edges)
    assert ring[:2] == [list(edges[3][2]), list(edges[3][3])], "first layer must anchor edge 1"
    assert (70, 1) in result and (62, 3) in result, result
    assert not bo_requests(stream), stream
    assert not any("Taluy" in str(prompt) or "Đáy đắp" in str(prompt)
                   for prompt in out.prompts), out.prompts
    assert not any(args[:2] == ["_.ZOOM", "_W"] for args in out.commands), out.commands
    assert bo_frozen(site, sources) == before, "tracing must not alter source entities"
    assert bo_frozen(site, ("prior_outer",)) == prior_before, "prior outputs stay unchanged"
    prior = list(site.ents[made[0]]["pairs"])
    out.picks = [[Ename(name), [0.0, 0.0]] for name in ("top", "left", "right", "bottom")] + [None]
    out.points, out.corners = [[-20.0, -20.0]], [[20.0, 20.0]]
    ev.invoke("h566-op-bolopdap", [], env, helpers)
    made = [name for name in out.created if bo_layer(site, name) == "566_LOPDAP"]
    assert len(made) == 1 and site.ents[made[0]]["pairs"] == prior, (
        "equivalent rerun must retain the prior output and not add a duplicate", made)
    assert bo_frozen(site, sources) == before, "rerun must leave source entities unchanged"
    print("PASS: actual h566-op-bolopdap Lisp entry creates the shuffled source ring"
          " clockwise from its first selected layer, suppresses exact reruns, and never calls BOUNDARY; offline host stubs only")


def case_dap_clockwise_gui():
    """The ordered Bo K95 field persists names and isolates captured sections."""
    helpers, env, _ = drawing_host(Drawing())
    keys = ev.invoke("gui-common-keys", [], env, helpers)
    assert "Bo K95" in keys, ("Bo K95 must be a persisted common field", keys)
    assert "Bo K95" in ev.invoke("gui-multi-keys", [], env, helpers)

    src = load_source()
    assert 'action_tile "f_bok95"' in src("gui-actions")
    assert 'gui-lay-count-fill "f_bok95" "Bo K95"' in src("gui-fill")
    assert 'gui-request \\"pld\\" \\"Bo K95\\" \\"layers\\"' in src("gui-actions")
    dcl = (ROOT / "autolisp" / "hoang_566.dcl").read_text(encoding="utf-8-sig")
    widget = dcl.split('key = "f_bok95"')[1].split("}")[0]
    assert "multiple_select = false" in widget, widget
    assert ["f_bok95"] in dcl_rows(dcl), dcl_rows(dcl)

    # Exercise the real callback and existing subdialog transaction. The list
    # keeps first spelling/order, duplicate matching is case-insensitive, and
    # only layer names (never the picked ENAMEs) are stored.
    pick = Drawing()
    pick.add("a", "LINE", "A", (0.0, 0.0, 1.0, 0.0))
    pick.add("b", "LINE", "B", (2.0, 0.0, 3.0, 0.0))
    pick.add("lower_a", "LINE", "a", (4.0, 0.0, 5.0, 0.0))
    store = {}
    helpers, env, out = drawing_host(pick, store)
    env.update({"*gui-lay*": [("Lý trình", "LYTRINH")],
                "*gui-rows*": [], "*gui-page*": "pld"})
    out.scripts = [["f_bok95"], ["add"], ["close"], []]
    out.picks = [[Ename("a")], [Ename("b")], [Ename("lower_a")], None]
    run_body("c:h566", env, helpers)
    assert out.dialog_names == ["kcs_gui", "layers_gui", "layers_gui", "kcs_gui"], out.dialog_names
    assert ev.invoke("gui-lay-get", ["Bo K95"], env, helpers) == "A,B"
    assert not any(row[0] == "Bo K95" for row in env["*gui-rows*"] or []), env["*gui-rows*"]
    assert '"Bo K95" "A,B"' in store["H566_GUI_SETTINGS_V1"], store

    # Esc cancels only the draft; removing the first item promotes B and saves it.
    saved = store["H566_GUI_SETTINGS_V1"]
    out.scripts = [["f_bok95"], ["add"], ["close"], []]
    out.picks = [[Ename("lower_a")], RuntimeError("esc")]
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["Bo K95"], env, helpers) == "A,B"
    assert store["H566_GUI_SETTINGS_V1"] == saved
    out.scripts = [["f_bok95"], [("layers", "0"), "remove"], ["close"], []]
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["Bo K95"], env, helpers) == "B"
    fresh_h, fresh_e, _ = drawing_host(Drawing(), store)
    fresh_e["gui-snap-load"]()
    assert ev.invoke("gui-lay-get", ["Bo K95"], fresh_e, fresh_h) == "B"
    out.scripts = [["f_bok95"], ["clear"], ["close"], []]
    out.store_raises.append(RuntimeError("native store down"))
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["Bo K95"], env, helpers) == "B"
    out.scripts = [["f_bok95"], ["clear"], ["close"], []]
    run_body("c:h566", env, helpers)
    assert ev.invoke("gui-lay-get", ["Bo K95"], env, helpers) == ""
    assert '("Bo K95" nil)' in store["H566_GUI_SETTINGS_V1"]

    # A valid pre-Bo-K95 snapshot clears the new field; legacy Taluy/bottom
    # names are not silently promoted to an anchor configuration.
    store["H566_GUI_SETTINGS_V1"] = (
        '(("h566-ver" 1) ("Lý trình" "LYTRINH") ("Dóng TK" "DONG") '
        '("Taluy" "TALUY") ("Đáy đắp" "DAYDAP"))')
    old_h, old_e, _ = drawing_host(Drawing(), store)
    old_e.update({"*gui-lay*": [("Bo K95", "OLD")], "*gui-rows*": []})
    old_e["gui-snap-load"]()
    assert ev.invoke("gui-lay-get", ["Bo K95"], old_e, old_h) == ""
    assert ev.invoke("gui-lay-get", ["Taluy"], old_e, old_h) == "TALUY"

    def multi_site(reverse_entities=False):
        site = Drawing()
        stations = ((0.0, "valid-a"), (300.0, "valid-b"),
                    (600.0, "gap"), (900.0, "foreign"))
        for x, prefix in stations:
            site.add(prefix + "-station", "TEXT", "LYTRINH",
                     (x - 0.6, -1.0, x + 0.6, 0.0), text="Km35+0.00", text_x=x)
            site.add(prefix + "-guide", "LINE", "DONG", (x, -100.0, x, 0.0))
            assert register_guide(site, prefix + "-guide", prefix + "-station", tk=False)
            pts = {
                "top": ((x, -10.0), (x + 10.0, -10.0)),
                "left": ((x, -20.0), (x, -10.0)),
                "right": ((x + 10.0, -20.0), (x + 10.0, -10.0)),
                "bottom": ((x, -20.0), (x + 10.0, -20.0)),
            }
            for edge, layer in (("top", "START"), ("left", "LEFT"),
                                ("right", "SIDE"), ("bottom", "BOTTOM")):
                if prefix == "gap" and edge == "bottom":
                    continue
                name = prefix + "-" + edge
                a, b = pts[edge]
                site.add(name, "LINE", layer,
                         (min(a[0], b[0]), min(a[1], b[1]),
                          max(a[0], b[0]), max(a[1], b[1])))
                site.ents[name]["pairs"] = [pair for pair in site.ents[name]["pairs"]
                                             if pair[0] not in (10, 11, 410)]
                site.ents[name]["pairs"].extend([(10, list(a)), (11, list(b)), (410, "Model")])
                if prefix == "foreign" and edge == "bottom":
                    site.ents[name]["pairs"] = [pair for pair in site.ents[name]["pairs"]
                                                 if pair[0] != 410]
                    site.ents[name]["pairs"].append((410, "Layout2"))
            if prefix == "gap":
                a, b = pts["bottom"]
                site.add("gap-frame", "LINE", "FRAME",
                         (a[0], b[1], b[0], b[1]))
                site.ents["gap-frame"]["pairs"].extend([
                    (10, list(a)), (11, list(b)), (410, "Model")])
        site.add("outside", "LINE", "BOTTOM", (1200.0, -20.0, 1210.0, -20.0))
        site.ents["outside"]["pairs"].extend([
            (10, [1200.0, -20.0]), (11, [1210.0, -20.0]), (410, "Model")])
        if reverse_entities:
            site.ents = dict(reversed(list(site.ents.items())))
        return site

    def run_gui(reverse_entities=False):
        site = multi_site(reverse_entities)
        source_names = [name for name, ent in site.ents.items()
                        if ent["lay"] in {"START", "LEFT", "SIDE", "BOTTOM", "FRAME"}]
        before = bo_frozen(site, source_names)
        helpers, env, out, stream = bo_host(site)
        registered = ev.invoke("cp-reg-dongs", [[[ -20.0, -30.0], [950.0, 10.0]],
                                                 ["LYTRINH"]], env, helpers)
        assert sorted(round(row[0][0]) for row in registered) == [0, 300, 600, 900], registered
        env["*gui-lay*"] = [("Lý trình", "LYTRINH"),
                            ("Bo K95", "START,LEFT,SIDE,BOTTOM")]
        env["*gui-rows*"] = [("Lý trình", Ename("valid-a-station")),
                             ("Dóng TK", Ename("valid-a-guide"))]
        selections = []
        native_ssget = env["ssget"]

        def observed_ssget(mode, *args):
            result = native_ssget(mode, *args)
            selections.append((mode, args, list(result or [])))
            return result

        env["ssget"] = observed_ssget
        trace_results = []
        trace_jobs = env["cp-dap-trace-jobs"]

        def observe_trace_jobs(*args):
            result = trace_jobs(*args)
            trace_results.append(result)
            return result

        env["cp-dap-trace-jobs"] = observe_trace_jobs
        base_make = env["entmake"]

        def native_lwpoly_make(pairs):
            result = base_make(pairs)
            if pairs and pairs[0] == (0, "LWPOLYLINE") and out.created:
                name = out.created[-1]
                site.ents[name]["pairs"] = [
                    (pair[0], list(pair[1:])) if pair[0] in (10, 11, 210) and len(pair) > 2
                    else pair for pair in site.ents[name]["pairs"]]
            return result

        env["entmake"] = native_lwpoly_make
        out.points, out.corners = [[-20.0, -30.0]], [[950.0, 10.0]]
        env["gui-op"]("bolopdap")
        made = [name for name in out.created if bo_layer(site, name) == "566_LOPDAP"]
        rings = sorted(tuple(tuple(point) for point in ent_pts(site.ents[name]))
                       for name in made)
        expected = [tuple((x, y) for x, y in
                          ((x0, -10.0), (x0 + 10.0, -10.0),
                           (x0 + 10.0, -20.0), (x0, -20.0)))
                    for x0 in (0.0, 300.0)]
        expected.append(((600.0, -10.0), (610.0, -10.0), (610.0, -20.0)))
        assert rings == sorted(expected), (rings, out.notes)
        gap_jobs = [j for group in trace_results for j in group or [] if j[3][0] == 600.0]
        assert len(gap_jobs) == 1 and gap_jobs[0][6] == [
            "endpoint-final-to-first", [610.0, -20.0], [600.0, -10.0], math.sqrt(200.0)]
        assert {str(s[0]) for e in gap_jobs[0][4] for s in e[2]} == {"gap-top", "gap-right"}
        assert not bo_requests(stream), stream
        assert bo_frozen(site, source_names) == before, "GUI DAP changed a source"
        assert [mode for mode, *_ in selections].count("C") == 1, selections
        wide_scans = [entry for entry in selections if entry[0] == "X"
                      and (not entry[1] or "H566_*" not in repr(entry[1][0]))]
        assert not wide_scans, ("GUI DAP must not rescan source geometry", selections)
        captured = next(result for mode, _, result in selections if mode == "C")
        assert "outside" not in [str(name) for name in captured], captured
        messages = "\n".join(str(note) for note in out.notes)
        assert "endpoint-final-to-first; không phải nét nguồn" in messages, messages
        assert "khac-khong-gian" in messages, messages
        assert not any("Taluy" in str(prompt) or "Đáy đắp" in str(prompt)
                       for prompt in out.prompts), out.prompts
        return rings

    assert run_gui() == run_gui(True), "source/station enumeration order changed the rings"

    # Old role names alone cannot start the real captured-window DAP operation.
    legacy = multi_site()
    helpers, env, out, stream = bo_host(legacy)
    env["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Taluy", "TALUY"),
                        ("Đáy đắp", "DAYDAP")]
    out.points, out.corners = [[-20.0, -30.0]], [[950.0, 10.0]]
    env["gui-op"]("bolopdap")
    assert not out.created and not bo_requests(stream), (out.created, stream, out.notes)
    assert not any("Taluy" in str(prompt) or "Đáy đắp" in str(prompt)
                   for prompt in out.prompts), out.prompts
    print("PASS: ordered Bo K95 GUI persistence and real captured-window DAP batch;"
          " independent anchors, labeled dead-end closure, foreign spaces/unselected"
          " frames excluded; offline host stubs only")


def case_dap_clockwise_topology():
    """Real Lisp follows directed first-CCW turns, with endpoint-only closure."""
    def solve(shapes, layers, offset=(0.0, 0.0), reverse=False, curved=None, taluy=None,
              live=False):
        site = Drawing()
        ox, oy = offset
        site.add("station", "TEXT", "LYTRINH",
                 (ox - 0.6, oy - 1.0, ox + 0.6, oy), text="Km35+0.00", text_x=ox)
        site.add("guide", "LINE", "DONG", (ox, oy - 100.0, ox, oy))
        assert register_guide(site, "guide", "station", tk=False)
        recs = []
        for name, layer, points, closed in shapes:
            pts = [(x + ox, y + oy) for x, y in points]
            xs, ys = zip(*pts)
            box = (min(xs), min(ys), max(xs), max(ys))
            typ = "LINE" if len(pts) == 2 and not closed and name != curved else "LWPOLYLINE"
            site.add(name, typ, layer, box, closed=closed if typ == "LWPOLYLINE" else None)
            ent = site.ents[name]
            if typ == "LINE":
                ent["pairs"] = [p for p in ent["pairs"] if p[0] not in (10, 11, 410)]
                ent["pairs"].extend([(10, list(pts[0])), (11, list(pts[1])), (410, "Model")])
            else:
                ent["pairs"] = [p for p in ent["pairs"] if p[0] not in (10, 38, 210, 410)]
                ent["pairs"].extend([(38, 0.0), (210, [0.0, 0.0, 1.0]),
                                     *((10, list(p)) for p in pts), (410, "Model")])
                if name == curved:
                    ent["pairs"].append((42, 0.25))
            recs.append([Ename(name), *box])
        if reverse:
            site.ents = dict(reversed(list(site.ents.items())))
            recs.reverse()
        helpers, env, out, _ = bo_host(site)
        if taluy is not None:
            env["*gui-lay*"] = [(key, value) for key, value in env["*gui-lay*"]
                                if key != "Taluy"] + [("Taluy", taluy)]
        rows = ev.invoke("cp-reg-dongs", [[[ox - 50.0, oy - 110.0],
                                             [ox + 80.0, oy + 10.0]],
                                            ["LYTRINH"]], env, helpers)
        before = bo_frozen(site, [str(rec[0]) for rec in recs])
        if live:
            env["*gui-lay*"].append(("Bo K95", ",".join(layers)))
            env["*gui-rows*"] = [("Lý trình", Ename("station")),
                                   ("Dóng TK", Ename("guide"))]
            env["*gui-win*"] = [[ox - 50.0, oy - 110.0], [ox + 80.0, oy + 10.0]]
            seen, trace_jobs, make = [], env["cp-dap-trace-jobs"], env["entmake"]
            out.trace_walks = []
            helpers["dap-walk-oracle"] = helpers.pop("cp-dap-trace-walk")

            def observe_walk(*args):
                result = ev.invoke("dap-walk-oracle", list(args), env, helpers)
                out.trace_walks.append(result)
                return result

            env["cp-dap-trace-walk"] = observe_walk

            def observe_jobs(*args):
                result = trace_jobs(*args)
                seen.extend(result or [])
                return result

            def native_make(pairs):
                result = make(pairs)
                if pairs and pairs[0] == (0, "LWPOLYLINE") and out.created:
                    name = out.created[-1]
                    site.ents[name]["pairs"] = [
                        (p[0], list(p[1:])) if p[0] in (10, 11, 210) and len(p) > 2
                        else p for p in site.ents[name]["pairs"]]
                return result

            env["cp-dap-trace-jobs"], env["entmake"] = observe_jobs, native_make
            ev.invoke("h566-op-bolopdap", [], env, helpers)
            jobs = seen
            assert [ent_pts(site.ents[n]) for n in out.created] == [j[1] for j in jobs], out.notes
        else:
            jobs = ev.invoke("cp-dap-trace-jobs", [recs, layers, [row[0] for row in rows],
                                                    100.0, rows], env, helpers)
            assert not out.created
        assert bo_frozen(site, [str(rec[0]) for rec in recs]) == before
        return site, helpers, env, out, recs, rows, jobs

    square =[("top", "START", [(0.0, 0.0), (10.0, 0.0)], False),
              ("right", "SIDE", [(10.0, 0.0), (10.0, -10.0)], False),
              ("bottom", "BOTTOM", [(10.0, -10.0), (0.0, -10.0)], False),
              ("left", "LEFT", [(0.0, -10.0), (0.0, 0.0)], False)]
    layers = ["START", "LEFT", "SIDE", "BOTTOM"]

    # Driving oracle: the live entry must take the divider, not union both cells.
    junctions = [("top", "START", [(0.0, 0.0), (20.0, 0.0)], False),
                 square[3], square[2],
                 ("divider", "SIDE", [(10.0, 0.0), (10.0, -10.0)], False),
                 ("far-right", "SIDE", [(20.0, 0.0), (20.0, -10.0)], False),
                 ("far-bottom", "BOTTOM", [(10.0, -10.0), (20.0, -10.0)], False)]
    *_, jobs = solve(junctions, layers, live=True)
    assert jobs and jobs[0][1] == [[0.0, 0.0], [10.0, 0.0],
                                 [10.0, -10.0], [0.0, -10.0]], (
        "live first-CCW divider must win over a larger exterior", jobs)

    reversed_square =[(name, layer, list(reversed(pts)), closed)
                       for name, layer, pts, closed in square]
    *_, reversed_jobs = solve(reversed_square, layers, reverse=True)
    assert reversed_jobs[0][1] == [[0.0, 0.0], [10.0, 0.0],
                                   [10.0, -10.0], [0.0, -10.0]]
    site, helpers, env, _, recs, _, _ = solve(square, layers)
    site.ents["right"]["pairs"] = [
        (code, [*value[:2], 5e-7]) if code in (10, 11) else (code, value)
        for code, value in site.ents["right"]["pairs"]]
    assert not ev.invoke("cp-dap-trace-collect", [recs, layers, 0.0], env, helpers), (
        "distinct elevations must not be projected onto the anchor plane")

    # Endpoint-on-interior T junction turns the anchored face; its overshoot
    # remains a graph-only tail and never becomes output.
    t_shapes = [("top", "START", [(0.0, 0.0), (15.0, 0.0)], False), *square[1:]]
    _, _, _, _, _, _, jobs = solve(t_shapes, layers)
    assert jobs and len(jobs) == 1, ("T-contact plus overshoot must close one face", jobs)
    assert jobs[0][1] == [[0.0, 0.0], [10.0, 0.0], [10.0, -10.0], [0.0, -10.0]], jobs[0]
    assert any(str(src[0]) == "top" for src in jobs[0][4][0][2]), jobs[0][4][0]

    # An independent open excavation Taluy on the same first layer must not
    # veto the right-hand closed fill component. Analytical input, not native geometry.
    mixed = [("left-cut-taluy", "START", [(-30.0, -3.0), (-12.0, -11.0)], False),
             *t_shapes]
    for reverse in (False, True):
        *_, mixed_jobs = solve(mixed, layers, (439245.754, 2443082.876), reverse)
        assert len(mixed_jobs) == 1, ("open cut plus independent fill", mixed_jobs)
        assert not any(str(src[0]) == "left-cut-taluy"
                       for edge in mixed_jobs[0][4] for src in edge[2]), mixed_jobs

    # A transverse overshooting cut crosses both section sides. Its bounded
    # upper face is uniquely anchored by START; the lower face is not.
    cross_shapes = [*square, ("mid", "MID", [(-2.0, -5.0), (12.0, -5.0)], False)]
    _, helpers, env, _, recs, _, jobs = solve(cross_shapes, [*layers, "MID"])
    atoms = ev.invoke("cp-dap-trace-collect", [recs, [*layers, "MID"], 0.0], env, helpers)
    for cross in ((0.0, -5.0), (10.0, -5.0)):
        incidences = sum(1 for edge in atoms if cross in (tuple(edge[0]), tuple(edge[1])))
        assert incidences == 4, ("transverse crossing must node both source paths", cross, atoms)
    assert len(jobs) == 1 and jobs[0][1] == [
        [0.0, 0.0], [10.0, 0.0], [10.0, -5.0], [0.0, -5.0]], jobs

    # Intersections within the old tb-xing endpoint exclusion are real.
    # A gap immediately after the CW anchor yields only two vertices: it cannot
    # justify an intermediate jump or a zero-area closing segment.
    near = [("top", "START", [(0.0, 0.0), (10.0, 0.0)], False),
            ("right", "SIDE", [(1e-5, 0.0), (1e-5, -10.0)], False),
            ("bottom", "BOTTOM", [(1e-5, -10.0), (0.0, -10.0)], False),
            ("left", "LEFT", [(0.0, -10.0), (0.0, 0.0)], False)]
    *_, jobs = solve(near, layers)
    assert len(jobs) == 1 and jobs[0][1] == [
        [0.0, 0.0], [1e-5, 0.0], [1e-5, -10.0], [0.0, -10.0]], jobs
    gap = [("top", "START", [(0.0, 0.0), (10.0, 0.0)], False),
           ("right", "SIDE", [(10.0000005, 0.0), (10.0000005, -10.0)], False),
           ("bottom", "BOTTOM", [(10.0000005, -10.0), (0.0, -10.0)], False),
           ("left", "LEFT", [(0.0, -10.0), (0.0, 0.0)], False)]
    *_, jobs = solve(gap, layers)
    assert not jobs, ("a real 5e-7 gap must not be snapped closed", jobs)

    # The first CCW spur MUST be followed, not peeled to recover a nicer ring.
    spur = [*square, ("spur", "SPUR", [(5.0, -10.0), (5.0, -5.0)], False)]
    _, helpers, env, out, _, _, jobs = solve(spur, [*layers, "SPUR"], live=True)
    assert len(jobs) == 1 and jobs[0][1] == [
        [0.0, 0.0], [10.0, 0.0], [10.0, -10.0], [5.0, -10.0], [5.0, -5.0]], jobs
    assert any(str(src[0]) == "spur" for src in jobs[0][4][-1][2]), jobs
    assert jobs[0][6] == ["endpoint-final-to-first", [5.0, -5.0], [0.0, 0.0], math.sqrt(50.0)]
    assert any("không phải nét nguồn" in str(n) and "L=7.0710678119" in str(n)
               for n in out.notes), out.notes

    # A later perimeter layer can close geometry but cannot stand in for the
    # configured first-layer anchor.
    no_anchor = [("top-late", "LATE", square[0][2], False), *square[1:]]
    _, _, _, out, _, _, jobs = solve(no_anchor, layers)
    assert not jobs and any("khong-co-anchor-lop-dau" in str(note) for note in out.notes), (
        jobs, out.notes)

    # A selected bulged source refuses the section instead of taking its chord.
    curved = [("curve-start", "START", square[0][2], False), *square[1:]]
    _, _, _, out, _, _, jobs = solve(curved, layers, curved="curve-start")
    assert not jobs and any("nguon-khong-ho-tro" in str(note) and "[START]" in str(note)
                            for note in out.notes), (jobs, out.notes)

    # Full reversed and partial coincident bottom paths share atomic edges and
    # preserve every source identity without multiplying the resulting face.
    overlap = [*square,
               ("bottom-full-reversed", "BOTTOM", [(0.0, -10.0), (10.0, -10.0)], False),
               ("bottom-short-a", "BOTTOM", [(2.0, -10.0), (5.0, -10.0)], False),
               ("bottom-short-b", "BOTTOM", [(8.0, -10.0), (5.0, -10.0)], False)]
    _, helpers, env, _, _, _, jobs = solve(overlap, layers)
    assert jobs and len(jobs) == 1, jobs
    for edge in jobs[0][4]:
        for src in edge[2]:
            assert all(ev.invoke("cp-dap-trace-on-segment", [point, src[3], src[4]],
                                 env, helpers) for point in edge[:2]), (edge, src)
    assert ev.invoke("cp-dap-trace-same-ring", [[[0.0, 0.0], [5.0, 0.0],
        [10.0, 0.0], [10.0, -10.0], [0.0, -10.0]],
        [[0.0, 0.0], [10.0, 0.0], [10.0, -10.0], [0.0, -10.0]]], env, helpers)
    site, helpers, env, _, _, _, prior_jobs = solve(square, layers)
    k98_out(site, "segmented-prior", "566_LOPDAP", [[0.0, 0.0], [0.0, -10.0],
            [10.0, -10.0], [10.0, 0.0], [5.0, 0.0]], space="Model")
    prior = [[prior_jobs[0][3], "566_LOPDAP", [Ename("segmented-prior")]]]
    assert ev.invoke("cp-dap-trace-taken", [prior_jobs[0], prior], env, helpers)
    bottom_sources = {str(src[0]) for edge in jobs[0][4]
                      if edge[0][1] == -10.0 and edge[1][1] == -10.0
                      for src in edge[2]}
    assert {"bottom", "bottom-full-reversed", "bottom-short-a", "bottom-short-b"} <= bottom_sources, (
        bottom_sources, jobs[0][4])

    # Repeated and reversed first-layer records merge provenance and still
    # anchor the face once, independent of input order.
    repeated_anchor = [*square,
                       ("top-reversed-copy", "START", [(10.0, 0.0), (0.0, 0.0)], False)]
    _, _, _, _, _, _, jobs = solve(repeated_anchor, layers, reverse=True)
    assert len(jobs) == 1 and {str(src[0]) for src in jobs[0][4][0][2]} == {
        "top", "top-reversed-copy"}, jobs

    # A genuinely closed first-layer polyline anchors without a later-layer fallback.
    closed = [("closed-start", "START", [(0.0, 0.0), (10.0, 0.0),
                                           (10.0, -10.0), (0.0, -10.0)], True)]
    *_, jobs = solve(closed, ["START"])
    assert len(jobs) == 1 and jobs[0][1] == [
        [0.0, -10.0], [0.0, 0.0], [10.0, 0.0], [10.0, -10.0]], jobs

    # First-layer components are independent: distinct anchored squares emit
    # twice; two separated anchor runs on the same square coalesce once.
    disjoint = []
    for x, prefix in ((0.0, "a"), (20.0, "b")):
        disjoint.extend((name, layer, [(x + p[0], p[1]) for p in pts], False)
                        for name, layer, pts, _ in square)
        disjoint[-4:] = [(prefix + "-" + name, layer, pts, closed)
                         for name, layer, pts, closed in disjoint[-4:]]
    *_, jobs = solve(disjoint, layers)
    assert len(jobs) == 2, jobs
    two_anchors = [(name, "START" if layer in ("START", "BOTTOM") else layer, pts, closed)
                   for name, layer, pts, closed in square]
    _, helpers, env, _, recs, _, jobs = solve(two_anchors, ["START", "LEFT", "SIDE"])
    assert len(jobs) == 1, jobs
    atoms = ev.invoke("cp-dap-trace-collect", [recs, ["START", "LEFT", "SIDE"], 0.0], env, helpers)
    comps = ev.invoke("cp-dap-trace-anchor-components", [atoms, "START"], env, helpers)
    assert len(comps) == 2
    for comp in comps:
        hit = ev.invoke("cp-dap-trace-anchor", [atoms, "START", comp], env, helpers)
        assert atoms[hit[0]] in comp and str(hit[1][0]) in ("bottom", "top"), hit

    # Independent hand-specified half-edge oracle at EVERY junction. Arrivals
    # from west/east/south/oblique include a 333->90 degree angular wraparound.
    route = [(0.0, 0.0), (8.0, 0.0), (8.0, -8.0), (4.0, -8.0),
             (0.0, -6.0), (0.0, -3.0)]
    angular = [(f"route-{i}", "START" if i == 0 else "SIDE", [a, b], False)
               for i, (a, b) in enumerate(zip(route, route[1:] + route[:1]))]
    branches = [((8.0, 0.0), (12.0, 0.0)), ((8.0, 0.0), (8.0, 3.0)),
                ((8.0, -8.0), (8.0, -12.0)), ((8.0, -8.0), (12.0, -8.0)),
                ((4.0, -8.0), (6.0, -10.0)), ((0.0, -6.0), (-3.0, -6.0)),
                ((0.0, -6.0), (-2.0, -9.0)), ((0.0, -3.0), (-3.0, -3.0)),
                ((0.0, 0.0), (2.0, -1.0))]
    angular += [(f"branch-{i}", "SIDE", [a, b], False) for i, (a, b) in enumerate(branches)]
    for offset, reverse in (((0.0, 0.0), False), ((0.0, 0.0), True),
                            ((439045.754, 2443084.277), True)):
        shapes = [(n, l, list(reversed(p)) if reverse else p, c) for n, l, p, c in angular]
        _, helpers, env, out, _, _, jobs = solve(shapes, ["START", "SIDE"], offset, reverse, live=True)
        expected = [[x + offset[0], y + offset[1]] for x, y in route]
        directions = [[a, b] for a, b in zip(expected, expected[1:] + expected[:1])]
        assert len(jobs) == 1 and jobs[0][1] == expected and jobs[0][6] is None, jobs
        walks = [w for w in out.trace_walks if w[0] == expected]
        assert len(walks) == 1 and walks[0][2] == directions, out.trace_walks
        assert len(jobs[0][4]) == len(directions) and len(out.trace_walks) <= 2
        for (a, b), edge in zip(directions, jobs[0][4]):
            assert {tuple(a), tuple(b)} == {tuple(edge[0]), tuple(edge[1])}, edge
        assert not any("endpoint-final-to-first" in str(n) for n in out.notes)

    # Both initial directions can genuinely be CW on different open tails.
    # Choose canonical a->b, never area score, source order or reverse-after-walk.
    two_directions = [square[0], square[1],
                      ("upper-tail", "LEFT", [(0.0, 0.0), (0.0, 10.0)], False)]
    _, helpers, env, out, recs, _, jobs = solve(two_directions, layers, reverse=True, live=True)
    assert jobs[0][1] == [[0.0, 0.0], [10.0, 0.0], [10.0, -10.0]], jobs
    atoms = ev.invoke("cp-dap-trace-collect", [recs, layers, 0.0], env, helpers)
    opposite = ev.invoke("cp-dap-trace-walk", [[10.0, 0.0], [0.0, 0.0], atoms], env, helpers)
    assert ev.invoke("cp-dap-trace-area", [opposite[0]], env, helpers) < 0.0, opposite

    # A real 5e-7 final gap remains two exact distinct nodes. Exactly ONE edge
    # is labeled generated; none of the real atoms gains fake provenance.
    endpoint_gap = [*square[:3], ("left-gap", "LEFT", [(0.0, -10.0), (0.0, -5e-7)], False)]
    site, helpers, env, out, recs, _, jobs = solve(endpoint_gap, layers, live=True)
    expected = [[0.0, 0.0], [10.0, 0.0], [10.0, -10.0], [0.0, -10.0], [0.0, -5e-7]]
    assert len(jobs) == 1 and jobs[0][1] == expected, jobs
    assert jobs[0][6] == ["endpoint-final-to-first", expected[-1], expected[0], 5e-7], jobs
    assert len(jobs[0][4]) == len(expected) - 1
    atoms = ev.invoke("cp-dap-trace-collect", [recs, layers, 0.0], env, helpers)
    vertices = {tuple(p) for e in atoms for p in e[:2]}
    assert (0.0, 0.0) in vertices and (0.0, -5e-7) in vertices
    for i, edge in enumerate(jobs[0][4]):
        assert {tuple(p) for p in edge[:2]} == {tuple(expected[i]), tuple(expected[i + 1])}
        assert edge[2] and all(ev.invoke("cp-dap-trace-on-segment", [p, s[3], s[4]],
                                        env, helpers) for s in edge[2] for p in edge[:2])
    assert not any({tuple(p) for p in e[:2]} == {tuple(expected[-1]), tuple(expected[0])}
                   for e in atoms), atoms
    assert sum("endpoint-final-to-first; không phải nét nguồn" in str(n) for n in out.notes) == 1
    assert any("(0.00000000,-0.00000050)->(0.00000000,0.00000000), L=0.0000005000" in str(n)
               for n in out.notes), out.notes
    before = bo_frozen(site, list(site.ents))
    env["*gui-zone*"] = [Ename(n) for n in site.ents]
    ev.invoke("h566-op-bolopdap", [], env, helpers)
    assert len(out.created) == 1 and bo_frozen(site, list(site.ents)) == before
    assert sum("endpoint-final-to-first; không phải nét nguồn" in str(n) for n in out.notes) == 1

    # A loop back to a NON-start junction is not an endpoint. No supplemental
    # segment is allowed on it, on a traversal cap or on self-crossing closure.
    lollipop = [square[0], ("loop", "SIDE", [(10.0, 0.0), (10.0, -10.0),
                                            (20.0, -10.0), (20.0, 0.0)], True)]
    _, _, _, out, _, _, jobs = solve(lollipop, layers, live=True)
    assert not jobs and any(w[4] == "chu-trinh-khong-ve-dau" for w in out.trace_walks)
    assert all(w[3] is None for w in out.trace_walks), out.trace_walks
    _, helpers, env, _, recs, _, _ = solve(square, layers)
    atoms = ev.invoke("cp-dap-trace-collect", [recs, layers, 0.0], env, helpers)
    # Host-only reduced length forces the ACTUAL Lisp traversal bound, not a new setting.
    env["length"] = lambda seq: 1 if seq is atoms else len(seq or [])
    capped = ev.invoke("cp-dap-trace-walk", [[0.0, 0.0], [10.0, 0.0], atoms], env, helpers)
    del env["length"]
    assert capped[0] is None and capped[3] is None and capped[4] == "vuot-gioi-han-duyet", capped
    for shape, reason in (([(0.0, 0.0), (10.0, 0.0), (0.0, -10.0), (10.0, -10.0)],
                           "duong-bao-tu-cat"),
                          ([(0.0, 0.0), (10.0, 0.0), (20.0, 0.0)],
                           "duong-bao-khong-dien-tich")):
        path = [(f"path-{i}", "START" if i == 0 else "SIDE", [a, b], False)
                for i, (a, b) in enumerate(zip(shape, shape[1:]))]
        _, _, _, out, _, _, jobs = solve(path, layers, live=True)
        assert not jobs and any(w[4] == reason for w in out.trace_walks), (jobs, out.trace_walks)
        assert all(w[3] is None for w in out.trace_walks)

    # Existing configured Taluy semantics classify only the chosen greedy path.
    # They must NEVER bypass its divider to recover the old larger exterior.
    fill = [("fill-taluy", "SLOPE", [(0.0, 0.0), (20.0, -4.0)], False),
            ("fill-left", "LEFT", [(0.0, 0.0), (0.0, -10.0)], False),
            ("divider", "SIDE", [(10.0, -2.0), (10.0, -10.0)], False),
            ("fill-right", "SIDE", [(20.0, -4.0), (20.0, -10.0)], False),
            ("fill-bottom", "BOTTOM", [(0.0, -10.0), (20.0, -10.0)], False)]
    fill_layers = ["SLOPE", "LEFT", "SIDE", "BOTTOM"]
    chosen = [[0.0, 0.0], [10.0, -2.0], [10.0, -10.0], [0.0, -10.0]]
    cut = [("cut-taluy", "SLOPE", [(-30.0, -10.0), (-10.0, -2.0)], False),
           ("cut-left", "LEFT", [(-30.0, -10.0), (-30.0, 0.0)], False),
           ("cut-top", "BOTTOM", [(-30.0, 0.0), (-10.0, 0.0)], False),
           ("cut-right", "SIDE", [(-10.0, 0.0), (-10.0, -2.0)], False)]
    *_, jobs = solve(cut, fill_layers, taluy="SLOPE")
    assert not jobs, ("closed excavation must not be emitted", jobs)
    for offset, reverse in (((0.0, 0.0), False), ((439045.754, 2443084.277), True)):
        shapes = [(n, l, list(reversed(p)) if reverse else p, c) for n, l, p, c in [*cut, *fill]]
        site, helpers, env, _, recs, rows, jobs = solve(shapes, fill_layers, offset, reverse, taluy="SLOPE", live=True)
        expected = [[x + offset[0], y + offset[1]] for x, y in chosen]
        assert len(jobs) == 1 and jobs[0][1] == expected and jobs[0][6] is None, jobs
        assert any(str(s[0]) == "divider" for e in jobs[0][4] for s in e[2]), jobs
        assert not any(str(s[0]).startswith("cut-") for e in jobs[0][4] for s in e[2]), jobs
        frozen = bo_frozen(site, [str(r[0]) for r in recs])
        k98_out(site, "foreign-prior", "566_LOPDAP", expected, space="Paper")
        prior = [[jobs[0][3], "566_LOPDAP", [Ename("foreign-prior")]]]
        assert not ev.invoke("cp-dap-trace-taken", [jobs[0], prior], env, helpers)
        k98_out(site, "same-prior", "566_LOPDAP", expected, space="Model")
        prior.append([jobs[0][3], "566_LOPDAP", [Ename("same-prior")]])
        assert ev.invoke("cp-dap-trace-taken", [jobs[0], prior], env, helpers)
        again = ev.invoke("cp-dap-trace-jobs", [recs, fill_layers, [rows[0][0]], 100.0, rows], env, helpers)
        assert len(again) == 1 and again[0][1] == expected
        original = site.ents["fill-right"]["pairs"]
        site.ents["fill-right"]["pairs"] = [(410, "Paper") if c == 410 else (c, v) for c, v in original]
        assert not ev.invoke("cp-dap-trace-jobs", [recs, fill_layers, [rows[0][0]], 100.0, rows], env, helpers)
        site.ents["fill-right"]["pairs"] = original
        assert bo_frozen(site, [str(r[0]) for r in recs]) == frozen
    mirrored = [(n, l, [(-x, y) for x, y in p], c) for n, l, p, c in [*cut, *fill]]
    *_, jobs = solve(mirrored, fill_layers, taluy="SLOPE")
    assert len(jobs) == 1 and jobs[0][1] == [
        [-20.0, -4.0], [-10.0, -2.0], [-10.0, -10.0], [-20.0, -10.0]], jobs
    *_, jobs = solve(fill, ["BOTTOM", "SLOPE", "LEFT", "SIDE"], taluy="SLOPE")
    assert len(jobs) == 1 and all(p[1] == -10.0 for p in jobs[0][4][0][:2]), jobs
    two_fills = [*fill, *(("other-" + n, l, [(x - 45.0, y) for x, y in p], c) for n, l, p, c in fill)]
    *_, jobs = solve(two_fills, fill_layers, taluy="SLOPE")
    assert len(jobs) == 2, jobs
    for role, ambiguous in (
            ("START", [square[0], ("bottom-role", "START", square[2][2], False), square[1], square[3]]),
            ("ROLE", [(n, "ROLE" if l == "LEFT" else l, p, c) for n, l, p, c in square])):
        _, _, _, out, _, _, jobs = solve(ambiguous, [*layers, "ROLE"], taluy=role)
        assert not jobs and any("taluy-khong-xac-dinh-phia-dap" in str(n) for n in out.notes), out.notes

    # Disconnected interior sources cannot change any prescribed junction turn;
    # no station-wide face/hole enumeration or union veto belongs in this walk.
    inner = [("inner", "INNER", [(2.0, -2.0), (8.0, -2.0), (8.0, -8.0), (2.0, -8.0)], True)]
    *_, jobs = solve([*square, *inner], [*layers, "INNER"])
    assert len(jobs) == 1 and jobs[0][1] == [list(p) for p in (
        (0.0, 0.0), (10.0, 0.0), (10.0, -10.0), (0.0, -10.0))] and jobs[0][6] is None, jobs

    # Generated result and marker layers are never eligible as source geometry.
    for layer in ("566_CPDG", "566_CPDG_LDXKC", "566_CPDG_TC", "566_CPDG_OFF",
                  "566_K98_LDXKC", "566_K98_TC", "566_LOPDAP", "H566_BO",
                  "H566_DIEMBO", "H566_VONGTRON", "H566_DONG", "H566_LYTRINH"):
        protected = [(name, layer, pts, closed) for name, _, pts, closed in square]
        *_, jobs = solve(protected, [layer])
        assert not jobs, (layer, jobs)

    # Local-coordinate orientation remains stable at survey values and under
    # entity enumeration reversal.
    for reversed_input in (False, True):
        *_, jobs = solve(t_shapes, layers, (440000.0, 2443000.0), reversed_input)
        assert len(jobs) == 1 and jobs[0][1] == [
            [440000.0, 2443000.0], [440010.0, 2443000.0],
            [440010.0, 2442990.0], [440000.0, 2442990.0]], jobs

    # Synthetic numeric seed only; no native station vertices are assumed.
    numeric_helpers, numeric_env, _, _ = bo_host(Drawing())
    a, b = [439246.0, 2443083.0], [439275.0, 2443071.0]
    c, d = [439243.73, 2443067.56], [439269.73, 2443089.56]
    numeric_env["*CP-DAP-WHY*"] = None
    contacts = ev.invoke("cp-dap-trace-contacts", [a, b, c, d],
                         numeric_env, numeric_helpers)
    assert len(contacts) == 1, contacts
    signature = None
    for reverse in (False, True):
        for swap in (False, True):
            aa, bb = (b, a) if reverse else (a, b)
            cc, dd = (d, c) if reverse else (c, d)
            sa = ["numeric-a", "SIDE", ["numeric-a", 0], aa, bb]
            sb = ["numeric-b", "SIDE", ["numeric-b", 0], cc, dd]
            edges = [[aa, bb, [sa]], [cc, dd, [sb]]]
            if swap:
                edges.reverse()
            atoms = ev.invoke("cp-dap-trace-node", [edges], numeric_env, numeric_helpers)
            assert atoms and len(atoms) == 4, (reverse, swap, atoms)
            point = contacts[0]
            assert sum(point in edge[:2] for edge in atoms) == 4, atoms
            assert {str(src[0]) for edge in atoms for src in edge[2]} == {
                "numeric-a", "numeric-b"}, atoms
            for edge in atoms:
                for src in edge[2]:
                    assert all(ev.invoke("cp-dap-trace-on-segment", [p, src[3], src[4]],
                                         numeric_env, numeric_helpers) for p in edge[:2]), (edge, src)
            current = frozenset(
                (frozenset(tuple(point) for point in edge[:2]),
                 tuple(sorted(str(src[0]) for src in edge[2]))) for edge in atoms)
            assert signature is None or current == signature, (signature, current)
            signature = current

    # Creation/readback/cleanup failures touch only the newly owned result.
    site, helpers, env, out, _, _, jobs = solve(square, layers)
    sources = tuple(name for name, *_ in square)
    k98_out(site, "prior", "566_LOPDAP", k98_rect(-5.0, -15.0, 15.0, 5.0))
    before = bo_frozen(site, (*sources, "prior"))
    make = env["entmake"]
    erase = env["entdel"]
    env["entmake"] = lambda pairs: None if pairs and pairs[0] == (0, "LWPOLYLINE") else make(pairs)
    assert ev.invoke("cp-dap-trace-make", [jobs[0]], env, helpers) == 0
    assert bo_frozen(site, (*sources, "prior")) == before and not out.created

    # A changed tail without entmake's acknowledgement is unowned: halt,
    # never erase the unexpected entity just because it appeared last.
    def unconfirmed_make(pairs):
        make(pairs)
        return None

    env["entmake"] = unconfirmed_make
    assert ev.invoke("cp-dap-trace-make", [jobs[0]], env, helpers) == -1
    assert len(out.created) == 1 and bo_frozen(site, (*sources, "prior")) == before
    assert erase(Ename(out.created[0]))

    def bad_readback(pairs):
        result = make(pairs)
        if pairs and pairs[0] == (0, "LWPOLYLINE") and out.created:
            name = out.created[-1]
            site.ents[name]["pairs"] = [
                (62, 1) if pair[0] == 62 and not missing_flags else pair
                for pair in site.ents[name]["pairs"]
                if not (missing_flags and pair[0] == 70)]
        return result

    env["entmake"] = bad_readback
    for missing_flags in (False, True):
        assert ev.invoke("cp-dap-trace-make", [jobs[0]], env, helpers) == 0
        assert bo_frozen(site, (*sources, "prior")) == before and not out.created
    env["entdel"] = lambda _name: None
    assert ev.invoke("cp-dap-trace-make", [jobs[0]], env, helpers) == -1
    assert len(out.created) == 1 and bo_frozen(site, (*sources, "prior")) == before
    env["entdel"] = erase
    assert erase(Ename(out.created[0]))
    assert not out.created and bo_frozen(site, (*sources, "prior")) == before

    print("PASS: DAP exact noding, live first-CCW directed junction oracles, endpoint-only"
          " labeled closure, CW anchors/Taluy, refusal, rerun and owned-output safety; actual Lisp only")


class DapGuiContractTests(unittest.TestCase):
    def test_ordered_bok95_settings_and_captured_batch(self):
        case_dap_clockwise_gui()


class DapTopologyContractTests(unittest.TestCase):
    def test_exact_noding_and_greedy_walk(self):
        case_dap_clockwise_topology()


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


def extend_cmd(out, site, stream):
    """Record native commands and model EXTEND edges and endpoints.

    The boundary response is either "" (every entity present when the
    command runs) or an explicit selection set. Only a proper crossing is
    an edge in the extension direction; a collinear boundary is not. The
    chosen end moves to the nearest crossing, or stays put when none is
    reachable. This is a bounded model of native EXTEND, not a host run.
    """
    base = native_cmd(out, site, stream)

    def point(pair):
        if not pair or pair[0] not in (10, 11):
            return None
        if len(pair) > 2 and all(isinstance(value, (int, float))
                                 for value in pair[1:3]):
            return [pair[1], pair[2]]
        value = pair[1]
        return list(value[:2]) if isinstance(value, (list, tuple)) else None

    def verts(name):
        pairs = site.ents[name]["pairs"]
        if site.ents[name]["typ"] == "LINE":
            a = next((point(pair) for pair in pairs
                      if pair and pair[0] == 10), None)
            b = next((point(pair) for pair in pairs
                      if pair and pair[0] == 11), None)
            return [a, b] if a and b else []
        return [point(pair) for pair in pairs
                if pair and pair[0] == 10 and point(pair)]

    def segs(name):
        pts = verts(name)
        return list(zip(pts, pts[1:]))

    def crossing(origin, direction, a, b):
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = direction[0] * ey - direction[1] * ex
        if abs(den) < 1e-12:
            return None
        t = ((a[0] - origin[0]) * ey
             - (a[1] - origin[1]) * ex) / den
        u = ((a[0] - origin[0]) * direction[1]
             - (a[1] - origin[1]) * direction[0]) / den
        if t > 1e-9 and (out.vars.get("EDGEMODE", 0) == 1
                         or -1e-9 <= u <= 1 + 1e-9):
            return t
        return None

    def command(args):
        base(args)
        args = list(args)
        if str(args[0]).upper() != "_.EXTEND":
            return True
        spec = args[1] if len(args) > 1 else ""
        explicit = isinstance(spec, (list, tuple))
        if explicit:
            assert len(args) >= 5 and args[2] == "" and args[-1] == "", (
                "EXTEND must end cutting-edge selection before picking copies", args)
        names = ([str(name) for name in spec] if explicit else list(site.ents))
        tokens = [tok for tok in args[3 if explicit else 2:-1]
                  if isinstance(tok, (list, tuple)) and len(tok) == 2]
        for tok in tokens:
            name = str(tok[0])
            pick = tok[1]
            if name not in site.ents:
                continue
            pts = verts(name)
            if len(pts) < 2:
                continue
            first, last = pts[0], pts[-1]
            near, far = ((first, pts[1])
                         if ((first[0] - pick[0]) ** 2
                             + (first[1] - pick[1]) ** 2)
                         <= ((last[0] - pick[0]) ** 2
                             + (last[1] - pick[1]) ** 2)
                         else (last, pts[-2]))
            dx, dy = near[0] - far[0], near[1] - far[1]
            best = None
            for other in names:
                if other == name or other not in site.ents:
                    continue
                for a, b in segs(other):
                    t = crossing(near, (dx, dy), a, b)
                    if t is not None and (best is None or t < best):
                        best = t
            if best is None:
                continue
            moved = [near[0] + best * dx, near[1] + best * dy]
            if len(near) > 2:
                moved.append(near[2])
            ent = site.ents[name]
            pairs = ent["pairs"]
            if near is first:
                index = next(i for i, pair in enumerate(pairs)
                             if pair and pair[0] == 10)
            elif ent["typ"] == "LINE":
                index = next(i for i, pair in enumerate(pairs)
                             if pair and pair[0] == 11)
            else:
                index = [i for i, pair in enumerate(pairs)
                         if pair and pair[0] == 10][-1]
            old = pairs[index]
            if len(old) > 2:
                new = [old[0], moved[0], moved[1]]
            else:
                new = [old[0], moved]
            pairs[index] = tuple(new) if isinstance(old, tuple) else new
            moved_pts = verts(name)
            xs = [point[0] for point in moved_pts]
            ys = [point[1] for point in moved_pts]
            ent["box"] = (min(xs), min(ys), max(xs), max(ys))
        return True
    return command


def station_host(site, store=None):
    helpers, env, out = drawing_host(site, store)
    env.update(
        {
            "*gui-from*": True,
            "*gui-win*": [[-50.0, -100.0], [50.0, 100.0]],
            "*gui-lay*": [
                ("Lý trình", "LYTRINH"),
                ("Dóng TK", "DONG"),
                ("Text TK", "TEXTK"),
                ("K98", "K98,H566_vongtron"),
            ],
            "*gui-rows*": [
                ("Lý trình", Ename("stext")),
                ("Dóng TK", Ename("sdong")),
            ],
            "*gui-zone*": [Ename(name) for name in site.ents],
            "*cpdg-off*": 0.0,
            "*cpdg-tk-off*": 0.0,
            "*cpdg-rad*": 100.0,
            "*lt-text*": ["LYTRINH"],
            "*lt-dong*": ["DONG"],
            "*lt-kl*": ["K98", "H566_vongtron"],
        }
    )
    out.vars.update(
        {"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
         "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER", "HPGAPTOL": 0.0}
    )
    helpers.pop("cp-cmd")
    return helpers, env, out


class K98SideExtensionTests(unittest.TestCase):
    def test_floor_only_native_stroke_is_skipped_not_refused(self):
        """The exact logged native source: one K98 stroke, no side at all."""
        layer = "TK-DBO-1803-Mc kết cấu nền mã 3"
        points = [(431853.75434913, 2442082.30852976),
                  (431856.15420945, 2442082.18218087)]
        dr = Drawing()
        dr.add("flat", "LWPOLYLINE", layer,
               (points[0][0], points[0][1], points[1][0], points[1][1]),
               closed=False)
        dr.ents["flat"]["pairs"] = [
            (0, "LWPOLYLINE"), (5, "2748996"), (8, layer), (70, 0),
            (10, list(points[0])), (10, list(points[1])),
        ]
        helpers, env, out = drawing_host(dr)
        record = ["flat", *dr.ents["flat"]["box"]]
        # Use the live eligibility path, not the superseded terminal-chain helper.
        source = ev.invoke("kb-side-read", [record], env, helpers)
        self.assertIsNotNone(source)
        self.assertEqual((source[1], source[3]), (layer, "2748996"))
        self.assertFalse(ev.invoke("kb-side-bearing", [source[0]], env, helpers))
        self.assertIsNone(env.get("*cp-k98-why*"), env.get("*cp-k98-why*"))
        self.assertEqual(dr.ents["flat"]["pairs"][-1], (10, list(points[1])))
        self.assertEqual(out.edmods, [])

    def test_diagnostic_coordinates_accept_survey_magnitudes(self):
        helpers, env, out = station_host(bo_site())
        before = dict(out.vars)
        for value, expected in (
            (0.0, "0.00000000"),
            (1234567.125, "1234567.12500000"),
            (-2345678.625, "-2345678.62500000"),
        ):
            self.assertEqual(ev.evaluate(["kb-side-num", value], env, helpers), expected)
        self.assertEqual(out.vars, before)

    def test_side_button_routes_to_real_extension(self):
        import copy

        self.assertEqual(DCL_BUTTONS["op_morongbienk98"], "Mở rộng biên K98")

        def profile(site, name, points):
            ent = site.ents[name]
            ent["pairs"] = [pair for pair in ent["pairs"] if pair[0] != 10]
            ent["pairs"].extend((10, list(point)) for point in points)
            xs, ys = [point[0] for point in points], [point[1] for point in points]
            ent["box"] = (min(xs), min(ys), max(xs), max(ys))

        def attempt(site, box=((-20.0, -100.0), (18.0, 10.0)), radius=100.0,
                    corrupt_copy=False):
            store = {}
            helpers, env, out = station_host(site, store)
            env.update({"*gui-from*": None, "*gui-win*": None, "*gui-zone*": None,
                        "*gui-page*": "pld", "*cpdg-rad*": radius})
            out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 37,
                             "CMDECHO": 1, "TRIMEXTENDMODE": 2, "EDGEMODE": 1,
                             "CLAYER": "CURRENT", "CECOLOR": "3", "MILLISECS": 1000,
                             "VIEWCTR": [5.0, 5.0], "VIEWSIZE": 20.0,
                             "VIEWMODE": 0, "TILEMODE": 1, "CVPORT": 2,
                             "SCREENSIZE": [1600, 900]})
            stream, captures = [], []
            env["cp-cmd"] = extend_cmd(out, site, stream)
            base_ssget = env["ssget"]

            def observed_ssget(mode, *args):
                result = base_ssget(mode, *args)
                captures.append((mode, args, result))
                return result

            env["ssget"] = observed_ssget
            self.assertTrue(env["gui-snap-save"]())
            saved_settings = dict(store)
            saved_inputs = {key: copy.deepcopy(env[key]) for key in
                            ("*gui-lay*", "*gui-rows*", "*cpdg-rad*", "*cpdg-off*",
                             "*cpdg-tk-off*")}
            out.saved_inputs = saved_inputs
            p1, p2 = [list(point) for point in box]
            out.points, out.corners = [p1], [p2]
            out.scripts = [["op_morongbienk98"], ["close"]]
            env["*gui-tick*"] = [("cpdg", "1"), ("danhcap", "1")]
            if corrupt_copy:
                make = env["entmake"]

                def corrupt(pairs):
                    result = make(pairs)
                    if pairs and pairs[0] == (0, "LWPOLYLINE") and out.created:
                        ent = site.ents[out.created[-1]]
                        index = next(i for i, pair in enumerate(ent["pairs"])
                                     if pair[0] == 10)
                        pair = ent["pairs"][index]
                        ent["pairs"][index] = ([10, pair[1] + 1.0, pair[2]]
                                                if len(pair) > 2 else
                                                [10, [pair[1][0] + 1.0, pair[1][1]]])
                    return result

                env["entmake"] = corrupt
            run_body("c:h566", env, helpers)
            self.assertEqual(out.dialog_names, ["kcs_gui", "kcs_gui"])
            self.assertIsNone(env["*gui-req*"])
            self.assertEqual(store, saved_settings)
            self.assertIsNone(env["*gui-from*"])
            self.assertIsNone(env["*gui-win*"])
            self.assertIsNone(env["*gui-zone*"])
            return helpers, env, out, stream, captures

        def snapshot(site):
            return copy.deepcopy(site.ents)

        def vertices(site, name):
            return [((pair[1], pair[2]) if len(pair) > 2
                     else tuple(pair[1][:2]))
                    for pair in site.ents[name]["pairs"]
                    if pair[0] == 10]

        def unchanged(site, before):
            for name, ent in before.items():
                self.assertEqual(site.ents.get(name), ent, name)

        site = bo_site()
        # Per registered section only the TWO outer eligible objects get one
        # outward, floor-adjacent side each. The middle object is not a target.
        # Both outer sources carry a bent top edge, so extending the terminal
        # tangent (what the old helper did) lands somewhere else; only the real
        # source segment incident to the outward floor endpoint is copied.
        # Synthetic shape, not a trace of the user's drawing.
        def side_site(reverse=False):
            site = bo_site()
            left = [(-10.4, -19.0), (-10.0, -19.6), (-10.0, -20.0),
                    (-6.0, -20.0), (-6.0, -19.0)]
            right = [(10.0, -20.0), (16.0, -20.0), (16.0, -19.6),
                     (16.4, -19.0)]
            if reverse:
                left, right = left[::-1], right[::-1]
            profile(site, "lout", left)
            profile(site, "rin", [(0.0, -19.0), (0.0, -20.0),
                                  (3.0, -20.0), (3.0, -19.0)])
            profile(site, "rout", right)
            site.add("flat", "LWPOLYLINE", "K98", (-4.0, -40.0, -1.0, -39.9),
                     closed=False)
            profile(site, "flat", [(-4.0, -40.0), (-1.0, -39.9)])
            site.add("upper-floor", "LINE", "WALL", (-100.0, -18.0, 100.0, -18.0))
            site.add("upper-inverted", "LINE", "WALL", (-100.0, -17.0, 100.0, -17.0))
            k98_out(site, "prior", "H566_K98", k98_rect(-15.0, -30.0, 20.0, -29.0))
            return site

        expected = [((-10.0, -20.0), (-10.0, -18.0)),
                    ((16.0, -20.0), (16.0, -18.0))]
        for reverse in (False, True):
            site = side_site(reverse)
            before, old_layers = snapshot(site), set(site.lay_state.items())
            helpers, env, out, stream, captures = attempt(site)
            self.assertEqual(len(out.created), 2,
                             (out.created, out.notes, reverse))
            actual = [tuple((round(point[0], 8), round(point[1], 8))
                            for point in vertices(site, name))
                      for name in out.created]
            self.assertEqual(sorted(actual), sorted(expected), (actual, reverse))
            # Copied bases are the outward floor endpoints, never an inner end
            # and never the middle object.
            self.assertEqual({chain[0] for chain in actual},
                             {chain[0] for chain in expected}, actual)
            # The old near-top tangent would have ended at these points; the
            # floor-adjacent source segment must not produce them.
            tops = {point for chain in actual for point in chain}
            self.assertNotIn((-11.06666667, -18.0), tops)
            self.assertNotIn((17.06666667, -18.0), tops)
            self.assertTrue(any("bỏ qua 3 biên" in str(note) for note in out.notes),
                            (out.notes, reverse))
            self.assertFalse(any("bien-day-noi-mo-hoac-khong-o-giua" in str(note)
                                 for note in out.notes), out.notes)
            extends = [args for args in stream if str(args[0]).upper() == "_.EXTEND"]
            self.assertEqual(len(extends), 1, stream)
            self.assertEqual(extends[0][1], "")
            self.assertEqual(extends[0][-1], "")
            tokens = extends[0][2:-1]
            self.assertEqual({str(token[0]) for token in tokens},
                             set(out.created), tokens)
            self.assertEqual(len(tokens), 2, tokens)
            self.assertEqual({tuple(round(value, 8) for value in token[1])
                              for token in tokens},
                             {(-10.0, -19.7, 0.0), (16.0, -19.7, 0.0)})
            self.assertNotIn("flat", {str(token[0]) for token in tokens})
            self.assertTrue(all(site.ents[name]["typ"] == "LWPOLYLINE"
                                and site.ents[name]["lay"] == "H566_bienk98"
                                and (62, 6) in site.ents[name]["pairs"]
                                and (70, 0) in site.ents[name]["pairs"]
                                for name in out.created))
            self.assertEqual(out.vars["UNDOCTL"], 1)
            self.assertEqual((out.vars["OSMODE"], out.vars["CMDECHO"],
                              out.vars["TRIMEXTENDMODE"], out.vars["EDGEMODE"],
                              out.vars["CLAYER"], out.vars["CECOLOR"]),
                             (37, 1, 2, 1, "CURRENT", "3"))
            self.assertEqual({key: env[key] for key in out.saved_inputs},
                             out.saved_inputs)
            self.assertEqual(set(site.lay_state.items()), old_layers)
            for name, ent in before.items():
                if name not in out.created:
                    self.assertEqual(site.ents.get(name), ent, name)

        # Captured geometry beyond the station radius is not promoted to a source.
        site = bo_site()
        k98_u(site, "outside-circle", 150.0, 154.0)
        site.add("upper", "LINE", "WALL", (-100.0, -18.0, 200.0, -18.0))
        before = snapshot(site)
        _, _, out, stream, _ = attempt(site, box=((-20.0, -100.0), (200.0, 10.0)))
        self.assertEqual(len(out.created), 2, (out.created, out.notes))
        tokens = [token for args in stream if str(args[0]).upper() == "_.EXTEND"
                  for token in args[2:-1]]
        self.assertEqual(len(tokens), 2)
        unchanged(site, before)
        self.assertNotIn("outside-circle", {str(token[0]) for token in tokens})

        # Another drawing space is captured and in-radius, but cannot inherit
        # the Model-space registration's ownership.
        site = bo_site()
        k98_u(site, "foreign-space", 20.0, 24.0)
        site.ents["foreign-space"]["owner"] = "Layout1"
        before = snapshot(site)
        _, _, out, _, _ = attempt(site, box=((-20.0, -100.0), (50.0, 10.0)))
        self.assertFalse(out.created, (out.created, out.notes))
        self.assertTrue(any("khong-xac-dinh-duoc-tram-cung-khong-gian" in str(note)
                            for note in out.notes), out.notes)
        unchanged(site, before)

        # Missing/nonpositive scope and missing persisted registrations all stop
        # before entity creation.
        for radius in (None, 0.0, -1.0):
            site = bo_site()
            before = snapshot(site)
            _, _, out, _, _ = attempt(site, radius=radius)
            self.assertFalse(out.created, (radius, out.created, out.notes))
            self.assertTrue(any("bán kính CPDG" in str(note) for note in out.notes), out.notes)
            unchanged(site, before)
        site = bo_site()
        for ent in site.ents.values():
            ent["pairs"] = [pair for pair in ent["pairs"] if pair[0] != -3]
        before = snapshot(site)
        _, _, out, _, _ = attempt(site)
        self.assertFalse(out.created, (out.created, out.notes))
        self.assertTrue(any("Không thấy lý trình" in str(note) for note in out.notes), out.notes)
        unchanged(site, before)

        # An eligible outer source whose outward floor end has no real side
        # segment is genuinely unsupported: it refuses by name with the source
        # identity, and nothing is created or written.
        site = bo_site()
        profile(site, "lout", [(-10.0, -20.0), (-6.0, -20.0), (-6.0, -18.0)])
        before = snapshot(site)
        _, _, out, stream, _ = attempt(site)
        self.assertFalse(out.created, (out.created, out.notes))
        note = next((str(note) for note in out.notes
                     if "bien-khong-co-canh-goc-day" in str(note)), "")
        self.assertIn("en=", note)
        self.assertIn("layer=K98", note)
        self.assertFalse(any("_.EXTEND" == str(args[0]).upper() for args in stream),
                         stream)
        unchanged(site, before)

        # A batch of floor-only strokes has nothing to extend at all: it is not
        # a success and must not touch the drawing, but it is not an error.
        site = bo_site()
        for name, points in (("lout", [(-10.0, -20.0), (-8.4, -19.87)]),
                             ("lin", [(-3.0, -20.0), (-1.5, -19.87)]),
                             ("rin", [(0.0, -20.0), (1.5, -19.87)]),
                             ("rout", [(8.0, -20.0), (9.5, -19.87)])):
            profile(site, name, points)
        before = snapshot(site)
        _, _, out, stream, _ = attempt(site)
        self.assertFalse(out.created, (out.created, out.notes))
        self.assertFalse(any("_.EXTEND" == str(args[0]).upper() for args in stream),
                         stream)
        self.assertTrue(any("bỏ qua 4 biên" in str(note) for note in out.notes),
                        out.notes)
        self.assertFalse(any("Không mở rộng biên K98:" in str(note)
                             for note in out.notes), out.notes)
        self.assertTrue(any("Không có gì để vẽ" in str(note) for note in out.notes),
                        out.notes)
        unchanged(site, before)

        # A successful EXTEND response without an upper crossing is not success:
        # remove only outputs proven new in this call and keep the old result.
        site = bo_site()
        k98_out(site, "prior", "H566_K98", k98_rect(-15.0, -30.0, 20.0, -29.0))
        before = snapshot(site)
        _, _, out, stream, _ = attempt(site)
        self.assertFalse(out.created, (out.created, out.notes))
        self.assertTrue(any("không xác nhận được mọi đầu trên" in str(note)
                            for note in out.notes), out.notes)
        self.assertFalse(any("đã tạo và Extend" in str(note) for note in out.notes), out.notes)
        self.assertEqual([args[0] for args in stream if str(args[0]).upper() == "_.EXTEND"],
                         ["_.EXTEND"])
        unchanged(site, before)

        # Corrupt a new base after entmake acknowledgement: readback fails and
        # cleanup must never consume the pre-existing output.
        site = bo_site()
        k98_out(site, "prior", "H566_K98", k98_rect(-15.0, -30.0, 20.0, -29.0))
        site.add("upper", "LINE", "WALL", (-100.0, -18.0, 100.0, -18.0))
        before = snapshot(site)
        _, _, out, _, _ = attempt(site, corrupt_copy=True)
        self.assertFalse(out.created, (out.created, out.notes))
        self.assertTrue(any("không xác nhận được mọi đầu trên" in str(note)
                            for note in out.notes), out.notes)
        unchanged(site, before)

    def test_bottom_ranking_skips_floorless_sources(self):
        """A source with no floor-like edge cannot be a bottom. It must not
        tie the role cutoff or take an outer slot from a real bottom, while a
        genuine tie between real bottoms still refuses."""
        def sides_of(drawing):
            records = [[Ename(name), *ent["box"]]
                       for name, ent in drawing.ents.items()]
            helpers, env, _out = drawing_host(drawing)
            sides = ev.invoke("kb-out-sides",
                              [records, [[0.0, -19.5]], 30.0, None], env, helpers)
            return sides, env.get("*cp-k98-why*")

        site = Drawing()
        k98_u(site, "lout", -10.0, -6.0)
        k98_u(site, "rout", 8.0, 12.0)
        # Same K98 layer, no horizontal edge at all. A vertical side stroke can
        # never yield an outward bottom end, yet its X extent ties a real bottom
        # at the 2nd/3rd cutoff and refuses the whole run.
        site.add("lside", "LINE", "K98", (8.0, -20.0, 8.0, -19.0))
        site.add("rside", "LINE", "K98", (12.0, -20.0, 12.0, -19.0))
        sides, why = sides_of(site)
        self.assertIsNone(why, why)
        self.assertIsNotNone(sides, why)
        self.assertEqual([side for _segs, side in sides], [-1.0, 1.0])

        # A standalone flat bottom is still a real candidate, not a lift.
        site = Drawing()
        site.add("flat-left", "LINE", "K98", (-12.0, -20.0, -8.0, -20.0))
        k98_u(site, "right", 8.0, 12.0)
        sides, why = sides_of(site)
        self.assertIsNone(why, why)
        self.assertEqual([side for _segs, side in sides], [-1.0, 1.0])

        # Three real bottoms tie the 2nd/3rd cutoff: that ambiguity stays a
        # refusal, never an arbitrary pick.
        site = Drawing()
        k98_u(site, "far", -14.0, -10.0)
        k98_u(site, "left8", -12.0, -8.0)
        k98_u(site, "right8", 8.0, 12.0)
        sides, why = sides_of(site)
        self.assertIsNone(sides)
        self.assertEqual(why, "dong-hang-khong-xac-dinh")

    def test_multi_layer_bottom_skips_attached_lift_connectors(self):
        """Attached internal lifts are not independent bottoms. Keep each real
        bottom's identity across layers; matching X extents alone cannot prove
        that two sources belong together. Synthetic, not the user's station."""
        import copy

        def profile(site, name, layer, points):
            xs, ys = [p[0] for p in points], [p[1] for p in points]
            site.add(name, "LWPOLYLINE", layer,
                     (min(xs), min(ys), max(xs), max(ys)), closed=False)
            site.ents[name]["pairs"].extend((10, list(p)) for p in points)

        def vertices(ent):
            return [((pair[1], pair[2]) if len(pair) > 2
                     else tuple(pair[1][:2])) for pair in ent["pairs"]
                    if pair and pair[0] == 10]

        def records_of(site, layers):
            return [[Ename(name), *ent["box"]] for name, ent in site.ents.items()
                    if ent["lay"] in layers]

        def multi_site():
            site = Drawing()
            site.add("stext", "TEXT", "LYTRINH", (-0.6, -1.0, 0.6, 0.0),
                     text="Km35+0.00", text_x=0.0)
            site.add("sdong", "LINE", "DONG", (0.0, -100.0, 0.0, 0.0))
            # As in the archived DAP audit, each lift meets explicit vertices
            # of its parent profile. No proximity, bbox or shared-gap inference.
            profile(site, "outer-left", "K98A",
                    [(-8.0, -19.0), (-8.0, -19.5), (-8.0, -20.0),
                     (-12.0, -20.0), (-12.0, -19.5), (-12.0, -19.0)])
            profile(site, "outer-left-lift", "K98A",
                    [(-8.0, -19.5), (-12.0, -19.5)])
            profile(site, "outer-right", "K98A",
                    [(8.0, -19.0), (8.0, -19.5), (8.0, -20.0),
                     (12.0, -20.0), (12.0, -19.5), (12.0, -19.0)])
            profile(site, "outer-right-lift", "K98A",
                    [(8.0, -19.5), (12.0, -19.5)])
            # K98B is an independent inner layer with valid bottoms of its own.
            profile(site, "inner-left", "K98B",
                    [(-4.0, -19.0), (-4.0, -20.0), (-8.0, -20.0), (-8.0, -19.0)])
            profile(site, "inner-right", "K98B",
                    [(4.0, -20.0), (8.0, -20.0), (8.0, -19.0), (4.0, -19.0)])
            register_guide(site, "sdong", "stext")
            return site

        site = multi_site()
        helpers, env, _out = drawing_host(site)
        records = records_of(site, ("K98A", "K98B"))
        # RED: the shared entity-level ranking ties the 2nd/3rd cutoff, exactly
        # as the native run reported for its many-layer K98 station.
        self.assertIsNone(ev.invoke("cp-k98-class", [records, 0.0], env, helpers))
        self.assertEqual(env["*cp-k98-why*"], "dong-hang-khong-xac-dinh")
        sides = ev.invoke("kb-out-sides",
                          [records, [[0.0, 0.0]], 100.0, None], env, helpers)
        self.assertIsNotNone(sides)
        self.assertEqual([side for _segs, side in sides], [-1.0, 1.0])
        self.assertEqual({seg[2] for segs, _side in sides for seg in segs},
                         {"K98A"})
        # Copies use only the selected profile's own real segments, never a
        # merged list of separate source entities, even on the same layer.
        for (segs, _side), name in zip(sides, ("outer-left", "outer-right")):
            expected = ev.invoke("kb-src-segs", [[Ename(name)]], env, helpers)
            self.assertEqual(segs, expected, name)

        # The live bottom action extends the outer layer's real floor ends.
        before = copy.deepcopy(site.ents)
        streams = []
        bh, be, bo = station_host(site)
        be["*gui-lay*"] = [(label, "K98A,K98B" if label == "K98" else value)
                           for label, value in be["*gui-lay*"]]
        be["cp-cmd"] = extend_cmd(bo, site, streams)
        run_body("h566-op-bienk98", be, bh)
        self.assertEqual(len(bo.created), 2, (bo.created, bo.notes))
        copies = [site.ents[name] for name in bo.created]
        self.assertEqual([ent["lay"] for ent in copies],
                         ["H566_dayk98", "H566_dayk98"])
        made = sorted([tuple(round(value, 6) for value in point)
                       for point in vertices(ent)] for ent in copies)
        self.assertEqual(made, [[(-8.0, -20.0), (-12.0, -20.0)],
                                [(8.0, -20.0), (12.0, -20.0)]], made)
        extends = [args for args in streams if str(args[0]).upper() == "_.EXTEND"]
        self.assertEqual(len(extends), 1, streams)
        self.assertEqual(len(extends[0][2:-1]), 2, extends)
        for name, ent in before.items():
            self.assertEqual(site.ents.get(name), ent, name)

        # Neither a near contact, another layer/space, nor a duplicate real
        # bottom proves an internal lift. Keep each as a genuine tied source.
        for case in ("gap", "layer", "space", "bottom"):
            rejected = multi_site()
            name = "outer-left-lift"
            if case == "gap":
                profile(rejected, name, "K98A",
                        [(-8.0, -19.5), (-12.0, -19.5 + 5e-7)])
            elif case == "layer":
                profile(rejected, name, "K98B",
                        [(-8.0, -19.5), (-12.0, -19.5)])
            elif case == "space":
                rejected.ents[name]["owner"] = "Layout1"
            else:
                profile(rejected, name, "K98A",
                        [(-8.0, -20.0), (-12.0, -20.0)])
            rh, re, _ro = drawing_host(rejected)
            self.assertIsNone(ev.invoke("kb-out-sides",
                                        [records_of(rejected, ("K98A", "K98B")),
                                         [[0.0, 0.0]], 100.0, None], re, rh), case)
            self.assertEqual(re["*cp-k98-why*"], "dong-hang-khong-xac-dinh", case)

        # Distinct U objects with the SAME layer, side and gap remain distinct.
        # The layer/gap grouping prototype incorrectly merged the two left U's.
        separate = Drawing()
        k98_u(separate, "left-low", -12.0, -8.0, y0=-25.0, y1=-24.0)
        k98_u(separate, "left-high", -12.0, -8.0)
        k98_u(separate, "right", 8.0, 12.0)
        sh, se, _so = drawing_host(separate)
        self.assertIsNone(ev.invoke("kb-out-sides",
                                    [records_of(separate, ("K98",)),
                                     [[0.0, 0.0]], 30.0, None], se, sh))
        self.assertEqual(se["*cp-k98-why*"], "dong-hang-khong-xac-dinh")

        # A genuine cutoff tie between different layers remains ambiguous too.
        layered = Drawing()
        for name, layer, x0, x1 in (("far", "K98A", -14.0, -10.0),
                                    ("left8", "K98B", -12.0, -8.0),
                                    ("right8", "K98A", 8.0, 12.0)):
            profile(layered, name, layer,
                    [(x0, -19.0), (x0, -20.0), (x1, -20.0), (x1, -19.0)])
        lh, le, _lo = drawing_host(layered)
        self.assertIsNone(ev.invoke("kb-out-sides",
                                    [records_of(layered, ("K98A", "K98B")),
                                     [[0.0, 0.0]], 30.0, None], le, lh))
        self.assertEqual(le["*cp-k98-why*"], "dong-hang-khong-xac-dinh")

        # A real within-layer cutoff tie stays a refusal.
        tie = Drawing()
        for name, x0, x1 in (("far", -14.0, -10.0), ("left8", -12.0, -8.0),
                             ("right8", 8.0, 12.0)):
            k98_u(tie, name, x0, x1)
        th, te, _to = drawing_host(tie)
        self.assertIsNone(ev.invoke("kb-out-sides",
                                    [records_of(tie, ("K98",)), [[0.0, 0.0]],
                                     30.0, None], te, th))
        self.assertEqual(te["*cp-k98-why*"], "dong-hang-khong-xac-dinh")

        # One refusing station discards the whole request; no partial sides.
        iso = Drawing()
        for name, x0, x1 in (("s1l", -10.0, -6.0), ("s1r", 8.0, 12.0),
                             ("s2l10", 44.0, 50.0), ("s2l8", 48.0, 52.0),
                             ("s2r8", 68.0, 72.0)):
            k98_u(iso, name, x0, x1)
        ih, ie, _io = drawing_host(iso)
        self.assertIsNone(ev.invoke("kb-out-sides",
                                    [records_of(iso, ("K98",)),
                                     [[0.0, 0.0], [60.0, 0.0]], 30.0, None],
                                    ie, ih))
        self.assertEqual(ie["*cp-k98-why*"], "dong-hang-khong-xac-dinh")


class OutputLayerColorTests(unittest.TestCase):
    """Fixed output layer/colour contract for K98 results and TK guides."""

    @staticmethod
    def profile(site, name, points):
        ent = site.ents[name]
        ent["pairs"] = [pair for pair in ent["pairs"] if pair[0] != 10]
        ent["pairs"].extend((10, list(point)) for point in points)
        xs, ys = [point[0] for point in points], [point[1] for point in points]
        ent["box"] = (min(xs), min(ys), max(xs), max(ys))

    def bent_site(self):
        """Station with two real bent outer profiles and a prior result."""
        site = bo_site()
        self.profile(site, "lout", [(-10.4, -19.0), (-10.0, -19.6), (-10.0, -20.0),
                                    (-6.0, -20.0), (-6.0, -19.0)])
        self.profile(site, "rin", [(0.0, -19.0), (0.0, -20.0),
                                   (3.0, -20.0), (3.0, -19.0)])
        self.profile(site, "rout", [(10.0, -20.0), (16.0, -20.0), (16.0, -19.6),
                                    (16.4, -19.0)])
        site.add("upper", "LINE", "WALL", (-100.0, -18.0, 100.0, -18.0))
        k98_out(site, "prior", "H566_K98", k98_rect(-15.0, -30.0, 20.0, -29.0))
        return site

    def host(self, site, cecolor="BYLAYER", clayer="0"):
        helpers, env, out = station_host(site)
        out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 37,
                         "CMDECHO": 1, "TRIMEXTENDMODE": 2, "EDGEMODE": 1,
                         "CLAYER": clayer, "CECOLOR": cecolor})
        stream = []
        env["cp-cmd"] = extend_cmd(out, site, stream)
        out.stream = stream
        return helpers, env, out

    @staticmethod
    def aci(site, layer):
        return next(pair[1] for pair in site.layers[layer]
                    if pair and pair[0] == 62)

    def assert_fixed(self, site, name, layer):
        ent = site.ents[name]
        self.assertEqual(ent["lay"], layer)
        self.assertIn((62, 6), ent["pairs"], ent["pairs"])
        self.assertFalse(any(pair and pair[0] == 420 for pair in ent["pairs"]),
                         "an inherited TrueColor must not override the ACI")
        self.assertEqual(self.aci(site, layer), 6)
        self.assertFalse(any(pair and pair[0] == 420 for pair in site.layers[layer]),
                         "the dedicated LAYER record keeps a stale TrueColor")

    def test_bottom_and_side_actions_emit_fixed_magenta(self):
        for cecolor, clayer in (("3", "CURRENT"), ("BYLAYER", "0"),
                                ("RGB:255,0,255", "OTHER")):
            bottom = bo_site()
            helpers, env, out = self.host(bottom, cecolor, clayer)
            run_body("h566-op-bienk98", env, helpers)
            self.assertEqual(len(out.created), 2, (cecolor, out.created, out.notes))
            for name in out.created:
                self.assert_fixed(bottom, name, "H566_dayk98")

            sides = self.bent_site()
            before = copy.deepcopy(sides.ents)
            helpers, env, out = self.host(sides, cecolor, clayer)
            run_body("h566-op-morongbienk98", env, helpers)
            self.assertEqual(len(out.created), 2, (cecolor, out.created, out.notes))
            for name in out.created:
                self.assert_fixed(sides, name, "H566_bienk98")
            for name, ent in before.items():
                self.assertEqual(sides.ents.get(name), ent, name)

    def test_side_copy_readback_uses_cad_layer_case_rules(self):
        spec = [["K98", 0.0], [[0.0, 0.0], [1.0, 1.0]], []]
        for layer in ("H566_bienk98", "H566_BIENK98", "h566_bienk98",
                      "H566_dayk98", "K98"):
            site = Drawing()
            site.add("side", "LWPOLYLINE", layer, (0.0, 0.0, 2.0, 2.0),
                     closed=False)
            site.ents["side"]["pairs"] = [
                (0, "LWPOLYLINE"), (8, layer), (62, 6), (70, 0),
                (10, [0.0, 0.0]), (10, [2.0, 2.0])]
            helpers, env, _ = drawing_host(site)
            expected = 1 if layer.upper() == "H566_BIENK98" else None
            self.assertEqual(ev.invoke("kb-side-copy-check", [Ename("side"), spec],
                                       env, helpers), expected, layer)

    def test_failed_color_method_readback_refuses_output(self):
        def unreadable(_object):
            raise RuntimeError("color readback failed")

        for getter in ("vla-get-truecolor", "vla-get-colormethod"):
            site = Drawing()
            helpers, env, out = drawing_host(site)
            env[getter] = unreadable
            self.assertIsNone(ev.invoke("h566-fixed-layer", ["H566_bienk98", 6],
                                        env, helpers), getter)
            self.assertEqual(out.created, [], getter)

    def test_existing_writable_targets_normalise_only_their_colour(self):
        side = self.bent_site()
        side.layers["H566_bienk98"] = [
            (0, "LAYER"), (2, "H566_bienk98"), (70, 0), (62, 3),
            (420, 0x00FF00), (6, "Dashed"), (370, 50)]
        side.layers["WALL"] = [(0, "LAYER"), (2, "WALL"), (70, 0), (62, 5),
                               (6, "Continuous")]
        helpers, env, out = self.host(side, "RGB:255,0,255", "OTHER")
        before_ents = copy.deepcopy(side.ents)
        before_wall = copy.deepcopy(side.layers["WALL"])
        before_source = copy.deepcopy(side.layers["K98"])
        run_body("h566-op-morongbienk98", env, helpers)
        self.assertEqual(len(out.created), 2, (out.created, out.notes))
        record = side.layers["H566_bienk98"]
        self.assertIn((62, 6), record)
        self.assertFalse(any(pair and pair[0] == 420 for pair in record))
        self.assertIn((70, 0), record)
        self.assertIn((6, "Dashed"), record)
        self.assertIn((370, 50), record)
        self.assertEqual(side.layers["WALL"], before_wall)
        self.assertEqual(side.layers["K98"], before_source)
        for name, ent in before_ents.items():
            self.assertEqual(side.ents.get(name), ent, name)

        bottom = bo_site()
        bottom.layers["H566_dayk98"] = [
            (0, "LAYER"), (2, "H566_dayk98"), (70, 0), (62, 3),
            (420, 0x00FF00), (6, "Dashed"), (370, 50)]
        helpers, env, out = self.host(bottom)
        run_body("h566-op-bienk98", env, helpers)
        self.assertEqual(len(out.created), 2, (out.created, out.notes))
        record = bottom.layers["H566_dayk98"]
        self.assertIn((62, 6), record)
        self.assertFalse(any(pair and pair[0] == 420 for pair in record))
        self.assertIn((70, 0), record)
        self.assertIn((6, "Dashed"), record)
        self.assertIn((370, 50), record)

    def test_protected_fixed_targets_refuse_before_any_output(self):
        for mode, target, writer in (
                ("bottom", "H566_dayk98", "h566-op-bienk98"),
                ("sides", "H566_bienk98", "h566-op-morongbienk98")):
            for state in ("locked", "frozen"):
                site = self.bent_site() if mode == "sides" else bo_site()
                site.layers[target] = [
                    (0, "LAYER"), (2, target), (70, 0), (62, 7), (6, "Continuous")]
                site.lay_state[target] = state
                helpers, env, out = self.host(site)
                before = copy.deepcopy(site.ents)
                before_layers = copy.deepcopy(site.layers)
                run_body(writer, env, helpers)
                self.assertEqual(out.created, [], (mode, state, out.notes))
                self.assertFalse(any(str(args[0]).upper() == "_.EXTEND"
                                     for args in out.stream), (mode, state, out.stream))
                self.assertTrue(any("layer-dau-ra-dang-khoa-hoac-dong-bang" in str(note)
                                    for note in out.notes), (mode, state, out.notes))
                self.assertEqual(site.ents, before, (mode, state))
                self.assertEqual(site.layers, before_layers, (mode, state))
                # The former source-derived destination stays writable.
                if mode == "sides":
                    self.assertIn("H566_K98", site.layers)
                    self.assertNotIn(site.lay_state.get("H566_K98"),
                                     ("locked", "frozen"))

    def tk_site(self):
        site = Drawing()
        site.add("s1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
                 text="Km35+0.00", text_x=100.0)
        site.add("g1", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
        add_tk_sample(site, "g1")
        self.assertTrue(register_guide(site, "g1", "s1"))
        return site

    @staticmethod
    def payload(site, name):
        return next(pair[1] for pair in site.ents[name]["pairs"]
                    if pair and pair[0] == -3)

    @staticmethod
    def guide_payload(top):
        return ["H566REG", (1000, "V2"), (1000, "GUIDE"),
                (1000, top[3]), (1000, top[4]), (1000, top[5]), (1000, top[6]),
                (1000, top[7]), [1010, *top[8]], [1010, *top[9]],
                (1040, top[10])]

    @staticmethod
    def line_points(site, name):
        points = []
        for pair in site.ents[name]["pairs"]:
            if pair and pair[0] in (10, 11):
                points.append(list(pair[1:]) if isinstance(pair[1], (int, float))
                              else list(pair[1]))
        return points

    def top_record(self, site):
        helpers, env, _ = drawing_host(site)
        marks = ev.invoke("cp-reg-marks", [], env, helpers)
        return next(mark for mark in marks if mark[1] == "TOP")

    def draw(self, site, cecolor="BYLAYER", clayer="0"):
        helpers, env, out = drawing_host(site)
        helpers.pop("cp-cmd", None)
        env["cp-cmd"] = native_cmd(out, site, [])
        out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0,
                         "CMDECHO": 1, "TRIMEXTENDMODE": 0,
                         "CLAYER": clayer, "CECOLOR": cecolor})
        env.update({
            "*gui-from*": True,
            "*gui-win*": [[50.0, -50.0], [400.0, 450.0]],
            "*gui-zone*": [Ename(name) for name in site.ents],
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 50.0,
        })
        helpers["h566-op-dongtk"] = ev.read_form(
            without_defun(load_source()("h566-op-dongtk"), "*error*"))
        run_body("h566-op-dongtk", env, helpers)
        return env, out

    @staticmethod
    def guides(site):
        return sorted(
            name for name, ent in site.ents.items()
            if ent["typ"] == "LINE"
            and any(pair and pair[0] == -3 and pair[1][0] == "H566REG"
                    and pair[1][1][1] == "V2" and pair[1][2] == (1000, "GUIDE")
                    and pair[1][4][1] != ""
                    for pair in ent["pairs"]))

    def test_registered_guides_emit_fixed_yellow_output(self):
        site = self.tk_site()
        top = self.top_record(site)
        expected = self.guide_payload(top)
        site.layers["DONG"] = [(0, "LAYER"), (2, "DONG"), (70, 0), (62, 5),
                               (420, 0x0000FF), (6, "Continuous")]
        site.layers["H566_dongtk"] = [
            (0, "LAYER"), (2, "H566_dongtk"), (70, 0), (62, 7),
            (420, 0xFFFFFF), (6, "Dashed"), (370, 25)]
        before = copy.deepcopy(site.ents)
        env, out = self.draw(site, "RGB:255,0,255", "OTHER")
        self.assertEqual(len(out.created), 1, (out.created, out.notes))
        name = out.created[0]
        ent = site.ents[name]
        self.assertEqual(ent["lay"], "H566_dongtk")
        self.assertIn((62, 2), ent["pairs"])
        self.assertFalse(any(pair and pair[0] == 420 for pair in ent["pairs"]))
        self.assertEqual(self.line_points(site, name), [top[8], top[9]])
        # The original source layer and both handles survive as provenance.
        self.assertEqual(self.payload(site, name), expected)
        record = site.layers["H566_dongtk"]
        self.assertIn((62, 2), record)
        self.assertFalse(any(pair and pair[0] == 420 for pair in record))
        self.assertIn((70, 0), record)
        self.assertIn((6, "Dashed"), record)
        self.assertIn((370, 25), record)
        self.assertEqual(site.layers["DONG"][:6],
                         [(0, "LAYER"), (2, "DONG"), (70, 0), (62, 5),
                          (420, 0x0000FF), (6, "Continuous")])
        for name_, old in before.items():
            self.assertEqual(site.ents.get(name_), old, name_)
        self.assertEqual(out.vars["CECOLOR"], "RGB:255,0,255")
        self.assertEqual(out.vars["CLAYER"], "OTHER")

    def test_guides_replace_owned_output_and_keep_foreign_entities(self):
        site = self.tk_site()
        top = self.top_record(site)
        expected = self.guide_payload(top)
        # A legacy owned GUIDE still on its former source-derived layer.
        site.add("legacy-guide", "LINE", "H566_DONG",
                 (top[8][0], top[8][1], top[9][0], top[9][1]))
        site.ents["legacy-guide"]["pairs"].append([-3, expected])
        # Fixed-layer entities that must never become owned output.
        site.add("fake-unmarked", "LINE", "H566_dongtk", (0.0, 0.0, 0.0, 1.0))
        site.add("fake-legacy", "LINE", "H566_dongtk", (0.0, 0.0, 0.0, 1.0))
        site.ents["fake-legacy"]["pairs"].append(
            [-3, ["H566REG", (1000, "TK"), (1000, "OLD")]])
        missing = list(expected)
        missing[4] = (1000, "")
        site.add("fake-malformed", "LINE", "H566_dongtk", (0.0, 0.0, 0.0, 1.0))
        site.ents["fake-malformed"]["pairs"].append([-3, missing])
        wrong_role = list(expected)
        wrong_role[2] = (1000, "TAG")
        site.add("fake-role", "LINE", "H566_dongtk", (0.0, 0.0, 0.0, 1.0))
        site.ents["fake-role"]["pairs"].append([-3, wrong_role])

        helpers, env, _ = drawing_host(site)
        marks = ev.invoke("cp-reg-marks", [], env, helpers)
        owned = {str(mark[2]) for mark in marks if mark[1] == "GUIDE"}
        self.assertIn("legacy-guide", owned)
        self.assertFalse(owned & {"fake-unmarked", "fake-legacy",
                                  "fake-malformed", "fake-role"}, owned)

        env, out = self.draw(site)
        self.assertEqual(len(out.created), 1, (out.created, out.notes))
        self.assertNotIn("legacy-guide", site.ents)
        self.assertEqual(len(self.guides(site)), 1, self.guides(site))
        self.assertEqual(site.ents[out.created[0]]["lay"], "H566_dongtk")
        self.assertEqual(self.payload(site, out.created[0]), expected)

        # A repeat replaces that key's GUIDE instead of duplicating it.
        first = out.created[0]
        env, out = self.draw(site)
        self.assertEqual(len(out.created), 1, (out.created, out.notes))
        self.assertNotIn(first, site.ents)
        self.assertEqual(len(self.guides(site)), 1, self.guides(site))

        # Draw still works when the original source guide is gone.
        site.ents.pop("g1")
        env, out = self.draw(site)
        self.assertEqual(len(out.created), 1, (out.created, out.notes))
        self.assertEqual(len(self.guides(site)), 1, self.guides(site))
        for fake in ("fake-unmarked", "fake-legacy", "fake-malformed", "fake-role"):
            self.assertIn(fake, site.ents)

    def test_protected_guide_target_keeps_previous_owned_output(self):
        for state in ("locked", "frozen"):
            site = self.tk_site()
            _, first = self.draw(site)
            self.assertEqual(len(first.created), 1, (first.created, first.notes))
            site.lay_state["H566_dongtk"] = state
            before = copy.deepcopy(site.ents)
            _, out = self.draw(site)
            self.assertEqual(out.created, [], (state, out.created, out.notes))
            self.assertTrue(any("H566_dongtk" in str(note) for note in out.notes),
                            (state, out.notes))
            self.assertTrue(any("khóa hoặc đóng băng" in str(note)
                                for note in out.notes), (state, out.notes))
            self.assertEqual(site.ents, before, state)


def main():
    case_source_visibility()
    case_bo_k98()
    case_k98_midgap_guard()
    case_bo_k98_colors()
    case_bo_lopdap()
    case_dap_complete_cell()
    case_dap_source_extent()
    case_dap_source_walls()
    case_dap_native_audit()
    case_dap_native_results()
    case_dap_source_acceptance()
    case_dap_acceptance_edges()
    case_dap_acceptance_run()
    case_dap_rejection_reason()
    case_dap_source_contact()
    case_dap_coc53_rejected()
    case_dap_set_capture()
    case_dap_local_first_pass()
    case_dap_worker_timings()
    case_dap_gather_captured_zone()
    case_dap_bset_audit()
    case_dap_bottom_guard()
    case_marker_candidate_scan()
    case_registration_circle()
    case_registration_failure_cleanup()
    case_registration_radius_and_ownership()
    case_registration_persistence()
    case_registration_reads()
    case_registration_clearance_reads()
    case_registration_proxy_evidence()
    case_lt_gui_quad_coords()
    case_quad_hardening()
    case_ltq_shape_normalize()
    case_quad_tk_auto()
    case_quad_calibration_recovery()
    case_hidden_source_keeps_calibration()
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
    d.add("dong", "LINE", "DONG", (35000.0, 0.0, 35000.0, 100.0))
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

    # entmake returns DXF data, not an ENAME; registration must use entlast.
    _, native_env, native_out = drawing_host(Drawing())
    native_data = native_env["entmake"]([(0, "LINE"), (8, "DONG"),
                                          (10, [0.0, 0.0, 0.0]),
                                          (11, [0.0, 1.0, 0.0])])
    assert isinstance(native_data, list) and not isinstance(native_data, Ename)
    assert native_env["entlast"]() == native_out.created[-1]

    # An oblique guide's upper X is not its calibrated axis X. The upper
    # endpoint owns the circle, but the area still belongs to the axis's CSV row.
    oblique = Drawing()
    oblique.add("station", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
                text="Km35+0.00", text_x=100.0)
    oblique.add("guide", "LINE", "DONG", (90.0, 0.0, 110.0, 100.0))
    oblique.add("tk", "TEXT", "TEXTK", (99.4, 88.0, 100.6, 90.0),
                text="TK", text_x=100.0)
    oblique.add("area", "LWPOLYLINE", "KL", (108.0, 98.0, 112.0, 102.0),
                closed=True, area=16.0)
    cells = row(run(oblique, ["LYTRINH"], ["DONG"], ["KL"],
                    [[85.0, -5.0], [115.0, 105.0]], 10.0))
    assert cells == ["Km35+0.00", "35000.000", "16.000"], cells

    # Same station, KL outline not closed: the export keeps the row and leaves
    # the area blank. This is the shape the supplied CSV has.
    o = Drawing()
    o.add("txt", "TEXT", "LYTRINH", (34999.4, 100.0, 35000.6, 102.0), text="Km35+0.00")
    o.add("dong", "LINE", "DONG", (35000.0, 0.0, 35000.0, 100.0))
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
        r.add(dname, "LINE", "DONG", (dx, 0.0, dx, 100.0))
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
        s.add(dname, "LINE", "DONG", (dx, 0.0, dx, 100.0))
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
    m.add("d0", "LINE", "DONG", (0.0, 0.0, 0.0, 100.0))
    m.add("d100", "LINE", "DONG", (100.0, 0.0, 100.0, 100.0))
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
            overlap.add(f"d{name}", "LINE", "DONG", (x, 0.0, x, y))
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
    labels.add("d", "LINE", "DONG", (100.0, 0.0, 100.0, 101.0))
    labels.add(
        "area", "LWPOLYLINE", "566_CPDG_TC", (98.0, 85.0, 102.0, 95.0), closed=True, area=240.0
    )
    cells = row(
        run(labels, ["LYTRINH"], ["DONG"], ["566_CPDG_TC"], [[90.0, 0.0], [110.0, 400.0]], 40.0)
    )
    assert cells == ["Km35+100.00", "35100.000", "240.000"], cells

    # ---- One canonical station selection feeds both consumers. ----
    register_guides(labels, ["LYTRINH"], ["DONG"])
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
    env["*cpdg-tk-off*"] = 0.0
    env["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                        ("Text TK", "TEXTK")]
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
        [["LYTRINH"], ["566_CPDG_TC"], [[90.0, 0.0], [110.0, 400.0]], 40.0]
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
    for name, x, y in (("d0", 0.0, 101.0), ("d100", 100.0, 301.0)):
        cross.add(name, "LINE", "DONG", (x, 0.0, x, y))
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
            pld.add("wrong", "LINE", "DONG", (box_x, 0.0, box_x, 101.0))
            pld.add("right", "LINE", "DONG", (110.0, 0.0, 110.0, 101.0))
            pld.add(
                "area",
                "LWPOLYLINE",
                "566_CPDG_TC",
                (109.0, 99.0, 111.0, 101.0),
                closed=True,
                area=4.0,
            )
            register_guides(pld, ["LYTRINH"], ["DONG"], off=off)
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
            env["*cpdg-tk-off*"] = 0.0
            env["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                                ("Text TK", "TEXTK")]
            env["lt-gui-run"]()
            assert row(out.lines) == ["Km35+0.00", "35000.000", "4.000"], (off, out.lines)

            # CPDGX picks only the station layer; it needs no source TK sample
            # and leaves the shared selection untouched.
            before = {
                key: value
                for key, value in env.items()
                if key.startswith(("*gui-", "*cpdg-", "*lt-"))
            }
            calls = []
            saved_export = helpers.pop("cpg-export")
            env["cpg-export"] = lambda *args: calls.append(list(args))
            out.picks = [[Ename("text"), [box_x, 101.0]]]
            run_body("h566-op-cpdgx", env, helpers)
            assert not out.picks
            helpers["cpg-export"] = saved_export
            env.pop("cpg-export", None)
            assert calls == [
                [["LYTRINH"], ["566_CPDG_LDXKC", "566_CPDG_TC"], None, None]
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
    out.picks = [[Ename("text"), [120.0, 101.0]]]
    run_body("h566-op-cpdgx", env, helpers)
    assert row(out.lines) == ["Km35+0.00", "35000.000", "", "4.000"], out.lines

    # The standalone export also survives missing/hidden TK and cleared samples.
    # Runtime traps catch indirect calibration calls; count real marker scans.
    for source_state in ("visible", "off", "frozen", "deleted"):
        site = copy.deepcopy(pld)
        if source_state in ("off", "frozen"):
            site.lay_state["DONG"] = source_state
        elif source_state == "deleted":
            for name in tuple(site.ents):
                if site.ents[name]["lay"] in ("DONG", "TEXTK"):
                    site.ents.pop(name)
        sh, se, so = drawing_host(site)
        before_sources = copy.deepcopy(site.ents)
        forbidden_calls = []

        def no_live_calibration(*args):
            forbidden_calls.append(args)
            raise AssertionError("registered CPDGX rediscovered source TK")

        for name in ("cp-st-ev cp-st-resolve cp-st-dongs cpg-off cpg-tk-off "
                     "cpg-offset cpg-tk-offset cpg-dong-x").split():
            sh.pop(name, None)
            se[name] = no_live_calibration
        scans = []
        native_ssget = se["ssget"]

        def count_markers(mode, *args):
            if mode == "X" and dict(args[0]).get(8) == "H566_*":
                assert -3 not in dict(args[0]), "native marker scan must be type/layer-only"
                scans.append(args[0])
            return native_ssget(mode, *args)

        se["ssget"] = count_markers
        so.picks = [[Ename("text"), [120.0, 101.0]]]
        run_body("h566-op-cpdgx", se, sh)
        assert row(so.lines) == ["Km35+0.00", "35000.000", "", "4.000"], (source_state, so.lines)
        assert not forbidden_calls and not so.picks, (source_state, forbidden_calls)
        assert site.ents == before_sources and not so.created, source_state
        assert len(scans) == 1, (source_state, "repeated H566REG scan", len(scans))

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

    # Tính reads the validated registrations, not the sample pair: with the
    # remembered calibration cleared and the samples gone it writes the same CSV.
    def tinh_lines():
        out.prompts.clear()
        out.files.clear()
        out.lines.clear()
        out.points = [[80.0, 90.0]]
        out.corners = [[140.0, 110.0]]
        env["lt-gui-run"]()
        return list(out.lines)

    control = tinh_lines()
    assert control, (out.notes[-3:], out.files, out.lines)
    # The source TK guide is the calibration sample; the station text stays.
    for sample in ("right",):
        saved = pld.ents.pop(sample)
        assert ev.invoke("lt-gui-stat", ["Khoảng cách X"], env, helpers) == ""
        assert tinh_lines() == control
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
    cleared = tinh_lines()
    pld.ents.pop("right", None)
    assert tinh_lines() == cleared

    # No calibrated match must never fall back to the closest arbitrary dong.
    assert ev.invoke("cpg-dong", [0.0, [10.0, 12.0], 0.0], env, helpers) is None
    # A registered export never consults a live calibration: the cleared
    # remembered X and the missing sample pair still write the same row.
    for bad_off in (None, 1000.0):
        env["*cpdg-off*"] = bad_off
        out.files.clear()
        out.lines.clear()
        ev.invoke(
            "cpg-export", [["LYTRINH"], ["566_CPDG_TC"], None, 4.0], env, helpers
        )
        assert out.files, bad_off
        assert row(out.lines) == ["Km35+0.00", "35000.000", "4.000"], (bad_off, out.lines)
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
        ("Taluy", "TAL1,TAL2"),
        ("Dóng TK", "DONG"),
        ("Lý trình", "LYTRINH"),
    ]
    env["*lt-kl*"] = ["KL1"]
    env["*cpdg-off*"] = 0.6
    # h566-layer-count-zero: each multi-layer value is a single-item list_box
    # under the original f_* key, so the digits themselves are clickable. A
    # button would paint only its DCL label and could never show the count.
    counts = {"f_noinet": "1", "f_k98": "2", "f_taluy": "2", "f_daydap": "0",
              "f_bok95": "0"}
    out.tiles.clear()
    out.displayed.clear()
    out.lists.clear()
    out.selected.clear()
    run_body("gui-fill", env, helpers)
    assert out.tiles == dict.fromkeys(counts, ""), out.tiles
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
        "v_texttk": "",
        "v_rad": "",
        "v_dx": "0.600",
        "v_dx_tk": "",
    }, out.tiles
    # The stored radius is shown on Lý trình, the only page that edits it.
    env["*cpdg-rad*"] = 12.5
    out.tiles.clear()
    run_body("station-gui-fill", env, helpers)
    assert out.tiles["v_rad"] == "12.500", out.tiles
    env["*cpdg-rad*"] = None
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
    assert len(ce["*gui-lay*"]) == 9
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

    # Keep this historical fixture in main: the export digest observes its host's
    # final notes as well as CSV; the standalone case adds coverage, not replacement.
    # ---- One button runs exactly one existing operation. ----
    # The shared capture now requires a confirmed zoom before it will hand a
    # zone to any command, so an idle host is part of the fixture.
    out.vars.update({"CMDACTIVE": 0})
    for key in ("giuak98", "bienk98", "danhcap", "cpdg", "bok98", "bolopdap"):
        calls = []
        helpers.pop("h566-op-" + key, None)  # Stub endpoints, not the routing helpers.
        env["h566-op-" + key] = lambda *args, _calls=calls: _calls.append(list(args))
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
        env["h566-op-" + ("cpdg" if key == "tick" else key)] = lambda *args, _calls=calls: (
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
    dispatch = op_body.index("(h566-op-giuak98)")
    assert "vl-catch-all-apply" not in op_body[dispatch:], "no catch around the command"
    # Two window prompts; the shared capture helper guards the one native
    # selection. The command itself is still dispatched without a guard.
    assert op_body.count("vl-catch-all-apply") == 2, "only the window prompts are guarded"
    assert "(gui-capture p1 p2 nil)" in op_body
    for call in ("(h566-op-giuak98)", "(h566-op-bienk98)", "(h566-op-morongbienk98)",
                 "(h566-op-danhcap)", "(h566-op-bok98)", "(h566-op-bolopdap)",
                 "(h566-op-cpdg)"):
        assert call in op_body, call
    # The shared capture keeps native Crossing semantics: it may move the view,
    # never the zone, and never widens the scan to the whole database.
    cap_body = load_source()("gui-capture")
    assert 'ssget (list "C" p1 p2 flt)' in cap_body, cap_body
    assert cap_body.count("ssget") == 1 and 'ssget "X"' not in cap_body, cap_body
    assert cap_body.index("cp-view-get") < cap_body.index("cp-zoom-box") < \
        cap_body.index('ssget (list "C" p1 p2 flt)') < cap_body.index("cp-view-put"), cap_body
    assert "cp-zoom-back" in cap_body, "a view without a snapshot still returns"
    # Every native call on the capture path is guarded, and a zoom that did not
    # confirm refuses the zone instead of capturing from a partial view.
    assert cap_body.count("vl-catch-all-apply") == 5, cap_body
    assert "(not (vl-catch-all-error-p zok)) zok" in cap_body, cap_body
    assert "vl-catch-all-apply 'cp-view-put" in cap_body, cap_body
    assert "vl-catch-all-apply 'cp-zoom-back" in cap_body, cap_body
    # A native Crossing only sees on-screen geometry, so no command may take a
    # point window of its own: the shared helper reuses the captured zone inside
    # a GUI operation and fits the same window into view outside one.
    win_body = load_source()("cp-window-ssget")
    assert "*GUI-ZONE*" in win_body and "gui-capture" in win_body, win_body
    assert "(ssget" not in win_body, win_body
    for name in ("h566-op-danhcap", "kg-text-xs", "h566-op-dongtk"):
        body_text = load_source()(name)
        assert "cp-window-ssget" in body_text, name
        assert '(ssget "C"' not in body_text, name
        assert "'ssget (list \"C\"" not in body_text, name

    def native_boom(*_args):
        raise RuntimeError("native")

    env["h566-op-giuak98"] = native_boom
    out.points = [[0.0, 0.0]]
    out.corners = [[1.0, 1.0]]
    try:
        env["gui-op"]("giuak98")
    except RuntimeError as exc:
        assert str(exc) == "native"
    else:
        raise AssertionError("a native failure must not be swallowed")
    assert env["*gui-zone*"] is None, "native unwind must discard the captured zone"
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
    for key in ("f_noinet", "f_k98", "f_taluy", "f_daydap", "f_bok95", "remove",
                "f_lytrinh", "c_lytrinh", "f_dong", "c_dong",
                "f_texttk", "c_texttk", "v_texttk", "v_dx_tk",
                "f_rad", "f_kl", "run", "clear_all",
                "op_dangky", "op_bienk98", "op_danhcap", "op_bok98",
                "op_bolopdap", "op_cpdg"):
        assert 'key = "%s"' % key in dtext, key
    assert 'label = "bo k98"' in dtext, "bo k98 button label"
    assert 'label = "bo k95"' in dtext, "bo k95 button label"
    assert 'key = "op_giuak98"' not in dtext, "Đăng ký replaces the old dóng TK button"
    # One shared radius input, edited on Lý trình only. Vẽ hình and Tính KL read
    # the stored value for object filtering; they never edit it.
    assert dtext.count('key = "v_rad"') == 1, "one shared radius input"
    assert dtext.count('key = "f_rad"') == 1, "one radius edit button"
    station_block = dtext.split("kcs_gui : dialog")[0]
    assert 'key = "v_rad"' in station_block, "Lý trình owns the radius input"
    object_block = dtext.split("kcs_gui : dialog")[1]
    assert 'key = "v_rad"' not in object_block, "object pages never edit the radius"
    assert 'key = "f_rad"' not in object_block, "no radius callback on object pages"
    # Natural ground is retired from the dialog only; its saved key stays.
    for key in ("f_tunhien", "v_tunhien"):
        assert 'key = "%s"' % key not in dtext, key
    assert 'label = "Đường tự nhiên"' not in dtext
    # Three single-layer clears (Lý trình, Dóng TK, Text TK) and one
    # selected-item remove; one inline Tính.
    assert dtext.count('label = "Xóa"') == 4, "three field clears and one popup remove"
    assert dtext.count('label = "Tính"') == 1
    assert dtext.count('key = "run"') == 1

    rows = dcl_rows(dtext)
    # Xóa follows Chọn in the same row, not merely somewhere in the dialog.
    assert ["v_lytrinh", "f_lytrinh", "c_lytrinh"] in rows, rows
    assert ["v_dong", "f_dong", "c_dong"] in rows, rows
    assert ["v_texttk", "f_texttk", "c_texttk"] in rows, rows
    assert ["v_rad", "f_rad"] in rows, rows
    assert ["v_dx_tk"] in rows and ["v_dx"] in rows, rows
    # The radius edit callback and its displayed value belong to Lý trình only.
    assert '"f_rad"' in load_source()("station-gui-actions")
    for name in ("gui-actions", "lt-gui-actions"):
        assert "f_rad" not in load_source()(name), name
    assert '"v_rad"' in load_source()("station-gui-fill")
    for name in ("gui-fill", "lt-gui-fill"):
        assert "v_rad" not in load_source()(name), name
    assert ["remove", "add"] in rows, rows
    assert ["clear", "close"] in rows, rows
    assert ["f_kl", "run"] in rows, rows
    assert all("v_tunhien" not in row for row in rows), rows
    for name in ("gui-fill", "gui-actions"):
        gui_defun = load_source()(name)
        for stale in ("v_tunhien", "f_tunhien", "Đường tự nhiên"):
            assert stale not in gui_defun, (name, stale)
    # The retired role surfaces have no row, callback or value slot left.
    for key in ("f_legec", "f_matduong", "v_legec", "v_matduong"):
        assert 'key = "%s"' % key not in dtext, key
    assert 'label = "Lề GC"' not in dtext and 'label = "Mặt đường"' not in dtext
    # The count is the clickable value itself: a compact single-item list_box
    # under the original f_* key, never a static-zero button or a text tile.
    assert dtext.count('label = "0"') == 0, "no static count label remains"
    for key in ("f_noinet", "f_k98", "f_taluy", "f_bok95", "f_kl"):
        control = DCL_CONTROLS[key]
        assert control["type"] == "list_box", (key, control)
        # Only Taluy is a multi-select list; the others stay single-layer.
        want = "true" if key == "f_taluy" else "false"
        assert control.get("multiple_select") == want, (key, control)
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
    jobs = ev.invoke("cp-k98-jobs", [tracer_recs, tracer_station, 20.0, None],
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
    refused = ev.invoke("cp-k98-jobs", [flat_recs, [[0.0, 5.0]], 20.0, None],
                        flat_env, flat_helpers)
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
        jobs_sticky = ev.invoke("cp-k98-jobs", [records, sticky_cens, 20.0, None], se, sh)
        assert jobs_sticky is None, (records, jobs_sticky)
        assert se["*cp-k98-why*"] == expected, (records, se["*cp-k98-why*"])
        assert not so.created and not so.edmods and not so.commands, so
        sides_sticky = ev.invoke("kb-out-sides", [records, sticky_cens, 20.0, None], se, sh)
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
    tie_jobs = ev.invoke("cp-k98-jobs", [tie_recs, tie_cens, 20.0, None], tie_e, tie_h)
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
        return ev.invoke("kb-out-sides", [tracer_recs, cens, rad, None],
                         env_case, helpers_case)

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
    same_sides = ev.invoke("kb-out-sides", [same_side_recs, [[0.0, 2.0]], 20.0, None],
                           class_of(same_side_recs, 0.0, same_side)[1],
                           class_of(same_side_recs, 0.0, same_side)[2])
    assert len(same_sides) == 2 and [side for _segs, side in same_sides] == [-1.0, -1.0], (
        same_sides)

    # Two center-touching halves are both TC, so the bottom extension adds no
    # end at all; the caller then refuses because there is nothing to draw.
    central_sides = ev.invoke("kb-out-sides", [two_zero_recs, [[0.0, 2.0]], 20.0, None],
                              class_of(two_zero_recs, 0.0, two_zero)[1],
                              class_of(two_zero_recs, 0.0, two_zero)[2])
    assert central_sides is None, central_sides

    # A failure refuses the whole request: no partial pair list reaches drawing.
    refuses_out = ev.invoke("kb-out-sides",
                            [tracer_recs, [[0.0, 2.0], [20.0, 2.0]], 20.0, None],
                            class_of(tracer_recs, 0.0, tracer)[1],
                            class_of(tracer_recs, 0.0, tracer)[2])
    assert refuses_out is None, refuses_out

    # No stations, or no positive radius, adds no end and never calls cpg-disk.
    plain_env = class_of(tracer_recs, 0.0, tracer)[1]
    plain_helpers = class_of(tracer_recs, 0.0, tracer)[2]
    assert ev.invoke("kb-out-sides", [tracer_recs, None, 100.0, None],
                     plain_env, plain_helpers) is None
    saved_disk = plain_helpers.pop("cpg-disk")
    assert ev.invoke("kb-out-sides", [tracer_recs, station, None, None],
                     plain_env, plain_helpers) is None
    assert ev.invoke("kb-out-sides", [tracer_recs, station, 0.0, None],
                     plain_env, plain_helpers) is None
    plain_helpers["cpg-disk"] = saved_disk

    # Vertically separate stations sharing one tim X stay independent.
    multi, multi_recs = u_case(
        ("DL", -10.0, -6.0, 0.0, 4.0), ("DR", 6.0, 10.0, 0.0, 4.0),
        ("UL", -10.0, -6.0, 20.0, 24.0), ("UR", 6.0, 10.0, 20.0, 24.0),
        ("FL", 90.0, 94.0, 40.0, 44.0), ("FR", 106.0, 110.0, 40.0, 44.0),
    )
    multi_cens = [[0.0, 2.0], [0.0, 22.0], [100.0, 42.0]]
    multi_sides = ev.invoke("kb-out-sides", [multi_recs, multi_cens, 12.0, None],
                            class_of(multi_recs, 0.0, multi)[1],
                            class_of(multi_recs, 0.0, multi)[2])
    assert [side for _segs, side in multi_sides] == [-1.0, 1.0, -1.0, 1.0, -1.0, 1.0], multi_sides

    # A long U whose bbox touches the circle but whose center is outside the
    # station rectangle is still a candidate; a far object is irrelevant.
    long_dr, long_recs = u_case(("LONG", -20.0, -1.0, 0.0, 4.0), ("OTHER", 6.0, 10.0, 0.0, 4.0))
    long_env = class_of(long_recs, 0.0, long_dr)[1]
    long_helpers = class_of(long_recs, 0.0, long_dr)[2]
    buckets = ev.invoke("cp-k98-buckets", [long_recs, [[0.0, 2.0]], 5.0, None],
                        long_env, long_helpers)
    assert len(buckets) == 1 and len(buckets[0]) == 3, buckets
    far_dr, far_recs = u_case(("FAR", -50.0, -40.0, 0.0, 4.0), ("NEAR", 0.0, 4.0, 0.0, 4.0))
    far_env = class_of(far_recs, 0.0, far_dr)[1]
    far_helpers = class_of(far_recs, 0.0, far_dr)[2]
    far_buckets = ev.invoke("cp-k98-buckets", [far_recs, [[0.0, 2.0]], 5.0, None],
                            far_env, far_helpers)
    assert len(far_buckets) == 1 and len(far_buckets[0]) == 3, far_buckets

    # Equal nearest ownership is ambiguous and refuses; only a strictly nearer
    # station owns an object.
    tie_cens = [[0.0, 0.0], [20.0, 0.0]]
    tie_dr, tie_recs = u_case(("MID", 8.0, 12.0, 0.0, 4.0), ("SIDE", 20.0, 24.0, 0.0, 4.0))
    tie_env = class_of(tie_recs, 0.0, tie_dr)[1]
    tie_helpers = class_of(tie_recs, 0.0, tie_dr)[2]
    assert ev.invoke("cp-k98-buckets", [tie_recs, tie_cens, 20.0, None],
                     tie_env, tie_helpers) is None
    assert tie_env["*cp-k98-why*"] == "so-huu-tram-khong-xac-dinh"
    near_cens = [[0.0, 0.0], [100.0, 0.0]]
    near_buckets = ev.invoke("cp-k98-buckets", [tie_recs, near_cens, 60.0, None],
                             tie_env, tie_helpers)
    assert len(near_buckets) == 1 and near_buckets[0][0] == [0.0, 0.0], near_buckets

    # ---- Station centres come from the PLD sample pair and parsed texts. ----
    st = Drawing()
    st.add("tdong", "LINE", "DONG", (100.0, 0.0, 100.0, 150.0))
    st.add("t1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0), text="Km35+0.00")
    st.add("t2", "TEXT", "LYTRINH", (99.4, 118.0, 100.6, 120.0), text="Km35+0.00")
    register_guide(st, "tdong", "t1")
    register_guide(st, "tdong", "t2")
    helpers, env, _ = drawing_host(st)
    env.update(
        {
            "*gui-rows*": [("Lý trình", Ename("t1")), ("Dóng TK", Ename("tdong"))],
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*cpdg-tk-off*": 0.0,
        }
    )
    window = [[0.0, 0.0], [300.0, 300.0]]
    stations = ev.invoke("cp-reg-cens", [window, ["LYTRINH"]], env, helpers)
    # Both labels share the source guide, so both circles sit on its upper
    # endpoint; one geometric circle serves both distinct station identities.
    assert stations == [[100.0, 150.0]], stations
    rows = ev.invoke("cp-reg-dongs", [window, ["LYTRINH"]], env, helpers)
    assert len(rows) == 2 and [row[2] for row in rows] == ["t1", "t2"], rows
    assert [row[3] for row in rows] == [100.0, 100.0], rows

    # The samples are registration-only: cleared rows and a non-guided sample
    # change nothing for a reader of persisted pairs.
    env["*gui-rows*"] = [("Lý trình", None), ("Dóng TK", None)]
    assert ev.invoke("cp-reg-cens", [window, ["LYTRINH"]], env, helpers) == stations
    st.add("circle", "CIRCLE", "DONG", (100.0, 0.0, 100.0, 0.0))
    env["*gui-rows*"] = [("Lý trình", Ename("t1")), ("Dóng TK", Ename("circle"))]
    assert ev.invoke("cp-reg-cens", [window, ["LYTRINH"]], env, helpers) == stations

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

    # Both entry points are thin, explicit-mode wrappers; the shared worker
    # retains the original bottom path and owns the command's real error handler.
    body = load_source()
    bottom_wrapper = body("h566-op-bienk98")
    side_wrapper = body("h566-op-morongbienk98")
    worker = body("kb-extend-run")
    cpdg = body("cp-bo-run")
    assert '(kb-extend-run "bottom")' in bottom_wrapper, bottom_wrapper
    assert '(kb-extend-run "sides")' in side_wrapper, side_wrapper
    assert '(cp-bo-run "CPDG")' in body("h566-op-cpdg"), "CPDG names its mode"
    assert '(cp-bo-run "K98")' in body("h566-op-bok98"), "bo k98 names its mode"
    params = ev.read_form(worker)[2]
    assert "lay" in params[params.index("/") + 1 :]
    params = ev.read_form(body("cp-k98-class"))[2]
    split = params.index("/")
    assert params[:split] == ["items", "tx"], params
    assert "le-segs" not in params and "road-segs" not in params and "ymax" not in params
    # The window selects anchors, not source bottoms; circles filter the latter.
    assert '(ssget "X" flt)' not in worker, "no all-drawing pairwise gather"
    assert "defun kb-clusters" not in load_text()
    assert "defun cp-lay-segs" not in load_text()
    assert "defun cp-under-p" not in load_text()
    assert "bc-records lays" in worker and "cp-k98-in-circles it cens" in worker
    assert '(ssget "C"' not in worker
    assert "kb-k98-lays" in worker and "tb-pick-lays" in worker
    assert "kb-k98-lays" in cpdg and "tb-pick-lays" in cpdg
    assert "cp-k98-jobs" in cpdg and "cp-ask-lays" not in cpdg
    assert "cp-reg-dongs box txtlay" in cpdg
    assert "mapcar 'car rrows" in cpdg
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
    legacy["old-tail"] = ev.read_form("""(defun old-tail (from / e out)
      (setq e (if from (entnext from) (entnext)))
      (while e (setq out (cons e out) e (entnext e)))
      (reverse out))""")
    legacy["old-count"] = ev.read_form(
        body("bc-count").replace("(h566-tail ent)", "(old-tail ent)"))
    legacy["old-bo"] = ev.read_form(
        body("cp-bo-try").replace("(h566-tail last)", "(old-tail last)")
        .replace("(bc-count last)", "(old-count last)"))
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
        body("bc-retag").replace("(h566-tail from)", "(old-tail from)"))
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
    dead["old-tail"] = legacy["old-tail"]
    dead["old-count"] = ev.read_form(
        body("bc-count").replace("(h566-tail ent)", "(old-tail ent)"))
    dead["old-retag"] = ev.read_form(
        body("bc-retag").replace("(h566-tail from)", "(old-tail from)"))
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
        assert (8, "566_CPDG_TC") in pairs and (62, 4) in pairs, (name, pairs)

    # One capture attempt, pending marked before the zoom, and no per-U return
    # when a snapshot exists; the legacy return stays after its native bo.
    assert cpdg.count("(setq vget (cp-view-get))") == 1
    assert "(if (not vtry)" in cpdg
    zoom_at = cpdg.index("(cp-zoom-pt pick far")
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
    assert '(cp-undo-close uopen chg (and (= nmade 0) (not (equal kind "DAP")))))' in \
        tail[tail.index("(if vneed") :]
    # Error handlers never cancel or restore host work while a command is busy:
    # they only report, and view/undo work sits behind the idle guard.
    def handler_text(name, source):
        code = ev.strip_lisp(source)
        start, end = ev.defun_span(code, "*error*")
        return source[start:end]

    for name in ("kb-extend-run", "h566-op-giuak98", "cp-bo-run"):
        err = handler_text(name, body(name))
        assert "cp-esc" not in err, name
        assert "vla-EndUndoMark" not in err, name
        assert "cp-undo-close" in err and "(getvar \"CMDACTIVE\") 0" in err, name
    err = handler_text("cp-bo-run", cpdg)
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
    assert "cp-reg-dongs box txtlay" in worker
    assert "(setq sides (kb-out-sides items cens *CPDG-RAD* rrows))" in worker
    assert "cpg-disk" not in worker
    assert "(setq cl (car pr) sb (kb-bottom cl (cadr pr)))" in worker
    assert worker.count("(kb-bottom ") == 1
    assert "(kb-inpt (car sa) (cadr sa))" in worker
    # EXTEND takes one (ename pick-point) selection pair per object in UCS,
    # not an ename token followed by a separate point token.
    assert "(list en (trans (kb-inpt (car sa) (cadr sa)) 0 1))" in worker
    # One complete EXTEND stream from the precomputed todo list, not one
    # incremental command per pick; the owned group wraps it.
    assert '(cp-cmd (append (list "_.EXTEND" "") todo (list "")))' in worker
    assert '(command "_.EXTEND" "")' not in worker
    # Both fixed destinations are explicit; no current-color inheritance.
    assert '(cons 8 "H566_dayk98")' in worker and '(cons 8 "H566_bienk98")' in worker
    assert "(cons 62 6)" in worker and "(entlast)" in worker
    assert '(h566-fixed-layer "H566_dayk98" 6)' in worker
    assert '(h566-fixed-layer "H566_bienk98" 6)' in worker
    assert "tb-cur-ed" not in worker
    assert "(cp-undo-ready (getvar \"UNDOCTL\"))" in worker
    assert "(cp-undo-close uopen" in worker
    assert '(command "_.UNDO"' not in worker
    assert "cp-k98-demo" not in load_text()
    for name in ("kb-k98-lays", "gui-field-bind", "gui-field-pick", "gui-fill",
                 "cp-bo-run", "kb-extend-run"):
        for old in ("K98 TC", "K98 LDXKC"):
            assert old not in body(name), (name, old)

    # The retired surfaces and the distance-to-tim split are gone from every
    # production helper; both callers use the shared gap classifier.
    for name in ("cp-k98-class", "cp-k98-jobs", "kb-out-sides", "cp-bo-run", "kb-extend-run"):
        for old in ("cp-tim-gap", "cp-tim-on", "cp-tim-keep", "cp-tim-xs",
                    "cp-lay-segs", "cp-under-p", "kb-clusters"):
            assert old not in body(name), (name, old)
    # The bottom route ranks only floor-bearing sources; a floorless side
    # stroke has no outward bottom end and must not tie the shared cutoff.
    assert "(cp-k98-ok it)" in body("kb-out-sides")
    assert "(kb-side-floor-p sa)" in body("kb-out-sides")
    # Eligibility excludes only attached, covered lifts; independent sources
    # retain their identities in the unchanged shared role rule.
    assert "(kb-lift-p (car row) (cadr row) sources)" in body("kb-out-sides")
    assert "(cp-k98-class elig tx)" in body("kb-out-sides")
    assert "cp-k98-class (cddr b) tx" in body("cp-k98-jobs")
    # GIUAK98 only writes registration markers: no guide copy, clip or EXTEND.
    giuak = body("h566-op-giuak98")
    assert "(cp-reg-one (cadr row) (caddr row))" in giuak
    for old in ("_.EXTEND", "_.TRIM", "kg-bnd-set", "kg-clip-y",
                "tb-poly-data", "tb-line-data", "_.COPY", "(entmake", "(entmod"):
        assert old not in giuak, (old, "Đăng ký must not draw or copy geometry")
    assert "(foreach en *GUI-ZONE*" not in giuak, "native PICKSET is not a list"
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
    # An older snapshot has no Text TK key; it stays empty rather than invented.
    assert keys == ["Đường tự nhiên", "K98", "Lý trình", "Dóng TK"], keys
    assert ev.invoke("gui-lay-get", ["Text TK"], le_env, lh) == ""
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
    assert len(env2["*gui-lay*"]) == 9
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
    assert len(fresh["*gui-lay*"]) == 9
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

    # ---- GUI input edits: per-field Xóa, hidden natural ground, popup remove. ----
    # Each single-layer Xóa clears only its own value, sample and X calibration.
    for button, field, survivor, survivor_lay, survivor_row in (
        ("c_lytrinh", "Lý trình", "Dóng TK", "DONG", "kb"),
        ("c_dong", "Dóng TK", "Lý trình", "LYTRINH", "ka"),
    ):
        xc_store = {}
        xch, xce, xco = drawing_host(Drawing(), xc_store)
        xce.update(
            {
                "*gui-lay*": [("Đường tự nhiên", "HT"), ("Nối nét thấp", "NOI"),
                              ("K98", "A,B"), ("Dóng TK", "DONG"),
                              ("Lý trình", "LYTRINH")],
                "*gui-rows*": [("Lý trình", Ename("ka")), ("Dóng TK", Ename("kb"))],
                "*cpdg-rad*": 12.5,
                "*cpdg-off*": 0.6,
                "*lt-kl*": ["KL1"],
                "*gui-page*": "station",
            }
        )
        xco.scripts = [[button], []]
        run_body("c:h566", xce, xch)
        assert ev.invoke("gui-lay-get", [field], xce, xch) == "", (button, field)
        assert ev.invoke("gui-lay-get", [survivor], xce, xch) == survivor_lay
        assert xce["*gui-rows*"] == [(survivor, Ename(survivor_row))], xce["*gui-rows*"]
        assert xce["*cpdg-off*"] is None and xce["*cpdg-rad*"] == 12.5
        assert xce["*lt-kl*"] == ["KL1"] and xce["*gui-page*"] == "station"
        assert ev.invoke("gui-lay-get", ["Đường tự nhiên"], xce, xch) == "HT"
        assert ev.invoke("gui-lay-get", ["Nối nét thấp"], xce, xch) == "NOI"
        assert ev.invoke("gui-lay-get", ["K98"], xce, xch) == "A,B"
        # Clear is data-only: no command, entity, layer or file edge.
        assert not xco.commands and not xco.files and not xco.created
        assert xco.layers == {"0"}
        xc_saved = xc_store["H566_GUI_SETTINGS_V1"]
        assert f'("{field}" nil)' in xc_saved, xc_saved
        # A fresh session loads the explicit nil, not a stale value.
        xlh, xle, _ = drawing_host(Drawing(), xc_store)
        xle["gui-snap-load"]()
        assert ev.invoke("gui-lay-get", [field], xle, xlh) == ""
        assert ev.invoke("gui-lay-get", [survivor], xle, xlh) == survivor_lay
        assert ev.invoke("gui-lay-get", ["Đường tự nhiên"], xle, xlh) == "HT"
        # A failed store write restores the value, its sample and the X offset.
        xce["*gui-lay*"] = [("Đường tự nhiên", "HT"), ("Dóng TK", "DONG"),
                            ("Lý trình", "LYTRINH")]
        xce["*gui-rows*"] = [("Lý trình", Ename("ka")), ("Dóng TK", Ename("kb"))]
        xce["*cpdg-off*"] = 0.6
        xc_lay, xc_rows, xc_off = (
            list(xce["*gui-lay*"]), list(xce["*gui-rows*"]), xce["*cpdg-off*"])
        xco.scripts = [[button], []]
        xco.store_raises.append(RuntimeError("native store down"))
        xco.notes.clear()
        run_body("c:h566", xce, xch)
        assert xce["*gui-lay*"] == xc_lay and xce["*gui-rows*"] == xc_rows
        assert xce["*cpdg-off*"] == xc_off
        assert any("Xóa trường" in str(note) for note in xco.notes), xco.notes

    # The popup removes exactly the selected position, keeps survivor spelling
    # and order, and never touches an entity, layer, command or output file.
    for field, button, value, expect in (
        ("Nối nét thấp", "f_noinet", "NOI1,NOI2,NOI3", "NOI1,NOI3"),
        ("K98", "f_k98", "A,B,C", "A,C"),
    ):
        xr_store = {}
        xrh, xre, xro = drawing_host(live, xr_store)
        xre.update({"*gui-lay*": [(field, value), ("Lý trình", "LYTRINH")],
                    "*gui-rows*": None, "*gui-page*": "pld"})
        xr_layers = set(xro.layers)
        xro.scripts = [[button], [("layers", "1"), "remove"], ["close"], []]
        run_body("c:h566", xre, xrh)
        assert ev.invoke("gui-lay-get", [field], xre, xrh) == expect, field
        assert ev.invoke("gui-lay-get", ["Lý trình"], xre, xrh) == "LYTRINH"
        assert ev.invoke("gui-lay-count", [field], xre, xrh) == "2"
        assert xre["*gui-page*"] == "pld"
        assert not xro.commands and not xro.files and not xro.created
        assert xro.layers == xr_layers
        xr_saved = xr_store["H566_GUI_SETTINGS_V1"]
        assert f'("{field}" "{expect}")' in xr_saved, xr_saved
        xsh, xse, _ = drawing_host(live, xr_store)
        xse["gui-snap-load"]()
        assert ev.invoke("gui-lay-get", [field], xse, xsh) == expect

    # KL removal keeps its own list, and a repeated legacy name is removed once
    # by position, not by every matching name.
    xk_store = {}
    xkh, xke, xko = drawing_host(live, xk_store)
    xke.update({"*lt-kl*": ["K1", "K2", "K3"], "*gui-page*": "kl"})
    xko.scripts = [["f_kl"], [("layers", "1"), "remove"], ["close"], []]
    run_body("c:h566", xke, xkh)
    assert xke["*lt-kl*"] == ["K1", "K3"], xke["*lt-kl*"]
    assert '"lt-kl" ("K1" "K3")' in xk_store["H566_GUI_SETTINGS_V1"]
    xke["*gui-page*"] = "kl"
    xke["*lt-kl*"] = ["A", "B", "A"]
    xko.scripts = [["f_kl"], [("layers", "2"), "remove"], ["close"], []]
    run_body("c:h566", xke, xkh)
    assert xke["*lt-kl*"] == ["A", "B"], xke["*lt-kl*"]

    # No selection, a malformed index and an out-of-range index change nothing.
    for index in ("", "x", "7"):
        xeh, xee, xeo = drawing_host(live, {})
        xee.update({"*gui-lay*": [("K98", "A,B")], "*gui-page*": "pld"})
        xeo.scripts = [["f_k98"], [("layers", index), "remove"], ["close"], []]
        run_body("c:h566", xee, xeh)
        assert ev.invoke("gui-lay-get", ["K98"], xee, xeh) == "A,B", index

    # Removing the last item saves an empty field, not a zero or a count.
    xl_store = {}
    xlh, xle, xlo = drawing_host(live, xl_store)
    xle.update({"*gui-lay*": [("K98", "A")], "*gui-page*": "pld"})
    xlo.scripts = [["f_k98"], [("layers", "0"), "remove"], ["close"], []]
    run_body("c:h566", xle, xlh)
    assert ev.invoke("gui-lay-get", ["K98"], xle, xlh) == ""
    assert ev.invoke("gui-lay-count", ["K98"], xle, xlh) == "0"
    assert '("K98" nil)' in xl_store["H566_GUI_SETTINGS_V1"]
    # A failed removal stores nothing, restores the old list and reports it.
    xf_store = {}
    xfh, xfe, xfo = drawing_host(live, xf_store)
    xfe.update({"*gui-lay*": [("K98", "A,B")], "*gui-page*": "pld"})
    xfo.scripts = [["f_k98"], [("layers", "0"), "remove"], ["close"], []]
    xfo.store_raises.append(RuntimeError("native store down"))
    xfo.notes.clear()
    run_body("c:h566", xfe, xfh)
    assert ev.invoke("gui-lay-get", ["K98"], xfe, xfh) == "A,B"
    assert any("Xóa layer" in str(note) for note in xfo.notes), xfo.notes

    # h566-op-danhcap persists its accepted layer list; an early stop writes nothing.
    dan_store = {}
    dan_drawing = Drawing()
    dan_drawing.add("nl", "LINE", "NOI", (0.0, 0.0, 10.0, 0.0))
    dh3, de3, do3 = drawing_host(dan_drawing, dan_store)
    # Mutate the host's own helper table so vl-catch-all-apply sees the same one.
    dan_helpers = dh3
    dan_helpers.pop("bc-lay-str", None)
    dan_helpers["h566-op-danhcap"] = ev.read_form(without_defun(body("h566-op-danhcap"), "*error*"))
    dan_helpers["tb-low-paths"] = ev.read_form("(defun tb-low-paths (items fuzz) nil)")
    de3.update(
        {
            "*gui-lay*": [("Nối nét thấp", "NOI")],
            "*gui-tick*": None,
            "*gui-from*": True,
            "*gui-win*": None,
            # The captured native zone is authoritative even without corners.
            "*gui-zone*": [Ename("nl")],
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
    run_body("h566-op-danhcap", de3, dan_helpers)
    assert "H566_GUI_SETTINGS_V1" in dan_store, dan_store
    assert ev.invoke("gui-lay-get", ["Nối nét thấp"], de3, dan_helpers) == "NOI"
    writes = len(do3.store_writes)
    de3["*gui-lay*"] = None
    run_body("h566-op-danhcap", de3, dan_helpers)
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
        register_guide(rdraw, "rdong", "rtext")
        rstore = {}
        rh, re, ro = drawing_host(rdraw, rstore)
        re.update(
            {
                "*gui-rows*": [("Lý trình", Ename("rtext")), ("Dóng TK", Ename("rdong"))],
                "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                              ("Text TK", "TEXTK")],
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
        fe["*cpdg-tk-off*"] = 0.0
        fe["*gui-lay*"] = [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                           ("Text TK", "TEXTK")]
        window = [[0.0, 0.0], [300.0, 300.0]]
        assert ev.invoke("gui-src", ["Lý trình"], fe, fh) is None
        assert ev.invoke("gui-src", ["Dóng TK"], fe, fh) is None
        assert abs(fe["*cpdg-off*"] - expected_off) < 1e-9, fe["*cpdg-off*"]
        stations = ev.invoke("cp-reg-cens", [window, ["LYTRINH"]], fe, fh)
        assert stations == [[100.0, 50.0]], stations

    # A value without a current text/dóng pair at exactly that offset must
    # yield no calibration; matching coordinates are not a drawing identity.
    # Registered readers do not consult that calibration at all.
    fe["*cpdg-off*"] = 5.0
    assert ev.invoke("cpg-off", [], fe, fh) is None
    assert ev.invoke("cp-reg-cens", [window, ["LYTRINH"]], fe, fh) == [[100.0, 50.0]]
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
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*cpdg-off*": 5.0,
            "*cpdg-tk-off*": 0.0,
        }
    )
    assert abs(ev.invoke("cpg-off", [], le, lh) - 0.6) < 1e-9
    assert (
        ev.invoke("cp-reg-cens", [window, ["LYTRINH"]], le, lh)
        == stations
    )

    # Standalone GIUAK98 must measure the two explicit command-line picks,
    # independent of any remembered calibration or GUI sample rows.
    for remembered in (None, 5.0):
        ch, ce, co = drawing_host(rdraw)
        ch["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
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
        ce["*cpdg-rad*"] = ce.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
        run_body("h566-op-giuak98", ce, ch)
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

    # Registration is the only place that discovers and calibrates source TK.
    for name in ("h566-op-giuak98", "cp-st-ev"):
        assert "(cpg-off)" in body(name), name
    # Dynamic locals unwind caches on Escape/errors as well as normal returns.
    for name, caches in {
        "h566-op-giuak98": {"*REG-BATCH*", "*REG-MARKS*"},
        "cp-reg-one": set(),
        "cp-st-dongs": {"*ST-EV*"},
        "cp-reg-tag-put": set(),
    }.items():
        params = [str(param).upper() for param in ev.read_form(body(name))[2]]
        assert caches <= set(params[params.index("/") + 1:]), name
    # The resolver must take its calibration from the evidence read, not read
    # the sample pair again, and must reuse the batch evidence when it is bound.
    assert "cp-st-ev" in body("cp-st-resolve") and "*ST-EV*" in body("cp-st-resolve")
    # After registration every consumer reads the persisted pair directly: no
    # source-evidence cache, resolver, station scan or sample calibration.
    dongs = body("cp-reg-dongs")
    assert "cp-reg-recs" in dongs and "cp-st-resolve" not in dongs
    assert "cp-st-ev" not in dongs and "*ST-EV*" not in dongs
    for name in ("cp-bo-run", "kb-extend-run", "h566-op-danhcap"):
        assert "(cpg-off)" not in body(name), name
        assert "(cpg-tk-off)" not in body(name), name
        assert "(gui-src \"Lý trình\")" not in body(name), name
        assert "(gui-src \"Dóng TK\")" not in body(name), name
    for name in ("gui-snap-save", "gui-snap-ok", "gui-snap-load"):
        assert "cpg-off" in body(name), name
    # Tính reads the same common station layer and radius, no calibration.
    lt_run = body("lt-gui-run")
    assert "cpg-off" not in lt_run and "(cpg-export" in lt_run
    assert '(gui-lay-get "Lý trình")' in lt_run
    assert '(gui-lay-get "Dóng TK")' not in lt_run
    assert "*LT-TEXT-SAMPLE*" not in lt_run and "*LT-TEXT*" not in lt_run

    # ---- The real four-object station reaches both K98 drawing bodies. ----
    # Two outer U boxes (gaps 6 and 8 to TK X) and two halves touching TK X.
    # The retired road/shoulder layers are not selected anywhere below.
    def k98_site(far=0):
        site = Drawing()
        site.add("stext", "TEXT", "LYTRINH", (-0.6, -1.0, 0.6, 0.0),
                 text="Km35+0.00", text_x=0.0)
        site.add("sdong", "LINE", "DONG", (0.0, -100.0, 0.0, 0.0))
        # The independent Text TK label confirms the guide; its text need not
        # equal any station label.
        site.add("stk", "TEXT", "TEXTK", (-0.6, -1.0, 0.6, 0.0),
                 text="TK", text_x=0.0)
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
        # Đăng ký already wrote the markers; Vẽ hình reads only those.
        register_guide(site, "sdong", "stext", tk=False)
        return site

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
    bh["h566-op-bienk98"] = ev.read_form(body("h566-op-bienk98"))
    run_body("h566-op-bienk98", be, bh)
    assert len(bo.created) == 2, bo.created
    copies = [site.ents[name] for name in bo.created]
    assert all(ent["lay"] == "H566_dayk98" for ent in copies), copies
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
    base_put_layer = ce["vla-put-layer"]

    def record_layer(name, layer):
        mods.append(layer)
        return base_put_layer(name, layer)

    ce["vla-put-layer"] = record_layer
    ch["cp-bo-run"] = ev.read_form(without_defun(body("cp-bo-run"), "*error*"))
    ev.invoke("cp-bo-run", ["CPDG"], ce, ch)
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

    # Source TK off is not a precondition: CPDG reads the persisted pairs and
    # must never recover calibration from the hidden source layer either way.
    site = k98_site()
    for ent in site.ents.values():
        ent["pairs"].append((410, "Model"))
    site.lay_state["DONG"] = "off"
    before = frozen(site, tuple(site.ents))
    streams = []
    ch, ce, co = station_host(site)
    zone = ev.invoke("ssget", ["C", *ce["*gui-win*"]], ce, ch)
    assert "sdong" not in zone and "stext" in zone, zone
    ce["*gui-zone*"] = [Ename(name) for name in zone]
    ce["cp-cmd"] = native_cmd(co, site, streams)
    ch["cp-bo-run"] = ev.read_form(without_defun(body("cp-bo-run"), "*error*"))
    ev.invoke("cp-bo-run", ["CPDG"], ce, ch)
    requests = [args for args in streams if args[0] == "_.-BOUNDARY"]
    assert len(requests) == 4 and co.created, (streams, co.notes)
    assert any("CPDG đã bo 4" in str(note) for note in co.notes), co.notes
    assert site.lay_state == {"DONG": "off"}
    assert frozen(site, tuple(before)) == before
    assert co.vars["UNDOCTL"] == 1

    # The two K98 command bodies must intersect native membership AND radius.
    for command in ("cp-bo-run", "h566-op-bienk98"):
        site = k98_site()
        for name, lay, x, y in (("frontage", "K98", 30.0, -20.0),
                                ("corner", "K98", 80.0, 80.0)):
            site.add(name, "LWPOLYLINE", lay, (x, y, x + 4.0, y + 1.0), closed=False)
            site.ents[name]["pairs"].extend(
                [(10, [x, y]), (10, [x, y + 1.0]),
                 (10, [x + 4.0, y + 1.0]), (10, [x + 4.0, y])])
        site.add("sidewall", "LINE", "WALL", (-1.0, -20.0, 1.0, -20.0))
        before = frozen(site, tuple(site.ents))
        streams = []
        h, e, o = station_host(site)
        e["*gui-zone*"] = [en for en in e["*gui-zone*"]
                            if str(en) not in ("frontage", "sidewall")]
        e["cp-cmd"] = native_cmd(o, site, streams)
        command_body = body(command)
        if command == "cp-bo-run":
            command_body = without_defun(command_body, "*error*")
        h[command.lower()] = ev.read_form(command_body)
        if command == "cp-bo-run":
            e["kind"] = "CPDG"
        run_body(command.lower(), e, h)
        if command == "cp-bo-run":
            requests = [args for args in streams if args[0] == "_.-BOUNDARY"]
            assert len(requests) == 4, (streams, o.notes)
            assert all(str(rec[0]) not in ("frontage", "corner", "sidewall")
                       for rec in e["inrecs"]), e["inrecs"]
            assert all(not {"frontage", "corner", "sidewall"}.intersection(map(str, req[4]))
                       for req in requests), requests
        else:
            assert len(o.created) == 2, (o.created, o.notes)
            assert sorted(pair[1] for name in o.created
                          for pair in site.ents[name]["pairs"] if pair[0] == 10) == [
                              -10.0, -6.0, 8.0, 16.0]
        assert frozen(site, tuple(before)) == before, command

    # GIUAK98 registers markers only: two dots on the original endpoints plus
    # one H566 tag per station. No source copy and no EXTEND stream.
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
    # A nonidentity UCS is irrelevant: registration draws in WCS.
    go_.ucs = [-4.0, 7.0]
    go_.picks = [[Ename("gd1"), [100.0, 0.0]], [Ename("gt1"), [100.0, 99.0]]]
    go_.points = [None]
    gh_["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    ge_["*cpdg-rad*"] = ge_.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
    run_body("h566-op-giuak98", ge_, gh_)
    assert len(go_.created) == 6, (go_.created, go_.notes)
    marks = [gsite.ents[name] for name in go_.created]
    assert {ent["lay"] for ent in marks} == {"H566_lytrinh", "H566_vongtron"}
    solids = [ent for ent in marks if ent["typ"] == "SOLID"]
    tags = [ent for ent in marks if ent["typ"] == "CIRCLE"]
    assert len(solids) == 4 and len(tags) == 2, marks
    centers = sorted(
        (round((box[0] + box[2]) / 2, 6), round((box[1] + box[3]) / 2, 6))
        for box in (ent["box"] for ent in solids)
    )
    assert centers == [(100.0, 0.0), (100.0, 50.0), (300.0, 0.0), (300.0, 50.0)], centers
    assert all(next(pair[1] for pair in ent["pairs"] if pair[0] == 62) == 2
               for ent in marks), "registration glyphs must be yellow ACI 2"
    assert all(next(e for e in ent["pairs"] if e[0] == 40)[1] == 3.125
               for ent in tags)
    assert not [args for args in gstreams if str(args[0]).upper() == "_.EXTEND"], gstreams
    assert go_.vars["UNDOCTL"] == 1, "GIUAK98 left its owned undo group open"
    # No source entity changed: registration writes markers only.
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

    for name, note in (("kb-extend-run", "lệnh còn bận"),
                       ("h566-op-giuak98", "lệnh còn bận"),
                       ("cp-bo-run", "CPDG còn bận")):
        busy = run_error(
            name,
            {"msg": "boom", "olderr": None, "mode": None, "uopen": True,
             "opname": "mở rộng đáy k98", "oldgap": 0.2, "vneed": True,
             "vget": ["w"], "chg": True,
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
    refuse_h["cp-bo-run"] = ev.read_form(without_defun(body("cp-bo-run"), "*error*"))
    ev.invoke("cp-bo-run", ["CPDG"], refuse_e, refuse_h)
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
        # Count actual geometry API reads, not the removed native reader.
        o.com_reads.clear()
        h["h566-op-bienk98"] = ev.read_form(body("h566-op-bienk98"))
        run_body("h566-op-bienk98", e, h)
        assert len(o.created) == 2, o.created
        assert len([args for args in streams
                    if str(args[0]).upper() == "_.EXTEND"]) == 1, streams
        return sum(api in ("Coordinates", "StartPoint", "EndPoint", "GetBulge")
                   for api, _ in o.com_reads)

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

    # ---- Text TK is a second, independent calibration. ----
    # Section 1 and 2 share the same geometric relationship (guide minus TK = 4)
    # at different X and with different label text; section 3 and a side guide
    # sit in the same window box but outside the captured native selection.
    def tk_site():
        d = Drawing()
        for tag, gx, tkx, km in (("1", 100.0, 96.0, "Km35+0.00"),
                                 ("2", 300.0, 296.0, "Km35+0.20"),
                                 ("3", 500.0, 496.0, "Km35+0.40")):
            d.add(f"s{tag}", "TEXT", "LYTRINH",
                  (gx - 0.6, 98.0, gx + 0.6, 100.0), text=km, text_x=gx)
            d.add(f"k{tag}", "TEXT", "TEXTK",
                  (tkx - 0.6, 98.0, tkx + 0.6, 100.0), text=f"TK {tag}", text_x=tkx)
            d.add(f"g{tag}", "LINE", "DONG", (gx, 0.0, gx, 50.0))
        d.add("gx", "LINE", "DONG", (520.0, 0.0, 520.0, 50.0))
        return d

    def tk_zone(site, names):
        return [Ename(name) for name in names]

    # The real Text TK picker accepts any TEXT/MTEXT and measures its own gap.
    ph3, pe3, po3 = drawing_host(tk_site())
    ph3["tb-pick"] = ev.read_form(body("tb-pick"))
    pe3.update({"*gui-lay*": [], "*gui-rows*": [], "*cpdg-off*": 99.0,
                "*cpdg-tk-off*": 99.0})
    po3.picks = [[Ename("k1"), [96.0, 99.0]]]
    assert pe3["gui-field-pick"]("Text TK") is True
    assert ev.invoke("gui-lay-get", ["Text TK"], pe3, ph3) == "TEXTK"
    po3.picks = [[Ename("g1"), [100.0, 25.0]]]
    assert pe3["gui-field-pick"]("Dóng TK") is True
    # Live samples win over stale remembered scalars.
    assert ev.invoke("gui-tk-dx", [], pe3, ph3) == 4.0
    assert ev.invoke("gui-tk-dx-text", [], pe3, ph3) == "4.000"

    # GUI GIUAK98 registers only the two resolved guides, even though section 3
    # and the side guide are inside the same rectangular window.
    gsite2 = tk_site()
    gbefore2 = frozen(gsite2, ("s1", "k1", "g1", "s2", "k2", "g2", "s3", "k3", "g3", "gx"))
    gstreams2 = []
    gh2, ge2, go2 = drawing_host(gsite2)
    gh2.pop("cp-cmd")
    ge2["cp-cmd"] = native_cmd(go2, gsite2, gstreams2)
    go2.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                     "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER"})
    ge2.update({
        "*gui-from*": True,
        "*gui-win*": [[50.0, 0.0], [550.0, 200.0]],
        "*gui-zone*": tk_zone(gsite2, ("s1", "k1", "g1", "s2", "k2", "g2", "gx")),
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                      ("Text TK", "TEXTK")],
        "*gui-rows*": [("Lý trình", Ename("s1")), ("Dóng TK", Ename("g1")),
                       ("Text TK", Ename("k1"))],
        "*cpdg-off*": 0.0,
        "*cpdg-tk-off*": 99.0,
        "*cpdg-rad*": 120.0,
    })
    gh2["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    ge2["*cpdg-rad*"] = ge2.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
    run_body("h566-op-giuak98", ge2, gh2)
    assert len(go2.created) == 6, (go2.created, go2.notes)
    solids2 = [gsite2.ents[name] for name in go2.created
               if gsite2.ents[name]["typ"] == "SOLID"]
    centers2 = sorted(
        (round((box[0] + box[2]) / 2, 6), round((box[1] + box[3]) / 2, 6))
        for box in (ent["box"] for ent in solids2)
    )
    assert len(solids2) == 4 and centers2 == [
        (100.0, 0.0), (100.0, 50.0), (300.0, 0.0), (300.0, 50.0)], centers2
    assert not [args for args in gstreams2 if str(args[0]).upper() == "_.EXTEND"], (
        gstreams2)
    assert frozen(gsite2, ("s1", "k1", "g1", "s2", "k2", "g2",
                           "s3", "k3", "g3", "gx")) == gbefore2

    # A station label or guide outside the captured zone cannot resolve, even
    # when its coordinates and both calibrations would match exactly.
    zh4, ze4, _ = drawing_host(tk_site())
    ze4.update({"*gui-from*": True,
                "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                              ("Text TK", "TEXTK")],
                "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0, "*cpdg-rad*": 120.0})
    zbox = [[90.0, 95.0], [110.0, 105.0]]
    for names in (("k1", "g1"), ("s1", "k1")):
        ze4["*gui-zone*"] = tk_zone(None, names)
        assert ev.invoke("cp-st-dongs", [zbox, ["LYTRINH"], ["DONG"]],
                         ze4, zh4) is None, names
    ze4["*gui-zone*"] = tk_zone(None, ("s1", "k1", "g1"))
    assert ev.invoke("cp-st-dongs", [zbox, ["LYTRINH"], ["DONG"]],
                     ze4, zh4) == [[[100.0, 99.0], "g1", "s1"]]

    # Registration skips hidden TK layers before any database/geometry read.
    # No recovery by endpoint/window intersection; the user LAYONs first.
    hsite = Drawing()
    hsite.add("hs", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
    hsite.add("hk", "TEXT", "TEXTK", (95.4, 98.0, 96.6, 100.0),
              text="TK", text_x=96.0)
    hsite.add("hg", "LINE", "DONG", (100.0, 0.0, 100.0, 150.0))
    hh, he, _ = drawing_host(hsite)
    hbox = [[90.0, 95.0], [110.0, 105.0]]
    he.update({"*gui-from*": True, "*gui-win*": hbox,
               "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                             ("Text TK", "TEXTK")],
               "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0, "*cpdg-rad*": 100.0})
    for state in ("off", "frozen"):
        hsite.lay_state["DONG"] = state
        he["*gui-from*"] = True
        he["*gui-zone*"] = [Ename("hs"), Ename("hk")]
        ops = host_ops(he, hh)
        assert not ev.truth(ev.invoke("gui-zone-has", [Ename("hg")], he, hh))
        for gui_from in (True, None):
            he["*gui-from*"] = gui_from
            assert ev.invoke("cp-st-dongs", [hbox, ["LYTRINH"], ["DONG"]], he, hh) is None
        assert ops["ssget_x"] == ops["entget"] == ops["bbox"] == 0, ops
        assert ev.invoke("cp-st-visible-lays", [["DONG", "LYTRINH"]], he, hh) == ["LYTRINH"]
        cmd_h, cmd_e, cmd_o = drawing_host(hsite)
        cmd_e.update({"*gui-from*": True, "*gui-lay*": [("Dóng TK", "DONG")]})
        cmd_h["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
        cmd_ops = host_ops(cmd_e, cmd_h)
        cmd_e["*cpdg-rad*"] = cmd_e.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
        run_body("h566-op-giuak98", cmd_e, cmd_h)
        assert cmd_ops["ssget_x"] == cmd_ops["bbox"] == 0 and not cmd_o.created
        assert any("LAYON/THAW" in str(note) for note in cmd_o.notes), cmd_o.notes
        assert hsite.lay_state == {"DONG": state}
    hsite.lay_state.pop("DONG")  # User LAYON/THAW, not production side effects.
    he["*gui-from*"] = True
    he["*gui-zone*"] = [Ename("hs"), Ename("hk"), Ename("hg")]
    assert ev.invoke("cp-st-dongs", [hbox, ["LYTRINH"], ["DONG"]],
                     he, hh) == [[[100.0, 99.0], "hg", "hs"]]
    he["*gui-zone*"] = [Ename("hs"), Ename("hk")]
    assert not ev.truth(ev.invoke("gui-zone-has", [Ename("hg")], he, hh)), \
        "an unselected guide must not bypass the captured selection"
    he["*gui-zone*"] = None
    assert not ev.truth(ev.invoke("gui-zone-has", [Ename("hg")], he, hh))

    # Same-X sections stay separate in Y; TK text Y never replaces station Y.
    # Keep the established station-offset slack, then use TK to confirm identity.
    for tkoff in (-4.0, 0.0, 4.0):
        site = Drawing()
        for tag, y in (("a", 100.0), ("b", 400.0)):
            site.add("s" + tag, "TEXT", "LYTRINH", (99.0, y - 1.0, 101.0, y + 1.0),
                     text="Km35+0.00", text_x=100.02 if tag == "a" else 100.0)
            site.add("k" + tag, "MTEXT", "TEXTK",
                     (99.0 - tkoff, y + 9.0, 101.0 - tkoff, y + 11.0),
                     text="TK " + tag, text_x=100.0 - tkoff)
            site.add("g" + tag, "LINE", "DONG", (100.0, y - 50.0, 100.0, y - 10.0))
        site.add("side", "LINE", "DONG", (120.0, 50.0, 120.0, 90.0))
        h, e, o = drawing_host(site)
        e.update({"*gui-from*": True, "*gui-zone*": [Ename(en) for en in site.ents],
                  "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                                ("Text TK", "TEXTK")],
                  "*cpdg-off*": 0.0, "*cpdg-tk-off*": tkoff, "*cpdg-rad*": 80.0})
        rows = ev.invoke("cp-st-dongs", [[[90.0, 0.0], [130.0, 450.0]],
                                       ["LYTRINH"], ["DONG"]], e, h)
        assert rows == [[[100.0, 100.0], "ga", "sa"],
                        [[100.0, 400.0], "gb", "sb"]], (tkoff, rows)

    # A station's row band is section-local. Labels in other columns may sit at
    # any Y inside this section; they must never narrow its band. A correct
    # guide may stand above or below its own label (here 40 units above), and a
    # unrelated column label at Y=120 sits between the two.
    def band_site(reverse=False):
        site = Drawing()
        items = [
            ("ns1", "TEXT", "LYTRINH", (99.4, 99.0, 100.6, 101.0), "Km35+0.00", 100.0),
            ("nk1", "TEXT", "TEXTK", (95.4, 99.0, 96.6, 101.0), "TK 0", 96.0),
            ("ng1", "LINE", "DONG", (100.0, 140.0, 100.0, 180.0)),
            # Same-X stacked section keeps its own row.
            ("ns2", "TEXT", "LYTRINH", (99.4, 399.0, 100.6, 401.0), "Km35+0.10", 100.0),
            ("nk2", "TEXT", "TEXTK", (95.4, 399.0, 96.6, 401.0), "TK 1", 96.0),
            ("ng2", "LINE", "DONG", (100.0, 300.0, 100.0, 340.0)),
            # An unrelated column at another station X.
            ("ns3", "TEXT", "LYTRINH", (299.4, 119.0, 300.6, 121.0), "Km35+0.20", 300.0),
            ("nk3", "TEXT", "TEXTK", (295.4, 119.0, 296.6, 121.0), "TK 2", 296.0),
            ("ng3", "LINE", "DONG", (300.0, 0.0, 300.0, 50.0)),
        ]
        for item in (items[::-1] if reverse else items):
            name, typ, lay, box = item[:4]
            site.add(name, typ, lay, box,
                     text=item[4] if len(item) > 4 else None,
                     text_x=item[5] if len(item) > 5 else None)
        return site

    def band_rows(reverse=False, rad=None):
        site = band_site(reverse)
        h, e, o = drawing_host(site)
        e.update({"*gui-from*": True,
                  "*gui-zone*": [Ename(name) for name in site.ents],
                  "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                                ("Text TK", "TEXTK")],
                  "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0, "*cpdg-rad*": rad})
        rows = ev.invoke("cp-st-dongs", [[[90.0, 0.0], [310.0, 450.0]],
                                       ["LYTRINH"], ["DONG"]], e, h)
        found = sorted((row[0][0], row[0][1], str(row[1])) for row in rows or [])
        return found, o

    # The radius is a Vẽ hình/Tính KL object filter, never a resolver input:
    # nil, a token value and a large value must all resolve the same rows.
    for reverse in (False, True):
        for rad in (None, 0.001, 4000.0):
            found, o = band_rows(reverse, rad)
            assert found == [(100.0, 100.0, "ng1"), (100.0, 400.0, "ng2"),
                             (300.0, 120.0, "ng3")], (reverse, rad, found, o.notes)

    # A rejected TK relation reports the residual that failed, so a native retry
    # can tell a wrong sample from a missing anchor instead of guessing. The
    # rejection threshold is 1e-6, so a near miss (0.0005) must not print as
    # "0.000": seven decimals are required for this message to mean anything.
    diag = band_site()
    dh, de, do = drawing_host(diag)
    de.update({"*gui-from*": True,
               "*gui-zone*": [Ename(name) for name in diag.ents],
               "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                             ("Text TK", "TEXTK")],
               "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0005, "*cpdg-rad*": None})
    assert ev.invoke("cp-st-dongs", [[[90.0, 0.0], [310.0, 450.0]],
                                     ["LYTRINH"], ["DONG"]], de, dh) is None
    assert any("Text TK" in str(note) and "0005000" in str(note) for note in do.notes), (
        do.notes)

    # The nearest-X guide can lie outside a finite band side. The diagnostic
    # must report that with the real kg-band-meet and the guide's box, never an
    # entity name (which would make kg-band-meet throw instead of refusing).
    outside = Drawing()
    outside.add("os1", "TEXT", "LYTRINH", (99.4, 99.0, 100.6, 101.0),
                text="Km35+0.00", text_x=100.0)
    outside.add("os2", "TEXT", "LYTRINH", (99.4, 399.0, 100.6, 401.0),
                text="Km35+0.10", text_x=100.0)
    outside.add("ok1", "TEXT", "TEXTK", (95.4, 99.0, 96.6, 101.0),
                text="TK 0", text_x=96.0)
    # Nearest guide X to os1, but its box starts above os1's band edge (250).
    outside.add("og1", "LINE", "DONG", (101.0, 300.0, 101.0, 340.0))
    # A live sample pair keeps the 0 station offset exact without pretending
    # og1 matches os1; this guide sits far away in X and Y.
    outside.add("os3", "TEXT", "LYTRINH", (499.4, 49.0, 500.6, 51.0),
                text="Km35+0.20", text_x=500.0)
    outside.add("og3", "LINE", "DONG", (500.0, 0.0, 500.0, 40.0))
    oh, oe, oo = drawing_host(outside)
    oe.update({"*gui-from*": True,
               "*gui-zone*": [Ename(name) for name in outside.ents],
               "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                             ("Text TK", "TEXTK")],
               "*gui-rows*": [("Lý trình", Ename("os3")),
                              ("Dóng TK", Ename("og3"))],
               "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0, "*cpdg-rad*": None})
    assert ev.invoke("cp-st-dongs", [[[90.0, 0.0], [110.0, 450.0]],
                                     ["LYTRINH"], ["DONG"]], oe, oh) is None
    assert any("Km35+0.00" in str(note) and "ngoài dải Y" in str(note)
               for note in oo.notes), oo.notes

    # A second entity on the same station X supports both calibrations but is a
    # distinct guide identity: the operation refuses before creating anything.
    asite = tk_site()
    asite.add("g1dup", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
    ah2, ae2, ao2 = drawing_host(asite)
    ah2.pop("cp-cmd")
    ae2["cp-cmd"] = native_cmd(ao2, asite, [])
    ao2.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                     "TRIMEXTENDMODE": 0})
    ae2.update({
        "*gui-from*": True,
        "*gui-win*": [[50.0, 0.0], [120.0, 200.0]],
        "*gui-zone*": tk_zone(asite, ("s1", "k1", "g1", "g1dup")),
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                      ("Text TK", "TEXTK")],
        "*gui-rows*": [("Lý trình", Ename("s1")), ("Dóng TK", Ename("g1")),
                       ("Text TK", Ename("k1"))],
        "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0, "*cpdg-rad*": 120.0,
    })
    ah2["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    ae2["*cpdg-rad*"] = ae2.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
    run_body("h566-op-giuak98", ae2, ah2)
    assert not ao2.created and not ao2.commands, (ao2.created, ao2.notes)
    assert any("Nhiều dóng cùng khớp" in str(note) for note in ao2.notes), ao2.notes

    # A TK label is a reference anchor: its distance from the guide is the
    # calibration, not a source-geometry test. It may sit outside the station
    # circle, and a station label without a matching dóng must not sink the
    # whole operation for the eligible sections beside it.
    tsite = Drawing()
    tsite.add("s1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
    tsite.add("k1", "TEXT", "TEXTK", (99.4, 298.0, 100.6, 300.0), text="TK 1",
              text_x=100.0)
    tsite.add("g1", "LINE", "DONG", (100.0, 90.0, 100.0, 110.0))
    tsite.add("side", "LINE", "DONG", (140.0, 90.0, 140.0, 110.0))
    tsite.add("s2", "TEXT", "LYTRINH", (299.4, 98.0, 300.6, 100.0),
              text="Km35+0.50", text_x=300.0)
    th, te, to = drawing_host(tsite)
    te.update({"*gui-from*": True,
               "*gui-zone*": [Ename(n) for n in ("s1", "k1", "g1", "side", "s2")],
               "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                             ("Text TK", "TEXTK")],
               "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 5.0})
    trows = ev.invoke("cp-st-dongs", [[[90.0, 0.0], [330.0, 200.0]],
                                     ["LYTRINH"], ["DONG"]], te, th)
    assert trows == [[[100.0, 99.0], "g1", "s1"]], trows
    assert any("Bỏ qua lý trình Km35+0.50" in str(note) for note in to.notes), to.notes

    # Đăng ký draws with the accepted shared radius. Consumers later read
    # only persisted markers without needing that radius, so the source
    # Dóng TK layer may be off (here its entities are removed).
    rsite = tk_site()
    rh, re, ro = drawing_host(rsite)
    rh.pop("cp-cmd")
    re["cp-cmd"] = native_cmd(ro, rsite, [])
    ro.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                    "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER"})
    re.update({
        "*gui-from*": True,
        "*gui-win*": [[50.0, 0.0], [550.0, 200.0]],
        "*gui-zone*": tk_zone(rsite, ("s1", "k1", "g1", "s2", "k2", "g2")),
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                      ("Text TK", "TEXTK")],
        "*gui-rows*": [("Lý trình", Ename("s1")), ("Dóng TK", Ename("g1")),
                       ("Text TK", Ename("k1"))],
        "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0,
    })
    rh["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    re["*cpdg-rad*"] = re.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
    run_body("h566-op-giuak98", re, rh)
    assert re.get("*cpdg-rad*") == 3.125 and len(ro.created) == 6, (ro.created, ro.notes)
    for name in ro.created:
        assert any(pair and pair[0] == -3
                   and pair[1][0] == "H566REG" for pair in rsite.ents[name]["pairs"]), name
    # Layoff the source: delete the original guides. g3 stays unmarked.
    for name in ("g1", "g2", "gx"):
        rsite.ents.pop(name)
    re["*gui-from*"] = None
    rows = ev.invoke("cp-reg-dongs", [[[50.0, 0.0], [550.0, 200.0]],
                                      ["LYTRINH"]], re, rh)
    assert [(row[0], row[1][0] in ro.created) for row in rows] == [
        ([100.0, 50.0], True), ([300.0, 50.0], True)
    ], rows

    def st_env(site, names, rad, tkoff):
        h, e, o = drawing_host(site)
        e.update({"*gui-from*": True,
                  "*gui-zone*": [Ename(n) for n in names],
                  "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                                ("Text TK", "TEXTK")],
                  "*cpdg-off*": 0.0, "*cpdg-tk-off*": tkoff})
        if rad is not None:
            e["*cpdg-rad*"] = rad
        return e, h, o

    # One station-qualified guide still needs the independent TK relation: a
    # wrong signed gap, or no local TK anchor at all, refuses the operation.
    ksite = Drawing()
    ksite.add("s1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
    ksite.add("k1", "TEXT", "TEXTK", (99.4, 298.0, 100.6, 300.0), text="TK 1",
              text_x=100.0)
    ksite.add("g1", "LINE", "DONG", (100.0, 90.0, 100.0, 110.0))
    for tkoff, names in ((2.0, ("s1", "k1", "g1")), (0.0, ("s1", "g1"))):
        e, h, _ = st_env(ksite, names, 5.0, tkoff)
        assert ev.invoke("cp-st-dongs", [[[90.0, 0.0], [130.0, 200.0]],
                                        ["LYTRINH"], ["DONG"]], e, h) is None, \
            (tkoff, names)
    e, h, _ = st_env(ksite, ("s1", "k1", "g1"), 5.0, 0.0)
    assert ev.invoke("cp-st-dongs", [[[90.0, 0.0], [130.0, 200.0]],
                                    ["LYTRINH"], ["DONG"]], e, h) == \
        [[[100.0, 99.0], "g1", "s1"]]

    # Two close X values both inside the station slack: the TK relation chooses
    # the nearest calibrated target, a numerical tie refuses, and enumeration
    # order cannot change the answer.
    def close_site(reverse, tkx):
        d = Drawing()
        # A second, exactly aligned station/guide pair lets cpg-off confirm the
        # remembered 0.0 scalar without a live sample; it must also pass TK.
        d.add("s0", "TEXT", "LYTRINH", (49.4, 98.0, 50.6, 100.0),
              text="Km35+0.00", text_x=50.0)
        d.add("k0", "TEXT", "TEXTK", (49.4, 298.0, 50.6, 300.0),
              text="TK 0", text_x=50.0)
        d.add("g0", "LINE", "DONG", (50.0, 90.0, 50.0, 110.0))
        d.add("s1", "TEXT", "LYTRINH", (99.9, 98.0, 101.1, 100.0),
              text="Km35+0.20", text_x=100.5)
        d.add("k1", "TEXT", "TEXTK", (tkx - 0.6, 298.0, tkx + 0.6, 300.0),
              text="TK 1", text_x=tkx)
        guides = (("g2", 101.0), ("g1", 100.0)) if reverse else \
                 (("g1", 100.0), ("g2", 101.0))
        for name, x in guides:
            d.add(name, "LINE", "DONG", (x, 90.0, x, 110.0))
        return d

    for reverse in (False, True):
        e, h, _ = st_env(close_site(reverse, 101.2),
                         ("s0", "k0", "g0", "s1", "k1", "g1", "g2"), 5.0, -0.2)
        crows = ev.invoke("cp-st-dongs", [[[40.0, 0.0], [130.0, 200.0]],
                                         ["LYTRINH"], ["DONG"]], e, h) or []
        assert [r for r in crows if r[1] == "g2"] == [[[101.0, 99.0], "g2", "s1"]], \
            (reverse, crows)
        assert all(r[1] != "g1" for r in crows), (reverse, crows)

    # A singleton candidate whose TK distance differs from the sampled one is
    # rejected even when it is nearest: both signs and zero.
    for tkx, tkoff, exact in ((100.2, -0.2, True), (100.2, 0.0, False),
                              (100.2, 0.2, False), (99.8, 0.2, True),
                              (99.8, 0.0, False)):
        s = Drawing()
        s.add("s1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
        s.add("k1", "TEXT", "TEXTK", (tkx - 0.6, 298.0, tkx + 0.6, 300.0),
              text="TK", text_x=tkx)
        s.add("g1", "LINE", "DONG", (100.0, 90.0, 100.0, 110.0))
        e, h, _ = st_env(s, ("s1", "k1", "g1"), 5.0, tkoff)
        rows = ev.invoke("cp-st-dongs", [[[90.0, 0.0], [130.0, 200.0]],
                                        ["LYTRINH"], ["DONG"]], e, h)
        assert (rows == [[[100.0, 99.0], "g1", "s1"]]) is exact, (tkx, tkoff, rows)

    # A wrong guide can be the sole station-qualified candidate for a second
    # nearby label and still be nearer than the measured distance. Exact TK
    # identity must skip that label and copy only the measured guide, once.
    def dup_tk_site():
        d = Drawing()
        d.add("s1a", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
        d.add("s1b", "TEXT", "LYTRINH", (107.4, 98.0, 108.6, 100.0),
              text="Km35+0.20", text_x=108.0)
        d.add("k1a", "TEXT", "TEXTK", (99.4, 298.0, 100.6, 300.0),
              text="TK a", text_x=100.0)
        d.add("k1b", "TEXT", "TEXTK", (107.9, 298.0, 109.1, 300.0),
              text="TK b", text_x=108.5)
        d.add("ga", "LINE", "DONG", (100.0, 90.0, 100.0, 110.0))
        d.add("gw", "LINE", "DONG", (110.0, 90.0, 110.0, 110.0))
        return d

    dnames = ("s1a", "s1b", "k1a", "k1b", "ga", "gw")
    e, h, _ = st_env(dup_tk_site(), dnames, 30.0, 0.0)
    drow = ev.invoke("cp-st-dongs", [[[90.0, 0.0], [120.0, 200.0]],
                                     ["LYTRINH"], ["DONG"]], e, h)
    assert drow == [[[100.0, 99.0], "ga", "s1a"]], drow

    dsite = dup_tk_site()
    dh, de, do = drawing_host(dsite)
    dh.pop("cp-cmd")
    de["cp-cmd"] = native_cmd(do, dsite, [])
    do.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                    "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER"})
    de.update({"*gui-from*": True, "*gui-win*": [[90.0, 0.0], [120.0, 200.0]],
               "*gui-zone*": [Ename(n) for n in dnames],
               "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                             ("Text TK", "TEXTK")],
               "*gui-rows*": [("Lý trình", Ename("s1a")),
                              ("Dóng TK", Ename("ga")),
                              ("Text TK", Ename("k1a"))],
               "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 30.0})
    dh["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    de["*cpdg-rad*"] = de.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
    run_body("h566-op-giuak98", de, dh)
    dsolid = [dsite.ents[name] for name in do.created
              if dsite.ents[name]["typ"] == "SOLID"]
    dmade = sorted((round((ent["box"][0] + ent["box"][2]) / 2, 6),
                    round((ent["box"][1] + ent["box"][3]) / 2, 6))
                   for ent in dsolid)
    assert len(do.created) == 3 and dmade == [(100.0, 90.0), (100.0, 110.0)], (
        do.created, dmade, do.notes)

    # The Lý trình tab reads no radius: the same guide resolves with any
    # stored radius (or none), because the row band, not a circle, bounds it.
    osite = Drawing()
    osite.add("s1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
    osite.add("k1", "TEXT", "TEXTK", (99.4, 298.0, 100.6, 300.0), text="TK 1",
              text_x=100.0)
    osite.add("g1", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
    for rad in (5.0, 60.0, None):
        e, h, _ = st_env(osite, ("s1", "k1", "g1"), rad, 0.0)
        assert ev.invoke("cp-st-dongs", [[[90.0, 0.0], [130.0, 200.0]],
                                        ["LYTRINH"], ["DONG"]], e, h) == \
            [[[100.0, 99.0], "g1", "s1"]], rad

    # Both scalars survive a mocked restart with no saved entity names.
    tk_store = {}
    sh2, se2, so2 = drawing_host(tk_site(), tk_store)
    se2.update({"*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                              ("Text TK", "TEXTK")],
                "*gui-rows*": None,
                "*cpdg-off*": 0.0, "*cpdg-tk-off*": 4.0, "*cpdg-rad*": 120.0})
    assert se2["gui-snap-save"]() is True
    saved2 = tk_store["H566_GUI_SETTINGS_V1"]
    assert '("Text TK" "TEXTK")' in saved2 and '("cpg-tk-off" 4.0)' in saved2, saved2
    lh3, le3, lo3 = drawing_host(tk_site(), tk_store)
    le3["gui-snap-load"]()
    assert le3["*cpdg-tk-off*"] == 4.0 and le3["*cpdg-off*"] == 0.0
    assert ev.invoke("gui-lay-get", ["Text TK"], le3, lh3) == "TEXTK"
    assert ev.invoke("gui-src", ["Text TK"], le3, lh3) is None

    # An older snapshot without the new key clears a value this session held.
    le3["*cpdg-tk-off*"] = 9.0
    tk_store["H566_GUI_SETTINGS_V1"] = (
        '(("h566-ver" 1) ("Lý trình" "LYTRINH") ("Dóng TK" "DONG") ("cpg-off" 0.0))')
    le3["gui-snap-load"]()
    assert le3["*cpdg-tk-off*"] is None, le3["*cpdg-tk-off*"]
    assert ev.invoke("gui-lay-get", ["Text TK"], le3, lh3) == ""

    # Clearing one field invalidates only its own calibration.
    ch3, ce3, co3 = drawing_host(tk_site())
    def reset_rows(env):
        env.update({"*cpdg-off*": 0.5, "*cpdg-tk-off*": 4.0,
                    "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                                  ("Text TK", "TEXTK")],
                    "*gui-rows*": [("Lý trình", Ename("s1")),
                                   ("Dóng TK", Ename("g1")),
                                   ("Text TK", Ename("k1"))]})
    reset_rows(ce3)
    assert ce3["gui-clear-field"]("Text TK") is True
    assert ce3["*cpdg-tk-off*"] is None and ce3["*cpdg-off*"] == 0.5
    reset_rows(ce3)
    assert ce3["gui-clear-field"]("Lý trình") is True
    assert ce3["*cpdg-off*"] is None and ce3["*cpdg-tk-off*"] == 4.0
    reset_rows(ce3)
    assert ce3["gui-clear-field"]("Dóng TK") is True
    assert ce3["*cpdg-off*"] is None and ce3["*cpdg-tk-off*"] is None
    # A failed clear-all write restores both independent scalars.
    reset_rows(ce3)
    co3.store_raises.append(RuntimeError("native store down"))
    co3.scripts = [["clear_all"], []]
    run_body("c:h566", ce3, ch3)
    assert ce3["*cpdg-off*"] == 0.5 and ce3["*cpdg-tk-off*"] == 4.0
    assert any("Xóa tất cả" in str(note) for note in co3.notes), co3.notes

    # Native membership filters shared scans; outside a GUI operation it does not.
    zh, ze, zo = drawing_host(tk_site())
    ze.update({"*gui-from*": True,
               "*gui-zone*": tk_zone(tk_site(), ("s1", "k1", "g1"))})
    recs = ev.invoke("bc-records", [["DONG"]], ze, zh)
    assert [str(rec[0]) for rec in recs] == ["g1"], recs
    assert ev.invoke("kg-text-xs", ["LYTRINH", None, None], ze, zh) == [100.0]
    ze["*gui-from*"] = None
    assert len(ev.invoke("bc-records", [["DONG"]], ze, zh)) == 4
    assert sorted(ev.invoke("kg-text-xs", ["LYTRINH", None, None], ze, zh)) == [
        100.0, 300.0, 500.0]
    # A record outside every station circle is dropped before walls/old results.
    inside = ["gi", 95.0, 90.0, 105.0, 110.0]
    outside = ["go", 400.0, 90.0, 410.0, 110.0]
    kept = ev.invoke("cp-k98-only-in-circles", [[inside, outside], [[100.0, 99.0]], 120.0],
                     ze, zh)
    assert [rec[0] for rec in kept] == ["gi"], kept
    assert "cp-k98-only-in-circles" in body("cp-bo-run")

    # An empty native capture refuses an operation rather than scanning everything.
    eh, ee, eo = drawing_host(Drawing())
    eo.vars.update({"CMDACTIVE": 0})
    ecalls = []
    ee["h566-op-giuak98"] = lambda *args: ecalls.append(args)
    eo.points = [[0.0, 0.0]]
    eo.corners = [[1.0, 1.0]]
    ee["gui-op"]("giuak98")
    assert ecalls == [] and ee["*gui-zone*"] is None, (ecalls, ee["*gui-zone*"])
    assert any("rỗng" in str(note) for note in eo.notes), eo.notes

    # ---- Native capture runs with the selection window in view. ----
    # An AutoLISP Crossing selection only sees geometry visible in the drawing
    # area, so a large zone can silently miss every section that is off screen.
    # The shared capture snapshots the opening view, zooms to the same UCS
    # window, captures the same crossing, then restores the view. The stub
    # cannot model native visibility; what it can pin is the sequence and that
    # the zone is still exactly the crossing result, never a widened scan.
    cap_site = tk_site()
    caph, cape, capo = drawing_host(cap_site)
    base_ssget = cape["ssget"]
    seen = []
    zones = []

    def cap_ssget(mode, *args):
        value = base_ssget(mode, *args)
        zones.append(value)
        seen.append((mode, len(capo.commands)))
        return value

    cape["ssget"] = cap_ssget
    capo.vars.update({"CMDACTIVE": 0, "OSMODE": 5, "CMDECHO": 1,
                      "VIEWSIZE": 100.0, "VIEWMODE": 0, "TILEMODE": 1,
                      "CVPORT": 2, "VIEWCTR": [250.0, 100.0]})
    cap_calls = []
    cape["h566-op-giuak98"] = lambda *args: cap_calls.append(args)
    capo.points = [[50.0, 0.0]]
    capo.corners = [[550.0, 200.0]]
    cape["gui-op"]("giuak98")
    assert cap_calls == [()], cap_calls
    assert [mode for mode, _ in seen] == ["C"], seen
    # The crossing ran after exactly the window zoom; the opening view was put
    # back once, and the caller's object snap mode survived.
    assert seen[0][1] == 1, seen
    assert len(capo.commands) == 2, capo.commands
    assert capo.commands[0][:2] == ["_.ZOOM", "_W"], capo.commands
    assert capo.commands[-1][:2] == ["_.ZOOM", "_C"], capo.commands
    assert capo.vars["OSMODE"] == 5, capo.vars["OSMODE"]
    assert cape["*gui-zone*"] is None
    assert sorted(map(str, set(zones[0]))) == sorted(cap_site.ents), zones

    # A view with no usable snapshot still restores via the previous view.
    fh, fe, fo = drawing_host(cap_site)
    fo.vars.update({"CMDACTIVE": 0, "OSMODE": 3})
    fe["h566-op-giuak98"] = lambda *args: None
    fo.points = [[50.0, 0.0]]
    fo.corners = [[550.0, 200.0]]
    fe["gui-op"]("giuak98")
    assert [cmd[:2] for cmd in fo.commands] == [
        ["_.ZOOM", "_W"], ["_.ZOOM", "_P"]], fo.commands
    assert fo.vars["OSMODE"] == 3, fo.vars["OSMODE"]

    # ---- Bulk zone: union resolves the same identities as separate scans. ----
    # The station-X slack used to come from the closest pair of EVERY guide in
    # the zone, so one unrelated near-duplicate guide anywhere in a large scan
    # could shrink the slack below other sections' residual and silently drop
    # them. Each station must be measured on its own row. Synthetic evidence.
    def bulk_site(reverse=False):
        d = Drawing()
        items = [
            # Live sample pair: aligned label and guide, so cpg-off measures 0.
            ("s0", "TEXT", "LYTRINH", (999.4, 98.0, 1000.6, 100.0),
             "Km35+0.00", 1000.0),
            ("g0", "LINE", "DONG", (1000.0, 0.0, 1000.0, 50.0), None, None),
        ]
        # Stacked rows share the same guide X. Labels sit 0.4 off their guide,
        # ordinary drafted placement, except the one exact row.
        for tag, y, lx, far, km in (("a", 100.0, 200.4, 500.0, "Km35+1.00"),
                                    ("b", 400.0, 200.4, 520.0, "Km35+2.00"),
                                    ("x", 1000.0, 200.0, 540.0, "Km35+3.00")):
            items += [
                ("s" + tag, "TEXT", "LYTRINH", (lx - 0.6, y - 2.0, lx + 0.6, y),
                 km, lx),
                ("g" + tag, "LINE", "DONG", (200.0, y - 50.0, 200.0, y - 10.0),
                 None, None),
                ("f" + tag, "LINE", "DONG", (far, y - 50.0, far, y - 10.0),
                 None, None),
                ("k" + tag, "TEXT", "TEXTK", (199.4, y + 298.0, 200.6, y + 300.0),
                 "TK " + tag, 200.0),
            ]
        # One row with two stations: the second station's only in-slack guide
        # has a wrong TK distance, so it is skipped and the measured guide is
        # copied once for the first station.
        y = 700.0
        items += [
            ("se", "TEXT", "LYTRINH", (199.8, y - 2.0, 201.0, y),
             "Km35+4.00", 200.4),
            ("ge", "LINE", "DONG", (200.0, y - 50.0, 200.0, y - 10.0), None, None),
            ("ke", "TEXT", "TEXTK", (199.4, y + 298.0, 200.6, y + 300.0),
             "TK e", 200.0),
            ("sd", "TEXT", "LYTRINH", (207.4, y - 2.0, 208.6, y),
             "Km35+5.00", 208.0),
            ("gd", "LINE", "DONG", (210.0, y - 50.0, 210.0, y - 10.0), None, None),
            ("fd", "LINE", "DONG", (560.0, y - 50.0, 560.0, y - 10.0), None, None),
            # No TK label for x=210: the measured TK distance must reject it.
        ]
        # Unlabelled near pair in its own row: the bulk-only slack killer.
        y = 1300.0
        items += [
            ("p1", "LINE", "DONG", (200.0, y - 50.0, 200.0, y - 10.0), None, None),
            ("p2", "LINE", "DONG", (200.7, y - 50.0, 200.7, y - 10.0), None, None),
        ]
        if reverse:
            items = items[::-1]
        for name, typ, lay, box, text, lx in items:
            d.add(name, typ, lay, box, text=text, text_x=lx)
        return d

    bulk_box = [[190.0, 0.0], [600.0, 1400.0]]
    bulk_rows = [
        ("sa", "ga", "fa", "ka"),
        ("sb", "gb", "fb", "kb"),
        ("se", "ge", "ke", "sd", "gd", "fd"),
        ("sx", "gx", "fx", "kx"),
    ]

    def bulk_resolve(d, zones):
        h, e, _ = drawing_host(d)
        e.update({
            "*gui-from*": True,
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*gui-rows*": [("Lý trình", Ename("s0")), ("Dóng TK", Ename("g0"))],
            "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 50.0,
        })
        found = []
        for zone in zones:
            e["*gui-zone*"] = [Ename(name) for name in zone]
            rows = ev.invoke("cp-st-dongs", [bulk_box, ["LYTRINH"], ["DONG"]],
                             e, h) or []
            found += [(row[0][0], row[0][1], str(row[1])) for row in rows]
        return sorted(found)

    bsite = bulk_site()
    sep_rows = bulk_resolve(bsite, bulk_rows)
    union_rows = bulk_resolve(bsite, [list(bsite.ents)])
    assert union_rows == sep_rows, (union_rows, sep_rows)
    assert [row[0] for row in union_rows] == [200.0] * 4, union_rows

    rsite = bulk_site(reverse=True)
    rev_union = bulk_resolve(rsite, [list(rsite.ents)])
    rev_sep = bulk_resolve(rsite, bulk_rows)
    assert rev_union == rev_sep == union_rows, (rev_union, rev_sep, union_rows)

    # The real GUI command registers exactly those four measured guides, once
    # each, and touches no source entity.
    gsite = bulk_site()
    gnames = list(gsite.ents)
    gbefore = frozen(gsite, gnames)
    gh3, ge3, go3 = drawing_host(gsite)
    gh3.pop("cp-cmd")
    gstreams = []
    ge3["cp-cmd"] = native_cmd(go3, gsite, gstreams)
    go3.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                     "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER"})
    ge3.update({
        "*gui-from*": True,
        "*gui-win*": bulk_box,
        "*gui-zone*": [Ename(name) for name in gnames],
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                      ("Text TK", "TEXTK")],
        "*gui-rows*": [("Lý trình", Ename("s0")), ("Dóng TK", Ename("g0"))],
        "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 50.0,
    })
    gh3["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    ge3["*cpdg-rad*"] = ge3.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
    run_body("h566-op-giuak98", ge3, gh3)
    assert len(go3.created) == 12, (
        [(n, [p for p in gsite.ents[n]["pairs"] if p[0] == 1000])
         for n in go3.created], go3.notes)
    bulk_solids = [gsite.ents[name] for name in go3.created
                   if gsite.ents[name]["typ"] == "SOLID"]
    bulk_made = sorted(
        (round((ent["box"][0] + ent["box"][2]) / 2, 6),
         round((ent["box"][1] + ent["box"][3]) / 2, 6))
        for ent in bulk_solids
    )
    assert bulk_made == sorted(
        [(200.0, 50.0), (200.0, 90.0), (200.0, 350.0), (200.0, 390.0),
         (200.0, 650.0), (200.0, 690.0), (200.0, 950.0), (200.0, 990.0)]
    ), (bulk_made, go3.notes)
    assert frozen(gsite, gnames) == gbefore, "a bulk run modified a source entity"

    # ---- Many sections: database calls and geometry reads scale linearly.
    # ssget "X" can include hidden layers. Avoid repeating database selections
    # and COM geometry reads per section; these counters do not measure the
    # selection engine's internal work or total native runtime.
    def many_sections(count, hidden=0):
        site = Drawing()
        for index in range(count):
            x = 100.0 + index * 1000.0
            site.add(f"ms{index}", "TEXT", "LYTRINH",
                     (x - 0.6, 98.0, x + 0.6, 100.0),
                     text=f"Km35+{index}.00", text_x=x)
            site.add(f"mg{index}", "LINE", "DONG", (x, 0.0, x, 90.0))
            site.add(f"mk{index}", "TEXT", "TEXTK",
                     (x - 0.6, 45.0, x + 0.6, 47.0), text="TK", text_x=x)
            site.add(f"ma{index}", "LWPOLYLINE", "KL",
                     (x - 5.0, 60.0, x + 5.0, 70.0), closed=True, area=100.0)
        for index in range(hidden):
            # Foreign off-layer work must not trigger detailed geometry reads;
            # native ssget traversal overhead is outside these host counters.
            site.add(f"mh{index}", "LINE", "OLDWORK",
                     (10.0 + index * 3.0, 500.0, 12.0 + index * 3.0, 501.0))
        if hidden:
            site.lay_state["OLDWORK"] = "off"
        return site

    def register_ops(site, count):
        zone = [name for name in site.ents if site.ents[name]["lay"] != "OLDWORK"]
        host_helpers, host_env, host_out = drawing_host(site)
        host_helpers.pop("cp-cmd")
        host_env["cp-cmd"] = native_cmd(host_out, site, [])
        host_out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0,
                              "CMDECHO": 1, "TRIMEXTENDMODE": 0,
                              "CECOLOR": "BYLAYER", "MILLISECS": 1000})
        host_env.update({
            "*gui-from*": True,
            "*gui-win*": [[50.0, -50.0], [100.0 + count * 1000.0, 200.0]],
            "*gui-zone*": [Ename(name) for name in zone],
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*gui-rows*": [("Lý trình", Ename("ms0")), ("Dóng TK", Ename("mg0")),
                           ("Text TK", Ename("mk0"))],
            "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 50.0,
        })
        ops = host_ops(host_env, host_helpers)
        host_helpers["h566-op-giuak98"] = ev.read_form(
            without_defun(body("h566-op-giuak98"), "*error*"))
        host_env["*cpdg-rad*"] = host_env.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
        run_body("h566-op-giuak98", host_env, host_helpers)
        assert len(host_out.created) == 3 * count, (len(host_out.created), host_out.notes)
        for label in ("bat-dau-dang-ky [doc-it-lap]", "doc-mau-va-hieu-chuan",
                      "ghep-ly-trinh-dong-TextTK", "[loc-hop-do-thuc]", "[chi-muc-zone]",
                      "doc-hop-dong-goc", "doc-truc-dong-goc",
                      "doc-ly-trinh-va-TextTK", "ghep-bang-chung-thuan",
                      "doc-marker-cu",
                      "tao-cham-va-vong-tron", "dong-Undo-va-tra-cai-dat", "tong-dang-ky"):
            assert any(label in str(note) for note in host_out.notes), (label, host_out.notes)
        return ops

    def registered_ops(site):
        register_guides(site, ["LYTRINH"], ["DONG"])
        host_helpers, host_env, host_out = drawing_host(site)
        host_env.update({"*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0,
                         "*cpdg-rad*": 50.0,
                         "*gui-lay*": [("Lý trình", "LYTRINH"),
                                       ("Dóng TK", "DONG"),
                                       ("Text TK", "TEXTK")]})
        ops = host_ops(host_env, host_helpers)
        ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], host_env, host_helpers)
        ops["getxdata"] = sum(api == "GetXData" for api, _ in host_out.com_reads)
        return ops

    half = register_ops(many_sections(6), 6)
    whole = register_ops(many_sections(12), 12)
    # One marker index and one zone read per command: no ssget "X" per section.
    assert whole["ssget_x"] <= 5, whole
    assert whole["entget"] == half["entget"] == 0, (half, whole)
    assert whole["bbox"] <= 12 * 12, whole
    assert 0 < whole["activex"] < 2.5 * half["activex"], (half, whole)
    assert whole["visibility"] <= 2 * 16 * 12, whole
    assert whole["visibility"] < 2.5 * half["visibility"], (half, whole)
    assert whole["bbox"] < 2.5 * half["bbox"], (half, whole)
    # Foreign hidden objects add no Lisp reads in this layer-filtered stub.
    assert register_ops(many_sections(12, hidden=400), 12) == whole
    # The batch index is not an append log: a repeat replaces each key's set.
    twice = many_sections(12)
    register_ops(twice, 12)
    register_ops(twice, 12)
    live = [name for name, ent in twice.ents.items()
            if any(pair and pair[0] == -3 for pair in ent["pairs"])]
    assert len(live) == 3 * 12, len(live)

    half_rows = registered_ops(many_sections(6))
    whole_rows = registered_ops(many_sections(12))
    assert whole_rows["ssget_x"] == half_rows["ssget_x"] == 1, (half_rows, whole_rows)
    assert whole_rows["entget"] == half_rows["entget"] == 0, (half_rows, whole_rows)
    assert half_rows["getxdata"] == 3 * 6 and whole_rows["getxdata"] == 3 * 12, \
        (half_rows, whole_rows)
    # A registered reader never measures source geometry: no bbox read at all.
    assert whole_rows["bbox"] == half_rows["bbox"] == 0, (half_rows, whole_rows)
    assert whole_rows["ssmemb"] == 0, whole_rows

    # ---- Draw TK guide: persisted metadata only, repeat-safe, no source reads.
    dsite = Drawing()
    dsite.add("s1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
    dsite.add("s2", "TEXT", "LYTRINH", (299.4, 398.0, 300.6, 400.0),
              text="Km35+1.00", text_x=300.0)
    dsite.add("g1", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
    dsite.add("g2", "LINE", "DONG", (300.0, 350.0, 300.0, 400.0))
    add_tk_sample(dsite, "g1")
    add_tk_sample(dsite, "g2")

    def draw_tk(drawing, zone):
        helpers, env, out = drawing_host(drawing)
        ops = host_ops(env, helpers)
        helpers.pop("cp-cmd")
        env["cp-cmd"] = native_cmd(out, drawing, [])
        out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0,
                         "CMDECHO": 1, "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER"})
        env.update({
            "*gui-from*": True,
            "*gui-win*": [[50.0, -50.0], [400.0, 450.0]],
            "*gui-zone*": [Ename(name) for name in zone],
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 50.0,
        })
        helpers["h566-op-dongtk"] = ev.read_form(
            without_defun(body("h566-op-dongtk"), "*error*"))
        run_body("h566-op-dongtk", env, helpers)
        out.host_ops = ops
        return out

    def line_pt(pairs, code):
        pair = next(p for p in pairs if p and p[0] == code)
        pt = pair[1] if isinstance(pair[1], (list, tuple)) else pair[1:4]
        return tuple(round(v, 6) for v in pt[:2])

    def guide_lines(drawing):
        return sorted(
            (ent["lay"], line_pt(ent["pairs"], 10), line_pt(ent["pairs"], 11))
            for ent in drawing.ents.values()
            if ent["typ"] == "LINE"
            and any(p and p[0] == -3 and p[1][0] == "H566REG"
                    and p[1][1][1] == "V2" for p in ent["pairs"]))

    assert register_guide(dsite, "g1", "s1") and register_guide(dsite, "g2", "s2")
    dsource = frozen(dsite, ["s1", "s2", "g1", "g2"])
    dout = draw_tk(dsite, list(dsite.ents))
    assert guide_lines(dsite) == [
        ("H566_dongtk", (100.0, 50.0), (100.0, 0.0)),
        ("H566_dongtk", (300.0, 400.0), (300.0, 350.0))], guide_lines(dsite)
    assert frozen(dsite, ["s1", "s2", "g1", "g2"]) == dsource

    # A repeat replaces each key's owned GUIDE instead of duplicating it.
    draw_tk(dsite, list(dsite.ents))
    assert len(guide_lines(dsite)) == 2, guide_lines(dsite)

    # The source guides are gone: Draw still reads only persisted markers.
    dsite.ents.pop("g1")
    dsite.ents.pop("g2")
    dout3 = draw_tk(dsite, list(dsite.ents))
    assert len(guide_lines(dsite)) == 2, (dout3.created, dout3.notes)

    # A lone dot is not a pair: it draws nothing and says so.
    dmh, dme, _ = drawing_host(dsite)
    dmarks = ev.invoke("cp-reg-marks", [], dme, dmh)
    tdot = next(str(mark[2]) for mark in dmarks if mark[1] == "TOP")
    dsite.ents.pop(tdot)
    dout4 = draw_tk(dsite, list(dsite.ents))
    assert len(guide_lines(dsite)) == 2, (dout4.created, dout4.notes)
    assert any("thiếu cặp" in str(note) for note in dout4.notes), dout4.notes

    # ---- Legacy copies, unmarked entities and duplicated roles are refused. ----
    msite = Drawing()
    msite.add("s1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
    msite.add("g1", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
    add_tk_sample(msite, "g1")
    assert register_guide(msite, "g1", "s1")
    # A legacy TK-only copy and an unmarked H566 line carry no V2 payload.
    msite.add("legacy", "LINE", "H566_DONG", (100.0, 0.0, 100.0, 50.0))
    msite.ents["legacy"]["pairs"].append(
        (-3, ["H566REG", (1000, "TK"), (1000, "OLD")]))
    msite.add("plain", "LINE", "H566_DONG", (100.0, 0.0, 100.0, 50.0))
    mout = draw_tk(msite, list(msite.ents))
    assert guide_lines(msite) == [
        ("H566_dongtk", (100.0, 50.0), (100.0, 0.0))], guide_lines(msite)
    before_dup = guide_lines(msite)
    # A second TOP dot for the same key invalidates that key, nothing else.
    mh, me_, _ = drawing_host(msite)
    mmarks = ev.invoke("cp-reg-marks", [], me_, mh)
    top = next(str(mark[2]) for mark in mmarks if mark[1] == "TOP")
    msite.ents["duptop"] = dict(msite.ents[top])
    msite.ents["duptop"]["pairs"] = list(msite.ents[top]["pairs"])
    mout2 = draw_tk(msite, list(msite.ents))
    assert mout2.created == [], (mout2.created, mout2.notes)
    assert guide_lines(msite) == before_dup, guide_lines(msite)
    assert any("thiếu cặp" in str(note) for note in mout2.notes), mout2.notes

    # Re-registering a changed source replaces its markers and retires the
    # stale owned GUIDE; the next Draw uses the new endpoints.
    usite = Drawing()
    usite.add("s1", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
              text="Km35+0.00", text_x=100.0)
    usite.add("g1", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
    add_tk_sample(usite, "g1")
    assert register_guide(usite, "g1", "s1")
    uh, ue, _ = drawing_host(usite)
    umarks = ev.invoke("cp-reg-marks", [], ue, uh)
    assert len(umarks) == 3 and all(mark[5] == "DONG" for mark in umarks)
    old_markers = [str(mark[2]) for mark in umarks]
    assert {usite.ents[name]["lay"] for name in old_markers} == {"H566_lytrinh", "H566_vongtron"}
    # Previously saved V2 markers still draw and are retired on re-registration.
    for name in old_markers:
        if usite.ents[name]["typ"] == "CIRCLE":
            usite.ents[name]["typ"] = "TEXT"
            usite.ents[name]["pairs"] = [(0, "TEXT") if p[0] == 0 else p for p in usite.ents[name]["pairs"]]
            usite.ents[name]["pairs"].append((1, "H566"))
        usite.ents[name]["lay"] = "H566_DONG"
        usite.ents[name]["pairs"] = [
            (8, "H566_DONG") if pair[0] == 8 else pair
            for pair in usite.ents[name]["pairs"]]
    draw_tk(usite, list(usite.ents))
    assert len(guide_lines(usite)) == 1, guide_lines(usite)
    usite.ents["g1"]["pairs"] = [
        (10, [100.0, 10.0, 0.0]) if pair[0] == 10 else
        (11, [100.0, 60.0, 0.0]) if pair[0] == 11 else pair
        for pair in usite.ents["g1"]["pairs"]]
    usite.ents["g1"]["box"] = (100.0, 10.0, 100.0, 60.0)
    assert register_guide(usite, "g1", "s1")
    assert guide_lines(usite) == [], "re-register must retire the stale GUIDE"
    assert all(name not in usite.ents for name in old_markers)
    uh, ue, _ = drawing_host(usite)
    umarks = ev.invoke("cp-reg-marks", [], ue, uh)
    assert len(umarks) == 3 and all(mark[5] == "DONG" for mark in umarks)
    assert {usite.ents[str(mark[2])]["lay"] for mark in umarks} == {"H566_lytrinh", "H566_vongtron"}
    draw_tk(usite, list(usite.ents))
    assert guide_lines(usite) == [
        ("H566_dongtk", (100.0, 60.0), (100.0, 10.0))], guide_lines(usite)

    # ---- One marker scan per Draw TK, including empty/legacy-only drawings. ----
    for legacy_only in (False, True):
        unregistered = Drawing()
        if legacy_only:
            unregistered.add("legacy", "LINE", "H566_DONG", (100.0, 0.0, 100.0, 50.0))
            unregistered.ents["legacy"]["pairs"].append(
                (-3, ["H566REG", (1000, "TK"), (1000, "OLD")]))
        empty_draw = draw_tk(unregistered, list(unregistered.ents))
        assert empty_draw.created == [], empty_draw.created
        assert empty_draw.host_ops["ssget_x"] == 1, empty_draw.host_ops
        assert empty_draw.host_ops["entget"] == 0, empty_draw.host_ops
        assert sum(api == "GetXData" for api, _ in empty_draw.com_reads) == int(legacy_only)

    # Both pair validation and GUIDE ownership reuse the same decoded index.
    mksite = Drawing()
    for index in range(12):
        x = 100.0 + index * 200.0
        mksite.add(f"ks{index}", "TEXT", "LYTRINH",
                   (x - 0.6, 98.0, x + 0.6, 100.0),
                   text=f"Km35+{index}.00", text_x=x)
        mksite.add(f"kg{index}", "LINE", "DONG", (x, 0.0, x, 90.0))
        add_tk_sample(mksite, f"kg{index}")
    assert all(register_guide(mksite, f"kg{index}", f"ks{index}")
               for index in range(12))
    # Foreign-layer entities with H566REG XDATA must be filtered before reading,
    # not decoded and then rejected by the marker-layer identity check.
    marker = next(ent for ent in mksite.ents.values() if ent["typ"] == "SOLID")
    xdata = next(pair for pair in marker["pairs"] if pair[0] == -3)
    for index in range(20):
        name = f"foreign{index}"
        mksite.add(name, "SOLID", "FOREIGN", marker["box"])
        mksite.ents[name]["pairs"].append(copy.deepcopy(xdata))
    mkscan = draw_tk(mksite, list(mksite.ents))
    assert len(guide_lines(mksite)) == 12, guide_lines(mksite)
    assert mkscan.host_ops["ssget_x"] == 1, mkscan.host_ops
    # Three GetXData marker reads per section; entget is only for same-space guards.
    assert sum(api == "GetXData" for api, _ in mkscan.com_reads) == 3 * 12
    assert mkscan.host_ops["entget"] <= 2 * 12 + 6, mkscan.host_ops

    # ---- Same-Y columns: a remote tight pair must not tighten this column. ----
    # The row circle only tests Y, so every column at the station's Y entered
    # the row set. A tight pair at X=800/800.7 in row a's Y then shrank the
    # row-wide minimum spacing and removed the eligible X=200 station, even
    # though those guides are far from the measured target. The slack is now
    # per candidate: half the distance to that candidate's nearest different X.
    def wide_site(reverse=False):
        d = Drawing()
        items = [
            ("s0", "TEXT", "LYTRINH", (1999.4, 98.0, 2000.6, 100.0),
             "Km35+0.00", 2000.0),
            ("g0", "LINE", "DONG", (2000.0, 0.0, 2000.0, 50.0), None, None),
        ]
        for tag, y, gx, far, km in (("a", 100.0, 200.0, 500.0, "Km35+1.00"),
                                    ("b", 400.0, 200.0, 520.0, "Km35+2.00"),
                                    ("c", 700.0, 300.0, 620.0, "Km35+3.00")):
            lx = gx + 0.4
            items += [
                ("s" + tag, "TEXT", "LYTRINH", (lx - 0.6, y - 2.0, lx + 0.6, y),
                 km, lx),
                ("g" + tag, "LINE", "DONG", (gx, y - 50.0, gx, y - 10.0),
                 None, None),
                ("f" + tag, "LINE", "DONG", (far, y - 50.0, far, y - 10.0),
                 None, None),
                ("k" + tag, "TEXT", "TEXTK", (gx - 0.6, y + 298.0, gx + 0.6, y + 300.0),
                 "TK " + tag, gx),
            ]
        # Unlabelled tight pairs sharing row a's and row c's Y, in other columns.
        items += [
            ("wa", "LINE", "DONG", (800.0, 50.0, 800.0, 90.0), None, None),
            ("wb", "LINE", "DONG", (800.7, 50.0, 800.7, 90.0), None, None),
            ("wc", "LINE", "DONG", (900.0, 650.0, 900.0, 690.0), None, None),
            ("wd", "LINE", "DONG", (900.7, 650.0, 900.7, 690.0), None, None),
        ]
        if reverse:
            items = items[::-1]
        for name, typ, lay, box, text, lx in items:
            d.add(name, typ, lay, box, text=text, text_x=lx)
        return d

    wide_cells = [
        ("sa", "ga", "fa", "ka"),
        ("sb", "gb", "fb", "kb"),
        ("sc", "gc", "fc", "kc"),
    ]
    wsite = wide_site()
    wsep = bulk_resolve(wsite, wide_cells)
    wunion = bulk_resolve(wsite, [list(wsite.ents)])
    assert wunion == wsep, (wunion, wsep)
    assert [row[0] for row in wunion] == [200.0, 200.0, 300.0], wunion
    rwide = wide_site(reverse=True)
    assert bulk_resolve(rwide, [list(rwide.ents)]) == \
        bulk_resolve(rwide, wide_cells) == wunion

    wg = wide_site()
    wgnames = list(wg.ents)
    wgbefore = frozen(wg, wgnames)
    wgh, wge, wgo = drawing_host(wg)
    wgh.pop("cp-cmd")
    wge["cp-cmd"] = native_cmd(wgo, wg, [])
    wgo.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                     "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER"})
    wge.update({
        "*gui-from*": True,
        "*gui-win*": bulk_box,
        "*gui-zone*": [Ename(name) for name in wgnames],
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                      ("Text TK", "TEXTK")],
        "*gui-rows*": [("Lý trình", Ename("s0")), ("Dóng TK", Ename("g0"))],
        "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 50.0,
    })
    wgh["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    wge["*cpdg-rad*"] = wge.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
    run_body("h566-op-giuak98", wge, wgh)
    assert len(wgo.created) == 9, (wgo.created, wgo.notes)
    wmade = sorted(
        (round((wg.ents[name]["box"][0] + wg.ents[name]["box"][2]) / 2, 6),
         round((wg.ents[name]["box"][1] + wg.ents[name]["box"][3]) / 2, 6))
        for name in wgo.created if wg.ents[name]["typ"] == "SOLID")
    assert wmade == [(200.0, 50.0), (200.0, 90.0), (200.0, 350.0),
                     (200.0, 390.0), (300.0, 650.0), (300.0, 690.0)], (
        wmade, wgo.notes)
    assert frozen(wg, wgnames) == wgbefore

    # ---- Visibility model: the old bare capture vs the shared capture. ----
    # The host stub has no display. This bounded wrapper adds the single rule
    # that matters: a Crossing selection sees only `onscreen` names until a
    # window zoom runs. It is a synthetic model of the documented native
    # behaviour, not evidence of acceptance on any DWG.
    def view_ssget(base, out, onscreen):
        def call(mode, *args):
            got = base(mode, *args)
            if mode != "C":
                return got
            zoomed = any(str(cmd[0]).upper() == "_.ZOOM" and
                         str(cmd[1]).upper() == "_W" for cmd in out.commands)
            if zoomed:
                return got
            kept = [name for name in (got or []) if name in onscreen]
            return kept or None
        return call

    onscreen = {"sa", "ga", "fa", "ka"}
    # Control: what the old bare gui-op captured for the same corners, fed to
    # the real command unchanged.
    bare_site = wide_site()
    bh, be, bo = drawing_host(bare_site)
    bare_zone = be["ssget"]("C", [190.0, 0.0], [1000.0, 800.0]) or []
    bare_zone = [name for name in bare_zone if name in onscreen]
    assert bare_zone, bare_zone
    bh.pop("cp-cmd")
    be["cp-cmd"] = native_cmd(bo, bare_site, [])
    bo.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                    "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER"})
    be.update({
        "*gui-from*": True,
        "*gui-win*": bulk_box,
        "*gui-zone*": [Ename(name) for name in bare_zone],
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                      ("Text TK", "TEXTK")],
        "*gui-rows*": [("Lý trình", Ename("s0")), ("Dóng TK", Ename("g0"))],
        "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 50.0,
    })
    bh["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    be["*cpdg-rad*"] = be.get("*cpdg-rad*") or 3.125  # Accepted fixture input.
    run_body("h566-op-giuak98", be, bh)
    assert len(bo.created) == 3, (bo.created, bo.notes)

    # Full path: the real gui-op captures through the same visibility model;
    # the zoom it performs first is what makes every section visible.
    full_site = wide_site()
    fh2, fe2, fo2 = drawing_host(full_site)
    fe2["ssget"] = view_ssget(fe2["ssget"], fo2, onscreen)
    fh2.pop("cp-cmd")
    fe2["cp-cmd"] = native_cmd(fo2, full_site, [])
    fo2.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                     "TRIMEXTENDMODE": 0, "CECOLOR": "BYLAYER",
                     "VIEWSIZE": 100.0, "VIEWMODE": 0, "TILEMODE": 1,
                     "CVPORT": 2, "VIEWCTR": [500.0, 400.0]})
    fe2.update({
        "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                      ("Text TK", "TEXTK")],
        "*gui-rows*": [("Lý trình", Ename("s0")), ("Dóng TK", Ename("g0"))],
        "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 50.0,
    })
    fh2["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
    fo2.points = [[190.0, 0.0]]
    # The zone must reach the TK annotations too: a TK label is a reference
    # anchor, so it may sit outside a station circle, but it still has to be in
    # the captured zone to be evidence for that row.
    fo2.corners = [[1000.0, 1100.0]]
    fe2["gui-op"]("giuak98")
    assert len(fo2.created) == 9, (fo2.created, fo2.notes)

    # ---- Capture failures refuse the operation and clean up. ----
    # A zoom that errors must not hand back a partial zone, and it must restore
    # the object snap mode a failing zoom may already have cleared.
    zoomh, zoome, zoomo = drawing_host(wide_site())
    zoomh.pop("cp-zoom-box")
    zoom_calls = []
    ssget_calls = []

    def zoom_boom(*args):
        zoomo.vars["OSMODE"] = 0
        zoomo.commands.append(["_.ZOOM", "_W"])
        zoom_calls.append(args)
        raise RuntimeError("zoom failed after moving the view")

    base_ssget = zoome["ssget"]
    zoome["cp-zoom-box"] = zoom_boom
    zoome["ssget"] = lambda mode, *args: (
        ssget_calls.append(mode), base_ssget(mode, *args))[1]
    zoome["h566-op-giuak98"] = lambda *args: zoom_calls.append(args)
    zoomo.vars.update({"CMDACTIVE": 0, "OSMODE": 5, "VIEWSIZE": 100.0,
                       "VIEWMODE": 0, "TILEMODE": 1, "CVPORT": 2,
                       "VIEWCTR": [500.0, 400.0]})
    zoomo.points = [[190.0, 0.0]]
    zoomo.corners = [[1000.0, 800.0]]
    zoome["gui-op"]("giuak98")
    assert len(zoom_calls) == 1 and ssget_calls == [], (zoom_calls, ssget_calls)
    assert zoomo.vars["OSMODE"] == 5, zoomo.vars["OSMODE"]
    assert not zoomo.created, zoomo.created
    assert [cmd[:2] for cmd in zoomo.commands] == [
        ["_.ZOOM", "_W"], ["_.ZOOM", "_C"]], zoomo.commands
    assert any("màn hình" in str(note) for note in zoomo.notes), zoomo.notes

    # A native zoom may return nil after moving the view too. Restore a valid
    # snapshot even then, but never capture or dispatch an unconfirmed zone.
    nh, ne, no = drawing_host(wide_site())
    nh.pop("cp-zoom-box")
    nil_calls = []

    def zoom_nil(*_args):
        no.vars["OSMODE"] = 0
        no.commands.append(["_.ZOOM", "_W"])
        return None

    ne["cp-zoom-box"] = zoom_nil
    ne["ssget"] = lambda *args: nil_calls.append(("ssget", args))
    ne["h566-op-giuak98"] = lambda *args: nil_calls.append(("dispatch", args))
    no.vars.update({"CMDACTIVE": 0, "OSMODE": 5, "VIEWSIZE": 100.0,
                    "VIEWMODE": 0, "TILEMODE": 1, "CVPORT": 2,
                    "VIEWCTR": [500.0, 400.0]})
    no.points = [[190.0, 0.0]]
    no.corners = [[1000.0, 800.0]]
    ne["gui-op"]("giuak98")
    assert nil_calls == [] and not no.created, (nil_calls, no.created)
    assert [cmd[:2] for cmd in no.commands] == [
        ["_.ZOOM", "_W"], ["_.ZOOM", "_C"]], no.commands
    assert no.vars["OSMODE"] == 5, no.vars["OSMODE"]

    # A selection exception after a confirmed zoom still restores the view and
    # the object snap mode, and dispatches nothing.
    sigh, sige, sigo = drawing_host(wide_site())
    sige["ssget"] = lambda mode, *args: (_ for _ in ()).throw(
        RuntimeError("selection failed"))
    dispatched = []
    sige["h566-op-giuak98"] = lambda *args: dispatched.append(args)
    sigo.vars.update({"CMDACTIVE": 0, "OSMODE": 5, "VIEWSIZE": 100.0,
                      "VIEWMODE": 0, "TILEMODE": 1, "CVPORT": 2,
                      "VIEWCTR": [500.0, 400.0]})
    sigo.points = [[190.0, 0.0]]
    sigo.corners = [[1000.0, 800.0]]
    sige["gui-op"]("giuak98")
    assert dispatched == [], dispatched
    assert [cmd[:2] for cmd in sigo.commands] == [
        ["_.ZOOM", "_W"], ["_.ZOOM", "_C"]], sigo.commands
    assert sigo.vars["OSMODE"] == 5, sigo.vars["OSMODE"]
    assert any("màn hình" in str(note) for note in sigo.notes), sigo.notes

    success_message = (
        "PASS: real LT/CPDGX defuns with host stubs: independent signed/zero Text TK"
        " offsets, same-X sections, exact zone membership AND radius (including CPDG"
        " wall sets), scoped-zone unwind, native nil-selection refusal, the shared capture"
        " zooming the same crossing window into view and restoring it; signed/zero station offsets,"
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
        " output; a bulk zone resolves the same guide identities as separate scans,"
        " in either entity order, through both the resolver and GUI GIUAK98, even"
        " with a same-Y tight pair in another column; Vẽ dóng TK draws only from"
        " persisted markers on H566_dongtk with the original source-layer"
        " provenance, repeats replace each key's line, a changed re-registration"
        " retires its stale line, hidden sources"
        " still draw, and lone/duplicated/legacy markers are refused; a zoom or"
        " selection failure refuses the operation and restores the view and object"
        " snap mode"
    )
    # ---- Section isolation: a guide axis must not span other lý trình rows. ----
    # A column of stacked sections is often drafted with one long alignment line
    # at the station X. Copying that source whole for every station draws a TK
    # guide through every label in the column. Each emitted copy is now cut to
    # its station's positive-radius band, and Extend may only use pre-existing
    # zone curves inside that same circle.
    def iso_site(reverse=False):
        d = Drawing()
        items = []
        rows = [100.0 + 300.0 * index for index in range(6)]
        for index, y in enumerate(rows):
            items += [
                (f"is{index}", "TEXT", "LYTRINH", (99.4, y - 2.0, 100.6, y),
                 f"Km35+{index}.00", 100.0),
                (f"ik{index}", "TEXT", "TEXTK", (99.4, y + 8.0, 100.6, y + 10.0),
                 f"TK {index}", 100.0),
            ]
        # One guide axis spans the whole stacked column.
        items.append(("iaxis", "LINE", "DONG", (100.0, 0.0, 100.0, 1800.0)))
        # A same-Y row of three independent sections with their own short guides.
        for index, gx in enumerate((300.0, 500.0, 700.0)):
            items += [
                (f"js{index}", "TEXT", "LYTRINH",
                 (gx - 0.6, 1998.0, gx + 0.6, 2000.0),
                 f"Km35+{index + 6}.00", gx),
                (f"jk{index}", "TEXT", "TEXTK",
                 (gx - 0.6, 1948.0, gx + 0.6, 1950.0),
                 f"TK {index + 6}", gx),
                (f"jg{index}", "LINE", "DONG", (gx, 1945.0, gx, 1985.0)),
            ]
        # Section curves on another layer: a local foot for js0, a far foot
        # below the column (outside every station circle) and a top edge.
        items += [
            ("jfoot", "LINE", "SECTION", (250.0, 1942.0, 350.0, 1942.0)),
            # Row 0 has a local edge *above* its chosen pick and a much nearer
            # edge outside its circle below it: only a station-local boundary
            # set keeps the lower end at the band edge.
            ("ifoot", "LINE", "SECTION", (60.0, 150.0, 140.0, 150.0)),
            ("ibot", "LINE", "SECTION", (60.0, 20.0, 140.0, 20.0)),
            ("itop", "LINE", "SECTION", (60.0, 1680.0, 140.0, 1680.0)),
            # Its box meets row 0's circle, but its crossing at x=100 is y=20,
            # outside that row's band. Box overlap alone is not a safe edge.
            ("iwander", "LINE", "SECTION", (100.0, 20.0, 140.0, 150.0)),
            # Finite edge inside js1's band, but its infinite extrapolation
            # hits x=500 at y=1900. GUI Extend must disable EDGEMODE=1.
            ("jfinite", "LINE", "SECTION", (510.0, 1940.0, 520.0, 1980.0)),
            # A nearer edge that is NOT in the captured zone.
            ("iout", "LINE", "SECTION", (60.0, -900.0, 140.0, -900.0)),
        ]
        if reverse:
            items = items[::-1]
        for item in items:
            name, typ, lay, box = item[:4]
            text = item[4] if len(item) > 4 else None
            lx = item[5] if len(item) > 5 else None
            d.add(name, typ, lay, box, text=text, text_x=lx)
        return d, rows

    class NativeSelection:
        """A native PICKSET is opaque, not an AutoLISP list for foreach."""

        def __init__(self, names):
            self.names = list(names)

    def iso_run(site, zone, rad=60.0, fail_text=False):
        h, e, o = drawing_host(site)

        def members(ss):
            return ss.names if isinstance(ss, NativeSelection) else ss

        e["sslength"] = lambda ss: len(members(ss))
        e["ssname"] = lambda ss, i: Ename(members(ss)[int(i)])
        e["ssmemb"] = lambda name, ss: name if name in members(ss) else None
        for method in ("vla-put-coordinates", "vla-setbulge", "vla-put-layer", "vla-put-color"):
            setter = e[method]

            def change_copy(name, *args, _setter=setter):
                assert str(name) in o.created, "attempt to modify a source instead of a copy"
                return _setter(name, *args)

            e[method] = change_copy

        def delete_copy(name):
            assert str(name) in o.created, "attempt to delete a source"
            site.ents.pop(name)
            o.created.remove(str(name))
            return name

        e["entdel"] = delete_copy
        if fail_text:
            base_make = e["entmake"]

            def fail_tags(pairs):
                if any(pair and pair[0] == 0 and pair[1] == "CIRCLE"
                       for pair in pairs):
                    return None
                return base_make(pairs)

            e["entmake"] = fail_tags
        streams = []
        h.pop("cp-cmd")
        e["cp-cmd"] = extend_cmd(o, site, streams)
        o.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0, "CMDECHO": 1,
                       "TRIMEXTENDMODE": 0, "EDGEMODE": 1, "CECOLOR": "BYLAYER"})
        e.update({
            "*gui-from*": True,
            "*gui-win*": [[50.0, -50.0], [800.0, 2100.0]],
            "*gui-zone*": NativeSelection(Ename(name) for name in zone),
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": rad,
        })
        h["h566-op-giuak98"] = ev.read_form(without_defun(body("h566-op-giuak98"), "*error*"))
        run_body("h566-op-giuak98", e, h)
        return o, streams

    def iso_register(site, out):
        marks = [site.ents[name] for name in out.created]
        dots = [ent for ent in marks if ent["typ"] == "SOLID"]
        tags = [ent for ent in marks if ent["typ"] == "CIRCLE"]
        centers = sorted({
            (round((ent["box"][0] + ent["box"][2]) / 2, 6),
             round((ent["box"][1] + ent["box"][3]) / 2, 6))
            for ent in dots
        })
        return marks, dots, tags, centers

    iso_centers = [(100.0, 0.0), (100.0, 1800.0), (300.0, 1945.0),
                   (300.0, 1985.0), (500.0, 1945.0), (500.0, 1985.0),
                   (700.0, 1945.0), (700.0, 1985.0)]

    isite, _ = iso_site()
    inames = list(isite.ents)
    izone = [name for name in inames if name != "iout"]
    ibefore = frozen(isite, inames)
    io, istreams = iso_run(isite, izone)
    # Six stacked stations share one long source guide, so they register at its
    # original endpoints; the three same-Y sections keep their own short guides.
    # Register is marker-only: two dots and one tag per station, no copy.
    assert len(io.created) == 27, (io.created, io.notes)
    imarks, idots, itags, icenters = iso_register(isite, io)
    assert len(idots) == 18 and len(itags) == 9, (len(idots), len(itags))
    assert all(math.isclose(ent["box"][2] - ent["box"][0], 0.04, abs_tol=1e-9)
               for ent in idots), "endpoint dots must stay tiny (4% of tag height)"
    assert icenters == iso_centers, icenters
    assert all(pair[1] == 2 for ent in imarks for pair in ent["pairs"]
               if pair and pair[0] == 62), "a marker is not yellow"
    assert all(ent["lay"] == ("H566_vongtron" if ent["typ"] == "CIRCLE" else "H566_lytrinh") for ent in imarks), (
        [ent["lay"] for ent in imarks])
    assert all(pair[1] == "H566" for ent in itags for pair in ent["pairs"]
               if pair and pair[0] == 1), "tag text is not H566"
    iext = [args for args in istreams if str(args[0]).upper() == "_.EXTEND"]
    assert iext == [], iext
    assert io.vars["EDGEMODE"] == 1, "GUI changed the caller's Extend edge mode"
    assert io.vars["UNDOCTL"] == 1, "GIUAK98 left its owned undo group open"
    assert frozen(isite, inames) == ibefore, "registration changed a source"

    # Reversed insertion order registers identical markers.
    rsite, _ = iso_site(reverse=True)
    ro, rstreams = iso_run(rsite, [name for name in rsite.ents if name != "iout"])
    assert len(ro.created) == 27, (ro.created, ro.notes)
    rmarks, rdots, rtags, rcenters = iso_register(rsite, ro)
    assert rcenters == iso_centers and len(rdots) == 18 and len(rtags) == 9, rcenters
    assert [args for args in rstreams
            if str(args[0]).upper() == "_.EXTEND"] == [], rstreams

    # An oversized radius cannot move a circle off the original upper endpoint.
    large, _ = iso_site()
    large_names = list(large.ents)
    large_before = frozen(large, large_names)
    large_out, _ = iso_run(large, [n for n in large_names if n != "iout"], rad=400.0)
    assert len(large_out.created) == 27, (large_out.created, large_out.notes)
    lmarks, ldots, ltags, lcenters = iso_register(large, large_out)
    assert lcenters == iso_centers and len(ldots) == 18 and len(ltags) == 9, lcenters
    assert frozen(large, large_names) == large_before
    assert large_out.vars["UNDOCTL"] == 1

    # Drawing requires the accepted shared radius; discovery stays independent.
    nil_rad, _ = iso_site()
    nil_out, _ = iso_run(nil_rad, [n for n in nil_rad.ents if n != "iout"],
                         rad=None)
    assert not nil_out.created and not nil_out.appids

    # A scan whose zone holds one station registers only that station, at the
    # same source endpoints.
    ssite, _ = iso_site()
    sseparate, _ = iso_run(ssite, ["iaxis", "is2", "ik2"])
    assert len(sseparate.created) == 3, (sseparate.created, sseparate.notes)
    smarks, sdots, stags, scenters = iso_register(ssite, sseparate)
    assert scenters == [(100.0, 0.0), (100.0, 1800.0)], scenters
    assert len(sdots) == 2 and len(stags) == 1, (len(sdots), len(stags))

    # Resolver identities agree between one-zone and union scans on this layout.
    def iso_resolve(site, zones):
        h, e, _ = drawing_host(site)
        e.update({
            "*gui-from*": True,
            "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                          ("Text TK", "TEXTK")],
            "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0, "*cpdg-rad*": 60.0,
        })
        found = []
        for zone in zones:
            e["*gui-zone*"] = [Ename(name) for name in zone]
            rows = ev.invoke("cp-st-dongs", [[[50.0, -50.0], [800.0, 2100.0]],
                                            ["LYTRINH"], ["DONG"]], e, h) or []
            found += [(row[0][0], row[0][1], str(row[1])) for row in rows]
        return sorted(found)

    rs_site, _ = iso_site()
    iunion = iso_resolve(rs_site, [list(rs_site.ents)])
    isep = iso_resolve(rs_site, [
        ["iaxis", f"is{index}", f"ik{index}"] for index in range(6)
    ] + [["jg0", "jfoot", "js0", "jk0"], ["jg1", "js1", "jk1"],
         ["jg2", "js2", "jk2"]])
    assert iunion == isep, (iunion, isep)
    assert [row[2] for row in iunion] == [
        "iaxis"] * 6 + ["jg0", "jg1", "jg2"], iunion

    # A failed tag creation removes this attempt's dots and leaves no marker;
    # no source is touched.
    failed_site, _ = iso_site()
    failed_names = list(failed_site.ents)
    failed_before = frozen(failed_site, failed_names)
    failed, _ = iso_run(failed_site, [n for n in failed_names if n != "iout"],
                        fail_text=True)
    assert failed.created == [] and frozen(failed_site, failed_names) == failed_before
    assert failed.vars["UNDOCTL"] == 1 and failed.vars["EDGEMODE"] == 1
    assert any("chưa đăng ký" in str(note) for note in failed.notes), failed.notes

    # Failure of either dot also removes the surviving half, without retiring
    # an existing valid registration or changing either source entity.
    for with_previous in (False, True):
        for failed_dot in (1, 2):
            half_site = Drawing()
            half_site.add("guide", "LINE", "DONG", (100.0, 0.0, 100.0, 100.0))
            half_site.add("station", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
                          text="Km35+0.00")
            if with_previous:
                assert register_guide(half_site, "guide", "station", tk=False)
            before = frozen(half_site, list(half_site.ents))
            fh, fe, fo = drawing_host(half_site)
            base_make = fe["entmake"]
            dot_calls = []

            def fail_one_dot(pairs):
                if any(pair[0] == 0 and pair[1] == "SOLID" for pair in pairs):
                    dot_calls.append(True)
                    if len(dot_calls) == failed_dot:
                        return None
                return base_make(pairs)

            fe["entmake"] = fail_one_dot
            fe["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
            assert ev.invoke("cp-reg-one", [Ename("guide"), Ename("station")], fe, fh) is None
            assert fo.created == [] and frozen(half_site, list(half_site.ents)) == before

    # Locked output is refused explicitly, even if native entmake would allow
    # adding to that layer. Neither Register nor Draw retires existing output.
    locked_site = Drawing()
    locked_site.add("guide", "LINE", "DONG", (100.0, 0.0, 100.0, 100.0))
    locked_site.add("station", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
                    text="Km35+0.00")
    assert register_guide(locked_site, "guide", "station")
    draw_tk(locked_site, list(locked_site.ents))
    locked_before = frozen(locked_site, list(locked_site.ents))
    locked_site.lay_state["H566_lytrinh"] = "locked"
    lh, le, lo = drawing_host(locked_site)
    le["*cpdg-rad*"] = 3.125  # Explicit registration fixture input.
    assert ev.invoke("cp-reg-one", [Ename("guide"), Ename("station")], le, lh) is None
    assert not lo.created
    locked_site.lay_state["H566_dongtk"] = "locked"
    assert not draw_tk(locked_site, list(locked_site.ents)).created
    assert frozen(locked_site, list(locked_site.ents)) == locked_before

    # A same-column station label with no calibrated X/TK evidence of its own
    # is not ownership evidence: it must not split another label's row band.
    # The mainline result is identical with and without it, for the source scan
    # (Đăng ký/Vẽ hình) and for registered rows (Vẽ hình/Tính KL/export).
    def band_site(with_secondary):
        site = Drawing()
        site.add("bguide", "LINE", "DONG", (100.0, 0.0, 100.0, 50.0))
        site.add("bst", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
                 text="Km121+000.00", text_x=100.0)
        site.add("btk", "TEXT", "TEXTK", (99.4, 49.0, 100.6, 51.0),
                 text="TK", text_x=100.0)
        if with_secondary:
            site.add("bx", "TEXT", "LYTRINH", (99.5, 60.0, 101.7, 62.0),
                     text="Km121+000.00", text_x=100.6)
        return site

    def band_env(site):
        h, e, _ = drawing_host(site)
        e.update({"*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                               ("Text TK", "TEXTK")],
                  "*cpdg-off*": 0.0, "*cpdg-tk-off*": 0.0})
        return h, e

    bh, be = band_env(band_site(False))
    plain_rows = ev.invoke("cp-st-dongs", [None, ["LYTRINH"], ["DONG"]], be, bh)
    assert plain_rows == [[[100.0, 99.0], "bguide", "bst"]], plain_rows
    bh, be = band_env(band_site(True))
    assert ev.invoke("cp-st-dongs", [None, ["LYTRINH"], ["DONG"]], be, bh) \
        == plain_rows, "an ineligible secondary label must not resplit the band"

    reg_site = band_site(False)
    assert register_guide(reg_site, "bguide", "bst")
    reg_site.add("bx", "TEXT", "LYTRINH", (99.5, 60.0, 101.7, 62.0),
                 text="Km121+000.00", text_x=100.6)
    rh, re_ = band_env(reg_site)
    reg_rows = ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], re_, rh)
    assert len(reg_rows or []) == 1, reg_rows
    assert reg_rows[0][0] == [100.0, 50.0] and reg_rows[0][2] == Ename("bst"), reg_rows

    # A real enclosing straight outline (sheet frame) has an empty interior:
    # its own strokes do not cross the tag box, so the H566 tag is placed.
    def clearance_site():
        site = Drawing()
        site.add("cguide", "LINE", "DONG", (100.0, 0.0, 100.0, 100.0))
        site.add("cst", "TEXT", "LYTRINH", (99.4, 98.0, 100.6, 100.0),
                 text="Km121+000.00", text_x=100.0)
        site.add("ctk", "TEXT", "TEXTK", (99.4, 49.0, 100.6, 51.0),
                 text="TK", text_x=100.0)
        return site

    # Every overlap class succeeds; obsolete preparation is a failing sentinel.
    for typ in ("HATCH", "TEXT", "LINE", "LWPOLYLINE", "ACAD_PROXY_ENTITY"):
        site = clearance_site()
        site.add("overlap", typ, "KHUNG", (90.0, 90.0, 200.0, 200.0),
                 text="X" if typ == "TEXT" else None)
        original = copy.deepcopy(site.ents)
        h, e, out = drawing_host(site)
        e["*cpdg-rad*"] = 3.125
        for fn in ("cp-reg-tag-boxes", "cp-reg-blocker"):
            h.pop(fn)
            e[fn] = lambda *args: (_ for _ in ()).throw(AssertionError("obsolete clearance"))
        assert ev.invoke("cp-reg-one", [Ename("cguide"), Ename("cst")], e, h)
        assert len(out.created) == 3
        circle = site.ents[out.created[-1]]
        assert circle["typ"] == "CIRCLE" and circle["box"] == (96.875, 96.875, 103.125, 103.125)
        assert all(site.ents[n] == ent for n, ent in original.items())
    for a, b in (([-1.0, 0.0], [2.0, 0.0]), ([-1.0, 1.0], [1.0, -1.0])):
        assert ev.invoke("cp-reg-seg-box-hit", [a, b, 0.0, 0.0, 1.0, 1.0], e, h)

    clip_h, clip_e, _ = drawing_host(Drawing())
    assert ev.invoke("kg-clip-y", [[[0.0, 2.0], [0.0, 3.0]], 0.0, 1.0],
                     clip_e, clip_h) is None
    assert ev.invoke("kg-clip-y", [[[0.0, 0.0], [0.0, 2.0], [1.0, 2.0], [1.0, 0.0]],
                                  0.25, 0.75], clip_e, clip_h) is None
    print(success_message)
    print("PASS: nine stations on one source column: marker-only registration at the"
          " original endpoints with the accepted shared radius, independent of entity order, opaque PICKSET,"
          " no copy/EXTEND, failed tag creation cleaned up; sources unchanged and one"
          " undo group closed")
    print(
        "OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not"
        " run and no drawing or live entity was read"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gui-routing-only", action="store_true",
                        help="run the focused real GUI routing case with offline host stubs")
    args = parser.parse_args()
    try:
        if args.gui_routing_only:
            case_gui_routing()
            print("OFFLINE ONLY: no AutoCAD, GUI, drawing, Excel, MCP or COM was used")
        else:
            main()
            case_gui_routing()
    except (AssertionError, KeyError, StopIteration) as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
