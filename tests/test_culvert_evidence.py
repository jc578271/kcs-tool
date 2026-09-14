"""Phase 09 Wave 0: named culvert evidence tests (ING-07, PDF-02..06, ING-08,
MAP-05, MAP-06).

Every import of kcs_core.culvert and of the later op_culvert_* ops lives
inside a test body so collection succeeds while those modules/ops are still
unwritten (Nyquist Wave 0, same style as tests/test_pdf_calibration.py). The
eight tracer tests (ing07 x2, map05 x3, map06 x3) go green in 09-01 Task 2;
the PDF-02/03/05/06/ING-08 bodies stay RED until their later plans own them.
Fixtures are in-test pymupdf PDFs and openpyxl workbooks; live templates/
files are never expected answers (D-16).
"""

import json
import zipfile
from decimal import Decimal
from pathlib import Path

from kcs_core.run import sha256_file, start_run

RECT = (70, 380, 260, 520)
GRID_RECT = (90, 380, 410, 470)
RV = "Tran Thi Lan"


# ---------------------------------------------------------------------------
# in-test fixtures (never read templates/ as answers, D-16)
# ---------------------------------------------------------------------------


def _plain_pdf(path: Path, text: str | None = "KM122+000") -> Path:
    """One vector page (one line) plus one ASCII word, rotation 0."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    shape = page.new_shape()
    shape.draw_line(pymupdf.Point(100, 500), pymupdf.Point(200, 500))
    shape.finish(color=(0, 0, 0), width=1)
    shape.commit()
    if text:
        page.insert_text((80, 395), text, fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _cid_fffd_pdf(path: Path, cids: str = "FFFDFFFD", tx: int = 80, ty: int = 100) -> Path:
    """A real vector page whose word text IS U+FFFD: an Adobe-Identity Type0
    font maps each CID straight to its code point, so CID FFFD extracts as the
    replacement char — the unmapped-CID shape the D-04 ask exists for. Written
    as raw PDF bytes because no insertion API (built-in or fontfile) emits
    U+FFFD. Word lands at bbox (80, 486, 92, 497), inside RECT."""
    content = ("BT /F1 10 Tf %d %d Td <%s> Tj ET" % (tx, ty, cids)).encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] /Resources "
        b"<< /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type0 /BaseFont /Helvetica /Encoding "
        b"/Identity-H /DescendantFonts [6 0 R] >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n"
        + content + b"\nendstream",
        b"<< /Type /Font /Subtype /CIDFontType0 /BaseFont /Helvetica "
        b"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
        b"/FontDescriptor 7 0 R /DW 600 >>",
        b"<< /Type /FontDescriptor /FontName /Helvetica /Flags 4 "
        b"/FontBBox [0 -200 1000 900] /ItalicAngle 0 /Ascent 900 /Descent -200 "
        b"/CapHeight 700 /StemV 80 >>",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(buf))
        buf += str(i).encode() + b" 0 obj\n" + o + b"\nendobj\n"
    xref_at = len(buf)
    buf += b"xref\n0 " + str(len(objs) + 1).encode() + b"\n0000000000 65535 f \n"
    for o in offs:
        buf += ("%010d 00000 n \n" % o).encode()
    buf += (
        b"trailer\n<< /Size " + str(len(objs) + 1).encode() + b" /Root 1 0 R >>\n"
        b"startxref\n" + str(xref_at).encode() + b"\n%%EOF\n"
    )
    path.write_bytes(bytes(buf))
    return path


def _rotated_pdf(path: Path, text: str = "KM122+000") -> Path:
    """One page whose word lives in UNROTATED space, then rotation 270 set —
    the KM122 BVTC shape (PDF-04)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((80, 395), text, fontsize=10)
    page.set_rotation(270)
    doc.save(path)
    doc.close()
    return path


def _mixed_pdf(path: Path) -> Path:
    """Body text plus a SMALL colour pixmap: class mixed, never a read table
    (PDF-02)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((80, 395), "KM122+000", fontsize=10)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 32, 32))
    page.insert_image(pymupdf.Rect(300, 300, 332, 332), pixmap=pix)
    doc.save(path)
    doc.close()
    return path


def _image_table_pdf(path: Path) -> Path:
    """Title-frame words plus a >=256x256 DeviceGray raster: the BOQ
    image_table shape, never reported as read (PDF-02)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((80, 395), "KM122+000", fontsize=10)
    pix = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 300, 300))
    page.insert_image(pymupdf.Rect(400, 200, 700, 500), pixmap=pix)
    doc.save(path)
    doc.close()
    return path


def _image_only_pdf(path: Path) -> Path:
    """An embedded image with no text and no drawings: image_or_scan (PDF-02)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    pix = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 300, 300))
    page.insert_image(pymupdf.Rect(400, 200, 700, 500), pixmap=pix)
    doc.save(path)
    doc.close()
    return path


def _drawings_only_pdf(path: Path) -> Path:
    """A drawn line with no text and no image: class vector_path (PDF-02)."""
    return _plain_pdf(path, text=None)


def _empty_pdf(path: Path) -> Path:
    """A blank page: class empty, never vector_text (PDF-02)."""
    import pymupdf

    doc = pymupdf.open()
    doc.new_page(width=842, height=595)
    doc.save(path)
    doc.close()
    return path


def _mixed_identity_pdf(path: Path) -> Path:
    """Page 0 carries the KM122 identity, page 1 a foreign DG122 mark (PDF-03)."""
    import pymupdf

    doc = pymupdf.open()
    for text in ("KM122+000", "DG122+000"):
        page = doc.new_page(width=842, height=595)
        page.insert_text((80, 395), text, fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _grid_pdf(path: Path) -> Path:
    """A small ruled table with title/unit/numeric cell text (PDF-05)."""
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
    doc.save(path)
    doc.close()
    return path


def _scope_xlsx(path: Path) -> Path:
    """Two sheets for the PDF-03 scope test: a KM122-like body label header and
    a leftover-identity header ("2x2x2"). Never read templates/ as answers."""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Than cong"
    ws["A1"] = "Than cong KM122+000"
    ws["A2"] = 12.5
    ws2 = wb.create_sheet("Moi noi")
    ws2["A1"] = "Moi noi 2x2x2 (cu)"
    ws2["B2"] = "=A1"
    wb.save(path)
    return path


def _add_cached(path: Path, cell_ref: str, cached: str) -> None:
    """Fill the empty <v/> of the FIRST sheet's formula cell so data_only=True
    returns a number (copied from tests/test_tabular.py:147-161)."""
    with zipfile.ZipFile(path) as zin:
        items = {i.filename: zin.read(i.filename) for i in zin.infolist()}
    sheet_name = sorted(n for n in items if n.startswith("xl/worksheets/sheet"))[0]
    xml = items[sheet_name].decode("utf-8")
    import re

    cell_pat = re.compile(r'(<c r="%s"[^>]*>.*?</c>)' % cell_ref, re.S)

    def repl(m):
        return re.sub(r"<v\s*/>", f"<v>{cached}</v>", m.group(1))

    items[sheet_name] = cell_pat.sub(repl, xml).encode("utf-8")
    with zipfile.ZipFile(path, "w") as zout:
        for name, data in items.items():
            zout.writestr(name, data)


def _issue_xlsx(path: Path) -> Path:
    """Two sheets carrying the ING-08 shapes: a numeric cell, a formula WITH a
    cached value, a formula WITHOUT one, an ArrayFormula, a sheet-qualified
    formula and a ref to a MISSING sheet. Never read templates/ as answers."""
    import openpyxl
    from openpyxl.worksheet.formula import ArrayFormula

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data"
    ws["A1"] = 12.5
    ws["A2"] = "=Data!A1*2"
    ws2 = wb.create_sheet("Ket qua")
    ws2["B2"] = 1043.15
    ws2["B3"] = "=ROUND(B2,2)"
    ws2["B4"] = ArrayFormula("A1:A2", "=_xlfn.UNIQUE(A1:A2)")
    ws2["B5"] = "='Data'!A1"
    ws2["B6"] = "='Thieu'!A1"
    wb.save(path)
    _add_cached(path, "A2", "25")
    return path


def _roles_xlsx(path: Path) -> Path:
    """Header row carrying BVTC / order / unlabelled column text for the D-11
    role test; the caller chooses a Chuan-style FILENAME and the roles must
    still come from the headers only. Never read templates/ as answers."""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Bang"
    ws["A1"] = "STT"
    ws["B1"] = "KL BVTC (m3)"
    ws["C1"] = "Dat hang"
    ws["D1"] = "Ghi chu"
    ws["A2"] = 1
    ws["B2"] = 12.5
    ws["C2"] = 3
    ws["D2"] = "note"
    wb.save(path)
    return path


# ---------------------------------------------------------------------------
# small readers
# ---------------------------------------------------------------------------


def _proposals(run_dir) -> list[Path]:
    return sorted(Path(run_dir).glob("culvert/proposals/*.json"))


def _first_evidence_id(run_dir) -> str:
    files = _proposals(run_dir)
    assert files, "no culvert proposal written"
    return json.loads(files[0].read_text(encoding="utf-8"))["evidence_id"]


def _approvals(run_dir) -> list[dict]:
    path = Path(run_dir) / "approvals.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _culvert_cells(run_dir) -> list[dict]:
    cells: list[dict] = []
    for path in sorted(Path(run_dir).glob("culvert/xlsx/*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        cells.extend(payload.get("cells") or [])
    assert cells, "no culvert xlsx cell artifacts"
    return cells


# ---------------------------------------------------------------------------
# ING-07: recorded culvert run + tamper lock (tracer green in 09-01 Task 2)
# ---------------------------------------------------------------------------


def test_ing07_start_run_records_pdf_xlsx_hashes(tmp_path):
    """start_run already records pdf/xlsx sources with path/size/sha256
    (ING-07 backstop: this plan reuses start_run, never a second run type)."""
    src = _plain_pdf(tmp_path / "cul.pdf")
    xlsx = _issue_xlsx(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [src, xlsx])
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    recorded = {Path(r["path"]).name: r for r in manifest["sources"]}
    for name, path in (("cul.pdf", src), ("cul.xlsx", xlsx)):
        rec = recorded[name]
        assert rec["sha256"] == sha256_file(path)
        assert rec["size"] == path.stat().st_size
        assert rec["file_type"] in ("PDF", "XLSX")


def test_ing07_tamper_locks_and_culvert_op_refuses(tmp_path):
    """Mutating a recorded source locks the run and op_culvert_propose then
    refuses with the lock; the recorded sha256 is never rewritten (ING-07,
    T-09-02)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    recorded_hash = manifest["sources"][0]["sha256"]
    src.write_bytes(src.read_bytes() + b"tamper")
    env2 = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env2["status"] in ("paused", "error"), env2
    assert any("locked" in e for e in env2["errors"])
    manifest_after = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert manifest_after["sources"][0]["sha256"] == recorded_hash
    assert manifest_after["status"] == "locked"


