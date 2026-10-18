"""Offline source/helper checks; never load AutoCAD or read a drawing.

Run: uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
The bounded evaluator below supports only the decision helpers exercised here.
It is not AutoLISP and is not a model of native BOUNDARY/UNDO geometry or restoration.
"""

from pathlib import Path
import math
import re
import sys

SRC = Path(__file__).resolve().parents[1] / "autolisp" / "hoang_566.lsp"
DCL = Path(__file__).resolve().parents[1] / "autolisp" / "hoang_566.dcl"

KCS_GUI_BASELINE = 'kcs_gui : dialog {\n  label = "Nhấp đúp tên để đăng ký";\n  : row {\n    : button {\n      key = "tab_pld";\n      label = "PLD";\n      is_enabled = false;\n    }\n    : button {\n      key = "tab_cpdg";\n      label = "CPDG";\n    }\n  }\n  : row {\n    : column {\n      : text {\n        label = "Line";\n      }\n      : list_box {\n        key = "lines";\n        width = 18;\n        height = 10;\n      }\n    }\n    : column {\n      : text {\n        label = "Status";\n      }\n      : list_box {\n        key = "stat";\n        width = 22;\n        height = 10;\n      }\n    }\n    : column {\n      : toggle {\n        key = "giuak98";\n        label = "giữa k98";\n        value = "0";\n      }\n      : toggle {\n        key = "bienk98";\n        label = "biên k98";\n        value = "0";\n      }\n      : toggle {\n        key = "duongcu";\n        label = "đường cũ";\n        value = "0";\n      }\n      : toggle {\n        key = "danhcap";\n        label = "đánh cấp";\n        value = "0";\n      }\n    }\n  }\n  : row {\n    : spacer {\n    }\n    : button {\n      key = "close";\n      label = "Đóng";\n      is_cancel = true;\n    }\n    : button {\n      key = "scan";\n      label = "Thêm quét";\n    }\n  }\n}\n\n'


def strip_lisp(text: str) -> str:
    out = list(text)
    i = 0
    while i < len(text):
        if text[i] == ";":
            while i < len(text) and text[i] != "\n":
                out[i] = " "
                i += 1
        elif text[i] == '"':
            out[i] = " "
            i += 1
            while i < len(text):
                c = text[i]
                out[i] = "\n" if c == "\n" else " "
                i += 1
                if c == "\\" and i < len(text):
                    out[i] = "\n" if text[i] == "\n" else " "
                    i += 1
                elif c == '"':
                    break
            else:
                raise AssertionError("unterminated Lisp string")
        else:
            i += 1
    return "".join(out)


def defun_span(code: str, name: str) -> tuple[int, int]:
    marker = f"(defun {name} "
    if marker not in code:
        raise AssertionError(f"{name} is missing")
    start = code.index(marker)
    depth = 0
    for i in range(start, len(code)):
        depth += (code[i] == "(") - (code[i] == ")")
        if depth == 0:
            return start, i + 1
    raise AssertionError(f"{name} is not balanced")


class Text(str):
    """Plain string literal, distinct from a Lisp symbol."""


def read_form(text: str):
    tokens = iter(re.findall(r'"(?:\\.|[^"\\])*"|;[^\n]*|[()]|\x27|[^\s()\x27";]+', text))

    def read(token):
        if token == "(":
            out = []
            for token in tokens:
                if token.startswith(";"):
                    continue
                if token == ")":
                    return out
                out.append(read(token))
            raise AssertionError("unclosed form")
        if token == "'":
            return ["quote", read(next(tokens))]
        if token.startswith('"'):
            return Text(token[1:-1])
        try:
            return int(token)
        except ValueError:
            try:
                return float(token)
            except ValueError:
                return token.lower()

    result = read(next(tokens))
    assert next(tokens, None) is None, "more than one form"
    return result


def truth(value):
    # Unlike Python, Lisp treats zero as true.
    return value is not None and value is not False and value != []


