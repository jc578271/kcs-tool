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


@pytest.mark.anyio
async def test_explicit_nested_workspace_lifecycle_cli_mcp(tmp_path, monkeypatch, capsys):
    from mcp.shared.memory import create_connected_server_and_client_session
    from kcs_mcp.server import mcp as kcs_server

    repo = tmp_path / "checkout"
    selected = repo / "workspaces" / "A" / "domain" / "subdomain"
    selected.mkdir(parents=True)
    source = selected / "source.csv"
    source.write_bytes(b"station,area\nKm30+087,10\n")
    source_hash = source.read_bytes()
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.chdir(repo)

    relative = "workspaces/A/domain/subdomain"
    assert workspace_paths.resolve_workspace(relative, cwd=repo) == workspace_paths.resolve_workspace(
        selected, cwd=repo
    ) == selected.resolve()
    assert main(["--workspace", relative, "start", "--source", "source.csv"]) == 0
    cli_run = next((selected / "runs").iterdir())
    assert workspace_paths.workspace_for_run(cli_run) == selected.resolve()
    assert workspace_paths.resolve_run(cli_run.name, workspace=relative, cwd=repo) == cli_run.resolve()
    from kcs_core.run import sha256_file
    cli_manifest = json.loads((cli_run / "run.json").read_text(encoding="utf-8"))
    assert cli_manifest["sources"][0]["path"] == str(source.resolve())
    assert cli_manifest["sources"][0]["sha256"] == sha256_file(source)
    sibling = selected.parent / "sibling"
    sibling.mkdir()
    for other_workspace in (selected.parent, sibling):
        with pytest.raises(workspace_paths.WorkspaceError, match="different workspace"):
            workspace_paths.resolve_run(str(cli_run), workspace=other_workspace, cwd=repo)
    assert main([
        "--workspace", str(selected), "check", "--run", cli_run.name
    ]) == 0

    cwd_before = Path.cwd()
    async with create_connected_server_and_client_session(kcs_server) as session:
        started = await session.call_tool(
            "start", {"sources": ["source.csv"], "root": str(selected)}
        )
        env = json.loads(started.content[0].text)
        assert env["status"] == "ok", env
        mcp_run = Path(env["data"]["run"])
        checked = await session.call_tool("check", {"run": str(mcp_run)})
        assert json.loads(checked.content[0].text)["data"] == "active"
        assert workspace_paths.workspace_for_run(mcp_run) == selected.resolve()

    assert Path.cwd() == cwd_before
    assert source.read_bytes() == source_hash
    assert len(list((selected / "runs").iterdir())) == 2
    assert not (repo / "workspaces" / "A" / "runs").exists()
    assert not (repo / "workspaces" / "A" / "domain" / "runs").exists()
    assert not (repo / "runs").exists()


@pytest.mark.parametrize("linked_component", ["domain", "subdomain"])
def test_explicit_nested_workspace_guards(tmp_path, monkeypatch, linked_component):
    repo = tmp_path / "checkout"
    selected = repo / "workspaces" / "A" / "domain" / "subdomain"
    selected.mkdir(parents=True)
    (repo / "workspaces" / "_legacy" / "archive").mkdir(parents=True)
    (repo / "src" / "nested").mkdir(parents=True)
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)

    for invalid in (
        repo,
        repo / "workspaces",
        repo / "workspaces" / "_legacy",
        repo / "workspaces" / "_legacy" / "archive",
        repo / "src",
        repo / "src" / "nested",
        repo / "workspaces" / "A" / "../../src",
    ):
        with pytest.raises(workspace_paths.WorkspaceError):
            workspace_paths.resolve_workspace(invalid, cwd=repo)

    linked_path = selected.parent if linked_component == "domain" else selected
    original_reparse = workspace_paths._reparse
    monkeypatch.setattr(
        workspace_paths,
        "_reparse",
        lambda path: path == linked_path or original_reparse(path),
    )
    with pytest.raises(workspace_paths.WorkspaceError, match="link or junction"):
        workspace_paths.resolve_workspace(selected, cwd=repo)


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
    assert workspace_paths.resolve_workspace(a / "source", cwd=repo) == (a / "source").resolve()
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


def test_workspace_linked_run_is_rejected(tmp_path, monkeypatch):
    repo = tmp_path / "checkout"
    workspace = repo / "workspaces" / "linked-job"
    run = workspace / "runs" / "run-1"
    run.mkdir(parents=True)
    (run / "run.json").write_text("{}", encoding="utf-8")
    original_reparse = workspace_paths._reparse
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.setattr(
        workspace_paths,
        "_reparse",
        lambda path: path == workspace or original_reparse(path),
    )

    with pytest.raises(workspace_paths.WorkspaceError, match="link or junction"):
        workspace_paths.resolve_run(str(run), cwd=repo)
    with pytest.raises(workspace_paths.WorkspaceError, match="link or junction"):
        workspace_paths.workspace_for_run(run)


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
    with pytest.raises(workspace_paths.WorkspaceError, match="escapes its run through a link"):
        workspace_paths.dossier_template_paths(run)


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


