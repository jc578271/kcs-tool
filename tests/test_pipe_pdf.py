"""Offline tests for direct, selected-region PDF extraction."""

import importlib.util
import json
from pathlib import Path

import openpyxl
import pymupdf
import pytest

from kcs_core import workspace as workspace_paths
from kcs_core.run import sha256_file


REGIONS = [
    {"id": "pilot-title", "record_id": "pilot-01", "page": 3, "kind": "title", "bbox": [78, 140, 500, 180]},
    {"id": "pilot-station", "record_id": "pilot-01", "page": 2, "kind": "station", "bbox": [105, 198, 225, 225]},
    {"id": "pilot-dimensions", "record_id": "pilot-01", "page": 2, "kind": "openings_diameter", "bbox": [226, 198, 310, 222]},
    {"id": "pilot-type", "record_id": "pilot-01", "page": 2, "kind": "culvert_type", "bbox": [80, 200, 103, 220]},
]

RAW = {
    "pilot-title": "CỐNG TRÒN BTCT D0.80M KM10+123.45",
    "pilot-station": "Km10 + 123.45",
    "pilot-dimensions": "2x 0.80",
    "pilot-type": "_Tròn|",
}


def test_end_to_end_public_module_is_available():
    assert importlib.util.find_spec("kcs_core.pipe_pdf") is not None, (
        "the selected-page direct PDF extractor is not implemented yet"
    )


def _workspace(tmp_path, monkeypatch):
    repo = tmp_path / "checkout"
    workspace = repo / "workspaces" / "job" / "cống_tròn"
    (workspace / "out").mkdir(parents=True)
    (workspace / "scratch").mkdir()
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    return repo, workspace


def _source(workspace, *, rotation=270):
    path = workspace / "source.pdf"
    doc = pymupdf.open()
    for _ in range(4):
        page = doc.new_page(width=500, height=700)
        page.set_rotation(rotation)
    doc.save(path)
    doc.close()
    return path


def _layout(workspace, pdf, *, regions=None, **updates):
    path = workspace / "scratch" / "layout.json"
    layout = {
        "schema_version": 1,
        "source_sha256": sha256_file(pdf),
        "coordinate_space": "source_page_view_points",
        "view_page_rect": [0, 0, 700, 500],
        "dpi": 600,
        "language": "vie+eng",
        "light": False,
        "regions": regions or REGIONS,
    }
    layout.update(updates)
    path.write_text(json.dumps(layout, ensure_ascii=True), encoding="utf-8")
    return path


def _words(text, bbox):
    tokens = text.split()
    words = []
    for index, token in enumerate(tokens):
        x0, y0, x1, y1 = bbox
        words.append({"text": token, "bbox": [str(x0 + index * 0.1), str(y0), str(min(x1, x0 + index * 0.1 + 2)), str(y1)]})
    return words


def _patch_ocr(monkeypatch, *, raw=None, on_call=None):
    from kcs_core import pipe_pdf

    raw = dict(RAW if raw is None else raw)
    calls = []

    def status():
        return {
            "engine": "pymupdf-bundled-tesseract",
            "pymupdf_version": pymupdf.__version__,
            "languages": {"vie": True, "eng": True},
            "missing": [],
            "smoke": {"ran": True, "ok": True},
            "tessdata_dir": "C:/local/tessdata",
        }

    def ocr_region_words(page, bbox, *, dpi, language, tessdata_dir, light):
        assert page.rotation == 0
        assert tuple(round(value) for value in (page.rect.width, page.rect.height)) == (700, 500)
        assert dpi == 600 and language == "vie+eng" and light is False
        calls.append(tuple(bbox))
        region = next(item for item in current_layout["regions"] if item["bbox"] == list(bbox))
        if on_call:
            on_call(len(calls))
        return _words(raw.get(region["id"], ""), bbox), {
            "dpi": dpi,
            "language": language,
            "tessdata_dir": tessdata_dir,
            "transform": "synthetic test OCR coordinates",
            "pixmap_px": [100, 20],
        }

    current_layout = {"regions": []}
    monkeypatch.setattr(pipe_pdf.ocrimg, "ocr_status", status)
    monkeypatch.setattr(pipe_pdf.ocrimg, "ocr_region_words", ocr_region_words)
    monkeypatch.setattr(pipe_pdf, "_language_hashes", lambda _: {"vie": "test-vie-hash", "eng": "test-eng-hash"})
    return calls, current_layout


