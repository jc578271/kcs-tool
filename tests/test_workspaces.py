from pathlib import Path

from kcs_cli.main import main


def test_cli_start_requires_workspace_selection(tmp_path, monkeypatch, capsys):
    source = tmp_path / "source.csv"
    source.write_text("station,area\nKm30+087,10\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    result = main(["start", "--source", "source.csv"])

    assert result == 1
    assert "workspace" in capsys.readouterr().err.lower()
    assert not (tmp_path / "runs").exists()
