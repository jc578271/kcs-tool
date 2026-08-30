"""geometry.py tests: region-bounded discovery (D-01), ordered proposals and
low-confidence nearest labels (D-02), and the D-03 dual-region block at
discover, confirm, and compute."""

import json
from decimal import Decimal
from pathlib import Path

import ezdxf
import pytest

from kcs_core.area import AreaError, compute_section_areas
from kcs_core.cad import parse_dxf
from kcs_core.geometry import Region, discover
from kcs_core.profile import (
    MappingProfile,
    ProfileError,
    RoleRule,
    confirm_section,
)
from kcs_core.run import start_run

FIXTURE = Path(__file__).parent / "fixtures"
DUMMY = FIXTURE / "dummy_source.dwg"


def _profile():
    return MappingProfile(
        schema_version=1,
        version="1",
        units="metres",
        gap_tolerance=Decimal("0.010"),
        rules=[
            RoleRule("existing", ["HT"], [], []),
            RoleRule("design", ["TK"], [], []),
            RoleRule("closure", ["CLOSE"], [], []),
        ],
    )


def _setup_run(tmp_path):
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    return start_run(tmp_path, [src])


def _build_dxf(tmp_path, entities):
    """Build a DXF in tmp_path from a list of entity dicts and parse it."""
    doc = ezdxf.new("R2013")
    msp = doc.modelspace()
    for ent in entities:
        kind = ent["kind"]
        if kind == "TEXT":
            msp.add_text(
                ent["text"],
                dxfattribs={"insert": (ent["x"], ent["y"]), "layer": ent.get("layer", "LABEL")},
            )
        elif kind == "LWPOLYLINE":
            msp.add_lwpolyline(ent["points"], dxfattribs={"layer": ent.get("layer", "0")})
        elif kind == "LINE":
            msp.add_line(ent["p1"], ent["p2"], dxfattribs={"layer": ent.get("layer", "0")})
    p = tmp_path / "test.dxf"
    doc.saveas(p)
    return parse_dxf(p)


def _tracer_entities():
    """The canonical tracer section geometry (Km30+620 at x=5)."""
    return [
        {"kind": "TEXT", "text": "Km30+620", "x": 5, "y": 3.5, "layer": "LABEL"},
        {"kind": "LWPOLYLINE", "points": [(0, 0), (10, 0)], "layer": "HT"},
        {"kind": "LWPOLYLINE", "points": [(0, 2), (10, 2)], "layer": "TK"},
        {"kind": "LINE", "p1": (0, 0), "p2": (0, 2), "layer": "CLOSE"},
        {"kind": "LINE", "p1": (10, 0), "p2": (10, 2), "layer": "CLOSE"},
    ]


# --- Task 1: region-bounded discovery (D-01, MAP-02 boundary) ---


def test_outside_region_ignored(tmp_path):
    entities = _tracer_entities() + [
        {"kind": "TEXT", "text": "Km30+800", "x": 100, "y": 3.5, "layer": "LABEL"},
        {"kind": "LWPOLYLINE", "points": [(100, 0), (110, 0)], "layer": "HT"},
    ]
    model = _build_dxf(tmp_path, entities)
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(Path("."), model, region, _profile())
    assert len(proposals) == 1
    assert proposals[0].section_id == "sec-30620"
    for p in proposals:
        for e in p.entities:
            assert all(v.x != Decimal(100) for v in e.points)


def test_on_boundary_included(tmp_path):
    model = _build_dxf(tmp_path, _tracer_entities())
    # xmin=0, xmax=10: vertices exactly on the edges are inside the closed bbox.
    region = Region(Decimal("0"), Decimal("0"), Decimal("10"), Decimal("4"))
    proposals = discover(Path("."), model, region, _profile())
    assert len(proposals) == 1
    ht = [e for p in proposals for e in p.entities if e.layer == "HT"][0]
    xs = {v.x for v in ht.points}
    assert Decimal(0) in xs and Decimal(10) in xs


def test_one_unit_outside_excluded(tmp_path):
    entities = _tracer_entities() + [
        {"kind": "LWPOLYLINE", "points": [(-0.001, 0), (-0.001, 2)], "layer": "HT"},
    ]
    model = _build_dxf(tmp_path, entities)
    region = Region(Decimal("0"), Decimal("0"), Decimal("10"), Decimal("4"))
    proposals = discover(Path("."), model, region, _profile())
    assert len(proposals) == 1
    for p in proposals:
        for e in p.entities:
            assert all(v.x >= Decimal(0) for v in e.points)