def _workspace_run(workspace):
    from kcs_core.run import start_run

    source = workspace / "source.csv"
    source.write_text("station,area\nKm30+087,10\n", encoding="utf-8")
    run_dir = start_run(workspace, [source])
    (run_dir / "remaining.json").write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "station": {
                            "original": "Km30+087",
                            "metres": "30087",
                            "canonical_id": "30087",
                        },
                        "status": "ok",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    return run_dir


def test_workspace_nonrun_writes(tmp_path, monkeypatch, capsys):
    import kcs_core.ops as ops
    from kcs_cli import cham

    repo = tmp_path / "checkout"
    workspace_a = repo / "workspaces" / "A"
    workspace_b = repo / "workspaces" / "B"
    workspace_a.mkdir(parents=True)
    workspace_b.mkdir(parents=True)
    (workspace_a / "source.pdf").write_bytes(b"fake pdf")
    (workspace_b / "source.pdf").write_bytes(b"fake pdf")
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.chdir(repo)

    written = []

    def fake_catalog(source, xlsx):
        written.append((Path(source), Path(xlsx)))
        return {"count": 0, "xlsx": str(xlsx)}

    monkeypatch.setattr(ops.pipe_scan, "write_catalog", fake_catalog)
    assert main(
        [
            "--workspace", "workspaces/A", "pipe", "--catalog", "--source", "source.pdf",
            "--xlsx", "out/catalog.xlsx",
        ]
    ) == 0
    assert written == [(workspace_a / "source.pdf", workspace_a / "out" / "catalog.xlsx")]
    assert main(
        [
            "--workspace", str(workspace_a), "pipe", "--catalog", "--source", "source.pdf",
            "--xlsx", str(workspace_a / "out" / "absolute.xlsx"),
        ]
    ) == 0
    assert written[-1] == (workspace_a / "source.pdf", workspace_a / "out" / "absolute.xlsx")

    assert main(
        ["--workspace", str(workspace_a), "pipe", "--catalog", "--source", "source.pdf",
         "--xlsx", "../escaped.xlsx"]
    ) == 1
    assert not (repo / "escaped.xlsx").exists()
    assert main(
        [
            "--workspace", str(workspace_a), "pipe", "--catalog", "--source", "source.pdf",
            "--xlsx", str(tmp_path / "absolute-escape.xlsx"),
        ]
    ) == 1
    assert not (tmp_path / "absolute-escape.xlsx").exists()
    assert len(written) == 2
    assert main(
        ["pipe", "--catalog", "--source", str(workspace_a / "source.pdf"),
         "--xlsx", str(workspace_a / "out" / "root.xlsx")]
    ) == 1
    assert len(written) == 2
    capsys.readouterr()

    calls = []
    monkeypatch.setattr(cham, "run", lambda day: calls.append(Path(day)) or 0)
    day = workspace_a / "xe_may" / "images" / "2026-11-06"
    day.mkdir(parents=True)
    assert main(["--workspace", str(workspace_a), "cham", "xe_may/images/2026-11-06"]) == 0
    assert calls == [day.resolve()]
    assert main(["--workspace", str(workspace_a), "cham", "../outside-day"]) == 1
    assert calls == [day.resolve()]
    capsys.readouterr()

    async def check_mcp_catalog():
        from mcp.shared.memory import create_connected_server_and_client_session
        from kcs_mcp.server import mcp as kcs_server

        async with create_connected_server_and_client_session(kcs_server) as session:
            result = await session.call_tool(
                "pipe_catalog",
                {
                    "source": "source.pdf", "xlsx": "out/mcp.xlsx",
                    "root": str(workspace_b),
                },
            )
            assert json.loads(result.content[0].text)["status"] == "ok"
            result = await session.call_tool(
                "pipe_catalog", {"source": "source.pdf", "xlsx": "out/root.xlsx"}
            )
            assert json.loads(result.content[0].text)["status"] == "error"

    import anyio

    anyio.run(check_mcp_catalog)
    assert written[-1] == (workspace_b / "source.pdf", workspace_b / "out" / "mcp.xlsx")
    assert not (repo / "out").exists()


def test_cham_sidecar_link_escape_fails_before_run(tmp_path, monkeypatch, capsys):
    from kcs_cli import cham

    repo = tmp_path / "checkout"
    workspace = repo / "workspaces" / "A"
    day = workspace / "xe_may" / "images" / "day"
    day.mkdir(parents=True)
    outside = tmp_path / "outside.csv"
    outside.write_text("do not overwrite", encoding="utf-8")
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.chdir(repo)
    calls = []
    monkeypatch.setattr(cham, "run", lambda path: calls.append(path) or 0)
    original_resolve = type(day).resolve

    def fake_resolve(path, *args, **kwargs):
        if path.name == "cham.csv":
            return outside
        return original_resolve(path, *args, **kwargs)

    monkeypatch.setattr(type(day), "resolve", fake_resolve)
    assert main(["--workspace", str(workspace), "cham", "xe_may/images/day"]) == 1
    assert calls == []
    assert outside.read_text(encoding="utf-8") == "do not overwrite"
    capsys.readouterr()


