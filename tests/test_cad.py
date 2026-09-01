"""cad.py tests: parse_dxf suffix guard, INSUNITS, bulge densification, and the
require_working_dxf hash guard (ING-03, T-03-01, T-03-03)."""

from decimal import Decimal
from pathlib import Path

import ezdxf
import pytest

from kcs_core.cad import CadError, parse_dxf, require_working_dxf
from kcs_core.run import start_run

FIXTURE = Path(__file__).parent / "fixtures"
TRACER = FIXTURE / "tracer_section.dxf"
DUMMY = FIXTURE / "dummy_source.dwg"


def test_parse_dxf_refuses_dwg(tmp_path, monkeypatch):
    dwg = tmp_path / "x.dwg"
    dwg.write_bytes(b"not a real dwg")

    def _boom(*a, **k):
        raise AssertionError("ezdxf.readfile must not be called for a dwg suffix")

    monkeypatch.setattr("kcs_core.cad.ezdxf.readfile", _boom)
    with pytest.raises(CadError) as ei:
        parse_dxf(dwg)
    assert "dwg" in str(ei.value)


def test_parse_dxf_insunits():
    model = parse_dxf(TRACER)
    assert model.insunits == 6
    types = [e.dxftype for e in model.entities]
    assert types.count("TEXT") == 1
    assert types.count("LWPOLYLINE") == 2
    assert types.count("LINE") == 2
    text = [e for e in model.entities if e.dxftype == "TEXT"][0]
    assert text.text == "Km30+620"


def test_lwpolyline_densify_off_chord(tmp_path):
    # CR-04: a bulged segment must be stored as ordered flattened arc samples, not
    # as the original chord pair concatenated with an arc tail. The old test only
    # checked len>2 (true of chord-plus-tail) and first bulge==1, so it escaped CR-04.
    doc = ezdxf.new("R2013")
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0, 1), (10, 0, 0)], format="xyb")
    p = tmp_path / "bulge.dxf"
    doc.saveas(p)
    model = parse_dxf(p)
    lws = [e for e in model.entities if e.dxftype == "LWPOLYLINE"]
    assert len(lws) == 1
    pts = lws[0].points
    assert len(pts) > 2
    # segment start and end are preserved
    assert pts[0].x == Decimal(0) and abs(pts[0].y) < Decimal("0.000001")
    assert pts[-1].x == Decimal(10) and abs(pts[-1].y) < Decimal("0.000001")
    # at least one interior sample lies off the chord y=0
    assert any(abs(v.y) > Decimal("0.000001") for v in pts[1:-1])
    # the bulge 1 is consumed; no stored vertex still carries it
    assert not any(v.bulge == Decimal(1) for v in pts)


def test_lwpolyline_chord_when_bulge_zero(tmp_path):
    # straight (bulge 0) segments keep exactly their two vertices, in order
    doc = ezdxf.new("R2013")
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0, 0), (10, 0, 0)], format="xyb")
    p = tmp_path / "chord.dxf"
    doc.saveas(p)
    model = parse_dxf(p)
    lws = [e for e in model.entities if e.dxftype == "LWPOLYLINE"]
    assert len(lws) == 1
    pts = lws[0].points
    assert [(v.x, v.y) for v in pts] == [
        (Decimal(0), Decimal(0)),
        (Decimal(10), Decimal(0)),
    ]


def test_polyline_densify_off_chord(tmp_path):
    # CR-04 / ING-03: old-style POLYLINE vertex bulge densifies exactly like a
    # LWPOLYLINE — ordered off-chord samples, not two chord vertices coerced to
    # bulge Decimal 0 (which would silently collapse the arc to a chord).
    doc = ezdxf.new("R2013")
    msp = doc.modelspace()
    pl = msp.add_polyline2d([(0, 0), (10, 0)])
    pl.vertices[0].dxf.bulge = 1
    p = tmp_path / "polyline_bulge.dxf"
    doc.saveas(p)
    model = parse_dxf(p)
    pls = [e for e in model.entities if e.dxftype == "POLYLINE"]
    assert len(pls) == 1
    pts = pls[0].points
    assert len(pts) > 2
    # segment start and end are preserved
    assert pts[0].x == Decimal(0) and abs(pts[0].y) < Decimal("0.000001")
    assert pts[-1].x == Decimal(10) and abs(pts[-1].y) < Decimal("0.000001")
    # at least one interior sample lies off the chord y=0
    assert any(abs(v.y) > Decimal("0.000001") for v in pts[1:-1])


def test_require_working_dxf_hash_guard(tmp_path):
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    work = run_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    dxf = work / "tracer_section.dxf"
    dxf.write_bytes(TRACER.read_bytes())
    # active run -> ok
    require_working_dxf(run_dir, dxf)
    # lock the run by changing the source
    src.write_bytes(b"changed\n")
    with pytest.raises(CadError) as ei:
        require_working_dxf(run_dir, dxf)
    assert "locked" in str(ei.value)
