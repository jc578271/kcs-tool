"""profile.py tests: profile persistence, propose-not-approve, run-local
override vs promote, token invalidation, and gap_tolerance units (MAP-01,
MAP-02, D-04, D-05, D-06, D-09)."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.area import AreaError, compute_section_areas
from kcs_core.profile import (
    MappingProfile,
    RoleRule,
    apply_run_override,
    confirm_section,
    effective_gap_tolerance,
    load_profile,
    promote_profile,
    propose_candidates,
    set_run_gap_tolerance,
    token_valid,
)
from kcs_core.result import write_profile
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


def test_write_load_roundtrip(tmp_path):
    run_dir = _setup_run(tmp_path)
    profile = _profile()
    write_profile(run_dir, profile)
    loaded = load_profile(run_dir)
    assert loaded.schema_version == 1
    assert loaded.version == "1"
    assert loaded.units == "metres"
    assert loaded.gap_tolerance == Decimal("0.010")
    assert [(r.role, r.layers, r.colors, r.linetypes) for r in loaded.rules] == [
        (r.role, r.layers, r.colors, r.linetypes) for r in profile.rules
    ]


def test_propose_idempotent(tracer_model):
    profile = _profile()
    c1 = propose_candidates(profile, tracer_model.entities)
    c2 = propose_candidates(profile, tracer_model.entities)
    for role in c1:
        assert {e.handle for e in c1[role]} == {e.handle for e in c2[role]}


def test_propose_never_approves(tracer_model):
    profile = _profile()
    candidates = propose_candidates(profile, tracer_model.entities)
    for ents in candidates.values():
        for e in ents:
            assert not getattr(e, "approved", False)


def test_asbuilt_and_k_rules(tracer_model):
    profile = MappingProfile(
        schema_version=1,
        version="1",
        units="metres",
        gap_tolerance=Decimal("0.010"),
        rules=[
            RoleRule("existing", ["HT"], [], []),
            RoleRule("design", ["TK"], [], []),
            RoleRule("as-built", ["DP-TN-DuongTuNhien"], [], []),
            RoleRule("k-boundary", ["8 Dap K98"], [], []),
        ],
    )
    candidates = propose_candidates(profile, tracer_model.entities)
    for ents in candidates.values():
        for e in ents:
            assert not getattr(e, "approved", False)


def test_run_local_override_does_not_bump_version(tmp_path):
    run_dir = _setup_run(tmp_path)
    write_profile(run_dir, _profile())
    apply_run_override(run_dir, "existing", ["H1", "H2"])
    assert load_profile(run_dir).version == "1"
    data = json.loads((run_dir / "profile.json").read_text(encoding="utf-8"))
    assert data["version"] == "1"
    assert data["rules"][0]["role"] == "existing"
    assert data["rules"][0]["layers"] == ["HT"]


def test_promote_creates_new_version(tmp_path):
    run_dir = _setup_run(tmp_path)
    write_profile(run_dir, _profile())
    apply_run_override(run_dir, "existing", ["H1"])
    new_profile = promote_profile(run_dir)
    assert new_profile.version == "2"
    data = json.loads((run_dir / "profile.json").read_text(encoding="utf-8"))
    assert data["version"] == "2"


def test_run_records_snapshot(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    write_profile(run_dir, _profile())
    confirm_section(run_dir, tracer_summary)
    snapshot_path = run_dir / "profile_snapshot.json"
    assert snapshot_path.exists()
    before = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert before["profile_version"] == "1"
    apply_run_override(run_dir, "existing", ["H1"])
    promote_profile(run_dir)
    after = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert after == before  # snapshot unchanged by promote (D-06)


def test_change_invalidates_token(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    confirm_section(run_dir, tracer_summary)
    summary_path = run_dir / "summaries" / "sec-30620.json"
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    data["roles"]["existing"] = ["CHANGED_HANDLE"]
    summary_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    token = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))[0]
    assert token_valid(token, data) is False
    with pytest.raises(AreaError):
        compute_section_areas(run_dir, "sec-30620")


def test_gap_tolerance_default():
    profile = _profile()
    assert profile.gap_tolerance == Decimal("0.010")
    assert profile.units == "metres"


def test_run_override_tolerance(tmp_path):
    run_dir = _setup_run(tmp_path)
    write_profile(run_dir, _profile())
    set_run_gap_tolerance(run_dir, Decimal("0.005"))
    overrides = json.loads((run_dir / "overrides.json").read_text(encoding="utf-8"))
    assert overrides["gap_tolerance"] == "0.005"
    assert overrides["units"] == "metres"
    profile_data = json.loads((run_dir / "profile.json").read_text(encoding="utf-8"))
    assert profile_data["gap_tolerance"] == "0.010"


def test_effective_value_persisted(tmp_path, tracer_summary):
    run_dir = _setup_run(tmp_path)
    write_profile(run_dir, _profile())
    set_run_gap_tolerance(run_dir, Decimal("0.005"))
    confirm_section(run_dir, tracer_summary)
    snapshot = json.loads(
        (run_dir / "profile_snapshot.json").read_text(encoding="utf-8")
    )
    assert snapshot["gap_tolerance"] == "0.005"
    assert snapshot["units"] == "metres"
    eff, units = effective_gap_tolerance(run_dir)
    assert eff == Decimal("0.005")
    assert units == "metres"


def test_human_evidence_refuses_unbacked_confirmation():
    """MAP-07 / D-01 / D-02: official_provenance defaults to the honest
    agent_param block, and human_confirmed=True is impossible without an
    elicitation accept the host actually rendered — the core refuses to
    certify a human action it did not observe."""
    from kcs_core.profile import official_provenance

    base = dict(
        gate="pdf_calibration",
        action="pdf_calibration_approve",
        summary_text="s",
        canonical_payload={},
        reviewer="QC1",
    )
    default = official_provenance(**base)
    assert default["human_evidence"] == {
        "mechanism": "agent_param",
        "human_confirmed": False,
    }
    # elicitation mechanism without the elicitation sub-block: refused
    with pytest.raises(ValueError):
        official_provenance(
            **base, human_evidence={"mechanism": "elicitation", "human_confirmed": True}
        )
    # agent_param may never claim a human confirmation: refused
    with pytest.raises(ValueError):
        official_provenance(
            **base, human_evidence={"mechanism": "agent_param", "human_confirmed": True}
        )
    # a full elicitation accept is the ONLY path to human_confirmed=True
    backed = official_provenance(
        **base,
        human_evidence={
            "mechanism": "elicitation",
            "human_confirmed": True,
            "elicitation": {
                "message_hash": "a" * 64,
                "action": "accept",
                "at": "2026-09-09T00:00:00+00:00",
            },
        },
    )
    assert backed["human_evidence"]["human_confirmed"] is True
    assert backed["human_evidence"]["mechanism"] == "elicitation"
