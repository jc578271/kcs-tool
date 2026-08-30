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


def _line_entity(layer, p1, p2, text=None):
    return {
        "dxftype": "LWPOLYLINE",
        "layer": layer,
        "aci": 0,
        "linetype": "",
        "closed": False,
        "points": [
            {"x": str(p1[0]), "y": str(p1[1]), "bulge": "0"},
            {"x": str(p2[0]), "y": str(p2[1]), "bulge": "0"},
        ],
        "text": text,
        "insert": None,
    }


def _text_entity(text, pos):
    return {
        "dxftype": "TEXT",
        "layer": "LABEL",
        "aci": 0,
        "linetype": "",
        "closed": None,
        "points": [],
        "text": text,
        "insert": [str(pos[0]), str(pos[1])],
    }


def _summary_with_asbuilt(tracer_summary):
    """tracer_summary plus a confirmed as-built line at y=1 (area 10 each side)."""
    s = dict(tracer_summary)
    s["roles"] = dict(s["roles"])
    s["roles"]["as-built"] = ["AB1"]
    s["entities"] = dict(s["entities"])
    s["entities"]["AB1"] = _line_entity("HC", (0, 1), (10, 1))
    s["not_applicable"] = {}
    return s


def _summary_with_k_region(tracer_summary):
    """tracer_summary plus a confirmed k95 square at (20,0)-(22,2), area 4."""
    s = dict(tracer_summary)
    s["not_applicable"] = {"as-built": "no as-built line in section"}
    handles = ["K1", "K2", "K3", "K4"]
    ents = {
        "K1": _line_entity("K95", (20, 0), (22, 0)),
        "K2": _line_entity("K95", (22, 0), (22, 2)),
        "K3": _line_entity("K95", (22, 2), (20, 2)),
        "K4": _line_entity("K95", (20, 2), (20, 0)),
    }
    s["entities"] = dict(s["entities"])
    s["entities"].update(ents)
    s["entities"]["KTXT"] = _text_entity("K98 leftover", (21, 1))
    s["roles"] = dict(s["roles"])
    s["roles"]["k-boundary"] = handles
    s["k_regions"] = [
        {
            "class": "k95",
            "region_id": "k95-30620-a",
            "provenance_text": "K95",
            "suggested_order": ["bottom", "top"],
            "handles": handles,
        }
    ]
    return s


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


def test_compute_unique_handle_after_assignment(tmp_path, tracer_summary, tracer_model):
    run_dir = _setup_run(tmp_path)
    h = [e for e in tracer_model.entities if e.layer == "HT"][0].handle
    # s1 owns the full tracer section; s2 shares handle H but assignment gives
    # H to s1, so s2 owns no geometry.
    s1 = dict(tracer_summary, assignment={h: "sec-30620"})
    s2 = {
        "section_id": "sec-30621",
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
        "entities": tracer_summary["entities"],
    }
    _confirm(run_dir, s1)
    _confirm(run_dir, s2)
    ed1 = [a for a in compute_section_areas(run_dir, "sec-30620") if a.kind == "existing-design"][0]
    ed2 = [a for a in compute_section_areas(run_dir, "sec-30621") if a.kind == "existing-design"][0]
    assert ed1.total == Decimal(20)  # owner includes H
    assert ed2.total != Decimal(20)  # other excludes H


def test_existing_asbuilt_and_design_asbuilt(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, _summary_with_asbuilt(tracer_summary))
    areas = compute_section_areas(run_dir, "sec-30620")
    by_kind = {a.kind: a for a in areas}
    for kind in ("existing-design", "existing-asbuilt", "design-asbuilt"):
        a = by_kind[kind]
        assert a.status == "approved"
        assert a.total is not None
        assert a.total > Decimal(0)
    assert by_kind["existing-design"].total == Decimal(20)
    assert by_kind["existing-asbuilt"].total == Decimal(10)
    assert by_kind["design-asbuilt"].total == Decimal(10)


def test_na_asbuilt_unavailable(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    s = dict(tracer_summary)
    s["not_applicable"] = {"as-built": "no-hc", "k-boundary": "no K boundary in section"}
    _confirm(run_dir, s)
    areas = compute_section_areas(run_dir, "sec-30620")
    by_kind = {a.kind: a for a in areas}
    for kind in ("existing-asbuilt", "design-asbuilt"):
        a = by_kind[kind]
        assert a.unavailable_reason == "no-hc"
        assert a.total is None
    assert by_kind["existing-design"].total == Decimal(20)


def test_k_region_confirmed_class(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, _summary_with_k_region(tracer_summary))
    areas = compute_section_areas(run_dir, "sec-30620")
    k95 = [a for a in areas if a.kind == "k95"][0]
    assert k95.total == Decimal(4)
    assert k95.components[0]["component_id"] == "k95-30620-a"
    assert k95.components[0]["provenance_text"] == "K95"


def test_k_suggested_order_not_identity(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, _summary_with_k_region(tracer_summary))
    areas = compute_section_areas(run_dir, "sec-30620")
    k95 = [a for a in areas if a.kind == "k95"][0]
    assert k95.components[0]["suggested_order"] == ["bottom", "top"]
    assert k95.components[0]["component_id"] == "k95-30620-a"
