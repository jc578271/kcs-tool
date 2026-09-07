"""ING-05 Wave 0: confirmed PDF sections produce the same area and AEA volume
kinds as the DWG path through the unchanged kernel (ING-05 criterion 3, D-05,
D-09).

All imports of kcs_core.pdfimg / op_pdf_* live inside test functions so
collection succeeds while 07-02..07-03 are still unwritten (Nyquist Wave 0).
The tracer geometry is the 07-02 contract (no sample-DWG numbers, D-16):
existing (100,500)-(200,500), design (100,480)-(200,480), closures at x=100
and x=200 between y=500 and y=480 -> engineering 10 m x 2 m = 20 m2
existing-design per section. The bridge owns NO second volume formula:
pdf_areas_table packs confirmed kind totals into a TabularTable (reconcile
_remaining_table precedent) and calc.compute_aea owns interval math.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.area import compute_areas, compute_section_areas
from kcs_core.run import sha256_file, start_run

RECT = (70, 380, 260, 520)
H_ANCHORS = [(100, 500), (200, 500)]
V_ANCHORS = [(80, 400), (80, 500)]
TIM = (100, 500)
DATUM = (100, 500)
DATUM_ELEV = "100"
RV = "Nguyen Van A"


def _cal_kwargs(**overrides):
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
    interfaces; no sample-DWG numbers, D-16)."""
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
    return [
        {"path_id": _pick(paths, (100, 500), (200, 500)), "role": "existing", "confidence": "high"},
        {"path_id": _pick(paths, (100, 480), (200, 480)), "role": "design", "confidence": "high"},
        {"path_id": _pick(paths, (100, 500), (100, 480)), "role": "closure", "confidence": "high"},
        {"path_id": _pick(paths, (200, 500), (200, 480)), "role": "closure", "confidence": "high"},
    ]


def _confirm_pdf_section(run_dir: Path, src: Path, page: int, reviewer: str = RV):
    """Core-direct equivalent of the D-14 two-step approval on one PDF
    section (mirrors the geometry-token contract in tests/test_pdf_geometry.py)."""
    from kcs_core import pdfimg
    from kcs_core.result import write_approvals, write_summary

    region = pdfimg.mark_region(run_dir, src, page, RECT)
    cal = pdfimg.derive_calibration(
        run_dir, src, **_cal_kwargs(page=page, region=region["rect"])
    )
    paths = pdfimg.propose_paths(run_dir, src, page, region["rect"])
    proposal = pdfimg.propose_station(run_dir, src, page, region)
    summary = pdfimg.normalize_to_engineering(
        run_dir, src, page, region["rect"], cal, _picks(paths), proposal
    )
    sid = summary["section_id"]
    approved = dict(summary, units_confirmed=True)  # the geometry-approval write
    write_summary(run_dir, sid, approved)
    write_approvals(run_dir, pdfimg.calibration_token(sid, approved["calibration"], reviewer=reviewer))
    write_approvals(run_dir, pdfimg.geometry_token(sid, approved, reviewer=reviewer))
    return sid, approved


def _confirmed_two_section_run(tmp_path) -> Path:
    """A run with both PDF sections (Km30+620, Km30+640) confirmed and
    areas.json written — the pdf_areas_table input."""
    from kcs_core.result import write_areas

    src = _synthetic_pdf(tmp_path / "sections.pdf")
    run_dir = start_run(tmp_path, [src])
    _confirm_pdf_section(run_dir, src, 0)
    _confirm_pdf_section(run_dir, src, 1)
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "complete"
    assert payload["totals"]["existing-design"] == "40"
    write_areas(run_dir, payload)
    return run_dir


