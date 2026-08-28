import hashlib
import json
from pathlib import Path

import pytest

from kcs_core.run import StartRunError, start_run


def _write_tiny(tmp_path, data: bytes = b"station,offset,elev\nKm30+087,0,311.58\n") -> Path:
    p = tmp_path / "tiny.csv"
    p.write_bytes(data)
    return p


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _run_dirs(cwd: Path) -> list[Path]:
    runs = cwd / "runs"
    if not runs.exists():
        return []
    return [d for d in runs.iterdir() if d.is_dir()]


def test_start_creates_unique_run_dir(tmp_path):
    src = _write_tiny(tmp_path)
    d1 = start_run(tmp_path, [src])
    d2 = start_run(tmp_path, [src])
    assert d1.is_dir() and d2.is_dir()
    assert d1 != d2
    assert len(_run_dirs(tmp_path)) == 2
    # the first run directory is not written into by the second start
    assert [p.name for p in d1.iterdir()] == ["run.json"]


def test_sources_byte_identical_after_start(tmp_path):
    data = b"a,b,c\n1,2,3\n"
    src = _write_tiny(tmp_path, data)
    before_hash = _sha256(data)
    before_size = src.stat().st_size
    start_run(tmp_path, [src])
    assert _sha256(src.read_bytes()) == before_hash
    assert src.stat().st_size == before_size


def test_manifest_records_path_size_sha256(tmp_path):
    data = b"station,offset,elev\nKm30+087,0,311.58\n"
    src = _write_tiny(tmp_path, data)
    run_dir = start_run(tmp_path, [src])
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["status"] == "active"
    # the run directory contains only run.json (no source copy)
    assert [p.name for p in run_dir.iterdir()] == ["run.json"]
    src_rec = manifest["sources"][0]
    assert Path(src_rec["path"]).name == "tiny.csv"
    assert src_rec["file_type"] == "CSV"
    assert src_rec["role"] is None
    assert src_rec["size"] == src.stat().st_size
    assert src_rec["sha256"] == _sha256(data)


def test_default_label_is_cwd_name(tmp_path):
    src = _write_tiny(tmp_path)
    manifest = json.loads((start_run(tmp_path, [src]) / "run.json").read_text(encoding="utf-8"))
    assert manifest["label"] == tmp_path.name
    manifest2 = json.loads(
        (start_run(tmp_path, [src], label="ca K95 dot 13") / "run.json").read_text(encoding="utf-8")
    )
    assert manifest2["label"] == "ca K95 dot 13"


def test_start_records_unambiguous_station(tmp_path):
    src = _write_tiny(tmp_path)
    run_dir = start_run(tmp_path, [src], stations=["Km30+087"])
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    st = manifest["stations"][0]
    assert st["original"] == "Km30+087"
    assert st["metres"] == "30087"
    assert st["canonical_id"] == "30087"


def test_start_rejects_ambiguous_station(tmp_path):
    src = _write_tiny(tmp_path)
    with pytest.raises(StartRunError) as ei:
        start_run(tmp_path, [src], stations=["30.087"])
    assert "30.087" in str(ei.value)
    # no child directory created under runs/
    assert _run_dirs(tmp_path) == []
