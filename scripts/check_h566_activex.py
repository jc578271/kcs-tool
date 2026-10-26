"""Offline ActiveX migration checks. Synthetic entities only; no CAD/COM host.

Run: uv run --no-sync python -X utf8 scripts/check_h566_activex.py
"""

from pathlib import Path
import copy
import importlib.util
import re

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("kl_check", ROOT / "scripts/check_kl_export.py")
kl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kl)
ev = kl.ev


def main():
    raw = (ROOT / "autolisp/hoang_566.lsp").read_bytes()
    text = raw.decode("utf-8-sig")
    assert not re.search(r"\bentget\b", ev.strip_lisp(text), re.I), "native entity reader remains"
    d = kl.Drawing()
    d.add("line", "LINE", "SRC", (1.0, 2.0, 8.0, 9.0))
    d.ents["line"]["pairs"].extend([(6, "DASHED"), (48, 2.5), (370, 35),
                                    (62, 3), (420, 0x123456)])
    d.add("poly", "LWPOLYLINE", "SRC", (0.0, 0.0, 5.0, 3.0), closed=False)
    d.ents["poly"]["pairs"].extend([(38, 7.0), (43, 0.4), (210, [0.0, 0.0, 1.0]),
                                    (10, [0.0, 0.0]), (42, 0.0),
                                    (10, [5.0, 3.0]), (42, 0.25)])
    d.add("heavy", "POLYLINE", "SRC", (0.0, 0.0, 5.0, 3.0), closed=False)
    d.ents["heavy"]["coords"] = [0.0, 0.0, 0.0, 5.0, 3.0, 0.0]
    d.ents["heavy"]["bulges"] = [0.0, -0.5]
    for name, typ in (("left", "TEXT"), ("right", "TEXT"), ("mtext", "MTEXT")):
        d.add(name, typ, "TXT", (2.0, 8.0, 5.0, 10.0), text="Km121+380.00", text_x=2.0)
        d.ents[name]["pairs"].extend([(40, 1.5), (11, [9.0, 9.0, 0.0]),
                                     (72, 2 if name == "right" else 0), (73, 0)])
    h, e, out = kl.drawing_host(d)

    def forbidden(*_args):
        raise AssertionError("native entity read invoked")

    e["entget"] = forbidden
    before = copy.deepcopy(d.ents)
    invoke = lambda name, *args: ev.invoke(name, list(args), e, h)
    fields = invoke("h566-read", kl.Ename("line"), [0, 5, 8, 10, 11, 6, 62, 420, 370, 48])
    get = lambda code: e["cdr"](e["assoc"](code, fields))
    assert get(0) == "LINE" and get(8) == "SRC"
    assert get(10) == [1.0, 2.0, 0.0] and get(11) == [8.0, 9.0, 0.0]
    assert [get(c) for c in (6, 62, 420, 370, 48)] == ["DASHED", 3, 0x123456, 35, 2.5]
    out.com_reads.clear()
    assert invoke("h566-read", kl.Ename("line"), [8]) == [(8, "SRC")]
    assert out.com_reads == [("Layer", "line")], out.com_reads
    assert invoke("tb-lwverts", kl.Ename("poly")) == [[[0.0, 0.0], 0.0], [[5.0, 3.0], 0.25]]
    assert invoke("tb-heavyverts", kl.Ename("heavy")) == [
        [[0.0, 0.0, 0.0], 0.0], [[5.0, 3.0, 0.0], -0.5]]
    assert invoke("tb-segs", kl.Ename("poly")) is None, "bulge must not become a chord"
    assert invoke("tb-segs", kl.Ename("heavy")) is None
    for name in ("left", "right", "mtext"):
        assert invoke("kg-text-x", kl.Ename(name)) == (9.0 if name == "right" else 2.0)
    # Complete MTEXT content, not a truncated DXF text chunk.
    long_text = "x" * 300 + " Km121+380.00"
    d.ents["mtext"]["pairs"] = [(1, long_text) if p[0] == 1 else p
                                  for p in d.ents["mtext"]["pairs"]]
    fields = invoke("h566-read", kl.Ename("mtext"), [1, 40])
    assert e["cdr"](e["assoc"](1, fields)) == long_text
    assert e["cdr"](e["assoc"](40, fields)) == 1.5
    d.ents["mtext"] = before["mtext"]
    assert d.ents == before, "read helpers changed source entities"
    assert not invoke("h566-live-p", kl.Ename("erased"))
    assert invoke("h566-live-p", kl.Ename("line"))
    assert invoke("cp-reg-same-space", kl.Ename("line"), kl.Ename("poly"))
    d.ents["poly"]["pairs"].append((410, "Layout2"))
    assert not invoke("cp-reg-same-space", kl.Ename("line"), kl.Ename("poly"))
    # Fitted control vertices must not be used as straight-line geometry.
    d.ents["heavy"]["poly_type"] = 1
    assert invoke("tb-heavyverts", kl.Ename("heavy")) is None
    d.ents["heavy"].pop("poly_type")
    # Replace the open flag rather than adding a duplicate.
    d.ents["poly"]["pairs"] = [(70, 1) if p[0] == 70 else p for p in d.ents["poly"]["pairs"]]
    assert invoke("tb-closed-p", kl.Ename("poly"))
    d.ents["poly"]["widths"] = [(0.2, 0.2), (0.4, 0.4)]
    assert invoke("h566-read", kl.Ename("poly"), [43]) is None
    d.ents["poly"].pop("widths")
    # A TEXT point supplied in WCS must cross the entity OCS boundary.
    base_trans = e["trans"]
    seen_trans = []
    def ocs(point, source, target):
        seen_trans.append((source, target))
        return [point[0] - 4.0, point[1], point[2]]
    e["trans"] = ocs
    assert invoke("kg-text-x", kl.Ename("right")) == 5.0
    assert seen_trans == [(0, "right")]
    e["trans"] = base_trans
    # An ordinary property failure cannot become a successful missing field.
    d.ents["line"]["property_error"] = "StartPoint"
    try:
        invoke("h566-read", kl.Ename("line"), [10])
    except RuntimeError:
        pass
    else:
        raise AssertionError("geometry read failure was suppressed")
    d.ents["line"].pop("property_error")
    # A failed ENAME conversion is not evidence that a selected source vanished.
    base_object = e["vlax-ename->vla-object"]
    def conversion_failure(name):
        if name == "line":
            raise RuntimeError("synthetic conversion failure")
        return base_object(name)
    e["vlax-ename->vla-object"] = conversion_failure
    try:
        invoke("h566-read", kl.Ename("line"), [8])
    except RuntimeError as exc:
        assert str(exc) == "H566 stopped"
    else:
        raise AssertionError("live source silently skipped after conversion failure")
    assert not invoke("h566-live-p", kl.Ename("erased"))
    e["vlax-ename->vla-object"] = base_object
    # Clip only a copy. Its identity, style, widths, normal and XDATA survive
    # the Coordinates/SetBulge setters; the source remains byte-for-byte data.
    d.add("copy", "LWPOLYLINE", "H566_SRC", (0.0, -5.0, 0.0, 15.0), closed=False)
    d.ents["copy"]["pairs"].extend([(10, [0.0, -5.0]), (42, 0.0),
                                    (10, [0.0, 15.0]), (42, 0.0),
                                    (6, "DASHED"), (43, 0.3), (420, 0x123456),
                                    (210, [0.0, 0.0, 1.0]), (-3, ["OTHER", (1000, "keep")])])
    snapshot = copy.deepcopy(d.ents)
    keep = [p for p in snapshot["copy"]["pairs"] if p[0] not in (10, 42, 90)]
    assert invoke("kg-limit-copy", kl.Ename("copy"), [0.0, 10.0])
    assert [p for p in d.ents["copy"]["pairs"] if p[0] not in (10, 42, 90)] == keep
    assert d.ents["copy"]["box"] == (0.0, 0.0, 0.0, 10.0)
    assert all(d.ents[name] == ent for name, ent in snapshot.items() if name != "copy")
    # Native Circle properties are Center/Radius, never TEXT/LINE substitutes.
    args = ["H566_vongtron", [0.0, 90.0, 0.0], 3.125,
            "S", "G", "SRC", "TXT", "Km35+0.00", [0.0, 0.0, 0.0], 0.0]
    circle = invoke("cp-reg-tag-put", *args)
    assert circle and invoke("cp-reg-com-val", e["vla-get-center"](circle)) == [0.0, 90.0, 0.0]
    assert e["vla-get-radius"](circle) == 3.125
    for prop in ("textstring", "height", "startpoint", "endpoint", "insertionpoint"):
        try:
            e["vla-get-" + prop](circle)
        except AssertionError:
            pass
        else:
            raise AssertionError("Circle stub accepted non-circle property " + prop)
    markers = invoke("cp-reg-marks")
    assert len(markers) == 1 and markers[0][1:3] == ["TAG", circle], markers
    original = copy.deepcopy(d.ents[circle])
    for typ, layer, role, accepted in (
        ("CIRCLE", "h566_VongTron", "TAG", True),
        ("CIRCLE", "H566_SRC", "TAG", False),
        ("CIRCLE", "H566_lytrinh", "TAG", False),
        ("CIRCLE", "H566_vongtron", "TOP", False),
        ("CIRCLE", "H566_vongtron", "BOTTOM", False),
        ("TEXT", "H566_vongtron", "TAG", False),
        ("SOLID", "H566_vongtron", "TOP", False),
        ("LINE", "H566_vongtron", "GUIDE", False),
        ("TEXT", "H566_SRC", "TAG", True),
        ("TEXT", "H566_lytrinh", "TAG", True),
    ):
        ent = copy.deepcopy(original)
        ent.update(typ=typ, lay=layer)
        ent["pairs"] = [(0, typ) if p[0] == 0 else (8, layer) if p[0] == 8 else p
                        for p in ent["pairs"]]
        for p in ent["pairs"]:
            if p[0] == -3:
                p[1][2] = (1000, role)
        d.ents[circle] = ent
        out.com_reads.clear()
        assert bool(invoke("cp-reg-marks")) == accepted, (typ, layer, role)
        assert not any(api in ("TextString", "Height", "StartPoint", "EndPoint")
                       and n == circle for api, n in out.com_reads)
    d.ents[circle] = original
    print("PASS: Circle Center/Radius, exact TAG/type/layer ownership and legacy TEXT compatibility")
    print("PASS: no production native entity reads; requested-field ActiveX metadata/style, "
          "LINE points, 2D/heavy coordinates, signed bulges, fitted/closed/variable-width guards, "
          "text alignment/content/OCS, read failures, liveness and exact owner identity; "
          "copy-only clipping preserves style/XDATA; sources immutable")
    print("OFFLINE ONLY: synthetic API contracts, not native AutoCAD geometry or performance")


if __name__ == "__main__":
    main()
