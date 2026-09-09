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


def _discover(run_dir, summary):
    """One non-excluded sections.json row, as geometry propose persists it."""
    from kcs_core.result import write_sections

    write_sections(
        run_dir,
        [
            {
                "section_id": summary["section_id"],
                "station": summary["station"],
                "excluded": False,
            }
        ],
    )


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


def _ring_entity(layer, points):
    return {
        "dxftype": "LWPOLYLINE",
        "layer": layer,
        "aci": 0,
        "linetype": "",
        "closed": True,
        "points": [{"x": str(x), "y": str(y), "bulge": "0"} for x, y in points],
        "text": None,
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


def _summary_with_two_lobe_k_region(tracer_summary):
    """tracer_summary plus a k95 region whose open lines polygonize to TWO
    polygons (two squares at y=10..12, clear of the tracer lines): each paid
    component must keep its centroid-hash lobe id (WR-05, G-07-2)."""
    s = dict(tracer_summary)
    s["not_applicable"] = {}
    handles: list[str] = []
    ents = {}
    for base, prefix in ((0, "A"), (10, "B")):
        ring = [(base, 10), (base + 2, 10), (base + 2, 12), (base, 12)]
        for i in range(4):
            hid = f"{prefix}{i}"
            handles.append(hid)
            ents[hid] = _line_entity("K95", ring[i], ring[(i + 1) % 4])
    s["entities"] = dict(s["entities"])
    s["entities"].update(ents)
    s["roles"] = dict(s["roles"])
    s["roles"]["k-boundary"] = handles
    s["k_regions"] = [
        {
            "class": "k95",
            "region_id": "k95-30620-a",
            "provenance_text": "K95",
            "suggested_order": [],
            "handles": handles,
        }
    ]
    return s


def test_k_region_keeps_lobe_component_id(tmp_path, tracer_summary):
    """WR-05: a k-region polygonizing to MORE THAN ONE polygon keeps each
    component's centroid-hash lobe id from _build_kind_geometry; region_id is a
    separate field, never a rewritten component_id — preview names and the
    areas.json audit identity stay the same ids (G-07-2, T-07-16)."""
    from kcs_core.area import preview_lobe_candidates

    run_dir = _setup_run(tmp_path)
    s = _summary_with_two_lobe_k_region(tracer_summary)
    cands = [c for c in preview_lobe_candidates(s) if c["kind"] == "k95"]
    assert len(cands) == 2
    s["lobes"] = [c["id"] for c in cands]
    _confirm(run_dir, s)
    areas = compute_section_areas(run_dir, "sec-30620")
    k95 = [a for a in areas if a.kind == "k95"][0]
    assert k95.status == "approved"
    assert {c["component_id"] for c in k95.components} == {c["id"] for c in cands}
    assert all(c["region_id"] == "k95-30620-a" for c in k95.components)
    assert k95.total == Decimal(8)


def test_calibration_row_does_not_shadow_geometry_token(tmp_path, tracer_summary):
    """WR-04: a legal re-approve of an unchanged calibration appends a later
    pdf_calibration row whose summary_hash covers only the calibration block.
    Compute must keep resolving the standing confirm token (full-summary hash)
    instead of the shadowing calibration row — the section must not pause."""
    from kcs_core.profile import summary_hash
    from kcs_core.result import write_approvals

    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, tracer_summary)
    cal_block = {"s_h": "0.1", "s_v": "0.1", "tim": ["0", "0"], "datum": ["0", "0"]}
    write_approvals(
        run_dir,
        {
            "section": tracer_summary["section_id"],
            "summary_hash": summary_hash(cal_block),
            "approved": True,
            "gate": "pdf_calibration",
            "reviewer": "Nguyen Van A",
        },
    )
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.total == Decimal(20)


def test_k_region_confirmed_class(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, _summary_with_k_region(tracer_summary))
    areas = compute_section_areas(run_dir, "sec-30620")
    k95 = [a for a in areas if a.kind == "k95"][0]
    assert k95.total == Decimal(4)
    # WR-05: the preserved _build_kind_geometry id stays on the component and
    # region_id rides as a separate field (never a rewritten component_id)
    assert k95.components[0]["component_id"] == "k95-30620-0"
    assert k95.components[0]["region_id"] == "k95-30620-a"
    assert k95.components[0]["provenance_text"] == "K95"


