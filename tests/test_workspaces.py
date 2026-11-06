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
