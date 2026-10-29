"""Offline source/helper checks; never load AutoCAD or read a drawing.

Run: uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
The bounded evaluator below supports only the decision helpers exercised here.
It is not AutoLISP and is not a model of native BOUNDARY/UNDO geometry or restoration.
"""

from pathlib import Path
import math
import ntpath
import os
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "autolisp" / "hoang_566.lsp"
DCL = ROOT / "autolisp" / "hoang_566.dcl"
BOM = b"\xef\xbb\xbf"
MANIFEST = "*H566-MODULES*"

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


def read_lisp_file(path):
    """One BOM, CRLF only, UTF-8; return the text without the BOM."""
    path = Path(path)
    raw = path.read_bytes()
    assert raw.startswith(BOM), f"{path}: one UTF-8 BOM required"
    assert raw.count(BOM) == 1, f"{path}: exactly one UTF-8 BOM required"
    assert raw.count(b"\n") == raw.count(b"\r\n"), f"{path}: CRLF only"
    assert b"\r" not in raw.replace(b"\r\n", b""), f"{path}: lone CR is not allowed"
    try:
        return raw[len(BOM):].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AssertionError(f"{path}: not valid UTF-8") from exc


def top_forms(code):
    """Spans of depth-zero forms in stripped text (length-preserving)."""
    spans, start, depth = [], None, 0
    for index, char in enumerate(code):
        if char == "(":
            if depth == 0:
                start = index
            depth += 1
        elif char == ")":
            depth -= 1
            assert depth >= 0, "unexpected closing parenthesis"
            if depth == 0:
                assert start is not None, "closing parenthesis without a form"
                spans.append((start, index + 1))
                start = None
    assert depth == 0, "unbalanced Lisp"
    return spans


def top_level_inventory(code, text):
    """Depth-zero defun names and every other depth-zero form, in order."""
    defuns, others = [], []
    for start, end in top_forms(code):
        form = read_form(text[start:end])
        if isinstance(form, list) and form and form[0] == "defun":
            defuns.append(form[1])
        else:
            others.append(text[start:end])
    return defuns, others


def parse_manifest(entry_text, entry):
    """The one literal depth-zero *H566-MODULES* assignment, in order."""
    code = strip_lisp(entry_text)
    found = []
    for start, end in top_forms(code):
        form = read_form(entry_text[start:end])
        if (isinstance(form, list) and len(form) > 1
                and form[0] == "setq" and form[1] == MANIFEST.lower()):
            found.append(form)
    assert len(found) == 1, (
        f"{entry}: exactly one depth-zero {MANIFEST} assignment required")
    form = found[0]
    assert len(form) == 3, f"{entry}: {MANIFEST} must be one literal quoted list"
    value = form[2]
    assert (isinstance(value, list) and len(value) == 2 and value[0] == "quote"), (
        f"{entry}: {MANIFEST} must be a literal quoted list, not a computed value")
    items = value[1]
    assert isinstance(items, list) and items, f"{entry}: {MANIFEST} must not be empty"
    modules = []
    for item in items:
        assert isinstance(item, Text), f"{entry}: {MANIFEST} entries must be strings"
        modules.append(str(item))
    return modules


def windows_key(path):
    return os.path.normcase(os.path.normpath(str(path)))


def module_path(module, entry_dir):
    """Validate one relative manifest entry and resolve it inside the tree."""
    assert isinstance(module, str) and module.strip(), "module entry must be a nonempty string"
    normalized = module.replace("\\", "/")
    assert not normalized.startswith("/"), f"absolute module path: {module}"
    assert not re.match(r"^[A-Za-z]:", normalized), f"drive module path: {module}"
    assert ":" not in normalized, f"invalid module path: {module}"
    parts = normalized.split("/")
    assert all(part not in ("", ".", "..") for part in parts), f"unsafe module path: {module}"
    assert normalized.lower().endswith(".lsp"), f"module must be .lsp: {module}"
    root = entry_dir.resolve()
    full = (root / normalized).resolve()
    assert full == root or root in full.parents, f"module escapes the entry tree: {module}"
    return full


