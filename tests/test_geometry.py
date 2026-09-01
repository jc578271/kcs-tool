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
from kcs_core.geometry import (
    GeometryError,
    Region,
    apply_repair,
    discover,
    propose_repairs,
    reject_repair,
)
from kcs_core.profile import (
    MappingProfile,
    ProfileError,
    RoleRule,
    confirm_section,
    summary_hash,
)
from kcs_core.result import write_profile, write_sections
from kcs_core.run import start_run
from kcs_cli.main import main

FIXTURE = Path(__file__).parent / "fixtures"
TRACER = FIXTURE / "tracer_section.dxf"
DUMMY = FIXTURE / "dummy_source.dwg"


def _tracer_summary(model, section_id="sec-30620"):
    """Mirror conftest.build_tracer_summary (importlib mode cannot import it)."""
    by_layer = {}
    for e in model.entities:
        by_layer.setdefault(e.layer, []).append(e)
    existing = by_layer["HT"][0]
    design = by_layer["TK"][0]
    closures = by_layer["CLOSE"]
    return {
        "section_id": section_id,
        "station": {
            "original": "Km30+620",
            "metres": "30620",
            "canonical_id": "30620",
        },
        "roles": {
            "existing": [existing.handle],
            "design": [design.handle],
            "as-built": [],
            "k-boundary": [],
        },
        "closures": [c.handle for c in closures],
        "not_applicable": {
            "as-built": "no as-built line in section",
            "k-boundary": "no K boundary in section",
        },
        "units": "metres",
        "units_confirmed": True,
        "lobes": [],
        "repairs": [],
        "assignment": {},
        "blocked": False,
        "entities": {
            e.handle: {
                "dxftype": e.dxftype,
                "layer": e.layer,
                "aci": e.aci,
                "linetype": e.linetype,
                "closed": e.closed,
                "points": [
                    {"x": str(p.x), "y": str(p.y), "bulge": str(p.bulge)} for p in e.points
                ],
                "text": e.text,
                "insert": [str(e.insert[0]), str(e.insert[1])] if e.insert else None,
            }
            for e in model.entities
        },
    }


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
    proposals = discover(tmp_path, model, region, _profile())
    assert len(proposals) == 1
    assert proposals[0].section_id == "sec-30620"
    for p in proposals:
        for e in p.entities:
            assert all(v.x != Decimal(100) for v in e.points)


def test_on_boundary_included(tmp_path):
    model = _build_dxf(tmp_path, _tracer_entities())
    # xmin=0, xmax=10: vertices exactly on the edges are inside the closed bbox.
    region = Region(Decimal("0"), Decimal("0"), Decimal("10"), Decimal("4"))
    proposals = discover(tmp_path, model, region, _profile())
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
    proposals = discover(tmp_path, model, region, _profile())
    assert len(proposals) == 1
    for p in proposals:
        for e in p.entities:
            assert all(v.x >= Decimal(0) for v in e.points)


def test_empty_region(tmp_path):
    model = _build_dxf(tmp_path, _tracer_entities())
    zero = Region(Decimal("0"), Decimal("0"), Decimal("0"), Decimal("0"))
    assert discover(tmp_path, model, zero, _profile()) == []
    disjoint = Region(Decimal("100"), Decimal("100"), Decimal("110"), Decimal("110"))
    assert discover(tmp_path, model, disjoint, _profile()) == []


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
    proposals = discover(tmp_path, model, region, _profile())
    assert [p.section_id for p in proposals] == ["sec-30620", "sec-30640"]


def test_unique_confidence(tmp_path):
    model = _build_dxf(tmp_path, _tracer_entities())
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(tmp_path, model, region, _profile())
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
    proposals = discover(tmp_path, model, region, _profile())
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
    proposals = discover(tmp_path, model, region, _profile())
    assert len(proposals) == 1
    assert proposals[0].confidence == "low"
    assert proposals[0].station is None  # no silent identity


# --- Task 3: D-03 dual-region block and assignment ---


def _shared_entity_entities():
    """Two labelled sections plus a TK polyline spanning both local regions."""
    return _two_section_entities() + [
        {"kind": "LWPOLYLINE", "points": [(5, 1), (15, 1)], "layer": "TK"},
    ]


