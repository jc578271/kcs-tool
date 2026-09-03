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


def test_template_selection(tmp_path, monkeypatch):
    """D-06: a unique exact K-class + range match auto-selects; a nearer
    different range is never auto-picked (needs an explicit path); an explicit
    same-class path returns after the fingerprint+capacity gate; over-capacity
    station/lift counts raise; multiple exact matches raise."""
    import kcs_core.template_map as tm

    root = tmp_path / "templates"
    k95a = root / "02 Dap nen K95"
    k95a.mkdir(parents=True)
    exact = k95a / "04-1 KCS K95 Km30+087 - Km30+800 dot 13 ok.xlsm"
    near = k95a / "04-1 KCS K95 Km30+000 - Km30+620 dot 13 ok.xlsm"
    for p in (exact, near):
        p.write_bytes(b"dummy")

    # print_set_from_macro reads the code-in A1 macro list order (D-10)
    from openpyxl import Workbook

    macro_wb = Workbook()
    code = macro_wb.active
    code.title = "code in"
    code["A1"] = (
        "Sub lnloc()\nSheets(\"BIA1\").PrintOut\nSheets(\"DM\").PrintOut\n"
        "Sheets(\"PYC\").PrintOut\nSheets(\"NT\").PrintOut\n"
        "Sheets(\"KT\").PrintOut\nSheets(\"KL\").PrintOut\nEnd Sub"
    )
    macro_path = tmp_path / "code_in.xlsx"
    macro_wb.save(macro_path)
    assert tm.print_set_from_macro(macro_path) == _load(PRINT_SET)["order"]
    assert tm.classify_template(exact) == "K95"
    assert tm.parse_range_from_name(exact) == ("Km30+087", "Km30+800")
    # compact Km30087-Km30220 spelling parses too (shared canonical metres)
    compact = tmp_path / "04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm"
    assert tm.parse_range_from_name(compact) == ("Km30087", "Km30220")

    def fake_fingerprint(path):
        return tm.Fingerprint.from_expected(
            {**_load(K95_FP), "capacity_rows": 10, "capacity_lifts": 2}
        )

    monkeypatch.setattr(tm, "fingerprint", fake_fingerprint)
    monkeypatch.setattr(tm, "validate_fingerprint", lambda fp, exp: [])

    # unique exact auto-selects (monkeypatched gate passes)
    assert tm.select_template(root, "K95", "Km30+087", "Km30+800") == exact

    # station/lift capacity overruns raise (D-07)
    with pytest.raises(tm.TemplateMapError) as ei:
        tm.select_template(root, "K95", "Km30+087", "Km30+800", station_count=11)
    assert "capacity_rows" in str(ei.value)
    with pytest.raises(tm.TemplateMapError) as ei:
        tm.select_template(root, "K95", "Km30+087", "Km30+800", lift_count=7)
    assert "capacity_lifts" in str(ei.value)

    # an explicit same-class different-range path is returned after the gate (D-07)
    assert (
        tm.select_template(
            root, "K95", "Km30+087", "Km30+620", explicit=near
        )
        == near
    )

    # zero exact matches: nearest range is refused, explicit is demanded (D-06)
    with pytest.raises(tm.TemplateMapError) as ei:
        tm.select_template(root, "K95", "Km30+087", "Km30+620")
    assert "explicit" in str(ei.value).lower()

    # multiple exact matches raise listing them (D-06)
    k95b = root / "05 Dap nen K95"
    k95b.mkdir(parents=True)
    (k95b / "04-1 KCS K95 Km30+087 - Km30+800 dot 13 ok.xlsm").write_bytes(b"dummy")
    with pytest.raises(tm.TemplateMapError):
        tm.select_template(root, "K95", "Km30+087", "Km30+800")


