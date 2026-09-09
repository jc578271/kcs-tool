"""ING-05 Wave 0: calibration derivation and validation (D-05, D-06, D-07,
D-08, T-07-02).

All imports of kcs_core.pdfimg live inside test functions so collection
succeeds while 07-02..07-03 are still unwritten (Nyquist Wave 0). Calibration
math contract from 07-02-PLAN.md interfaces: s_h = real_distance /
dist(h1, h2); s_v = real_delta_elev / |v1.y - v2.y|; offset = s_h * (x -
x_tim); elevation = elev_datum + s_v * (y_datum - y) — all Decimal, page y
grows downward so the flip is explicit. No pixels/points/DPI value is ever a
metre by default (D-05).
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.run import sha256_file, start_run

RECT = (70, 380, 260, 520)
RECT_B = (300, 380, 500, 520)  # second region on the same page (D-07)
H_ANCHORS = [(100, 500), (200, 500)]  # real 10 m apart -> s_h 0.1 m/pt
V_ANCHORS = [(80, 400), (80, 500)]  # real 10 m apart -> s_v 0.1 m/pt
TIM = (100, 500)
DATUM = (100, 500)
DATUM_ELEV = "100"
RV = "Nguyen Van A"


def _cal_kwargs(**overrides):
    """Canonical tracer calibration marks for derive_calibration."""
    kwargs = dict(
        page=0,
        region=RECT,
        h_anchors=H_ANCHORS,
        real_distance="10",
        v_anchors=V_ANCHORS,
        real_delta="10",
        tim=TIM,
        datum=DATUM,
        datum_elev=DATUM_ELEV,
    )
    kwargs.update(overrides)
    return kwargs


def _synthetic_pdf(path: Path, pages: int = 2, texts=("Km30+620", "Km30+640")) -> Path:
    """Two-page vector PDF with known geometry and station words (07-02
    interfaces block; no sample-DWG numbers, D-16)."""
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


def _pts(path) -> list[tuple[Decimal, Decimal]]:
    return [(Decimal(str(x)), Decimal(str(y))) for x, y in path["points"]]


def _pick(paths, first, last) -> str:
    """Select a candidate path id by its endpoint geometry — how a user reads
    the overlay; order-independent so tests never depend on stream order."""
    f = (Decimal(str(first[0])), Decimal(str(first[1])))
    l = (Decimal(str(last[0])), Decimal(str(last[1])))
    for p in paths:
        pts = _pts(p)
        if pts and pts[0] == f and pts[-1] == l:
            return p["id"]
    raise AssertionError(f"no candidate path from {first} to {last}")


def _picks(paths) -> list[dict]:
    """The four tracer picks: existing, design, and the two closures."""
    return [
        {"path_id": _pick(paths, (100, 500), (200, 500)), "role": "existing", "confidence": "high"},
        {"path_id": _pick(paths, (100, 480), (200, 480)), "role": "design", "confidence": "high"},
        {"path_id": _pick(paths, (100, 500), (100, 480)), "role": "closure", "confidence": "high"},
        {"path_id": _pick(paths, (200, 500), (200, 480)), "role": "closure", "confidence": "high"},
    ]


def test_hv_scales_independent_decimal(tmp_path):
    """Two H anchors plus real distance and two V anchors plus real delta give
    s_h and s_v as independent Decimal strings; they differ when the H and V
    page distances differ (D-05)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal = pdfimg.derive_calibration(
        run_dir,
        src,
        **_cal_kwargs(region=region["rect"], v_anchors=[(80, 400), (80, 450)]),
    )
    assert isinstance(cal["s_h"], str)
    assert isinstance(cal["s_v"], str)
    assert Decimal(cal["s_h"]) == Decimal("0.1")  # 10 m over 100 page points
    assert Decimal(cal["s_v"]) == Decimal("0.2")  # 10 m over 50 page points
    assert Decimal(cal["s_h"]) != Decimal(cal["s_v"])


