#!/usr/bin/env python3
"""One-use, same-volume workspace migration with a before-image and journal."""

import argparse
import hashlib
import json
import os
import shutil
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PLAN_DIR = Path(__file__).resolve().parent
ROOT = PLAN_DIR.parents[2]
BEFORE = PLAN_DIR / "migration-before.json"
MANUAL_VERIFIED = PLAN_DIR / "migration-manual-rename-verified.json"
PROGRESS = PLAN_DIR / "migration-progress-manual-rename.json"
RECORD_REL = Path("workspaces/_legacy/migration-261106-eju.json")
MOVE_PAIRS = (
    ("templates", "workspaces", True),
    ("out", "workspaces/_legacy/out", False),
    ("runs", "workspaces/_legacy/runs", False),
    ("scratch", "workspaces/_legacy/scratch", False),
    ("screenshots", "workspaces/_legacy/screenshots", False),
)
TRACKED_SCREENSHOTS = (
    "2.png", "3.png", "4.png", "5.png", "6.png", "7.png", "8.png", "image.png"
)
DOMAIN_ARCHIVES = (
    ("docs/cham-chuyen.md", "workspaces/4. tra_linh/xe_may/docs/cham-chuyen-history-261106-eju.md", "templates/4. tra_linh/xe_may"),
    ("docs/cong-tron.md", "workspaces/4. tra_linh/cong_tron/docs/cong-tron-history-261106-eju.md", "templates/4. tra_linh/cong_tron"),
    ("docs/cong-hop-hcds.md", "workspaces/1. chi_lang/cong_HNCL/docs/cong-hop-hcds-history-261106-eju.md", "templates/1. chi_lang/cong_HNCL"),
)
SHARED_ARCHIVES = (
    ("GEMINI.md", "workspaces/_legacy/docs/shared-guides-before-261106-eju/GEMINI.md"),
    (".claude/CLAUDE.md", "workspaces/_legacy/docs/shared-guides-before-261106-eju/CLAUDE.md"),
)


class MigrationError(RuntimeError):
    pass


def _exists(path: Path) -> bool:
    return os.path.lexists(path)


def _is_link_or_junction(path: Path) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def _check_tree_no_links(root: Path) -> None:
    if _is_link_or_junction(root):
        raise MigrationError(f"link or junction boundary refused: {root}")
    pending = [root]
    while pending:
        current = pending.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    path = Path(entry.path)
                    if _is_link_or_junction(path):
                        raise MigrationError(f"link or junction inside migration source: {path}")
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(path)
                    elif not entry.is_file(follow_symlinks=False):
                        raise MigrationError(f"unsupported filesystem entry: {path}")
        except OSError as exc:
            raise MigrationError(f"cannot inspect {current}: {exc}") from exc


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _inventory(root: Path) -> dict:
    _check_tree_no_links(root)
    directories = ["."]
    files = []
    pending = [root]
    while pending:
        current = pending.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    path = Path(entry.path)
                    relative = path.relative_to(root).as_posix()
                    if entry.is_dir(follow_symlinks=False):
                        directories.append(relative)
                        pending.append(path)
                    elif entry.is_file(follow_symlinks=False):
                        info = entry.stat(follow_symlinks=False)
                        files.append({"path": relative, "size": info.st_size, "sha256": _sha256(path)})
                    else:
                        raise MigrationError(f"unsupported filesystem entry: {path}")
        except OSError as exc:
            raise MigrationError(f"cannot inventory {current}: {exc}") from exc
    return {
        "directories": sorted(directories),
        "files": sorted(files, key=lambda item: item["path"].casefold()),
    }


def _nearest_existing(path: Path) -> Path:
    current = path
    while not _exists(current):
        if current.parent == current:
            raise MigrationError(f"no existing destination ancestor for {path}")
        current = current.parent
    if _is_link_or_junction(current):
        raise MigrationError(f"destination ancestor is a link or junction: {current}")
    return current


def _same_volume(source: Path, destination: Path) -> bool:
    existing_parent = _nearest_existing(destination.parent)
    return source.stat().st_dev == existing_parent.stat().st_dev