def _module_texts(entry=SRC):
    """Read and validate the real entry plus every module, in manifest order."""
    entry = Path(entry)
    entry_text = read_lisp_file(entry)
    modules = parse_manifest(entry_text, entry)
    entry_dir = entry.resolve().parent
    ordered, expected = [], {}
    for module in modules:
        full = module_path(module, entry_dir)
        key = windows_key(full)
        assert key not in expected, (
            f"duplicate module path: {module!r} and {expected[key]!r}")
        expected[key] = module
        ordered.append((module, full))
    for module, full in ordered:
        assert full.is_file(), f"missing module: {module}"
    listed = {windows_key(full) for _, full in ordered}
    unlisted = [
        path for path in entry_dir.rglob("*.lsp")
        if path.is_file()
        and windows_key(path) not in listed
        and windows_key(path) != windows_key(entry)
    ]
    assert not unlisted, "unlisted Lisp files: " + ", ".join(str(path) for path in unlisted)
    texts, seen = [], {}
    for module, full in ordered:
        text = read_lisp_file(full)
        code = strip_lisp(text)
        for start, end in top_forms(code):
            form = read_form(text[start:end])
            if isinstance(form, list) and form and form[0] == "defun":
                name = form[1]
                assert name not in seen, (
                    f"duplicate depth-zero defun {name}: {seen[name]} and {module}")
                seen[name] = module
        texts.append(text)
    return modules, [(full, text) for (_, full), text in zip(ordered, texts, strict=True)]


def load_lsp_text(entry=SRC):
    """The complete original program, reconstructed from the real manifest."""
    _, texts = _module_texts(entry)
    return "".join(text for _, text in texts)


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


class LoadError:
    def __init__(self, message):
        self.message = message


def loader_helpers(entry_text):
    """The real private loader defuns, parsed from the actual entry file."""
    code = strip_lisp(entry_text)
    helpers = {}
    for name in (
        "h566-loader-text-p", "h566-loader-native", "h566-loader-key",
        "h566-loader-parts", "h566-loader-module-p", "h566-loader-join",
        "h566-loader-has-key", "h566-loader-push", "h566-loader-history",
        "h566-loader-root", "h566-loader-plan", "h566-loader-load-all",
        "h566-loader-run",
    ):
        start, end = defun_span(code, name)
        helpers[name] = read_form(entry_text[start:end])
    return helpers


def loader_env(files, *, history=(), support=None, product="Software\\Autodesk\\AutoCAD\\R25.0\\ACAD-1",
               profile="<Unnamed Profile>", load_root=None, gui_loaded=None):
    """Host-boundary stubs for the real loader helpers; no host call is made."""
    state = {
        "files": {windows_key(path): path for path in files},
        "history": list(history),
        "support": support,
        "product": product,
        "profile": profile,
        "fail": set(),
        "load_result": None,
    }
    printed, calls = [], []

    def findfile(name):
        if not isinstance(name, str) or not name:
            return None
        normalized = name.replace("\\", "/")
        if not os.path.dirname(normalized):
            if os.path.basename(normalized).lower() == "hoang_566.lsp":
                return state["support"]
            return None
        return state["files"].get(windows_key(name))

    def registry_read(key, name):
        expected = (f"HKEY_CURRENT_USER\\{state['product']}\\Profiles\\"
                    f"{state['profile']}\\Dialogs\\Appload\\History")
        if key != expected or not re.fullmatch(r"File\d+", name or ""):
            return None
        index = int(name[4:])
        history = state["history"]
        return history[index] if index < len(history) else None

    def load(path):
        calls.append(path)
        if windows_key(path) in state["fail"]:
            raise RuntimeError("synthetic native load refusal")
        return state["load_result"]

    def catch_apply(fn, args=None):
        assert fn == "load", fn
        try:
            return load(*(args or []))
        except Exception as exc:  # the host reports a caught load error
            return LoadError(str(exc))

    env = environment()
    env.update({
        "*h566-load-root*": load_root,
        "*h566-load-ok*": None,
        "*h566-gui-loaded*": gui_loaded,
        "findfile": findfile,
        "vlax-product-key": lambda: state["product"],
        "getvar": lambda name: state["profile"] if name == "CPROFILE" else 0,
        "vl-registry-read": registry_read,
        "vl-load-com": lambda: None,
        "load": load,
        "vl-catch-all-apply": catch_apply,
        "vl-catch-all-error-p": lambda value: isinstance(value, LoadError),
        "vl-catch-all-error-message": lambda value: value.message,
        "princ": lambda value: printed.append(str(value)),
        "chr": chr,
        "vl-string-translate": lambda source, target, text: text.translate(
            str.maketrans(source, target)),
        "vl-string-search": lambda needle, text: (
            text.find(needle) if needle in text else None),
        "vl-filename-directory": lambda path: ntpath.dirname(path) or None,
        "vl-filename-base": lambda path: ntpath.splitext(ntpath.basename(path))[0],
        "vl-filename-extension": lambda path: ntpath.splitext(path)[1] or None,
    })
    return env, state, printed, calls


