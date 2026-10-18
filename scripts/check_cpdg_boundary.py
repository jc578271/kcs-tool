"""Offline source/helper checks; never load AutoCAD or read a drawing.

Run: uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
The bounded evaluator below supports only the decision helpers exercised here.
It is not AutoLISP or a model of native BOUNDARY/UNDO geometry or restoration.
"""

from pathlib import Path
import re
import sys

SRC = Path(__file__).resolve().parents[1] / "autolisp" / "hoang_566.lsp"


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
    start = code.index(f"(defun {name} ")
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
    if op in ("and", "or"):
        value = True if op == "and" else None
        for expr in args:
            value = ev(expr)
            if truth(value) == (op == "or"):
                break
        return value
    if op in ("progn", "foreach"):
        value = None
        sequence = [None] if op == "progn" else (ev(args[1]) or [])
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


def environment():
    return {
        "nil": None,
        "t": True,
        "=": lambda a, b: a == b,
        ">=": lambda a, b: a >= b,
        ">": lambda a, b: a > b,
        "logand": lambda a, b: a & b,
        "length": lambda items: len(items or []),
        "not": lambda value: not truth(value),
        "null": lambda value: not truth(value),
        "list": lambda *items: list(items),
        "car": lambda items: items[0] if items else None,
        "cadr": lambda items: items[1] if items and len(items) > 1 else None,
        "cdr": lambda items: items[1] if isinstance(items, tuple) else items[1:] if items else None,
        "assoc": lambda key, items: next((pair for pair in items if pair[0] == key), None),
        "cons": lambda item, items: [item, *(items or [])],
        "reverse": lambda items: list(reversed(items or [])),
        "bc-lay-has": lambda layer, layers: any(layer.upper() == x.upper() for x in layers),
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

    names = ("cp-u-span", "cp-wall-items", "cp-undo-ready", "cp-undo-close")
    helpers = {name: read_form(body(name)) for name in names}
    cpdg = body("c:CPDG")
    assert cpdg.count("(cp-undo-close ") == 3, "all exits must share the guard"
    assert '"_.U"' not in cpdg and '(command "_.UNDO"' not in cpdg, "no unguarded undo"
    assert "(cp-undo-close uopen chg (= nmade 0))" in cpdg
    assert "(if (and (numberp nmade) (> nmade 0)) (setq chg T))" in cpdg
    assert "(and nmade (> nmade 0))" in cpdg, "error exit must count made outlines"
    assert cpdg.count('(vl-some \'(lambda (name) (tblsearch "LAYER" name)) newlays)') == 2
    # One drawing-wide pass per role; cells and seeds reuse those records.
    assert cpdg.count("(bc-records ldx)") == 1 and cpdg.count("(bc-records tc)") == 1
    assert "(cp-role-items box ldx ldx-rec)" in cpdg
    assert "(cp-role-items box tc tc-rec)" in cpdg
    assert cpdg.count("(bc-records ") == 2, "roles must not be gathered per cell"
    assert cpdg.count("(bc-gather ") == 1, "only the per-job output-layer check may gather"
    assert '(list "566_CPDG_LDXKC" ldx cell ldx-rec)' in cpdg
    assert '(list "566_CPDG_TC" tc cell tc-rec)' in cpdg
    assert "(setq wide (cp-wall-items recs cbox src-lays cell))" in cpdg
    assert "(cp-cell-pts cell src-lays)" in cpdg
    assert "(cp-bo-set grp)" in cpdg and "(cp-bo-set grp cbox" not in cpdg
    # The per-pick loop must not prepare a ring it never consumes.
    assert "cp-ring" not in cpdg and "cp-curve-segs" not in cpdg, "unused ring preparation"
    # Walls belong to the job's cell, so one collection per job, before the U-center loop.
    assert cpdg.index("(cp-wall-items recs cbox src-lays cell)") < cpdg.index("(foreach pt pts"), (
        "cell walls recomputed per U center"
    )
    # Stage markers name the last reached phase when a manual run stalls.
    assert cpdg.count("(cp-stage ") == 8, "stage markers"
    records = body("bc-records")
    assert records.count('(ssget "X"') == 1 and "bc-meet" not in records
    assert "bc-gather" not in body("cp-role-items"), "role scan must reuse records"
    assert "bc-gather" not in body("cp-wall-items"), "cell scan must reuse records"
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
    rows = body("cp-gui-rows")
    assert '(list "U LDXKC" "U TC")' in rows and "Đường tự nhiên" not in rows
    seed = body("cp-gui-seed")
    assert "(setq *CPDG-PICK* nil)" in seed
    bind = body("cp-gui-bind")
    assert "(nth *CPDG-PICK* (cp-gui-rows))" in bind
    assert '(member lab (list "U LDXKC" "U TC"))' in bind
    assert "*CPDG-GND*" not in bind and "(1- *CPDG-PICK*)" not in bind
    pld = body("gui-seed")
    assert "Đường tự nhiên" in pld and "Tự nhiên" in pld
    boset = body("cp-bo-set")
    assert "(defun cp-bo-set (walls /" in boset and "bc-gather" not in boset
    scan = body("cp-role-items")
    assert "(cp-u-span" in scan and "tb-lwverts" in scan and "tb-heavyverts" in scan
    assert "cp-curve-segs" not in scan and "tb-segs" not in scan
    assert "Chưa xác nhận hoàn tác" in cpdg and "gõ U để hoàn tác nhóm" not in cpdg

    env = environment()
    for n in range(8):
        assert truth(invoke("cp-u-span", [[None] * n], env, helpers)) == (n >= 4)
    for ctl in range(64):
        assert truth(invoke("cp-undo-ready", [ctl], env, helpers)) == (
            bool(ctl & 1) and not ctl & 10
        )

    # Evaluate the actual wall helper over one pre-gathered record list.
    # A per-cell host gather would raise here, so the old repeated-scan path fails.
    items = [
        ["u", 0, 0, 2, 2],
        ["cap", 0, 2, 2, 2],
        ["foreign", 0, 0, 2, 2],
        ["far", 100, 100, 102, 102],
    ]
    layers = {"u": "U#1", "cap": "u#1", "foreign": "U21", "far": "U#1"}

    def no_gather(*_args):
        raise AssertionError("per-cell drawing-wide gather")

    def meet(record, box):
        (x0, y0), (x1, y1) = box
        return not (record[3] < x0 or record[1] > x1 or record[4] < y0 or record[2] > y1)

    env.update(
        {
            "bc-gather": no_gather,
            "bc-meet": meet,
            "entget": lambda name: [(8, layers[name])],
        }
    )
    cell = items[:1]
    box = [[0, 0], [2, 2]]
    walls = invoke("cp-wall-items", [items, box, ["U#1"], cell], env, helpers)
    assert [item[0] for item in walls] == ["u", "cap"], "foreign layer and far box stay out"
    assert not invoke("cp-wall-items", [items, box, None, cell], env, helpers)
    # A nonempty role with missing or nonintersecting cached records falls back
    # to the cell's own U records, never to a drawing-wide scan.
    assert invoke("cp-wall-items", [None, box, ["U#1"], cell], env, helpers) is cell
    assert invoke("cp-wall-items", [items, [[9, 9], [10, 10]], ["U#1"], cell], env, helpers) is cell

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
                "numberp": lambda value: isinstance(value, (int, float)),
                "caddr": lambda items: items[2],
                "cadddr": lambda items: items[3],
                "/=": lambda a, b: a != b,
                "+": lambda a, b: a + b,
                "-": lambda a, b: a - b,
                "*": lambda a, b: a * b,
                "abs": abs,
                "max": max,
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
        "PASS: BO-only CPDG; syntax/BOM/CRLF; native U gate; exact role walls;"
        " owned, changed, closed group required for U;"
        " source records reused; WCS-to-UCS zoom command points"
    )
    print(
        "OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run,"
        " no drawing or geometry was read, and no restoration was verified"
    )


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, KeyError, StopIteration) as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