def _build(tmp_path, monkeypatch, *, raw=None, regions=None, layout_updates=None, on_call=None, name="draft"):
    from kcs_core.pipe_pdf import build_pdf_draft

    _, workspace = _workspace(tmp_path, monkeypatch)
    pdf = _source(workspace)
    layout = _layout(workspace, pdf, regions=regions, **(layout_updates or {}))
    calls, current_layout = _patch_ocr(monkeypatch, raw=raw, on_call=on_call)
    current_layout["regions"] = json.loads(layout.read_text(encoding="utf-8"))["regions"]
    result = build_pdf_draft(
        workspace=workspace,
        pdf=pdf,
        pages=[2, 3],
        layout=layout,
        xlsx=workspace / "out" / f"{name}.xlsx",
        evidence=workspace / "scratch" / name,
    )
    return result, workspace, pdf, layout, calls


def _report(result):
    return json.loads(Path(result["report_path"]).read_text(encoding="utf-8"))


def _detail_row(workbook):
    ws = workbook["Chi_Tiet_Cong"]
    headers = [cell.value for cell in ws[2]]
    values = [cell.value for cell in ws[3]]
    return dict(zip(headers, values))


def test_end_to_end_rotated_pdf_to_new_draft_keeps_provenance_and_missing_operands(tmp_path, monkeypatch):
    result, workspace, pdf, layout, calls = _build(tmp_path, monkeypatch)

    assert result["status"] == "paused"
    assert result["included"] == [] and result["approved_totals"] is None
    assert result["confirmed"] is False
    assert len(calls) == 4
    report = _report(result)
    assert report["source_hash_before"] == report["source_hash_after"] == sha256_file(pdf)
    assert report["layout_hash_before"] == report["layout_hash_after"] == sha256_file(layout)
    assert report["source_rotation_pages"]["2"] == 270
    fields = report["records"][0]["fields"]
    assert fields["station"]["value"] == "Km10+123.45"
    assert fields["openings"]["value"] == 2
    assert fields["inner_diameter_m"]["value"] == "0.8"
    assert fields["culvert_type"]["value"] == "Tròn"
    assert fields["material"]["value"] == "BTCT"
    assert all(fields[name]["value"] is None for name in (
        "wall_thickness_m", "length_m", "design_segments", "k1_design", "k2_design"
    ))
    for name in ("station", "openings", "inner_diameter_m", "culvert_type", "material"):
        field = fields[name]
        assert field["evidence_ids"]
        assert field["normalization_rule"] and field["rounding"] == "none"
        assert all(evidence_id in {row["evidence_id"] for row in report["evidence"]} for evidence_id in field["evidence_ids"])
    for evidence in report["evidence"]:
        assert evidence["source_sha256"] == report["source_sha256"]
        assert evidence["page"] in (2, 3)
        assert evidence["bbox_view"] and evidence["bbox_source_unrotated_mediabox"]
        assert len(evidence["raw_tokens"]) >= 0
        assert evidence["coordinate_transform"]["source_derotation_matrix"]
        assert evidence["ocr_chain"]["transform"]
        assert evidence["runtime"]["engine"] == "pymupdf-bundled-tesseract"

    book = openpyxl.load_workbook(result["xlsx_path"], data_only=False)
    try:
        assert book.sheetnames == ["Chi_Tiet_Cong", "Bang_Chung", "Chua_Xac_Nhan"]
        row = _detail_row(book)
        assert row["Lý trình"] == "Km10+123.45"
        assert str(row["D trong (m)"]) == "0.8"
        assert row["Số cửa"] == 2
        assert row["Chiều dày thành (m)"] is None
        assert row["Chiều dài (m)"] is None
        assert row["Quantity status"] == "pending_missing_operands"
        assert row["Included"] is None and row["Approved totals"] is None
        assert row["Confirmed"] is False
        for field_name, column in (("station", 2), ("culvert_type", 3), ("material", 4), ("openings", 5), ("inner_diameter_m", 6)):
            assert "Evidence IDs:" in book["Chi_Tiet_Cong"].cell(3, column).comment.text
        for ws in book.worksheets:
            assert "DRAFT" in str(ws.cell(1, 1).value)
            assert "DRAFT" in ws.oddHeader.center.text
            assert all(cell.data_type != "f" for cells in ws.iter_rows() for cell in cells)
        pending = [row[1].value for row in book["Chua_Xac_Nhan"].iter_rows(min_row=3)]
        assert {"wall_thickness_m", "length_m", "design_segments", "k1_design", "k2_design"} <= set(pending)
    finally:
        book.close()
    assert pdf.is_file() and layout.is_file() and workspace / "out" / "draft.xlsx" == Path(result["xlsx_path"])