def _run_loader(helpers, manifest, files, **kwargs):
    env, state, printed, calls = loader_env(files, **kwargs)
    env["*h566-modules*"] = manifest
    result = invoke("h566-loader-run", [], env, helpers)
    return env, state, printed, calls, result


def _expect_fail(call, needle):
    try:
        call()
    except AssertionError as exc:
        assert needle.lower() in str(exc).lower(), (needle, str(exc))
        return
    raise AssertionError(f"expected failure: {needle}")


def loader_checks(entry_text):
    """Root, preflight, error and reload control flow using the real helpers."""
    helpers = loader_helpers(entry_text)
    code = strip_lisp(entry_text)
    for name, form in helpers.items():
        start, end = defun_span(code, name)
        for variable in re.findall(r"\(foreach\s+([^\s()]+)", code[start:end], re.I):
            assert variable.lower() in form[2], f"{name}: foreach variable {variable} must be local"
    modules = parse_manifest(entry_text, SRC)
    root = "D:\\KCS Tree Ưu Việt\\autolisp"
    entry = root + "\\hoang_566.lsp"
    module_files = [root + "\\" + module.replace("/", "\\") for module in modules]
    files = [entry, *module_files]
    canonical = "C:/h566"
    canonical_entry = canonical + "/hoang_566.lsp"
    canonical_modules = [canonical + "/" + module for module in modules]
    canonical_files = [canonical_entry, *canonical_modules]

    # The documented absolute APPLOAD install works when support/history reveal no path.
    env, state, printed, calls, result = _run_loader(helpers, modules, canonical_files)
    assert truth(result), f"canonical APPLOAD failed: {printed}"
    assert [windows_key(path) for path in calls] == [
        windows_key(path) for path in canonical_modules]
    assert any(f"đã nạp {len(modules)} module" in text for text in printed), printed

    # A partial canonical tree reaches preflight but loads no module.
    env, state, printed, calls, result = _run_loader(
        helpers, modules, canonical_files[:-1])
    assert not truth(result)
    assert calls == [], calls
    assert any("kiểm tra module" in text for text in printed), printed

    # No canonical entry and no discovered roots still refuses without module loads.
    env, state, printed, calls, result = _run_loader(helpers, modules, [])
    assert not truth(result)
    assert calls == [], calls
    assert any("không xác định được thư mục" in text for text in printed), printed

    # A unique discovered root remains authoritative; canonical is only the fallback.
    env, state, printed, calls = loader_env(files + canonical_files, history=[entry])
    assert invoke("h566-loader-root", [], env, helpers) == root

    # A unique APPLOAD-history location resolves, including Unicode/space/backslash.
    env, state, printed, calls = loader_env(files, history=[entry])
    assert invoke("h566-loader-root", [], env, helpers) == root
    assert not printed

    # The support-path lookup resolves when history has no entry.
    env, state, printed, calls = loader_env(files, support=entry)
    assert invoke("h566-loader-root", [], env, helpers) == root

    # A stale history entry is skipped; the existing one still resolves.
    env, state, printed, calls = loader_env(
        files, history=["D:\\Old Install\\autolisp\\hoang_566.lsp", entry])
    assert invoke("h566-loader-root", [], env, helpers) == root

    # Two real installations conflict: refuse instead of picking a stale copy.
    other = "D:\\Other Install\\autolisp"
    other_entry = other + "\\hoang_566.lsp"
    env, state, printed, calls = loader_env(
        files + [other_entry], history=[entry, other_entry])
    assert invoke("h566-loader-root", [], env, helpers) is None
    assert any("nhiều thư mục" in text for text in printed), printed
    assert any("*H566-LOAD-ROOT*" in text for text in printed), printed

    # Case/separator-equivalent history entries are one location, not ambiguity.
    env, state, printed, calls = loader_env(
        files, history=[entry, entry.replace("\\", "/").upper()])
    assert invoke("h566-loader-root", [], env, helpers) == root

    # An explicit root is checked and wins; an invalid override never falls back.
    env, state, printed, calls = loader_env(files, history=[other_entry], load_root=root)
    assert windows_key(invoke("h566-loader-root", [], env, helpers)) == windows_key(root)
    env, state, printed, calls = loader_env(files, history=[entry], load_root="D:\\Nope")
    assert invoke("h566-loader-root", [], env, helpers) is None
    assert any("*H566-LOAD-ROOT*" in text for text in printed), printed

    # Real final layout: loads exactly in parsed manifest order and succeeds.
    env, state, printed, calls, result = _run_loader(helpers, modules, files, history=[entry])
    assert state["load_result"] is None, "a nil load result is not an error"
    assert truth(result)
    assert [windows_key(path) for path in calls] == [windows_key(path) for path in module_files]
    assert any(f"đã nạp {len(modules)} module" in text for text in printed), printed

    # A missing late module fails preflight with zero load calls.
    short = ["mod-a.lsp", "mod-b.lsp", "mod-c.lsp"]
    short_file = root + "/mod-a.lsp"
    env, state, printed, calls, result = _run_loader(
        helpers, short, [entry, short_file], history=[entry])
    assert not truth(result)
    assert calls == [], calls
    assert any("kiểm tra module" in text for text in printed), printed

    # A caught load error stops later modules and never claims rollback.
    short_files = [entry, root + "/mod-a.lsp", root + "/mod-b.lsp", root + "/mod-c.lsp"]
    env, state, printed, calls = loader_env(short_files, history=[entry], load_root=root)
    env["*h566-modules*"] = short
    state["fail"].add(windows_key(root + "/mod-b.lsp"))
    result = invoke("h566-loader-run", [], env, helpers)
    assert not truth(result)
    assert len(calls) == 2, calls
    assert any("mod-b.lsp" in text and "synthetic native load refusal" in text
               for text in printed), printed
    assert any("không có rollback" in text for text in printed), printed

    # Reload resets the flag, re-resolves the location and reloads every module.
    env, state, printed, calls = loader_env(short_files, history=[entry])
    env["*h566-modules*"] = short
    state["fail"].add(windows_key(root + "/mod-b.lsp"))
    assert not truth(invoke("h566-loader-run", [], env, helpers))
    state["fail"].clear()
    calls.clear()
    assert invoke("h566-loader-run", [], env, helpers) is True
    assert [windows_key(path) for path in calls] == [
        windows_key(root + "/" + name) for name in short]
    calls.clear()
    state["history"] = [other_entry]
    state["files"][windows_key(other_entry)] = other_entry
    for name in short:
        state["files"][windows_key(other + "\\" + name)] = other + "\\" + name
    assert invoke("h566-loader-run", [], env, helpers) is True
    assert [windows_key(path) for path in calls] == [
        windows_key(other + "\\" + name) for name in short]

    # The original GUI snapshot guard is never reset by the loader.
    env, state, printed, calls, result = _run_loader(
        helpers, modules, files, history=[entry], gui_loaded=True)
    assert truth(result) and env["*h566-gui-loaded*"] is True
    assert "*H566-GUI-LOADED*" not in entry_text

    # Manifest-path validation rejects escapes and non-Lisp entries.
    for bad in ("/abs.lsp", "D:/x.lsp", "../x.lsp", "a/../x.lsp", "a.txt", "a//x.lsp"):
        env, state, printed, calls = loader_env(files)
        assert not truth(invoke("h566-loader-module-p", [bad], env, helpers)), bad
    for good in ("commands/csv-export.lsp", "commands\\csv-export.lsp"):
        env, state, printed, calls = loader_env(files)
        assert truth(invoke("h566-loader-module-p", [good], env, helpers)), good
    print("PASS: loader root/preflight/order/error/reload checks with offline host stubs")


