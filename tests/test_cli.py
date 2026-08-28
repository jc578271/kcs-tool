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
