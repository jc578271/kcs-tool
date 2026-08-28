"""Create an immutable KCS run: a new directory under cwd/runs holding only
run.json, recording source path/size/sha256 and parsed stations. Sources are
never copied or modified (D-01..D-08, D-16); stations are never silently
resolved (D-10)."""

import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path

from kcs_core.station import Station, parse_station

_SUPPORTED_SUFFIXES = {"dwg", "xlsm", "pdf", "xlsx", "csv"}
_CHUNK = 1 << 20  # 1 MiB hashing chunk (A6)


class StartRunError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def sha256_file(path: Path, chunk: int = _CHUNK) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def slugify(label: str) -> str:
    s = re.sub(r"[^\w.-]+", "-", label, flags=re.UNICODE).strip("-")
    return s or "run"


def unique_run_dir(root: Path, label: str, now: datetime | None = None) -> Path:
    now = now or datetime.now()
    base = f"{now:%Y%m%d-%H%M%S}-{slugify(label)}"
    candidate, n = root / base, 2
    while candidate.exists():
        candidate, n = root / f"{base}-{n}", n + 1
    return candidate


def _collect_sources(sources: list[Path], errors: list[str]) -> list[tuple[Path, str]]:
    """Validate and dedup the explicit source list (D-05, D-07, D-08)."""
    records: list[tuple[Path, str]] = []
    seen: set[str] = set()
    for p in sources:
        key = os.path.normcase(os.path.abspath(str(p)))
        if key in seen:
            continue
        seen.add(key)
        path = Path(p)
        if not path.is_file():
            errors.append(f"not a file: {path}")
            continue
        suffix = path.suffix.lstrip(".").lower()
        if suffix not in _SUPPORTED_SUFFIXES:
            errors.append(f"unsupported file type: {path}")
            continue
        records.append((path, suffix.upper()))
    return records


def _collect_stations(stations: list[str] | None, errors: list[str]) -> list[Station]:
    if not stations:
        return []
    parsed: list[Station] = []
    for text in stations:
        res = parse_station(text)
        if isinstance(res, Station):
            parsed.append(res)
        else:
            errors.append(f"unresolved station: {text}")
    return parsed


def start_run(
    cwd: Path,
    sources: list[Path],
    label: str | None = None,
    stations: list[str] | None = None,
) -> Path:
    """Validate everything first; only on zero errors create the run directory
    and write run.json. Never mkdir the run dir when validation fails (D-10)."""
    errors: list[str] = []
    source_records = _collect_sources(sources, errors)
    station_records = _collect_stations(stations, errors)
    if errors:
        raise StartRunError(errors)

    run_root = cwd / "runs"
    run_root.mkdir(parents=True, exist_ok=True)
    run_dir = unique_run_dir(run_root, label or cwd.name)
    run_dir.mkdir(parents=True)

    manifest = {
        "schema_version": 1,
        "run_id": run_dir.name,
        "created_at": datetime.now().astimezone().isoformat(),
        "cwd": str(cwd),
        "label": label or cwd.name,
        "status": "active",
        "sources": [
            {
                "path": str(path.resolve()),
                "file_type": file_type,
                "role": None,
                "size": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path, file_type in source_records
        ],
        "stations": [
            {
                "original": st.original,
                "metres": str(st.metres),
                "canonical_id": st.canonical_id,
                "provenance": {"kind": "cli", "ref": "--station"},
            }
            for st in station_records
        ],
    }
    (run_dir / "run.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return run_dir