def _module_bytes(text):
    return BOM + text.replace("\n", "\r\n").encode("utf-8")


def _write_tree(directory, entry_body, files):
    directory = Path(directory)
    entry = directory / "hoang_566.lsp"
    entry.write_bytes(_module_bytes(entry_body))
    for name, body in files.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_module_bytes(body))
    return entry


def layout_negative_checks():
    """Temp-tree mutations must be refused, not silently accepted."""
    with tempfile.TemporaryDirectory() as tmp:
        entry = _write_tree(tmp, '(setq *H566-MODULES* \'("a.lsp" "b.lsp"))\n',
                            {"a.lsp": "(defun a ())\n", "b.lsp": "(defun b ())\n"})
        text = load_lsp_text(entry)
        assert text == "(defun a ())\r\n(defun b ())\r\n", repr(text[:40])

    def expect(entry_body, files, needle):
        with tempfile.TemporaryDirectory() as tmp:
            entry = _write_tree(tmp, entry_body, files)
            _expect_fail(lambda: load_lsp_text(entry), needle)

    expect('(setq *H566-MODULES* \'("a.lsp" "gone.lsp"))\n',
           {"a.lsp": "(defun a ())\n"}, "missing module")
    expect('(setq *H566-MODULES* \'("a.lsp" "A.LSP"))\n',
           {"a.lsp": "(defun a ())\n"}, "duplicate module path")
    expect('(setq *H566-MODULES* \'("a.lsp" "b.lsp"))\n',
           {"a.lsp": "(defun same ())\n", "b.lsp": "(defun same ())\n"},
           "duplicate depth-zero defun")
    expect('(setq *H566-MODULES* \'("a.lsp"))\n',
           {"a.lsp": "(defun a ())\n", "sub/c.lsp": "(defun c ())\n"},
           "unlisted Lisp files")
    for bad in ("../x.lsp", "/abs.lsp", "D:/x.lsp", "x.txt"):
        expect(f'(setq *H566-MODULES* \'("{bad}"))\n',
               {"a.lsp": "(defun a ())\n"}, "module")
    expect('(princ "x")\n', {}, "exactly one depth-zero")
    expect('(setq *H566-MODULES* \'("a.lsp"))\n(setq *H566-MODULES* \'("a.lsp"))\n',
           {"a.lsp": "(defun a ())\n"}, "exactly one depth-zero")
    expect('(setq *H566-MODULES* (list "a.lsp"))\n',
           {"a.lsp": "(defun a ())\n"}, "literal quoted list")
    expect('(setq *H566-MODULES* \'())\n', {}, "must not be empty")
    expect('(setq *H566-MODULES* \'(1))\n', {}, "must be strings")
    expect('(setq *H566-MODULES* \'("a.lsp"))\n',
           {"a.lsp": "(defun a ()\n"}, "unbalanced Lisp")
    expect('(setq *H566-MODULES* \'("a.lsp"))\n',
           {"a.lsp": '(defun a () "abc\n'}, "unterminated Lisp string")

    def raw_case(entry_raw, module_raw, needle):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "hoang_566.lsp").write_bytes(entry_raw)
            (directory / "a.lsp").write_bytes(module_raw)
            _expect_fail(lambda: load_lsp_text(directory / "hoang_566.lsp"), needle)

    manifest = BOM + b'(setq *H566-MODULES* \'("a.lsp"))\r\n'
    good_module = BOM + b"(defun a ())\r\n"
    raw_case(manifest, b"(defun a ())\r\n", "UTF-8 BOM")
    raw_case(manifest, BOM + BOM + b"(defun a ())\r\n", "exactly one")
    raw_case(manifest, BOM + b"(defun a ())\n", "CRLF only")
    raw_case(manifest, BOM + b"(defun a ())\r", "lone CR")
    raw_case(manifest, BOM + b"\xff\r\n", "not valid UTF-8")
    _expect_fail(lambda: module_line_checks(["a.lsp"], [("a.lsp", "\r\n" * 401)]),
                 "unlisted module line overage")
    print("PASS: layout negative cases (missing/duplicate/unlisted/syntax/encoding/size)")


