"""CLI driver tests — stdout encoding safety for Vietnamese paths (WR-07)."""

import io
import sys

from kcs_cli import main as cli_main


def test_main_reconfigures_cp1252_stdout_to_utf8(monkeypatch):
    """WR-07: a Windows cp1252 console must not crash printing a Vietnamese run dir.

    Regression guard: after main() runs, stdout's encoding is UTF-8, so a run dir
    slug/label containing diacritics (e.g. 'Dự án Km30+087') encodes without
    UnicodeEncodeError.
    """
    fake_out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    fake_err = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", fake_out)
    monkeypatch.setattr(sys, "stderr", fake_err)

    rc = cli_main.main(["parse-station", "Km30+087"])

    assert rc == 0
    assert fake_out.encoding == "utf-8"
    # A Vietnamese character that cp1252 cannot encode must now write cleanly.
    fake_out.write("Dự án Km30+087\n")
    fake_out.flush()
    assert "Dự án Km30+087" in fake_out.buffer.getvalue().decode("utf-8")


def test_cli_accepts_reject_calibration_and_pending_args():
    """08-03: build_parser accepts `pdf --reject-calibration` with --section,
    --reason, --reviewer (D-04) and the top-level `pending --run` subcommand
    (D-12, D-13) — the same ops the MCP driver will call."""
    parser = cli_main.build_parser()
    args = parser.parse_args(
        [
            "pdf", "--run", "X", "--reject-calibration",
            "--section", "pdf-p0-30620", "--reason", "scales wrong",
            "--reviewer", "QC1",
        ]
    )
    assert args.reject_calibration is True
    assert args.section == "pdf-p0-30620"
    assert args.reason == "scales wrong"
    assert args.reviewer == "QC1"
    args = parser.parse_args(["pending", "--run", "X"])
    assert args.command == "pending"


def test_cli_pending_missing_run_exits_nonzero_without_traceback():
    """kcs pending on a missing run prints the error envelope JSON and exits
    non-zero — never a traceback (D-10 envelope contract)."""
    rc = cli_main.main(["pending", "--run", "no-such-run-xyz"])
    assert rc == 1
