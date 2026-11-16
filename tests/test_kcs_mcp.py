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
    "pdf_pages",
    "pdf_regions",
    "pdf_raster_draft",
    "pdf_calibration_propose",
    "pdf_calibration_approve",
    "pdf_paths",
    "pdf_geometry_propose",
    "pdf_geometry_approve",
    "pdf_volume",
    "pdf_join",
    "pdf_select_primary",
    "pdf_reject",
    "ocr_status",
    "ocr_setup",
    "culvert_ocr_propose",
    "culvert_ocr_switch_propose",
    "culvert_propose",
    "culvert_extract_approve",
    "culvert_reject",
    "culvert_edit",
    "culvert_inventory",
    "culvert_xlsx_read",
    "culvert_scope_propose",
    "culvert_scope_approve",
    "culvert_region_propose",
    "culvert_region_decide",
    "culvert_grid_propose",
    "culvert_ocr_grid_propose",
    "culvert_grid_edit",
    "culvert_convention_propose",
    "culvert_convention_approve",
    "culvert_convention_units",
    "culvert_operand_approve",
    "culvert_takeoff_propose",
    "culvert_takeoff_compute",
    "culvert_takeoff_approve",
    "culvert_takeoff_edit",
    "culvert_takeoff_exclusions",
    "culvert_rule_propose",
    "culvert_rule_approve",
    "culvert_rule_discover_kgm",
    "culvert_reconcile_propose",
    "culvert_reconcile_approve",
    "culvert_reconcile_adjust",
    "culvert_output_build",
    "culvert_output_export",
    "culvert_output_release",
    "culvert_purchase_compute",
    "culvert_reference_close",
    "culvert_reference_verify",
    "pipe_scan",
    "pipe_rows",
    "pipe_volume",
    "pipe_catalog",
    "pipe_ordering",
    "pipe_vision_prepare",
    "pipe_vision_draft",
    "eval_catalog",
    "eval_report",
    "eval_designate",
    "eval_gold_sheet",
    "eval_lock",
    "eval_score",
    "eval_host_log",
    "eval_parity",
    "pending",
    "host_probe",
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
    "pdf_calibration_propose",
    "pdf_calibration_approve",
    "pdf_geometry_propose",
    "pdf_geometry_approve",
    "culvert_propose",
    "culvert_extract_approve",
    "culvert_scope_propose",
    "culvert_scope_approve",
    "culvert_region_propose",
    "culvert_grid_propose",
    "culvert_convention_propose",
    "culvert_convention_approve",
    "culvert_operand_approve",
    "culvert_takeoff_propose",
    "culvert_takeoff_approve",
    "culvert_rule_propose",
    "culvert_rule_approve",
    "culvert_reconcile_propose",
    "culvert_reconcile_approve",
    "culvert_reference_close",
    "culvert_output_release",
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
async def test_parity_ocr_status():
    """The in-memory MCP ocr_status tool returns the same envelope as
    op_ocr_status after normalize_payload — one diagnostic for both drivers
    (PDF-08, D-09, D-12)."""
    from kcs_core.ops import op_ocr_status
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    op_env = op_ocr_status()
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("ocr_status", {})
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    op_n = normalize_payload(op_env)
    mcp_n = normalize_payload(mcp_env)
    assert op_n["status"] == mcp_n["status"]
    assert op_n["data"] == mcp_n["data"]


@pytest.mark.anyio
async def test_parity_ocr_setup(tmp_path):
    """The in-memory MCP ocr_setup tool returns the same envelope as
    op_ocr_setup(confirm=False) after normalize_payload — one permissioned
    per-user install-support dry-run for both drivers (PDF-08, D-09..D-12)."""
    from kcs_core.ops import op_ocr_setup
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    dest = str(tmp_path / "tessdata")
    op_env = op_ocr_setup(confirm=False, tessdata_dir=dest)
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "ocr_setup", {"confirm": False, "tessdata_dir": dest}
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    op_n = normalize_payload(op_env)
    mcp_n = normalize_payload(mcp_env)
    assert op_n == mcp_n


@pytest.mark.anyio
async def test_parity_culvert_ocr_switch_propose(tmp_path):
    """The in-memory MCP culvert_ocr_switch_propose tool returns the same
    envelope as op_culvert_ocr_switch_propose after normalize_payload — one
    D-04 ask-first vector->OCR switch for both drivers (PDF-09, D-04, D-12)."""
    import pymupdf

    from kcs_core import culvert, ops
    from kcs_core.ops import op_culvert_ocr_switch_propose
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = tmp_path / "cul.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((80, 395), "KM122+000", fontsize=10)
    doc.save(src)
    doc.close()
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, (70, 380, 260, 520))
    assert (
        ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")[
            "status"
        ]
        == "ok"
    )

    op_env = op_culvert_ocr_switch_propose(str(run_dir), region["region_id"])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_ocr_switch_propose",
            {"run": str(run_dir), "region_id": region["region_id"]},
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
    assert op_n == mcp_n
    assert op_n["status"] == "ok"
    assert op_n["checkpoints"], "the switch is an ask riding a checkpoint"
    assert op_n["data"]["needed"] is False, "no mojibake words in the region"


@pytest.mark.anyio
async def test_parity_culvert_ocr_grid_propose(tmp_path):
    """The in-memory MCP culvert_ocr_grid_propose tool returns the same
    envelope as op_culvert_ocr_grid_propose after normalize_payload — one OCR
    grid producer for both drivers (PDF-07, PDF-09, D-12)."""
    import pymupdf

    from kcs_core import culvert
    from kcs_core.ops import op_culvert_ocr_grid_propose
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = tmp_path / "cul.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((80, 395), "KM122+000", fontsize=10)
    doc.save(src)
    doc.close()
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, (70, 380, 260, 520))
    assert (
        culvert.decide_region(run_dir, region["region_id"], "keep")["status"] == "kept"
    )

    op_env = op_culvert_ocr_grid_propose(str(run_dir), region["region_id"])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_ocr_grid_propose",
            {"run": str(run_dir), "region_id": region["region_id"]},
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
    assert op_n == mcp_n


@pytest.mark.anyio
async def test_parity_culvert_takeoff(tmp_path):
    """The in-memory MCP culvert_takeoff_propose tool returns the same envelope
    as op_culvert_takeoff_propose after normalize_payload — one line-proposal
    producer for both drivers (CUL-01, RUN-02, D-12)."""
    from kcs_core.ops import op_culvert_takeoff_propose
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = tmp_path / "cul.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic culvert takeoff source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    bindings = [
        {
            "scope_id": "c30-body-g1",
            "material": "C30",
            "component": "body",
            "end": "g1",
            "dot_ids": ["dot-1"],
            "formula": "rect_lwh_n",
            "roles": {
                role: {"evidence_id": f"cul-{role}", "field_id": f"cul-{role}", "unit": unit}
                for role, unit in (
                    ("length", "m"),
                    ("width", "m"),
                    ("height", "m"),
                    ("member_count", "cai"),
                )
            },
            "parts": [],
            "note": "",
            "unit": "m3",
        }
    ]
    op_env = op_culvert_takeoff_propose(str(run_dir), bindings)
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_takeoff_propose", {"run": str(run_dir), "bindings": bindings}
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
    assert op_n == mcp_n
    assert op_n["status"] == "ok"


@pytest.mark.anyio
async def test_parity_culvert_reconcile(tmp_path):
    """The in-memory MCP culvert_reconcile_propose tool returns the same
    envelope as op_culvert_reconcile_propose after normalize_payload — one
    row-proposal producer for both drivers (REC-01, RUN-02, D-12)."""
    from kcs_core.ops import op_culvert_reconcile_propose
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = tmp_path / "cul.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic culvert reconcile source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    (run_dir / "culvert" / "xlsx").mkdir(parents=True, exist_ok=True)
    (run_dir / "culvert" / "takeoff").mkdir(parents=True, exist_ok=True)
    _write_json(
        run_dir / "culvert" / "xlsx" / f"{'a' * 8}-KL.json",
        {
            "source": str(src),
            "sha256": "a" * 64,
            "sheet": "KL",
            "excerpt": "per-cell data excerpt (synthetic)",
            "cells": [
                {
                    "id": f"{'a' * 8}-x-KL-D4",
                    "sheet": "KL",
                    "address": "D4",
                    "locator": {"sheet": "KL", "address": "D4"},
                    "raw": "10",
                    "value": "10",
                    "formula": None,
                    "cached": None,
                    "operands": [],
                    "issue": None,
                    "binding": {
                        "material": "C30",
                        "component": "body",
                        "unit": "m3",
                        "scope_ids": ["c30-body-g1"],
                    },
                }
            ],
        },
    )
    _write_json(
        run_dir / "culvert" / "takeoff" / "results.json",
        {
            "status": "ok",
            "lines": [
                {
                    "scope_id": "c30-body-g1",
                    "material": "C30",
                    "component": "body",
                    "formula": "rect_lwh_n",
                    "roles": {},
                    "rollup": None,
                    "unit": "m3",
                    "status": "ok",
                    "qty_native": "12",
                    "unit_native": "m3",
                }
            ],
            "note": "synthetic",
        },
    )
    op_env = op_culvert_reconcile_propose(str(run_dir))
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_reconcile_propose", {"run": str(run_dir)}
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
    assert op_n == mcp_n
    assert op_n["status"] == "ok"


