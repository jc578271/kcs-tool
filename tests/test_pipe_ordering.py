"""Synthetic, unapproved reference-workbook coverage for pipe ordering."""

import json
from decimal import Decimal
from pathlib import Path

import openpyxl
import pymupdf
import pytest

from kcs_core import ops, workspace as workspace_paths
from kcs_core.pipe_ordering import PROFILE_ID
from kcs_core.run import sha256_file


HEADERS = [
    "STT", "Lý trình", "Tuyến", "Số cửa", "D trong (m)", "t (m)", "L (m)",
    "Đốt thiết kế", "Bù đốt", "Đốt mua", "K1", "Móng K2 TK (cái)", "Bù trừ K2>=10 (cái)", "K2 mua",
    "Gối mua", "Gioăng", "C16 móng", "C16 đầu", "C16 tổng", "C10", "Đá",
    "Bitum", "Đoạn", "Căn cứ", "Ghi chú",
]


def _row(**updates):
    row = [1, "Km1+000", "Tuyến chính", 2, 2, 0.1, 50, 12, -2, 10, 4, 20, -2, 18,
           22, "=J6", 4.25, 32, 36.25, 35.85, 25.3, 690.00, "C1", "sample basis",
           '=HYPERLINK("https://example.invalid","unsafe")']
    aliases = {"H": "Đốt thiết kế", "K": "K1", "K2": "Móng K2 TK (cái)",
               "K2 >= 10": "Móng K2 TK (cái)"}
    for col, value in updates.items():
        row[HEADERS.index(aliases.get(col, col))] = value
    return row


def _sources(workspace: Path, rows=None, claims=True):
    workspace.mkdir(parents=True, exist_ok=True)
    reference = workspace / "reference.xlsx"
    pdf = workspace / "source.pdf"
    book = openpyxl.Workbook()
    detail = book.active
    detail.title = "Chi_Tiet_Cong"
    detail["A1"] = "BẢNG KÊ 2 CỐNG TRÒN"
    detail["H4"] = "II. CẤU KIỆN ĐÚC SẴN (L>=50m; K2>=20)"
    detail.append([])
    detail.append([])
    detail.append([])
    for col, value in enumerate(HEADERS, 1):
        detail.cell(5, col, value)
    for index, row in enumerate(rows or [_row()], 6):
        for col, value in enumerate(row, 1):
            detail.cell(index, col, value)
    if claims:
        source_map = book.create_sheet("Nguon_Boc_Tach_1_Cong")
        for col, value in enumerate(
            ["STT", "Lý trình", "Tuyến", "Số cửa", "Chiều dài", "Trang PDF", "Tên bản vẽ",
             "Trích kích thước", "Căn cứ kết cấu"], 1
        ):
            source_map.cell(4, col, value)
        source_map.append([1, "Km1+000", "Tuyến chính", 2, 50, 1, "Drawing 1", "D=2.0", "head basis"])
        source_map.append([9, "Km9+999", "Unknown", 1, 10, 5, "Unmatched", "claim", "claim"])
    book.save(reference)
    book.close()
    doc = pymupdf.open()
    doc.new_page()
    doc.save(pdf)
    doc.close()
    return reference, pdf


def _workspace(tmp_path, monkeypatch):
    repo = tmp_path / "checkout"
    workspace = repo / "workspaces" / "A" / "domain" / "subdomain"
    workspace.mkdir(parents=True)
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    return repo, workspace


def _run(workspace, reference, pdf, output="out/draft.xlsx", profile=PROFILE_ID):
    return ops.op_pipe_ordering(
        str(reference.relative_to(workspace)),
        str(pdf.relative_to(workspace)),
        output,
        root=str(workspace),
        profile=profile,
    )


