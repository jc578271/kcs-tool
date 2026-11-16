"""Synthetic end-to-end coverage for whole-document round-culvert takeoff."""

import json
from types import SimpleNamespace

import openpyxl
import pymupdf

from kcs_cli.main import main
from kcs_core import workspace as workspace_paths
from kcs_core.run import sha256_file


def _rotated_pdf(path):
    document = pymupdf.open()
    page = document.new_page(width=500, height=700)
    page.set_rotation(270)
    document.save(path)
    document.close()
    return path


def _ocr_result(page, *, scale=240 / 72):
    """Coordinate-bearing tokens in page-view points, converted to rendered px."""
    rows = [
        ("KHỐI LƯỢNG CHI TIẾT CỐNG TRÒN 2D1.20M - KM10+123.45 - TUYẾN CHÍNH", (25, 35, 675, 48)),
        ("DK=1.2M; DAY=10CM; CHIEU DAI 1 DOT=1M", (25, 100, 340, 112)),
        ("MỖI CỬA CỐNG", (25, 125, 170, 135)),
        ("CHIỀU DÀI ỐNG CỐNG", (25, 150, 170, 160)),
        ("=3*1", (200, 150, 240, 160)),
        ("HẠNG MỤC", (25, 190, 110, 200)),
        ("ĐƠN VỊ", (120, 190, 150, 200)),
        ("CÔNG THỨC", (200, 190, 270, 200)),
        ("KHỐI LƯỢNG", (450, 190, 530, 200)),
        ("BÊ TÔNG C20", (25, 220, 110, 230)),
        ("M3", (120, 220, 140, 230)),
        ("=3*0.25", (200, 220, 270, 230)),
        ("0.75", (470, 220, 500, 230)),
    ]
    boxes = []
    for _, (x0, y0, x1, y1) in rows:
        boxes.append([
            [x0 * scale, y0 * scale], [x1 * scale, y0 * scale],
            [x1 * scale, y1 * scale], [x0 * scale, y1 * scale],
        ])
    return SimpleNamespace(
        txts=[text for text, _ in rows], boxes=boxes, scores=[0.99] * len(rows)
    )