@pytest.mark.anyio
async def test_parity_culvert_reference(tmp_path):
    """The CLI --reference-close/--reference-verify flags and the
    culvert_reference_close / culvert_reference_verify MCP tools run the same ops
    over the same core: equal envelopes after normalize_payload, and the closed
    set's token is its OWN content key — gate culvert_reference is keyed
    culvert:reference (never the areas:confirm fall-through) and the STEP-1 close
    writes no culvert_release row, so a closed reference licenses no file
    (REC-03, D-13, D-15 step 1, RUN-02)."""
    from kcs_core import culvert_reconcile, ops
    from kcs_core.audit import (
        _culvert_blockers,
        _current_hashes,
        _decision_key,
        classify_decisions,
    )
    from kcs_core.result import write_approvals
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = tmp_path / "cul.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic culvert reference source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    (run_dir / "culvert" / "xlsx").mkdir(parents=True, exist_ok=True)
    (run_dir / "culvert" / "takeoff").mkdir(parents=True, exist_ok=True)
    _write_json(
        run_dir / "culvert" / "xlsx" / f"{'a' * 8}-KL.json",
        {
            "source": str(src),
            "sha256": "a" * 64,
            "sheet": "KL",
            "excerpt": "per-cell data excerpt (synthetic)",
            "cells": [
                {
                    "id": f"{'a' * 8}-x-KL-D4",
                    "sheet": "KL",
                    "address": "D4",
                    "locator": {"sheet": "KL", "address": "D4"},
                    "raw": "10",
                    "value": "10",
                    "formula": None,
                    "cached": None,
                    "operands": [],
                    "issue": None,
                    "binding": {
                        "material": "C30",
                        "component": "body",
                        "unit": "m3",
                        "scope_ids": ["c30-body-g1"],
                    },
                }
            ],
        },
    )
    _write_json(
        run_dir / "culvert" / "takeoff" / "results.json",
        {
            "status": "ok",
            "lines": [
                {
                    "scope_id": "c30-body-g1",
                    "material": "C30",
                    "component": "body",
                    "formula": "rect_lwh_n",
                    "roles": {},
                    "rollup": None,
                    "unit": "m3",
                    "status": "ok",
                    "qty_native": "12",
                    "unit_native": "m3",
                }
            ],
            "note": "synthetic",
        },
    )
    rows = ops.op_culvert_reconcile_propose(str(run_dir))["data"]["canonical_payload"][
        "rows"
    ]
    write_approvals(
        run_dir,
        culvert_reconcile.approve_group(run_dir, rows[0]["group_id"], "Tran Thi Lan"),
    )

    assert (
        cli_main.main(
            [
                "culvert",
                "--run",
                str(run_dir),
                "--reference-close",
                "--reviewer",
                "Tran Thi Lan",
            ]
        )
        == 0
    )
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_reference_close",
            {"run": str(run_dir), "reviewer": "Tran Thi Lan"},
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert mcp_env["data"]["status"] == "closed"
    assert mcp_env["data"]["version"].startswith("closed-")

    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    pinned = [row for row in ledger if row.get("gate") == "culvert_reference"]
    assert pinned and all(row["gate"] != "culvert_release" for row in ledger)
    assert {_decision_key("approvals", row) for row in pinned} == {"culvert:reference"}
    history = classify_decisions({"approvals": ledger}, _current_hashes(run_dir))
    assert any(
        row.get("gate") == "culvert_reference" and row.get("decision") == "effective"
        for row in history
    )
    # Step 1 is not acceptance: the closed reference set leaves the pack a draft
    # until the whole staged set carries its own culvert_release decision (D-15).
    assert _culvert_blockers(run_dir) == [
        "culvert: no culvert_release decision covers a whole staged set: a "
        "closed reference set is step 1 only (D-15 step 2)"
    ]

    assert (
        cli_main.main(["culvert", "--run", str(run_dir), "--reference-verify"]) == 0
    )
    async with create_connected_server_and_client_session(kcs_server) as session:
        verify_env = json.loads(
            (
                await session.call_tool(
                    "culvert_reference_verify", {"run": str(run_dir)}
                )
            ).content[0].text
        )
    assert verify_env["status"] == "ok"
    assert verify_env["data"]["verified"] == 1


@pytest.mark.anyio
async def test_parity_culvert_takeoff_edit(tmp_path):
    """The CLI --takeoff-edit / --takeoff-exclusions flags and the
    culvert_takeoff_edit / culvert_takeoff_exclusions MCP tools run the same ops
    over the same core: equal envelopes after normalize_payload, the same
    lines.json bytes, and no approval row (CUL-08, RUN-02, D-11, D-15)."""
    from kcs_core import ops
    from kcs_core.profile import summary_hash
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = tmp_path / "cul.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic culvert takeoff source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    bindings = [
        {
            "scope_id": "c30-body-g1",
            "material": "C30",
            "component": "body",
            "end": "g1",
            "dot_ids": ["dot-1"],
            "formula": "rect_lwh_n",
            "roles": {
                role: {"evidence_id": f"cul-{role}", "field_id": f"cul-{role}", "unit": unit}
                for role, unit in (
                    ("length", "m"),
                    ("width", "m"),
                    ("height", "m"),
                    ("member_count", "cai"),
                )
            },
            "parts": [],
            "note": "",
        }
    ]
    patches = [{"scope_id": "c30-body-g1", "op": "set_note", "payload": "đã sửa"}]
    exclusions = [
        {
            "identity": "m100-mortar",
            "status": "observed_out_of_scope",
            "locator": {"source": "02 Khoi luong Be tong.xlsx", "address": "A14"},
            "note": "vữa M100",
        }
    ]

    op_env = ops.op_culvert_takeoff_exclusions(str(run_dir), exclusions)
    assert op_env["status"] == "ok", op_env
    exclusions_bytes = (run_dir / "culvert" / "takeoff" / "exclusions.json").read_bytes()
    assert cli_main.main(
        [
            "culvert",
            "--run",
            str(run_dir),
            "--takeoff-exclusions",
            "--items",
            json.dumps(exclusions),
        ]
    ) == 0
    assert (run_dir / "culvert" / "takeoff" / "exclusions.json").read_bytes() == exclusions_bytes

    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    op_env = ops.op_culvert_takeoff_edit(str(run_dir), json.dumps(patches))
    assert op_env["status"] == "ok", op_env
    edited_bytes = (run_dir / "culvert" / "takeoff" / "lines.json").read_bytes()
    stored = json.loads(edited_bytes)
    assert stored["groups"][0]["note"] == "đã sửa"
    # the edit re-hashes the rewritten artifact, so the group is no longer the
    # content its culvert_takeoff token approved (MAP-06)
    assert summary_hash(stored) == op_env["data"]["canonical_payload"]["new_hash"]

    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    assert cli_main.main(
        [
            "culvert",
            "--run",
            str(run_dir),
            "--takeoff-edit",
            "--patches",
            json.dumps(patches),
        ]
    ) == 0
    assert (run_dir / "culvert" / "takeoff" / "lines.json").read_bytes() == edited_bytes

    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_takeoff_edit", {"run": str(run_dir), "patches": patches}
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert normalize_payload(mcp_env, base=run_dir) == normalize_payload(
        op_env, base=run_dir
    )
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_takeoff_exclusions", {"run": str(run_dir), "items": exclusions}
        )
    mcp_env = json.loads(result.content[0].text)
    assert mcp_env["status"] == "ok", mcp_env
    approvals = run_dir / "approvals.json"
    rows = json.loads(approvals.read_text(encoding="utf-8")) if approvals.exists() else []
    assert not [
        row for row in rows if str(row.get("gate") or "").startswith("culvert_takeoff")
    ]


@pytest.mark.anyio
async def test_parity_culvert_rule_discover_kgm(tmp_path):
    """The --rule-discover-kgm flag and the culvert_rule_discover_kgm tool run the
    same D-07 discovery over the persisted evidence store: byte-equal
    rules/kgm.json, equal envelopes after normalize_payload, and no approval row
    from either driver — discovery never approves (CUL-05, D-07, RUN-02, D-11)."""
    from kcs_core import ops
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = tmp_path / "cul.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic culvert takeoff source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    kgm_path = run_dir / "culvert" / "rules" / "kgm.json"
    (run_dir / "culvert" / "xlsx").mkdir(parents=True, exist_ok=True)
    _write_json(
        run_dir / "culvert" / "xlsx" / "cccccccc-KL thep.json",
        {
            "source": "<synthetic>",
            "sha256": "c" * 64,
            "sheet": "KL thep",
            "cells": [
                {
                    "id": "cccccccc-x-KL thep-W4",
                    "sheet": "KL thep",
                    "address": "W4",
                    "raw": "D16",
                    "value": None,
                },
                {
                    "id": "cccccccc-x-KL thep-X4",
                    "sheet": "KL thep",
                    "address": "X4",
                    "raw": None,
                    "value": "1.578",
                },
            ],
        },
    )

    op_env = ops.op_culvert_rule_discover_kgm(str(run_dir))
    assert op_env["status"] == "ok", op_env
    op_bytes = kgm_path.read_bytes()
    # the version counter is append-only, so each driver re-discovers from the
    # same evidence rather than from the previous driver's proposal
    kgm_path.unlink()
    assert cli_main.main(["culvert", "--run", str(run_dir), "--rule-discover-kgm"]) == 0
    assert kgm_path.read_bytes() == op_bytes

    kgm_path.unlink()
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_rule_discover_kgm", {"run": str(run_dir)}
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert kgm_path.read_bytes() == op_bytes
    assert normalize_payload(mcp_env, base=run_dir) == normalize_payload(
        op_env, base=run_dir
    )
    stored = json.loads(op_bytes)
    assert [(r["diameter"], r["kg_per_m"]) for r in stored["rules"]] == [("16", "1.578")]
    approvals = run_dir / "approvals.json"
    rows = json.loads(approvals.read_text(encoding="utf-8")) if approvals.exists() else []
    assert not [row for row in rows if row.get("gate") == "culvert_rule"]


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