def test_k_suggested_order_not_identity(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, _summary_with_k_region(tracer_summary))
    areas = compute_section_areas(run_dir, "sec-30620")
    k95 = [a for a in areas if a.kind == "k95"][0]
    assert k95.components[0]["suggested_order"] == ["bottom", "top"]
    assert k95.components[0]["component_id"] == "k95-30620-0"
    assert k95.components[0]["region_id"] == "k95-30620-a"


def test_disconnected_sum(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    s = dict(tracer_summary)
    s["roles"] = {"existing": ["S1"], "design": ["S2"], "as-built": [], "k-boundary": []}
    s["closures"] = []
    s["not_applicable"] = {"as-built": "no-hc", "k-boundary": "no K"}
    s["entities"] = {
        "S1": _ring_entity("HT", [(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)]),
        "S2": _ring_entity("TK", [(10, 0), (12, 0), (12, 2), (10, 2), (10, 0)]),
    }
    _confirm(run_dir, s)
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert len(ed.components) == 2
    assert [c["area"] for c in ed.components] == [Decimal(4), Decimal(4)]
    assert ed.total == Decimal(8)
    assert len({c["component_id"] for c in ed.components}) == 2


def test_crossing_lobes_no_netting(tmp_path, tracer_summary):
    from kcs_core.area import preview_lobe_candidates

    run_dir = _setup_run(tmp_path)
    s = dict(tracer_summary)
    s["roles"] = {"existing": ["E1"], "design": ["D1"], "as-built": [], "k-boundary": []}
    s["closures"] = ["C1", "C2"]
    s["not_applicable"] = {"as-built": "no-hc", "k-boundary": "no K"}
    s["entities"] = {
        "E1": _line_entity("HT", (0, 0), (10, 0)),
        "D1": _line_entity("TK", (0, 2), (10, -2)),
        "C1": _line_entity("CLOSE", (0, 0), (0, 2)),
        "C2": _line_entity("CLOSE", (10, 0), (10, -2)),
    }
    # G-07-2: candidates come from preview_lobe_candidates with stable
    # centroid-hash ids — never positional lob-{canonical}-{idx} (D-13).
    candidates = preview_lobe_candidates(s)
    ids = [c["id"] for c in candidates]
    assert len(ids) == 2
    assert all(c["kind"] == "existing-design" for c in candidates)
    # reversing the handle feed order must not rename a lobe (G-07-2)
    reversed_s = dict(s)
    reversed_s["roles"] = {k: list(reversed(v)) for k, v in s["roles"].items()}
    reversed_s["closures"] = list(reversed(s["closures"]))
    assert {c["id"] for c in preview_lobe_candidates(reversed_s)} == set(ids)
    s["lobes"] = ids
    _confirm(run_dir, s)
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert len(ed.components) == 2
    assert {c["component_id"] for c in ed.components} == set(ids)
    assert all(c["area"] > Decimal(0) for c in ed.components)
    assert ed.total == sum(c["area"] for c in ed.components)
    assert ed.total > Decimal(0)


def test_self_intersection_exception(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    s = dict(tracer_summary)
    s["roles"] = {"existing": ["BOW"], "design": [], "as-built": [], "k-boundary": []}
    s["closures"] = []
    s["not_applicable"] = {"as-built": "no-hc", "k-boundary": "no K"}
    s["entities"] = {"BOW": _ring_entity("HT", [(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)])}
    _confirm(run_dir, s)
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.total == Decimal(0)
    assert len(ed.components) == 0
    assert len(ed.exceptions) == 1
    assert "Self-intersection" in ed.exceptions[0]["reason"]


def test_unclosed_exception(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    s = dict(tracer_summary)
    s["roles"] = {"existing": ["E1"], "design": ["D1"], "as-built": [], "k-boundary": []}
    s["closures"] = []
    s["not_applicable"] = {"as-built": "no-hc", "k-boundary": "no K"}
    s["entities"] = {
        "E1": _line_entity("HT", (0, 0), (10, 0)),
        "D1": _line_entity("TK", (0, 2), (10, 2)),
    }
    _confirm(run_dir, s)
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.total == Decimal(0)
    assert len(ed.components) == 0
    assert len(ed.exceptions) == 1
    assert "unclosed" in ed.exceptions[0]["reason"]


def test_touching_at_point(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    s = dict(tracer_summary)
    s["roles"] = {"existing": ["S1", "S2"], "design": [], "as-built": [], "k-boundary": []}
    s["closures"] = []
    s["not_applicable"] = {"as-built": "no-hc", "k-boundary": "no K"}
    s["entities"] = {
        "S1": _ring_entity("HT", [(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)]),
        "S2": _ring_entity("HT", [(2, 0), (4, 0), (4, 2), (2, 2), (2, 0)]),
    }
    _confirm(run_dir, s)
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert len(ed.components) == 2
    assert ed.total == Decimal(8)


def test_exception_order(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    s = dict(tracer_summary)
    s["roles"] = {"existing": ["B2", "B1"], "design": [], "as-built": [], "k-boundary": []}
    s["closures"] = []
    s["not_applicable"] = {"as-built": "no-hc", "k-boundary": "no K"}
    s["entities"] = {
        "B1": _ring_entity("HT", [(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)]),
        "B2": _ring_entity("HT", [(10, 0), (12, 2), (12, 0), (10, 2), (10, 0)]),
    }
    _confirm(run_dir, s)
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    ids = [e["id"] for e in ed.exceptions]
    assert ids == sorted(ids)


def _pdf_summary(tracer_summary):
    """tracer_summary under the derived pdf namespace with a calibration block,
    as op_pdf_geometry_approve persists it (D-14)."""
    s = dict(tracer_summary, section_id="pdf-p0-30620")
    s["calibration"] = {"s_h": "0.1", "s_v": "0.1", "tim": ["100", "500"], "datum": ["100", "500"]}
    return s


def test_rejected_calibration_blocks_compute(tmp_path, tracer_summary):
    """CR-01/D-04: a pdf-p section whose live calibration was refused
    (approved False on the current content) never computes on the standing
    geometry token — a refusal does not become agreement on a silent re-run.
    A currently valid calibration token keeps licensing it (D-14)."""
    from kcs_core.area import compute_areas
    from kcs_core.profile import summary_hash
    from kcs_core.result import write_approvals

    run_dir = _setup_run(tmp_path)
    s = _pdf_summary(tracer_summary)
    _confirm(run_dir, s)  # geometry token over the full summary
    _discover(run_dir, s)
    cal = s["calibration"]
    write_approvals(
        run_dir,
        {
            "section": s["section_id"],
            "summary_hash": summary_hash(cal),
            "approved": False,
            "reason": "scales wrong",
            "gate": "pdf_calibration",
        },
    )
    with pytest.raises(AreaError) as ei:
        compute_section_areas(run_dir, s["section_id"])
    assert "pdf_calibration" in str(ei.value)
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "paused"
    assert s["section_id"] not in payload["sections"]

    # a currently approved calibration row for the same block licenses compute
    write_approvals(
        run_dir,
        {
            "section": s["section_id"],
            "summary_hash": summary_hash(cal),
            "approved": True,
            "gate": "pdf_calibration",
            "reviewer": "QC1",
        },
    )
    areas = compute_section_areas(run_dir, s["section_id"])
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.total == Decimal(20)


def test_cad_section_needs_no_calibration_token(tmp_path, tracer_summary):
    """CR-01: the calibration gate applies only to the derived pdf-p namespace;
    a CAD-confirm section computes exactly as before."""
    from kcs_core.area import compute_areas

    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, tracer_summary)
    _discover(run_dir, tracer_summary)
    areas = compute_section_areas(run_dir, "sec-30620")
    ed = [a for a in areas if a.kind == "existing-design"][0]
    assert ed.total == Decimal(20)
    assert compute_areas(run_dir)["run_status"] == "complete"
