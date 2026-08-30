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
    write_profile,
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
