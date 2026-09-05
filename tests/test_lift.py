"""LAY-01/LAY-02 Wave 0 tests: K98/K95 lift geometry, partial bottom lift,
clip shortfall/components, override invalidation, and the DWG write gate
(D-05..D-16).

The kcs_core.lift module is created in 04-02/04-04; until then collection of
this module errors at import. These tests are the Nyquist contract for it.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from shapely.geometry import Polygon

from kcs_core.cad import parse_dxf
from kcs_core.lift import (
    LAYER_CENTERLINE,
    LAYER_ENVELOPE,
    LAYER_K95,
    LAYER_K98,
    LAYER_REFERENCE,
    LiftError,
    LiftProfile,
    apply_section_override,
    assert_lift_writable,
    build_commit_instructions,
    generate_lifts,
    preview_canonical,
    range_approval_token,
    section_approval_token,
    write_preview_dxf,
)
from kcs_core.profile import summary_hash, token_valid
from kcs_core.result import write_commit, write_lift_approvals, write_preview
from kcs_core.run import start_run

FIXTURE = Path(__file__).parent / "fixtures"
K98_FIXTURE = FIXTURE / "tonghop_k98_excerpt.json"
K95_FIXTURE = FIXTURE / "tonghop_k95_excerpt.json"
ASYMMETRIC = FIXTURE / "lift_envelope_asymmetric.dxf"
DUMMY = FIXTURE / "dummy_source.dwg"


def _k98_profile():
    data = json.loads(K98_FIXTURE.read_text(encoding="utf-8"))
    return LiftProfile(
        k98_lift_count=data["k98_lift_count"],
        k98_lift_thickness=Decimal(data["k98_lift_thickness"]),
        k95_lift_thickness=Decimal("0.25"),
        left_extent=Decimal("8.5"),
        right_extent=Decimal("8.5"),
    )


def _write_range_gate(run_dir):
    path = run_dir / "lift_approvals.json"
    path.write_text(
        json.dumps(
            [{"range": "sec-30087..sec-30700", "approved": True, "reviewer": "human"}],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return path


def test_k98_lift_geometry():
    """Default profile yields two K98 lifts of thickness 0.15, left/right target
    width 8.5, per-side area 1.275 (LAY-01, D-07, D-10, A1)."""
    envelope = Polygon([(-10, 0), (10, 0), (10, 0.55), (-10, 0.55)])
    section = generate_lifts(
        envelope,
        _k98_profile(),
        upper_ref_y=Decimal("0.55"),
        centerline_x=Decimal("0"),
        reference_confirmed=True,
        centerline_confirmed=True,
        section_id="sec-30087",
    )
    k98 = [l for l in section.lifts if l.lift_class == "K98"]
    assert len(k98) == 2
    assert {l.lift_index for l in k98} == {1, 2}
    for lift in k98:
        assert lift.thickness == Decimal("0.15")
        sides = {c.side for c in lift.components}
        assert sides == {"L", "R"}
        for c in lift.components:
            assert c.area == Decimal("1.275")


def test_write_gate():
    """assert_lift_writable raises while the range gate is missing, and refuses
    an output path that is the recorded source (D-13, D-16, LAY-02)."""
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        tmp_path = Path(td)
        src = tmp_path / "dummy_source.dwg"
        src.write_bytes(DUMMY.read_bytes())
        run_dir = start_run(tmp_path, [src])
        # no range gate in lift_approvals.json -> raises
        with pytest.raises(LiftError):
            assert_lift_writable(run_dir, output_path=tmp_path / "out.dwg")
        # with a range gate, output path equal to the recorded source -> raises
        _write_range_gate(run_dir)
        with pytest.raises(LiftError):
            assert_lift_writable(run_dir, output_path=src)


def test_cli_lift_preview(tmp_path):
    """kcs lift --preview writes previews/{section_id}.json (with Decimal-as-string
    areas) plus a matching last-written preview.json copy (LAY-02, D-13, D-14)."""
    from kcs_cli.main import main
    from kcs_core.run import start_run

    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    env = tmp_path / "env.json"
    env.write_text(json.dumps([[-10, 0], [10, 0], [10, 0.55], [-10, 0.55]]), encoding="utf-8")
    rc = main(
        [
            "lift", "--preview",
            "--run", str(run_dir),
            "--section", "sec-30087",
            "--envelope-json", str(env),
            "--upper-ref", "0.55",
            "--centerline", "0",
            "--reference-confirmed",
            "--centerline-confirmed",
        ]
    )
    assert rc == 0
    per = run_dir / "previews" / "sec-30087.json"
    assert per.exists()
    data = json.loads(per.read_text(encoding="utf-8"))
    k98 = [lift for lift in data["lifts"] if lift["lift_class"] == "K98"]
    assert len(k98) == 2
    areas = [comp["area"] for lift in k98 for comp in lift["components"]]
    assert all(a == "1.275" for a in areas)
    # last-written preview.json copy matches the per-section canonical
    assert (
        run_dir / "preview.json"
    ).read_text(encoding="utf-8") == per.read_text(encoding="utf-8")


def test_partial_bottom_lift():
    """A non-divisible remainder is one extra lift with thickness_actual less
    than k95_lift_thickness and partial true (D-06, A2). Envelope height 0.70:
    after K98 2 x 0.15 the leftover 0.40 becomes one full K95 0.25 plus one
    partial K95 thickness_actual 0.15; only the last leftover is partial."""
    envelope = Polygon([(-10, 0.0), (10, 0.0), (10, 0.70), (-10, 0.70)])
    section = generate_lifts(
        envelope,
        _k98_profile(),
        upper_ref_y=Decimal("0.70"),
        centerline_x=Decimal("0"),
        reference_confirmed=True,
        centerline_confirmed=True,
        section_id="sec-30620",
    )
    k95 = [l for l in section.lifts if l.lift_class == "K95"]
    assert len(k95) == 2  # one full 0.25 band plus one partial 0.15 band
    partial = [l for l in section.lifts if l.partial]
    assert len(partial) == 1  # exactly one partial lift, never spread (D-06)
    p = partial[0]
    assert p.lift_class == "K95"
    assert p.thickness_actual < Decimal("0.25")
    assert p.thickness_actual == Decimal("0.15")  # 0.70 - 0.30 - 0.25 = 0.15


def test_clip_shortfall_and_components():
    """loads lift_envelope_asymmetric.dxf (30700, 5.45/5.26); achieved width
    below target sets a shortfall warning; left and right pieces keep distinct
    component_id values (D-11, D-12)."""
    model = parse_dxf(ASYMMETRIC)
    env = [e for e in model.entities if e.layer == "ENV"][0]
    pts = [(float(p.x), float(p.y)) for p in env.points]
    envelope = Polygon(pts)
    section = generate_lifts(
        envelope,
        _k98_profile(),
        upper_ref_y=Decimal("0.30"),
        centerline_x=Decimal("0"),
        reference_confirmed=True,
        centerline_confirmed=True,
        section_id="sec-30700",
    )
    # achieved width (5.45/5.26) below target 8.5 -> shortfall warning
    assert any("shortfall" in w.lower() for w in section.warnings)
    # left and right pieces keep distinct component_id values (D-12)
    for lift in section.lifts:
        ids = [c.component_id for c in lift.components]
        assert len(ids) == len(set(ids))
        assert {c.side for c in lift.components} == {"L", "R"}


def test_confirm_gates_and_empty_envelope():
    """Unconfirmed reference (D-05) or centerline (D-09) raises LiftError naming
    the gate; an empty or None envelope raises LiftError before cutting
    (LAY-01 empty, T-04-03)."""
    envelope = Polygon([(-10, 0), (10, 0), (10, 0.55), (-10, 0.55)])
    with pytest.raises(LiftError, match="reference"):
        generate_lifts(
            envelope, _k98_profile(),
            upper_ref_y=Decimal("0.55"), centerline_x=Decimal("0"),
            reference_confirmed=False, centerline_confirmed=True,
            section_id="sec-30700",
        )
    with pytest.raises(LiftError, match="centerline"):
        generate_lifts(
            envelope, _k98_profile(),
            upper_ref_y=Decimal("0.55"), centerline_x=Decimal("0"),
            reference_confirmed=True, centerline_confirmed=False,
            section_id="sec-30700",
        )
    with pytest.raises(LiftError, match="empty"):
        generate_lifts(
            Polygon([]), _k98_profile(),
            upper_ref_y=Decimal("0.55"), centerline_x=Decimal("0"),
            reference_confirmed=True, centerline_confirmed=True,
            section_id="sec-30700",
        )
    with pytest.raises(LiftError, match="empty"):
        generate_lifts(
            None, _k98_profile(),
            upper_ref_y=Decimal("0.55"), centerline_x=Decimal("0"),
            reference_confirmed=True, centerline_confirmed=True,
            section_id="sec-30700",
        )


def test_override_invalidates_approval():
    """apply_section_override returns a new profile whose generated preview
    changes summary_hash, so the old approval token no longer validates (D-08,
    T-04-05)."""
    envelope = Polygon([(-10, 0), (10, 0), (10, 0.55), (-10, 0.55)])
    section = generate_lifts(
        envelope,
        _k98_profile(),
        upper_ref_y=Decimal("0.55"),
        centerline_x=Decimal("0"),
        reference_confirmed=True,
        centerline_confirmed=True,
        section_id="sec-30620",
    )
    canonical = preview_canonical(section)
    token = {
        "section": "sec-30620",
        "summary_hash": summary_hash(canonical),
        "approved": True,
        "reviewer": "human",
    }
    assert token_valid(token, canonical)
    # override changes left_extent -> new profile, not the input, mutated in place
    overridden = apply_section_override(_k98_profile(), {"left_extent": "7.0"})
    assert overridden.left_extent == Decimal("7.0")
    assert overridden.overrides == {"left_extent": "7.0"}
    overridden_section = generate_lifts(
        envelope,
        overridden,
        upper_ref_y=Decimal("0.55"),
        centerline_x=Decimal("0"),
        reference_confirmed=True,
        centerline_confirmed=True,
        section_id="sec-30620",
    )
    overridden_canonical = preview_canonical(overridden_section)
    assert overridden_canonical != canonical
    # the override is explicit in the canonical preview (D-07/D-08)
    assert overridden_canonical["profile"]["override"] == {"left_extent": "7.0"}
    assert canonical["profile"]["override"] is None
    assert not token_valid(token, overridden_canonical)


def _seed_golden_tabular(run_dir):
    """Seed tabular.json with the combined K95+K98 fixture areas so the fresh
    both-fixture golden gate (assert_official_writable, 06-02) passes on these
    minimal gate-test runs."""
    from decimal import Decimal

    from kcs_core.result import write_tabular
    from kcs_core.station import Station
    from kcs_core.tabular import SeriesMapping, TabularMapping, TableRow, TabularTable

    golden = Path(__file__).parent / "golden"
    rows = []
    seen = set()
    for name in ("k95_km30620_km30800.json", "k98_km30087_km30220.json"):
        fixture = json.loads((golden / name).read_text(encoding="utf-8"))
        for entry in fixture["stations"]:
            if entry["metres"] in seen:
                continue
            seen.add(entry["metres"])
            rows.append(
                TableRow(
                    Station(entry["metres"], Decimal(entry["metres"]), entry["metres"]),
                    {"design": Decimal(entry["area"])},
                    {},
                )
            )
    mapping = TabularMapping(
        sheet=None, station_col="station", areas=[SeriesMapping("design", "design")]
    )
    write_tabular(run_dir, TabularTable(mapping=mapping, rows=rows))


def _make_run_with_sections(tmp_path, section_ids):
    """A run with discovered (Phase 3 confirmed) sections so assert_writable and
    the range gate reach their target checks (D-16, MAP-04)."""
    from kcs_core.profile import confirm_section

    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    _seed_golden_tabular(run_dir)
    sections = []
    for sid in section_ids:
        metres = sid.split("-")[1]
        sections.append(
            {
                "section_id": sid,
                "station": {
                    "original": f"Km30+{metres}",
                    "metres": metres,
                    "canonical_id": metres,
                },
                "confidence": "unique",
                "entities": [],
                "blocked": False,
                "block_reason": "",
                "evidence": {},
            }
        )
    (run_dir / "sections.json").write_text(
        json.dumps({"sections": sections}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    for sid in section_ids:
        confirm_section(run_dir, _rect_summary(sid))
    return run_dir


def _rect_summary(section_id):
    """Minimal confirmed summary (existing/design/closure rectangle) for a
    section, mirroring test_confirm's helper (D-03, MAP-04)."""
    metres = section_id.split("-")[1]
    eh, dh, c1, c2 = (f"E-{section_id}", f"D-{section_id}",
                      f"C1-{section_id}", f"C2-{section_id}")
    entities = {
        eh: {"dxftype": "LWPOLYLINE", "layer": "HT", "aci": 0, "linetype": "",
             "closed": False, "points": [
                 {"x": "0", "y": "0", "bulge": "0"}, {"x": "10", "y": "0", "bulge": "0"}]},
        dh: {"dxftype": "LWPOLYLINE", "layer": "TK", "aci": 0, "linetype": "",
             "closed": False, "points": [
                 {"x": "0", "y": "2", "bulge": "0"}, {"x": "10", "y": "2", "bulge": "0"}]},
        c1: {"dxftype": "LWPOLYLINE", "layer": "CLOSE", "aci": 0, "linetype": "",
             "closed": False, "points": [
                 {"x": "0", "y": "0", "bulge": "0"}, {"x": "0", "y": "2", "bulge": "0"}]},
        c2: {"dxftype": "LWPOLYLINE", "layer": "CLOSE", "aci": 0, "linetype": "",
             "closed": False, "points": [
                 {"x": "10", "y": "0", "bulge": "0"}, {"x": "10", "y": "2", "bulge": "0"}]},
    }
    return {
        "section_id": section_id,
        "station": {"original": f"Km30+{metres}", "metres": metres, "canonical_id": metres},
        "roles": {"existing": [eh], "design": [dh], "as-built": [], "k-boundary": []},
        "closures": [c1, c2],
        "not_applicable": {"as-built": "no-hc", "k-boundary": "no K"},
        "units": "metres",
        "units_confirmed": True,
        "lobes": [],
        "repairs": [],
        "assignment": {},
        "blocked": False,
        "entities": entities,
    }


