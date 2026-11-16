"""Synthetic source-image packet/host-proposal DRAFT tracer; no model/network."""

import copy
import json
from pathlib import Path

import openpyxl
import pymupdf
import pytest

from kcs_cli.main import main
from kcs_core import pipe_document, pipe_vision, workspace as workspace_paths
from kcs_core.run import sha256_file


def _source(tmp_path, monkeypatch):
    repo = tmp_path / "checkout"
    root = repo / "workspaces" / "synthetic" / "nested"
    (root / "out").mkdir(parents=True)
    (root / "scratch" / "cache").mkdir(parents=True)
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    source = root / "source.pdf"
    with pymupdf.open() as document:
        for rotation in (90, 0):
            page = document.new_page(width=300, height=400)
            page.set_rotation(rotation)
        document.save(source)
    source_hash = sha256_file(source)
    with pymupdf.open(source) as document:
        for number, page in enumerate(document, 1):
            payload = {
                "source_sha256": source_hash, "config_sha256": "a" * 64,
                "source_geometry": pipe_vision._geometry(page), "page": number,
                "ocr_status": "complete", "tokens": [
                    {"text": "SOURCE NAVIGATION HINT ONLY", "bbox_view": ["1", "2", "100", "20"]},
                ],
            }
            pipe_document._write_cache(root / "scratch" / "cache" / f"page-{number:04d}.json", payload)
    monkeypatch.setattr(pipe_document, "_create_engine", lambda: pytest.fail("must not initialise OCR"))
    return root, source, source_hash


def _prepare(root):
    return pipe_vision.prepare_vision_packet(
        workspace=root, pdf="source.pdf", cache="scratch/cache", packet="scratch/packet", pages=[1], dpi=90
    )


def _proposal(packet):
    citation = {"image_id": "p0001", "bbox_px": [5, 10, 150, 30]}

    def reading(raw, value, unit="text", scope="not_applicable", state="observed"):
        return {"raw": raw, "value": value, "unit": unit, "state": state,
                "count_scope": scope, "citations": [copy.deepcopy(citation)]}

    return {
        "schema_version": 1, "packet_sha256": packet["packet_sha256"],
        "provenance": {"host": "synthetic host", "model": "unknown", "conversation_id": "synthetic"},
        "records": [{
            "record_id": "asset_1", "station": reading("Km10+123", "Km10+123"),
            "route": reading("TUYẾN CHÍNH", "main"), "drainage_class": reading("THÔNG THƯỜNG", "ordinary"),
            "fields": {
                "inner_diameter_m": reading("D=1200mm", "1200", "mm"),
                "wall_thickness_m": reading("DÀY 10cm", "10", "cm"),
                "openings": reading("2 CỬA", "2", "count", "total_asset"),
                "design_segment_count": reading("TỔNG 6 ĐỐT", "6", "piece", "total_asset"),
                "k1_count": reading("-", None, "block", "unspecified", "printed_dash"),
                "k2_count": reading("2", "2", "block", "unspecified"),
            },
        }],
        "material_rows": [{"record_id": "asset_1", "component": "BÊ TÔNG C20", "hierarchy": "thân ống",
                           "formula_raw": "=3*0.25", "quantity": reading("0.75", "0.75", "m3")}],
        "page_reviews": [{"image_id": "p0001", "disposition": "culvert", "reason": "synthetic image read"}],
    }


def test_public_packet_and_proposal_draft_preserve_evidence_and_pending(tmp_path, monkeypatch, capsys):
    root, source, before = _source(tmp_path, monkeypatch)
    code = main([
        "--workspace", str(root), "pipe", "--prepare-vision", "--source", "source.pdf",
        "--cache", "scratch/cache", "--packet", "scratch/packet", "--page", "1", "--dpi", "90",
    ])
    assert code == 2
    assert "paused" in capsys.readouterr().out
    manifest = json.loads((root / "scratch/packet/packet.json").read_text(encoding="utf-8"))
    assert manifest["page_count"] == 2 and manifest["ocr_pages_available"] == 2
    assert manifest["images"][0]["source_geometry"]["rotation"] == 90
    assert manifest["images"][0]["width_px"] > manifest["images"][0]["height_px"]
    assert sha256_file(root / manifest["images"][0]["path"]) == manifest["images"][0]["sha256"]
    proposal = _proposal(manifest)
    proposed = root / "scratch/proposed.json"
    proposed.write_text(json.dumps(proposal, ensure_ascii=False), encoding="utf-8")
    code = main([
        "--workspace", str(root), "pipe", "--vision-draft", "--packet", "scratch/packet/packet.json",
        "--proposals", "scratch/proposed.json", "--xlsx", "out/draft.xlsx", "--evidence", "scratch/result",
    ])
    assert code == 2
    report = json.loads((root / "scratch/result/validation.json").read_text(encoding="utf-8"))
    assert report["confirmed"] is False and report["approved_totals"] is None and report["included"] == []
    assert report["coverage"]["unselected_pages"] == [2]
    assert report["host_provenance_verification"] == "self_report_only_not_execution_proof"
    fields = {item["field"]: item for item in report["observations"]}
    assert fields["inner_diameter_m"]["value"] == "1.200"
    assert fields["wall_thickness_m"]["value"] == "0.10"
    assert fields["design_segment_count"]["value"] == "6"
    assert fields["k1_count"]["value"] is None
    assert fields["k2_count"]["value"] is None
    assert fields["k2_count"]["unresolved_reason"] == "count_scope_unresolved"
    assert fields["inner_diameter_m"]["citations"][0]["bbox_source_unrotated_mediabox"]
    assert "annulus_m3" not in json.dumps(report)
    with (root / "scratch/result/proposal.json").open(encoding="utf-8") as stream:
        assert json.load(stream) == proposal
    book = openpyxl.load_workbook(root / "out/draft.xlsx", data_only=False)
    try:
        assert book["Vat_Lieu_Thiet_Ke"]["E2"].value == "=3*0.25"
        assert book["Vat_Lieu_Thiet_Ke"]["E2"].data_type == "s"
        assert all(cell.data_type != "f" for sheet in book for row in sheet for cell in row)
    finally:
        book.close()
    assert sha256_file(source) == before
    assert not list(root.rglob("approvals.json"))


