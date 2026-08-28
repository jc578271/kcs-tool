import hashlib
import json
from pathlib import Path

import pytest

from kcs_cli.main import main
from kcs_core.run import StartRunError, start_run, verify_sources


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


def test_resolve_ambiguous_30_087(tmp_path):
    src = _write_tiny(tmp_path)
    run_dir = start_run(
        tmp_path, [src], stations=["30.087"], resolve_station={"30.087": "30087"}
    )
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    st = manifest["stations"][0]
    assert st["original"] == "30.087"
    assert st["metres"] == "30087"
    assert st["canonical_id"] == "30087"


def test_ambiguous_without_resolve_still_fails(tmp_path):
    src = _write_tiny(tmp_path)
    with pytest.raises(StartRunError) as ei:
        start_run(tmp_path, [src], stations=["30.087"])
    assert "30.087" in str(ei.value)
    assert _run_dirs(tmp_path) == []


def test_resolve_must_match_an_interpretation(tmp_path):
    src = _write_tiny(tmp_path)
    with pytest.raises(StartRunError):
        start_run(
            tmp_path, [src], stations=["30.087"], resolve_station={"30.087": "999"}
        )
    assert _run_dirs(tmp_path) == []


def test_named_peg_with_explicit_metres(tmp_path):
    src = _write_tiny(tmp_path)
    run_dir = start_run(
        tmp_path, [src], stations=["30-NC27"], resolve_station={"30-NC27": "30763.93"}
    )
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    st = manifest["stations"][0]
    assert st["original"] == "30-NC27"
    assert st["metres"] == "30763.93"


def test_named_peg_without_resolve_fails(tmp_path):
    src = _write_tiny(tmp_path)
    with pytest.raises(StartRunError):
        start_run(tmp_path, [src], stations=["30-NC27"])
    assert _run_dirs(tmp_path) == []


def test_shared_canonical_two_spellings(tmp_path):
    src = _write_tiny(tmp_path)
    run_dir = start_run(tmp_path, [src], stations=["Km30+087", "Km30087"])
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    sts = manifest["stations"]
    assert len(sts) == 2
    assert sts[0]["original"] == "Km30+087"
    assert sts[1]["original"] == "Km30087"
    assert sts[0]["canonical_id"] == sts[1]["canonical_id"] == "30087"


def test_parse_station_cli_ambiguous_prints_metres(capsys):
    rc = main(["parse-station", "30.087"])
    captured = capsys.readouterr()
    assert rc != 0
    assert "AMBIGUOUS" in captured.err.upper()
    assert "30.087" in captured.err
    assert "30087" in captured.err


def test_hash_guard_locks_run_on_change(tmp_path):
    data = b"station,offset,elev\nKm30+087,0,311.58\n"
    src = _write_tiny(tmp_path, data)
    original_hash = _sha256(data)
    run_dir = start_run(tmp_path, [src])
    assert verify_sources(run_dir) == "active"

    src.write_bytes(data + b"extra,row\n")
    assert verify_sources(run_dir) == "locked"

    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "locked"
    assert manifest["lock"]["reason"] == "source_hash_mismatch"
    # the recorded digest is never re-baselined onto the changed file (D-14)
    assert manifest["sources"][0]["sha256"] == original_hash


def test_renamed_source_requires_new_run(tmp_path):
    src = _write_tiny(tmp_path)
    run_dir = start_run(tmp_path, [src])
    moved = tmp_path / "tiny-moved.csv"
    src.rename(moved)

    assert verify_sources(run_dir) == "locked"
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "locked"
    assert manifest["lock"]["reason"] == "source_missing"
    assert manifest["lock"]["path"] == str(src.resolve())


def test_check_cli_active_then_locked(tmp_path, capsys, monkeypatch):
    src = _write_tiny(tmp_path)
    run_dir = start_run(tmp_path, [src])
    monkeypatch.chdir(tmp_path)
    run_id = run_dir.name

    rc_active = main(["check", "--run", run_id])
    assert rc_active == 0
    assert "active" in capsys.readouterr().out

    src.write_bytes(b"changed\n")
    rc_locked = main(["check", "--run", str(run_dir)])
    assert rc_locked != 0
    assert "locked" in capsys.readouterr().out


def test_validation_reports_all_and_no_run(tmp_path):
    missing = tmp_path / "gone.csv"
    exe = tmp_path / "tool.exe"
    exe.write_bytes(b"MZ\x90\x00")
    with pytest.raises(StartRunError) as ei:
        start_run(tmp_path, [missing, exe])
    assert len(ei.value.errors) >= 2
    assert "gone.csv" in str(ei.value)
    assert "tool.exe" in str(ei.value)
    assert _run_dirs(tmp_path) == []


def test_empty_sources_no_run(tmp_path):
    with pytest.raises(StartRunError):
        start_run(tmp_path, [])
    assert _run_dirs(tmp_path) == []


def test_dedup_by_resolved_path(tmp_path):
    src = _write_tiny(tmp_path)
    other = tmp_path / "other.csv"
    other.write_bytes(b"station,offset\nKm30087,1\n")
    run_dir = start_run(tmp_path, [src, src, other])
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    names = [Path(s["path"]).name for s in manifest["sources"]]
    assert names == ["tiny.csv", "other.csv"]


def test_distinct_paths_same_hash_kept(tmp_path):
    data = b"station,offset,elev\nKm30+087,0,311.58\n"
    a = _write_tiny(tmp_path, data)
    b = tmp_path / "copy.csv"
    b.write_bytes(data)
    run_dir = start_run(tmp_path, [a, b])
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert len(manifest["sources"]) == 2


def test_vietnamese_preserved(tmp_path):
    src = tmp_path / "mặt cắt ngang.csv"
    src.write_bytes(b"station,offset,elev\nKm30+087,0,311.58\n")
    label = "ca đắp K95 đợt 13"
    run_dir = start_run(tmp_path, [src], label=label)
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert manifest["label"] == label
    assert Path(manifest["sources"][0]["path"]).name == "mặt cắt ngang.csv"
    raw = (run_dir / "run.json").read_text(encoding="utf-8")
    assert "mặt cắt ngang" in raw
    assert "\\u0111" not in raw


def test_empty_label_stays_empty(tmp_path):
    src = _write_tiny(tmp_path)
    run_dir = start_run(tmp_path, [src], label="")
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert manifest["label"] == ""
    assert manifest["sources"][0]["role"] is None


def test_role_applies_to_every_source(tmp_path):
    src = _write_tiny(tmp_path)
    run_dir = start_run(tmp_path, [src], role="k98")
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert manifest["sources"][0]["role"] == "k98"