def _write_preview_for(run_dir, section_id):
    envelope = Polygon([(-10, 0), (10, 0), (10, 0.55), (-10, 0.55)])
    section = generate_lifts(
        envelope,
        _k98_profile(),
        upper_ref_y=Decimal("0.55"),
        centerline_x=Decimal("0"),
        reference_confirmed=True,
        centerline_confirmed=True,
        section_id=section_id,
    )
    write_preview(run_dir, section_id, preview_canonical(section))
    return section


def test_write_gate_source_and_range(tmp_path):
    """assert_lift_writable refuses while a listed section lacks an approved lift
    token or the range gate, refuses output_path equal to a recorded source
    (T-04-01), and returns None once section tokens + range token + Phase 3
    assert_writable all pass (D-13, D-16)."""
    run_dir = _make_run_with_sections(tmp_path, ["sec-30087"])
    _write_preview_for(run_dir, "sec-30087")
    # no section token -> D-13
    with pytest.raises(LiftError, match="token"):
        assert_lift_writable(run_dir, section_ids=["sec-30087"], range_id="R1",
                             output_path=run_dir / "out.dwg")
    # section token but no range token -> D-16 range gate
    write_lift_approvals(run_dir, section_approval_token(run_dir, "sec-30087"))
    with pytest.raises(LiftError, match="range"):
        assert_lift_writable(run_dir, section_ids=["sec-30087"], range_id="R1",
                             output_path=run_dir / "out.dwg")
    # range present; output_path is the recorded source -> T-04-01
    write_lift_approvals(run_dir, range_approval_token(run_dir, "R1"))
    src = tmp_path / "dummy_source.dwg"
    with pytest.raises(LiftError, match="source"):
        assert_lift_writable(run_dir, section_ids=["sec-30087"], range_id="R1",
                             output_path=src)
    # all gates pass -> None
    assert (
        assert_lift_writable(run_dir, section_ids=["sec-30087"], range_id="R1",
                             output_path=run_dir / "out.dwg")
        is None
    )