@pytest.mark.anyio
async def test_dossier_workspace_defaults_and_boundaries(tmp_path, monkeypatch):
    import kcs_core.dossier as dossier
    import kcs_core.ops as ops
    from mcp.shared.memory import create_connected_server_and_client_session
    from kcs_mcp.server import mcp as kcs_server

    repo = tmp_path / "checkout"
    workspace_a = repo / "workspaces" / "A"
    workspace_b = repo / "workspaces" / "B"
    workspace_a.mkdir(parents=True)
    workspace_b.mkdir(parents=True)
    run_a = _workspace_run(workspace_a)
    run_b = _workspace_run(workspace_b)
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.chdir(repo)

    selected_roots = []
    real_select = ops.template_map.select_template

    def fake_select(root, k_class, start, end, **kwargs):
        root = Path(root)
        selected_roots.append(root)
        return root / "chosen.xlsm"

    monkeypatch.setattr(ops.template_map, "select_template", fake_select)
    assert ops.op_dossier_select(str(run_a), "Km30+087", "Km30+087", "K95")["status"] == "ok"
    assert selected_roots[-1] == workspace_a

    assert main(
        [
            "dossier", "--select", "--run", str(run_a), "--start", "Km30+087",
            "--end", "Km30+087", "--k-class", "K95",
        ]
    ) == 0
    assert selected_roots[-1] == workspace_a

    template_b = workspace_b / "02 Dap nen K95" / (
        "04-1 KCS K95 Km30+087 - Km30+087 dot 13 ok.xlsm"
    )
    template_b.parent.mkdir(parents=True)
    template_b.write_bytes(b"B-only template")
    monkeypatch.setattr(ops.template_map, "select_template", real_select)
    monkeypatch.setattr(ops.template_map, "load_cell_map", lambda *args, **kwargs: {})
    monkeypatch.setattr(ops.template_map, "_fingerprint_gate", lambda *args, **kwargs: None)
    missing_a = ops.op_dossier_select(
        str(run_a), "Km30+087", "Km30+087", "K95"
    )
    assert missing_a["status"] == "error"
    assert "no exact template" in " ".join(missing_a["errors"])
    monkeypatch.setattr(ops.template_map, "select_template", fake_select)

    async with create_connected_server_and_client_session(kcs_server) as session:
        for run, expected in ((run_b, workspace_b), (run_a, workspace_a)):
            result = await session.call_tool(
                "dossier_select",
                {
                    "run": str(run), "start": "Km30+087", "end": "Km30+087",
                    "k_class": "K95",
                },
            )
            assert json.loads(result.content[0].text)["status"] == "ok"
            assert selected_roots[-1] == expected

        fill_roots = []
        monkeypatch.setattr(
            ops, "fill_dossier",
            lambda run_dir, *args, **kwargs: fill_roots.append(Path(kwargs["templates_root"]))
            or Path(run_dir) / "dossier" / "staging" / "fake.xlsm",
        )
        filled = await session.call_tool(
            "dossier_fill",
            {
                "run": str(run_a), "range_id": "rid-1", "k_class": "K95",
                "start": "Km30+087", "end": "Km30+087",
            },
        )
        assert json.loads(filled.content[0].text)["status"] == "ok"
        assert fill_roots == [workspace_a]

    with pytest.raises(workspace_paths.WorkspaceError):
        workspace_paths.dossier_template_paths(run_a, templates_root=workspace_b)
    with pytest.raises(workspace_paths.WorkspaceError):
        workspace_paths.dossier_template_paths(
            run_a, templates_root=workspace_a, template=workspace_b / "foreign.xlsm"
        )
    with pytest.raises(workspace_paths.WorkspaceError, match="runtime directory"):
        workspace_paths.dossier_template_paths(run_a, templates_root=workspace_a / "runs")

    # The direct core fill default is also resolved from the run owner; stop at
    # template selection so this stays independent of Office and fingerprints.
    template_roots = []
    monkeypatch.setattr(
        dossier.template_map, "load_cell_map",
        lambda _kind: {
            "writable_inputs": [{"role": "station_input", "ref": "N4"}],
            "derived_formulas": {
                "per_station_area": [{"ref": "D26"}], "interval_length": []
            },
        },
    )
    monkeypatch.setattr(dossier, "mapped_projection", lambda *args: ({}, {}))
    monkeypatch.setattr(dossier, "_remaining_intervals", lambda _path: [])

    def stop_after_default(root, *args, **kwargs):
        template_roots.append(Path(root))
        raise dossier.template_map.TemplateMapError(["stop after checking workspace default"])

    monkeypatch.setattr(dossier.template_map, "select_template", stop_after_default)
    with pytest.raises(dossier.template_map.TemplateMapError, match="workspace default"):
        dossier.fill_dossier(run_a, "rid-1", "K95", "Km30+087", "Km30+087")
    assert template_roots == [workspace_a]


