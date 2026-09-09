"""ING-05 Wave 0: PDF/image source registration, page list, region marks, and
station proposals (D-01, D-02, D-03, D-16, T-07-03).

All imports of kcs_core.pdfimg live inside test functions so collection
succeeds while 07-02..07-03 are still unwritten (Nyquist Wave 0 — named tests
exist first, pytest green is not required until then). Synthetic PDF/PNG
fixtures are built in-test with pymupdf; no binary fixture is committed and
no sample-DWG measurement is invented (D-16).
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.run import StartRunError, sha256_file, start_run
from kcs_core.station import Station, parse_station

# 07-02 tracer geometry contract (07-02-PLAN.md interfaces): page 842 x 595,
# station text inside the region, existing/design/closure/V-anchor lines.
RECT = (70, 380, 260, 520)


def _synthetic_pdf(path: Path, pages: int = 2, texts=("Km30+620", "Km30+640")) -> Path:
    """Two-page vector PDF with known geometry and station words, built in-test
    (RESEARCH Code Examples: pymupdf.open / new_page / new_shape / insert_text /
    save)."""
    import pymupdf

    doc = pymupdf.open()
    for n in range(pages):
        page = doc.new_page(width=842, height=595)
        shape = page.new_shape()
        for a, b in (
            ((100, 500), (200, 500)),  # existing line
            ((100, 480), (200, 480)),  # design line
            ((100, 500), (100, 480)),  # closure at x=100
            ((200, 500), (200, 480)),  # closure at x=200
            ((80, 400), (80, 500)),  # vertical anchor line
        ):
            shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
            shape.finish(color=(0, 0, 0), width=1)
            shape.commit()
        page.insert_text((80, 395), texts[n], fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _png_bytes(px_w: int = 800, px_h: int = 600) -> bytes:
    """A raster "scan" with no vectors and no words (probe: image docs report
    page.rect = pixels x 72/96 on pymupdf 1.28.2)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=px_w, height=px_h)
    shape = page.new_shape()
    shape.draw_line(pymupdf.Point(100, 500), pymupdf.Point(200, 500))
    shape.finish(color=(0, 0, 0), width=1)
    shape.commit()
    pix = page.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
    return pix.tobytes("png")


def _range_pdf(
    path: Path,
    page0_words: list[tuple[int, int, str]],
    rotated_words: list[tuple[int, int, str]] | None = None,
) -> Path:
    """One-page tracer PDF with caller-placed text words — the G-07-1
    fixtures: a title-block chainage range and/or a section label inside
    RECT. No sample-DWG numbers are invented (D-16)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    shape = page.new_shape()
    for a, b in (
        ((100, 500), (200, 500)),  # existing line
        ((100, 480), (200, 480)),  # design line
        ((100, 500), (100, 480)),  # closure at x=100
        ((200, 500), (200, 480)),  # closure at x=200
        ((80, 400), (80, 500)),  # vertical anchor line
    ):
        shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
        shape.finish(color=(0, 0, 0), width=1)
        shape.commit()
    for x, y, text in page0_words:
        page.insert_text((x, y), text, fontsize=10)
    for x, y, text in rotated_words or []:
        # 90-degree-rotated title-block text (D-16 live shape): pymupdf
        # extracts the whole string as ONE (block, line).
        page.insert_text((x, y), text, fontsize=10, rotate=90)
    doc.save(path)
    doc.close()
    return path


def _manifest(run_dir: Path) -> dict:
    return json.loads((run_dir / "run.json").read_text(encoding="utf-8"))


def test_png_source_registers_with_hash(tmp_path):
    """start_run accepts a .png source; run.json sources[] records file_type
    PNG, size and the sha256 matching kcs_core.run.sha256_file (D-16 inherited
    hash contract)."""
    src = tmp_path / "scan.png"
    src.write_bytes(_png_bytes())
    run_dir = start_run(tmp_path, [src])
    rec = _manifest(run_dir)["sources"][0]
    assert rec["file_type"] == "PNG"
    assert rec["size"] == src.stat().st_size
    assert rec["sha256"] == sha256_file(src)


def test_jpeg_source_registers(tmp_path):
    """Both .jpg and .jpeg register with their own file_type."""
    jpg = tmp_path / "scan.jpg"
    jpg.write_bytes(_png_bytes())
    jpeg = tmp_path / "scan.jpeg"
    jpeg.write_bytes(_png_bytes())
    run_dir = start_run(tmp_path, [jpg, jpeg])
    types = [rec["file_type"] for rec in _manifest(run_dir)["sources"]]
    assert types == ["JPG", "JPEG"]


def test_tiff_source_registers(tmp_path):
    """Both .tif and .tiff register with their own file_type."""
    tif = tmp_path / "scan.tif"
    tif.write_bytes(_png_bytes())
    tiff = tmp_path / "scan.tiff"
    tiff.write_bytes(_png_bytes())
    run_dir = start_run(tmp_path, [tif, tiff])
    types = [rec["file_type"] for rec in _manifest(run_dir)["sources"]]
    assert types == ["TIF", "TIFF"]


def test_unsupported_suffix_refused(tmp_path):
    """A non-allowlisted suffix still raises StartRunError mentioning
    unsupported file type, and no run dir is created (D-10)."""
    src = tmp_path / "tool.exe"
    src.write_bytes(b"MZ not a drawing")
    with pytest.raises(StartRunError) as ei:
        start_run(tmp_path, [src])
    assert any("unsupported file type" in e for e in ei.value.errors)
    assert not (tmp_path / "runs").exists()


def test_pdf_pages_list_and_thumbnails(tmp_path):
    """list_pages writes one thumbnail PNG per page under the run dir and
    returns the page index plus page.rect; no geometry has been picked yet
    (D-01)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    pages = pdfimg.list_pages(run_dir, src)
    assert [p["page"] for p in pages] == [0, 1]
    assert Decimal(str(pages[0]["width"])) == Decimal("842")
    assert Decimal(str(pages[0]["height"])) == Decimal("595")
    thumbs = sorted((run_dir / "pdf" / "thumbs").glob("page-*.png"))
    assert len(thumbs) == 2
    for thumb in thumbs:
        assert thumb.resolve().is_relative_to(run_dir.resolve())