def test_commit_one_file(tmp_path):
    """After sequential previews of at least two sections, both previews persist;
    build_commit_instructions loads every listed section file and yields a single
    output_path (a .dwg under the run) whose components include both sections'
    component_id sets; there is no per-section DWG path (D-13, D-16)."""
    run_dir = _make_run_with_sections(tmp_path, ["sec-30087", "sec-30620"])
    _write_preview_for(run_dir, "sec-30087")
    _write_preview_for(run_dir, "sec-30620")
    assert (run_dir / "previews" / "sec-30087.json").exists()
    assert (run_dir / "previews" / "sec-30620.json").exists()
    for sid in ("sec-30087", "sec-30620"):
        write_lift_approvals(run_dir, section_approval_token(run_dir, sid))
    write_lift_approvals(run_dir, range_approval_token(run_dir, "sec-30087..sec-30620"))
    payload = build_commit_instructions(
        run_dir, ["sec-30087", "sec-30620"], "sec-30087..sec-30620", run_dir / "annotated.dwg"
    )
    write_commit(run_dir, payload)
    commit = json.loads((run_dir / "commit.json").read_text(encoding="utf-8"))
    assert commit["output_path"].endswith("annotated.dwg")
    component_ids = {c["component_id"] for c in commit["components"]}
    for sid in ("sec-30087", "sec-30620"):
        assert any(cid.startswith(sid) for cid in component_ids)
    # one output path, no per-section .dwg entries
    assert len([s for s in commit["sections"] if "dwg" in {k.lower() for k in s}]) == 0
    assert "host_sequence" in commit