def test_kinds_via_compute_section_areas(tmp_path):
    """A confirmed PDF summary produces existing-design (and the other
    available kinds) through the unchanged area.compute_section_areas — no
    second area kernel (ING-05 criterion 3, D-09)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    sid, summary = _confirm_pdf_section(run_dir, src, 0)
    kinds = compute_section_areas(run_dir, sid)
    by_kind = {a.kind: a for a in kinds}
    assert "existing-design" in by_kind
    ed = by_kind["existing-design"]
    assert ed.status == "approved"
    assert ed.total == Decimal("20")
    # kinds with no confirmed lines stay named-unavailable, never a zero
    assert by_kind["existing-asbuilt"].status == "unavailable"
    assert by_kind["k95"].status == "unavailable"
    # the whole flow was read-only on the source
    assert sha256_file(src) == _manifest_sha(run_dir)


def _manifest_sha(run_dir: Path) -> str:
    import json

    return json.loads((run_dir / "run.json").read_text(encoding="utf-8"))["sources"][0][
        "sha256"
    ]


def test_bridge_compute_aea(tmp_path):
    """pdf_areas_table packs the confirmed kind totals into a TabularTable and
    calc.compute_aea owns the interval math: V = L * (A1 + A2) / 2 over
    Km30+620..Km30+640 (ING-05 criterion 3)."""
    from kcs_core import pdfimg
    from kcs_core.calc import compute_aea

    run_dir = _confirmed_two_section_run(tmp_path)
    table = pdfimg.pdf_areas_table(run_dir)
    result = compute_aea(table, "Km30+620", "Km30+640", series=["existing-design"])
    interval = result.intervals["existing-design"][0]
    assert interval.a1 == Decimal("20")
    assert interval.a2 == Decimal("20")
    assert interval.volume == Decimal("20") * (Decimal("20") + Decimal("20")) / Decimal("2")
    assert str(result.totals_displayed["existing-design"]) == "400.00"


def test_two_station_aea_interval(tmp_path):
    """The two-station interval keeps the canonical AEA shape: one interval of
    actual station difference 20 m with the endpoint areas as its operands
    (ING-05 criterion 3, D-08 parity with the DWG path)."""
    from kcs_core import pdfimg
    from kcs_core.calc import compute_aea

    run_dir = _confirmed_two_section_run(tmp_path)
    table = pdfimg.pdf_areas_table(run_dir)
    result = compute_aea(table, "Km30+620", "Km30+640", series=["existing-design"])
    intervals = result.intervals["existing-design"]
    assert len(intervals) == 1
    iv = intervals[0]
    assert iv.from_m == Decimal("30620")
    assert iv.to_m == Decimal("30640")
    assert iv.length == Decimal("20")
    assert iv.volume == Decimal("400")  # 20 * (20 + 20) / 2


def test_unconfirmed_volume_refused(tmp_path):
    """op_pdf_volume is not status ok and writes no volume.json when the
    requested section lacks a valid geometry token (ING-05 criterion 2, D-14)."""
    from kcs_core import pdfimg
    from kcs_core.ops import op_pdf_volume
    from kcs_core.result import write_summary

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal = pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=region["rect"]))
    paths = pdfimg.propose_paths(run_dir, src, 0, region["rect"])
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    summary = pdfimg.normalize_to_engineering(
        run_dir, src, 0, region["rect"], cal, _picks(paths), proposal
    )
    write_summary(run_dir, summary["section_id"], summary)  # proposal only, no tokens
    env = op_pdf_volume(str(run_dir), "Km30+620", "Km30+640")
    assert env["status"] != "ok"
    assert env["errors"]
    assert not (run_dir / "volume.json").exists()
    # the same refusal holds before any section was prepared at all
    run_dir2 = start_run(tmp_path, [_synthetic_pdf(tmp_path / "bare.pdf")])
    env2 = op_pdf_volume(str(run_dir2), "Km30+620", "Km30+640")
    assert env2["status"] != "ok"
    assert env2["errors"]


def test_pdf_asbuilt_and_k_kinds_compute(tmp_path):
    """G-07-5 (D-09, ING-05 criterion 3): picked as-built and k-boundary roles
    compute through compute_section_areas — not_applicable lists a role only
    when it has no picks, k_regions holds the k95 and k98 regions sharing the
    k-boundary handles, and the source PDF bytes stay identical (D-01)."""
    import pymupdf

    from kcs_core import pdfimg
    from kcs_core.result import write_approvals, write_summary

    src = tmp_path / "kinds.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    shape = page.new_shape()
    for a, b in (
        ((100, 500), (200, 500)),  # existing line
        ((100, 480), (200, 480)),  # design line
        ((100, 490), (200, 490)),  # as-built line
        ((100, 500), (100, 480)),  # closure at x=100
        ((200, 500), (200, 480)),  # closure at x=200
        # K boundary ring: a closed square at (110,450)-(130,470)
        ((110, 450), (130, 450)),
        ((130, 450), (130, 470)),
        ((130, 470), (110, 470)),
        ((110, 470), (110, 450)),
        ((80, 400), (80, 500)),  # vertical anchor line
    ):
        shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
        shape.finish(color=(0, 0, 0), width=1)
        shape.commit()
    page.insert_text((80, 395), "Km30+620", fontsize=10)
    doc.save(src)
    doc.close()

    run_dir = start_run(tmp_path, [src])
    before = sha256_file(src)
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal = pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=region["rect"]))
    paths = pdfimg.propose_paths(run_dir, src, 0, region["rect"])
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    picks = [
        {"path_id": _pick(paths, (100, 500), (200, 500)), "role": "existing", "confidence": "high"},
        {"path_id": _pick(paths, (100, 480), (200, 480)), "role": "design", "confidence": "high"},
        {"path_id": _pick(paths, (100, 490), (200, 490)), "role": "as-built", "confidence": "high"},
        {"path_id": _pick(paths, (100, 500), (100, 480)), "role": "closure", "confidence": "high"},
        {"path_id": _pick(paths, (200, 500), (200, 480)), "role": "closure", "confidence": "high"},
        {"path_id": _pick(paths, (110, 450), (130, 450)), "role": "k-boundary", "confidence": "high"},
        {"path_id": _pick(paths, (130, 450), (130, 470)), "role": "k-boundary", "confidence": "high"},
        {"path_id": _pick(paths, (130, 470), (110, 470)), "role": "k-boundary", "confidence": "high"},
        {"path_id": _pick(paths, (110, 470), (110, 450)), "role": "k-boundary", "confidence": "high"},
    ]
    summary = pdfimg.normalize_to_engineering(
        run_dir, src, 0, region["rect"], cal, picks, proposal
    )
    # picked roles are not claimed not-applicable
    assert "as-built" not in summary["not_applicable"]
    assert "k-boundary" not in summary["not_applicable"]
    k_regions = summary["k_regions"]
    assert [r["class"] for r in k_regions] == ["k95", "k98"]
    assert [r["region_id"] for r in k_regions] == ["k95-30620", "k98-30620"]
    assert all(r["handles"] == summary["roles"]["k-boundary"] for r in k_regions)

    sid = summary["section_id"]
    approved = dict(summary, units_confirmed=True)
    write_summary(run_dir, sid, approved)
    write_approvals(run_dir, pdfimg.calibration_token(sid, approved["calibration"], reviewer=RV))
    write_approvals(run_dir, pdfimg.geometry_token(sid, approved, reviewer=RV))
    by_kind = {a.kind: a for a in compute_section_areas(run_dir, sid)}
    for kind, expected in (
        ("existing-design", "20"),
        ("existing-asbuilt", "10"),
        ("design-asbuilt", "10"),
        ("k95", "4"),
        ("k98", "4"),
    ):
        a = by_kind[kind]
        assert a.status == "approved", (kind, a.status, a.unavailable_reason)
        assert a.total > Decimal(0)
        assert a.total == Decimal(expected)
    assert sha256_file(src) == before  # source PDF bytes unchanged (D-01)