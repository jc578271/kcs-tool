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


def test_lwpolyline_keeps_bulge(tmp_path):
    doc = ezdxf.new("R2013")
    msp = doc.modelspace()
    lw = msp.add_lwpolyline([(0, 0), (10, 0)])
    lw[0].dxf.bulge = 1
    p = tmp_path / "bulge.dxf"
    doc.saveas(p)
    model = parse_dxf(p)
    lws = [e for e in model.entities if e.dxftype == "LWPOLYLINE"]
    assert len(lws) == 1
    assert lws[0].points[0].bulge == Decimal(1)
    assert len(lws[0].points) > 2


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
