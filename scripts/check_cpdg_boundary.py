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


class VlaxSymbol(str):
    """An evaluated VLAX constant such as :vlax-true.

    Native vla-get-* returns these Boolean symbols; only vlax-get returns the
    numeric -1/0. Keeping them distinct makes a comparison with the raw number
    fail, so the numeric-literal defect cannot pass offline.
    """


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
    if op == "repeat":
        value = None
        for _ in range(ev(args[0])):
            for expr in args[1:]:
                value = ev(expr)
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
    if op in ("vla-getxdata", "vla-getwidth"):
        # Native ActiveX writes its two output symbols in the caller's scope.
        obj, argument, first_name, second_name = values
        env[first_name], env[second_name] = env[op](obj, argument)
        return None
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
        # Unset AutoLISP globals read as nil: the log tag falls back to CPDG.
        "*cp-log-tag*": None,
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
        "equal": lambda a, b, fuzz=None: (
            abs(a - b) <= fuzz if fuzz is not None and is_number(a) and is_number(b)
            else a == b
        ),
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

    def create(name, _aci=None):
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


def case_registration_circle_sources():
    """Annotation circles stay readable as markers, never as engineering sources."""
    import copy
    import check_kl_export as kl

    d = kl.Drawing()
    d.add("guide", "LINE", "DONG", (0.0, 0.0, 0.0, 90.0))
    d.add("station", "TEXT", "LYTRINH", (-1.0, 89.0, 1.0, 91.0),
          text="Km35+0.00", text_x=0.0)
    assert kl.register_guide(d, "guide", "station")
    d.add("area", "LWPOLYLINE", "KL", (-1.0, 88.0, 1.0, 90.0),
          closed=True, area=12.5)
    d.add("ordinary", "CIRCLE", "WALL", (-2.0, 87.0, 2.0, 91.0), area=7.0)
    d.ents["ordinary"]["pairs"].extend([(10, [0.0, 89.0, 0.0]), (40, 2.0)])
    d.add("unowned", "CIRCLE", "h566_VongTron", (-5.0, 85.0, 5.0, 95.0), area=9999.0)
    d.ents["unowned"]["pairs"].extend([(10, [0.0, 90.0, 0.0]), (40, 5.0)])
    annotations = {n for n, ent in d.ents.items()
                   if ent["lay"].upper() == "H566_VONGTRON"}
    before = copy.deepcopy(d.ents)
    h, e, out = kl.drawing_host(d)
    for name in ("cp-gui-lay-of", "cp-gui-pick-layer"):
        h[name] = kl.ev.read_form(kl.load_source()(name))
    invoke = lambda name, *args: kl.ev.invoke(name, list(args), e, h)
    base_catch = e["vl-catch-all-apply"]

    def catch(fn, args=None):
        if fn == "bc-ent-box" or fn.startswith("vlax-curve-"):
            assert not args or args[0] not in annotations, (fn, args)
        return base_catch(fn, args)

    e["vl-catch-all-apply"] = catch
    box = [[-20.0, -10.0], [20.0, 110.0]]
    for gui in (None, True):
        e.update({"*gui-from*": gui, "*gui-zone*": [kl.Ename(n) for n in d.ents]})
        for layers in (None, ["KL", "WALL", "H566_vongtron"]):
            gathered = invoke("bc-gather", box, layers)
            for records in gathered:
                names = {r[0] for r in records or []}
                assert "ordinary" in names and "area" in names, names
                assert not names.intersection(annotations), names
                walls = invoke("cp-bo-set", records)
                wall_names = {e["ssname"](walls, i) for i in range(e["sslength"](walls))}
                assert wall_names == names, (wall_names, names)
        assert not invoke("bc-records", ["H566_vongtron"])
        records = invoke("bc-records", ["KL", "WALL", "h566_VongTron"])
        assert {r[0] for r in records} == {"area", "ordinary"}, records
        assert len(invoke("cp-reg-dongs", None, ["LYTRINH"])) == 1
        for n in annotations:
            # A marker tap is refused by role and re-asked, never called hidden:
            # its layer is visible, so LAYON/THAW would be a false instruction.
            out.notes.clear()
            out.picks = [[kl.Ename(n), [0.0, 90.0]]]
            assert invoke("cp-gui-lay-of", out.picks[0]) == "*CPDG-RETRY*"
            assert invoke("cp-lay-visible-p", d.ents[n]["lay"]), n
            notes = " ".join(str(note) for note in out.notes)
            assert "H566" in notes and "LAYON/THAW" not in notes, notes
            for textp in (None, True):
                # The re-ask is part of the pick: Enter, not the marker, ends it.
                out.picks = [[kl.Ename(n), [0.0, 90.0]], None]
                assert invoke("cpg-pick", "source", textp) is None
                assert not out.picks, (n, textp, out.picks)
            for source, textp, layer in (("station", True, "LYTRINH"),
                                         ("guide", None, "DONG")):
                out.picks = [[kl.Ename(n), [0.0, 90.0]],
                             [kl.Ename(source), [0.0, 90.0]]]
                assert invoke("cpg-pick", "source", textp) == [layer, kl.Ename(source)]
                assert not out.picks, (n, source, out.picks)
            out.picks = [[kl.Ename(n), [0.0, 90.0]],
                         [kl.Ename("guide"), [0.0, 90.0]]]
            assert invoke("cp-gui-pick-layer", "source") == "DONG"
            assert not out.picks, (n, out.picks)
        out.lines.clear()
        invoke("cpg-export", ["LYTRINH"], ["KL"], None, 20.0)
        baseline = kl.row(out.lines)
        assert baseline == ["Km35+0.00", "35000.000", "12.500"], baseline
        out.lines.clear()
        invoke("cpg-export", ["LYTRINH", "H566_vongtron"],
               ["KL", "H566_vongtron"], None, 20.0)
        cells = kl.row(out.lines)
        assert cells[:3] == baseline and cells[3] == "", cells
    assert d.ents == before and not out.created and not out.edmods
    print("PASS: annotation excluded before source geometry reads; ordinary CIRCLE retained; "
          "all-layer/selected-layer boundary sets and KL values unchanged; markers readable")