@pytest.mark.anyio
async def test_host_probe_envelope_fail_closed(tmp_path):
    """The in-memory client has no elicitation callback, so ctx.elicit errors:
    host_probe must turn that into an honest probe record inside the five-key
    envelope (status ok means RECORDED, not that a human confirmed anything —
    D-02/T-08-01), with runs/<run>/host_probe.json carrying elicitation
    "error" plus the captured error text and no traceback in the envelope."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _combined_csv(tmp_path)
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("host_probe", {"run": str(run_dir)})
    envelope = json.loads(result.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["status"] == "ok", envelope
    assert not any("Traceback" in str(e) for e in envelope["errors"])
    stored = json.loads((run_dir / "host_probe.json").read_text(encoding="utf-8"))
    assert stored["elicitation"] == "error"
    assert stored["detail"]
    assert "declared_by_client" in stored["client"]


# --- ING-05 Wave 0: PDF/image MCP surface (07-01; tools landed in 07-02) ---
#
# INTEGRATE_TOOLS and PROPOSAL_APPROVE_NAMES above carry the pdf_pages /
# pdf_regions / pdf_calibration_propose / pdf_calibration_approve / pdf_paths /
# pdf_geometry_propose / pdf_geometry_approve / pdf_volume names —
# test_typed_tools_not_dispatcher asserts the exact tool set.

PDF_RECT = (70, 380, 260, 520)
PDF_H = [(100, 500), (200, 500)]
PDF_V = [(80, 400), (80, 500)]
PDF_TIM = (100, 500)
PDF_DATUM = (100, 500)
PDF_RV = "Nguyen Van A"


def _pdf_bytes(path):
    """Two-page vector tracer PDF (07-02 interfaces; no sample-DWG numbers,
    D-16): existing/design/closure lines -> 10 m x 2 m = 20 m2 per section."""
    import pymupdf

    doc = pymupdf.open()
    for n, text in enumerate(("Km30+620", "Km30+640")):
        page = doc.new_page(width=842, height=595)
        shape = page.new_shape()
        for a, b in (
            ((100, 500), (200, 500)),
            ((100, 480), (200, 480)),
            ((100, 500), (100, 480)),
            ((200, 500), (200, 480)),
            ((80, 400), (80, 500)),
        ):
            shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
            shape.finish(color=(0, 0, 0), width=1)
            shape.commit()
        page.insert_text((80, 395), text, fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _pdf_pts(path):
    return [(Decimal(str(x)), Decimal(str(y))) for x, y in path["points"]]


def _pdf_pick(paths, first, last):
    f = (Decimal(str(first[0])), Decimal(str(first[1])))
    l = (Decimal(str(last[0])), Decimal(str(last[1])))
    for p in paths:
        pts = _pdf_pts(p)
        if pts and pts[0] == f and pts[-1] == l:
            return p["id"]
    raise AssertionError(f"no candidate path from {first} to {last}")


def _confirmed_pdf_run(tmp_path):
    """Two confirmed PDF sections (620/640) with areas.json written — the
    pdf_volume parity input. Mirrors tests/test_pdf_volume.py (importlib mode
    cannot import sibling test modules)."""
    from kcs_core import pdfimg
    from kcs_core.area import compute_areas
    from kcs_core.result import write_approvals, write_areas, write_summary

    src = _pdf_bytes(tmp_path / "sections.pdf")
    run_dir = start_run(tmp_path, [src])
    for page in (0, 1):
        region = pdfimg.mark_region(run_dir, src, page, PDF_RECT)
        cal = pdfimg.derive_calibration(
            run_dir,
            src,
            page=page,
            region=region["rect"],
            h_anchors=PDF_H,
            real_distance="10",
            v_anchors=PDF_V,
            real_delta="10",
            tim=PDF_TIM,
            datum=PDF_DATUM,
            datum_elev="100",
        )
        paths = pdfimg.propose_paths(run_dir, src, page, region["rect"])
        picks = [
            {"path_id": _pdf_pick(paths, (100, 500), (200, 500)), "role": "existing", "confidence": "high"},
            {"path_id": _pdf_pick(paths, (100, 480), (200, 480)), "role": "design", "confidence": "high"},
            {"path_id": _pdf_pick(paths, (100, 500), (100, 480)), "role": "closure", "confidence": "high"},
            {"path_id": _pdf_pick(paths, (200, 500), (200, 480)), "role": "closure", "confidence": "high"},
        ]
        proposal = pdfimg.propose_station(run_dir, src, page, region)
        summary = pdfimg.normalize_to_engineering(
            run_dir, src, page, region["rect"], cal, picks, proposal
        )
        sid = summary["section_id"]
        approved = dict(summary, units_confirmed=True)
        write_summary(run_dir, sid, approved)
        write_approvals(run_dir, pdfimg.calibration_token(sid, approved["calibration"], reviewer=PDF_RV))
        write_approvals(run_dir, pdfimg.geometry_token(sid, approved, reviewer=PDF_RV))
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "complete"
    write_areas(run_dir, payload)
    return run_dir


@pytest.mark.anyio
async def test_mcp_pdf_pages_envelope(tmp_path):
    """The in-process pdf_pages tool returns JSON text with exactly the five
    D-10 envelope keys and status ok (D-09, D-10)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _pdf_bytes(tmp_path / "sections.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "pdf_pages", {"run": str(run_dir), "source": str(src)}
        )
    envelope = json.loads(result.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["status"] == "ok"


CULVERT_RECT = "70,380,260,520"


def _culvert_bytes(path):
    """One vector page with the KM122 word inside CULVERT_RECT, rotation 0
    (tracer fixture; no sample-DWG numbers, D-16)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((80, 395), "KM122+000", fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _culvert_mixed_bytes(path):
    """Body text plus a SMALL colour pixmap: class mixed, never a read table
    (PDF-02; same shape as tests/test_culvert_evidence._mixed_pdf)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((80, 395), "KM122+000", fontsize=10)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 32, 32))
    page.insert_image(pymupdf.Rect(300, 300, 332, 332), pixmap=pix)
    doc.save(path)
    doc.close()
    return path


@pytest.mark.anyio
async def test_culvert_propose_extract_approve_envelope(tmp_path):
    """The culvert tools return the five D-10 envelope keys; extract-approve
    with reviewer 'human' is refused and 'Lan' appends the official token
    (MAP-05, D-14)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _culvert_bytes(tmp_path / "culvert.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_propose",
            {"run": str(run_dir), "source": str(src), "page": 0, "rect": CULVERT_RECT},
        )
        propose = json.loads(result.content[0].text)
        assert set(propose) == {"status", "data", "artifacts", "checkpoints", "errors"}
        assert propose["status"] == "ok", propose
        eid = json.loads(Path(propose["artifacts"][0]).read_text(encoding="utf-8"))[
            "evidence_id"
        ]
        bad = await session.call_tool(
            "culvert_extract_approve",
            {
                "run": str(run_dir),
                "evidence_id": eid,
                "reviewer": "human",
                "field_ids": [eid],
            },
        )
        refused = json.loads(bad.content[0].text)
        assert refused["status"] == "error", refused
        ok = await session.call_tool(
            "culvert_extract_approve",
            {
                "run": str(run_dir),
                "evidence_id": eid,
                "reviewer": "Lan",
                "field_ids": [eid],
            },
        )
        approved = json.loads(ok.content[0].text)
        assert set(approved) == {"status", "data", "artifacts", "checkpoints", "errors"}
        assert approved["status"] == "ok", approved
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert len(rows) == 1
    assert rows[0]["approved"] is True
    assert rows[0]["reviewer"] == "Lan"
    assert rows[0]["driver"] == "mcp"
    assert rows[0]["gate"] == "culvert_extract"
    # The tool runs the elicitation round-trip itself (13-05): the in-memory
    # client has no callback, so the outcome is recorded as an error and the row
    # is still the honest agent_param default — never a synthesized accept.
    assert rows[0]["human_evidence"]["mechanism"] == "agent_param"
    assert rows[0]["human_evidence"]["human_confirmed"] is False
    assert rows[0]["human_evidence"]["elicitation"]["action"] == "error"


@pytest.mark.anyio
async def test_culvert_operand_requires_convention_envelope(tmp_path):
    """culvert_operand_approve is a typed MCP tool gated on a token_valid
    culvert_convention row for the same region: before any convention is
    confirmed the tool returns an error envelope naming the convention, after
    culvert_convention_propose + culvert_convention_approve the operand approve
    of an extract-confirmed field succeeds with driver=mcp and its own
    culvert_operand ledger row — never culvert:extract or areas:confirm
    (PDF-06, D-13, MAP-05, T-09-07)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _culvert_bytes(tmp_path / "culvert.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_propose",
            {"run": str(run_dir), "source": str(src), "page": 0, "rect": CULVERT_RECT},
        )
        propose = json.loads(result.content[0].text)
        assert propose["status"] == "ok", propose
        eid = json.loads(Path(propose["artifacts"][0]).read_text(encoding="utf-8"))[
            "evidence_id"
        ]
        extract = await session.call_tool(
            "culvert_extract_approve",
            {
                "run": str(run_dir),
                "evidence_id": eid,
                "reviewer": "Lan",
                "field_ids": [eid],
            },
        )
        assert json.loads(extract.content[0].text)["status"] == "ok"
        # gate first: no convention row yet -> the operand tool refuses (PDF-06)
        early = await session.call_tool(
            "culvert_operand_approve",
            {
                "run": str(run_dir),
                "evidence_id": eid,
                "reviewer": "Lan",
                "field_ids": [eid],
            },
        )
        refused = json.loads(early.content[0].text)
        assert set(refused) == {"status", "data", "artifacts", "checkpoints", "errors"}
        assert refused["status"] == "error", refused
        assert any("convention" in e.lower() for e in refused["errors"])
        # per-region convention: propose then approve, still no value approved
        cp = await session.call_tool(
            "culvert_convention_propose", {"run": str(run_dir), "region_id": eid}
        )
        proposed = json.loads(cp.content[0].text)
        assert proposed["status"] == "ok", proposed
        ca = await session.call_tool(
            "culvert_convention_approve",
            {"run": str(run_dir), "region_id": eid, "reviewer": "Lan"},
        )
        assert json.loads(ca.content[0].text)["status"] == "ok", ca
        final = await session.call_tool(
            "culvert_operand_approve",
            {
                "run": str(run_dir),
                "evidence_id": eid,
                "reviewer": "Lan",
                "field_ids": [eid],
            },
        )
        granted = json.loads(final.content[0].text)
        assert granted["status"] == "ok", granted
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert [r["gate"] for r in rows] == [
        "culvert_extract",
        "culvert_convention",
        "culvert_operand",
    ], rows
    operand_row = rows[-1]
    assert operand_row["driver"] == "mcp"
    assert operand_row["reviewer"] == "Lan"
    assert operand_row["human_evidence"]["mechanism"] == "agent_param"
    assert operand_row["human_evidence"]["human_confirmed"] is False


