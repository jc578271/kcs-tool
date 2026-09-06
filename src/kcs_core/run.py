"""Create an immutable KCS run: a new directory under cwd/runs holding only
run.json, recording source path/size/sha256 and parsed stations. Sources are
never copied or modified (D-01..D-08, D-16); stations are never silently
resolved (D-10)."""

import hashlib
import json
import os
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from kcs_core.station import Ambiguous, NamedPeg, Station, parse_station

_SUPPORTED_SUFFIXES = {
    "dwg",
    "xlsm",
    "pdf",
    "xlsx",
    "csv",
    # raster scans (ING-05, T-07-05): registered like any other source; pymupdf
    # opens them as image documents and their pixels are never metres (D-05).
    "png",
    "jpg",
    "jpeg",
    "tif",
    "tiff",
}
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
    if not sources:
        errors.append("no sources given")
        return []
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


def _metres(value: str) -> Decimal:
    """Comma-to-dot then Decimal; never builtin float()."""
    return Decimal(value.replace(",", "."))


def _collect_stations(
    stations: list[str] | None,
    resolve_station: dict[str, str] | None,
    errors: list[str],
) -> list[Station]:
    if not stations:
        return []
    resolve = resolve_station or {}
    parsed: list[Station] = []
    for text in stations:
        res = parse_station(text)
        if isinstance(res, Station):
            parsed.append(res)
        elif isinstance(res, Ambiguous):
            # D-10: only accept a resolve whose metres string matches one
            # interpretation exactly; never pick a default.
            chosen = None
            metres_str = resolve.get(res.original)
            if metres_str is not None:
                for interp in res.interpretations:
                    if str(interp.metres) == metres_str:
                        chosen = interp.metres
                        break
            if chosen is None:
                errors.append(f"unresolved station: {text}")
            else:
                parsed.append(Station(res.original, chosen, str(chosen)))
        elif isinstance(res, NamedPeg):
            # D-11: metres must come from --resolve-station, never from the peg
            # label or a neighbouring station.
            metres_str = resolve.get(res.original)
            if metres_str is None:
                errors.append(f"unresolved station: {text}")
            else:
                metres = _metres(metres_str)
                parsed.append(Station(res.original, metres, str(metres)))
        else:  # Unparseable
            errors.append(f"unresolved station: {text}")
    return parsed


def start_run(
    cwd: Path,
    sources: list[Path],
    label: str | None = None,
    stations: list[str] | None = None,
    resolve_station: dict[str, str] | None = None,
    role: str | None = None,
) -> Path:
    """Validate everything first; only on zero errors create the run directory
    and write run.json. Never mkdir the run dir when validation fails (D-10)."""
    errors: list[str] = []
    source_records = _collect_sources(sources, errors)
    station_records = _collect_stations(stations, resolve_station, errors)
    if errors:
        raise StartRunError(errors)

    effective_label = label if label is not None else cwd.name
    run_root = cwd / "runs"
    run_root.mkdir(parents=True, exist_ok=True)
    run_dir = unique_run_dir(run_root, effective_label)
    run_dir.mkdir(parents=True)

    manifest = {
        "schema_version": 1,
        "run_id": run_dir.name,
        "created_at": datetime.now().astimezone().isoformat(),
        "cwd": str(cwd),
        "label": effective_label,
        "status": "active",
        "sources": [
            {
                "path": str(path.resolve()),
                "file_type": file_type,
                "role": role,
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


def verify_sources(run_dir: Path) -> str:
    """Recompute the SHA-256 of every recorded source. On any missing path or
    digest mismatch, set status locked (writing the only allowed mutation of an
    existing run) and return 'locked'; otherwise return 'active'. Never
    re-baseline sources[].sha256 onto a changed file (D-13, D-14, D-15)."""
    manifest_path = run_dir / "run.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["status"] == "locked":
        return "locked"

    lock = None
    for rec in manifest["sources"]:
        path = Path(rec["path"])
        if not path.is_file():
            lock = {"reason": "source_missing", "path": rec["path"]}
            break
        actual = sha256_file(path)
        if actual != rec["sha256"]:
            lock = {
                "reason": "source_hash_mismatch",
                "path": rec["path"],
                "expected": rec["sha256"],
                "actual": actual,
            }
            break

    if lock is not None:
        manifest["status"] = "locked"
        manifest["lock"] = lock
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return "locked"
    return "active"