def test_template_search_is_workspace_scoped(tmp_path, monkeypatch):
    import kcs_core.template_map as template_map

    workspace_a = tmp_path / "A"
    workspace_b = tmp_path / "B"
    filename = "04-1 KCS K95 Km30+087 - Km30+800 dot 13 ok.xlsm"
    good = workspace_a / "02 Dap nen K95" / filename
    private = workspace_a / "runs" / "old-run" / "02 Dap nen K95" / filename
    foreign = workspace_b / "02 Dap nen K95" / filename
    for path in (good, private, foreign):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"placeholder workbook")
    monkeypatch.setattr(template_map, "_fingerprint_gate", lambda *args, **kwargs: None)
    monkeypatch.setattr(template_map, "load_cell_map", lambda *args, **kwargs: {})

    assert template_map.select_template(
        workspace_a, "K95", "Km30+087", "Km30+800"
    ) == good
    with pytest.raises(template_map.TemplateMapError, match="no exact template"):
        template_map.select_template(workspace_a / "runs", "K95", "Km30+087", "Km30+800")
    assert template_map.select_template(
        workspace_b, "K95", "Km30+087", "Km30+800"
    ) == foreign
    with pytest.raises(template_map.TemplateMapError, match="selection root"):
        template_map.select_template(
            workspace_a, "K95", "Km30+087", "Km30+800", explicit=foreign
        )

    escaping = workspace_a / "02 Dap nen K95" / "04-1 KCS K95 Km30+087 - Km30+800 dot 13 ok.xlsm"
    outside = tmp_path / "outside.xlsm"
    original_resolve = type(escaping).resolve

    def fake_resolve(path, *args, **kwargs):
        if path == escaping:
            return outside
        return original_resolve(path, *args, **kwargs)

    monkeypatch.setattr(type(escaping), "resolve", fake_resolve)
    with pytest.raises(template_map.TemplateMapError, match="escapes template search root"):
        template_map.select_template(workspace_a, "K95", "Km30+087", "Km30+800")


def test_host_probe_root_uses_selected_workspace(tmp_path, monkeypatch):
    from kcs_core.ops import op_host_probe

    repo = tmp_path / "checkout"
    workspace_a = repo / "workspaces" / "A"
    workspace_b = repo / "workspaces" / "B"
    workspace_a.mkdir(parents=True)
    workspace_b.mkdir(parents=True)
    run_a = _workspace_run(workspace_a)
    run_b = _workspace_run(workspace_b)
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.chdir(repo)

    probe = {"elicitation": "error", "detail": "not invoked in this test"}
    env = op_host_probe(run_a.name, probe, root=workspace_a)
    assert env["status"] == "ok"
    assert (run_a / "host_probe.json").is_file()
    assert not (run_b / "host_probe.json").exists()

    refused = op_host_probe(str(run_b), probe, root=workspace_a)
    assert refused["status"] == "error"
    assert not (run_b / "host_probe.json").exists()


@pytest.mark.anyio
async def test_run_relative_eval_and_lift_outputs(tmp_path, monkeypatch):
    import kcs_core.lift as lift
    import kcs_core.ops as ops
    from mcp.shared.memory import create_connected_server_and_client_session
    from kcs_mcp.server import mcp as kcs_server

    repo = tmp_path / "checkout"
    workspace = repo / "workspaces" / "A"
    workspace.mkdir(parents=True)
    run_dir = _workspace_run(workspace)
    (run_dir / "sections.json").write_text('{"sections": []}', encoding="utf-8")
    monkeypatch.setattr(workspace_paths, "repository_root", lambda: repo)
    monkeypatch.chdir(repo)
    monkeypatch.setattr(lift, "assert_official_writable", lambda *args, **kwargs: None)

    assert main(
        [
            "--workspace", str(workspace), "eval", "--run", run_dir.name,
            "--gold-sheet", "--output", "eval/cli.xlsx",
        ]
    ) == 0
    assert (run_dir / "eval" / "cli.xlsx").is_file()

    refused_cli = ops.op_eval_gold_sheet(str(run_dir), "../outside.xlsx")
    assert refused_cli["status"] == "error"
    assert not (workspace / "outside.xlsx").exists()

    assert main(
        [
            "--workspace", str(workspace), "lift", "--commit", "--run", run_dir.name,
            "--range-id", "R1", "--output", "../outside.dwg",
        ]
    ) == 1
    assert not (workspace / "outside.dwg").exists()

    async with create_connected_server_and_client_session(kcs_server) as session:
        valid = await session.call_tool(
            "eval_gold_sheet", {"run": str(run_dir), "output": "eval/mcp.xlsx"}
        )
        assert json.loads(valid.content[0].text)["status"] == "ok"
        invalid = await session.call_tool(
            "eval_gold_sheet", {"run": str(run_dir), "output": "../mcp-outside.xlsx"}
        )
        assert json.loads(invalid.content[0].text)["status"] == "error"
        refused_lift = await session.call_tool(
            "lift_commit",
            {
                "run": str(run_dir), "range_id": "R1", "section_ids": [],
                "output": "../mcp-outside.dwg",
            },
        )
        assert json.loads(refused_lift.content[0].text)["status"] == "error"

    assert (run_dir / "eval" / "mcp.xlsx").is_file()
    assert not (repo / "mcp-outside.xlsx").exists()
    assert not (repo / "mcp-outside.dwg").exists()