def evaluate(form, env, helpers):
    """Evaluate just the small supported subset, with host calls stubbed out."""
    if isinstance(form, Text) or not isinstance(form, (str, list)):
        return form
    if isinstance(form, str):
        return env[form]
    op, *args = form

    def ev(item):
        return evaluate(item, env, helpers)

    if op == "quote":
        return args[0]
    if op == "setq":
        value = None
        for name, expr in zip(args[::2], args[1::2], strict=True):
            value = env[name] = ev(expr)
        return value
    if op == "if":
        return ev(args[1]) if truth(ev(args[0])) else ev(args[2]) if len(args) == 3 else None
    if op == "cond":
        for clause in args:
            value = ev(clause[0])
            if truth(value):
                for expr in clause[1:]:
                    value = ev(expr)
                return value
        return None
    if op in ("and", "or"):
        value = True if op == "and" else None
        for expr in args:
            value = ev(expr)
            if truth(value) == (op == "or"):
                break
        return value
    if op in ("progn", "foreach"):
        value = None
        sequence = [None] if op == "progn" else ev(args[1])
        assert sequence is None or isinstance(sequence, list), "foreach requires a list"
        sequence = sequence or []
        body = args if op == "progn" else args[2:]
        for item in sequence:
            if op == "foreach":
                env[args[0]] = item
            for expr in body:
                value = ev(expr)
        return value
    if op == "vl-some":
        fn = ev(args[0])
        for item in ev(args[1]) or []:
            local = dict(env, **{fn[1][0]: item})
            value = evaluate(fn[2], local, helpers)
            if truth(value):
                return value
        return None
    values = [ev(expr) for expr in args]
    if op in helpers:
        definition = helpers[op]
        params = definition[2]
        split = params.index("/") if "/" in params else len(params)
        assert len(values) == split, f"wrong arity for {op}"
        local = env.copy()
        local.update(dict.fromkeys(params[split + 1 :]))
        local.update(zip(params[:split], values, strict=True))
        value = None
        for expr in definition[3:]:
            value = evaluate(expr, local, helpers)
        return value
    return env[op](*values)


def invoke(name, args, env, helpers):
    return evaluate([name, *[["quote", value] for value in args]], env, helpers)


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def environment():
    return {
        "nil": None,
        "t": True,
        "=": lambda a, b: a == b,
        "/=": lambda a, b: a != b,
        ">=": lambda a, b: a >= b,
        "<=": lambda a, b: a <= b,
        ">": lambda a, b: a > b,
        "<": lambda a, b: a < b,
        "+": lambda a, b: a + b,
        "-": lambda a, b: a - b,
        "*": lambda a, b: a * b,
        "1+": lambda a: a + 1,
        "abs": abs,
        "min": min,
        "max": max,
        "distance": lambda a, b: math.dist(a[:2], b[:2]),
        "logand": lambda a, b: a & b,
        "numberp": is_number,
        "type": lambda value: "str" if isinstance(value, str) else type(value).__name__,
        "listp": lambda value: value is None or isinstance(value, list),
        "length": lambda items: len(items or []),
        "not": lambda value: not truth(value),
        "null": lambda value: not truth(value),
        "list": lambda *items: list(items),
        "car": lambda items: items[0] if items else None,
        "cadr": lambda items: items[1] if items and len(items) > 1 else None,
        "caddr": lambda items: items[2] if items and len(items) > 2 else None,
        "cadddr": lambda items: items[3] if items and len(items) > 3 else None,
        "cdr": lambda items: items[1] if isinstance(items, tuple) else items[1:] if items else None,
        "nth": lambda i, items: items[i] if items and 0 <= i < len(items) else None,
        "assoc": lambda key, items: next((pair for pair in items or [] if pair[0] == key), None),
        "member": lambda item, items: [x for x in items or [] if x == item] or None,
        "cons": lambda item, items: [item, *(items or [])],
        "reverse": lambda items: list(reversed(items)) if items else None,
        "bc-lay-has": lambda layer, layers: any(
            layer.upper() == item.upper() for item in layers or []
        ),
    }