def _contested_handle(model):
    return [e for e in model.entities if e.layer == "TK" and len(e.points) == 2 and e.points[0].x == Decimal(5)][0]


def test_entity_in_two_regions_blocks_both(tmp_path):
    model = _build_dxf(tmp_path, _shared_entity_entities())
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("22"), Decimal("4"))
    proposals = discover(tmp_path, model, region, _profile())
    assert len(proposals) == 2
    by_id = {p.section_id: p for p in proposals}
    p1, p2 = by_id["sec-30620"], by_id["sec-30640"]
    assert p1.blocked and p2.blocked
    contested = _contested_handle(model)
    assert contested.handle in p1.block_reason
    assert contested.handle in p2.block_reason
    # the contested handle is not in either counted entity list
    assert all(e.handle != contested.handle for e in p1.entities)
    assert all(e.handle != contested.handle for e in p2.entities)


def test_explicit_assignment_clears_one(tmp_path):
    model = _build_dxf(tmp_path, _shared_entity_entities())
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("22"), Decimal("4"))
    contested = _contested_handle(model)
    assign = {contested.handle: "sec-30620"}
    proposals = discover(tmp_path, model, region, _profile(), assign=assign)
    by_id = {p.section_id: p for p in proposals}
    p1, p2 = by_id["sec-30620"], by_id["sec-30640"]
    assert not p1.blocked
    assert not p2.blocked
    assert any(e.handle == contested.handle for e in p1.entities)
    assert all(e.handle != contested.handle for e in p2.entities)


def test_assignment_persisted(tmp_path, tracer_model):
    run_dir = _setup_run(tmp_path)
    contested = [e for e in tracer_model.entities if e.layer == "HT"][0]
    assign = {contested.handle: "sec-30620"}
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    discover(run_dir, tracer_model, region, _profile(), assign=assign)
    assignments = json.loads((run_dir / "assignments.json").read_text(encoding="utf-8"))
    assert assignments == {contested.handle: "sec-30620"}
    # confirm_section copies the assignment onto the confirmed summary
    summary = _tracer_summary(tracer_model)
    summary["assignment"] = assign
    confirm_section(run_dir, summary)
    data = json.loads((run_dir / "summaries" / "sec-30620.json").read_text(encoding="utf-8"))
    assert data["assignment"] == assign


def test_no_double_count(tmp_path):
    model = _build_dxf(tmp_path, _shared_entity_entities())
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("22"), Decimal("4"))
    proposals = discover(tmp_path, model, region, _profile())
    contested = _contested_handle(model)
    for p in proposals:
        assert all(e.handle != contested.handle for e in p.entities)


def test_confirm_refuses_blocked(tmp_path, tracer_model):
    run_dir = _setup_run(tmp_path)
    summary = _tracer_summary(tracer_model)
    h = [e for e in tracer_model.entities if e.layer == "HT"][0].handle
    summary["blocked"] = True
    summary["assignment"] = {}
    summary["roles"]["existing"] = [h]
    with pytest.raises(ProfileError):
        confirm_section(run_dir, summary)
    assert not (run_dir / "summaries" / "sec-30620.json").exists()
    assert not (run_dir / "approvals.json").exists()


def test_compute_refuses_shared_handle(tmp_path, tracer_model):
    run_dir = _setup_run(tmp_path)
    h = [e for e in tracer_model.entities if e.layer == "HT"][0].handle
    s1 = _tracer_summary(tracer_model, section_id="sec-30620")
    s2 = _tracer_summary(tracer_model, section_id="sec-30621")
    confirm_section(run_dir, s1)
    confirm_section(run_dir, s2)
    with pytest.raises(AreaError) as ei:
        compute_section_areas(run_dir, "sec-30620")
    assert h in str(ei.value)


def test_assign_then_unique_compute(tmp_path, tracer_model):
    run_dir = _setup_run(tmp_path)
    h = [e for e in tracer_model.entities if e.layer == "HT"][0].handle
    s1 = _tracer_summary(tracer_model, section_id="sec-30620")
    s1["assignment"] = {h: "sec-30620"}
    # s2 shares handle H but owns no other geometry; assignment gives H to s1.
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
        "entities": s1["entities"],
    }
    confirm_section(run_dir, s1)
    confirm_section(run_dir, s2)
    ed1 = [a for a in compute_section_areas(run_dir, "sec-30620") if a.kind == "existing-design"][0]
    ed2 = [a for a in compute_section_areas(run_dir, "sec-30621") if a.kind == "existing-design"][0]
    assert ed1.total == Decimal(20)  # owner includes H
    assert ed2.total != Decimal(20)  # other excludes H