def _migration_script():
    import importlib.util

    path = (
        Path(__file__).resolve().parents[1]
        / ".planning/quick/261106-eju-reorganize-repository-into-workspaces-an/migrate-workspaces.py"
    )
    spec = importlib.util.spec_from_file_location("kcs_workspace_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _migration_checkout(root, optional=("out", "runs", "scratch", "screenshots")):
    for relative in (
        "templates/1. chi_lang/cong_HNCL",
        "templates/4. tra_linh/xe_may",
        "templates/4. tra_linh/cong_tron",
        "templates/1. chi_lang/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS",
    ):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "templates/empty-directory").mkdir()
    (root / "templates/binary-source.bin").write_bytes(b"\x00KCS\xfftemplate bytes\n")
    for name, content in (
        ("GEMINI.md", b"old routing evidence\x00\n"),
        (".claude/CLAUDE.md", b"old project grounding\x00\n"),
        ("docs/cham-chuyen.md", b"unique cham evidence\x00\n"),
        ("docs/cong-tron.md", b"unique pipe evidence\x00\n"),
        ("docs/cong-hop-hcds.md", b"unique contract evidence\x00\n"),
    ):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    if "out" in optional:
        (root / "out/job/output.bin").parent.mkdir(parents=True)
        (root / "out/job/output.bin").write_bytes(b"out\x00artifact")
    if "runs" in optional:
        manifest = root / "runs/old-run/run.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_bytes(b'{"cwd":"C:/old/path","approved":false}\n')
        (manifest.parent / "audit.bin").write_bytes(b"audit\x00data")
    if "scratch" in optional:
        (root / "scratch/notes.txt").parent.mkdir(parents=True)
        (root / "scratch/notes.txt").write_bytes(b"scratch evidence")
    if "screenshots" in optional:
        for name in ("2.png", "3.png", "4.png", "5.png", "6.png", "7.png", "8.png", "image.png"):
            path = root / "screenshots" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"not decoded; exact bytes:" + name.encode("ascii"))
    return root


def test_migration_script_preserves_bytes_and_journals(tmp_path, monkeypatch):
    script = _migration_script()
    root = _migration_checkout(tmp_path / "checkout")
    before = tmp_path / "migration-before.json"
    progress = tmp_path / "migration-progress.json"
    payload = script.prepare(root, before)
    original_manifest = payload["historical_manifests"][0]
    screenshot_hashes = {item["source"]: item["sha256"] for item in payload["tracked_screenshots"]}
    rename_calls = []
    real_rename = script.os.rename

    def recording_rename(source, destination):
        rename_calls.append((Path(source), Path(destination)))
        return real_rename(source, destination)

    monkeypatch.setattr(script.os, "rename", recording_rename)
    monkeypatch.setattr(script.shutil, "copytree", lambda *args, **kwargs: pytest.fail("copy fallback used"))
    record = script.apply(root, before, progress)

    assert [source.name for source, _ in rename_calls] == [
        "templates", "out", "runs", "scratch", "screenshots"
    ]
    assert not (root / "templates").exists()
    assert (root / "workspaces/empty-directory").is_dir()
    assert (root / "workspaces/binary-source.bin").read_bytes() == b"\x00KCS\xfftemplate bytes\n"
    assert (root / "workspaces/_legacy/runs/old-run/run.json").read_bytes() == (
        b'{"cwd":"C:/old/path","approved":false}\n'
    )
    assert script._sha256(root / original_manifest["destination"]) == original_manifest["sha256"]
    for destination, digest in screenshot_hashes.items():
        moved = root / destination.replace("screenshots/", "workspaces/_legacy/screenshots/", 1)
        assert script._sha256(moved) == digest
    for archive in payload["guide_archives"]:
        assert (root / archive["destination"]).read_bytes() == (root / archive["source"]).read_bytes()
    assert record["warning"].startswith("Historical run manifests")
    assert record["status"] == "awaiting-final-check"
    preservation = script.check(root, before, progress_path=progress)
    assert preservation["files"] == record["expected_preservation"]["files"]
    assert json.loads((root / script.RECORD_REL).read_text(encoding="utf-8"))["status"] == "complete"
    assert json.loads(progress.read_text(encoding="utf-8"))["status"] == "complete"
    record_bytes = (root / script.RECORD_REL).read_bytes()
    with pytest.raises(script.MigrationError):
        script.apply(root, before, progress)
    assert (root / script.RECORD_REL).read_bytes() == record_bytes