def test_transform_y_flip(tmp_path):
    """Engineering elevation increases when page y decreases (page space grows
    downward, elevation grows upward — D-05, D-06)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal = pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=region["rect"]))
    paths = pdfimg.propose_paths(run_dir, src, 0, region["rect"])
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    summary = pdfimg.normalize_to_engineering(
        run_dir, src, 0, region["rect"], cal, _picks(paths), proposal
    )
    tf = summary["transform"]
    assert {"page_space", "y_flip", "s_h", "s_v", "tim", "datum"} <= set(tf)
    assert tf["y_flip"] is True
    existing = summary["entities"][_picks(paths)[0]["path_id"]]
    assert [Decimal(p["x"]) for p in existing["points"]] == [Decimal("0"), Decimal("10")]
    # the existing line sits ON the datum y=500 -> elevation 100
    assert [Decimal(p["y"]) for p in existing["points"]] == [Decimal("100"), Decimal("100")]
    design = summary["entities"][_picks(paths)[1]["path_id"]]
    # the design line sits at y=480, ABOVE the datum in engineering metres
    assert [Decimal(p["y"]) for p in design["points"]] == [Decimal("102"), Decimal("102")]


def test_fail_closed_zero_distance(tmp_path):
    """Coincident H anchors give a zero page distance: PdfImgError aggregates
    the problem and no default scale is persisted (D-05)."""
    from kcs_core import pdfimg
    from kcs_core.pdfimg import PdfImgError

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    with pytest.raises(PdfImgError) as ei:
        pdfimg.derive_calibration(
            run_dir,
            src,
            **_cal_kwargs(
                region=region["rect"], h_anchors=[(100, 500), (100, 500)]
            ),
        )
    assert ei.value.errors
    assert not list(run_dir.rglob("calibration*.json"))


def test_fail_closed_anchor_outside_region(tmp_path):
    """An anchor outside the section region fails closed (D-05, D-07)."""
    from kcs_core import pdfimg
    from kcs_core.pdfimg import PdfImgError

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    with pytest.raises(PdfImgError) as ei:
        pdfimg.derive_calibration(
            run_dir,
            src,
            **_cal_kwargs(
                region=region["rect"], h_anchors=[(1000, 500), (200, 500)]
            ),
        )
    assert ei.value.errors
    assert not list(run_dir.rglob("calibration*.json"))


def test_fail_closed_coincident_anchors(tmp_path):
    """Coincident V anchors fail closed like the horizontal pair (D-05)."""
    from kcs_core import pdfimg
    from kcs_core.pdfimg import PdfImgError

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    with pytest.raises(PdfImgError) as ei:
        pdfimg.derive_calibration(
            run_dir,
            src,
            **_cal_kwargs(region=region["rect"], v_anchors=[(80, 400), (80, 400)]),
        )
    assert ei.value.errors
    assert not list(run_dir.rglob("calibration*.json"))


def test_fail_closed_same_y_v_anchors(tmp_path):
    """Two DISTINCT V anchors sharing one y give a zero vertical page delta:
    PdfImgError names the zero delta and D-05 and nothing is persisted (D-05,
    CR-01) — same-y does not escape the way identical points do not."""
    from kcs_core import pdfimg
    from kcs_core.pdfimg import PdfImgError

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    with pytest.raises(PdfImgError) as ei:
        pdfimg.derive_calibration(
            run_dir,
            src,
            **_cal_kwargs(region=region["rect"], v_anchors=[(80, 400), (81, 400)]),
        )
    assert ei.value.errors
    assert any("vertical page delta is zero" in e for e in ei.value.errors)
    assert any("D-05" in e for e in ei.value.errors)
    assert not list(run_dir.rglob("calibration*.json"))


def test_section_local_calibration(tmp_path):
    """Two regions on one page keep distinct s_h/s_v/tim/datum — appearance or
    placement never authorizes sharing a scale (D-07)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region_a = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal_a = pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=region_a["rect"]))
    region_b = pdfimg.mark_region(run_dir, src, 0, RECT_B)
    cal_b = pdfimg.derive_calibration(
        run_dir,
        src,
        **_cal_kwargs(
            region=region_b["rect"],
            h_anchors=[(320, 500), (420, 500)],
            real_distance="5",
            v_anchors=[(320, 400), (320, 500)],
            tim=(320, 500),
            datum=(320, 500),
            datum_elev="90",
        ),
    )
    assert Decimal(cal_a["s_h"]) == Decimal("0.1")
    assert Decimal(cal_b["s_h"]) == Decimal("0.05")
    assert Decimal(cal_a["s_h"]) != Decimal(cal_b["s_h"])
    assert Decimal(cal_a["tim"][0]) != Decimal(cal_b["tim"][0])
    assert Decimal(cal_a["datum_elev"]) != Decimal(cal_b["datum_elev"])