def _mismatch(first, second):
    for index, (left, right) in enumerate(zip(first, second)):
        if left != right:
            return index
    return min(len(first), len(second))


# Reference-proof allowlist only; execution and test helpers use the real names.
COMMAND_RENAMES = {
    "c:BOCAT": "h566-op-bocat",
    "c:CPDGX": "h566-op-cpdgx",
    "c:BIENK98": "h566-op-bienk98",
    "c:DANHCAP": "h566-op-danhcap",
    "c:CPDG": "h566-op-cpdg",
    "c:BOK98": "h566-op-bok98",
    "c:BOLOPDAP": "h566-op-bolopdap",
    "c:GIUAK98": "h566-op-giuak98",
    "c:H566DONGTK": "h566-op-dongtk",
}
GUI_COMMANDS = set(COMMAND_RENAMES) - {"c:BOCAT", "c:CPDGX"}


def _reference_blob(ref, path):
    result = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT,
                            check=False, capture_output=True)
    assert result.returncode == 0, (
        f"git show {ref}:{path} failed: {result.stderr.decode(errors='replace')}")
    raw = result.stdout
    assert raw.startswith(BOM) and raw.count(BOM) == 1, f"{path}: reference BOM"
    body = raw[len(BOM):]
    if b"\r" in body:
        assert body.count(b"\n") == body.count(b"\r\n"), f"{path}: reference mixed LF"
        assert b"\r" not in body.replace(b"\r\n", b""), f"{path}: reference lone CR"
    else:
        # The sole permitted byte conversion: Git's LF blob to checkout CRLF.
        body = body.replace(b"\n", b"\r\n")
    return body.decode("utf-8")


