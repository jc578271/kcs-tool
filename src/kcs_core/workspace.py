"""Workspace and run path policy shared by the CLI, core and MCP adapters."""

import os
import stat
from pathlib import Path


class WorkspaceError(ValueError):
    def __init__(self, message: str):
        super().__init__(message)
        self.errors = [message]


def repository_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _absolute(path, base: Path | None = None) -> Path:
    value = Path(path)
    if not value.is_absolute():
        value = (base or Path.cwd()) / value
    return Path(os.path.abspath(value))


def _within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _reparse(path: Path) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def _check_contained(root: Path, candidate: Path) -> Path:
    root = _absolute(root)
    candidate = _absolute(candidate, root)
    if not _within(candidate, root):
        raise WorkspaceError(f"path escapes workspace: {candidate}")
    resolved_root = root.resolve(strict=True)
    if not _within(candidate.resolve(strict=False), resolved_root):
        raise WorkspaceError(f"path escapes workspace through a link: {candidate}")
    return candidate


def workspace_input(root: Path, value) -> Path | None:
    """Base relative file inputs at the workspace; absolute sources stay explicit."""
    if value is None:
        return None
    path = Path(value)
    if path.is_absolute():
        return path
    return _check_contained(root, _absolute(path, root))


def workspace_target(root: Path, value) -> Path:
    """Resolve a prospective workspace-owned output without creating it."""
    return _check_contained(root, Path(value))


def _workspace_candidate(path: Path, cwd: Path, repo: Path) -> Path:
    if _within(path, repo):
        rel = path.relative_to(repo)
        if len(rel.parts) < 2 or rel.parts[0].casefold() != "workspaces":
            raise WorkspaceError("select a workspace directory under workspaces/<job>/")
        if rel.parts[1].casefold() == "_legacy":
            raise WorkspaceError("workspaces/_legacy is historical storage, not an active workspace")
        workspace_root = repo / "workspaces"
        if not path.is_dir():
            raise WorkspaceError(f"workspace does not exist: {path}")
        current = workspace_root
        for part in rel.parts[1:]:
            current = current / part
            if _reparse(current):
                raise WorkspaceError(f"workspace path contains a link or junction: {current}")
        if _reparse(workspace_root):
            raise WorkspaceError(f"workspace path contains a link or junction: {workspace_root}")
        resolved_root = workspace_root.resolve(strict=True)
        resolved = path.resolve(strict=True)
        if not _within(resolved, resolved_root):
            raise WorkspaceError(f"workspace escapes workspaces/: {path}")
        return resolved
    if not path.is_dir():
        raise WorkspaceError(f"workspace does not exist or is not a directory: {path}")
    if _reparse(path):
        raise WorkspaceError(f"workspace cannot be a link or junction: {path}")
    return path.resolve(strict=True)


def resolve_workspace(root=None, cwd: Path | None = None) -> Path:
    """Resolve an explicit workspace or infer only the containing job directory."""
    invocation = _absolute(cwd or Path.cwd())
    repo = repository_root().resolve(strict=True)
    if root is not None:
        selected = _absolute(root, invocation)
        if _within(selected, repo):
            return _workspace_candidate(selected, invocation, repo)
        if _within(selected.resolve(strict=False), repo):
            return _workspace_candidate(selected.resolve(strict=False), invocation, repo)
        return _workspace_candidate(selected, invocation, repo)

    resolved_cwd = invocation.resolve(strict=False)
    if not _within(resolved_cwd, repo):
        raise WorkspaceError("select a workspace with --workspace; cwd is not inside a workspace")
    rel = resolved_cwd.relative_to(repo)
    if len(rel.parts) < 2 or rel.parts[0].casefold() != "workspaces":
        raise WorkspaceError("select a workspace with --workspace; cwd is not inside a job workspace")
    if rel.parts[1].casefold() == "_legacy":
        raise WorkspaceError("workspaces/_legacy is historical storage, not an active workspace")
    return _workspace_candidate(repo / "workspaces" / rel.parts[1], invocation, repo)


def _run_owner(run_dir: Path, repo: Path) -> Path:
    run_dir = _absolute(run_dir)
    repo = _absolute(repo)
    if _within(run_dir, repo):
        rel = run_dir.relative_to(repo)
        if (
            len(rel.parts) < 4
            or rel.parts[0].casefold() != "workspaces"
            or rel.parts[1].casefold() == "_legacy"
            or rel.parts[-2].casefold() != "runs"
        ):
            raise WorkspaceError(
                f"run must be inside workspaces/<job>/<optional-domain>/runs/<run-id>/: {run_dir}"
            )
        return repo.joinpath(*rel.parts[:-2])
    if run_dir.parent.name.casefold() == "runs":
        return run_dir.parent.parent
    return run_dir.parent


