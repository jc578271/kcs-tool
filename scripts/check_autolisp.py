"""Fast, read-only AutoLISP checks; never evaluate Lisp or load AutoCAD.

Run: python -X utf8 scripts/check_autolisp.py [file.lsp | directory ...]
--hook reads a Claude Code PostToolUse payload. --self-test runs the smoke checks.
This reuses the existing offline reader, not the slow geometry/test harness.
"""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import re
import sys
from time import perf_counter

if __package__:
    from .check_cpdg_boundary import read_form
else:
    from check_cpdg_boundary import read_form

ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r';\||;[^\n]*|"(?:\\[\s\S]|[^"\\])*"|[()]|\x27|[^\s()\x27";]+|\s+')
BLOCK = re.compile(r';\||\|;')


def tokens(text):
    """Keep source offsets; ignore comments without treating string contents as code."""
    i = 0
    while i < len(text):
        match = TOKEN.match(text, i)
        if match is None:
            raise ValueError(i, "unterminated string")
        value, start, i = match.group(), i, match.end()
        if value == ";|":
            depth = 1
            for end in BLOCK.finditer(text, i):
                depth += 1 if end.group() == ";|" else -1
                if depth == 0:
                    i = end.end()
                    break
            else:
                raise ValueError(start, "unterminated block comment")
        elif not value.isspace() and not value.startswith(";"):
            yield value, start


def form_errors(form):
    # ponytail: structure only; native types, host commands and geometry still need tests.
    if not isinstance(form, list) or not form:
        return []
    head, children, errors = form[0], form, []
    if type(head) is str:
        children = form[1:]
        if head == "quote":
            return [] if len(form) == 2 else [(form, "quote expects one value")]
        if head in ("defun", "lambda"):
            at = 2 if head == "defun" else 1
            if len(form) <= at:
                return [(form, f"{head}: missing parameter list")]
            if head == "defun" and type(form[1]) is not str:
                errors.append("defun: function name must be a symbol")
            params = form[at]
            if not isinstance(params, list) or any(type(p) is not str for p in params):
                errors.append(f"{head}: parameters/locals must be a list of symbols")
            elif params.count("/") > 1:
                errors.append(f"{head}: more than one local-variable separator /")
            children = form[at + 1:]
        elif head == "setq":
            if len(form) < 3 or len(form) % 2 == 0:
                errors.append("setq expects symbol/value pairs")
            if any(type(p) is not str for p in form[1::2]):
                errors.append("setq: assignment target must be a symbol")
            children = form[2::2]
        elif head == "if" and len(form) not in (3, 4):
            errors.append("if expects condition, then, and optional else")
        elif head == "foreach" and (len(form) < 3 or type(form[1]) is not str):
            errors.append("foreach expects a symbol and a list expression")
        elif head in ("while", "repeat") and len(form) < 2:
            errors.append(f"{head}: missing condition/count")
    found = [(form, message) for message in errors]
    for child in children:
        found.extend(form_errors(child))
    return found


def form_positions(form, source_tokens):
    """Map parsed lists to their opening tokens without changing the shared reader."""
    positions, pending, cursor = {}, [form], 0
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            token, offset = source_tokens[cursor]
            cursor += 1
            positions[id(node)] = offset
            if token == "'":
                pending.append(node[1])
            else:
                pending.extend(reversed(node + [None]))
        else:
            cursor += 1
    return positions


def lint(text):
    """Return (offset, message) pairs without executing source forms."""
    errors, stack, parts, start = [], [], [], 0
    try:
        for token, offset in tokens(text):
            if not parts:
                start = offset
            parts.append((token, offset))
            if token == "(":
                stack.append(offset)
            elif token == ")":
                if not stack:
                    raise ValueError(offset, "unexpected closing parenthesis )")
                stack.pop()
            if not stack and token != "'":
                try:
                    form = read_form(" ".join(token for token, _ in parts))
                    positions = form_positions(form, parts)
                    errors.extend((positions[id(node)], message)
                                  for node, message in form_errors(form))
                except (AssertionError, StopIteration, RecursionError) as exc:
                    errors.append((start, str(exc) or "incomplete quoted form"))
                parts = []
        if stack:
            raise ValueError(stack[-1], "opening parenthesis ( has no closing )")
        if parts:
            raise ValueError(start, "quote has no value")
    except ValueError as exc:
        offset, message = exc.args
        errors.append((offset, message))
    return errors


def check(path):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        return [f"{path}:1:1: {exc}"]
    starts = [0] + [m.end() for m in re.finditer("\n", text)]
    diagnostics = []
    for offset, message in lint(text):
        line = bisect_right(starts, offset)
        diagnostics.append(f"{path}:{line}:{offset - starts[line - 1] + 1}: {message}")
    return diagnostics


def self_test():
    valid = [
        '(defun f (x / y) (setq y x) (if y (princ "(\\\")")))',
        "; ignored )\n;| ignored ( ;| nested |; ) |;\n(princ)",
        "'(setq x) (quote (if)) '((1 . 2) (3 . 4))",
        "(defun f () (mapcar '(lambda (x) (+ x 1)) '(1 2)))",
    ]
    invalid = {
        "(princ": "no closing",
        "(princ))": "unexpected closing",
        '(princ "oops)': "unterminated string",
        ";| oops": "unterminated block comment",
        "'": "quote has no value",
        "(setq x)": "symbol/value pairs",
        "(setq 1 2)": "assignment target",
        "(defun f x (princ))": "parameters/locals",
        "(defun f (x / y / z))": "separator",
        "(if x)": "if expects",
        "(if x a b c)": "if expects",
        "(repeat)": "missing condition/count",
    }
    for text in valid:
        assert not lint(text), (text, lint(text))
    for text, message in invalid.items():
        assert any(message in error for _, error in lint(text)), (text, lint(text))
    assert lint("(princ)\n  )")[0][0] == 10
    broken = "(defun f ()\n  (if x))"
    assert lint(broken)[0][0] == broken.index("(if")
    print(f"PASS: {len(valid) + len(invalid) + 2} AutoLISP checker smoke checks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--hook", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.hook:
        try:
            payload = json.load(sys.stdin)
            raw = payload.get("tool_input", {}).get("file_path")
            if not raw or Path(raw).suffix.lower() != ".lsp":
                return 0
            path = Path(raw)
            if not path.is_absolute():
                path = ROOT / path
            path = path.resolve()
            if not path.is_relative_to(ROOT):
                return 0
            args.paths = [path]
        except (ValueError, TypeError, AttributeError, OSError) as exc:
            print(f"AutoLISP hook input error: {exc}", file=sys.stderr)
            return 2
    started = perf_counter()
    files = set()
    for path in args.paths or [ROOT / "autolisp"]:
        files.update(path.rglob("*.lsp") if path.is_dir() else [path])
    diagnostics = [error for path in sorted(files) for error in check(path)]
    if not files:
        diagnostics.append("AutoLISP: no .lsp files found")
    if diagnostics:
        print("\n".join(diagnostics), file=sys.stderr)
        if args.hook:
            print("Fix these static errors before running slow tests; no Lisp was executed.",
                  file=sys.stderr)
        return 2 if args.hook else 1
    if not args.hook:
        print(f"PASS: {len(files)} AutoLISP file(s), {(perf_counter() - started) * 1000:.0f} ms; "
              "static checks only, no AutoCAD")
    return 0


if __name__ == "__main__":
    sys.exit(main())