def _allow_reference_tokens(text, declarations, calls):
    code, edits = strip_lisp(text), []
    for start, end in top_forms(code):
        form = read_form(text[start:end])
        if not (isinstance(form, list) and form and form[0] == "defun"):
            continue
        token = re.match(r"\(defun\s+([^\s()]+)", code[start:end])
        assert token, "reference defun declaration"
        old = token[1]
        if old in COMMAND_RENAMES:
            declarations.append(old)
            edits.append((start + token.start(1), start + token.end(1), COMMAND_RENAMES[old]))
        if form[1] == "gui-op":
            for call in re.finditer(r"\(\s*(c:[^\s()]+)", code[start:end]):
                old = call[1]
                assert old in GUI_COMMANDS, f"unapproved reference gui-op call: {old}"
                calls.append(old)
                edits.append((start + call.start(1), start + call.end(1), COMMAND_RENAMES[old]))
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def _raw_inventory(pairs):
    """Own every byte: leading trivia + form, and EOF trivia by its last form."""
    definitions, startup, tails = {}, [], {}
    for path, text in pairs:
        code, cursor, owner = strip_lisp(text), 0, None
        for start, end in top_forms(code):
            assert not code[cursor:start].strip(), f"{path}: out-of-form code"
            form = read_form(text[start:end])
            chunk = text[cursor:end]
            if isinstance(form, list) and form and form[0] == "defun":
                name = form[1]
                assert name not in definitions, f"duplicate definition: {name}"
                definitions[name] = chunk
                owner = ("defun", name)
            else:
                owner = ("startup", len(startup))
                startup.append(chunk)
            cursor = end
        assert owner is not None, f"{path}: module has no forms"
        assert not code[cursor:].strip(), f"{path}: out-of-form EOF code"
        if text[cursor:]:
            assert owner not in tails, f"duplicate EOF owner: {owner}"
            tails[owner] = text[cursor:]
    return definitions, startup, tails


def _loader_shell(text):
    """Allow the manifest value alone to move modules; freeze all loader code."""
    code = strip_lisp(text)
    parse_manifest(text, SRC)
    for start, end in top_forms(code):
        form = read_form(text[start:end])
        if isinstance(form, list) and form[:2] == ["setq", MANIFEST.lower()]:
            prefix = re.match(r"\(setq\s+\*H566-MODULES\*\s+", code[start:end], re.I)
            assert prefix, "manifest assignment prefix"
            value_start = start + prefix.end()
            assert text[value_start:value_start + 2] == "'(", "quoted manifest value"
            _, value_end = top_forms(code[value_start + 1:end - 1])[0]
            return text[:value_start], text[value_start + 1 + value_end:]
    raise AssertionError("missing manifest")


def _prove_reference(ref_entry, ref_pairs, entry_text, pairs):
    declarations, calls = [], []
    expected_pairs = [(path, _allow_reference_tokens(text, declarations, calls))
                      for path, text in ref_pairs]
    assert len(declarations) == 9 and set(declarations) == set(COMMAND_RENAMES), (
        f"expected exactly nine declaration tokens: {declarations}")
    assert len(calls) == 7 and set(calls) == GUI_COMMANDS, (
        f"expected exactly seven gui-op call tokens: {calls}")
    expected, ref_startup, ref_tails = _raw_inventory(expected_pairs)
    actual, startup, tails = _raw_inventory(pairs)
    assert len(expected) == 483 and len(ref_startup) == 14, "reference inventory"
    assert set(actual) == set(expected), (
        f"definition inventory differs: missing={set(expected) - set(actual)}, "
        f"extra={set(actual) - set(expected)}")
    for name, chunk in expected.items():
        assert actual[name] == chunk, (
            f"raw definition/trivia differs: {name} at {_mismatch(actual[name], chunk)}")
    assert startup == ref_startup, "startup forms/order/raw trivia differ"
    assert tails == ref_tails, "EOF trivia differs"
    assert _loader_shell(entry_text) == _loader_shell(ref_entry), "loader source differs"
    entry_defuns, _ = top_level_inventory(strip_lisp(entry_text), entry_text)
    assert len(entry_defuns) == 13 and all(name.startswith("h566-loader-")
                                          for name in entry_defuns), "13 private loader definitions"
    assert not set(entry_defuns) & set(actual), "loader redefines an original defun"
    command_inventory(entry_text, [text for _, text in pairs])