@pytest.mark.anyio
async def test_culvert_inventory_envelope(tmp_path):
    """culvert_inventory returns the five D-10 envelope keys and the mixed
    fixture (words + small colour pixmap) is never reported as a read image
    table (PDF-02)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _culvert_mixed_bytes(tmp_path / "mixed.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_inventory", {"run": str(run_dir), "source": str(src)}
        )
        envelope = json.loads(result.content[0].text)
        assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
        assert envelope["status"] == "ok", envelope
        page = envelope["data"]["pages"][0]
        assert page["class"] == "mixed"
        assert page["ocr_needed"] is True
        assert page.get("image_table_read") is not True
        assert page.get("status") != "read"


def _culvert_grid_bytes(path):
    """A small ruled 2x2 table with title/unit cell words (PDF-05; same shape
    as tests/test_culvert_evidence._grid_pdf)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    shape = page.new_shape()
    for x in (100, 250, 400):
        shape.draw_line(pymupdf.Point(x, 400), pymupdf.Point(x, 460))
    for y in (400, 430, 460):
        shape.draw_line(pymupdf.Point(100, y), pymupdf.Point(400, y))
    shape.finish(color=(0, 0, 0), width=1)
    shape.commit()
    page.insert_text((100, 390), "A1", fontsize=10)
    page.insert_text((210, 390), "mm", fontsize=10)
    page.insert_text((110, 415), "12", fontsize=10)
    page.insert_text((260, 415), "C30", fontsize=10)
    doc.save(str(path))
    doc.close()
    return path


@pytest.mark.anyio
async def test_culvert_region_propose_envelope(tmp_path):
    """culvert_region_propose returns the five D-10 envelope keys and the
    preview PNG path sits among the artifacts (D-03, D-07, D-10)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _culvert_bytes(tmp_path / "culvert.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_region_propose",
            {"run": str(run_dir), "source": str(src), "page": 0, "rect": CULVERT_RECT},
        )
    envelope = json.loads(result.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["status"] == "ok", envelope
    assert any(
        str(a).endswith(".png") for a in envelope["artifacts"]
    ), envelope["artifacts"]


@pytest.mark.anyio
async def test_culvert_region_decide_envelope(tmp_path):
    """culvert_region_decide after a propose returns the five D-10 envelope
    keys with data.status kept (D-03)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _culvert_bytes(tmp_path / "culvert.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_region_propose",
            {"run": str(run_dir), "source": str(src), "page": 0, "rect": CULVERT_RECT},
        )
        proposed = json.loads(result.content[0].text)
        assert proposed["status"] == "ok", proposed
        rid = proposed["data"]["canonical_payload"]["region_id"]
        decided = await session.call_tool(
            "culvert_region_decide",
            {"run": str(run_dir), "region_id": rid, "decision": "keep"},
        )
    envelope = json.loads(decided.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["status"] == "ok", envelope
    assert envelope["data"]["status"] == "kept", envelope["data"]


@pytest.mark.anyio
async def test_culvert_grid_propose_envelope(tmp_path):
    """culvert_grid_propose on a kept ruled-table region returns the five D-10
    envelope keys with the grid JSON under run/culvert/grids among the
    artifacts, and culvert_grid_edit accepts the same tool set (D-05, D-06,
    D-10)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _culvert_grid_bytes(tmp_path / "grid.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        region = await session.call_tool(
            "culvert_region_propose",
            {"run": str(run_dir), "source": str(src), "page": 0, "rect": "90,380,410,470"},
        )
        rid = json.loads(region.content[0].text)["data"]["canonical_payload"]["region_id"]
        await session.call_tool(
            "culvert_region_decide",
            {"run": str(run_dir), "region_id": rid, "decision": "keep"},
        )
        result = await session.call_tool(
            "culvert_grid_propose", {"run": str(run_dir), "region_id": rid}
        )
        edited = await session.call_tool(
            "culvert_grid_edit",
            {
                "run": str(run_dir),
                "grid_id": rid,
                "edits": [{"op": "reassign", "cells": ["c0"], "component": "body"}],
            },
        )
    envelope = json.loads(result.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["status"] == "ok", envelope
    assert any(
        "culvert" in str(a) and "grids" in str(a) for a in envelope["artifacts"]
    ), envelope["artifacts"]
    grid = envelope["data"]["canonical_payload"]
    assert grid["status"] == "proposed" and grid["cells"], grid
    edit_env = json.loads(edited.content[0].text)
    assert set(edit_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert edit_env["status"] == "ok", edit_env


def _culvert_xlsx_bytes(path):
    """A numeric cell plus a formula WITHOUT a cached value (ING-08 missing
    cache); openpyxl-written, never a copy of a template."""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Ket qua"
    ws["B2"] = 1043.15
    ws["B3"] = "=ROUND(B2,2)"
    wb.save(str(path))
    return path


@pytest.mark.anyio
async def test_culvert_xlsx_read_envelope(tmp_path):
    """culvert_xlsx_read returns the five D-10 envelope keys; a formula cell
    without a cache stays the per-cell no_numeric_cache issue while the
    numeric neighbour keeps reading - no fail-all (ING-08, D-09, D-10)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _culvert_xlsx_bytes(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_xlsx_read", {"run": str(run_dir), "source": str(src)}
        )
    envelope = json.loads(result.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["status"] == "ok", envelope
    cells = envelope["data"]["cells"]
    b3 = next(c for c in cells if c["address"] == "B3")
    assert b3["issue"] == "no_numeric_cache" and b3["formula"] == "=ROUND(B2,2)"
    assert next(c for c in cells if c["address"] == "B2")["value"] == "1043.15"
    assert envelope["data"]["issue_count"] >= 1
    assert any("issues.json" in str(a) for a in envelope["artifacts"])


@pytest.mark.anyio
async def test_parity_pdf_volume(tmp_path):
    """op_pdf_volume vs kcs pdf --volume vs MCP pdf_volume agree on status and
    data after dropping TRANSPORT_KEYS and absolute paths (D-12, RUN-01)."""
    from kcs_core.ops import op_pdf_volume
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    run_dir = _confirmed_pdf_run(tmp_path)
    op_env = op_pdf_volume(str(run_dir), "Km30+620", "Km30+640")
    assert cli_main.main(
        [
            "pdf",
            "--run",
            str(run_dir),
            "--volume",
            "--start",
            "Km30+620",
            "--end",
            "Km30+640",
        ]
    ) == 0
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "pdf_volume",
            {"run": str(run_dir), "start": "Km30+620", "end": "Km30+640"},
        )
    mcp_env = json.loads(result.content[0].text)

    op_n = normalize_payload(op_env, base=run_dir)
    mcp_n = normalize_payload(mcp_env, base=run_dir)
    assert op_n["status"] == mcp_n["status"] == "ok"
    assert op_n["data"] == mcp_n["data"]
    # the numbers come from the unchanged AEA kernel over confirmed areas
    # (2 dp report-cell display, same convention as tests/test_reconcile.py)
    assert op_n["data"]["totals_displayed"]["existing-design"] == "400.00"


@pytest.mark.anyio
async def test_pdf_proposal_approve_not_combined(tmp_path):
    """pdf_calibration_propose / pdf_calibration_approve and the geometry pair
    are distinct typed tools, and the calibration propose envelope carries the
    D-11 triple (D-11, D-14)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    names = await _tool_names()
    for propose, approve in (
        ("pdf_calibration_propose", "pdf_calibration_approve"),
        ("pdf_geometry_propose", "pdf_geometry_approve"),
    ):
        assert propose in names and approve in names
        assert propose != approve
    assert len(names) == len(set(names))

    src = _pdf_bytes(tmp_path / "sections.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "pdf_calibration_propose",
            {
                "run": str(run_dir),
                "source": str(src),
                "page": 0,
                "section": "pdf-p0-30620",
                "rect": "70,380,260,520",
                "anchors": json.dumps(
                    {
                        "h": [[100, 500], [200, 500]],
                        "real_distance": "10",
                        "v": [[80, 400], [80, 500]],
                        "real_delta": "10",
                        "tim": [100, 500],
                        "datum": [100, 500],
                        "datum_elev": "100",
                    }
                ),
            },
        )
        envelope = json.loads(result.content[0].text)
    assert envelope["status"] == "ok", envelope
    assert {"summary", "canonical_payload", "payload_hash"} <= set(envelope["data"])


@pytest.mark.anyio
async def test_calibration_propose_same_y_v_anchors_error_envelope(tmp_path):
    """The MCP pdf_calibration_propose tool fails closed on same-y distinct-x V
    anchors: the five-key error envelope names the zero vertical page delta and
    D-05 and no calibration artifact is persisted (CR-01, PDF-01, D-13)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = _pdf_bytes(tmp_path / "sections.pdf")
    run_dir = start_run(tmp_path, [src])
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "pdf_calibration_propose",
            {
                "run": str(run_dir),
                "source": str(src),
                "page": 0,
                "section": "pdf-p0-30620",
                "rect": "70,380,260,520",
                "anchors": json.dumps(
                    {
                        "h": [[100, 500], [200, 500]],
                        "real_distance": "10",
                        "v": [[80, 400], [81, 400]],
                        "real_delta": "10",
                        "tim": [100, 500],
                        "datum": [100, 500],
                        "datum_elev": "100",
                    }
                ),
            },
        )
        envelope = json.loads(result.content[0].text)
    assert set(envelope) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert envelope["status"] == "error", envelope
    assert any(
        "vertical page delta is zero" in e and "D-05" in e for e in envelope["errors"]
    )
    assert not list(run_dir.rglob("calibration*.json"))