def test_reference_import_calculates_and_exports_unapproved_draft(tmp_path, monkeypatch):
    repo, workspace = _workspace(tmp_path, monkeypatch)
    imported = _row(**{"L (m)": "=25+25"})
    imported[12] = "=IF(L6>=20,-2,IF(L6>=8,-1,0))"
    reference, pdf = _sources(workspace, [imported])
    before = (sha256_file(reference), sha256_file(pdf))

    result = _run(workspace, reference, pdf)

    assert set(result) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert result["status"] == "paused", result
    assert result["errors"] == []
    output = Path(result["artifacts"][0])
    assert output == workspace / "out" / "draft.xlsx"
    assert output.is_file()
    assert (sha256_file(reference), sha256_file(pdf)) == before
    assert result["data"]["included"] == []
    assert result["data"]["approved_totals"] is None
    assert result["data"]["valid_rows"] == 1
    assert result["data"]["step_evidence"]

    book = openpyxl.load_workbook(output, read_only=False, data_only=False)
    try:
        assert book.sheetnames == [
            "Chi_Tiet_Cong", "Tuyen_Chinh", "Duong_Gom", "Sieu_Cao",
            "Dien_Giai_Cong_Thuc", "Can_Cu_Ky_Thuat_PDF", "Nguon_Boc_Tach", "Doi_Soat",
        ]
        detail = book["Chi_Tiet_Cong"]
        assert detail.max_column == 25
        assert detail.freeze_panes == "G6"
        assert "DRAFT" in detail["A1"].value and "KHÔNG" in detail["A1"].value
        assert detail["G6"].value == 50
        assert detail["H6"].value == 12 and detail["K6"].value == 4 and detail["L6"].value == 20
        assert detail["I6"].value == -2 and detail["J6"].value == 10
        assert detail["M6"].value == -2 and detail["N6"].value == 18 and detail["O6"].value == 22
        assert detail["P6"].value is None
        assert Decimal(str(detail["Q6"].value)) == Decimal("4.25")
        assert Decimal(str(detail["S6"].value)) == Decimal("36.25")
        assert detail["Y6"].data_type == "s"
        assert detail["Y6"].value.startswith("=HYPERLINK")
        assert book["Tuyen_Chinh"].max_row > 2
        assert book["Doi_Soat"].max_row > 5
        audit_rows = list(book["Doi_Soat"].values)
        title_issue = next(row for row in audit_rows if row[0] == "title_count")
        assert "numeric title claim=2" in title_issue[3] and "imported rows=1" in title_issue[3]
        k2_issue = next(row for row in audit_rows if row[0] == "K2 threshold")
        assert "H4" in k2_issue[2] and "M5" in k2_issue[2]
        assert "K2>=20" in k2_issue[3] and "K2>=10" in k2_issue[3] and ">=8" in k2_issue[3]
        claims = book["Nguon_Boc_Tach"]
        assert claims.max_row >= 3
        assert any(claims.cell(row, 2).value == "Nguon_Boc_Tach_1_Cong" for row in range(2, claims.max_row + 1))
    finally:
        book.close()


def test_missing_counts_unknown_route_and_unsafe_formula_stay_excluded(tmp_path, monkeypatch):
    _, workspace = _workspace(tmp_path, monkeypatch)
    invalid = _row(**{"Tuyến": "Tuyến chưa biết", "K2": None, "D trong (m)": "=SUM(1,2)"})
    reference, pdf = _sources(workspace, [invalid])

    result = _run(workspace, reference, pdf)

    assert result["status"] == "paused", result
    assert result["data"]["valid_rows"] == 0
    assert result["data"]["included"] == []
    assert result["data"]["approved_totals"] is None
    assert result["data"]["preview"] == {"Tuyến chính": {}, "Đường gom": {}, "Siêu cao": {}}
    book = openpyxl.load_workbook(result["artifacts"][0], read_only=True, data_only=False)
    try:
        detail = book["Chi_Tiet_Cong"]
        assert detail.max_row == 7
        assert detail["C6"].value == "UNKNOWN / PENDING"
        assert detail["B7"].value == "DRAFT PREVIEW TOTAL"
        assert detail["E6"].value == "=SUM(1,2)"
        assert detail["E6"].data_type == "s"
    finally:
        book.close()


def test_profile_optional_unknown_and_target_publication_guards(tmp_path, monkeypatch):
    _, workspace = _workspace(tmp_path, monkeypatch)
    reference, pdf = _sources(workspace, [_row(**{"H": 0})], claims=False)

    no_profile = _run(workspace, reference, pdf, "out/no-profile.xlsx", profile=None)
    assert no_profile["status"] == "paused", no_profile
    assert no_profile["data"]["approved_totals"] is None
    unknown = _run(workspace, reference, pdf, "out/unknown.xlsx", profile="invented")
    assert unknown["status"] == "error"
    assert not (workspace / "out" / "unknown.xlsx").exists()

    existing = workspace / "out" / "occupied.xlsx"
    existing.parent.mkdir(parents=True, exist_ok=True)
    existing.write_bytes(b"keep")
    occupied = _run(workspace, reference, pdf, "out/occupied.xlsx")
    assert occupied["status"] == "error"
    assert existing.read_bytes() == b"keep"
    outside = workspace.parent / "outside.xlsx"
    escaped = ops.op_pipe_ordering(str(reference), str(pdf), str(outside), root=str(workspace), profile=PROFILE_ID)
    assert escaped["status"] == "error"
    assert not outside.exists()