def test_public_cli_extracts_spatial_detail_and_material_into_draft(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "checkout"
    workspace = repo / "workspaces" / "job" / "cong_tron"
    (workspace / "out").mkdir(parents=True)
    (workspace / "scratch" / "quick").mkdir(parents=True)
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    source = _rotated_pdf(workspace / "source.pdf")

    from kcs_core import pipe_document

    class FakeEngine:
        def __call__(self, image):
            assert image.shape[0] > 0 and image.shape[1] > 0
            return _ocr_result(image)

    monkeypatch.setattr(
        pipe_document,
        "_create_engine",
        lambda: (
            FakeEngine(),
            {
                "engine": "synthetic OCR boundary",
                "version": "test",
                "models": {},
                "providers": {"det": ["CPUExecutionProvider"], "cls": ["CPUExecutionProvider"], "rec": ["CPUExecutionProvider"]},
            },
        ),
    )

    workbook_path = workspace / "out" / "draft.xlsx"
    evidence_path = workspace / "scratch" / "quick" / "run"
    before = sha256_file(source)
    # Preserve the legacy parser's synthetic regression without exposing it as
    # the public engineering takeoff route. AGY image proposals have their own tracer.
    from kcs_core.pipe_takeoff import build_document_draft

    build_document_draft(
        workspace=workspace, pdf=source, xlsx=workbook_path,
        evidence=evidence_path, cache=workspace / "scratch" / "quick" / "cache",
    )
    assert sha256_file(source) == before
    assert workbook_path.is_file()
    run = json.loads((evidence_path / "run.json").read_text(encoding="utf-8"))
    assert run["source_sha256"] == before
    assert run["coverage"]["total_pages"] == run["coverage"]["inventoried_pages"] == 1
    assert run["instances"][0]["fields"]["inner_diameter_m"]["value"] == "1.2"
    assert run["instances"][0]["fields"]["wall_thickness_m"]["value"] == "0.1"
    assert run["instances"][0]["fields"]["segment_length_m"]["value"] == "1"
    assert run["instances"][0]["fields"]["design_segment_count"]["value"] == "3"
    row = run["material_rows"][0]
    assert row["component"] == "BÊ TÔNG C20"
    assert row["reported_quantity"] == "0.75"
    assert row["unit"] == "M3"
    assert run["instances"][0]["preview"]["annulus_m3"] is not None
    evidence = json.loads((evidence_path / "evidence.json").read_text(encoding="utf-8"))
    assert any(item["field"] == "wall_thickness_m" for item in evidence["fields"])
    assert evidence["fields"] and all(item["bbox_view"] for item in evidence["fields"])

    book = openpyxl.load_workbook(workbook_path, data_only=False)
    try:
        assert book.sheetnames == [
            "Tong_Quan", "Danh_Muc_Trang", "Chi_Tiet_Cong", "Cau_Kien",
            "Vat_Lieu_Thiet_Ke", "Bang_Chung", "Chua_Xac_Nhan", "Tong_Hop_Du_Kien",
        ]
        details = book["Chi_Tiet_Cong"]
        assert any(cell.value == "1.2" for row in details.iter_rows() for cell in row)
        materials = book["Vat_Lieu_Thiet_Ke"]
        assert any(cell.value == "0.75" for row in materials.iter_rows() for cell in row)
        assert all(cell.data_type != "f" for sheet in book for row in sheet.iter_rows() for cell in row)
        assert any("DRAFT" in str(cell.value) for cell in book["Tong_Quan"][1])
    finally:
        book.close()
    assert run["confirmed"] is False
    code = main([
        "--workspace", str(workspace), "pipe", "--extract-pdf",
        "--source", "source.pdf", "--xlsx", "out/disabled.xlsx",
        "--evidence", "scratch/quick/disabled", "--cache", "scratch/quick/cache",
    ])
    assert code == 1
    assert "OCR-only engineering takeoff is disabled" in capsys.readouterr().err
    assert not (workspace / "out" / "disabled.xlsx").exists()


def test_material_rows_use_separate_header_anchored_panels_and_final_columns():
    from kcs_core.pipe_document import _material_rows

    rows = [
        ("HẠNG MỤC", 60, 80, 115, 92), ("ĐƠN VỊ", 160, 80, 205, 92),
        ("CÔNG THỨC DIỄN GIẢI", 225, 80, 325, 92), ("H. LƯU", 330, 80, 355, 92),
        ("T. LƯU", 360, 80, 385, 92), ("KHỐI LƯỢNG BƯỚC TKKT", 390, 80, 465, 92),
        ("HẠNG MỤC", 500, 80, 555, 92), ("ĐƠN VỊ", 600, 80, 645, 92),
        ("CÔNG THỨC DIỄN GIẢI", 660, 80, 760, 92), ("H. LƯU", 765, 80, 785, 92),
        ("H. LƯU", 800, 80, 820, 92), ("T. LƯU", 835, 80, 855, 92),
        ("KHỐI LƯỢNG BƯỚC TKKT", 870, 80, 945, 92),
        ("BÊ TÔNG C20", 60, 110, 150, 122), ("M3", 160, 110, 180, 122),
        ("=2*0.25", 225, 110, 280, 122), ("0.25", 330, 110, 350, 122),
        ("–", 360, 110, 380, 122), ("0.50", 400, 110, 425, 122),
        ("ĐÁ DĂM ĐỆM", 500, 110, 580, 122), ("M3", 600, 110, 620, 122),
        ("=2*1", 660, 110, 700, 122), ("1.00", 800, 110, 825, 122),
        ("–", 835, 110, 855, 122), ("2.00", 880, 110, 905, 122),
    ]
    tokens = [
        {"token_id": f"t{index}", "text": text,
         "bbox_view": [str(x0), str(y0), str(x1), str(y1)],
         "bbox_source_unrotated_mediabox": [str(x0), str(y0), str(x1), str(y1)],
         "polygon_view": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]}
        for index, (text, x0, y0, x1, y1) in enumerate(rows)
    ]
    parsed = _material_rows({
        "page": 1, "tokens": tokens,
        "geometry": {"view_rect": ["0", "0", "1000", "600"]},
    })

    assert [(row["panel"], row["component"], row["reported_quantity"]) for row in parsed] == [
        (1, "BÊ TÔNG C20", "0.5"), (2, "ĐÁ DĂM ĐỆM", "2"),
    ]
    assert parsed[0]["quantity_cells"].get("HL"), parsed
    assert parsed[0]["quantity_cells"]["HL"][0]["value"] == "0.25"
    assert parsed[0]["quantity_cells"]["TL"][0]["state"] == "printed_dash"
    assert parsed[1]["quantity_cells"]["HL"][0]["value"] == "1"
    assert parsed[1]["quantity_cells"]["TL"][0]["state"] == "printed_dash"