# --- Task 4 (03-04): repair proposals (D-08, D-09, D-14) ---


def _repair_section(tmp_path, entities):
    model = _build_dxf(tmp_path, entities)
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    return model, discover(tmp_path, model, region, _profile())[0]


def test_bridge_within_tolerance(tmp_path):
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (5, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(0, 2), (5, 0.005)], "layer": "TK"},
        ],
    )
    repairs = propose_repairs(tmp_path, model, section, _profile(), Decimal("0.010"))
    bridges = [r for r in repairs if r.kind == "bridge"]
    assert len(bridges) == 1
    b = bridges[0]
    assert b.before == [{"x": "5", "y": "0"}, {"x": "5", "y": "0.005"}]
    assert b.after == [{"x": "5", "y": "0"}, {"x": "5", "y": "0.005"}]
    assert b.tolerance == Decimal("0.010")
    assert b.units == "metres"
    # idempotent proposal_id across two calls (MAP-03)
    repairs2 = propose_repairs(tmp_path, model, section, _profile(), Decimal("0.010"))
    b2 = [r for r in repairs2 if r.kind == "bridge"][0]
    assert b.proposal_id == b2.proposal_id


def test_no_bridge_over_tolerance(tmp_path):
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (5, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(0, 2), (5, 0.020)], "layer": "TK"},
        ],
    )
    repairs = propose_repairs(tmp_path, model, section, _profile(), Decimal("0.010"))
    assert [r for r in repairs if r.kind == "bridge"] == []


def test_trim_extend_one_intersection(tmp_path):
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (5, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(3, 2), (3, 0.005)], "layer": "TK"},
        ],
    )
    repairs = propose_repairs(tmp_path, model, section, _profile(), Decimal("0.010"))
    trims = [r for r in repairs if r.kind == "trim-extend"]
    assert len(trims) == 1
    t = trims[0]
    assert t.before == [{"x": "3", "y": "0.005"}]
    assert t.after == [{"x": "3", "y": "0"}]


def test_two_intersections_refused(tmp_path):
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (5, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(3, 2), (3, -1)], "layer": "TK"},
            {"kind": "LWPOLYLINE", "points": [(0, 2), (5, 2)], "layer": "CLOSE"},
        ],
    )
    repairs = propose_repairs(tmp_path, model, section, _profile(), Decimal("0.010"))
    assert [r for r in repairs if r.kind == "trim-extend"] == []


def test_closure_proposal_open_ends(tmp_path):
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (10, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(0, 2), (10, 2)], "layer": "TK"},
        ],
    )
    repairs = propose_repairs(tmp_path, model, section, _profile(), Decimal("0.010"))
    closures = [r for r in repairs if r.kind == "closure"]
    assert len(closures) == 2
    coords = {tuple((p["x"], p["y"]) for p in c.before) for c in closures}
    assert (("0", "0"), ("0", "2")) in coords
    assert (("10", "0"), ("10", "2")) in coords


# --- Task 5 (03-04): accept or reject repairs (D-05, D-08, D-10) ---


def _bridge_section(tmp_path):
    """A section with a bridge-able right-end gap plus a left closure so the
    tracer summary builder (which requires a CLOSE layer) works."""
    return _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (5, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(0, 2), (5, 0.005)], "layer": "TK"},
            {"kind": "LINE", "p1": (0, 0), "p2": (0, 2), "layer": "CLOSE"},
        ],
    )