def test_literal_formula_and_procurement_boundaries(tmp_path, monkeypatch):
    _, workspace = _workspace(tmp_path, monkeypatch)
    rows = [
        _row(**{"STT": 1, "Lý trình": "Km1+001", "L (m)": 49.99, "K2 >= 10": 7}),
        _row(**{"STT": 2, "Lý trình": "Km1+002", "L (m)": 50, "K2 >= 10": 8}),
        _row(**{"STT": 3, "Lý trình": "Km1+003", "L (m)": 50, "K2 >= 10": 19}),
        _row(**{"STT": 4, "Lý trình": "Km1+004", "L (m)": 50, "K2 >= 10": 20}),
    ]
    rows[0][6] = "=13.25+12.75"
    rows[0][3] = "=1+1"
    reference, pdf = _sources(workspace, rows, claims=False)
    result = _run(workspace, reference, pdf)
    assert result["status"] == "paused", result

    book = openpyxl.load_workbook(result["artifacts"][0], read_only=True, data_only=True)
    try:
        detail = book["Chi_Tiet_Cong"]
        assert [detail.cell(row, 4).value for row in range(6, 10)] == [2, 2, 2, 2]
        assert [detail.cell(row, 9).value for row in range(6, 10)] == [0, -2, -2, -2]
        assert [detail.cell(row, 13).value for row in range(6, 10)] == [0, -1, -1, -2]
        assert [detail.cell(row, 14).value for row in range(6, 10)] == [7, 7, 18, 18]
        assert [detail.cell(row, 10).value for row in range(6, 10)] == [12, 10, 10, 10]
        assert result["data"]["profile_version"] == "1"
    finally:
        book.close()


@pytest.mark.anyio
async def test_cli_mcp_ordering_parity(tmp_path, monkeypatch, capsys):
    from kcs_cli.main import main
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    _, workspace = _workspace(tmp_path, monkeypatch)
    reference, pdf = _sources(workspace, [_row()], claims=True)
    cli_code = main([
        "--workspace", str(workspace), "pipe", "--order-from-reference",
        "--reference", str(reference), "--source", str(pdf),
        "--xlsx", "out/cli.xlsx", "--profile", PROFILE_ID,
    ])
    cli_output = capsys.readouterr().out
    assert cli_code == 2
    assert "paused" in cli_output

    async with create_connected_server_and_client_session(kcs_server) as session:
        response = await session.call_tool(
            "pipe_ordering",
            {"reference": str(reference), "source": str(pdf), "xlsx": "out/mcp.xlsx",
             "root": str(workspace), "profile": PROFILE_ID},
        )
    mcp_result = json.loads(response.content[0].text)
    assert mcp_result["status"] == "paused", mcp_result
    assert mcp_result["data"]["approved_totals"] is None
    assert mcp_result["artifacts"] == [str(workspace / "out" / "mcp.xlsx")]

    cli_book = openpyxl.load_workbook(workspace / "out" / "cli.xlsx", read_only=True, data_only=False)
    mcp_book = openpyxl.load_workbook(workspace / "out" / "mcp.xlsx", read_only=True, data_only=False)
    try:
        assert cli_book.sheetnames == mcp_book.sheetnames
        for name in cli_book.sheetnames:
            left, right = cli_book[name], mcp_book[name]
            assert (left.max_row, left.max_column) == (right.max_row, right.max_column)
            assert list(left.values) == list(right.values)
    finally:
        cli_book.close()
        mcp_book.close()

    missing = main([
        "pipe", "--order-from-reference", "--reference", str(reference),
        "--source", str(pdf), "--xlsx", "out/missing-root.xlsx", "--profile", PROFILE_ID,
    ])
    assert missing == 1
    assert not (workspace / "out" / "missing-root.xlsx").exists()