def test_pages_skips_path_extraction(tmp_path):
    """The pages artifact carries no candidate path list — page listing never
    runs get_drawings on the whole document (D-01)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    pdfimg.list_pages(run_dir, src)
    raw = (run_dir / "pdf" / "pages.json").read_text(encoding="utf-8")
    for banned in ('"paths"', '"candidates"', '"drawings"', '"path_ids"'):
        assert banned not in raw, banned


def test_region_preview_png_under_run(tmp_path):
    """mark_region stores the user rectangle in declared page space and a
    preview PNG resolved under the run directory (D-02)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    stored = json.loads(
        (run_dir / "pdf" / "regions" / f"{region['region_id']}.json").read_text(
            encoding="utf-8"
        )
    )
    assert [Decimal(v) for v in stored["rect"]] == [Decimal(v) for v in RECT]
    preview = Path(stored["preview_png"])
    assert preview.resolve().is_relative_to(run_dir.resolve())
    assert preview.is_file()


def test_station_proposal_from_words(tmp_path):
    """get_text words near the region yield a proposed station through
    parse_station; the original display string is preserved and the proposal
    is not an approval — approvals.json stays empty (D-03)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    assert proposal["original"] == "Km30+620"
    st = parse_station(proposal["original"])
    assert isinstance(st, Station)
    assert str(st.metres) == "30620"
    assert st.canonical_id == "30620"
    approvals = run_dir / "approvals.json"
    assert not approvals.exists() or json.loads(approvals.read_text(encoding="utf-8")) == []


def test_scan_without_words_user_station(tmp_path):
    """A PNG opened as a document has zero words: no station is invented, and
    the user-supplied original is what parse_station normalizes (D-03)."""
    from kcs_core import pdfimg

    src = tmp_path / "scan.png"
    src.write_bytes(_png_bytes())
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, (60, 280, 260, 420))
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    assert proposal["original"] is None
    st = parse_station("Km30+620")
    assert st.original == "Km30+620"  # display string preserved
    assert st.canonical_id == "30620"


@pytest.mark.parametrize(
    "range_text",
    [
        "Km30+087 - Km32+000",  # hyphen-minus, three separate words
        "Km30+087–Km32+000",  # en-dash, one span
        "Km30+087—Km32+000",  # em-dash, one span
    ],
)
def test_station_proposal_skips_title_block_range(tmp_path, range_text):
    """A title-block chainage range strictly inside the region is never the
    section proposal: both endpoints (separate words or one span) are dropped
    whole and the user must supply --station (G-07-1, D-03)."""
    from kcs_core import pdfimg

    src = _range_pdf(tmp_path / "range.pdf", [(80, 400, range_text)])
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    assert proposal["original"] is None
    assert proposal["station"] is None
    assert proposal["provenance"] == "none"


def test_station_proposal_prefers_inside_label_over_range(tmp_path):
    """A real section label strictly inside the region is proposed even when a
    title-block range is also inside: the range is dropped whole and the label
    keeps its original display string; the proposal is not an approval (D-03,
    G-07-1)."""
    from kcs_core import pdfimg

    src = _range_pdf(
        tmp_path / "mixed.pdf",
        [(80, 400, "Km30+087 - Km32+000"), (100, 420, "Km30+620")],
    )
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    assert proposal["original"] == "Km30+620"
    assert proposal["station"]["canonical_id"] == "30620"
    approvals = run_dir / "approvals.json"
    assert not approvals.exists() or json.loads(approvals.read_text(encoding="utf-8")) == []


def test_station_proposal_skips_rotated_title_block_range(tmp_path):
    """G-07-7 condition A (D-16): a 90-degree-rotated title-block range whose
    three words share ONE pymupdf (block, line) is dropped whole even when a
    (y0,x0) sort interleaves other title-block words between them — the
    proposal is neither the range start kM30+087 nor the end km32+000; the
    user must supply --station (D-03)."""
    import pymupdf

    from kcs_core import pdfimg

    src = _range_pdf(
        tmp_path / "rot.pdf",
        [(120, 400, "TITLE LINE A"), (140, 430, "TITLE LINE B")],
        rotated_words=[(90, 500, "kM30+087 - km32+000")],
    )
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    proposal = pdfimg.propose_station(run_dir, src, 0, region)

    # Fixture health (pymupdf get_text words, NOT propose_station): the three
    # range words are strictly inside RECT, share one (block, line) with
    # word_no 0/1/2, and the (y0,x0) sort does NOT place the dash at +/-1 of
    # BOTH endpoints — the flat sort destroys the adjacency the range rule
    # needs. If this fails the fixture does not reproduce G-07-7; fix the
    # fixture, do not weaken it to an empty region.
    doc = pymupdf.open(src)
    try:
        words = doc[0].get_text("words")
    finally:
        doc.close()
    inside = [
        w
        for w in words
        if RECT[0] <= Decimal(str(w[0]))
        and Decimal(str(w[2])) <= RECT[2]
        and RECT[1] <= Decimal(str(w[1]))
        and Decimal(str(w[3])) <= RECT[3]
    ]
    assert len(inside) == 9  # 3 range words + 2 title lines of 3 words
    range_words = [w for w in inside if w[4] in ("kM30+087", "-", "km32+000")]
    assert sorted(w[7] for w in range_words) == [0, 1, 2]  # word_no order
    assert len({(w[5], w[6]) for w in range_words}) == 1  # ONE pymupdf line
    texts = [w[4] for w in sorted(inside, key=lambda w: (w[1], w[0]))]
    dash, start, end = texts.index("-"), texts.index("kM30+087"), texts.index("km32+000")
    assert not (abs(dash - start) == 1 and abs(dash - end) == 1)

    assert proposal["original"] is None
    assert proposal["station"] is None
    assert proposal["provenance"] == "none"
    assert not (run_dir / "approvals.json").exists()
    assert sha256_file(src) == _manifest(run_dir)["sources"][0]["sha256"]  # D-01


def test_station_proposal_skips_title_block_numerals(tmp_path):
    """G-07-7 condition B (D-16): after the title-block range is dropped, the
    leftover bare-int numerals 1 / 13 / 2025 are NOT word-proposed as the
    section identity — the user must supply --station (D-03). The bare-int
    grammar itself stays in parse_station so --station 1 keeps working
    (station.py is not modified)."""
    from kcs_core import pdfimg

    src = _range_pdf(
        tmp_path / "num.pdf",
        [
            (80, 400, "Km30+087 - Km32+000"),
            (100, 410, "1"),
            (110, 420, "13"),
            (120, 430, "2025"),
        ],
    )
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    assert proposal["original"] is None  # not 1, not 13, not 2025
    assert proposal["station"] is None
    assert proposal["provenance"] == "none"
    st = parse_station("1")  # the keep-filter is word-proposal only
    assert isinstance(st, Station)
    assert str(st.metres) == "1"
    assert sha256_file(src) == _manifest(run_dir)["sources"][0]["sha256"]  # D-01


def test_source_bytes_unchanged_after_pages(tmp_path):
    """Source PDF and PNG sha256 after list_pages equals the run.json recorded
    hash — extraction is read-only (T-07-03, ING-01)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    pdfimg.list_pages(run_dir, src)
    assert sha256_file(src) == _manifest(run_dir)["sources"][0]["sha256"]

    scan = tmp_path / "scan.png"
    scan.write_bytes(_png_bytes())
    run_dir2 = start_run(tmp_path, [scan])
    pdfimg.list_pages(run_dir2, scan)
    assert sha256_file(scan) == _manifest(run_dir2)["sources"][0]["sha256"]


def test_unrecorded_source_refused(tmp_path):
    """WR-02/T-08-02: a PDF ingest op refuses any existing-but-unrecorded path —
    the aggregate PdfImgError names the path and the next action (register it
    via kcs start); sources are hash-locked, so a file that never entered
    run.json can never feed quantities."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    stranger = _synthetic_pdf(tmp_path / "stranger.pdf")
    with pytest.raises(pdfimg.PdfImgError) as ei:
        pdfimg.list_pages(run_dir, stranger)
    assert any("stranger.pdf" in e for e in ei.value.errors)
    assert any("kcs start" in e for e in ei.value.errors)
    # a recorded source still lists fine
    pages = pdfimg.list_pages(run_dir, src)
    assert [p["page"] for p in pages] == [0, 1]


def test_pymupdf_runtime_import():
    """pymupdf is a runtime dependency (07-01 moved the pin); the installed
    distribution stays on the 1.28 line (T-07-SC)."""
    from importlib.metadata import version

    import pymupdf

    v = version("pymupdf")
    assert v.startswith("1.28"), v