def test_apply_repair_updates_summary(tmp_path):
    model, section = _bridge_section(tmp_path)
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    bridge = [r for r in repairs if r.kind == "bridge"][0]
    summary = _tracer_summary(model)
    confirm_section(run_dir, summary)
    old_token = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))[0]
    apply_repair(run_dir, bridge.proposal_id)
    new_summary = json.loads(
        (run_dir / "summaries" / "sec-30620.json").read_text(encoding="utf-8")
    )
    assert new_summary["repairs"]
    assert new_summary["repairs"][0]["proposal_id"] == bridge.proposal_id
    assert new_summary["repairs"][0]["after"] == bridge.after
    # CR-02: apply changes the working linework too, not only the sidecar.
    assert any(h.startswith("repair:") for h in new_summary["closures"])
    assert any(
        h in new_summary["entities"] and h.startswith("repair:")
        for h in new_summary["closures"]
    )
    # applying a repair changes the summary content, so the old token fails (D-05)
    assert summary_hash(new_summary) != old_token["summary_hash"]


def test_reject_requires_reason(tmp_path):
    model, section = _bridge_section(tmp_path)
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    bridge = [r for r in repairs if r.kind == "bridge"][0]
    with pytest.raises(GeometryError):
        reject_repair(run_dir, bridge.proposal_id, path="exclude", reason="")


def test_reject_exclude(tmp_path):
    model, section = _bridge_section(tmp_path)
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    bridge = [r for r in repairs if r.kind == "bridge"][0]
    summary = _tracer_summary(model)
    confirm_section(run_dir, summary)
    reject_repair(run_dir, bridge.proposal_id, path="exclude", reason="gap:right")
    exceptions = json.loads((run_dir / "exceptions.json").read_text(encoding="utf-8"))
    assert any(
        e["proposal_id"] == bridge.proposal_id and e["reason"] == "gap:right"
        for e in exceptions
    )
    # CR-03: the exclude records kind and section_id so compute can honour it.
    e = next(e for e in exceptions if e["proposal_id"] == bridge.proposal_id)
    assert e["kind"] == "existing-design"
    assert e["section_id"] == "sec-30620"
    # CR-03: the affected kind is omitted from approved totals.
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.status != "approved"
    assert ed.total is None
    assert ed.unavailable_reason == "gap:right"
    # no invented after-geometry: the confirmed summary is unchanged
    data = json.loads((run_dir / "summaries" / "sec-30620.json").read_text(encoding="utf-8"))
    assert data["repairs"] == []


def test_reject_repick(tmp_path):
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (5, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(3, 2), (3, 0.005)], "layer": "TK"},
        ],
    )
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    trim = [r for r in repairs if r.kind == "trim-extend"][0]
    reject_repair(run_dir, trim.proposal_id, path="repick", reason="wrong line")
    repick = json.loads((run_dir / "repick.json").read_text(encoding="utf-8"))
    # the design role's handle is dropped so the next confirm must re-pick
    assert trim.handles[0] in repick.get("design", [])
    # the section is left unconfirmed
    assert not (run_dir / "summaries" / "sec-30620.json").exists()
    # CR-03: confirm refuses a summary that still lists the repicked handle.
    with pytest.raises(ProfileError):
        confirm_section(run_dir, _confirmed_summary(model))
    assert not (run_dir / "summaries" / "sec-30620.json").exists()
    # CR-03: a summary that replaces the dropped design handle is accepted.
    replacement = _confirmed_summary(model)
    replacement["roles"]["design"] = ["OTHER"]
    confirm_section(run_dir, replacement)
    assert (run_dir / "summaries" / "sec-30620.json").exists()


# --- Task 8 (03-08): CR-03 exclude omits kind; repick refuses confirm handles ---


def test_cr03_exclude_omits_kind(tmp_path):
    """Rejecting a repair along the exclude path keeps the affected kind off the
    approved totals: existing-design is status excluded with total None (not a
    Decimal 0) and the named reason (D-10, GEO-02, CR-03)."""
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (10, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(0, 2), (10, 2)], "layer": "TK"},
            {"kind": "LINE", "p1": (0, 0), "p2": (0, 2), "layer": "CLOSE"},
            {"kind": "LINE", "p1": (10, 0), "p2": (10, 2), "layer": "CLOSE"},
        ],
    )
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    closure = [r for r in repairs if r.kind == "closure"][0]
    confirm_section(run_dir, _tracer_summary(model))
    # Before the exclude the section computes existing-design 20.
    ed_before = [
        a for a in compute_section_areas(run_dir, "sec-30620") if a.kind == "existing-design"
    ][0]
    assert ed_before.status == "approved" and ed_before.total == Decimal(20)

    reject_repair(run_dir, closure.proposal_id, path="exclude", reason="gap:right")
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.status != "approved"
    assert ed.total is None
    assert ed.unavailable_reason == "gap:right"
    # Independently complete kinds in the same section still compute (D-07).
    asbuilt = [a for a in areas if a.kind == "existing-asbuilt"][0]
    assert asbuilt.unavailable_reason  # not-applicable -> unavailable, not excluded


