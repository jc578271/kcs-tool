"""DOC-01/02/03 Wave 0 tests: template selection, structural fingerprint,
cell-diff, print manifest, checking-workbook grain, and DRAFT withholds
accepted totals (D-03..D-17).

kcs_core.dossier is created in 05-02; kcs_core.template_map is created in 05-03
and the print-set manifest code lands in 05-05. Until then, collection of this
module errors at import. These tests are the Nyquist contract for those modules
(matching tests/test_reconcile.py and tests/test_lift.py).
"""

import json
from pathlib import Path

import pytest

from kcs_core.dossier import DossierError, write_checking  # noqa: F401 (contract import; DossierError used by CLI)

FIXTURE = Path(__file__).parent / "fixtures"
CHECKING = FIXTURE / "checking_xlsx_expected.json"
PRINT_SET = FIXTURE / "print_set.json"
K95_FP = FIXTURE / "template_fingerprint_k95.json"
K98_FP = FIXTURE / "template_fingerprint_k98.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_template_selection():
    pytest.skip("05-03 implements kcs_core.template_map.select_template")


def test_fingerprint_fail_closed():
    pytest.skip("05-03 implements kcs_core.template_map.fingerprint/validate_fingerprint")


def test_cell_diff():
    pytest.skip("05-03 implements kcs_core.template_map.cell_diff")


def test_manifest():
    pytest.skip("05-05 implements print-set manifest extraction and approval")


def test_checking_workbook(tmp_path):
    """write_checking emits the three tidy sheets Theo lý trình / Khoảng AEA /
    Lớp K with the exact header contracts in checking_xlsx_expected.json;
    V_core cells are core-authored numbers while the adjacent V_check column is
    an Excel formula that never replaces V_core (DOC-03, D-14, D-15, D-16)."""
    from kcs_core.run import start_run
    from openpyxl import load_workbook

    expected = _load(CHECKING)
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    out = tmp_path / "checking.xlsx"
    write_checking(run_dir, out, draft=False)
    assert out.exists()

    wb = load_workbook(out)
    assert wb.sheetnames == expected["sheets"]

    theo = wb[expected["sheets"][0]]
    assert [c.value for c in theo[1]] == expected["theo_headers"]

    aea = wb[expected["sheets"][1]]
    assert [c.value for c in aea[1]] == expected["aea_headers"]
    # D-16: V_core is core-authored numeric authority; V_check is an adjacent
    # Excel formula (starts with =), never a V_core replacement.
    v_core_col = expected["aea_headers"].index("V_core") + 1
    v_check_col = expected["aea_headers"].index("V_check") + 1
    for row in aea.iter_rows(min_row=2):
        v_core = row[v_core_col - 1].value
        v_check = row[v_check_col - 1].value
        if v_core is None:
            continue
        assert isinstance(v_core, (int, float))
        assert isinstance(v_check, str) and v_check.startswith("=")

    lop_k = wb[expected["sheets"][2]]
    assert [c.value for c in lop_k[1]] == expected["lop_k_headers"]


def test_draft(tmp_path):
    """A DRAFT checking workbook is visibly marked in the Theo lý trình title,
    writes without assert_writable (the run may be paused), and withholds
    accepted totals (DOC-03, D-17)."""
    from kcs_core.run import start_run
    from openpyxl import load_workbook

    expected = _load(CHECKING)
    # a bare start_run has no range gate or approvals; draft generation still
    # succeeds because it never licenses an official write (D-17)
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    out = tmp_path / "checking-draft.xlsx"
    write_checking(run_dir, out, draft=True)
    assert out.exists()

    wb = load_workbook(out)
    assert expected["draft_title"] in wb.sheetnames
    title = expected["draft_title"]
    assert expected["draft_banner"] in title  # e.g. "Theo lý trình (DRAFT)"
    theo = wb[title]
    # the draft still carries the same per-station header contract (D-14/D-17)
    assert [c.value for c in theo[1]] == expected["theo_headers"]
    # with no accepted totals available, no numeric accepted-total cell is filled
    for row in theo.iter_rows(min_row=2):
        for cell in row:
            assert not (cell.value is not None and isinstance(cell.value, (int, float)))


def test_cli_checking(tmp_path, capsys):
    """kcs dossier --checking resolves the run and writes the default checking
    workbook under run_dir/dossier, printing its path (DOC-03, D-14)."""
    from kcs_core.run import start_run
    from kcs_cli.main import main

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    rc = main(
        [
            "dossier",
            "--checking",
            "--run", str(run_dir),
            "--start", "Km30+087",
            "--end", "Km32+000",
            "--k-class", "K95",
        ]
    )
    assert rc == 0
    printed = capsys.readouterr().out.strip()
    # the printed path is the default checking.xlsx under the tmp run (D-14)
    assert printed.endswith("checking.xlsx")
    assert Path(printed).exists()
    assert (run_dir / "dossier" / "checking.xlsx").exists()
