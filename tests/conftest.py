"""Shared fixtures/helpers for Phase 3 geometry tests."""

import json
from pathlib import Path

import pytest

from kcs_core.cad import parse_dxf

FIXTURE = Path(__file__).parent / "fixtures"
TRACER = FIXTURE / "tracer_section.dxf"
DUMMY = FIXTURE / "dummy_source.dwg"


def _entity_dict(e):
    return {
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


def build_tracer_summary(model, section_id="sec-30620"):
    """Build the canonical confirmed summary for the tracer section from a
    parsed model, using the real entity handles."""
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
        "entities": {e.handle: _entity_dict(e) for e in model.entities},
    }


@pytest.fixture
def anyio_backend():
    """anyio pytest plugin backend for in-process MCP client tests (A1)."""
    return "asyncio"


@pytest.fixture
def tracer_model():
    return parse_dxf(TRACER)


@pytest.fixture
def tracer_summary(tracer_model):
    return build_tracer_summary(tracer_model)


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