def test_cr03_repick_refuses_confirm(tmp_path):
    """confirm_section refuses a summary that still lists a repicked handle and
    accepts one that replaces it (D-10, CR-03)."""
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (5, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(3, 2), (3, 0.005)], "layer": "TK"},
        ],
    )
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    trim = [r for r in repairs if r.kind == "trim-extend"][0]
    reject_repair(run_dir, trim.proposal_id, path="repick", reason="wrong line")
    with pytest.raises(ProfileError) as ei:
        confirm_section(run_dir, _confirmed_summary(model))
    assert trim.handles[0] in str(ei.value)
    assert not (run_dir / "summaries" / "sec-30620.json").exists()
    replacement = _confirmed_summary(model)
    replacement["roles"]["design"] = ["OTHER"]
    confirm_section(run_dir, replacement)
    assert (run_dir / "summaries" / "sec-30620.json").exists()


# --- Task 6 (03-06): D-05 last-token recovery + MAP-03 apply-to-linework ---


def _summary_entities(model):
    """Entity dicts from a parsed model (same shape as persisted summaries)."""
    return {
        e.handle: {
            "dxftype": e.dxftype,
            "layer": e.layer,
            "aci": e.aci,
            "linetype": e.linetype,
            "closed": e.closed,
            "points": [
                {"x": str(p.x), "y": str(p.y), "bulge": str(p.bulge)} for p in e.points
            ],
            "text": e.text,
            "insert": [str(e.insert[0]), str(e.insert[1])] if e.insert else None,
        }
        for e in model.entities
    }


def _confirmed_summary(model, section_id="sec-30620"):
    """A confirmed summary with empty closures for an HT+TK role pair, built
    from the parsed model's real handles."""
    ht = [e for e in model.entities if e.layer == "HT"][0]
    tk = [e for e in model.entities if e.layer == "TK"][0]
    return {
        "section_id": section_id,
        "station": {"original": "Km30+620", "metres": "30620", "canonical_id": "30620"},
        "roles": {
            "existing": [ht.handle],
            "design": [tk.handle],
            "as-built": [],
            "k-boundary": [],
        },
        "closures": [],
        "not_applicable": {
            "as-built": "no as-built line in section",
            "k-boundary": "no K boundary in section",
        },
        "units": "metres",
        "units_confirmed": True,
        "lobes": [],
        "repairs": [],
        "assignment": {},
        "blocked": False,
        "entities": _summary_entities(model),
    }


def test_cr01_reconfirm_after_apply_compute_succeeds(tmp_path):
    """Confirm an open pair, apply both accepted closures, re-confirm, then
    compute existing-design area 20 (D-05, D-08, D-14, CR-01, CR-02)."""
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (10, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(0, 2), (10, 2)], "layer": "TK"},
        ],
    )
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    closures = [r for r in repairs if r.kind == "closure"]
    assert len(closures) == 2

    summary = _confirmed_summary(model)
    confirm_section(run_dir, summary)
    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert len(ledger) == 1

    for c in closures:
        apply_repair(run_dir, c.proposal_id)

    mutated = json.loads(
        (run_dir / "summaries" / "sec-30620.json").read_text(encoding="utf-8")
    )
    # CR-02: accepted closures entered the working linework, not a sidecar only.
    repair_pts = {
        frozenset((p["x"], p["y"]) for p in e["points"])
        for h, e in mutated["entities"].items()
        if h.startswith("repair:")
    }
    assert repair_pts == {
        frozenset((p["x"], p["y"]) for p in c.after) for c in closures
    }
    assert all(h.startswith("repair:") for h in mutated["closures"])

    # D-05: re-confirm the mutated summary restores compute (append-only, last-wins).
    confirm_section(run_dir, mutated)
    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert len(ledger) == 2
    assert ledger[-1]["approved"] is True
    assert ledger[-1]["summary_hash"] == summary_hash(mutated)
    assert ledger[0]["summary_hash"] != summary_hash(mutated)

    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.total == Decimal(20)
    assert ed.exceptions == []