# ---------------------------------------------------------------------------
# PDF-02: page inventory classification (green in 09-02)
# ---------------------------------------------------------------------------


def test_pdf02_inventory_classes_vector_text_image_table_mixed_scan(tmp_path):
    """vector_text on words+lines, mixed on text+small image, image_or_scan on
    an image-only page, image_table on title-frame + >=256x256 gray raster,
    and vector_path on a drawings-only page (PDF-02)."""
    from kcs_core import ops

    sources = [
        _plain_pdf(tmp_path / "plain.pdf"),
        _mixed_pdf(tmp_path / "mixed.pdf"),
        _image_only_pdf(tmp_path / "image.pdf"),
        _image_table_pdf(tmp_path / "table.pdf"),
        _drawings_only_pdf(tmp_path / "lines.pdf"),
    ]
    run_dir = start_run(tmp_path, sources)
    seen: dict[str, dict] = {}
    for src in sources:
        env = ops.op_culvert_inventory(str(run_dir), str(src))
        assert env["status"] == "ok", env
        seen[src.name] = env["data"]["pages"][0]
    assert seen["plain.pdf"]["class"] == "vector_text"
    mixed = seen["mixed.pdf"]
    assert mixed["class"] == "mixed"
    assert mixed["ocr_needed"] is True
    assert seen["image.pdf"]["class"] == "image_or_scan"
    table = seen["table.pdf"]
    assert table["class"] == "image_table"
    assert table["ocr_needed"] is True
    assert table["image_table_read"] is False
    assert seen["lines.pdf"]["class"] == "vector_path"