def test_empty_region(tmp_path):
    model = _build_dxf(tmp_path, _tracer_entities())
    zero = Region(Decimal("0"), Decimal("0"), Decimal("0"), Decimal("0"))
    assert discover(Path("."), model, zero, _profile()) == []
    disjoint = Region(Decimal("100"), Decimal("100"), Decimal("110"), Decimal("110"))
    assert discover(Path("."), model, disjoint, _profile()) == []


# --- Task 2: ordered proposals and low-confidence nearest labels (D-02) ---


def _two_section_entities():
    """Two labelled sections (Km30+620 at x=5, Km30+640 at x=15) with disjoint
    geometry so the midpoint split does not create a shared boundary entity."""
    return [
        {"kind": "TEXT", "text": "Km30+620", "x": 5, "y": 3.5, "layer": "LABEL"},
        {"kind": "LWPOLYLINE", "points": [(0, 0), (9, 0)], "layer": "HT"},
        {"kind": "LWPOLYLINE", "points": [(0, 2), (9, 2)], "layer": "TK"},
        {"kind": "LINE", "p1": (0, 0), "p2": (0, 2), "layer": "CLOSE"},
        {"kind": "LINE", "p1": (9, 0), "p2": (9, 2), "layer": "CLOSE"},
        {"kind": "TEXT", "text": "Km30+640", "x": 15, "y": 3.5, "layer": "LABEL"},
        {"kind": "LWPOLYLINE", "points": [(11, 0), (20, 0)], "layer": "HT"},
        {"kind": "LWPOLYLINE", "points": [(11, 2), (20, 2)], "layer": "TK"},
        {"kind": "LINE", "p1": (11, 0), "p2": (11, 2), "layer": "CLOSE"},
        {"kind": "LINE", "p1": (20, 0), "p2": (20, 2), "layer": "CLOSE"},
    ]


def test_ordered_by_metres(tmp_path):
    model = _build_dxf(tmp_path, _two_section_entities())
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("22"), Decimal("4"))
    proposals = discover(Path("."), model, region, _profile())
    assert [p.section_id for p in proposals] == ["sec-30620", "sec-30640"]


def test_unique_confidence(tmp_path):
    model = _build_dxf(tmp_path, _tracer_entities())
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(Path("."), model, region, _profile())
    assert len(proposals) == 1
    assert proposals[0].confidence == "unique"


def test_low_confidence_nearest(tmp_path):
    # A geometry cluster with no unique parseable TEXT -> low confidence with
    # evidence naming the nearest original text and its distance (D-02).
    entities = [
        {"kind": "LWPOLYLINE", "points": [(0, 0), (10, 0)], "layer": "HT"},
        {"kind": "LWPOLYLINE", "points": [(0, 2), (10, 2)], "layer": "TK"},
        {"kind": "LINE", "p1": (0, 0), "p2": (0, 2), "layer": "CLOSE"},
        {"kind": "LINE", "p1": (10, 0), "p2": (10, 2), "layer": "CLOSE"},
        {"kind": "TEXT", "text": "30.087", "x": 5, "y": 3.5, "layer": "LABEL"},
    ]
    model = _build_dxf(tmp_path, entities)
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(Path("."), model, region, _profile())
    assert len(proposals) == 1
    p = proposals[0]
    assert p.confidence == "low"
    assert p.evidence["nearest_text"] == "30.087"
    assert p.evidence["distance"] is not None
    assert p.evidence["handle"]


def test_ambiguous_text_not_silent(tmp_path):
    # An Ambiguous label must not become a confirmed (unique) section identity.
    entities = [
        {"kind": "TEXT", "text": "30.087", "x": 5, "y": 3.5, "layer": "LABEL"},
        {"kind": "LWPOLYLINE", "points": [(0, 0), (10, 0)], "layer": "HT"},
    ]
    model = _build_dxf(tmp_path, entities)
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(Path("."), model, region, _profile())
    assert len(proposals) == 1
    assert proposals[0].confidence == "low"
    assert proposals[0].station is None  # no silent identity
