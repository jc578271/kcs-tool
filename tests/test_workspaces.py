import inspect
import json
from pathlib import Path

import pytest

from kcs_cli.main import main
from kcs_core import workspace as workspace_paths


def test_cli_start_requires_workspace_selection(tmp_path, monkeypatch, capsys):
    source = tmp_path / "source.csv"
    source.write_text("station,area\nKm30+087,10\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    result = main(["start", "--source", "source.csv"])

    assert result == 1
    assert "workspace" in capsys.readouterr().err.lower()
    assert not (tmp_path / "runs").exists()


@pytest.mark.anyio
async def test_workspace_lifecycle_cli_mcp(tmp_path, monkeypatch, capsys):
    from mcp.shared.memory import create_connected_server_and_client_session
    from kcs_mcp.server import mcp as kcs_server

    repo = tmp_path / "checkout"
    workspace_a = repo / "workspaces" / "A"
    workspace_b = repo / "workspaces" / "B"
    workspace_a.mkdir(parents=True)
    workspace_b.mkdir(parents=True)
    source_a = workspace_a / "source.csv"
    source_b = workspace_b / "source.csv"
    source_a.write_bytes(b"station,area\nKm30+087,10\n")
    source_b.write_bytes(b"station,area\nKm30+087,20\n")
    bytes_a, bytes_b = source_a.read_bytes(), source_b.read_bytes()
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.chdir(repo)

    assert main(["--workspace", "workspaces/A", "start", "--source", "source.csv"]) == 0
    run_a = next((workspace_a / "runs").iterdir())
    assert main(
        [
            "--workspace", "workspaces/A", "ingest", "--run", run_a.name,
            "--source", "source.csv", "--station-col", "station", "--area", "design=area",
        ]
    ) == 0
    assert (run_a / "tabular.json").is_file()
    assert main(
        ["--workspace", "workspaces/A", "check", "--run", "missing-run"]
    ) == 1
    assert "no such run" in capsys.readouterr().err.lower()

    cwd_before = Path.cwd()
    async with create_connected_server_and_client_session(kcs_server) as session:
        started = await session.call_tool(
            "start", {"sources": ["source.csv"], "root": str(workspace_b)}
        )
        env = json.loads(started.content[0].text)
        assert env["status"] == "ok", env
        run_b = Path(env["data"]["run"])
        ingested = await session.call_tool(
            "ingest",
            {
                "run": str(run_b), "source": "source.csv", "station_col": "station",
                "area_pairs": ["design=area"],
            },
        )
        assert json.loads(ingested.content[0].text)["status"] == "ok"
        checked = await session.call_tool("check", {"run": str(run_b)})
        assert json.loads(checked.content[0].text)["data"] == "active"
        invalid = await session.call_tool("check", {"run": "missing-run"})
        invalid_env = json.loads(invalid.content[0].text)
        assert invalid_env["status"] == "error"
        assert set(invalid_env) == {"status", "data", "artifacts", "checkpoints", "errors"}

    assert Path.cwd() == cwd_before
    assert source_a.read_bytes() == bytes_a
    assert source_b.read_bytes() == bytes_b
    assert not (repo / "runs").exists()
    assert len(list((workspace_a / "runs").iterdir())) == 1
    assert len(list((workspace_b / "runs").iterdir())) == 1
    assert (run_b / "tabular.json").is_file()


def test_workspace_selection_and_containment(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "checkout"
    a = repo / "workspaces" / "A"
    b = repo / "workspaces" / "B"
    nested = a / "source" / "nested"
    nested.mkdir(parents=True)
    (b / "runs" / "same").mkdir(parents=True)
    (a / "runs" / "same").mkdir(parents=True)
    (a / "runs" / "same" / "run.json").write_text("{}", encoding="utf-8")
    (b / "runs" / "same" / "run.json").write_text("{}", encoding="utf-8")
    (repo / "workspaces" / "_legacy").mkdir()
    for name in ("src", ".venv", ".gitnexus", ".planning"):
        (repo / name).mkdir()
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.chdir(repo)
    assert main(["start", "--source", "missing.csv"]) == 1
    assert "workspace" in capsys.readouterr().err.lower()
    assert not (repo / "runs").exists()

    assert workspace_paths.resolve_workspace(cwd=nested) == a.resolve()
    assert workspace_paths.resolve_workspace("workspaces/A", cwd=repo) == a.resolve()
    assert workspace_paths.resolve_run("same", workspace=a, cwd=repo) == (a / "runs" / "same").resolve()
    assert workspace_paths.resolve_run("same", workspace=b, cwd=repo) == (b / "runs" / "same").resolve()
    assert workspace_paths.resolve_run("workspaces/A/runs/same", cwd=repo) == (
        a / "runs" / "same"
    ).resolve()
    with pytest.raises(workspace_paths.WorkspaceError, match="different workspace"):
        workspace_paths.resolve_run(str(b / "runs" / "same"), workspace=a, cwd=repo)

    for invalid in (
        repo,
        repo / "workspaces",
        repo / "workspaces" / "_legacy",
        repo / "src",
        repo / ".venv",
        repo / ".gitnexus",
        repo / ".planning",
        repo / "missing",
    ):
        with pytest.raises(workspace_paths.WorkspaceError):
            workspace_paths.resolve_workspace(invalid, cwd=repo)
    with pytest.raises(workspace_paths.WorkspaceError, match="workspace"):
        workspace_paths.resolve_workspace(cwd=repo)
    with pytest.raises(workspace_paths.WorkspaceError, match="directly under"):
        workspace_paths.resolve_workspace(a / "source", cwd=repo)
    with pytest.raises(workspace_paths.WorkspaceError, match="workspace"):
        workspace_paths.resolve_run("missing-run", cwd=repo)

    with pytest.raises(workspace_paths.WorkspaceError, match="escapes workspace"):
        workspace_paths.workspace_target(a, "../B/new-output.xlsx")
    assert workspace_paths.workspace_input(a, repo / "read-only-source.csv") == repo / "read-only-source.csv"
    with pytest.raises(workspace_paths.WorkspaceError, match="escapes workspace"):
        workspace_paths.workspace_input(a, "../../root-source.csv")

    outside = tmp_path / "outside"
    outside.mkdir()
    link = a / "linked"
    original_resolve = type(link).resolve

    def fake_resolve(path, *args, **kwargs):
        if "linked" in path.parts:
            return outside / path.name
        return original_resolve(path, *args, **kwargs)

    monkeypatch.setattr(type(link), "resolve", fake_resolve)
    with pytest.raises(workspace_paths.WorkspaceError, match="through a link"):
        workspace_paths.workspace_target(a, "linked/result.xlsx")

    external = tmp_path / "external-workspace"
    external.mkdir()
    assert workspace_paths.resolve_workspace(external, cwd=repo) == external.resolve()
    external_run = external / "runs" / "synthetic"
    external_run.mkdir(parents=True)
    (external_run / "run.json").write_text("{}", encoding="utf-8")
    assert workspace_paths.resolve_run(str(external_run), cwd=repo) == external_run.resolve()


def test_run_artifact_link_escape_is_rejected(tmp_path, monkeypatch):
    repo = tmp_path / "checkout"
    run = repo / "workspaces" / "A" / "runs" / "run-1"
    run.mkdir(parents=True)
    (run / "run.json").write_text("{}", encoding="utf-8")
    link = run / "escape"
    link.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    original_resolve = type(link).resolve
    original_reparse = workspace_paths._reparse

    def fake_resolve(path, *args, **kwargs):
        if path.name == "escape":
            return outside
        return original_resolve(path, *args, **kwargs)

    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.setattr(type(link), "resolve", fake_resolve)
    monkeypatch.setattr(
        workspace_paths, "_reparse", lambda path: path.name == "escape" or original_reparse(path)
    )

    with pytest.raises(workspace_paths.WorkspaceError, match="escapes its run through a link"):
        workspace_paths.resolve_run(str(run), cwd=repo)


def test_explicit_run_symlink_escape_is_rejected(tmp_path, monkeypatch):
    repo = tmp_path / "checkout"
    run = repo / "workspaces" / "A" / "runs" / "escape-run"
    run.mkdir(parents=True)
    (run / "run.json").write_text("{}", encoding="utf-8")
    outside = tmp_path / "outside-run"
    outside.mkdir()
    original_resolve = type(run).resolve
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)

    def fake_resolve(path, *args, **kwargs):
        if path.name == "escape-run":
            return outside
        return original_resolve(path, *args, **kwargs)

    monkeypatch.setattr(type(run), "resolve", fake_resolve)
    with pytest.raises(workspace_paths.WorkspaceError, match="through a link"):
        workspace_paths.resolve_run(str(run), cwd=repo)


def test_invalid_run_returns_error_for_all_ops(tmp_path, monkeypatch):
    from kcs_core import ops

    monkeypatch.chdir(tmp_path)
    callers = [
        function
        for name, function in inspect.getmembers(ops, inspect.isfunction)
        if name.startswith("op_") and "resolve_run(" in inspect.getsource(function)
    ]
    assert len(callers) >= 80

    for function in callers:
        kwargs = {}
        for parameter in inspect.signature(function).parameters.values():
            if parameter.kind in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD):
                continue
            if parameter.default is inspect.Parameter.empty:
                kwargs[parameter.name] = (
                    str(tmp_path / "missing-run") if parameter.name == "run" else "inert"
                )
        result = function(**kwargs)
        assert set(result) == {"status", "data", "artifacts", "checkpoints", "errors"}, function.__name__
        assert result["status"] == "error", function.__name__
    assert not (tmp_path / "runs").exists()


def test_help_and_parse_station_need_no_workspace(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    capsys.readouterr()
    assert main(["parse-station", "Km30+087"]) == 0
    assert "30087" in capsys.readouterr().out