def test_fingerprint_fail_closed():
    """D-08: every structural mismatch appends to one errors list; no override."""
    import dataclasses

    import kcs_core.template_map as tm

    expected = _load(K95_FP)
    fp = tm.Fingerprint.from_expected(expected)

    # a clean fingerprint matches
    assert tm.validate_fingerprint(fp, expected) == []

    def check(mutated, *needles):
        errors = tm.validate_fingerprint(mutated, expected)
        assert errors, f"expected a mismatch for {needles}"
        text = " ".join(errors)
        for needle in needles:
            assert needle in text, f"expected {needle!r} in {errors}"

    rep = lambda **kw: dataclasses.replace(fp, **kw)  # noqa: E731

    check(rep(k_class="K98"), "k_class")

    check(rep(sheets=[s for s in fp.sheets if s != "BIA1"]), "BIA1")

    check(rep(print_areas={**fp.print_areas, "BIA1": None}), "print area")

    check(rep(has_vba=not fp.has_vba), "has_vba")

    bad_parts = {**fp.package_parts, "ctrlProps": fp.package_parts["ctrlProps"] + 1}
    check(rep(package_parts=bad_parts), "ctrlProps")

    check(rep(writable_inputs=fp.writable_inputs[:-1]), "writable input")

    no_intervals = {**fp.derived_formulas, "interval_length": []}
    check(rep(derived_formulas=no_intervals), "interval_length")

    no_vol = {
        k: ([] if k == "interval_volume" else v)
        for k, v in fp.derived_formulas.items()
    }
    check(rep(derived_formulas=no_vol), "interval_volume")

    no_total = {
        k: ([] if k == "printed_total" else v)
        for k, v in fp.derived_formulas.items()
    }
    check(rep(derived_formulas=no_total), "printed_total")

    check(rep(defined_names=[]), "defined name")

    check(rep(capacity_rows=0), "capacity_rows")
    check(rep(capacity_rows=expected["capacity_rows"] - 1), "capacity_rows")
    check(rep(capacity_lifts=expected["capacity_lifts"] - 1), "capacity_lifts")

    check(rep(print_set=["BIA1", "DM"]), "print set")
    check(rep(station_table=""), "station table")


def test_cell_diff():
    """D-03: first plus all remaining mapped diffs after round_report; equal
    post-round values are not diffs; totals-only agreement is insufficient;
    empty maps are empty; walk order is core insertion order."""
    import kcs_core.template_map as tm

    # a station mapped cell differs while totals match == still reported (D-03)
    core = {"KL": {"G77": "100.00", "F13": "2.00"}}
    excel = {"KL": {"G77": "100.00", "F13": "2.01"}}
    report = tm.cell_diff(core, excel)
    assert report.diffs
    assert report.first is not None and report.first.ref == "F13"
    assert [d.ref for d in report.diffs] == ["F13"]
    assert (report.first.core, report.first.excel) == ("2.00", "2.01")

    # interval L/V mapped cell disagrees → reported even if totals match (D-03)
    core = {"KL": {"E14": "5.00", "G77": "100.00"}}
    excel = {"KL": {"E14": "5.01", "G77": "100.00"}}
    report = tm.cell_diff(core, excel)
    assert report.first is not None and report.first.ref == "E14"

    # equal after round_report (1.234 vs 1.23 vs 1.230) is not a diff (D-03)
    assert tm.cell_diff({"KL": {"A1": "1.234"}}, {"KL": {"A1": "1.230"}}).diffs == []
    assert (
        tm.cell_diff({"KL": {"A1": "1.234"}}, {"KL": {"A1": "1.23"}}).first is None
    )

    # empty core and excel maps are empty / first None (DOC-01 empty)
    empty = tm.cell_diff({}, {})
    assert empty.diffs == [] and empty.first is None

    # None-versus-None is not a diff; None-versus-number is (D-03)
    assert tm.cell_diff({"KL": {"A1": None}}, {"KL": {"A1": None}}).diffs == []
    n_d = tm.cell_diff({"KL": {"A1": None}}, {"KL": {"A1": "5"}})
    assert n_d.diffs and n_d.first.ref == "A1"

    # walk order is the core mapping's insertion order, not magnitude (DOC-01)
    core = {"KL": {"B": "1", "A": "2", "C": "3"}}
    excel = {"KL": {"B": "9", "A": "9", "C": "9"}}
    report = tm.cell_diff(core, excel)
    assert [d.ref for d in report.diffs] == ["B", "A", "C"]
    assert report.first.ref == "B"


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
