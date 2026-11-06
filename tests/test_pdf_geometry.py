"""ING-05 Wave 0: vector picks, raster drafts, two-step approval tokens, and
the unconfirmed-stays-uncomputed gates (D-04, D-09..D-15, T-07-01).

All imports of kcs_core.pdfimg and the op_pdf_* names live inside test
functions so collection succeeds while 07-02..07-03 are still unwritten
(Nyquist Wave 0 — pytest green is not required until then). Token contract
from 07-02: calibration_token hashes the calibration block (gate
pdf_calibration); geometry_token hashes the full summary including
calibration + calibration_hash (gate pdf_geometry); both appended to
approvals.json with explicit reviewer provenance (never the generic 'human').
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.area import AreaError, compute_areas, compute_section_areas
from kcs_core.profile import token_valid
from kcs_core.run import sha256_file, start_run

RECT = (70, 380, 260, 520)
RECT_B = (300, 380, 500, 520)  # second region on the same page (D-07)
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


# the tracer anchors as a --anchors JSON payload (s_h and s_v stay Decimal 0.1)
_TRACER_ANCHORS_JSON = json.dumps(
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
            # second cluster on the same page (D-07): a different region
            # (RECT_B) yields disjoint candidate ids, never p0-d0 again
            ((320, 500), (420, 500)),
            ((320, 480), (420, 480)),
            ((320, 500), (320, 480)),
            ((420, 500), (420, 480)),
            ((320, 400), (320, 500)),
        ):
            shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
            shape.finish(color=(0, 0, 0), width=1)
            shape.commit()
        page.insert_text((80, 395), texts[n], fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _lobe_pdf(path: Path) -> Path:
    """One-page vector PDF whose confirmed existing/design/closures polygonize
    to TWO lobes: the design line crosses the existing line at (150, 500), so
    the bowtie splits into two triangles (07-07 G-07-2). Tracer anchors keep
    s_h and s_v at Decimal 0.1; no sample-DWG numbers (D-16)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    shape = page.new_shape()
    for a, b in (
        ((100, 500), (200, 500)),  # existing line
        ((100, 480), (200, 520)),  # design: crosses existing at (150, 500)
        ((100, 500), (100, 480)),  # closure at x=100
        ((200, 500), (200, 520)),  # closure at x=200
        ((80, 400), (80, 500)),  # vertical anchor line
    ):
        shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
        shape.finish(color=(0, 0, 0), width=1)
        shape.commit()
    page.insert_text((80, 395), "Km30+620", fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _lobe_picks(paths) -> str:
    """The four endpoint-selected picks of the two-lobe fixture (never by dense
    index, D-09)."""
    return json.dumps(
        [
            {"path_id": _pick(paths, (100, 500), (200, 500)), "role": "existing", "confidence": "high"},
            {"path_id": _pick(paths, (100, 480), (200, 520)), "role": "design", "confidence": "high"},
            {"path_id": _pick(paths, (100, 500), (100, 480)), "role": "closure", "confidence": "high"},
            {"path_id": _pick(paths, (200, 500), (200, 520)), "role": "closure", "confidence": "high"},
        ]
    )


def _png_bytes(px_w: int = 800, px_h: int = 600) -> bytes:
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
    return [
        {"path_id": _pick(paths, (100, 500), (200, 500)), "role": "existing", "confidence": "high"},
        {"path_id": _pick(paths, (100, 480), (200, 480)), "role": "design", "confidence": "high"},
        {"path_id": _pick(paths, (100, 500), (100, 480)), "role": "closure", "confidence": "high"},
        {"path_id": _pick(paths, (200, 500), (200, 480)), "role": "closure", "confidence": "high"},
    ]


def _confirm_pdf_section(run_dir: Path, src: Path, page: int, reviewer: str = RV):
    """Core-direct equivalent of the D-14 two-step approval on one PDF
    section: normalize_to_engineering persists the summary proposal and the
    sections.json row (excluded False; a competing same-canonical section
    stays excluded True until select_primary_station, D-04); the approval step
    writes the geometry-approved summary (units_confirmed True) plus the two
    content-hashed tokens."""
    from kcs_core import pdfimg
    from kcs_core.result import write_approvals, write_summary

    region = pdfimg.mark_region(run_dir, src, page, RECT)
    cal = pdfimg.derive_calibration(
        run_dir, src, **_cal_kwargs(page=page, region=region["rect"])
    )
    paths = pdfimg.propose_paths(run_dir, src, page, region["rect"])
    picks = _picks(paths)
    proposal = pdfimg.propose_station(run_dir, src, page, region)
    summary = pdfimg.normalize_to_engineering(
        run_dir, src, page, region["rect"], cal, picks, proposal
    )
    sid = summary["section_id"]
    approved = dict(summary, units_confirmed=True)  # the geometry-approval write
    write_summary(run_dir, sid, approved)
    write_approvals(run_dir, pdfimg.calibration_token(sid, approved["calibration"], reviewer=reviewer))
    write_approvals(run_dir, pdfimg.geometry_token(sid, approved, reviewer=reviewer))
    return sid, approved, paths


def _approvals(run_dir: Path) -> list[dict]:
    path = run_dir / "approvals.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def test_vector_ids_no_stroke_role(tmp_path):
    """Candidate ids are namespaced by the source sha256 prefix, the page and
    the Decimal rect slug — stable across calls and disjoint across rects, so
    two regions on one page never share a handle (D-07, D-09); stroke
    color/style survive as evidence and never assign a CAD role (D-09)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    paths = pdfimg.propose_paths(run_dir, src, 0, RECT)
    assert paths
    ids = [p["id"] for p in paths]
    assert len(ids) == len(set(ids))
    prefix = f"{sha256_file(src)[:8]}-p0-x70y380x260y520-d"
    assert ids == [f"{prefix}{i}" for i in range(len(paths))]
    again = pdfimg.propose_paths(run_dir, src, 0, RECT)
    assert [p["id"] for p in again] == ids  # stable across calls
    other = [p["id"] for p in pdfimg.propose_paths(run_dir, src, 0, RECT_B)]
    assert other
    assert not set(ids) & set(other)  # two rects on one page: disjoint (D-09)
    for p in paths:
        assert p.get("color") is not None  # style fields kept as evidence
        assert not p.get("role")  # no role inferred from stroke style


def test_geometry_stale_after_line_edit(tmp_path):
    """A line-only edit rewrites the summary: the old geometry token no longer
    validates while the calibration token still matches the unchanged
    calibration block, and no new geometry token is appended (D-11, D-14)."""
    from kcs_core import pdfimg
    from kcs_core.result import write_summary

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    sid, summary, paths = _confirm_pdf_section(run_dir, src, 0)
    old_geo = next(t for t in _approvals(run_dir) if t.get("gate") == "pdf_geometry")
    old_cal = next(t for t in _approvals(run_dir) if t.get("gate") == "pdf_calibration")
    data = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert token_valid(old_cal, data["calibration"])
    assert token_valid(old_geo, data)

    design_id = summary["roles"]["design"][0]
    pdfimg.edit_line_points(run_dir, sid, "design", [(100, 470), (200, 470)])
    data2 = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert data2["calibration_hash"] == data["calibration_hash"]  # calibration kept
    assert data2 != data
    # the edited design line renormalizes through the unchanged calibration
    de = data2["entities"][design_id]
    assert [Decimal(p["x"]) for p in de["points"]] == [Decimal("0"), Decimal("10")]
    assert [Decimal(p["y"]) for p in de["points"]] == [Decimal("103"), Decimal("103")]
    assert not token_valid(old_geo, data2)  # old geometry token stale (D-11)
    assert token_valid(old_cal, data2["calibration"])
    # the edit path appended no geometry token
    geo_rows = [
        t
        for t in _approvals(run_dir)
        if t.get("gate") == "pdf_geometry" and t.get("section") == sid
    ]
    assert len(geo_rows) == 1
    # compute stays paused until a fresh geometry approval (D-11)
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "paused"
    assert "totals" not in payload


def test_calibration_change_invalidates_geometry(tmp_path):
    """Changing an anchor produces a different calibration hash and a
    different full-summary hash: both the calibration and the geometry tokens
    stop validating (D-14)."""
    from kcs_core import pdfimg
    from kcs_core.result import write_summary

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    sid, summary, paths = _confirm_pdf_section(run_dir, src, 0)
    cal_tok = next(t for t in _approvals(run_dir) if t.get("gate") == "pdf_calibration")
    geo_tok = next(t for t in _approvals(run_dir) if t.get("gate") == "pdf_geometry")
    data = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert token_valid(cal_tok, data["calibration"])
    assert token_valid(geo_tok, data)

    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal2 = pdfimg.derive_calibration(
        run_dir,
        src,
        **_cal_kwargs(region=region["rect"], v_anchors=[(80, 400), (80, 460)]),
    )
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    summary2 = pdfimg.normalize_to_engineering(
        run_dir, src, 0, region["rect"], cal2, _picks(paths), proposal
    )
    assert Decimal(cal2["s_v"]) != Decimal(summary["calibration"]["s_v"])
    assert not token_valid(cal_tok, cal2)  # calibration token stale
    assert not token_valid(geo_tok, summary2)  # geometry token stale too (D-14)
    # nothing was written over the confirmed summary; on disk it still validates
    assert token_valid(cal_tok, data["calibration"])
    assert token_valid(geo_tok, data)


def test_unconfirmed_section_uncomputed(tmp_path):
    """Without the two-step approval the section stays paused: no approved
    totals and no numeric zero (ING-05 criterion 2, D-14)."""
    from kcs_core import pdfimg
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
    sid = summary["section_id"]
    assert summary["units_confirmed"] is False  # proposal, not geometry-approved
    write_summary(run_dir, sid, summary)
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "paused"
    assert "totals" not in payload
    assert sid not in payload["sections"]
    with pytest.raises(AreaError):
        compute_section_areas(run_dir, sid)


def test_low_confidence_uncomputed(tmp_path):
    """A pick the user flags low-confidence blocks the section: no approved
    totals, no numeric zero (ING-05 criterion 2)."""
    from kcs_core import pdfimg
    from kcs_core.result import write_summary

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal = pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=region["rect"]))
    paths = pdfimg.propose_paths(run_dir, src, 0, region["rect"])
    picks = _picks(paths)
    picks[0]["confidence"] = "low"
    proposal = pdfimg.propose_station(run_dir, src, 0, region)
    summary = pdfimg.normalize_to_engineering(
        run_dir, src, 0, region["rect"], cal, picks, proposal
    )
    assert summary["blocked"] is True
    sid = summary["section_id"]
    write_summary(run_dir, sid, summary)
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "paused"
    assert "totals" not in payload
    with pytest.raises(AreaError):
        compute_section_areas(run_dir, sid)


def test_raster_draft_not_compute(tmp_path):
    """register_raster_draft persists an untrusted draft with proposer
    provenance; it appends no approval token, so compute stays refused until a
    geometry token matches confirmed overlay coordinates (D-10, T-07-01)."""
    from kcs_core import pdfimg
    from kcs_core.result import write_sections

    src = tmp_path / "scan.png"
    src.write_bytes(_png_bytes())
    run_dir = start_run(tmp_path, [src])
    sid = "pdf-p0-30620"  # user-supplied station identity for the scan
    drafts = [
        {"line_id": "L1", "points": [[100, 400], [150, 395], [200, 390]], "confidence": "low"}
    ]
    pdfimg.register_raster_draft(run_dir, sid, drafts, proposer="antigravity")
    stored = json.loads(
        (run_dir / "pdf" / "drafts" / f"{sid}.json").read_text(encoding="utf-8")
    )
    assert stored["proposer"] == "antigravity"
    assert stored["trusted"] is False
    assert stored["drafts"][0]["points"][0] == [100, 400]  # raw page-space points
    rows = _approvals(run_dir)
    assert not any(str(r.get("gate", "")).startswith("pdf_") for r in rows)
    write_sections(
        run_dir,
        [
            {
                "section_id": sid,
                "station": {"original": "Km30+620", "metres": "30620", "canonical_id": "30620"},
                "excluded": False,
            }
        ],
    )
    payload = compute_areas(run_dir)
    assert payload["run_status"] == "paused"
    assert "totals" not in payload
    with pytest.raises(AreaError):
        compute_section_areas(run_dir, sid)


def test_fragments_one_line_no_bridge(tmp_path):
    """join_path_fragments concatenates the MEETING fragments in the user's id
    order; vertex count equals the sum of fragment vertices and no connecting
    vertex is invented (D-12). The reversed id order is genuinely gapped
    ((200,500) does not meet (100,500)) so it reports gaps and returns no
    polyline across the gap (G-07-6, D-12)."""
    import pymupdf

    from kcs_core import pdfimg

    src = tmp_path / "frag.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    for a, b in (((100, 500), (150, 500)), ((150, 500), (200, 500))):
        shape = page.new_shape()
        shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
        shape.finish(color=(0, 0, 0), width=1)
        shape.commit()
    page.insert_text((80, 395), "Km30+620", fontsize=10)
    doc.save(src)
    doc.close()

    run_dir = start_run(tmp_path, [src])
    pdfimg.mark_region(run_dir, src, 0, RECT)
    paths = pdfimg.propose_paths(run_dir, src, 0, RECT)
    assert len(paths) == 2
    ids = [p["id"] for p in paths]
    joined = pdfimg.join_path_fragments(paths, ids)
    assert _pts(joined) == _pts(paths[0]) + _pts(paths[1])
    assert len(_pts(joined)) == len(_pts(paths[0])) + len(_pts(paths[1]))
    joined_rev = pdfimg.join_path_fragments(paths, [ids[1], ids[0]])
    assert joined_rev["gaps"]  # (200,500) does not meet (100,500) — stay open
    assert joined_rev["points"] == []  # never a polyline across the gap (G-07-6)


def test_competing_station_primary(tmp_path):
    """Two regions proposing the same canonical station stay uncomputed as a
    merged total: the later section is an excluded reference until
    select_primary_station names the explicit primary; only the primary
    contributes to compute_areas and both summaries remain traceable (D-04)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "competing.pdf", texts=("Km30+620", "Km30+620"))
    run_dir = start_run(tmp_path, [src])
    sid0, _, _ = _confirm_pdf_section(run_dir, src, 0)
    sid1, _, _ = _confirm_pdf_section(run_dir, src, 1)
    assert sid0 != sid1
    s0 = json.loads((run_dir / "summaries" / f"{sid0}.json").read_text(encoding="utf-8"))
    s1 = json.loads((run_dir / "summaries" / f"{sid1}.json").read_text(encoding="utf-8"))
    assert s0["station"]["canonical_id"] == s1["station"]["canonical_id"] == "30620"

    def _excluded(sid):
        secs = json.loads((run_dir / "sections.json").read_text(encoding="utf-8"))
        return {s["section_id"]: s for s in secs["sections"]}[sid]["excluded"]

    assert _excluded(sid0) is False
    assert _excluded(sid1) is True  # reference until the primary is chosen
    payload = compute_areas(run_dir)
    assert payload["totals"]["existing-design"] == "20"  # never a merged 40
    assert sid1 not in payload["sections"]

    pdfimg.select_primary_station(run_dir, "30620", sid1)
    assert _excluded(sid1) is False
    assert _excluded(sid0) is True
    payload2 = compute_areas(run_dir)
    assert payload2["totals"]["existing-design"] == "20"
    assert sid0 not in payload2["sections"]
    # both summaries remain on disk as traceable references (D-04)
    assert (run_dir / "summaries" / f"{sid0}.json").is_file()
    assert (run_dir / "summaries" / f"{sid1}.json").is_file()


