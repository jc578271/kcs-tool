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

KCS_GUI_BASELINE = 'kcs_gui : dialog {\n  label = "Nhấp đúp tên để đăng ký";\n  : row {\n    : button {\n      key = "tab_pld";\n      label = "PLD";\n      is_enabled = false;\n    }\n    : button {\n      key = "tab_cpdg";\n      label = "CPDG";\n    }\n    : button {\n      key = "tab_lt";\n      label = "Ly Trinh";\n    }\n  }\n  : row {\n    : column {\n      : text {\n        label = "Line";\n      }\n      : list_box {\n        key = "lines";\n        width = 18;\n        height = 10;\n      }\n    }\n    : column {\n      : text {\n        label = "Status";\n      }\n      : list_box {\n        key = "stat";\n        width = 22;\n        height = 10;\n      }\n    }\n    : column {\n      : toggle {\n        key = "giuak98";\n        label = "dóng TK";\n        value = "0";\n      }\n      : toggle {\n        key = "bienk98";\n        label = "biên k98";\n        value = "0";\n      }\n      : toggle {\n        key = "danhcap";\n        label = "nối nét thấp";\n        value = "0";\n      }\n    }\n  }\n  : row {\n    : spacer {\n    }\n    : button {\n      key = "close";\n      label = "Đóng";\n      is_cancel = true;\n    }\n    : button {\n      key = "scan";\n      label = "Thêm quét";\n    }\n  }\n}\n\n'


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
    if op == "function":
        # #(...) is a quoted lambda for the caller's apply/mapcar; it is data.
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
    if op == "while":
        assert len(args) >= 1, "while requires a test"
        value = None
        guard = 0
        while truth(ev(args[0])):
            for expr in args[1:]:
                value = ev(expr)
            guard += 1
            assert guard < 100000, "while did not terminate"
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
    if op == "vl-sort" and len(args) == 2:
        items = ev(args[0]) or []
        cmp = ev(args[1])
        if isinstance(cmp, list) and cmp and cmp[0] == "lambda":
            # AutoLISP is dynamically scoped: a comparator lambda sees the
            # caller's locals, which a copied helper environment would lose.
            def order(a, b):
                local = dict(env)
                local.update(zip(cmp[1], [a, b], strict=True))
                value = None
                for expr in cmp[2:]:
                    value = evaluate(expr, local, helpers)
                return value

            import functools

            def compare(a, b):
                return -1 if truth(order(a, b)) else (1 if truth(order(b, a)) else 0)

            # Native vl-sort drops an element its comparator calls equal to its
            # neighbour; a bare-key sort silently loses real rows. Mirror that
            # here so an incomplete order cannot pass offline.
            kept = []
            for item in sorted(items, key=functools.cmp_to_key(compare)):
                if kept and not truth(order(kept[-1], item)) \
                        and not truth(order(item, kept[-1])):
                    continue
                kept.append(item)
            return kept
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


def _plus(*values):
    total = values[0]
    for value in values[1:]:
        total += value
    return total


def _minus(*values):
    total = values[0]
    for value in values[1:]:
        total -= value
    return total


def _times(*values):
    total = values[0]
    for value in values[1:]:
        total *= value
    return total


def _divide(*values):
    """AutoLISP division keeps integer results when every operand is an integer."""
    total = values[0]
    for value in values[1:]:
        if isinstance(total, int) and isinstance(value, int):
            total = int(total / value)
        else:
            total = total / value
    return total


def _substr(text, start, length=None):
    """AutoLISP substr is 1-based with an optional length."""
    start = int(start)
    if start < 1 or start > len(text):
        return ""
    if length is None:
        return text[start - 1 :]
    return text[start - 1 : start - 1 + max(int(length), 0)]


def _strcase(text, which=None):
    return text.lower() if which is not None else text.upper()