def main() -> None:
    case_registration_circle_sources()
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
        "cp-undo-ready",
        "cp-undo-close",
        "cp-mat-aci",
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
    # Đăng ký and the one shared radius input both live on Lý trình; the object
    # tabs only read the stored radius. The retired CPDG dialog must stay gone.
    assert "cpdg_gui : dialog" not in dcl_text, "no separate CPDG dialog"
    station_dcl = dcl_text.split("kcs_gui : dialog")[0]
    assert 'key = "op_dangky"' in station_dcl and 'label = "Đăng ký"' in station_dcl
    assert 'key = "v_rad"' in station_dcl, "Lý trình owns the radius input"
    assert 'key = "f_rad"' in station_dcl, "Lý trình owns the radius edit button"
    assert 'key = "op_giuak98"' not in dcl_text, "old dóng TK button is gone"
    assert dcl_text.count('key = "v_rad"') == 1, "one shared radius input"
    assert dcl_text.count('key = "f_rad"') == 1, "one radius edit button"
    # Register stays on Lý trình; only Draw joins Vẽ hình.
    kcs_dcl = dcl_text.split("kcs_gui : dialog")[1].split("lt_gui : dialog")[0]
    assert 'key = "op_dongtk"' in kcs_dcl, "Vẽ hình owns Draw TK"
    assert 'label = "Vẽ dóng TK"' in kcs_dcl, "Draw TK label"
    assert 'key = "op_dongtk"' not in station_dcl, "Register page has no Draw"
    assert 'key = "op_dangky"' not in kcs_dcl, "Vẽ hình has no Register"
    assert dcl_text.count('key = "op_dongtk"') == 1, "one Draw TK button"
    assert dcl_text.count('key = "op_dangky"') == 1, "one Register button"
    # Draw is wired through the same one-command dispatch as the other pages.
    assert '(action_tile "op_dongtk" "(gui-request \\"pld\\" \\"dongtk\\" \\"op\\")")' \
        in body("gui-actions")
    op = body("gui-op")
    assert '"dongtk"' in op and "(c:H566DONGTK)" in op, "whitelist and dispatch"
    dong = body("c:H566DONGTK")
    assert "cp-reg-recs" in dong and "tb-line-data" in dong
    for gone in ("cp-st-dongs", "cp-st-resolve", "cpg-off", "bc-records",
                 "_.EXTEND", "_.COPY"):
        assert gone not in dong, "Draw must not rediscover the source: " + gone

    cpdg = body("cp-bo-run")
    assert '(cp-bo-run "CPDG")' in body("c:CPDG"), "CPDG names its own mode"
    assert '(cp-bo-run "K98")' in body("c:BOK98"), "bo k98 names its own mode"
    assert cpdg.count("(cp-undo-close ") >= 2, "all exits must share the guard"
    assert '"_.U"' not in cpdg and '(command "_.UNDO"' not in cpdg, "no unguarded undo"
    # DAP keeps its true Taluy/bottom midpoint, mandatory sources and tim/R view.
    assert "cp-dap-off" not in text and "cp-gap-pt" not in text, "no guessed offset"
    run_forms = list(walk(read_form(cpdg)))
    assert ["cp-dap-pt", "cell", "pick", "recs",
            ["list", "it", ["nth", 4, "job"]]] in run_forms, (
        "DAP retains the actual Taluy and hit bottom in its local boundary set")
    assert ["setq", "seed", ["list", ["car", "seed"],
            ["/", ["+", ["cadr", "seed"], ["cadr", "hit"]], 2.0], 0.0]] in list(
        walk(read_form(body("cp-dap-jobs")))), "DAP uses the actual gap midpoint"
    assert ["cp-cmd", ["list", "_.ZOOM", "_C",
            ["trans", ["cp-xy", ["nth", 3, "job"]], 0, 1],
            ["*", 2.0, "*cpdg-rad*"]]] in run_forms, (
        "DAP zooms at the registered station with full input radius")
    zoom_pt = body("cp-zoom-pt")
    assert "VIEWSIZE" not in zoom_pt and "SCREENSIZE" not in zoom_pt
    assert "cp-union-flat b" in zoom_pt and "cp-item-box grp" in zoom_pt
    assert "cp-st-cens" not in text, "the radius-filtered scanner is gone"
    # The run label is a dynamic local: every exit restores it without a sticky
    # global, and DAP worker lines name the run instead of saying CPDG.
    assert "*cp-log-tag*" in read_form(cpdg)[2], "the run label must be a local"
    assert "oldtag" not in cpdg, "no sticky global save/restore"
    assert '(strcat "\\n" (cp-tag) ' in cpdg, "worker prefixes name the run"
    assert '"\\nCPDG' not in cpdg, "a DAP run must never report CPDG"
    # Coverage is a DCS measurement: the raw view values form the rectangle and
    # every WCS seed/wall corner is transformed 0 -> 2 before comparing.
    assert "cp-nearest-wall" not in text, "a bbox gap is not a wall distance"
    assert "VIEWSIZE" in body("cp-view-rect") and "SCREENSIZE" in body("cp-view-rect")
    assert "0 2)" in body("cp-dcs-pt"), "coverage transforms WCS to DCS"
    assert "cp-dcs-pt" in body("cp-cover-all") and '"unavailable"' in body("cp-cover-all")
    assert "cp-dap-say" in cpdg and 'cover "clipped"' in cpdg, (
        "a measured clip must skip native BOUNDARY")
    assert '"unavailable"' in body("cp-dap-say"), "an unreadable view is reported"
    # One resolver, two consumers: Đăng ký scans the source layer and writes
    # H566REG markers; Vẽ hình and Tính KL read only those markers.
    for name in ("cp-st-resolve", "cp-st-dongs", "cp-reg-recs",
                 "cp-reg-dongs", "cp-reg-cens", "cp-reg-xdata"):
        assert "defun %s " % name in text, name
    scan = body("cp-st-dongs")
    assert "(bc-records dlay)" in scan and "(cp-st-gs recs)" in scan
    assert "(setq *ST-EV* (cp-st-ev box tlay))" in scan
    assert "(cp-st-resolve box tlay gs)" in scan
    # The registered reader is a projection of validated V2 pairs, never a
    # resolver replay: no source evidence, station scan or live calibration.
    dongs = body("cp-reg-dongs")
    assert "(setq marks (cp-reg-marks))" in dongs and "(cp-reg-recs marks)" in dongs
    assert "cp-st-resolve" not in dongs
    assert "cp-st-ev" not in dongs and "(cpg-off)" not in dongs
    for name in ("cp-bo-run", "c:BIENK98", "c:DANHCAP", "lt-gui-run"):
        assert "(cpg-off)" not in body(name), name
        assert "(cpg-tk-off)" not in body(name), name
    reg = body("c:GIUAK98")
    assert "(cp-reg-one (cadr row) (caddr row))" in reg, "Register writes markers"
    for gone in ("_.EXTEND", "_.TRIM", "tb-poly-data", "tb-line-data",
                 "(entmake", "(entmod"):
        assert gone not in reg, "Register still manipulates geometry: " + gone
    assert "cp-reg-dongs box txtlay" in cpdg, "CPDG reads markers"
    export = body("cpg-export")
    assert '"XLINE"' not in export and '"RAY"' not in export, "no ray scan"
    assert export.count("(cp-reg-dongs box tlay)") == 1
    assert "(cp-reg-recs)" not in export, "reuse one registered-row scan"
    assert export.split(")")[0].count("dlay") == 0, "cpg-export dropped dlay"

    ask = body("cp-ask-lays")
    assert "(cp-gui-pick-layer msg)" in ask and "while" not in ask, "one layer pick"
    h566 = body("c:H566")
    assert '(member *GUI-PAGE* (list "station" "pld" "kl"))' in h566, "page list"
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

    pld = body("gui-seed")
    assert "K98 LDXKC" in pld and "K98 TC" in pld, "old K98 roles fold into one list"
    boset = body("cp-bo-set")
    assert "(defun cp-bo-set (walls /" in boset and "bc-gather" not in boset
    demo = body("cp-gui-demo")
    assert "(cp-role-pts " in demo and "cp-gui-trips" not in demo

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
            "h566-read": lambda name, codes: [p for p in ents.get(name, []) if p[0] in codes],
            "tblsearch": lambda table, name: tabs.get(name),
        }
    )
    walls = invoke("cp-wall-drop", [records, "TIM-MARK"], env, helpers)
    assert [item[0] for item in walls] == ["sec", "good2"], walls
    assert invoke("cp-wall-drop", [None, "tim-mark"], env, helpers) is None
    assert invoke("cp-wall-drop", [[], "tim-mark"], env, helpers) is None

    snapshot = [["out1", 0, 0, 1, 1]]
    assert truth(invoke("cp-out-here", [snapshot, [0.5, 0.5, 0.0]], env, helpers))
    assert not truth(invoke("cp-out-here", [snapshot, [1.5, 1.5, 0.0]], env, helpers))
    assert not truth(invoke("cp-out-here", [[], [0.5, 0.5, 0.0]], env, helpers))
    outs = invoke("cp-out-recs", [records, ["566_CPDG_LDXKC", "566_CPDG_TC"]],
                  env, helpers)
    assert [item[0] for item in outs] == ["out1", "out2"]
    assert truth(invoke("cp-out-here", [outs, [0.5, 0.5, 0.0]], env, helpers))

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
        # The shared worker computes its material layer pair before this block.
        env["outlays"] = list(targets)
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
    assert '"_A" "_B" "_N" bset' in bo_try, (
        "boundary passes an explicit boundary set"
    )
    bo_forms = list(walk(read_form(bo_try)))
    assert ["cp-cmd", ["list", "_.-BOUNDARY", "_A", "_B", "_N", "bset", "", "",
            ["trans", "pt", 0, 1], ""]] in bo_forms, (
        "native BOUNDARY stays behind the shared command wrapper")
    for form in bo_forms:
        if form and form[0] == "vl-catch-all-apply":
            assert form[1] not in (["quote", "command"], ["function", "command"],
                                   ["quote", "command-s"], ["function", "command-s"]), (
                "only diagnostics, not direct native commands, may be applied here")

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

    # ---- CPDGX: one station-layer pick, then registered read-only CSV export. ----
    cpdgx = body("c:CPDGX")
    raw_x = cpdgx
    code_x = strip_lisp(cpdgx)
    assert raw_x.count("(cpg-pick ") == 1, "CPDGX asks only for a station layer"
    assert "cpg-offset" not in code_x and "cpg-off" not in code_x
    assert '(list "566_CPDG_LDXKC" "566_CPDG_TC") nil nil)' in raw_x, \
        "CPDGX exports registered rows without a live offset"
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

    # ---- Vẽ hình / Tính KL read registered guides only. ----
    for gone in ("lt-gui-bind", "cp-gui-actions"):
        assert "defun %s " % gone not in text, gone
    lt_run = body("lt-gui-run")
    assert "(cpg-export tlay klays box *CPDG-RAD*)" in lt_run, "registered export"
    assert "cpg-off" not in lt_run, "Tính KL reads no live calibration"
    assert "lt_gui" in body("gui-show")
    for page in ("station", "pld", "kl"):
        assert f'"{page}"' in body("gui-actions") + body("lt-gui-actions") + h566, page

    export = body("cpg-export")
    code_e = strip_lisp(export)
    assert export.count("(cp-ask-lays ") == 0, "the export never asks again"
    for token in (
        "bc-lay-str",
        "bc-records",
        "(cp-st-visible-lays kl)",
        "(bc-lay-str keep",
        "(bc-records kl",
        "tb-closed-p",
        "vlax-curve-getArea",
        "vl-load-com",
        "bc-ent-box",
        "bc-mid",
        "cpg-near",
        "cp-reg-dongs",
        '(getvar "INSUNITS")',
        '(vl-registry-read "HKEY_CURRENT_USER\\\\Control Panel\\\\International" "sList")',
        '(vl-registry-read "HKEY_CURRENT_USER\\\\Control Panel\\\\International" "sDecimal")',
        "getfiled",
        "(open ",
        "(write-line ",
        "(close ",
        '"sep="',
        "trùng X",
        "cpg-safe-lay",
    ):
        assert token in export, token
    assert "XLINE" not in export and "RAY" not in export, "no ray scan"
    assert "cp-reg-marks" not in strip_lisp(body("cp-reg-recs")), \
        "pair validation must not rescan an empty marker index"
    assert '(cons 8 "H566_*")' in body("cp-reg-marks"), "restrict marker selection layers"
    assert "H566REG" in body("cp-reg-app-of"), "one app-name reader"
    assert "H566REG" in body("cp-reg-xdata")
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
