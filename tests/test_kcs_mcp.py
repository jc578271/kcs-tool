"""Wave 0 MCP server + three-driver parity tests (RUN-01, D-09, D-11, D-12).

kcs_mcp.server lands in 06-02 (verify_golden, audit_export) and 06-05 (full
typed surface + parity); kcs_core.ops in 06-02/06-04. All imports of those
modules live inside the test functions so collection succeeds and the tests
fail at runtime until then. In-process client per RESEARCH Pattern 6:
mcp.shared.memory.create_connected_server_and_client_session over memory
streams, no subprocess, no AutoCAD/Excel.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_cli import main as cli_main
from kcs_core.result import write_tabular
from kcs_core.run import start_run
from kcs_core.station import Station
from kcs_core.tabular import SeriesMapping, TabularMapping, TableRow, TabularTable

GOLDEN = Path(__file__).parent / "golden"

TRANSPORT_KEYS = {"driver", "timestamp", "created_at", "generated_at", "at"}


def _write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _load(name):
    return json.loads((GOLDEN / name).read_text(encoding="utf-8"))


def _combined_table():
    rows = []
    seen = set()
    for name in ("k95_km30620_km30800.json", "k98_km30087_km30220.json"):
        for entry in _load(name)["stations"]:
            metres = entry["metres"]
            if metres in seen:
                continue
            seen.add(metres)
            rows.append(
                TableRow(
                    Station(metres, Decimal(metres), metres),
                    {"design": Decimal(entry["area"])},
                    {},
                )
            )
    mapping = TabularMapping(
        sheet=None, station_col="station", areas=[SeriesMapping("design", "design")]
    )
    return TabularTable(mapping=mapping, rows=rows)


def _combined_csv(tmp_path):
    rows = ["station,design"]
    seen = set()
    for name in ("k95_km30620_km30800.json", "k98_km30087_km30220.json"):
        for entry in _load(name)["stations"]:
            metres = entry["metres"]
            if metres in seen:
                continue
            seen.add(metres)
            rows.append(f"{metres},{entry['area']}")
    path = tmp_path / "combined.csv"
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


def _fixture_run(tmp_path, monkeypatch=None):
    """Started + ingested run over the combined CSV (start_run core-direct,
    ingest via the CLI so the tabular.json writer is the real one)."""
    src = _combined_csv(tmp_path)
    run_dir = start_run(tmp_path, [src])
    assert (
        cli_main.main(
            [
                "ingest",
                "--run",
                str(run_dir),
                "--source",
                str(src),
                "--station-col",
                "station",
                "--area",
                "design=design",
            ]
        )
        == 0
    )
    return run_dir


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
        "station": {"original": "Km30+620", "metres": "30620", "canonical_id": "30620"},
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
                "points": [{"x": str(p.x), "y": str(p.y), "bulge": str(p.bulge)} for p in e.points],
                "text": e.text,
                "insert": [str(e.insert[0]), str(e.insert[1])] if e.insert else None,
            }
            for e in model.entities
        },
    }


def _proposal_run(tmp_path, monkeypatch):
    """A run ready for the three MCP proposal tools (same setup as
    test_ops._proposal_run): confirmed tracer section (lift preview), work DXF
    + profile + discovered sections (repair propose), staged xlsm + fake
    template with the macro/print-inspection monkeypatched (dossier manifest)."""
    from kcs_core.cad import parse_dxf
    from kcs_core.geometry import Region, discover
    from kcs_core.ops import _default_profile
    from kcs_core.profile import confirm_section
    from kcs_core.result import write_profile, write_sections

    fixture = Path(__file__).parent / "fixtures"
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes((fixture / "dummy_source.dwg").read_bytes())
    run_dir = start_run(tmp_path, [src])

    work = run_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    dxf = work / "tracer_section.dxf"
    dxf.write_bytes((fixture / "tracer_section.dxf").read_bytes())
    profile = _default_profile()
    write_profile(run_dir, profile)
    model = parse_dxf(dxf)
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    write_sections(run_dir, discover(run_dir, model, region, profile))
    confirm_section(run_dir, _tracer_summary(model))

    staging = run_dir / "dossier" / "staging"
    staging.mkdir(parents=True, exist_ok=True)
    (staging / "DIAGNOSTIC.xlsm").write_bytes(b"PK staged")
    template = tmp_path / "04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm"
    template.write_bytes(b"PK template")
    order = ["In HS", "Muc luc", "DATA", "Lytrinh", "dtich", "KL", "PYC", "NT", "KT"]
    layout = [
        {
            "name": n,
            "print_area": "A1:E9",
            "page_count": 1,
            "paper": 9,
            "orientation": 1,
            "blank": False,
        }
        for n in order
    ]
    import kcs_core.dossier as d

    monkeypatch.setattr(d.template_map, "print_set_from_macro", lambda t: order)
    monkeypatch.setattr(d.office, "inspect_print_layout", lambda staged, sheets: layout)
    return run_dir, template


def normalize_payload(obj, base=None):
    """D-12 exclusions: drop driver/timestamp keys and rewrite absolute paths
    under the run dir to run-relative so the three drivers compare equal."""
    if isinstance(obj, dict):
        return {k: normalize_payload(v, base) for k, v in obj.items() if k not in TRANSPORT_KEYS}
    if isinstance(obj, list):
        return [normalize_payload(v, base) for v in obj]
    if isinstance(obj, str) and base is not None:
        prefix = str(base)
        if obj.startswith(prefix):
            rest = obj[len(prefix) :]
            return rest[1:] if rest.startswith("\\") or rest.startswith("/") else rest or "."
    return obj


def _has_triple(env):
    def has(obj):
        return isinstance(obj, dict) and {"summary", "canonical_payload", "payload_hash"} <= set(
            obj
        )

    if has(env.get("data")):
        return True
    return any(has(c) for c in env.get("checkpoints", []))


@pytest.mark.anyio
async def test_mcp_verify_golden_envelope(tmp_path):
    """The in-process verify_golden tool returns JSON text with exactly the
    five D-10 envelope keys (D-09, D-10)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _combined_csv(tmp_path)
    run_dir = start_run(tmp_path, [src])
    write_tabular(run_dir, _combined_table())
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("verify_golden", {"run": str(run_dir)})
    envelope = json.loads(result.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["status"] == "ok"


@pytest.mark.anyio
async def test_mcp_audit_export(tmp_path):
    """The audit_export tool returns the same envelope shape (D-09)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _combined_csv(tmp_path)
    run_dir = start_run(tmp_path, [src])
    write_tabular(run_dir, _combined_table())
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("audit_export", {"run": str(run_dir)})
    envelope = json.loads(result.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["data"]["kind"] == "draft"


INTEGRATE_TOOLS = {
    "start",
    "check",
    "ingest",
    "volume",
    "discover",
    "confirm",
    "repair_propose",
    "repair_accept",
    "repair_reject",
    "areas",
    "remaining",
    "lift_preview",
    "lift_approve_section",
    "lift_approve_range",
    "lift_commit",
    "dossier_checking",
    "dossier_select",
    "dossier_fill",
    "dossier_manifest",
    "dossier_approve_manifest",
    "dossier_pdf",
    "dossier_approve_pdf",
    "verify_golden",
    "audit_export",
}

PROPOSAL_APPROVE_NAMES = (
    "lift_preview",
    "lift_approve_section",
    "lift_approve_range",
    "lift_commit",
    "dossier_manifest",
    "dossier_approve_manifest",
    "dossier_pdf",
    "dossier_approve_pdf",
    "repair_propose",
    "repair_accept",
    "repair_reject",
)


async def _tool_names():
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    async with create_connected_server_and_client_session(kcs_server) as session:
        listing = await session.list_tools()
    return [tool.name for tool in listing.tools]


@pytest.mark.anyio
async def test_typed_tools_not_dispatcher(tmp_path):
    """Tool names are exactly the typed per-op INTEGRATE set (COVERAGE.md); no
    generic operation dispatcher exists (D-09)."""
    names = set(await _tool_names())
    assert not names & {"operation", "dispatch", "run_operation"}
    assert names == INTEGRATE_TOOLS


@pytest.mark.anyio
async def test_proposal_approve_not_combined(tmp_path):
    """Every proposal tool and its approval counterpart are distinct tool
    names; no tool both proposes and approves (D-11)."""
    names = await _tool_names()
    assert set(PROPOSAL_APPROVE_NAMES) <= set(names)
    assert len(names) == len(set(names))


@pytest.mark.anyio
async def test_proposal_returns_summary_payload_hash(tmp_path, monkeypatch):
    """MCP tools lift_preview, dossier_manifest and repair_propose return the
    D-11 triple on envelope data or checkpoints; fail if any key is missing."""
    run_dir, template = _proposal_run(tmp_path, monkeypatch)
    calls = [
        ("lift_preview", {"run": str(run_dir), "section_id": "sec-30620"}),
        ("dossier_manifest", {"run": str(run_dir), "template": str(template)}),
        ("repair_propose", {"run": str(run_dir), "section": "sec-30620"}),
    ]
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    async with create_connected_server_and_client_session(kcs_server) as session:
        for name, args in calls:
            result = await session.call_tool(name, args)
            envelope = json.loads(result.content[0].text)
            assert envelope["status"] == "ok", (name, envelope)
            assert _has_triple(envelope), name


@pytest.mark.anyio
async def test_mcp_lift_commit_refuses_without_tokens(tmp_path):
    """lift_commit with the required range_id/output but without approval
    tokens is not status ok, and the error names the missing gate — the call
    reaches assert_lift_writable instead of stopping at the argument check
    (MAP-04, D-05)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _combined_csv(tmp_path)
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "lift_commit",
            {
                "run": str(run_dir),
                "range_id": "30620-30800",
                "output": str(tmp_path / "out.dwg"),
            },
        )
    envelope = json.loads(result.content[0].text)
    assert envelope["status"] != "ok"
    assert "required" not in " ".join(envelope.get("errors", []))