def test_cr02_trim_extend_replaces_endpoint(tmp_path):
    """Trim-extend apply moves the matching endpoint of the working TK line to
    the proposed after point and leaves the HT line untouched (D-08, CR-02)."""
    model, section = _repair_section(
        tmp_path,
        [
            {"kind": "LWPOLYLINE", "points": [(0, 0), (5, 0)], "layer": "HT"},
            {"kind": "LWPOLYLINE", "points": [(3, 2), (3, 0.005)], "layer": "TK"},
        ],
    )
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    trims = [r for r in repairs if r.kind == "trim-extend"]
    assert len(trims) == 1
    trim = trims[0]
    assert trim.before == [{"x": "3", "y": "0.005"}]
    assert trim.after == [{"x": "3", "y": "0"}]

    ht = [e for e in model.entities if e.layer == "HT"][0]
    tk = [e for e in model.entities if e.layer == "TK"][0]
    ht_points = _summary_entities(model)[ht.handle]["points"]
    confirm_section(run_dir, _confirmed_summary(model))
    apply_repair(run_dir, trim.proposal_id)

    mutated = json.loads(
        (run_dir / "summaries" / "sec-30620.json").read_text(encoding="utf-8")
    )
    tk_points = mutated["entities"][tk.handle]["points"]

    def xy(pt):
        return (Decimal(pt["x"]), Decimal(pt["y"]))

    # trim-extend moves the matching working endpoint to after, others unchanged
    assert xy(tk_points[0]) == (Decimal("3"), Decimal("2"))
    assert xy(tk_points[-1]) == (Decimal("3"), Decimal("0"))
    assert mutated["entities"][ht.handle]["points"] == ht_points
    # no closure entity is inserted for trim-extend
    assert not any(h.startswith("repair:") for h in mutated["closures"])


def test_cli_repair(tmp_path, monkeypatch):
    model, section = _bridge_section(tmp_path)
    run_dir = _setup_run(tmp_path)
    repairs = propose_repairs(run_dir, model, section, _profile(), Decimal("0.010"))
    bridge = [r for r in repairs if r.kind == "bridge"][0]
    summary = _tracer_summary(model)
    confirm_section(run_dir, summary)
    monkeypatch.chdir(tmp_path)
    run_id = run_dir.name

    rc = main(["repair", "--run", run_id, "--proposal-id", bridge.proposal_id, "--accept"])
    assert rc == 0
    data = json.loads((run_dir / "summaries" / "sec-30620.json").read_text(encoding="utf-8"))
    assert data["repairs"]

    rc = main(
        [
            "repair",
            "--run",
            run_id,
            "--proposal-id",
            bridge.proposal_id,
            "--reject",
            "--reason",
            "exclude:gap",
        ]
    )
    assert rc == 0
    exceptions = json.loads((run_dir / "exceptions.json").read_text(encoding="utf-8"))
    assert any(e["proposal_id"] == bridge.proposal_id for e in exceptions)
    # reject did not invent after-geometry: the summary repairs are unchanged
    data2 = json.loads((run_dir / "summaries" / "sec-30620.json").read_text(encoding="utf-8"))
    assert data2["repairs"] == data["repairs"]


def test_cli_repair_propose(tmp_path, monkeypatch):
    """kcs repair --propose --section persists repairs.json with a proposal_id
    through propose_repairs (IN-01, MAP-03)."""
    run_dir = _setup_run(tmp_path)
    work = run_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    dxf = work / "tracer_section.dxf"
    dxf.write_bytes(TRACER.read_bytes())
    write_profile(run_dir, _profile())
    model = parse_dxf(dxf)
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(run_dir, model, region, _profile())
    write_sections(run_dir, proposals)
    monkeypatch.chdir(tmp_path)
    run_id = run_dir.name
    rc = main(["repair", "--run", run_id, "--propose", "--section", "sec-30620"])
    assert rc == 0
    repairs = json.loads((run_dir / "repairs.json").read_text(encoding="utf-8"))
    assert repairs
    assert any(
        r.get("kind") in ("bridge", "closure") and r.get("proposal_id") for r in repairs
    )