# ---------------------------------------------------------------------------
# Phase 13 (EVAL-01, AGY-02, RUN-02): eval_catalog parity + elicitation wiring.
# The bodies import kcs_core.eval / the op inside the test so collection stays
# green while 13-01 is unwritten (Nyquist Wave 0). No xfail.
# ---------------------------------------------------------------------------


def _eval_source_run(tmp_path):
    """A synthetic started run over one tiny in-test PDF (no template, no KM122
    digit is read; sources are hashed, never copied)."""
    src = tmp_path / "kcs_eval_source.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic eval acceptance source (test fixture)\n")
    return start_run(tmp_path, [src])


@pytest.mark.anyio
async def test_parity_eval_catalog(tmp_path, capsys):
    """RUN-02 / D-08: kcs eval --catalog and the MCP eval_catalog tool run the
    SAME op_eval_catalog over the same core — equal envelopes after
    normalize_payload on status, data.label, checkpoints and errors, and the
    no-hold-out catalog is paused with the D-10 label accuracy_not_demonstrated on
    both drivers, never ok (EVAL-01, D-01, D-10)."""
    from kcs_core import ops
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    run_dir = _eval_source_run(tmp_path)

    op_env = ops.op_eval_catalog(str(run_dir))
    assert op_env["status"] == "paused", op_env
    assert op_env["data"]["label"] == "accuracy_not_demonstrated"
    assert any("D-01" in cp for cp in op_env["checkpoints"])

    assert cli_main.main(["eval", "--run", str(run_dir), "--catalog"]) == 2
    printed = capsys.readouterr().out
    assert "paused" in printed and "unresolved:" in printed

    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("eval_catalog", {"run": str(run_dir)})
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert mcp_env["status"] == "paused", mcp_env
    assert normalize_payload(mcp_env, base=run_dir) == normalize_payload(
        op_env, base=run_dir
    )


def _eval_cannot_score_run(tmp_path):
    """A synthetic run whose catalogue is LOCKED and whose eligible critical-field
    set is EMPTY, so the scorer's denominator is zero: the `cannot_score` case all
    three drivers must report identically (EVAL-02, D-13). The locked catalogue and
    the empty gold set are written directly — this fixture pins the scorer's own
    precondition, not the lock path (13-02 owns that)."""
    run_dir = _eval_source_run(tmp_path)
    (run_dir / "eval").mkdir(parents=True, exist_ok=True)
    (run_dir / "eval" / "catalog.json").write_text(
        json.dumps(
            {
                "status": "locked",
                "version": "locked-" + "0" * 12,
                "blockers": [],
                "sources": [],
                "regions": [],
                "matching_rules_version": "requirements-v1.1-acceptance-contract",
                "extractor_version": "0.1.0",
                "config_version": "v1.1",
                "reviewer": "Tran Thi Lan",
                "recheck": {"reviewer": "Tran Thi Lan", "at": "2026-09-19T00:00:00+07:00"},
                "gold_sheet": "eval/gold.xlsx",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (run_dir / "eval" / "gold.json").write_text(
        json.dumps({"fields": []}, ensure_ascii=False), encoding="utf-8"
    )
    return run_dir


@pytest.mark.anyio
async def test_parity_eval_score_cannot_score(tmp_path, capsys):
    """EVAL-02 / RUN-02 / D-08 / D-13: kcs eval --score, the MCP eval_score tool and
    op_eval_score run the SAME scorer over the same core — equal envelopes after
    normalize_payload on status, data.status, checkpoints and errors — and a run
    with no eligible critical field is PAUSED as cannot_score on all three drivers,
    never ok and never a hundred."""
    from kcs_core import ops
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    run_dir = _eval_cannot_score_run(tmp_path)

    op_env = ops.op_eval_score(str(run_dir))
    assert op_env["status"] == "paused", op_env
    assert op_env["data"]["status"] == "cannot_score"
    assert any("cannot_score" in checkpoint for checkpoint in op_env["checkpoints"])

    assert cli_main.main(["eval", "--run", str(run_dir), "--score"]) == 2
    printed = capsys.readouterr().out
    assert "paused" in printed and "unresolved:" in printed

    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool("eval_score", {"run": str(run_dir)})
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert mcp_env["status"] == "paused", mcp_env
    assert normalize_payload(mcp_env, base=run_dir) == normalize_payload(
        op_env, base=run_dir
    )

    # an UNLOCKED catalogue is paused too, never ok and never a score
    (run_dir / "eval" / "catalog.json").write_text(
        json.dumps({"status": "preparing", "blockers": []}, ensure_ascii=False),
        encoding="utf-8",
    )
    unlocked = ops.op_eval_score(str(run_dir))
    assert unlocked["status"] == "paused", unlocked
    assert unlocked["status"] != "ok"


def _eval_designated_run(tmp_path, answers=None):
    """A synthetic run over one tiny in-test PDF whose recorded source is
    DESIGNATED as a vector hold-out. When `answers` is given the blank sheet is
    written and the ENGINEER answers it in-test — never an extractor reading, and
    never pre-written gold.json, so the driver under test does both (D-02). No
    template and no KM122 digit is ever read."""
    from kcs_core import ops

    run_dir = _eval_source_run(tmp_path)
    source = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))["sources"][0]
    assert (
        ops.op_eval_designate(str(run_dir), [source["path"]], "vector")["status"]
        == "paused"
    )
    if answers is None:
        return run_dir

    from openpyxl import load_workbook

    sheet = run_dir / "eval" / "gold.xlsx"
    assert ops.op_eval_gold_sheet(str(run_dir), str(sheet))["status"] == "ok"
    wb = load_workbook(sheet)
    ws = wb[wb.sheetnames[0]]
    headers = [str(c.value) for c in ws[1]]
    ws.cell(row=2, column=headers.index("value") + 1).value = answers["f-1"]
    wb.save(str(sheet))
    wb.close()
    return run_dir


@pytest.mark.anyio
async def test_parity_eval_gold_sheet(tmp_path, capsys):
    """RUN-02 / D-08: op_eval_gold_sheet, `kcs eval --gold-sheet` and the MCP
    eval_gold_sheet tool hand the engineer the SAME blank sheet — equal envelopes
    after normalize_payload, the sheet path in artifacts, the sheet on disk — and
    one op serves all three (D-02, D-03)."""
    from kcs_core import ops
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    op_run = _eval_designated_run(tmp_path)
    cli_run = _eval_designated_run(tmp_path)
    mcp_run = _eval_designated_run(tmp_path)

    op_env = ops.op_eval_gold_sheet(str(op_run), str(op_run / "eval" / "gold.xlsx"))
    assert op_env["status"] == "ok", op_env

    assert (
        cli_main.main(
            [
                "eval",
                "--run",
                str(cli_run),
                "--gold-sheet",
                "--output",
                str(cli_run / "eval" / "gold.xlsx"),
            ]
        )
        == 0
    )
    assert "gold.xlsx" in capsys.readouterr().out

    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "eval_gold_sheet",
            {"run": str(mcp_run), "output": str(mcp_run / "eval" / "gold.xlsx")},
        )
    mcp_env = json.loads(result.content[0].text)
    assert mcp_env["status"] == "ok", mcp_env

    for env, run_dir in ((op_env, op_run), (mcp_env, mcp_run)):
        assert normalize_payload(env, base=run_dir)["artifacts"] == [
            str(Path("eval") / "gold.xlsx")
        ]
        assert env["data"]["gold_sheet"] == "eval/gold.xlsx"
    assert normalize_payload(op_env, base=op_run) == normalize_payload(
        mcp_env, base=mcp_run
    )
    for run_dir in (op_run, cli_run, mcp_run):
        assert (run_dir / "eval" / "gold.xlsx").is_file()