def test_cli_lift_commit_refused(tmp_path, monkeypatch):
    """kcs lift --commit exits 1 (stderr from LiftError) while unapproved and
    writes no commit.json."""
    from kcs_cli.main import main

    run_dir = _make_run_with_sections(tmp_path, ["sec-30087"])
    _write_preview_for(run_dir, "sec-30087")
    monkeypatch.chdir(tmp_path)
    rc = main([
        "lift", "--commit", "--run", str(run_dir),
        "--range-id", "R1", "--output", "out.dwg",
    ])
    assert rc == 1
    assert not (run_dir / "commit.json").exists()


def test_cli_lift_commit_ok(tmp_path, monkeypatch):
    """After --approve-section for each target and --approve-range, --commit
    writes commit.json covering both sections' components."""
    from kcs_cli.main import main

    run_dir = _make_run_with_sections(tmp_path, ["sec-30087", "sec-30620"])
    _write_preview_for(run_dir, "sec-30087")
    _write_preview_for(run_dir, "sec-30620")
    for sid in ("sec-30087", "sec-30620"):
        assert main([
            "lift", "--approve-section", "--run", str(run_dir), "--section", sid,
            "--reviewer", "QC1",
        ]) == 0
    assert main([
        "lift", "--approve-range", "--run", str(run_dir), "--range-id", "R1",
        "--reviewer", "QC1",
    ]) == 0
    monkeypatch.chdir(tmp_path)
    assert main([
        "lift", "--commit", "--run", str(run_dir),
        "--range-id", "R1", "--output", "out.dwg",
    ]) == 0
    commit = json.loads((run_dir / "commit.json").read_text(encoding="utf-8"))
    component_ids = {c["component_id"] for c in commit["components"]}
    for sid in ("sec-30087", "sec-30620"):
        assert any(cid.startswith(sid) for cid in component_ids)