def test_migration_preflight_refuses_collision_link_and_other_volume(tmp_path, monkeypatch):
    script = _migration_script()
    root = _migration_checkout(tmp_path / "collision")
    (root / "workspaces").mkdir()
    with pytest.raises(script.MigrationError, match="target already exists"):
        script._preflight(root)
    assert (root / "templates/binary-source.bin").is_file()

    linked_root = _migration_checkout(tmp_path / "linked")
    fake_link = linked_root / "templates/fake-junction"
    fake_link.mkdir()
    original_link_test = script._is_link_or_junction
    monkeypatch.setattr(
        script, "_is_link_or_junction",
        lambda path: Path(path) == fake_link or original_link_test(Path(path)),
    )
    with pytest.raises(script.MigrationError, match="link or junction"):
        script._preflight(linked_root)
    assert not (linked_root / "workspaces").exists()
    monkeypatch.setattr(script, "_is_link_or_junction", original_link_test)

    cross_volume_root = _migration_checkout(tmp_path / "cross-volume")
    monkeypatch.setattr(script, "_same_volume", lambda source, destination: source.name != "out")
    with pytest.raises(script.MigrationError, match="cross-volume"):
        script._preflight(cross_volume_root)
    assert (cross_volume_root / "templates/binary-source.bin").is_file()
    assert (cross_volume_root / "out/job/output.bin").is_file()
    assert not (cross_volume_root / "workspaces").exists()


def test_migration_records_absent_optional_roots(tmp_path):
    script = _migration_script()
    root = _migration_checkout(tmp_path / "checkout", optional=())
    before = tmp_path / "migration-before.json"
    progress = tmp_path / "migration-progress.json"
    payload = script.prepare(root, before)
    assert [item["source"] for item in payload["moves"] if not item["present"]] == [
        "out", "runs", "scratch", "screenshots"
    ]
    assert payload["historical_manifests"] == []
    assert payload["tracked_screenshots"] == []
    script.apply(root, before, progress)
    assert script.check(root, before, progress_path=progress)["files"] == 1
    assert not (root / "workspaces/_legacy/out").exists()


def test_migration_partial_failure_keeps_moves_and_journal(tmp_path, monkeypatch):
    script = _migration_script()
    root = _migration_checkout(tmp_path / "checkout")
    before = tmp_path / "migration-before.json"
    progress_path = tmp_path / "migration-progress.json"
    script.prepare(root, before)
    real_rename = script.os.rename

    def fail_on_runs(source, destination):
        if Path(source).name == "runs":
            raise OSError("injected file lock")
        return real_rename(source, destination)

    monkeypatch.setattr(script.os, "rename", fail_on_runs)
    with pytest.raises(script.MigrationError, match="without rollback"):
        script.apply(root, before, progress_path)
    journal = json.loads(progress_path.read_text(encoding="utf-8"))
    assert journal["status"] == "partial"
    assert journal["completed_moves"] == [
        {"from": "templates", "to": "workspaces"},
        {"from": "out", "to": "workspaces/_legacy/out"},
    ]
    assert not (root / "templates").exists()
    assert not (root / "out").exists()
    assert (root / "runs/old-run/run.json").is_file()
    assert not (root / script.RECORD_REL).exists()


def test_local_sample_paths_and_fingerprints():
    import importlib.util

    import kcs_core.template_map as template_map

    repo = Path(__file__).resolve().parents[1]
    sample_root = (
        repo
        / "workspaces"
        / "1. chi_lang"
        / "13 Nghiem thu dot 13 Km30+087-Km32+000"
        / "01 Ho so KCS"
    )
    samples = {
        "K95": sample_root / "02 Dap nen K95" / (
            "04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm"
        ),
        "K98": sample_root / "03 Dap K98" / (
            "04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm"
        ),
    }
    for k_class, path in samples.items():
        assert path.is_file(), f"required local {k_class} sample is missing: {path}"

    office_path = Path(__file__).with_name("test_office.py")
    spec = importlib.util.spec_from_file_location("kcs_office_sample_lookups", office_path)
    office_tests = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(office_tests)
    assert office_tests._golden_sample("K95") == samples["K95"]
    assert office_tests._golden_sample("K98") == samples["K98"]
    for k_class, path in samples.items():
        fingerprint = template_map.fingerprint(path)
        assert template_map.validate_fingerprint(
            fingerprint, template_map.load_cell_map(k_class)
        ) == []


def test_confirmed_user_rename_matches_before_image_before_remaining_moves(tmp_path, monkeypatch):
    script = _migration_script()
    root = _migration_checkout(tmp_path / "checkout")
    before = tmp_path / "migration-before.json"
    verification = tmp_path / "manual-rename-verified.json"
    retry_journal = tmp_path / "migration-progress-retry.json"
    failed_journal = tmp_path / "migration-progress-original.json"
    script.prepare(root, before)
    failed_bytes = b'{"status":"partial","completed_moves":[],"completed_archives":[]}\n'
    failed_journal.write_bytes(failed_bytes)
    script.os.rename(root / "templates", root / "workspaces")
    supplemental_relative = "4. tra_linh/xe_may/1. Đối chiếu công nợ 558 - 566 Nghệ An (1).xlsx"
    supplemental = root / "workspaces" / supplemental_relative
    supplemental.write_bytes(b"separately recorded user workbook")

    inventory = script._inventory
    monkeypatch.setattr(
        script, "_inventory",
        lambda *_: pytest.fail("previous full workspace comparison was repeated"),
    )
    verified = script.verify_manual_rename(
        root, before, verification, prior_extra_paths=[supplemental_relative]
    )
    monkeypatch.setattr(script, "_inventory", inventory)
    assert verified["status"] == "verified-user-performed"
    assert verified["comparison"]["originals_match"] is True
    assert verified["supplemental_entries"]["files"][0]["path"] == f"workspaces/{supplemental_relative}"
    record = script.apply(
        root, before, retry_journal, user_renamed=True, verification_path=verification
    )

    assert record["verified_user_moves"][0]["performed_by"] == "user"
    assert record["moves"][0]["performed_by"] == "user (verified against preflight)"
    preservation = script.check(root, before, progress_path=retry_journal)
    assert preservation["files"] == record["expected_preservation"]["files"]
    assert failed_journal.read_bytes() == failed_bytes
    assert not (root / "templates").exists()
    assert not (root / "out").exists()
    assert not (root / "runs").exists()
    assert json.loads(retry_journal.read_text(encoding="utf-8"))["status"] == "complete"
    completed_record = json.loads((root / script.RECORD_REL).read_text(encoding="utf-8"))
    assert completed_record["supplemental_entries"] == verified["supplemental_entries"]["files"]
    assert completed_record["status"] == "complete"