def test_pdf02_text_page_never_reports_image_table_read(tmp_path):
    """A page with text is never reported as a successfully-read image table
    (PDF-02)."""
    from kcs_core import ops

    src = _mixed_pdf(tmp_path / "mixed.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_inventory(str(run_dir), str(src))
    assert env["status"] == "ok", env
    page = env["data"]["pages"][0]
    assert page.get("image_table_read") is not True
    assert page.get("status") != "read"


def test_pdf02_empty_page_is_not_vector_text(tmp_path):
    """A blank page class is empty, never vector_text (PDF-02)."""
    from kcs_core import ops

    src = _empty_pdf(tmp_path / "empty.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_inventory(str(run_dir), str(src))
    assert env["status"] == "ok", env
    assert env["data"]["pages"][0]["class"] == "empty"


def test_pdf02_word_count_is_pymupdf_words(tmp_path):
    """inventory word_count equals len(page.get_text('words')) on the same
    page, including mojibake-like non-FFFD text (PDF-02)."""
    import pymupdf

    from kcs_core import ops

    src = _plain_pdf(tmp_path / "plain.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_inventory(str(run_dir), str(src))
    assert env["status"] == "ok", env
    doc = pymupdf.open(src)
    try:
        expected = len(doc[0].get_text("words"))
    finally:
        doc.close()
    assert expected == 1
    assert env["data"]["pages"][0]["word_count"] == expected


# ---------------------------------------------------------------------------
# PDF-03: scope propose is a gate, not a filename default (green in 09-02)
# ---------------------------------------------------------------------------


def test_pdf03_scope_lists_foreign_identity_and_waits(tmp_path):
    """A page whose identity labels include DG122 lands in scope.json
    suspect[] with a page+bbox basis; components stay unconfirmed and no
    totals are added (PDF-03, D-01, D-02)."""
    from kcs_core import ops

    src = _mixed_identity_pdf(tmp_path / "km.pdf")
    run_dir = start_run(tmp_path, [src])
    assert ops.op_culvert_inventory(str(run_dir), str(src))["status"] == "ok"
    env = ops.op_culvert_scope_propose(str(run_dir))
    assert env["status"] == "ok", env
    scope = json.loads(
        (run_dir / "culvert" / "scope.json").read_text(encoding="utf-8")
    )
    assert "totals" not in scope
    assert "DG122" in json.dumps(scope.get("suspect") or [])
    flags = [v.get("confirmed") for v in scope.values() if isinstance(v, dict) and "confirmed" in v]
    assert flags and all(flag is False for flag in flags)
    assert not any(r.get("gate") == "culvert_scope" for r in _approvals(run_dir))


def test_pdf03_filename_is_not_confirmed_scope(tmp_path):
    """A source NAMED like a KM122 file neither confirms scope nor pre-fills
    include_ids with pages 0-19 (PDF-03, D-01)."""
    from kcs_core import ops

    src = tmp_path / "01_BVTC_CONG_KM122+000.pdf"
    _plain_pdf(src)
    run_dir = start_run(tmp_path, [src])
    assert ops.op_culvert_inventory(str(run_dir), str(src))["status"] == "ok"
    env = ops.op_culvert_scope_propose(str(run_dir))
    assert env["status"] == "ok", env
    scope = json.loads(
        (run_dir / "culvert" / "scope.json").read_text(encoding="utf-8")
    )

    def _walk(node, key):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == key:
                    yield v
                else:
                    yield from _walk(v, key)
        elif isinstance(node, list):
            for item in node:
                yield from _walk(item, key)

    confirmed = list(_walk(scope, "confirmed"))
    assert confirmed and all(flag is False for flag in confirmed)
    include_ids = list(_walk(scope, "include_ids"))
    assert all(not ids or len(ids) < 20 for ids in include_ids)


def test_pdf03_xlsx_leftover_identity_in_suspect(tmp_path):
    """A recorded workbook's leftover 2x2x2 sheet identity stays in suspect[]
    with a sheet+cell locator; a PDF page item and an xlsx sheet item share the
    body component while each keeps its own file/page or file/sheet locator;
    scope has no totals and a Chuan/KM122 filename never confirms (PDF-03,
    D-01, D-02)."""
    from kcs_core import ops

    src = tmp_path / "Than_cong_KM122+000.pdf"
    _plain_pdf(src, text="Than cong KM122+000")
    xlsx = tmp_path / "Chuan_KM122.xlsx"
    _scope_xlsx(xlsx)
    run_dir = start_run(tmp_path, [src, xlsx])
    assert ops.op_culvert_inventory(str(run_dir), str(src))["status"] == "ok"
    env = ops.op_culvert_scope_propose(str(run_dir))
    assert env["status"] == "ok", env
    scope = json.loads(
        (run_dir / "culvert" / "scope.json").read_text(encoding="utf-8")
    )
    assert "totals" not in scope
    hit = next(s for s in scope["suspect"] if "2x2x2" in str(s.get("text") or ""))
    assert hit.get("sheet"), hit
    assert hit.get("cell"), hit
    body_items = scope["body"]["items"]
    assert any("page" in item for item in body_items), body_items
    assert any("sheet" in item for item in body_items), body_items

    def _walk(node, key):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == key:
                    yield v
                else:
                    yield from _walk(v, key)
        elif isinstance(node, list):
            for item in node:
                yield from _walk(item, key)

    assert all(flag is False for flag in _walk(scope, "confirmed"))


def test_d04_component_approve_leaves_others_unconfirmed(tmp_path):
    """op_culvert_scope_approve of component body with an explicit include id
    list confirms ONLY body; headwall/lining/joint/unclassified stay
    unconfirmed with their items, suspect keeps its basis, and the run is not
    marked complete (D-04)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    xlsx = _scope_xlsx(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [src, xlsx])
    assert ops.op_culvert_inventory(str(run_dir), str(src))["status"] == "ok"
    assert ops.op_culvert_scope_propose(str(run_dir))["status"] == "ok"
    scope = json.loads(
        (run_dir / "culvert" / "scope.json").read_text(encoding="utf-8")
    )
    ids = [item["id"] for item in scope["body"]["items"]]
    assert ids, "no body item proposed"
    env = ops.op_culvert_scope_approve(str(run_dir), "Lan", "body", ids, [])
    assert env["status"] == "ok", env
    after = json.loads(
        (run_dir / "culvert" / "scope.json").read_text(encoding="utf-8")
    )
    assert after["body"]["confirmed"] is True
    assert after["body"]["include_ids"] == ids
    for comp in ("headwall", "lining", "joint", "unclassified"):
        assert after[comp]["confirmed"] is False, comp
        # the pending lists stay exactly as proposed, with their basis
        assert after[comp]["items"] == scope[comp]["items"], comp
        assert after[comp].get("include_ids") == scope[comp].get("include_ids"), comp
    assert after["suspect"] and all(s.get("basis") for s in after["suspect"])
    assert after["confirmed"] is not True
    scope_rows = [r for r in _approvals(run_dir) if r.get("gate") == "culvert_scope"]
    assert [r.get("component") for r in scope_rows] == ["body"]


# ---------------------------------------------------------------------------
# PDF-04: derotation + locators (green in 09-01 Task 2 / 09-03)
# ---------------------------------------------------------------------------


def test_pdf04_derotated_rect_contains_words(tmp_path):
    """A rect taken from the rendered (rotated) view finds the word only after
    derotate_user_rect maps it into unrotated space (PDF-04)."""
    import pymupdf

    from kcs_core import culvert, ops

    src = _rotated_pdf(tmp_path / "rot.pdf")
    run_dir = start_run(tmp_path, [src])
    doc = pymupdf.open(src)
    try:
        page = doc[0]
        assert page.rotation == 270
        render = pymupdf.Rect(*RECT) * page.rotation_matrix
        render_rect = [render.x0, render.y0, render.x1, render.y1]
        raw_inside = [
            w[4]
            for w in page.get_text("words")
            if render.x0 <= w[0]
            and w[2] <= render.x1
            and render.y0 <= w[1]
            and w[3] <= render.y1
        ]
        # derotation needs a live page: stay inside the open document
        unrot = culvert.derotate_user_rect(page, render_rect)
    finally:
        doc.close()
    # the raw render-space rect is not the success path against word bboxes
    assert "KM122+000" not in raw_inside
    for got, want in zip(unrot, RECT):
        assert abs(got - Decimal(str(want))) <= Decimal("0.01")
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, render_rect)
    assert env["status"] == "ok", env
    record = json.loads(_proposals(run_dir)[0].read_text(encoding="utf-8"))
    assert record["raw"] == "KM122+000"


def test_pdf04_locator_records_rotation_and_space(tmp_path):
    """Every proposal locator declares space unrotated_mediabox, the page
    rotation, and mediabox/cropbox/bbox as four Decimal strings (PDF-04)."""
    import pymupdf

    from kcs_core import culvert, ops

    src = _rotated_pdf(tmp_path / "rot.pdf")
    run_dir = start_run(tmp_path, [src])
    # the op treats every caller rect as render space and derotates it
    doc = pymupdf.open(src)
    try:
        render = pymupdf.Rect(*RECT) * doc[0].rotation_matrix
    finally:
        doc.close()
    render_rect = [render.x0, render.y0, render.x1, render.y1]
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, render_rect)
    assert env["status"] == "ok", env
    record = json.loads(_proposals(run_dir)[0].read_text(encoding="utf-8"))
    loc = record["locator"]
    assert loc["space"] == culvert.LOCATOR_SPACE == "unrotated_mediabox"
    assert loc["rotation"] == 270
    for key in ("mediabox", "cropbox", "bbox"):
        assert len(loc[key]) == 4
        for value in loc[key]:
            assert isinstance(value, str)
            Decimal(value)
    assert loc["sha256"] == sha256_file(src)


def test_pdf04_locked_run_refuses_propose(tmp_path):
    """After byte tamper the run locks and op_culvert_propose errors with the
    lock, writing nothing (PDF-04, ING-07)."""
    from kcs_core import ops

    src = _rotated_pdf(tmp_path / "rot.pdf")
    run_dir = start_run(tmp_path, [src])
    src.write_bytes(src.read_bytes() + b"tamper")
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] in ("paused", "error"), env
    assert any("locked" in e for e in env["errors"])
    assert not _proposals(run_dir)
    assert not _approvals(run_dir)


def test_pdf04_region_preview_written(tmp_path):
    """propose_region writes the region JSON plus a non-empty preview PNG under
    run/culvert/regions; a normal rect is status proposed, a whole-page rect is
    pending — the page is never a default quantity table (D-03)."""
    import pymupdf

    from kcs_core import culvert

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    assert region["status"] == "proposed"
    assert region["region_id"]
    png = Path(region["preview_png"])
    assert png.exists() and png.stat().st_size > 0
    stored = json.loads(
        (run_dir / "culvert" / "regions" / f"{region['region_id']}.json").read_text(
            encoding="utf-8"
        )
    )
    assert stored["status"] == "proposed"
    assert stored["rect_unrotated"] and stored["rect_render"]
    assert stored["space"] == "unrotated_mediabox"
    doc = pymupdf.open(src)
    try:
        pr = doc[0].rect
    finally:
        doc.close()
    whole = culvert.propose_region(
        run_dir, src, 0, [pr.x0, pr.y0, pr.x1, pr.y1], region_id=region["region_id"]
    )
    assert whole["status"] == "pending"
    assert "D-03" in str(whole.get("basis") or "")


def test_pdf04_region_keep_required_before_extract(tmp_path):
    """Extract via region_id refuses until the region is kept: proposed, pending
    and dropped statuses all refuse naming the region_id and status; after keep
    the same propose succeeds and after drop it refuses again — proposals
    already stored survive the drop (D-03, D-07)."""
    from kcs_core import culvert, ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    rid = region["region_id"]
    refused = ops.op_culvert_propose(str(run_dir), region_id=rid)
    assert refused["status"] == "error", refused
    assert any(rid in e and "proposed" in e for e in refused["errors"])
    unknown = ops.op_culvert_region_decide(str(run_dir), "no-such-region", "keep")
    assert unknown["status"] == "error", unknown
    assert any("no-such-region" in e and rid in e for e in unknown["errors"])
    pending_region = culvert.propose_region(run_dir, src, 0, [0, 0, 842, 595])
    assert pending_region["status"] == "pending"
    pend = ops.op_culvert_propose(str(run_dir), region_id=pending_region["region_id"])
    assert pend["status"] == "error", pend
    assert any("pending" in e for e in pend["errors"])
    assert ops.op_culvert_region_decide(str(run_dir), rid, "keep")["status"] == "ok"
    ok = ops.op_culvert_propose(str(run_dir), region_id=rid)
    assert ok["status"] == "ok", ok
    stored = json.loads(_proposals(run_dir)[0].read_text(encoding="utf-8"))
    assert stored["cluster_id"] == rid and stored.get("preview_png")
    cluster = json.loads(
        (run_dir / "culvert" / "regions" / f"{rid}.cluster.json").read_text(
            encoding="utf-8"
        )
    )
    assert [w["field_id"] for w in cluster["words"]] == [stored["evidence_id"]]
    assert ops.op_culvert_region_decide(str(run_dir), rid, "drop")["status"] == "ok"
    after = ops.op_culvert_propose(str(run_dir), region_id=rid)
    assert after["status"] == "error", after
    assert any(rid in e and "dropped" in e for e in after["errors"])
    assert _proposals(run_dir)  # the drop deletes nothing already stored (D-03)


# ---------------------------------------------------------------------------
# PDF-05: grid proposal keeps structure (green in 09-04)
# ---------------------------------------------------------------------------


def test_pdf05_grid_keeps_row_col_title_unit(tmp_path):
    """After decide_region keep, propose_grid keeps integer row/col, raw
    strings, a bbox per cell, and title_row/unit_row keys (PDF-05, D-05)."""
    from kcs_core import culvert, ops

    src = _grid_pdf(tmp_path / "grid.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, GRID_RECT)
    decided = ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")
    assert decided["status"] == "ok", decided
    env = ops.op_culvert_grid_propose(str(run_dir), region["region_id"])
    assert env["status"] == "ok", env
    grid = env["data"]["canonical_payload"]
    cell = next(c for c in grid["cells"] if isinstance(c.get("row"), int) and isinstance(c.get("col"), int))
    assert isinstance(cell["raw"], str) and cell["raw"]
    assert len(cell["bbox"]) == 4
    assert "title_row" in grid and "unit_row" in grid


def test_pdf05_unclear_grid_stays_pending(tmp_path):
    """A kept region with no inner rulings yields a pending grid that cannot
    be extract-approved (PDF-05)."""
    from kcs_core import culvert, ops

    src = _empty_pdf(tmp_path / "blank.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    assert ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")["status"] == "ok"
    env = ops.op_culvert_grid_propose(str(run_dir), region["region_id"])
    assert env["status"] == "ok", env
    assert env["data"]["canonical_payload"]["status"] == "pending"
    refused = ops.op_culvert_extract_approve(str(run_dir), region["region_id"], "Lan", ["c0"])
    assert refused["status"] == "error", refused
    assert any("pending" in e.lower() for e in refused["errors"])


def test_pdf05_grid_edit_stales_token(tmp_path):
    """edit_grid split/reassign rewrites the stored grid only: raw strings and
    locators of surviving cells are kept, inserted cells stay empty (no value
    is invented), the hash changes so the prior extract token no longer
    validates, and no ledger row is appended (D-06, MAP-06)."""
    from kcs_core import culvert, ops
    from kcs_core.profile import token_valid

    src = _grid_pdf(tmp_path / "grid.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, GRID_RECT)
    assert ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")[
        "status"
    ] == "ok"
    env = ops.op_culvert_grid_propose(str(run_dir), region["region_id"])
    assert env["status"] == "ok", env
    before = env["data"]["canonical_payload"]
    assert not _approvals(run_dir)
    approved = ops.op_culvert_extract_approve(
        str(run_dir), region["region_id"], "Lan", ["c0"]
    )
    assert approved["status"] == "ok", approved
    assert len(_approvals(run_dir)) == 1
    edited = ops.op_culvert_grid_edit(
        str(run_dir),
        region["region_id"],
        [
            {"op": "reassign", "cells": ["c0"], "component": "body"},
            {"op": "split", "rows": [0]},
        ],
    )
    assert edited["status"] == "ok", edited
    after = json.loads(
        (run_dir / "culvert" / "grids" / f"{region['region_id']}.json").read_text(
            encoding="utf-8"
        )
    )
    c0 = next(c for c in after["cells"] if c["id"] == "c0")
    first = before["cells"][0]
    assert c0["component"] == "body"
    assert c0["raw"] == first["raw"] and c0["bbox"] == first["bbox"]  # kept (D-06)
    assert after["title_row"] == before["title_row"]
    assert after["unit_row"] == before["unit_row"]
    known = {c["id"] for c in before["cells"]}
    inserted = [c for c in after["cells"] if c["id"] not in known]
    assert inserted and all(
        c["raw"] == "" and c["value"] is None and c["status"] == "empty"
        for c in inserted
    )  # no value invented, empties stay empty (D-06)
    rows_after = _approvals(run_dir)
    assert len(rows_after) == 1  # the edit appends no token (MAP-06)
    assert token_valid(rows_after[0], after) is False  # stale (MAP-06)
    bad = ops.op_culvert_grid_edit(
        str(run_dir),
        region["region_id"],
        [{"op": "reassign", "cells": ["c99"], "component": "body"}],
    )
    assert bad["status"] == "error", bad
    assert any("c99" in e and "c0" in e for e in bad["errors"])  # names candidates
    assert _approvals(run_dir) == rows_after


# ---------------------------------------------------------------------------
# ING-08: per-cell XLSX evidence (green in 09-05)
# ---------------------------------------------------------------------------


def test_ing08_per_cell_formula_cached_value(tmp_path):
    """A cached numeric formula cell keeps formula text, the cached Decimal
    string and its direct operand ranges (ING-08, D-03)."""
    from kcs_core import ops

    src = _issue_xlsx(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_xlsx_read(str(run_dir), str(src))
    assert env["status"] == "ok", env
    cells = _culvert_cells(run_dir)
    a2 = next(c for c in cells if c["sheet"] == "Data" and c["address"] == "A2")
    assert a2["formula"] == "=Data!A1*2"
    assert a2["cached"] == "25"
    assert isinstance(a2["operands"], list) and any("Data!A1" in o for o in a2["operands"])


def test_ing08_missing_cache_is_issue_not_fail_all(tmp_path):
    """A formula whose cache is missing becomes a per-cell issue while the
    neighbouring numeric cell still reads (ING-08, D-09)."""
    from kcs_core import ops

    src = _issue_xlsx(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_xlsx_read(str(run_dir), str(src))
    assert env["status"] == "ok", env
    cells = _culvert_cells(run_dir)
    b3 = next(c for c in cells if c["sheet"] == "Ket qua" and c["address"] == "B3")
    assert b3["issue"] == "no_numeric_cache"
    b2 = next(c for c in cells if c["sheet"] == "Ket qua" and c["address"] == "B2")
    assert b2["value"] == "1043.15"


def test_ing08_arrayformula_and_sheet_qualified_operands(tmp_path):
    """ArrayFormula text and spill_ref are recorded, a sheet-qualified RANGE is
    listed as an operand, and a RANGE to a missing sheet becomes
    external_ref_unverified (ING-08, D-10)."""
    from kcs_core import ops

    src = _issue_xlsx(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_xlsx_read(str(run_dir), str(src))
    assert env["status"] == "ok", env
    cells = _culvert_cells(run_dir)
    b4 = next(c for c in cells if c["sheet"] == "Ket qua" and c["address"] == "B4")
    assert b4["formula"] == "=_xlfn.UNIQUE(A1:A2)"
    assert b4.get("spill_ref") == "A1:A2"
    b5 = next(c for c in cells if c["sheet"] == "Ket qua" and c["address"] == "B5")
    assert any("Data!A1" in operand for operand in b5.get("operands") or [])
    b6 = next(c for c in cells if c["sheet"] == "Ket qua" and c["address"] == "B6")
    assert b6["issue"] == "external_ref_unverified"


def test_ing08_locked_run_refuses_xlsx_read(tmp_path):
    """Tampering the recorded workbook locks the run and the per-cell read
    refuses, writing nothing (ING-08, ING-07)."""
    from kcs_core import ops

    src = _issue_xlsx(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [src])
    src.write_bytes(src.read_bytes() + b"tamper")
    env = ops.op_culvert_xlsx_read(str(run_dir), str(src))
    assert env["status"] in ("paused", "error"), env
    assert any("locked" in e for e in env["errors"])
    assert not (run_dir / "culvert" / "xlsx").exists() or not list(
        (run_dir / "culvert" / "xlsx").glob("*.json")
    )


def test_ing08_roles_not_from_filename(tmp_path):
    """Column roles are proposed from header text only: a BVTC header proposes
    bvtc and an order header proposes order while an unlabelled column stays
    unclear, so a Chuan-style FILENAME carrying BVTC can never force a
    workbook-wide authority role (D-11, T-09-03)."""
    from kcs_core import ops

    src = tmp_path / "Chuan_KM122_BVTC.xlsx"
    _roles_xlsx(src)
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_xlsx_read(str(run_dir), str(src))
    assert env["status"] == "ok", env
    roles = env["data"]["roles"]
    by_column = {r["column"]: r for r in roles}
    assert by_column["B"]["header"] == "KL BVTC (m3)"
    assert by_column["B"]["role"] == "bvtc" and by_column["B"]["status"] == "proposed"
    assert by_column["C"]["role"] == "order" and by_column["C"]["status"] == "proposed"
    assert by_column["D"]["role"] == "unclear" and by_column["D"]["status"] == "unclear"
    assert not all(r["role"] == "bvtc" for r in roles)


def test_ing08_issue_group_does_not_bulk_approve(tmp_path):
    """group_issues writes one work item per cause naming every affected cell;
    supplementing ONE cell leaves its sibling cells in the same cause open and
    the group still waiting (D-12, D-09)."""
    from kcs_core import ops

    src = _issue_xlsx(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_xlsx_read(str(run_dir), str(src))
    assert env["status"] == "ok", env
    issues = json.loads((run_dir / "culvert" / "issues.json").read_text(encoding="utf-8"))
    cache = next(i for i in issues["groups"] if i["cause"] == "no_numeric_cache")
    addresses = {c["address"] for c in cache["cells"]}
    assert {"B3", "B4", "B5"} <= addresses, cache
    assert all(c["sheet"] == "Ket qua" for c in cache["cells"])
    assert cache["status"] == "waiting"
    target = next(c for c in cache["cells"] if c["address"] == "B3")
    assert target["id"], cache
    ok = ops.op_culvert_edit(
        str(run_dir),
        target["id"],
        {
            "value": "521",
            "origin": "human_supplement",
            "source_locator": "Ket qua!B2",
            "source_sha256": sha256_file(src),
        },
    )
    assert ok["status"] == "ok", ok
    issues_after = json.loads(
        (run_dir / "culvert" / "issues.json").read_text(encoding="utf-8")
    )
    cache_after = next(
        i for i in issues_after["groups"] if i["cause"] == "no_numeric_cache"
    )
    left = {c["address"] for c in cache_after["cells"]}
    assert "B3" not in left and {"B4", "B5"} <= left, cache_after
    assert cache_after["status"] == "waiting"


def test_ing08_supplement_requires_recorded_hash(tmp_path):
    """A human_supplement patch must cite source_locator plus a recorded
    run.json source sha256 or a same-run evidence_id; an unrecorded hash or a
    missing citation is refused, an accepted patch stores origin
    human_supplement, cache_missing_original True and the cited sha256, and
    cached stays None — never relabelled as the original cache (D-09,
    ING-07)."""
    from kcs_core import ops

    src = _issue_xlsx(tmp_path / "cul.xlsx")
    pdf = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src, pdf])
    env = ops.op_culvert_xlsx_read(str(run_dir), str(src))
    assert env["status"] == "ok", env
    assert ops.op_culvert_propose(str(run_dir), str(pdf), 0, RECT)["status"] == "ok"
    eid = _first_evidence_id(run_dir)
    b3 = next(c for c in env["data"]["cells"] if c["sheet"] == "Ket qua" and c["address"] == "B3")
    b4 = next(c for c in env["data"]["cells"] if c["sheet"] == "Ket qua" and c["address"] == "B4")
    missing_citation = ops.op_culvert_edit(
        str(run_dir), b3["id"], {"value": "521", "origin": "human_supplement", "source_locator": "Ket qua!B2"}
    )
    assert missing_citation["status"] == "error", missing_citation
    unrecorded = ops.op_culvert_edit(
        str(run_dir), b3["id"], {"value": "521", "origin": "human_supplement", "source_locator": "Ket qua!B2", "source_sha256": "0" * 64}
    )
    assert unrecorded["status"] == "error", unrecorded
    bad_origin = ops.op_culvert_edit(str(run_dir), b3["id"], {"value": "521"})
    assert bad_origin["status"] == "error", bad_origin
    ghost = ops.op_culvert_edit(
        str(run_dir), b4["id"], {"value": "7", "origin": "human_supplement", "source_locator": "cul.pdf p0", "evidence_id": "no-such-id"}
    )
    assert ghost["status"] == "error", ghost
    ok = ops.op_culvert_edit(
        str(run_dir),
        b3["id"],
        {
            "value": "521",
            "origin": "human_supplement",
            "source_locator": "Ket qua!B2",
            "source_sha256": sha256_file(src),
        },
    )
    assert ok["status"] == "ok", ok
    ok2 = ops.op_culvert_edit(
        str(run_dir),
        b4["id"],
        {"value": "7", "origin": "human_supplement", "source_locator": "cul.pdf p0", "evidence_id": eid},
    )
    assert ok2["status"] == "ok", ok2
    cells = _culvert_cells(run_dir)
    b3_after = next(c for c in cells if c["sheet"] == "Ket qua" and c["address"] == "B3")
    b4_after = next(c for c in cells if c["sheet"] == "Ket qua" and c["address"] == "B4")
    assert b3_after["origin"] == "human_supplement"
    assert b3_after["cache_missing_original"] is True
    assert b3_after["source_sha256"] == sha256_file(src)
    assert b3_after["value"] == "521"
    assert b3_after["issue"] is None
    assert b3_after["cached"] is None
    assert b4_after["origin"] == "human_supplement"
    assert b4_after["cache_missing_original"] is True
    assert b4_after["source_sha256"] == sha256_file(pdf)
    assert b4_after["evidence_id"] == eid


# ---------------------------------------------------------------------------
# PDF-06: convention gate + no tim/AEA on the table path (green in 09-06)
# ---------------------------------------------------------------------------


def test_pdf06_convention_required_before_operand_approve(tmp_path):
    """An operand approve is refused until the region convention table is
    confirmed; after convention approve it succeeds (PDF-06, D-13)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    eid = _first_evidence_id(run_dir)
    assert ops.op_culvert_extract_approve(str(run_dir), eid, "Lan", [eid])["status"] == "ok"
    refused = ops.op_culvert_operand_approve(str(run_dir), eid, "Lan", [eid])
    assert refused["status"] == "error", refused
    assert any("convention" in e.lower() for e in refused["errors"])
    assert ops.op_culvert_convention_propose(str(run_dir), eid)["status"] == "ok"
    assert ops.op_culvert_convention_approve(str(run_dir), eid, "Lan")["status"] == "ok"
    granted = ops.op_culvert_operand_approve(str(run_dir), eid, "Lan", [eid])
    assert granted["status"] == "ok", granted


def test_pdf06_table_numbers_not_forced_through_tim(tmp_path):
    """The culvert module never routes table numbers through the nền
    calibration / engineering / AEA helpers (PDF-06, D-13)."""
    from kcs_core import culvert

    forbidden = (
        "derive_calibration",
        "normalize_to_engineering",
        "compute_aea",
        "pdf_areas_table",
    )
    present = [name for name in forbidden if name in vars(culvert)]
    assert not present, present


def test_d14_partial_field_list(tmp_path):
    """extract_approve with an explicit field list covers ONLY the named
    fields: the ledger row records exactly those ids, no approval status is
    written onto any cell, and an omitted field is not covered by the earlier
    approve — an operand approve naming it is refused until that field is
    extract-confirmed itself (D-14)."""
    from kcs_core import culvert, ops

    src = _grid_pdf(tmp_path / "grid.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, GRID_RECT)
    assert (
        ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")["status"]
        == "ok"
    )
    gid = region["region_id"]
    env = ops.op_culvert_grid_propose(str(run_dir), gid)
    assert env["status"] == "ok", env
    approved = ops.op_culvert_extract_approve(str(run_dir), gid, "Lan", ["c0"])
    assert approved["status"] == "ok", approved
    rows = _approvals(run_dir)
    assert rows[-1]["field_ids"] == ["c0"]  # exactly the named list (D-14)
    grid = json.loads(
        (run_dir / "culvert" / "grids" / f"{gid}.json").read_text(encoding="utf-8")
    )
    assert all(c["status"] != "approved" for c in grid["cells"])  # no status write
    # gate first: the convention table is confirmed before any operand approve
    assert ops.op_culvert_convention_propose(str(run_dir), gid)["status"] == "ok"
    assert ops.op_culvert_convention_approve(str(run_dir), gid, "Lan")["status"] == "ok"
    widened = ops.op_culvert_operand_approve(str(run_dir), gid, "Lan", ["c0", "c1"])
    assert widened["status"] == "error", widened
    assert any("c1" in e and "extract" in e.lower() for e in widened["errors"])
    granted = ops.op_culvert_operand_approve(str(run_dir), gid, "Lan", ["c0"])
    assert granted["status"] == "ok", granted
    # a later approve of the omitted field is a NEW explicit list; the first
    # rows are untouched and the earlier operand list was never widened (D-14)
    second = ops.op_culvert_extract_approve(str(run_dir), gid, "Lan", ["c1"])
    assert second["status"] == "ok", second
    rows_after = _approvals(run_dir)
    extract_rows = [r for r in rows_after if r.get("gate") == "culvert_extract"]
    operand_rows = [r for r in rows_after if r.get("gate") == "culvert_operand"]
    assert [r["field_ids"] for r in extract_rows] == [["c0"], ["c1"]]
    assert [r["field_ids"] for r in operand_rows] == [["c0"]]
    view = json.loads(
        (run_dir / "culvert" / "operands" / f"{gid}.json").read_text(encoding="utf-8")
    )
    assert view["field_ids"] == ["c0"]  # later fields never join an old license


def test_d16_extract_not_operand_on_conflict(tmp_path):
    """Two evidence records sharing a conflict_group id written through
    op_culvert_edit (never by editing fixtures) can each extract-approve
    independently, but operand approve is refused while their values differ and
    both raw values stay stored — no winner is chosen (D-16)."""
    from kcs_core import ops

    pdf = _plain_pdf(tmp_path / "cul.pdf", text="12.5")
    xlsx = _issue_xlsx(tmp_path / "cul.xlsx")
    run_dir = start_run(tmp_path, [pdf, xlsx])
    assert ops.op_culvert_propose(str(run_dir), str(pdf), 0, RECT)["status"] == "ok"
    read = ops.op_culvert_xlsx_read(str(run_dir), str(xlsx), sheet="Ket qua")
    assert read["status"] == "ok", read
    eid = _first_evidence_id(run_dir)
    b2 = next(
        c for c in _culvert_cells(run_dir) if c["sheet"] == "Ket qua" and c["address"] == "B2"
    )
    grouped_pdf = ops.op_culvert_edit(str(run_dir), eid, {"conflict_group": "cg-1"})
    assert grouped_pdf["status"] == "ok", grouped_pdf
    grouped_cell = ops.op_culvert_edit(str(run_dir), b2["id"], {"conflict_group": "cg-1"})
    assert grouped_cell["status"] == "ok", grouped_cell
    # extract-approve runs independently on each side of the contradiction
    assert ops.op_culvert_extract_approve(str(run_dir), eid, "Lan", [eid])["status"] == "ok"
    assert ops.op_culvert_extract_approve(str(run_dir), b2["id"], "Lan", [b2["id"]])["status"] == "ok"
    # conventions confirmed per region: units confirmed, no value approved
    assert ops.op_culvert_convention_propose(str(run_dir), eid)["status"] == "ok"
    assert ops.op_culvert_convention_approve(str(run_dir), eid, "Lan")["status"] == "ok"
    assert ops.op_culvert_convention_propose(str(run_dir), b2["id"])["status"] == "ok"
    assert ops.op_culvert_convention_approve(str(run_dir), b2["id"], "Lan")["status"] == "ok"
    rows_before = _approvals(run_dir)
    refused_pdf = ops.op_culvert_operand_approve(str(run_dir), eid, "Lan", [eid])
    assert refused_pdf["status"] == "error", refused_pdf
    assert any("cg-1" in e and "disagree" in e.lower() for e in refused_pdf["errors"])
    refused_cell = ops.op_culvert_operand_approve(str(run_dir), b2["id"], "Lan", [b2["id"]])
    assert refused_cell["status"] == "error", refused_cell
    assert _approvals(run_dir) == rows_before  # a refusal writes nothing
    # both values stay stored: the conflict keeps every side (D-16)
    proposal = json.loads(
        (run_dir / "culvert" / "proposals" / f"{eid}.json").read_text(encoding="utf-8")
    )
    assert proposal["raw"] == "12.5" and proposal["value"] == "12.5"
    assert proposal["conflict_group"] == "cg-1"
    cell_after = next(c for c in _culvert_cells(run_dir) if c["id"] == b2["id"])
    assert cell_after["value"] == "1043.15"
    assert cell_after["conflict_group"] == "cg-1"


def test_d15_batch_unknown_id_refused(tmp_path):
    """A batch edit carrying one unknown id errors naming the known candidates
    and applies NOTHING: the artifact is byte-identical before and after the
    refused call and no ledger row is appended (D-15)."""
    from kcs_core import culvert, ops

    src = _grid_pdf(tmp_path / "grid.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, GRID_RECT)
    assert (
        ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")["status"]
        == "ok"
    )
    gid = region["region_id"]
    env = ops.op_culvert_grid_propose(str(run_dir), gid)
    assert env["status"] == "ok", env
    grid_path = run_dir / "culvert" / "grids" / f"{gid}.json"
    before_text = grid_path.read_text(encoding="utf-8")
    batch = ops.op_culvert_edit(
        str(run_dir),
        gid,
        [
            {"id": "c0", "op": "set_raw", "payload": "42"},
            {"id": "c99", "op": "set_value", "payload": "7"},
        ],
    )
    assert batch["status"] == "error", batch
    assert any("c99" in e and "c0" in e for e in batch["errors"])  # candidates named
    assert grid_path.read_text(encoding="utf-8") == before_text  # nothing applied
    assert not _approvals(run_dir)  # a refused batch appends nothing


def test_d15_batch_preview_stales_token(tmp_path):
    """A batch of known-id patches applies in order with one before/after
    preview per patch, rewrites the stored grid (new hash), appends no ledger
    row and stale-dates a prior extract token — edit is not an approve
    (D-15, MAP-06)."""
    from kcs_core import culvert, ops
    from kcs_core.profile import token_valid

    src = _grid_pdf(tmp_path / "grid.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, GRID_RECT)
    assert (
        ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")["status"]
        == "ok"
    )
    gid = region["region_id"]
    assert ops.op_culvert_grid_propose(str(run_dir), gid)["status"] == "ok"
    approved = ops.op_culvert_extract_approve(str(run_dir), gid, "Lan", ["c0"])
    assert approved["status"] == "ok", approved
    grid_path = run_dir / "culvert" / "grids" / f"{gid}.json"
    before = json.loads(grid_path.read_text(encoding="utf-8"))
    c0_before = next(c for c in before["cells"] if c["id"] == "c0")
    batch = ops.op_culvert_edit(
        str(run_dir),
        gid,
        [
            {"id": "c0", "op": "set_raw", "payload": "12.5"},
            {"id": "c1", "op": "set_value", "payload": "3.25"},
        ],
    )
    assert batch["status"] == "ok", batch
    assert str(batch["artifacts"][0]) == str(grid_path)
    payload = batch["data"]["canonical_payload"]
    preview = payload["preview"]
    assert [p["id"] for p in preview] == ["c0", "c1"]
    assert preview[0]["before"] == c0_before  # captured before mutation
    assert preview[0]["after"]["raw"] == "12.5"
    assert preview[1]["after"]["value"] == "3.25"
    after = json.loads(grid_path.read_text(encoding="utf-8"))
    c0 = next(c for c in after["cells"] if c["id"] == "c0")
    c1 = next(c for c in after["cells"] if c["id"] == "c1")
    assert c0["raw"] == "12.5" and c1["value"] == "3.25"
    assert payload["new_hash"] == culvert.summary_hash(after)
    assert payload["new_hash"] != culvert.summary_hash(before)
    rows = _approvals(run_dir)
    assert len(rows) == 1  # the batch appends no token (MAP-06)
    assert token_valid(rows[0], after) is False  # prior token went stale


# ---------------------------------------------------------------------------
# MAP-05: propose / extract-approve / reject (tracer green in 09-01 Task 2)
# ---------------------------------------------------------------------------


def test_map05_propose_approve_reject_field(tmp_path):
    """propose writes one proposal JSON with raw + locator + extractor_original;
    extract_approve with reviewer Lan appends an approved True row and reject
    appends approved False, both splatting driver/reviewer/human_evidence at
    row level (MAP-05, D-14)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    files = _proposals(run_dir)
    assert len(files) == 1
    record = json.loads(files[0].read_text(encoding="utf-8"))
    assert record["status"] == "proposed"
    assert record["raw"] == "KM122+000"
    assert set(record["extractor_original"]) == {"raw", "value", "locator"}
    assert {
        "source",
        "sha256",
        "page",
        "space",
        "rotation",
        "mediabox",
        "cropbox",
        "bbox",
    } <= set(record["locator"])
    eid = record["evidence_id"]
    approved = ops.op_culvert_extract_approve(str(run_dir), eid, "Lan", [eid])
    assert approved["status"] == "ok", approved
    rows = _approvals(run_dir)
    assert rows[-1]["approved"] is True
    assert rows[-1]["gate"] == "culvert_extract"
    assert rows[-1]["evidence_id"] == eid
    assert rows[-1]["reviewer"] == "Lan"
    assert rows[-1]["driver"] == "cli"
    assert "human_evidence" in rows[-1]
    rejected = ops.op_culvert_reject(str(run_dir), eid, "sai o", "Lan")
    assert rejected["status"] == "ok", rejected
    rows_after = _approvals(run_dir)
    assert rows_after[-1]["approved"] is False
    assert rows_after[-1]["reason"] == "sai o"
    assert rows_after[-1]["reviewer"] == "Lan"
    assert "human_evidence" in rows_after[-1]


def test_map05_agent_param_not_human_confirmed(tmp_path):
    """The approved row's human_evidence stays mechanism agent_param with
    human_confirmed False: a caller-typed reviewer never self-certifies
    (MAP-05, D-01, D-02)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    eid = _first_evidence_id(run_dir)
    assert ops.op_culvert_extract_approve(str(run_dir), eid, "Lan", [eid])["status"] == "ok"
    row = _approvals(run_dir)[-1]
    assert row["human_evidence"] == {"mechanism": "agent_param", "human_confirmed": False}


def test_map05_reviewer_human_refused(tmp_path):
    """Reviewer 'human', empty and None are refused on both the extract and the
    reject gate and the ledger stays untouched (MAP-05, D-14)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    eid = _first_evidence_id(run_dir)
    before = _approvals(run_dir)
    for reviewer in ("human", "", None):
        bad = ops.op_culvert_extract_approve(str(run_dir), eid, reviewer, [eid])
        assert bad["status"] == "error", (reviewer, bad)
        bad_reject = ops.op_culvert_reject(str(run_dir), eid, "sai o", reviewer)
        assert bad_reject["status"] == "error", (reviewer, bad_reject)
    assert _approvals(run_dir) == before


# ---------------------------------------------------------------------------
# MAP-06: stale-on-edit + append-only + classifier keys (tracer in 09-01)
# ---------------------------------------------------------------------------


def test_map06_edit_stales_token(tmp_path):
    """edit_fields rewrites the value: the proposal hash changes, the prior
    token no longer validates, and the edit appends no ledger row (MAP-06)."""
    from kcs_core import ops
    from kcs_core.profile import token_valid

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    eid = _first_evidence_id(run_dir)
    assert ops.op_culvert_extract_approve(str(run_dir), eid, "Lan", [eid])["status"] == "ok"
    assert len(_approvals(run_dir)) == 1
    edited = ops.op_culvert_edit(str(run_dir), eid, {"value": "999"})
    assert edited["status"] == "ok", edited
    record = json.loads(
        (run_dir / "culvert" / "proposals" / f"{eid}.json").read_text(encoding="utf-8")
    )
    assert record["value"] == "999"
    assert record["extractor_original"]["value"] is None
    rows_after = _approvals(run_dir)
    assert len(rows_after) == 1  # the edit appends no token
    assert token_valid(rows_after[0], record) is False


def test_cr01_evidence_id_traversal_refused(tmp_path):
    """CR-01: an evidence id carrying a path separator or `..` would resolve
    outside culvert/proposals/ — ../../approvals lands on run/approvals.json,
    and edit_fields would read, patch and rewrite the approve ledger. The
    guard refuses before any read or write and the ledger stays untouched
    (T-09-06)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    eid = _first_evidence_id(run_dir)
    assert ops.op_culvert_extract_approve(str(run_dir), eid, "Lan", [eid])["status"] == "ok"
    ledger_before = (run_dir / "approvals.json").read_text(encoding="utf-8")
    for bad in ("../../approvals", "../run", "a/b"):
        env = ops.op_culvert_edit(str(run_dir), bad, {"value": "999"})
        assert env["status"] == "error", env
        assert any("invalid evidence id" in e for e in env["errors"])
    assert (run_dir / "approvals.json").read_text(encoding="utf-8") == ledger_before


def test_map06_append_only_history(tmp_path):
    """After approve then edit then reject, approvals.json keeps the original
    approve row and the ledger grew only by the reject (MAP-06)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    eid = _first_evidence_id(run_dir)
    assert ops.op_culvert_extract_approve(str(run_dir), eid, "Lan", [eid])["status"] == "ok"
    assert ops.op_culvert_edit(str(run_dir), eid, {"value": "999"})["status"] == "ok"
    assert ops.op_culvert_reject(str(run_dir), eid, "sai o", "Lan")["status"] == "ok"
    rows = _approvals(run_dir)
    assert len(rows) == 2
    assert rows[0]["approved"] is True and rows[0]["gate"] == "culvert_extract"
    assert rows[1]["approved"] is False


def test_map06_culvert_token_not_areas_confirm(tmp_path):
    """A culvert_extract token classifies under culvert:extract:{id}, never the
    areas:confirm fall-through (D-16 two content keys, T-09-07)."""
    from kcs_core import ops
    from kcs_core.audit import _current_hashes, _decision_key, classify_decisions

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env
    eid = _first_evidence_id(run_dir)
    assert ops.op_culvert_extract_approve(str(run_dir), eid, "Lan", [eid])["status"] == "ok"
    rows = _approvals(run_dir)
    history = classify_decisions({"approvals": rows}, _current_hashes(Path(run_dir)))
    row = next(h for h in history if h.get("gate") == "culvert_extract")
    key = _decision_key("approvals", row)
    assert key.startswith("culvert:extract:")
    assert not key.startswith("areas:confirm")
    assert row["decision"] == "effective", row


# ---------------------------------------------------------------------------
# Phase 10 Wave 0: OCR label proposals (PDF-07) — tracer bodies green in
# 10-01 Task 2; uncertainty (10-02) and grid (10-03) names stay RED here.
# Every kcs_core.ocrimg import lives inside a test body so collection
# succeeds while the module is unwritten; fixtures never read templates/ or
# live scans as answers (D-16).
# ---------------------------------------------------------------------------

_TESS_EMPTY = "tessdata-empty"


def _fake_tessdata(tmp_path) -> str:
    """A tessdata dir whose vie/eng files EXIST (0-byte fakes): require_ocr
    checks presence only — the OCR call itself is monkeypatched below."""
    d = tmp_path / "tessdata-fake"
    d.mkdir(exist_ok=True)
    (d / "vie.traineddata").write_bytes(b"fake")
    (d / "eng.traineddata").write_bytes(b"fake")
    return str(d)


def _ocr_chain(dpi: int = 300) -> dict:
    """The locator.ocr chain recorded by ocr_region_words (RESEARCH Pattern 1)."""
    return {
        "dpi": dpi,
        "clip_unrotated": ["70", "380", "260", "520"],
        "view_rect": ["70", "380", "260", "520"],
        "pixmap_px": [794, 584],
        "language": "vie+eng",
        "tessdata_dir": "tessdata",
        "transform": "identity (rotation 0)",
    }


def ops_decide(run_dir, region_id, decision="keep") -> str:
    """op_culvert_region_decide status helper (kept region for OCR extract)."""
    from kcs_core import ops

    return ops.op_culvert_region_decide(str(run_dir), region_id, decision)["status"]


def _ocr_run(tmp_path, monkeypatch, text: str = "Đường kính 4OO"):
    """A run with a KEPT region whose OCR pass is monkeypatched to ONE word —
    the proposal-shape tests need no tessdata (PDF-07, D-05)."""
    from kcs_core import culvert, ocrimg

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    assert ops_decide(run_dir, region["region_id"]) == "ok"
    word = {"text": text, "bbox": ["80", "384", "134", "398"]}
    monkeypatch.setattr(
        ocrimg,
        "ocr_region_words",
        lambda page, clip, **kwargs: ([word], _ocr_chain()),
    )
    return run_dir, region["region_id"], _fake_tessdata(tmp_path)


def test_ocr_proposal_method_extractor_original(tmp_path, monkeypatch):
    """propose_fields_ocr writes the Phase 09 proposal record with method=ocr:
    extractor_original.raw copies the OCR reading before any edit, the locator
    stays in unrotated_mediabox space and carries the ocr chain, readings holds
    the observed pass 1 only — and no confidence key exists (PDF-07, D-05)."""
    from kcs_core import culvert

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    records = culvert.propose_fields_ocr(run_dir, rid, tessdata_dir=tess)
    assert records, "no OCR proposal written"
    stored = json.loads(
        (
            run_dir / "culvert" / "proposals" / f"{records[0]['evidence_id']}.json"
        ).read_text(encoding="utf-8")
    )
    assert stored["method"] == "ocr"
    assert stored["raw"] == "Đường kính 4OO"
    assert stored["extractor_original"]["raw"] == "Đường kính 4OO"
    assert stored["locator"]["space"] == "unrotated_mediabox"
    assert stored["locator"]["ocr"]["dpi"] == 300
    assert stored["readings"] == [
        {"pass": 1, "text": "Đường kính 4OO", "config": {"dpi": 300, "ops": []}}
    ]


def test_ocr_manual_edit_not_extractor_success(tmp_path, monkeypatch):
    """op_culvert_edit on an OCR proposal rewrites raw and keeps
    extractor_original unchanged — a typed correction is an edit with a
    source, never an extractor success (PDF-07, D-08, MAP-06)."""
    from kcs_core import culvert, ops

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    records = culvert.propose_fields_ocr(run_dir, rid, tessdata_dir=tess)
    eid = records[0]["evidence_id"]
    edited = ops.op_culvert_edit(str(run_dir), eid, {"raw": "Đường kính 400"})
    assert edited["status"] == "ok", edited
    stored = culvert.load_proposal(run_dir, eid)
    assert stored["raw"] == "Đường kính 400"
    assert stored["extractor_original"]["raw"] == "Đường kính 4OO"
    assert stored["method"] == "ocr"


def test_ocr_extract_approve_existing_gate(tmp_path, monkeypatch):
    """Approving an OCR proposal rides the existing culvert_extract gate with
    an explicit reviewer and field_ids — no second OCR approve gate exists
    (PDF-07, D-08, MAP-05)."""
    from kcs_core import culvert, ops

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    records = culvert.propose_fields_ocr(run_dir, rid, tessdata_dir=tess)
    eid = records[0]["evidence_id"]
    env = ops.op_culvert_extract_approve(str(run_dir), eid, RV, field_ids=[eid])
    assert env["status"] == "ok", env
    rows = _approvals(run_dir)
    assert rows[-1]["gate"] == "culvert_extract"
    assert rows[-1]["evidence_id"] == eid
    assert rows[-1]["field_ids"] == [eid]


def test_ocr_empty_runtime_is_error_not_ok(tmp_path):
    """A missing OCR runtime is a named error envelope from
    op_culvert_ocr_propose — never ok with an empty evidence list (PDF-08,
    Pitfall 4)."""
    from kcs_core import culvert, ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    assert ops_decide(run_dir, region["region_id"]) == "ok"
    empty = tmp_path / _TESS_EMPTY
    empty.mkdir(exist_ok=True)
    env = ops.op_culvert_ocr_propose(
        str(run_dir), region["region_id"], tessdata_dir=str(empty)
    )
    assert env["status"] == "error", env
    assert any("traineddata" in e for e in env["errors"])


def test_ocr_no_confidence_key(tmp_path, monkeypatch):
    """No OCR artifact ever carries a confidence/probability KEY — the
    pymupdf/Tesseract binding exposes no per-word score and inventing one is
    forbidden (D-07, Pitfall 5). Key-level check on every proposal plus the
    ocr/{region}.json sidecar: a substring check would match the test's own
    tmp path embedded in locator.source."""
    from kcs_core import culvert

    def _keys(payload):
        if isinstance(payload, dict):
            for key, value in payload.items():
                yield str(key)
                yield from _keys(value)
        elif isinstance(payload, list):
            for item in payload:
                yield from _keys(item)

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    culvert.propose_fields_ocr(run_dir, rid, tessdata_dir=tess)
    culvert.propose_fields_ocr(run_dir, rid, tessdata_dir=tess, light=True)
    artifacts = _proposals(run_dir) + sorted(
        (run_dir / "culvert" / "ocr").glob("*.json")
    )
    assert artifacts, "no OCR artifact written"
    for path in artifacts:
        keys = " ".join(_keys(json.loads(path.read_text(encoding="utf-8"))))
        assert "confidence" not in keys
        assert "probability" not in keys


# -- 10-02: uncertainty + light pass (RED here; bodies call the intended API) --


def test_ocr_uncertainty_no_zero_no_neighbor(tmp_path, monkeypatch):
    """A light second pass that disagrees with pass 1 is recorded as two
    observed readings plus an uncertainty reason; no value is zero-filled or
    taken from a neighbour (D-05, D-07, PDF-09)."""
    from kcs_core import culvert, ocrimg

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    calls = {"n": 0}

    def _two_reads(page, clip, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return (
                [{"text": "Đường kính 4OO", "bbox": ["80", "384", "134", "398"]}],
                _ocr_chain(),
            )
        return (
            [{"text": "Đường kính 400", "bbox": ["80", "384", "134", "398"]}],
            _ocr_chain(),
        )

    monkeypatch.setattr(ocrimg, "ocr_region_words", _two_reads)
    records = culvert.propose_fields_ocr(run_dir, rid, tessdata_dir=tess, light=True)
    rec = records[0]
    assert len(rec["readings"]) == 2
    assert rec["uncertainty"] and "pass1_pass2_differ" in rec["uncertainty"]
    assert rec["raw"] in ("Đường kính 4OO", "Đường kính 400")


def test_ocr_light_pass_once(tmp_path, monkeypatch):
    """The D-01 light processing runs exactly ONE extra OCR pass on a copy of
    the clip — never a loop (D-01, D-02)."""
    from kcs_core import culvert, ocrimg

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    calls = {"n": 0}

    def _count(page, clip, **kwargs):
        calls["n"] += 1
        return (
            [{"text": "Đường kính 4OO", "bbox": ["80", "384", "134", "398"]}],
            _ocr_chain(),
        )

    monkeypatch.setattr(ocrimg, "ocr_region_words", _count)
    culvert.propose_fields_ocr(run_dir, rid, tessdata_dir=tess, light=True)
    assert calls["n"] == 2


def test_ocr_d04_switch_asks_first(tmp_path):
    """A vector region carrying U+FFFD is proposed for an OCR switch — the
    tool asks first and changes nothing by itself (D-04). A real U+FFFD word
    FULLY INSIDE the kept region must reach the write branch: the containment
    is the same three-plus-one rule as propose_fields, so an inverted y1 would
    drop it and the ask would never fire (G-10-1)."""
    import pymupdf

    from kcs_core import culvert, ops

    src = _cid_fffd_pdf(tmp_path / "cul.pdf")
    doc = pymupdf.open(src)
    word = doc[0].get_text("words")[0]
    doc.close()
    assert chr(0xFFFD) in str(word[4]), word
    assert RECT[0] <= word[0] and word[2] <= RECT[2], word
    assert RECT[1] <= word[1] and word[3] <= RECT[3], word

    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    rid = region["region_id"]
    assert ops_decide(run_dir, rid) == "ok"
    env = ops.op_culvert_ocr_switch_propose(str(run_dir), rid)
    assert env["status"] == "ok", env
    assert env["checkpoints"], "the switch is a proposal riding a checkpoint"

    assert env["data"]["needed"] is True, env["data"]
    assert env["artifacts"], "the switch ask writes its own artifact"
    switch_path = Path(env["artifacts"][0])
    assert switch_path.exists(), switch_path
    assert switch_path.parent.name == "ocr", switch_path
    assert switch_path.parent.parent.name == "culvert", switch_path
    assert switch_path.name == f"{rid}.switch.json", switch_path

    record = json.loads(switch_path.read_text(encoding="utf-8"))
    assert record["method_from"] == "vector"
    assert record["method_to"] == "ocr"
    assert record["status"] == "proposed"
    assert record["words"], "the offending words are kept verbatim"
    assert all(chr(0xFFFD) in w["raw"] for w in record["words"]), record["words"]

    checkpoint = env["checkpoints"][0]
    assert checkpoint["gate"] == "culvert_ocr_switch"
    assert "--ocr-propose" in checkpoint["action"]

    # the switch op is an ASK: no OCR proposal exists and nothing is approved
    proposals = switch_path.parent.parent / "proposals"
    written = list(proposals.glob("*.json")) if proposals.exists() else []
    assert not [
        p for p in written if json.loads(p.read_text(encoding="utf-8")).get("method") == "ocr"
    ], "the switch op must not write a method=ocr proposal"


# -- 10-03: grids + inventory/side-by-side (RED here) ------------------------


def test_ocr_grid_extractor_original(tmp_path, monkeypatch):
    """An OCR grid proposal snapshots extractor_original for the WHOLE cells
    payload before any edit (PDF-07, D-08)."""
    from kcs_core import ops

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    env = ops.op_culvert_ocr_grid_propose(str(run_dir), rid, tessdata_dir=tess)
    assert env["status"] == "ok", env
    grid = env["data"]["canonical_payload"]
    assert grid["method"] == "ocr"
    assert grid["extractor_original"]["cells"] == grid["cells"]


def test_ocr_grid_empty_stays_empty(tmp_path, monkeypatch):
    """An OCR grid cell the engine cannot read stays empty — never 0, never a
    neighbour value (PDF-09, D-05)."""
    from kcs_core import ops

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    env = ops.op_culvert_ocr_grid_propose(str(run_dir), rid, tessdata_dir=tess)
    grid = env["data"]["canonical_payload"]
    for cell in grid["cells"]:
        if cell.get("raw") in (None, ""):
            assert cell.get("value") in (None, "")


def test_ocr_grid_first_success_artifacts(tmp_path, monkeypatch):
    """A cold first-success op_culvert_ocr_grid_propose lists the D-03
    original/processed clip pair and ops sidecar on artifacts[] beside the
    grid JSON — the op is the only producer in this run (no propose_grid_ocr
    and no propose_fields_ocr beforehand; the before-producer collection is
    the error path) (D-03, PDF-09)."""
    from kcs_core import ops

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    env = ops.op_culvert_ocr_grid_propose(str(run_dir), rid, tessdata_dir=tess)
    assert env["status"] == "ok", env
    artifacts = [str(a).replace("\\", "/") for a in env["artifacts"]]
    assert any(a.endswith(f"{rid}.original.pass1.png") for a in artifacts)
    assert any(a.endswith(f"{rid}.processed.pass2.png") for a in artifacts)
    assert any(a.endswith(f"culvert/ocr/{rid}.json") for a in artifacts)
    assert any(a.endswith(f"culvert/grids/{rid}.json") for a in artifacts)


def test_ocr_grid_missing_runtime_is_error(tmp_path):
    """op_culvert_ocr_grid_propose without tessdata is a named error envelope
    naming the missing traineddata — never ok with an empty grid (PDF-08,
    Pitfall 4)."""
    from kcs_core import culvert, ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    assert ops_decide(run_dir, region["region_id"]) == "ok"
    empty = tmp_path / _TESS_EMPTY
    empty.mkdir(exist_ok=True)
    env = ops.op_culvert_ocr_grid_propose(
        str(run_dir), region["region_id"], tessdata_dir=str(empty)
    )
    assert env["status"] == "error", env
    assert any("traineddata" in e for e in env["errors"])
    assert not (run_dir / "culvert" / "grids").exists(), "no grid without a runtime"


def test_ocr_group_issues_raster_causes(tmp_path, monkeypatch):
    """Raster OCR issues are grouped by cause into the existing issues.json
    groups beside the xlsx causes (D-06, PDF-09)."""
    from kcs_core import culvert

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    culvert.propose_fields_ocr(run_dir, rid, tessdata_dir=tess)
    groups = culvert.group_issues(run_dir)
    assert any(g.get("cause") == "ocr_uncertain" for g in groups.get("groups", []))


def test_ocr_inventory_image_bbox(tmp_path):
    """inventory records the page-space bbox of each embedded image so a scan
    region can be located back on the source page (PDF-07)."""
    from kcs_core import ops

    src = _image_table_pdf(tmp_path / "table.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_inventory(str(run_dir), str(src))
    assert env["status"] == "ok", env
    page = next(p for p in env["data"]["pages"] if p.get("regions"))
    assert page["regions"][0]["bbox"]


def test_ocr_side_by_side_artifacts(tmp_path, monkeypatch):
    """The checking sheet artifact pair keeps the ORIGINAL region image beside
    the processed one plus the applied ops — the source is never replaced
    (D-03). Cold first success: the op itself is the only producer, so the ok
    envelope must list the freshly written D-03 ocr/ artifacts (no pre-call of
    propose_fields_ocr — the before-producer collection is the error path)."""
    from kcs_core import ops

    run_dir, rid, tess = _ocr_run(tmp_path, monkeypatch)
    env = ops.op_culvert_ocr_propose(str(run_dir), rid, tessdata_dir=tess)
    assert env["status"] == "ok", env
    artifacts = [str(a).replace("\\", "/") for a in env["artifacts"]]
    assert any(a.endswith(f"{rid}.original.pass1.png") for a in artifacts)
    assert any(a.endswith(f"{rid}.processed.pass2.png") for a in artifacts)
    assert any(a.endswith(f"culvert/ocr/{rid}.json") for a in artifacts)
    assert any("processed" in a for a in artifacts)