def reference_negative_checks(ref_entry, ref_pairs, entry_text, pairs):
    def reject(mutated, needle):
        _expect_fail(lambda: _prove_reference(ref_entry, ref_pairs, entry_text, mutated), needle)

    def changed(old, new):
        hits = sum(text.count(old) for _, text in pairs)
        assert hits == 1, (old, hits)
        return [(path, text.replace(old, new)) for path, text in pairs]

    code_pairs = [(path, strip_lisp(text)) for path, text in pairs]
    index = next(i for i, (_, code) in enumerate(code_pairs) if "(defun gui-op " in code)
    path, text = pairs[index]
    start, end = defun_span(code_pairs[index][1], "gui-op")
    raw = text[start:end]
    reject(changed(raw, raw.replace("(princ)", "(princ nil)")), "raw definition")
    reject(changed(raw, raw.replace('"giuak98"', '"not-giuak98"', 1)), "raw definition")
    reject(changed(";; One button, one operation.", ";; Unapproved comment."), "raw definition")
    reject(changed("(defun gui-op (", "(defun gui-op  ("), "raw definition")
    reject(changed(raw, raw + "\r\n" + raw), "duplicate definition")
    reject(changed(raw, ""), "definition inventory")
    extra = list(pairs)
    extra[index] = (path, text + "\r\n(defun c:EXTRA ())")
    _expect_fail(lambda: command_inventory(entry_text, [body for _, body in extra]),
                 "sole public command")
    reject(extra, "definition inventory")
    extra[index] = (path, text + ";; Edited EOF trivia\r\n")
    reject(extra, "EOF trivia")
    startup = []
    for i, (path, text) in enumerate(pairs):
        for start, end in top_forms(strip_lisp(text)):
            form = read_form(text[start:end])
            if form[0] != "defun":
                startup.append((i, start, end, text[start:end]))
    reordered = list(pairs)
    a, b = startup[:2]
    for i, start, end, replacement in sorted([
            (*a[:3], b[3]), (*b[:3], a[3])], reverse=True):
        path, text = reordered[i]
        reordered[i] = (path, text[:start] + replacement + text[end:])
    reject(reordered, "startup forms/order")
    print("PASS: exact-reference negatives (body/string/comment/spacing/duplicate/missing/"
          "second command/EOF/startup order)")


def compare_reference(ref):
    """Read the reference's real manifest, never mistake its loader for the program."""
    ref_entry = _reference_blob(ref, "autolisp/hoang_566.lsp")
    modules = parse_manifest(ref_entry, SRC)
    assert len(modules) == 12, "reference must have its twelve original modules"
    ref_pairs, seen = [], set()
    for module in modules:
        full = module_path(module, SRC.parent)
        key = windows_key(full)
        assert key not in seen, f"duplicate reference module: {module}"
        seen.add(key)
        path = full.relative_to(ROOT).as_posix()
        ref_pairs.append((path, _reference_blob(ref, path)))
    _, pairs = _module_texts()
    entry_text = read_lisp_file(SRC)
    _prove_reference(ref_entry, ref_pairs, entry_text, pairs)
    reference_negative_checks(ref_entry, ref_pairs, entry_text, pairs)
    print(f"PASS: reference {ref}: 483 exact defuns, 14 ordered startup forms, "
          "leading/EOF trivia, 13 unchanged loader definitions; only nine declaration "
          "and seven gui-op call tokens changed (Git LF->checkout CRLF only)")


def command_inventory(entry_text, module_texts):
    """Only H566 is public; retired command symbols cannot still be called."""
    public, calls = [], []
    for text in [entry_text, *module_texts]:
        code = strip_lisp(text)
        public.extend(name.lower() for name in re.findall(
            r"\(defun\s+(c:[^\s()]+)", code, re.I))
        calls.extend(re.findall(r"\(\s*(c:[^\s()]+)", code, re.I))
    assert public == ["c:h566"], f"sole public command must be c:H566, got {public}"
    assert not calls, f"old public command call: {calls}"


def startup_dependency_checks(pairs):
    """Every startup's transitive local callees must already be defined.

    Include literal quoted targets, but not strings/comments, using the same
    parsed forms as the reference proof; never infer order from file names.
    """
    ordered = [(path, read_form(text[start:end]))
               for path, text in pairs for start, end in top_forms(strip_lisp(text))]
    definitions = {form[1]: form[3:] for _, form in ordered if form[0] == "defun"}

    def references(form):
        return {symbol for node in walk(form) for symbol in node
                if isinstance(symbol, str) and not isinstance(symbol, Text)
                and symbol in definitions}

    dependencies = {name: references(body) for name, body in definitions.items()}
    available = set()
    for path, form in ordered:
        if form[0] == "defun":
            available.add(form[1])
            continue
        pending, required = references(form), set()
        while pending:
            name = pending.pop()
            if name not in required:
                required.add(name)
                pending.update(dependencies[name] - required)
        missing = required - available
        assert not missing, f"{path}: startup dependency before definition: {sorted(missing)}"