@pytest.mark.anyio
async def test_parity_eval_lock(tmp_path, capsys):
    """RUN-02 / D-08 / D-04: op_eval_lock, `kcs eval --lock` and the MCP eval_lock
    tool agree after normalize_payload when the lock is handed a FILLED sheet and
    NO pre-written gold.json — the op ingests the sheet, records the D-04 recheck
    with the supplied reviewer and locks, on all three drivers."""
    from kcs_core import ops
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    op_run = _eval_designated_run(tmp_path, answers={"f-1": "10"})
    cli_run = _eval_designated_run(tmp_path, answers={"f-1": "10"})
    mcp_run = _eval_designated_run(tmp_path, answers={"f-1": "10"})
    for run_dir in (op_run, cli_run, mcp_run):
        assert not (run_dir / "eval" / "gold.json").exists()

    op_env = ops.op_eval_lock(str(op_run), PDF_RV)
    assert op_env["status"] == "ok", op_env
    assert op_env["data"]["status"] == "locked"
    assert op_env["data"]["recheck"]["reviewer"] == PDF_RV
    assert (op_run / "eval" / "gold.json").is_file()

    assert (
        cli_main.main(["eval", "--run", str(cli_run), "--lock", "--reviewer", PDF_RV])
        == 0
    )

    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "eval_lock", {"run": str(mcp_run), "reviewer": PDF_RV}
        )
    mcp_env = json.loads(result.content[0].text)
    assert mcp_env["status"] == "ok", mcp_env
    assert normalize_payload(op_env, base=op_run) == normalize_payload(
        mcp_env, base=mcp_run
    )


def test_eval_lock_without_reviewer_is_error(tmp_path):
    """D-04 / T-13-03: `--lock` without a reviewer, or with confirm_section's
    generic identity 'human', is refused BEFORE anything is written — filling the
    sheet is not the lock, and a lock is never attributed to nobody."""
    from kcs_core import ops

    run_dir = _eval_designated_run(tmp_path, answers={"f-1": "10"})

    for reviewer in (None, "", "human"):
        env = ops.op_eval_lock(str(run_dir), reviewer)
        assert env["status"] == "error", env
        assert any("reviewer" in msg for msg in env["errors"]), env["errors"]

    assert not (run_dir / "eval" / "gold.json").exists()
    stored = json.loads((run_dir / "eval" / "catalog.json").read_text(encoding="utf-8"))
    assert stored["status"] == "preparing"


def test_elicitation_accept_records_human_evidence():
    """AGY-02 / D-02: an elicitation `accept` is the only mechanism that may set
    human_confirmed true, and only with the action plus the message hash and time
    of the host round-trip — a driver label never certifies a human."""
    from kcs_core.profile import official_provenance, summary_hash

    message = "Duyệt bộ tham chiếu? / Approve the reference set?"
    block = official_provenance(
        "culvert_reference",
        "close",
        message,
        {"rows": []},
        PDF_RV,
        driver="mcp",
        human_evidence={
            "mechanism": "elicitation",
            "human_confirmed": True,
            "elicitation": {
                "action": "accept",
                "message_hash": summary_hash({"message": message}),
                "at": "2026-09-19T10:00:00+07:00",
            },
        },
    )
    assert block["human_evidence"]["human_confirmed"] is True
    assert block["human_evidence"]["mechanism"] == "elicitation"
    assert block["human_evidence"]["elicitation"]["action"] == "accept"
    assert block["driver"] == "mcp"


def test_elicitation_decline_stays_honest():
    """AGY-02 / D-02: a declined host round-trip leaves the honest agent_param
    default and never raises: a decline is not an approval."""
    from kcs_core.profile import official_provenance

    block = official_provenance(
        "culvert_reference",
        "close",
        "summary",
        {"rows": []},
        PDF_RV,
        driver="mcp",
        human_evidence={
            "mechanism": "agent_param",
            "human_confirmed": False,
            "elicitation": {"action": "decline"},
        },
    )
    assert block["human_evidence"] == {
        "mechanism": "agent_param",
        "human_confirmed": False,
        "elicitation": {"action": "decline"},
    }


def test_elicitation_cancel_is_not_accept():
    """AGY-02 / D-02: a cancelled round-trip is never coerced into an accept
    (RESEARCH Pitfall 5)."""
    from kcs_core.profile import official_provenance

    block = official_provenance(
        "culvert_reference",
        "close",
        "summary",
        {"rows": []},
        PDF_RV,
        human_evidence={
            "mechanism": "agent_param",
            "human_confirmed": False,
            "elicitation": {"action": "cancel"},
        },
    )
    assert block["human_evidence"]["human_confirmed"] is False
    assert block["human_evidence"]["elicitation"]["action"] == "cancel"


def test_elicitation_accept_without_round_trip_is_refused():
    """AGY-02 / D-02: human_confirmed=true with no elicitation action/hash/time is
    refused by the core rather than certified."""
    from kcs_core.profile import official_provenance

    with pytest.raises(ValueError):
        official_provenance(
            "culvert_reference",
            "close",
            "summary",
            {"rows": []},
            PDF_RV,
            human_evidence={"mechanism": "agent_param", "human_confirmed": True},
        )


class _FakeElicitCtx:
    """An in-process stand-in for FastMCP's Context (AGY-02, D-05): the helper
    reads only `session` and `elicit`, so no live AGY session is needed to prove
    the mapping. `session=False` reproduces a client with no session at all."""

    def __init__(self, result=None, error=None, session=True):
        self.session = object() if session else None
        self._result = result
        self._error = error

    async def elicit(self, message, schema):
        if self._error is not None:
            raise self._error
        return self._result


def _elicitation_result(action, ack=True):
    """The SDK's own result types, so the helper is proven against the installed
    `mcp` classes rather than a hand-rolled lookalike."""
    from mcp.server.elicitation import (
        AcceptedElicitation,
        CancelledElicitation,
        DeclinedElicitation,
    )
    from kcs_mcp.server import Probe

    if action == "accept":
        return AcceptedElicitation[Probe](action="accept", data=Probe(ack=ack))
    if action == "decline":
        return DeclinedElicitation()
    return CancelledElicitation()


@pytest.mark.anyio
async def test_elicitation_helper_accept_is_certifiable():
    """AGY-02 / D-05: an SDK `accept` becomes mechanism elicitation with the
    action, the message hash and the time of the host round-trip — the only
    shape `official_provenance` certifies as human."""
    from kcs_core.profile import official_provenance, summary_hash
    from kcs_mcp.server import _elicited_evidence

    message = "Duyệt bộ tham chiếu? / Approve the reference set?"
    block = await _elicited_evidence(
        _FakeElicitCtx(result=_elicitation_result("accept")), message
    )

    assert block["mechanism"] == "elicitation"
    assert block["human_confirmed"] is True
    assert block["elicitation"]["action"] == "accept"
    assert block["elicitation"]["message_hash"] == summary_hash({"message": message})
    assert block["elicitation"]["at"]
    certified = official_provenance(
        "culvert_reference", "close", message, {"rows": []}, PDF_RV,
        driver="mcp", human_evidence=block,
    )
    assert certified["human_evidence"]["human_confirmed"] is True


@pytest.mark.anyio
async def test_elicitation_helper_decline_stays_agent_param():
    """AGY-02 / D-05: a declined round-trip is recorded as a decline and never
    becomes an approval."""
    from kcs_core.profile import official_provenance
    from kcs_mcp.server import _elicited_evidence

    block = await _elicited_evidence(
        _FakeElicitCtx(result=_elicitation_result("decline")), "Duyệt?"
    )

    assert block["mechanism"] == "agent_param"
    assert block["human_confirmed"] is False
    assert block["elicitation"]["action"] == "decline"
    certified = official_provenance(
        "culvert_reference", "close", "summary", {"rows": []}, PDF_RV,
        driver="mcp", human_evidence=block,
    )
    assert certified["human_evidence"]["human_confirmed"] is False


@pytest.mark.anyio
async def test_elicitation_helper_cancel_is_not_accept():
    """AGY-02 / D-05: a cancelled round-trip stays agent_param with action
    cancel — RESEARCH Pitfall 5, a probe cancel is not a business accept."""
    from kcs_mcp.server import _elicited_evidence

    block = await _elicited_evidence(
        _FakeElicitCtx(result=_elicitation_result("cancel")), "Duyệt?"
    )

    assert block == {
        "mechanism": "agent_param",
        "human_confirmed": False,
        "elicitation": {"action": "cancel"},
    }


@pytest.mark.anyio
async def test_elicitation_helper_error_stays_agent_param():
    """AGY-02 / D-05: a client without elicitation (or any raise) is recorded as
    an error and approves nothing, exactly like host_probe."""
    from kcs_mcp.server import _elicited_evidence

    block = await _elicited_evidence(
        _FakeElicitCtx(error=RuntimeError("Method not found")), "Duyệt?"
    )

    assert block["mechanism"] == "agent_param"
    assert block["human_confirmed"] is False
    assert block["elicitation"]["action"] == "error"
    assert "Method not found" in block["elicitation"]["detail"]


@pytest.mark.anyio
async def test_elicitation_helper_without_session_stays_agent_param():
    """AGY-02 / D-05: no session means no host round-trip was possible, so the
    honest default stands instead of a synthesized accept."""
    from kcs_mcp.server import _elicited_evidence

    block = await _elicited_evidence(
        _FakeElicitCtx(result=_elicitation_result("accept"), session=False), "Duyệt?"
    )

    assert block["mechanism"] == "agent_param"
    assert block["human_confirmed"] is False
    assert block["elicitation"]["action"] == "error"


def _accepted_evidence_block(message):
    """The block an accepted host round-trip produces (the shape
    `_elicited_evidence` returns, built by hand so the token writers can be
    proven independently of a live AGY session)."""
    from kcs_core.profile import summary_hash

    return {
        "mechanism": "elicitation",
        "human_confirmed": True,
        "elicitation": {
            "action": "accept",
            "message_hash": summary_hash({"message": message}),
            "at": "2026-09-20T09:00:00+07:00",
        },
    }