def test_preview_overlay(tmp_path):
    """write_preview_dxf writes previews/{section_id}.dxf (plus preview.dxf copy)
    whose TEXT labels carry K98/L{idx}/{side}/t=0.15, whose KCS_K98 and KCS_K95
    layers carry component boundaries + hatch, and whose envelope/upper-reference/
    centerline entities carry the D-14 source/reference/centerline identity;
    the component_id is stored as DXF xdata on the entity (D-14, D-15)."""
    import ezdxf

    from kcs_core.run import start_run

    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    envelope = Polygon([(-10, 0), (10, 0), (10, 0.55), (-10, 0.55)])
    section = generate_lifts(
        envelope,
        _k98_profile(),
        upper_ref_y=Decimal("0.55"),
        centerline_x=Decimal("0"),
        reference_confirmed=True,
        centerline_confirmed=True,
        section_id="sec-30087",
    )
    ref_line = [(-10, 0.55), (10, 0.55)]
    tim_line = [(0, 0), (0, 0.55)]
    path = write_preview_dxf(run_dir, section, envelope, ref_line, tim_line)
    assert path == run_dir / "previews" / "sec-30087.dxf"
    assert (run_dir / "preview.dxf").exists()

    model = parse_dxf(path)
    texts = [e.text for e in model.entities if e.dxftype == "TEXT"]
    k98_labels = [
        t for t in texts
        if "K98" in t and ("L01" in t or "L02" in t) and "t=0.15" in t
    ]
    assert k98_labels  # K98 labels present
    assert any("L" in t or "R" in t for t in k98_labels)

    layers = {e.layer for e in model.entities}
    assert LAYER_K98 in layers
    assert LAYER_K95 in layers
    assert LAYER_ENVELOPE in layers
    assert LAYER_REFERENCE in layers
    assert LAYER_CENTERLINE in layers

    # component_id stored as xdata appid KCS on the label entity (D-15)
    doc = ezdxf.readfile(path)
    found: list[str] = []
    for e in doc.modelspace():
        if e.dxftype() == "TEXT":
            vals = [v for tag, v in e.get_xdata("KCS") if tag == 1000]
            found.extend(v for v in vals if isinstance(v, str))
    expected_ids = {
        c.component_id for band in section.lifts for c in band.components
    }
    assert expected_ids
    assert expected_ids.issubset(set(found))


def test_preview_empty_components(tmp_path):
    """A clip that yields no area still writes previews/{section_id}.json with a
    warning, and write_preview_dxf does not raise (LAY-02 empty)."""
    from kcs_core.run import start_run

    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    # envelope far out of lateral reach of the confirmed centerline -> no clip
    envelope = Polygon([(100, 0), (105, 0), (105, 0.20), (100, 0.20)])
    section = generate_lifts(
        envelope,
        _k98_profile(),
        upper_ref_y=Decimal("0.20"),
        centerline_x=Decimal("0"),
        reference_confirmed=True,
        centerline_confirmed=True,
        section_id="sec-30700",
    )
    assert not section.lifts
    assert any("no lift components" in w for w in section.warnings)
    write_preview(run_dir, "sec-30700", preview_canonical(section))
    preview = json.loads((run_dir / "previews" / "sec-30700.json").read_text(encoding="utf-8"))
    assert preview["components"] == []
    assert "warnings" in preview
    # overlay write still succeeds with zero components
    write_preview_dxf(run_dir, section, envelope, None, None)
    assert (run_dir / "previews" / "sec-30700.dxf").exists()