def _atoi(text):
    match = re.match(r"\s*([+-]?\d+)", text)
    return int(match.group(1)) if match else 0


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
        "+": _plus,
        "-": _minus,
        "*": _times,
        "/": _divide,
        "1+": lambda a: a + 1,
        "1-": lambda a: a - 1,
        "strcat": lambda *texts: "".join(texts),
        "substr": _substr,
        "strlen": len,
        "strcase": _strcase,
        "atoi": _atoi,
        "itoa": lambda value: str(int(value)),
        "fix": lambda value: int(value),
        "expt": lambda base, power: base**power,
        "vl-string->list": lambda text: [ord(char) for char in text],
        "vl-list->string": lambda codes: "".join(chr(int(code)) for code in codes),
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
        "cp-wall-drop",
        "cp-out-here",
        "cp-out-recs",
        "bc-in",
        "bc-meet",
        "bc-union",
        "bc-area",
        "bc-cover",
        "bc-grow",
        "bc-meet",
        "cp-u-near",
        "cp-gui-names",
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
    assert 'label = "Quét";' in cpdlg and 'label = "Chạy";' not in cpdlg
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

    # One curve gather and one output snapshot. U centers come from that gather.
    assert cpdg.count("bc-gather") == 1, "one source gather"
    assert "(bc-gather box nil)" in cpdg
    assert cpdg.count("ssget") == 0, "no circle selection on the active path"
    assert '(ssget "X"' not in cpdg
    # car drops anything wider than 85% of the window, including the section
    # itself when the window is drawn around it. Cells must see those curves.
    assert "(cp-wall-drop (cadr gather) nil)" in cpdg
    assert "(cp-wall-drop (car gather)" not in cpdg
    assert cpdg.index("(cp-wall-drop ") < cpdg.index("(bc-cells ")
    assert "(bc-cells recs)" in cpdg
    assert "(cp-out-recs " in cpdg, "pre-run output snapshot"
    assert cpdg.count("(cp-out-recs ") == 1
    assert cpdg.index("(cp-out-recs ") < cpdg.index("(foreach role roles")
    assert "(cp-out-here old-out outlay cbox)" in cpdg
    assert cpdg.index("(foreach role roles") < cpdg.index("(cp-out-here ")
    assert "(cp-role-items box lays (cadr gather))" in cpdg
    assert "(cp-u-pt it)" in cpdg
    assert "(list outlay seed it)" in cpdg
    assert "(bc-cover seed cells)" in cpdg
    assert "(cp-u-near it recs)" in cpdg
    assert "(cp-bo-one pick bset outlay)" in cpdg
    assert "(cp-bo-set grp)" in cpdg and "(cp-bo-set grp cbox" not in cpdg
    assert "(cp-ask-lays " in cpdg
    assert "(foreach job jobs" in cpdg
    assert '(list "566_CPDG_LDXKC" ldx)' in cpdg
    assert '(list "566_CPDG_TC" tc)' in cpdg
    # Tim and bo stay defined, but this command does not call them.
    for absent in (
        "cp-tim-pick",
        "cp-bo-pick",
        "cp-bo-at",
        "cp-cen-keep",
        "cp-seeds",
        "bc-records",
        "cp-wall-items",
        "cp-cell-pts",
        "foreach cen anchors",
        "foreach off offs",
    ):
        assert absent not in cpdg, absent
    # The undo group opens only after a non-empty U list.
    assert "vla-EndUndoMark" in cpdg, "a leftover undo mark must be closed"
    assert cpdg.index("vla-EndUndoMark") < cpdg.index("CPDG cần UNDO All")
    assert "(null jobs)" in cpdg
    assert cpdg.index("(null jobs)") < cpdg.index('(list "_.UNDO" "_Begin")')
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

    ask = body("cp-ask-lays")
    assert "(cp-gui-pick-layer msg)" in ask and "while" not in ask, "one layer pick"
    h566 = body("c:H566")
    assert '(member *GUI-PAGE* (list "pld" "cpdg" "lt"))' in h566, "member page lt"
    for gone in (
        "cp-tim-pick",
        "cp-bo-pick",
        "cp-bo-off",
        "cp-bo-at",
        "cp-gui-trips",
        "cp-circle-wcs",
        "*CPDG-TIM*",
    ):
        assert gone not in text, gone

    rows = body("cp-gui-rows")
    assert '(list "LDXKC" "TC")' in rows and "Tim" not in rows and "Bo " not in rows
    stat = body("cp-gui-stat")
    assert '"LDXKC"' in stat and '"TC"' in stat and "Tim" not in stat
    seed = body("cp-gui-seed")
    assert "(setq *CPDG-PICK* nil)" in seed
    assert "(cp-gui-names *CPDG-LDX*)" in seed and "(cp-gui-names *CPDG-TC*)" in seed
    assert "*CPDG-TIM*" not in seed
    bind = body("cp-gui-bind")
    assert '(member lab (list "LDXKC" "TC"))' in bind
    assert "(cp-ask-lays " in bind
    assert "Enter để xong" not in bind
    pld = body("gui-seed")
    assert "Đường tự nhiên" in pld and "Tự nhiên" in pld
    boset = body("cp-bo-set")
    assert "(defun cp-bo-set (walls /" in boset and "bc-gather" not in boset
    demo = body("cp-gui-demo")
    assert '(list "LDXKC" "TC")' in demo
    assert "(cp-gui-names " in demo and "cp-gui-trips" not in demo

    env = environment()

    # Wall records: visible curves only; output layers never wall.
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
    seed = [11.0, -4.0, 0.0]
    cell_box = [[10.0, -5.0], [12.0, -3.0]]
    assert not truth(invoke("bc-in", [marker, cell_box], env, helpers))
    assert truth(invoke("bc-in", [seed, cell_box], env, helpers))
    assert not truth(invoke("bc-cover", [marker, cells], env, helpers))
    cover = invoke("bc-cover", [seed, cells], env, helpers)
    assert cover and cover[0] is sec_cell, "the bo seed selects the section cell"
    # A U wider than the median stroke is dropped from the cells, so its center
    # lies in the gap. The U box must still collect the walls it touches.
    wide = ["U", 0.0, 0.0, 20.0, 4.0]
    left = ["L", 0.0, 0.0, 2.0, 4.0]
    right = ["R", 18.0, 0.0, 20.0, 4.0]
    far = ["F", 100.0, 0.0, 101.0, 1.0]
    gap = [10.0, 2.0, 0.0]
    assert not truth(invoke("bc-cover", [gap, [[left], [right]]], env, helpers))
    near = invoke("cp-u-near", [wide, [left, right, far]], env, helpers)
    assert left in near and right in near and far not in near, near
    assert truth(invoke("bc-in", [gap, invoke("bc-union", [near], env, helpers)], env, helpers))

    triples = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]
    names = ["LDX", "TC"]
    assert invoke("cp-gui-names", [names], env, helpers) == names
    assert invoke("cp-gui-names", [triples], env, helpers) is None
    assert invoke("cp-gui-names", [None], env, helpers) is None
    assert invoke("cp-gui-rows", [], env, helpers) == ["LDXKC", "TC"]
    # Reopen H566 with layer lists. A leftover offset triple is dropped.
    gui_env = environment()
    gui_env.update({"*cpdg-ldx*": names, "*cpdg-tc*": triples, "*cpdg-pick*": 1})
    for form in helpers["cp-gui-seed"][3:]:
        evaluate(form, gui_env, helpers)
    assert gui_env["*cpdg-ldx*"] == names and gui_env["*cpdg-tc*"] is None
    assert gui_env["*cpdg-pick*"] is None
    for stale in ("old-layer", 7, [1, 2, 3], [[1, 2]], [[1, 2, 3, 4]]):
        assert invoke("cp-gui-names", [stale], env, helpers) is None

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

    # The UNDO command prints its settings line and waits there.
    # Begin/End go through undo marks. U stays a direct command, except in *error*.
    cmd_helpers = {"cp-cmd": read_form(body("cp-cmd"))}
    assert '(command "_.UNDO"' not in body("cp-cmd"), "UNDO command waits at its settings line"
    bo_try = body("cp-bo-try")
    assert '(command "_.-BOUNDARY" (trans pt 0 1) "")' in bo_try, (
        "boundary uses the point prompt only, same as bc-bo"
    )
    assert '"_A"' not in strip_lisp(bo_try), "the Advanced menu does not return"
    assert "vl-catch-all-apply" not in strip_lisp(bo_try), (
        "applied command raises bad order function"
    )

    def run_cp_cmd(tokens, have_s, in_err=False):
        direct, applied = [], []

        def command(*args):
            direct.append(list(args))

        def apply(fn, args):
            applied.append((fn, list(args)))
            return True

        cmd_env = environment()
        cmd_env.update(
            {
                "*cp-in-err*": in_err,
                "setvar": lambda *_args: None,
                "getvar": lambda _name: 0,
                "strcase": lambda text: text.upper(),
                "atoms-family": lambda _kind: ["COMMAND-S"] if have_s else [],
                "command": command,
                "vl-load-com": lambda: None,
                "vlax-get-acad-object": lambda: "acad",
                "vla-get-activedocument": lambda _doc: "doc",
                "vl-catch-all-apply": apply,
                "vl-catch-all-error-p": lambda _value: False,
            }
        )
        return invoke("cp-cmd", [tokens], cmd_env, cmd_helpers), direct, applied

    ok, direct, applied = run_cp_cmd(["_.UNDO", "_Begin"], True)
    assert truth(ok) and not direct and applied == [("vla-startundomark", ["doc"])]
    ok, direct, applied = run_cp_cmd(["_.UNDO", "_End"], True)
    assert truth(ok) and not direct and applied == [("vla-endundomark", ["doc"])]
    ok, direct, applied = run_cp_cmd(["_.U"], True)
    assert truth(ok) and direct == [["_.U"]] and not applied
    ok, direct, applied = run_cp_cmd(["_.ZOOM", "_P"], True)
    assert truth(ok) and applied == [("command-s", ["_.ZOOM", "_P"])] and not direct
    ok, direct, applied = run_cp_cmd(["_.UNDO", "_Begin"], False)
    assert truth(ok) and not direct and applied == [("vla-startundomark", ["doc"])]
    ok, direct, applied = run_cp_cmd(["_.UNDO", "_End"], True, in_err=True)
    assert truth(ok) and not direct and applied == [("vla-endundomark", ["doc"])]
    ok, direct, applied = run_cp_cmd(["_.U"], True, in_err=True)
    assert truth(ok) and not direct and applied == [("command-s", ["_.U"])]

    # ---- CPDGX: two prompts, then the shared read-only CSV export. ----
    cpdgx = body("c:CPDGX")
    raw_x = cpdgx
    code_x = strip_lisp(cpdgx)
    assert raw_x.count("(cpg-pick ") == 2, "CPDGX asks for a text/dong sample pair"
    assert "(cpg-offset (cadr txt) (cadr dong))" in raw_x
    assert "nil nil off)" in raw_x, "CPDGX passes its measured signed offset"
    assert '"566_CPDG_LDXKC"' in raw_x and '"566_CPDG_TC"' in raw_x
    assert "(cpg-export " in raw_x, "CPDGX passes its default result layers"
    assert "cpg-aea" in code, "the AEA volume step stays defined"
    for absent in (
        "entmod",
        "entdel",
        "entmake",
        "(command ",
        "vla-delete",
        "vla-put-",
        "distance",
        "UNDO",
        "SAVE",
        "QSAVE",
        "xlsx",
        "xlsm",
        "python",
    ):
        assert absent not in code_x, absent

    cpg_names = re.findall(r"\(defun (cpg-[^\s()]+) ", code)
    for name in (
        "cpg-flat",
        "cpg-station-m",
        "cpg-near",
        "cpg-bind",
        "cpg-disk",
        "cpg-dup-x",
        "cpg-aea",
        "cpg-fixed",
        "cpg-intervals",
        "cpg-to-m2",
        "cpg-cell",
        "cpg-csv",
        "cpg-safe-lay",
    ):
        assert name in cpg_names, f"missing defun: {name}"
    for name in [*cpg_names, "kg-sep", "kg-keep"]:
        helpers[name] = read_form(body(name))

    def pld_mapcar(fn, items):
        assert fn[0] == "lambda" and len(fn[1]) == 1 and len(fn) == 3, fn
        return [evaluate(fn[2], dict(env, **{fn[1][0]: item}), helpers) for item in items or []]

    def pld_sort(items, cmp):
        assert cmp == "<", cmp
        return sorted(items or [])

    env.update({"mapcar": pld_mapcar, "vl-sort": pld_sort})

    def call(name, *args):
        return invoke(name, list(args), env, helpers)

    def near(actual, expected, tol=1e-6):
        assert is_number(actual), actual
        assert abs(actual - expected) <= tol, (actual, expected)

    assert call("cpg-flat", "{\\fArial|b0;Km30+087}") == "Km30+087"
    assert call("cpg-flat", "Km 30 + 087") == "Km30+087"

    near(call("cpg-station-m", "Km30+087"), 30087)
    near(call("cpg-station-m", "Km30+763,93"), 30763.93)
    near(call("cpg-station-m", "Km30087"), 30087)
    for junk in ("30.087", "30", "hello"):
        assert call("cpg-station-m", junk) is None, junk

    assert call("cpg-near", 10, [0, 12]) == 12
    assert call("cpg-near", 5, [0, 10]) == 0
    for name in ("bc-mid", "cp-cen", "cp-u-pt", "cp-u-cell", "cp-cell-tim"):
        helpers[name] = read_form(body(name))
    side = ["o", 8.0, 1.0, 14.0, 3.0]
    section = [[["w", -8.0, 0.0, 12.0, 5.0]]]
    assert call("cpg-near", 11.0, [0.0, 20.0]) == 20.0
    assert call("cpg-bind", side, [0.0, 20.0], section) == 0.0, "a side outline stays on its section"
    assert call("cpg-bind", side, [0.0, 20.0], None) == 20.0
    assert call("cpg-disk", ["a", -1.0, -1.0, 1.0, 1.0], [0.0, 0.0], 10.0) is True
    assert call("cpg-disk", ["a", 11.0, 0.0, 12.0, 1.0], [0.0, 0.0], 10.0) is False
    assert call("cpg-disk", ["a", 9.0, 0.0, 12.0, 1.0], [0.0, 0.0], 10.0) is True
    assert call("cpg-disk", ["a", 11.0, 0.0, 12.0, 1.0], [0.0, 0.0], None) is True
    cens = call("cpg-cens", [[0.5, 9.0], [20.5, 3.0]], [0.0, 20.0], -0.5)
    hit = call("cpg-tim-near", [1.0, 0.0], cens)
    assert abs(hit[0] - 0.0) < 1e-6 and abs(hit[1] - 9.0) < 1e-6, hit
    assert call("cpg-cens", None, [0.0], 0.0) is None
    assert call("cpg-tim-near", [1.0, 0.0], [[0.0, 0.0], [20.0, 0.0]])[0] == 0.0
    assert call("cpg-own", 9.0, [0.0, 200.0], [0.0]) == 0.0
    assert call("cpg-own", 190.0, [0.0, 200.0], [0.0]) is None
    assert call("cpg-own", 190.0, [0.0, 200.0], [0.0, 200.0]) == 200.0
    assert call("cpg-own", 9.0, None, [0.0]) is None
    cen = call("cpg-cen", 0.0, [["e", 0.4, "Km", 9.0], ["e", 20.0, "Km", 3.0]], 0.0)
    assert abs(cen[0]) < 1e-6 and abs(cen[1] - 9.0) < 1e-6, cen
    assert call("cpg-disk", ["a", 8.0, 0.0, 14.0, 1.0], [0.0, 9.0], 12.0) is True
    assert call("cpg-disk", ["a", 8.0, 0.0, 14.0, 1.0], [0.0, 9.0], 10.0) is False
    assert call("cpg-x-hit", ["a", 8.0, 0.0, 14.0, 1.0], 0.0, 12.0) is True
    assert call("cpg-x-hit", ["a", 11.0, 0.0, 12.0, 1.0], 0.0, 10.0) is False
    assert call("cpg-x-hit", ["a", 8.0, 0.0, 14.0, 1.0], 0.0, None) is None
    assert truth(call("cpg-dup-x", [0.0, 1e-6]))
    assert not truth(call("cpg-dup-x", [0.0, 1e-4]))

    near(call("cpg-aea", 2, 4, 10), 30)
    assert call("cpg-fixed", 1.225, 2, ".") == "1.23"
    assert call("cpg-fixed", -1.225, 2, ".") == "-1.23"
    assert call("cpg-fixed", 1.5, 1, ",") == "1,5"
    assert call("cpg-fixed", 1000000000.1235, 3, ".") == "1000000000.124"
    assert call("cpg-cell", None, 3, ".") == ""

    rows = call("cpg-intervals", [[30087, 10, 4], [30100, 12, None]])
    assert len(rows) == 2
    assert rows[0][3] is None and rows[0][4] is None and rows[0][5] is None, rows[0]
    near(rows[1][3], 13)
    near(rows[1][4], 143)
    assert rows[1][5] is None, "a missing TC area must stay nil, not zero"

    # A single KL slice: the pair interval still applies, and the unused volume stays nil.
    rows = call("cpg-intervals", [[30087, 10, None], [30100, 12, None]])
    assert len(rows) == 2
    near(rows[1][3], 13)
    near(rows[1][4], 143)
    assert rows[1][5] is None, "the unused KL volume must stay nil"

    assert call("cpg-safe-lay", "566_CPDG_TC", ",") == "566_CPDG_TC"
    for bad in ("TC,K", 'a"b', "a\nb", "=x", "+x", "-x", "@x", ""):
        assert call("cpg-safe-lay", bad, ",") is None, bad

    area, unit, warn = call("cpg-to-m2", 2e6, 4)
    near(area, 2)
    assert unit == "m2" and warn is None
    area, unit, warn = call("cpg-to-m2", 2e4, 5)
    near(area, 2)
    assert unit == "m2"
    area, unit, warn = call("cpg-to-m2", 2, 6)
    near(area, 2)
    assert unit == "m2" and warn is None
    area, unit, warn = call("cpg-to-m2", 2, 0)
    near(area, 2)
    assert unit == "m2" and truth(warn)
    area, unit, warn = call("cpg-to-m2", 2, 1)
    near(area, 2)
    assert unit == "raw" and truth(warn)

    assert call("cpg-csv", ["Km30+763,93", "1.5"], ",") == '"Km30+763,93",1.5'
    assert call("cpg-csv", ['a"b'], ",") == '"a""b"'

    # ---- Ly Trinh tab: third page token, dialog, and the KL-list export. ----
    assert '(setq *GUI-PAGE* (if (= *GUI-PAGE* "cpdg") "pld" "cpdg"))' not in h566, (
        "the tile stores the page; no two-way flip"
    )
    assert "lt-gui-seed" in h566

    assert 'key = "tab_lt"' in dcl_text and "lt_gui : dialog {" in dcl_text
    gui_part, lt_part = dcl_text.split("lt_gui : dialog {", 1)
    cpdlg_part = gui_part[len(KCS_GUI_BASELINE) :]
    assert cpdlg_part.count('label = "Quét";') == 1, "CPDG keeps one Quét label"
    assert 'label = "Tính";' in lt_part, "the Ly Trinh run button says Tính"
    assert 'key = "tab_lt";' in lt_part, "the Ly Trinh dialog keeps its own tab"
    lt_tab = lt_part[lt_part.index('key = "tab_lt";') :][:120]
    assert "is_enabled = false;" in lt_tab, "the current tab is disabled"
    assert dcl_text.count("is_enabled = false;") == 3, "one disabled tab per dialog"
    assert 'key = "tab_lt"' in KCS_GUI_BASELINE, "the baseline carries the new button"

    lt_rows = body("lt-gui-rows")
    for lab in ("Lý trình", "Dóng TK", "KL", "Bán kính"):
        assert f'"{lab}"' in lt_rows, lab
    assert '"Tim tuyến"' not in lt_rows
    assert lt_rows.index('"Lý trình"') < lt_rows.index('"Dóng TK"') < lt_rows.index('"KL"')
    assert lt_rows.index('"KL"') < lt_rows.index('"Bán kính"')

    lt_bind = body("lt-gui-bind")
    assert lt_bind.count("(cpg-pick ") == 2, "Lý trình and Dóng TK retain sample entities"
    assert "(cp-ask-lays " not in lt_bind, "layer-only registration cannot measure an offset"
    assert "*LT-TEXT-SAMPLE*" in lt_bind and "*LT-DONG-SAMPLE*" in lt_bind
    assert "(cpg-offset " in lt_bind, "radius registration requires a calibrated sample pair"
    assert "(tb-pick " in lt_bind and "while" in lt_bind, "KL loops until Enter"
    assert "*LT-TIM*" not in lt_bind and "cpg-cens" in lt_bind
    assert "(entsel " not in lt_bind and "(getpoint " in lt_bind, (
        "the radius is a click measured from (dóng X, text Y)"
    )
    assert "while" not in ask, "one layer pick"

    lt_run = body("lt-gui-run")
    assert "(cpg-export " in lt_run
    assert "*LT-RAD* off)" in lt_run and "*LT-CEN*" not in lt_run
    assert "(cpg-offset " in lt_run, "Tính rechecks sample calibration before asking for a zone"
    assert "(getpoint " in lt_run and "(getcorner " in lt_run, "Tính still scans a zone"
    for absent in ("c:CPDG", "cp-ask-lays", "(entsel ", "(getdist "):
        assert absent not in lt_run, absent

    gui_act = body("gui-actions")
    cp_act = body("cp-gui-actions")
    lt_act = body("lt-gui-actions")
    for act in (gui_act, cp_act, lt_act):
        assert "setq *GUI-PAGE*" in act, "each tab stores its page"
    assert '\\"cpdg\\"' in gui_act and '\\"lt\\"' in gui_act
    assert '\\"pld\\"' in cp_act and '\\"lt\\"' in cp_act
    assert '\\"pld\\"' in lt_act and '\\"cpdg\\"' in lt_act
    assert "lt_gui" in body("gui-show")

    export = body("cpg-export")
    code_e = strip_lisp(export)
    assert export.count("(cp-ask-lays ") == 0, "the export never asks again"
    for token in (
        "bc-lay-str",
        "bc-records",
        "(bc-lay-str kl",
        "(bc-records kl",
        "tb-closed-p",
        "vlax-curve-getArea",
        "vl-load-com",
        "bc-ent-box",
        "bc-mid",
        "cpg-near",
        '(getvar "INSUNITS")',
        '(vl-registry-read "HKEY_CURRENT_USER\\\\Control Panel\\\\International" "sList")',
        '(vl-registry-read "HKEY_CURRENT_USER\\\\Control Panel\\\\International" "sDecimal")',
        "getfiled",
        "(open ",
        "(write-line ",
        "(close ",
        '"sep="',
        "XLINE",
        "RAY",
        "trùng X",
        "cpg-safe-lay",
    ):
        assert token in export, token
    # Row order is fixed before the interval step that applies the AEA formula.
    assert "bc-meet" in export, "a scan window keeps only what it meets"
    assert "(if stop (princ stop))" in export, "a refused export must say why"
    assert "(foreach t " not in export and " m t " not in export, "T cannot be a local"
    assert "vl-sort" in export, "rows are sorted before the CSV"
    assert "cpg-intervals" not in export, "the CSV writes areas, not length or volume"
    assert '"L (m)"' not in export and '"Ghi chu"' not in export
    assert export.index("cpg-safe-lay") < export.index("getfiled"), "safe names precede the file"
    for absent in (
        "entmod",
        "entdel",
        "entmake",
        "(command ",
        "vla-delete",
        "vla-put-",
        "distance",
        "UNDO",
        "SAVE",
        "QSAVE",
        "xlsx",
        "xlsm",
        "python",
    ):
        assert absent not in code_e, absent

    print(
        "PASS: CPDG seeds each open U center on its own LDXKC or TC layers;"
        " exact layer filter, one source gather, pre-run output snapshot;"
        " wall exclusions; owned, changed, closed group required for U;"
        " source curves untouched; WCS pick/zoom conversion;"
        " CPDGX reads dóng X and closed outlines and writes a read-only CSV;"
        " station grammar, X binding, AEA intervals, units, locale separators;"
        " the Ly Trinh tab writes one CSV for a picked KL list, and every KL"
        " layer keeps its own blank-or-area and interval volume"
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