@pytest.mark.parametrize("route, valid", [("Đường gom", True), (None, False)])
def test_vietnamese_route_and_missing_route_are_safe(tmp_path, monkeypatch, route, valid):
    _, workspace = _workspace(tmp_path, monkeypatch)
    reference, pdf = _sources(workspace, [_row(**{"Tuyến": route})], claims=False)

    result = _run(workspace, reference, pdf)

    assert result["status"] == "paused", result
    assert result["data"]["valid_rows"] == int(valid)
    book = openpyxl.load_workbook(result["artifacts"][0], read_only=True, data_only=True)
    try:
        detail = book["Chi_Tiet_Cong"]
        assert detail["C6"].value == ("Đường gom" if valid else "UNKNOWN / PENDING")
    finally:
        book.close()


def test_profileless_import_preserves_source_procurement_values(tmp_path, monkeypatch):
    _, workspace = _workspace(tmp_path, monkeypatch)
    imported = _row(**{
        "Bù đốt": 7, "Đốt mua": 91, "Bù trừ K2>=10 (cái)": 6,
        "K2 mua": 92, "Gối mua": 93,
    })
    reference, pdf = _sources(workspace, [imported], claims=False)

    result = _run(workspace, reference, pdf, "out/no-profile-preserved.xlsx", profile=None)

    assert result["status"] == "paused", result
    assert result["data"]["preview"]["Tuyến chính"].get("J") is None
    assert next(step for step in result["data"]["step_evidence"] if step["field"] == "J")["candidate"] is None
    book = openpyxl.load_workbook(result["artifacts"][0], read_only=True, data_only=False)
    try:
        detail = book["Chi_Tiet_Cong"]
        assert [detail.cell(6, col).value for col in (9, 10, 13, 14, 15)] == ["7", "91", "6", "92", "93"]
    finally:
        book.close()


@pytest.mark.parametrize("value", ["Trang 1", "Trang 1–3", "trang: 2-3"])
def test_vietnamese_page_claim_prefix_is_parsed(value):
    from kcs_core.pipe_ordering import _page_claim_in_range

    assert _page_claim_in_range(value, 3)


def test_route_and_main_summaries_include_dynamic_design_procurement_totals(tmp_path, monkeypatch):
    _, workspace = _workspace(tmp_path, monkeypatch)
    first = _row(**{"Lý trình": "Km1+001"})
    second = _row(**{
        "STT": 2, "Lý trình": "Km2+000", "Tuyến": "Đường gom", "Số cửa": 1,
        "D trong (m)": 1.25, "L (m)": 20, "Đốt thiết kế": 5, "Bù đốt": 0,
        "Đốt mua": 5, "K1": 1, "Móng K2 TK (cái)": 7,
        "Bù trừ K2>=10 (cái)": 0, "K2 mua": 7, "Gối mua": 8,
        "C16 móng": 2, "C16 đầu": 3, "C16 tổng": 5, "C10": 4, "Đá": 6, "Bitum": 7,
    })
    reference, pdf = _sources(workspace, [first, second], claims=False)

    result = _run(workspace, reference, pdf)

    assert result["status"] == "paused", result
    route_book = openpyxl.load_workbook(result["artifacts"][0], read_only=True, data_only=True)
    try:
        route = route_book["Tuyen_Chinh"]
        headers = next(route.iter_rows(min_row=2, max_row=2, values_only=True))
        total = next(row for row in route.iter_rows(min_row=3, values_only=True) if row[1] == "DRAFT PREVIEW TOTAL")
        by_name = dict(zip(headers, total))
        assert total[0] == "Rows: 1 valid / 1 imported"
        assert by_name["Segments design"] == 12
        assert by_name["Segment adjustment"] == -2
        assert by_name["Segments purchased"] == 10
        assert by_name["K2 design"] == 20
        assert by_name["K2 adjustment"] == -2
        assert by_name["K2 purchased"] == 18
        assert by_name["Supports purchased"] == 22

        detail = route_book["Chi_Tiet_Cong"]
        main_total = detail[8]
        assert main_total[0].value == "Rows: 2 valid / 2 imported"
        assert main_total[1].value == "DRAFT PREVIEW TOTAL"
        assert main_total[3].value == 3
        assert main_total[7].value == 17
        assert main_total[9].value == 15
        assert main_total[10].value == 5
        assert main_total[11].value == 27
        assert main_total[12].value == -2
        assert main_total[13].value == 25
        assert main_total[14].value == 30
    finally:
        route_book.close()