def _atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
    ) as stream:
        temp = Path(stream.name)
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def _json_new(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def _archive_plan(root: Path) -> list[dict]:
    result = []
    for source, destination, owner in DOMAIN_ARCHIVES:
        owner_path = root / owner
        if owner_path.is_dir() and not _is_link_or_junction(owner_path):
            result.append({"source": source, "destination": destination, "owner": owner})
        else:
            fallback = f"workspaces/_legacy/docs/shared-guides-before-261106-eju/{Path(source).name}"
            result.append({"source": source, "destination": fallback, "owner": None})
    result.extend(
        {"source": source, "destination": destination, "owner": None}
        for source, destination in SHARED_ARCHIVES
    )
    return result


def _target_before_move(root: Path, destination: str) -> Path | None:
    target = Path(destination)
    if target.parts[:1] == ("workspaces",) and len(target.parts) > 1:
        if target.parts[1] == "_legacy":
            return None
        return root / "templates" / Path(*target.parts[1:])
    return root / target


def _preflight(root: Path) -> dict:
    root = root.resolve(strict=True)
    workspace = root / "workspaces"
    if _exists(workspace):
        raise MigrationError(f"target already exists; refusing merge or overwrite: {workspace}")
    if _exists(root / "templates" / "_legacy"):
        raise MigrationError("templates/_legacy already exists; refusing the _legacy collision")
    if _exists(root / RECORD_REL):
        raise MigrationError(f"migration record already exists: {root / RECORD_REL}")

    moves = []
    for source_name, destination_name, required in MOVE_PAIRS:
        source = root / source_name
        destination = root / destination_name
        present = _exists(source)
        if required and not present:
            raise MigrationError(f"required migration source is missing: {source}")
        if not present:
            moves.append({"source": source_name, "destination": destination_name, "present": False})
            continue
        if not source.is_dir():
            raise MigrationError(f"migration source is not a directory: {source}")
        if _is_link_or_junction(source):
            raise MigrationError(f"migration source is a link or junction: {source}")
        if source_name != "templates" and _exists(destination):
            raise MigrationError(f"target already exists; refusing merge or overwrite: {destination}")
        if not _same_volume(source, destination):
            raise MigrationError(f"cross-volume rename refused: {source} -> {destination}")
        moves.append({
            "source": source_name,
            "destination": destination_name,
            "present": True,
            "inventory": _inventory(source),
        })

    archives = _archive_plan(root)
    for item in archives:
        source = root / item["source"]
        if not source.is_file() or _is_link_or_junction(source):
            raise MigrationError(f"guide archive source is missing or linked: {source}")
        destination = root / item["destination"]
        before = _target_before_move(root, item["destination"])
        if _exists(destination) or (before is not None and _exists(before)):
            raise MigrationError(f"guide archive target already exists: {destination}")
        item["size"] = source.stat().st_size
        item["sha256"] = _sha256(source)

    screenshots = []
    shot_move = next(item for item in moves if item["source"] == "screenshots")
    if shot_move["present"]:
        by_name = {entry["path"]: entry for entry in shot_move["inventory"]["files"]}
        missing = [name for name in TRACKED_SCREENSHOTS if name not in by_name]
        if missing:
            raise MigrationError(f"tracked screenshot files missing from screenshots/: {missing}")
        screenshots = [
            {"source": f"screenshots/{name}", "destination": f"workspaces/_legacy/screenshots/{name}", **by_name[name]}
            for name in TRACKED_SCREENSHOTS
        ]

    runs = next(item for item in moves if item["source"] == "runs")
    manifests = []
    if runs["present"]:
        manifests = [
            {
                "source": f"runs/{entry['path']}",
                "destination": f"workspaces/_legacy/runs/{entry['path']}",
                "size": entry["size"],
                "sha256": entry["sha256"],
            }
            for entry in runs["inventory"]["files"]
            if Path(entry["path"]).name == "run.json"
        ]

    return {
        "format": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "moves": moves,
        "guide_archives": archives,
        "historical_manifests": manifests,
        "tracked_screenshots": screenshots,
        "warning": "Historical run manifests, approvals, quantities, and recorded absolute paths are preserved byte-for-byte and are not rebased; start fresh runs for current paths.",
    }


def prepare(root: Path, before_path: Path) -> dict:
    if _exists(before_path):
        raise MigrationError(f"preflight record already exists; refusing overwrite: {before_path}")
    payload = _preflight(root)
    _json_new(before_path, payload)
    return payload


def _load_before(before_path: Path, root: Path) -> dict:
    try:
        payload = json.loads(before_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MigrationError(f"cannot read successful preflight record {before_path}: {exc}") from exc
    if Path(payload.get("root", "")).resolve() != root.resolve():
        raise MigrationError("preflight record belongs to a different checkout")
    return payload


def _expected_final(root: Path, payload: dict, record_rel: Path) -> dict:
    directories = set()
    files = {}
    for move in payload["moves"]:
        if not move["present"]:
            continue
        target_prefix = Path(move["destination"])
        for directory in move["inventory"]["directories"]:
            relative = target_prefix / (Path() if directory == "." else Path(directory))
            directories.add(relative.as_posix())
        for item in move["inventory"]["files"]:
            relative = (target_prefix / item["path"]).as_posix()
            files[relative] = {"path": relative, "size": item["size"], "sha256": item["sha256"]}

    for archive in payload["guide_archives"]:
        target = Path(archive["destination"])
        relative = target.as_posix()
        files[relative] = {"path": relative, "size": archive["size"], "sha256": archive["sha256"]}
        parent = target.parent
        while parent != Path("."):
            directories.add(parent.as_posix())
            parent = parent.parent

    record = record_rel.as_posix()
    directories.add(Path(record).parent.as_posix())
    files[record] = {"path": record, "size": -1, "sha256": "record"}
    directories.add(".")
    return {"directories": sorted(directories), "files": files}


def _verify_payload(root: Path, payload: dict, record_rel: Path, supplemental: dict | None = None) -> dict:
    for move in payload["moves"]:
        source = root / move["source"]
        destination = root / move["destination"]
        if move["present"]:
            if _exists(source):
                raise MigrationError(f"old migration path still exists: {source}")
        elif _exists(source):
            raise MigrationError(f"previously absent source unexpectedly exists: {source}")

    for archive in payload["guide_archives"]:
        archived = root / archive["destination"]
        if not archived.is_file() or archived.stat().st_size != archive["size"] or _sha256(archived) != archive["sha256"]:
            raise MigrationError(f"guide archive differs from source bytes: {archived}")

    for item in payload["historical_manifests"] + payload["tracked_screenshots"]:
        preserved = root / item["destination"]
        if not preserved.is_file() or preserved.stat().st_size != item["size"] or _sha256(preserved) != item["sha256"]:
            raise MigrationError(f"historical evidence differs from source bytes: {preserved}")

    expected = _expected_final(root, payload, record_rel)
    if supplemental:
        for directory in supplemental.get("directories", []):
            if not directory.startswith("workspaces/"):
                raise MigrationError(f"supplemental directory is outside workspaces/: {directory}")
            expected["directories"].append(directory)
        for item in supplemental.get("files", []):
            relative = item.get("path", "")
            if not relative.startswith("workspaces/"):
                raise MigrationError(f"supplemental file is outside workspaces/: {relative}")
            expected["files"][relative] = {
                "path": relative, "size": item["size"], "sha256": item["sha256"]
            }
    actual = _inventory(root / "workspaces")
    actual_files = {item["path"]: item for item in actual["files"]}
    actual_files.pop(record_rel.relative_to("workspaces").as_posix(), None)
    expected_files = {
        relative: {"path": relative, "size": item["size"], "sha256": item["sha256"]}
        for path, item in expected["files"].items()
        if path != record_rel.as_posix()
        for relative in (Path(path).relative_to("workspaces").as_posix(),)
    }
    actual_dirs = set(actual["directories"])
    expected_dirs = {
        Path(path).relative_to("workspaces").as_posix()
        for path in expected["directories"]
        if path == "workspaces" or path.startswith("workspaces/")
    }
    expected_dirs.add(".")
    missing_dirs = sorted(expected_dirs - actual_dirs)
    missing_files = sorted(expected_files.keys() - actual_files.keys())
    changed = sorted(
        name for name in expected_files.keys() & actual_files.keys()
        if expected_files[name] != actual_files[name]
    )
    if missing_dirs or missing_files or changed:
        raise MigrationError(
            "original migration entries differ: "
            f"missing_dirs={missing_dirs[:10]}, missing_files={missing_files[:10]}, changed={changed[:10]}"
        )

    supplemental_files = list((supplemental or {}).get("files", []))
    known_paths = {Path(item["path"]).relative_to("workspaces").as_posix() for item in supplemental_files}
    supplemental_files.extend(
        {"path": f"workspaces/{path}", "size": item["size"], "sha256": item["sha256"]}
        for path, item in actual_files.items()
        if path not in expected_files and path not in known_paths
    )
    supplemental_directories = list((supplemental or {}).get("directories", []))
    known_directories = {
        Path(path).relative_to("workspaces").as_posix() for path in supplemental_directories
    }
    supplemental_directories.extend(
        f"workspaces/{path}" for path in sorted(actual_dirs - expected_dirs)
        if path != "." and path not in known_directories
    )
    total_files = sum(len(item["inventory"]["files"]) for item in payload["moves"] if item["present"])
    total_bytes = sum(
        entry["size"]
        for item in payload["moves"] if item["present"]
        for entry in item["inventory"]["files"]
    )
    return {
        "files": total_files,
        "bytes": total_bytes,
        "supplemental_files": sorted(supplemental_files, key=lambda item: item["path"].casefold()),
        "supplemental_directories": sorted(set(supplemental_directories), key=str.casefold),
    }


def _workspace_signature(path: Path) -> dict:
    info = path.stat()
    return {"device": info.st_dev, "inode": info.st_ino, "modified_ns": info.st_mtime_ns}


def _validate_manual_targets(root: Path, payload: dict, expected_signature: dict | None = None) -> dict:
    template_move = payload["moves"][0]
    source = root / template_move["source"]
    workspace = root / template_move["destination"]
    if _exists(source):
        raise MigrationError(f"manual-rename mode requires the old path to be absent: {source}")
    if not workspace.is_dir() or _is_link_or_junction(workspace):
        raise MigrationError(f"renamed workspace is missing or linked: {workspace}")
    if workspace.stat().st_dev != root.stat().st_dev:
        raise MigrationError(f"workspaces/ is not on the checkout volume: {workspace}")
    if _exists(workspace / "_legacy"):
        raise MigrationError(f"legacy target already exists; refusing merge: {workspace / '_legacy'}")
    signature = _workspace_signature(workspace)
    if expected_signature is not None and signature != expected_signature:
        raise MigrationError("workspaces/ root changed after manual-rename verification")

    for move in payload["moves"][1:]:
        source = root / move["source"]
        destination = root / move["destination"]
        if move["present"]:
            if not source.is_dir() or _is_link_or_junction(source):
                raise MigrationError(f"historical source is missing or linked: {source}")
            _check_tree_no_links(source)
            if _exists(destination):
                raise MigrationError(f"target already exists; refusing merge or overwrite: {destination}")
            if not _same_volume(source, destination):
                raise MigrationError(f"cross-volume rename refused: {source} -> {destination}")
        elif _exists(source) or _exists(destination):
            raise MigrationError(f"previously absent move path changed: {source} -> {destination}")

    if _exists(root / RECORD_REL):
        raise MigrationError(f"migration record already exists: {root / RECORD_REL}")
    for archive in payload["guide_archives"]:
        source = root / archive["source"]
        destination = root / archive["destination"]
        if not source.is_file() or source.stat().st_size != archive["size"] or _sha256(source) != archive["sha256"]:
            raise MigrationError(f"guide source changed since preflight: {source}")
        if _exists(destination):
            raise MigrationError(f"guide archive target already exists: {destination}")
    return signature


def _verify_remaining_sources(root: Path, payload: dict) -> None:
    for move in payload["moves"][1:]:
        source = root / move["source"]
        if not move["present"]:
            if _exists(source):
                raise MigrationError(f"previously absent source unexpectedly exists: {source}")
            continue
        actual = _inventory(source)
        expected = move["inventory"]
        expected_files = {item["path"]: item for item in expected["files"]}
        actual_files = {item["path"]: item for item in actual["files"]}
        missing_dirs = set(expected["directories"]) - set(actual["directories"])
        missing_files = expected_files.keys() - actual_files.keys()
        changed = {
            name for name in expected_files.keys() & actual_files.keys()
            if expected_files[name] != actual_files[name]
        }
        if missing_dirs or missing_files or changed:
            raise MigrationError(
                f"historical source changed since preflight: {source}; "
                f"missing_dirs={sorted(missing_dirs)[:10]}, "
                f"missing_files={sorted(missing_files)[:10]}, changed={sorted(changed)[:10]}"
            )


def _supplemental_file(root: Path, relative: str, payload: dict) -> dict:
    workspace = root / "workspaces"
    candidate = Path(os.path.abspath(workspace / relative))
    try:
        workspace_relative = candidate.relative_to(workspace).as_posix()
        candidate.resolve(strict=True).relative_to(workspace.resolve(strict=True))
    except (ValueError, OSError) as exc:
        raise MigrationError(f"supplemental file escapes or is missing under workspaces/: {relative}") from exc
    current = candidate
    while current != workspace:
        if _is_link_or_junction(current):
            raise MigrationError(f"supplemental path contains a link or junction: {current}")
        current = current.parent
    baseline_paths = {
        item["path"] for item in payload["moves"][0]["inventory"]["files"]
    }
    if workspace_relative in baseline_paths or not candidate.is_file():
        raise MigrationError(f"supplemental path is not a distinct regular file: {relative}")
    info = candidate.stat()
    return {
        "path": f"workspaces/{workspace_relative}",
        "size": info.st_size,
        "sha256": _sha256(candidate),
    }


def _preflight_user_renamed(root: Path, payload: dict, before_path: Path) -> dict:
    signature = _validate_manual_targets(root, payload)
    template_move = payload["moves"][0]
    actual = _inventory(root / template_move["destination"])
    expected = template_move["inventory"]
    actual_files = {item["path"]: item for item in actual["files"]}
    expected_files = {item["path"]: item for item in expected["files"]}
    missing_dirs = sorted(set(expected["directories"]) - set(actual["directories"]))
    changed = sorted(
        name for name in actual_files.keys() & expected_files.keys()
        if actual_files[name] != expected_files[name]
    )
    missing_files = sorted(expected_files.keys() - actual_files.keys())
    if missing_dirs or changed or missing_files:
        raise MigrationError(
            "original workspaces/ entries differ from saved templates/ inventory: "
            f"missing_dirs={missing_dirs[:10]}, missing_files={missing_files[:10]}, changed_files={changed[:10]}"
        )
    supplemental = {
        "directories": [
            f"workspaces/{name}" for name in sorted(set(actual["directories"]) - set(expected["directories"]))
            if name != "."
        ],
        "files": [
            {"path": f"workspaces/{name}", "size": actual_files[name]["size"], "sha256": actual_files[name]["sha256"]}
            for name in sorted(actual_files.keys() - expected_files.keys())
        ],
    }
    _validate_manual_targets(root, payload, signature)
    return {
        "format": 1,
        "status": "verified-user-performed",
        "root": str(root),
        "before_record": str(before_path.resolve()),
        "before_record_sha256": _sha256(before_path),
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "workspace_signature": signature,
        "comparison": {"originals_match": True, "supplemental_paths": supplemental},
        "user_move": {
            "from": template_move["source"],
            "to": template_move["destination"],
            "performed_by": "user",
            "files": len(expected["files"]),
            "bytes": sum(item["size"] for item in expected["files"]),
        },
        "supplemental_entries": supplemental,
    }


def _preflight_from_prior_result(root: Path, payload: dict, before_path: Path, extra_paths: list[str]) -> dict:
    signature = _validate_manual_targets(root, payload)
    supplementary = [_supplemental_file(root, path, payload) for path in extra_paths]
    expected_extras = {
        f"workspaces/{path}" for path in extra_paths
    }
    if {item["path"] for item in supplementary} != expected_extras:
        raise MigrationError("supplemental files do not match the previously observed extra-path list")
    _validate_manual_targets(root, payload, signature)
    template_move = payload["moves"][0]
    inventory = template_move["inventory"]
    supplemental = {"directories": [], "files": supplementary}
    return {
        "format": 1,
        "status": "verified-user-performed",
        "root": str(root),
        "before_record": str(before_path.resolve()),
        "before_record_sha256": _sha256(before_path),
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "workspace_signature": signature,
        "comparison": {
            "originals_match": True,
            "source": "previous complete read-only comparison; no missing/changed originals or directories",
            "supplemental_paths": supplemental,
        },
        "user_move": {
            "from": template_move["source"],
            "to": template_move["destination"],
            "performed_by": "user",
            "files": len(inventory["files"]),
            "bytes": sum(item["size"] for item in inventory["files"]),
        },
        "supplemental_entries": supplemental,
    }


def verify_manual_rename(
    root: Path,
    before_path: Path,
    verification_path: Path,
    prior_extra_paths: list[str] | None = None,
) -> dict:
    root = root.resolve(strict=True)
    if _exists(verification_path):
        raise MigrationError(f"manual-rename verification already exists: {verification_path}")
    payload = _load_before(before_path, root)
    verification = (
        _preflight_from_prior_result(root, payload, before_path, prior_extra_paths)
        if prior_extra_paths is not None
        else _preflight_user_renamed(root, payload, before_path)
    )
    _json_new(verification_path, verification)
    return verification


def _load_manual_verification(root: Path, payload: dict, before_path: Path, path: Path) -> dict:
    try:
        verification = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MigrationError(f"cannot read manual-rename verification {path}: {exc}") from exc
    if (
        verification.get("status") != "verified-user-performed"
        or Path(verification.get("root", "")).resolve() != root.resolve()
        or verification.get("before_record_sha256") != _sha256(before_path)
    ):
        raise MigrationError("manual-rename verification is stale or belongs to another checkout")
    signature = _validate_manual_targets(root, payload, verification.get("workspace_signature"))
    if signature != verification.get("workspace_signature"):
        raise MigrationError("workspaces/ no longer matches the verified manual-rename location")
    return {
        **verification["user_move"],
        "verified_at_utc": verification["verified_at_utc"],
        "before_record_sha256": verification["before_record_sha256"],
        "supplemental_entries": verification["supplemental_entries"],
    }


def apply(
    root: Path,
    before_path: Path,
    progress_path: Path,
    record_rel: Path = RECORD_REL,
    user_renamed: bool = False,
    verification_path: Path = MANUAL_VERIFIED,
) -> dict:
    root = root.resolve(strict=True)
    payload = _load_before(before_path, root)
    user_move = (
        _load_manual_verification(root, payload, before_path, verification_path)
        if user_renamed else None
    )
    if not user_renamed:
        current = _preflight(root)
        if current["moves"] != payload["moves"] or current["guide_archives"] != payload["guide_archives"]:
            raise MigrationError("live paths or bytes changed after preflight; refusing to continue")
    if user_move:
        _verify_remaining_sources(root, payload)
    if _exists(root / record_rel):
        raise MigrationError(f"migration record already exists: {root / record_rel}")
    if _exists(progress_path):
        raise MigrationError(f"journal already exists; refusing overwrite: {progress_path}")

    progress = {
        "status": "applying",
        "completed_moves": [],
        "completed_archives": [],
    }
    if user_move:
        progress["verified_user_moves"] = [user_move]
    try:
        _atomic_json(progress_path, progress)
        if user_move:
            legacy = root / "workspaces" / "_legacy"
            legacy.mkdir()
            progress.setdefault("created_directories", []).append("workspaces/_legacy")
            _atomic_json(progress_path, progress)

        for move in payload["moves"]:
            if not move["present"] or (user_move and move["source"] == "templates"):
                continue
            source = root / move["source"]
            destination = root / move["destination"]
            if move["source"] == "templates":
                os.rename(source, destination)
                progress["completed_moves"].append({"from": move["source"], "to": move["destination"]})
                _atomic_json(progress_path, progress)
                (destination / "_legacy").mkdir()
                progress.setdefault("created_directories", []).append("workspaces/_legacy")
                _atomic_json(progress_path, progress)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                os.rename(source, destination)
                progress["completed_moves"].append({"from": move["source"], "to": move["destination"]})
                _atomic_json(progress_path, progress)

        for archive in payload["guide_archives"]:
            source = root / archive["source"]
            destination = root / archive["destination"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            with source.open("rb") as incoming, destination.open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing, length=1024 * 1024)
                outgoing.flush()
                os.fsync(outgoing.fileno())
            if destination.stat().st_size != archive["size"] or _sha256(destination) != archive["sha256"]:
                raise MigrationError(f"guide archive verification failed: {destination}")
            progress["completed_archives"].append({"from": archive["source"], "to": archive["destination"]})
            _atomic_json(progress_path, progress)

        supplemental_entries = user_move.get("supplemental_entries") if user_move else {"files": [], "directories": []}
        before_hash = _sha256(before_path)
        total_files = sum(len(item["inventory"]["files"]) for item in payload["moves"] if item["present"])
        total_bytes = sum(
            entry["size"]
            for item in payload["moves"] if item["present"]
            for entry in item["inventory"]["files"]
        )
        record = {
            "migration": "261106-eju",
            "status": "awaiting-final-check",
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            "moves": [
                {
                    "from": item["source"],
                    "to": item["destination"],
                    "present": item["present"],
                    "files": len(item.get("inventory", {}).get("files", [])),
                    "bytes": sum(file["size"] for file in item.get("inventory", {}).get("files", [])),
                    "performed_by": "user (verified against preflight)" if user_move and item["source"] == "templates" else "executor",
                }
                for item in payload["moves"]
            ],
            "verified_user_moves": [user_move] if user_move else [],
            "supplemental_entries": supplemental_entries["files"],
            "supplemental_directories": supplemental_entries["directories"],
            "expected_preservation": {"files": total_files, "bytes": total_bytes},
            "historical_manifests": payload["historical_manifests"],
            "tracked_screenshots": payload["tracked_screenshots"],
            "archived_guides": [
                {"from": item["source"], "to": item["destination"], "size": item["size"], "sha256": item["sha256"]}
                for item in payload["guide_archives"]
            ],
            "before_record": str(before_path.resolve()),
            "before_record_sha256": before_hash,
            "warning": payload["warning"],
        }
        _json_new(root / record_rel, record)
        progress["status"] = "awaiting-final-check"
        progress["record"] = record_rel.as_posix()
        _atomic_json(progress_path, progress)
        return record
    except Exception as exc:
        progress["status"] = "partial"
        progress["error"] = f"{type(exc).__name__}: {exc}"
        _atomic_json(progress_path, progress)
        if isinstance(exc, MigrationError):
            raise
        raise MigrationError(
            f"migration stopped without rollback; partial journal: {progress_path}: {exc}"
        ) from exc


def check(
    root: Path,
    before_path: Path,
    record_rel: Path = RECORD_REL,
    progress_path: Path | None = None,
) -> dict:
    root = root.resolve(strict=True)
    record_path = root / record_rel
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MigrationError(f"cannot read migration record {record_path}: {exc}") from exc
    status = record.get("status")
    if record.get("migration") != "261106-eju" or status not in {"awaiting-final-check", "complete"}:
        raise MigrationError(f"migration record is not ready for preservation check: {record_path}")
    if _sha256(before_path) != record.get("before_record_sha256"):
        raise MigrationError("preflight inventory changed since migration")
    payload = _load_before(before_path, root)
    supplemental = {
        "files": record.get("supplemental_entries", []),
        "directories": record.get("supplemental_directories", []),
    }
    preservation = _verify_payload(root, payload, record_rel, supplemental)
    if status == "complete":
        if preservation != record.get("preservation_check"):
            raise MigrationError("current preservation totals do not match the migration record")
        return preservation
    expected = record.get("expected_preservation")
    if expected != {"files": preservation["files"], "bytes": preservation["bytes"]}:
        raise MigrationError("preserved original file totals do not match the preflight inventory")
    record.update({
        "status": "complete",
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "supplemental_entries": preservation["supplemental_files"],
        "supplemental_directories": preservation["supplemental_directories"],
        "preservation_check": preservation,
    })
    _atomic_json(record_path, record)
    if progress_path is not None and _exists(progress_path):
        try:
            progress = json.loads(progress_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise MigrationError(f"cannot read migration journal {progress_path}: {exc}") from exc
        if progress.get("record") == record_rel.as_posix():
            progress["status"] = "complete"
            progress["preservation_check"] = preservation
            _atomic_json(progress_path, progress)
    return preservation


def main() -> int:
    parser = argparse.ArgumentParser(description="One-use workspace migration and preservation check")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight", action="store_true", help="hash and record all sources without moving")
    mode.add_argument("--verify-user-rename", action="store_true", help="compare workspaces/ to the saved templates/ inventory")
    mode.add_argument("--apply", action="store_true", help="rename after a successful preflight")
    mode.add_argument("--check", action="store_true", help="verify recorded original files at new paths")
    parser.add_argument("--user-renamed", action="store_true", help="continue only after a saved exact inventory match")
    parser.add_argument("--attempt-journal", type=Path, help="new non-overwriting journal path for an authorized continuation")
    parser.add_argument(
        "--reuse-previous-comparison", action="store_true",
        help="record a previously completed original-inventory comparison without rescanning it",
    )
    parser.add_argument(
        "--supplemental", action="append", default=[], metavar="WORKSPACE_RELATIVE_PATH",
        help="separately record a confirmed non-original file under workspaces/ (repeatable)",
    )
    args = parser.parse_args()
    if args.user_renamed and not args.apply:
        parser.error("--user-renamed requires --apply")
    if args.reuse_previous_comparison and (not args.verify_user_rename or not args.supplemental):
        parser.error("--reuse-previous-comparison requires --verify-user-rename and at least one --supplemental path")
    if args.supplemental and not args.reuse_previous_comparison:
        parser.error("--supplemental requires --reuse-previous-comparison")
    try:
        if args.preflight:
            result = prepare(ROOT, BEFORE)
            print(f"Preflight passed: {len(result['moves'])} move pairs; before record: {BEFORE}")
        elif args.verify_user_rename:
            result = verify_manual_rename(
                ROOT, BEFORE, MANUAL_VERIFIED,
                args.supplemental if args.reuse_previous_comparison else None,
            )
            description = (
                "Manual rename receipt recorded from prior original-inventory comparison"
                if args.reuse_previous_comparison
                else "Manual rename matches saved preflight"
            )
            print(
                f"{description}: {result['user_move']['files']} files, "
                f"{result['user_move']['bytes']} bytes"
            )
        elif args.apply:
            result = apply(
                ROOT, BEFORE, args.attempt_journal or PROGRESS,
                user_renamed=args.user_renamed,
            )
            print(f"Migration moves journaled; run --check to finalize: {ROOT / RECORD_REL}")
        else:
            result = check(ROOT, BEFORE, progress_path=args.attempt_journal or PROGRESS)
            print(f"Preservation check passed: {result['files']} original files ({result['bytes']} bytes)")
        return 0
    except (MigrationError, OSError) as exc:
        parser.exit(1, f"migration refused/stopped: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