def host(layers=(), fail=None, ctl=53, begin_ok=True, end_ok=True, end_effect=True):
    state = {"layers": set(layers), "ctl": ctl, "active": 0, "commands": [], "writes": []}

    def command(args):
        state["commands"].append(list(args))
        if args == ["_.UNDO", "_Begin"]:
            if begin_ok:
                state["ctl"] |= 8
            return begin_ok
        if args == ["_.UNDO", "_End"]:
            if end_ok and end_effect:
                state["ctl"] &= ~8
            return end_ok
        assert args == ["_.U"], args
        return True  # Sent only; no emulation of native restoration.

    def create(name):
        if name == fail:
            return None
        if name not in state["layers"]:
            state["writes"].append(name)
            state["layers"].add(name)
        return name

    env = environment()
    env.update(
        {
            "getvar": lambda name: state["ctl"] if name == "UNDOCTL" else state["active"],
            "cp-cmd": command,
            "tblsearch": lambda table, name: name if name in state["layers"] else None,
            "cp-lay": create,
        }
    )
    return state, env


def walk(form):
    if isinstance(form, list):
        yield form
        for child in form:
            yield from walk(child)


def main() -> None:
    raw = SRC.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and raw.count(b"\xef\xbb\xbf") == 1, "one BOM required"
    assert raw.count(b"\n") == raw.count(b"\r\n"), "CRLF only"
    text = raw[3:].decode("utf-8")
    code = strip_lisp(text)
    depth = 0
    for c in code:
        depth += (c == "(") - (c == ")")
        assert depth >= 0, "unexpected closing parenthesis"
    assert depth == 0, "unbalanced Lisp"

    def body(name):
        start, end = defun_span(code, name)
        return text[start:end]

    names = (
        "cp-xy",
        "cp-circle-cen",
        "cp-circle-wcs",
        "cp-shift",
        "cp-bo-off",
        "cp-bo-at",
        "cp-cen-keep",
        "cp-wall-drop",
        "cp-out-here",
        "cp-out-recs",
        "bc-in",
        "bc-meet",
        "bc-union",
        "bc-area",
        "bc-cover",
        "cp-gui-trips",
        "cp-gui-seed",
        "cp-gui-rows",
        "cp-undo-ready",
        "cp-undo-close",
    )
    helpers = {}
    missing = []
    for name in names:
        try:
            helpers[name] = read_form(body(name))
        except AssertionError:
            missing.append(name)
    assert not missing, "missing defuns: " + ", ".join(missing)

    dcl = DCL.read_bytes()
    assert dcl.startswith(b"\xef\xbb\xbf") and dcl.count(b"\xef\xbb\xbf") == 1, "one DCL BOM"
    assert dcl.count(b"\n") == dcl.count(b"\r\n"), "DCL CRLF only"
    dcl_text = dcl[3:].decode("utf-8").replace("\r\n", "\n")
    assert dcl_text.startswith(KCS_GUI_BASELINE), "kcs_gui dialog must stay unchanged"
    cpdlg = dcl_text[len(KCS_GUI_BASELINE) :]
    assert cpdlg.startswith("cpdg_gui : dialog {"), "CPDG dialog must follow kcs_gui"
    assert 'label = "Mục";' in cpdlg, "CPDG column label must be Mục"
    assert 'label = "Line";' not in cpdlg, "CPDG label still names a line layer"
    for key in ('"tab_pld"', '"tab_cpdg"', '"lines"', '"stat"', '"close"', '"run"'):
        assert key in cpdlg, key

    cpdg = body("c:CPDG")
    assert cpdg.count("(cp-undo-close ") == 3, "all exits must share the guard"
    assert '"_.U"' not in cpdg and '(command "_.UNDO"' not in cpdg, "no unguarded undo"
    assert "(cp-undo-close uopen chg (= nmade 0))" in cpdg
    assert "(if (and (numberp nmade) (> nmade 0)) (setq chg T))" in cpdg
    assert "(and nmade (> nmade 0))" in cpdg, "error exit must count made outlines"
    assert cpdg.count('(vl-some \'(lambda (name) (tblsearch "LAYER" name)) newlays)') == 2

    # One curve gather, one output snapshot and one circle selection. A per-seed
    # drawing-wide scan would make these counts larger.
    assert cpdg.count("bc-gather") == 1, "one source gather"
    assert "(bc-gather box nil)" in cpdg
    assert cpdg.count("ssget") == 1, "one circle selection"
    assert '(ssget "X" (list (cons 0 "CIRCLE")))' in cpdg
    assert "(cp-wall-drop (car gather) tim-lay)" in cpdg
    assert cpdg.index("(cp-wall-drop ") < cpdg.index("(bc-cells ")
    assert "(bc-cells recs)" in cpdg
    assert "(cp-out-recs " in cpdg, "pre-run output snapshot"
    assert cpdg.count("(cp-out-recs ") == 1
    assert cpdg.index("(cp-out-recs ") < cpdg.index("(foreach role roles")
    assert "(cp-out-here old-out outlay cbox)" in cpdg
    assert cpdg.index("(foreach role roles") < cpdg.index("(cp-out-here ")
    assert "(cp-bo-at off cen tim-cen)" in cpdg
    assert "(bc-cover seed cells)" in cpdg
    assert "(cp-cen-keep anchors box)" in cpdg
    assert "(cp-bo-one pick bset outlay)" in cpdg
    assert "(cp-bo-set grp)" in cpdg and "(cp-bo-set grp cbox" not in cpdg
    assert "(cp-tim-pick " in cpdg and "(cp-bo-pick " in cpdg
    # Both roles reuse the signed offsets and every anchor.
    assert "(foreach role roles" in cpdg and "(foreach cen anchors" in cpdg
    assert "(foreach off offs" in cpdg
    assert '(list "566_CPDG_LDXKC" ldx)' in cpdg
    assert '(list "566_CPDG_TC" tc)' in cpdg
    # The old U-object scan is not on the active path.
    for absent in (
        "cp-seeds",
        "cp-role-items",
        "cp-ask-lays",
        "bc-records",
        "cp-wall-items",
        "cp-cell-pts",
        "cp-u-span",
        "cp-u-pt",
    ):
        assert absent not in cpdg, absent
    # The undo group opens only after a non-empty anchor test.
    assert "(null anchors)" in cpdg
    assert cpdg.index("(null anchors)") < cpdg.index('(list "_.UNDO" "_Begin")')
    # Stage markers name the last reached phase when a manual run stalls.
    assert cpdg.count("(cp-stage ") == 7, "stage markers"
    for absent in (
        "(cp-cut-grounds",
        "(cp-trim-near",
        "(cp-trim-limits",
        "(cp-near-ground",
        "(cp-holder",
        "(cp-stash",
        "(cp-unstash",
        "(bc-lay-only",
        "(cp-off-lay",
        "(cp-gui-src",
        "(cp-gui-lay",
        '"_.BREAK"',
        '"_.LAYER',
        '"_OFF"',
        "TRIMEXTENDMODE",
        "*CPDG-GND*",
        "Tự nhiên",
        "(tb-pick",
    ):
        assert absent not in cpdg, absent
    assert "Chưa xác nhận hoàn tác" in cpdg and "gõ U để hoàn tác nhóm" not in cpdg

    # One sample picker and one per-role point loop serve the command and the page.
    pick = body("cp-tim-pick")
    assert "(entsel msg)" in pick
    assert '(= (cdr (assoc 0 ed)) "CIRCLE")' in pick, "only a CIRCLE may define the anchor"
    assert "(cp-circle-cen ed)" in pick, "raw center validation is reused"
    assert "(cp-circle-wcs (car sel))" in pick, "sample center must be converted to WCS"
    assert "(cp-lay-bad lay)" in pick
    assert "(cp-bo-off " not in pick
    point_loop = body("cp-bo-pick")
    assert "(trans p 1 0)" in point_loop, "UCS pick must become WCS"
    assert "(cp-bo-off " in point_loop
    assert "(car *CPDG-TIM*)" in point_loop
    assert "(getpoint msg)" in point_loop
    assert "(rtos (car off) 2 3)" in point_loop
    assert "(cp-circle-wcs " not in point_loop

    rows = body("cp-gui-rows")
    assert '(list "Tim" "Bo LDXKC" "Bo TC")' in rows and "U LDXKC" not in rows
    stat = body("cp-gui-stat")
    assert '"Tim"' in stat and '"Bo LDXKC"' in stat and '"Bo TC"' in stat
    seed = body("cp-gui-seed")
    assert "(setq *CPDG-PICK* nil)" in seed
    assert "(cp-gui-trips *CPDG-LDX*)" in seed and "(cp-gui-trips *CPDG-TC*)" in seed
    assert "(setq *CPDG-TIM* nil)" in seed
    bind = body("cp-gui-bind")
    assert '(member lab (list "Tim" "Bo LDXKC" "Bo TC"))' in bind
    assert "(cp-tim-pick " in bind and "(cp-bo-pick " in bind
    assert "(setq *CPDG-LDX* nil *CPDG-TC* nil)" in bind, "a new sample clears old offsets"
    assert "U LDXKC" not in bind and "U TC" not in bind
    trips = body("cp-gui-trips")
    assert "numberp" in trips and "(cadr off)" in trips and "(caddr off)" in trips
    pld = body("gui-seed")
    assert "Đường tự nhiên" in pld and "Tự nhiên" in pld
    boset = body("cp-bo-set")
    assert "(defun cp-bo-set (walls /" in boset and "bc-gather" not in boset
    fix = body("cp-fix-demo")
    assert "(cp-bo-off " in fix and "(cp-bo-at " in fix
    assert "(list -2.0 3.0 3.60555127546)" in fix
    assert "(list 2.0 4.0 4.472135955)" in fix
    assert "(list 2.0 4.0 99.0)" in fix, "a corrupt distance must still place both points"
    demo = body("cp-gui-demo")
    assert '(list "Tim" "Bo LDXKC" "Bo TC")' in demo
    assert "(cp-gui-trips " in demo

    # Signed offsets: distance is a record, never a placement.
    env = environment()
    off_neg = invoke("cp-bo-off", [[0.0, 0.0, 0.0], [2.0, -3.0, 0.0]], env, helpers)
    assert abs(off_neg[0] + 2.0) < 1e-9 and abs(off_neg[1] - 3.0) < 1e-9
    assert abs(off_neg[2] - 3.60555127546) < 1e-9
    off_pos = invoke("cp-bo-off", [[4.0, 1.0, 0.0], [2.0, -3.0, 0.0]], env, helpers)
    assert abs(off_pos[0] - 2.0) < 1e-9 and abs(off_pos[1] - 4.0) < 1e-9
    assert abs(off_pos[2] - 4.472135955) < 1e-9

    sref = [2.0, -3.0, 0.0]
    centers = ([10.0, 10.0, 0.0], [30.0, -5.0, 0.0])
    assert invoke("cp-bo-at", [off_neg, centers[0], sref], env, helpers) == [8.0, 13.0, 0.0]
    assert invoke("cp-bo-at", [off_neg, centers[1], sref], env, helpers) == [28.0, -2.0, 0.0]
    assert invoke("cp-bo-at", [off_pos, centers[0], sref], env, helpers) == [12.0, 14.0, 0.0]
    assert invoke("cp-bo-at", [off_pos, centers[1], sref], env, helpers) == [32.0, -1.0, 0.0]
    corrupt = [off_neg[0], off_neg[1], 999.0]
    assert invoke("cp-bo-at", [corrupt, centers[0], sref], env, helpers) == [8.0, 13.0, 0.0]
    assert invoke("cp-bo-at", [corrupt, centers[1], sref], env, helpers) == [28.0, -2.0, 0.0]
    original = [0.0, 0.0, 0.0]
    for center in centers:
        assert invoke("cp-bo-at", [off_neg, center, sref], env, helpers) == invoke(
            "cp-shift", [original, center, sref], env, helpers
        )

    # Raw center stays raw; the OCS-to-WCS conversion is entity-aware.
    ed_circle = [(0, "CIRCLE"), (10, [3.0, 4.0, 0.0])]
    assert invoke("cp-circle-cen", [ed_circle], env, helpers) == [3.0, 4.0]
    assert invoke("cp-circle-cen", [[(0, "LINE"), (10, [3.0, 4.0, 0.0])]], env, helpers) is None
    ocs = {
        "e1": [(0, "CIRCLE"), (8, "TIM"), (10, [3.0, 4.0, 0.0])],
        "e2": [(0, "CIRCLE"), (8, "TIM"), (10, [7.0, -2.0, 0.0])],
    }

    def trans(point, source, target):
        assert target == 0, "circle centers convert to WCS"
        assert source in ocs, source
        if source == "e1":
            return [-point[1], point[0], point[2]]
        return [point[0] + 100.0, point[1] + 50.0, point[2]]

    env.update({"entget": lambda name: ocs.get(name), "trans": trans})
    assert invoke("cp-circle-wcs", ["e1"], env, helpers) == [-4.0, 3.0]
    assert invoke("cp-circle-wcs", ["e2"], env, helpers) == [107.0, 48.0]
    assert invoke("cp-circle-wcs", ["missing"], env, helpers) is None

    kept = invoke(
        "cp-cen-keep",
        [
            [[2.0, 2.0, 0.0], [2.0000001, 2.0000001, 0.0], [5.0, 5.0, 0.0], [-1.0, 5.0, 0.0]],
            [[0.0, 0.0], [10.0, 10.0]],
        ],
        env,
        helpers,
    )
    assert kept == [[2.0, 2.0], [5.0, 5.0]], "outside and coincident centers"
    near = invoke(
        "cp-cen-keep",
        [[[2.0, 2.0, 0.0], [2.0001, 2.0, 0.0]], [[0.0, 0.0], [10.0, 10.0]]],
        env,
        helpers,
    )
    assert near == [[2.0, 2.0], [2.0001, 2.0]], "a 1e-4 separation is two stations"
    negative = invoke("cp-cen-keep", [[[-3.0, -4.0, 0.0]], [[-10, -10], [10, 10]]], env, helpers)
    assert negative == [[-3.0, -4.0]], "negative coordinates are preserved"

    # Wall records: visible curves only; the tim and old output layers never wall.
    ents = {
        "sec": [(0, "LINE"), (8, "Sec"), (60, 0)],
        "tim": [(0, "LWPOLYLINE"), (8, "tim-mark")],
        "hidden": [(0, "LINE"), (8, "Sec"), (60, 1)],
        "off": [(0, "LINE"), (8, "OffLay")],
        "frozen": [(0, "ARC"), (8, "FrozenLay")],
        "locked": [(0, "ARC"), (8, "LockedLay")],
        "out0": [(0, "LWPOLYLINE"), (8, "566_CPDG")],
        "out1": [(0, "LWPOLYLINE"), (8, "566_CPDG_LDXKC")],
        "out2": [(0, "LWPOLYLINE"), (8, "566_CPDG_TC")],
        "out3": [(0, "LWPOLYLINE"), (8, "566_CPDG_OFF")],
        "text": [(0, "TEXT"), (8, "Sec")],
        "good2": [(0, "POLYLINE"), (8, "SEC2"), (60, 0)],
    }
    tabs = {
        "Sec": [(70, 0), (62, 7)],
        "tim-mark": [(70, 0), (62, 7)],
        "OffLay": [(70, 0), (62, -7)],
        "FrozenLay": [(70, 1), (62, 7)],
        "LockedLay": [(70, 4), (62, 7)],
        "566_CPDG": [(70, 0), (62, 7)],
        "566_CPDG_LDXKC": [(70, 0), (62, 7)],
        "566_CPDG_TC": [(70, 0), (62, 7)],
        "566_CPDG_OFF": [(70, 0), (62, 7)],
        "SEC2": [(70, 0), (62, 7)],
    }
    records = [
        ["sec", 0, 0, 1, 1],
        ["tim", 2, 2, 3, 3],
        ["hidden", 0, 0, 1, 1],
        ["off", 0, 0, 1, 1],
        ["frozen", 0, 0, 1, 1],
        ["locked", 0, 0, 1, 1],
        ["out0", 0, 0, 1, 1],
        ["out1", 0, 0, 1, 1],
        ["out2", 0, 0, 1, 1],
        ["out3", 0, 0, 1, 1],
        ["text", 0, 0, 1, 1],
        ["good2", 4, 4, 5, 5],
    ]

    def no_gather(*_args):
        raise AssertionError("per-seed drawing-wide gather")

    env.update(
        {
            "bc-gather": no_gather,
            "entget": lambda name: ents.get(name),
            "tblsearch": lambda table, name: tabs.get(name),
        }
    )
    walls = invoke("cp-wall-drop", [records, "TIM-MARK"], env, helpers)
    assert [item[0] for item in walls] == ["sec", "good2"], walls
    assert invoke("cp-wall-drop", [None, "tim-mark"], env, helpers) is None
    assert invoke("cp-wall-drop", [[], "tim-mark"], env, helpers) is None

    snapshot = [["out1", 0, 0, 1, 1]]
    box = [[0.0, 0.0], [2.0, 2.0]]
    assert truth(invoke("cp-out-here", [snapshot, "566_CPDG_LDXKC", box], env, helpers))
    assert not truth(invoke("cp-out-here", [snapshot, "566_CPDG_TC", box], env, helpers))
    # The first new outline of a role is never in the pre-run snapshot, so a
    # second selected point of that role still reaches BOUNDARY.
    empty_snapshot = []
    for _ in range(2):
        assert not truth(invoke("cp-out-here", [empty_snapshot, "566_CPDG_TC", box], env, helpers))
    outs = invoke("cp-out-recs", [records], env, helpers)
    assert [item[0] for item in outs] == ["out1", "out2"]
    # bc-gather's first list omits frame-sized curves; its second list keeps all hits.
    # An existing outline spanning most of the window must still suppress a rerun.
    snapshot_call = next(
        node for node in walk(read_form(cpdg)) if node and node[0] == "cp-out-recs"
    )
    large_old = [["out1", 0, 0, 2, 2]]
    gathered = [[records[0]], [records[0], *large_old]]
    captured = evaluate(snapshot_call, dict(env, gather=gathered), helpers)
    assert captured == large_old, "output snapshot lost a window-spanning prior outline"
    assert truth(invoke("cp-out-here", [captured, "566_CPDG_LDXKC", box], env, helpers))

    sec_cell = [["sec", 10.0, -5.0, 12.0, -3.0]]
    cells = [sec_cell]
    marker = [11.0, -8.0, 0.0]
    seed = invoke("cp-bo-at", [[0.0, 4.0, 4.0], marker, [0.0, 0.0, 0.0]], env, helpers)
    assert seed == [11.0, -4.0, 0.0]
    cell_box = [[10.0, -5.0], [12.0, -3.0]]
    assert not truth(invoke("bc-in", [marker, cell_box], env, helpers))
    assert truth(invoke("bc-in", [seed, cell_box], env, helpers))
    assert not truth(invoke("bc-cover", [marker, cells], env, helpers))
    cover = invoke("bc-cover", [seed, cells], env, helpers)
    assert cover and cover[0] is sec_cell, "the bo seed selects the section cell"

    trips = invoke("cp-gui-trips", [["A", "B"]], env, helpers)
    assert trips is None, "a leftover layer list is not an offset list"
    triples = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]
    assert invoke("cp-gui-trips", [triples], env, helpers) == triples
    assert invoke("cp-gui-trips", [None], env, helpers) is None
    assert invoke("cp-gui-rows", [], env, helpers) == ["Tim", "Bo LDXKC", "Bo TC"]
    # Reopen H566 after selecting a tim. Use native AutoLISP type, not a fake stringp.
    for tim, expected in (
        ([[2.0, -3.0], "TIM"], [[2.0, -3.0], "TIM"]),
        (None, None),
        ([[2.0, -3.0], 5], None),
        (["old center", "TIM"], None),
    ):
        gui_env = environment()
        gui_env.update(
            {"*cpdg-tim*": tim, "*cpdg-ldx*": triples, "*cpdg-tc*": None, "*cpdg-pick*": 2}
        )
        for form in helpers["cp-gui-seed"][3:]:
            evaluate(form, gui_env, helpers)
        assert gui_env["*cpdg-tim*"] == expected
        assert gui_env["*cpdg-ldx*"] == triples and gui_env["*cpdg-pick*"] is None
    for stale in ("old-layer", 7, [1, 2, 3], [[1, 2]], [[1, 2, 3, 4]]):
        assert invoke("cp-gui-trips", [stale], env, helpers) is None

    for ctl in range(64):
        assert truth(invoke("cp-undo-ready", [ctl], env, helpers)) == (
            bool(ctl & 1) and not ctl & 10
        )

    # Exercise the actual two-layer initialization, including failed/partial creation.
    tree = read_form(cpdg)
    startup = next(
        node[1:7]
        for node in walk(tree)
        if node
        and node[0] == "progn"
        and len(node) > 7
        and node[1][:2] == ["setq", "nmiss"]
        and [node[1][i] for i in (1, 3, 5)] == ["nmiss", "nleft", "nmade"]
    )
    targets = ("566_CPDG_LDXKC", "566_CPDG_TC")
    cases = [
        ((), targets[0], 53, True, 0),  # first layer fails: no write, no change
        ((), targets[1], 53, True, 1),  # second layer fails: one write, a change
        (targets, None, 53, True, 0),  # both exist: no write, no change
        ((), None, 53, False, 0),  # begin refused: no create at all
        ((), None, 61, True, 0),  # an undo group is already open
        ((), None, 3, True, 0),  # UNDOCTL is not All/single-step
    ]
    for existing, fail, ctl, begin_ok, writes in cases:
        state, env = host(existing, fail, ctl, begin_ok)
        for form in startup:
            evaluate(form, env, helpers)
        changed = writes > 0
        assert truth(env["chg"]) == changed, (existing, fail, state)
        assert len(state["writes"]) == writes, (existing, fail, state)
        invoke("cp-undo-close", [env["uopen"], env["chg"], True], env, helpers)
        assert (["_.U"] in state["commands"]) == changed, state

    # Host calls are stubs: verify guarded dispatch, not native restoration.
    for owned, changed, discard, active, end_ok, end_effect, send in [
        (True, True, True, 0, True, True, True),
        (True, False, True, 0, True, True, False),
        (False, True, True, 0, True, True, False),
        (True, True, False, 0, True, True, False),
        (True, True, True, 1, True, True, False),
        (True, True, True, 0, False, True, False),
        (True, True, True, 0, True, False, False),
    ]:
        state, env = host(ctl=61, end_ok=end_ok, end_effect=end_effect)
        state["active"] = active
        result = invoke("cp-undo-close", [owned, changed, discard], env, helpers)
        assert truth(result[1]) == send, state
        assert (["_.U"] in state["commands"]) == send, state
        if not owned or active:
            assert not state["commands"], state

    # Bounding boxes are WCS; command input must use the host's current UCS.
    # These stubs verify the handoff, not native zoom behavior or timing.
    zoom_helpers = {"cp-zoom-box": read_form(body("cp-zoom-box"))}
    corners = [[99.5, 199.5, 0.0], [104.5, 204.5, 0.0]]
    for rotated in (False, True):
        sent, converted = [], []

        def transform(point, source, target):
            assert (source, target) == (0, 1), "zoom needs WCS-to-UCS conversion"
            converted.append(point)
            if rotated:
                return [point[1] - 200, -(point[0] - 100), point[2]]
            return point

        zoom_env = environment()
        zoom_env.update(
            {
                "getvar": lambda name: 0,
                "setvar": lambda *_args: None,
                "trans": transform,
                "command": lambda *args: sent.append(list(args)),
            }
        )
        assert truth(invoke("cp-zoom-box", [[100, 200, 104, 204]], zoom_env, zoom_helpers))
        assert converted == corners, "zoom corners must be converted from WCS to UCS"
        expected = [[-0.5, 0.5, 0.0], [4.5, -4.5, 0.0]] if rotated else corners
        assert sent == [["_.ZOOM", "_W", *expected]], "zoom must use converted corners"
        sent.clear()
        converted.clear()
        assert not truth(invoke("cp-zoom-box", [None], zoom_env, zoom_helpers))
        zoom_env["getvar"] = lambda name: 1
        assert not truth(invoke("cp-zoom-box", [[100, 200, 104, 204]], zoom_env, zoom_helpers))
        assert not sent and not converted, "no zoom for missing bounds or a busy command"

    print(
        "PASS: CIRCLE-anchored CPDG; signed dx/dy offsets copied to every station;"
        " exact layer filter, one source gather, pre-run output snapshot;"
        " wall exclusions; owned, changed, closed group required for U;"
        " source curves untouched; WCS pick/zoom conversion"
    )
    print(
        "OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run,"
        " no drawing or geometry was read, and no native BOUNDARY/UNDO result was verified"
    )


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, KeyError, StopIteration) as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