@pytest.mark.parametrize("value", ["needs review", -2])
def test_bad_manual_foundation_is_pending_not_replaced_by_profile_rate(tmp_path, monkeypatch, value):
    _, workspace = _workspace(tmp_path, monkeypatch)
    reference, pdf = _sources(workspace, [_row(**{"C16 móng": value})], claims=False)

    result = _run(workspace, reference, pdf)

    assert result["status"] == "paused", result
    data = result["data"]
    assert any(item.get("kind") == "invalid_manual_foundation_override" for item in data["reconciliation"])
    q_step = next(step for step in data["step_evidence"] if step["field"] == "Q")
    assert q_step["candidate"] is None
    assert q_step["source_value"] == str(value)
    assert q_step["reason"] == "invalid manual foundation override; profile rate not substituted"
    assert next(item for item in data["field_provenance"] if item["field"] == "Q")["candidate"] is None
    book = openpyxl.load_workbook(result["artifacts"][0], read_only=True, data_only=False)
    try:
        detail = book["Chi_Tiet_Cong"]
        assert detail["Q6"].value is None and detail["S6"].value is None
        audit_rows = list(book["Doi_Soat"].values)
        issue = next(row for row in audit_rows if row[0] == "row"
                     and json.loads(row[3]).get("kind") == "invalid_manual_foundation_override")
        assert "Chi_Tiet_Cong!Q6" in issue[2]
        assert str(value) in issue[3]
    finally:
        book.close()


def test_source_evidence_audit_and_calculation_steps_keep_locators_and_details(tmp_path, monkeypatch):
    _, workspace = _workspace(tmp_path, monkeypatch)
    reference, pdf = _sources(workspace, [_row()], claims=True)
    source_book = openpyxl.load_workbook(reference)
    explanation = source_book.create_sheet("Dien_Giai_Cong_Thuc")
    explanation["B2"] = "Legacy narrative total"
    technical = source_book.create_sheet("Can_Cu_Ky_Thuat_PDF")
    technical["C3"] = "Claimed dimension basis"
    source_book["Nguon_Boc_Tach_1_Cong"]["F5"] = "Trang 1–1"
    source_book.save(reference)
    source_book.close()

    result = _run(workspace, reference, pdf)

    assert result["status"] == "paused", result
    data = result["data"]
    evidence = data["reference_evidence"]
    assert any(item["locator"] == {"sheet": "Dien_Giai_Cong_Thuc", "address": "B2"}
               and item["status"] == "UNCONFIRMED — imported reference-sheet evidence"
               for item in evidence)
    assert any(item["locator"] == {"sheet": "Can_Cu_Ky_Thuat_PDF", "address": "C3"}
               for item in evidence)
    required_step_keys = {
        "operands", "rate", "rates", "profile_rates", "rounding", "branch", "locator", "source_formula",
        "source_value", "source_cache", "source_operands", "candidate", "reason",
    }
    assert {step["field"] for step in data["step_evidence"]} >= set("HIJKLMNOQRSTUV")
    assert all(required_step_keys <= set(step) for step in data["step_evidence"])

    book = openpyxl.load_workbook(result["artifacts"][0], read_only=True, data_only=False)
    try:
        audit_rows = list(book["Doi_Soat"].values)
        narrative = next(row for row in audit_rows if row[0] == "reference_sheet_evidence"
                         and "Dien_Giai_Cong_Thuc!B2" in row[2])
        assert "Legacy narrative total" in narrative[3]
        claim_rows = list(book["Nguon_Boc_Tach"].values)
        assert "Input cell locators A:I" in claim_rows[0]
        assert any("Nguon_Boc_Tach_1_Cong" in str(row) and "F5" in str(row) for row in claim_rows[1:])
        page_claim = next(row for row in claim_rows[1:] if row[8] == "Trang 1–1")
        assert page_claim[14] is True
        manual = next(row for row in audit_rows if row[0] == "row"
                      and json.loads(row[3]).get("kind") == "manual_foundation_override")
        assert json.loads(manual[3])["basis"] == "sample basis"
    finally:
        book.close()