@pytest.mark.parametrize("reviewer", ["", "human", None])
def test_reviewer_required_non_generic(tmp_path, reviewer):
    """pdf approve ops refuse a missing reviewer and the confirm_section
    hardcoded identity 'human', writing no ledger row (D-15)."""
    from kcs_core.ops import op_pdf_calibration_approve, op_pdf_geometry_approve

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    for op in (op_pdf_calibration_approve, op_pdf_geometry_approve):
        env = op(str(run_dir), section="pdf-p0-30620", reviewer=reviewer)
        assert env["status"] == "error", (op.__name__, env)
        assert env["errors"]
    rows = _approvals(run_dir)
    assert not any(str(r.get("gate", "")).startswith("pdf_") for r in rows)


def test_overlay_keeps_original(tmp_path):
    """render_overlay draws on a freshly opened copy and writes the PNG under
    the run; the source PDF bytes are unchanged (D-13, T-07-03)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    before = sha256_file(src)
    region = pdfimg.mark_region(run_dir, src, 0, RECT)
    cal = pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=region["rect"]))
    paths = pdfimg.propose_paths(run_dir, src, 0, region["rect"])
    picks = _picks(paths)
    pdfimg.render_overlay(
        run_dir, src, page=0, region=region["rect"], calibration=cal, picks=picks
    )
    assert sha256_file(src) == before
    assert list((run_dir / "pdf").rglob("*.png"))


def test_pdf_lobe_candidates_and_lobes_flag(tmp_path):
    """G-07-2/D-13/D-14: the geometry proposal writes lobe_candidates with
    stable centroid-hash ids and names them on the D-13 status table while
    summary lobes stays empty; a no-lobes approve keeps every lobe an
    unconfirmed-lobe exception out of totals (GEO-02); approving with lobes
    confirms the named candidate BEFORE geometry_token hashes the summary
    (D-14); an unknown id errors with no new pdf_geometry row; the source PDF
    bytes never change (D-01, T-07-16, T-07-17)."""
    from kcs_core import ops, pdfimg
    from kcs_core.area import preview_lobe_candidates

    src = _lobe_pdf(tmp_path / "lobes.pdf")
    run_dir = start_run(tmp_path, [src])
    before = sha256_file(src)
    sid = "pdf-p0-30620"

    anchors = _TRACER_ANCHORS_JSON
    env = ops.op_pdf_calibration_propose(str(run_dir), str(src), 0, sid, RECT, anchors=anchors)
    assert env["status"] == "ok", env
    assert ops.op_pdf_calibration_approve(str(run_dir), section=sid, reviewer=RV)["status"] == "ok"

    paths = pdfimg.propose_paths(run_dir, src, 0, RECT)
    prop = ops.op_pdf_geometry_propose(
        str(run_dir), str(src), 0, RECT, _lobe_picks(paths), section=sid, station="Km30+620"
    )
    assert prop["status"] == "ok", prop
    summary = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    cands = summary["lobe_candidates"]
    assert len(cands) >= 2  # the bowtie polygonizes to two lobes (G-07-2)
    assert all(c["kind"] == "existing-design" for c in cands)
    assert summary["lobes"] == []  # candidates are never auto-confirmed (T-07-01)
    table = summary["status_table"]
    assert sorted(c["id"] for c in table["lobe_candidates"]) == sorted(c["id"] for c in cands)
    assert table["lobes"] == []
    # preview on the persisted summary reproduces the stored candidate ids
    assert sorted(c["id"] for c in preview_lobe_candidates(summary)) == sorted(c["id"] for c in cands)

    # no-lobes approve: both lobes stay named unconfirmed-lobe exceptions (GEO-02)
    appr = ops.op_pdf_geometry_approve(str(run_dir), section=sid, reviewer=RV)
    assert appr["status"] == "ok", appr
    ed = next(a for a in compute_section_areas(run_dir, sid) if a.kind == "existing-design")
    assert len(ed.components) == 0
    assert ed.total == Decimal(0)  # not the sum of the two lobes
    assert {e["id"] for e in ed.exceptions} == {c["id"] for c in cands}
    assert all(e["reason"] == "unconfirmed lobe" for e in ed.exceptions)

    # approve with lobes: the larger-area candidate becomes paid, the other not
    big = max(cands, key=lambda c: Decimal(c["area"]))
    small = next(c for c in cands if c["id"] != big["id"])
    appr2 = ops.op_pdf_geometry_approve(str(run_dir), section=sid, reviewer=RV, lobes=[big["id"]])
    assert appr2["status"] == "ok", appr2
    token = [
        t
        for t in _approvals(run_dir)
        if t.get("gate") == "pdf_geometry" and t.get("section") == sid
    ][-1]  # compute resolves the ledger last-wins (D-05, CR-01)
    on_disk = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert on_disk["lobes"] == [big["id"]]
    assert token_valid(token, on_disk)  # D-14: token hashes the summary WITH the id
    ed2 = next(a for a in compute_section_areas(run_dir, sid) if a.kind == "existing-design")
    assert [c["component_id"] for c in ed2.components] == [big["id"]]
    assert ed2.total == Decimal(str(big["area"]))
    assert small["id"] in {e["id"] for e in ed2.exceptions}

    # unknown lobe id: error envelope, approvals.json gains no pdf_geometry row
    def _geo_rows():
        return [
            t
            for t in _approvals(run_dir)
            if t.get("gate") == "pdf_geometry" and t.get("section") == sid
        ]

    rows_before = len(_geo_rows())
    bad = ops.op_pdf_geometry_approve(
        str(run_dir), section=sid, reviewer=RV, lobes=["lob-30620-00000000"]
    )
    assert bad["status"] == "error"
    assert any("lobe" in e for e in bad["errors"])
    assert len(_geo_rows()) == rows_before
    assert sha256_file(src) == before  # source PDF bytes unchanged (D-01)


def test_pdf_geometry_cli_lobes(tmp_path, monkeypatch):
    """kcs pdf --geometry and --approve-geometry accept --lobes (comma-separated
    lobe ids) and pass them into the same ops (RUN-01, D-13, D-14, G-07-2):
    --geometry --lobes writes the confirmed ids onto summary lobes while
    units_confirmed stays False; --approve-geometry --lobes with reviewer RV
    confirms the lobe and compute_section_areas pays exactly that component."""
    from kcs_cli.main import main

    from kcs_core import pdfimg

    src = _lobe_pdf(tmp_path / "cli_lobes.pdf")
    run_dir = start_run(tmp_path, [src])
    monkeypatch.chdir(tmp_path)
    sid = "pdf-p0-30620"
    rect = "70,380,260,520"

    def _cli(*extra):
        assert main(["pdf", "--run", str(run_dir), *extra]) == 0

    _cli(
        "--calibrate",
        "--source",
        str(src),
        "--page",
        "0",
        "--rect",
        rect,
        "--section",
        sid,
        "--station",
        "Km30+620",
        "--anchors",
        _TRACER_ANCHORS_JSON,
    )
    _cli("--approve-calibration", "--section", sid, "--reviewer", RV)

    picks = _lobe_picks(pdfimg.propose_paths(run_dir, src, 0, RECT))
    _cli(
        "--geometry",
        "--source",
        str(src),
        "--page",
        "0",
        "--rect",
        rect,
        "--section",
        sid,
        "--station",
        "Km30+620",
        "--picks",
        picks,
    )
    summary = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    big = max(summary["lobe_candidates"], key=lambda c: Decimal(c["area"]))["id"]

    _cli(
        "--geometry",
        "--source",
        str(src),
        "--page",
        "0",
        "--rect",
        rect,
        "--section",
        sid,
        "--station",
        "Km30+620",
        "--picks",
        picks,
        "--lobes",
        big,
    )
    lobed = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert lobed["lobes"] == [big]
    assert lobed["units_confirmed"] is False  # propose never confirms units (D-14)

    _cli("--approve-geometry", "--section", sid, "--lobes", big, "--reviewer", RV)
    approved = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert approved["units_confirmed"] is True
    assert approved["lobes"] == [big]
    ed = next(a for a in compute_section_areas(run_dir, sid) if a.kind == "existing-design")
    assert [c["component_id"] for c in ed.components] == [big]


def test_raster_draft_geometry_approve_computes(tmp_path):
    """Probe A (D-10, D-13, D-14, D-15): registered raster drafts resolve as
    pick candidates in op_pdf_geometry_propose after the calibration token;
    the propose envelope lists an overlay PNG under the run; the draft itself
    stays trusted False and never authorizes compute until the named-reviewer
    geometry token, after which existing-design computes 20 m2 (D-05 marks)."""
    from kcs_core import pdfimg
    from kcs_core.ops import (
        op_pdf_calibration_approve,
        op_pdf_calibration_propose,
        op_pdf_geometry_approve,
        op_pdf_geometry_propose,
        op_pdf_raster_draft,
    )

    png_rect = (60, 280, 260, 420)  # fits the 600x450 pt image page (D-05)
    src = tmp_path / "scan.png"
    src.write_bytes(_png_bytes())
    run_dir = start_run(tmp_path, [src])
    before = sha256_file(src)
    sid = "pdf-p0-30620"

    region = pdfimg.mark_region(run_dir, src, 0, png_rect)
    cal_env = op_pdf_calibration_propose(
        str(run_dir),
        str(src),
        0,
        sid,
        region["rect"],
        anchors=json.dumps(
            {
                "h": [(100, 400), (200, 400)],
                "real_distance": "10",
                "v": [(80, 300), (80, 400)],
                "real_delta": "10",
                "tim": (100, 400),
                "datum": (100, 400),
                "datum_elev": "100",
            }
        ),
    )
    assert cal_env["status"] == "ok", cal_env
    approved_cal = op_pdf_calibration_approve(str(run_dir), section=sid, reviewer=RV)
    assert approved_cal["status"] == "ok", approved_cal

    # the host proposes the four tracer polylines in page space (D-10)
    drafts = [
        {"line_id": "draft-existing", "points": [[100, 400], [200, 400]], "confidence": "high"},
        {"line_id": "draft-design", "points": [[100, 380], [200, 380]], "confidence": "high"},
        {"line_id": "draft-closure-left", "points": [[100, 400], [100, 380]], "confidence": "high"},
        {"line_id": "draft-closure-right", "points": [[200, 400], [200, 380]], "confidence": "high"},
    ]
    draft_env = op_pdf_raster_draft(str(run_dir), sid, json.dumps(drafts), "antigravity")
    assert draft_env["status"] == "ok", draft_env
    stored = json.loads((run_dir / "pdf" / "drafts" / f"{sid}.json").read_text(encoding="utf-8"))
    assert stored["trusted"] is False
    with pytest.raises(AreaError):
        compute_section_areas(run_dir, sid)  # a draft alone is not a license (D-10)

    picks = json.dumps(
        [
            {"path_id": "draft-existing", "role": "existing", "confidence": "high"},
            {"path_id": "draft-design", "role": "design", "confidence": "high"},
            {"path_id": "draft-closure-left", "role": "closure", "confidence": "high"},
            {"path_id": "draft-closure-right", "role": "closure", "confidence": "high"},
        ]
    )
    prop = op_pdf_geometry_propose(
        str(run_dir), str(src), 0, region["rect"], picks, section=sid, station="Km30+620"
    )
    assert prop["status"] == "ok", prop
    overlays = [
        Path(a) for a in prop["artifacts"] if a.endswith(".png") and a.startswith(str(run_dir))
    ]
    assert overlays and overlays[0].name == f"{sid}-overlay.png" and overlays[0].is_file()
    summary = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert summary["units_confirmed"] is False
    assert summary["raster_draft"]["trusted"] is False
    # D-12: the single closed rectangle is a plain component — empty
    # lobe_candidates and no --lobes requirement
    assert summary["lobe_candidates"] == []
    assert summary["status_table"]["lobe_candidates"] == []

    approved = op_pdf_geometry_approve(str(run_dir), section=sid, reviewer=RV)
    assert approved["status"] == "ok", approved
    assert stored["trusted"] is False  # the draft record itself never flips
    kinds = compute_section_areas(run_dir, sid)
    ed = next(a for a in kinds if a.kind == "existing-design")
    assert ed.status == "approved"
    assert ed.total == Decimal("20")
    assert sha256_file(src) == before  # source PNG bytes never rewritten (D-01)


def test_same_page_regions_distinct_handles_compute(tmp_path):
    """Probe C (D-07, D-09): two non-overlapping clusters on ONE page keep
    per-region calibrations, disjoint entity handles after the namespaced
    path ids, and both compute 20 m2 existing-design."""
    import pymupdf

    from kcs_core import pdfimg
    from kcs_core.result import write_approvals, write_summary

    src = tmp_path / "onepage.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    shape = page.new_shape()
    for a, b in (
        ((100, 500), (200, 500)),  # A existing
        ((100, 480), (200, 480)),  # A design
        ((100, 500), (100, 480)),  # A closure
        ((200, 500), (200, 480)),  # A closure
        ((80, 400), (80, 500)),  # A vertical anchor
        ((320, 500), (420, 500)),  # B existing
        ((320, 480), (420, 480)),  # B design
        ((320, 500), (320, 480)),  # B closure
        ((420, 500), (420, 480)),  # B closure
        ((320, 400), (320, 500)),  # B vertical anchor
    ):
        shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
        shape.finish(color=(0, 0, 0), width=1)
        shape.commit()
    page.insert_text((80, 395), "Km30+620", fontsize=10)
    page.insert_text((320, 395), "Km30+640", fontsize=10)
    doc.save(src)
    doc.close()

    run_dir = start_run(tmp_path, [src])

    def _picks_region(paths, x0, x1):
        return [
            {
                "path_id": _pick(paths, (x0, 500), (x1, 500)),
                "role": "existing",
                "confidence": "high",
            },
            {"path_id": _pick(paths, (x0, 480), (x1, 480)), "role": "design", "confidence": "high"},
            {
                "path_id": _pick(paths, (x0, 500), (x0, 480)),
                "role": "closure",
                "confidence": "high",
            },
            {
                "path_id": _pick(paths, (x1, 500), (x1, 480)),
                "role": "closure",
                "confidence": "high",
            },
        ]

    regions = (
        (RECT, H_ANCHORS, V_ANCHORS, TIM, 100, 200),
        (
            (300, 380, 500, 520),  # second region on the same page (D-07)
            [(320, 500), (420, 500)],
            [(320, 400), (320, 500)],
            (320, 500),
            320,
            420,
        ),
    )
    confirmed = []
    for rect, h_anchors, v_anchors, tim, x0, x1 in regions:
        region = pdfimg.mark_region(run_dir, src, 0, rect)
        cal = pdfimg.derive_calibration(
            run_dir,
            src,
            page=0,
            region=region["rect"],
            h_anchors=h_anchors,
            real_distance="10",
            v_anchors=v_anchors,
            real_delta="10",
            tim=tim,
            datum=tim,
            datum_elev=DATUM_ELEV,
        )
        paths = pdfimg.propose_paths(run_dir, src, 0, region["rect"])
        proposal = pdfimg.propose_station(run_dir, src, 0, region)
        summary = pdfimg.normalize_to_engineering(
            run_dir, src, 0, region["rect"], cal, _picks_region(paths, x0, x1), proposal
        )
        sid = summary["section_id"]
        approved = dict(summary, units_confirmed=True)
        write_summary(run_dir, sid, approved)
        write_approvals(
            run_dir, pdfimg.calibration_token(sid, approved["calibration"], reviewer=RV)
        )
        write_approvals(run_dir, pdfimg.geometry_token(sid, approved, reviewer=RV))
        confirmed.append((sid, approved))

    assert confirmed[0][0] == "pdf-p0-30620"
    assert confirmed[1][0] == "pdf-p0-30640"
    handles_a = set(confirmed[0][1]["entities"])
    handles_b = set(confirmed[1][1]["entities"])
    assert handles_a and handles_b
    assert not (handles_a & handles_b)  # disjoint handles (D-09)
    for sid, _ in confirmed:
        kinds = compute_section_areas(run_dir, sid)
        ed = next(a for a in kinds if a.kind == "existing-design")
        assert ed.status == "approved"
        assert ed.total == Decimal("20")


def test_edit_overlay_named_by_section(tmp_path):
    """WR-06: a D-11 edit renders the refreshed overlay under the section's own
    name ({section_id}-overlay.png, same as propose) and the returned payload
    names it — never a page-level page-{page}-overlay.png that a second section
    on the same page would clobber. The overlay background stays the original
    page render (D-14)."""
    from kcs_core import pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    sid, summary, paths = _confirm_pdf_section(run_dir, src, 0)
    before = sha256_file(src)
    section_overlay = run_dir / "pdf" / "overlays" / f"{sid}-overlay.png"
    assert not section_overlay.exists()  # nothing rendered it yet
    data2 = pdfimg.edit_line_points(run_dir, sid, "design", [(100, 470), (200, 470)])
    assert section_overlay.is_file()  # refreshed under the section's own name
    assert data2["overlay_png"] == str(section_overlay)
    page_overlay = run_dir / "pdf" / "overlays" / "page-0-overlay.png"
    assert not page_overlay.exists()  # no page-level clobber file
    assert sha256_file(src) == before  # the source stays read-only (D-01)


def test_edit_overlay_failure_keeps_previous_summary(tmp_path, monkeypatch):
    """WR-06: the overlay renders BEFORE the summary write — when the render
    raises, the previous summary bytes stay on disk and the caller sees the
    failure, never a rewritten proposal. On success the persisted summary
    records the rendered overlay path in the same write."""
    import kcs_core.pdfimg as pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    sid, _summary, _paths = _confirm_pdf_section(run_dir, src, 0)
    path = run_dir / "summaries" / f"{sid}.json"
    before = path.read_bytes()

    def boom(*args, **kwargs):
        raise OSError("overlay render failed")

    monkeypatch.setattr(pdfimg, "render_overlay", boom)
    with pytest.raises(OSError):
        pdfimg.edit_line_points(run_dir, sid, "design", [(100, 470), (200, 470)])
    assert path.read_bytes() == before  # nothing was persisted (WR-06)

    monkeypatch.undo()
    data2 = pdfimg.edit_line_points(run_dir, sid, "design", [(100, 470), (200, 470)])
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk["overlay_png"] == str(data2["overlay_png"])


def test_edit_recomputes_lobe_candidates(tmp_path):
    """WR-07 (edit half): after a collapsing edit the summary persists
    lobe_candidates recomputed through the SAME polygonize path
    preview_lobe_candidates uses, and the stale confirmed lobes list is dropped
    — a fresh geometry approval re-confirms against the current geometry (D-11,
    G-07-2)."""
    from kcs_core import ops, pdfimg
    from kcs_core.area import preview_lobe_candidates

    src = _lobe_pdf(tmp_path / "lobes.pdf")
    run_dir = start_run(tmp_path, [src])
    sid = "pdf-p0-30620"
    env = ops.op_pdf_calibration_propose(
        str(run_dir), str(src), 0, sid, RECT, anchors=_TRACER_ANCHORS_JSON
    )
    assert env["status"] == "ok", env
    assert ops.op_pdf_calibration_approve(str(run_dir), section=sid, reviewer=RV)["status"] == "ok"
    paths = pdfimg.propose_paths(run_dir, src, 0, RECT)
    prop = ops.op_pdf_geometry_propose(
        str(run_dir), str(src), 0, RECT, _lobe_picks(paths), section=sid, station="Km30+620"
    )
    assert prop["status"] == "ok", prop
    summary = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert len(summary["lobe_candidates"]) == 2
    big = max(summary["lobe_candidates"], key=lambda c: Decimal(c["area"]))["id"]
    appr = ops.op_pdf_geometry_approve(str(run_dir), section=sid, reviewer=RV, lobes=[big])
    assert appr["status"] == "ok", appr

    # a collapsing edit: design's first endpoint moves onto the existing line,
    # so the bowtie polygonizes to ONE polygon
    data2 = pdfimg.edit_line_points(run_dir, sid, "design", [(100, 500), (200, 520)])
    assert data2["lobe_candidates"] == []  # a single polygon is a plain component (D-12)
    assert data2["lobe_candidates"] == preview_lobe_candidates(data2)  # same polygonize path
    assert data2["lobes"] == []  # the stale confirmed lobe list is dropped
    on_disk = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert on_disk["lobe_candidates"] == []
    assert on_disk["lobes"] == []


def test_geometry_propose_resolves_bare_section(tmp_path):
    """WR-03: a bare canonical --section (30620) resolves the derived
    pdf-p0-30620 artifacts on every geometry op — the calibration proposal
    written with --station holds the station, a raster draft registered under
    the bare id lands on the derived file, and geometry propose recovers the
    station from the proposal without repeating --station (G-07-4, D-14)."""
    from kcs_core import ops, pdfimg

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_pdf_calibration_propose(
        str(run_dir), str(src), 0, "30620", RECT, anchors=_TRACER_ANCHORS_JSON,
        station="Km30+620",
    )
    assert env["status"] == "ok", env
    assert (run_dir / "pdf" / "calibration" / "pdf-p0-30620.json").exists()
    assert ops.op_pdf_calibration_approve(str(run_dir), section="30620", reviewer=RV)[
        "status"
    ] == "ok"
    # a raster draft registered under the bare canonical id hits the derived file
    draft_env = ops.op_pdf_raster_draft(
        str(run_dir),
        "30620",
        json.dumps([{"line_id": "L1", "points": [[100, 500], [150, 495]], "confidence": "high"}]),
        "antigravity",
    )
    assert draft_env["status"] == "ok", draft_env
    assert (run_dir / "pdf" / "drafts" / "pdf-p0-30620.json").exists()

    # bare section, no --station: the station is recovered from the proposal
    paths = pdfimg.propose_paths(run_dir, src, 0, RECT)
    prop = ops.op_pdf_geometry_propose(
        str(run_dir), str(src), 0, RECT, _picks(paths), section="30620"
    )
    assert prop["status"] == "ok", prop
    assert (run_dir / "summaries" / "pdf-p0-30620.json").exists()
    assert not any("scan has no words" in e for e in prop["errors"])


@pytest.mark.parametrize("bad", ["..\\evil", "../evil"])
def test_geometry_approve_refuses_traversal_section(tmp_path, bad):
    """WR-03/T-08-03: op_pdf_geometry_approve refuses a --section containing
    path separators or traversal before any summaries/ read or write — the
    five-key error envelope names the unusable id and nothing is written
    outside the run dir (canon OWASP path-traversal;
    cad.require_working_dxf precedent, T-07-14)."""
    from kcs_core.ops import ENVELOPE_KEYS, op_pdf_geometry_approve

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    env = op_pdf_geometry_approve(str(run_dir), section=bad, reviewer=RV)
    assert env["status"] == "error"
    assert sorted(env) == sorted(ENVELOPE_KEYS)
    assert any("not a usable section id" in e for e in env["errors"])
    # nothing landed at the traversal target, inside or outside the run dir
    assert not (run_dir / "evil.json").exists()
    assert not (run_dir.parent / "evil.json").exists()
    assert not list((run_dir / "summaries").glob("*.json"))


def test_geometry_approve_prefers_live_lobe_preview(tmp_path):
    """WR-07a: the approve gate validates --lobes against the LIVE
    preview_lobe_candidates of the current geometry; the stored
    lobe_candidates list is used only when the summary has no entities at all.
    A stale stored id (left by any writer that skips the edit-path recompute)
    is an error envelope with no token, and a no-lobes approve treats the
    single polygon as a plain component (D-12, D-13)."""
    from kcs_core import ops, pdfimg

    src = _lobe_pdf(tmp_path / "lobes.pdf")
    run_dir = start_run(tmp_path, [src])
    sid = "pdf-p0-30620"
    env = ops.op_pdf_calibration_propose(
        str(run_dir), str(src), 0, sid, RECT, anchors=_TRACER_ANCHORS_JSON
    )
    assert env["status"] == "ok", env
    assert ops.op_pdf_calibration_approve(str(run_dir), section=sid, reviewer=RV)["status"] == "ok"
    paths = pdfimg.propose_paths(run_dir, src, 0, RECT)
    prop = ops.op_pdf_geometry_propose(
        str(run_dir), str(src), 0, RECT, _lobe_picks(paths), section=sid, station="Km30+620"
    )
    assert prop["status"] == "ok", prop
    summary = json.loads((run_dir / "summaries" / f"{sid}.json").read_text(encoding="utf-8"))
    assert len(summary["lobe_candidates"]) == 2
    stale = max(summary["lobe_candidates"], key=lambda c: Decimal(c["area"]))["id"]

    # collapse the bowtie to ONE polygon directly on disk, leaving the stored
    # lobe_candidates stale (any writer that skips the edit-path recompute)
    design_id = summary["roles"]["design"][0]
    summary["entities"][design_id]["points"] = [
        {"x": "0", "y": "100", "bulge": "0"},  # (100, 500) through the calibration
        {"x": "10", "y": "98", "bulge": "0"},  # (200, 520)
    ]
    (run_dir / "summaries" / f"{sid}.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    bad = ops.op_pdf_geometry_approve(str(run_dir), section=sid, reviewer=RV, lobes=[stale])
    assert bad["status"] == "error"
    assert any("lobe" in e for e in bad["errors"])
    geo_rows = [t for t in _approvals(run_dir) if t.get("gate") == "pdf_geometry"]
    assert not geo_rows  # no token written for a stale id

    ok = ops.op_pdf_geometry_approve(str(run_dir), section=sid, reviewer=RV)
    assert ok["status"] == "ok", ok
    ed = next(a for a in compute_section_areas(run_dir, sid) if a.kind == "existing-design")
    assert ed.status == "approved"
    assert len(ed.components) == 1  # single polygon: a plain component (D-12)
    assert ed.total == Decimal("10")


def test_gapped_fragments_no_billed_edge(tmp_path):
    """G-07-6 (D-12): two fragments that do not meet stay open — the join
    reports the gaps and returns no concatenated polyline, a normalize pick of
    the gapped ids raises PdfImgError and writes no summary, and op_pdf_join
    returns a status-error envelope with the gap strings. No invented
    connecting edge can ever enter quantities (T-07-19)."""
    import pymupdf

    from kcs_core import ops, pdfimg
    from kcs_core.ops import op_pdf_join

    src = tmp_path / "gap.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    for a, b in (((100, 500), (150, 500)), ((160, 500), (200, 500))):
        shape = page.new_shape()
        shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
        shape.finish(color=(0, 0, 0), width=1)
        shape.commit()
    page.insert_text((80, 395), "Km30+620", fontsize=10)
    doc.save(src)
    doc.close()

    run_dir = start_run(tmp_path, [src])
    pdfimg.mark_region(run_dir, src, 0, RECT)
    paths = pdfimg.propose_paths(run_dir, src, 0, RECT)
    assert len(paths) == 2
    first = _pick(paths, (100, 500), (150, 500))
    second = _pick(paths, (160, 500), (200, 500))

    joined = pdfimg.join_path_fragments(paths, [first, second])
    assert joined["gaps"]  # the 10-point gap is reported, never closed
    assert _pts(joined) != _pts(paths[0]) + _pts(paths[1])
    assert joined["points"] == []  # no polyline spans the gap

    cal = pdfimg.derive_calibration(run_dir, src, **_cal_kwargs(region=RECT))
    picks = [{"path_id": [first, second], "role": "existing", "confidence": "high"}]
    with pytest.raises(pdfimg.PdfImgError) as ei:
        pdfimg.normalize_to_engineering(run_dir, src, 0, RECT, cal, picks, "Km30+620")
    assert any("does not meet" in e for e in ei.value.errors)
    # fail closed before any summary is written (G-07-6)
    assert not (run_dir / "summaries" / "pdf-p0-30620.json").exists()
    assert not list((run_dir / "summaries").glob("*.json"))

    env = op_pdf_join(str(run_dir), str(src), 0, RECT, [first, second])
    assert env["status"] == "error"
    assert env["errors"]
    assert env["data"] == joined  # the joined dict stays inspectable
    assert sorted(env) == ["artifacts", "checkpoints", "data", "errors", "status"]
    work_dir = run_dir / "work"
    assert not (work_dir.exists() and list(work_dir.rglob("*.dxf")))