def startup_dependency_negative_checks(pairs):
    # Keep the startup order intact; move a real transitive demo helper only.
    moved, mutated = None, []
    for path, text in pairs:
        code = strip_lisp(text)
        if "(defun tb-weld-link " in code:
            start, end = defun_span(code, "tb-weld-link")
            moved, text = text[start:end], text[:start] + text[end:]
        mutated.append((path, text))
    assert moved is not None, "dependency negative needs the real tb-weld-link helper"
    path, text = mutated[-1]
    mutated[-1] = (path, text + "\r\n" + moved)
    _expect_fail(lambda: startup_dependency_checks(mutated), "'tb-weld-link'")

    # A quoted target inside a transitive callee must count as well.
    leaf = "(defun leaf () T)\r\n"
    callers = "(defun helper () (vl-catch-all-apply 'leaf nil))\r\n(defun demo () (helper))\r\n(demo)"
    startup_dependency_checks([("quoted", leaf + callers)])
    _expect_fail(lambda: startup_dependency_checks([("quoted", callers + "\r\n" + leaf)]),
                 "'leaf'")
    print("PASS: startup dependencies, including transitive quoted targets; "
          "late-definition negatives rejected")


def module_line_checks(modules, pairs):
    exceptions = {
        "actions/boundary.lsp": "intact 460-line cp-bo-run, undo helpers/wrappers and original trivia",
        "functions/trim-repair.lsp": "cohesive weld/layer demos and repair helpers with original trivia",
        "functions/csv-export.lsp": "intact CSV exporter/private action and final gui-snap-once with trivia",
    }
    for module, (_, text) in zip(modules, pairs, strict=True):
        lines = len(text.splitlines())
        assert lines <= 400 or module in exceptions, (
            f"unlisted module line overage: {module}: {lines} > 400")
        reason = f" (soft-limit exception: {exceptions[module]})" if lines > 400 else ""
        print(f"LINES: {module}: {lines}{reason}")


def layout_checks(compare_ref_value=None):
    entry_text = read_lisp_file(SRC)
    modules, pairs = _module_texts()
    text = "".join(text for _, text in pairs)
    defuns, others = top_level_inventory(strip_lisp(text), text)
    command_inventory(entry_text, [text for _, text in pairs])
    startup_dependency_checks(pairs)
    startup_dependency_negative_checks(pairs)
    module_line_checks(modules, pairs)
    print(f"PASS: layout {len(modules)} modules, {len(defuns)} depth-zero defuns, "
          f"{len(others)} non-defun forms, {len(text.encode('utf-8'))} body bytes")
    loader_checks(entry_text)
    layout_negative_checks()
    if compare_ref_value:
        compare_reference(compare_ref_value)
    print("OFFLINE ONLY: loader host boundaries are stubbed; AutoCAD was not run")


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
    text = load_lsp_text()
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
    assert '"dongtk"' in op and "(h566-op-dongtk)" in op, "whitelist and dispatch"
    dong = body("h566-op-dongtk")
    assert "cp-reg-recs" in dong and "tb-line-data" in dong
    for gone in ("cp-st-dongs", "cp-st-resolve", "cpg-off", "bc-records",
                 "_.EXTEND", "_.COPY"):
        assert gone not in dong, "Draw must not rediscover the source: " + gone

    cpdg = body("cp-bo-run")
    assert '(cp-bo-run "CPDG")' in body("h566-op-cpdg"), "CPDG names its own mode"
    assert '(cp-bo-run "K98")' in body("h566-op-bok98"), "bo k98 names its own mode"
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
    for name in ("cp-bo-run", "h566-op-bienk98", "h566-op-danhcap", "lt-gui-run"):
        assert "(cpg-off)" not in body(name), name
        assert "(cpg-tk-off)" not in body(name), name
    reg = body("h566-op-giuak98")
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
    cpdgx = body("h566-op-cpdgx")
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
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--layout-only", action="store_true",
        help="check the ordered module layout and loader control flow offline")
    parser.add_argument(
        "--loader-only", action="store_true",
        help="check loader control flow offline")
    parser.add_argument(
        "--compare-ref", metavar="REF",
        help="one-time preservation proof against a Git reference (layout-only)")
    cli_args = parser.parse_args()
    try:
        if cli_args.loader_only:
            assert not cli_args.layout_only, "--loader-only cannot be combined with --layout-only"
            assert cli_args.compare_ref is None, "--compare-ref requires --layout-only"
            loader_checks(read_lisp_file(SRC))
        elif cli_args.layout_only:
            layout_checks(cli_args.compare_ref)
        else:
            assert cli_args.compare_ref is None, "--compare-ref requires --layout-only"
            main()
    except (AssertionError, KeyError, StopIteration) as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
