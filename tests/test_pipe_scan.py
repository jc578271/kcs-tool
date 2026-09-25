"""Quick task 260925-f9a: circular-culvert (cống tròn) raster scan and the
confirmed-pipe volume. Synthetic fixtures only — the 38 MB
templates/cong_tron sample is never opened."""

import json
from decimal import Decimal
from pathlib import Path

import pymupdf
import pytest

from kcs_core.pdfimg import PdfImgError
from kcs_core.pipe_scan import PIPE_PI, PipeScanError, save_rows, scan_raster, volume
from kcs_core.run import sha256_file, start_run


def _image_only_pdf(path: Path) -> Path:
    """An embedded image with no text and no drawings: image_or_scan (PDF-02)."""
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    pix = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 300, 300))
    page.insert_image(pymupdf.Rect(400, 200, 700, 500), pixmap=pix)
    doc.save(path)
    doc.close()
    return path


def _text_only_pdf(path: Path) -> Path:
    """Text and no image: never image_or_scan."""
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((72, 72), "cong tron")
    doc.save(path)
    doc.close()
    return path


_CONFIRMED = {
    "row_id": "r1",
    "confirmed": True,
    "scale": "1:100",
    "inner_diameter_m": "1",
    "wall_thickness_m": "0.1",
    "length_m": "10",
    "count": "1",
}
_UNCONFIRMED = {**_CONFIRMED, "row_id": "r2", "confirmed": False}
# outer 1.2 m, inner 1 m: (PI/4) * (outer^2 - inner^2) * length * count
_EXPECTED_TOTAL = str(PIPE_PI * Decimal("0.44") / Decimal(4) * Decimal("10"))


def test_scan_then_volume_uses_only_confirmed_row(tmp_path):
    pdf = _image_only_pdf(tmp_path / "scan.pdf")
    before = sha256_file(pdf)
    run_dir = start_run(tmp_path, [pdf])

    inv = scan_raster(run_dir, pdf)

    assert len(inv["pages"]) == 1
    page = inv["pages"][0]
    assert page["class"] == "image_or_scan"
    assert page["metres"] is None
    assert page["word_count"] == 0
    assert page["pixel_width"] == 842 and page["pixel_height"] == 595
    assert Decimal(page["pdf_width_pt"]) == Decimal("842")
    assert Decimal(page["pdf_height_pt"]) == Decimal("595")
    assert inv["pixels_are_metres"] is False

    png = Path(page["png"])
    assert png == run_dir / "culvert" / "pipe_scan" / "pages" / "p0.png"
    assert png.resolve().is_relative_to(run_dir.resolve())
    assert png.exists()
    assert list((run_dir / "culvert" / "pipe_scan" / "pages").glob("*.png")) == [png]
    assert (run_dir / "culvert" / "pipe_scan" / "inventory.json").exists()
    assert sha256_file(pdf) == before  # source bytes untouched

    save_rows(run_dir, [_CONFIRMED, _UNCONFIRMED])
    vol = volume(run_dir)

    assert vol["included"] == [{"row_id": "r1", "volume_m3": _EXPECTED_TOTAL}]
    assert vol["excluded"] == [{"row_id": "r2", "reason": "not_confirmed"}]
    assert vol["total_m3"] == _EXPECTED_TOTAL
    assert (run_dir / "culvert" / "pipe_scan" / "volume.json").exists()


def test_lone_unconfirmed_row_leaves_total_null(tmp_path):
    pdf = _image_only_pdf(tmp_path / "scan.pdf")
    run_dir = start_run(tmp_path, [pdf])

    save_rows(run_dir, [_UNCONFIRMED])
    vol = volume(run_dir)

    assert vol["included"] == []
    assert vol["excluded"] == [{"row_id": "r2", "reason": "not_confirmed"}]
    assert vol["total_m3"] is None


def test_unrecorded_source_is_refused_and_writes_nothing(tmp_path):
    recorded = _image_only_pdf(tmp_path / "recorded.pdf")
    stray = _image_only_pdf(tmp_path / "stray.pdf")
    run_dir = start_run(tmp_path, [recorded])

    with pytest.raises(PdfImgError):
        scan_raster(run_dir, stray)

    assert not (run_dir / "culvert" / "pipe_scan").exists()


def test_text_only_page_is_not_image_or_scan(tmp_path):
    pdf = _text_only_pdf(tmp_path / "text.pdf")
    run_dir = start_run(tmp_path, [pdf])

    inv = scan_raster(run_dir, pdf)

    page = inv["pages"][0]
    assert page["class"] != "image_or_scan"
    assert page["png"] is None
    assert page["metres"] is None
    assert not (run_dir / "culvert" / "pipe_scan" / "pages").exists()


def test_row_id_with_separator_writes_no_rows(tmp_path):
    pdf = _image_only_pdf(tmp_path / "scan.pdf")
    run_dir = start_run(tmp_path, [pdf])
    rows_path = run_dir / "culvert" / "pipe_scan" / "rows.json"

    with pytest.raises(PipeScanError):
        save_rows(run_dir, [{**_CONFIRMED, "row_id": "a/b"}])
    assert not rows_path.exists()

    with pytest.raises(PipeScanError):
        save_rows(run_dir, [{**_CONFIRMED, "row_id": ".."}])
    assert not rows_path.exists()


def test_cli_pipe_scan_rows_volume_round_trip(tmp_path, capsys):
    from kcs_cli.main import main

    pdf = _image_only_pdf(tmp_path / "scan.pdf")
    stray = _image_only_pdf(tmp_path / "stray.pdf")
    run_dir = start_run(tmp_path, [pdf])

    assert main(["pipe", "--run", str(run_dir), "--scan", "--source", str(pdf)]) == 0
    assert (
        main(
            [
                "pipe",
                "--run",
                str(run_dir),
                "--rows",
                json.dumps([_CONFIRMED, _UNCONFIRMED]),
            ]
        )
        == 0
    )
    assert main(["pipe", "--run", str(run_dir), "--volume"]) == 0
    capsys.readouterr()

    payload = json.loads(
        (run_dir / "culvert" / "pipe_scan" / "volume.json").read_text(encoding="utf-8")
    )
    assert payload["total_m3"] == _EXPECTED_TOTAL
    assert payload["included"] == [{"row_id": "r1", "volume_m3": _EXPECTED_TOTAL}]

    assert main(["pipe", "--run", str(run_dir), "--scan", "--source", str(stray)]) == 1