def test_layout_cannot_supply_answers_and_reference_workbooks_are_not_read(tmp_path, monkeypatch):
    _, workspace = _workspace(tmp_path, monkeypatch)
    pdf = _source(workspace)
    layout = _layout(workspace, pdf, extracted_values={"diameter": "9.99"})
    from kcs_core import pipe_pdf

    calls, current_layout = _patch_ocr(monkeypatch)
    current_layout["regions"] = REGIONS
    monkeypatch.setattr(openpyxl, "load_workbook", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no XLSX input")))
    with pytest.raises(pipe_pdf.PipePdfError, match="unsupported layout key"):
        pipe_pdf.build_pdf_draft(
            workspace=workspace, pdf=pdf, pages=[2, 3], layout=layout,
            xlsx=workspace / "out" / "bad.xlsx", evidence=workspace / "scratch" / "bad",
        )
    assert calls == []
    assert not (workspace / "out" / "bad.xlsx").exists()

    layout = _layout(workspace, pdf)
    result = pipe_pdf.build_pdf_draft(
        workspace=workspace, pdf=pdf, pages=[2, 3], layout=layout,
        xlsx=workspace / "out" / "without-reference.xlsx",
        evidence=workspace / "scratch" / "without-reference",
    )
    assert result["status"] == "paused" and len(calls) == 4
    assert _report(result)["input_xlsx"] is None
    assert _report(result)["reference_xlsx_read"] is False


def test_conflicting_diameter_is_left_blank(tmp_path, monkeypatch):
    raw = dict(RAW)
    raw["pilot-dimensions"] = "2x 0.65"
    result, _, _, _, _ = _build(tmp_path, monkeypatch, raw=raw)
    fields = _report(result)["records"][0]["fields"]
    assert fields["openings"]["value"] == 2
    assert fields["inner_diameter_m"]["value"] is None
    assert fields["inner_diameter_m"]["reason"] == "conflicting_diameter_evidence"


def test_schedule_dimensions_require_corroborated_station_identity(tmp_path, monkeypatch):
    raw = dict(RAW)
    raw["pilot-station"] = "Km11 + 000"
    result, _, _, _, _ = _build(tmp_path, monkeypatch, raw=raw)
    fields = _report(result)["records"][0]["fields"]

    assert fields["station"]["value"] is None
    assert fields["station"]["reason"] == "conflicting_station_evidence"
    assert fields["openings"]["value"] is None
    assert fields["openings"]["reason"] == "schedule_binding_station_conflict"
    assert fields["openings"]["candidates"][0]["value"] == 2
    assert fields["openings"]["candidates"][0]["source_operand"] == "2"
    assert fields["inner_diameter_m"]["value"] is None
    assert fields["inner_diameter_m"]["reason"] == "schedule_binding_station_conflict"
    assert {candidate["value"] for candidate in fields["inner_diameter_m"]["candidates"]} >= {"0.8"}
    assert any(candidate.get("source_operand") == "2x 0.80" for candidate in fields["inner_diameter_m"]["candidates"])
    assert fields["inner_diameter_m"]["evidence_ids"]
    assert fields["material"]["value"] == "BTCT"
    assert fields["culvert_type"]["value"] == "Tròn"


@pytest.mark.parametrize(
    ("schedule", "expected_diameter", "expected_units", "expected_raw_values"),
    [
        ("2x 0.80m 2x 0.80mm", None, {"m", "mm"}, {"0.80"}),
        ("2x 800mm 2x 0.8m", "0.8", {"mm", "m"}, {"800", "0.8"}),
    ],
)
def test_schedule_dimension_units_are_normalized_before_deduplication(
    tmp_path, monkeypatch, schedule, expected_diameter, expected_units, expected_raw_values,
):
    raw = dict(RAW)
    raw["pilot-dimensions"] = schedule
    result, _, _, _, _ = _build(tmp_path, monkeypatch, raw=raw)
    diameter = _report(result)["records"][0]["fields"]["inner_diameter_m"]

    assert diameter["value"] == expected_diameter
    if expected_diameter is None:
        assert diameter["reason"] == "conflicting_diameter_evidence"
    dimensions = [candidate for candidate in diameter["candidates"] if "raw_forms" in candidate]
    assert dimensions
    raw_forms = [form for candidate in dimensions for form in candidate["raw_forms"]]
    assert len(raw_forms) == 2 and {form["unit"] for form in raw_forms} == expected_units
    assert {form["value"] for form in raw_forms} == expected_raw_values
    assert len({form["operand"] for form in raw_forms}) == 2
    assert all(form["operand"].startswith("2x") and form["evidence_ids"] for form in raw_forms)


def test_bare_title_does_not_imply_count_or_schedule_unit(tmp_path, monkeypatch):
    raw = dict(RAW)
    raw["pilot-title"] = "CỐNG TRÒN BTCT D0.80 KM10+123.45"
    raw["pilot-dimensions"] = "0.80"
    result, _, _, _, _ = _build(tmp_path, monkeypatch, raw=raw)
    fields = _report(result)["records"][0]["fields"]
    assert fields["openings"]["value"] is None
    assert fields["openings"]["reason"] == "missing_explicit_openings"
    assert fields["inner_diameter_m"]["value"] is None
    assert fields["inner_diameter_m"]["reason"] == "missing_explicit_title_unit"


def test_missing_ocr_and_ambiguous_decimal_remain_pending(tmp_path, monkeypatch):
    raw = dict(RAW)
    raw["pilot-dimensions"] = "2x 0,800"
    result, _, _, _, _ = _build(tmp_path, monkeypatch, raw=raw)
    fields = _report(result)["records"][0]["fields"]
    assert fields["inner_diameter_m"]["value"] is None
    assert fields["inner_diameter_m"]["reason"] == "ambiguous_decimal_or_missing_unit"

    monkeypatch.undo()
    second = tmp_path / "empty"
    second.mkdir()
    raw = {key: "" for key in RAW}
    result, _, _, _, _ = _build(second, monkeypatch, raw=raw)
    fields = _report(result)["records"][0]["fields"]
    assert fields["station"]["value"] is None
    assert fields["station"]["reason"] == "missing_station_evidence"
    assert fields["openings"]["value"] is None
    assert fields["openings"]["reason"] == "schedule_binding_station_missing"
    assert fields["inner_diameter_m"]["value"] is None
    assert fields["inner_diameter_m"]["reason"] == "schedule_binding_station_missing"


def test_decimal_comma_and_explicit_schedule_unit_are_normalized(tmp_path, monkeypatch):
    raw = dict(RAW)
    raw["pilot-title"] = "CỐNG TRÒN BTCT D800mm KM10+123,45"
    raw["pilot-dimensions"] = "2 x 800 mm"
    result, _, _, _, _ = _build(tmp_path, monkeypatch, raw=raw)
    fields = _report(result)["records"][0]["fields"]
    assert fields["station"]["value"] == "Km10+123.45"
    assert fields["inner_diameter_m"]["value"] == "0.8"
    assert "converted by 1000" in fields["inner_diameter_m"]["normalization_rule"]


def test_second_record_cannot_supply_first_record_dimensions(tmp_path, monkeypatch):
    regions = [*REGIONS, {
        "id": "pilot-02-dimensions", "record_id": "pilot-02", "page": 2,
        "kind": "openings_diameter", "bbox": [315, 198, 390, 220],
    }]
    raw = dict(RAW)
    raw["pilot-dimensions"] = ""
    raw["pilot-02-dimensions"] = "2x 0.80"
    result, _, _, _, _ = _build(tmp_path, monkeypatch, raw=raw, regions=regions)
    records = {record["record_id"]: record["fields"] for record in _report(result)["records"]}
    assert records["pilot-01"]["inner_diameter_m"]["value"] is None
    assert records["pilot-01"]["openings"]["value"] is None
    assert records["pilot-02"]["inner_diameter_m"]["value"] is None


def test_formula_like_ocr_text_is_written_as_a_literal(tmp_path, monkeypatch):
    raw = dict(RAW)
    raw["pilot-type"] = '=HYPERLINK("https://example.invalid","Tròn")'
    result, _, _, _, _ = _build(tmp_path, monkeypatch, raw=raw)
    book = openpyxl.load_workbook(result["xlsx_path"], data_only=False)
    try:
        ws = book["Bang_Chung"]
        raw_text = next(row[9] for row in ws.iter_rows(min_row=3) if row[1].value == "pilot-type")
        assert raw_text.value.startswith("=")
        assert raw_text.data_type == "s"
        assert all(cell.data_type != "f" for sheet in book.worksheets for cells in sheet.iter_rows() for cell in cells)
    finally:
        book.close()


def test_existing_targets_refuse_before_ocr_and_preserve_bytes(tmp_path, monkeypatch):
    from kcs_core import pipe_pdf

    _, workspace = _workspace(tmp_path, monkeypatch)
    pdf = _source(workspace)
    layout = _layout(workspace, pdf)
    xlsx = workspace / "out" / "existing.xlsx"
    xlsx.write_bytes(b"keep xlsx")
    evidence = workspace / "scratch" / "existing"
    evidence.mkdir()
    (evidence / "report.json").write_bytes(b"keep report")
    monkeypatch.setattr(pipe_pdf.ocrimg, "ocr_status", lambda: (_ for _ in ()).throw(AssertionError("OCR must not run")))
    with pytest.raises(pipe_pdf.PipePdfError, match="already exists"):
        pipe_pdf.build_pdf_draft(workspace=workspace, pdf=pdf, pages=[2, 3], layout=layout, xlsx=xlsx, evidence=evidence)
    assert xlsx.read_bytes() == b"keep xlsx"
    assert (evidence / "report.json").read_bytes() == b"keep report"

    fresh_xlsx = workspace / "out" / "fresh.xlsx"
    with pytest.raises(pipe_pdf.PipePdfError, match="evidence target already exists"):
        pipe_pdf.build_pdf_draft(workspace=workspace, pdf=pdf, pages=[2, 3], layout=layout, xlsx=fresh_xlsx, evidence=evidence)
    assert not fresh_xlsx.exists()
    assert (evidence / "report.json").read_bytes() == b"keep report"


def test_path_traversal_and_invalid_pages_fail_closed(tmp_path, monkeypatch):
    from kcs_core import pipe_pdf

    _, workspace = _workspace(tmp_path, monkeypatch)
    pdf = _source(workspace)
    layout = _layout(workspace, pdf)
    calls, current_layout = _patch_ocr(monkeypatch)
    current_layout["regions"] = REGIONS
    args = dict(workspace=workspace, pdf=pdf, pages=[2, 3], layout=layout,
                xlsx=workspace / "out" / "bad.xlsx", evidence=workspace / "scratch" / "bad")
    with pytest.raises(pipe_pdf.PipePdfError, match="escapes workspace"):
        pipe_pdf.build_pdf_draft(**{**args, "pdf": workspace.parent / "outside.pdf"})
    with pytest.raises(pipe_pdf.PipePdfError, match="escapes workspace"):
        pipe_pdf.build_pdf_draft(**{**args, "xlsx": workspace.parent / "outside.xlsx"})
    with pytest.raises(pipe_pdf.PipePdfError, match="escapes workspace"):
        pipe_pdf.build_pdf_draft(**{**args, "evidence": workspace.parent / "outside-evidence"})
    with pytest.raises(pipe_pdf.PipePdfError, match="escapes workspace"):
        pipe_pdf.build_pdf_draft(**{**args, "layout": workspace.parent / "outside.json"})
    with pytest.raises(pipe_pdf.PipePdfError, match="one-based page"):
        pipe_pdf.build_pdf_draft(**{**args, "pages": [0]})
    with pytest.raises(pipe_pdf.PipePdfError, match="between one and 4"):
        pipe_pdf.build_pdf_draft(**{**args, "pages": [1, 2, 3, 4, 5]})
    assert calls == []


def test_invalid_layout_hash_bbox_and_record_count_are_refused(tmp_path, monkeypatch):
    from kcs_core import pipe_pdf

    _, workspace = _workspace(tmp_path, monkeypatch)
    pdf = _source(workspace)
    cases = [
        ({"source_sha256": "0" * 64}, "source SHA-256 does not match"),
        ({"regions": [{**REGIONS[0], "bbox": [0, 0, float("inf"), 1]}]}, "finite coordinates"),
        ({"regions": [{**REGIONS[0], "id": REGIONS[1]["id"]}, REGIONS[1]]}, "duplicate region id"),
        ({"regions": [{**REGIONS[0], "bbox": [0, 0, 700, 500]}]}, "pixel budget"),
        ({"regions": [{**REGIONS[0], "record_id": "one"}, {**REGIONS[1], "record_id": "two"}, {**REGIONS[2], "record_id": "three"}]}, "at most 2 records"),
    ]
    for index, (updates, message) in enumerate(cases):
        layout = _layout(workspace, pdf, **updates)
        calls, current_layout = _patch_ocr(monkeypatch)
        current_layout["regions"] = json.loads(layout.read_text(encoding="utf-8"))["regions"]
        with pytest.raises(pipe_pdf.PipePdfError, match=message):
            pipe_pdf.build_pdf_draft(
                workspace=workspace, pdf=pdf, pages=[2, 3], layout=layout,
                xlsx=workspace / "out" / f"invalid-{index}.xlsx",
                evidence=workspace / "scratch" / f"invalid-{index}",
            )
        assert calls == []


def test_source_mutation_during_ocr_refuses_publication(tmp_path, monkeypatch):
    _, workspace = _workspace(tmp_path, monkeypatch)
    pdf = _source(workspace)

    def mutate_source(call_count):
        if call_count == 1:
            with pdf.open("ab") as stream:
                stream.write(b"changed during OCR")

    from kcs_core import pipe_pdf

    layout = _layout(workspace, pdf)
    calls, current_layout = _patch_ocr(monkeypatch, on_call=mutate_source)
    current_layout["regions"] = REGIONS
    with pytest.raises(pipe_pdf.PipePdfError, match="source changed during extraction"):
        pipe_pdf.build_pdf_draft(
            workspace=workspace, pdf=pdf, pages=[2, 3], layout=layout,
            xlsx=workspace / "out" / "mutation.xlsx", evidence=workspace / "scratch" / "mutation",
        )
    assert calls
    assert not (workspace / "out" / "mutation.xlsx").exists()
    assert not (workspace / "scratch" / "mutation").exists()


def test_cli_contract_uses_checkout_relative_paths_and_ascii_json(tmp_path, monkeypatch, capsys):
    from kcs_core import pipe_pdf

    repo, workspace = _workspace(tmp_path, monkeypatch)
    pdf = _source(workspace)
    layout = _layout(workspace, pdf)
    calls, current_layout = _patch_ocr(monkeypatch)
    current_layout["regions"] = REGIONS
    args = [
        "--workspace", str(workspace.relative_to(repo)),
        "--pdf", str(pdf.relative_to(repo)),
        "--pages", "2,3",
        "--layout", str(layout.relative_to(repo)),
        "--xlsx", str(workspace.relative_to(repo) / "out" / "cli.xlsx"),
        "--evidence", str(workspace.relative_to(repo) / "scratch" / "cli"),
    ]
    assert pipe_pdf.main(args) == 2
    output = capsys.readouterr().out
    assert output.isascii() and json.loads(output)["status"] == "paused"
    assert len(calls) == 4
    assert pipe_pdf.main([]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "error"