def test_confirmed_user_rename_rejects_inventory_mismatch_before_writes(tmp_path):
    script = _migration_script()
    root = _migration_checkout(tmp_path / "checkout")
    before = tmp_path / "migration-before.json"
    verification = tmp_path / "manual-rename-verified.json"
    script.prepare(root, before)
    script.os.rename(root / "templates", root / "workspaces")
    (root / "workspaces/binary-source.bin").write_bytes(b"changed after user rename")

    with pytest.raises(script.MigrationError, match="original workspaces/ entries differ"):
        script.verify_manual_rename(root, before, verification)
    assert not verification.exists()
    assert (root / "out/job/output.bin").is_file()
    assert not (root / "workspaces/_legacy").exists()

    source_root = _migration_checkout(tmp_path / "source-changed")
    source_before = tmp_path / "source-changed-before.json"
    source_verification = tmp_path / "source-changed-verified.json"
    source_progress = tmp_path / "source-changed-progress.json"
    script.prepare(source_root, source_before)
    script.os.rename(source_root / "templates", source_root / "workspaces")
    script.verify_manual_rename(source_root, source_before, source_verification)
    changed_source = source_root / "out/job/output.bin"
    changed_source.write_bytes(b"changed after preflight")

    with pytest.raises(script.MigrationError, match="historical source changed since preflight"):
        script.apply(
            source_root, source_before, source_progress,
            user_renamed=True, verification_path=source_verification,
        )
    assert changed_source.read_bytes() == b"changed after preflight"
    assert not source_progress.exists()
    assert not (source_root / "workspaces/_legacy").exists()