def _run_json(run_dir, relative):
    """A path under the run directory with its parent created (the artifact
    writers this task proves live in subdirectories the run does not yet have)."""
    path = run_dir / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _culvert_evidence_id(tmp_path):
    """A proposed culvert evidence record with its id (the E2E path entry)."""
    from kcs_core import ops

    src = _culvert_bytes(tmp_path / "culvert.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, CULVERT_RECT)
    assert env["status"] == "ok", env
    eid = json.loads(Path(env["artifacts"][0]).read_text(encoding="utf-8"))["evidence_id"]
    return run_dir, eid


def test_elicitation_block_rides_extract_convention_and_operand_tokens(tmp_path):
    """AGY-02 / D-05: an accepted host round-trip passed to the extract,
    convention and operand approves is stored verbatim on each ledger row, so
    the audit reads the action the human actually took."""
    from kcs_core import ops

    run_dir, eid = _culvert_evidence_id(tmp_path)
    block = _accepted_evidence_block("Duyệt trường trích xuất? / Approve these fields?")

    assert (
        ops.op_culvert_extract_approve(
            str(run_dir), eid, "Lan", [eid], human_evidence=block
        )["status"]
        == "ok"
    )
    assert ops.op_culvert_convention_propose(str(run_dir), eid)["status"] == "ok"
    assert (
        ops.op_culvert_convention_approve(str(run_dir), eid, "Lan", human_evidence=block)[
            "status"
        ]
        == "ok"
    )
    assert (
        ops.op_culvert_operand_approve(str(run_dir), eid, "Lan", [eid], human_evidence=block)[
            "status"
        ]
        == "ok"
    )

    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert [row["gate"] for row in rows] == [
        "culvert_extract",
        "culvert_convention",
        "culvert_operand",
    ]
    for row in rows:
        assert row["human_evidence"] == block, row["gate"]


def test_elicitation_absent_keeps_the_honest_default_on_cli(tmp_path):
    """AGY-02 / D-05: neither the op default nor the CLI records a host
    round-trip — a caller-typed reviewer stays agent_param, unchanged (D-08)."""
    from kcs_core import ops

    run_dir, eid = _culvert_evidence_id(tmp_path)
    assert (
        cli_main.main(
            [
                "culvert",
                "--run",
                str(run_dir),
                "--approve-extract",
                "--evidence-id",
                eid,
                "--field-ids",
                eid,
                "--reviewer",
                "Lan",
            ]
        )
        == 0
    )
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert rows[-1]["driver"] == "cli"
    assert rows[-1]["human_evidence"] == {
        "mechanism": "agent_param",
        "human_confirmed": False,
    }

    assert ops.op_culvert_convention_propose(str(run_dir), eid)["status"] == "ok"
    assert ops.op_culvert_convention_approve(str(run_dir), eid, "Lan")["status"] == "ok"
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert rows[-1]["human_evidence"] == {
        "mechanism": "agent_param",
        "human_confirmed": False,
    }


def test_elicitation_unbacked_confirmation_is_refused_on_the_e2e_path(tmp_path):
    """AGY-02 / T-13-01: an agent-built human_confirmed=true with no elicitation
    round-trip is refused by the core, and the refused approve writes no row."""
    from kcs_core import ops

    run_dir, eid = _culvert_evidence_id(tmp_path)
    refused = ops.op_culvert_extract_approve(
        str(run_dir),
        eid,
        "Lan",
        [eid],
        human_evidence={"mechanism": "agent_param", "human_confirmed": True},
    )
    assert refused["status"] == "error", refused
    assert any("elicitation" in e for e in refused["errors"]), refused["errors"]
    assert not (run_dir / "approvals.json").exists()


@pytest.mark.anyio
async def test_elicitation_outcome_rides_an_mcp_approve_tool(tmp_path):
    """AGY-02 / D-05: the approve tools themselves run the round-trip. An
    in-memory client has no elicitation callback, so the outcome is recorded as
    an error and the row stays agent_param — never a synthesized accept."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    run_dir, eid = _culvert_evidence_id(tmp_path)
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "culvert_extract_approve",
            {
                "run": str(run_dir),
                "evidence_id": eid,
                "reviewer": "Lan",
                "field_ids": [eid],
            },
        )
        env = json.loads(result.content[0].text)
        assert env["status"] == "ok", env

    row = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))[-1]
    assert row["driver"] == "mcp"
    assert row["human_evidence"]["mechanism"] == "agent_param"
    assert row["human_evidence"]["human_confirmed"] is False
    assert row["human_evidence"]["elicitation"]["action"] == "error"


def test_elicitation_block_rides_the_takeoff_and_rule_tokens(tmp_path):
    """AGY-02 / D-05: the takeoff group and rule-table approves store the
    accepted host round-trip verbatim on their own ledger rows."""
    from kcs_core import ops

    run_dir, _eid = _culvert_evidence_id(tmp_path)
    _write_json(
        _run_json(run_dir, "culvert/rules/kgm.json"), {"version": "v-test", "rules": []}
    )
    _write_json(
        _run_json(run_dir, "culvert/takeoff/lines.json"),
        {
            "groups": [
                {
                    "scope_id": "g1",
                    "material": "BT C30",
                    "component": "body",
                    "formula": "rect_lwh_n",
                    "roles": {},
                }
            ]
        },
    )
    block = _accepted_evidence_block("Duyệt tổ hợp? / Approve the group?")

    assert (
        ops.op_culvert_rule_approve(str(run_dir), "kgm", "Lan", human_evidence=block)[
            "status"
        ]
        == "ok"
    )
    assert (
        ops.op_culvert_takeoff_approve(str(run_dir), "g1", "Lan", human_evidence=block)[
            "status"
        ]
        == "ok"
    )
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert [row["gate"] for row in rows] == ["culvert_rule", "culvert_takeoff"]
    for row in rows:
        assert row["human_evidence"] == block, row["gate"]


def test_elicitation_block_rides_the_reconcile_and_reference_tokens(tmp_path, monkeypatch):
    """AGY-02 / D-05: the reconcile group approve and the STEP-1 reference close
    carry the accepted round-trip on their tokens — the two decisions EVAL-03 is
    bound to."""
    from kcs_core import culvert_reconcile, ops

    run_dir, _eid = _culvert_evidence_id(tmp_path)
    _write_json(
        _run_json(run_dir, "culvert/reconcile/rows.json"),
        {"rows": [{"row_id": "r1", "group_id": "g1", "group_selected": True}]},
    )
    block = _accepted_evidence_block("Duyệt nhóm đối chiếu? / Approve the group?")

    assert (
        ops.op_culvert_reconcile_approve(str(run_dir), "g1", "Lan", human_evidence=block)[
            "status"
        ]
        == "ok"
    )
    # The STEP-1 close is proven over its own recorded facts: only the fact reader
    # is stubbed, and the close itself (the token + the ledger row) is real.
    facts = {
        "version": "v-test",
        "rows": [],
        "mandatory_scope": {"components": [], "row_ids": []},
    }
    monkeypatch.setattr(culvert_reconcile, "_reference_facts", lambda run_dir: (facts, []))
    assert (
        ops.op_culvert_reference_close(str(run_dir), "Lan", human_evidence=block)["status"]
        == "ok"
    )

    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert [row["gate"] for row in rows] == ["culvert_reconcile", "culvert_reference"]
    for row in rows:
        assert row["human_evidence"] == block, row["gate"]


def _releasable_blockers(monkeypatch):
    """Stub only the SET the release gate inspects, so the release decision
    itself (the token + its provenance) is the real code path."""
    from kcs_core import culvert_output

    monkeypatch.setattr(culvert_output, "reference_blockers", lambda *a, **k: [])
    monkeypatch.setattr(culvert_output, "official_blockers", lambda *a, **k: [])
    monkeypatch.setattr(culvert_output, "staged_entries", lambda *a, **k: [])
    monkeypatch.setattr(culvert_output, "export_manifest", lambda *a, **k: {})
    monkeypatch.setattr(culvert_output, "release_payload", lambda *a, **k: {"set": "e1"})
    monkeypatch.setattr(culvert_output, "promote_set", lambda *a, **k: [])


def test_elicitation_cancel_on_release_is_not_an_accept(tmp_path, monkeypatch):
    """AGY-02 / T-13-01: a cancelled round-trip passed to the release gate is
    stored as a cancel with human_confirmed false, and an unbacked
    human_confirmed=true is refused with no release row written."""
    from kcs_core import ops

    run_dir, _eid = _culvert_evidence_id(tmp_path)
    _releasable_blockers(monkeypatch)
    cancel = {
        "mechanism": "agent_param",
        "human_confirmed": False,
        "elicitation": {"action": "cancel"},
    }

    assert ops.op_culvert_output_release(
        str(run_dir), "e1", "Lan", human_evidence=cancel
    )["status"] == "ok"
    row = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))[-1]
    assert row["gate"] == "culvert_release"
    assert row["human_evidence"] == cancel

    refused = ops.op_culvert_output_release(
        str(run_dir),
        "e1",
        "Lan",
        human_evidence={"mechanism": "agent_param", "human_confirmed": True},
    )
    assert refused["status"] == "error", refused
    assert any("elicitation" in e for e in refused["errors"]), refused["errors"]
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert len(rows) == 1


def test_elicitation_accept_and_unbacked_claim_on_eval_lock(tmp_path):
    """AGY-02 / T-13-01: the catalogue lock records the round-trip that produced
    it — an accept is stored verbatim, and an unbacked claim is refused with the
    catalogue still preparing."""
    from kcs_core import ops

    accepted_run = _eval_designated_run(tmp_path, answers={"f-1": "10"})
    block = _accepted_evidence_block("Khóa bộ chấm? / Lock the catalogue?")
    assert (
        ops.op_eval_lock(str(accepted_run), PDF_RV, human_evidence=block)["status"] == "ok"
    )
    catalog = json.loads(
        (accepted_run / "eval" / "catalog.json").read_text(encoding="utf-8")
    )
    assert catalog["status"] == "locked"
    assert catalog["human_evidence"] == block

    refused_run = _eval_designated_run(tmp_path, answers={"f-1": "10"})
    refused = ops.op_eval_lock(
        str(refused_run),
        PDF_RV,
        human_evidence={"mechanism": "agent_param", "human_confirmed": True},
    )
    assert refused["status"] == "error", refused
    catalog = json.loads(
        (refused_run / "eval" / "catalog.json").read_text(encoding="utf-8")
    )
    assert catalog["status"] != "locked"


@pytest.mark.anyio
async def test_elicitation_outcome_rides_the_eval_lock_mcp_tool(tmp_path):
    """AGY-02 / D-05: eval_lock runs the host round-trip itself and records the
    outcome on the locked catalogue; an in-memory client has no elicitation
    callback, so the lock stays honest agent_param and is still locked."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    run_dir = _eval_designated_run(tmp_path, answers={"f-1": "10"})
    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "eval_lock", {"run": str(run_dir), "reviewer": PDF_RV}
        )
    env = json.loads(result.content[0].text)
    assert env["status"] == "ok", env
    catalog = json.loads((run_dir / "eval" / "catalog.json").read_text(encoding="utf-8"))
    assert catalog["status"] == "locked"
    assert catalog["human_evidence"]["mechanism"] == "agent_param"
    assert catalog["human_evidence"]["human_confirmed"] is False
    assert catalog["human_evidence"]["elicitation"]["action"] == "error"


