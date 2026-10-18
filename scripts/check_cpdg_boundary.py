"""Offline checks for the CPDG boundary fix.

This is a source/model check only. It does not load AutoLISP, start AutoCAD,
or read a drawing. Run with:
    uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
"""

from pathlib import Path
import re
import sys

SRC = Path(__file__).resolve().parents[1] / "autolisp" / "hoang_566.lsp"


def strip_lisp(text: str) -> str:
    """Blank ; comments and "..." strings, keeping offsets and newlines."""
    out = list(text)
    i, n, in_str = 0, len(text), False
    while i < n:
        c = text[i]
        if in_str:
            if c == '"':
                in_str = False
            if c != "\n":
                out[i] = " "
            i += 1
        elif c == ";":
            while i < n and text[i] != "\n":
                out[i] = " "
                i += 1
        elif c == '"':
            in_str = True
            out[i] = " "
            i += 1
        else:
            i += 1
    return "".join(out)


def defun_body(code: str, name: str) -> str:
    return code[defun_span(code, name)[0] : defun_span(code, name)[1]]


def defun_span(code: str, name: str) -> tuple[int, int]:
    start = code.index(f"(defun {name} ")
    depth = 0
    for i in range(start, len(code)):
        if code[i] == "(":
            depth += 1
        elif code[i] == ")":
            depth -= 1
            if depth == 0:
                return start, i + 1
    raise AssertionError(f"{name} is not balanced")


def main() -> None:
    raw = SRC.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "source must keep one UTF-8 BOM"
    assert raw.count(b"\n") == raw.count(b"\r\n"), "source must keep CRLF only"
    text = raw[3:].decode("utf-8")
    code = strip_lisp(text)

    cpdg = defun_body(code, "c:CPDG")
    cpdg_raw = text[defun_span(code, "c:CPDG")[0] : defun_span(code, "c:CPDG")[1]]
    wall = defun_body(code, "cp-wall-items")

    # One U eligibility gate stays in the seed scan; the wall source has no gate.
    gate = re.search(r"\(>=\s*\(length vs\)\s*(\d+)\)", defun_body(code, "cp-u-span"))
    assert gate and int(gate.group(1)) == 4, "seed gate must stay at four vertices"
    assert "(cp-u-span" in defun_body(code, "cp-role-items")
    assert "cp-u-span" not in wall and "cp-role-items" not in wall

    # Walls: every curve on the role's own source layers, not only U picks.
    assert "(cadr (bc-gather cbox lays))" in wall
    assert "(setq wide (cp-wall-items cbox src-lays cell))" in cpdg, "wide must use cp-wall-items"
    assert "(setq wide nil)" not in cpdg, "old U-only wall source must be gone"
    assert "(cp-cell-pts cell src-lays)" in cpdg, "seeds still come from U items"
    assert "(cp-bo-set grp cbox glay)" in cpdg

    # Semantic model of the eligibility split for one U plus a short cap.
    gate_n = int(gate.group(1))
    role_items = [("U", 4), ("cap", 3)]
    seeds = [n for n, verts in role_items if verts >= gate_n]
    walls = [n for n, _ in role_items]
    assert seeds == ["U"], seeds
    assert walls == ["U", "cap"], walls

    # An automatic U must need a provable change inside this run's own group.
    begin = cpdg_raw.index('(command "_.UNDO" "_Begin")')
    assert cpdg_raw.index("(setq chg ") < begin, "change tracking must start before the undo group"
    assert "(if (> (car cut) 0) (setq chg T))" in cpdg, "trim must mark a change"
    assert "(if iso (setq chg T))" in cpdg, "unrestored layer isolation must mark a change"
    assert "(and (= nmade 0) chg)" in cpdg, "rollback must require a provable change"
    assert "không thay đổi bản vẽ" in cpdg_raw, "no-change exit needs a truthful report"

    # Rollback is confined to this run's owned, idle undo group.
    assert '(setq rolled (cp-cmd (list "_.U")))' in cpdg_raw, "rollback call missing"
    roll = cpdg_raw.index('(setq rolled (cp-cmd (list "_.U")))')
    guard = cpdg_raw[:roll].rindex('(if (and uopen (= (getvar "CMDACTIVE") 0))')
    assert guard < roll
    u_sites = [m.start() for m in re.finditer(r'"_.U"', cpdg_raw)]
    assert len(u_sites) == 3, "error handler, layer-failure rollback and zero-outline rollback"
    assert u_sites[0] < cpdg_raw.index("(cond"), "first undo must stay in the error handler"
    assert all(site < roll for site in u_sites[:2])
    assert roll < u_sites[2], "last undo must be the zero-outline rollback"
    assert "(= nmade 0)" in cpdg_raw[cpdg_raw.index("(setq rolled nil)") : roll]
    fail_text = cpdg_raw.index("CPDG không tạo được đường bo nào.")
    hint = cpdg_raw.index("Một lệnh U hoàn tác cả nhóm")
    assert fail_text < hint, "success hint must stay in the keep-results branch"

    def exit_action(nmade: int, owned: bool, idle: bool, changed: bool) -> str:
        if nmade > 0:
            return "keep-results"
        if not changed:
            return "report-no-change"
        if owned and idle:
            return "undo-owned-group"
        if owned:
            return "report-group-open"
        return "report-no-undo-group"

    assert exit_action(0, True, True, True) == "undo-owned-group"
    assert exit_action(0, True, True, False) == "report-no-change"
    assert exit_action(0, True, False, True) == "report-group-open"
    assert exit_action(0, False, True, True) == "report-no-undo-group"
    assert exit_action(3, True, True, True) == "keep-results"

    print("PASS: U gate kept for seeds; walls use role-layer curves; U requires a provable owned change")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