def workspace_for_run(run_dir: Path) -> Path:
    """Return the owner of a previously validated run directory."""
    path = _absolute(run_dir)
    if not path.is_dir() or not (path / "run.json").is_file():
        raise WorkspaceError(f"no run.json in run directory: {path}")
    repo = repository_root().resolve(strict=True)
    owner = _run_owner(path, repo)
    if _within(path, repo):
        owner = _workspace_candidate(owner, Path.cwd(), repo)
        run_root = owner / "runs"
        _check_contained(owner, run_root)
        _check_contained(run_root, path)
    else:
        _check_contained(owner, path)
    return owner


def _check_run_tree(run_dir: Path) -> None:
    boundary = run_dir.resolve(strict=True)
    stack = [run_dir]
    inspected = 0
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    inspected += 1
                    if inspected > 100000:
                        raise WorkspaceError(
                            f"run artifact tree is too large to validate safely: {run_dir}"
                        )
                    path = Path(entry.path)
                    try:
                        is_dir = entry.is_dir(follow_symlinks=False)
                    except OSError as exc:
                        raise WorkspaceError(
                            f"cannot inspect run artifact {path}: {exc}"
                        ) from exc
                    if _reparse(path):
                        if not _within(path.resolve(strict=False), boundary):
                            raise WorkspaceError(
                                f"run artifact escapes its run through a link: {path}"
                            )
                        continue
                    if is_dir:
                        stack.append(path)
        except OSError as exc:
            raise WorkspaceError(f"cannot inspect run artifacts under {current}: {exc}") from exc


def resolve_run(run, workspace=None, cwd: Path | None = None) -> Path:
    """Resolve a run id or explicit path, then validate its workspace boundary."""
    invocation = _absolute(cwd or Path.cwd())
    repo = repository_root().resolve(strict=True)
    selected = resolve_workspace(workspace, invocation) if workspace is not None else None
    raw = Path(run)

    if raw.is_absolute():
        candidate = raw
    elif invocation.resolve(strict=False) == repo and raw.parts[:1] == ("workspaces",):
        candidate = invocation / raw
    elif len(raw.parts) == 1:
        selected = selected or resolve_workspace(None, invocation)
        candidate = selected / "runs" / raw
    elif selected is not None:
        candidate = selected / raw
    else:
        checkout_path = invocation / raw
        if checkout_path.exists():
            candidate = checkout_path
        else:
            selected = resolve_workspace(None, invocation)
            candidate = selected / raw

    candidate = _absolute(candidate)
    if not candidate.is_dir():
        raise WorkspaceError(f"no such run directory: {candidate}")
    manifest = candidate / "run.json"
    if not manifest.is_file():
        raise WorkspaceError(f"no run.json in run directory: {candidate}")
    owner = _run_owner(candidate, repo)
    if _within(candidate, repo):
        owner = _workspace_candidate(owner, invocation, repo)
    if selected is not None and owner != selected:
        raise WorkspaceError(f"run belongs to a different workspace: {candidate}")
    if candidate.parent.name.casefold() == "runs":
        run_root = owner / "runs"
        _check_contained(owner, run_root)
        _check_contained(run_root, candidate)
    else:
        _check_contained(owner, candidate)
    _check_run_tree(candidate)
    return candidate.resolve(strict=True)


def workspace_directory(root: Path, value) -> Path:
    """Require an existing directory inside the selected workspace."""
    path = workspace_target(root, value)
    if not path.is_dir():
        raise WorkspaceError(f"workspace directory does not exist: {path}")
    return path.resolve(strict=True)


def validate_cham_day(root: Path, value) -> Path:
    day = workspace_directory(root, value)
    for name in ("cham.csv", "cham-tong.csv", "cham-fallback.txt"):
        workspace_target(root, day / name)
    return day


def run_target(run_dir, value) -> Path:
    """Resolve a run-owned input/output path without leaving its run directory."""
    return _check_contained(Path(run_dir), Path(value))


def dossier_template_paths(run_dir, templates_root=None, template=None):
    """Resolve dossier search/candidate paths within the run owner's workspace."""
    run_dir = resolve_run(str(run_dir))
    owner = workspace_for_run(run_dir)
    search_root = (
        workspace_directory(owner, templates_root) if templates_root is not None else owner
    )
    resolved_search = search_root.resolve(strict=True)
    for name in ("runs", "out", "scratch", "logs", "screenshots"):
        runtime = (owner / name).resolve(strict=False)
        if _within(resolved_search, runtime):
            raise WorkspaceError(f"runtime directory cannot be a template search root: {search_root}")
    candidate = workspace_target(owner, template) if template is not None else None
    if candidate is not None and (
        not _within(candidate, search_root)
        or not _within(candidate.resolve(strict=False), resolved_search)
    ):
        raise WorkspaceError(f"template is outside the selected template search root: {candidate}")
    return search_root, candidate
