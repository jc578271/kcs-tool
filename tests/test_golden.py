"""Golden profile quantization and CLI end-to-end (QTY-03, D-13, D-15, D-16)."""

import json
from decimal import Decimal
from pathlib import Path

from kcs_core.golden import GoldenProfile

FIXTURE = Path(__file__).parent / "fixtures" / "k95_design.csv"


def test_profile_v1_locked():
    assert GoldenProfile.version == "v1"
    assert GoldenProfile.places == Decimal("0.01")


def test_round_report_73484_23815():
    assert GoldenProfile().round_report(Decimal("73484.23815")) == Decimal("73484.24")


def test_round_half_up_tie():
    # synthetic .xx5 tie rounds up, matching Excel ROUND half-away-from-zero (A2)
    assert GoldenProfile().round_report(Decimal("1.005")) == Decimal("1.01")
    assert GoldenProfile().round_report(Decimal("1.015")) == Decimal("1.02")


def test_cli_ingest_volume(tmp_path, monkeypatch):
    from kcs_cli.main import main

    src = tmp_path / "k95_design.csv"
    src.write_bytes(FIXTURE.read_bytes())
    monkeypatch.chdir(tmp_path)

    assert main(["start", "--source", str(src)]) == 0
    run_dir = next((tmp_path / "runs").iterdir())
    run_id = run_dir.name

    assert (
        main(
            [
                "ingest",
                "--run",
                run_id,
                "--source",
                str(src),
                "--station-col",
                "station",
                "--area",
                "design=design",
            ]
        )
        == 0
    )
    assert (
        main(
            ["volume", "--run", run_id, "--start", "Km30+620", "--end", "Km30+800"]
        )
        == 0
    )

    vol = json.loads((run_dir / "volume.json").read_text(encoding="utf-8"))
    assert vol["totals_displayed"]["design"] == "73484.24"
    assert vol["profile_version"] == "v1"
    assert "(A1 + A2) / 2" in vol["formula"]