def test_extract_pdf_is_a_public_pipe_action():
    from kcs_cli.main import build_parser

    parser = build_parser()
    pipe = parser._subparsers._group_actions[0].choices["pipe"]
    flags = {option for action in pipe._actions for option in action.option_strings}
    assert "--extract-pdf" in flags
    args = parser.parse_args([
        "--workspace", "workspaces/job/cong_tron", "pipe", "--extract-pdf",
        "--source", "drawing.pdf", "--xlsx", "out/draft.xlsx",
        "--evidence", "scratch/evidence", "--cache", "scratch/cache",
    ])
    assert args.extract_pdf is True
    assert args.func.__name__ == "_cmd_pipe"


def test_source_headings_separate_covers_schedules_and_ditch_appendix(tmp_path, monkeypatch):
    from kcs_core import pipe_document

    document = pymupdf.open()
    for index in range(7):
        document.new_page(width=500 + index * 20, height=700)
    source = tmp_path / "synthetic-sections.pdf"
    document.save(source)
    document.close()

    def result(rows, image):
        scale = 240 / 72
        texts, boxes = [], []
        for text, (x0, y0, x1, y1) in rows:
            texts.append(text)
            boxes.append([
                [x0 * scale, y0 * scale], [x1 * scale, y0 * scale],
                [x1 * scale, y1 * scale], [x0 * scale, y1 * scale],
            ])
        return SimpleNamespace(txts=texts, boxes=boxes, scores=[0.99] * len(texts))

    pages = {
        500: [("CỐNG TRÒN BTCT TUYẾN CHÍNH", (150, 320, 350, 335))],
        520: [
            ("BẢNG THỐNG KÊ CỐNG NGANG", (100, 50, 300, 62)),
            ("LÝ TRÌNH", (100, 100, 150, 112)),
            ("KÍCH THƯỚC", (180, 100, 240, 112)),
            ("Km10+100", (100, 150, 150, 162)), ("Tròn", (155, 150, 185, 162)),
            ("1 x 1.20", (190, 150, 240, 162)),
            ("Km10+200", (100, 175, 150, 187)), ("Tròn", (155, 175, 185, 187)),
            ("1 x 1.00", (190, 175, 240, 187)),
        ],
        540: [("CỐNG TRÒN BTCT D1.20M KM10+100", (120, 320, 380, 335))],
        560: [("KHỐI LƯỢNG CHI TIẾT CỐNG TRÒN D1.20M KM10+100 - ĐƯỜNG GOM", (80, 45, 420, 58))],
        580: [("KHỐI LƯỢNG CHI TIẾT CỐNG TRÒN D1.20M KM10+100 - TUYẾN CHÍNH", (80, 45, 420, 58))],
        600: [("RÃNH GIỮA - RÃNH CHÂN - CÁI MƯƠNG", (130, 320, 430, 335))],
        620: [
            ("TRẮC DỌC RÃNH CHÂN", (80, 45, 260, 58)),
            ("CỐNG TRÒN BTCT D1.00M KM10+500", (80, 100, 340, 112)),
        ],
    }

    class FakeEngine:
        def __call__(self, image):
            page_width = round(image.shape[1] * 72 / 240)
            return result(pages[page_width], image)

    monkeypatch.setattr(
        pipe_document,
        "_create_engine",
        lambda: (FakeEngine(), {
            "engine": "synthetic OCR boundary", "version": "test", "models": {},
            "providers": {"det": ["CPUExecutionProvider"], "cls": ["CPUExecutionProvider"], "rec": ["CPUExecutionProvider"]},
        }),
    )
    extraction = pipe_document.extract_document(source, tmp_path / "cache", tmp_path / "evidence")

    assert [page["class"] for page in extraction["pages"]] == [
        "section_divider", "schedule", "round_culvert_cover", "round_culvert_detail",
        "round_culvert_detail", "section_divider", "ditch_appendix",
    ]
    assert len(extraction["schedule_rows"]) == 2
    assert len(extraction["instances"]) == 2
    assert {(item["station"], item["route"]) for item in extraction["instances"]} == {
        ("Km10+100", "branch"), ("Km10+100", "main"),
    }
    matched = next(row for row in extraction["schedule_rows"] if row["station"] == "Km10+100")
    assert matched["status"] == "matched"
    assert next(row for row in extraction["schedule_rows"] if row["station"] == "Km10+200")["status"] == "schedule_only"
    assert extraction["pages"][-1]["station"] is None
