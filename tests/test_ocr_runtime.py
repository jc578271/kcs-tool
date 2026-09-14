"""PDF-08/D-09 OCR runtime contracts (Phase 10 Wave 0): the diagnostic
observes the machine NOW (never a cached 'not installed' note), require_ocr
blocks scan ops naming the missing vie/eng traineddata files with the next
action kcs ocr --setup (D-09), a scan op never installs or setx, and the
clip-OCR transform chain maps words back into unrotated_mediabox space.

Every import of kcs_core.ocrimg and every new op lives inside a test body so
collection succeeds while the module is still unwritten (Nyquist Wave 0, same
style as tests/test_culvert_evidence.py). Setup names stay RED until 10-04;
the mapping test is marked requires_tessdata and SKIPS (never fails) when
require_ocr would raise. Any Python run touching Vietnamese text keeps
PYTHONUTF8=1 (Windows console cp1252 crash, .claude/CLAUDE.md).
"""

import json
import os
import subprocess
import urllib.request
from pathlib import Path

import pytest

from kcs_core.run import start_run

RECT = (70, 380, 260, 520)


# ---------------------------------------------------------------------------
# in-test fixtures (never read templates/ or live scans as answers, D-16)
# ---------------------------------------------------------------------------


def _plain_pdf(path: Path, text: str | None = "KM122+000") -> Path:
    """One vector page with one ASCII word, rotation 0 (test_culvert_evidence
    shape)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    if text:
        page.insert_text((80, 395), text, fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _empty_tessdata(tmp_path: Path) -> Path:
    """An existing but empty tessdata dir — this machine's named
    missing-component case (PDF-08)."""
    d = tmp_path / "tessdata"
    d.mkdir(exist_ok=True)
    return d


def _fake_tessdata(tmp_path: Path) -> Path:
    """A tessdata dir whose two language files EXIST (0-byte fakes: require_ocr
    checks presence, ocr_status reports languages true)."""
    d = tmp_path / "tessdata-fake"
    d.mkdir(exist_ok=True)
    (d / "vie.traineddata").write_bytes(b"fake")
    (d / "eng.traineddata").write_bytes(b"fake")
    return d


def _require_tessdata() -> None:
    """Skip the current test when the OCR runtime is unavailable (the probe
    runs at test time, never at pytest collection — test_office._require_excel
    style: skip on require_ocr failure, never fail)."""
    from kcs_core.ocrimg import require_ocr

    try:
        require_ocr()
    except Exception as e:  # any missing component skips, never fails
        pytest.skip(f"OCR runtime not available: {e}")


# ---------------------------------------------------------------------------
# PDF-08: diagnostic + guard (green in 10-01 Task 2)
# ---------------------------------------------------------------------------


def test_ocr_missing_names_component(tmp_path):
    """require_ocr and ocr_status against an empty tessdata dir name the
    missing vie/eng traineddata files and the next action kcs ocr --setup —
    a missing runtime is never a successful empty scan (PDF-08, D-09)."""
    from kcs_core import ocrimg

    empty = _empty_tessdata(tmp_path)
    with pytest.raises(ocrimg.OcrError) as exc:
        ocrimg.require_ocr(str(empty))
    text = "; ".join(exc.value.errors)
    assert "vie.traineddata" in text or "eng.traineddata" in text
    assert "ocr --setup" in text or "D-09" in text
    status = ocrimg.ocr_status(str(empty))
    assert status["missing"] == ["vie.traineddata", "eng.traineddata"]
    assert "ocr --setup" in str(status["next_action"]) or "D-09" in str(
        status["next_action"]
    )


def test_ocr_status_observes_runtime(tmp_path):
    """Every ocr_status call is a new observation of the machine: the missing
    list matches the dir it was pointed at NOW — never a cached note (PDF-08,
    D-09)."""
    from kcs_core import ocrimg

    empty = _empty_tessdata(tmp_path)
    first = ocrimg.ocr_status(str(empty))
    second = ocrimg.ocr_status(str(empty))
    assert first["missing"] == ["vie.traineddata", "eng.traineddata"]
    assert second["missing"] == first["missing"]
    # pointing the next call at a dir that now has both files observes that
    gained = ocrimg.ocr_status(str(_fake_tessdata(tmp_path)))
    assert gained["missing"] == []
    assert gained["languages"] == {"vie": True, "eng": True}


def test_ocr_guard_blocks_scan_ops(tmp_path):
    """op_culvert_ocr_propose with an empty tessdata dir returns status error
    naming the missing component — evidence_ids is never a successful empty
    list when the runtime is missing (PDF-08, Pitfall 4)."""
    from kcs_core import culvert, ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    assert ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")[
        "status"
    ] == "ok"
    env = ops.op_culvert_ocr_propose(
        str(run_dir), region["region_id"], tessdata_dir=str(_empty_tessdata(tmp_path))
    )
    assert env["status"] == "error", env
    assert any("traineddata" in e for e in env["errors"])
    assert env["data"] != {"evidence_ids": []}


def test_ocr_guard_leaves_vector_unblocked(tmp_path):
    """op_culvert_propose (vector) still returns ok on the same machine while
    tessdata is missing — vector-only lives (PDF-08)."""
    from kcs_core import ops

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    env = ops.op_culvert_propose(str(run_dir), str(src), 0, RECT)
    assert env["status"] == "ok", env


def test_ocr_scan_op_no_install(tmp_path, monkeypatch):
    """A scan op never downloads, never spawns an installer and never setx
    (D-09, D-11): urllib/subprocess sentinels raise if called, TESSDATA_PREFIX
    stays unset and the op still fails as a named error."""
    from kcs_core import culvert, ops

    def _boom(*args, **kwargs):
        raise AssertionError("scan ops must not install anything (D-09)")

    for name in ("urlopen", "urlretrieve"):
        monkeypatch.setattr(urllib.request, name, _boom)
    for name in ("run", "run_piped", "check_output", "check_call", "call", "Popen"):
        monkeypatch.setattr(subprocess, name, _boom)

    src = _plain_pdf(tmp_path / "cul.pdf")
    run_dir = start_run(tmp_path, [src])
    region = culvert.propose_region(run_dir, src, 0, RECT)
    ops.op_culvert_region_decide(str(run_dir), region["region_id"], "keep")
    before = os.environ.get("TESSDATA_PREFIX")
    env = ops.op_culvert_ocr_propose(
        str(run_dir), region["region_id"], tessdata_dir=str(_empty_tessdata(tmp_path))
    )
    assert env["status"] == "error", env
    assert os.environ.get("TESSDATA_PREFIX") == before


# ---------------------------------------------------------------------------
# PDF-07: clip-OCR transform mapping (requires_tessdata; skips on this machine)
# ---------------------------------------------------------------------------


@pytest.mark.requires_tessdata
def test_ocr_mapping_unrotated_rotation270(tmp_path):
    """On a rotation-270 page an Arial Vietnamese glyph recognised by OCR maps
    back into unrotated mediabox space near the vector word bbox (Decimal
    strings) — the view space never leaks into the locator (PDF-07, RESEARCH
    Pattern 1)."""
    from kcs_core import ocrimg

    _require_tessdata()
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text(
        (80, 395),
        "Đường kính 400",
        fontsize=12,
        fontname="Arial",
        fontfile=r"C:\Windows\Fonts\arial.ttf",
    )
    page.set_rotation(270)
    doc.save(tmp_path / "rot270.pdf")
    doc.close()
    reopened = pymupdf.open(tmp_path / "rot270.pdf")
    try:
        rpage = reopened[0]
        vector_bbox = rpage.get_text("words")[0]
        clip = [70, 380, 260, 520]
        words, chain = ocrimg.ocr_region_words(rpage, clip, dpi=300)
        assert words, "OCR returned no words for a legible Arial glyph"
        assert any("400" in w["text"] for w in words)
        vx = [float(vector_bbox[0]), float(vector_bbox[1]), float(vector_bbox[2]), float(vector_bbox[3])]
        for w in words:
            bx = [float(v) for v in w["bbox"]]
            near = all(abs(bx[i] - vx[i]) <= 6.0 for i in range(4))
            if near:
                break
        else:
            pytest.fail(f"no OCR bbox near the vector word: {words} vs {vx}")
        assert chain["dpi"] == 300
        assert "transform" in chain and "derotation" in chain["transform"]
        for v in words[0]["bbox"]:
            float(v)  # Decimal-string coordinates, never raw floats
    finally:
        reopened.close()


# ---------------------------------------------------------------------------
# PDF-08/D-10: setup flow (RED until 10-04 — bodies call the intended API)
# ---------------------------------------------------------------------------


def test_ocr_setup_dry_run_no_network(tmp_path, monkeypatch):
    """op_ocr_setup with dry_run reports the plan (missing components, source
    URL, sizes) without any network call (D-09, D-10)."""
    from kcs_core import ops

    def _boom(*args, **kwargs):
        raise AssertionError("dry-run must not touch the network (D-09)")

    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    env = ops.op_ocr_setup(root=str(tmp_path), dry_run=True)
    assert env["status"] == "ok", env


def test_ocr_setup_confirm_mocked(tmp_path, monkeypatch):
    """op_ocr_setup with confirm downloads through the recorded URL and writes
    the provenance file (url/tag/size/sha256) beside the tessdata dir (D-10)."""
    from kcs_core import ops

    def _fake_download(url, target, **kwargs):
        Path(target).write_bytes(b"fake-traineddata")
        return Path(target)

    monkeypatch.setattr(ops, "_download_traineddata", _fake_download, raising=False)
    env = ops.op_ocr_setup(root=str(tmp_path), confirm=True)
    assert env["status"] == "ok", env
    prov = json.loads((tmp_path / "ocr.json").read_text(encoding="utf-8"))
    assert prov["url"]


def test_ocr_no_setx(tmp_path, monkeypatch):
    """OCR setup never changes machine-wide env: no subprocess and no
    TESSDATA_PREFIX write (D-11)."""
    from kcs_core import ops

    def _boom(*args, **kwargs):
        raise AssertionError("setx/machine config is refused (D-11)")

    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "check_output", _boom)
    before = os.environ.get("TESSDATA_PREFIX")
    ops.op_ocr_setup(root=str(tmp_path), dry_run=True)
    assert os.environ.get("TESSDATA_PREFIX") == before