@pytest.mark.parametrize("mutation", ["approval", "float", "nan", "foreign_image", "bbox", "packet", "unit"])
def test_external_proposal_boundary_refuses_invalid_input(tmp_path, monkeypatch, mutation):
    root, _, _ = _source(tmp_path, monkeypatch)
    packet = _prepare(root)
    proposal = _proposal(packet)
    field = proposal["records"][0]["fields"]["inner_diameter_m"]
    if mutation == "approval":
        proposal["confirmed"] = True
    elif mutation == "float":
        field["value"] = 1.2
    elif mutation == "nan":
        field["value"] = "NaN"
    elif mutation == "foreign_image":
        field["citations"][0]["image_id"] = "outside"
    elif mutation == "bbox":
        field["citations"][0]["bbox_px"][2] = 99999
    elif mutation == "packet":
        proposal["packet_sha256"] = "0" * 64
    else:
        field["unit"] = ""
    with pytest.raises(ValueError):
        pipe_vision.build_vision_draft(
            workspace=root, packet="scratch/packet/packet.json", proposals=proposal,
            xlsx="out/bad.xlsx", evidence="scratch/bad",
        )
    assert not (root / "out/bad.xlsx").exists()
    assert not (root / "scratch/bad").exists()


@pytest.mark.parametrize("target", ["source", "image", "navigation", "cache"])
def test_tamper_and_existing_destinations_are_refused(tmp_path, monkeypatch, target):
    root, source, _ = _source(tmp_path, monkeypatch)
    if target == "cache":
        path = root / "scratch/cache/page-0001.json"
        payload = json.loads(path.read_text())
        payload["tokens"][0]["text"] = "ALTERED"
        path.write_text(json.dumps(payload))
        with pytest.raises(ValueError, match="stale or altered"):
            _prepare(root)
        return
    packet = _prepare(root)
    with pytest.raises(ValueError, match="already exists"):
        _prepare(root)
    if target == "source":
        source.write_bytes(source.read_bytes() + b"changed")
    elif target == "image":
        (root / packet["images"][0]["path"]).write_bytes(b"changed")
    else:
        (root / "scratch/packet/navigation.json").write_text("[]")
    with pytest.raises(ValueError, match="changed"):
        pipe_vision.build_vision_draft(
            workspace=root, packet="scratch/packet/packet.json", proposals=_proposal(packet),
            xlsx="out/draft.xlsx", evidence="scratch/result",
        )
    assert not (root / "out/draft.xlsx").exists()


def test_workspace_locality_no_overwrite_and_mcp_parity(tmp_path, monkeypatch):
    from kcs_mcp import server

    root, source, before = _source(tmp_path, monkeypatch)
    response = json.loads(server.pipe_vision_prepare(
        "source.pdf", "scratch/cache", "scratch/packet", [1], str(root), dpi=90
    ))
    assert response["status"] == "paused"
    packet = response["data"]
    proposal = _proposal(packet)
    for output in ("../escape.xlsx", "scratch/wrong.xlsx"):
        env = json.loads(server.pipe_vision_draft(
            "scratch/packet/packet.json", proposal, output, "scratch/result", str(root)
        ))
        assert env["status"] == "error"
    assert json.loads(server.pipe_vision_prepare(
        "../source.pdf", "scratch/cache", "scratch/other", [1], str(root)
    ))["status"] == "error"
    result = json.loads(server.pipe_vision_draft(
        "scratch/packet/packet.json", proposal, "out/draft.xlsx", "scratch/result", str(root)
    ))
    assert result["status"] == "paused"
    original = (root / "out/draft.xlsx").read_bytes()
    repeated = json.loads(server.pipe_vision_draft(
        "scratch/packet/packet.json", proposal, "out/draft.xlsx", "scratch/another", str(root)
    ))
    assert repeated["status"] == "error"
    assert (root / "out/draft.xlsx").read_bytes() == original
    assert sha256_file(source) == before
    assert json.loads(server.pipe_vision_prepare(
        "source.pdf", "scratch/cache", "scratch/none", [1], ""
    ))["status"] == "error"
    assert Path(result["data"]["validation"]).is_file()
