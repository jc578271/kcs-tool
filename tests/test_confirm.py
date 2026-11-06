"""profile.py / geometry.py / CLI tests: discovery, propose-not-approve,
one-summary confirmation, blocked refusal, and the end-to-end CLI tracer."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.area import AreaError, assert_writable, compute_areas, compute_section_areas
from kcs_core.cad import parse_dxf
from kcs_core.geometry import Region, discover
from kcs_core.profile import (
    MappingProfile,
    ProfileError,
    RoleRule,
    confirm_section,
    load_profile,
    propose_candidates,
    summary_hash,
)
from kcs_core.result import write_profile
from kcs_core.run import start_run
from kcs_cli.main import main

FIXTURE = Path(__file__).parent / "fixtures"
TRACER = FIXTURE / "tracer_section.dxf"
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


def _confirm(run_dir, summary):
    confirm_section(run_dir, summary)
    return run_dir / "summaries" / f"{summary['section_id']}.json"


def _line_entity(layer, p1, p2):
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
        "text": None,
        "insert": None,
    }


def _write_sections(run_dir, section_ids):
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
        json.dumps({"sections": sections}, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _rect_summary(section_id, metres):
    eh, dh, c1, c2 = f"E-{section_id}", f"D-{section_id}", f"C1-{section_id}", f"C2-{section_id}"
    entities = {
        eh: _line_entity("HT", (0, 0), (10, 0)),
        dh: _line_entity("TK", (0, 2), (10, 2)),
        c1: _line_entity("CLOSE", (0, 0), (0, 2)),
        c2: _line_entity("CLOSE", (10, 0), (10, 2)),
    }
    return {
        "section_id": section_id,
        "station": {
            "original": f"Km30+{metres}",
            "metres": metres,
            "canonical_id": metres,
        },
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


def test_discover_region_only(tracer_model, tmp_path):
    profile = _profile()
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(tmp_path, tracer_model, region, profile)
    assert len(proposals) == 1
    p = proposals[0]
    assert p.section_id == "sec-30620"
    assert p.station.metres == Decimal(30620)
    assert p.confidence == "unique"
    disjoint = Region(Decimal("100"), Decimal("100"), Decimal("110"), Decimal("110"))
    assert discover(tmp_path, tracer_model, disjoint, profile) == []


def test_profile_proposes_not_approves(tracer_model):
    profile = _profile()
    candidates = propose_candidates(profile, tracer_model.entities)
    existing_layers = {e.layer for e in candidates.get("existing", [])}
    design_layers = {e.layer for e in candidates.get("design", [])}
    assert "HT" in existing_layers
    assert "TK" in design_layers
    for ents in candidates.values():
        for e in ents:
            assert not getattr(e, "approved", False)


def test_confirm_one_summary(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    confirm_section(run_dir, tracer_summary)
    summary_path = run_dir / "summaries" / "sec-30620.json"
    assert summary_path.exists()
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    assert data["section_id"] == "sec-30620"
    assert data["roles"]["existing"]
    assert data["closures"]
    assert data["not_applicable"]["as-built"]
    assert data["units"] == "metres"
    assert data["lobes"] == []
    assert data["repairs"] == []
    assert data["assignment"] == {}
    assert data["blocked"] is False
    approvals = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    token = approvals[0]
    assert token["section"] == "sec-30620"
    assert token["summary_hash"] == summary_hash(data)


def test_confirm_summary_roundtrip(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    confirm_section(run_dir, tracer_summary)
    data = json.loads((run_dir / "summaries" / "sec-30620.json").read_text(encoding="utf-8"))
    approvals = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert approvals[0]["summary_hash"] == summary_hash(data)


def test_confirm_refuses_blocked(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    blocked = dict(tracer_summary, blocked=True, assignment={})
    with pytest.raises(ProfileError):
        confirm_section(run_dir, blocked)
    assert not (run_dir / "summaries" / "sec-30620.json").exists()
    assert not (run_dir / "approvals.json").exists()


def test_cli_discover_confirm_areas(tmp_path, monkeypatch, tracer_summary):
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    work = run_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    dxf = work / "tracer_section.dxf"
    dxf.write_bytes(TRACER.read_bytes())
    monkeypatch.chdir(tmp_path)
    run_id = str(run_dir)

    rc = main(["discover", "--run", run_id, "--dxf", str(dxf), "--region=-1,-1,11,4"])
    assert rc == 0

    summary_path = tmp_path / "tracer_summary.json"
    summary_path.write_text(
        json.dumps(tracer_summary, ensure_ascii=False), encoding="utf-8"
    )
    rc = main(
        ["confirm", "--run", run_id, "--section", "sec-30620", "--summary", str(summary_path)]
    )
    assert rc == 0

    rc = main(["areas", "--run", run_id])
    assert rc == 0

    areas = json.loads((run_dir / "areas.json").read_text(encoding="utf-8"))
    ed_total = areas["sections"]["sec-30620"]["kinds"]["existing-design"]["total"]
    assert Decimal(ed_total) == Decimal(20)

    assert hashlib.sha256(src.read_bytes()).hexdigest() == hashlib.sha256(
        DUMMY.read_bytes()
    ).hexdigest()


def test_paused_two_sections(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _write_sections(run_dir, ["sec-30620", "sec-30640"])
    _confirm(run_dir, tracer_summary)
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "paused"
    assert "totals" not in payload
    assert "sec-30620" in payload["sections"]
    assert payload["sections"]["sec-30620"]["provisional"] is True


def test_complete_when_all_confirmed(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _write_sections(run_dir, ["sec-30620", "sec-30640"])
    _confirm(run_dir, tracer_summary)
    _confirm(run_dir, _rect_summary("sec-30640", "30640"))
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "complete"
    assert "totals" in payload
    assert payload["totals"]["existing-design"] == "40"


def test_assert_writable_paused(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _write_sections(run_dir, ["sec-30620", "sec-30640"])
    _confirm(run_dir, tracer_summary)
    with pytest.raises(AreaError) as ei:
        assert_writable(run_dir)
    assert "sec-30640" in str(ei.value)


def test_assert_writable_stale_token(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _write_sections(run_dir, ["sec-30620"])
    _confirm(run_dir, tracer_summary)
    summary_path = run_dir / "summaries" / "sec-30620.json"
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    data["roles"]["existing"] = ["CHANGED"]
    summary_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(AreaError) as ei:
        assert_writable(run_dir)
    assert "hash mismatch" in str(ei.value)


def test_assert_writable_duplicate_handle(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    _write_sections(run_dir, ["sec-30620", "sec-30640"])
    s1 = dict(tracer_summary, section_id="sec-30620")
    s2 = dict(tracer_summary, section_id="sec-30640")
    _confirm(run_dir, s1)
    _confirm(run_dir, s2)
    with pytest.raises(AreaError) as ei:
        assert_writable(run_dir)
    assert "handle" in str(ei.value)


def test_cli_areas_exit_2_when_paused(tmp_path, monkeypatch, tracer_summary):
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    _write_sections(run_dir, ["sec-30620", "sec-30640"])
    _confirm(run_dir, tracer_summary)
    monkeypatch.chdir(tmp_path)
    run_id = str(run_dir)
    rc = main(["areas", "--run", run_id])
    assert rc == 2
    areas = json.loads((run_dir / "areas.json").read_text(encoding="utf-8"))
    assert areas["run_status"] == "paused"
    assert "totals" not in areas
    assert areas["sections"]["sec-30620"]["provisional"] is True


# --- Task 9 (03-08): CR-05 profile survives rediscover; WR-04 areas.json units ---


def test_cr05_discover_does_not_clobber_profile(tmp_path, monkeypatch):
    """kcs discover must not replace a promoted version-2 profile with the
    hardcoded default; a second discover leaves version 2 (MAP-01, D-06, CR-05)."""
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    work = run_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    dxf = work / "tracer_section.dxf"
    dxf.write_bytes(TRACER.read_bytes())
    v2 = MappingProfile(
        schema_version=1,
        version="2",
        units="metres",
        gap_tolerance=Decimal("0.010"),
        rules=[
            RoleRule("existing", ["SAMPLE-HT"], [], []),
            RoleRule("design", ["TK"], [], []),
            RoleRule("closure", ["CLOSE"], [], []),
        ],
    )
    write_profile(run_dir, v2)
    monkeypatch.chdir(tmp_path)
    run_id = str(run_dir)
    for _ in range(2):
        rc = main(["discover", "--run", run_id, "--dxf", str(dxf), "--region=-1,-1,11,4"])
        assert rc == 0
    loaded = load_profile(run_dir)
    assert loaded.version == "2"
    existing = next(r for r in loaded.rules if r.role == "existing")
    assert "SAMPLE-HT" in existing.layers


def test_wr04_areas_json_copies_units(tmp_path, monkeypatch, tracer_summary):
    """areas.json carries insunits, measurement, profile_version, gap_tolerance,
    and units copied from cad_meta.json / profile_snapshot.json (D-06, D-09,
    WR-04)."""
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])
    work = run_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    dxf = work / "tracer_section.dxf"
    dxf.write_bytes(TRACER.read_bytes())
    monkeypatch.chdir(tmp_path)
    run_id = str(run_dir)
    assert (
        main(["discover", "--run", run_id, "--dxf", str(dxf), "--region=-1,-1,11,4"])
        == 0
    )
    summary_path = tmp_path / "tracer_summary.json"
    summary_path.write_text(
        json.dumps(tracer_summary, ensure_ascii=False), encoding="utf-8"
    )
    assert (
        main(
            [
                "confirm",
                "--run",
                run_id,
                "--section",
                "sec-30620",
                "--summary",
                str(summary_path),
            ]
        )
        == 0
    )
    assert main(["areas", "--run", run_id]) == 0
    areas = json.loads((run_dir / "areas.json").read_text(encoding="utf-8"))
    model = parse_dxf(dxf)
    assert areas["insunits"] == model.insunits
    assert areas["measurement"] == model.measurement
    snapshot = json.loads(
        (run_dir / "profile_snapshot.json").read_text(encoding="utf-8")
    )
    assert areas["profile_version"] == snapshot["profile_version"]
    assert areas["gap_tolerance"] == snapshot["gap_tolerance"]
    assert areas["units"] == snapshot["units"]


def test_units_unconfirmed_refuses_compute(tmp_path, tracer_summary):
    """compute_section_areas refuses a confirmed summary whose units_confirmed is
    not True (D-09)."""
    run_dir = _setup_run(tmp_path)
    _confirm(run_dir, dict(tracer_summary, units_confirmed=False))
    with pytest.raises(AreaError) as ei:
        compute_section_areas(run_dir, "sec-30620")
    assert "units" in str(ei.value)