def test_shared_guides_are_workspace_agnostic():
    import re

    repo = Path(__file__).resolve().parents[1]
    shared = [
        repo / "README.md",
        repo / "GEMINI.md",
        repo / "docs/cham-chuyen.md",
        repo / "docs/cong-tron.md",
        repo / "docs/cong-hop-hcds.md",
        repo / "docs/nen-duong.md",
    ]
    contents = {path: path.read_text(encoding="utf-8") for path in shared}
    for path, text in contents.items():
        for target in re.findall(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)", text):
            assert (path.parent / target).is_file(), f"broken guide link in {path}: {target}"

    combined = "\n".join(contents.values())
    for fixed_job_value in (
        "CÔNG TY TNHH XÂY DỰNG 564",
        "2900871998",
        "1020/2024/HĐ-HL",
        "Km35+580.88",
        "4,218,846,940",
        "29-09-26",
        "BVHC dao dap dot 13",
    ):
        assert fixed_job_value not in combined

    assert "--workspace" in combined
    assert "root=<workspace path>" in combined
    assert "workspaces/_legacy/" in combined
    assert "scratch/" in combined
    assert "Decimal" in combined
    assert "Excel COM" in combined
    assert "read-only" in combined
    assert "local history only for its matching job" in contents[repo / "README.md"]

    import ast
    import shlex

    from kcs_cli.main import build_parser

    parser = build_parser()
    cli_examples = []
    for block in re.findall(r"```(?:text|console|bash|sh)\n(.*?)\n```", combined, re.DOTALL):
        for line in block.splitlines():
            line = line.strip()
            if not re.match(r"^(?:uv run\s+)?kcs\s", line):
                continue
            tokens = shlex.split(line)
            if tokens[:2] == ["uv", "run"]:
                tokens = tokens[2:]
            assert tokens[0] == "kcs"
            parser.parse_args(tokens[1:])
            cli_examples.append(line)
    assert cli_examples, "shared guides should contain parseable kcs CLI examples"

    server_tree = ast.parse((repo / "src/kcs_mcp/server.py").read_text(encoding="utf-8"))
    public_tools = {}
    for node in server_tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if any(
            isinstance(decorator, ast.Call)
            and isinstance(decorator.func, ast.Attribute)
            and isinstance(decorator.func.value, ast.Name)
            and decorator.func.value.id == "mcp"
            and decorator.func.attr == "tool"
            for decorator in node.decorator_list
        ):
            positional = node.args.posonlyargs + node.args.args
            positional_required = positional[: len(positional) - len(node.args.defaults)]
            keyword_required = [
                arg
                for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults)
                if default is None
            ]
            public_tools[node.name] = {
                "parameters": {arg.arg for arg in positional + node.args.kwonlyargs},
                "required": {arg.arg for arg in positional_required + keyword_required},
            }

    mcp_examples = re.findall(r"```mcp-example\n(.*?)\n```", combined, re.DOTALL)
    mcp_calls = 0
    for snippet in mcp_examples:
        tree = ast.parse(snippet)
        for statement in tree.body:
            assert isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
            call = statement.value
            assert isinstance(call.func, ast.Name), "MCP examples use direct public tool calls"
            tool = public_tools[call.func.id]
            assert not call.args, f"use named arguments for {call.func.id}"
            names = [keyword.arg for keyword in call.keywords]
            assert all(name is not None for name in names), f"no **kwargs in {call.func.id} examples"
            assert len(names) == len(set(names)), f"duplicate argument in {call.func.id} example"
            assert set(names) <= tool["parameters"], f"unknown argument in {call.func.id} example"
            assert tool["required"] <= set(names), f"missing required argument in {call.func.id} example"
            mcp_calls += 1
    assert mcp_calls, "shared guides should contain AST-checkable KCS MCP examples"

    technical_requirements = {
        "docs/cham-chuyen.md": (
            "## Lỗi OCR/đối soát đã gặp và cách xác minh",
            "00:20→10:20",
            "COUNTIF(accepted_trips[plate]",
            "MINIFS(accepted_trips[departure_time]",
            "MAXIFS(...)",
            "khoảng giữa chúng giao với break interval",
        ),
        "docs/cong-tron.md": (
            "## Cấu tạo tham chiếu",
            "## Công thức và bảng hệ số tham khảo có điều kiện",
            "0,2086",
            "1,3823",
            "IF(L>=50,-n,0)",
            "IF(N2>=20,-2,IF(N2>=8,-1,0))",
            "0,180 m³/gối",
            "31 dòng dữ liệu nhưng tiêu đề ghi 28",
            "K2>=10",
        ),
        "docs/cong-hop-hcds.md": (
            "## Cấu tạo và phạm vi vật liệu",
            "B_out = n × b + 2 × t_w + (n − 1) × t_i",
            "V_bottom = B_out × t_b × L",
            "V_roof   = B_out × t_r × L",
            "V_walls  = (2 × t_w + (n − 1) × t_i) × h × L",
            "V = t × l × (h1 + h2) / 2",
            "## Bê tông: cấu kiện và hai đợt đổ",
            "Design_total = approved one-component design volume × confirmed component count",
            "Haunch tam giác dạng lăng trụ vuông góc: V = n_haunch × (a × b / 2) × L",
            "## Thép: số thanh, chiều dài và khối lượng",
            "total_length_m = cut_length_mm × N × M / 1000",
            "structure + segment + component/position + bar mark + drawing version/locator",
            "36 | 7.99",
            "## Mối nối: thân-thân và thân-cánh",
            "q_total(m) = q_one_body(m) × N_body + q_one_wing(m) × N_wing",
            "N_stock_6m = ROUNDUP(q_total_m / 6, 0)",
            "body-wing dowels = n_h + 2n_v",
            "13.216 m³",
            "Khớp100%BVTC",
            "cache `<v>` rỗng",
            "FS gồm sân và cánh trái/phải",
            "tax basis",
            "## Lỗi hồ sơ thường gặp",
            "bản con/copy",
            "sheet ẩn hoặc thiếu nguồn",
            "tự tham chiếu chính nó",
            "Range lệch là maintenance risk",
        ),
        "docs/nen-duong.md": (
            "## Công thức/điều kiện kỹ thuật và các lỗi nền đường đã gặp",
            "V_i = (A_i + A_{i+1}) / 2 × Δs_i",
            "A(s*) = A_i + (A_{i+1} − A_i) × (s* − s_i) / (s_{i+1} − s_i)",
            "Remaining = Design_quantity − Σ(Approved_prior_quantity_for_same_scope)",
            "per_side_area",
            "30.087",
            "438.18999999999994",
            "hidden/excluded",
        ),
    }
    for relative_path, required_text in technical_requirements.items():
        text = contents[repo / relative_path]
        for phrase in required_text:
            assert phrase in text, f"technical reference missing from {relative_path}: {phrase}"

    pipe_guide = contents[repo / "docs/cong-tron.md"]
    ordered_branches = (
        "| 1. Siêu cao |",
        "| 2. Số cửa = 2 |",
        "| 3. D = 2,0 m |",
        "| 4. D = 1,5 m |",
        "| 5. Đường gom, D = 1,25 m |",
        "| 6. Đường gom, D = 1,0 m |",
        "| 7. Đường gom còn lại |",
        "| 8. Tuyến chính còn lại |",
    )
    branch_positions = [pipe_guide.index(branch) for branch in ordered_branches]
    assert branch_positions == sorted(branch_positions), "pipe profile branch order must stay explicit"