def test_pixels_not_metres(tmp_path):
    """A raster page.rect matching px x 72/96 is recorded as page-space
    evidence (page_rect, pixel dims, px/pt factor) and the scale still comes
    only from the marked anchors — page points are never metres (D-05)."""
    import pymupdf

    from kcs_core import pdfimg

    png = _png_bytes()
    src = tmp_path / "scan.png"
    src.write_bytes(png)
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, (60, 280, 260, 420))
    cal = pdfimg.derive_calibration(
        run_dir,
        src,
        page=0,
        region=region["rect"],
        h_anchors=[(100, 400), (200, 400)],
        real_distance="10",
        v_anchors=[(80, 300), (80, 400)],
        real_delta="10",
        tim=(100, 400),
        datum=(100, 400),
        datum_elev="100",
    )
    imgdoc = pymupdf.open(stream=png, filetype="png")
    rect = imgdoc[0].rect
    ps = cal["page_space"]
    assert [Decimal(v) for v in ps["page_rect"]] == [
        Decimal(str(rect.width)),
        Decimal(str(rect.height)),
    ]
    assert [int(v) for v in ps["pixels"]] == [800, 600]
    assert Decimal(str(ps["px_pt_factor"])) * Decimal(800) == Decimal(str(rect.width))
    assert Decimal(cal["s_h"]) == Decimal("0.1")
    # 100 page points are 10 engineering metres, not 100 and not 600
    assert Decimal(cal["s_h"]) * Decimal(100) == Decimal("10")
    assert Decimal(cal["s_h"]) != Decimal(str(rect.width))


def test_tim_mark_required(tmp_path):
    """Omitting the tim mark fails closed; the crop midpoint is never
    substituted (D-06)."""
    from kcs_core import pdfimg
    from kcs_core.pdfimg import PdfImgError

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    with pytest.raises(PdfImgError) as ei:
        pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=region["rect"], tim=None))
    assert any("tim" in e.lower() for e in ei.value.errors)
    assert not list(run_dir.rglob("calibration*.json"))


def test_external_value_needs_image_anchor(tmp_path):
    """A real distance from another identified document is evidence beside
    marked anchors (path, sha256, locator, kind); omitting the page-space
    anchors still fails closed — an external number never licenses guessing a
    blurred point (D-08)."""
    from kcs_core import pdfimg
    from kcs_core.pdfimg import PdfImgError

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    note = tmp_path / "dimension_note.csv"
    note.write_text("label,value\nhorizontal_distance,10\n", encoding="utf-8")
    run_dir = start_run(tmp_path, [src, note])  # external doc is a hashed source
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal = pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=region["rect"]))
    with pytest.raises(PdfImgError) as ei:
        pdfimg.derive_calibration(
            run_dir, src, **_cal_kwargs(region=region["rect"], h_anchors=None)
        )
    assert ei.value.errors
    cal2 = pdfimg.attach_external_measure(
        run_dir, cal, note, "page 1", "horizontal_distance"
    )
    ev = cal2["evidence"]["external"]
    assert ev["path"] == str(note)
    assert ev["sha256"] == sha256_file(note)
    assert ev["locator"] == "page 1"
    assert ev["kind"] == "horizontal_distance"
    assert Decimal(cal2["real_distance"]) == Decimal("10")
    assert Decimal(cal2["s_h"]) == Decimal("0.1")


def _ops_anchors() -> str:
    """The tracer calibration anchors as the ops anchors JSON argument."""
    return json.dumps(
        {
            "h": [[100, 500], [200, 500]],
            "real_distance": "10",
            "v": [[80, 400], [80, 500]],
            "real_delta": "10",
            "tim": [100, 500],
            "datum": [100, 500],
            "datum_elev": "100",
        }
    )