def test_elicitation_e2e_surface_takes_ctx_and_human_evidence():
    """AGY-02 / D-05: every E2E approve/close/release/lock tool of the path is
    an async MCP tool taking ctx, and its op accepts the human_evidence block.
    The tool NAMES are unchanged (D-09)."""
    import inspect

    from kcs_core import ops
    from kcs_mcp import server as kcs_server

    wired = {
        "culvert_extract_approve": "op_culvert_extract_approve",
        "culvert_reject": "op_culvert_reject",
        "culvert_scope_approve": "op_culvert_scope_approve",
        "culvert_convention_approve": "op_culvert_convention_approve",
        "culvert_operand_approve": "op_culvert_operand_approve",
        "culvert_takeoff_approve": "op_culvert_takeoff_approve",
        "culvert_rule_approve": "op_culvert_rule_approve",
        "culvert_reconcile_approve": "op_culvert_reconcile_approve",
        "culvert_reference_close": "op_culvert_reference_close",
        "culvert_output_release": "op_culvert_output_release",
        "eval_lock": "op_eval_lock",
    }
    for tool, op in wired.items():
        fn = getattr(kcs_server, tool)
        assert inspect.iscoroutinefunction(fn), tool
        assert "ctx" in inspect.signature(fn).parameters, tool
        assert "human_evidence" in inspect.signature(getattr(ops, op)).parameters, op


def _agys_conversation_store(tmp_path):
    """An in-test AGY-shaped conversation store: one readable step whose payload
    is a printable `call_mcp_tool` fragment (AGY-02, D-07). Synthetic bytes."""
    import sqlite3

    db = tmp_path / "agy-conversations.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE steps (idx INTEGER PRIMARY KEY, step_payload BLOB)")
    conn.execute(
        "INSERT INTO steps (idx, step_payload) VALUES (?, ?)",
        (
            0,
            b'\x00\x01{"type":"call_mcp_tool","tool":"eval_catalog",'
            b'"arguments":{"run":"runs/x"},"envelope":{"status":"paused"}}\x02',
        ),
    )
    conn.commit()
    conn.close()
    return db


@pytest.mark.anyio
async def test_parity_eval_host_log(tmp_path, capsys):
    """AGY-02 / RUN-02 / D-07 / D-08: kcs eval --host-log, the MCP eval_host_log
    tool and op_eval_host_log run the SAME read-only extractor over the same store
    — equal envelopes after normalize_payload on status, data and artifacts, ok
    means the extract was RECORDED (never that a human confirmed anything), and
    the conversation store is byte-identical afterwards (T-13-01)."""
    from kcs_core import ops
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    run_dir = _eval_source_run(tmp_path)
    db = _agys_conversation_store(tmp_path)
    before = db.read_bytes()

    op_env = ops.op_eval_host_log(str(run_dir), str(db))
    assert op_env["status"] == "ok", op_env
    assert op_env["data"]["extraction_kind"] == "printable_string_not_schema_stable"
    assert op_env["data"]["n_rows"] == 1

    assert (
        cli_main.main(["eval", "--run", str(run_dir), "--host-log", "--db", str(db)]) == 0
    ), capsys.readouterr().err

    async with create_connected_server_and_client_session(kcs_server) as session:
        result = await session.call_tool(
            "eval_host_log", {"run": str(run_dir), "db": str(db)}
        )
    mcp_env = json.loads(result.content[0].text)
    assert set(mcp_env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert mcp_env["status"] == "ok", mcp_env
    assert normalize_payload(mcp_env, base=run_dir) == normalize_payload(
        op_env, base=run_dir
    )
    assert db.read_bytes() == before, "the conversation store is never written"


def test_parity_table_op_reads_the_recorded_step_lists(tmp_path):
    """RUN-02 / D-08: op_eval_parity compares the two recorded step lists and names
    the first diverging step; a run that recorded none is paused with a named
    blocker rather than reported equal."""
    from kcs_core import ops

    run_dir = _eval_source_run(tmp_path)
    paused = ops.op_eval_parity(str(run_dir))
    assert paused["status"] == "paused", paused
    assert any("cli_steps.json" in cp for cp in paused["checkpoints"]), paused

    (run_dir / "eval").mkdir(parents=True, exist_ok=True)
    steps = [
        {"step": 1, "name": "eval_catalog", "envelope": {"status": "paused", "errors": []}},
        {"step": 2, "name": "eval_report", "envelope": {"status": "ok", "errors": []}},
    ]
    (run_dir / "eval" / "cli_steps.json").write_text(
        json.dumps(steps, ensure_ascii=False), encoding="utf-8"
    )
    (run_dir / "eval" / "mcp_steps.json").write_text(
        json.dumps(
            [dict(steps[0]), {**steps[1], "envelope": {"status": "error", "errors": ["boom"]}}],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    diverged = ops.op_eval_parity(str(run_dir))
    assert diverged["status"] == "paused", diverged
    assert diverged["data"]["diverging_step"] == "eval_report"
    assert diverged["data"]["steps"][0]["match"] is True


@pytest.mark.anyio
async def test_pipe_tools_envelope(tmp_path):
    """Quick 260925-fw5: the kcs server exposes the circular-pipe ops over the
    SAME kcs_core path the CLI uses. pipe_scan leaves metres null on an
    image-only page and never OCRs it; pipe_rows takes a JSON list STRING (not a
    filesystem path) and the op does the parsing; pipe_volume returns the Decimal
    annulus of the confirmed row only, excluding the unconfirmed one."""
    import pymupdf

    from kcs_core.pipe_scan import PIPE_PI
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    src = tmp_path / "scan.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    pix = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 300, 300))
    page.insert_image(pymupdf.Rect(400, 200, 700, 500), pixmap=pix)
    doc.save(str(src))
    doc.close()
    run_dir = start_run(tmp_path, [src])

    dimensions = {
        "scale": "1:100",
        "inner_diameter_m": "1",
        "wall_thickness_m": "0.1",
        "length_m": "10",
        "count": "1",
    }
    rows = [
        {"row_id": "r1", "confirmed": True, **dimensions},
        {"row_id": "r2", "confirmed": False, **dimensions},
    ]
    # outer 1.2 m, inner 1 m: (PI/4) * (outer^2 - inner^2) * length * count
    expected = str(PIPE_PI * Decimal("0.44") / Decimal(4) * Decimal(10))

    async with create_connected_server_and_client_session(kcs_server) as session:
        scan = json.loads(
            (
                await session.call_tool(
                    "pipe_scan", {"run": str(run_dir), "source": str(src)}
                )
            ).content[0].text
        )
        assert set(scan) == {"status", "data", "artifacts", "checkpoints", "errors"}
        assert scan["status"] == "ok", scan
        scanned = scan["data"]["pages"][0]
        assert scanned["class"] == "image_or_scan"
        assert scanned["metres"] is None
        assert scan["data"]["pixels_are_metres"] is False

        stored = json.loads(
            (
                await session.call_tool(
                    "pipe_rows", {"run": str(run_dir), "rows": json.dumps(rows)}
                )
            ).content[0].text
        )
        assert stored["status"] == "ok", stored

        vol = json.loads(
            (await session.call_tool("pipe_volume", {"run": str(run_dir)})).content[0].text
        )

    assert set(vol) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert vol["status"] == "ok", vol
    assert vol["data"]["included"] == [{"row_id": "r1", "volume_m3": expected}]
    assert vol["data"]["excluded"] == [{"row_id": "r2", "reason": "not_confirmed"}]
    assert vol["data"]["total_m3"] == expected