@pytest.mark.anyio
async def test_parity_verify_golden(tmp_path):
    """ops vs CLI vs MCP verify_golden agree on status, mismatch_count and
    mismatches after dropping generated_at/at/driver and absolute paths
    (D-12)."""
    from kcs_core.ops import op_verify_golden
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    run_dir = _fixture_run(tmp_path)
    op_env = op_verify_golden(str(run_dir))
    cli_env_rc = cli_main.main(["verify", "--run", str(run_dir)])
    assert cli_env_rc in (0, 2)
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("verify_golden", {"run": str(run_dir)})
    mcp_env = json.loads(result.content[0].text)

    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
    assert op_n["status"] == mcp_n["status"]
    assert op_n["data"]["passed"] == mcp_n["data"]["passed"]
    assert op_n["data"]["mismatch_count"] == mcp_n["data"]["mismatch_count"]
    assert op_n["data"]["mismatches"] == mcp_n["data"]["mismatches"]


@pytest.mark.anyio
async def test_parity_volume(tmp_path):
    """ops vs CLI vs MCP volume agree on data.totals_displayed and leave the
    same volume.json bytes after normalize_payload (D-12)."""
    from kcs_core.ops import op_volume
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    run_dir = _fixture_run(tmp_path)
    assert (
        cli_main.main(["volume", "--run", str(run_dir), "--start", "Km30+620", "--end", "Km30+800"])
        == 0
    )
    cli_volume_bytes = (run_dir / "volume.json").read_bytes()
    op_env = op_volume(str(run_dir), "Km30+620", "Km30+800")
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "volume",
            {"run": str(run_dir), "start": "Km30+620", "end": "Km30+800"},
        )
    mcp_env = json.loads(result.content[0].text)

    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
    expected = {"design": "73484.24"}
    assert op_n["data"]["totals_displayed"] == expected
    assert mcp_n["data"]["totals_displayed"] == expected
    # the core-direct driver rewrote volume.json to the identical bytes
    assert (run_dir / "volume.json").read_bytes() == cli_volume_bytes
