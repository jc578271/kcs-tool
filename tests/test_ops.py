"""Wave 0 ops-envelope tests (RUN-01, D-06, D-10, D-11).

kcs_core.ops is created in 06-02/06-04; its imports live inside the test
functions so collection succeeds and the tests fail at runtime until those
plans land. CLI subcommands verify/audit land in 06-02, lift/dossier/repair
ops in 06-04.
"""

import io
import json
import sys
from pathlib import Path

from kcs_cli import main as cli_main

GOLDEN = Path(__file__).parent / "golden"

TRANSPORT_KEYS = {"driver", "timestamp", "created_at", "generated_at", "at"}


def _write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _combined_csv(tmp_path):
    """One CSV covering both fixture ranges so the run's golden gate can pass
    on both committed fixtures."""
    rows = ["station,design"]
    seen = set()
    for name in ("k95_km30620_km30800.json", "k98_km30087_km30220.json"):
        fixture = json.loads((GOLDEN / name).read_text(encoding="utf-8"))
        for entry in fixture["stations"]:
            metres = entry["metres"]
            if metres in seen:
                continue
            seen.add(metres)
            rows.append(f"{metres},{entry['area']}")
    path = tmp_path / "combined.csv"
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


def _fixture_run(tmp_path, monkeypatch):
    """A started + ingested run (CLI in-process) over the combined CSV."""
    src = tmp_path / "combined.csv"
    src.write_bytes(_combined_csv(tmp_path).read_bytes())
    monkeypatch.chdir(tmp_path)
    assert cli_main.main(["start", "--source", str(src)]) == 0
    run_dir = next((tmp_path / "runs").iterdir())
    assert (
        cli_main.main(
            [
                "ingest",
                "--run",
                run_dir.name,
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
    return run_dir


def _tamper_tabular(run_dir):
    """Double one K95 station's area so the fresh golden gate fails."""
    path = run_dir / "tabular.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for row in data["rows"]:
        if row["station"]["metres"] == "30700":
            row["areas"]["design"] = str(float(row["areas"]["design"]) * 2)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _capture_main(monkeypatch, argv):
    """Run CLI main with captured UTF-8 stdout/stderr (WR-07 pattern)."""
    out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    rc = cli_main.main(argv)
    out.flush()
    err.flush()
    return rc, out.buffer.getvalue().decode("utf-8"), err.buffer.getvalue().decode("utf-8")


def _has_triple(env):
    """D-11: summary + canonical_payload + payload_hash on data or a
    checkpoints item."""

    def has(obj):
        return isinstance(obj, dict) and {"summary", "canonical_payload", "payload_hash"} <= set(obj)

    data = env.get("data")
    if has(data):
        return True
    return any(has(c) for c in env.get("checkpoints", []))


def test_envelope_keys(tmp_path, monkeypatch):
    """An ops result carries exactly the five D-10 keys."""
    from kcs_core.ops import op_volume

    run_dir = _fixture_run(tmp_path, monkeypatch)
    env = op_volume(str(run_dir), "Km30+620", "Km30+800")
    assert set(env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert env["status"] == "ok"
    assert env["data"]["totals_displayed"]["design"] == "73484.24"


def test_verify_golden_blocked_status(tmp_path, monkeypatch):
    """op_verify_golden returns ok on the matching run and blocked after the
    tabular data diverges from the committed fixtures (D-06, D-10)."""
    from kcs_core.ops import op_verify_golden

    run_dir = _fixture_run(tmp_path, monkeypatch)
    env = op_verify_golden(str(run_dir))
    assert env["status"] == "ok"
    assert set(env) == {"status", "data", "artifacts", "checkpoints", "errors"}

    _tamper_tabular(run_dir)
    env = op_verify_golden(str(run_dir))
    assert env["status"] == "blocked"
    assert env["errors"]
    assert any("golden_report.json" in a for a in env["artifacts"])


def test_cli_verify_first_mismatch_and_count(tmp_path, monkeypatch):
    """kcs verify on a failing run prints the first mismatch, the mismatch
    count and the report path — not the full mismatches list (D-06)."""
    run_dir = _fixture_run(tmp_path, monkeypatch)
    _tamper_tabular(run_dir)
    rc, out, _ = _capture_main(monkeypatch, ["verify", "--run", str(run_dir)])
    assert rc == 2
    assert "golden_report.json" in out
    assert "mismatch" in out.lower()
    # only the first mismatch is rendered: exactly one interval row on stdout
    assert out.lower().count("interval") == 1


def test_cli_audit_draft(tmp_path, monkeypatch):
    """kcs audit on a run with unresolved gates prints the draft path and exits
    0 or 2 per the envelope; no accepted audit.json appears (D-03)."""
    run_dir = _fixture_run(tmp_path, monkeypatch)
    rc, out, _ = _capture_main(monkeypatch, ["audit", "--run", str(run_dir)])
    assert rc in (0, 2)
    assert "audit-DRAFT.json" in out
    assert not (run_dir / "audit.json").exists()


def test_proposal_returns_summary_payload_hash(tmp_path, monkeypatch):
    """op_lift_preview, op_dossier_manifest and op_repair_propose each return
    summary + canonical_payload + payload_hash on data or a checkpoints item;
    fail if any of the three keys is missing from both (D-11)."""
    from kcs_core.ops import op_dossier_manifest, op_lift_preview, op_repair_propose

    run_dir = _fixture_run(tmp_path, monkeypatch)
    section_id = "sec-30620"
    envelopes = [
        op_lift_preview(str(run_dir), section_id),
        op_dossier_manifest(str(run_dir)),
        op_repair_propose(str(run_dir)),
    ]
    for env in envelopes:
        assert env["status"] == "ok"
        assert _has_triple(env)