def _wordless_pdf(path: Path) -> Path:
    """A vector PDF whose page carries the tracer lines but NO text — words
    propose no station, so the user must supply one (D-03)."""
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
    doc.save(path)
    doc.close()
    return path


def test_calibrate_cli_station_overrides_proposal(tmp_path, monkeypatch):
    """kcs pdf --calibrate forwards --station into op_pdf_calibration_propose:
    on a scan-like page with no inside station words the explicit station wins
    and the calibration lands on the derived id pdf-p0-30620.json (D-03,
    G-07-4)."""
    from kcs_cli.main import main

    src = _wordless_pdf(tmp_path / "scan.pdf")
    run_dir = start_run(tmp_path, [src])
    monkeypatch.chdir(tmp_path)
    rc = main(
        [
            "pdf",
            "--calibrate",
            "--run",
            run_dir.name,
            "--source",
            str(src),
            "--page",
            "0",
            "--rect",
            "70,380,260,520",
            "--section",
            "30620",
            "--station",
            "Km30+620",
            "--anchors",
            _ops_anchors(),
        ]
    )
    assert rc == 0
    target = run_dir / "pdf" / "calibration" / "pdf-p0-30620.json"
    assert target.is_file()
    stored = json.loads(target.read_text(encoding="utf-8"))
    assert stored["section"] == "pdf-p0-30620"
    assert stored["station"] and stored["station"]["original"] == "Km30+620"
    assert not (run_dir / "pdf" / "calibration" / "30620.json").exists()


def test_calibrate_normalizes_bare_section_id(tmp_path):
    """--calibrate --section 30620 (bare canonical) writes the DERIVED id
    pdf-p0-30620.json — never a bare-canonical twin — and the triple summary
    names the derived id plus the normalization; --approve-calibration with the
    bare id resolves the derived file and tokens the STORED derived section;
    --geometry with the derived id loads that one calibration file (G-07-4,
    D-14, T-07-14)."""
    from kcs_core import ops, pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_pdf_calibration_propose(
        str(run_dir), str(src), 0, "30620", RECT, anchors=_ops_anchors()
    )
    assert env["status"] == "ok", env
    assert set(env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    derived = run_dir / "pdf" / "calibration" / "pdf-p0-30620.json"
    assert derived.is_file()
    assert not (run_dir / "pdf" / "calibration" / "30620.json").exists()
    stored = json.loads(derived.read_text(encoding="utf-8"))
    assert stored["section"] == "pdf-p0-30620"
    assert stored["station"]["canonical_id"] == "30620"
    assert "pdf-p0-30620" in env["data"]["summary"]
    assert "30620" in env["data"]["summary"]  # the note names the input id too
    assert env["checkpoints"][0]["section_id"] == "pdf-p0-30620"

    approved = ops.op_pdf_calibration_approve(str(run_dir), section="30620", reviewer=RV)
    assert approved["status"] == "ok", approved
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert rows[-1]["gate"] == "pdf_calibration"
    assert rows[-1]["section"] == "pdf-p0-30620"

    paths = pdfimg.propose_paths(run_dir, src, 0, RECT)
    prop = ops.op_pdf_geometry_propose(
        str(run_dir),
        str(src),
        0,
        RECT,
        json.dumps(_picks(paths)),
        section="pdf-p0-30620",
        station="Km30+620",
    )
    assert prop["status"] == "ok", prop
    assert (run_dir / "summaries" / "pdf-p0-30620.json").is_file()


def test_calibrate_rejects_mismatched_section_station(tmp_path):
    """A --section naming a DIFFERENT canonical station fails closed: one
    error envelope naming both ids and no calibration file written (D-03,
    T-07-14)."""
    from kcs_core import ops

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_pdf_calibration_propose(
        str(run_dir), str(src), 0, "pdf-p0-30087", RECT, anchors=_ops_anchors()
    )
    assert env["status"] == "error", env
    joined = " ".join(env["errors"])
    assert "pdf-p0-30087" in joined
    assert "pdf-p0-30620" in joined
    assert not (run_dir / "pdf" / "calibration" / "pdf-p0-30087.json").exists()
    assert not (run_dir / "pdf" / "calibration" / "pdf-p0-30620.json").exists()