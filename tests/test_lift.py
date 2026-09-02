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
    LiftError,
    LiftProfile,
    apply_section_override,
    assert_lift_writable,
    generate_lifts,
    preview_canonical,
)
from kcs_core.profile import summary_hash, token_valid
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
