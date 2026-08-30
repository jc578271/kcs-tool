"""profile.py / geometry.py / CLI tests: discovery, propose-not-approve,
one-summary confirmation, blocked refusal, and the end-to-end CLI tracer."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.cad import parse_dxf
from kcs_core.geometry import Region, discover
from kcs_core.profile import (
    MappingProfile,
    ProfileError,
    RoleRule,
    confirm_section,
    propose_candidates,
    summary_hash,
)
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


def test_discover_region_only(tracer_model):
    profile = _profile()
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(Path("."), tracer_model, region, profile)
    assert len(proposals) == 1
    p = proposals[0]
    assert p.section_id == "sec-30620"
    assert p.station.metres == Decimal(30620)
    assert p.confidence == "unique"
    disjoint = Region(Decimal("100"), Decimal("100"), Decimal("110"), Decimal("110"))
    assert discover(Path("."), tracer_model, disjoint, profile) == []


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
    with pytest.raises(ProfileError) as ei:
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
    run_id = run_dir.name

    rc = main(["discover", "--run", run_id, "--dxf", str(dxf), "--region", "-1,-1,11,4"])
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
