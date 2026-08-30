"""area.py tests: existing-design area 20, unavailable kinds, and the D-03
duplicate-handle / assignment ownership guards."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.area import AreaError, compute_section_areas
from kcs_core.profile import confirm_section
from kcs_core.run import start_run

FIXTURE = Path(__file__).parent / "fixtures"
DUMMY = FIXTURE / "dummy_source.dwg"


def _setup_run(tmp_path):
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    return start_run(tmp_path, [src])


def _confirm(run_dir, summary):
    confirm_section(run_dir, summary)
    return run_dir / "summaries" / f"{summary['section_id']}.json"


def test_existing_design_area_20(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, tracer_summary)
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.total == Decimal(20)
    assert len(ed.components) == 1
    assert ed.exceptions == []
    assert ed.status == "approved"


def test_na_kinds_unavailable(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, tracer_summary)
    areas = compute_section_areas(run_dir, "sec-30620")
    by_kind = {a.kind: a for a in areas}
    for kind in ("existing-asbuilt", "design-asbuilt", "k95", "k98"):
        a = by_kind[kind]
        assert a.unavailable_reason
        assert a.total != Decimal(0)


def test_compute_refuses_duplicate_handle(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    s1 = dict(tracer_summary, section_id="sec-30620")
    s2 = dict(tracer_summary, section_id="sec-30621")
    _confirm(run_dir, s1)
    _confirm(run_dir, s2)
    with pytest.raises(AreaError) as ei:
        compute_section_areas(run_dir, "sec-30620")
    assert "handle" in str(ei.value)


def test_compute_unique_handle_after_assignment(tmp_path, tracer_model):
    run_dir = _setup_run(tmp_path)
    h = [e for e in tracer_model.entities if e.layer == "HT"][0].handle
    # s1 owns the full tracer section; s2 shares handle H but assignment gives
    # H to s1, so s2 owns no geometry.
    s1 = {
        "section_id": "sec-30620",
        "station": {"original": "Km30+620", "metres": "30620", "canonical_id": "30620"},
        "roles": {"existing": [h], "design": [], "as-built": [], "k-boundary": []},
        "closures": [],
        "not_applicable": {
            "as-built": "no as-built line in section",
            "k-boundary": "no K boundary in section",
        },
        "units": "metres",
        "units_confirmed": True,
        "lobes": [],
        "repairs": [],
        "assignment": {h: "sec-30620"},
        "blocked": False,
        "entities": {
            e.handle: {
                "dxftype": e.dxftype,
                "layer": e.layer,
                "aci": e.aci,
                "linetype": e.linetype,
                "closed": e.closed,
                "points": [
                    {"x": str(p.x), "y": str(p.y), "bulge": str(p.bulge)}
                    for p in e.points
                ],
                "text": e.text,
                "insert": [str(e.insert[0]), str(e.insert[1])] if e.insert else None,
            }
            for e in tracer_model.entities
        },
    }
    s2 = dict(s1, section_id="sec-30621", assignment={h: "sec-30620"})
    _confirm(run_dir, s1)
    _confirm(run_dir, s2)
    ed1 = [a for a in compute_section_areas(run_dir, "sec-30620") if a.kind == "existing-design"][0]
    ed2 = [a for a in compute_section_areas(run_dir, "sec-30621") if a.kind == "existing-design"][0]
    assert ed1.total == Decimal(20)  # owner includes H
    assert ed2.total != Decimal(20)  # other excludes H
